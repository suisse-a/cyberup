"""Routeur de bases de données (voir ADR 0002).

Deux alias pointent vers la même base PostgreSQL :
- ``default`` : compte applicatif ``cyberup_app``, soumis au RLS. Toutes les requêtes.
- ``owner``   : compte propriétaire des tables. Uniquement pour les migrations.

Les migrations ne sont autorisées que sur l'alias ``MIGRATION_DATABASE_ALIAS``.
Un ``manage.py migrate`` sans ``--database=owner`` ne fait donc rien, et l'application
n'a jamais les droits de modifier le schéma.
"""

from typing import Any

from django.conf import settings


class MigrationRouter:
    def allow_migrate(self, db: str, app_label: str, **hints: Any) -> bool:
        return db == settings.MIGRATION_DATABASE_ALIAS
