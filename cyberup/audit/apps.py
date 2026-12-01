from django.apps import AppConfig


class AuditConfig(AppConfig):
    name = "cyberup.audit"
    label = "audit"
    verbose_name = "Journal d'audit"

    def ready(self) -> None:
        from . import receivers  # noqa: F401  (connexion des signaux)
