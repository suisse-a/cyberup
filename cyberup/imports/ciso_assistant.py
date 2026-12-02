"""Import des données d'une instance pilote CISO Assistant (tâche 4.6).

Source : la sauvegarde JSON de CISO Assistant (« Exporter la base » dans l'administration,
fichier ``.json`` ou ``.json.gz``), au format ``dumpdata`` de Django :
une liste d'objets ``{"model": "core.xxx", "pk": ..., "fields": {...}}``.

Ce module LIT ce fichier comme une donnée : aucun code de CISO Assistant n'est repris (AGPL).

Ce qui est importé pour UN domaine (dossier) CISO Assistant vers UN client CyberUp :
- les scénarios de risque → registre des risques (échelles ramenées sur 4 niveaux) ;
- les mesures appliquées → plan d'actions ;
- les liens scénario ↔ mesure → liens risque ↔ action.

Non importés (à ressaisir, les référentiels étant différents) : évaluations de conformité,
preuves (fichiers absents de la sauvegarde JSON), utilisateurs, politiques.
"""

import gzip
import json
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from django.db import transaction

from cyberup.actions.models import Action, ActionRisk
from cyberup.audit.services import log
from cyberup.risks.models import Risk

# Statuts des mesures CISO Assistant → statuts d'action CyberUp
CONTROL_STATUS = {
    "to_do": Action.Status.TODO,
    "in_progress": Action.Status.IN_PROGRESS,
    "on_hold": Action.Status.TODO,
    "active": Action.Status.DONE,
    "deprecated": Action.Status.ABANDONED,
}
# Priorités 1 (haute) à 4 (basse) → P1 à P3
CONTROL_PRIORITY: dict[Any, str] = {
    1: Action.Priority.P1,
    2: Action.Priority.P2,
    3: Action.Priority.P3,
    4: Action.Priority.P3,
}
TREATMENT = {
    "mitigate": Risk.Treatment.REDUCE,
    "accept": Risk.Treatment.ACCEPT,
    "avoid": Risk.Treatment.AVOID,
    "transfer": Risk.Treatment.TRANSFER,
}
TITLE_MAX = 200


@dataclass
class ImportReport:
    risks_created: int = 0
    actions_created: int = 0
    links_created: int = 0
    skipped_existing: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def lines(self) -> list[str]:
        out = [
            f"Risques créés : {self.risks_created}",
            f"Actions créées : {self.actions_created}",
            f"Liens risque ↔ action : {self.links_created}",
        ]
        if self.skipped_existing:
            out.append(f"Déjà présents (ignorés) : {len(self.skipped_existing)}")
        out += [f"Attention : {w}" for w in self.warnings]
        return out


def load_dump(path: Path) -> list[dict[str, Any]]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError("Fichier inattendu : une liste d'objets « dumpdata » est attendue.")
    return data


class Dump:
    """Index du fichier par modèle et par clé primaire. Tolère les variations de version."""

    def __init__(self, objects: list[dict[str, Any]]) -> None:
        self.by_model: dict[str, dict[Any, dict[str, Any]]] = defaultdict(dict)
        for obj in objects:
            model = str(obj.get("model", "")).lower()
            self.by_model[model][obj.get("pk")] = obj.get("fields", {})

    def all(self, model: str) -> dict[Any, dict[str, Any]]:
        return self.by_model.get(model, {})

    def get(self, model: str, pk: Any) -> dict[str, Any] | None:
        return self.all(model).get(pk)

    def folders(self) -> dict[Any, str]:
        return {pk: str(f.get("name", pk)) for pk, f in self.all("iam.folder").items()}

    def folder_of_assessment(self, assessment: dict[str, Any]) -> Any:
        # Selon les versions : risk_assessment.perimeter (ou .project) → folder, ou .folder direct.
        for key, model in (("perimeter", "core.perimeter"), ("project", "core.project")):
            parent = self.get(model, assessment.get(key))
            if parent and parent.get("folder") is not None:
                return parent["folder"]
        return assessment.get("folder")

    def matrix_size(self, assessment: dict[str, Any]) -> tuple[int, int]:
        """Nombre de niveaux (probabilité, impact) de la matrice utilisée."""
        matrix = self.get("core.riskmatrix", assessment.get("risk_matrix")) or {}
        definition = matrix.get("json_definition") or {}
        if isinstance(definition, str):
            try:
                definition = json.loads(definition)
            except ValueError:
                definition = {}
        return len(definition.get("probability") or []) or 4, len(
            definition.get("impact") or []
        ) or 4


def to_scale4(index: Any, size: int) -> int | None:
    """Indice CISO Assistant (0 à size-1, -1 = non renseigné) → niveau 1 à 4."""
    if not isinstance(index, int) or index < 0:
        return None
    if size <= 1:
        return 1
    return min(4, max(1, round(index * 3 / (size - 1)) + 1))


def _title(value: Any, fallback: str) -> str:
    text = " ".join(str(value or "").split()) or fallback
    return text[:TITLE_MAX]


def _date(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10]) if value else None
    except ValueError:
        return None


@transaction.atomic
def import_folder(dump: Dump, *, folder_name: str, organization: Any, apply: bool) -> ImportReport:
    """Importe un domaine. Sans ``apply``, tout est annulé à la fin (simulation)."""
    report = ImportReport()
    folders = {name: pk for pk, name in dump.folders().items()}
    if folder_name not in folders:
        present = ", ".join(sorted(folders)) or "aucun"
        raise ValueError(f"Domaine « {folder_name} » introuvable. Domaines présents : {present}")
    folder_pk = folders[folder_name]

    assessments = {
        pk: a
        for pk, a in dump.all("core.riskassessment").items()
        if dump.folder_of_assessment(a) == folder_pk
    }
    controls = {
        pk: c for pk, c in dump.all("core.appliedcontrol").items() if c.get("folder") == folder_pk
    }

    existing_actions = set(Action.objects.for_org(organization).values_list("title", flat=True))
    existing_risks = set(Risk.objects.for_org(organization).values_list("title", flat=True))

    actions_by_pk: dict[Any, Action] = {}
    for pk, control in controls.items():
        title = _title(control.get("name"), f"Mesure {pk}")
        if title in existing_actions:
            report.skipped_existing.append(title)
            actions_by_pk[pk] = Action.objects.for_org(organization).get(title=title)
            continue
        action_status = CONTROL_STATUS.get(str(control.get("status")), Action.Status.TODO)
        action = Action.objects.create(
            organization=organization,
            title=title,
            description=str(control.get("description") or ""),
            status=action_status,
            priority=CONTROL_PRIORITY.get(control.get("priority"), Action.Priority.P2),
            due_date=_date(control.get("eta")),
        )
        existing_actions.add(title)
        actions_by_pk[pk] = action
        report.actions_created += 1

    for pk, scenario in dump.all("core.riskscenario").items():
        assessment = assessments.get(scenario.get("risk_assessment"))
        if assessment is None:
            continue
        prob_size, impact_size = dump.matrix_size(assessment)
        title = _title(scenario.get("name"), f"Scénario {pk}")
        if title in existing_risks:
            report.skipped_existing.append(title)
            continue
        likelihood = to_scale4(scenario.get("current_proba"), prob_size)
        impact = to_scale4(scenario.get("current_impact"), impact_size)
        if likelihood is None or impact is None:
            report.warnings.append(
                f"« {title} » : cotation actuelle absente, mise à 2 × 2 (à revoir)"
            )
            likelihood, impact = likelihood or 2, impact or 2
        treatment = TREATMENT.get(str(scenario.get("treatment")), Risk.Treatment.REDUCE)
        status = (
            Risk.Status.OPEN
            if scenario.get("treatment") in (None, "", "open")
            else Risk.Status.TREATED
        )
        if treatment == Risk.Treatment.ACCEPT:
            # Une acceptation se re-valide dans CyberUp (dirigeant) : pas d'import tel quel.
            status = Risk.Status.TREATED
            report.warnings.append(
                f"« {title} » : risque accepté dans CISO Assistant, à faire valider"
            )
        risk = Risk.objects.create(
            organization=organization,
            title=title,
            description=str(scenario.get("description") or ""),
            category=Risk.Category.CYBER,
            likelihood=likelihood,
            impact=impact,
            residual_likelihood=to_scale4(scenario.get("residual_proba"), prob_size),
            residual_impact=to_scale4(scenario.get("residual_impact"), impact_size),
            treatment=treatment,
            status=status,
        )
        existing_risks.add(title)
        report.risks_created += 1
        for control_pk in scenario.get("applied_controls") or []:
            linked = actions_by_pk.get(control_pk)
            if linked is not None:
                ActionRisk.objects.get_or_create(
                    organization=organization, action=linked, risk=risk
                )
                report.links_created += 1

    if apply:
        log(
            "import.ciso_assistant",
            organization=organization,
            domaine=folder_name,
            risques=report.risks_created,
            actions=report.actions_created,
        )
    else:
        transaction.set_rollback(True)
    return report
