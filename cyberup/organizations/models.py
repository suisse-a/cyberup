import hashlib

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from cyberup.core.models import TenantModel, TimeStampedModel
from cyberup.core.permissions import Role


class Organization(TimeStampedModel):
    class Sector(models.TextChoices):
        AERONAUTIQUE = "aeronautique", _("Aéronautique et spatial")
        INDUSTRIE = "industrie", _("Industrie")
        SERVICES = "services", _("Services")
        COMMERCE = "commerce", _("Commerce")
        SANTE = "sante", _("Santé")
        PUBLIC = "public", _("Secteur public")
        AUTRE = "autre", _("Autre")

    class Headcount(models.TextChoices):
        H_1_9 = "1-9", _("1 à 9 salariés")
        H_10_49 = "10-49", _("10 à 49 salariés")
        H_50_249 = "50-249", _("50 à 249 salariés")
        H_250_PLUS = "250+", _("250 salariés et plus")

    class Nis2Status(models.TextChoices):
        A_DETERMINER = "a_determiner", _("À déterminer")
        ESSENTIELLE = "essentielle", _("Entité essentielle")
        IMPORTANTE = "importante", _("Entité importante")
        NON_CONCERNEE = "non_concernee", _("Non concernée")

    name = models.CharField(_("raison sociale"), max_length=200)
    slug = models.SlugField(_("identifiant d'URL"), max_length=60, unique=True)
    siret = models.CharField(_("SIRET"), max_length=14, blank=True)
    sector = models.CharField(_("secteur"), max_length=20, choices=Sector, default=Sector.INDUSTRIE)
    headcount = models.CharField(
        _("effectif"), max_length=10, choices=Headcount, default=Headcount.H_10_49
    )
    nis2_status = models.CharField(
        _("statut NIS2"), max_length=20, choices=Nis2Status, default=Nis2Status.A_DETERMINER
    )
    contract_start = models.DateField(_("début du contrat"), null=True, blank=True)
    contract_end = models.DateField(_("fin du contrat"), null=True, blank=True)
    is_active = models.BooleanField(_("actif"), default=True)

    class Meta:
        verbose_name = _("client")
        verbose_name_plural = _("clients")
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Membership(TimeStampedModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name=_("utilisateur"),
        on_delete=models.PROTECT,
        related_name="memberships",
    )
    organization = models.ForeignKey(
        Organization,
        verbose_name=_("client"),
        on_delete=models.PROTECT,
        related_name="memberships",
    )
    role = models.CharField(_("rôle"), max_length=20, choices=Role)
    is_active = models.BooleanField(_("actif"), default=True)

    class Meta:
        verbose_name = _("membre")
        verbose_name_plural = _("membres")
        constraints = [
            models.UniqueConstraint(fields=["user", "organization"], name="uniq_membership"),
        ]

    def __str__(self) -> str:
        return f"{self.user} · {self.organization} ({self.get_role_display()})"


class Invitation(TenantModel):
    email = models.EmailField(_("adresse e-mail"))
    role = models.CharField(_("rôle"), max_length=20, choices=Role)
    # Seule l'empreinte du jeton est stockée : une fuite de la base ne donne aucun lien valide.
    token_hash = models.CharField(max_length=64, unique=True, editable=False)
    expires_at = models.DateTimeField(_("expire le"))
    accepted_at = models.DateTimeField(_("acceptée le"), null=True, blank=True)
    revoked_at = models.DateTimeField(_("révoquée le"), null=True, blank=True)

    class Meta:
        verbose_name = _("invitation")
        verbose_name_plural = _("invitations")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.email} → {self.organization}"

    @staticmethod
    def hash_token(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    @property
    def is_usable(self) -> bool:
        return (
            self.accepted_at is None
            and self.revoked_at is None
            and self.expires_at > timezone.now()
        )
