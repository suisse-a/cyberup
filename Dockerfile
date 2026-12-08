# Image de production CyberUp.
# Construite localement par scripts/deploy.sh et scannée par Trivy dans la CI.
# Aucun secret dans l'image : tout passe par l'environnement à l'exécution.

FROM python:3.15-slim-trixie@sha256:08a4c22c92b79ec821a7ad49768480039ee5b7accac3955228e75366e30abc8e AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv

# --- Dépendances Python ---
FROM base AS build
COPY --from=astral/uv:0.11.32@sha256:df4cae8f3a96d175e2e5f992e597550000edbe78fdc2594d5cd8de1a217f504c /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# --- Image finale ---
FROM base AS runtime
# Correctifs de sécurité de la distribution, bibliothèques de WeasyPrint et polices.
# pip (et ses dépendances embarquées) est inutile à l'exécution : il est retiré de l'image.
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends \
       libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system --gid 1000 cyberup \
    && useradd --system --uid 1000 --gid cyberup --home /app --shell /usr/sbin/nologin cyberup \
    && python -m pip uninstall -y pip

COPY --from=build /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=config.settings.prod \
    XDG_CACHE_HOME=/tmp/cache

WORKDIR /app
COPY --chown=root:root . .
RUN mkdir -p /app/staticfiles /app/media && chown cyberup:cyberup /app/staticfiles /app/media

USER cyberup
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/sante/', timeout=4).status == 200 else 1)"

# Les fichiers statiques sont copiés au démarrage dans un volume partagé avec Caddy.
CMD ["sh", "-c", "python manage.py collectstatic --noinput -v 0 && exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers ${GUNICORN_WORKERS:-3} --timeout 60 --forwarded-allow-ips='*' --access-logfile - --error-logfile -"]
