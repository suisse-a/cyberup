---
title: Politique de sauvegarde et de restauration
category: Continuité
version: "1"
---
## 1. Périmètre

Sont sauvegardés : serveurs de fichiers, ERP, messagerie, bases de données métier, programmes et paramètres des équipements de production.

## 2. Règle 3-2-1

- **3** copies des données ;
- sur **2** supports différents ;
- dont **1** copie hors ligne ou immuable, inaccessible depuis le réseau de l'entreprise.

## 3. Fréquence et conservation

| Données | Fréquence | Conservation |
|---|---|---|
| Données métier et ERP | Quotidienne | 30 jours |
| Serveurs complets | Hebdomadaire | 3 mois |
| Copie hors ligne | Mensuelle | 1 an |

## 4. Tests

Une **restauration de test** est réalisée au moins une fois par trimestre et documentée (date, périmètre, durée, résultat).

## 5. Responsabilités

Le responsable informatique s'assure du bon fonctionnement des sauvegardes et signale tout échec au référent cybersécurité.
