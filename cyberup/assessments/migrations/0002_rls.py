from django.db import migrations

from cyberup.core.rls import enable_tenant_rls


class Migration(migrations.Migration):
    dependencies = [("assessments", "0001_initial"), ("core", "0002_rls_functions")]
    operations = [
        enable_tenant_rls("assessments_assessment"),
        enable_tenant_rls("assessments_answer"),
    ]
