"""Registre des risques, grille 4×4 (vraisemblance × gravité, ADR 0003)."""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from cyberup.core.models import TenantModel

SCALE = [MinValueValidator(1), MaxValueValidator(4)]

LIKELIHOOD_CHOICES = [
    (1, _("1 · Peu vraisemblable")),
    (2, _("2 · Vraisemblable")),
    (3, _("3 · Très vraisemblable")),
    (4, _("4 · Quasi certain")),
]
IMPACT_CHOICES = [
    (1, _("1 · Mineure")),
    (2, _("2 · Significative")),
    (3, _("3 · Grave")),
    (4, _("4 · Critique")),
]
LEVEL_LABELS = {1: _("Faible"), 2: _("Modéré"), 3: _("Élevé"), 4: _("Critique")}


def level(likelihood: int | None, impact: int | None) -> int | None:
    """Niveau 1 à 4 à partir du produit vraisemblance × gravité (1 à 16)."""
    if not likelihood or not impact:
        return None
    score = likelihood * impact
    if score <= 2:
        return 1
    if score <= 4:
        return 2
    if score <= 8:
        return 3
    return 4


class Risk(TenantModel):
    class Category(models.TextChoices):
        CYBER = "cyber", _("Cybersécurité (SI)")
        OT = "ot", _("Systèmes industriels (OT)")
        DONNEES = "donnees", _("Données personnelles")
        TIERS = "tiers", _("Fournisseurs et tiers")
        HUMAIN = "humain", _("Humain et organisation")
        CONFORMITE = "conformite", _("Conformité")

    class Treatment(models.TextChoices):
        REDUCE = "reduce", _("Réduire")
        ACCEPT = "accept", _("Accepter")
        TRANSFER = "transfer", _("Transférer")
        AVOID = "avoid", _("Éviter")

    class Status(models.TextChoices):
        OPEN = "open", _("Ouvert")
        TREATED = "treated", _("En traitement")
        ACCEPTED = "accepted", _("Accepté")
        CLOSED = "closed", _("Clos")
        ARCHIVED = "archived", _("Archivé")

    title = models.CharField(_("intitulé"), max_length=200)
    description = models.TextField(_("description"), blank=True)
    category = models.CharField(_("catégorie"), max_length=20, choices=Category)
    threat = models.CharField(_("menace / source de risque"), max_length=200, blank=True)
    scope = models.CharField(_("périmètre concerné"), max_length=200, blank=True)
    likelihood = models.PositiveSmallIntegerField(
        _("vraisemblance"), choices=LIKELIHOOD_CHOICES, validators=SCALE
    )
    impact = models.PositiveSmallIntegerField(
        _("gravité"), choices=IMPACT_CHOICES, validators=SCALE
    )
    treatment = models.CharField(
        _("traitement"), max_length=20, choices=Treatment, default=Treatment.REDUCE
    )
    residual_likelihood = models.PositiveSmallIntegerField(
        _("vraisemblance résiduelle"),
        choices=LIKELIHOOD_CHOICES,
        validators=SCALE,
        null=True,
        blank=True,
    )
    residual_impact = models.PositiveSmallIntegerField(
        _("gravité résiduelle"), choices=IMPACT_CHOICES, validators=SCALE, null=True, blank=True
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("propriétaire"),
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
    )
    status = models.CharField(_("statut"), max_length=20, choices=Status, default=Status.OPEN)
    review_date = models.DateField(_("prochaine revue"), null=True, blank=True)
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("accepté par"),
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
    )
    accepted_at = models.DateTimeField(_("accepté le"), null=True, blank=True)

    class Meta:
        verbose_name = _("risque")
        verbose_name_plural = _("risques")
        ordering = ["-likelihood", "-impact", "title"]

    def __str__(self) -> str:
        return self.title

    @property
    def score(self) -> int:
        return self.likelihood * self.impact

    @property
    def level(self) -> int | None:
        return level(self.likelihood, self.impact)

    @property
    def residual_level(self) -> int | None:
        return level(self.residual_likelihood, self.residual_impact)

    @property
    def level_label(self) -> str:
        return str(LEVEL_LABELS.get(self.level or 0, ""))

    @property
    def residual_level_label(self) -> str:
        return str(LEVEL_LABELS.get(self.residual_level or 0, ""))
