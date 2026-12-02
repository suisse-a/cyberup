"""Indicateurs mensuels figés et rapports PDF archivés."""

import uuid
from typing import Any

from django.db import models
from django.utils.translation import gettext_lazy as _

from cyberup.core.models import TenantModel


class IndicatorSnapshot(TenantModel):
    """Photo mensuelle des indicateurs, pour suivre l'évolution dans le temps."""

    period = models.DateField(_("mois"))  # toujours le 1er du mois
    data = models.JSONField(_("indicateurs"))

    class Meta:
        verbose_name = _("relevé d'indicateurs")
        verbose_name_plural = _("relevés d'indicateurs")
        ordering = ["-period"]
        constraints = [
            models.UniqueConstraint(fields=["organization", "period"], name="uniq_snapshot_period")
        ]

    def __str__(self) -> str:
        return f"{self.organization_id} {self.period:%Y-%m}"


def report_path(instance: Any, filename: str) -> str:
    return f"{instance.organization_id}/rapports/{uuid.uuid7()}.pdf"


class Report(TenantModel):
    title = models.CharField(_("titre"), max_length=200)
    file = models.FileField(_("fichier"), upload_to=report_path, max_length=255)
    size = models.PositiveBigIntegerField(_("taille (octets)"))
    sha256 = models.CharField(_("empreinte SHA-256"), max_length=64)

    class Meta:
        verbose_name = _("rapport")
        verbose_name_plural = _("rapports")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title
