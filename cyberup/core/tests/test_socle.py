import uuid

import pytest
from django.db import ProgrammingError, connection
from django.test import Client


@pytest.mark.django_db
def test_sonde_de_sante_repond_ok(client: Client) -> None:
    response = client.get("/sante/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_les_tests_tournent_avec_le_compte_applicatif() -> None:
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_user")
        assert cursor.fetchone()[0] == "cyberup_app"


@pytest.mark.django_db
def test_le_compte_applicatif_ne_peut_pas_modifier_le_schema() -> None:
    with pytest.raises(ProgrammingError), connection.cursor() as cursor:
        cursor.execute("DROP TABLE accounts_user")


@pytest.mark.django_db
def test_reponses_avec_csp_stricte(client: Client) -> None:
    csp = client.get("/sante/").headers["Content-Security-Policy"]
    assert "default-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp


def test_uuid7_disponible() -> None:
    assert uuid.uuid7().version == 7


def test_mail_de_test_en_memoire() -> None:
    from django.core import mail

    mail.send_mail("Sujet", "Corps", "a@exemple.fr", ["b@exemple.fr"])
    assert len(mail.outbox) == 1


@pytest.mark.django_db
def test_page_404_avec_gabarit_de_base_et_nonce(client: Client, settings) -> None:
    settings.DEBUG = False
    response = client.get("/page-inexistante/")
    assert response.status_code == 404
    html = response.content.decode()
    assert "htmx-2.0.11.min.js" in html
    nonce = html.split('nonce="')[1].split('"')[0]
    assert f"'nonce-{nonce}'" in response.headers["Content-Security-Policy"]


@pytest.mark.django_db
def test_security_txt(client) -> None:  # type: ignore[no-untyped-def]
    response = client.get("/.well-known/security.txt")
    body = response.content.decode()
    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/plain")
    assert "Contact: mailto:" in body and "Expires: " in body and body.endswith("\n")
