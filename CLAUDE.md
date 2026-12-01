# CLAUDE.md : contexte du projet pour les assistants IA

## Le projet

CyberUp est un cabinet de conseil cyber et GRC à Toulouse, pour des PME de 10 à 250 salariés, surtout industrielles et sous-traitantes de l'aéronautique. Cette plateforme est incluse dans chaque mission. Pour chaque client, elle fournit :
- un questionnaire de maturité et un test NIS2 ;
- un registre des risques et un plan d'actions unique ;
- un registre RGPD ;
- des politiques avec suivi des prises de connaissance ;
- un espace de preuves ;
- un tableau de bord et un rapport PDF.

Le développeur est seul, de niveau intermédiaire, et maintiendra ce code longtemps. **La simplicité prime sur l'élégance.** Explique tes choix brièvement, en français.

La plateforme manipule des données sensibles (risques, failles, preuves) et sert de vitrine au cabinet. **La sécurité est prioritaire**, avec OWASP ASVS niveau 2 comme objectif.

## Stack (décidée, voir docs/adr/)

Python 3.14, uv, Django (LTS), HTMX, PostgreSQL 18 avec Row-Level Security, django-allauth (MFA), WeasyPrint, stockage objet S3 compatible, Caddy. Hébergement en France. Pas de SPA, pas de framework JS, pas d'API REST publique dans le MVP.

## Règles non négociables

1. **Multi-tenant**
   - Tout modèle métier hérite du modèle « par client » de `cyberup/core` (champ `organization`) et a une politique RLS dans sa migration.
   - Aucune requête ne contourne le filtrage par client : pas de `Model.objects` brut sur un modèle client, pas de SQL brut sans `organization_id`.
2. **Droits**
   - Toute vérification passe par `cyberup/core/permissions.py`, avec refus par défaut.
   - Rôles par appartenance (`Membership`) : `consultant`, `dirigeant`, `contributeur`, `salarie`.
   - Le salarié ne voit que les politiques publiées et leur prise de connaissance.
   - Le dirigeant gère les utilisateurs de son organisation.
3. **Base de données**
   - L'application utilise le compte `cyberup_app` (NOBYPASSRLS).
   - Les migrations utilisent le compte propriétaire : `manage.py migrate --database=owner`.
   - Ne jamais donner à l'application des droits qui lui permettraient de contourner le RLS.
4. **Logique métier** dans `services.py`. Les vues restent fines.
5. **Journal d'audit** : toute action sensible (droits, MFA, preuves, exports, validations, accès consultant) écrit dans `audit`.
6. **Pas de suppression réelle** des données métier : on archive (statut).
7. **Immuabilité** : une `PolicyVersion` publiée et une `Evidence` déposée (avec son SHA-256) ne sont jamais modifiées.
8. **Identifiants** : UUIDv7 partout (`uuid.uuid7`).

## Conventions

- Code, modèles et base en anglais. Interface, URL (`/o/<slug>/risques/`), docs, commentaires et commits en français.
- Textes de l'interface via `gettext` / `{% translate %}`.
- Fragments HTMX préfixés par `_`.
- Commits : Conventional Commits (`feat:`, `fix:`, `sec:`, `docs:`, `chore:`, `test:`).
- Grille de risques : **4×4** (vraisemblance × gravité, 1 à 4).
- Hors MVP : registre des actifs (v2), worker de tâches asynchrones, API publique.

## Commandes

```bash
docker compose up -d                              # PostgreSQL + Mailpit
uv sync                                           # dépendances
uv run python manage.py migrate --database=owner  # migrations
uv run python manage.py runserver                 # application
uv run pytest                                     # tests (sur PostgreSQL, jamais SQLite)
uv run pytest -m e2e tests/e2e                           # Playwright
uv run ruff check . && uv run ruff format .
uv run mypy .
```

## Tests attendus pour toute modification

- Des tests unitaires ou d'intégration pour la logique ajoutée.
- Toute nouvelle vue entre dans la suite d'isolation (client A ne voit pas client B, un rôle inférieur n'agit pas comme un rôle supérieur).
- Une nouvelle politique RLS a un test qui prouve qu'elle bloque.

## Interdits

- Copier du code de CISO Assistant (AGPL). Lire son code pour s'en inspirer est autorisé.
- Ajouter une dépendance sans le signaler et le justifier.
- Charger quoi que ce soit depuis un CDN. Ajouter un service américain qui reçoit des données clients.
- Désactiver un test, une règle de lint ou une analyse de sécurité pour faire passer la CI.
- Mettre un secret, une donnée client réelle ou un `print` de données sensibles dans le code, les tests ou les logs.
- Pousser directement sur `main`.
