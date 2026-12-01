# ADR 0005 : Mise en œuvre du RLS

- Statut : accepté
- Date : 2026-12-01
- Complète : ADR 0002

## Décision

- **Variables PostgreSQL** : à chaque requête, `TenantContextMiddleware` pose
  `app.user_id`, `app.org_ids` et `app.system`, avec `set_config(..., false)` au niveau
  de la session. On les **repose au début de chaque requête** et on les **efface à la
  fin**. Une requête n'hérite donc jamais du contexte d'une autre, même si la connexion
  est réutilisée.
- **`app.org_ids` contient toutes les organisations dont l'utilisateur est membre
  actif.** Le filtrage sur le client courant (celui de l'URL) est fait par
  l'application (`org_view` + `.for_org()`). Le RLS garantit l'essentiel : un
  utilisateur ne peut jamais lire ni écrire les données d'un client dont il n'est pas
  membre. C'est plus simple que d'ajuster la liste à chaque page.
- **Fonctions SQL** : `cyberup_user_id()`, `cyberup_org_ids()`, `cyberup_is_system()`.
  Les politiques s'écrivent avec `core.rls.enable_tenant_rls()`.
- **`Membership`** : on peut lire ses propres appartenances (nécessaire pour calculer
  `app.org_ids`) et celles des clients dont on est membre.
- **Contexte système** (`core.tenancy.system_context`) : il lève le cloisonnement pour
  une opération précise, uniquement dans un service. Usages autorisés aujourd'hui :
  acceptation d'invitation, création d'un client par le consultant, calcul d'un slug
  unique. Tout nouvel usage doit être justifié dans la PR.
- **Table des utilisateurs** : elle reste globale, sans RLS, car elle est nécessaire à
  la connexion. Les vues ne listent que les membres du client courant.
- **Consultant CyberUp** : il est identifié par `User.is_staff` (création de clients).
  Ses droits dans chaque client viennent de son appartenance « consultant ».
- **Pas de `FORCE ROW LEVEL SECURITY`** : le propriétaire des tables (migrations) n'est
  pas soumis au RLS. L'application n'utilise jamais ce compte.

## Conséquences

- Les tests tournent avec le compte applicatif. Pour vérifier des données après une
  requête HTTP, ils utilisent `system_context()`, puisque le middleware a effacé le
  contexte.
- La suite `tests/test_isolation.py` échoue si une URL client n'a pas `@org_view`, si
  une URL hors client n'est pas déclarée, ou si un membre du client A obtient autre
  chose qu'une 404/405 sur une URL du client B.
