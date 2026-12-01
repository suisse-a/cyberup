from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from cyberup.frameworks.loader import FrameworkError, load_directory


class Command(BaseCommand):
    help = "Charge les référentiels de content/frameworks/ (idempotent, versions immuables)."

    def handle(self, *args: Any, **options: Any) -> None:
        try:
            results = load_directory(Path(settings.BASE_DIR) / "content" / "frameworks")
        except FrameworkError as error:
            raise CommandError(str(error)) from error
        for framework, created in results:
            state = "ajouté" if created else "déjà présent"
            self.stdout.write(f"{framework} : {state} ({framework.requirements.count()} exigences)")
