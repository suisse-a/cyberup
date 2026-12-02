from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from cyberup.audit.services import log
from cyberup.core.decorators import OrgRequest, org_view
from cyberup.core.permissions import Perm, has_perm

from . import services
from .forms import ProcessingForm
from .models import ProcessingActivity


def _get(request: OrgRequest, pk: str) -> ProcessingActivity:
    return get_object_or_404(ProcessingActivity.objects.for_org(request.organization), pk=pk)


def _active(request: OrgRequest):  # type: ignore[no-untyped-def]
    return ProcessingActivity.objects.for_org(request.organization).exclude(
        status=ProcessingActivity.Status.ARCHIVED
    )


@org_view(Perm.VIEW_RECORDS)
def processing_list(request: OrgRequest) -> HttpResponse:
    return render(
        request,
        "privacy/processing_list.html",
        {"items": _active(request), "can_edit": has_perm(request.membership, Perm.EDIT_RECORDS)},
    )


@org_view(Perm.VIEW_RECORDS)
def processing_detail(request: OrgRequest, pk: str) -> HttpResponse:
    from cyberup.actions.models import ActionProcessing

    item = _get(request, pk)
    links = ActionProcessing.objects.for_org(request.organization).filter(processing=item)
    return render(
        request,
        "privacy/processing_detail.html",
        {
            "item": item,
            "actions": [link.action for link in links.select_related("action")],
            "can_edit": has_perm(request.membership, Perm.EDIT_RECORDS),
        },
    )


def _form(request: OrgRequest, form: ProcessingForm, title: str) -> HttpResponse:
    return render(
        request,
        "form_page.html",
        {
            "form": form,
            "page_title": title,
            "cancel_url": f"/o/{request.organization.slug}/rgpd/",
        },
    )


@org_view(Perm.EDIT_RECORDS)
def processing_create(request: OrgRequest) -> HttpResponse:
    form = ProcessingForm(request.POST or None, organization=request.organization)
    if request.method == "POST" and form.is_valid():
        item = services.save_processing(form=form, membership=request.membership, request=request)
        messages.success(request, _("Traitement enregistré."))
        return redirect("privacy:detail", org_slug=request.organization.slug, pk=item.pk)
    return _form(request, form, _("Nouveau traitement"))


@org_view(Perm.EDIT_RECORDS)
def processing_edit(request: OrgRequest, pk: str) -> HttpResponse:
    item = _get(request, pk)
    form = ProcessingForm(request.POST or None, instance=item, organization=request.organization)
    if request.method == "POST" and form.is_valid():
        services.save_processing(form=form, membership=request.membership, request=request)
        messages.success(request, _("Traitement enregistré."))
        return redirect("privacy:detail", org_slug=request.organization.slug, pk=item.pk)
    return _form(request, form, _("Modifier le traitement"))


@require_POST
@org_view(Perm.EDIT_RECORDS)
def processing_archive(request: OrgRequest, pk: str) -> HttpResponse:
    item = _get(request, pk)
    item.status = ProcessingActivity.Status.ARCHIVED
    item.save(update_fields=["status", "updated_at"])
    log("rgpd.archivage", request=request, obj=item)
    messages.success(request, _("Traitement archivé."))
    return redirect("privacy:list", org_slug=request.organization.slug)


@org_view(Perm.VIEW_RECORDS)
def processing_export(request: OrgRequest) -> HttpResponse:
    log("rgpd.export", request=request)
    response = HttpResponse(
        services.export_csv(_active(request)), content_type="text/csv; charset=utf-8"
    )
    name = f"registre-rgpd-{request.organization.slug}-{timezone.localdate():%Y%m%d}.csv"
    response["Content-Disposition"] = f'attachment; filename="{name}"'
    return response
