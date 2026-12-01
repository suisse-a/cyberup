"""Configuration pytest commune.

Les tests tournent avec le compte applicatif soumis au RLS (voir config/settings/test.py) :
la base de test est créée et migrée par le propriétaire, puis chaque test bascule sur
``cyberup_app`` dans sa transaction. ``SET LOCAL`` est annulé au rollback de fin de test.
"""

import pytest
from django.conf import settings
from django.db import connection


@pytest.fixture(autouse=True)
def _run_as_app_role(request: pytest.FixtureRequest) -> None:
    if request.node.get_closest_marker("django_db") is None:
        return
    if request.node.get_closest_marker("as_owner") is not None:
        return
    request.getfixturevalue("db")
    with connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL ROLE "{settings.DB_APP_ROLE}"')


# --- Fixtures communes -------------------------------------------------------

PASSWORD = "test-only-mot-de-passe-long"  # noqa: S105 (valeur de test)


def make_user(email: str = "user@exemple.fr", *, mfa: bool = True, **extra):  # type: ignore[no-untyped-def]
    """Crée un utilisateur, avec un TOTP actif par défaut (MFA obligatoire)."""
    from allauth.mfa.totp.internal.auth import TOTP, generate_totp_secret
    from django.contrib.auth import get_user_model

    user = get_user_model().objects.create_user(email, PASSWORD, **extra)
    if mfa:
        secret = generate_totp_secret()
        TOTP.activate(user, secret)
        user.totp_secret = secret  # type: ignore[attr-defined]  # pour les tests de connexion
    return user


@pytest.fixture
def user(db):  # type: ignore[no-untyped-def]
    return make_user()


@pytest.fixture
def logged_client(client, user):  # type: ignore[no-untyped-def]
    client.force_login(user)
    return client


def make_org(name: str = "Client A", **fields):  # type: ignore[no-untyped-def]
    from django.utils.text import slugify

    from cyberup.core.tenancy import system_context
    from cyberup.organizations.models import Organization

    with system_context():
        return Organization.objects.create(name=name, slug=slugify(name), **fields)


def add_member(user, org, role: str = "contributeur", **fields):  # type: ignore[no-untyped-def]
    from cyberup.core.tenancy import system_context
    from cyberup.organizations.models import Membership

    with system_context():
        return Membership.objects.create(user=user, organization=org, role=role, **fields)


@pytest.fixture
def org_a(db):  # type: ignore[no-untyped-def]
    return make_org("Client A")


@pytest.fixture
def org_b(db):  # type: ignore[no-untyped-def]
    return make_org("Client B")


@pytest.fixture
def member_client(client, org_a):  # type: ignore[no-untyped-def]
    """Fabrique : client HTTP connecté avec un rôle donné dans le client A."""

    def _make(role: str = "contributeur", org=None):  # type: ignore[no-untyped-def]
        user = make_user(f"{role}-{(org or org_a).slug}@exemple.fr")
        add_member(user, org or org_a, role)
        client.force_login(user)
        client.user = user
        return client

    return _make
