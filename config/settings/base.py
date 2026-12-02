"""Réglages communs à tous les environnements.

Les variables d'environnement ne sont lues QUE dans ce dossier (voir .env.example).
"""

from pathlib import Path

import environ
from django.utils.csp import CSP

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env()
# En dev, le fichier .env est lu s'il existe. En prod, les variables viennent du système.
environ.Env.read_env(BASE_DIR / ".env", overwrite=False)

# --- Secrets et hôtes (aucune valeur par défaut : démarrage impossible s'ils manquent) ---
SECRET_KEY = env("DJANGO_SECRET_KEY")
SECRET_KEY_FALLBACKS = env.list("DJANGO_SECRET_KEY_FALLBACKS", default=[])
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS")
SITE_URL = env("SITE_URL")
ADMIN_URL = env("ADMIN_URL", default="gestion-interne/")
# Contact de signalement des vulnérabilités (security.txt, SECURITY.md)
SECURITY_CONTACT = env("SECURITY_CONTACT", default="mailto:suisse.anthony31@gmail.com")

DEBUG = False

# --- Applications ---
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "allauth",
    "allauth.account",
    "allauth.mfa",
    # CyberUp
    "cyberup.core",
    "cyberup.accounts",
    "cyberup.audit",
    "cyberup.organizations",
    "cyberup.frameworks",
    "cyberup.assessments",
    "cyberup.risks",
    "cyberup.actions",
    "cyberup.evidence",
    "cyberup.policies",
    "cyberup.privacy",
    "cyberup.reporting",
    "cyberup.imports",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "cyberup.core.middleware.TenantContextMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "cyberup.accounts.middleware.IdleTimeoutMiddleware",
    "cyberup.accounts.middleware.EnforceMFAMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.csp",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# --- Base de données (ADR 0002) ---
DATABASES = {
    "default": env.db("DATABASE_URL"),
    "owner": env.db("DATABASE_MIGRATE_URL"),
}
DATABASES["default"]["ATOMIC_REQUESTS"] = True  # nécessaire au SET LOCAL du RLS (phase 2)
DATABASE_ROUTERS = ["config.db_router.MigrationRouter"]
MIGRATION_DATABASE_ALIAS = "owner"
# Nom du compte applicatif PostgreSQL, utilisé par les migrations pour poser les droits.
DB_APP_ROLE = env("DB_APP_ROLE", default="cyberup_app")

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"  # nos modèles utilisent UUIDv7

# --- Authentification (django-allauth, ADR 0003) ---
AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
    "allauth.account.auth_backends.AuthenticationBackend",
]
LOGIN_URL = "account_login"
LOGIN_REDIRECT_URL = "home"
ACCOUNT_ADAPTER = "cyberup.accounts.adapters.AccountAdapter"
ACCOUNT_LOGIN_METHODS = {"email"}
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*"]
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_EMAIL_VERIFICATION = "none"  # l'e-mail est vérifié par le lien d'invitation
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_SESSION_REMEMBER = False
ACCOUNT_LOGOUT_ON_GET = False
ACCOUNT_LOGOUT_ON_PASSWORD_CHANGE = True
ACCOUNT_LOGIN_ON_PASSWORD_RESET = False
ACCOUNT_PREVENT_ENUMERATION = True
ACCOUNT_REAUTHENTICATION_TIMEOUT = 300  # nouvelle authentification avant action sensible
ACCOUNT_EMAIL_SUBJECT_PREFIX = "[CyberUp] "
ACCOUNT_RATE_LIMITS = {
    "login": "30/m/ip",
    "login_failed": "5/5m/key,20/5m/ip",
    "reset_password": "5/m/ip,3/15m/key",
    "reauthenticate": "5/5m/user",
}
MFA_ADAPTER = "cyberup.accounts.adapters.MFAAdapter"
MFA_SUPPORTED_TYPES = ["totp", "recovery_codes", "webauthn"]
MFA_TOTP_ISSUER = "CyberUp"
MFA_PASSKEY_LOGIN_ENABLED = False  # la passkey sert de second facteur
MFA_ENCRYPTION_KEY = env("MFA_ENCRYPTION_KEY")
INVITATION_VALIDITY_DAYS = 7
SESSION_IDLE_TIMEOUT = 30 * 60  # déconnexion après 30 min d'inactivité
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- Sessions et cookies ---
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 60 * 60 * 8  # 8 h maximum, même actif
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"

# --- En-têtes de sécurité ---
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
# CSP stricte : tout vient du site lui-même, aucun CDN, scripts en ligne interdits.
SECURE_CSP = {
    "default-src": [CSP.SELF],
    "script-src": [CSP.SELF, CSP.NONCE],
    "style-src": [CSP.SELF],
    "img-src": [CSP.SELF, "data:"],
    "font-src": [CSP.SELF],
    "connect-src": [CSP.SELF],
    "form-action": [CSP.SELF],
    "frame-ancestors": [CSP.NONE],
    "base-uri": [CSP.NONE],
    "object-src": [CSP.NONE],
}

# --- Langue et fuseau ---
LANGUAGE_CODE = "fr"
LANGUAGES = [("fr", "Français")]
TIME_ZONE = "Europe/Paris"
USE_I18N = True
USE_TZ = True
LOCALE_PATHS = [BASE_DIR / "locale"]

# --- Fichiers statiques ---
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# --- Fichiers déposés (preuves) : jamais servis directement, uniquement via Django ---
MEDIA_ROOT = BASE_DIR / "media"
EVIDENCE_MAX_SIZE = 20 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
STORAGE_ENDPOINT = env("STORAGE_ENDPOINT", default="")
if STORAGE_ENDPOINT:
    # Production : stockage objet S3 compatible (OVHcloud / Scaleway), bucket privé.
    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                "endpoint_url": STORAGE_ENDPOINT,
                "bucket_name": env("STORAGE_BUCKET"),
                "access_key": env("STORAGE_ACCESS_KEY"),
                "secret_key": env("STORAGE_SECRET_KEY"),
                "region_name": env("STORAGE_REGION", default=None),
                "default_acl": "private",
                "querystring_auth": True,
                "file_overwrite": False,
                "object_parameters": {"ServerSideEncryption": "AES256"},
            },
        },
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }

# --- E-mails (format MAILERS de Django 6.1) ---
_mail = env.email_url("EMAIL_URL")
MAILERS = {
    "default": {
        "BACKEND": _mail["EMAIL_BACKEND"],
        "OPTIONS": {
            "host": _mail.get("EMAIL_HOST", "localhost"),
            "port": _mail.get("EMAIL_PORT", 25),
            "username": _mail.get("EMAIL_HOST_USER", ""),
            "password": _mail.get("EMAIL_HOST_PASSWORD", ""),
            "use_tls": _mail.get("EMAIL_USE_TLS", False),
            "use_ssl": _mail.get("EMAIL_USE_SSL", False),
            "timeout": 10,
        },
    },
}
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL")

# --- Journalisation (jamais de données sensibles dans les logs) ---
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}
