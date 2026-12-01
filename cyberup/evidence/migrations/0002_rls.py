from django.db import migrations

from cyberup.core.rls import enable_tenant_rls


class Migration(migrations.Migration):
    dependencies = [("evidence", "0001_initial"), ("core", "0002_rls_functions")]
    operations = [
        enable_tenant_rls("evidence_evidence"),
        enable_tenant_rls("evidence_evidencelink"),
        # Une preuve est immuable : le compte applicatif ne peut pas modifier son fichier,
        # son empreinte ni sa taille (seuls statut, titre, description et validité bougent).
        migrations.RunSQL(
            sql="""
                CREATE OR REPLACE FUNCTION cyberup_evidence_immutable() RETURNS trigger
                LANGUAGE plpgsql AS $$
                BEGIN
                  IF NEW.file IS DISTINCT FROM OLD.file
                     OR NEW.sha256 IS DISTINCT FROM OLD.sha256
                     OR NEW.size IS DISTINCT FROM OLD.size
                     OR NEW.organization_id IS DISTINCT FROM OLD.organization_id THEN
                    RAISE EXCEPTION 'Une preuve déposée est immuable';
                  END IF;
                  RETURN NEW;
                END $$;
                CREATE TRIGGER evidence_immutable BEFORE UPDATE ON evidence_evidence
                  FOR EACH ROW EXECUTE FUNCTION cyberup_evidence_immutable();
            """,
            reverse_sql="""
                DROP TRIGGER IF EXISTS evidence_immutable ON evidence_evidence;
                DROP FUNCTION IF EXISTS cyberup_evidence_immutable();
            """,
        ),
    ]
