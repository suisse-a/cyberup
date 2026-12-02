import csv
import io
from typing import Any

from django.db import transaction

from cyberup.audit.services import log

from .models import ProcessingActivity

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _cell(value: Any) -> str:
    """Neutralise l'injection de formules dans Excel / LibreOffice."""
    text = str(value)
    return "'" + text if text.startswith(FORMULA_PREFIXES) else text


@transaction.atomic
def save_processing(*, form: Any, membership: Any, request: Any = None) -> ProcessingActivity:
    processing: ProcessingActivity = form.save(commit=False)
    created = processing._state.adding
    processing.organization = membership.organization
    if created:
        processing.created_by = membership.user
    processing.save()
    log(
        "rgpd.creation" if created else "rgpd.modification",
        request=request,
        obj=processing,
        champs=sorted(form.changed_data),
    )
    return processing


def export_csv(queryset: Any) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    columns = [
        ("name", "Traitement"),
        ("purpose", "Finalités"),
        ("get_role_display", "Rôle"),
        ("get_legal_basis_display", "Base légale"),
        ("data_subjects", "Personnes concernées"),
        ("data_categories", "Catégories de données"),
        ("sensitive_data", "Données sensibles"),
        ("recipients", "Destinataires"),
        ("transfers_outside_eu", "Transferts hors UE"),
        ("transfer_safeguards", "Garanties"),
        ("retention", "Conservation"),
        ("security_measures", "Mesures de sécurité"),
        ("get_dpia_display", "AIPD"),
        ("get_status_display", "Statut"),
    ]
    writer.writerow([label for _attr, label in columns])
    for p in queryset:
        row = []
        for attr, _label in columns:
            value = getattr(p, attr)
            value = value() if callable(value) else value
            if isinstance(value, bool):
                value = "Oui" if value else "Non"
            row.append(_cell(value))
        writer.writerow(row)
    return "\ufeff" + buffer.getvalue()  # BOM : accents corrects à l'ouverture dans Excel
