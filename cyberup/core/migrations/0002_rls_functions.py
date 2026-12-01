"""Fonctions SQL du cloisonnement par client (ADR 0002).

À chaque requête HTTP, Django renseigne trois variables de session PostgreSQL :
- app.user_id : l'utilisateur connecté ;
- app.org_ids : les organisations dont il est membre actif ;
- app.system  : 'on' uniquement dans un contexte système explicite
  (core.tenancy.system_context), par exemple l'acceptation d'une invitation.

Les politiques RLS de chaque table métier s'appuient sur ces fonctions.
"""

from django.db import migrations

SQL = """
CREATE OR REPLACE FUNCTION cyberup_user_id() RETURNS uuid
  LANGUAGE sql STABLE AS
  $$ SELECT NULLIF(current_setting('app.user_id', true), '')::uuid $$;

CREATE OR REPLACE FUNCTION cyberup_org_ids() RETURNS uuid[]
  LANGUAGE sql STABLE AS
  $$ SELECT COALESCE(NULLIF(current_setting('app.org_ids', true), ''), '{}')::uuid[] $$;

CREATE OR REPLACE FUNCTION cyberup_is_system() RETURNS boolean
  LANGUAGE sql STABLE AS
  $$ SELECT COALESCE(current_setting('app.system', true), '') = 'on' $$;
"""

REVERSE = """
DROP FUNCTION IF EXISTS cyberup_user_id();
DROP FUNCTION IF EXISTS cyberup_org_ids();
DROP FUNCTION IF EXISTS cyberup_is_system();
"""


class Migration(migrations.Migration):
    dependencies = [("core", "0001_app_role_privileges")]
    operations = [migrations.RunSQL(sql=SQL, reverse_sql=REVERSE)]
