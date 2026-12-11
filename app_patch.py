#!/usr/bin/env python3
"""Patch pour intégrer les optimisations dans app.py

Ce fichier contient les modifications à appliquer à app.py pour
activer les optimisations. Peut être appliqué automatiquement.
"""

import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP_PY = HERE / "app.py"
APP_BACKUP = HERE / "app.py.backup"


def backup_original():
    """Sauvegarde l'original avant modification."""
    if not APP_BACKUP.exists():
        import shutil
        shutil.copy2(APP_PY, APP_BACKUP)
        print(f"✓ Backup créé: {APP_BACKUP.name}")


def add_imports():
    """Ajoute les imports des optimisations."""
    return '''
# Import des optimisations (ajouté automatiquement)
try:
    from optimizations import (
        is_system_path_cached, get_cache_stats, clear_cache,
        get_optimal_worker_count, set_process_priority_low,
        set_thread_priority_low, throttle, configure_throttling,
        should_skip_directory, safe_stat, is_path_accessible,
        move_to_trash_universal, get_platform_info, normalize_path,
        get_root_drives, format_bytes, format_duration
    )
    OPTIMIZATIONS_ENABLED = True
    print("[INFO] Optimisations activées")
except ImportError:
    print("[WARNING] optimizations.py non trouvé - mode standard")
    OPTIMIZATIONS_ENABLED = False
    # Fallbacks
    def is_system_path_cached(path): return False
    def get_cache_stats(): return {}
    def clear_cache(): pass
    def get_optimal_worker_count(): return min(8, max(4, os.cpu_count() or 4))
    def set_process_priority_low(): pass
    def set_thread_priority_low(): pass
    def throttle(): pass
    def configure_throttling(*args, **kwargs): pass
    def should_skip_directory(name, path, parent_sys=False): return name.lower() in SKIP_NAMES
    def safe_stat(path, follow_symlinks=False): return os.stat(path, follow_symlinks=follow_symlinks)
    def is_path_accessible(path, retry=2): return True
    def move_to_trash_universal(paths): return {"moved": [], "errors": [{"error": "Optimizations not available"}]}
    def get_platform_info(): return {"system": sys.platform}
    def normalize_path(path): return os.path.normpath(os.path.abspath(path))
    def get_root_drives(): return []
    def format_bytes(size): return f"{size} bytes"
    def format_duration(secs): return f"{secs:.1f}s"
'''


def patch_scan_dir():
    """Modifie scan_dir pour utiliser les optimisations."""
    return '''
def scan_dir(job: Job, path: str, parent_sys: bool = False):
    """Travailleur d'E/S : liste un dossier, sans toucher à SQLite."""
    rows, errors, message = [], 0, ""
    top = os.path.dirname(path) == path
    excluded = job.excluder
    
    # Throttling adaptatif (optimisation)
    if OPTIMIZATIONS_ENABLED:
        throttle()
    
    try:
        with os.scandir(path) as it:
            for entry in it:
                if job.paused.is_set() or job.cancel.is_set():
                    return {"aborted": True}
                try:
                    # Utiliser safe_stat pour gérer les accès refusés
                    if OPTIMIZATIONS_ENABLED:
                        st = safe_stat(entry.path, follow_symlinks=False)
                        if st is None:
                            errors += 1
                            continue
                    else:
                        st = entry.stat(follow_symlinks=False)
                    
                    mode = st.st_mode
                    attrs = getattr(st, "st_file_attributes", 0)
                    is_dir = stat.S_ISDIR(mode)
                    name = entry.name
                    if not name.isascii():
                        name = name.encode("utf-8", "replace").decode("utf-8")
                    
                    # Vérification étendue des dossiers à skip
                    if stat.S_ISLNK(mode):
                        continue
                    if is_dir and (attrs & 0x400 or name.casefold() in SKIP_NAMES):
                        continue
                    if OPTIMIZATIONS_ENABLED and is_dir and should_skip_directory(name, entry.path, parent_sys):
                        continue
                    
                    # Utiliser le cache pour les vérifications système
                    if OPTIMIZATIONS_ENABLED and (attrs & 0x4):
                        sys_flag = is_system_path_cached(entry.path)
                    else:
                        sys_flag = parent_sys or bool(attrs & 0x4) or (top and name.casefold() in SYSTEM_NAMES)
                    
                    size = 0 if is_dir else st.st_size
                    mt = int(st.st_mtime)
                    if excluded and excluded(entry.path, name, is_dir, sys_flag, size, mt):
                        continue
                    ct = int(getattr(st, "st_birthtime", st.st_ctime))
                    rows.append((name, (FL_DIR if is_dir else 0) | (FL_SYS if sys_flag else 0), size, ct, mt))
                except (OSError, OverflowError, ValueError):
                    errors += 1
    except OSError as exc:
        errors, message = errors + 1, str(exc)[:220]
    return {"rows": rows, "errors": errors, "message": message}
'''


def patch_run_job():
    """Modifie run_job pour utiliser les optimisations."""
    # Le patch sera appliqué en remplaçant la ligne des workers
    return {
        'old': 'workers = min(8, max(4, os.cpu_count() or 4))',
        'new': '''# Nombre optimal de workers (optimisation)
        if OPTIMIZATIONS_ENABLED:
            workers = get_optimal_worker_count()
            set_thread_priority_low()
        else:
            workers = min(8, max(4, os.cpu_count() or 4))'''
    }


def add_api_routes():
    """Ajoute les nouvelles routes API."""
    return '''
# Routes API pour les optimisations (ajoutées automatiquement)

def api_cache_stats() -> dict:
    """Statistiques du cache système."""
    if not OPTIMIZATIONS_ENABLED:
        return {"enabled": False}
    return {"enabled": True, **get_cache_stats()}

def api_cache_clear() -> dict:
    """Vide le cache système."""
    if not OPTIMIZATIONS_ENABLED:
        return {"ok": False, "error": "Optimizations not enabled"}
    clear_cache()
    return {"ok": True}

def api_platform_info() -> dict:
    """Informations sur la plateforme."""
    info = get_platform_info() if OPTIMIZATIONS_ENABLED else {"system": sys.platform}
    info["optimizations_enabled"] = OPTIMIZATIONS_ENABLED
    info["python_version"] = sys.version
    info["cpu_count"] = os.cpu_count()
    return info

def api_drives() -> dict:
    """Liste des lecteurs/points de montage."""
    drives = get_root_drives() if OPTIMIZATIONS_ENABLED else []
    return {"drives": drives, "count": len(drives)}
'''


def apply_patches():
    """Applique tous les patches à app.py."""
    print("🔧 Application des patches d'optimisation...\n")
    
    if not APP_PY.exists():
        print(f"❌ Erreur: {APP_PY} introuvable")
        return False
    
    # Backup
    backup_original()
    
    # Lire le fichier
    with open(APP_PY, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original_lines = len(content.split('\n'))
    
    # 1. Vérifier si déjà patché
    if 'OPTIMIZATIONS_ENABLED' in content:
        print("⚠️  app.py semble déjà patché")
        response = input("Continuer quand même? (o/N): ")
        if response.lower() != 'o':
            return False
    
    # 2. Ajouter les imports après les imports existants
    import_marker = "from pathlib import Path"
    if import_marker in content:
        content = content.replace(
            import_marker,
            import_marker + add_imports()
        )
        print("✓ Imports ajoutés")
    else:
        print("⚠️  Marqueur d'import non trouvé - imports non ajoutés")
    
    # 3. Patcher scan_dir
    scan_dir_pattern = r'def scan_dir\(job: Job, path: str, parent_sys: bool = False\):.*?return \{"rows": rows, "errors": errors, "message": message\}'
    if re.search(scan_dir_pattern, content, re.DOTALL):
        content = re.sub(
            scan_dir_pattern,
            patch_scan_dir(),
            content,
            flags=re.DOTALL
        )
        print("✓ scan_dir() patché")
    else:
        print("⚠️  scan_dir() non trouvé - patch non appliqué")
    
    # 4. Patcher run_job (workers)
    worker_patch = patch_run_job()
    if worker_patch['old'] in content:
        content = content.replace(worker_patch['old'], worker_patch['new'])
        print("✓ run_job() patché (workers)")
    else:
        print("⚠️  Ligne workers non trouvée - patch non appliqué")
    
    # 5. Ajouter les routes API avant la classe du serveur HTTP
    http_marker = "class ClairHandler(BaseHTTPRequestHandler):"
    if http_marker in content:
        content = content.replace(
            http_marker,
            add_api_routes() + "\n\n" + http_marker
        )
        print("✓ Routes API ajoutées")
    else:
        print("⚠️  Marqueur HTTP non trouvé - routes non ajoutées")
    
    # 6. Ajouter l'initialisation au démarrage
    init_marker = 'if __name__ == "__main__":'
    if init_marker in content:
        init_code = '''
    # Initialiser les optimisations
    if OPTIMIZATIONS_ENABLED:
        set_process_priority_low()
        configure_throttling(enabled=True, max_cpu=80)
        print(f"[INFO] Cache initialisé")
        print(f"[INFO] Workers optimaux: {get_optimal_worker_count()}")
    
'''
        # Trouver la position après if __name__
        pos = content.find(init_marker) + len(init_marker)
        content = content[:pos] + init_code + content[pos:]
        print("✓ Initialisation ajoutée")
    
    # Sauvegarder
    with open(APP_PY, 'w', encoding='utf-8') as f:
        f.write(content)
    
    new_lines = len(content.split('\n'))
    added_lines = new_lines - original_lines
    
    print(f"\n✅ Patches appliqués avec succès!")
    print(f"   Lignes ajoutées: +{added_lines}")
    print(f"   Backup: {APP_BACKUP.name}")
    print(f"\n💡 Redémarrez le serveur pour activer les optimisations")
    
    return True


def restore_backup():
    """Restaure la sauvegarde."""
    if not APP_BACKUP.exists():
        print("❌ Aucune sauvegarde trouvée")
        return False
    
    import shutil
    shutil.copy2(APP_BACKUP, APP_PY)
    print(f"✅ app.py restauré depuis {APP_BACKUP.name}")
    return True


def show_status():
    """Affiche l'état des optimisations."""
    print("📊 État des optimisations\n")
    
    files = {
        "optimizations.py": HERE / "optimizations.py",
        "benchmark.py": HERE / "benchmark.py",
        "virtual_list.js": HERE / "virtual_list.js",
        "app.py.backup": APP_BACKUP
    }
    
    for name, path in files.items():
        status = "✓" if path.exists() else "✗"
        print(f"   {status} {name}")
    
    # Vérifier si patché
    if APP_PY.exists():
        with open(APP_PY, 'r', encoding='utf-8') as f:
            content = f.read()
        
        is_patched = 'OPTIMIZATIONS_ENABLED' in content
        print(f"\n   {'✓' if is_patched else '✗'} app.py patché")
    
    print()


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        
        if cmd == 'apply':
            apply_patches()
        elif cmd == 'restore':
            restore_backup()
        elif cmd == 'status':
            show_status()
        else:
            print(f"❌ Commande inconnue: {cmd}")
            print("Usage: python app_patch.py [apply|restore|status]")
    else:
        print("🔧 Patcher d'Optimisations Disk2Fly\n")
        print("Commandes:")
        print("  apply   - Applique les patches")
        print("  restore - Restaure l'original")
        print("  status  - Affiche l'état")
        print("\nExemple: python app_patch.py apply")
