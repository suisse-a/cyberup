"""Importe un domaine d'une sauvegarde CISO Assistant dans un client CyberUp.

Simulation par défaut ; ajouter --appliquer pour enregistrer.

    python manage.py import_ciso_assistant sauvegarde.json.gz --domaine "Client A" --client client-a
"""

from pathlib import Path
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser

from cyberup.core.tenancy import system_context
from cyberup.imports.ciso_assistant import Dump, import_folder, load_dump
from cyberup.organizations.models import Organization


class Command(BaseCommand):
    help = "Importe les risques et mesures d'un domaine CISO Assistant (simulation par défaut)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("fichier", type=Path, help="Sauvegarde JSON (.json ou .json.gz)")
        parser.add_argument("--domaine", help="Nom du domaine (dossier) CISO Assistant")
        parser.add_argument("--client", help="Identifiant (slug) du client CyberUp")
        parser.add_argument("--appliquer", action="store_true", help="Enregistrer pour de bon")
        parser.add_argument("--lister", action="store_true", help="Lister les domaines et quitter")

    def handle(self, *args: Any, **options: Any) -> None:
        try:
            dump = Dump(load_dump(options["fichier"]))
        except (OSError, ValueError) as error:
            raise CommandError(f"Lecture impossible : {error}") from error

        if options["lister"]:
            for name in sorted(dump.folders().values()):
                self.stdout.write(name)
            return
        if not options["domaine"] or not options["client"]:
            raise CommandError("--domaine et --client sont obligatoires (ou --lister).")

        with system_context():
            try:
                org = Organization.objects.get(slug=options["client"])
            except Organization.DoesNotExist as error:
                raise CommandError(f"Client « {options['client']} » introuvable.") from error
            try:
                report = import_folder(
                    dump,
                    folder_name=options["domaine"],
                    organization=org,
                    apply=options["appliquer"],
                )
            except ValueError as error:
                raise CommandError(str(error)) from error

        mode = "IMPORT ENREGISTRÉ" if options["appliquer"] else "SIMULATION (rien n'est enregistré)"
        self.stdout.write(f"{mode} : {options['domaine']} → {org.name}")
        for line in report.lines():
            self.stdout.write(f"  {line}")
        if not options["appliquer"]:
            self.stdout.write("Relancer avec --appliquer pour enregistrer.")
