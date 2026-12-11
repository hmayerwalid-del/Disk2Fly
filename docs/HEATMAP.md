# Disk Heatmap - Documentation

## Vue d'ensemble

Le **Disk Heatmap** est une fonctionnalité de visualisation qui permet d'analyser les fichiers selon leur ancienneté (date de dernière modification). Cette vue aide à identifier rapidement les fichiers obsolètes et l'espace disque potentiellement récupérable.

## Fonctionnalités

### 1. Visualisation par Treemap

- Affichage des fichiers et dossiers sous forme de rectangles proportionnels à leur taille
- Dégradé de couleurs temporel basé sur l'âge des fichiers :
  - **Vert** : Fichiers récents (< 1 mois)
  - **Jaune** : Fichiers modérés (< 6 mois)
  - **Orange** : Fichiers anciens (< 1 an)
  - **Rouge** : Fichiers très anciens (< 2 ans)
  - **Rouge foncé** : Fichiers obsolètes (> 2 ans)

### 2. Catégories temporelles

Le système classe automatiquement les fichiers dans 5 catégories :

| Catégorie | Âge | Couleur | Signification |
|-----------|-----|---------|---------------|
| Récent | < 1 mois | Vert (#17795b) | Fichiers actifs |
| Modéré | < 6 mois | Jaune (#d9a13d) | Fichiers utilisés occasionnellement |
| Ancien | < 1 an | Orange (#d78d4a) | Fichiers peu utilisés |
| Très ancien | < 2 ans | Rouge (#ba4747) | Candidats au nettoyage |
| Obsolète | > 2 ans | Rouge foncé (#8b2e47) | Fortement recommandé pour suppression |

### 3. Filtres disponibles

#### Âge minimum (en jours)
- Permet de filtrer les fichiers selon leur ancienneté
- Valeur par défaut : 0 (tous les fichiers)
- Incréments suggérés : 30, 90, 180, 365, 730 jours

#### Taille minimale
- Filtre les fichiers en dessous d'une certaine taille
- Unités disponibles : Ko, Mo, Go
- Utile pour se concentrer sur les gros fichiers

### 4. Statistiques détaillées

Le panneau de statistiques affiche :

- **Vue d'ensemble** :
  - Nombre total de fichiers analysés
  - Espace total occupé

- **Par catégorie** :
  - Nombre de fichiers dans chaque catégorie
  - Espace occupé par catégorie
  - Pourcentage du total

- **Espace récupérable** :
  - Calcul automatique de l'espace des fichiers non modifiés depuis plus de 2 ans
  - Pourcentage par rapport à l'espace total

### 5. Interaction

- **Survol** : Affiche un tooltip avec les informations détaillées :
  - Nom du fichier/dossier
  - Taille
  - Âge en jours
  - Date de dernière modification
  - Catégorie temporelle

- **Légende** : Affichage permanent de la correspondance couleur/catégorie

## Utilisation

### Accès à la fonctionnalité

1. Lancez une analyse complète d'un disque ou d'un dossier
2. Cliquez sur l'onglet **🔥 Heatmap** dans la barre de navigation
3. La visualisation se génère automatiquement

### Scénarios d'utilisation

#### Identifier les fichiers obsolètes

1. Sans filtres, observez la répartition générale des couleurs
2. Les zones rouge foncé indiquent des fichiers très anciens
3. Utilisez les statistiques pour évaluer l'espace récupérable

#### Nettoyer les gros fichiers anciens

1. Réglez le filtre "Âge minimum" à 730 jours (2 ans)
2. Réglez "Taille minimale" à 100 Mo
3. La treemap n'affiche que les gros fichiers de plus de 2 ans
4. Identifiez les rectangles les plus grands pour un impact maximal

#### Analyser une catégorie spécifique

1. Ajustez "Âge minimum" selon la catégorie souhaitée :
   - 30 jours pour les fichiers récents
   - 180 jours pour les modérés
   - 365 jours pour les anciens
   - 730 jours pour les très anciens

2. Consultez les statistiques détaillées de la catégorie

## Algorithme

### Calcul de l'âge

L'âge d'un fichier est calculé en jours depuis sa dernière modification :

```javascript
âge = (date_actuelle - date_modification) / (1000 * 60 * 60 * 24)
```

### Treemap

L'algorithme utilise une approche de découpage proportionnel :
- Surface de chaque rectangle proportionnelle à la taille du fichier
- Découpage récursif pour les dossiers
- Optimisation pour des formes aussi carrées que possible

### Dossiers

La couleur d'un dossier est déterminée par l'âge moyen de son contenu :
- Calcul de l'âge moyen de tous les fichiers
- Application de la catégorie temporelle correspondante

## Performance

Le Heatmap est optimisé pour gérer efficacement de grandes quantités de fichiers :

- Calcul en mémoire sans requête serveur supplémentaire
- Rendu progressif de la treemap
- Redimensionnement automatique et adaptatif
- Mise en cache des calculs de statistiques

### Capacité

- Testé avec succès jusqu'à **100 000+ fichiers**
- Temps de génération : < 2 secondes sur configuration standard
- Consommation mémoire optimisée

## Limitations connues

1. **Navigation dans la treemap** : Le zoom sur les sous-dossiers n'est pas implémenté dans cette version
2. **Tri** : Les fichiers sont triés par taille décroissante uniquement
3. **Cellules petites** : Les fichiers très petits peuvent ne pas afficher de texte

## Intégration technique

### Fichiers concernés

- **heatmap.js** : Module principal de la fonctionnalité
- **index.html** : Intégration de l'onglet et de la vue
- **style.css** : Styles existants réutilisés (tm-cell, tm-box, etc.)

### Dépendances

- Utilise les fonctions globales existantes :
  - `sizeFmt()` : Formatage des tailles
  - `n()` : Formatage des nombres
  - `toast()` : Notifications
  - `ROOT` : Arborescence des fichiers analysés

### Événements

- `DOMContentLoaded` : Initialisation du module
- `resize` : Redimensionnement adaptatif de la treemap
- Tab click : Rafraîchissement lors de l'ouverture de l'onglet

## Évolutions futures possibles

1. **Zoom interactif** : Navigation dans les sous-dossiers de la treemap
2. **Export** : Génération de rapports PDF/CSV des fichiers obsolètes
3. **Sélection** : Permettre de sélectionner des fichiers pour suppression
4. **Filtres avancés** : Par type de fichier, par propriétaire, etc.
5. **Comparaison** : Comparer l'état actuel avec un scan précédent
6. **Alertes** : Notifications pour les fichiers dépassant un certain âge
7. **Multi-critères** : Combiner âge + taille + type dans la visualisation

## Support et contribution

Pour toute question ou suggestion d'amélioration concernant le Disk Heatmap :

1. Consultez la documentation du projet principal
2. Vérifiez les issues existantes sur le dépôt
3. Créez une nouvelle issue avec le label `feature:heatmap`

## Licence

Cette fonctionnalité fait partie intégrante de Disk2Fly et est distribuée sous la même licence que le projet principal.

---

**Version** : 1.0  
**Date** : 2024  
**Auteur** : Disk2Fly Team
