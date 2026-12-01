from typing import Any

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from cyberup.audit.services import log

from .models import Risk


@transaction.atomic
def save_risk(*, form: Any, membership: Any, request: Any = None) -> Risk:
    risk: Risk = form.save(commit=False)
    created = risk.pk is None or risk._state.adding
    risk.organization = membership.organization
    if created:
        risk.created_by = membership.user
    risk.save()
    log(
        "risque.creation" if created else "risque.modification",
        request=request,
        obj=risk,
        champs=sorted(form.changed_data),
    )
    return risk


@transaction.atomic
def accept_risk(*, risk: Risk, membership: Any, request: Any = None) -> None:
    if risk.status == Risk.Status.ARCHIVED:
        raise PermissionDenied
    risk.treatment = Risk.Treatment.ACCEPT
    risk.status = Risk.Status.ACCEPTED
    risk.accepted_by = membership.user
    risk.accepted_at = timezone.now()
    risk.save(update_fields=["treatment", "status", "accepted_by", "accepted_at", "updated_at"])
    log("risque.acceptation", request=request, obj=risk, niveau=risk.level)


@transaction.atomic
def archive_risk(*, risk: Risk, request: Any = None) -> None:
    risk.status = Risk.Status.ARCHIVED
    risk.save(update_fields=["status", "updated_at"])
    log("risque.archivage", request=request, obj=risk)
