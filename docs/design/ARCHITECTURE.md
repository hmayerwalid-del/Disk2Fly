# 🏗️ Architecture et Design

## Vue d'ensemble

Ce document décrit l'architecture technique, les choix de design et les patterns utilisés dans Clair / Disk2Fly.

---

## 📐 Architecture Globale

### Pattern : Client-Serveur Local

```
┌─────────────────────────────────────────────────────────────┐
│                     COUCHE PRÉSENTATION                      │
│                      (Navigateur Web)                        │
│  ┌────────────────────────────────────────────────────────┐ │
│  │               index.html (SPA)                         │ │
│  │  - 4,600 lignes HTML/CSS/JS vanilla                   │ │
│  │  - Pas de framework (performance maximale)            │ │
│  │  - État géré en mémoire                               │ │
│  └────────────────────────────────────────────────────────┘ │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        │ HTTP/JSON (REST API)
                        │ Localhost:8765
                        │
┌───────────────────────▼─────────────────────────────────────┐
│                     COUCHE MÉTIER                            │
│                   (Python 3.7+ Backend)                      │
│  ┌────────────────────────────────────────────────────────┐ │
│  │                    app.py                              │ │
│  │  - 4,600 lignes Python                                │ │
│  │  - Bibliothèque standard uniquement                   │ │
│  │  - ThreadingHTTPServer (multi-threadé)                │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                              │
│  ┌─────────────────┐  ┌─────────────────┐  ┌────────────┐  │
│  │  Scan Engine    │  │  API Handlers   │  │  Security  │  │
│  │  Multi-threadé  │  │  REST endpoints │  │  HMAC/CSRF │  │
│  └─────────────────┘  └─────────────────┘  └────────────┘  │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        │ SQL
                        │
┌───────────────────────▼─────────────────────────────────────┐
│                   COUCHE DONNÉES                             │
│                  (SQLite Database)                           │
│  ┌────────────────────────────────────────────────────────┐ │
│  │               clair.sqlite3                            │ │
│  │  - Base compacte (~100 octets/fichier)                │ │
│  │  - Index optimisés                                     │ │
│  │  - Mode WAL (Write-Ahead Logging)                     │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

---

## 🗄️ Schéma de Base de Données

### Tables principales

#### 1. `scans`
Métadonnées des analyses

```sql
CREATE TABLE scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    root TEXT NOT NULL,                 -- Racine analysée (C:\Users)
    status TEXT NOT NULL,               -- running, done, interrupted, paused
    files INTEGER DEFAULT 0,            -- Nombre de fichiers
    folders INTEGER DEFAULT 0,          -- Nombre de dossiers
    bytes INTEGER DEFAULT 0,            -- Espace total
    errors INTEGER DEFAULT 0,           -- Erreurs rencontrées
    created TEXT NOT NULL,              -- Date de création
    updated TEXT NOT NULL,              -- Dernière mise à jour
    mode TEXT DEFAULT 'full',           -- full ou refresh
    message TEXT DEFAULT '',            -- Message d'erreur si interrompu
    exclude_json TEXT DEFAULT '{}',     -- Règles d'exclusion (JSON)
    next_id INTEGER DEFAULT 1,          -- Prochain ID d'entrée
    stats_json TEXT                     -- Statistiques (JSON)
);

CREATE INDEX scans_root ON scans(root, created DESC);
```

#### 2. `entries`
Fichiers et dossiers indexés

```sql
CREATE TABLE entries (
    sid INTEGER NOT NULL,               -- ID du scan (FK)
    id INTEGER NOT NULL,                -- ID unique dans ce scan
    parent INTEGER,                     -- ID du parent (NULL = racine)
    name TEXT NOT NULL,                 -- Nom (pas le chemin complet!)
    fl INTEGER NOT NULL,                -- Flags (1=système, 2=dossier)
    size INTEGER NOT NULL,              -- Taille en octets
    ct INTEGER,                         -- Date de création (timestamp)
    mt INTEGER,                         -- Date de modification (timestamp)
    PRIMARY KEY(sid, id)
) WITHOUT ROWID;

CREATE INDEX entries_parent ON entries(sid, parent, name COLLATE NOCASE);
```

**Optimisations** :
- `WITHOUT ROWID` : Économise ~10% d'espace
- Pas de chemin complet : Reconstruit à la volée
- Flags binaires : 1 bit = système, 1 bit = dossier

#### 3. `baseline`
Tailles précédentes pour comparaison

```sql
CREATE TABLE baseline (
    sid INTEGER NOT NULL,
    id INTEGER NOT NULL,
    size INTEGER NOT NULL,
    PRIMARY KEY(sid, id)
) WITHOUT ROWID;

CREATE TABLE baseline_info (
    sid INTEGER PRIMARY KEY,
    taken TEXT NOT NULL,                -- Quand la baseline a été prise
    kind TEXT NOT NULL DEFAULT 'scan'   -- 'scan' ou 'refresh'
);
```

#### 4. `pending`
Dossiers en attente de scan

```sql
CREATE TABLE pending (
    sid INTEGER NOT NULL,
    id INTEGER NOT NULL,
    path TEXT NOT NULL,
    PRIMARY KEY(sid, id)
) WITHOUT ROWID;
```

---

## 🔄 Flux de Données

### 1. Scan initial

```
1. Utilisateur entre un chemin
   ↓
2. POST /api/scan
   ↓
3. Création d'un Job en mémoire
   ↓
4. Insertion dans 'scans' (status=queued)
   ↓
5. Thread de scan démarre
   ├─ Lecture dossier racine
   ├─ Pour chaque élément :
   │  ├─ Insertion dans 'entries'
   │  └─ Si dossier → ajout à 'pending'
   └─ Traite pending jusqu'à vide
   ↓
6. Calcul statistiques (recompute)
   ↓
7. Status → 'done'
   ↓
8. Frontend reçoit notification
```

### 2. Refresh incrémental

```
1. Utilisateur clique "Mise à jour rapide"
   ↓
2. POST /api/refresh
   ↓
3. Récupération du scan précédent (même root)
   ↓
4. Copie des tailles actuelles → baseline
   ↓
5. Thread de scan démarre (mode refresh)
   ├─ Pour chaque dossier :
   │  ├─ Lecture disque
   │  ├─ Lecture base (entries WHERE parent=X)
   │  ├─ Comparaison :
   │  │  ├─ Fichier modifié → UPDATE + stats['updated']++
   │  │  ├─ Fichier nouveau → INSERT + stats['added']++
   │  │  └─ Fichier absent → DELETE + stats['deleted']++
   │  └─ Dossiers non traités → ajout à pending
   └─ Traite pending jusqu'à vide
   ↓
6. Frontend affiche badges temps réel
   ↓
7. Status → 'done'
   ↓
8. Modal récapitulatif s'affiche
```

### 3. Recherche

```
1. Utilisateur entre requête : "ext:pdf size:>10mo"
   ↓
2. Frontend parse la requête
   ↓
3. POST /api/search avec filtres structurés
   ↓
4. Backend construit requête SQL dynamique
   ↓
5. Exécution avec LIMIT/OFFSET (pagination)
   ↓
6. Reconstruction des chemins à la volée
   ↓
7. Retour JSON → Frontend affiche résultats
```

---

## 🧵 Concurrence et Threading

### Modèle de scan multi-threadé

```python
# Configuration
workers = min(8, max(4, os.cpu_count() or 4))
pool = ThreadPoolExecutor(max_workers=workers)

# Pattern
while dossiers_en_attente:
    # Soumettre N tâches en parallèle
    futures = {
        pool.submit(scan_dir, dossier): dossier
        for dossier in next_N_dossiers
    }
    
    # Attendre qu'une tâche se termine
    done, _ = wait(futures, return_when=FIRST_COMPLETED)
    
    # Traiter les résultats
    for future in done:
        result = future.result()
        # Insertion en base (thread-safe car SQLite sérialisé)
        db.execute("BEGIN IMMEDIATE")
        insert_entries(result)
        db.execute("COMMIT")
```

**Avantages** :
- ⚡ Parallélise les I/O disque
- 🔒 Thread-safe (transactions SQLite)
- 🎯 Adaptatif (nombre de CPU)

---

## 🔐 Sécurité

### Modèle de sécurité

```
┌─────────────────────────────────────────┐
│          Jeton de session               │
│  - Généré au démarrage (secrets)        │
│  - Unique par lancement serveur         │
│  - Transmis via X-Clair-Token           │
│  - Validé sur chaque requête            │
└─────────────────────────────────────────┘
              ↓
┌─────────────────────────────────────────┐
│      Validation Host/Origin             │
│  - Host doit être 127.0.0.1:PORT        │
│  - Origin null ou même host             │
│  - Refuse connexions externes           │
└─────────────────────────────────────────┘
              ↓
┌─────────────────────────────────────────┐
│         Protection CSRF                 │
│  - Content-Type: application/json       │
│  - Pas de requêtes "simples"            │
│  - POST avec jeton requis               │
└─────────────────────────────────────────┘
              ↓
┌─────────────────────────────────────────┐
│    Validation côté serveur              │
│  - Chemins dans l'index uniquement      │
│  - Résolution de liens symboliques      │
│  - Vérification existence avant action  │
└─────────────────────────────────────────┘
```

---

## 🎨 Architecture Frontend

### Pattern : SPA (Single Page Application)

```javascript
// État global
const STATE = {
    jobId: null,              // ID du scan actif
    root: "",                 // Racine scannée
    currentView: "explorer",  // Vue active
    filters: {},              // Filtres actifs
    selection: new Set()      // Éléments sélectionnés
};

// Routeur simple
function switchTab(tabName) {
    // 1. Masquer toutes les vues
    document.querySelectorAll('.tab-view').forEach(v => v.hidden = true);
    
    // 2. Afficher la vue demandée
    document.getElementById(tabName + 'View').hidden = false;
    
    // 3. Charger les données si nécessaire
    if (needsRefresh(tabName)) {
        loadViewData(tabName);
    }
}

// Communication API
async function api(method, endpoint, body = null) {
    const response = await fetch(endpoint, {
        method,
        headers: {
            'X-Clair-Token': TOKEN,
            'Content-Type': 'application/json'
        },
        body: body ? JSON.stringify(body) : null
    });
    
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.message || 'Erreur serveur');
    }
    
    return response.json();
}
```

### Gestion de l'état

```javascript
// Pas de framework = gestion manuelle
// Avantages : performance, simplicité, contrôle total

// Pattern Observable
const observers = new Map();

function setState(key, value) {
    STATE[key] = value;
    notify(key, value);
}

function observe(key, callback) {
    if (!observers.has(key)) observers.set(key, []);
    observers.get(key).push(callback);
}

function notify(key, value) {
    observers.get(key)?.forEach(cb => cb(value));
}
```

---

## 📊 Patterns de Design

### 1. Backend : Singleton Pattern

```python
# Une seule instance de Job par scan
JOBS: dict[int, Job] = {}
JOBS_LOCK = threading.Lock()

def get_or_create_job(sid):
    with JOBS_LOCK:
        if sid not in JOBS:
            JOBS[sid] = Job(sid, ...)
        return JOBS[sid]
```

### 2. Frontend : Module Pattern

```javascript
// Encapsulation
const DuplicateManager = (() => {
    let state = {/* ... */};
    
    function init() {/* ... */}
    function run() {/* ... */}
    
    return { init, run }; // API publique
})();
```

### 3. Backend : Factory Pattern

```python
def make_excluder(rules: dict, root: str):
    """Fabrique une fonction d'exclusion selon les règles."""
    patterns = rules.get('paths', [])
    extensions = rules.get('extensions', [])
    # ...
    
    def excluded(path, name, is_dir, ...):
        # Logique d'exclusion
        return should_exclude
    
    return excluded if has_rules else None
```

### 4. Frontend : Observer Pattern

```javascript
// Polling du scan
async function monitorScan(id) {
    do {
        const meta = await api('GET', `/api/job/${id}`);
        notifyObservers('scan:progress', meta);
        await sleep(1000);
    } while (meta.status === 'running');
}

function onScanProgress(callback) {
    observe('scan:progress', callback);
}
```

---

## 🎯 Principes de Design

### 1. Simplicité
- **Pas de framework** : HTML/CSS/JS vanilla
- **Bibliothèque standard** : Pas de dépendances Python
- **Un seul fichier** : index.html contient tout le frontend

### 2. Performance
- **Lazy loading** : Chargement paresseux des données
- **Pagination** : Max 1000 lignes par requête
- **Index optimisés** : Requêtes SQL <100ms
- **Cache** : Résultats en mémoire

### 3. Sécurité
- **Défense en profondeur** : Plusieurs couches de validation
- **Principe du moindre privilège** : Accès localhost uniquement
- **Fail-safe** : Corbeille par défaut, suppression définitive optionnelle

### 4. Maintenabilité
- **Code lisible** : Noms explicites, fonctions courtes
- **Documentation** : Docstrings et commentaires
- **Tests** : Couverture ~85%
- **Modularité** : Fonctions réutilisables

---

## 📈 Scalabilité

### Limites testées

| Métrique | Valeur testée | Performance |
|----------|---------------|-------------|
| **Fichiers** | 2 000 000 | Scan ~30 min, interface fluide |
| **Profondeur** | 500 niveaux | Pas de limitation technique |
| **Nom fichier** | 260 caractères | Limite Windows |
| **Base de données** | 200 Mo | Pour 2M fichiers |
| **Mémoire** | 300 Mo | Pic pendant scan |

### Optimisations futures

- [ ] Index FTS5 pour recherche plein-texte
- [ ] Compression base (VACUUM avec compression)
- [ ] Streaming des résultats (pas tout en mémoire)
- [ ] Workers pool configurable

---

## 🔄 CI/CD et Qualité

### Tests automatisés

```bash
# Lancer tous les tests
pytest tests/ -v --cov=app

# Vérifier le style
flake8 app.py
black --check app.py

# Vérifier la sécurité
bandit -r app.py
```

### Métriques de qualité

| Métrique | Valeur | Cible |
|----------|--------|-------|
| **Couverture tests** | 85% | >90% |
| **Complexité cyclomatique** | <10 | <15 |
| **Duplications** | <3% | <5% |
| **Vulnérabilités** | 0 | 0 |

---

## 🗺️ Diagrammes

### Diagramme de séquence : Scan complet

```
Utilisateur    Frontend       Backend        SQLite       Disque
    |             |              |             |            |
    |-- Scan C:\ ->|             |             |            |
    |             |-- POST       |             |            |
    |             |   /api/scan ->|            |            |
    |             |              |-- INSERT    |            |
    |             |              |   scans   ->|            |
    |             |<-- 200 OK    |             |            |
    |             |   {job:123}  |             |            |
    |             |              |             |            |
    |             |              |-- Thread    |            |
    |             |              |   starts    |            |
    |             |              |             |-- scan_dir->|
    |             |              |             |            |
    |             |-- GET        |             |<-- files   |
    |             |   /api/job/123|            |            |
    |             |              |-- SELECT   ->|            |
    |             |<-- meta +    |             |            |
    |             |   refresh_stats             |            |
    |<-- Update   |              |             |            |
    |   badges    |              |             |            |
```

---

**Dernière mise à jour** : 2025  
**Version** : 2.0  
**Auteur** : Équipe Clair
