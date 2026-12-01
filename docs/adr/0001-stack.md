# ADR 0001 : Stack technique

- Statut : accepté
- Date : 2026-12-01

## Contexte

Le développeur est seul, de niveau intermédiaire, et maintiendra le code longtemps. La plateforme manipule des données sensibles (objectif ASVS niveau 2). Le budget d'hébergement est nul au départ. Les données doivent être hébergées en France, sans sous-traitant américain. Trois options ont été étudiées : CISO Assistant tel quel, Django maison, TypeScript full stack.

CISO Assistant couvre presque tout le MVP, mais :
- il est sous licence AGPLv3, avec une partie enterprise commerciale ;
- il combine Django et SvelteKit, donc deux langages ;
- son cloisonnement entre clients est uniquement applicatif (domaines) ;
- son code est très volumineux et évolue chaque semaine, ce qui rend un fork impossible à maintenir seul.

## Décision

- **Monolithe Django maison**, avec rendu serveur et **HTMX**, sur **PostgreSQL 18**, avec **django-allauth** pour la MFA et **WeasyPrint** pour les PDF.
- **CISO Assistant community, non modifié**, est utilisé en **pilote** sur le poste du consultant, accessible uniquement en local, sans coût et sans accès client, le temps que le MVP soit prêt. Ses données seront ensuite importées par script.
- Code dans un **dépôt GitHub privé et propriétaire**. Aucune copie de code de CISO Assistant.

## Conséquences

- Un seul langage. Django (6.x, puis 6.2 LTS dès avril 2027) fournit nativement une grande partie des protections ASVS.
- Le MVP est à écrire entièrement (plusieurs mois). Le pilote CISO Assistant permet de vendre et d'apprendre pendant ce temps.
- Hébergement : 0 € jusqu'à la mise en production du MVP, puis environ 10 à 15 €/mois (VPS, stockage objet, sauvegardes chez OVHcloud ou Scaleway), refacturés dans les missions.
- Changer de framework plus tard reviendrait à tout réécrire.
