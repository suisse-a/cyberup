# Auto-évaluation OWASP ASVS 5.0, niveau 2

État au 2 décembre 2026, avant la mise en service du pilote. À revoir à chaque version majeure et au moins une fois par an.

Légende : ✅ couvert et vérifié par un test ou une configuration versionnée · 🟡 partiel ou manuel · ❌ à faire · ➖ sans objet.

## V1. Encodage et assainissement

| Exigence | État | Preuve |
|---|---|---|
| Échappement automatique des gabarits | ✅ | Gabarits Django, autoescape actif partout |
| Markdown utilisateur assaini | ✅ | `markdown` puis `nh3` (liste blanche), politiques |
| Injection de formules dans les exports CSV | ✅ | `privacy/services.py::_cell`, test `test_export_csv_neutralise_les_formules` |
| Injection SQL | ✅ | ORM uniquement ; SQL brut limité aux migrations |

## V2. Validation et logique métier

| Exigence | État | Preuve |
|---|---|---|
| Validation côté serveur de toutes les entrées | ✅ | Formulaires Django (`OrgModelForm`) |
| Objets liés limités au client courant | ✅ | `OrgModelForm` filtre les clés étrangères ; tests « autre client refusé » |
| Transitions d'état contrôlées (validation, publication, acceptation) | ✅ | Services + triggers d'immuabilité |

## V3. Sécurité de l'interface web

| Exigence | État | Preuve |
|---|---|---|
| Content-Security-Policy stricte, sans `unsafe-inline` | ✅ | `SECURE_CSP` (Django 6.1), nonces |
| Aucune ressource tierce (CDN) | ✅ | HTMX et Pico servis localement |
| Cookies `Secure`, `HttpOnly`, `SameSite`, préfixe `__Host-` | ✅ | `config/settings/prod.py` |
| HSTS | ✅ | 1 an ; preload à activer une fois le domaine fixé |
| Protection CSRF | ✅ | Middleware CSRF, règle Semgrep dans la CI |
| Clickjacking | ✅ | `X-Frame-Options: DENY` et `frame-ancestors 'none'` |

## V4. API et services web

| Exigence | État | Preuve |
|---|---|---|
| Pas d'API publique dans le MVP | ➖ | |

## V5. Fichiers

| Exigence | État | Preuve |
|---|---|---|
| Taille maximale | ✅ | `EVIDENCE_MAX_SIZE` (20 Mo) et Caddy (25 Mo) |
| Type vérifié par contenu (liste blanche) | ✅ | `evidence/validation.py` |
| Fichiers jamais servis directement, téléchargement contrôlé | ✅ | Vue Django avec droits, `Content-Disposition: attachment`, `nosniff` |
| Noms de stockage non devinables | ✅ | UUIDv7, rangés par client |
| Intégrité | ✅ | SHA-256 des preuves et des rapports |
| Antivirus | ❌ | v2 (ClamAV) ; atténué par la liste blanche de types |

## V6. Authentification

| Exigence | État | Preuve |
|---|---|---|
| MFA obligatoire pour tous | ✅ | `EnforceMFAMiddleware`, TOTP / WebAuthn / codes de secours |
| Secrets TOTP chiffrés en base | ✅ | Adaptateur Fernet, `MFA_ENCRYPTION_KEY` |
| Mots de passe : longueur minimale, listes de mots de passe courants | ✅ | Validateurs Django |
| Limitation des tentatives | ✅ | Limites de débit d'allauth |
| Ré-authentification pour les actions sensibles | ✅ | allauth (activation MFA, changement d'e-mail) |
| Messages d'erreur sans énumération des comptes | ✅ | allauth (`ACCOUNT_PREVENT_ENUMERATION`) |

## V7. Sessions

| Exigence | État | Preuve |
|---|---|---|
| Expiration après inactivité | ✅ | `IdleTimeoutMiddleware` (30 min) |
| Nouvel identifiant de session à la connexion | ✅ | Django |
| Déconnexion effective côté serveur | ✅ | Sessions en base ; `clearsessions` planifié |

## V8. Autorisations

| Exigence | État | Preuve |
|---|---|---|
| Refus par défaut, droits déclarés par vue | ✅ | `org_view(perm)` ; test « toute URL client déclare une permission » |
| Isolation entre clients au niveau base | ✅ | RLS PostgreSQL, compte applicatif `NOBYPASSRLS`, garde-fou `test_rls_tables` |
| Isolation testée pour chaque URL et chaque rôle | ✅ | `tests/test_isolation.py` |
| Identifiants non devinables | ✅ | UUIDv7 |

## V9. Jetons autonomes

| Exigence | État | Preuve |
|---|---|---|
| Pas de JWT | ➖ | |

## V10. OAuth / OIDC

| Exigence | État | Preuve |
|---|---|---|
| Pas de connexion tierce dans le MVP | ➖ | |

## V11. Cryptographie

| Exigence | État | Preuve |
|---|---|---|
| Algorithmes standard uniquement | ✅ | Fernet, SHA-256, hachage de mots de passe Django |
| Secrets hors du dépôt | ✅ | `.env` ignoré, Gitleaks dans la CI et en pre-commit |
| Sauvegardes chiffrées | ✅ | `age`, clé privée hors serveur |

## V12. Communications

| Exigence | État | Preuve |
|---|---|---|
| HTTPS partout | ✅ | Caddy, `SECURE_SSL_REDIRECT` |
| TLS vers PostgreSQL | ➖ | Réseau Docker interne, non exposé |
| SMTP en TLS | 🟡 | À vérifier sur l'URL `EMAIL_URL` de production |

## V13. Configuration

| Exigence | État | Preuve |
|---|---|---|
| `DEBUG` désactivé, `check --deploy` sans erreur | ✅ | CI (tests et image) |
| Dépendances sans vulnérabilité connue | ✅ | pip-audit + Trivy dans la CI, Dependabot |
| Image minimale, utilisateur non-root, système de fichiers en lecture seule | ✅ | `Dockerfile`, `deploy/prod/compose.yaml` |
| URL d'administration non devinable | ✅ | `ADMIN_URL` |
| En-têtes de serveur masqués | ✅ | Caddy (`-Server`) |

## V14. Protection des données

| Exigence | État | Preuve |
|---|---|---|
| Aucune donnée sensible dans les journaux | ✅ | Journal d'audit sans contenu métier ; logs applicatifs sans données |
| Pas de cache navigateur pour les téléchargements | ✅ | `Cache-Control: private, no-store` |
| Hébergement et sous-traitants en France / UE | 🟡 | À vérifier au choix du VPS, du stockage et du relais SMTP |

## V15. Architecture sécurisée

| Exigence | État | Preuve |
|---|---|---|
| Décisions documentées | ✅ | `docs/adr/` |
| Le moteur PDF ne charge aucune ressource | ✅ | `NoNetworkFetcher`, test `test_le_pdf_ne_charge_aucune_ressource` |

## V16. Journalisation et erreurs

| Exigence | État | Preuve |
|---|---|---|
| Journal d'audit en ajout seul | ✅ | UPDATE, DELETE et TRUNCATE révoqués |
| Opérations sensibles journalisées | ✅ | Connexions, exports, téléchargements, validations, rapports |
| Pages d'erreur sans détail technique | ✅ | `DEBUG=False` |
| Alerte sur les erreurs | 🟡 | `scripts/supervision.sh` (e-mail si `mail` configuré) |

## V17. WebRTC

➖ Sans objet.

---

## Restes à faire avant d'ouvrir l'accès aux clients

1. Scan OWASP ZAP sur la préproduction (ci-dessous), puis corriger ou justifier chaque alerte.
2. Test d'intrusion croisé avec un confrère (au moins les parcours connexion, isolation entre clients, dépôt de preuves).
3. Vérifier le TLS du relais SMTP et la localisation de chaque sous-traitant.
4. Antivirus sur les dépôts (v2).

## Scan OWASP ZAP (préproduction ou pilote)

ZAP tourne en conteneur, sur la machine où CyberUp est lancé :

```sh
# Scan de base, passif, sans authentification (pages publiques et connexion)
docker run --rm --network host -v "$PWD:/zap/wrk" ghcr.io/zaproxy/zaproxy:stable \
  zap-baseline.py -t https://localhost -r zap-baseline.html -I
```

Pour le scan authentifié (pages des clients), créer un compte de test **sur une base de test**, puis utiliser le mode « Authentication » de ZAP (contexte avec la page `/compte/login/`) ou exporter un cookie de session. Ne jamais lancer de scan actif (`zap-full-scan.py`) sur la production.

Consigner chaque scan :

| Date | Version | Type | Alertes hautes | Alertes moyennes | Suite donnée |
|---|---|---|---|---|---|
| | | | | | |
