from django.db import migrations

from cyberup.core.rls import enable_tenant_rls


class Migration(migrations.Migration):
    dependencies = [("policies", "0001_initial"), ("core", "0002_rls_functions")]
    operations = [
        enable_tenant_rls("policies_policy"),
        enable_tenant_rls("policies_policyversion"),
        enable_tenant_rls("policies_acknowledgment"),
        # Une version approuvée ou publiée n'est plus modifiable (contenu figé).
        migrations.RunSQL(
            sql="""
                CREATE OR REPLACE FUNCTION cyberup_policy_version_immutable() RETURNS trigger
                LANGUAGE plpgsql AS $$
                BEGIN
                  IF OLD.status <> 'draft' AND NEW.body IS DISTINCT FROM OLD.body THEN
                    RAISE EXCEPTION 'Une version approuvée ou publiée est immuable';
                  END IF;
                  RETURN NEW;
                END $$;
                CREATE TRIGGER policy_version_immutable BEFORE UPDATE ON policies_policyversion
                  FOR EACH ROW EXECUTE FUNCTION cyberup_policy_version_immutable();
            """,
            reverse_sql="""
                DROP TRIGGER IF EXISTS policy_version_immutable ON policies_policyversion;
                DROP FUNCTION IF EXISTS cyberup_policy_version_immutable();
            """,
        ),
    ]
