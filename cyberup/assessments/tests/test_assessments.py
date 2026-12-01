from decimal import Decimal

import pytest

from conftest import add_member, make_org, make_user
from cyberup.assessments import scoring
from cyberup.assessments.models import Answer, Assessment
from cyberup.core.tenancy import set_db_context_for_user, system_context
from cyberup.frameworks.loader import load_file
from cyberup.frameworks.models import Framework


@pytest.fixture
def framework(tmp_path, db):  # type: ignore[no-untyped-def]
    path = tmp_path / "t" / "v1.yaml"
    path.parent.mkdir()
    path.write_text(
        "code: test\nversion: '1'\nname: Test\nkind: maturity\nanswer_type: scale_0_5\n"
        "sections:\n"
        "  - name: A\n    requirements:\n"
        "      - {ref: A1, text: a1, weight: 2}\n      - {ref: A2, text: a2}\n"
        "  - name: B\n    requirements:\n      - {ref: B1, text: b1}\n"
    )
    return load_file(path)[0]


def _url(org, *parts):  # type: ignore[no-untyped-def]
    return "/".join([f"/o/{org.slug}/evaluations", *[str(p) for p in parts]]) + "/"


@pytest.mark.django_db
def test_parcours_evaluation(member_client, org_a, framework: Framework) -> None:  # type: ignore[no-untyped-def]
    client = member_client("dirigeant")
    response = client.post(_url(org_a, "nouvelle"), {"framework": framework.pk})
    assert response.status_code == 302
    with system_context():
        assessment = Assessment.objects.get()
    reqs = {r.ref: r for r in framework.requirements.all()}
    for ref, value in (("A1", "5"), ("A2", "1"), ("B1", "na")):
        r = client.post(
            _url(org_a, assessment.pk, "reponses", reqs[ref].pk),
            {"value": value, "comment": ""},
            HTTP_HX_REQUEST="true",
        )
        assert r.status_code == 200
    assert client.get(_url(org_a, assessment.pk)).status_code == 200

    client.post(_url(org_a, assessment.pk, "valider"))
    with system_context():
        assessment.refresh_from_db()
    # (5*2 + 1*1) / (5*2 + 5*1) = 11/15 = 73,3 % ; B1 non applicable
    assert assessment.score == Decimal("73.3")
    assert assessment.status == Assessment.Status.VALIDATED
    # Plus de modification après validation.
    r = client.post(_url(org_a, assessment.pk, "reponses", reqs["A2"].pk), {"value": "5"})
    assert r.status_code == 403


@pytest.mark.django_db
def test_validation_refusee_si_incomplete(member_client, org_a, framework) -> None:  # type: ignore[no-untyped-def]
    client = member_client("dirigeant")
    client.post(_url(org_a, "nouvelle"), {"framework": framework.pk})
    with system_context():
        assessment = Assessment.objects.get()
    client.post(_url(org_a, assessment.pk, "valider"))
    with system_context():
        assessment.refresh_from_db()
    assert assessment.status == Assessment.Status.IN_PROGRESS


@pytest.mark.django_db
def test_contributeur_ne_valide_pas(member_client, org_a, framework) -> None:  # type: ignore[no-untyped-def]
    client = member_client("contributeur")
    client.post(_url(org_a, "nouvelle"), {"framework": framework.pk})
    with system_context():
        assessment = Assessment.objects.get()
    assert client.post(_url(org_a, assessment.pk, "valider")).status_code == 403


@pytest.mark.django_db
def test_valeur_hors_echelle_refusee(member_client, org_a, framework) -> None:  # type: ignore[no-untyped-def]
    client = member_client("contributeur")
    client.post(_url(org_a, "nouvelle"), {"framework": framework.pk})
    with system_context():
        assessment = Assessment.objects.get()
    req = framework.requirements.first()
    assert (
        client.post(_url(org_a, assessment.pk, "reponses", req.pk), {"value": "9"}).status_code
        == 404
    )


@pytest.mark.django_db
def test_evaluation_d_un_autre_client_invisible(member_client, org_a, org_b, framework) -> None:  # type: ignore[no-untyped-def]
    other = make_user("b@b.fr")
    add_member(other, org_b, "dirigeant")
    with system_context():
        foreign = Assessment.objects.create(organization=org_b, framework=framework, title="B")
    client = member_client("consultant")
    assert client.get(_url(org_a, foreign.pk)).status_code == 404
    # Même avec une requête Python sans filtre, PostgreSQL ne renvoie rien.
    set_db_context_for_user(client.user)
    assert not Assessment.objects.filter(pk=foreign.pk).exists()


@pytest.mark.django_db
def test_calcul_des_ecarts(framework) -> None:  # type: ignore[no-untyped-def]
    org = make_org("Calc")
    with system_context():
        a = Assessment.objects.create(organization=org, framework=framework, title="x")
        reqs = list(framework.requirements.all())
        Answer.objects.create(organization=org, assessment=a, requirement=reqs[0], value=2)
        Answer.objects.create(organization=org, assessment=a, requirement=reqs[1], value=4)
        result = scoring.compute(a)
    assert [len(s.gaps) for s in result.sections] == [1, 0]
    assert result.answered == 2 and result.total == 3
