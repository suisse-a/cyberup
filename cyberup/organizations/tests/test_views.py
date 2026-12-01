import re
from datetime import timedelta

import pytest
from django.core import mail
from django.utils import timezone

from conftest import add_member, make_user
from cyberup.audit.models import AuditLog
from cyberup.core.tenancy import system_context
from cyberup.organizations.models import Invitation, Membership, Organization


@pytest.mark.django_db
def test_acces_a_un_autre_client_404(member_client, org_b) -> None:  # type: ignore[no-untyped-def]
    client = member_client("dirigeant")
    assert client.get(f"/o/{org_b.slug}/").status_code == 404
    assert client.get(f"/o/{org_b.slug}/membres/").status_code == 404


@pytest.mark.parametrize(
    ("role", "status"),
    [("consultant", 200), ("dirigeant", 200), ("contributeur", 403), ("salarie", 403)],
)
@pytest.mark.django_db
def test_page_membres_selon_le_role(member_client, org_a, role, status) -> None:  # type: ignore[no-untyped-def]
    assert member_client(role).get(f"/o/{org_a.slug}/membres/").status_code == status


@pytest.mark.parametrize(
    ("role", "status"),
    [("consultant", 200), ("dirigeant", 403), ("contributeur", 403), ("salarie", 403)],
)
@pytest.mark.django_db
def test_parametres_client_reserves_au_consultant(member_client, org_a, role, status) -> None:  # type: ignore[no-untyped-def]
    assert member_client(role).get(f"/o/{org_a.slug}/parametres/").status_code == status


@pytest.mark.django_db
def test_salarie_voit_l_accueil_salarie(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    response = member_client("salarie").get(f"/o/{org_a.slug}/")
    assert response.status_code == 200
    assert "politiques" in response.content.decode()


@pytest.mark.django_db
def test_membre_unique_redirige_vers_son_espace(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    response = member_client("contributeur").get("/")
    assert response.status_code == 302
    assert response.url == f"/o/{org_a.slug}/"


@pytest.mark.django_db
def test_consultant_cree_un_client(client) -> None:  # type: ignore[no-untyped-def]
    consultant = make_user("conseil@cyberup.fr", is_staff=True)
    client.force_login(consultant)
    response = client.post(
        "/clients/nouveau/",
        {
            "name": "Usinage Garonne",
            "siret": "",
            "sector": "aeronautique",
            "headcount": "50-249",
            "nis2_status": "importante",
        },
    )
    assert response.status_code == 302
    with system_context():
        org = Organization.objects.get(name="Usinage Garonne")
        assert Membership.objects.get(organization=org).role == "consultant"
        assert AuditLog.objects.filter(action="client.creation").exists()


@pytest.mark.django_db
def test_creation_de_client_interdite_hors_consultant(client) -> None:  # type: ignore[no-untyped-def]
    client.force_login(make_user("dirigeant@x.fr"))
    assert client.get("/clients/nouveau/").status_code == 403


def _invite(client, org, email: str, role: str):  # type: ignore[no-untyped-def]
    return client.post(f"/o/{org.slug}/membres/inviter/", {"email": email, "role": role})


@pytest.mark.django_db
def test_parcours_invitation_complet(member_client, org_a, client) -> None:  # type: ignore[no-untyped-def]
    dirigeant = member_client("dirigeant")
    _invite(dirigeant, org_a, "Nouveau@Exemple.fr", "contributeur")
    assert len(mail.outbox) == 1
    token = re.search(r"/invitation/([\w-]+)/", mail.outbox[0].body).group(1)
    dirigeant.logout()

    response = client.post(
        f"/invitation/{token}/",
        {
            "full_name": "Nina Nouveau",
            "password1": "un-mot-de-passe-solide-42",
            "password2": "un-mot-de-passe-solide-42",
        },
    )
    assert response.status_code == 302
    with system_context():
        membership = Membership.objects.get(user__email="nouveau@exemple.fr")
        assert membership.role == "contributeur"
        assert membership.organization == org_a
        assert AuditLog.objects.filter(action="membre.invitation_acceptee").exists()
        # Le jeton en clair n'est stocké nulle part.
        assert not Invitation.objects.filter(token_hash=token).exists()
    # Lien à usage unique.
    client.logout()
    assert client.get(f"/invitation/{token}/").status_code == 410


@pytest.mark.django_db
def test_invitation_expiree(member_client, org_a, client) -> None:  # type: ignore[no-untyped-def]
    _invite(member_client("dirigeant"), org_a, "tard@exemple.fr", "salarie")
    token = re.search(r"/invitation/([\w-]+)/", mail.outbox[0].body).group(1)
    with system_context():
        Invitation.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
    client.logout()
    assert client.get(f"/invitation/{token}/").status_code == 410


@pytest.mark.django_db
def test_dirigeant_ne_peut_pas_inviter_un_consultant(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    _invite(member_client("dirigeant"), org_a, "faux@exemple.fr", "consultant")
    assert len(mail.outbox) == 0


@pytest.mark.django_db
def test_dirigeant_ne_touche_pas_au_consultant(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    consultant = add_member(make_user("c@cyberup.fr"), org_a, "consultant")
    dirigeant = member_client("dirigeant")
    url = f"/o/{org_a.slug}/membres/{consultant.pk}/"
    assert dirigeant.post(url + "role/", {"role": "salarie"}).status_code == 403
    assert dirigeant.post(url + "acces/").status_code == 403
    with system_context():
        consultant.refresh_from_db()
    assert consultant.role == "consultant" and consultant.is_active


@pytest.mark.django_db
def test_dirigeant_retire_l_acces_d_un_contributeur(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    target = add_member(make_user("contrib@a.fr"), org_a, "contributeur")
    response = member_client("dirigeant").post(f"/o/{org_a.slug}/membres/{target.pk}/acces/")
    assert response.status_code == 302
    with system_context():
        target.refresh_from_db()
    assert not target.is_active
