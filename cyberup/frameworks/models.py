"""Référentiels globaux, versionnés et immuables (ADR 0003).

Ils sont chargés depuis content/frameworks/ par ``manage.py load_frameworks``.
Une version publiée ne change jamais : on publie une nouvelle version.
"""

from typing import Any

from django.db import models
from django.utils.translation import gettext_lazy as _

from cyberup.core.models import TimeStampedModel


class AnswerType(models.TextChoices):
    SCALE_0_5 = "scale_0_5", _("Échelle de maturité 0 à 5")
    YES_PARTIAL_NO = "yes_partial_no", _("Oui / Partiellement / Non")
    YES_NO = "yes_no", _("Oui / Non")


ANSWER_CHOICES: dict[str, list[tuple[int, Any]]] = {
    AnswerType.SCALE_0_5: [
        (0, _("0 · Inexistant")),
        (1, _("1 · Initial, informel")),
        (2, _("2 · Partiel, au cas par cas")),
        (3, _("3 · Défini et appliqué")),
        (4, _("4 · Maîtrisé et contrôlé")),
        (5, _("5 · Optimisé, amélioré en continu")),
    ],
    AnswerType.YES_PARTIAL_NO: [(0, _("Non")), (1, _("Partiellement")), (2, _("Oui"))],
    AnswerType.YES_NO: [(0, _("Non")), (1, _("Oui"))],
}


def max_value(answer_type: str) -> int:
    return max(value for value, _label in ANSWER_CHOICES[answer_type])


class Framework(TimeStampedModel):
    class Kind(models.TextChoices):
        MATURITY = "maturity", _("Questionnaire de maturité")
        REGULATION = "regulation", _("Réglementation")

    code = models.SlugField(_("code"), max_length=60)
    version = models.CharField(_("version"), max_length=20)
    name = models.CharField(_("nom"), max_length=200)
    kind = models.CharField(_("type"), max_length=20, choices=Kind)
    description = models.TextField(_("description"), blank=True)
    source = models.CharField(_("source"), max_length=200, blank=True)
    license = models.CharField(_("licence"), max_length=200, blank=True)
    content_hash = models.CharField(max_length=64, editable=False)
    is_published = models.BooleanField(_("publié"), default=True)

    class Meta:
        verbose_name = _("référentiel")
        verbose_name_plural = _("référentiels")
        ordering = ["name", "-version"]
        constraints = [
            models.UniqueConstraint(fields=["code", "version"], name="uniq_framework_version")
        ]

    def __str__(self) -> str:
        return f"{self.name} v{self.version}"


class Requirement(TimeStampedModel):
    framework = models.ForeignKey(Framework, on_delete=models.PROTECT, related_name="requirements")
    ref = models.CharField(_("référence"), max_length=40)
    section = models.CharField(_("thème"), max_length=200)
    text = models.TextField(_("exigence"))
    guidance = models.TextField(_("aide"), blank=True)
    answer_type = models.CharField(_("type de réponse"), max_length=20, choices=AnswerType)
    weight = models.PositiveSmallIntegerField(_("poids"), default=1)
    order = models.PositiveIntegerField(_("ordre"))

    class Meta:
        verbose_name = _("exigence")
        verbose_name_plural = _("exigences")
        ordering = ["framework", "order"]
        constraints = [
            models.UniqueConstraint(fields=["framework", "ref"], name="uniq_requirement_ref")
        ]

    def __str__(self) -> str:
        return f"{self.ref} · {self.text[:60]}"

    @property
    def choices(self) -> list[tuple[int, Any]]:
        return ANSWER_CHOICES[self.answer_type]

    @property
    def max_value(self) -> int:
        return max_value(self.answer_type)
