from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from cyberup.assessments.models import Answer
from cyberup.core.decorators import OrgRequest, org_view
from cyberup.core.permissions import Perm, has_perm
from cyberup.privacy.models import ProcessingActivity
from cyberup.risks.models import Risk

from . import services
from .forms import ActionForm
from .models import Action


def _get(request: OrgRequest, pk: str) -> Action:
    return get_object_or_404(Action.objects.for_org(request.organization), pk=pk)


@org_view(Perm.VIEW_RECORDS)
def action_list(request: OrgRequest) -> HttpResponse:
    show = request.GET.get("statut", "ouvertes")
    qs = Action.objects.for_org(request.organization).select_related("owner")
    if show == "ouvertes":
        qs = qs.filter(status__in=[Action.Status.TODO, Action.Status.IN_PROGRESS])
    return render(
        request,
        "actions/action_list.html",
        {
            "actions": qs,
            "show": show,
            "statuses": Action.Status.choices,
            "can_edit": has_perm(request.membership, Perm.EDIT_RECORDS),
        },
    )


@org_view(Perm.EDIT_RECORDS)
def action_create(request: OrgRequest) -> HttpResponse:
    """Création libre, ou depuis un risque (?risque=) ou un écart de questionnaire (?ecart=)."""
    org = request.organization
    risk = answer = processing = None
    initial: dict[str, str] = {}
    params = request.GET if request.method == "GET" else request.POST
    try:
        if params.get("risque"):
            risk = get_object_or_404(Risk.objects.for_org(org), pk=params["risque"])
            initial["title"] = _("Traiter le risque : %(t)s") % {"t": risk.title}
        if params.get("ecart"):
            answer = get_object_or_404(
                Answer.objects.for_org(org).select_related("requirement"), pk=params["ecart"]
            )
            initial["title"] = answer.requirement.text[:200]
            initial["description"] = f"{answer.requirement.ref} · {answer.requirement.section}"
        if params.get("traitement"):
            processing = get_object_or_404(
                ProcessingActivity.objects.for_org(org), pk=params["traitement"]
            )
            initial["title"] = _("RGPD : %(t)s") % {"t": processing.name}
    except (ValueError, ValidationError) as error:  # identifiant mal formé
        raise Http404 from error
    form = ActionForm(request.POST or None, organization=org, initial=initial)
    if request.method == "POST" and form.is_valid():
        services.save_action(
            form=form,
            membership=request.membership,
            request=request,
            risk=risk,
            answer=answer,
            processing=processing,
        )
        messages.success(request, _("Action ajoutée au plan d'actions."))
        return redirect("actions:list", org_slug=org.slug)
    return render(
        request,
        "actions/action_form.html",
        {
            "form": form,
            "page_title": _("Nouvelle action"),
            "risk": risk,
            "answer": answer,
            "processing": processing,
        },
    )


@org_view(Perm.EDIT_RECORDS)
def action_edit(request: OrgRequest, pk: str) -> HttpResponse:
    action = _get(request, pk)
    form = ActionForm(request.POST or None, instance=action, organization=request.organization)
    if request.method == "POST" and form.is_valid():
        services.save_action(form=form, membership=request.membership, request=request)
        messages.success(request, _("Action enregistrée."))
        return redirect("actions:list", org_slug=request.organization.slug)
    return render(
        request, "actions/action_form.html", {"form": form, "page_title": _("Modifier l'action")}
    )


@require_POST
@org_view(Perm.EDIT_RECORDS)
def action_status(request: OrgRequest, pk: str) -> HttpResponse:
    action = _get(request, pk)
    status = request.POST.get("status", "")
    if status not in Action.Status.values:
        raise Http404
    services.set_status(action=action, status=status, request=request)
    if request.headers.get("HX-Request"):
        return render(
            request,
            "actions/_action_row.html",
            {"a": action, "statuses": Action.Status.choices, "can_edit": True},
        )
    return redirect("actions:list", org_slug=request.organization.slug)
