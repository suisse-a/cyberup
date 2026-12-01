"""Journal d'audit en ajout seul (ADR 0002, SECURITY.md).

Le compte applicatif PostgreSQL n'a pas le droit de modifier ni de supprimer une ligne
(voir la migration 0002). Il n'y a volontairement aucune clé étrangère : une entrée
du journal doit survivre à l'archivage d'un utilisateur ou d'un client, et une clé
étrangère « SET NULL » demanderait un UPDATE.
"""

import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _


class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid7, editable=False)
    occurred_at = models.DateTimeField(_("date"), auto_now_add=True, db_index=True)
    organization_id = models.UUIDField(_("client"), null=True, blank=True, db_index=True)
    actor_id = models.UUIDField(_("acteur"), null=True, blank=True, db_index=True)
    actor_email = models.CharField(_("e-mail de l'acteur"), max_length=254, blank=True)
    action = models.CharField(_("action"), max_length=100, db_index=True)
    object_type = models.CharField(_("type d'objet"), max_length=100, blank=True)
    object_id = models.CharField(_("identifiant de l'objet"), max_length=64, blank=True)
    ip_address = models.GenericIPAddressField(_("adresse IP"), null=True, blank=True)
    user_agent = models.CharField(_("navigateur"), max_length=255, blank=True)
    details = models.JSONField(_("détails"), default=dict, blank=True)

    class Meta:
        verbose_name = _("entrée du journal")
        verbose_name_plural = _("journal d'audit")
        ordering = ["-occurred_at"]

    def __str__(self) -> str:
        return f"{self.occurred_at:%Y-%m-%d %H:%M} {self.action} {self.actor_email}"

    def save(self, *args, **kwargs) -> None:  # type: ignore[no-untyped-def]
        if not self._state.adding:
            raise RuntimeError("Le journal d'audit est en ajout seul.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        raise RuntimeError("Le journal d'audit est en ajout seul.")
