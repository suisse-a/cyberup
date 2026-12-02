"""Calcul des indicateurs d'un client. Lecture seule, valeurs sérialisables en JSON."""

from datetime import date, timedelta
from typing import Any

from django.utils import timezone

from cyberup.actions.models import Action
from cyberup.assessments.models import Assessment
from cyberup.evidence.models import Evidence
from cyberup.frameworks.models import Framework
from cyberup.organizations.models import Membership
from cyberup.policies.models import Acknowledgment, PolicyVersion
from cyberup.privacy.models import ProcessingActivity
from cyberup.risks.models import Risk

LIVE_RISK = (Risk.Status.OPEN, Risk.Status.TREATED)


def _latest_score(org: Any, kind: str) -> dict[str, Any] | None:
    assessment = (
        Assessment.objects.for_org(org)
        .filter(status=Assessment.Status.VALIDATED, framework__kind=kind, score__isnull=False)
        .select_related("framework")
        .order_by("-validated_at")
        .first()
    )
    if assessment is None:
        return None
    return {
        "score": float(assessment.score or 0),
        "framework": assessment.framework.name,
        "date": assessment.validated_at.date().isoformat() if assessment.validated_at else None,
    }


def _percent(part: int, total: int) -> int | None:
    return round(100 * part / total) if total else None


def compute(org: Any, today: date | None = None) -> dict[str, Any]:
    today = today or timezone.localdate()

    risks = list(Risk.objects.for_org(org).filter(status__in=LIVE_RISK))
    by_level = {str(n): 0 for n in range(1, 5)}
    for risk in risks:
        current = risk.residual_level or risk.level
        if current:
            by_level[str(current)] += 1

    actions = Action.objects.for_org(org).exclude(status=Action.Status.ABANDONED)
    open_actions = actions.filter(status__in=(Action.Status.TODO, Action.Status.IN_PROGRESS))
    done = actions.filter(status=Action.Status.DONE).count()
    total_actions = actions.count()

    published = list(
        PolicyVersion.objects.for_org(org).filter(
            status=PolicyVersion.Status.PUBLISHED, policy__is_archived=False
        )
    )
    members = Membership.objects.filter(organization=org, is_active=True).count()
    acks = Acknowledgment.objects.for_org(org).filter(version__in=published).count()

    processings = ProcessingActivity.objects.for_org(org).exclude(
        status=ProcessingActivity.Status.ARCHIVED
    )
    evidences = Evidence.objects.for_org(org).filter(status=Evidence.Status.ACTIVE)

    return {
        "maturity": _latest_score(org, Framework.Kind.MATURITY),
        "regulation": _latest_score(org, Framework.Kind.REGULATION),
        "risks": {
            "live": len(risks),
            "by_level": by_level,
            "high": by_level["3"] + by_level["4"],
            "review_overdue": sum(1 for r in risks if r.review_date and r.review_date < today),
        },
        "actions": {
            "open": open_actions.count(),
            "overdue": open_actions.filter(due_date__lt=today).count(),
            "done": done,
            "completion": _percent(done, total_actions),
        },
        "policies": {
            "published": len(published),
            "ack_rate": _percent(acks, len(published) * members),
        },
        "privacy": {
            "processings": processings.count(),
            "to_complete": processings.filter(status=ProcessingActivity.Status.DRAFT).count(),
            "dpia_pending": processings.filter(dpia=ProcessingActivity.Dpia.REQUIRED).count(),
        },
        "evidence": {
            "active": evidences.count(),
            "expired": evidences.filter(valid_until__lt=today).count(),
            "expiring": evidences.filter(
                valid_until__gte=today, valid_until__lte=today + timedelta(days=30)
            ).count(),
        },
    }


def month_start(day: date) -> date:
    return day.replace(day=1)
