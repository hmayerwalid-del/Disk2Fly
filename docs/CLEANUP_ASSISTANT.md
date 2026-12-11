# Assistant de Nettoyage Intelligent - Documentation

## Vue d'ensemble

L'Assistant de Nettoyage Intelligent est une fonctionnalité avancée de Disk2Fly qui analyse automatiquement votre système de fichiers pour détecter les éléments pouvant être supprimés en toute sécurité afin de libérer de l'espace disque.

## Fonctionnalités

### Détection Automatique

L'assistant détecte et catégorise automatiquement les fichiers et dossiers suivants :

#### 🗄️ Caches Applicatifs
- **Détection** : Dossiers et fichiers de cache d'applications
- **Critères** :
  - Noms contenant "cache", "__pycache__", ".cache"
  - Caches spécifiques : npm-cache, yarn-cache, pip-cache
  - Caches de navigateurs (Chrome, Firefox)
  - Miniatures et caches d'icônes
  - Dossiers dans `AppData\Local\` contenant "cache"
  - Dossiers `temp`, `tmp`

#### 📦 Anciens Installateurs
- **Détection** : Fichiers d'installation volumineux
- **Critères** :
  - Extensions : .msi, .exe, .dmg, .pkg, .deb, .rpm
  - Mots-clés : setup, install, installer
  - Taille minimale : 100 Mo
- **Raison** : Les installateurs ne sont généralement plus nécessaires après installation

#### 👨‍💻 Dossiers de Développement
- **Détection** : Dossiers liés au développement logiciel
- **Critères** :
  - node_modules, __pycache__, .git
  - venv, env, virtualenv (environnements Python)
  - vendor, bower_components
  - target, build, dist (dossiers de compilation)
  - .gradle, bin, obj, packages
  - Taille minimale : 10 Mo
- **Attention** : Vérifiez avant suppression si le projet est encore actif

#### 📥 Téléchargements Anciens
- **Détection** : Fichiers volumineux non utilisés depuis longtemps
- **Critères** :
  - Localisation : dossier "Downloads" ou "Téléchargements"
  - Âge : Plus de 6 mois sans modification
  - Taille minimale : 50 Mo

#### 🎬 Vidéos Temporaires
- **Détection** : Fichiers vidéo temporaires ou de cache
- **Critères** :
  - Extensions : .mp4, .avi, .mkv, .mov, .wmv, .flv, .webm, .m4v
  - Mots-clés : temp, tmp, cache, buffer, preview, draft
  - Taille minimale : 100 Mo

#### 🗑️ Fichiers Temporaires Volumineux
- **Détection** : Tous types de fichiers temporaires
- **Critères** :
  - Préfixe : ~ (fichiers temporaires système)
  - Extensions : .tmp, .temp, .bak, .old
  - Localisation : dossiers temp, tmp, temporary
  - Taille minimale : 500 Mo

## Interface Utilisateur

### Lancement de l'Analyse

1. Accédez à l'onglet **"Nettoyage"** dans la barre de navigation
2. Cliquez sur le bouton **"Analyser maintenant"**
3. L'analyse démarre et scanne tous les fichiers indexés

### Résultats de l'Analyse

Les résultats sont présentés par catégories avec :

- **Icône** : Symbole visuel de la catégorie
- **Nom de la catégorie** : Type de fichiers détectés
- **Compteur** : Nombre d'éléments trouvés
- **Espace récupérable** : Taille totale de la catégorie
- **Case à cocher globale** : Sélectionner/désélectionner toute la catégorie

### Liste Détaillée

Pour chaque catégorie, les 5 premiers éléments sont affichés avec :

- **Type** : Icône fichier 📄 ou dossier 📁
- **Nom** : Nom complet de l'élément
- **Chemin** : Emplacement sur le disque
- **Taille** : Espace occupé
- **Case à cocher** : Sélection individuelle

Un bouton **"Afficher X élément(s) supplémentaire(s)"** permet de voir tous les éléments d'une catégorie.

### Sélection et Suppression

#### Sélection Individuelle
- Cochez/décochez chaque élément individuellement
- Le compteur de sélection se met à jour automatiquement

#### Sélection par Catégorie
- Utilisez la case **"Tout sélectionner"** pour sélectionner tous les éléments d'une catégorie
- Décocher un élément individuel décoche automatiquement la case de catégorie

#### Accepter les Recommandations
Le bouton **"Accepter toutes les recommandations"** permet :
- Si aucun élément sélectionné : Sélectionne automatiquement TOUT
- Si des éléments sélectionnés : Supprime uniquement les éléments cochés

### Processus de Suppression

1. **Confirmation Double**
   - Une boîte de dialogue affiche le nombre d'éléments et l'espace total
   - Une case à cocher de confirmation doit être activée : *"Je comprends que ces fichiers seront supprimés"*
   - Le bouton "Supprimer" n'est actif qu'après validation de la case

2. **Suppression Sécurisée**
   - Les fichiers sont déplacés vers la **Corbeille Windows**
   - Aucune suppression définitive immédiate
   - Possibilité de restauration depuis la corbeille

3. **Progression**
   - Une barre de progression s'affiche pendant la suppression
   - Message de confirmation avec le nombre d'éléments supprimés
   - L'espace récupéré est affiché

4. **Actualisation**
   - La liste est automatiquement rafraîchie après suppression
   - Les éléments supprimés disparaissent de la liste
   - Nouvelle analyse possible pour trouver d'autres fichiers

## Sécurité

### Mécanismes de Protection

1. **Confirmation Obligatoire**
   - Double confirmation avant toute suppression
   - Case à cocher explicite de compréhension
   - Affichage détaillé de ce qui sera supprimé

2. **Corbeille Windows**
   - Tous les fichiers vont dans la corbeille
   - Possibilité de restauration complète
   - Pas de suppression définitive par l'assistant

3. **Logs des Opérations**
   - Toutes les opérations sont enregistrées dans la console navigateur
   - En cas d'erreur, le message est affiché à l'utilisateur
   - Traçabilité complète des actions

4. **Validation Côté Serveur**
   - L'API backend valide chaque requête
   - Vérification du jeton de sécurité
   - Contrôle des permissions d'accès

5. **Limitation des Résultats**
   - Maximum 50 éléments affichés par catégorie initialement
   - Limite de 10 000 entrées analysées
   - Protection contre les surcharges mémoire

### Recommandations d'Utilisation

#### ✅ Bonnes Pratiques

1. **Toujours vérifier avant de supprimer**
   - Examinez la liste des fichiers détectés
   - Décochez les éléments dont vous n'êtes pas sûr
   - Privilégiez la suppression par catégorie après vérification

2. **Faire un scan complet d'abord**
   - Lancez une analyse complète du disque avant d'utiliser l'assistant
   - Assurez-vous que l'analyse est terminée (statut "done")

3. **Sauvegarder les données importantes**
   - Même si les fichiers vont dans la corbeille, faites une sauvegarde
   - Vérifiez particulièrement les dossiers de développement

4. **Vider la corbeille avec précaution**
   - Ne videz pas immédiatement la corbeille après nettoyage
   - Vérifiez que tout fonctionne correctement
   - Attendez quelques jours avant suppression définitive

#### ⚠️ Précautions

1. **Dossiers de Développement**
   - Ne supprimez pas `node_modules` ou `venv` de projets actifs
   - Vérifiez que vous pouvez régénérer ces dossiers si nécessaire
   - Consultez votre équipe pour les projets partagés

2. **Caches Applicatifs**
   - Certains caches se régénèrent automatiquement
   - D'autres peuvent ralentir temporairement l'application
   - Les applications peuvent redemander des paramètres

3. **Anciens Installateurs**
   - Gardez les installateurs de logiciels que vous réinstallez souvent
   - Vérifiez que vous avez une source de téléchargement fiable
   - Certains installateurs hors ligne peuvent être difficiles à retrouver

## Architecture Technique

### Frontend (cleanup-assistant.js)

```javascript
class CleanupAssistant {
  - runSmartAnalysis()      // Lance l'analyse
  - analyzeForCleanup()     // Analyse les fichiers
  - renderRecommendations() // Affiche les résultats
  - acceptAllRecommendations() // Gère la suppression
}
```

### Méthodes de Détection

Chaque catégorie a sa méthode de détection :
- `isCacheFolder(name, path)` : Détecte les caches
- `isInstaller(name)` : Détecte les installateurs
- `isDevFolder(name)` : Détecte les dossiers de dev
- `isInDownloads(path)` : Vérifie si dans Downloads
- `isTempVideo(name, path)` : Détecte vidéos temporaires
- `isTempFile(name, path)` : Détecte fichiers temporaires

### Communication API

#### Récupération des Données
```
GET /api/scan/{scanId}/entries?parent=root&sort=size&dir=desc&limit=10000
```

#### Suppression des Fichiers
```
POST /api/delete
Body: {
  sid: scanId,
  ids: [entryId1, entryId2, ...]
}
```

### Gestion de l'État

- `recommendations[]` : Liste des catégories et fichiers détectés
- `selectedItems Set()` : Ensemble des éléments sélectionnés
- `currentScanId` : ID du scan actif

## Évolutions Futures

### Améliorations Prévues

1. **Filtres Personnalisés**
   - Création de règles de détection personnalisées
   - Sauvegarde de profils de nettoyage
   - Import/Export de configurations

2. **Planification Automatique**
   - Nettoyage automatique périodique
   - Alertes quand l'espace disque est bas
   - Rapports d'historique de nettoyage

3. **Intelligence Artificielle**
   - Apprentissage des habitudes de l'utilisateur
   - Prédiction des fichiers inutiles
   - Suggestions personnalisées

4. **Statistiques Avancées**
   - Graphiques d'évolution de l'espace libéré
   - Comparaison avant/après nettoyage
   - Catégories les plus volumineuses

5. **Intégration Cloud**
   - Déplacement vers cloud storage au lieu de suppression
   - Synchronisation des configurations entre machines
   - Backup automatique avant suppression

## Support et Contact

### Problèmes Connus

1. **Scan non terminé**
   - **Symptôme** : Message "Veuillez d'abord effectuer un scan"
   - **Solution** : Lancez ou complétez une analyse du disque

2. **Aucune recommandation**
   - **Symptôme** : Message "Aucune recommandation trouvée"
   - **Solution** : Votre système est propre, ou augmentez la zone d'analyse

3. **Erreur de suppression**
   - **Symptôme** : Certains fichiers ne peuvent être supprimés
   - **Solution** : Vérifiez les permissions, fermez les applications utilisant ces fichiers

### Journalisation

Les logs sont disponibles dans :
- **Console navigateur** : Ouvrez les outils de développement (F12)
- **Console serveur** : Vérifiez le terminal où Disk2Fly est lancé

### Restauration

Pour restaurer des fichiers supprimés :
1. Ouvrez la **Corbeille Windows**
2. Recherchez les fichiers par nom ou date
3. Clic droit → **Restaurer**

## Licence et Crédits

Assistant de Nettoyage Intelligent pour **Disk2Fly**  
Développé dans le cadre du projet d'amélioration Disk2Fly Phase 2.2  

---

**Dernière mise à jour** : Décembre 2024  
**Version** : 1.0.0  
**Compatibilité** : Disk2Fly v2.x+
