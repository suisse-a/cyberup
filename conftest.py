"""Configuration pytest commune.

Les tests tournent avec le compte applicatif soumis au RLS (voir config/settings/test.py) :
la base de test est créée et migrée par le propriétaire, puis chaque test bascule sur
``cyberup_app`` dans sa transaction. ``SET LOCAL`` est annulé au rollback de fin de test.
"""

import pytest
from django.conf import settings
from django.db import connection


@pytest.fixture(autouse=True)
def _run_as_app_role(request: pytest.FixtureRequest) -> None:
    if request.node.get_closest_marker("django_db") is None:
        return
    if request.node.get_closest_marker("as_owner") is not None:
        return
    request.getfixturevalue("db")
    with connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL ROLE "{settings.DB_APP_ROLE}"')
