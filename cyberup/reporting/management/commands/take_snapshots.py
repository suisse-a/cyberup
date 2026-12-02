"""Relevé mensuel des indicateurs de tous les clients actifs (à lancer par cron, ex. le 1er)."""

from typing import Any

from django.core.management.base import BaseCommand

from cyberup.core.tenancy import system_context
from cyberup.organizations.models import Organization
from cyberup.reporting.services import take_snapshot


class Command(BaseCommand):
    help = "Fige les indicateurs du mois en cours pour chaque client actif."

    def handle(self, *args: Any, **options: Any) -> None:
        count = 0
        with system_context():
            for org in Organization.objects.filter(is_active=True):
                take_snapshot(org)
                count += 1
        self.stdout.write(f"{count} relevé(s) enregistré(s).")
