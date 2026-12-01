from datetime import timedelta

import pytest
from django.utils import timezone

from cyberup.actions.models import Action, ActionAnswer, ActionRisk
from cyberup.assessments.models import Answer, Assessment
from cyberup.core.tenancy import system_context
from cyberup.frameworks.loader import load_file
from cyberup.risks.models import Risk


@pytest.mark.django_db
def test_creation_depuis_un_risque(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    with system_context():
        risk = Risk.objects.create(
            organization=org_a, title="R", category="cyber", likelihood=2, impact=2
        )
    client = member_client("contributeur")
    url = f"/o/{org_a.slug}/actions/nouvelle/"
    assert "Traiter le risque" in client.get(url, {"risque": risk.pk}).content.decode()
    response = client.post(
        url, {"risque": risk.pk, "title": "Segmenter le réseau", "priority": "p1", "status": "todo"}
    )
    assert response.status_code == 302
    with system_context():
        assert ActionRisk.objects.get().risk == risk


@pytest.mark.django_db
def test_creation_depuis_un_ecart(member_client, org_a, tmp_path) -> None:  # type: ignore[no-untyped-def]
    path = tmp_path / "f" / "v1.yaml"
    path.parent.mkdir()
    path.write_text(
        "code: f\nversion: '1'\nname: F\nkind: maturity\nanswer_type: scale_0_5\n"
        "sections:\n  - name: S\n    requirements:\n"
        "      - {ref: S1, text: Sauvegardes hors ligne}\n"
    )
    framework, _ = load_file(path)
    with system_context():
        assessment = Assessment.objects.create(organization=org_a, framework=framework, title="x")
        answer = Answer.objects.create(
            organization=org_a,
            assessment=assessment,
            requirement=framework.requirements.get(),
            value=1,
        )
    client = member_client("contributeur")
    url = f"/o/{org_a.slug}/actions/nouvelle/"
    assert "Sauvegardes hors ligne" in client.get(url, {"ecart": answer.pk}).content.decode()
    client.post(
        url, {"ecart": answer.pk, "title": "Sauvegardes", "priority": "p1", "status": "todo"}
    )
    with system_context():
        assert ActionAnswer.objects.get().answer == answer


@pytest.mark.django_db
def test_changement_de_statut_htmx(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    with system_context():
        action = Action.objects.create(organization=org_a, title="A")
    client = member_client("contributeur")
    response = client.post(
        f"/o/{org_a.slug}/actions/{action.pk}/statut/", {"status": "done"}, HTTP_HX_REQUEST="true"
    )
    assert response.status_code == 200
    with system_context():
        action.refresh_from_db()
    assert action.status == "done" and action.completed_at is not None


@pytest.mark.django_db
def test_action_en_retard(org_a) -> None:  # type: ignore[no-untyped-def]
    action = Action(
        organization=org_a, title="A", due_date=timezone.localdate() - timedelta(days=1)
    )
    assert action.is_overdue
    action.status = Action.Status.DONE
    assert not action.is_overdue


@pytest.mark.django_db
def test_lien_vers_un_risque_d_un_autre_client_refuse(member_client, org_a, org_b) -> None:  # type: ignore[no-untyped-def]
    with system_context():
        foreign = Risk.objects.create(
            organization=org_b, title="B", category="cyber", likelihood=1, impact=1
        )
    client = member_client("consultant")
    url = f"/o/{org_a.slug}/actions/nouvelle/"
    assert client.get(url, {"risque": foreign.pk}).status_code == 404
    assert client.get(url, {"risque": "pas-un-uuid"}).status_code == 404
