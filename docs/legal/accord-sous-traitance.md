# Accord de sous-traitance de données personnelles (article 28 du RGPD)

> **Brouillon, version 0.1 du 2 décembre 2026. À faire relire par un juriste avant usage.**

**Entre** [À COMPLÉTER : nom du Client], ci-après le « Responsable de traitement »,
**et** [À COMPLÉTER : raison sociale de CyberUp], ci-après le « Sous-traitant ».

Le présent accord est annexé au contrat de service CyberUp (le « Contrat ») et fait partie intégrante de celui-ci.

## 1. Objet

Le présent accord fixe les conditions dans lesquelles le Sous-traitant traite, pour le compte du Responsable de traitement, les données personnelles nécessaires à la fourniture de la plateforme CyberUp, conformément à l'article 28 du règlement (UE) 2016/679 (« RGPD »).

## 2. Description du traitement

| Élément | Description |
|---|---|
| Nature et finalité | Hébergement et mise à disposition d'une plateforme de pilotage de la cybersécurité et de la conformité ; accompagnement par un consultant |
| Durée | Durée du Contrat, plus la période de restitution et de suppression (article 10) |
| Personnes concernées | Utilisateurs de la plateforme (dirigeants, salariés du Client) ; personnes citées dans les contenus saisis par le Client (référents, propriétaires de risques, personnes concernées décrites dans le registre RGPD) |
| Catégories de données | Identification et coordonnées professionnelles (nom, courriel, rôle) ; données de connexion et de sécurité (journal d'audit, adresses IP, facteurs d'authentification chiffrés) ; contenus saisis ou déposés par le Client (évaluations, risques, actions, preuves, politiques, registre RGPD) |
| Données sensibles | Aucune n'est requise par le service. Le Client s'engage à ne pas déposer de données sensibles (article 9) ou de santé dans les preuves, sauf accord préalable écrit |

## 3. Obligations du Sous-traitant

Le Sous-traitant s'engage à :

1. traiter les données **uniquement sur instruction documentée** du Responsable de traitement, y compris pour les transferts. Le Contrat, le présent accord et l'utilisation de la plateforme par le Client constituent ces instructions. Si une instruction lui paraît contraire au RGPD, il en informe immédiatement le Responsable de traitement ;
2. garantir la **confidentialité** : les personnes autorisées à traiter les données sont soumises à une obligation de confidentialité ;
3. mettre en œuvre les **mesures de sécurité** de l'annexe 1 ;
4. respecter les conditions de recours à un **sous-traitant ultérieur** (article 5) ;
5. **aider** le Responsable de traitement, dans la mesure du possible, à répondre aux demandes d'exercice des droits des personnes, à réaliser ses analyses d'impact et à respecter ses obligations de sécurité et de notification ;
6. **supprimer ou restituer** les données à la fin du Contrat (article 10) ;
7. mettre à disposition les informations nécessaires pour démontrer le respect du présent accord et permettre des **audits** (article 9).

## 4. Localisation et transferts

Les données sont hébergées **exclusivement en France**, chez des prestataires établis dans l'Union européenne. Aucun transfert hors de l'Union européenne n'est réalisé. Le Sous-traitant n'a recours à aucun prestataire soumis à une législation extra-européenne lui permettant d'être contraint de communiquer les données à une autorité étrangère.

## 5. Sous-traitants ultérieurs

5.1. Le Responsable de traitement autorise de manière générale le recours aux sous-traitants ultérieurs listés en annexe 2.

5.2. Le Sous-traitant informe le Responsable de traitement par écrit de tout ajout ou remplacement au moins **30 jours** à l'avance. Le Responsable de traitement peut s'y opposer pour un motif légitime lié à la protection des données ; à défaut d'accord, il peut résilier la partie du Contrat concernée sans pénalité.

5.3. Le Sous-traitant impose à ses sous-traitants ultérieurs les mêmes obligations que celles du présent accord et reste responsable de leur exécution.

## 6. Droits des personnes

Les personnes concernées peuvent exercer leurs droits auprès du Responsable de traitement. Si le Sous-traitant reçoit directement une demande, il la transmet au Responsable de traitement sous **5 jours ouvrés** sans y répondre lui-même. Le dirigeant du Client peut lui-même corriger, désactiver et exporter les données des utilisateurs depuis la plateforme.

## 7. Violations de données

Le Sous-traitant notifie au Responsable de traitement toute violation de données personnelles **dans un délai maximal de 48 heures** après en avoir pris connaissance, par courriel au contact désigné, avec les informations disponibles : nature de la violation, catégories et nombre approximatif de personnes et d'enregistrements concernés, conséquences probables, mesures prises ou envisagées. Il complète ces informations au fur et à mesure. La notification à la CNIL et l'information des personnes restent de la responsabilité du Responsable de traitement, avec l'aide du Sous-traitant.

## 8. Registre

Le Sous-traitant tient un registre des catégories d'activités de traitement effectuées pour le compte de ses clients (article 30.2 du RGPD).

## 9. Audits

Le Sous-traitant met à disposition, sur demande, la documentation de sécurité (dont l'auto-évaluation OWASP ASVS et les résultats des derniers tests de sécurité). Le Responsable de traitement peut réaliser ou faire réaliser par un auditeur indépendant, non concurrent et tenu au secret, un audit sur pièces et sur place **une fois par an**, avec un préavis de 30 jours, à ses frais, sans accès aux données des autres clients.

## 10. Fin du traitement

À la fin du Contrat, le Sous-traitant met à disposition un export des données du Client pendant **90 jours**, puis supprime les données de la plateforme. Les copies présentes dans les sauvegardes chiffrées sont effacées à l'expiration de leur durée de conservation (35 jours au plus). Le Sous-traitant atteste par écrit de la suppression sur demande. Le journal d'audit peut être conservé [1 an] pour la sécurité et la défense des droits du Sous-traitant.

## 11. Responsabilité

Chaque partie est responsable des manquements qui lui sont imputables, dans les limites prévues au Contrat, sauf disposition impérative contraire.

---

## Annexe 1. Mesures techniques et organisationnelles

**Contrôle d'accès**
- Authentification à deux facteurs obligatoire pour tous les utilisateurs (application TOTP, clé de sécurité ou passkey) ; secrets d'authentification chiffrés en base.
- Rôles et droits définis (consultant, dirigeant, contributeur, salarié), refus par défaut, déconnexion après 30 minutes d'inactivité.
- Accès d'administration limités aux consultants de CyberUp, sur une adresse non publique.

**Cloisonnement des clients**
- Filtrage systématique par client dans l'application, doublé du cloisonnement par ligne (Row-Level Security) de PostgreSQL ; l'application utilise un compte de base de données qui ne peut pas contourner ce cloisonnement.
- Tests automatiques d'isolation sur chaque page, à chaque modification du logiciel.

**Chiffrement**
- Communications chiffrées (HTTPS, TLS 1.2 minimum, HSTS).
- Sauvegardes chiffrées avant leur sortie du serveur ; clé de déchiffrement conservée hors du serveur.

**Traçabilité**
- Journal d'audit des opérations sensibles (connexions, exports, téléchargements, validations), non modifiable par l'application.

**Développement sécurisé**
- Revue de chaque modification, tests automatisés, analyse des dépendances vulnérables, analyse statique du code, recherche de secrets et scan de l'image à chaque modification.
- Aucune ressource chargée depuis des tiers (pas de CDN), politique de sécurité du contenu stricte.

**Continuité**
- Sauvegarde chaque nuit, copie chez un second hébergeur français, test de restauration trimestriel.
- Supervision de la disponibilité, des erreurs, de l'espace disque et du certificat.

**Organisation**
- Engagement de confidentialité des intervenants, procédure de gestion des incidents et de signalement des vulnérabilités (`/.well-known/security.txt`).

## Annexe 2. Sous-traitants ultérieurs

| Sous-traitant | Service | Localisation des données | Données concernées |
|---|---|---|---|
| [À COMPLÉTER : ex. OVHcloud ou Scaleway] | Hébergement du serveur et de la base | France | Toutes |
| [À COMPLÉTER : ex. OVHcloud ou Scaleway] | Stockage objet des preuves | France | Preuves déposées |
| [À COMPLÉTER : second fournisseur] | Copie des sauvegardes chiffrées | France | Toutes, chiffrées |
| [À COMPLÉTER : ex. Brevo] | Envoi des courriels (invitations, réinitialisations) | Union européenne | Nom, courriel |

Pendant la phase pilote, la plateforme est hébergée sur le poste de travail du consultant de CyberUp (disque chiffré, en France) : aucun sous-traitant d'hébergement n'intervient.
