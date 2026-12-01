"""Développement local : DEBUG activé, cookies non sécurisés (http://localhost)."""

from .base import *  # noqa: F403

DEBUG = True
MFA_WEBAUTHN_ALLOW_INSECURE_ORIGIN = True  # passkeys sur http://localhost
