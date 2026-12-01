"""Écriture dans le journal d'audit. Point d'entrée unique : ``log()``."""

from typing import Any

from django.conf import settings
from django.db import models
from django.http import HttpRequest

from .models import AuditLog


def client_ip(request: HttpRequest | None) -> str | None:
    if request is None:
        return None
    if getattr(settings, "AUDIT_TRUST_X_FORWARDED_FOR", False):
        # Derrière Caddy : la dernière adresse ajoutée est celle vue par le proxy.
        forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if forwarded:
            return forwarded.split(",")[-1].strip()
    return request.META.get("REMOTE_ADDR")


def log(
    action: str,
    *,
    request: HttpRequest | None = None,
    actor: Any = None,
    organization: Any = None,
    obj: models.Model | None = None,
    **details: Any,
) -> AuditLog:
    """Enregistre une action sensible. Ne jamais y mettre de secret ni de mot de passe."""
    if actor is None and request is not None:
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            actor = user
    if organization is None and request is not None:
        organization = getattr(request, "organization", None)
    return AuditLog.objects.create(
        action=action,
        actor_id=getattr(actor, "pk", None),
        actor_email=getattr(actor, "email", "") or "",
        organization_id=getattr(organization, "pk", None),
        object_type=obj._meta.label if obj is not None else "",
        object_id=str(obj.pk) if obj is not None else "",
        ip_address=client_ip(request),
        user_agent=(request.META.get("HTTP_USER_AGENT", "")[:255] if request else ""),
        details=details,
    )
