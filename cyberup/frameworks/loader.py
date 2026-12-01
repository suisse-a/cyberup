"""Chargement des référentiels YAML (content/frameworks/<code>/v<version>.yaml)."""

import hashlib
from pathlib import Path
from typing import Any

import yaml
from django.db import transaction

from .models import AnswerType, Framework, Requirement

REQUIRED_KEYS = {"code", "version", "name", "kind", "sections"}


class FrameworkError(Exception):
    pass


def _validate(data: dict[str, Any], path: Path) -> None:
    missing = REQUIRED_KEYS - data.keys()
    if missing:
        raise FrameworkError(f"{path} : clés manquantes {sorted(missing)}")
    refs: set[str] = set()
    for section in data["sections"]:
        for req in section["requirements"]:
            if req["ref"] in refs:
                raise FrameworkError(f"{path} : référence en double {req['ref']}")
            refs.add(req["ref"])
            if req.get("answer_type", data.get("answer_type")) not in AnswerType.values:
                raise FrameworkError(f"{path} : type de réponse invalide pour {req['ref']}")


@transaction.atomic
def load_file(path: Path) -> tuple[Framework, bool]:
    """Charge un fichier. Retourne (référentiel, créé ?). Refuse de modifier une version."""
    raw = path.read_bytes()
    content_hash = hashlib.sha256(raw).hexdigest()
    data = yaml.safe_load(raw)
    _validate(data, path)
    existing = Framework.objects.filter(code=data["code"], version=str(data["version"])).first()
    if existing:
        if existing.content_hash != content_hash:
            raise FrameworkError(
                f"{path} : la version {data['version']} de {data['code']} existe déjà avec un "
                "contenu différent. Une version publiée est immuable : créez une nouvelle version."
            )
        return existing, False
    framework = Framework.objects.create(
        code=data["code"],
        version=str(data["version"]),
        name=data["name"],
        kind=data["kind"],
        description=data.get("description", ""),
        source=data.get("source", ""),
        license=data.get("license", ""),
        content_hash=content_hash,
    )
    order = 0
    for section in data["sections"]:
        for req in section["requirements"]:
            order += 1
            Requirement.objects.create(
                framework=framework,
                ref=req["ref"],
                section=section["name"],
                text=req["text"].strip(),
                guidance=req.get("guidance", "").strip(),
                answer_type=req.get("answer_type", data.get("answer_type")),
                weight=req.get("weight", 1),
                order=order,
            )
    return framework, True


def load_directory(directory: Path) -> list[tuple[Framework, bool]]:
    return [load_file(p) for p in sorted(directory.glob("*/*.yaml"))]
