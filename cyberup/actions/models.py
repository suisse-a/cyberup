"""Plan d'actions UNIQUE : toutes les origines (risque, écart, RGPD) alimentent cette table."""

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from cyberup.core.models import TenantModel


class Action(TenantModel):
    class Priority(models.TextChoices):
        P1 = "p1", _("P1 · Urgent")
        P2 = "p2", _("P2 · Important")
        P3 = "p3", _("P3 · À planifier")

    class Status(models.TextChoices):
        TODO = "todo", _("À faire")
        IN_PROGRESS = "in_progress", _("En cours")
        DONE = "done", _("Fait")
        ABANDONED = "abandoned", _("Abandonné")

    title = models.CharField(_("intitulé"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    priority = models.CharField(_("priorité"), max_length=2, choices=Priority, default=Priority.P2)
    status = models.CharField(_("statut"), max_length=20, choices=Status, default=Status.TODO)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("responsable"),
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
    )
    due_date = models.DateField(_("échéance"), null=True, blank=True)
    completed_at = models.DateTimeField(_("terminée le"), null=True, blank=True)

    class Meta:
        verbose_name = _("action")
        verbose_name_plural = _("actions")
        ordering = ["priority", "due_date", "title"]

    def __str__(self) -> str:
        return self.title

    @property
    def is_open(self) -> bool:
        return self.status in (self.Status.TODO, self.Status.IN_PROGRESS)

    @property
    def is_overdue(self) -> bool:
        return bool(self.is_open and self.due_date and self.due_date < timezone.localdate())


class ActionRisk(TenantModel):
    action = models.ForeignKey(Action, on_delete=models.PROTECT, related_name="risk_links")
    risk = models.ForeignKey("risks.Risk", on_delete=models.PROTECT, related_name="action_links")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["action", "risk"], name="uniq_action_risk")]


class ActionAnswer(TenantModel):
    """Action issue d'un écart de questionnaire."""

    action = models.ForeignKey(Action, on_delete=models.PROTECT, related_name="answer_links")
    answer = models.ForeignKey(
        "assessments.Answer", on_delete=models.PROTECT, related_name="action_links"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["action", "answer"], name="uniq_action_answer")
        ]


class ActionProcessing(TenantModel):
    """Action issue du registre RGPD."""

    action = models.ForeignKey(Action, on_delete=models.PROTECT, related_name="processing_links")
    processing = models.ForeignKey(
        "privacy.ProcessingActivity", on_delete=models.PROTECT, related_name="action_links"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["action", "processing"], name="uniq_action_processing")
        ]
