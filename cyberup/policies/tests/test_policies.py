from pathlib import Path

import pytest
from django.conf import settings
from django.db import ProgrammingError, transaction

from cyberup.core.tenancy import system_context
from cyberup.policies.loader import load_directory
from cyberup.policies.models import Acknowledgment, Policy, PolicyTemplate, PolicyVersion
from cyberup.policies.rendering import render_markdown

TEMPLATES = Path(settings.BASE_DIR) / "content" / "policy_templates"


def test_markdown_assaini() -> None:
    html = render_markdown("# T\n\n<script>alert(1)</script>\n\n[x](javascript:alert(1))")
    assert "<script" not in html
    assert "javascript:" not in html


@pytest.mark.django_db
def test_modeles_livres_se_chargent() -> None:
    assert len(load_directory(TEMPLATES)) >= 5
    assert all(not created for _, created in load_directory(TEMPLATES))


def _base(org):  # type: ignore[no-untyped-def]
    return f"/o/{org.slug}/politiques/"


@pytest.mark.django_db
def test_cycle_de_vie_complet(member_client, org_a, client) -> None:  # type: ignore[no-untyped-def]
    load_directory(TEMPLATES)
    template = PolicyTemplate.objects.get(code="charte-informatique")
    consultant = member_client("consultant")
    consultant.post(_base(org_a) + "nouvelle/", {"template": template.pk})
    with system_context():
        policy = Policy.objects.get()
    url = f"{_base(org_a)}{policy.pk}/"
    consultant.post(url + "brouillon/", {"body": "## Règles\n\nVerrouiller sa session."})
    consultant.post(url + "approuver/")
    consultant.post(url + "publier/")
    with system_context():
        version = PolicyVersion.objects.get()
    assert version.status == "published" and version.approved_by == consultant.user

    # Un salarié voit la politique publiée et en prend connaissance.
    consultant.logout()
    salarie = member_client("salarie")
    assert "Verrouiller sa session" in salarie.get(url).content.decode()
    salarie.post(url + "prendre-connaissance/")
    with system_context():
        assert Acknowledgment.objects.filter(user=salarie.user, version=version).exists()


@pytest.mark.django_db
def test_salarie_ne_voit_pas_les_brouillons(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    with system_context():
        policy = Policy.objects.create(organization=org_a, title="Secrète")
        PolicyVersion.objects.create(organization=org_a, policy=policy, number=1, body="x")
    salarie = member_client("salarie")
    assert "Secrète" not in salarie.get(_base(org_a)).content.decode()
    assert salarie.get(f"{_base(org_a)}{policy.pk}/").status_code == 404
    assert salarie.post(f"{_base(org_a)}{policy.pk}/brouillon/", {"body": "y"}).status_code == 403


@pytest.mark.django_db
def test_contributeur_ne_publie_pas(member_client, org_a) -> None:  # type: ignore[no-untyped-def]
    with system_context():
        policy = Policy.objects.create(organization=org_a, title="P")
        PolicyVersion.objects.create(organization=org_a, policy=policy, number=1, body="x")
    contrib = member_client("contributeur")
    assert contrib.post(f"{_base(org_a)}{policy.pk}/approuver/").status_code == 403
    assert contrib.post(f"{_base(org_a)}{policy.pk}/publier/").status_code == 403


@pytest.mark.django_db
def test_version_publiee_immuable_en_base(org_a) -> None:  # type: ignore[no-untyped-def]
    with system_context():
        policy = Policy.objects.create(organization=org_a, title="P")
        version = PolicyVersion.objects.create(
            organization=org_a, policy=policy, number=1, body="x", status="published"
        )
        version.body = "falsifié"
        with pytest.raises(ProgrammingError), transaction.atomic():
            version.save()
