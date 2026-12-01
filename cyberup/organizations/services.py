"""Logique métier : clients, membres, invitations. Toute action est journalisée."""

import secrets
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext as _

from cyberup.audit.services import log
from cyberup.core.permissions import (
    Role,
    can_assign_role,
    can_manage_member,
    is_platform_consultant,
)
from cyberup.core.tenancy import set_db_context_for_user, system_context

from .models import Invitation, Membership, Organization


def _unique_slug(name: str) -> str:
    base = slugify(name)[:50] or "client"
    slug, n = base, 2
    with system_context():
        while Organization.objects.filter(slug=slug).exists():
            slug, n = f"{base}-{n}", n + 1
    return slug


@transaction.atomic
def create_organization(*, creator: Any, request: Any = None, **fields: Any) -> Organization:
    """Le consultant crée un client et en devient membre « consultant »."""
    if not is_platform_consultant(creator):
        raise PermissionDenied
    fields.setdefault("slug", _unique_slug(fields["name"]))
    with system_context():
        org = Organization.objects.create(**fields)
        Membership.objects.create(user=creator, organization=org, role=Role.CONSULTANT)
    set_db_context_for_user(creator)
    log("client.creation", request=request, actor=creator, organization=org, obj=org)
    return org


@transaction.atomic
def invite(
    *, actor_membership: Membership, email: str, role: str, request: Any = None
) -> tuple[Invitation, str]:
    """Crée une invitation et envoie le lien. Retourne l'invitation et le jeton en clair."""
    if not can_assign_role(actor_membership, role):
        raise PermissionDenied
    org = actor_membership.organization
    email = email.strip().lower()
    if Membership.objects.filter(organization=org, user__email=email, is_active=True).exists():
        raise ValidationError(_("Cette personne est déjà membre."))
    token = secrets.token_urlsafe(32)
    invitation = Invitation.objects.create(
        organization=org,
        email=email,
        role=role,
        token_hash=Invitation.hash_token(token),
        expires_at=timezone.now() + timedelta(days=settings.INVITATION_VALIDITY_DAYS),
        created_by=actor_membership.user,
    )
    url = f"{settings.SITE_URL.rstrip('/')}/invitation/{token}/"
    context = {"organization": org, "url": url, "role": invitation.get_role_display()}
    send_mail(
        subject=_("[CyberUp] Invitation à rejoindre l'espace %(org)s") % {"org": org.name},
        message=render_to_string("organizations/email/invitation.txt", context),
        from_email=None,
        recipient_list=[email],
    )
    log("membre.invitation", request=request, obj=invitation, email=email, role=role)
    return invitation, token


def find_invitation(token: str) -> Invitation | None:
    """Recherche système : la personne invitée n'est pas encore membre du client."""
    with system_context():
        invitation = (
            Invitation.objects.select_related("organization")
            .filter(token_hash=Invitation.hash_token(token))
            .first()
        )
    if invitation is None or not invitation.is_usable:
        return None
    return invitation


@transaction.atomic
def accept_invitation(
    invitation: Invitation,
    *,
    user: Any = None,
    full_name: str = "",
    password: str | None = None,
    request: Any = None,
) -> Any:
    """Accepte une invitation : crée le compte si besoin, puis l'appartenance."""
    user_model = get_user_model()
    with system_context():
        if user is None:
            user = user_model.objects.create_user(invitation.email, password, full_name=full_name)
        elif user.email.lower() != invitation.email:
            raise PermissionDenied
        membership, created = Membership.objects.get_or_create(
            user=user,
            organization=invitation.organization,
            defaults={"role": invitation.role},
        )
        if not created:
            membership.role = invitation.role
            membership.is_active = True
            membership.save(update_fields=["role", "is_active", "updated_at"])
        invitation.accepted_at = timezone.now()
        invitation.save(update_fields=["accepted_at", "updated_at"])
    set_db_context_for_user(user)
    log(
        "membre.invitation_acceptee",
        request=request,
        actor=user,
        organization=invitation.organization,
        obj=membership,
        role=membership.role,
    )
    return user


@transaction.atomic
def revoke_invitation(
    *, actor_membership: Membership, invitation: Invitation, request: Any = None
) -> None:
    if not can_assign_role(actor_membership, invitation.role):
        raise PermissionDenied
    invitation.revoked_at = timezone.now()
    invitation.save(update_fields=["revoked_at", "updated_at"])
    log("membre.invitation_revoquee", request=request, obj=invitation)


@transaction.atomic
def change_role(
    *, actor_membership: Membership, target: Membership, role: str, request: Any = None
) -> None:
    if not can_manage_member(actor_membership, target) or not can_assign_role(
        actor_membership, role
    ):
        raise PermissionDenied
    old = target.role
    target.role = role
    target.save(update_fields=["role", "updated_at"])
    log("membre.changement_role", request=request, obj=target, avant=old, apres=role)


@transaction.atomic
def set_member_active(
    *, actor_membership: Membership, target: Membership, active: bool, request: Any = None
) -> None:
    if not can_manage_member(actor_membership, target):
        raise PermissionDenied
    target.is_active = active
    target.save(update_fields=["is_active", "updated_at"])
    log("membre.reactivation" if active else "membre.desactivation", request=request, obj=target)
