import time

import pytest
from allauth.mfa.models import Authenticator
from allauth.mfa.totp.internal.auth import format_hotp_value, hotp_value
from django.test import Client
from django.urls import reverse

from conftest import PASSWORD, make_user
from cyberup.audit.models import AuditLog


def totp_code(secret: str) -> str:
    return format_hotp_value(hotp_value(secret, int(time.time()) // 30))


@pytest.mark.django_db
def test_accueil_exige_une_connexion(client: Client) -> None:
    response = client.get("/")
    assert response.status_code == 302
    assert response.url.startswith(reverse("account_login"))


@pytest.mark.django_db
def test_inscription_libre_fermee(client: Client) -> None:
    response = client.get(reverse("account_signup"))
    assert "fermée" in response.content.decode().lower() or response.status_code != 200


@pytest.mark.django_db
def test_connexion_complete_avec_totp(client: Client) -> None:
    user = make_user("dirigeant@exemple.fr")
    response = client.post(
        reverse("account_login"), {"login": "dirigeant@exemple.fr", "password": PASSWORD}
    )
    assert response.status_code == 302
    assert response.url == reverse("mfa_authenticate")
    assert client.get("/").status_code == 302  # pas encore connecté

    response = client.post(reverse("mfa_authenticate"), {"code": totp_code(user.totp_secret)})
    assert response.status_code == 302
    assert client.get("/").status_code == 200
    assert AuditLog.objects.filter(action="auth.connexion", actor_id=user.pk).exists()


@pytest.mark.django_db
def test_utilisateur_sans_mfa_est_force_a_la_configurer(client: Client) -> None:
    make_user("nouveau@exemple.fr", mfa=False)
    client.post(reverse("account_login"), {"login": "nouveau@exemple.fr", "password": PASSWORD})
    response = client.get("/")
    assert response.status_code == 302
    assert response.url == reverse("mfa_activate_totp")
    # allauth exige une ré-authentification (mot de passe) avant d'ajouter un facteur.
    response = client.get(reverse("mfa_activate_totp"))
    assert response.url.startswith(reverse("account_reauthenticate"))
    client.post(response.url, {"password": PASSWORD})
    assert client.get(reverse("mfa_activate_totp")).status_code == 200


@pytest.mark.django_db
def test_secret_totp_chiffre_en_base() -> None:
    user = make_user("chiffre@exemple.fr")
    stored = Authenticator.objects.get(user=user, type=Authenticator.Type.TOTP).data["secret"]
    assert stored != user.totp_secret
    assert user.totp_secret not in stored


@pytest.mark.django_db
def test_echec_de_connexion_journalise_sans_mot_de_passe(client: Client) -> None:
    make_user("cible@exemple.fr")
    client.post(reverse("account_login"), {"login": "cible@exemple.fr", "password": "mauvais"})
    entry = AuditLog.objects.get(action="auth.echec_connexion")
    assert entry.details == {"identifiant": "cible@exemple.fr"}
    assert "mauvais" not in str(entry.details)


@pytest.mark.django_db
def test_deconnexion_apres_inactivite(logged_client: Client, settings) -> None:
    assert logged_client.get("/").status_code == 200
    session = logged_client.session
    session["last_activity"] = int(time.time()) - settings.SESSION_IDLE_TIMEOUT - 1
    session.save()
    response = logged_client.get("/")
    assert response.status_code == 302
    assert response.url.startswith(reverse("account_login"))
    assert logged_client.get("/").status_code == 302


@pytest.mark.django_db
def test_deconnexion_uniquement_en_post(logged_client: Client) -> None:
    logged_client.get(reverse("account_logout"))
    assert logged_client.get("/").status_code == 200
