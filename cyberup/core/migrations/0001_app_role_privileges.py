"""Droits du compte applicatif sur les tables (ADR 0002).

Cette migration s'exécute AVANT toutes les autres (run_before) : chaque table créée
ensuite par le propriétaire est automatiquement accessible en lecture et en écriture au
compte applicatif, mais jamais modifiable dans sa structure. Les restrictions plus fines
(journal en ajout seul, RLS) sont posées par les migrations des modules concernés.

Prérequis : le rôle existe déjà (créé par deploy/dev/initdb en dev, par le
provisionnement du serveur en prod, par la CI pour les tests).
"""

from django.conf import settings
from django.db import migrations


def _sql(grant: bool) -> str:
    role = settings.DB_APP_ROLE
    if grant:
        return f"""
            ALTER DEFAULT PRIVILEGES IN SCHEMA public
              GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "{role}";
            ALTER DEFAULT PRIVILEGES IN SCHEMA public
              GRANT USAGE, SELECT ON SEQUENCES TO "{role}";
            GRANT USAGE ON SCHEMA public TO "{role}";
            -- Créée par Django avant toute migration : lecture seule pour l'application.
            GRANT SELECT ON django_migrations TO "{role}";
        """
    return f"""
        ALTER DEFAULT PRIVILEGES IN SCHEMA public
          REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM "{role}";
        ALTER DEFAULT PRIVILEGES IN SCHEMA public
          REVOKE USAGE, SELECT ON SEQUENCES FROM "{role}";
        REVOKE SELECT ON django_migrations FROM "{role}";
    """


class Migration(migrations.Migration):
    initial = True
    dependencies: list[tuple[str, str]] = []
    run_before = [("contenttypes", "0001_initial")]

    operations = [
        migrations.RunSQL(sql=_sql(grant=True), reverse_sql=_sql(grant=False)),
    ]
