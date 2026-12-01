from django.db import migrations

from cyberup.core.rls import enable_tenant_rls


class Migration(migrations.Migration):
    dependencies = [("actions", "0002_initial"), ("core", "0002_rls_functions")]
    operations = [
        enable_tenant_rls("actions_action"),
        enable_tenant_rls("actions_actionrisk"),
        enable_tenant_rls("actions_actionanswer"),
    ]
