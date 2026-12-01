# ADR 0004 : Outillage qualité, CI et déploiement

- Statut : accepté
- Date : 2026-12-01

## Contexte

Le dépôt est privé, sur GitHub Free. Sur un dépôt privé, CodeQL, la détection de secrets de GitHub et la protection de branche sont payants. Le budget est nul.

## Décision

- **Qualité** : Ruff (lint et format, règles Bandit), djLint, mypy avec django-stubs (strict sur `core/`), pre-commit.
- **Tests** :
  - pytest, pytest-django et factory-boy, toujours sur PostgreSQL ;
  - une suite d'isolation sur toutes les URL ;
  - couverture minimale de 80 % au global et de 95 % sur `core/` ;
  - Playwright pour les parcours critiques.
- **Sécurité** : pip-audit et Dependabot (SCA), Semgrep CE (SAST), Gitleaks (secrets), Trivy (image). OWASP ZAP plus tard, sur une préproduction.
- **CI** : GitHub Actions sur chaque PR. Actions épinglées par SHA, jeton en lecture seule, aucun secret de production.
- **Déploiement** : la CI construit l'image au tag `v*` et la publie sur le registre GitHub. Le serveur la récupère via `scripts/deploy.sh`, lancé à la main (sauvegarde, migrations, redémarrage, vérification). GitHub n'a aucun accès à la production.
- **Branche `main`** : pas de GitHub Pro pour l'instant. La règle « toujours une PR » est tenue par discipline, et un hook `pre-push` local bloque les push directs.

## Conséquences

- Coût nul. Passer à GitHub Pro (protection serveur de `main`) dès l'arrivée d'un deuxième contributeur.
- Si le compte GitHub est compromis, la production ne l'est pas directement. En revanche, une image piégée reste possible : il faut vérifier le tag avant chaque déploiement.
