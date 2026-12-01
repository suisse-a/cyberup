"""LE fichier des droits (ADR 0003). Refus par défaut.

Les rôles sont portés par l'appartenance à un client (Membership). Toute vue sous
/o/<client>/ déclare la permission dont elle a besoin via ``core.decorators.org_view``.
"""

from enum import StrEnum
from typing import Any

from django.db import models
from django.utils.translation import gettext_lazy as _


class Role(models.TextChoices):
    CONSULTANT = "consultant", _("Consultant")
    DIRIGEANT = "dirigeant", _("Dirigeant")
    CONTRIBUTEUR = "contributeur", _("Contributeur")
    SALARIE = "salarie", _("Salarié")


class Perm(StrEnum):
    # Tableau de bord et espace client
    VIEW_DASHBOARD = "view_dashboard"
    # Risques, actions, RGPD, preuves, évaluations
    VIEW_RECORDS = "view_records"
    EDIT_RECORDS = "edit_records"
    # Valider : accepter un risque, approuver une politique, valider une évaluation
    VALIDATE = "validate"
    # Gérer les membres du client
    MANAGE_MEMBERS = "manage_members"
    # Politiques publiées : lire et en accuser réception
    READ_POLICIES = "read_policies"
    # Gérer les politiques (brouillons, versions)
    EDIT_POLICIES = "edit_policies"
    # Rapport PDF
    EXPORT_REPORT = "export_report"
    # Paramètres du client (fiche, statut NIS2, contrat)
    MANAGE_ORGANIZATION = "manage_organization"
    # Journal d'audit du client
    VIEW_AUDIT = "view_audit"


_EDITORS = {
    Perm.VIEW_DASHBOARD,
    Perm.VIEW_RECORDS,
    Perm.EDIT_RECORDS,
    Perm.READ_POLICIES,
    Perm.EDIT_POLICIES,
}

MATRIX: dict[str, frozenset[Perm]] = {
    Role.CONSULTANT: frozenset(Perm),
    Role.DIRIGEANT: frozenset(
        _EDITORS | {Perm.VALIDATE, Perm.MANAGE_MEMBERS, Perm.EXPORT_REPORT, Perm.VIEW_AUDIT}
    ),
    Role.CONTRIBUTEUR: frozenset(_EDITORS),
    Role.SALARIE: frozenset({Perm.READ_POLICIES}),
}

# Rôles qu'un membre peut attribuer à d'autres.
ASSIGNABLE_ROLES: dict[str, frozenset[str]] = {
    Role.CONSULTANT: frozenset(Role.values),
    Role.DIRIGEANT: frozenset({Role.DIRIGEANT, Role.CONTRIBUTEUR, Role.SALARIE}),
}


def has_perm(membership: Any, perm: Perm) -> bool:
    if membership is None or not membership.is_active:
        return False
    return perm in MATRIX.get(membership.role, frozenset())


def can_assign_role(membership: Any, role: str) -> bool:
    if not has_perm(membership, Perm.MANAGE_MEMBERS):
        return False
    return role in ASSIGNABLE_ROLES.get(membership.role, frozenset())


def can_manage_member(actor: Any, target: Any) -> bool:
    """Un dirigeant ne touche ni aux consultants ni à lui-même."""
    if not has_perm(actor, Perm.MANAGE_MEMBERS) or actor.pk == target.pk:
        return False
    return can_assign_role(actor, target.role)


def is_platform_consultant(user: Any) -> bool:
    """Consultant CyberUp : peut créer des clients. Porté par ``User.is_staff``."""
    return bool(user.is_authenticated and user.is_active and user.is_staff)
