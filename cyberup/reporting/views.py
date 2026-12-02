from django.contrib import messages
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from cyberup.audit.services import log
from cyberup.core.decorators import OrgRequest, org_view
from cyberup.core.permissions import Perm

from . import services
from .models import Report


@org_view(Perm.EXPORT_REPORT)
def report_list(request: OrgRequest) -> HttpResponse:
    return render(
        request,
        "reporting/report_list.html",
        {"reports": Report.objects.for_org(request.organization)},
    )


@require_POST
@org_view(Perm.EXPORT_REPORT)
def report_create(request: OrgRequest) -> HttpResponse:
    services.generate_report(membership=request.membership, request=request)
    messages.success(request, _("Rapport généré."))
    return redirect("reporting:list", org_slug=request.organization.slug)


@org_view(Perm.EXPORT_REPORT)
def report_download(request: OrgRequest, pk: str) -> FileResponse:
    report = get_object_or_404(Report.objects.for_org(request.organization), pk=pk)
    log("rapport.telechargement", request=request, obj=report)
    name = f"rapport-{request.organization.slug}-{report.created_at:%Y%m%d-%H%M}.pdf"
    response = FileResponse(report.file.open("rb"), as_attachment=True, filename=name)
    response["Content-Type"] = "application/pdf"
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response
