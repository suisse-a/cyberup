from django.db import migrations

from cyberup.core.rls import enable_tenant_rls


class Migration(migrations.Migration):
    dependencies = [("reporting", "0001_initial"), ("core", "0002_rls_functions")]
    operations = [
        enable_tenant_rls("reporting_indicatorsnapshot"),
        enable_tenant_rls("reporting_report"),
        # Un rapport remis est une pièce : il ne se modifie pas.
        migrations.RunSQL(
            sql="""
                CREATE OR REPLACE FUNCTION cyberup_report_immutable() RETURNS trigger
                LANGUAGE plpgsql AS $$
                BEGIN
                  RAISE EXCEPTION 'Un rapport archivé est immuable';
                END $$;
                CREATE TRIGGER report_immutable BEFORE UPDATE ON reporting_report
                  FOR EACH ROW EXECUTE FUNCTION cyberup_report_immutable();
            """,
            reverse_sql="""
                DROP TRIGGER IF EXISTS report_immutable ON reporting_report;
                DROP FUNCTION IF EXISTS cyberup_report_immutable();
            """,
        ),
    ]
