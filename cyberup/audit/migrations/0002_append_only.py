"""Journal en ajout seul : le compte applicatif ne peut ni modifier ni supprimer."""

from django.conf import settings
from django.db import migrations

ROLE = settings.DB_APP_ROLE


class Migration(migrations.Migration):
    dependencies = [("audit", "0001_initial")]

    operations = [
        migrations.RunSQL(
            sql=f'REVOKE UPDATE, DELETE, TRUNCATE ON audit_auditlog FROM "{ROLE}";',
            reverse_sql=f'GRANT UPDATE, DELETE ON audit_auditlog TO "{ROLE}";',
        ),
    ]
