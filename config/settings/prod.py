"""Production : HTTPS obligatoire, cookies sécurisés, HSTS."""

from .base import *  # noqa: F403

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")  # derrière Caddy
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_NAME = "__Host-sessionid"
CSRF_COOKIE_NAME = "__Host-csrftoken"
SECURE_HSTS_SECONDS = 60 * 60 * 24 * 365
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = False  # à activer une fois le domaine stabilisé
AUDIT_TRUST_X_FORWARDED_FOR = True  # Caddy ajoute X-Forwarded-For

# Sonde de santé interne au conteneur (HEALTHCHECK Docker, supervision) : HTTP direct, sans Caddy.
SECURE_REDIRECT_EXEMPT = [r"^sante/$"]
ALLOWED_HOSTS = [*ALLOWED_HOSTS, "127.0.0.1"]  # noqa: F405
