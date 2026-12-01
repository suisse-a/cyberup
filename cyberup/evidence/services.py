import hashlib
from typing import Any

from django.core.files.uploadedfile import UploadedFile
from django.db import transaction

from cyberup.audit.services import log

from .models import Evidence, EvidenceLink
from .validation import validate_upload


def _sha256(upload: UploadedFile) -> str:
    digest = hashlib.sha256()
    for chunk in upload.chunks():
        digest.update(chunk)
    upload.seek(0)
    return digest.hexdigest()


@transaction.atomic
def add_evidence(
    *,
    membership: Any,
    upload: UploadedFile,
    title: str,
    description: str = "",
    valid_until: Any = None,
    link: dict[str, Any] | None = None,
    request: Any = None,
) -> Evidence:
    content_type = validate_upload(upload)
    org = membership.organization
    evidence = Evidence(
        organization=org,
        title=title,
        description=description,
        valid_until=valid_until,
        original_name=(upload.name or "fichier")[:255],
        content_type=content_type,
        size=upload.size or 0,
        sha256=_sha256(upload),
        created_by=membership.user,
    )
    evidence.file.save(upload.name or "fichier", upload, save=False)
    evidence.save()
    if link:
        EvidenceLink.objects.create(organization=org, evidence=evidence, **link)
    log("preuve.depot", request=request, obj=evidence, sha256=evidence.sha256)
    return evidence


@transaction.atomic
def archive_evidence(*, evidence: Evidence, request: Any = None) -> None:
    evidence.status = Evidence.Status.ARCHIVED
    evidence.save(update_fields=["status", "updated_at"])
    log("preuve.archivage", request=request, obj=evidence)
