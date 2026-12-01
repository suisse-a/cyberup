from typing import Any

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from cyberup.audit.services import log

from .models import Acknowledgment, Policy, PolicyTemplate, PolicyVersion


@transaction.atomic
def create_from_template(
    *, membership: Any, template: PolicyTemplate | None, title: str = "", request: Any = None
) -> Policy:
    org = membership.organization
    policy = Policy.objects.create(
        organization=org,
        title=template.title if template else title,
        category=template.category if template else "",
        template=template,
        created_by=membership.user,
    )
    PolicyVersion.objects.create(
        organization=org,
        policy=policy,
        number=1,
        body=template.body if template else "",
        created_by=membership.user,
    )
    log("politique.creation", request=request, obj=policy)
    return policy


@transaction.atomic
def update_draft(*, version: PolicyVersion, body: str, request: Any = None) -> None:
    if not version.is_editable:
        raise PermissionDenied
    version.body = body
    version.save(update_fields=["body", "updated_at"])
    log("politique.modification", request=request, obj=version)


@transaction.atomic
def new_version(*, membership: Any, policy: Policy, request: Any = None) -> PolicyVersion:
    versions = PolicyVersion.objects.for_org(policy.organization).filter(policy=policy)
    if versions.filter(status__in=["draft", "approved"]).exists():
        raise PermissionDenied
    latest = versions.order_by("-number").first()
    version = PolicyVersion.objects.create(
        organization=policy.organization,
        policy=policy,
        number=(latest.number + 1) if latest else 1,
        body=latest.body if latest else "",
        created_by=membership.user,
    )
    log("politique.nouvelle_version", request=request, obj=version)
    return version


@transaction.atomic
def approve(*, membership: Any, version: PolicyVersion, request: Any = None) -> None:
    if version.status != PolicyVersion.Status.DRAFT:
        raise PermissionDenied
    version.status = PolicyVersion.Status.APPROVED
    version.approved_by = membership.user
    version.approved_at = timezone.now()
    version.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
    log("politique.approbation", request=request, obj=version)


@transaction.atomic
def publish(*, version: PolicyVersion, request: Any = None) -> None:
    if version.status != PolicyVersion.Status.APPROVED:
        raise PermissionDenied
    PolicyVersion.objects.for_org(version.organization).filter(
        policy=version.policy, status=PolicyVersion.Status.PUBLISHED
    ).update(status=PolicyVersion.Status.SUPERSEDED)
    version.status = PolicyVersion.Status.PUBLISHED
    version.published_at = timezone.now()
    version.save(update_fields=["status", "published_at", "updated_at"])
    log("politique.publication", request=request, obj=version)


@transaction.atomic
def acknowledge(*, membership: Any, version: PolicyVersion, request: Any = None) -> None:
    if version.status != PolicyVersion.Status.PUBLISHED:
        raise PermissionDenied
    _ack, created = Acknowledgment.objects.get_or_create(
        organization=version.organization, version=version, user=membership.user
    )
    if created:
        log("politique.prise_de_connaissance", request=request, obj=version)
