#!/bin/sh
# Lance localement les mêmes vérifications que la CI (hors Gitleaks, lancé par pre-commit).
# Usage : ./scripts/verifier.sh            (ajouter --e2e pour les tests Playwright)
set -eu
uv run ruff check .
uv run ruff format --check .
uv run djlint --check templates cyberup
uv run djlint --lint templates cyberup
uv run mypy .
uv run python manage.py makemigrations --check --dry-run
uv run pytest --cov
if [ "${1:-}" = "--e2e" ]; then
  uv run pytest -m e2e tests/e2e
fi
uvx semgrep scan --config p/python --config p/django --error --metrics off --quiet
echo "Tout est vert."
