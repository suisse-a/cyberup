import pytest

from conftest import add_member, make_user
from cyberup.core.tenancy import system_context
from cyberup.risks.models import Risk, level


def test_niveaux_de_la_grille_4x4() -> None:
    assert [level(1, 1), level(2, 2), level(2, 4), level(3, 3), level(4, 4)] == [1, 2, 3, 4, 4]


RISK = {
    "title": "Rançongiciel sur l'ERP",
    "category": "cyber",
    "likelihood": "3",
    "impact": "4",
    "treatment": "reduce",
}


@pytest.mark.django_db
def test_creation_et_acceptation(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    client = member_client("dirigeant")
    response = client.post(f"/o/{org_a.slug}/risques/nouveau/", RISK)
    assert response.status_code == 302
    with system_context():
        risk = Risk.objects.get()
    assert risk.score == 12 and risk.level == 4
    assert client.get(f"/o/{org_a.slug}/risques/").status_code == 200
    client.post(f"/o/{org_a.slug}/risques/{risk.pk}/accepter/")
    with system_context():
        risk.refresh_from_db()
    assert risk.status == Risk.Status.ACCEPTED and risk.accepted_by == client.user


@pytest.mark.django_db
def test_contributeur_ne_peut_pas_accepter(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    client = member_client("contributeur")
    client.post(f"/o/{org_a.slug}/risques/nouveau/", RISK)
    with system_context():
        risk = Risk.objects.get()
    assert client.post(f"/o/{org_a.slug}/risques/{risk.pk}/accepter/").status_code == 403
    # ni par le formulaire
    data = {**RISK, "treatment": "accept"}
    response = client.post(f"/o/{org_a.slug}/risques/{risk.pk}/modifier/", data)
    assert response.status_code == 200  # formulaire réaffiché avec l'erreur
    with system_context():
        risk.refresh_from_db()
    assert risk.treatment == "reduce"


@pytest.mark.django_db
def test_salarie_ne_voit_pas_les_risques(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    assert member_client("salarie").get(f"/o/{org_a.slug}/risques/").status_code == 403


@pytest.mark.django_db
def test_proprietaire_limite_aux_membres(member_client, org_a, org_b) -> None:  # type: ignore[no-untyped-def]
    outsider = make_user("dehors@b.fr")
    add_member(outsider, org_b, "dirigeant")
    client = member_client("dirigeant")
    response = client.post(f"/o/{org_a.slug}/risques/nouveau/", {**RISK, "owner": outsider.pk})
    assert response.status_code == 200  # refusé : pas membre du client A
    with system_context():
        assert not Risk.objects.exists()


@pytest.mark.django_db
def test_risque_d_un_autre_client_404(member_client, org_a, org_b) -> None:  # type: ignore[no-untyped-def]
    with system_context():
        foreign = Risk.objects.create(
            organization=org_b, title="B", category="cyber", likelihood=1, impact=1
        )
    client = member_client("consultant")
    for suffix in ("", "modifier/"):
        assert client.get(f"/o/{org_a.slug}/risques/{foreign.pk}/{suffix}").status_code == 404
    assert client.post(f"/o/{org_a.slug}/risques/{foreign.pk}/accepter/").status_code == 404
