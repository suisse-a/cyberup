from datetime import date, timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.db import ProgrammingError, transaction
from django.utils import timezone

from cyberup.actions.models import Action
from cyberup.audit.models import AuditLog
from cyberup.core.tenancy import system_context
from cyberup.reporting import services
from cyberup.reporting.indicators import compute
from cyberup.reporting.models import IndicatorSnapshot, Report
from cyberup.risks.models import Risk


def _seed(org) -> None:  # type: ignore[no-untyped-def]
    with system_context():
        Risk.objects.create(
            organization=org, title="Rançongiciel", category="cyber", likelihood=4, impact=4
        )
        Risk.objects.create(
            organization=org, title="Panne", category="cyber", likelihood=1, impact=1
        )
        Action.objects.create(
            organization=org, title="Sauvegardes", due_date=timezone.localdate() - timedelta(days=1)
        )
        Action.objects.create(organization=org, title="MFA", status=Action.Status.DONE)


@pytest.mark.django_db
def test_indicateurs(org_a, org_b) -> None:  # type: ignore[no-untyped-def]
    _seed(org_a)
    _seed(org_b)
    with system_context():
        data = compute(org_a)
    assert data["risks"] | {"by_level": None} == {
        "live": 2,
        "by_level": None,
        "high": 1,
        "review_overdue": 0,
    }
    assert data["actions"] == {"open": 1, "overdue": 1, "done": 1, "completion": 50}
    assert data["maturity"] is None and data["policies"]["ack_rate"] is None


@pytest.mark.django_db
def test_tableau_de_bord(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    _seed(org_a)
    body = member_client("contributeur").get(f"/o/{org_a.slug}/").content.decode()
    assert "Risques élevés ou critiques" in body and "1 en retard" in body
    assert "Rapports PDF" not in body  # pas de droit d'export pour un contributeur


@pytest.mark.django_db
def test_releve_mensuel_idempotent(org_a) -> None:  # type: ignore[no-untyped-def]
    _seed(org_a)
    out = StringIO()
    call_command("take_snapshots", stdout=out)
    call_command("take_snapshots", stdout=out)
    with system_context():
        snapshot = IndicatorSnapshot.objects.get(organization=org_a)
        assert snapshot.period == timezone.localdate().replace(day=1)
        assert snapshot.data["risks"]["high"] == 1
        services.take_snapshot(org_a, today=date(2026, 1, 15))
        assert IndicatorSnapshot.objects.filter(organization=org_a).count() == 2


@pytest.mark.django_db
def test_generation_et_telechargement_du_rapport(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    _seed(org_a)
    client = member_client("dirigeant")
    assert client.post(f"/o/{org_a.slug}/rapports/generer/").status_code == 302
    with system_context():
        report = Report.objects.get()
        assert AuditLog.objects.filter(action="rapport.generation").exists()
    response = client.get(f"/o/{org_a.slug}/rapports/{report.pk}/telecharger/")
    content = b"".join(response.streaming_content)
    assert response["Content-Type"] == "application/pdf"
    assert content.startswith(b"%PDF")
    import hashlib

    assert hashlib.sha256(content).hexdigest() == report.sha256


@pytest.mark.django_db
def test_contributeur_ne_peut_pas_exporter(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    client = member_client("contributeur")
    assert client.post(f"/o/{org_a.slug}/rapports/generer/").status_code == 403


@pytest.mark.django_db
def test_rapport_immuable(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    member_client("dirigeant").post(f"/o/{org_a.slug}/rapports/generer/")
    with system_context():
        report = Report.objects.get()
        report.title = "falsifié"
        with pytest.raises(ProgrammingError), transaction.atomic():
            report.save()


def test_le_pdf_ne_charge_aucune_ressource(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    calls: list[str] = []
    original = services.NoNetworkFetcher.fetch

    def spy(self, url, headers=None):  # type: ignore[no-untyped-def]
        calls.append(url)
        return original(self, url, headers)

    monkeypatch.setattr(services.NoNetworkFetcher, "fetch", spy)
    monkeypatch.setattr(
        services,
        "render_to_string",
        lambda *a, **k: '<img src="http://169.254.169.254/x"><img src="file:///etc/passwd">',
    )
    pdf = services.render_pdf({})
    assert pdf.startswith(b"%PDF")
    assert len(calls) == 2  # tentées, mais toutes refusées par le fetcher
