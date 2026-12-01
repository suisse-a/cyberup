"""Le cloisonnement est garanti par PostgreSQL, même si le code Python oublie un filtre."""

import pytest
from django.db import ProgrammingError, transaction

from conftest import add_member, make_user
from cyberup.core.tenancy import clear_db_context, set_db_context_for_user, system_context
from cyberup.organizations.models import Invitation, Membership, Organization


@pytest.fixture
def setup(org_a, org_b):  # type: ignore[no-untyped-def]
    alice = make_user("alice@a.fr")
    bob = make_user("bob@b.fr")
    add_member(alice, org_a, "dirigeant")
    add_member(bob, org_b, "dirigeant")
    return alice, bob


@pytest.mark.django_db
def test_sans_contexte_rien_n_est_visible(setup) -> None:  # type: ignore[no-untyped-def]
    clear_db_context()
    assert Organization.objects.count() == 0
    assert Membership.objects.count() == 0


@pytest.mark.django_db
def test_un_utilisateur_ne_voit_que_ses_clients(setup, org_a) -> None:  # type: ignore[no-untyped-def]
    alice, _ = setup
    set_db_context_for_user(alice)
    assert list(Organization.objects.all()) == [org_a]
    # Requête volontairement SANS filtre : PostgreSQL masque quand même le client B.
    assert set(Membership.objects.values_list("organization_id", flat=True)) == {org_a.pk}


@pytest.mark.django_db
def test_insertion_dans_un_autre_client_refusee(setup, org_b) -> None:  # type: ignore[no-untyped-def]
    alice, _ = setup
    set_db_context_for_user(alice)
    with pytest.raises(ProgrammingError), transaction.atomic():
        Membership.objects.create(user=alice, organization=org_b, role="consultant")


@pytest.mark.django_db
def test_invitations_cloisonnees(setup, org_a, org_b) -> None:  # type: ignore[no-untyped-def]
    from django.utils import timezone

    alice, _ = setup
    with system_context():
        Invitation.objects.create(
            organization=org_b,
            email="x@b.fr",
            role="salarie",
            token_hash="b" * 64,
            expires_at=timezone.now(),
        )
    set_db_context_for_user(alice)
    assert Invitation.objects.count() == 0


@pytest.mark.django_db
def test_membre_desactive_perd_l_acces(setup, org_a) -> None:  # type: ignore[no-untyped-def]
    alice, _ = setup
    with system_context():
        Membership.objects.filter(user=alice).update(is_active=False)
    set_db_context_for_user(alice)
    assert Organization.objects.count() == 0


@pytest.mark.django_db
def test_contexte_systeme_voit_tout(setup) -> None:  # type: ignore[no-untyped-def]
    clear_db_context()
    with system_context():
        assert Organization.objects.count() == 2
    assert Organization.objects.count() == 0  # cloisonnement rétabli en sortie
