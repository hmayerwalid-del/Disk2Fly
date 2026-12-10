#!/usr/bin/env python3
"""Module d'optimisations avancées pour Disk2Fly.

Contient :
1. Cache système pour accélérer les scans
2. Gestion multi-plateformes (Linux, macOS, Windows)
3. Mode basse priorité et throttling
4. Exclusions intelligentes
"""
from __future__ import annotations

import os
import sys
import time
import threading
import shutil
from pathlib import Path
from typing import Optional

# ═══════════════════════════════════════════════════════════════════
# 1. CACHE SYSTÈME (Optimisation #1)
# ═══════════════════════════════════════════════════════════════════

class SystemCache:
    """Cache pour les vérifications système coûteuses."""
    
    def __init__(self, max_size: int = 10000):
        self.cache = {}
        self.lock = threading.Lock()
        self.max_size = max_size
        self.hits = 0
        self.misses = 0
    
    def get_or_compute(self, key: str, compute_fn):
        """Récupère une valeur du cache ou la calcule."""
        with self.lock:
            if key in self.cache:
                self.hits += 1
                return self.cache[key]
            
            self.misses += 1
            value = compute_fn()
            
            # Limiter la taille du cache
            if len(self.cache) >= self.max_size:
                # Garder seulement les 50% plus récents (approximation FIFO)
                items = list(self.cache.items())[self.max_size // 2:]
                self.cache.clear()
                self.cache.update(items)
            
            self.cache[key] = value
            return value
    
    def clear(self):
        """Vide le cache."""
        with self.lock:
            self.cache.clear()
            self.hits = 0
            self.misses = 0
    
    def stats(self) -> dict:
        """Statistiques du cache."""
        with self.lock:
            total = self.hits + self.misses
            hit_rate = (self.hits / total * 100) if total > 0 else 0
            return {
                "size": len(self.cache),
                "hits": self.hits,
                "misses": self.misses,
                "hit_rate": f"{hit_rate:.1f}%"
            }


# Instance globale du cache
_system_cache = SystemCache()


def is_system_path_cached(path: str) -> bool:
    """Vérifie si un chemin est système (avec cache)."""
    def compute():
        try:
            if sys.platform == 'win32':
                st = os.stat(path)
                return bool(getattr(st, "st_file_attributes", 0) & 0x4)
            else:
                # Sous Unix, vérifier si appartient à root ou système
                st = os.stat(path)
                return st.st_uid == 0  # root
        except (OSError, AttributeError):
            return False
    
    return _system_cache.get_or_compute(f"sys:{path}", compute)


def get_cache_stats() -> dict:
    """Retourne les statistiques du cache."""
    return _system_cache.stats()


def clear_cache():
    """Vide le cache système."""
    _system_cache.clear()


# ═══════════════════════════════════════════════════════════════════
# 2. SUPPORT MULTI-PLATEFORMES (Optimisation #3)
# ═══════════════════════════════════════════════════════════════════

def get_platform_info() -> dict:
    """Retourne des informations sur la plateforme."""
    return {
        "system": sys.platform,
        "is_windows": sys.platform == 'win32',
        "is_macos": sys.platform == 'darwin',
        "is_linux": sys.platform.startswith('linux'),
        "path_sep": os.sep,
        "case_sensitive": os.name != 'nt'
    }


def normalize_path(path: str) -> str:
    """Normalise un chemin pour la plateforme courante."""
    # Remplacer les séparateurs
    if os.sep == '\\':
        path = path.replace('/', '\\')
    else:
        path = path.replace('\\', '/')
    
    # Résoudre et normaliser
    path = os.path.abspath(path)
    path = os.path.normpath(path)
    
    return path


def get_root_drives() -> list[str]:
    """Liste les lecteurs/points de montage racine."""
    if sys.platform == 'win32':
        # Windows: lister les lecteurs A: à Z:
        import string
        drives = []
        for letter in string.ascii_uppercase:
            drive = f"{letter}:\\"
            if os.path.exists(drive):
                try:
                    # Vérifier que c'est accessible
                    os.listdir(drive)
                    drives.append(drive)
                except (PermissionError, OSError):
                    # Lecteur présent mais inaccessible
                    drives.append(drive)
        return drives
    else:
        # Linux/macOS: points de montage
        mounts = ['/']
        try:
            if os.path.exists('/proc/mounts'):
                with open('/proc/mounts', 'r') as f:
                    for line in f:
                        parts = line.split()
                        if len(parts) >= 2:
                            mount = parts[1]
                            # Inclure les montages utilisateur typiques
                            if mount.startswith(('/mnt', '/media', '/run/media', '/Volumes')):
                                if os.path.isdir(mount):
                                    mounts.append(mount)
        except (IOError, PermissionError):
            pass
        
        # macOS: vérifier /Volumes
        if sys.platform == 'darwin' and os.path.isdir('/Volumes'):
            try:
                for vol in os.listdir('/Volumes'):
                    vol_path = os.path.join('/Volumes', vol)
                    if os.path.ismount(vol_path):
                        mounts.append(vol_path)
            except (PermissionError, OSError):
                pass
        
        return sorted(set(mounts))


# ─────────────────────── Corbeille Multi-Plateformes ───────────────────────

def get_trash_dir_linux() -> Path:
    """Retourne le dossier de corbeille Linux (freedesktop.org spec)."""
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
            with open(info_file, 'w', encoding='utf-8') as f:
                from urllib.parse import quote
                f.write(f"[Trash Info]\n")
                f.write(f"Path={quote(str(src.absolute()), safe='/')}\n")
                f.write(f"DeletionDate={time.strftime('%Y-%m-%dT%H:%M:%S')}\n")
            
            moved.append(path)
        except Exception as e:
            errors.append({"path": path, "error": str(e)})
    
    return {"moved": moved, "errors": errors}


def move_to_trash_macos(paths: list[str]) -> dict:
    """Envoie des fichiers à la corbeille sous macOS."""
    import subprocess
    
    moved = []
    errors = []
    
    for path in paths:
        try:
            # Utiliser osascript (AppleScript)
            abs_path = os.path.abspath(path)
            script = f'''
tell application "Finder"
    delete POSIX file "{abs_path}"
end tell
'''
            result = subprocess.run(
                ['osascript', '-e', script],
                check=True,
                capture_output=True,
                text=True,
                timeout=10
            )
            moved.append(path)
        except subprocess.CalledProcessError as e:
            errors.append({"path": path, "error": e.stderr or "Échec AppleScript"})
        except subprocess.TimeoutExpired:
            errors.append({"path": path, "error": "Timeout"})
        except Exception as e:
            errors.append({"path": path, "error": str(e)})
    
    return {"moved": moved, "errors": errors}


def move_to_trash_universal(paths: list[str]) -> dict:
    """Envoie des fichiers à la corbeille (multi-plateformes)."""
    if sys.platform == 'win32':
        # Utiliser la fonction Windows existante (sera définie dans app.py)
        # Import dynamique pour éviter les dépendances circulaires
        try:
            from app import move_to_trash_windows
            return move_to_trash_windows(paths)
        except ImportError:
            return {"moved": [], "errors": [{"error": "Fonction Windows non disponible"}]}
    elif sys.platform == 'darwin':
        return move_to_trash_macos(paths)
    else:  # Linux et autres Unix
        return move_to_trash_linux(paths)


# ═══════════════════════════════════════════════════════════════════
# 3. MODE BASSE PRIORITÉ ET THROTTLING (Optimisation #1)
# ═══════════════════════════════════════════════════════════════════

def set_process_priority_low():
    """Réduit la priorité du processus pour ne pas impacter les autres apps."""
    try:
        if sys.platform == 'win32':
            import ctypes
            # BELOW_NORMAL_PRIORITY_CLASS = 0x4000
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetCurrentProcess()
            kernel32.SetPriorityClass(handle, 0x4000)
        else:
            # Unix: nice (10 = basse priorité)
            os.nice(10)
    except Exception:
        pass  # Silencieux si échec


def set_thread_priority_low():
    """Réduit la priorité du thread courant."""
    try:
        if sys.platform == 'win32':
            import ctypes
            # THREAD_PRIORITY_BELOW_NORMAL = -1
            kernel32 = ctypes.windll.kernel32
            kernel32.SetThreadPriority(kernel32.GetCurrentThread(), -1)
    except Exception:
        pass


class AdaptiveThrottler:
    """Throttling adaptatif pour limiter l'utilisation CPU."""
    
    def __init__(self, max_cpu_percent: int = 80, enable: bool = True):
        self.max_cpu = max_cpu_percent
        self.enabled = enable
        self.check_interval = 1.0  # secondes
        self.last_check = 0.0
        self.sleep_time = 0.0
        self.has_psutil = False
        
        # Essayer d'importer psutil
        try:
            import psutil
            self.psutil = psutil
            self.has_psutil = True
        except ImportError:
            pass
    
    def throttle_if_needed(self):
        """Pause si nécessaire pour limiter l'utilisation CPU."""
        if not self.enabled or not self.has_psutil:
            return
        
        now = time.monotonic()
        if now - self.last_check < self.check_interval:
            if self.sleep_time > 0:
                time.sleep(self.sleep_time)
            return
        
        self.last_check = now
        
        try:
            cpu_percent = self.psutil.cpu_percent(interval=0.1)
            
            if cpu_percent > self.max_cpu:
                # Augmenter le délai progressivement
                self.sleep_time = min(0.1, self.sleep_time + 0.01)
            elif self.sleep_time > 0:
                # Réduire le délai progressivement
                self.sleep_time = max(0, self.sleep_time - 0.005)
            
            if self.sleep_time > 0:
                time.sleep(self.sleep_time)
        except Exception:
            pass


# Instance globale
_throttler = AdaptiveThrottler()


def throttle():
    """Point d'appel global pour le throttling."""
    _throttler.throttle_if_needed()


def configure_throttling(enabled: bool = True, max_cpu: int = 80):
    """Configure le throttling."""
    global _throttler
    _throttler = AdaptiveThrottler(max_cpu, enabled)


# ═══════════════════════════════════════════════════════════════════
# 4. EXCLUSIONS INTELLIGENTES (Optimisation #1)
# ═══════════════════════════════════════════════════════════════════

# Dossiers à éviter (étendu)
SKIP_NAMES_EXTENDED = {
    # Windows système
    "$recycle.bin", "system volume information", "$windows.~bt", 
    "$windows.~ws", "windowsapps", "hiberfil.sys", "pagefile.sys",
    "swapfile.sys", "recovery", "windows.old", "recycler",
    "dfsrprivate", "volume information",
    
    # Antivirus et sécurité
    "quarantine", "quarantaine", "infected", "virus chest",
    "defender", "windowsdefender", "windows defender",
    
    # Dossiers verrouillés / temporaires fréquents
    "node_modules/.cache", ".git/objects", "__pycache__",
    
    # Linux/macOS
    ".trash", ".trashes", ".spotlight-v100", ".fseventsd",
    ".temporaryitems", "lost+found", "/proc", "/sys", "/dev"
}


def should_skip_directory(name: str, path: str, parent_sys: bool = False) -> bool:
    """Détermine si un dossier doit être ignoré pour éviter les blocages."""
    name_lower = name.lower()
    
    # Vérification rapide dans les noms connus
    if name_lower in SKIP_NAMES_EXTENDED:
        return True
    
    # Dossiers cachés système (commence par .)
    if name.startswith('.') and parent_sys:
        return True
    
    # Sous Windows: vérifier les attributs
    if sys.platform == 'win32':
        try:
            st = os.stat(path, follow_symlinks=False)
            attrs = getattr(st, 'st_file_attributes', 0)
            # 0x400 = reparse point (junction), 0x2 = hidden
            if attrs & 0x400:  # Junction ou symlink
                return True
        except (OSError, PermissionError):
            # Si on ne peut pas lire, skip par sécurité
            return True
    
    return False


def safe_stat(path: str, follow_symlinks: bool = False) -> Optional[os.stat_result]:
    """stat() sécurisé avec gestion des erreurs d'accès."""
    try:
        return os.stat(path, follow_symlinks=follow_symlinks)
    except PermissionError:
        return None
    except OSError as e:
        # Windows error codes
        if sys.platform == 'win32' and hasattr(e, 'winerror'):
            if e.winerror in (5, 32, 33):  # Access denied, sharing violation, file in use
                return None
        return None


def is_path_accessible(path: str, retry: int = 2) -> bool:
    """Vérifie si un chemin est accessible (avec retry pour les verrous temporaires)."""
    for attempt in range(retry):
        try:
            os.listdir(path) if os.path.isdir(path) else os.stat(path)
            return True
        except PermissionError:
            return False
        except OSError:
            if attempt < retry - 1:
                time.sleep(0.05 * (attempt + 1))
            else:
                return False
    return False


# ═══════════════════════════════════════════════════════════════════
# UTILITAIRES
# ═══════════════════════════════════════════════════════════════════

def get_optimal_worker_count() -> int:
    """Détermine le nombre optimal de workers selon le système."""
    cpu_count = os.cpu_count() or 4
    
    # Heuristique basée sur la plateforme
    if sys.platform == 'win32':
        # Windows: modéré
        return min(8, max(4, cpu_count))
    elif sys.platform == 'darwin':
        # macOS: conservateur (I/O plus lent)
        return min(6, max(3, cpu_count))
    else:
        # Linux: plus agressif
        return min(12, max(4, cpu_count * 2))


def format_bytes(size: int) -> str:
    """Formate une taille en bytes de manière lisible."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} PB"


def format_duration(seconds: float) -> str:
    """Formate une durée en secondes de manière lisible."""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        return f"{int(seconds // 60)}m {int(seconds % 60)}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"


if __name__ == '__main__':
    # Tests basiques
    print("=== Tests des optimisations ===\n")
    
    print("1. Informations plateforme:")
    info = get_platform_info()
    for key, value in info.items():
        print(f"   {key}: {value}")
    
    print("\n2. Lecteurs/montages disponibles:")
    for drive in get_root_drives():
        print(f"   - {drive}")
    
    print("\n3. Test du cache:")
    start = time.time()
    for i in range(1000):
        is_system_path_cached("/tmp")
    print(f"   1000 appels en {time.time() - start:.3f}s")
    print(f"   Stats: {get_cache_stats()}")
    
    print("\n4. Configuration priorité:")
    set_process_priority_low()
    print("   ✓ Priorité process réduite")
    
    print("\n5. Workers optimaux:")
    print(f"   {get_optimal_worker_count()} workers recommandés")
    
    print("\n✓ Tests terminés")
