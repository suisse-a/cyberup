from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from cyberup.core.models import TenantModel
from cyberup.frameworks.models import Framework, Requirement


class Assessment(TenantModel):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", _("En cours")
        VALIDATED = "validated", _("Validée")
        ARCHIVED = "archived", _("Archivée")

    framework = models.ForeignKey(
        Framework, verbose_name=_("référentiel"), on_delete=models.PROTECT, related_name="+"
    )
    title = models.CharField(_("titre"), max_length=200)
    status = models.CharField(
        _("statut"), max_length=20, choices=Status, default=Status.IN_PROGRESS
    )
    score = models.DecimalField(
        _("score figé (%)"), max_digits=5, decimal_places=1, null=True, blank=True
    )
    validated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("validée par"),
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
    )
    validated_at = models.DateTimeField(_("validée le"), null=True, blank=True)

    class Meta:
        verbose_name = _("évaluation")
        verbose_name_plural = _("évaluations")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title

    @property
    def is_editable(self) -> bool:
        return self.status == self.Status.IN_PROGRESS


class Answer(TenantModel):
    assessment = models.ForeignKey(Assessment, on_delete=models.PROTECT, related_name="answers")
    requirement = models.ForeignKey(Requirement, on_delete=models.PROTECT, related_name="+")
    # Valeur sur l'échelle de l'exigence ; vide = non applicable.
    value = models.PositiveSmallIntegerField(_("réponse"), null=True, blank=True)
    not_applicable = models.BooleanField(_("non applicable"), default=False)
    comment = models.TextField(_("commentaire"), blank=True)
    answered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+"
    )
    answered_at = models.DateTimeField(_("répondu le"), null=True, blank=True)

    class Meta:
        verbose_name = _("réponse")
        verbose_name_plural = _("réponses")
        constraints = [
            models.UniqueConstraint(fields=["assessment", "requirement"], name="uniq_answer")
        ]

    def __str__(self) -> str:
        return f"{self.requirement.ref} = {self.value}"

    @property
    def ratio(self) -> Decimal | None:
        if self.not_applicable or self.value is None:
            return None
        return Decimal(self.value) / Decimal(self.requirement.max_value)

    @property
    def is_gap(self) -> bool:
        """Écart : réponse inférieure à 60 % du maximum (ex. < 3 sur 5)."""
        return self.ratio is not None and self.ratio < Decimal("0.6")
