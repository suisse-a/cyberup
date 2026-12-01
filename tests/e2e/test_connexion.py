"""Parcours de bout en bout : connexion avec MFA (Playwright)."""

import os
import time

import pytest
from allauth.mfa.totp.internal.auth import format_hotp_value, hotp_value
from playwright.sync_api import Page, expect

from conftest import PASSWORD, make_user

os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")

pytestmark = pytest.mark.e2e


def test_connexion_avec_totp(live_server, page: Page, transactional_db) -> None:  # type: ignore[no-untyped-def]
    user = make_user("e2e@exemple.fr")

    page.goto(f"{live_server.url}/")
    page.locator("#id_login").fill("e2e@exemple.fr")
    page.locator("#id_password").fill(PASSWORD)
    page.locator("main button[type=submit]").click()

    code = format_hotp_value(hotp_value(user.totp_secret, int(time.time()) // 30))
    page.locator("#id_code").fill(code)
    page.locator("main button[type=submit]").first.click()

    expect(page.get_by_role("heading", name="Bienvenue")).to_be_visible()


def test_mauvais_code_totp_refuse(live_server, page: Page, transactional_db) -> None:  # type: ignore[no-untyped-def]
    make_user("e2e2@exemple.fr")
    page.goto(f"{live_server.url}/compte/login/")
    page.locator("#id_login").fill("e2e2@exemple.fr")
    page.locator("#id_password").fill(PASSWORD)
    page.locator("main button[type=submit]").click()
    page.locator("#id_code").fill("000000")
    page.locator("main button[type=submit]").first.click()
    expect(page.get_by_role("heading", name="Bienvenue")).not_to_be_visible()
