# Plan de développement du MVP

Ordre imposé : **socle → authentification → multi-tenant → modules métier → mise en production**. Chaque tâche fait l'objet d'une PR qui respecte la définition de « terminé » de `CONTRIBUTING.md`.

Taille : **S** ≈ 1 à 2 jours, **M** ≈ 3 à 5 jours, **L** ≈ 1 à 2 semaines. Ces estimations supposent environ 70 % du temps consacré au produit. Ce sont des ordres de grandeur, pas des engagements.

---

## Piste parallèle : pilote CISO Assistant, sans coût (semaines 1 et 2)

Le pilote tourne **sur ton poste**, en tant qu'outil du consultant. Il n'y a pas de serveur ni d'accès client : tu saisis les données pendant tes missions, et les clients reçoivent des exports et des rapports.

| # | Tâche | Taille |
|---|---|---|
| P.1 | Prérequis du poste : disque chiffré (BitLocker, FileVault ou LUKS), session verrouillée, mises à jour à jour | S |
| P.2 | CISO Assistant community **non modifié** via Docker, accessible **uniquement en local** (`127.0.0.1`), MFA activée. Un domaine par client pilote. Vérifier que les modules utiles sont bien dans l'édition gratuite | S |
| P.3 | Sauvegarde chiffrée hebdomadaire (export de la base) sur un disque externe chiffré + **un test de restauration** | S |

> Limite à annoncer aux pilotes : pas d'accès en ligne pour eux avant le MVP. C'est cohérent avec « 0 € d'hébergement », et le premier coût d'hébergement n'arrive qu'à la mise en production (phase 4).

---

## Phase 0 : Socle technique (semaines 1 et 2)

| # | Tâche | Taille |
|---|---|---|
| 0.1 | Créer le dépôt GitHub privé, pousser les fichiers de base, activer les alertes Dependabot | S |
| 0.2 | Initialiser le projet : `uv`, `pyproject.toml`, Django **6.x** (CSP intégrée ; passer à la LTS 6.2 dès sa sortie en avril 2027), `config/settings/{base,dev,test,prod}.py`, django-environ, **deux alias de base `default` et `owner` + routeur de migrations**, URL `/sante/`, `check --deploy` vert | M |
| 0.3 | Outillage : Ruff, djLint, mypy + django-stubs, pytest + pytest-django sur PostgreSQL, pre-commit (avec Gitleaks et un hook `pre-push` qui bloque `main`) | S |
| 0.4 | CI GitHub Actions : lint, types, tests + couverture, `makemigrations --check`, pip-audit, Semgrep, Gitleaks. Actions épinglées par SHA, `dependabot.yml` | M |
| 0.5 | Gabarit de base, HTMX servi en local, CSP stricte, en-têtes de sécurité, pages d'erreur | S |
| 0.6 | `core` : modèle de base (UUIDv7, horodatages, auteur) et modèle abstrait « par client » | S |

> ⚠️ **À faire avant toute première migration** : le modèle `User` personnalisé (tâche 1.1) et les clés UUID. Django ne permet pas de changer de modèle utilisateur proprement après coup.

---

## Phase 1 : Authentification (semaines 3 et 4)

| # | Tâche | Taille |
|---|---|---|
| 1.1 | Modèle `User` personnalisé, connexion par e-mail. **Première migration du projet** | S |
| 1.2 | django-allauth : connexion, réinitialisation du mot de passe, politique de mot de passe | M |
| 1.3 | **MFA obligatoire** : enrôlement forcé à la première connexion, TOTP + passkeys (WebAuthn) + codes de secours, secrets TOTP chiffrés (`MFA_ENCRYPTION_KEY`) | M |
| 1.4 | Sessions : expiration après inactivité, nouvelle authentification avant les actions sensibles, limitation des tentatives | S |
| 1.5 | Module `audit` : modèle en ajout seul + migration qui retire `UPDATE` et `DELETE` au compte applicatif. Traçage des connexions, échecs et changements de MFA | M |
| 1.6 | Tests : unitaires + Playwright « connexion avec MFA » | S |

---

## Phase 2 : Multi-tenant et rôles (semaines 5 à 7)

| # | Tâche | Taille |
|---|---|---|
| 2.1 | `Organization`, `Membership` (rôles `consultant`, `dirigeant`, `contributeur`, `salarie`) | S |
| 2.2 | Middleware : client lu dans l'URL `/o/<slug>/`, vérification d'appartenance, `SET LOCAL` des organisations autorisées dans la transaction de requête | M |
| 2.3 | **RLS** : helper de migration qui crée la politique d'une table, appliqué au premier modèle métier. Test qui prouve que PostgreSQL bloque même une requête sans filtre | M |
| 2.4 | `core/permissions.py` : matrice des droits, refus par défaut, décorateurs et mixins de vues | M |
| 2.5 | Invitations par e-mail (jeton haché, expiration) et gestion des membres par le dirigeant, avec traçage dans le journal | M |
| 2.6 | Espace consultant : liste de ses clients, création d'un client, passage de l'un à l'autre | S |
| 2.7 | **Suite d'isolation automatique** : elle parcourt toutes les URL avec chaque rôle et un second client | M |

**🎯 Jalon 1 : socle de sécurité démontrable.** À ce stade, la connexion avec MFA, les espaces cloisonnés et le journal sont montrables à un prospect, ce qui est déjà un argument de vente.

---

## Phase 3 : Modules métier (semaines 8 à 16)

Les modules sont classés par valeur pour tes premières missions.

| # | Tâche | Taille |
|---|---|---|
| 3.1 | Référentiels : `Framework` et `Requirement` + commande d'import des YAML de `content/frameworks/` (avec versionnement) | M |
| 3.2 | **Contenu** (temps conseil) : questionnaire de maturité CyberUp v1 et test NIS2 (assujettissement + exigences) | L |
| 3.3 | Évaluations : remplir un questionnaire, calculer le score, valider (score figé) | L |
| 3.4 | Plan d'actions unique, avec création d'une action depuis un écart du questionnaire | M |
| 3.5 | Registre des risques 4×4, matrice, traitement et acceptation par le dirigeant, liens vers les actions | L |
| 3.6 | Preuves : dépôt (types et taille limités), SHA-256, stockage disque en dev et S3 en prod, téléchargement via une vue contrôlée et tracée, liens vers réponses, actions et risques | M |
| 3.7 | Politiques : modèles, versions, approbation, publication, prise de connaissance par les salariés | L |
| 3.8 | Registre RGPD (article 30), liens vers les actions | M |
| 3.9 | Tableau de bord + `IndicatorSnapshot` mensuel (commande lancée par cron) | M |
| 3.10 | Rapport PDF (WeasyPrint), archivé avec empreinte | M |

**🎯 Jalon 2 : MVP fonctionnel en préproduction.**

---

## Phase 4 : Mise en production (semaines 17 à 19)

| # | Tâche | Taille |
|---|---|---|
| 4.1 | Serveur de prod : VPS en France, Caddy, compose de prod, compte propriétaire PostgreSQL **non superutilisateur**, pare-feu, SSH par clé, mises à jour de sécurité automatiques | M |
| 4.2 | Image Docker construite par la CI au tag `v*`, scan Trivy, script `scripts/deploy.sh` (sauvegarde → migrations → redémarrage → santé) | M |
| 4.3 | Sauvegardes chiffrées chaque nuit chez un second fournisseur français + **test de restauration documenté** | S |
| 4.4 | Supervision minimale : disponibilité, espace disque, expiration du certificat, erreurs applicatives | S |
| 4.5 | Revue de sécurité : auto-évaluation ASVS niveau 2, scan OWASP ZAP sur la préproduction, idéalement un test d'intrusion croisé avec un confrère | M |
| 4.6 | Script d'import des données des instances pilotes CISO Assistant | M |
| 4.7 | **Côté conseil** : CGU, contrat de sous-traitance RGPD (article 28), ton propre registre RGPD, `security.txt` | M |

**🎯 Jalon 3 : MVP en production, premiers clients migrés.**

---

## Après le MVP (v2, non planifié)

Registre des actifs (OT), IEC 62443, worker de tâches asynchrones, chiffrement applicatif par client, notifications et rappels, instance dédiée HDS, GitHub Pro dès l'arrivée d'un deuxième contributeur.
