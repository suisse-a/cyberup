# CyberUp

Plateforme de gouvernance cyber et conformité (GRC) pour les PME industrielles, incluse dans les missions du cabinet CyberUp (Toulouse).

Elle offre à chaque client un espace cloisonné avec : questionnaire de maturité, test NIS2, registre des risques, plan d'actions unique, registre RGPD, politiques et prises de connaissance, preuves, tableau de bord et rapport PDF.

> Dépôt privé, code propriétaire. Voir [LICENSE](LICENSE).

## Stack

| Couche | Choix |
|---|---|
| Langage | Python 3.14 (dépendances gérées par `uv`) |
| Application | Django (dernière LTS), rendu serveur + HTMX |
| Authentification | django-allauth : MFA obligatoire (TOTP, passkeys), codes de secours |
| Base de données | PostgreSQL 18, isolation par client avec Row-Level Security |
| Fichiers (preuves) | Stockage objet compatible S3 (OVHcloud / Scaleway), privé |
| PDF | WeasyPrint |
| E-mails | SMTP Brevo (Mailpit en local) |
| Reverse proxy | Caddy |
| Hébergement | VPS en France, sans sous-traitant américain pour les données |

Les décisions et leurs raisons sont dans [`docs/adr/`](docs/adr/).

## Prérequis

- Python 3.14 et [uv](https://docs.astral.sh/uv/)
- Docker et Docker Compose
- Git et [pre-commit](https://pre-commit.com/)

## Démarrage rapide (développement)

```bash
# 1. Variables d'environnement
cp .env.example .env
#    puis remplir les valeurs marquées « à définir » (voir commentaires du fichier)

# 2. Services : PostgreSQL + Mailpit
docker compose up -d

# 3. Dépendances Python et hooks Git
uv sync
pre-commit install --hook-type pre-commit --hook-type pre-push

# 4. Schéma de la base (avec le compte propriétaire, voir ADR 0002)
uv run python manage.py migrate --database=owner
uv run python manage.py load_frameworks      # référentiels de content/frameworks/
uv run python manage.py load_policy_templates # modèles de politiques

# 5. Lancer l'application
uv run python manage.py runserver
```

- Application : http://localhost:8000 (sonde de santé : `/sante/`)
- E-mails envoyés en local (Mailpit) : http://localhost:8025

> Un `migrate` sans `--database=owner` échoue avec « permission denied » : c'est voulu.
> Le compte applicatif n'a pas le droit de modifier le schéma (ADR 0002).

## Commandes utiles

```bash
uv run pytest                          # tests unitaires et d'intégration
uv run pytest -m e2e tests/e2e                # tests de bout en bout (Playwright)
uv run ruff check . && uv run ruff format --check .
uv run mypy .
pre-commit run --all-files             # hooks locaux
./scripts/verifier.sh --e2e            # mêmes vérifications que la CI
```

## Organisation du dépôt

```
config/          configuration Django (settings par environnement)
cyberup/         code applicatif, un module par domaine (core, accounts, organizations,
                 assessments, risks, actions, privacy, policies, evidence, reporting, audit)
templates/       gabarits communs
static/          CSS et JS (HTMX servi en local, pas de CDN)
content/         référentiels (YAML) et modèles de politiques (Markdown), versionnés
tests/e2e/       tests Playwright
scripts/         sauvegarde, déploiement, import CISO Assistant
deploy/          Caddyfile, compose de prod, init de la base de dev
docs/adr/        décisions d'architecture
```

## Documentation

- [CONTRIBUTING.md](CONTRIBUTING.md) : façon de travailler, conventions, définition de « terminé »
- [SECURITY.md](SECURITY.md) : signalement de vulnérabilités, mesures en place, gestion des secrets
- [CLAUDE.md](CLAUDE.md) : contexte et règles pour les assistants IA de code
