from django.db import migrations

from cyberup.core.rls import enable_tenant_rls


class Migration(migrations.Migration):
    dependencies = [
        ("actions", "0005_actionprocessing_processing_and_more"),
        ("core", "0002_rls_functions"),
    ]
    operations = [enable_tenant_rls("actions_actionprocessing")]
