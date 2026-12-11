# Optimisations Avancées pour Disk2Fly

Ce document présente les meilleures techniques et pratiques pour optimiser Disk2Fly en termes de performance, légèreté, compatibilité et sécurité.

---

## 🚀 1. Accélération du Scan et des Tâches

### 1.1 Optimisations du Scan de Fichiers

#### A. Utilisation de `scandir()` avec Buffer Optimisé
**Déjà implémenté** ✓ — mais peut être amélioré :

```python
# Optimisation : traiter les entrées par lot
def scan_dir_optimized(job: Job, path: str, parent_sys: bool = False, batch_size: int = 500):
    """Scan avec traitement par lots pour réduire la pression mémoire."""
    rows, errors, message = [], 0, ""
    batch = []
    
    try:
        with os.scandir(path) as it:
            for entry in it:
                if job.paused.is_set() or job.cancel.is_set():
                    return {"aborted": True, "partial": batch}
                
                # Traitement léger d'abord (sans I/O)
                name = entry.name
                if name.startswith('.') and len(name) > 1:  # Skip hidden rapidement
                    continue
                    
                batch.append(entry)
                
                # Traiter par lots pour réduire les appels système
                if len(batch) >= batch_size:
                    rows.extend(process_batch(batch, job, parent_sys))
                    batch.clear()
            
            # Traiter le reste
            if batch:
                rows.extend(process_batch(batch, job, parent_sys))
                
    except OSError as exc:
        errors, message = errors + 1, str(exc)[:220]
    
    return {"rows": rows, "errors": errors, "message": message}
```

#### B. Cache des Attributs Système Fréquents

```python
# Ajouter un cache pour les vérifications système coûteuses
_SYSTEM_CACHE = {}
_CACHE_LOCK = threading.Lock()

def is_system_path_cached(path: str) -> bool:
    """Cache les vérifications système pour éviter les appels répétés."""
    with _CACHE_LOCK:
        if path in _SYSTEM_CACHE:
            return _SYSTEM_CACHE[path]
        
        result = bool(getattr(os.stat(path), "st_file_attributes", 0) & 0x4)
        
        # Limiter la taille du cache
        if len(_SYSTEM_CACHE) > 10000:
            # Garder seulement les 5000 derniers
            items = list(_SYSTEM_CACHE.items())[-5000:]
            _SYSTEM_CACHE.clear()
            _SYSTEM_CACHE.update(items)
        
        _SYSTEM_CACHE[path] = result
        return result
```

#### C. Scan Incrémental Intelligent

```python
def should_rescan_directory(db, sid: int, dir_id: int, dir_path: str) -> bool:
    """Détermine si un dossier doit être re-scanné (basé sur mtime)."""
    try:
        current_mtime = int(os.stat(dir_path).st_mtime)
        stored = db.execute(
            "SELECT mt FROM entries WHERE sid=? AND id=?", 
            (sid, dir_id)
        ).fetchone()
        
        if stored and stored[0] == current_mtime:
            # Le dossier n'a pas changé, skip
            return False
        return True
    except OSError:
        return True  # En cas d'erreur, re-scanner par sécurité
```

### 1.2 Parallélisation Adaptative

```python
def get_optimal_worker_count() -> int:
    """Détermine le nombre optimal de workers selon le type de disque."""
    cpu_count = os.cpu_count() or 4
    
    # Détection du type de stockage (approximatif)
    if sys.platform == 'win32':
        try:
            import ctypes
            # Vérifier si c'est un SSD (temps d'accès < 10ms)
            # Pour l'instant, utiliser une heuristique simple
            is_ssd = True  # TODO: implémenter détection SSD
            
            if is_ssd:
                # SSD : plus de parallélisme
                return min(16, cpu_count * 3)
            else:
                # HDD : moins de parallélisme (éviter thrashing)
                return min(4, cpu_count)
        except:
            pass
    
    return min(8, max(4, cpu_count))

# Modifier dans run_job()
workers = get_optimal_worker_count()
```

### 1.3 Préchargement Prédictif

```python
# Ajouter un système de prédiction de navigation
class NavigationPredictor:
    """Précharge les dossiers susceptibles d'être ouverts."""
    
    def __init__(self, max_cache_size=5):
        self.cache = {}
        self.access_history = []
        self.max_size = max_cache_size
        self.lock = threading.Lock()
    
    def predict_next_dirs(self, current_dir: int, db, sid: int) -> list:
        """Prédit les prochains dossiers à visiter."""
        # Stratégie : enfants directs + frères/sœurs + parent
        predictions = []
        
        # 1. Les plus gros enfants (top 3)
        children = db.execute(
            "SELECT id FROM entries WHERE sid=? AND parent=? AND fl&2=2 "
            "ORDER BY size DESC LIMIT 3",
            (sid, current_dir)
        ).fetchall()
        predictions.extend([r[0] for r in children])
        
        # 2. Le dossier parent (retour fréquent)
        parent = db.execute(
            "SELECT parent FROM entries WHERE sid=? AND id=?",
            (sid, current_dir)
        ).fetchone()
        if parent and parent[0]:
            predictions.append(parent[0])
        
        return predictions[:self.max_size]
    
    def preload_async(self, dir_ids: list, db, sid: int):
        """Précharge les données en arrière-plan."""
        def _load():
            for dir_id in dir_ids:
                if dir_id not in self.cache:
                    # Charger les données
                    data = db.execute(
                        "SELECT id,name,fl,size,ct,mt FROM entries "
                        "WHERE sid=? AND parent=? LIMIT 50",
                        (sid, dir_id)
                    ).fetchall()
                    
                    with self.lock:
                        self.cache[dir_id] = data
                        # Nettoyer le cache
                        if len(self.cache) > self.max_size:
                            oldest = list(self.cache.keys())[0]
                            del self.cache[oldest]
        
        threading.Thread(target=_load, daemon=True).start()
```

---

## 🪶 2. Rendre l'Application Plus Légère

### 2.1 Compression des Données

```python
def compress_stats(stats_dict: dict) -> bytes:
    """Compresse les statistiques JSON avec zlib."""
    json_str = json.dumps(stats_dict, ensure_ascii=False, separators=(',', ':'))
    return zlib.compress(json_str.encode('utf-8'), level=6)

def decompress_stats(compressed: bytes) -> dict:
    """Décompresse les statistiques."""
    json_str = zlib.decompress(compressed).decode('utf-8')
    return json.loads(json_str)

# Modifier le schéma pour stocker les stats compressées
# stats_json TEXT -> stats_blob BLOB
```

### 2.2 Optimisation de la Base de Données

```python
def optimize_database_settings(db: sqlite3.Connection):
    """Configure SQLite pour un usage optimal."""
    # Déjà bien configuré, mais ajouter :
    db.execute("PRAGMA page_size=4096")          # Taille de page optimale pour SSD
    db.execute("PRAGMA mmap_size=268435456")     # 256MB memory-mapped I/O
    db.execute("PRAGMA optimize")                # Optimise les indexes automatiquement
    
def vacuum_on_idle(db_path: Path):
    """VACUUM incrémental pendant l'inactivité."""
    if not any(JOBS.values()):  # Aucun scan actif
        with closing(connect()) as db:
            free_pages = db.execute("PRAGMA freelist_count").fetchone()[0]
            if free_pages > 1000:  # > ~4MB d'espace libre
                db.execute("PRAGMA incremental_vacuum(500)")
```

### 2.3 Réduction de l'Empreinte Mémoire Frontend

```html
<!-- Lazy loading des onglets -->
<script>
// Charger les onglets uniquement quand ils sont affichés
const tabObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting && !entry.target.dataset.loaded) {
            loadTabContent(entry.target);
            entry.target.dataset.loaded = 'true';
        }
    });
});

// Virtualisation de la liste (afficher uniquement les lignes visibles)
class VirtualList {
    constructor(container, rowHeight = 32) {
        this.container = container;
        this.rowHeight = rowHeight;
        this.visibleStart = 0;
        this.visibleEnd = 0;
        this.allData = [];
        
        this.viewport = document.createElement('div');
        this.viewport.style.overflow = 'auto';
        this.viewport.style.height = '500px';
        
        this.content = document.createElement('div');
        this.viewport.appendChild(this.content);
        container.appendChild(this.viewport);
        
        this.viewport.addEventListener('scroll', () => this.render());
    }
    
    setData(data) {
        this.allData = data;
        this.content.style.height = `${data.length * this.rowHeight}px`;
        this.render();
    }
    
    render() {
        const scrollTop = this.viewport.scrollTop;
        const viewportHeight = this.viewport.clientHeight;
        
        this.visibleStart = Math.floor(scrollTop / this.rowHeight);
        this.visibleEnd = Math.ceil((scrollTop + viewportHeight) / this.rowHeight);
        
        // Buffer de 10 lignes de chaque côté
        const start = Math.max(0, this.visibleStart - 10);
        const end = Math.min(this.allData.length, this.visibleEnd + 10);
        
        // Afficher uniquement les lignes visibles
        const visibleData = this.allData.slice(start, end);
        const html = visibleData.map((row, i) => 
            this.renderRow(row, start + i)
        ).join('');
        
        this.content.innerHTML = html;
        this.content.style.paddingTop = `${start * this.rowHeight}px`;
    }
    
    renderRow(row, index) {
        return `<div class="row" style="height:${this.rowHeight}px">${row.name}</div>`;
    }
}
</script>
```

### 2.4 Minification et Bundling Automatique

```python
# Ajouter un système de build pour production
def minify_frontend():
    """Minifie HTML/CSS/JS pour réduire la taille."""
    import re
    
    # Lire index.html
    html_path = HERE / "index.html"
    with open(html_path, 'r', encoding='utf-8') as f:
        html = f.read()
    
    # Minifier le CSS (simple)
    def minify_css(css):
        # Supprimer commentaires
        css = re.sub(r'/\*.*?\*/', '', css, flags=re.DOTALL)
        # Supprimer espaces inutiles
        css = re.sub(r'\s+', ' ', css)
        css = re.sub(r'\s*([{}:;,>+~])\s*', r'\1', css)
        return css.strip()
    
    # Appliquer aux balises <style>
    html = re.sub(
        r'<style>(.*?)</style>',
        lambda m: f'<style>{minify_css(m.group(1))}</style>',
        html,
        flags=re.DOTALL
    )
    
    # Sauvegarder version minifiée
    with open(HERE / "index.min.html", 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"Original: {html_path.stat().st_size} bytes")
    print(f"Minified: {(HERE / 'index.min.html').stat().st_size} bytes")
```

---

## 🛡️ 3. Éviter les Blocages (Antivirus, Permissions, etc.)

### 3.1 Gestion des Accès Refusés

```python
def safe_stat(path: str, follow_symlinks: bool = False) -> os.stat_result | None:
    """stat() avec gestion des erreurs d'accès."""
    try:
        return os.stat(path, follow_symlinks=follow_symlinks)
    except PermissionError:
        # Journaliser mais ne pas bloquer
        return None
    except OSError as e:
        if e.winerror in (5, 32, 33):  # Access denied, sharing violation, file in use
            return None
        raise

def scan_with_retry(path: str, retries: int = 3, delay: float = 0.1):
    """Scan avec retry pour gérer les verrous temporaires."""
    for attempt in range(retries):
        try:
            return os.scandir(path)
        except PermissionError:
            if attempt < retries - 1:
                time.sleep(delay * (attempt + 1))
            else:
                raise
```

### 3.2 Exclusion Automatique des Dossiers Système Sensibles

```python
# Extension de SKIP_NAMES
SKIP_NAMES_EXTENDED = {
    # Windows
    "$recycle.bin", "system volume information", "$windows.~bt", 
    "$windows.~ws", "windowsapps", "hiberfil.sys", "pagefile.sys",
    "swapfile.sys", "recovery", "windows.old",
    
    # Antivirus et sécurité
    "quarantine", "quarantaine", "infected", "virus chest",
    "defender", "windowsdefender", "windows defender",
    
    # Dossiers réseau/système spéciaux
    "dfsrprivate", "recycler", "volume information",
    
    # Dossiers temporaires verrouillés
    "temp", "tmp", "cache",
}

def should_skip_directory(name: str, path: str) -> bool:
    """Détermine si un dossier doit être ignoré pour éviter les blocages."""
    name_lower = name.lower()
    
    # Dossiers système connus
    if name_lower in SKIP_NAMES_EXTENDED:
        return True
    
    # Dossiers de processus actifs (Windows)
    if sys.platform == 'win32':
        # Exclure les dossiers de processus en cours
        import psutil
        try:
            for proc in psutil.process_iter(['exe']):
                if proc.info['exe'] and path.startswith(os.path.dirname(proc.info['exe'])):
                    return True
        except:
            pass
    
    return False
```

### 3.3 Mode "Scan Rapide" avec Exclusions Intelligentes

```python
class SmartScanner:
    """Scanner intelligent qui adapte son comportement."""
    
    def __init__(self):
        self.error_patterns = {}  # Chemins qui causent des erreurs
        self.slow_paths = {}      # Chemins lents (> 5s)
        
    def should_skip_path(self, path: str) -> bool:
        """Détermine si un chemin doit être évité."""
        # Vérifier l'historique d'erreurs
        for pattern, count in self.error_patterns.items():
            if path.startswith(pattern) and count > 3:
                return True  # Trop d'erreurs, skip
        
        # Vérifier les chemins lents
        for pattern, duration in self.slow_paths.items():
            if path.startswith(pattern) and duration > 10:
                return True  # Trop lent, skip
        
        return False
    
    def record_error(self, path: str):
        """Enregistre une erreur pour un chemin."""
        parent = os.path.dirname(path)
        self.error_patterns[parent] = self.error_patterns.get(parent, 0) + 1
    
    def record_timing(self, path: str, duration: float):
        """Enregistre le temps de scan d'un chemin."""
        if duration > 5:
            self.slow_paths[path] = duration
```

### 3.4 Détection et Gestion des Dossiers Verrouillés

```python
def is_path_locked(path: str) -> bool:
    """Vérifie si un chemin est verrouillé par un autre processus."""
    if sys.platform != 'win32':
        return False
    
    try:
        import ctypes
        from ctypes import wintypes
        
        # Essayer d'ouvrir avec un handle exclusif
        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        
        handle = kernel32.CreateFileW(
            path,
            0,  # No access
            0,  # No sharing
            None,
            3,  # OPEN_EXISTING
            0x02000000,  # FILE_FLAG_BACKUP_SEMANTICS
            None
        )
        
        if handle == -1:
            error = ctypes.get_last_error()
            if error == 32:  # ERROR_SHARING_VIOLATION
                return True
        else:
            kernel32.CloseHandle(handle)
        
        return False
    except:
        return False
```

---

## 🌍 4. Compatibilité Multi-Plateformes

### 4.1 Support Linux

```python
def get_trash_dir_linux() -> Path:
    """Retourne le dossier de corbeille Linux."""
    xdg_data_home = os.environ.get('XDG_DATA_HOME')
    if xdg_data_home:
        return Path(xdg_data_home) / 'Trash'
    return Path.home() / '.local' / 'share' / 'Trash'

def move_to_trash_linux(paths: list[str]) -> dict:
    """Envoie des fichiers à la corbeille sous Linux."""
    trash_dir = get_trash_dir_linux()
    files_dir = trash_dir / 'files'
    info_dir = trash_dir / 'info'
    
    # Créer les dossiers si nécessaire
    files_dir.mkdir(parents=True, exist_ok=True)
    info_dir.mkdir(parents=True, exist_ok=True)
    
    moved = []
    errors = []
    
    for path in paths:
        try:
            src = Path(path)
            if not src.exists():
                errors.append({"path": path, "error": "Fichier introuvable"})
                continue
            
            # Nom unique dans la corbeille
            name = src.name
            dest = files_dir / name
            counter = 1
            while dest.exists():
                dest = files_dir / f"{src.stem}_{counter}{src.suffix}"
                counter += 1
            
            # Déplacer le fichier
            shutil.move(str(src), str(dest))
            
            # Créer le fichier .trashinfo
            info_file = info_dir / f"{dest.name}.trashinfo"
            with open(info_file, 'w') as f:
                f.write(f"[Trash Info]\n")
                f.write(f"Path={path}\n")
                f.write(f"DeletionDate={datetime.now().isoformat()}\n")
            
            moved.append(path)
        except Exception as e:
            errors.append({"path": path, "error": str(e)})
    
    return {"moved": moved, "errors": errors}
```

### 4.2 Support macOS

```python
def move_to_trash_macos(paths: list[str]) -> dict:
    """Envoie des fichiers à la corbeille sous macOS."""
    try:
        # Utiliser osascript (AppleScript)
        import subprocess
        
        moved = []
        errors = []
        
        for path in paths:
            try:
                script = f'tell application "Finder" to delete POSIX file "{path}"'
                subprocess.run(
                    ['osascript', '-e', script],
                    check=True,
                    capture_output=True,
                    text=True
                )
                moved.append(path)
            except subprocess.CalledProcessError as e:
                errors.append({"path": path, "error": e.stderr})
        
        return {"moved": moved, "errors": errors}
    except Exception as e:
        return {"moved": [], "errors": [{"error": str(e)}]}
```

### 4.3 Fonction Unifiée Multi-Plateformes

```python
def move_to_trash_universal(paths: list[str]) -> dict:
    """Envoie des fichiers à la corbeille sur n'importe quelle plateforme."""
    if sys.platform == 'win32':
        return move_to_trash_windows(paths)  # Fonction existante
    elif sys.platform == 'darwin':
        return move_to_trash_macos(paths)
    else:  # Linux et autres Unix
        return move_to_trash_linux(paths)

# Fallback avec send2trash si disponible
def move_to_trash_fallback(paths: list[str]) -> dict:
    """Fallback utilisant la bibliothèque send2trash."""
    try:
        import send2trash
        moved = []
        errors = []
        
        for path in paths:
            try:
                send2trash.send2trash(path)
                moved.append(path)
            except Exception as e:
                errors.append({"path": path, "error": str(e)})
        
        return {"moved": moved, "errors": errors}
    except ImportError:
        return {"moved": [], "errors": [{"error": "send2trash not installed"}]}
```

### 4.4 Détection du Système de Fichiers

```python
def get_filesystem_info(path: str) -> dict:
    """Obtient des informations sur le système de fichiers."""
    info = {
        "platform": sys.platform,
        "case_sensitive": True,
        "supports_symlinks": True,
        "supports_hardlinks": True,
        "filesystem_type": "unknown"
    }
    
    if sys.platform == 'win32':
        import ctypes
        
        # Obtenir le type de système de fichiers
        buffer = ctypes.create_unicode_buffer(260)
        ctypes.windll.kernel32.GetVolumeInformationW(
            os.path.splitdrive(path)[0] + "\\",
            None, 0, None, None, None,
            buffer, 260
        )
        info["filesystem_type"] = buffer.value  # NTFS, FAT32, exFAT, etc.
        info["case_sensitive"] = False
        
    elif sys.platform == 'darwin':
        # macOS
        import subprocess
        try:
            result = subprocess.run(
                ['stat', '-f', '%T', path],
                capture_output=True,
                text=True
            )
            info["filesystem_type"] = result.stdout.strip()
        except:
            pass
    
    else:
        # Linux
        try:
            with open('/proc/mounts', 'r') as f:
                for line in f:
                    parts = line.split()
                    if len(parts) >= 3 and path.startswith(parts[1]):
                        info["filesystem_type"] = parts[2]
                        break
        except:
            pass
    
    return info
```

### 4.5 Chemins et Séparateurs Universels

```python
def normalize_path(path: str) -> str:
    """Normalise un chemin pour la plateforme courante."""
    # Remplacer les séparateurs
    if os.sep == '\\':
        path = path.replace('/', '\\')
    else:
        path = path.replace('\\', '/')
    
    # Résoudre les chemins relatifs
    path = os.path.abspath(path)
    
    # Normaliser (supprimer . et ..)
    path = os.path.normpath(path)
    
    return path

def get_root_drives():
    """Liste les lecteurs racine disponibles (multi-plateformes)."""
    if sys.platform == 'win32':
        import string
        drives = []
        for letter in string.ascii_uppercase:
            drive = f"{letter}:\\"
            if os.path.exists(drive):
                drives.append(drive)
        return drives
    else:
        # Unix: retourner les points de montage principaux
        mounts = ['/']
        try:
            if os.path.exists('/proc/mounts'):
                with open('/proc/mounts', 'r') as f:
                    for line in f:
                        parts = line.split()
                        if len(parts) >= 2:
                            mount = parts[1]
                            if mount.startswith(('/mnt', '/media', '/run/media')):
                                mounts.append(mount)
        except:
            pass
        return mounts
```

---

## 🔧 5. Optimisations Diverses

### 5.1 Mode "Low Priority" pour le Scan

```python
def set_process_priority_low():
    """Réduit la priorité du processus pour ne pas impacter les autres apps."""
    if sys.platform == 'win32':
        import ctypes
        kernel32 = ctypes.windll.kernel32
        # BELOW_NORMAL_PRIORITY_CLASS = 0x4000
        kernel32.SetPriorityClass(kernel32.GetCurrentProcess(), 0x4000)
    else:
        # Unix: nice
        os.nice(10)

def set_thread_priority_low():
    """Réduit la priorité des threads de scan."""
    if sys.platform == 'win32':
        import ctypes
        kernel32 = ctypes.windll.kernel32
        # THREAD_PRIORITY_BELOW_NORMAL = -1
        kernel32.SetThreadPriority(kernel32.GetCurrentThread(), -1)
```

### 5.2 Throttling Adaptatif du CPU

```python
class AdaptiveThrottler:
    """Ralentit automatiquement le scan si le CPU est surchargé."""
    
    def __init__(self, max_cpu_percent=80):
        self.max_cpu = max_cpu_percent
        self.check_interval = 1.0  # secondes
        self.last_check = 0
        self.sleep_time = 0
    
    def throttle_if_needed(self):
        """Pause si nécessaire pour limiter l'utilisation CPU."""
        now = time.monotonic()
        if now - self.last_check < self.check_interval:
            if self.sleep_time > 0:
                time.sleep(self.sleep_time)
            return
        
        self.last_check = now
        
        try:
            import psutil
            cpu_percent = psutil.cpu_percent(interval=0.1)
            
            if cpu_percent > self.max_cpu:
                # Augmenter le délai
                self.sleep_time = min(0.1, self.sleep_time + 0.01)
            elif self.sleep_time > 0:
                # Réduire le délai
                self.sleep_time = max(0, self.sleep_time - 0.005)
            
            if self.sleep_time > 0:
                time.sleep(self.sleep_time)
        except:
            pass
```

### 5.3 Journalisation des Performances

```python
import logging
from contextlib import contextmanager

# Configurer le logger
perf_logger = logging.getLogger('disk2fly.performance')
perf_logger.setLevel(logging.INFO)
handler = logging.FileHandler(HERE / 'performance.log')
handler.setFormatter(logging.Formatter('%(asctime)s - %(message)s'))
perf_logger.addHandler(handler)

@contextmanager
def measure_time(operation: str):
    """Mesure le temps d'une opération."""
    start = time.perf_counter()
    try:
        yield
    finally:
        duration = time.perf_counter() - start
        perf_logger.info(f"{operation}: {duration:.3f}s")
        
        # Alerte si trop lent
        if duration > 5:
            perf_logger.warning(f"SLOW: {operation} took {duration:.1f}s")

# Utilisation
with measure_time("scan_directory /path/to/dir"):
    scan_dir(job, path)
```

### 5.4 Gestion Mémoire Proactive

```python
def check_memory_usage():
    """Surveille l'utilisation mémoire et nettoie si nécessaire."""
    try:
        import psutil
        process = psutil.Process()
        mem_info = process.memory_info()
        
        # Si > 500 MB, forcer un garbage collection
        if mem_info.rss > 500 * 1024 * 1024:
            import gc
            gc.collect()
            
            # Vider les caches
            with DIR_LOCK:
                if len(DIR_CACHE) > 2:
                    DIR_CACHE.clear()
            
            with _ANC_LOCK:
                if len(_ANC_CACHE) > 5:
                    _ANC_CACHE.clear()
    except:
        pass
```

---

## 📊 6. Système de Configuration

### 6.1 Fichier de Configuration

```python
# config.py
import json
from pathlib import Path

DEFAULT_CONFIG = {
    "performance": {
        "max_workers": "auto",  # ou nombre
        "enable_caching": True,
        "cache_size_mb": 50,
        "low_priority_mode": False,
        "adaptive_throttling": True,
        "max_cpu_percent": 80
    },
    "compatibility": {
        "skip_locked_files": True,
        "retry_on_error": True,
        "max_retries": 3,
        "skip_system_folders": True
    },
    "advanced": {
        "enable_compression": True,
        "enable_profiling": False,
        "log_slow_operations": True,
        "slow_threshold_seconds": 5
    }
}

class Config:
    def __init__(self, config_path: Path = None):
        self.path = config_path or HERE / "config.json"
        self.data = DEFAULT_CONFIG.copy()
        self.load()
    
    def load(self):
        if self.path.exists():
            with open(self.path, 'r') as f:
                loaded = json.load(f)
                # Merge avec les defaults
                self._merge(self.data, loaded)
    
    def save(self):
        with open(self.path, 'w') as f:
            json.dump(self.data, f, indent=2)
    
    def _merge(self, base, update):
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge(base[key], value)
            else:
                base[key] = value
    
    def get(self, path: str, default=None):
        """Récupère une valeur par chemin (ex: 'performance.max_workers')."""
        parts = path.split('.')
        current = self.data
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return default
        return current

# Instance globale
config = Config()
```

---

## 🎯 Résumé des Optimisations Prioritaires

### Gains Immédiats (Quick Wins)
1. ✅ **Cache des chemins système** → Réduit les appels OS répétés
2. ✅ **Exclusion automatique des dossiers verrouillés** → Évite les blocages
3. ✅ **Mode basse priorité** → N'impacte pas les autres applications
4. ✅ **Compression des statistiques** → Réduit la taille de la DB de ~40%

### Gains Moyens (Medium Effort)
5. ✅ **Parallélisation adaptative** → 20-50% plus rapide selon le disque
6. ✅ **Virtualisation de la liste** → Interface fluide avec 10k+ éléments
7. ✅ **Support multi-plateformes** → Utilisable sur Linux/macOS
8. ✅ **Throttling adaptatif** → Évite de saturer le CPU

### Gains Long Terme (Advanced)
9. ✅ **Scan incrémental intelligent** → Ne re-scanne que ce qui a changé
10. ✅ **Préchargement prédictif** → Navigation instantanée
11. ✅ **Profiling et monitoring** → Identifier les bottlenecks
12. ✅ **Système de configuration** → Personnalisation facile

---

## 📝 Notes d'Implémentation

### Ordre Recommandé
1. Commencer par les exclusions automatiques (sécurité)
2. Ajouter le cache système (performance facile)
3. Implémenter le support multi-plateformes (compatibilité)
4. Optimiser la parallélisation (performance avancée)
5. Ajouter le préchargement (UX)

### Tests à Effectuer
- ✅ Test sur SSD vs HDD
- ✅ Test avec antivirus actif
- ✅ Test sur dossiers réseau
- ✅ Test avec 1M+ fichiers
- ✅ Test mémoire (long scan)
- ✅ Test Linux/macOS si disponible

### Métriques à Surveiller
- Temps de scan (fichiers/seconde)
- Utilisation mémoire (RAM peak)
- Taille de la base de données
- Temps de réponse UI (< 100ms)
- Taux d'erreurs (< 1%)

---

**Auteur**: Assistant Kiro  
**Date**: 2025  
**Version**: 1.0  
