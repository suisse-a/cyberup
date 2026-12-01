from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from cyberup.policies.loader import TemplateError, load_directory


class Command(BaseCommand):
    help = "Charge les modèles de politiques de content/policy_templates/ (versions immuables)."

    def handle(self, *args: Any, **options: Any) -> None:
        try:
            results = load_directory(Path(settings.BASE_DIR) / "content" / "policy_templates")
        except TemplateError as error:
            raise CommandError(str(error)) from error
        for template, created in results:
            self.stdout.write(f"{template} : {'ajouté' if created else 'déjà présent'}")
