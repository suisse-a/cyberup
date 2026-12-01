from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from cyberup.core.decorators import OrgRequest, org_view
from cyberup.core.permissions import Perm, has_perm
from cyberup.frameworks.models import Framework, Requirement

from . import scoring, services
from .models import Answer, Assessment


def _get(request: OrgRequest, pk: str) -> Assessment:
    return get_object_or_404(
        Assessment.objects.for_org(request.organization).select_related("framework"),
        pk=pk,
    )


@org_view(Perm.VIEW_RECORDS)
def assessment_list(request: OrgRequest) -> HttpResponse:
    org = request.organization
    return render(
        request,
        "assessments/assessment_list.html",
        {
            "assessments": Assessment.objects.for_org(org).select_related("framework"),
            "frameworks": Framework.objects.filter(is_published=True),
        },
    )


@require_POST
@org_view(Perm.EDIT_RECORDS)
def assessment_create(request: OrgRequest) -> HttpResponse:
    framework = get_object_or_404(Framework, pk=request.POST.get("framework"), is_published=True)
    assessment = services.create_assessment(
        membership=request.membership,
        framework=framework,
        request=request,
    )
    return redirect(
        "assessments:detail",
        org_slug=request.organization.slug,
        pk=assessment.pk,
    )


def _rows(assessment: Assessment) -> list[tuple[Requirement, Answer | None]]:
    answers = {
        a.requirement_id: a
        for a in Answer.objects.for_org(assessment.organization).filter(assessment=assessment)
    }
    return [(r, answers.get(r.pk)) for r in assessment.framework.requirements.all()]


@org_view(Perm.VIEW_RECORDS)
def assessment_detail(request: OrgRequest, pk: str) -> HttpResponse:
    assessment = _get(request, pk)
    can_edit = assessment.is_editable and has_perm(request.membership, Perm.EDIT_RECORDS)
    return render(
        request,
        "assessments/assessment_detail.html",
        {
            "assessment": assessment,
            "rows": _rows(assessment),
            "result": scoring.compute(assessment),
            "can_edit": can_edit,
            "can_create_action": has_perm(request.membership, Perm.EDIT_RECORDS),
            "can_validate": assessment.is_editable and has_perm(request.membership, Perm.VALIDATE),
        },
    )


@require_POST
@org_view(Perm.EDIT_RECORDS)
def answer_save(request: OrgRequest, pk: str, req_pk: str) -> HttpResponse:
    assessment = _get(request, pk)
    requirement = get_object_or_404(Requirement, pk=req_pk, framework=assessment.framework)
    raw = request.POST.get("value", "")
    not_applicable = raw == "na"
    try:
        value = None if raw in ("", "na") else int(raw)
        answer = services.save_answer(
            membership=request.membership,
            assessment=assessment,
            requirement=requirement,
            value=value,
            not_applicable=not_applicable,
            comment=request.POST.get("comment", "")[:2000],
        )
    except (ValueError, ValidationError) as error:
        raise Http404 from error
    if request.headers.get("HX-Request"):
        return render(
            request,
            "assessments/_answer_row.html",
            {
                "assessment": assessment,
                "req": requirement,
                "answer": answer,
                "can_edit": True,
                "can_create_action": True,
                "saved": True,
            },
        )
    return redirect(
        "assessments:detail",
        org_slug=request.organization.slug,
        pk=assessment.pk,
    )


@require_POST
@org_view(Perm.VALIDATE)
def assessment_validate(request: OrgRequest, pk: str) -> HttpResponse:
    assessment = _get(request, pk)
    try:
        services.validate_assessment(
            membership=request.membership,
            assessment=assessment,
            request=request,
        )
        messages.success(request, _("Évaluation validée : le score est figé."))
    except ValidationError as error:
        messages.error(request, " ".join(error.messages))
    return redirect(
        "assessments:detail",
        org_slug=request.organization.slug,
        pk=assessment.pk,
    )
