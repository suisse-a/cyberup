import pytest

from cyberup.actions.models import ActionProcessing
from cyberup.audit.models import AuditLog
from cyberup.core.tenancy import system_context
from cyberup.privacy.models import ProcessingActivity
from cyberup.privacy.services import export_csv

VALID = {
    "name": "Paie",
    "purpose": "Gestion de la paie",
    "role": "controller",
    "legal_basis": "legal",
    "data_subjects": "Salariés",
    "data_categories": "Identité, salaire",
    "retention": "5 ans",
    "dpia": "not_required",
    "status": "active",
}


def _make(org, **extra):  # type: ignore[no-untyped-def]
    fields = VALID | extra
    with system_context():
        return ProcessingActivity.objects.create(organization=org, **fields)


@pytest.mark.django_db
def test_creation_journalisee(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    client = member_client("contributeur")
    response = client.post(f"/o/{org_a.slug}/rgpd/nouveau/", VALID)
    assert response.status_code == 302
    with system_context():
        item = ProcessingActivity.objects.get()
        assert item.organization == org_a
        assert AuditLog.objects.filter(action="rgpd.creation").exists()


@pytest.mark.django_db
def test_transfert_hors_ue_exige_des_garanties(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    client = member_client("contributeur")
    response = client.post(f"/o/{org_a.slug}/rgpd/nouveau/", VALID | {"transfers_outside_eu": "on"})
    assert response.status_code == 200
    assert "Précisez les garanties" in response.content.decode()
    with system_context():
        assert not ProcessingActivity.objects.exists()


@pytest.mark.django_db
def test_salarie_n_a_pas_acces(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    client = member_client("salarie")
    assert client.get(f"/o/{org_a.slug}/rgpd/").status_code == 403


@pytest.mark.django_db
def test_archivage_retire_de_la_liste(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    item = _make(org_a)
    client = member_client("contributeur")
    client.post(f"/o/{org_a.slug}/rgpd/{item.pk}/archiver/")
    with system_context():
        item.refresh_from_db()
    assert item.status == ProcessingActivity.Status.ARCHIVED
    assert "Paie" not in client.get(f"/o/{org_a.slug}/rgpd/").content.decode()


@pytest.mark.django_db
def test_export_csv_neutralise_les_formules(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    _make(org_a, name='=HYPERLINK("http://x")')
    client = member_client("contributeur")
    response = client.get(f"/o/{org_a.slug}/rgpd/export.csv")
    body = response.content.decode("utf-8")
    assert response["Content-Type"].startswith("text/csv")
    assert body.startswith("﻿")
    assert "'=HYPERLINK" in body
    with system_context():
        assert AuditLog.objects.filter(action="rgpd.export").exists()


@pytest.mark.django_db
def test_export_ne_contient_que_le_client(org_a, org_b) -> None:  # type: ignore[no-untyped-def]
    _make(org_a, name="Chez A")
    _make(org_b, name="Chez B")
    with system_context():
        content = export_csv(ProcessingActivity.objects.for_org(org_a))
    assert "Chez A" in content and "Chez B" not in content


@pytest.mark.django_db
def test_action_depuis_un_traitement(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    item = _make(org_a)
    client = member_client("contributeur")
    url = f"/o/{org_a.slug}/actions/nouvelle/"
    assert "Paie" in client.get(url, {"traitement": item.pk}).content.decode()
    client.post(url, {"traitement": item.pk, "title": "AIPD", "priority": "p2", "status": "todo"})
    with system_context():
        assert ActionProcessing.objects.get().processing == item
    assert "AIPD" in client.get(f"/o/{org_a.slug}/rgpd/{item.pk}/").content.decode()


@pytest.mark.django_db
def test_traitement_d_un_autre_client_refuse_pour_une_action(member_client, org_a, org_b) -> None:  # type: ignore[no-untyped-def]
    other = _make(org_b)
    client = member_client("contributeur")
    url = f"/o/{org_a.slug}/actions/nouvelle/"
    client.post(url, {"traitement": other.pk, "title": "X", "priority": "p2", "status": "todo"})
    with system_context():
        assert not ActionProcessing.objects.exists()
