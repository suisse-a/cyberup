# ADR 0002 : Multi-tenant, base partagée et Row-Level Security

- Statut : accepté
- Date : 2026-12-01

## Contexte

Chaque PME cliente doit avoir un espace isolé. Le consultant accède à tous ses clients. Une fuite entre clients serait l'incident le plus grave possible pour un cabinet cyber. Il faut aussi pouvoir déployer plus tard une instance dédiée (HDS, gros client).

## Décision

Une seule base, des tables partagées et un `organization_id` sur chaque donnée métier, avec trois barrières indépendantes :

1. **Application** : le client est lu dans l'URL (`/o/<slug>/…`), un middleware vérifie l'appartenance, et des gestionnaires de modèles filtrent obligatoirement par client.
2. **PostgreSQL RLS** : à chaque requête, Django indique la liste des organisations autorisées (`SET LOCAL`), et chaque table métier a une politique qui filtre sur cette liste. L'application se connecte avec `cyberup_app` (non propriétaire, `NOBYPASSRLS`). Les migrations passent par le compte propriétaire (alias de base `owner`).
3. **Fichiers** : les preuves sont rangées par client dans un stockage privé et servies uniquement via Django.

Le tableau de bord multi-clients du consultant utilise le même mécanisme, avec la liste de ses organisations.

Une suite de tests automatique vérifie l'isolation sur toutes les URL.

## Alternatives écartées

- **Un schéma par client** (django-tenants) : les migrations sont multipliées et l'outillage plus complexe.
- **Une base ou une instance par client** : l'exploitation est trop lourde pour une personne seule et un petit budget.

## Conséquences

- L'isolation repose à la fois sur le code et sur la base : un bug Python seul ne suffit pas à faire fuiter des données.
- Une instance dédiée = le même code, déployé avec une seule organisation.
- Revenir sur ce choix plus tard demanderait de réécrire tout l'accès aux données.
