from django.db import migrations

from cyberup.core.rls import enable_tenant_rls


class Migration(migrations.Migration):
    dependencies = [("privacy", "0001_initial"), ("core", "0002_rls_functions")]
    operations = [enable_tenant_rls("privacy_processingactivity")]
