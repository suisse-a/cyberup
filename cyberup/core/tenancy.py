"""Contexte de cloisonnement transmis à PostgreSQL (ADR 0002).

Les variables sont posées au niveau de la session PostgreSQL au début de CHAQUE requête
(TenantContextMiddleware), donc jamais héritées d'une requête précédente.
"""

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from typing import Any

from django.db import connection


def set_db_context(user_id: Any = None, org_ids: Iterable[Any] = ()) -> None:
    ids = ",".join(str(i) for i in org_ids)
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT set_config('app.user_id', %s, false), "
            "set_config('app.org_ids', %s, false), "
            "set_config('app.system', 'off', false)",
            [str(user_id) if user_id else "", "{" + ids + "}"],
        )


def clear_db_context() -> None:
    set_db_context(None, ())


def member_org_ids(user: Any) -> list[Any]:
    """Organisations dont l'utilisateur est membre actif (lisibles grâce à app.user_id)."""
    from cyberup.organizations.models import Membership

    return list(
        Membership.objects.filter(user=user, is_active=True).values_list(
            "organization_id", flat=True
        )
    )


def set_db_context_for_user(user: Any) -> None:
    if user is None or not user.is_authenticated:
        clear_db_context()
        return
    set_db_context(user.pk, ())
    set_db_context(user.pk, member_org_ids(user))


@contextmanager
def system_context() -> Iterator[None]:
    """Lève le cloisonnement, pour un traitement système explicite et limité.

    À n'utiliser que dans un service, jamais dans une vue, et toujours pour une
    opération précise (acceptation d'invitation, création d'un client par le consultant,
    commande d'administration). Chaque usage doit être relu avec attention.
    """
    with connection.cursor() as cursor:
        cursor.execute("SELECT set_config('app.system', 'on', false)")
    try:
        yield
    finally:
        with connection.cursor() as cursor:
            cursor.execute("SELECT set_config('app.system', 'off', false)")
