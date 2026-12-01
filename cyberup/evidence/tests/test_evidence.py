import hashlib

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import ProgrammingError, transaction

from cyberup.core.tenancy import system_context
from cyberup.evidence.models import Evidence, EvidenceLink
from cyberup.risks.models import Risk

PDF = b"%PDF-1.7\n% test\n"


def _upload(client, org, content=PDF, name="politique.pdf", **extra):  # type: ignore[no-untyped-def]
    data = {"title": "Preuve", "file": SimpleUploadedFile(name, content), **extra}
    return client.post(f"/o/{org.slug}/preuves/deposer/", data)


@pytest.mark.django_db
def test_depot_et_telechargement(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    client = member_client("contributeur")
    assert _upload(client, org_a).status_code == 302
    with system_context():
        evidence = Evidence.objects.get()
    assert evidence.sha256 == hashlib.sha256(PDF).hexdigest()
    assert evidence.file.name.startswith(f"{org_a.pk}/preuves/")
    assert "politique" not in evidence.file.name  # nom d'origine absent de la clé
    response = client.get(f"/o/{org_a.slug}/preuves/{evidence.pk}/telecharger/")
    assert response.status_code == 200
    assert response["Content-Type"] == "application/octet-stream"
    assert "attachment" in response["Content-Disposition"]
    assert b"".join(response.streaming_content) == PDF


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("page.html", b"<script>alert(1)</script>"),
        ("faux.pdf", b"MZ\x90\x00 executable"),
        ("script.svg", b"<svg onload=alert(1)>"),
    ],
)
def test_fichiers_refuses(member_client, org_a, name, content) -> None:  # type: ignore[no-untyped-def]
    response = _upload(member_client("contributeur"), org_a, content, name)
    assert response.status_code == 200
    with system_context():
        assert not Evidence.objects.exists()


@pytest.mark.django_db
def test_taille_maximale(member_client, org_a, settings) -> None:  # type: ignore[no-untyped-def]
    settings.EVIDENCE_MAX_SIZE = 10
    _upload(member_client("contributeur"), org_a)
    with system_context():
        assert not Evidence.objects.exists()


@pytest.mark.django_db
def test_rattachement_a_un_risque(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    with system_context():
        risk = Risk.objects.create(
            organization=org_a, title="R", category="cyber", likelihood=1, impact=1
        )
    _upload(member_client("contributeur"), org_a, risque=risk.pk)
    with system_context():
        assert EvidenceLink.objects.get().risk == risk


@pytest.mark.django_db
def test_preuve_immuable_en_base(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    _upload(member_client("contributeur"), org_a)
    with system_context():
        evidence = Evidence.objects.get()
        evidence.sha256 = "0" * 64
        with pytest.raises(ProgrammingError), transaction.atomic():
            evidence.save()


@pytest.mark.django_db
def test_salarie_sans_acces_aux_preuves(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    assert member_client("salarie").get(f"/o/{org_a.slug}/preuves/").status_code == 403


@pytest.mark.django_db
def test_preuve_d_un_autre_client(member_client, org_a, org_b) -> None:  # type: ignore[no-untyped-def]
    other = member_client("contributeur", org=org_b)
    _upload(other, org_b)
    with system_context():
        foreign = Evidence.objects.get()
    client = member_client("consultant")
    url = f"/o/{org_a.slug}/preuves/{foreign.pk}/telecharger/"
    assert client.get(url).status_code == 404
