from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from cyberup.core.decorators import OrgRequest, org_view
from cyberup.core.permissions import Perm, has_perm

from . import services
from .forms import RiskForm
from .models import IMPACT_CHOICES, LIKELIHOOD_CHOICES, Risk, level


def _get(request: OrgRequest, pk: str) -> Risk:
    return get_object_or_404(Risk.objects.for_org(request.organization), pk=pk)


def matrix(risks: list[Risk]) -> list[dict]:
    """Lignes de la matrice 4×4 : gravité 4 en haut, vraisemblance 1 à 4 en colonnes."""
    rows = []
    for impact, impact_label in reversed(IMPACT_CHOICES):
        cells = [
            {
                "count": sum(1 for r in risks if r.impact == impact and r.likelihood == lik),
                "level": level(lik, impact),
            }
            for lik, _label in LIKELIHOOD_CHOICES
        ]
        rows.append({"label": impact_label, "cells": cells})
    return rows


@org_view(Perm.VIEW_RECORDS)
def risk_list(request: OrgRequest) -> HttpResponse:
    show_archived = request.GET.get("archives") == "1"
    qs = Risk.objects.for_org(request.organization).select_related("owner")
    risks = list(qs if show_archived else qs.exclude(status=Risk.Status.ARCHIVED))
    active = [r for r in risks if r.status != Risk.Status.ARCHIVED]
    return render(
        request,
        "risks/risk_list.html",
        {
            "risks": risks,
            "matrix": matrix(active),
            "likelihoods": LIKELIHOOD_CHOICES,
            "show_archived": show_archived,
        },
    )


@org_view(Perm.VIEW_RECORDS)
def risk_detail(request: OrgRequest, pk: str) -> HttpResponse:
    risk = _get(request, pk)
    from cyberup.actions.models import ActionRisk

    links = (
        ActionRisk.objects.for_org(request.organization).filter(risk=risk).select_related("action")
    )
    return render(
        request,
        "risks/risk_detail.html",
        {
            "risk": risk,
            "actions": [link.action for link in links],
            "can_edit": has_perm(request.membership, Perm.EDIT_RECORDS),
            "can_validate": has_perm(request.membership, Perm.VALIDATE),
        },
    )


def _form_page(request: OrgRequest, form: RiskForm, title: str) -> HttpResponse:
    return render(
        request,
        "form_page.html",
        {
            "form": form,
            "page_title": title,
            "cancel_url": f"/o/{request.organization.slug}/risques/",
        },
    )


@org_view(Perm.EDIT_RECORDS)
def risk_create(request: OrgRequest) -> HttpResponse:
    form = RiskForm(request.POST or None, organization=request.organization)
    if request.method == "POST" and form.is_valid():
        risk = services.save_risk(form=form, membership=request.membership, request=request)
        messages.success(request, _("Risque enregistré."))
        return redirect("risks:detail", org_slug=request.organization.slug, pk=risk.pk)
    return _form_page(request, form, _("Nouveau risque"))


@org_view(Perm.EDIT_RECORDS)
def risk_edit(request: OrgRequest, pk: str) -> HttpResponse:
    risk = _get(request, pk)
    form = RiskForm(request.POST or None, instance=risk, organization=request.organization)
    if request.method == "POST" and form.is_valid():
        services.save_risk(form=form, membership=request.membership, request=request)
        messages.success(request, _("Risque enregistré."))
        return redirect("risks:detail", org_slug=request.organization.slug, pk=risk.pk)
    return _form_page(request, form, _("Modifier le risque"))


@require_POST
@org_view(Perm.VALIDATE)
def risk_accept(request: OrgRequest, pk: str) -> HttpResponse:
    risk = _get(request, pk)
    services.accept_risk(risk=risk, membership=request.membership, request=request)
    messages.success(request, _("Risque accepté."))
    return redirect("risks:detail", org_slug=request.organization.slug, pk=risk.pk)


@require_POST
@org_view(Perm.EDIT_RECORDS)
def risk_archive(request: OrgRequest, pk: str) -> HttpResponse:
    risk = _get(request, pk)
    services.archive_risk(risk=risk, request=request)
    messages.success(request, _("Risque archivé."))
    return redirect("risks:list", org_slug=request.organization.slug)
