from typing import Any

from django.db import transaction
from django.utils import timezone

from cyberup.audit.services import log

from .models import Action, ActionAnswer, ActionProcessing, ActionRisk


def _sync_completion(action: Action) -> None:
    if action.status == Action.Status.DONE and action.completed_at is None:
        action.completed_at = timezone.now()
    elif action.status != Action.Status.DONE:
        action.completed_at = None


@transaction.atomic
def save_action(
    *,
    form: Any,
    membership: Any,
    request: Any = None,
    risk: Any = None,
    answer: Any = None,
    processing: Any = None,
) -> Action:
    action: Action = form.save(commit=False)
    created = action._state.adding
    action.organization = membership.organization
    if created:
        action.created_by = membership.user
    _sync_completion(action)
    action.save()
    org = membership.organization
    if risk is not None:
        ActionRisk.objects.get_or_create(organization=org, action=action, risk=risk)
    if answer is not None:
        ActionAnswer.objects.get_or_create(organization=org, action=action, answer=answer)
    if processing is not None:
        ActionProcessing.objects.get_or_create(
            organization=org, action=action, processing=processing
        )
    log(
        "action.creation" if created else "action.modification",
        request=request,
        obj=action,
        champs=sorted(form.changed_data),
    )
    return action


@transaction.atomic
def set_status(*, action: Action, status: str, request: Any = None) -> None:
    old = action.status
    action.status = status
    _sync_completion(action)
    action.save(update_fields=["status", "completed_at", "updated_at"])
    log("action.statut", request=request, obj=action, avant=old, apres=status)
