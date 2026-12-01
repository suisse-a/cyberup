"""Cloisonnement des tables clients, membres et invitations (ADR 0002)."""

from django.db import migrations

from cyberup.core.rls import enable_tenant_rls

MEMBERSHIP_SQL = """
ALTER TABLE organizations_membership ENABLE ROW LEVEL SECURITY;
-- Lecture : ses propres appartenances (pour calculer app.org_ids) et les membres
-- des clients dont on est membre.
CREATE POLICY membership_read ON organizations_membership FOR SELECT
  USING (user_id = cyberup_user_id() OR organization_id = ANY (cyberup_org_ids())
         OR cyberup_is_system());
CREATE POLICY membership_insert ON organizations_membership FOR INSERT
  WITH CHECK (organization_id = ANY (cyberup_org_ids()) OR cyberup_is_system());
CREATE POLICY membership_update ON organizations_membership FOR UPDATE
  USING (organization_id = ANY (cyberup_org_ids()) OR cyberup_is_system())
  WITH CHECK (organization_id = ANY (cyberup_org_ids()) OR cyberup_is_system());
"""

MEMBERSHIP_REVERSE = """
DROP POLICY IF EXISTS membership_read ON organizations_membership;
DROP POLICY IF EXISTS membership_insert ON organizations_membership;
DROP POLICY IF EXISTS membership_update ON organizations_membership;
ALTER TABLE organizations_membership DISABLE ROW LEVEL SECURITY;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("organizations", "0001_initial"),
        ("core", "0002_rls_functions"),
    ]

    operations = [
        enable_tenant_rls("organizations_organization", column="id"),
        migrations.RunSQL(sql=MEMBERSHIP_SQL, reverse_sql=MEMBERSHIP_REVERSE),
        enable_tenant_rls("organizations_invitation"),
    ]
