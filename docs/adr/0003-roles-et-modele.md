# ADR 0003 : Rôles, MFA et conventions du modèle de données

- Statut : accepté
- Date : 2026-12-01

## Décision

**Rôles**, portés par l'appartenance (`Membership`) d'un utilisateur à un client :

| Rôle | Droits |
|---|---|
| `consultant` | Tout sur les clients dont il est membre (créer un client, publier les modèles, valider, exporter) |
| `dirigeant` | Lire et modifier, valider (accepter un risque, approuver une politique), **gérer les utilisateurs de son organisation**, exporter le rapport |
| `contributeur` | Lire et modifier les risques, actions, RGPD et preuves, répondre aux questionnaires. Ne peut ni valider ni gérer les utilisateurs |
| `salarie` | **Uniquement** lire les politiques publiées et en accuser réception |

- Les rôles sont fixés dans le code. Les droits sont centralisés dans `core/permissions.py`, avec refus par défaut.
- Le consultant n'a pas de super-pouvoir global : il est membre explicite de chaque client.
- **MFA obligatoire pour tous les rôles**, salariés compris.

**Modèle de données**
- Clés primaires en UUIDv7.
- Champs `created_at`, `updated_at`, `created_by` partout.
- Pas de suppression réelle des données métier : on archive.
- Les référentiels sont globaux et versionnés. Une évaluation pointe vers une version précise.
- Les versions de politiques publiées et les preuves (avec leur SHA-256) sont immuables.
- **Grille de risques 4×4** (vraisemblance × gravité), cohérente avec EBIOS RM et l'ANSSI.
- Registre des actifs reporté à la v2. Le périmètre d'un risque est un texte libre.

## Conséquences

- Changer d'échelle de cotation plus tard oblige à recoter toutes les données existantes.
- Le dirigeant étant autonome sur ses utilisateurs, chaque ajout, retrait ou changement de rôle est tracé dans le journal d'audit.
