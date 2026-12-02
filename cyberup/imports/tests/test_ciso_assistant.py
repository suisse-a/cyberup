import gzip
import json
from io import StringIO

import pytest
from django.core.management import CommandError, call_command

from cyberup.actions.models import Action, ActionRisk
from cyberup.audit.models import AuditLog
from cyberup.core.tenancy import system_context
from cyberup.imports.ciso_assistant import to_scale4
from cyberup.risks.models import Risk

MATRIX_5: dict[str, list[dict[str, str]]] = {"probability": [{}] * 5, "impact": [{}] * 5}

DUMP = [
    {"model": "iam.folder", "pk": "f1", "fields": {"name": "Usine Nord"}},
    {"model": "iam.folder", "pk": "f2", "fields": {"name": "Autre client"}},
    {"model": "core.perimeter", "pk": "p1", "fields": {"name": "SI", "folder": "f1"}},
    {"model": "core.perimeter", "pk": "p2", "fields": {"name": "SI", "folder": "f2"}},
    {"model": "core.riskmatrix", "pk": "m5", "fields": {"json_definition": json.dumps(MATRIX_5)}},
    {
        "model": "core.riskassessment",
        "pk": "ra1",
        "fields": {"perimeter": "p1", "risk_matrix": "m5", "name": "EBIOS"},
    },
    {
        "model": "core.riskassessment",
        "pk": "ra2",
        "fields": {"perimeter": "p2", "risk_matrix": "m5"},
    },
    {
        "model": "core.appliedcontrol",
        "pk": "c1",
        "fields": {
            "name": "Sauvegardes hors ligne",
            "folder": "f1",
            "status": "in_progress",
            "priority": 1,
            "eta": "2027-03-31",
        },
    },
    {
        "model": "core.appliedcontrol",
        "pk": "c2",
        "fields": {"name": "MFA VPN", "folder": "f1", "status": "active", "priority": 3},
    },
    {"model": "core.appliedcontrol", "pk": "c3", "fields": {"name": "Chez B", "folder": "f2"}},
    {
        "model": "core.riskscenario",
        "pk": "s1",
        "fields": {
            "risk_assessment": "ra1",
            "name": "Rançongiciel sur la GPAO",
            "current_proba": 4,
            "current_impact": 3,
            "residual_proba": 1,
            "residual_impact": 3,
            "treatment": "mitigate",
            "applied_controls": ["c1", "c2"],
        },
    },
    {
        "model": "core.riskscenario",
        "pk": "s2",
        "fields": {
            "risk_assessment": "ra1",
            "name": "Fuite fichier clients",
            "current_proba": -1,
            "current_impact": -1,
            "treatment": "accept",
        },
    },
    {
        "model": "core.riskscenario",
        "pk": "s3",
        "fields": {"risk_assessment": "ra2", "name": "Chez B"},
    },
]


@pytest.fixture
def dump_file(tmp_path):  # type: ignore[no-untyped-def]
    path = tmp_path / "ciso.json.gz"
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        json.dump(DUMP, handle)
    return path


def _run(*args, **kwargs) -> str:  # type: ignore[no-untyped-def]
    out = StringIO()
    call_command("import_ciso_assistant", *args, stdout=out, **kwargs)
    return out.getvalue()


def test_conversion_des_echelles() -> None:
    assert [to_scale4(i, 5) for i in range(5)] == [1, 2, 3, 3, 4]
    assert [to_scale4(i, 4) for i in range(4)] == [1, 2, 3, 4]
    assert [to_scale4(i, 3) for i in range(3)] == [1, 3, 4]
    assert to_scale4(-1, 4) is None and to_scale4(None, 4) is None


@pytest.mark.django_db
def test_lister_les_domaines(dump_file) -> None:  # type: ignore[no-untyped-def]
    assert _run(str(dump_file), "--lister").split() == ["Autre", "client", "Usine", "Nord"]


@pytest.mark.django_db
def test_simulation_n_enregistre_rien(dump_file, org_a) -> None:  # type: ignore[no-untyped-def]
    out = _run(str(dump_file), "--domaine", "Usine Nord", "--client", org_a.slug)
    assert "SIMULATION" in out and "Risques créés : 2" in out
    with system_context():
        assert not Risk.objects.exists() and not Action.objects.exists()


@pytest.mark.django_db
def test_import_d_un_domaine(dump_file, org_a) -> None:  # type: ignore[no-untyped-def]
    out = _run(str(dump_file), "--domaine", "Usine Nord", "--client", org_a.slug, "--appliquer")
    assert "Liens risque ↔ action : 2" in out
    assert "à faire valider" in out and "à revoir" in out
    with system_context():
        assert set(Risk.objects.values_list("title", flat=True)) == {
            "Rançongiciel sur la GPAO",
            "Fuite fichier clients",
        }
        risk = Risk.objects.get(title="Rançongiciel sur la GPAO")
        assert (risk.likelihood, risk.impact) == (4, 3)
        assert (risk.residual_likelihood, risk.residual_impact) == (2, 3)
        assert risk.organization == org_a and risk.status == Risk.Status.TREATED
        backup = Action.objects.get(title="Sauvegardes hors ligne")
        assert backup.status == Action.Status.IN_PROGRESS and backup.priority == "p1"
        assert str(backup.due_date) == "2027-03-31"
        assert Action.objects.get(title="MFA VPN").status == Action.Status.DONE
        assert ActionRisk.objects.filter(risk=risk).count() == 2
        assert not Action.objects.filter(title="Chez B").exists()
        assert AuditLog.objects.filter(action="import.ciso_assistant").exists()


@pytest.mark.django_db
def test_import_relance_sans_doublon(dump_file, org_a) -> None:  # type: ignore[no-untyped-def]
    args = (str(dump_file), "--domaine", "Usine Nord", "--client", org_a.slug, "--appliquer")
    _run(*args)
    out = _run(*args)
    assert "Risques créés : 0" in out and "Déjà présents (ignorés) : 4" in out
    with system_context():
        assert Risk.objects.count() == 2 and Action.objects.count() == 2


@pytest.mark.django_db
def test_domaine_inconnu(dump_file, org_a) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(CommandError, match="Domaines présents : Autre client, Usine Nord"):
        _run(str(dump_file), "--domaine", "Inconnu", "--client", org_a.slug)
