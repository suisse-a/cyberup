"""Modèles abstraits communs (ADR 0002 et 0003)."""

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


class TenantQuerySet(models.QuerySet):
    def for_org(self, organization: models.Model) -> TenantQuerySet:
        return self.filter(organization=organization)


class TenantModel(BaseModel):
    """Toute donnée métier d'un client.

    Règles : 1) toujours filtrer avec ``.for_org(request.organization)`` dans les vues ;
    2) la migration qui crée la table doit appeler ``core.rls.enable_tenant_rls``.
    """

    organization = models.ForeignKey(
        "organizations.Organization",
        verbose_name=_("client"),
        on_delete=models.PROTECT,
        related_name="+",
    )

    objects = TenantQuerySet.as_manager()

    class Meta:
        abstract = True
