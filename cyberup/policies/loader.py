"""Chargement des modèles de politiques : content/policy_templates/<code>.md.

En-tête obligatoire (avant le contenu Markdown) :
---
title: Charte informatique
category: Organisation
version: "1"
---
"""

import hashlib
from pathlib import Path

import yaml
from django.db import transaction

from .models import PolicyTemplate


class TemplateError(Exception):
    pass


@transaction.atomic
def load_template(path: Path) -> tuple[PolicyTemplate, bool]:
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---\n"):
        raise TemplateError(f"{path} : en-tête --- manquant")
    _, header, body = raw.split("---\n", 2)
    meta = yaml.safe_load(header)
    content_hash = hashlib.sha256(raw.encode()).hexdigest()
    code, version = path.stem, str(meta["version"])
    existing = PolicyTemplate.objects.filter(code=code, version=version).first()
    if existing:
        if existing.content_hash != content_hash:
            raise TemplateError(f"{path} : version {version} déjà publiée avec un autre contenu")
        return existing, False
    template = PolicyTemplate.objects.create(
        code=code,
        version=version,
        title=meta["title"],
        category=meta.get("category", ""),
        body=body.strip() + "\n",
        content_hash=content_hash,
    )
    return template, True


def load_directory(directory: Path) -> list[tuple[PolicyTemplate, bool]]:
    return [load_template(p) for p in sorted(directory.glob("*.md"))]
