"""Aide à l'écriture des migrations RLS.

Usage dans une migration, juste après la création de la table :

    from cyberup.core.rls import enable_tenant_rls
    operations = [..., enable_tenant_rls("risks_risk")]
"""

from django.db import migrations


def enable_tenant_rls(table: str, *, column: str = "organization_id") -> migrations.RunSQL:
    """Active le RLS : une ligne n'est visible et modifiable que pour les membres du client."""
    condition = f"({column} = ANY (cyberup_org_ids()) OR cyberup_is_system())"
    return migrations.RunSQL(
        sql=f"""
            ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;
            CREATE POLICY tenant_isolation ON {table}
              USING {condition} WITH CHECK {condition};
        """,
        reverse_sql=f"""
            DROP POLICY IF EXISTS tenant_isolation ON {table};
            ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;
        """,
    )
