"""Politiques : modèles globaux, politiques par client, versions immuables, lectures."""

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from cyberup.core.models import TenantModel, TimeStampedModel


class PolicyTemplate(TimeStampedModel):
    """Modèle CyberUp (global), chargé depuis content/policy_templates/."""

    code = models.SlugField(_("code"), max_length=60)
    version = models.CharField(_("version"), max_length=20)
    title = models.CharField(_("titre"), max_length=200)
    category = models.CharField(_("catégorie"), max_length=100)
    body = models.TextField(_("contenu (Markdown)"))
    content_hash = models.CharField(max_length=64, editable=False)

    class Meta:
        verbose_name = _("modèle de politique")
        verbose_name_plural = _("modèles de politiques")
        ordering = ["title"]
        constraints = [
            models.UniqueConstraint(fields=["code", "version"], name="uniq_policy_template")
        ]

    def __str__(self) -> str:
        return f"{self.title} v{self.version}"


class Policy(TenantModel):
    title = models.CharField(_("titre"), max_length=200)
    category = models.CharField(_("catégorie"), max_length=100, blank=True)
    template = models.ForeignKey(
        PolicyTemplate, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    is_archived = models.BooleanField(_("archivée"), default=False)

    class Meta:
        verbose_name = _("politique")
        verbose_name_plural = _("politiques")
        ordering = ["title"]

    def __str__(self) -> str:
        return self.title


class PolicyVersion(TenantModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Brouillon")
        APPROVED = "approved", _("Approuvée")
        PUBLISHED = "published", _("Publiée")
        SUPERSEDED = "superseded", _("Remplacée")

    policy = models.ForeignKey(Policy, on_delete=models.PROTECT, related_name="versions")
    number = models.PositiveIntegerField(_("version"))
    body = models.TextField(_("contenu (Markdown)"))
    status = models.CharField(_("statut"), max_length=20, choices=Status, default=Status.DRAFT)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    approved_at = models.DateTimeField(_("approuvée le"), null=True, blank=True)
    published_at = models.DateTimeField(_("publiée le"), null=True, blank=True)

    class Meta:
        verbose_name = _("version de politique")
        verbose_name_plural = _("versions de politiques")
        ordering = ["policy", "-number"]
        constraints = [
            models.UniqueConstraint(fields=["policy", "number"], name="uniq_policy_version"),
            # Une seule version publiée à la fois, un seul brouillon à la fois.
            models.UniqueConstraint(
                fields=["policy"], condition=Q(status="published"), name="one_published_version"
            ),
            models.UniqueConstraint(
                fields=["policy"],
                condition=Q(status__in=["draft", "approved"]),
                name="one_pending_version",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.policy} v{self.number}"

    @property
    def is_editable(self) -> bool:
        return self.status == self.Status.DRAFT


class Acknowledgment(TenantModel):
    version = models.ForeignKey(
        PolicyVersion, on_delete=models.PROTECT, related_name="acknowledgments"
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    acknowledged_at = models.DateTimeField(_("prise de connaissance le"), auto_now_add=True)

    class Meta:
        verbose_name = _("prise de connaissance")
        verbose_name_plural = _("prises de connaissance")
        constraints = [models.UniqueConstraint(fields=["version", "user"], name="uniq_ack")]
