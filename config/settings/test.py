"""Tests (pytest).

pytest-django crée une base de test avec le compte PROPRIÉTAIRE et y applique les
migrations. Les tests s'exécutent ensuite avec le compte applicatif soumis au RLS,
grâce à un ``SET ROLE`` posé par ``conftest.py``. Les tests voient donc exactement
ce que voit l'application en production.
"""

from .base import *  # noqa: F403
from .base import DATABASES

DATABASES["default"] = {**DATABASES["owner"], "ATOMIC_REQUESTS": True}
DATABASES["owner"] = {**DATABASES["owner"], "TEST": {"MIRROR": "default"}}
MIGRATION_DATABASE_ALIAS = "default"

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # tests plus rapides
MAILERS = {"default": {"BACKEND": "django.core.mail.backends.locmem.EmailBackend"}}

import tempfile  # noqa: E402
from pathlib import Path  # noqa: E402

MEDIA_ROOT = Path(tempfile.gettempdir()) / "cyberup-test-media"
