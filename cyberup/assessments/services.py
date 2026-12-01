from typing import Any

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _

from cyberup.audit.services import log
from cyberup.frameworks.models import Framework, Requirement

from . import scoring
from .models import Answer, Assessment


@transaction.atomic
def create_assessment(*, membership: Any, framework: Framework, request: Any = None) -> Assessment:
    title = f"{framework.name} · {timezone.localdate():%d/%m/%Y}"
    assessment = Assessment.objects.create(
        organization=membership.organization,
        framework=framework,
        title=title,
        created_by=membership.user,
    )
    log("evaluation.creation", request=request, obj=assessment, referentiel=str(framework))
    return assessment


@transaction.atomic
def save_answer(
    *,
    membership: Any,
    assessment: Assessment,
    requirement: Requirement,
    value: int | None,
    not_applicable: bool,
    comment: str,
) -> Answer:
    if not assessment.is_editable:
        raise PermissionDenied
    if requirement.framework_id != assessment.framework_id:
        raise ValidationError(_("Exigence hors référentiel."))
    if value is not None and value not in {v for v, _l in requirement.choices}:
        raise ValidationError(_("Réponse invalide."))
    answer, _created = Answer.objects.update_or_create(
        assessment=assessment,
        requirement=requirement,
        defaults={
            "organization": assessment.organization,
            "value": None if not_applicable else value,
            "not_applicable": not_applicable,
            "comment": comment,
            "answered_by": membership.user,
            "answered_at": timezone.now(),
        },
    )
    return answer


@transaction.atomic
def validate_assessment(*, membership: Any, assessment: Assessment, request: Any = None) -> None:
    if not assessment.is_editable:
        raise PermissionDenied
    result = scoring.compute(assessment)
    if result.answered < result.total:
        raise ValidationError(_("Toutes les exigences doivent avoir une réponse avant validation."))
    assessment.score = result.percent
    assessment.status = Assessment.Status.VALIDATED
    assessment.validated_by = membership.user
    assessment.validated_at = timezone.now()
    assessment.save(update_fields=["score", "status", "validated_by", "validated_at", "updated_at"])
    log("evaluation.validation", request=request, obj=assessment, score=str(assessment.score))
