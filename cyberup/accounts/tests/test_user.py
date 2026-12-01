import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError

User = get_user_model()


@pytest.mark.django_db
def test_creation_utilisateur_avec_email_normalise() -> None:
    user = User.objects.create_user("Jean.Dupont@Exemple.FR", "un-mot-de-passe-long")
    assert user.email == "jean.dupont@exemple.fr"
    assert user.id.version == 7
    assert user.check_password("un-mot-de-passe-long")
    assert not user.is_staff


@pytest.mark.django_db
def test_email_unique_sans_tenir_compte_de_la_casse() -> None:
    User.objects.create_user("jean@exemple.fr", "un-mot-de-passe-long")
    with pytest.raises(IntegrityError):
        User.objects.create(email="JEAN@exemple.fr")


def test_email_obligatoire() -> None:
    with pytest.raises(ValueError):
        User.objects.create_user("", "x")
