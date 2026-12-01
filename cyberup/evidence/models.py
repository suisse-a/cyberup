"""Preuves : fichiers déposés, immuables, avec empreinte SHA-256 (ADR 0003)."""

import uuid
from pathlib import PurePath
from typing import Any

from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from cyberup.core.models import TenantModel


def evidence_path(instance: Any, filename: str) -> str:
    """Clé de stockage : rangée par client, sans le nom d'origine (non devinable)."""
    ext = PurePath(filename).suffix.lower()[:10]
    return f"{instance.organization_id}/preuves/{uuid.uuid7()}{ext}"


class Evidence(TenantModel):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        ARCHIVED = "archived", _("Archivée")

    title = models.CharField(_("intitulé"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    file = models.FileField(_("fichier"), upload_to=evidence_path, max_length=255)
    original_name = models.CharField(_("nom d'origine"), max_length=255)
    content_type = models.CharField(_("type"), max_length=100)
    size = models.PositiveBigIntegerField(_("taille (octets)"))
    sha256 = models.CharField(_("empreinte SHA-256"), max_length=64)
    valid_until = models.DateField(_("valable jusqu'au"), null=True, blank=True)
    status = models.CharField(_("statut"), max_length=20, choices=Status, default=Status.ACTIVE)

    class Meta:
        verbose_name = _("preuve")
        verbose_name_plural = _("preuves")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title


class EvidenceLink(TenantModel):
    """Rattache une preuve à UNE réponse, action ou risque."""

    evidence = models.ForeignKey(Evidence, on_delete=models.PROTECT, related_name="links")
    answer = models.ForeignKey(
        "assessments.Answer", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    action = models.ForeignKey(
        "actions.Action", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    risk = models.ForeignKey(
        "risks.Risk", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(answer__isnull=False, action__isnull=True, risk__isnull=True)
                    | Q(answer__isnull=True, action__isnull=False, risk__isnull=True)
                    | Q(answer__isnull=True, action__isnull=True, risk__isnull=False)
                ),
                name="evidence_link_exactly_one_target",
            )
        ]

    @property
    def target(self) -> Any:
        return self.answer or self.action or self.risk
