#!/usr/bin/env python3
"""Script de benchmark pour mesurer les performances de Disk2Fly.

Teste :
- Vitesse de scan (fichiers/seconde)
- Utilisation mémoire
- Taille de la base de données
- Temps de réponse des requêtes
- Impact du cache
"""
from __future__ import annotations

import os
import sys
import time
import json
import sqlite3
import tempfile
import shutil
from pathlib import Path
from typing import Optional
from contextlib import contextmanager

# Ajouter le répertoire parent au path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False
    print("⚠️  psutil non installé - métriques mémoire/CPU désactivées")
    print("   Installation: pip install psutil\n")

from optimizations import (
    get_cache_stats, clear_cache, format_bytes, format_duration,
    get_optimal_worker_count, set_process_priority_low
)


# ═══════════════════════════════════════════════════════════════════
# UTILITAIRES DE BENCHMARK
# ═══════════════════════════════════════════════════════════════════

class BenchmarkResult:
    """Stocke les résultats d'un benchmark."""
    
    def __init__(self, name: str):
        self.name = name
        self.start_time = time.time()
        self.end_time = None
        self.duration = None
        self.metrics = {}
        self.success = False
        self.error = None
    
    def finish(self, success: bool = True, error: str = None):
        """Termine le benchmark."""
        self.end_time = time.time()
        self.duration = self.end_time - self.start_time
        self.success = success
        self.error = error
    
    def add_metric(self, key: str, value):
        """Ajoute une métrique."""
        self.metrics[key] = value
    
    def to_dict(self) -> dict:
        """Convertit en dictionnaire."""
        return {
            "name": self.name,
            "duration": self.duration,
            "success": self.success,
            "error": self.error,
            "metrics": self.metrics
        }
    
    def print_summary(self):
        """Affiche un résumé."""
        status = "✓" if self.success else "✗"
        print(f"\n{status} {self.name}")
        print(f"   Durée: {format_duration(self.duration)}")
        
        if self.error:
            print(f"   ❌ Erreur: {self.error}")
        
        for key, value in self.metrics.items():
            if isinstance(value, int) and value > 1024:
                print(f"   {key}: {format_bytes(value)}")
            elif isinstance(value, float):
                print(f"   {key}: {value:.2f}")
            else:
                print(f"   {key}: {value}")


@contextmanager
def benchmark(name: str):
    """Context manager pour mesurer le temps."""
    result = BenchmarkResult(name)
    try:
        yield result
        result.finish(success=True)
    except Exception as e:
        result.finish(success=False, error=str(e))
        raise
    finally:
        pass


def get_memory_usage() -> Optional[int]:
    """Retourne l'utilisation mémoire en bytes."""
    if not HAS_PSUTIL:
        return None
    try:
        process = psutil.Process()
        return process.memory_info().rss
    except Exception:
        return None


def get_cpu_percent() -> Optional[float]:
    """Retourne le % CPU."""
    if not HAS_PSUTIL:
        return None
    try:
        return psutil.cpu_percent(interval=0.1)
    except Exception:
        return None


# ═══════════════════════════════════════════════════════════════════
# CRÉATION DE DONNÉES DE TEST
# ═══════════════════════════════════════════════════════════════════

def create_test_directory(base_path: Path, 
                          num_files: int = 1000,
                          num_dirs: int = 50,
                          depth: int = 3) -> Path:
    """Crée une arborescence de test."""
    test_root = base_path / "benchmark_test"
    test_root.mkdir(exist_ok=True)
    
    # Structure : profondeur limitée avec branches
    created_files = 0
    created_dirs = 0
    
    def create_level(parent: Path, level: int):
        nonlocal created_files, created_dirs
        
        if level >= depth or created_files >= num_files:
            return
        
        # Créer des sous-dossiers
        dirs_at_level = min(5, num_dirs - created_dirs)
        for i in range(dirs_at_level):
            if created_dirs >= num_dirs:
                break
            
            dir_path = parent / f"dir_{level}_{i}"
            dir_path.mkdir(exist_ok=True)
            created_dirs += 1
            
            # Créer des fichiers dans ce dossier
            files_per_dir = min(20, (num_files - created_files) // max(1, dirs_at_level))
            for j in range(files_per_dir):
                if created_files >= num_files:
                    break
                
                # Fichiers de tailles variées
                size = (j * 1024) % 10240  # 0-10KB
                file_path = dir_path / f"file_{j}.txt"
                with open(file_path, 'wb') as f:
                    f.write(b'x' * size)
                created_files += 1
            
            # Récursion
            if level < depth - 1:
                create_level(dir_path, level + 1)
    
    create_level(test_root, 0)
    
    print(f"📁 Arborescence de test créée:")
    print(f"   {created_files} fichiers, {created_dirs} dossiers")
    print(f"   Chemin: {test_root}")
    
    return test_root


# ═══════════════════════════════════════════════════════════════════
# BENCHMARKS SPÉCIFIQUES
# ═══════════════════════════════════════════════════════════════════

def benchmark_cache_performance(iterations: int = 10000) -> BenchmarkResult:
    """Benchmark du cache système."""
    result = BenchmarkResult("Performance du cache")
    
    # Test sans cache
    clear_cache()
    test_path = "/tmp" if os.path.exists("/tmp") else "C:\\Windows"
    
    start = time.time()
    for _ in range(iterations):
        try:
            os.stat(test_path)
        except OSError:
            pass
    no_cache_time = time.time() - start
    
    # Test avec cache
    clear_cache()
    from optimizations import is_system_path_cached
    
    start = time.time()
    for _ in range(iterations):
        is_system_path_cached(test_path)
    cache_time = time.time() - start
    
    # Métriques
    speedup = no_cache_time / cache_time if cache_time > 0 else 0
    result.add_metric("iterations", iterations)
    result.add_metric("sans_cache_ms", no_cache_time * 1000)
    result.add_metric("avec_cache_ms", cache_time * 1000)
    result.add_metric("speedup", f"{speedup:.1f}x")
    result.add_metric("cache_stats", get_cache_stats())
    
    result.finish(success=True)
    return result


def benchmark_database_operations(test_db: Path, num_entries: int = 10000) -> BenchmarkResult:
    """Benchmark des opérations de base de données."""
    result = BenchmarkResult("Opérations base de données")
    
    # Créer une DB de test
    db = sqlite3.connect(str(test_db))
    db.execute("PRAGMA synchronous=NORMAL")
    db.execute("PRAGMA journal_mode=WAL")
    
    # Créer la table
    db.execute("""
        CREATE TABLE test_entries(
            id INTEGER PRIMARY KEY,
            name TEXT,
            size INTEGER,
            created INTEGER
        )
    """)
    
    mem_before = get_memory_usage()
    
    # INSERT
    start = time.time()
    db.execute("BEGIN")
    for i in range(num_entries):
        db.execute(
            "INSERT INTO test_entries VALUES (?, ?, ?, ?)",
            (i, f"file_{i}.txt", i * 1024, int(time.time()))
        )
    db.execute("COMMIT")
    insert_time = time.time() - start
    
    # SELECT
    start = time.time()
    rows = db.execute("SELECT * FROM test_entries WHERE size > 5000").fetchall()
    select_time = time.time() - start
    
    # UPDATE
    start = time.time()
    db.execute("BEGIN")
    db.execute("UPDATE test_entries SET size = size * 2 WHERE id % 10 = 0")
    db.execute("COMMIT")
    update_time = time.time() - start
    
    # DELETE
    start = time.time()
    db.execute("BEGIN")
    db.execute("DELETE FROM test_entries WHERE id % 100 = 0")
    db.execute("COMMIT")
    delete_time = time.time() - start
    
    mem_after = get_memory_usage()
    db_size = test_db.stat().st_size
    
    db.close()
    
    # Métriques
    result.add_metric("entries", num_entries)
    result.add_metric("insert_ms", insert_time * 1000)
    result.add_metric("insert_per_sec", int(num_entries / insert_time))
    result.add_metric("select_ms", select_time * 1000)
    result.add_metric("select_rows", len(rows))
    result.add_metric("update_ms", update_time * 1000)
    result.add_metric("delete_ms", delete_time * 1000)
    result.add_metric("db_size", db_size)
    
    if mem_before and mem_after:
        result.add_metric("memory_delta", mem_after - mem_before)
    
    result.finish(success=True)
    return result


def benchmark_file_scanning(test_dir: Path) -> BenchmarkResult:
    """Benchmark du scan de fichiers."""
    result = BenchmarkResult("Scan de fichiers")
    
    mem_before = get_memory_usage()
    cpu_before = get_cpu_percent()
    
    total_files = 0
    total_dirs = 0
    total_size = 0
    errors = 0
    
    start = time.time()
    
    try:
        for root, dirs, files in os.walk(test_dir):
            total_dirs += len(dirs)
            total_files += len(files)
            
            for file in files:
                try:
                    path = os.path.join(root, file)
                    size = os.path.getsize(path)
                    total_size += size
                except (OSError, PermissionError):
                    errors += 1
    except Exception as e:
        result.finish(success=False, error=str(e))
        return result
    
    duration = time.time() - start
    
    mem_after = get_memory_usage()
    cpu_after = get_cpu_percent()
    
    # Métriques
    result.add_metric("files", total_files)
    result.add_metric("directories", total_dirs)
    result.add_metric("total_size", total_size)
    result.add_metric("errors", errors)
    result.add_metric("files_per_sec", int(total_files / duration) if duration > 0 else 0)
    result.add_metric("mb_per_sec", total_size / duration / 1024 / 1024 if duration > 0 else 0)
    
    if mem_before and mem_after:
        result.add_metric("memory_used", mem_after - mem_before)
    if cpu_before and cpu_after:
        result.add_metric("avg_cpu_percent", (cpu_before + cpu_after) / 2)
    
    result.finish(success=True)
    return result


def benchmark_optimal_workers() -> BenchmarkResult:
    """Benchmark du nombre optimal de workers."""
    result = BenchmarkResult("Workers optimaux")
    
    optimal = get_optimal_worker_count()
    cpu_count = os.cpu_count() or 4
    
    result.add_metric("cpu_cores", cpu_count)
    result.add_metric("optimal_workers", optimal)
    result.add_metric("ratio", f"{optimal / cpu_count:.1f}x")
    result.add_metric("platform", sys.platform)
    
    result.finish(success=True)
    return result


# ═══════════════════════════════════════════════════════════════════
# SUITE DE BENCHMARKS COMPLÈTE
# ═══════════════════════════════════════════════════════════════════

def run_full_benchmark(create_test_data: bool = True,
                       num_test_files: int = 1000) -> dict:
    """Exécute tous les benchmarks."""
    print("=" * 70)
    print("🚀 BENCHMARK DISK2FLY - Optimisations Avancées")
    print("=" * 70)
    
    if HAS_PSUTIL:
        print(f"\n💻 Système:")
        print(f"   CPU: {psutil.cpu_count()} cœurs")
        mem = psutil.virtual_memory()
        print(f"   RAM: {format_bytes(mem.total)} (disponible: {format_bytes(mem.available)})")
        print(f"   OS: {sys.platform}")
    
    # Réduire la priorité pour ne pas impacter le système
    set_process_priority_low()
    print(f"\n⚙️  Priorité process réduite")
    
    results = []
    temp_dir = None
    
    try:
        # 1. Performance du cache
        print("\n" + "─" * 70)
        print("TEST 1: Performance du cache système")
        print("─" * 70)
        r = benchmark_cache_performance(iterations=10000)
        r.print_summary()
        results.append(r)
        
        # 2. Workers optimaux
        print("\n" + "─" * 70)
        print("TEST 2: Configuration workers")
        print("─" * 70)
        r = benchmark_optimal_workers()
        r.print_summary()
        results.append(r)
        
        # 3. Base de données
        print("\n" + "─" * 70)
        print("TEST 3: Opérations base de données")
        print("─" * 70)
        temp_dir = Path(tempfile.mkdtemp(prefix="disk2fly_bench_"))
        test_db = temp_dir / "test.db"
        r = benchmark_database_operations(test_db, num_entries=10000)
        r.print_summary()
        results.append(r)
        
        # 4. Scan de fichiers
        if create_test_data:
            print("\n" + "─" * 70)
            print("TEST 4: Scan de fichiers")
            print("─" * 70)
            test_data = create_test_directory(
                temp_dir, 
                num_files=num_test_files,
                num_dirs=min(100, num_test_files // 10)
            )
            r = benchmark_file_scanning(test_data)
            r.print_summary()
            results.append(r)
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Benchmark interrompu par l'utilisateur")
    except Exception as e:
        print(f"\n\n❌ Erreur: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Nettoyage
        if temp_dir and temp_dir.exists():
            try:
                shutil.rmtree(temp_dir)
            except Exception:
                pass
    
    # Résumé final
    print("\n" + "=" * 70)
    print("📊 RÉSUMÉ DES BENCHMARKS")
    print("=" * 70)
    
    success_count = sum(1 for r in results if r.success)
    total_time = sum(r.duration for r in results if r.duration)
    
    print(f"\n✓ {success_count}/{len(results)} tests réussis")
    print(f"⏱️  Durée totale: {format_duration(total_time)}")
    
    if HAS_PSUTIL:
        final_mem = get_memory_usage()
        final_cpu = get_cpu_percent()
        print(f"💾 Mémoire utilisée: {format_bytes(final_mem)}")
        print(f"⚡ CPU moyen: {final_cpu:.1f}%")
    
    # Sauvegarder les résultats
    output_file = HERE / "benchmark_results.json"
    output_data = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "system": {
            "platform": sys.platform,
            "cpu_count": os.cpu_count(),
            "has_psutil": HAS_PSUTIL
        },
        "results": [r.to_dict() for r in results]
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n💾 Résultats sauvegardés: {output_file}")
    
    return output_data


# ═══════════════════════════════════════════════════════════════════
# CLI
# ═══════════════════════════════════════════════════════════════════

def main():
    """Point d'entrée CLI."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Benchmark des optimisations Disk2Fly"
    )
    parser.add_argument(
        '--no-test-data',
        action='store_true',
        help="Ne pas créer de données de test (plus rapide)"
    )
    parser.add_argument(
        '--files',
        type=int,
        default=1000,
        help="Nombre de fichiers de test (défaut: 1000)"
    )
    parser.add_argument(
        '--quick',
        action='store_true',
        help="Mode rapide (100 fichiers de test)"
    )
    
    args = parser.parse_args()
    
    num_files = 100 if args.quick else args.files
    create_data = not args.no_test_data
    
    run_full_benchmark(
        create_test_data=create_data,
        num_test_files=num_files
    )


if __name__ == '__main__':
    main()
