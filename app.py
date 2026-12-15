#!/usr/bin/env python3
"""Disk2Fly — analyseur de disque local (serveur HTTP + index SQLite compact).

Principes :
  * l'index ne stocke ni chemins complets ni JSON : une ligne = (parent, nom, taille, 2 dates) ;
  * une seule analyse conservée par racine ; l'actualisation met l'analyse à jour sur place ;
  * toutes les routes exigent Host, Origin, Content-Type et un jeton propres à ce lancement ;
  * la suppression est validée côté serveur et envoie à la corbeille.
"""
from __future__ import annotations

import argparse
import bisect
import fnmatch
import gzip
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import sqlite3
import stat
import subprocess
import sys
import threading
import time
import traceback
import webbrowser
import zlib
from array import array
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from contextlib import closing
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# Import des optimisations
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
except ImportError:
    # Fallback si optimizations.py n'est pas disponible
    OPTIMIZATIONS_ENABLED = False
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

HERE = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = int(os.environ.get("DISK2FLY_PORT", "8765"))
DB_PATH = Path(os.environ.get("DISK2FLY_DB", HERE / "disk2fly.sqlite3"))
TOKEN = secrets.token_urlsafe(32)          # change à chaque lancement
ALLOWED_HOSTS: set[str] = set()
MAX_BODY = 1 << 20
# Platform-specific system directories
if sys.platform == "win32":
    SYSTEM_NAMES = {"windows", "program files", "program files (x86)", "programdata",
                    "$recycle.bin", "system volume information", "perflogs", "recovery"}
    SKIP_NAMES = {"$recycle.bin", "system volume information"}
elif sys.platform == "darwin":  # macOS
    SYSTEM_NAMES = {".trash", ".trashes", "system", "library", "volumes", "private",
                    ".spotlight-v100", ".fseventsd", ".documentrevisions-v100"}
    SKIP_NAMES = {".trash", ".trashes", ".spotlight-v100", ".fseventsd"}
else:  # Linux and other Unix-like systems
    SYSTEM_NAMES = {"proc", "sys", "dev", "tmp", "var", "boot", "lost+found", "run"}
    SKIP_NAMES = {"proc", "sys", "dev"}
ACTIVE_STATES = ("running", "queued", "paused")
SIZE_LIMITS = [102400, 1048576, 10485760, 104857600, 1073741824, 10737418240]
SIZE_LABELS = ["< 100 Ko", "100 Ko–1 Mo", "1–10 Mo", "10–100 Mo", "100 Mo–1 Go", "1–10 Go", "≥ 10 Go"]
FL_SYS, FL_DIR, FL_SYMLINK = 1, 2, 4

# Optimization #1: Module-level ctypes setup for get_real_disk_size (Windows)
if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes
    _kernel32 = ctypes.windll.kernel32
    _GetCompressedFileSizeW = _kernel32.GetCompressedFileSizeW
    _GetCompressedFileSizeW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
    _GetCompressedFileSizeW.restype = wintypes.DWORD
    _GetFileAttributesW = _kernel32.GetFileAttributesW
    _GetFileAttributesW.argtypes = [wintypes.LPCWSTR]
    _GetFileAttributesW.restype = wintypes.DWORD
    _INVALID_FILE_SIZE = 0xFFFFFFFF
    _FILE_ATTRIBUTE_COMPRESSED = 0x800
    _FILE_ATTRIBUTE_SPARSE_FILE = 0x200

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans(
    id INTEGER PRIMARY KEY AUTOINCREMENT, root TEXT NOT NULL, status TEXT NOT NULL,
    files INTEGER DEFAULT 0, folders INTEGER DEFAULT 0, bytes INTEGER DEFAULT 0,
    errors INTEGER DEFAULT 0, created TEXT NOT NULL, updated TEXT NOT NULL,
    mode TEXT DEFAULT 'full', message TEXT DEFAULT '', exclude_json TEXT DEFAULT '{}',
    next_id INTEGER DEFAULT 1, stats_json TEXT,
    saved INTEGER DEFAULT 1, pinned INTEGER DEFAULT 0, notes TEXT DEFAULT '',
    auto_cleanup_date TEXT);
CREATE INDEX IF NOT EXISTS scans_root ON scans(root, created DESC);
CREATE INDEX IF NOT EXISTS scans_saved ON scans(saved, pinned);
CREATE TABLE IF NOT EXISTS entries(
    sid INTEGER NOT NULL, id INTEGER NOT NULL, parent INTEGER, name TEXT NOT NULL,
    fl INTEGER NOT NULL, size INTEGER NOT NULL, ct INTEGER, mt INTEGER,
    real_size INTEGER,
    is_symlink INTEGER DEFAULT 0, symlink_target TEXT,
    PRIMARY KEY(sid, id)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS entries_parent ON entries(sid, parent, name COLLATE NOCASE);
CREATE INDEX IF NOT EXISTS entries_size ON entries(sid, parent, size DESC);
CREATE TABLE IF NOT EXISTS pending(
    sid INTEGER NOT NULL, id INTEGER NOT NULL, path TEXT NOT NULL,
    PRIMARY KEY(sid, id)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS baseline(
    sid INTEGER NOT NULL, id INTEGER NOT NULL, size INTEGER NOT NULL,
    PRIMARY KEY(sid, id)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS baseline_info(
    sid INTEGER PRIMARY KEY, taken TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'scan');
CREATE TABLE IF NOT EXISTS history(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp INTEGER NOT NULL,
    root TEXT NOT NULL,
    total_size INTEGER NOT NULL,
    free_space INTEGER NOT NULL,
    file_count INTEGER NOT NULL,
    snapshot_data TEXT);
CREATE INDEX IF NOT EXISTS history_root ON history(root, timestamp DESC);
CREATE TABLE IF NOT EXISTS scan_checkpoints(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id TEXT NOT NULL,
    sid INTEGER NOT NULL,
    timestamp DATETIME NOT NULL,
    last_path TEXT,
    progress_percent REAL DEFAULT 0,
    files_scanned INTEGER DEFAULT 0,
    folders_scanned INTEGER DEFAULT 0,
    status TEXT DEFAULT 'running');
CREATE INDEX IF NOT EXISTS checkpoint_scan_id ON scan_checkpoints(scan_id, timestamp DESC);
CREATE INDEX IF NOT EXISTS checkpoint_sid ON scan_checkpoints(sid, timestamp DESC);
CREATE TABLE IF NOT EXISTS operations(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    operation TEXT NOT NULL,
    target_type TEXT,
    target_path TEXT,
    target_count INTEGER DEFAULT 1,
    success INTEGER DEFAULT 1,
    error TEXT,
    scan_id INTEGER);
CREATE INDEX IF NOT EXISTS operations_ts ON operations(timestamp DESC);
CREATE INDEX IF NOT EXISTS operations_scan ON operations(scan_id);
"""


class ApiError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


# ───────────────────────── base de données ─────────────────────────

# Optimization #2: Thread-local connection pool
_thread_connections = threading.local()

def connect() -> sqlite3.Connection:
    """Get or create a connection for the current thread (connection pooling)."""
    if not hasattr(_thread_connections, 'db') or _thread_connections.db is None:
        db = sqlite3.connect(DB_PATH, timeout=30, isolation_level=None, check_same_thread=False)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout=30000")
        db.execute("PRAGMA synchronous=NORMAL")
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("PRAGMA cache_size=-8000")
        db.execute("PRAGMA mmap_size=268435456")  # 256MB memory-mapped I/O
        register_udfs(db)
        _thread_connections.db = db
    return _thread_connections.db


def close_thread_connection():
    """Close connection for current thread (call on thread shutdown)."""
    if hasattr(_thread_connections, 'db') and _thread_connections.db:
        _thread_connections.db.close()
        _thread_connections.db = None


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def log_operation(db: sqlite3.Connection, operation: str, target_type: str = None, 
                  target_path: str = None, target_count: int = 1, 
                  success: bool = True, error: str = None, scan_id: int = None):
    """Enregistre une opération dans le journal operations."""
    db.execute("""
        INSERT INTO operations(timestamp, operation, target_type, target_path, 
                              target_count, success, error, scan_id)
        VALUES(?, ?, ?, ?, ?, ?, ?, ?)
    """, (now(), operation, target_type, target_path, target_count, 
          1 if success else 0, error, scan_id))


def auto_cleanup_date() -> str:
    """Retourne la date de nettoyage automatique (7 jours à partir de maintenant)."""
    from datetime import timedelta
    return (datetime.now().astimezone() + timedelta(days=7)).isoformat(timespec="seconds")


def fmt_ts(ts) -> str | None:
    try:
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(ts)) if ts else None
    except (OSError, OverflowError, ValueError):
        return None


def get_real_disk_size(path: str, logical_size: int, attrs: int = 0) -> int | None:
    """Calcule la taille réellement occupée sur le disque (en octets).
    
    Optimization #1: Module-level ctypes setup + early return for regular files.
    
    Args:
        path: Chemin complet du fichier
        logical_size: Taille logique du fichier
        attrs: Attributs du fichier (Windows uniquement, 0 si non disponible)
        
    Returns:
        Taille réelle en octets, ou None si indisponible
    """
    # Linux/macOS: use st_blocks if available
    if sys.platform != "win32":
        try:
            st = os.stat(path)
            if hasattr(st, 'st_blocks'):
                return st.st_blocks * 512
        except OSError:
            pass
        return None
    
    # Windows: only call API if file is compressed or sparse
    if not (attrs & (_FILE_ATTRIBUTE_COMPRESSED | _FILE_ATTRIBUTE_SPARSE_FILE)):
        # Regular file: round up to cluster size (4KB typical)
        if logical_size == 0:
            return 0
        return ((logical_size + 4095) // 4096) * 4096
    
    try:
        high = wintypes.DWORD(0)
        low = _GetCompressedFileSizeW(path, ctypes.byref(high))
        
        if low == _INVALID_FILE_SIZE:
            error = _kernel32.GetLastError()
            if error != 0:
                return None
        
        real_size = (high.value << 32) | low
        return real_size if real_size > 0 else 4096
        
    except Exception:
        return None


def shrink(db: sqlite3.Connection) -> None:
    """Rend l'espace libéré au système de fichiers et vide le journal WAL."""
    db.execute("PRAGMA incremental_vacuum")
    db.execute("PRAGMA wal_checkpoint(TRUNCATE)")


def expected_columns() -> dict[str, list[str]]:
    mem = sqlite3.connect(":memory:")
    try:
        mem.executescript(SCHEMA)
        return {t: [r[1] for r in mem.execute(f"PRAGMA table_info({t})")] for t in ("scans", "entries", "pending")}
    finally:
        mem.close()


def quarantine_incompatible_db() -> str | None:
    """Met de côté (sans la supprimer) une base d'une ancienne version dont le schéma ne correspond plus.

    Sans cela, ``CREATE TABLE IF NOT EXISTS`` garde l'ancienne table et chaque requête plante
    (« no such column … ») : c'était la cause des erreurs 500 sur /api/scans et /api/scan.
    """
    if not DB_PATH.exists() or DB_PATH.stat().st_size == 0:
        return None
    reason = None
    try:
        with closing(sqlite3.connect(DB_PATH, timeout=30)) as db:
            for table, cols in expected_columns().items():
                have = [r[1] for r in db.execute(f"PRAGMA table_info({table})")]
                if have and have != cols:
                    reason = f"la table « {table} » vient d'une ancienne version"
                    break
    except sqlite3.DatabaseError as exc:
        reason = f"base illisible ({exc})"
    if not reason:
        return None
    backup = DB_PATH.with_name(f"{DB_PATH.name}.ancienne-{time.strftime('%Y%m%d-%H%M%S')}")
    for suffix in ("", "-wal", "-shm"):
        src = Path(str(DB_PATH) + suffix)
        if src.exists():
            os.replace(src, Path(str(backup) + suffix))
    print(f"[Disk2Fly] Base incompatible ({reason}). Ancienne base conservée : {backup.name} — nouvelle base créée.")
    return reason


def init_storage() -> None:
    quarantine_incompatible_db()
    with closing(connect()) as db:
        db.execute("PRAGMA auto_vacuum=INCREMENTAL")       # effectif sur une base neuve
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA journal_size_limit=16777216")
        db.executescript(SCHEMA)
        
        # Migration : ajouter la colonne real_size si elle n'existe pas
        try:
            cols = [r[1] for r in db.execute("PRAGMA table_info(entries)")]
            if "real_size" not in cols:
                print("[Disk2Fly] Migration : ajout de la colonne real_size à la table entries")
                db.execute("ALTER TABLE entries ADD COLUMN real_size INTEGER")
        except sqlite3.Error as exc:
            print(f"[Disk2Fly] Avertissement lors de la migration : {exc}")
        
        db.execute("UPDATE scans SET status='interrupted', updated=? WHERE status IN ('running','queued')", (now(),))
        db.execute("DELETE FROM entries WHERE sid NOT IN (SELECT id FROM scans)")
        db.execute("DELETE FROM pending WHERE sid NOT IN (SELECT id FROM scans)")
        db.execute("DELETE FROM baseline WHERE sid NOT IN (SELECT id FROM scans)")
        db.execute("DELETE FROM baseline_info WHERE sid NOT IN (SELECT id FROM scans)")
        # Nettoyage des checkpoints de plus de 7 jours
        cutoff = datetime.now().timestamp() - (7 * 24 * 3600)
        db.execute("DELETE FROM scan_checkpoints WHERE timestamp < datetime(?, 'unixepoch')", (cutoff,))
        shrink(db)


def save_checkpoint(db: sqlite3.Connection, job: 'Job') -> None:
    """Sauvegarde un checkpoint du scan en cours (<50ms).
    
    Args:
        db: Connexion à la base de données
        job: Job en cours d'exécution
    """
    try:
        # Calculer le pourcentage approximatif de progression
        # Basé sur le nombre de fichiers/dossiers scannés vs estimé
        total_pending = db.execute("SELECT COUNT(*) FROM pending WHERE sid=?", (job.sid,)).fetchone()[0]
        progress = 0.0
        if job.files + job.folders > 0:
            # Estimation approximative basée sur les éléments traités
            processed = job.files + job.folders
            estimated_total = processed + (total_pending * 10)  # Estimation: 10 items/dossier en moyenne
            progress = min(99.0, (processed / estimated_total) * 100) if estimated_total > 0 else 0.0
        
        db.execute(
            "INSERT INTO scan_checkpoints(scan_id, sid, timestamp, last_path, progress_percent, "
            "files_scanned, folders_scanned, status) VALUES(?,?,datetime('now'),?,?,?,?,?)",
            (job.scan_uuid, job.sid, job.current, progress, job.files, job.folders, 
             'paused' if job.paused.is_set() else 'running')
        )
        db.execute("COMMIT") if db.in_transaction else None
    except sqlite3.Error:
        # En cas d'erreur, on continue le scan sans checkpoint
        pass


def get_interrupted_scans() -> list[dict]:
    """Retourne la liste des scans interrompus qui peuvent être repris.
    
    Returns:
        Liste des scans interrompus avec leurs informations
    """
    with closing(connect()) as db:
        rows = db.execute("""
            SELECT s.id, s.root, s.created, s.files, s.folders, s.bytes, 
                   cp.scan_id, cp.last_path, cp.progress_percent, cp.timestamp
            FROM scans s
            LEFT JOIN scan_checkpoints cp ON cp.sid = s.id
            WHERE s.status = 'interrupted'
            AND cp.id = (SELECT MAX(id) FROM scan_checkpoints WHERE sid = s.id)
            ORDER BY cp.timestamp DESC
        """).fetchall()
        
        result = []
        for row in rows:
            result.append({
                'sid': row[0],
                'root': row[1],
                'created': row[2],
                'files': row[3] or 0,
                'folders': row[4] or 0,
                'bytes': row[5] or 0,
                'scan_id': row[6],
                'last_path': row[7],
                'progress': round(row[8] or 0, 1),
                'last_checkpoint': row[9]
            })
        return result


def cleanup_scan_checkpoints(db: sqlite3.Connection, sid: int) -> None:
    """Nettoie les checkpoints d'un scan terminé.
    
    Args:
        db: Connexion à la base de données
        sid: ID du scan
    """
    try:
        db.execute("DELETE FROM scan_checkpoints WHERE sid=?", (sid,))
    except sqlite3.Error:
        pass


def public(row) -> dict:
    d = dict(row)
    d.pop("stats_json", None)
    d.pop("next_id", None)
    d["id"] = str(d["id"])
    return d


def parse_sid(value) -> int:
    try:
        return int(str(value))
    except (TypeError, ValueError):
        raise ApiError(404, "Analyse introuvable") from None


def delete_scan_rows(db: sqlite3.Connection, sid: int) -> None:
    db.execute("BEGIN IMMEDIATE")
    for table, col in (("entries", "sid"), ("pending", "sid"), ("baseline", "sid"), ("baseline_info", "sid"), ("scan_checkpoints", "sid"), ("scans", "id")):
        db.execute(f"DELETE FROM {table} WHERE {col}=?", (sid,))
    db.execute("COMMIT")
    with DIR_LOCK:
        DIR_CACHE.pop(sid, None)


# ───────────────────────── statistiques ─────────────────────────
class Stats:
    """Agrégats par extension, catégorie, mois et tranche de taille."""

    def __init__(self):
        self.ext: dict[str, list[int]] = {}
        self.owner: dict[str, list[int]] = {}
        self.month: dict[str, int] = {}
        self.size = [[0, 0] for _ in SIZE_LABELS]
        self._months: dict[int, str] = {}

    def add(self, name: str, fl: int, size: int, mt: int | None) -> None:
        owner = self.owner.setdefault("Système" if fl & FL_SYS else "Utilisateur", [0, 0])
        owner[0] += 1
        if fl & FL_DIR:
            return
        owner[1] += size
        ext = os.path.splitext(name)[1].lower().lstrip(".") or "Sans extension"
        item = self.ext.setdefault(ext, [0, 0])
        item[0] += 1
        item[1] += size
        if mt:
            hour = mt // 3600
            label = self._months.get(hour)
            if label is None:
                label = self._months[hour] = (fmt_ts(mt) or "")[:7]
            if label:
                self.month[label] = self.month.get(label, 0) + 1
        bucket = self.size[bisect.bisect_right(SIZE_LIMITS, size)]
        bucket[0] += 1
        bucket[1] += size

    def dump(self) -> dict:
        top = sorted(list(self.ext.items()), key=lambda kv: -kv[1][0])[:30]
        months = sorted(list(self.month.items()), reverse=True)[:12][::-1]
        return {
            "extensions": [{"label": k, "value": v[0], "bytes": v[1]} for k, v in top],
            "owners": [{"label": k, "value": v[0], "bytes": v[1]} for k, v in list(self.owner.items())],
            "months": [{"label": k, "value": v} for k, v in months],
            "sizes": [{"label": SIZE_LABELS[i], "value": v[0], "bytes": v[1]}
                      for i, v in enumerate(self.size) if v[0]],
        }


def recompute(db: sqlite3.Connection, sid: int) -> dict:
    """Une passe : tailles des dossiers, totaux et statistiques. Idempotent."""
    next_id = db.execute("SELECT next_id FROM scans WHERE id=?", (sid,)).fetchone()[0]
    sums = array("q", [0]) * (next_id + 2)
    stats, updates = Stats(), []
    files = folders = total = 0
    for id_, parent, name, fl, size, mt in db.execute(
            "SELECT id,parent,name,fl,size,mt FROM entries WHERE sid=? ORDER BY id DESC", (sid,)):
        if fl & FL_DIR:                      # les enfants ont toujours un id supérieur à leur parent
            folder_size = sums[id_]
            if parent is not None:
                sums[parent] += folder_size
            if folder_size != size:
                updates.append((folder_size, sid, id_))
            folders += 1
        else:
            if parent is not None:
                sums[parent] += size
            files += 1
            total += size
        stats.add(name, fl, size, mt)
    dumped = stats.dump()
    db.execute("BEGIN IMMEDIATE")
    db.executemany("UPDATE entries SET size=? WHERE sid=? AND id=?", updates)
    db.execute("UPDATE scans SET files=?, folders=?, bytes=?, stats_json=?, updated=? WHERE id=?",
               (files, max(0, folders - 1), total, json.dumps(dumped, ensure_ascii=False), now(), sid))
    db.execute("COMMIT")
    return dumped


# ───────────────────────── exclusions et analyse ─────────────────────────
def normalize_exclusions(raw) -> dict:
    raw = raw if isinstance(raw, dict) else {}

    def split_values(value):
        return [p.strip() for p in str(value or "").replace("\n", ";").split(";") if p.strip()]

    def positive_int(value):
        try:
            return max(0, int(value)) if str(value).strip() else None
        except (TypeError, ValueError):
            return None

    return {"paths": [p.replace("\\", "/").casefold() for p in split_values(raw.get("paths"))],
            "extensions": [p.lower().lstrip(".") for p in split_values(raw.get("extensions"))],
            "system": bool(raw.get("system")),
            "date_from": str(raw.get("date_from", ""))[:10], "date_to": str(raw.get("date_to", ""))[:10],
            "min_size": positive_int(raw.get("min_size")), "max_size": positive_int(raw.get("max_size"))}


def make_excluder(rules: dict, root: str):
    ext = frozenset(rules.get("extensions", ()))
    min_size, max_size = rules.get("min_size"), rules.get("max_size")
    date_from, date_to = rules.get("date_from") or "", rules.get("date_to") or ""
    patterns, system = tuple(rules.get("paths", ())), bool(rules.get("system"))
    if not (ext or min_size is not None or max_size is not None or date_from or date_to or patterns or system):
        return None
    cut = len(root) + 1

    def excluded(full, name, is_dir, sys_flag, size, mt):
        if system and sys_flag:
            return True
        if not is_dir:
            if ext and os.path.splitext(name)[1].lower().lstrip(".") in ext:
                return True
            if (min_size is not None and size < min_size) or (max_size is not None and size > max_size):
                return True
            if date_from or date_to:
                day = (fmt_ts(mt) or "")[:10]
                if day and ((date_from and day >= date_from and (not date_to or day <= date_to))
                            or (date_to and not date_from and day <= date_to)):
                    return True
        if patterns:
            candidates = (name.casefold(), full[cut:].replace("\\", "/").casefold(), full.replace("\\", "/").casefold())
            return any(fnmatch.fnmatchcase(c, p) or fnmatch.fnmatchcase(c, "*/" + p)
                       for c in candidates for p in patterns)
        return False

    return excluded


class Job:
    def __init__(self, sid: int, root: str, rules: dict, refresh: bool, include_symlinks: bool = False, scan_uuid: str | None = None):
        self.sid, self.root, self.refresh = sid, root, refresh
        self.include_symlinks = include_symlinks
        self.excluder = make_excluder(rules, root)
        self.paused, self.cancel = threading.Event(), threading.Event()
        self.finishing = False            # True : scan terminé, il ne reste que le nettoyage
        self.discard = False              # True : on jette le travail non validé (suppression de l'analyse)
        self.thread: threading.Thread | None = None
        self.files = self.folders = self.bytes = self.errors = 0
        self.next_id, self.current, self.message = 1, "", ""
        self.live: dict = {}              # dossiers en cours de lecture (futures -> entrées), pour l'état « en cours »
        self.stats = Stats()
        self.scan_uuid = scan_uuid or secrets.token_urlsafe(16)  # UUID unique pour ce scan
        self.last_checkpoint = 0.0        # timestamp du dernier checkpoint


JOBS: dict[int, Job] = {}
JOBS_LOCK = threading.Lock()


def scan_dir(job: Job, path: str, parent_sys: bool = False):
    """Travailleur d'E/S : liste un dossier, sans toucher à SQLite."""
    rows, errors, message = [], 0, ""
    top = os.path.dirname(path) == path
    excluded = job.excluder
    
    # Throttling adaptatif (optimisation #1)
    if OPTIMIZATIONS_ENABLED:
        throttle()
    
    try:
        with os.scandir(path) as it:
            for entry in it:
                if job.paused.is_set() or job.cancel.is_set():
                    return {"aborted": True}
                try:
                    # Utiliser safe_stat pour gérer les accès refusés (optimisation #1)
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
                        name = name.encode("utf-8", "replace").decode("utf-8")   # surrogats isolés (Windows)
                    
                    # Détection des liens symboliques et jonctions NTFS (Windows)
                    is_symlink = False
                    symlink_target = None
                    include_symlinks = getattr(job, 'include_symlinks', False)
                    
                    # Détection de lien symbolique Unix/Linux
                    if stat.S_ISLNK(mode):
                        is_symlink = True
                        try:
                            symlink_target = os.readlink(entry.path)
                        except (OSError, ValueError):
                            symlink_target = "[Lien symbolique]"
                        if not include_symlinks:
                            continue
                    
                    # Détection de jonction/reparse point NTFS (Windows)
                    # FILE_ATTRIBUTE_REPARSE_POINT = 0x400
                    if os.name == 'nt' and (attrs & 0x400) and not is_symlink:
                        is_symlink = True
                        try:
                            symlink_target = os.readlink(entry.path)
                        except (OSError, ValueError, NotImplementedError):
                            symlink_target = "[Jonction NTFS]"
                        if not include_symlinks:
                            continue
                    
                    # Vérification étendue des dossiers à skip (optimisation #1)
                    if is_dir and name.casefold() in SKIP_NAMES:
                        continue
                    if OPTIMIZATIONS_ENABLED and is_dir and should_skip_directory(name, entry.path, parent_sys):
                        continue
                    
                    # Utiliser le cache pour les vérifications système (optimisation #1)
                    if OPTIMIZATIONS_ENABLED and (attrs & 0x4):
                        sys_flag = is_system_path_cached(entry.path)
                    else:
                        sys_flag = parent_sys or bool(attrs & 0x4) or (top and name.casefold() in SYSTEM_NAMES)
                    
                    size = 0 if is_dir else st.st_size
                    mt = int(st.st_mtime)
                    if excluded and excluded(entry.path, name, is_dir, sys_flag, size, mt):
                        continue
                    ct = int(getattr(st, "st_birthtime", st.st_ctime))
                    
                    # Calculer la taille réelle sur le disque pour les fichiers
                    # Optimization #1: Pass attrs parameter to avoid redundant API calls
                    real_size = None
                    if not is_dir and size > 0:
                        real_size = get_real_disk_size(entry.path, size, attrs)
                    
                    # Construire la ligne avec les informations complètes
                    fl = (FL_DIR if is_dir else 0) | (FL_SYS if sys_flag else 0) | (FL_SYMLINK if is_symlink else 0)
                    rows.append((name, fl, size, ct, mt, real_size, is_symlink, symlink_target))
                except (OSError, OverflowError, ValueError):
                    errors += 1
    except OSError as exc:
        errors, message = errors + 1, str(exc)[:220]
    return {"rows": rows, "errors": errors, "message": message}


def delete_subtree(db: sqlite3.Connection, sid: int, entry_id: int) -> None:
    db.execute("""WITH RECURSIVE sub(id) AS (SELECT ? UNION ALL
                  SELECT e.id FROM entries e JOIN sub ON e.parent=sub.id WHERE e.sid=?)
                  DELETE FROM entries WHERE sid=? AND id IN (SELECT id FROM sub)""", (entry_id, sid, sid))


def apply_result(db, job: Job, dir_id: int, dir_path: str, res: dict, stack: list) -> None:
    """Écrit le contenu d'un dossier ; en actualisation, ne touche que ce qui a changé."""
    sid, prefix = job.sid, dir_path if dir_path.endswith(os.sep) else dir_path + os.sep
    existing = {}
    if job.refresh:
        existing = {r[0]: r for r in db.execute(
            "SELECT name,id,fl,size,ct,mt,real_size FROM entries WHERE sid=? AND parent=?", (sid, dir_id))}
    inserts, updates, new_dirs, stale = [], [], [], []
    
    # Tracking pour les statistiques de refresh
    if not hasattr(job, 'refresh_stats'):
        job.refresh_stats = {'updated': 0, 'deleted': 0, 'added': 0}
    
    for row_data in res["rows"]:
        # Support both old format (6 fields) and new format (8 fields with symlink info)
        if len(row_data) == 8:
            name, fl, size, ct, mt, real_size, is_symlink, symlink_target = row_data
        else:
            name, fl, size, ct, mt, real_size = row_data
            is_symlink, symlink_target = False, None
        old = existing.pop(name, None)
        if old and (old[2] & FL_DIR) == (fl & FL_DIR):
            child = old[1]
            kept = old[3] if fl & FL_DIR else size
            if (old[2], old[3], old[4], old[5], old[6] if len(old) > 6 else None) != (fl, kept, ct, mt, real_size):
                updates.append((fl, kept, ct, mt, real_size, sid, child))
                if job.refresh:
                    job.refresh_stats['updated'] += 1
            if not fl & FL_DIR:
                job.bytes += size - old[3]
        else:
            if old:
                stale.append(old)
            child, job.next_id = job.next_id, job.next_id + 1
            inserts.append((sid, child, dir_id, name, fl, size, ct, mt, real_size, is_symlink, symlink_target))
            if fl & FL_DIR:
                job.folders += 1
            else:
                job.files += 1
                job.bytes += size
            if not job.refresh:
                job.stats.add(name, fl, size, mt)
            elif job.refresh:
                job.refresh_stats['added'] += 1
        if fl & FL_DIR:
            new_dirs.append((child, prefix + name, fl & FL_SYS))
    
    deleted_items = list(existing.values()) + stale
    for old in deleted_items:           # disparus (ou changés de nature)
        delete_subtree(db, sid, old[1])
        if old[2] & FL_DIR:
            job.folders -= 1
        else:
            job.files, job.bytes = job.files - 1, job.bytes - old[3]
        if job.refresh:
            job.refresh_stats['deleted'] += 1
    
    db.executemany("INSERT INTO entries VALUES(?,?,?,?,?,?,?,?,?,?,?)", inserts)
    db.executemany("UPDATE entries SET fl=?, size=?, ct=?, mt=?, real_size=? WHERE sid=? AND id=?", updates)
    db.executemany("INSERT OR REPLACE INTO pending VALUES(?,?,?)", ((sid, i, p) for i, p, _ in new_dirs))
    db.execute("DELETE FROM pending WHERE sid=? AND id=?", (sid, dir_id))
    stack.extend(new_dirs)
    job.errors += res["errors"]
    if res["message"]:
        job.message = res["message"]


def commit(db, job: Job, status: str | None = None) -> None:
    if not db.in_transaction:
        db.execute("BEGIN IMMEDIATE")
    db.execute("UPDATE scans SET files=?,folders=?,bytes=?,errors=?,next_id=?,message=?,updated=?"
               + (",status=?" if status else "") + " WHERE id=?",
               (job.files, job.folders, job.bytes, job.errors, job.next_id, job.message, now())
               + ((status,) if status else ()) + (job.sid,))
    db.execute("COMMIT")


def run_job(job: Job) -> None:
    sid = job.sid
    db = connect()
    files_since_checkpoint = 0  # Compteur pour checkpoints périodiques
    try:
        row = db.execute("SELECT files,folders,bytes,errors,next_id,status FROM scans WHERE id=?", (sid,)).fetchone()
        job.files, job.folders, job.bytes, job.errors, job.next_id = row[:5]
        stack = [(r[0], r[1], r[2] & FL_SYS) for r in db.execute(
            "SELECT p.id,p.path,e.fl FROM pending p JOIN entries e ON e.sid=p.sid AND e.id=p.id "
            "WHERE p.sid=? ORDER BY p.id", (sid,))]
        db.execute("UPDATE scans SET status=?, message='' WHERE id=?", ("paused" if job.paused.is_set() else "running", sid))
        workers = min(8, max(4, os.cpu_count() or 4))
        inflight: dict = job.live
        pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="disk2fly-scan")
        tx_start = 0.0
        try:
            while (stack or inflight) and not job.cancel.is_set():
                if job.paused.is_set() and not inflight:
                    if db.in_transaction:
                        commit(db, job)
                    time.sleep(0.2)
                    continue
                while stack and len(inflight) < workers and not job.paused.is_set():
                    entry = stack.pop()                          # profondeur d'abord : pile courte
                    job.current = entry[1]
                    inflight[pool.submit(scan_dir, job, entry[1], bool(entry[2]))] = entry
                if not inflight:
                    continue
                done, _unused = wait(list(inflight), timeout=0.5, return_when=FIRST_COMPLETED)
                for future in done:
                    entry = inflight.pop(future)
                    res = future.result()
                    if res.get("aborted"):
                        stack.append(entry)
                        continue
                    if not db.in_transaction:
                        db.execute("BEGIN IMMEDIATE")
                        tx_start = time.monotonic()
                    apply_result(db, job, entry[0], entry[1], res, stack)
                    
                    # Incrémenter le compteur de fichiers scannés
                    files_since_checkpoint += len(res.get("rows", []))
                    
                    # Checkpoint tous les 10000 fichiers
                    if files_since_checkpoint >= 10000:
                        try:
                            save_checkpoint(db, job)
                            files_since_checkpoint = 0
                        except Exception as checkpoint_exc:
                            # Logger l'erreur mais continuer le scan
                            print(f"[Disk2Fly] Erreur checkpoint : {checkpoint_exc}")
                
                if db.in_transaction and time.monotonic() - tx_start > 0.5:
                    commit(db, job)                              # le verrou est libre pendant l'attente
        finally:                                                 # ne jamais attendre un disque bloqué
            pool.shutdown(wait=not job.cancel.is_set(), cancel_futures=True)
        if job.cancel.is_set():
            if job.discard:                                      # l'analyse va être supprimée
                if db.in_transaction:
                    db.execute("ROLLBACK")
                return
            job.message = "Arrêté par l’utilisateur."            # arrêt demandé : on garde le travail fait
            commit(db, job, "interrupted")
            return
        commit(db, job)
        if not job.paused.is_set() or not stack:
            recompute(db, sid)
            db.execute("UPDATE scans SET status='done', message='' WHERE id=?", (sid,))
            job.finishing = True                                 # ne bloque plus un nouveau scan
            if not job.refresh:
                carry_baseline(db, sid, job.root)                # garde les tailles d'avant pour « Évolution »
            prune(db, sid, job.root)
            shrink(db)
    except Exception as exc:                                     # noqa: BLE001
        traceback.print_exc()
        try:
            if db.in_transaction:
                db.execute("ROLLBACK")
            db.execute("UPDATE scans SET status='interrupted', message=?, updated=? WHERE id=?",
                       (str(exc)[:220], now(), sid))
        except sqlite3.Error:
            pass
    finally:
        db.close()
        with JOBS_LOCK:
            JOBS.pop(sid, None)


def carry_baseline(db, sid: int, root: str) -> None:
    """Nouveau scan terminé : reporte les tailles de l'analyse précédente du même dossier (sur le point d'être supprimée).

    Les identifiants changent d'un scan à l'autre : on rapproche les éléments par leur nom, niveau par niveau, en SQL
    (jamais plus d'un niveau de l'arborescence à la fois). Facultatif : une erreur ne doit jamais gâcher le scan.
    """
    old = db.execute("SELECT id,created FROM scans WHERE root=? AND status='done' AND id<>? ORDER BY id DESC LIMIT 1",
                     (root, sid)).fetchone()
    if not old:
        return
    prev = old[0]
    nocase = " COLLATE NOCASE" if os.name == "nt" else ""
    try:
        roots = (db.execute("SELECT id FROM entries WHERE sid=? AND parent IS NULL", (prev,)).fetchone(),
                 db.execute("SELECT id FROM entries WHERE sid=? AND parent IS NULL", (sid,)).fetchone())
        if not all(roots):
            return
        for t in ("idmap", "idfront", "idnext"):
            db.execute(f"CREATE TEMP TABLE IF NOT EXISTS {t}(o INTEGER PRIMARY KEY, n INTEGER NOT NULL)")
            db.execute(f"DELETE FROM {t}")
        for t in ("idmap", "idfront"):
            db.execute(f"INSERT INTO {t} VALUES(?,?)", (roots[0][0], roots[1][0]))
        while True:
            db.execute("DELETE FROM idnext")
            db.execute(f"INSERT INTO idnext SELECT po.id, ns.id FROM idfront f "
                       f"JOIN entries po ON po.sid=? AND po.parent=f.o "
                       f"JOIN entries ns ON ns.sid=? AND ns.parent=f.n AND ns.name=po.name{nocase} "
                       f"AND (ns.fl&2)=(po.fl&2)", (prev, sid))
            if not db.execute("SELECT 1 FROM idnext LIMIT 1").fetchone():
                break
            db.execute("INSERT OR IGNORE INTO idmap SELECT o,n FROM idnext")
            db.execute("DELETE FROM idfront")
            db.execute("INSERT INTO idfront SELECT o,n FROM idnext")
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM baseline WHERE sid=?", (sid,))
        db.execute("INSERT INTO baseline SELECT ?, m.n, po.size FROM idmap m JOIN entries po ON po.sid=? AND po.id=m.o",
                   (sid, prev))
        db.execute("INSERT OR REPLACE INTO baseline_info VALUES(?,?,'scan')", (sid, old[1]))
        db.execute("COMMIT")
    except sqlite3.Error:
        traceback.print_exc()
        if db.in_transaction:
            db.execute("ROLLBACK")
    finally:
        for t in ("idmap", "idfront", "idnext"):
            try:
                db.execute(f"DROP TABLE IF EXISTS {t}")
            except sqlite3.Error:
                pass


def prune(db, sid: int, root: str) -> None:
    """Conserve une seule analyse non épinglée par racine : la base ne grossit pas à chaque scan."""
    with JOBS_LOCK:
        busy = set(JOBS)
    for (old,) in db.execute(
        "SELECT id FROM scans WHERE root=? AND id!=? AND status!='running' AND COALESCE(pinned, 0)=0",
        (root, sid),
    ).fetchall():
        if old not in busy:
            delete_scan_rows(db, old)


def assert_idle(sid: int | None = None) -> None:
    with JOBS_LOCK:
        if any(j.sid != sid and not j.paused.is_set() and not j.finishing for j in JOBS.values()):
            raise ApiError(409, "Un autre scan est déjà en cours. Mettez-le en pause ou attendez sa fin.")


def launch(job: Job) -> None:
    with JOBS_LOCK:
        if any(j.sid != job.sid and not j.paused.is_set() and not j.finishing for j in JOBS.values()):
            raise ApiError(409, "Un autre scan est déjà en cours. Mettez-le en pause ou attendez sa fin.")
        JOBS[job.sid] = job
    job.thread = threading.Thread(target=run_job, args=(job,), daemon=True, name=f"disk2fly-job-{job.sid}")
    job.thread.start()


def job_from_row(row) -> Job:
    return Job(row["id"], row["root"], json.loads(row["exclude_json"] or "{}"), row["mode"] == "refresh")


def is_anchor(path: str) -> bool:
    return os.path.dirname(path) == path


def start_scan(root: str, refresh: bool, exclusions) -> str:
    rules = normalize_exclusions(exclusions)
    assert_idle()
    try:
        st = os.stat(root)
    except OSError as exc:
        raise ApiError(400, f"Dossier inaccessible : {exc}") from None
    with JOBS_LOCK:
        same = next((j for j in JOBS.values() if j.root == root and not j.finishing), None)
    if same:
        return str(same.sid)
    with closing(connect()) as db:
        previous = db.execute("SELECT id FROM scans WHERE root=? AND status='done' ORDER BY created DESC LIMIT 1",
                              (root,)).fetchone() if refresh else None
        stamp = now()
        db.execute("BEGIN IMMEDIATE")
        if previous:
            sid = previous[0]
            root_id = db.execute("SELECT id FROM entries WHERE sid=? AND parent IS NULL", (sid,)).fetchone()[0]
            # l'actualisation réécrit l'analyse sur place : on conserve les tailles d'avant pour montrer l'évolution
            taken = db.execute("SELECT created FROM scans WHERE id=?", (sid,)).fetchone()[0]
            db.execute("DELETE FROM baseline WHERE sid=?", (sid,))
            db.execute("INSERT INTO baseline SELECT sid,id,size FROM entries WHERE sid=?", (sid,))
            db.execute("INSERT OR REPLACE INTO baseline_info VALUES(?,?,'refresh')", (sid, taken))
            db.execute("UPDATE scans SET status='queued', mode='refresh', created=?, updated=?, message='', "
                       "errors=0, exclude_json=? WHERE id=?", (stamp, stamp, json.dumps(rules, ensure_ascii=False), sid))
            db.execute("DELETE FROM pending WHERE sid=?", (sid,))
        else:
            cleanup_date = auto_cleanup_date()
            cur = db.execute("INSERT INTO scans(root,status,created,updated,mode,exclude_json,next_id,saved,pinned,auto_cleanup_date) "
                             "VALUES(?,?,?,?,?,?,2,1,0,?)", 
                             (root, "queued", stamp, stamp, "full", json.dumps(rules, ensure_ascii=False), cleanup_date))
            sid, root_id = cur.lastrowid, 1
            sys_root = bool(getattr(st, "st_file_attributes", 0) & 0x4) or (
                os.path.basename(root).casefold() in SYSTEM_NAMES and is_anchor(os.path.dirname(root)))
            flag = FL_DIR | (FL_SYS if sys_root else 0)
            db.execute("INSERT INTO entries VALUES(?,?,NULL,?,?,0,?,?,NULL,0,NULL)", (sid, root_id, root, flag,
                       int(getattr(st, "st_birthtime", st.st_ctime)), int(st.st_mtime)))
        db.execute("INSERT INTO pending VALUES(?,?,?)", (sid, root_id, root))
        db.execute("COMMIT")
        launch(job_from_row(db.execute("SELECT * FROM scans WHERE id=?", (sid,)).fetchone()))
    return str(sid)


def resume_scan(sid: int) -> str:
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM scans WHERE id=?", (sid,)).fetchone()
        if not row or row["status"] == "done":
            raise ApiError(400, "Aucun scan incomplet à reprendre.")
        with JOBS_LOCK:
            job = JOBS.get(sid)
        if not job:
            assert_idle(sid)
        if job:                                                  # simple sortie de pause
            job.paused.clear()
            db.execute("UPDATE scans SET status='running', updated=? WHERE id=?", (now(), sid))
        else:
            db.execute("UPDATE scans SET status='queued', message='', updated=? WHERE id=?", (now(), sid))
            launch(job_from_row(row))
    return str(sid)


def stop_scan(sid: int) -> dict:
    """Arrête définitivement le thread du scan ; l'analyse partielle reste reprenable."""
    with JOBS_LOCK:
        job = JOBS.get(sid)
    if job:
        job.cancel.set()
        if job.thread:
            job.thread.join(timeout=15)
            if job.thread.is_alive():
                raise ApiError(504, "Le scan ne répond pas (disque bloqué ?). Il s’arrêtera dès que le disque répondra.")
    with closing(connect()) as db:
        row = db.execute("SELECT status FROM scans WHERE id=?", (sid,)).fetchone()
        if not row:
            raise ApiError(404, "Analyse introuvable")
        if row["status"] == "done":
            raise ApiError(409, "Ce scan est déjà terminé.")
        if row["status"] != "interrupted":                       # scan « fantôme » sans thread
            db.execute("UPDATE scans SET status='interrupted', message=?, updated=? WHERE id=?",
                       ("Arrêté par l’utilisateur.", now(), sid))
    return {"ok": True, "status": "interrupted"}


def pause_scan(sid: int) -> None:
    with closing(connect()) as db:
        n = db.execute("UPDATE scans SET status='paused', updated=? WHERE id=? AND status IN ('running','queued')",
                       (now(), sid)).rowcount
    if not n:
        raise ApiError(409, "Ce scan n’est pas en cours et ne peut pas être mis en pause.")
    with JOBS_LOCK:
        if sid in JOBS:
            JOBS[sid].paused.set()


# ───────────────────────── lecture ─────────────────────────
def scan_meta(sid: int) -> dict | None:
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM scans WHERE id=?", (sid,)).fetchone()
    if not row:
        return None
    meta = public(row)
    with JOBS_LOCK:
        job = JOBS.get(sid)
    if job and meta["status"] in ACTIVE_STATES:
        meta.update(files=job.files, folders=job.folders, bytes=job.bytes, errors=job.errors)
        # Ajouter les statistiques de refresh si disponibles
        if job.refresh and hasattr(job, 'refresh_stats'):
            meta["refresh_stats"] = job.refresh_stats
    meta.update(live_files=meta["files"], live_folders=meta["folders"], live_bytes=meta["bytes"],
                current_path=job.current if job else "")
    return meta


def scan_summary(sid: int) -> dict | None:
    meta = scan_meta(sid)
    if not meta:
        return None
    with JOBS_LOCK:
        job = JOBS.get(sid)
    with closing(connect()) as db:
        stored = db.execute("SELECT stats_json FROM scans WHERE id=?", (sid,)).fetchone()[0]
        if meta["status"] in ACTIVE_STATES and job and not job.refresh:
            stats = job.stats.dump()                              # direct, sans requête
        elif stored:
            stats = json.loads(stored)
        elif meta["status"] == "done":
            stats = recompute(db, sid)                            # invalidé par une suppression
        else:
            stats = {"extensions": [], "owners": [], "months": [], "sizes": []}
    return {**meta, **stats}


def iter_rows(db, sid: int):
    """Lignes dans l'ordre de l'arborescence (parents puis enfants triés par nom), mémoire O(profondeur)."""
    top = db.execute("SELECT id,name,fl,size,ct,mt,real_size FROM entries WHERE sid=? AND parent IS NULL", (sid,)).fetchone()
    if not top:
        return
    root = top[1]
    stack = [([tuple(top)], 0, None, 0)]
    while stack:
        rows, idx, parent_path, depth = stack.pop()
        if idx >= len(rows):
            continue
        stack.append((rows, idx + 1, parent_path, depth))
        id_, name, fl, size, ct, mt, real_size = rows[idx][:7]
        if parent_path is None:
            path, parent = name, None
        else:
            path, parent = join_path(parent_path, name), parent_path
        is_dir = bool(fl & FL_DIR)
        out = row_out((id_, name, fl, size, ct, mt, real_size), path, parent, root)
        out["name"] = name if parent else root
        out.pop("id"), out.pop("kids")
        out["depth"] = depth
        yield out
        if is_dir:
            kids = db.execute("SELECT id,name,fl,size,ct,mt,real_size FROM entries WHERE sid=? AND parent=? "
                              "ORDER BY name COLLATE NOCASE", (sid, id_)).fetchall()
            if kids:
                stack.append((kids, 0, path, depth + 1))


# ───────────────────────── chargement paresseux : dossier, recherche, doublons ─────────────────────────
QUERY_LIMIT = 2000
CHILD_LIMIT = 300
DIR_CACHE: dict[int, tuple[str, dict]] = {}
DIR_LOCK = threading.Lock()
DIRECTIVE = re.compile(r'(^|\s)(-?)([\wÀ-ÿ_-]+):(?:"([^"]+)"|([^\s]+))')
UNITS = {"o": 0, "octet": 0, "octets": 0, "b": 0, "ko": 1, "kb": 1, "mo": 2, "mb": 2, "go": 3, "gb": 3, "to": 4, "tb": 4}
SORT_SQL = {"name": "{a}name COLLATE NOCASE", "size": "{a}size", "type": "rtype({a}fl,{a}name)",
            "owner": "({a}fl&1)", "created": "{a}ct", "modified": "{a}mt"}
DUP_SQL = {"name": "fold(name)", "size": "size", "created": "ct", "modified": "mt",
           "type": "rtype(fl,name)", "owner": "(fl&1)"}


def join_path(parent: str, name: str) -> str:
    return parent + name if parent.endswith(os.sep) else parent + os.sep + name


def register_udfs(db: sqlite3.Connection) -> None:
    def rtype(fl, name):
        if fl & FL_DIR:
            return "dossier"
        return os.path.splitext(name)[1].lower().lstrip(".") or "sans extension"
    db.create_function("rtype", 2, rtype, deterministic=True)
    db.create_function("fold", 1, lambda s: None if s is None else s.lower(), deterministic=True)
    db.create_function("iso", 1, fmt_ts, deterministic=True)


def to_int(value, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


def path_of(db, sid: int, entry_id: int) -> str | None:
    names, cur = [], entry_id
    while cur is not None and len(names) < 1000:
        row = db.execute("SELECT parent,name FROM entries WHERE sid=? AND id=?", (sid, cur)).fetchone()
        if not row:
            return None
        names.append(row[1])
        cur = row[0]
    path = names[-1]
    for name in reversed(names[:-1]):
        path = join_path(path, name)
    return path


def dir_paths(db, sid: int) -> dict:
    """id -> chemin pour tous les dossiers (un dictionnaire par analyse, reconstruit si elle change)."""
    stamp = db.execute("SELECT updated||':'||files FROM scans WHERE id=?", (sid,)).fetchone()[0]
    with DIR_LOCK:
        hit = DIR_CACHE.get(sid)
        if hit and hit[0] == stamp:
            return hit[1]
    paths: dict[int, str] = {}
    for id_, parent, name in db.execute("SELECT id,parent,name FROM entries WHERE sid=? AND fl&2=2 ORDER BY id", (sid,)):
        paths[id_] = name if parent is None else join_path(paths.get(parent, ""), name)
    with DIR_LOCK:
        if len(DIR_CACHE) > 2:
            DIR_CACHE.clear()
        DIR_CACHE[sid] = (stamp, paths)
    return paths


_ANC_CACHE: dict[int, tuple[float, set]] = {}
_ANC_LOCK = threading.Lock()


def pending_ancestors(db, sid: int) -> set:
    """Ids des dossiers ayant encore des descendants à analyser — seulement pour un scan NON actif
    (arrêté/interrompu). Pendant un scan, le calcul serait trop lourd : on s'appuie sur les dossiers en lecture."""
    with JOBS_LOCK:
        if sid in JOBS:
            return set()
    if not db.execute("SELECT 1 FROM pending WHERE sid=? LIMIT 1", (sid,)).fetchone():
        return set()
    with _ANC_LOCK:
        hit = _ANC_CACHE.get(sid)
        if hit and time.monotonic() - hit[0] < 60.0:
            return hit[1]
    found = {r[0] for r in db.execute(
        "WITH RECURSIVE up(id) AS (SELECT e.parent FROM entries e JOIN pending p ON p.sid=e.sid AND p.id=e.id "
        "WHERE e.sid=? AND e.parent IS NOT NULL UNION SELECT e.parent FROM entries e JOIN up ON e.id=up.id "
        "WHERE e.sid=? AND e.parent IS NOT NULL) SELECT id FROM up", (sid, sid))}
    with _ANC_LOCK:
        _ANC_CACHE[sid] = (time.monotonic(), found)
        if len(_ANC_CACHE) > 8:
            _ANC_CACHE.pop(next(iter(_ANC_CACHE)))
    return found


def inflight_paths(sid: int) -> list:
    """Chemins des dossiers en cours de lecture (au plus ~8)."""
    with JOBS_LOCK:
        job = JOBS.get(sid)
    if not job:
        return []
    try:
        return [e[1] for e in list(job.live.values())]
    except RuntimeError:
        return []


def dir_state(entry_id: int, path: str, is_pending: int, has_any: int, anc: set, flying: list) -> dict:
    """État d'un dossier : queued (jamais listé), scanning (lu ou ancêtre d'un dossier lu), partial, done."""
    sep = os.sep
    pre = path if path.endswith(sep) else path + sep
    if any(f == path or f.startswith(pre) for f in flying):
        st = "scanning"
    elif is_pending:
        st = "queued"
    elif entry_id in anc:
        st = "partial"
    else:
        st = "done"
    return {"st": st, "empty": st == "done" and not has_any}


def row_out(r, path: str, parent_path: str | None, root: str, kids: int | None = None, extra: dict | None = None) -> dict:
    id_, name, fl, size, ct, mt = r[:6]
    real_size = r[6] if len(r) > 6 else None
    is_dir = bool(fl & FL_DIR)
    ext = "" if is_dir else os.path.splitext(name)[1].lower().lstrip(".")
    cut = len(root) + (0 if root.endswith(os.sep) else 1)
    relative = "." if parent_path is None else path[cut:]
    result = {"id": id_, "path": path, "relative": relative, "name": name, "parent": parent_path, "size": size,
            "type": ext or ("Dossier" if is_dir else "Sans extension"), "kind": "Dossier" if is_dir else "Fichier",
            "owner": "Système" if fl & FL_SYS else "Utilisateur", "created": fmt_ts(ct), "modified": fmt_ts(mt),
            "depth": 0 if parent_path is None else relative.count(os.sep) + 1, "kids": kids or 0, **(extra or {})}
    
    # Ajouter real_size pour les fichiers si disponible
    if real_size is not None and not is_dir:
        result["real_size"] = real_size
    
    return result


def order_by(keys, default: str, path_expr: str, alias: str = "", extra: dict | None = None) -> str:
    parts = []
    for k in (keys if isinstance(keys, list) else [])[:6]:
        if not isinstance(k, dict):
            continue
        col = path_expr if k.get("key") == "path" else (extra or {}).get(k.get("key")) or SORT_SQL.get(k.get("key"), "").format(a=alias)
        if col:
            parts.append(f"{col} {'DESC' if k.get('dir') == 'desc' else 'ASC'}")
    return ", ".join(parts + [default])


def parse_size(raw) -> int | None:
    m = re.fullmatch(r"\s*([0-9]+(?:[.,][0-9]+)?)\s*(o|octets?|b|ko|kb|mo|mb|go|gb|to|tb)?\s*", str(raw or ""), re.I)
    return None if not m else round(float(m.group(1).replace(",", ".")) * 1024 ** UNITS.get((m.group(2) or "o").lower(), 0))


def number(value):
    try:
        return None if value in (None, "") else float(value)
    except (TypeError, ValueError):
        return None


def build_conditions(data: dict, local: bool = False) -> tuple[str, list]:
    """Traduit recherche + filtres en SQL paramétré (aucun texte utilisateur dans la requête).

    ``local`` : recherche dans le contenu d'un seul dossier — les mots libres portent sur le nom seul.
    """
    conds: list[str] = []
    params: list = []

    def add(sql: str, *values, neg: bool = False) -> None:
        conds.append(f"{'NOT ' if neg else ''}COALESCE(({sql}),0)")
        params.extend(values)

    text_expr = "name" if local else "name||' '||rowpath(parent,name)"
    q = str(data.get("q") or "").strip()
    rest = q
    for m in DIRECTIVE.finditer(q):
        key, value, neg = m.group(3).lower(), m.group(4) or m.group(5), m.group(2) == "-"
        low = value.lower()
        if key in ("ext", "extension"):
            add("fl&2=0 AND rtype(fl,name)=?", low.lstrip("."), neg=neg)
        elif key in ("chemin", "path"):
            add("instr(fold(rowpath(parent,name)),?)>0", low, neg=neg)
        elif key in ("nom", "name"):
            add("instr(fold(name),?)>0", low, neg=neg)
        elif key in ("taille", "size"):
            sm = re.match(r"^(>=|<=|>|<|=)?(.+)$", low)
            size = parse_size(sm.group(2)) if sm else None
            add("0", neg=neg) if size is None else add(f"size {sm.group(1) or '='} ?", size, neg=neg)
        elif key in ("date", "modifie", "modified"):
            add("substr(iso(mt),1,?)=?", len(low), low, neg=neg)
        elif key in ("systeme", "owner"):
            add("(fl&1)=?", 1 if low in ("oui", "true", "system", "systeme", "système") else 0, neg=neg)
        elif key in ("type", "nature", "kind"):
            if low in ("dossier", "folder"):
                add("fl&2=2", neg=neg)
            elif low in ("fichier", "file"):
                add("fl&2=0", neg=neg)
            else:
                add("rtype(fl,name)=?", low, neg=neg)
        else:
            add(f"instr(fold({text_expr}),?)>0", f"{key}:{low}", neg=neg)
        rest = rest.replace(m.group(0), " ", 1)
    for term in re.findall(r'"[^"]+"|\S+', rest):
        add(f"instr(fold({text_expr}),?)>0", term.strip('"').lower())
    low_size, high_size = number(data.get("min")), number(data.get("max"))
    if low_size is not None:
        add("size>=?", low_size)
    if high_size is not None:
        add("size<=?", high_size)
    if data.get("type"):
        add("rtype(fl,name)=?", str(data["type"]).lower())
    if data.get("owner") in ("Système", "Utilisateur"):
        add("(fl&1)=?", 1 if data["owner"] == "Système" else 0)
    if data.get("kind") in ("Dossier", "Fichier"):
        add("fl&2=?", 2 if data["kind"] == "Dossier" else 0)
    if data.get("from"):
        add("COALESCE(substr(iso(mt),1,10),'')>=?", str(data["from"])[:10])
    if data.get("to"):
        add("COALESCE(substr(iso(mt),1,10),'')<=?", str(data["to"])[:10])
    if data.get("hide_system"):
        conds.append("fl&1=0")
    return " AND ".join(conds) or "1", params


def lazy_rowpath(db, sid: int) -> None:
    """Fonction SQL rowpath() : la table id→chemin n'est construite que si une requête en a vraiment besoin."""
    box: dict = {}

    def rowpath(parent, name):
        if parent is None:
            return name
        if "paths" not in box:
            box["paths"] = dir_paths(db, sid)
        return join_path(box["paths"].get(parent, ""), name)
    db.create_function("rowpath", 2, rowpath, deterministic=True)


def compare_plan(db, sid: int, scan, path: str, pid: int) -> dict | None:
    """Comment comparer le dossier ``pid`` à son état précédent (colonne « Évolution »), ou None s'il n'y a rien à comparer.

    L'application ne garde qu'une analyse par dossier racine : les tailles d'avant sont donc conservées à part, dans
    ``baseline`` (rapprochées par identifiant d'élément) — soit au lancement d'une mise à jour rapide (analyse réécrite
    sur place), soit à la fin d'un nouveau scan (voir ``carry_baseline``). Seule une analyse terminée se compare :
    avant, les tailles de dossiers ne sont pas encore calculées.
    """
    if scan["status"] != "done":
        return None
    sid, pid = int(sid), int(pid)
    info = db.execute("SELECT taken,kind FROM baseline_info WHERE sid=?", (sid,)).fetchone()
    if not info or not db.execute("SELECT 1 FROM baseline WHERE sid=? LIMIT 1", (sid,)).fetchone():
        return None
    own = db.execute("SELECT size FROM baseline WHERE sid=? AND id=?", (sid, pid)).fetchone()
    return {"kind": info[1], "since": info[0], "self_prev": own[0] if own else None,
            "expr": f"(SELECT b.size FROM baseline b WHERE b.sid={sid} AND b.id=e.id)"}


def api_children(data: dict) -> dict:
    """Contenu d'un dossier (volet droit) ou sous-dossiers seuls (arborescence, ``dirs_only``).

    Options : ``apply_filters`` applique recherche et filtres au contenu du dossier ; ``with_kids`` False évite
    de compter les enfants de chaque ligne ; ``total`` (déjà connu) évite de recompter pour les pages suivantes.
    """
    sid = parse_sid(data.get("scan_id"))
    hide, dirs_only = bool(data.get("hide_system")), bool(data.get("dirs_only"))
    with_kids = data.get("with_kids", True) is not False
    limit, offset = to_int(data.get("limit"), CHILD_LIMIT, 1, QUERY_LIMIT), to_int(data.get("offset"), 0, 0, 1 << 40)
    with closing(connect()) as db:
        scan = db.execute("SELECT root,status,created FROM scans WHERE id=?", (sid,)).fetchone()
        if not scan:
            raise ApiError(404, "Analyse introuvable")
        root = scan["root"]
        top = db.execute("SELECT id,name,fl,size,ct,mt FROM entries WHERE sid=? AND parent IS NULL", (sid,)).fetchone()
        if not top:
            return {"root": None, "rows": [], "total": 0}
        pid = to_int(data.get("id"), top[0], 0, 1 << 62) if data.get("id") is not None else top[0]
        path = path_of(db, sid, pid)
        if path is None:
            raise ApiError(404, "Dossier introuvable : actualisez l’analyse.")
        plan = compare_plan(db, sid, scan, path, pid) if data.get("compare") and not dirs_only else None
        prev_sql = plan["expr"] if plan else "NULL"
        sys_filter = " AND c.fl&1=0" if hide else ""
        where = "e.sid=? AND e.parent=?" + (" AND e.fl&1=0" if hide else "") + (" AND e.fl&2=2" if dirs_only else "")
        params: list = [sid, pid]
        if data.get("apply_filters"):
            lazy_rowpath(db, sid)
            cond, extra = build_conditions(data, local=True)
            where += f" AND ({cond})"
            params += extra
        known = data.get("total")
        if offset and isinstance(known, int) and not isinstance(known, bool) and known >= 0:
            total = known
        else:
            total = db.execute(f"SELECT COUNT(*) FROM entries e WHERE {where}", params).fetchone()[0]
        order = order_by(data.get("sort"), "e.fl&2 DESC, e.name COLLATE NOCASE, e.id", "e.name COLLATE NOCASE", "e.",
                         {"delta": f"(e.size-COALESCE({prev_sql},0))"} if plan else None)
        if not with_kids:
            kid_sql = "0"
        elif dirs_only:                          # l'arbre veut seulement savoir s'il y a un sous-dossier
            kid_sql = ("(SELECT EXISTS(SELECT 1 FROM entries c WHERE c.sid=e.sid AND c.parent=e.id AND c.fl&2=2"
                       f"{sys_filter}))")
        else:
            kid_sql = ("(CASE WHEN e.fl&2=2 THEN (SELECT COUNT(*) FROM entries c "
                       f"WHERE c.sid=e.sid AND c.parent=e.id{sys_filter}) ELSE 0 END)")
        rows = db.execute(
            f"SELECT e.id,e.name,e.fl,e.size,e.ct,e.mt,{kid_sql},"
            "(CASE WHEN e.fl&2=2 THEN EXISTS(SELECT 1 FROM pending p WHERE p.sid=e.sid AND p.id=e.id) ELSE 0 END),"
            "(CASE WHEN e.fl&2=2 THEN EXISTS(SELECT 1 FROM entries c WHERE c.sid=e.sid AND c.parent=e.id) ELSE 1 END),"
            f"{prev_sql} "
            f"FROM entries e WHERE {where} "
            f"ORDER BY {order} LIMIT ? OFFSET ?", (*params, limit, offset)).fetchall()
        anc, flying = pending_ancestors(db, sid), inflight_paths(sid)
        own = db.execute(
            "SELECT EXISTS(SELECT 1 FROM pending p WHERE p.sid=?1 AND p.id=?2),"
            "EXISTS(SELECT 1 FROM entries c WHERE c.sid=?1 AND c.parent=?2)", (sid, pid)).fetchone()
        top_state = dir_state(top[0], root, db.execute("SELECT EXISTS(SELECT 1 FROM pending WHERE sid=? AND id=?)",
                                                 (sid, top[0])).fetchone()[0], 1, anc, flying)
        root_kids = 0
        if data.get("id") is None:               # seul le premier appel (racine) a besoin de ce compte
            root_kids = db.execute(
                "SELECT COUNT(*) FROM entries WHERE sid=? AND parent=?" + (" AND fl&2=2" if dirs_only else ""),
                (sid, top[0])).fetchone()[0]
        self_size = db.execute("SELECT size FROM entries WHERE sid=? AND id=?", (sid, pid)).fetchone()[0] or 0
        cmp_out = {"kind": plan["kind"], "since": plan["since"], "self_prev": plan["self_prev"]} if plan else None
        return {"root": row_out(top, root, None, root, root_kids, top_state), "id": pid, "path": path, "total": total,
                "cmp": cmp_out,
                "self_size": self_size,           # taille du dossier ouvert : base des barres de proportion
                "self": dir_state(pid, path, own[0], own[1], anc, flying),
                "rows": [row_out(r, join_path(path, r[1]), path, root, r[6],
                                 {**(dir_state(r[0], join_path(path, r[1]), r[7], r[8], anc, flying) if r[2] & FL_DIR else {}),
                                  **({"prev": r[9]} if plan else {})} or None) for r in rows]}


def api_trail(data: dict) -> dict:
    """Chaîne d'ancêtres (racine → dossier) pour déplier l'arborescence jusqu'à un dossier donné."""
    sid, entry = parse_sid(data.get("scan_id")), to_int(data.get("id"), -1, -1, 1 << 62)
    with closing(connect()) as db:
        ids, cur = [], entry
        while cur is not None and len(ids) < 1000:
            row = db.execute("SELECT parent FROM entries WHERE sid=? AND id=?", (sid, cur)).fetchone()
            if not row:
                raise ApiError(404, "Dossier introuvable : actualisez l’analyse.")
            ids.append(cur)
            cur = row[0]
    return {"ids": ids[::-1]}


def api_resolve(data: dict) -> dict:
    """Champ « aller à… » : retrouve dans l'analyse le dossier correspondant à un chemin collé.

    Sans distinction de casse, ``/`` accepté comme ``\\``, guillemets et séparateur final ignorés. Un chemin de
    fichier mène à son dossier. Un chemin hors de l'analyse ou absent de celle-ci donne une erreur 404 explicite.
    """
    sid = parse_sid(data.get("scan_id"))
    raw = str(data.get("path") or "").strip().strip('"').strip()
    if not raw or len(raw) > 4096 or "\0" in raw:
        raise ApiError(400, "Chemin vide ou invalide.")
    if os.sep == "\\":
        raw = raw.replace("/", "\\")
    with closing(connect()) as db:
        scan = db.execute("SELECT root FROM scans WHERE id=?", (sid,)).fetchone()
        if not scan:
            raise ApiError(404, "Analyse introuvable")
        top = db.execute("SELECT id,name FROM entries WHERE sid=? AND parent IS NULL", (sid,)).fetchone()
        if not top:
            raise ApiError(404, "Analyse vide.")
        root = top[1]
        def bare(t: str) -> str:         # sans séparateur final (sauf « C:\\ » ou « / », qui le gardent)
            cut = t.rstrip(os.sep)
            return t if not cut or (len(cut) == 2 and cut[1] == ":") else cut
        want, base = bare(raw), bare(root)
        stem = base.rstrip(os.sep)
        if want.casefold() != base.casefold() and not want.casefold().startswith(stem.casefold() + os.sep):
            raise ApiError(404, "Ce chemin est en dehors de l’analyse chargée (" + root + ").")
        rest = [p for p in want[len(stem):].split(os.sep) if p] if want.casefold() != base.casefold() else []
        cur, last_dir = top[0], top[0]
        for part in rest:
            row = db.execute("SELECT id,fl FROM entries WHERE sid=? AND parent=? AND name=? COLLATE NOCASE LIMIT 1",
                             (sid, cur, part)).fetchone()
            if not row:
                raise ApiError(404, "Dossier introuvable dans l’analyse : " + part)
            if not row[1] & FL_DIR:      # fichier : on ouvre son dossier
                break
            cur = last_dir = row[0]
        return {"id": last_dir, "path": path_of(db, sid, last_dir)}


def dup_scope(data: dict, sid: int) -> tuple[list, list, list]:
    """Clés de regroupement valides + conditions SQL communes (fichiers seulement)."""
    keys = [k for k in dict.fromkeys(data.get("keys") or []) if k in DUP_SQL] or ["name", "size"]
    conds, params = ["sid=?", "parent IS NOT NULL", "fl&2=0"], [sid]
    if data.get("hide_system"):
        conds.append("fl&1=0")
    return keys, conds, params


def api_dupgroups(data: dict) -> dict:
    """Groupes de fichiers en doublon : nom, nombre de copies, tailles, espace gaspillé (filtrables, paginés)."""
    sid = parse_sid(data.get("scan_id"))
    keys, conds, params = dup_scope(data, sid)
    q = str(data.get("q") or "").strip().lower()
    if q:
        conds.append("fold(name) LIKE ? ESCAPE '\\'")
        params.append("%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")
    ext = str(data.get("type") or "").strip().lower().lstrip(".")
    if ext:
        conds.append("rtype(fl,name)=?")
        params.append(ext)
    min_size = to_int(data.get("min_size"), 0, 0, 1 << 62)
    if min_size:
        conds.append("size>=?")
        params.append(min_size)
    min_copies = to_int(data.get("min_copies"), 2, 2, 1_000_000)
    limit, offset = to_int(data.get("limit"), 200, 1, 1000), to_int(data.get("offset"), 0, 0, 1 << 40)
    sort = data.get("sort") if isinstance(data.get("sort"), dict) else {}
    col = {"copies": "n", "wasted": "wasted", "name": "fold(nm)", "size": "smax"}.get(sort.get("key"), "wasted")
    direction = "ASC" if sort.get("dir") == "asc" else "DESC"
    part = ", ".join(DUP_SQL[k] for k in keys)
    where = " AND ".join(conds)
    with closing(connect()) as db:
        if not db.execute("SELECT 1 FROM scans WHERE id=?", (sid,)).fetchone():
            raise ApiError(404, "Analyse introuvable")
        cols = ", ".join(f"{DUP_SQL[k]} AS k{i}" for i, k in enumerate(keys))
        rows = db.execute(
            f"SELECT MIN(name) AS nm, COUNT(*) AS n, MIN(size) AS smin, MAX(size) AS smax, "
            f"SUM(size)-MAX(size) AS wasted, {cols} FROM entries WHERE {where} GROUP BY {part} "
            f"HAVING n>=? ORDER BY {col} {direction}, fold(nm), n DESC LIMIT ? OFFSET ?",
            (*params, min_copies, limit, offset)).fetchall()
        groups_n, wasted, files = db.execute(
            f"SELECT COUNT(*), COALESCE(SUM(w),0), COALESCE(SUM(n),0) FROM (SELECT COUNT(*) AS n, "
            f"SUM(size)-MAX(size) AS w FROM entries WHERE {where} GROUP BY {part} HAVING n>=?)",
            (*params, min_copies)).fetchone()
    return {"keys": keys, "total": groups_n, "wasted": wasted, "files": files,
            "groups": [{"name": r[0], "copies": r[1], "size_min": r[2], "size_max": r[3], "wasted": r[4],
                        "vals": list(r[5:])} for r in rows]}


def api_dupmembers(data: dict) -> dict:
    """Les copies d'un groupe (chemin, nom, taille, dates) pour le comparateur."""
    sid = parse_sid(data.get("scan_id"))
    keys, conds, params = dup_scope(data, sid)
    vals = data.get("vals")
    if not isinstance(vals, list) or len(vals) != len(keys) or not all(
            v is None or (isinstance(v, (int, str)) and not isinstance(v, bool)) for v in vals):
        raise ApiError(400, "Groupe invalide.")
    where = " AND ".join(conds + [f"{DUP_SQL[k]} IS ?" for k in keys])
    with closing(connect()) as db:
        if not db.execute("SELECT 1 FROM scans WHERE id=?", (sid,)).fetchone():
            raise ApiError(404, "Analyse introuvable")
        lazy_rowpath(db, sid)
        args = (*params, *vals)
        total = db.execute(f"SELECT COUNT(*) FROM entries WHERE {where}", args).fetchone()[0]
        rows = db.execute(f"SELECT id,name,size,ct,mt,rowpath(parent,name) FROM entries WHERE {where} "
                          "ORDER BY mt, 6 LIMIT 200", args).fetchall()
    return {"total": total, "rows": [{"id": r[0], "name": r[1], "size": r[2], "created": fmt_ts(r[3]),
                                      "modified": fmt_ts(r[4]), "path": r[5]} for r in rows]}


def api_disk_info(data: dict) -> dict:
    """Informations sur l'espace disque total/libre pour le disque scanné."""
    sid = parse_sid(data.get("scan_id"))
    with closing(connect()) as db:
        scan = db.execute("SELECT root FROM scans WHERE id=?", (sid,)).fetchone()
        if not scan:
            raise ApiError(404, "Analyse introuvable")
        root = scan["root"]
        try:
            usage = shutil.disk_usage(root)
            return {
                "total": usage.total,
                "used": usage.used,
                "free": usage.free,
                "percent": round(usage.used / usage.total * 100, 1) if usage.total > 0 else 0
            }
        except (OSError, ValueError):
            return {"error": "Impossible d'obtenir les informations du disque"}


def api_top(data: dict) -> dict:
    """Classement des plus gros fichiers et dossiers de toute l'analyse (racine exclue), sans navigation."""
    sid = parse_sid(data.get("scan_id"))
    limit = to_int(data.get("limit"), 100, 1, 500)
    kind = data.get("kind")
    cond = {"files": " AND fl&2=0", "dirs": " AND fl&2=2"}.get(kind, "")
    if data.get("hide_system"):
        cond += " AND fl&1=0"
    with closing(connect()) as db:
        scan = db.execute("SELECT root,bytes FROM scans WHERE id=?", (sid,)).fetchone()
        if not scan:
            raise ApiError(404, "Analyse introuvable")
        root, paths = scan["root"], dir_paths(db, sid)
        rows = db.execute(f"SELECT id,name,fl,size,ct,mt,parent FROM entries WHERE sid=? AND parent IS NOT NULL{cond} "
                          "ORDER BY size DESC, id LIMIT ?", (sid, limit)).fetchall()
        out = []
        for r in rows:
            pp = paths.get(r[6], "")
            out.append(row_out(r, join_path(pp, r[1]), pp, root, extra={"parent_id": r[6]}))
        return {"total_bytes": scan["bytes"], "rows": out}


CHANGE_STATUS = {"up": "prev IS NOT NULL AND size>prev", "down": "prev IS NOT NULL AND size<prev", "new": "prev IS NULL"}
CHANGE_SORT = {"delta_desc": "(size-COALESCE(prev,0)) DESC", "delta_asc": "(size-COALESCE(prev,0)) ASC",
               "abs": "ABS(size-COALESCE(prev,0)) DESC", "size": "size DESC",
               "pct": "(CASE WHEN prev>0 THEN 1.0*(size-prev)/prev ELSE 1e18 END) DESC", "path": "rowpath(parent,name) COLLATE NOCASE"}
CHANGE_LIMIT = 200


def api_changes(data: dict) -> dict:
    """Onglet « Changements » : tout ce dont la taille a changé depuis l'analyse précédente, sur l'ensemble du scan.

    Même source que la colonne « Évolution » (table ``baseline``), mais sans navigation dossier par dossier : liste à
    plat filtrable. Paramètres : ``status`` (``up`` grossi · ``down`` rétréci · ``new`` nouveau ; sinon tout ce qui a changé),
    ``what`` (``files`` / ``dirs``), ``min_delta`` (variation minimale en octets), ``q`` (recherche, même langage que
    l'Explorateur), ``sort`` (voir ``CHANGE_SORT``), ``hide_system``, ``limit`` / ``offset``.
    Le résumé (octets gagnés / perdus) ne compte que les **fichiers**, pour ne pas additionner un dossier et son contenu.
    Les éléments supprimés depuis ne sont pas listés : l'application ne garde ni leur nom ni leur chemin.
    """
    sid = parse_sid(data.get("scan_id"))
    limit, offset = to_int(data.get("limit"), CHANGE_LIMIT, 1, 1000), to_int(data.get("offset"), 0, 0, 1 << 40)
    with closing(connect()) as db:
        scan = db.execute("SELECT root,status FROM scans WHERE id=?", (sid,)).fetchone()
        if not scan:
            raise ApiError(404, "Analyse introuvable")
        out = {"available": False, "reason": None, "since": None, "kind": None, "total": 0, "rows": [], "summary": None,
               "limit": limit, "offset": offset}
        if scan["status"] != "done":
            out["reason"] = "running"
            return out
        top = db.execute("SELECT id,size FROM entries WHERE sid=? AND parent IS NULL", (sid,)).fetchone()
        plan = compare_plan(db, sid, scan, "", top[0]) if top else None
        if not plan:
            out["reason"] = "none"
            return out
        out.update(available=True, since=plan["since"], kind=plan["kind"])
        root, prev_expr = scan["root"], plan["expr"]
        lazy_rowpath(db, sid)
        hide = bool(data.get("hide_system"))
        cond, params = build_conditions({"q": data.get("q"), "hide_system": hide})
        cte = (f"WITH c AS (SELECT e.id,e.name,e.fl,e.size,e.ct,e.mt,e.parent,{prev_expr} AS prev "
               f"FROM entries e WHERE e.sid=? AND e.parent IS NOT NULL)")
        base_args = [sid]
        # résumé : fichiers seulement (un dossier reprend déjà ce que contiennent ses fichiers), hors recherche
        # (``skip_summary`` : pages suivantes de la liste, le résumé est déjà connu du client)
        s = None if data.get("skip_summary") else db.execute(
            f"{cte} SELECT "
            "COALESCE(SUM(prev IS NOT NULL AND size>prev),0), COALESCE(SUM(CASE WHEN prev IS NOT NULL AND size>prev THEN size-prev END),0),"
            "COALESCE(SUM(prev IS NOT NULL AND size<prev),0), COALESCE(SUM(CASE WHEN prev IS NOT NULL AND size<prev THEN prev-size END),0),"
            "COALESCE(SUM(prev IS NULL),0), COALESCE(SUM(CASE WHEN prev IS NULL THEN size END),0),"
            "COALESCE(SUM(prev IS NOT NULL AND size=prev),0) "
            f"FROM c WHERE fl&2=0{' AND fl&1=0' if hide else ''}", base_args).fetchone()
        if s:
            dirs_changed = db.execute(
                f"{cte} SELECT COUNT(*) FROM c WHERE fl&2=2 AND (prev IS NULL OR prev<>size){' AND fl&1=0' if hide else ''}",
                base_args).fetchone()[0]
            out["summary"] = {"up": {"count": s[0], "bytes": s[1]}, "down": {"count": s[2], "bytes": s[3]},
                              "new": {"count": s[4], "bytes": s[5]}, "same": s[6], "dirs_changed": dirs_changed,
                              "root_size": top[1] or 0, "root_prev": plan["self_prev"]}
        # liste filtrée
        where = [cond, "(prev IS NULL OR prev<>size)"]
        args: list = [*params]
        if data.get("status") in CHANGE_STATUS:
            where.append(CHANGE_STATUS[data["status"]])
        if data.get("what") in ("files", "dirs"):
            where.append("fl&2=0" if data["what"] == "files" else "fl&2=2")
        min_delta = to_int(data.get("min_delta"), 0, 0, 1 << 62)
        if min_delta:
            where.append("ABS(size-COALESCE(prev,0))>=?")
            args.append(min_delta)
        w = " AND ".join(f"({x})" for x in where)
        out["total"] = db.execute(f"{cte} SELECT COUNT(*) FROM c WHERE {w}", base_args + args).fetchone()[0]
        order = CHANGE_SORT.get(data.get("sort"), CHANGE_SORT["delta_desc"])
        rows = db.execute(f"{cte} SELECT id,name,fl,size,ct,mt,parent,prev FROM c WHERE {w} ORDER BY {order}, id LIMIT ? OFFSET ?",
                          base_args + args + [limit, offset]).fetchall()
        paths = dir_paths(db, sid)
        for r in rows:
            pp = paths.get(r[6], "")
            out["rows"].append(row_out(r, join_path(pp, r[1]), pp, root, extra={"parent_id": r[6], "prev": r[7]}))
        return out


JUNK_NAMES = ("temp", "tmp", "cache", "caches", ".cache", "node_modules")
CLEAN_KEYS = ("big", "old", "empty", "junk")
CLEAN_LIMIT = 200


def api_cleanup(data: dict) -> dict:
    """Onglet « Nettoyage » : préréglages d'éléments à libérer, avec leur nombre et l'espace récupérable.

    ``big`` fichiers volumineux (≥ ``big_size`` octets, 1 Go par défaut) · ``old`` fichiers non modifiés depuis plus de
    ``old_days`` jours (365) · ``empty`` dossiers sans contenu · ``junk`` dossiers temp / cache / node_modules (niveau le
    plus haut seulement, pour ne pas compter deux fois). Les éléments système sont toujours exclus. Sans ``key``, seul le
    résumé est renvoyé ; avec ``key``, les ``CLEAN_LIMIT`` plus gros éléments de ce préréglage s'y ajoutent.
    """
    sid = parse_sid(data.get("scan_id"))
    key = data.get("key")
    big = to_int(data.get("big_size"), 1 << 30, 1, 1 << 62)
    cutoff = time.time() - to_int(data.get("old_days"), 365, 1, 36500) * 86400
    cols = "id,name,fl,size,ct,mt,parent"
    with closing(connect()) as db:
        scan = db.execute("SELECT root FROM scans WHERE id=?", (sid,)).fetchone()
        if not scan:
            raise ApiError(404, "Analyse introuvable")
        root, paths = scan["root"], dir_paths(db, sid)
        simple = {
            "big": ("fl&3=0 AND size>=?", [big], "size DESC, id"),
            "old": ("fl&3=0 AND size>0 AND mt IS NOT NULL AND mt>0 AND mt<?", [cutoff], "size DESC, id"),
            "empty": ("fl&3=2 AND NOT EXISTS (SELECT 1 FROM entries c WHERE c.sid=entries.sid AND c.parent=entries.id) "
                      "AND NOT EXISTS (SELECT 1 FROM pending q WHERE q.sid=entries.sid AND q.id=entries.id)", [], "id"),
        }

        def run(k: str) -> tuple[int, int, list]:
            if k in simple:
                cond, args, order = simple[k]
                base, params = f"FROM entries WHERE sid=? AND parent IS NOT NULL AND {cond}", [sid, *args]
                n, total = db.execute(f"SELECT COUNT(*), COALESCE(SUM(size),0) {base}", params).fetchone()
                rows = db.execute(f"SELECT {cols} {base} ORDER BY {order} LIMIT ?", (*params, CLEAN_LIMIT)).fetchall()
                return n, total, rows
            marks = ",".join("?" * len(JUNK_NAMES))
            found = db.execute(f"SELECT {cols} FROM entries WHERE sid=? AND parent IS NOT NULL AND fl&3=2 "
                               f"AND lower(name) IN ({marks})", (sid, *JUNK_NAMES)).fetchall()
            kept, prefixes = [], []
            for r in sorted(found, key=lambda r: paths.get(r[0], "")):      # un dossier déjà retenu englobe ses descendants
                path = paths.get(r[0], "")
                if any(path.startswith(pre) for pre in prefixes):
                    continue
                prefixes.append(path if path.endswith(os.sep) else path + os.sep)
                kept.append(r)
            kept.sort(key=lambda r: (-r[3], r[0]))
            return len(kept), sum(r[3] for r in kept), kept[:CLEAN_LIMIT]

        summary, chosen = [], None
        for k in CLEAN_KEYS:
            n, total, rows = run(k)
            summary.append({"key": k, "count": n, "size": total})
            if k == key:
                chosen = rows
        out = {"summary": summary, "limit": CLEAN_LIMIT, "key": key if chosen is not None else None, "rows": []}
        for r in chosen or []:
            pp = paths.get(r[6], "")
            out["rows"].append(row_out(r, join_path(pp, r[1]), pp, root, extra={"parent_id": r[6]}))
        return out


def api_smart_cleanup(data: dict) -> dict:
    """Recommandations intelligentes de nettoyage."""
    sid = parse_sid(data.get("scan_id"))
    with closing(connect()) as db:
        scan = db.execute("SELECT root FROM scans WHERE id=?", (sid,)).fetchone()
        if not scan:
            raise ApiError(404, "Analyse introuvable")
        root, paths = scan["root"], dir_paths(db, sid)
        cutoff = time.time() - 180 * 86400
        results = []
        
        # Caches
        marks = ",".join("?" * 5)
        query = f"SELECT id,name,fl,size,ct,mt,parent FROM entries WHERE sid=? AND parent IS NOT NULL AND fl&3=2 AND lower(name) IN ({marks}) AND size >= ?"
        rows = db.execute(query, (sid, "cache", "caches", ".cache", "webcache", "browsercache", 1 << 20)).fetchall()
        kept, prefixes = [], []
        for r in sorted(rows, key=lambda r: paths.get(r[0], "")):
            path = paths.get(r[0], "")
            if any(path.startswith(pre) for pre in prefixes):
                continue
            prefixes.append(path if path.endswith(os.sep) else path + os.sep)
            pp = paths.get(r[6], "")
            kept.append({"id": r[0], "name": r[1], "path": join_path(pp, r[1]), "size": r[3], "modified": fmt_ts(r[5])})
        if kept:
            results.append({"key": "caches", "title": "Caches", "count": len(kept), "size": sum(x["size"] for x in kept), "items": kept[:20]})
        
        # node_modules
        rows = db.execute("SELECT id,name,fl,size,ct,mt,parent FROM entries WHERE sid=? AND parent IS NOT NULL AND fl&3=2 AND lower(name)='node_modules' AND size >= ?", (sid, 1 << 20)).fetchall()
        kept, prefixes = [], []
        for r in sorted(rows, key=lambda r: paths.get(r[0], "")):
            path = paths.get(r[0], "")
            if any(path.startswith(pre) for pre in prefixes):
                continue
            prefixes.append(path if path.endswith(os.sep) else path + os.sep)
            pp = paths.get(r[6], "")
            kept.append({"id": r[0], "name": r[1], "path": join_path(pp, r[1]), "size": r[3], "modified": fmt_ts(r[5])})
        if kept:
            results.append({"key": "node_modules", "title": "Node.js", "count": len(kept), "size": sum(x["size"] for x in kept), "items": kept[:20]})
        
        # Git
        rows = db.execute("SELECT id,name,fl,size,ct,mt,parent FROM entries WHERE sid=? AND parent IS NOT NULL AND fl&3=2 AND lower(name)='.git' AND size >= ?", (sid, 10 << 20)).fetchall()
        kept = []
        for r in rows:
            pp = paths.get(r[6], "")
            kept.append({"id": r[0], "name": r[1], "path": join_path(pp, r[1]), "size": r[3], "modified": fmt_ts(r[5])})
        if kept:
            results.append({"key": "git_repos", "title": "Git (.git)", "count": len(kept), "size": sum(x["size"] for x in kept), "items": kept[:20]})
        
        # Python cache
        rows = db.execute("SELECT id,name,fl,size,ct,mt,parent FROM entries WHERE sid=? AND parent IS NOT NULL AND fl&3=2 AND lower(name)='__pycache__'", (sid,)).fetchall()
        kept = []
        for r in rows:
            pp = paths.get(r[6], "")
            kept.append({"id": r[0], "name": r[1], "path": join_path(pp, r[1]), "size": r[3], "modified": fmt_ts(r[5])})
        if kept:
            results.append({"key": "python_cache", "title": "Python", "count": len(kept), "size": sum(x["size"] for x in kept), "items": kept[:20]})
        
        # Installeurs
        rows = db.execute("SELECT id,name,fl,size,ct,mt,parent FROM entries WHERE sid=? AND parent IS NOT NULL AND fl&3=0 AND size >= ? AND (lower(name) LIKE '%.exe' OR lower(name) LIKE '%.msi') ORDER BY size DESC LIMIT 50", (sid, 100 << 20)).fetchall()
        kept = []
        for r in rows:
            pp = paths.get(r[6], "")
            kept.append({"id": r[0], "name": r[1], "path": join_path(pp, r[1]), "size": r[3], "modified": fmt_ts(r[5])})
        if kept:
            results.append({"key": "installers", "title": "Installeurs 100MB+", "count": len(kept), "size": sum(x["size"] for x in kept), "items": kept[:20]})
        
        # Anciens downloads
        rows = db.execute("SELECT id,name,fl,size,ct,mt,parent FROM entries WHERE sid=? AND parent IS NOT NULL AND fl&3=0 AND size >= ? AND mt IS NOT NULL AND mt > 0 AND mt < ? ORDER BY size DESC LIMIT 50", (sid, 50 << 20, cutoff)).fetchall()
        kept = []
        for r in rows:
            path = paths.get(r[0], "")
            if "download" not in path.lower():
                continue
            pp = paths.get(r[6], "")
            kept.append({"id": r[0], "name": r[1], "path": join_path(pp, r[1]), "size": r[3], "modified": fmt_ts(r[5])})
        if kept:
            results.append({"key": "old_downloads", "title": "Anciens téléchargements 6mo+", "count": len(kept), "size": sum(x["size"] for x in kept), "items": kept[:20]})
        
        # Vidéos temp
        rows = db.execute("SELECT id,name,fl,size,ct,mt,parent FROM entries WHERE sid=? AND parent IS NOT NULL AND fl&3=0 AND size >= ? AND (lower(name) LIKE '%.mp4' OR lower(name) LIKE '%.avi' OR lower(name) LIKE '%.mkv' OR lower(name) LIKE '%.mov') ORDER BY size DESC LIMIT 50", (sid, 10 << 20)).fetchall()
        kept = []
        for r in rows:
            path = paths.get(r[0], "")
            if not any(x in path.lower() for x in ("temp", "tmp", "cache")):
                continue
            pp = paths.get(r[6], "")
            kept.append({"id": r[0], "name": r[1], "path": join_path(pp, r[1]), "size": r[3], "modified": fmt_ts(r[5])})
        if kept:
            results.append({"key": "temp_videos", "title": "Vidéos temporaires", "count": len(kept), "size": sum(x["size"] for x in kept), "items": kept[:20]})
        
        return {"recommendations": results, "total_categories": len(results)}


def api_treemap(data: dict) -> dict:
    """Contenu d'un dossier pour le treemap : enfants directs par taille décroissante (les plus gros seulement).

    Le reste (petits éléments au-delà de ``limit``) est résumé en un total, pour ne pas dessiner des milliers de
    rectangles invisibles. Les éléments de taille nulle ne sont pas dessinés (ils sont seulement comptés).
    """
    sid = parse_sid(data.get("scan_id"))
    limit = to_int(data.get("limit"), 120, 1, 500)
    cond = " AND fl&1=0" if data.get("hide_system") else ""
    with closing(connect()) as db:
        scan = db.execute("SELECT root,status FROM scans WHERE id=?", (sid,)).fetchone()
        if not scan:
            raise ApiError(404, "Analyse introuvable")
        top = db.execute("SELECT id FROM entries WHERE sid=? AND parent IS NULL", (sid,)).fetchone()
        if not top:
            return {"id": None, "rows": [], "trail": [], "status": scan["status"], "self_size": 0,
                    "others": {"count": 0, "size": 0}, "empty": 0}
        pid = to_int(data.get("id"), top[0], 0, 1 << 62) if data.get("id") is not None else top[0]
        me = db.execute("SELECT fl,size FROM entries WHERE sid=? AND id=?", (sid, pid)).fetchone()
        if not me or not me[0] & FL_DIR:
            raise ApiError(404, "Dossier introuvable : actualisez l’analyse.")
        trail, cur = [], pid
        # Optimization #5: Build breadcrumb trail with single recursive CTE query
        trail_rows = db.execute("""
            WITH RECURSIVE ancestors(id, parent, name, depth) AS (
                SELECT id, parent, name, 0 FROM entries WHERE sid=? AND id=?
                UNION ALL
                SELECT e.id, e.parent, e.name, a.depth+1
                FROM entries e JOIN ancestors a ON e.id=a.parent AND e.sid=?
                WHERE a.depth < 1000
            )
            SELECT id, name FROM ancestors ORDER BY depth DESC
        """, (sid, pid, sid)).fetchall()
        trail = [{"id": r[0], "name": r[1]} for r in trail_rows]
        path = path_of(db, sid, pid)
        plan = compare_plan(db, sid, scan, path, pid) if data.get("compare") else None
        prev_sql = plan["expr"].replace("e.id", "entries.id") if plan else "NULL"   # tailles d'avant (couleurs « évolution »)
        rows = db.execute(f"SELECT id,name,fl,size,ct,mt,{prev_sql} FROM entries WHERE sid=? AND parent=? AND size>0{cond} "
                          "ORDER BY size DESC, id LIMIT ?", (sid, pid, limit)).fetchall()
        count, total = db.execute(f"SELECT COUNT(*),COALESCE(SUM(size),0) FROM entries WHERE sid=? AND parent=? "
                                  f"AND size>0{cond}", (sid, pid)).fetchone()
        empty = db.execute(f"SELECT COUNT(*) FROM entries WHERE sid=? AND parent=? AND size<=0{cond}",
                           (sid, pid)).fetchone()[0]
        shown = sum(r[3] for r in rows)
        out = []
        for r in rows:
            is_dir = bool(r[2] & FL_DIR)
            ext = "" if is_dir else os.path.splitext(r[1])[1].lower().lstrip(".")
            out.append({"id": r[0], "name": r[1], "path": join_path(path, r[1]), "size": r[3],
                        "kind": "Dossier" if is_dir else "Fichier",
                        "type": ext or ("Dossier" if is_dir else "Sans extension"),
                        "owner": "Système" if r[2] & FL_SYS else "Utilisateur", "modified": fmt_ts(r[5]),
                        **({"prev": r[6]} if plan else {})})
        cmp_out = {"kind": plan["kind"], "since": plan["since"], "self_prev": plan["self_prev"]} if plan else None
        return {"id": pid, "path": path, "trail": trail, "status": scan["status"], "self_size": me[1] or 0,
                "total": count, "rows": out, "others": {"count": count - len(rows), "size": total - shown},
                "empty": empty, "cmp": cmp_out}


def api_query(data: dict, duplicates: bool = False) -> dict:
    sid = parse_sid(data.get("scan_id"))
    limit = to_int(data.get("limit"), QUERY_LIMIT, 1, QUERY_LIMIT)
    with closing(connect()) as db:
        scan = db.execute("SELECT root FROM scans WHERE id=?", (sid,)).fetchone()
        if not scan:
            raise ApiError(404, "Analyse introuvable")
        root, paths = scan["root"], dir_paths(db, sid)
        db.create_function("rowpath", 2, lambda p, n: n if p is None else join_path(paths.get(p, ""), n),
                           deterministic=True)
        where, params = build_conditions(data)
        order = order_by(data.get("sort"), "fold(rowpath(parent,name))", "fold(rowpath(parent,name))")
        cols = "id,name,fl,size,ct,mt,parent,rowpath(parent,name)"
        if duplicates:
            keys = [k for k in (data.get("keys") or []) if k in DUP_SQL]
            if not keys:
                raise ApiError(400, "Choisissez au moins un critère de doublon.")
            part = ", ".join(DUP_SQL[k] for k in dict.fromkeys(keys))
            source = (f"(SELECT *, COUNT(*) OVER (PARTITION BY {part}) AS dupc FROM entries WHERE sid=? AND parent IS NOT NULL"
                      f"{' AND fl&1=0' if data.get('hide_system') else ''})")
            tail = f"WHERE dupc>1 AND {where}"
            order = f"{part}, {order}"
            args = [sid, *params]
        else:
            source, tail, args = "entries", f"WHERE sid=? AND {where}", [sid, *params]
        rows = db.execute(f"SELECT {cols} FROM {source} {tail} ORDER BY {order} LIMIT ?", (*args, limit)).fetchall()
        total = len(rows) if len(rows) < limit else db.execute(f"SELECT COUNT(*) FROM {source} {tail}", args).fetchone()[0]
        return {"total": total, "limit": limit,
                "rows": [row_out(r, r[7], paths.get(r[6]) if r[6] is not None else None, root) for r in rows]}


# ───────────────────────── suppression sûre ─────────────────────────
# ───────── Doublons par contenu (option) : même taille → hachage du début → hachage complet ─────────
HASH_HEAD = 65536            # octets lus pour l'empreinte « début de fichier »
HASH_CHUNK = 1 << 20
HASH_MAX_GROUPS = 20000      # groupes conservés en mémoire (les plus gaspilleurs)
HASH_JOBS: dict[str, "HashJob"] = {}
HASH_LOCK = threading.Lock()


class HashJob:
    def __init__(self, sid: int):
        self.id = secrets.token_hex(6)
        self.sid = sid
        self.status = "running"        # running | done | cancelled | error
        self.phase = "listing"         # listing | head | full | done
        self.files_total = self.files_done = 0
        self.bytes_total = self.bytes_done = 0
        self.current = ""
        self.errors = 0
        self.message = ""
        self.groups: list[dict] = []
        self.total_groups = self.wasted = self.files = 0
        self.cancel = threading.Event()
        self.started = time.time()
        self.finished: float | None = None

    def public(self) -> dict:
        end = self.finished or time.time()
        return {"job": self.id, "scan_id": self.sid, "status": self.status, "phase": self.phase,
                "files_total": self.files_total, "files_done": self.files_done,
                "bytes_total": self.bytes_total, "bytes_done": self.bytes_done, "current": self.current,
                "errors": self.errors, "message": self.message, "groups": self.total_groups,
                "wasted": self.wasted, "files": self.files, "seconds": round(end - self.started, 1)}


def hash_file(path: str, size: int, limit: int | None, job: HashJob, count_bytes: bool) -> bytes | None:
    """Empreinte de `path` (les `limit` premiers octets, ou tout le fichier). None si illisible, modifié ou annulé."""
    try:
        if os.path.getsize(path) != size:
            return None                       # modifié depuis l'analyse : on ne compare pas des tailles périmées
        h, left = hashlib.blake2b(digest_size=20), size if limit is None else min(size, limit)
        with open(path, "rb", buffering=0) as fh:
            while left > 0:
                if job.cancel.is_set():
                    return None
                block = fh.read(min(HASH_CHUNK, left))
                if not block:
                    return None               # fichier tronqué pendant la lecture
                h.update(block)
                left -= len(block)
                if count_bytes:
                    job.bytes_done += len(block)
        return h.digest()
    except OSError:
        return None


def run_hash_job(job: HashJob, data: dict) -> None:
    try:
        with closing(connect()) as db:
            keys, conds, params = dup_scope({"keys": ["size"], "hide_system": data.get("hide_system")}, job.sid)
            q = str(data.get("q") or "").strip().lower()
            if q:
                conds.append("fold(name) LIKE ? ESCAPE '\\'")
                params.append("%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")
            ext = str(data.get("type") or "").strip().lower().lstrip(".")
            if ext:
                conds.append("rtype(fl,name)=?")
                params.append(ext)
            conds.append("size>=?")
            params.append(max(1, to_int(data.get("min_size"), 1, 0, 1 << 62)))     # les fichiers vides sont tous « identiques »
            where = " AND ".join(conds)
            dirs = dir_paths(db, job.sid)
            rows = db.execute(
                f"SELECT parent,name,size,mt,id FROM entries WHERE {where} AND size IN "
                f"(SELECT size FROM entries WHERE {where} GROUP BY size HAVING COUNT(*)>=2)", (*params, *params)).fetchall()
        by_size: dict[int, list] = {}
        for parent, name, size, mt, id_ in rows:
            if parent in dirs:
                by_size.setdefault(size, []).append((id_, name, join_path(dirs[parent], name), mt))
        # Phase 1 : début de fichier
        job.phase = "head"
        job.files_total = sum(len(v) for v in by_size.values())
        buckets: dict[tuple, list] = {}
        for size, members in by_size.items():
            for m in members:
                if job.cancel.is_set():
                    return finish(job, "cancelled")
                job.current = m[2]
                digest = hash_file(m[2], size, HASH_HEAD, job, False)
                job.files_done += 1
                if digest is None:
                    job.errors += 1
                else:
                    buckets.setdefault((size, digest), []).append(m)
        buckets = {k: v for k, v in buckets.items() if len(v) >= 2}
        # Phase 2 : fichier entier, seulement pour ce qui se ressemble encore et dépasse le début déjà lu
        final: list[tuple[int, list]] = [(k[0], v) for k, v in buckets.items() if k[0] <= HASH_HEAD]
        todo = [(k[0], v) for k, v in buckets.items() if k[0] > HASH_HEAD]
        job.phase, job.files_done = "full", 0
        job.files_total = sum(len(v) for _, v in todo)
        job.bytes_total = sum(size * len(v) for size, v in todo)
        for size, members in todo:
            full: dict[bytes, list] = {}
            for m in members:
                if job.cancel.is_set():
                    return finish(job, "cancelled")
                job.current = m[2]
                digest = hash_file(m[2], size, None, job, True)
                job.files_done += 1
                if digest is None:
                    job.errors += 1
                else:
                    full.setdefault(digest, []).append(m)
            final += [(size, v) for v in full.values() if len(v) >= 2]
        groups = [{"size": size, "copies": len(v), "wasted": size * (len(v) - 1),
                   "name": v[0][1], "members": [{"id": m[0], "name": m[1], "path": m[2], "modified": fmt_ts(m[3])}
                                                for m in sorted(v, key=lambda m: (m[3] or 0, m[2]))]}
                  for size, v in final]
        groups.sort(key=lambda g: (-g["wasted"], g["name"].lower()))
        job.total_groups = len(groups)
        job.wasted = sum(g["wasted"] for g in groups)
        job.files = sum(g["copies"] for g in groups)
        job.groups = groups[:HASH_MAX_GROUPS]
        finish(job, "done")
    except Exception as exc:                                        # noqa: BLE001
        traceback.print_exc()
        job.message = f"{type(exc).__name__} : {str(exc)[:200]}"
        finish(job, "error")


def finish(job: HashJob, status: str) -> None:
    job.status, job.finished, job.current = status, time.time(), ""
    job.phase = "done"


def hash_start(data: dict) -> dict:
    sid = parse_sid(data.get("scan_id"))
    with closing(connect()) as db:
        row = db.execute("SELECT status FROM scans WHERE id=?", (sid,)).fetchone()
    if not row:
        raise ApiError(404, "Analyse introuvable")
    if row[0] in ACTIVE_STATES:
        raise ApiError(409, "Attendez la fin du scan avant de comparer le contenu des fichiers.")
    with HASH_LOCK:
        if any(j.status == "running" for j in HASH_JOBS.values()):
            raise ApiError(409, "Une comparaison de contenu est déjà en cours.")
        for old in sorted((j for j in HASH_JOBS.values() if j.status != "running"), key=lambda j: j.started)[:-1]:
            HASH_JOBS.pop(old.id, None)                             # on ne garde que le dernier résultat
        job = HashJob(sid)
        HASH_JOBS[job.id] = job
    threading.Thread(target=run_hash_job, args=(job, data), daemon=True, name=f"hash-{job.id}").start()
    return job.public()


def hash_job(data: dict) -> HashJob:
    job = HASH_JOBS.get(str(data.get("job") or ""))
    if not job:
        raise ApiError(404, "Comparaison introuvable (elle a peut-être été remplacée).")
    return job


def hash_results(data: dict) -> dict:
    job = hash_job(data)
    limit, offset = to_int(data.get("limit"), 100, 1, 500), to_int(data.get("offset"), 0, 0, 1 << 40)
    return {**job.public(), "truncated": job.total_groups > len(job.groups),
            "rows": job.groups[offset:offset + limit]}


def hash_cancel(data: dict) -> dict:
    job = hash_job(data)
    job.cancel.set()
    return job.public()


def protected_paths() -> set[str]:
    names = ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData", "USERPROFILE", "PUBLIC", "HOME")
    paths = {os.path.normcase(os.path.realpath(os.environ[n])) for n in names if os.environ.get(n)}
    paths.add(os.path.normcase(os.path.realpath(str(HERE))))
    return paths


def to_trash(path: str) -> None:
    if os.environ.get("DISK2FLY_PERMANENT") == "1":
        shutil.rmtree(path) if os.path.isdir(path) and not os.path.islink(path) else os.unlink(path)
        return
    
    # macOS: Use native osascript to move to Trash
    if sys.platform == "darwin":
        try:
            # Escape path for AppleScript
            escaped_path = path.replace('"', '\\"')
            script = f'tell application "Finder" to delete POSIX file "{escaped_path}"'
            subprocess.run(["osascript", "-e", script], check=True, capture_output=True, text=True)
            return
        except subprocess.CalledProcessError as e:
            # Fall through to alternative methods if osascript fails
            pass
    
    # Windows: Use SHFileOperationW
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        fields = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                  ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                  ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]
        attrs = {"_fields_": fields}
        if ctypes.sizeof(ctypes.c_void_p) == 4:
            attrs["_pack_"] = 1
        op = type("SHFILEOPSTRUCTW", (ctypes.Structure,), attrs)(
            None, 3, path + "\0", None, 0x40 | 0x10 | 0x4 | 0x400, False, None, None)   # DELETE + UNDO, sans fenêtre
        code = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
        if code or op.fAnyOperationsAborted:
            raise OSError(f"Envoi à la corbeille refusé (code {code}).")
        return
    
    # Linux: Try gio trash or trash-put
    for tool in (["gio", "trash"], ["trash-put"]):
        if shutil.which(tool[0]):
            subprocess.run(tool + [path], check=True, capture_output=True)
            return
    
    raise OSError("Aucune corbeille disponible (définissez DISK2FLY_PERMANENT=1 pour supprimer définitivement).")


def lookup(db, sid: int, root_id: int, root: str, raw: str):
    path = os.path.normpath(raw)
    norm = os.path.normcase
    if not (norm(path) + os.sep).startswith(norm(root).rstrip(os.sep) + os.sep) or norm(path) == norm(root):
        raise ValueError("Hors de l'analyse (ou racine de l'analyse).")
    current, row = root_id, None
    for part in Path(path[len(root):].lstrip("\\/")).parts:
        found = [r for r in db.execute("SELECT id,name,fl,size,parent FROM entries WHERE sid=? AND parent=? "
                                       "AND name=? COLLATE NOCASE", (sid, current, part))
                 if r[1] == part or os.name == "nt"]
        if not found:
            raise ValueError("Élément absent de l'analyse : actualisez d'abord.")
        row = found[0]
        current = row[0]
    return path, row


def delete_paths(sid: int, paths: list, hide_system: bool = False) -> list[dict]:
    results = []
    with closing(connect()) as db:
        scan = db.execute("SELECT * FROM scans WHERE id=?", (sid,)).fetchone()
        if not scan:
            raise ApiError(404, "Analyse introuvable")
        if scan["status"] != "done":
            raise ApiError(409, "La suppression n’est possible que sur une analyse terminée.")
        root, blocked = scan["root"], protected_paths()
        root_id = db.execute("SELECT id FROM entries WHERE sid=? AND parent IS NULL", (sid,)).fetchone()[0]
        removed_any = False
        covered: list[str] = []
        for raw in sorted({p for p in paths[:5000] if isinstance(p, str)}, key=len):
            try:
                norm_raw = os.path.normcase(os.path.normpath(raw)) + os.sep
                if any(norm_raw.startswith(c) for c in covered):
                    results.append({"path": raw, "ok": True})       # déjà supprimé avec son dossier parent
                    continue
                if not isinstance(raw, str):
                    raise ValueError("Chemin invalide.")
                path, row = lookup(db, sid, root_id, root, raw)
                if row[2] & FL_SYS:
                    raise ValueError("Élément système : suppression interdite.")
                if hide_system and row[2] & FL_DIR and db.execute(
                        """WITH RECURSIVE sub(id) AS (SELECT ? UNION ALL SELECT e.id FROM entries e
                           JOIN sub ON e.parent=sub.id WHERE e.sid=?)
                           SELECT 1 FROM entries WHERE sid=? AND id IN (SELECT id FROM sub) AND fl&1 LIMIT 1""",
                        (row[0], sid, sid)).fetchone():
                    raise ValueError("Ce dossier contient des éléments système masqués : affichez-les avant de supprimer.")
                real = os.path.normcase(os.path.realpath(path))
                if real != os.path.normcase(path) or is_anchor(path) or real in blocked:
                    raise ValueError("Chemin protégé ou lien symbolique : suppression interdite.")
                if os.path.exists(path):
                    to_trash(path)
                counts = db.execute(
                    """WITH RECURSIVE sub(id) AS (SELECT ? UNION ALL SELECT e.id FROM entries e
                       JOIN sub ON e.parent=sub.id WHERE e.sid=?)
                       SELECT COALESCE(SUM(fl&2=0),0), COALESCE(SUM(fl&2=2),0),
                              COALESCE(SUM(CASE WHEN fl&2=0 THEN size END),0)
                       FROM entries WHERE sid=? AND id IN (SELECT id FROM sub)""", (row[0], sid, sid)).fetchone()
                db.execute("BEGIN IMMEDIATE")
                delete_subtree(db, sid, row[0])
                cur, freed = row[4], row[3]
                while cur is not None:                           # remonte les tailles des dossiers parents
                    db.execute("UPDATE entries SET size=MAX(0,size-?) WHERE sid=? AND id=?", (freed, sid, cur))
                    cur = (db.execute("SELECT parent FROM entries WHERE sid=? AND id=?", (sid, cur)).fetchone() or [None])[0]
                db.execute("UPDATE scans SET files=files-?, folders=folders-?, bytes=bytes-?, stats_json=NULL, updated=? "
                           "WHERE id=?", (counts[0], counts[1], counts[2], now(), sid))
                db.execute("COMMIT")
                removed_any = True
                covered.append(os.path.normcase(path) + os.sep)
                results.append({"path": raw, "ok": True})
                # Log successful deletion
                log_operation(db, 'delete', 'file', raw, 1, True, None, sid)
            except (ValueError, OSError, subprocess.CalledProcessError, sqlite3.Error) as exc:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                error_msg = str(exc)[:200]
                results.append({"path": raw, "ok": False, "error": error_msg})
                # Log failed deletion
                log_operation(db, 'delete', 'file', raw, 1, False, error_msg, sid)
        if removed_any:
            shrink(db)
    return results


def open_location(raw: str) -> None:
    path = os.path.abspath(raw)
    with closing(connect()) as db:
        roots = [r[0] for r in db.execute("SELECT DISTINCT root FROM scans")]
    norm = os.path.normcase
    if not any((norm(path) + os.sep).startswith(norm(r).rstrip(os.sep) + os.sep) for r in roots):
        raise ApiError(403, "Chemin hors des analyses enregistrées.")
    if not os.path.exists(path):
        raise ApiError(404, "Élément introuvable")
    if os.name == "nt":
        os.startfile(path) if os.path.isdir(path) else subprocess.Popen(["explorer.exe", "/select,", path])
    elif shutil.which("xdg-open"):
        subprocess.Popen(["xdg-open", path if os.path.isdir(path) else os.path.dirname(path)])


def check_exists(paths: list) -> dict[str, bool]:
    """Vérification légère : l'élément existe-t-il encore sur le disque ? (utilisé par les favoris)."""
    with closing(connect()) as db:
        roots = [r[0] for r in db.execute("SELECT DISTINCT root FROM scans")]
    norm = os.path.normcase
    out: dict[str, bool] = {}
    for raw in paths[:500]:
        if not isinstance(raw, str) or not raw:
            continue
        try:
            path = os.path.abspath(raw)
            in_root = any((norm(path) + os.sep).startswith(norm(r).rstrip(os.sep) + os.sep) for r in roots)
            out[raw] = bool(in_root and os.path.exists(path))
        except (OSError, ValueError):
            out[raw] = False
    return out


def delete_scans(sid_value, completed: bool, exclude_pinned: bool = True) -> dict:
    skipped_pinned = 0
    with closing(connect()) as db:
        if completed:
            if exclude_pinned:
                ids = [r[0] for r in db.execute("SELECT id FROM scans WHERE status='done' AND COALESCE(pinned,0)=0")]
                skipped_pinned = db.execute("SELECT COUNT(*) FROM scans WHERE status='done' AND COALESCE(pinned,0)=1").fetchone()[0]
            else:
                ids = [r[0] for r in db.execute("SELECT id FROM scans WHERE status='done'")]
        elif sid_value:
            sid = parse_sid(sid_value)
            if not db.execute("SELECT 1 FROM scans WHERE id=?", (sid,)).fetchone():
                raise ApiError(404, "Analyse introuvable.")
            ids = [sid]
        else:
            raise ApiError(400, "Choisissez une analyse à supprimer.")
        with JOBS_LOCK:
            live = [JOBS[i] for i in ids if i in JOBS]
        if completed and live:
            raise ApiError(409, "Un scan terminé est en cours de finalisation. Réessayez dans quelques secondes.")
        for job in live:
            job.discard = True
            job.cancel.set()
        for job in live:
            if job.thread:
                job.thread.join(timeout=10)
        if any(j.thread and j.thread.is_alive() for j in live):
            raise ApiError(409, "Le scan s’arrête encore. Réessayez dans quelques secondes.")
        for i in ids:
            delete_scan_rows(db, i)
        shrink(db)
    return {"ok": True, "deleted": len(ids), "skipped_pinned": skipped_pinned, "ids": [str(i) for i in ids]}


# ───────────────────────── HISTORY TRACKER ─────────────────────────
def api_history_snapshot(data: dict) -> dict:
    """Enregistre un snapshot de l'historique pour un dossier donné."""
    root = str(data.get("root", "")).strip()
    if not root or not os.path.exists(root):
        raise ApiError(400, "Chemin de racine invalide")
    
    sid = data.get("scan_id")
    if sid:
        sid = parse_sid(sid)
        with closing(connect()) as db:
            scan = db.execute("SELECT * FROM scans WHERE id=?", (sid,)).fetchone()
            if not scan or scan["status"] != "done":
                raise ApiError(400, "Analyse non terminée ou introuvable")
            
            # Récupérer les informations de l'analyse
            total_size = scan["bytes"]
            file_count = scan["files"]
            
            # Obtenir l'espace libre du disque
            try:
                stat = shutil.disk_usage(root)
                free_space = stat.free
            except OSError:
                free_space = 0
            
            # Préparer les données du snapshot (top 50 dossiers)
            top_folders = []
            rows = db.execute(
                "SELECT id,name,size FROM entries WHERE sid=? AND fl&2=2 AND parent IS NOT NULL "
                "ORDER BY size DESC LIMIT 50", (sid,)).fetchall()
            dirs = dir_paths(db, sid)
            for row in rows:
                if row[0] in dirs:
                    top_folders.append({"path": dirs[row[0]], "name": row[1], "size": row[2]})
            
            snapshot_data = json.dumps({
                "top_folders": top_folders,
                "scan_id": sid,
                "stats": json.loads(scan["stats_json"] or "{}")
            }, ensure_ascii=False)
            
            # Enregistrer dans history
            timestamp = int(time.time())
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "INSERT INTO history (timestamp, root, total_size, free_space, file_count, snapshot_data) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (timestamp, root, total_size, free_space, file_count, snapshot_data))
            db.execute("COMMIT")
            
            return {"ok": True, "timestamp": timestamp}
    else:
        raise ApiError(400, "scan_id requis")


def api_history_get(data: dict) -> dict:
    """Récupère l'historique pour un dossier donné."""
    root = str(data.get("root", "")).strip()
    if not root:
        raise ApiError(400, "Paramètre root requis")
    
    limit = to_int(data.get("limit"), 50, 1, 500)
    
    with closing(connect()) as db:
        rows = db.execute(
            "SELECT id, timestamp, total_size, free_space, file_count, snapshot_data "
            "FROM history WHERE root=? ORDER BY timestamp DESC LIMIT ?",
            (root, limit)).fetchall()
        
        history = []
        for row in rows:
            snapshot = {
                "id": row[0],
                "timestamp": row[1],
                "date": fmt_ts(row[1]),
                "total_size": row[2],
                "free_space": row[3],
                "file_count": row[4]
            }
            if row[5]:
                try:
                    snapshot["data"] = json.loads(row[5])
                except json.JSONDecodeError:
                    snapshot["data"] = {}
            history.append(snapshot)
        
        return {"root": root, "history": history, "count": len(history)}


def api_history_compare(data: dict) -> dict:
    """Compare deux snapshots de l'historique."""
    root = str(data.get("root", "")).strip()
    if not root:
        raise ApiError(400, "Paramètre root requis")
    
    ts1 = to_int(data.get("date1"), 0, 0, 1 << 62)
    ts2 = to_int(data.get("date2"), 0, 0, 1 << 62)
    
    if not ts1 or not ts2:
        raise ApiError(400, "Paramètres date1 et date2 requis")
    
    with closing(connect()) as db:
        snap1 = db.execute(
            "SELECT timestamp, total_size, free_space, file_count, snapshot_data "
            "FROM history WHERE root=? AND timestamp=?", (root, ts1)).fetchone()
        snap2 = db.execute(
            "SELECT timestamp, total_size, free_space, file_count, snapshot_data "
            "FROM history WHERE root=? AND timestamp=?", (root, ts2)).fetchone()
        
        if not snap1 or not snap2:
            raise ApiError(404, "Snapshot introuvable")
        
        # Calculer les différences
        size_diff = snap2[1] - snap1[1]
        free_diff = snap2[2] - snap1[2]
        files_diff = snap2[3] - snap1[3]
        
        # Analyser les dossiers à croissance rapide
        growing_folders = []
        if snap1[4] and snap2[4]:
            try:
                data1 = json.loads(snap1[4])
                data2 = json.loads(snap2[4])
                folders1 = {f["path"]: f["size"] for f in data1.get("top_folders", [])}
                folders2 = {f["path"]: f["size"] for f in data2.get("top_folders", [])}
                
                for path, size2 in folders2.items():
                    size1 = folders1.get(path, 0)
                    if size1 > 0:
                        growth = size2 - size1
                        growth_pct = (growth / size1) * 100 if size1 else 0
                        
                        # Détecter croissance rapide (>10% ou >1GB)
                        time_diff = snap2[0] - snap1[0]
                        days = time_diff / 86400 if time_diff > 0 else 1
                        weekly_growth = (growth_pct / days) * 7
                        
                        if weekly_growth > 10 or growth > 1073741824:
                            growing_folders.append({
                                "path": path,
                                "size_before": size1,
                                "size_after": size2,
                                "growth": growth,
                                "growth_pct": round(growth_pct, 2),
                                "weekly_growth_pct": round(weekly_growth, 2)
                            })
                
                growing_folders.sort(key=lambda x: -x["growth"])
            except (json.JSONDecodeError, KeyError):
                pass
        
        # Alerte espace libre
        try:
            stat = shutil.disk_usage(root)
            free_pct = (stat.free / stat.total) * 100 if stat.total > 0 else 0
            low_space_alert = free_pct < 10
        except OSError:
            low_space_alert = False
            free_pct = 0
        
        return {
            "root": root,
            "date1": fmt_ts(ts1),
            "date2": fmt_ts(ts2),
            "timestamp1": ts1,
            "timestamp2": ts2,
            "size_diff": size_diff,
            "free_diff": free_diff,
            "files_diff": files_diff,
            "growing_folders": growing_folders[:20],
            "low_space_alert": low_space_alert,
            "free_space_pct": round(free_pct, 2)
        }


def api_interrupted_scans() -> dict:
    """Retourne la liste des scans interrompus disponibles pour reprise."""
    with closing(connect()) as db:
        rows = db.execute(
            "SELECT id, root, created, files, folders "
            "FROM scans WHERE status='interrupted' ORDER BY created DESC"
        ).fetchall()
        
        return {
            "scans": [{
                "scan_id": r[0],
                "root": r[1],
                "started": r[2],
                "files": r[3],
                "folders": r[4]
            } for r in rows]
        }


def api_resume_checkpoint(data: dict) -> dict:
    """Reprend un scan interrompu depuis son dernier checkpoint."""
    raw = data.get("scan_id") or data.get("sid")
    if not raw:
        raise ApiError(400, "scan_id requis")
    sid = None
    try:
        sid = int(str(raw))
    except (TypeError, ValueError):
        with closing(connect()) as db:
            row = db.execute("SELECT sid FROM scan_checkpoints WHERE scan_id=? ORDER BY id DESC LIMIT 1", (str(raw),)).fetchone()
            if row:
                sid = row[0]
    if not sid:
        raise ApiError(404, "Analyse introuvable")
    job = resume_scan(sid)
    return {"ok": True, "job": job}


def api_ignore_checkpoint(data: dict) -> dict:
    """Ignore un checkpoint et marque le scan comme abandonné."""
    raw = data.get("scan_id") or data.get("sid")
    if not raw:
        raise ApiError(400, "scan_id requis")
    sid = None
    try:
        sid = int(str(raw))
    except (TypeError, ValueError):
        with closing(connect()) as db:
            row = db.execute("SELECT sid FROM scan_checkpoints WHERE scan_id=? ORDER BY id DESC LIMIT 1", (str(raw),)).fetchone()
            if row:
                sid = row[0]
    if not sid:
        raise ApiError(404, "Analyse introuvable")
    with closing(connect()) as db:
        n = db.execute("UPDATE scans SET status='abandoned', updated=? WHERE id=?", (now(), sid)).rowcount
        if not n:
            raise ApiError(404, "Analyse introuvable")
        db.execute("DELETE FROM scan_checkpoints WHERE sid=?", (sid,))
        db.commit()
    return {"ok": True}


def api_disks() -> dict:
    """Retourne les lecteurs locaux disponibles avec leur espace utilisé/libre."""
    disks = []
    if os.name == "nt":
        import ctypes
        import string
        bitmask = ctypes.windll.kernel32.GetLogicalDrives()
        GetVolumeInformationW = ctypes.windll.kernel32.GetVolumeInformationW
        for letter in string.ascii_uppercase:
            if bitmask & 1:
                drive_path = f"{letter}:\\"
                vol_name = ""
                fs_name = ""
                try:
                    vol_buf = ctypes.create_unicode_buffer(261)
                    fs_buf = ctypes.create_unicode_buffer(261)
                    ok = GetVolumeInformationW(
                        ctypes.c_wchar_p(drive_path), vol_buf, 261, None, None, None, fs_buf, 261
                    )
                    if ok:
                        vol_name = vol_buf.value
                        fs_name = fs_buf.value
                except Exception:
                    pass
                total = used = free = 0
                pct = 0.0
                try:
                    usage = shutil.disk_usage(drive_path)
                    total, used, free = usage.total, usage.used, usage.free
                    pct = round(used / total * 100, 1) if total > 0 else 0.0
                except OSError:
                    pass
                disks.append({
                    "path": drive_path,
                    "letter": f"{letter}:",
                    "label": letter,
                    "name": vol_name or "Disque local",
                    "fstype": fs_name or "—",
                    "total": total,
                    "used": used,
                    "free": free,
                    "percent": pct,
                })
            bitmask >>= 1
    else:
        total = used = free = 0
        pct = 0.0
        try:
            usage = shutil.disk_usage("/")
            total, used, free = usage.total, usage.used, usage.free
            pct = round(used / total * 100, 1) if total > 0 else 0.0
        except OSError:
            pass
        disks.append({
            "path": "/",
            "letter": "/",
            "label": "Root",
            "name": "Système",
            "fstype": "—",
            "total": total,
            "used": used,
            "free": free,
            "percent": pct,
        })
    return {"disks": disks}


def api_pick_folder(initial_dir: str = "") -> dict:
    """Ouvre un sélecteur de dossier natif côté serveur si disponible."""
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return {"unavailable": True}
    root_win = None
    try:
        root_win = tk.Tk()
        root_win.withdraw()
        try:
            root_win.attributes("-topmost", True)
        except Exception:
            pass
        kwargs = {"title": "Disk2Fly — Choisir un dossier à analyser"}
        if initial_dir and os.path.isdir(initial_dir):
            kwargs["initialdir"] = initial_dir
        chosen = filedialog.askdirectory(**kwargs)
        if not chosen:
            return {"cancelled": True}
        return {"path": os.path.normpath(chosen)}
    except Exception:
        return {"unavailable": True}
    finally:
        if root_win is not None:
            try:
                root_win.destroy()
            except Exception:
                pass


def api_heatmap(data: dict) -> dict:
    """Statistiques d'ancienneté et enfants pondérés par âge pour la vue Heatmap."""
    sid = parse_sid(data.get("scan_id"))
    min_age = to_int(data.get("min_age"), 0, 0, 36500)
    min_size = to_int(data.get("min_size"), 0, 0, 1 << 62)
    hide = bool(data.get("hide_system"))
    limit = to_int(data.get("limit"), 120, 1, 500)
    now_ts = int(time.time())
    cutoff_age = now_ts - min_age * 86400 if min_age > 0 else None

    with closing(connect()) as db:
        scan = db.execute("SELECT root,status FROM scans WHERE id=?", (sid,)).fetchone()
        if not scan:
            raise ApiError(404, "Analyse introuvable")
        top = db.execute("SELECT id FROM entries WHERE sid=? AND parent IS NULL", (sid,)).fetchone()
        if not top:
            return {"id": None, "trail": [], "categories": [], "total": {"count": 0, "size": 0}, "rows": [], "self_size": 0}
        pid = to_int(data.get("id"), top[0], 0, 1 << 62) if data.get("id") is not None else top[0]
        me = db.execute("SELECT fl,size FROM entries WHERE sid=? AND id=?", (sid, pid)).fetchone()
        if not me or not me[0] & FL_DIR:
            raise ApiError(404, "Dossier introuvable : actualisez l’analyse.")
        trail, cur = [], pid
        # Optimization #5: Build breadcrumb trail with single recursive CTE query
        trail_rows = db.execute("""
            WITH RECURSIVE ancestors(id, parent, name, depth) AS (
                SELECT id, parent, name, 0 FROM entries WHERE sid=? AND id=?
                UNION ALL
                SELECT e.id, e.parent, e.name, a.depth+1
                FROM entries e JOIN ancestors a ON e.id=a.parent AND e.sid=?
                WHERE a.depth < 1000
            )
            SELECT id, name FROM ancestors ORDER BY depth DESC
        """, (sid, pid, sid)).fetchall()
        trail = [{"id": r[0], "name": r[1]} for r in trail_rows]
            row = db.execute("SELECT parent,name FROM entries WHERE sid=? AND id=?", (sid, cur)).fetchone()
            if not row:
                raise ApiError(404, "Dossier introuvable : actualisez l’analyse.")
            trail.append({"id": cur, "name": row[1]})
            cur = row[0]
        trail.reverse()

        fconds = ["sid=?", "parent IS NOT NULL", "fl&2=0", "size>0"]
        fparams: list = [sid]
        if hide:
            fconds.append("fl&1=0")
        if min_size > 0:
            fconds.append("size>=?")
            fparams.append(min_size)
        if cutoff_age is not None:
            fconds.append("mt IS NOT NULL AND mt>0 AND mt<=?")
            fparams.append(cutoff_age)
        fwhere = " AND ".join(fconds)

        t30 = now_ts - 30 * 86400
        t180 = now_ts - 180 * 86400
        t365 = now_ts - 365 * 86400
        t730 = now_ts - 730 * 86400
        row = db.execute(
            f"SELECT COUNT(*), COALESCE(SUM(size),0),"
            f"SUM(CASE WHEN COALESCE(mt,{now_ts})>? THEN 1 ELSE 0 END), COALESCE(SUM(CASE WHEN COALESCE(mt,{now_ts})>? THEN size ELSE 0 END),0),"
            f"SUM(CASE WHEN mt<=? AND mt>? THEN 1 ELSE 0 END), COALESCE(SUM(CASE WHEN mt<=? AND mt>? THEN size ELSE 0 END),0),"
            f"SUM(CASE WHEN mt<=? AND mt>? THEN 1 ELSE 0 END), COALESCE(SUM(CASE WHEN mt<=? AND mt>? THEN size ELSE 0 END),0),"
            f"SUM(CASE WHEN mt<=? AND mt>? THEN 1 ELSE 0 END), COALESCE(SUM(CASE WHEN mt<=? AND mt>? THEN size ELSE 0 END),0),"
            f"SUM(CASE WHEN mt IS NOT NULL AND mt<=? THEN 1 ELSE 0 END), COALESCE(SUM(CASE WHEN mt IS NOT NULL AND mt<=? THEN size ELSE 0 END),0) "
            f"FROM entries WHERE {fwhere}",
            (t30, t30, t30, t180, t30, t180, t180, t365, t180, t365, t365, t730, t365, t730, t730, t730, *fparams),
        ).fetchone()

        categories = [
            {"key": "recent", "label": "< 1 mois", "color": "#2f9d6a", "count": row[2] or 0, "size": row[3] or 0},
            {"key": "moderate", "label": "1 – 6 mois", "color": "#c5a017", "count": row[4] or 0, "size": row[5] or 0},
            {"key": "old", "label": "6 – 12 mois", "color": "#d9731f", "count": row[6] or 0, "size": row[7] or 0},
            {"key": "very_old", "label": "1 – 2 ans", "color": "#d14949", "count": row[8] or 0, "size": row[9] or 0},
            {"key": "ancient", "label": "> 2 ans", "color": "#8b2252", "count": row[10] or 0, "size": row[11] or 0},
        ]

        ccond = " AND fl&1=0" if hide else ""
        children = db.execute(
            f"SELECT id,name,fl,size,mt FROM entries WHERE sid=? AND parent=? AND size>0{ccond} ORDER BY size DESC, id LIMIT ?",
            (sid, pid, limit),
        ).fetchall()

        out_rows = []
        for cid, cname, cfl, csize, cmt in children:
            is_dir = bool(cfl & FL_DIR)
            if is_dir:
                sub = db.execute(
                    f"""WITH RECURSIVE sub(id) AS (
                          SELECT ? UNION ALL
                          SELECT e.id FROM entries e JOIN sub ON e.parent=sub.id WHERE e.sid=?
                        )
                        SELECT COALESCE(SUM(CASE WHEN e.mt IS NOT NULL AND e.mt>0 THEN (? - e.mt)/86400.0 * e.size ELSE 0 END), 0),
                               COALESCE(SUM(CASE WHEN e.mt IS NOT NULL AND e.mt>0 THEN e.size ELSE 0 END), 0),
                               COUNT(*),
                               COALESCE(SUM(e.size), 0)
                        FROM entries e WHERE e.sid=? AND e.id IN (SELECT id FROM sub) AND e.fl&2=0 AND e.size>0
                        {"AND e.fl&1=0" if hide else ""}
                        {"AND e.size>=?" if min_size > 0 else ""}
                        {"AND e.mt IS NOT NULL AND e.mt>0 AND e.mt<=?" if cutoff_age is not None else ""}""",
                    tuple(x for x in (cid, sid, now_ts, sid, min_size if min_size > 0 else None, cutoff_age) if x is not None),
                ).fetchone()
                matched_size = sub[3] or 0
                if (min_size > 0 or cutoff_age is not None) and matched_size == 0:
                    continue
                age_days = round((sub[0] / sub[1])) if sub[1] > 0 else 0
                eff_size = matched_size if (min_size > 0 or cutoff_age is not None) else csize
            else:
                if min_size > 0 and csize < min_size:
                    continue
                age_days = max(0, round((now_ts - cmt) / 86400)) if cmt and cmt > 0 else 0
                if cutoff_age is not None and (not cmt or cmt > cutoff_age):
                    continue
                eff_size = csize
            out_rows.append({
                "id": cid,
                "name": cname,
                "kind": "Dossier" if is_dir else "Fichier",
                "size": eff_size,
                "modified": fmt_ts(cmt),
                "age_days": age_days,
            })
        out_rows.sort(key=lambda r: (-r["size"], r["id"]))
        return {
            "id": pid,
            "path": path_of(db, sid, pid),
            "trail": trail,
            "status": scan["status"],
            "self_size": sum(r["size"] for r in out_rows),
            "total": {"count": row[0] or 0, "size": row[1] or 0},
            "categories": categories,
            "rows": out_rows,
        }


def api_export_scan(scan_id: int) -> dict:
    """Exporte un scan en format CSV/JSON."""
    with closing(connect()) as db:
        scan = db.execute("SELECT * FROM scans WHERE id=?", (scan_id,)).fetchone()
        if not scan:
            raise ApiError(404, "Scan introuvable")
        
        # Compter le nombre total d'entrées
        total_entries = db.execute("""
            SELECT COUNT(*) FROM entries
            WHERE sid=? AND parent IS NOT NULL
        """, (scan_id,)).fetchone()[0]
        
        paths = dir_paths(db, scan_id)
        entries = db.execute("""
            SELECT name, size, fl, mt, ct, parent
            FROM entries
            WHERE sid=? AND parent IS NOT NULL
            ORDER BY size DESC
            LIMIT 25000
        """, (scan_id,)).fetchall()
        
        exported_count = len(entries)
        truncated = exported_count < total_entries
        
        return {
            "scan": {
                "id": scan["id"],
                "root": scan["root"],
                "created": scan["created"],
                "files": scan["files"],
                "folders": scan["folders"],
                "bytes": scan["bytes"],
                "status": scan["status"],
            },
            "entries": [
                {
                    "name": e[0],
                    "path": join_path(paths.get(e[5], scan["root"]), e[0]),
                    "size": e[1],
                    "is_dir": bool(e[2] & 2),
                    "owner": "Système" if e[2] & 1 else "Utilisateur",
                    "modified": fmt_ts(e[3]),
                    "created": fmt_ts(e[4]),
                }
                for e in entries
            ],
            "truncated": truncated,
            "total_entries": total_entries,
            "exported_entries": exported_count,
        }


def api_compare_scans(scan_id_1: int, scan_id_2: int) -> dict:
    """Compare deux scans et retourne les différences."""
    with closing(connect()) as db:
        # Récupérer les deux scans
        scan1 = db.execute("SELECT * FROM scans WHERE id=?", (scan_id_1,)).fetchone()
        scan2 = db.execute("SELECT * FROM scans WHERE id=?", (scan_id_2,)).fetchone()
        
        if not scan1 or not scan2:
            raise ApiError(404, "Un ou plusieurs scans introuvables")
        
        # Vérifier si les racines sont différentes
        different_roots = scan1["root"] != scan2["root"]
        warnings = []
        
        if different_roots:
            warnings.append({
                "type": "different_roots",
                "message": f"Les deux analyses comparent des racines différentes : {scan1['root']} vs {scan2['root']}"
            })
        
        # Calculer les différences
        diff = {
            "scan1": {
                "id": scan1["id"],
                "root": scan1["root"],
                "date": scan1["created"],
                "files": scan1["files"],
                "folders": scan1["folders"],
                "bytes": scan1["bytes"]
            },
            "scan2": {
                "id": scan2["id"],
                "root": scan2["root"],
                "date": scan2["created"],
                "files": scan2["files"],
                "folders": scan2["folders"],
                "bytes": scan2["bytes"]
            },
            "differences": {
                "files_diff": scan2["files"] - scan1["files"],
                "folders_diff": scan2["folders"] - scan1["folders"],
                "bytes_diff": scan2["bytes"] - scan1["bytes"],
                "files_percent": ((scan2["files"] - scan1["files"]) / scan1["files"] * 100) if scan1["files"] > 0 else 0,
                "bytes_percent": ((scan2["bytes"] - scan1["bytes"]) / scan1["bytes"] * 100) if scan1["bytes"] > 0 else 0
            },
            "warnings": warnings
        }
        
        # Si même racine, calculer top folders ajoutés et grossis
        if not different_roots:
            # Dossiers ajoutés (présents dans scan2 mais pas scan1)
            added_folders = db.execute("""
                SELECT e2.name, e2.size
                FROM entries e2
                WHERE e2.sid=? AND e2.fl & 2 = 2
                AND NOT EXISTS (
                    SELECT 1 FROM entries e1 
                    WHERE e1.sid=? AND e1.name=e2.name AND e1.parent=e2.parent
                )
                ORDER BY e2.size DESC
                LIMIT 10
            """, (scan_id_2, scan_id_1)).fetchall()
            
            # Dossiers avec croissance significative
            grown_folders = db.execute("""
                SELECT e1.name, e1.size as old_size, e2.size as new_size,
                       (e2.size - e1.size) as growth
                FROM entries e1
                JOIN entries e2 ON e1.name=e2.name AND e1.parent=e2.parent
                WHERE e1.sid=? AND e2.sid=?
                AND e1.fl & 2 = 2 AND e2.fl & 2 = 2
                AND e2.size > e1.size
                ORDER BY growth DESC
                LIMIT 10
            """, (scan_id_1, scan_id_2)).fetchall()
            
            diff["top_folders"] = {
                "added": [{"name": f[0], "size": f[1]} for f in added_folders],
                "grown": [{"name": f[0], "old_size": f[1], "new_size": f[2], "growth": f[3]} 
                         for f in grown_folders]
            }
        
        return diff


def api_cleanup_old_scans() -> dict:
    """Nettoie les scans non épinglés dont la date de nettoyage automatique est dépassée."""
    with closing(connect()) as db:
        current_time = now()
        
        # Trouver les scans à nettoyer
        old_scans = db.execute("""
            SELECT id, root 
            FROM scans 
            WHERE pinned=0 
            AND saved=1 
            AND auto_cleanup_date IS NOT NULL 
            AND auto_cleanup_date < ?
            AND status='done'
        """, (current_time,)).fetchall()
        
        deleted_ids = []
        for scan_id, root in old_scans:
            try:
                delete_scan_rows(db, scan_id)
                deleted_ids.append(scan_id)
            except Exception as e:
                print(f"[Disk2Fly] Erreur nettoyage scan {scan_id}: {e}")
        
        return {
            "deleted": len(deleted_ids),
            "ids": deleted_ids,
            "message": f"{len(deleted_ids)} scan(s) nettoyé(s) automatiquement"
        }


# ───────────────────────── HTTP ─────────────────────────
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
       "font-src 'self' data: https://fonts.gstatic.com; "
       "img-src 'self' data: blob:; "
       "connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
BOOT = ('<script>(()=>{const t=%s,f=window.fetch;window.fetch=(u,o={})=>{const h=new Headers(o.headers||{});'
        'h.set("X-Disk2Fly-Token",t);if(typeof o.body==="string"&&!h.has("Content-Type"))h.set("Content-Type","application/json");'
        'return f(u,{...o,headers:h})}})()</script>')

# Optimization #4: Module-level cache for index.html
_index_html_cache = None
_index_html_etag = None


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # Optimization #3: Enable connection reuse
    
    def log_message(self, *_args):
        pass

    # --- en-têtes communs et filtrage
    def common_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")

    def guard(self, post: bool):
        if self.headers.get("Host", "") not in ALLOWED_HOSTS:
            raise ApiError(403, "Hôte refusé.")
        origin = self.headers.get("Origin")
        if origin and origin.removeprefix("http://") not in ALLOWED_HOSTS:
            raise ApiError(403, "Origine refusée.")
        if self.path.startswith("/api/"):
            if not hmac.compare_digest(self.headers.get("X-Disk2Fly-Token", ""), TOKEN):
                raise ApiError(403, "Jeton invalide : rechargez la page.")
            if post and self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                raise ApiError(415, "Content-Type application/json requis.")

    def read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise ApiError(400, "Content-Length invalide.") from None
        if length < 0 or length > MAX_BODY:
            raise ApiError(413, "Requête trop volumineuse.")
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ApiError(400, "JSON invalide.") from None
        if not isinstance(data, dict):
            raise ApiError(400, "Objet JSON attendu.")
        return data

    def send_json(self, payload, status=200):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        gz = len(data) > 32768 and "gzip" in self.headers.get("Accept-Encoding", "").lower()
        if gz:
            data = gzip.compress(data, compresslevel=3)
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            if gz:
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(data)))
            self.common_headers()
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionError, TimeoutError):
            pass

    def dispatch(self, post: bool):
        try:
            self.guard(post)
            route = self.path.split("?", 1)[0]
            (self.route_post if post else self.route_get)(route)
        except ApiError as exc:
            self.send_json({"error": exc.message}, exc.status)
        except (BrokenPipeError, ConnectionError, TimeoutError):
            pass
        except Exception:                                        # noqa: BLE001
            traceback.print_exc()
            exc = sys.exc_info()[1]
            self.send_json({"error": f"Erreur interne du serveur ({type(exc).__name__} : {str(exc)[:200]})."}, 500)

    def do_GET(self):
        self.dispatch(False)

    def do_POST(self):
        self.dispatch(True)

    # --- routes
    def route_get(self, route: str):
        if route == "/":
            # Optimization #4: Cache index.html, support ETag, gzip compression
            global _index_html_cache, _index_html_etag
            
            # Read and cache on first request
            if _index_html_cache is None:
                html = (HERE / "index.html").read_text(encoding="utf-8")
                _index_html_cache = html
                _index_html_etag = hashlib.sha256(html.encode()).hexdigest()[:16]
            
            # Check ETag for conditional request (304 Not Modified)
            client_etag = self.headers.get("If-None-Match", "").strip('"')
            if client_etag == _index_html_etag:
                self.send_response(304)
                self.send_header("ETag", f'"{_index_html_etag}"')
                self.send_header("Cache-Control", "private, max-age=3600")
                self.end_headers()
                return
            
            # Inject token (must be dynamic per session)
            data = _index_html_cache.replace("</head>", BOOT % json.dumps(TOKEN) + "</head>", 1).encode("utf-8")
            
            # Compress if accepted
            accept_encoding = self.headers.get("Accept-Encoding", "").lower()
            if "gzip" in accept_encoding:
                compressed = gzip.compress(data, compresslevel=6)
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Content-Length", str(len(compressed)))
                self.send_header("ETag", f'"{_index_html_etag}"')
                self.send_header("Cache-Control", "private, max-age=3600")
                self.send_header("Content-Security-Policy", CSP)
                self.send_header("X-Frame-Options", "DENY")
                self.end_headers()
                self.wfile.write(compressed)
            else:
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("ETag", f'"{_index_html_etag}"')
                self.send_header("Cache-Control", "private, max-age=3600")
                self.send_header("Content-Security-Policy", CSP)
                self.send_header("X-Frame-Options", "DENY")
                self.end_headers()
                self.wfile.write(data)
        elif route == "/favicon.ico":
            self.send_response(204)                              # pas d'icône : réponse vide, plus de 404 dans la console
            self.send_header("Content-Length", "0")
            self.common_headers()
            self.end_headers()
        elif route == "/api/state":
            with closing(connect()) as db:
                row = db.execute("SELECT * FROM scans ORDER BY created DESC, id DESC LIMIT 1").fetchone()
            self.send_json(public(row) if row else {})
        elif route == "/api/scans":
            with closing(connect()) as db:
                rows = db.execute("SELECT id,root,status,files,folders,bytes,created,updated,mode,pinned,notes,auto_cleanup_date FROM scans "
                                  "ORDER BY created DESC LIMIT 100").fetchall()
            self.send_json([public(r) for r in rows])
        elif route.startswith("/api/job/"):
            job = scan_meta(parse_sid(route.rsplit("/", 1)[-1]))
            self.send_json(job or {"error": "Analyse introuvable"}, 200 if job else 404)
        elif route.startswith("/api/summary/"):
            summary = scan_summary(parse_sid(route.rsplit("/", 1)[-1]))
            self.send_json(summary or {"error": "Analyse introuvable"}, 200 if summary else 404)
        elif route == "/api/translations":
            translations_path = HERE / "static" / "translations.json"
            if translations_path.exists():
                translations = json.loads(translations_path.read_text(encoding="utf-8"))
                self.send_json(translations)
            else:
                self.send_json({"error": "Fichier de traductions introuvable"}, 404)
        elif route == "/api/disks":
            self.send_json(api_disks())
        elif route == "/api/operations/log":
            # Return operations log from database
            with closing(connect()) as db:
                rows = db.execute("""
                    SELECT id, timestamp, operation, target_type, target_path, 
                           target_count, success, error, scan_id
                    FROM operations
                    ORDER BY timestamp DESC
                    LIMIT 500
                """).fetchall()
                operations = [{
                    "id": r[0],
                    "timestamp": r[1],
                    "operation": r[2],
                    "target_type": r[3],
                    "target_path": r[4],
                    "target_count": r[5],
                    "success": bool(r[6]),
                    "error": r[7],
                    "scan_id": r[8]
                } for r in rows]
                self.send_json({"operations": operations, "read_only": False})
        elif route.endswith(".js"):
            js_path = (HERE / route.lstrip("/")).resolve()
            # Security: Prevent directory traversal
            if not str(js_path).startswith(str(HERE.resolve())):
                raise ApiError(403, "Accès refusé")
            if js_path.exists() and js_path.is_file():
                content = js_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/javascript; charset=utf-8")
                self.send_header("Content-Length", str(len(content)))
                self.common_headers()
                self.end_headers()
                self.wfile.write(content)
            else:
                raise ApiError(404, "Fichier JavaScript introuvable")
        else:
            raise ApiError(404, "Route inconnue")

    def scan_root(self, data: dict) -> str:
        raw = str(data.get("path", "")).strip()
        root = Path(raw).expanduser()
        if not raw or not root.is_dir():
            raise ApiError(400, "Le chemin doit désigner un dossier ou lecteur accessible.")
        return str(root.resolve())

    def route_post(self, route: str):
        data = self.read_json()
        if route in ("/api/scan", "/api/refresh"):
            job = start_scan(self.scan_root(data), route == "/api/refresh", data.get("exclusions", {}))
            self.send_json({"job": job})
        elif route == "/api/resume":
            self.send_json({"job": resume_scan(parse_sid(data.get("scan_id")))})
        elif route == "/api/pause":
            pause_scan(parse_sid(data.get("scan_id")))
            self.send_json({"ok": True, "status": "paused"})
        elif route == "/api/stop":
            self.send_json(stop_scan(parse_sid(data.get("scan_id"))))
        elif route == "/api/scans/delete":
            self.send_json(delete_scans(data.get("scan_id"), bool(data.get("completed"))))
        elif route == "/api/results":
            self.stream_results(parse_sid(data.get("scan_id")))
        elif route == "/api/children":
            self.send_json(api_children(data))
        elif route == "/api/trail":
            self.send_json(api_trail(data))
        elif route == "/api/cleanup":
            self.send_json(api_cleanup(data))
        elif route == "/api/smart_cleanup":
            self.send_json(api_smart_cleanup(data))
        elif route == "/api/resolve":
            self.send_json(api_resolve(data))
        elif route == "/api/top":
            self.send_json(api_top(data))
        elif route == "/api/disk_info":
            self.send_json(api_disk_info(data))
        elif route == "/api/treemap":
            self.send_json(api_treemap(data))
        elif route == "/api/changes":
            self.send_json(api_changes(data))
        elif route == "/api/query":
            self.send_json(api_query(data))
        elif route == "/api/duplicates":
            self.send_json(api_query(data, duplicates=True))
        elif route == "/api/dupgroups":
            self.send_json(api_dupgroups(data))
        elif route == "/api/dupmembers":
            self.send_json(api_dupmembers(data))
        elif route == "/api/dupcontent/start":
            self.send_json(hash_start(data))
        elif route == "/api/dupcontent/status":
            self.send_json(hash_job(data).public())
        elif route == "/api/dupcontent/results":
            self.send_json(hash_results(data))
        elif route == "/api/dupcontent/cancel":
            self.send_json(hash_cancel(data))
        elif route == "/api/scan/interrupted":
            self.send_json(api_interrupted_scans())
        elif route == "/api/scan/resume_checkpoint":
            self.send_json(api_resume_checkpoint(data))
        elif route == "/api/scan/ignore_checkpoint":
            self.send_json(api_ignore_checkpoint(data))
        elif route == "/api/disks":
            self.send_json(api_disks())
        elif route == "/api/pick_folder":
            self.send_json(api_pick_folder(str(data.get("initial_dir") or "")))
        elif route == "/api/heatmap":
            self.send_json(api_heatmap(data))
        elif route == "/api/operations/log":
            # Return operations log (POST route)
            self.send_json({"operations": [], "read_only": True})
        elif route == "/api/history/snapshot":
            self.send_json(api_history_snapshot(data))
        elif route == "/api/history":
            self.send_json(api_history_get(data))
        elif route == "/api/history/compare":
            self.send_json(api_history_compare(data))
        elif route == "/api/open":
            open_location(str(data.get("path", "")))
            self.send_json({"ok": True})
        elif route == "/api/exists":
            paths = data.get("paths")
            if not isinstance(paths, list):
                raise ApiError(400, "Liste de chemins attendue.")
            self.send_json({"results": check_exists(paths)})
        elif route == "/api/delete":
            paths = data.get("paths")
            if not isinstance(paths, list) or not paths:
                raise ApiError(400, "Aucun élément sélectionné.")
            self.send_json({"results": delete_paths(parse_sid(data.get("scan_id")), paths, bool(data.get("hide_system")))})
        elif route == "/api/delete-scan":
            # Alias for /api/scans/delete (single scan) - used by corrections.js
            scan_id = data.get("scan_id") or data.get("scanId")
            if not scan_id:
                raise ApiError(400, "scan_id requis")
            result = delete_scans(scan_id, False)
            self.send_json({"success": True, "message": "Analyse supprimée", **result})
        elif route == "/api/clean-scans":
            # Alias for /api/scans/delete (all completed) - used by corrections.js
            result = delete_scans(None, True)
            self.send_json({"success": True, "deleted": result.get("deleted", 0), **result})
        elif route == "/api/open-folder":
            # Alias for /api/open - used by corrections.js
            path = str(data.get("path", "")).strip()
            if not path:
                raise ApiError(400, "Chemin requis")
            open_location(path)
            self.send_json({"success": True, "message": "Dossier ouvert"})
        elif route == "/api/scan/pin":
            # Épingler/désépingler un scan
            scan_id = parse_sid(data.get("scan_id") or data.get("scanId"))
            pinned = bool(data.get("pinned", True))
            with closing(connect()) as db:
                n = db.execute(
                    "UPDATE scans SET pinned=?, auto_cleanup_date=? WHERE id=?",
                    (1 if pinned else 0, None if pinned else auto_cleanup_date(), scan_id),
                ).rowcount
                if not n:
                    raise ApiError(404, "Analyse introuvable")
            self.send_json({"success": True, "ok": True, "pinned": pinned, "message": "Scan épinglé" if pinned else "Scan désépinglé"})
        elif route == "/api/scan/notes":
            # Ajouter/modifier des notes sur un scan
            scan_id = parse_sid(data.get("scan_id") or data.get("scanId"))
            notes = str(data.get("notes", "")).strip()
            with closing(connect()) as db:
                db.execute("UPDATE scans SET notes=? WHERE id=?", (notes, scan_id))
            self.send_json({"success": True, "message": "Notes mises à jour"})
        elif route == "/api/scan/export":
            # Exporter un scan en CSV
            scan_id = parse_sid(data.get("scan_id") or data.get("scanId"))
            export_data = api_export_scan(scan_id)
            self.send_json({"success": True, "data": export_data})
        elif route == "/api/scan/compare":
            # Comparer deux scans
            scan_id_1 = parse_sid(data.get("scan_id_1") or data.get("scanId1"))
            scan_id_2 = parse_sid(data.get("scan_id_2") or data.get("scanId2"))
            comparison = api_compare_scans(scan_id_1, scan_id_2)
            self.send_json({"success": True, "comparison": comparison})
        elif route == "/api/scan/cleanup-old":
            # Nettoyer les scans non épinglés dont la date de nettoyage est dépassée
            result = api_cleanup_old_scans()
            self.send_json({"success": True, **result})
        else:
            raise ApiError(404, "Route inconnue")

    def stream_results(self, sid: int):
        """Envoie les résultats par morceaux (gzip) sans jamais les charger entièrement en mémoire."""
        with closing(connect()) as db:
            meta = db.execute("SELECT * FROM scans WHERE id=?", (sid,)).fetchone()
            if not meta:
                raise ApiError(404, "Analyse introuvable")
            gz = "gzip" in self.headers.get("Accept-Encoding", "").lower()
            comp = zlib.compressobj(1, zlib.DEFLATED, 31) if gz else None
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            if gz:
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Connection", "close")
            self.common_headers()
            self.end_headers()

            def push(text: str):
                raw = text.encode("utf-8", "replace")
                self.wfile.write(comp.compress(raw) if comp else raw)

            db.execute("BEGIN")                                    # instantané cohérent pendant l'envoi
            try:
                push(json.dumps(public(meta), ensure_ascii=False)[:-1] + ',"rows":[')
                buf, size, first = [], 0, True
                for row in iter_rows(db, sid):
                    piece = ("" if first else ",") + json.dumps(row, ensure_ascii=False)
                    first = False
                    buf.append(piece)
                    size += len(piece)
                    if size > 262144:
                        push("".join(buf))
                        buf, size = [], 0
                push("".join(buf) + "]}")
                if comp:
                    self.wfile.write(comp.flush())
            except (BrokenPipeError, ConnectionError, TimeoutError):
                pass
            except Exception:                                    # noqa: BLE001
                traceback.print_exc()
            finally:
                db.execute("COMMIT")
            self.close_connection = True


def configure(port: int, db_path: Path | str) -> None:
    global PORT, DB_PATH
    PORT, DB_PATH = port, Path(db_path)
    ALLOWED_HOSTS.clear()
    ALLOWED_HOSTS.update({f"127.0.0.1:{port}", f"localhost:{port}"})


def make_server() -> ThreadingHTTPServer:
    init_storage()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    server.daemon_threads = True
    return server


def main() -> None:
    parser = argparse.ArgumentParser(description="Disk2Fly — analyseur de disque local")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--db", default=str(DB_PATH))
    parser.add_argument("--open", action="store_true", help="ouvre le navigateur au démarrage")
    args = parser.parse_args()
    configure(args.port, args.db)
    try:
        server = make_server()
    except OSError as exc:
        sys.exit(f"Impossible d'écouter sur {HOST}:{PORT} ({exc}). Essayez --port 8766.")
    url = f"http://{HOST}:{PORT}"
    print(f"Disk2Fly prêt : {url}   (Ctrl+C pour arrêter)")
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        with JOBS_LOCK:
            jobs = list(JOBS.values())
        for job in jobs:
            job.cancel.set()                           # enregistre l'état : reprise possible au prochain lancement
        for job in jobs:
            if job.thread:
                job.thread.join(timeout=5)
        server.server_close()


if __name__ == "__main__":
    main()
