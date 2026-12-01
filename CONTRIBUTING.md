# Contribuer à CyberUp

Ce dépôt est maintenu par une seule personne pour l'instant. Ces règles existent pour que le code reste sûr et compréhensible dans deux ans, et pour qu'un futur contributeur s'y retrouve.

## Flux de travail

1. Créer une branche depuis `main` : `feat/<sujet>`, `fix/<sujet>`, `sec/<sujet>`, `docs/<sujet>`, `chore/<sujet>`.
2. Commits au format [Conventional Commits](https://www.conventionalcommits.org/fr/), description en français :
   - `feat: registre des risques, création et édition`
   - `fix: le contributeur pouvait voir le bouton d'acceptation`
   - `sec: limite la taille des preuves à 20 Mo`
3. Ouvrir une PR vers `main` et attendre que la CI soit verte.
4. Fusionner en « squash ».

**Jamais de push direct sur `main`.** Le dépôt est privé sur l'offre gratuite de GitHub, donc la branche n'est pas protégée côté serveur : un hook `pre-push` local bloque ces push (`pre-commit install --hook-type pre-push`).

## Conventions

- **Langue** : code, noms de modèles, champs et tables en anglais. Interface, URL, docs, commentaires et messages de commit en français.
- **Textes de l'interface** : toujours via `gettext` / `{% translate %}`, même s'ils ne sont qu'en français pour l'instant.
- **Style Python** : imposé par Ruff (lint + format). Ne pas désactiver une règle sans commentaire qui explique pourquoi.
- **Structure d'un module** : `models.py`, `services.py` (logique métier), `views.py` (fines : elles appellent les services), `forms.py`, `urls.py`, `admin.py`, `templates/<module>/`, `tests/`.
- **Gabarits** : `<module>/<modele>_<vue>.html`. Les fragments HTMX sont préfixés par `_` (`risks/_risk_row.html`).
- **Tests** : `test_<fichier>.py`, avec des noms qui décrivent le comportement (`test_contributeur_ne_peut_pas_accepter_un_risque`).
- **Migrations** : on ne modifie jamais une migration déjà fusionnée. Les politiques RLS sont écrites dans les migrations (`RunSQL`).
- **Dépendances** : chaque nouvelle dépendance doit être justifiée dans la PR (utilité, maintenance, licence, alternatives). Moins il y en a, mieux c'est.

## Définition de « terminé »

Une PR est prête à fusionner quand :

- [ ] la CI est verte (lint, types, tests, couverture, SAST, SCA, secrets) ;
- [ ] tout nouveau modèle métier hérite du modèle « par client » de `core` et a sa politique RLS ;
- [ ] toute nouvelle vue est couverte par la suite d'isolation (client A ne voit pas client B) et vérifie les droits via `core/permissions.py` ;
- [ ] les actions sensibles (droits, MFA, preuves, exports, validations) écrivent dans le journal d'audit ;
- [ ] les entrées utilisateur passent par un formulaire Django (validation côté serveur) ;
- [ ] aucun secret, aucune donnée client réelle dans le code, les tests ou les fixtures ;
- [ ] une décision structurante a son ADR dans `docs/adr/` ;
- [ ] le README et `.env.example` sont à jour si besoin.

## Ajouter un module métier

1. `uv run python manage.py startapp <nom> cyberup/<nom>`, puis l'ajouter à `INSTALLED_APPS`.
2. Les modèles héritent du modèle « par client » fourni par `cyberup/core`.
3. Écrire la migration RLS du modèle (voir le gabarit dans `core`).
4. Déclarer les droits dans `core/permissions.py`.
5. Ajouter les URL sous `/o/<client>/…`.
6. Écrire les tests, y compris l'isolation.

## Ce qu'on ne fait pas

- Copier du code de CISO Assistant (AGPL) : on peut lire son code et réutiliser des référentiels dont la licence le permet, mais pas copier son code.
- Charger des ressources depuis un CDN externe.
- Ajouter un service tiers américain qui reçoit des données clients.
- Contourner le RLS ou le filtrage par client, même « juste pour un script ».
