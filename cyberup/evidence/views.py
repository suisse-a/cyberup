from typing import Any

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from cyberup.actions.models import Action
from cyberup.assessments.models import Answer
from cyberup.audit.services import log
from cyberup.core.decorators import OrgRequest, org_view
from cyberup.core.permissions import Perm, has_perm
from cyberup.risks.models import Risk

from . import services
from .forms import EvidenceForm
from .models import Evidence, EvidenceLink

LINK_PARAMS = {"ecart": ("answer", Answer), "action": ("action", Action), "risque": ("risk", Risk)}


def _get(request: OrgRequest, pk: str) -> Evidence:
    return get_object_or_404(Evidence.objects.for_org(request.organization), pk=pk)


def _link_target(request: OrgRequest) -> tuple[str, dict[str, Any]] | tuple[None, None]:
    params = request.GET if request.method == "GET" else request.POST
    for param, (field, model) in LINK_PARAMS.items():
        if params.get(param):
            try:
                obj = get_object_or_404(
                    model.objects.for_org(request.organization), pk=params[param]
                )
            except (ValueError, ValidationError) as error:
                raise Http404 from error
            return param, {field: obj}
    return None, None


@org_view(Perm.VIEW_RECORDS)
def evidence_list(request: OrgRequest) -> HttpResponse:
    org = request.organization
    evidences = Evidence.objects.for_org(org).exclude(status=Evidence.Status.ARCHIVED)
    links: dict[Any, list[EvidenceLink]] = {}
    for link in EvidenceLink.objects.for_org(org).select_related(
        "answer__requirement", "action", "risk"
    ):
        links.setdefault(link.evidence_id, []).append(link)
    return render(
        request,
        "evidence/evidence_list.html",
        {
            "rows": [(e, links.get(e.pk, [])) for e in evidences],
            "can_edit": has_perm(request.membership, Perm.EDIT_RECORDS),
        },
    )


@org_view(Perm.EDIT_RECORDS)
def evidence_upload(request: OrgRequest) -> HttpResponse:
    link_param, link = _link_target(request)
    form = EvidenceForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.add_evidence(
                membership=request.membership,
                upload=form.cleaned_data["file"],
                title=form.cleaned_data["title"],
                description=form.cleaned_data["description"],
                valid_until=form.cleaned_data["valid_until"],
                link=link,
                request=request,
            )
        except ValidationError as error:
            form.add_error("file", error)
        else:
            messages.success(request, _("Preuve déposée."))
            return redirect("evidence:list", org_slug=request.organization.slug)
    target = next(iter(link.values())) if link else None
    return render(
        request,
        "evidence/evidence_form.html",
        {"form": form, "target": target, "link_param": link_param},
    )


@org_view(Perm.VIEW_RECORDS)
def evidence_download(request: OrgRequest, pk: str) -> FileResponse:
    evidence = _get(request, pk)
    log("preuve.telechargement", request=request, obj=evidence)
    response = FileResponse(
        evidence.file.open("rb"), as_attachment=True, filename=evidence.original_name
    )
    # Toujours en téléchargement, jamais interprété par le navigateur.
    response["Content-Type"] = "application/octet-stream"
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response


@require_POST
@org_view(Perm.EDIT_RECORDS)
def evidence_archive(request: OrgRequest, pk: str) -> HttpResponse:
    services.archive_evidence(evidence=_get(request, pk), request=request)
    messages.success(request, _("Preuve archivée."))
    return redirect("evidence:list", org_slug=request.organization.slug)
