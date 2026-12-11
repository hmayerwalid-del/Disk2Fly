# Historique intelligent - Documentation

## Vue d'ensemble

Le module d'historique intelligent de Disk2Fly permet de suivre l'évolution de l'utilisation de l'espace disque au fil du temps. Il enregistre automatiquement des snapshots périodiques et fournit des outils d'analyse pour détecter les problèmes potentiels.

## Fonctionnalités

### 1. Snapshots automatiques

- **Enregistrement automatique** : Un snapshot est créé automatiquement à la fin de chaque analyse complète
- **Stockage compact** : Les snapshots incluent :
  - Taille totale du dossier analysé
  - Espace libre sur le disque
  - Nombre de fichiers
  - Top 50 des dossiers volumineux
  - Statistiques détaillées par extension, catégorie, etc.

### 2. Visualisation temporelle

- **Graphique d'évolution** : Affiche l'évolution de l'espace utilisé et libre au fil du temps
- **Graphique en lignes** : Utilise Canvas natif pour des performances optimales
- **Période configurable** : Affiche jusqu'à 50 snapshots historiques

### 3. Détection de croissance rapide

Le système détecte automatiquement les dossiers qui grossissent rapidement :

- **Seuil de croissance** : >10% par semaine (configurable)
- **Seuil de taille** : >1GB de croissance absolue
- **Classement automatique** : Les dossiers sont triés par croissance

### 4. Alertes espace disque

- **Alerte espace faible** : Notification quand l'espace libre < 10%
- **Visualisation** : Indication visuelle dans l'interface
- **Historique** : Conservation de l'historique des alertes

### 5. Comparaison entre dates

- **Comparaison flexible** : Compare deux snapshots quelconques
- **Différences détaillées** :
  - Évolution de la taille totale
  - Évolution de l'espace libre
  - Nombre de fichiers ajoutés/supprimés
  - Liste des dossiers à croissance rapide

## Architecture technique

### Base de données

Table `history` dans SQLite :

```sql
CREATE TABLE IF NOT EXISTS history(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp INTEGER NOT NULL,
    root TEXT NOT NULL,
    total_size INTEGER NOT NULL,
    free_space INTEGER NOT NULL,
    file_count INTEGER NOT NULL,
    snapshot_data TEXT
);
CREATE INDEX IF NOT EXISTS history_root ON history(root, timestamp DESC);
```

### API REST

#### POST /api/history/snapshot

Enregistre un nouveau snapshot.

**Paramètres** :
```json
{
  "root": "C:\\Users",
  "scan_id": "123"
}
```

**Réponse** :
```json
{
  "ok": true,
  "timestamp": 1234567890
}
```

#### POST /api/history

Récupère l'historique pour un dossier.

**Paramètres** :
```json
{
  "root": "C:\\Users",
  "limit": 50
}
```

**Réponse** :
```json
{
  "root": "C:\\Users",
  "history": [
    {
      "id": 1,
      "timestamp": 1234567890,
      "date": "2024-01-15T10:30:00",
      "total_size": 50000000000,
      "free_space": 10000000000,
      "file_count": 12345,
      "data": {
        "top_folders": [...],
        "scan_id": "123",
        "stats": {...}
      }
    }
  ],
  "count": 10
}
```

#### POST /api/history/compare

Compare deux snapshots.

**Paramètres** :
```json
{
  "root": "C:\\Users",
  "date1": 1234567000,
  "date2": 1234567890
}
```

**Réponse** :
```json
{
  "root": "C:\\Users",
  "date1": "2024-01-10T10:00:00",
  "date2": "2024-01-15T10:30:00",
  "timestamp1": 1234567000,
  "timestamp2": 1234567890,
  "size_diff": 5000000000,
  "free_diff": -5000000000,
  "files_diff": 234,
  "growing_folders": [
    {
      "path": "C:\\Users\\Documents\\Project",
      "size_before": 1000000000,
      "size_after": 1500000000,
      "growth": 500000000,
      "growth_pct": 50.0,
      "weekly_growth_pct": 350.0
    }
  ],
  "low_space_alert": false,
  "free_space_pct": 20.5
}
```

### Module JavaScript

Le module `history-tracker.js` fournit une API JavaScript pour interagir avec l'historique :

```javascript
// Initialisation
HistoryTracker.init();

// Enregistrer un snapshot manuel
HistoryTracker.saveSnapshot();

// Charger l'historique
HistoryTracker.loadHistory();

// Comparer avec le snapshot précédent
HistoryTracker.compareWithPrevious(index);
```

## Interface utilisateur

### Onglet Historique

L'interface comprend :

1. **Graphique d'évolution**
   - Courbe de l'espace utilisé
   - Courbe de l'espace libre
   - Échelle temporelle

2. **Liste des snapshots**
   - Date et heure
   - Statistiques principales
   - Bouton de comparaison

3. **Zone d'alertes**
   - Alertes d'espace faible
   - Alertes de croissance rapide
   - Notifications importantes

4. **Comparaison détaillée**
   - Modal avec différences
   - Table des dossiers à croissance rapide
   - Indicateurs visuels (couleurs)

## Configuration

### Paramètres personnalisables

Dans `history-tracker.js` :

```javascript
const AUTO_SNAPSHOT_INTERVAL = 24 * 60 * 60 * 1000; // 24h
const GROWTH_THRESHOLD = 10; // 10% par semaine
const LOW_SPACE_THRESHOLD = 10; // 10% d'espace libre
```

### Rétention des données

- **Limite par défaut** : 50 snapshots par dossier
- **Nettoyage automatique** : Les snapshots les plus anciens peuvent être supprimés
- **Stockage** : SQLite (base locale)

## Performance

### Optimisations

1. **Stockage compact** : Seuls les top 50 dossiers sont enregistrés
2. **Indexation** : Index sur `(root, timestamp DESC)` pour requêtes rapides
3. **Lazy loading** : Les données ne sont chargées que lorsque l'onglet est actif
4. **Canvas natif** : Pas de dépendance externe pour les graphiques

### Consommation mémoire

- **Par snapshot** : ~50-100 Ko (selon le nombre de dossiers)
- **50 snapshots** : ~2.5-5 Mo
- **Impact base de données** : Minimal grâce à la compression JSON

## Cas d'usage

### 1. Surveillance de projets

Suivre l'évolution d'un dossier de projet pour identifier :
- Les builds qui accumulent des fichiers
- Les caches qui grossissent
- Les fichiers temporaires oubliés

### 2. Gestion de serveurs

Monitorer l'espace disque de dossiers critiques :
- Logs qui grossissent trop vite
- Bases de données qui explosent
- Uploads utilisateurs

### 3. Nettoyage préventif

Détecter avant qu'il ne soit trop tard :
- Dossiers qui vont manquer d'espace
- Croissance anormale
- Fichiers volumineux oubliés

## Évolutions futures

### Améliorations possibles

1. **Export de rapports**
   - PDF avec graphiques
   - CSV des données
   - Rapports planifiés

2. **Prédictions**
   - Estimation de l'espace futur
   - Alertes prédictives
   - Tendances à long terme

3. **Comparaisons avancées**
   - Comparaison de plusieurs périodes
   - Analyse de saisonnalité
   - Détection d'anomalies

4. **Intégration**
   - Webhooks pour alertes
   - API REST pour monitoring externe
   - Synchronisation cloud (optionnelle)

## Dépannage

### Problèmes courants

**Les snapshots ne s'enregistrent pas**
- Vérifier que l'analyse est terminée (`status = 'done'`)
- Vérifier les permissions d'écriture sur la base SQLite
- Consulter les logs du serveur

**Le graphique ne s'affiche pas**
- Vérifier qu'il y a au moins 2 snapshots
- Ouvrir la console développeur pour voir les erreurs
- Vérifier que Canvas est supporté par le navigateur

**La comparaison échoue**
- Vérifier que les deux timestamps existent
- Vérifier que les snapshots ont des données valides
- Essayer avec d'autres snapshots

## Tests

### Tests unitaires Python

Le fichier `tests/test_history.py` contient les tests :

```python
def test_history_snapshot()
def test_history_get()
def test_history_compare()
def test_growing_folders_detection()
def test_low_space_alert()
```

### Tests manuels

1. **Enregistrer un snapshot**
   - Faire une analyse complète
   - Vérifier qu'un snapshot est créé
   - Consulter la table `history`

2. **Afficher l'historique**
   - Ouvrir l'onglet Historique
   - Vérifier que le graphique s'affiche
   - Vérifier la liste des snapshots

3. **Comparer deux snapshots**
   - Cliquer sur "Comparer" pour un snapshot
   - Vérifier le modal de comparaison
   - Vérifier les dossiers à croissance rapide

## Maintenance

### Nettoyage de l'historique

Pour supprimer les anciens snapshots :

```sql
DELETE FROM history 
WHERE timestamp < strftime('%s', 'now', '-6 months');
```

### Vérification de l'intégrité

```sql
-- Compter les snapshots par dossier
SELECT root, COUNT(*) as count 
FROM history 
GROUP BY root;

-- Vérifier les snapshots sans données
SELECT COUNT(*) 
FROM history 
WHERE snapshot_data IS NULL;
```

## Support

Pour toute question ou problème :
1. Consulter les logs du serveur
2. Vérifier la console développeur du navigateur
3. Consulter la documentation de l'API
4. Créer un ticket sur le dépôt du projet
