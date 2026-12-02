"""Suite d'isolation automatique (ADR 0002, CONTRIBUTING.md).

1. Toute URL sous /o/<org_slug>/ doit être protégée par ``org_view``.
2. Toute autre URL doit figurer dans la liste blanche ci-dessous.
3. Un membre du client A n'obtient JAMAIS de réponse utile sur une URL du client B.
"""

import uuid

import pytest
from django.urls import URLPattern, URLResolver, get_resolver

from conftest import add_member, make_user

PUBLIC_OR_GLOBAL = {
    "",
    "sante/",
    ".well-known/security.txt",
    "clients/nouveau/",
    "invitation/<str:token>/",
}
EXCLUDED_PREFIXES = ("compte/", "gestion-interne/")  # allauth et admin Django


def _walk(patterns, prefix=""):  # type: ignore[no-untyped-def]
    for p in patterns:
        route = prefix + str(p.pattern)
        if isinstance(p, URLResolver):
            yield from _walk(p.url_patterns, route)
        elif isinstance(p, URLPattern):
            yield route, p


ALL = list(_walk(get_resolver().url_patterns))
ORG_ROUTES = [(r, p) for r, p in ALL if r.startswith("o/<slug:org_slug>/")]


def test_il_existe_des_urls_client() -> None:
    assert ORG_ROUTES


@pytest.mark.parametrize(("route", "pattern"), ORG_ROUTES, ids=[r for r, _ in ORG_ROUTES])
def test_toute_url_client_declare_une_permission(route, pattern) -> None:  # type: ignore[no-untyped-def]
    view = pattern.callback
    while view is not None and not hasattr(view, "org_view_perm"):
        view = getattr(view, "__wrapped__", None)
    assert view is not None, f"{route} n'est pas protégée par @org_view"


def test_aucune_url_hors_client_non_declaree() -> None:
    others = {r for r, _ in ALL if not r.startswith("o/") and not r.startswith(EXCLUDED_PREFIXES)}
    assert others <= PUBLIC_OR_GLOBAL, f"URL non déclarées : {others - PUBLIC_OR_GLOBAL}"


def _fill(route: str, slug: str) -> str:
    url = "/" + route.replace("<slug:org_slug>", slug)
    while "<" in url:
        start, end = url.index("<"), url.index(">")
        url = url[:start] + str(uuid.uuid4()) + url[end + 1 :]
    return url


@pytest.mark.django_db
@pytest.mark.parametrize("role", ["consultant", "dirigeant", "contributeur", "salarie"])
@pytest.mark.parametrize(("route", "pattern"), ORG_ROUTES, ids=[r for r, _ in ORG_ROUTES])
def test_membre_de_a_n_accede_a_rien_chez_b(client, org_a, org_b, role, route, pattern) -> None:  # type: ignore[no-untyped-def]
    user = make_user(f"{role}@a.fr")
    add_member(user, org_a, role)
    client.force_login(user)
    url = _fill(route, org_b.slug)
    for method in (client.get, client.post):
        status = method(url).status_code
        assert status in (404, 405), f"{method.__name__.upper()} {url} → {status}"
