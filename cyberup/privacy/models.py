"""Registre des activités de traitement (RGPD, article 30)."""

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from cyberup.core.models import TenantModel


class ProcessingActivity(TenantModel):
    class Role(models.TextChoices):
        CONTROLLER = "controller", _("Responsable de traitement")
        JOINT = "joint", _("Responsable conjoint")
        PROCESSOR = "processor", _("Sous-traitant")

    class LegalBasis(models.TextChoices):
        CONSENT = "consent", _("Consentement")
        CONTRACT = "contract", _("Exécution d'un contrat")
        LEGAL = "legal", _("Obligation légale")
        VITAL = "vital", _("Intérêts vitaux")
        PUBLIC = "public", _("Mission d'intérêt public")
        LEGITIMATE = "legitimate", _("Intérêt légitime")

    class Dpia(models.TextChoices):
        TO_ASSESS = "to_assess", _("À évaluer")
        REQUIRED = "required", _("Requise")
        NOT_REQUIRED = "not_required", _("Non requise")
        DONE = "done", _("Réalisée")

    class Status(models.TextChoices):
        DRAFT = "draft", _("À compléter")
        ACTIVE = "active", _("À jour")
        ARCHIVED = "archived", _("Archivé")

    name = models.CharField(_("nom du traitement"), max_length=200)
    purpose = models.TextField(_("finalité(s)"))
    role = models.CharField(
        _("rôle de l'entreprise"), max_length=20, choices=Role, default=Role.CONTROLLER
    )
    legal_basis = models.CharField(_("base légale"), max_length=20, choices=LegalBasis)
    data_subjects = models.TextField(_("catégories de personnes concernées"))
    data_categories = models.TextField(_("catégories de données"))
    sensitive_data = models.BooleanField(_("données sensibles (art. 9)"), default=False)
    recipients = models.TextField(_("destinataires"), blank=True)
    transfers_outside_eu = models.BooleanField(_("transferts hors UE"), default=False)
    transfer_safeguards = models.TextField(_("garanties des transferts"), blank=True)
    retention = models.CharField(_("durée de conservation"), max_length=200)
    security_measures = models.TextField(_("mesures de sécurité"), blank=True)
    dpia = models.CharField(_("AIPD"), max_length=20, choices=Dpia, default=Dpia.TO_ASSESS)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("référent"),
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
    )
    status = models.CharField(_("statut"), max_length=20, choices=Status, default=Status.DRAFT)

    class Meta:
        verbose_name = _("traitement")
        verbose_name_plural = _("traitements")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
