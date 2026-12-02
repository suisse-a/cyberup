import hashlib
from datetime import date
from typing import Any

from django.core.files.base import ContentFile
from django.db import transaction
from django.template.loader import render_to_string
from django.utils import timezone
from weasyprint import HTML
from weasyprint.urls import URLFetcher, URLFetchingError

from cyberup.actions.models import Action
from cyberup.audit.services import log
from cyberup.privacy.models import ProcessingActivity
from cyberup.risks.models import Risk

from .indicators import LIVE_RISK, compute, month_start
from .models import IndicatorSnapshot, Report


class NoNetworkFetcher(URLFetcher):
    """Le rapport ne charge AUCUNE ressource : ni réseau, ni fichier local (anti-SSRF / LFI).

    Tout le style est en ligne dans le gabarit.
    """

    def fetch(self, url: str, headers: Any = None) -> Any:
        raise URLFetchingError(f"Ressource externe refusée : {url[:80]}")


def take_snapshot(org: Any, today: date | None = None) -> IndicatorSnapshot:
    """Relevé du mois en cours. Idempotent : relancé le même mois, il est mis à jour."""
    today = today or timezone.localdate()
    snapshot, _created = IndicatorSnapshot.objects.update_or_create(
        organization=org, period=month_start(today), defaults={"data": compute(org, today)}
    )
    return snapshot


def report_context(org: Any) -> dict[str, Any]:
    today = timezone.localdate()
    risks = sorted(
        Risk.objects.for_org(org).filter(status__in=LIVE_RISK),
        key=lambda r: (-(r.residual_level or r.level or 0), r.title),
    )
    return {
        "org": org,
        "today": today,
        "indicators": compute(org, today),
        "history": list(IndicatorSnapshot.objects.for_org(org).order_by("-period")[:12]),
        "risks": risks[:20],
        "actions": Action.objects.for_org(org)
        .filter(status__in=(Action.Status.TODO, Action.Status.IN_PROGRESS))
        .order_by("priority", "due_date")[:30],
        "processings": ProcessingActivity.objects.for_org(org).exclude(
            status=ProcessingActivity.Status.ARCHIVED
        ),
    }


def render_pdf(context: dict[str, Any]) -> bytes:
    html = render_to_string("reporting/report_pdf.html", context)
    return HTML(string=html, url_fetcher=NoNetworkFetcher()).write_pdf()  # type: ignore[no-any-return]


@transaction.atomic
def generate_report(*, membership: Any, request: Any = None) -> Report:
    org = membership.organization
    context = report_context(org)
    pdf = render_pdf(context)
    report = Report(
        organization=org,
        title=f"Rapport cybersécurité {org.name} du {context['today']:%d/%m/%Y}",
        size=len(pdf),
        sha256=hashlib.sha256(pdf).hexdigest(),
        created_by=membership.user,
    )
    report.file.save("rapport.pdf", ContentFile(pdf), save=False)
    report.save()
    log("rapport.generation", request=request, obj=report, sha256=report.sha256)
    return report
