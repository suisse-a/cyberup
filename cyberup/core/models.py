"""Modèles abstraits communs (ADR 0003).

Le modèle « par client » (TenantModel, avec organization + RLS) arrive en phase 2,
une fois le modèle Organization créé.
"""

import uuid

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class TimeStampedModel(models.Model):
    """Identifiant UUIDv7 (non devinable, trié par date) et horodatages."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    created_at = models.DateTimeField(_("créé le"), auto_now_add=True)
    updated_at = models.DateTimeField(_("modifié le"), auto_now=True)

    class Meta:
        abstract = True


class BaseModel(TimeStampedModel):
    """Modèle de base de toutes les données métier : ajoute l'auteur."""

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("créé par"),
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
    )

    class Meta:
        abstract = True
