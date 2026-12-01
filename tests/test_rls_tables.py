"""Toute table portant un organization_id doit avoir le RLS activé (garde-fou global)."""

import pytest
from django.db import connection


@pytest.mark.django_db
@pytest.mark.as_owner
def test_toutes_les_tables_client_ont_le_rls() -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT c.relname
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relkind = 'r'
              AND NOT c.relrowsecurity
              AND EXISTS (
                SELECT 1 FROM information_schema.columns col
                WHERE col.table_name = c.relname AND col.column_name = 'organization_id'
              )
              AND c.relname <> 'audit_auditlog'
            """
        )
        missing = [row[0] for row in cursor.fetchall()]
    assert missing == [], f"Tables sans RLS : {missing}"
