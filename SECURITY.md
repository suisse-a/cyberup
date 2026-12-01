# Politique de sécurité

La plateforme CyberUp héberge des données sensibles de ses clients : risques, vulnérabilités, preuves de conformité. La sécurité est une priorité au même titre que les fonctionnalités. L'objectif de conformité est **OWASP ASVS niveau 2**.

## Signaler une vulnérabilité

Merci de **ne pas** ouvrir de ticket public.

- Contact : `suisse.anthony31@gmail.com`
- Merci d'indiquer : la description, les étapes de reproduction, l'impact estimé et vos coordonnées.
- Engagements : accusé de réception sous **3 jours ouvrés**, première analyse sous **10 jours ouvrés**, information du déclarant jusqu'à la correction.
- Les tests doivent rester raisonnables : pas d'accès aux données d'autres clients au-delà de la preuve de concept, pas de déni de service, pas d'ingénierie sociale.

Un fichier `/.well-known/security.txt` (RFC 9116) sera publié avec ces informations.

## Versions supportées

Seule la version en production (dernier tag `v*`) reçoit des correctifs.

## Mesures en place

**Accès**
- MFA obligatoire pour tous les rôles (TOTP ou passkey), avec codes de secours. Une passkey ou une clé physique est recommandée pour les comptes consultant.
- Sessions côté serveur, cookies `Secure`, `HttpOnly` et `SameSite`, expiration après inactivité, nouvelle authentification avant les actions sensibles.
- Limitation des tentatives de connexion.

**Cloisonnement des clients**
- Filtrage obligatoire par client dans le code, plus le Row-Level Security de PostgreSQL.
- L'application se connecte avec un compte sans privilèges (`NOBYPASSRLS`, non propriétaire des tables). Les migrations utilisent un compte séparé.
- Une suite de tests automatique vérifie l'isolation sur toutes les URL.
- Droits centralisés dans `cyberup/core/permissions.py`, refus par défaut.

**Données**
- TLS 1.2 minimum (1.3 privilégié) et HSTS.
- Preuves stockées dans un stockage objet privé, chiffré au repos, servies uniquement via l'application après contrôle des droits, avec empreinte SHA-256.
- Secrets TOTP chiffrés en base (`MFA_ENCRYPTION_KEY`).
- Identifiants UUIDv7, non devinables.
- Hébergement en France, aucun sous-traitant américain ne traite les données clients.

**Traçabilité**
- Journal d'audit en ajout seul : connexions, MFA, rôles, téléchargements de preuves, exports, validations. Le compte applicatif n'a pas le droit de modifier ou de supprimer ses lignes.

**Développement**
- Analyses à chaque PR : Ruff (règles Bandit), Semgrep, pip-audit, Gitleaks, Trivy. Dependabot chaque semaine.
- Actions GitHub épinglées par SHA, jeton CI en lecture seule.
- GitHub n'a aucun accès à la production : le déploiement est déclenché depuis le serveur.

## Gestion des secrets

| Secret | Où il vit | Rotation |
|---|---|---|
| `DJANGO_SECRET_KEY` | serveur (`/etc/cyberup/cyberup.env`, `chmod 600`) + KeePassXC | annuelle ou sur incident |
| Mots de passe PostgreSQL (owner, app) | serveur + KeePassXC | annuelle ou sur incident |
| Clés du stockage objet | serveur + KeePassXC | annuelle ou sur incident |
| `MFA_ENCRYPTION_KEY` | serveur + KeePassXC + copie hors ligne | sur incident uniquement (re-chiffrement nécessaire) |
| Identifiants SMTP | serveur + KeePassXC | annuelle |

Règles :
- Aucun secret dans le dépôt : `.env` est ignoré, et Gitleaks bloque en pre-commit et en CI.
- Aucun secret de production dans GitHub.
- La perte de `MFA_ENCRYPTION_KEY` rend toutes les MFA inutilisables : elle a donc une copie hors ligne.

**Rotation de `DJANGO_SECRET_KEY` sans déconnecter les utilisateurs :**
1. Générer une nouvelle clé.
2. Mettre l'ancienne dans `DJANGO_SECRET_KEY_FALLBACKS` et la nouvelle dans `DJANGO_SECRET_KEY`.
3. Redéployer.
4. Après la durée maximale d'une session, retirer l'ancienne clé des fallbacks et redéployer.

**Si un secret a fuité :** le changer immédiatement, redéployer, consulter le journal d'audit et les journaux du serveur, puis appliquer la procédure d'incident.

## Incident de sécurité

1. **Contenir** : couper l'accès concerné (compte, clé, service).
2. **Évaluer** : quels clients, quelles données, depuis quand (journal d'audit).
3. **Notifier** : les clients concernés sans délai. En cas de violation de données personnelles, accompagner les clients responsables de traitement pour leur notification à la CNIL sous 72 h. CyberUp est alors sous-traitant au sens du RGPD.
4. **Corriger**, puis rédiger un retour d'expérience dans `docs/incidents/` (sans données client).
