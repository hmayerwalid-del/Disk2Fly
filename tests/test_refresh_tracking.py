"""Tests spécifiques pour la détection et le tracking des fichiers modifiés/supprimés lors du refresh."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["DISK2FLY_PERMANENT"] = "1"
import app

from tests.test_clair import Disk2FlyTest


class RefreshTrackingTest(Disk2FlyTest):
    """Tests détaillés pour vérifier que les fichiers modifiés sont mis à jour
    et les fichiers supprimés sont retirés de la base."""

    def test_modified_files_are_updated_in_database(self):
        """Vérifie que les fichiers modifiés sont détectés et mis à jour."""
        root = Path(self.tmp.name) / "test_modified"
        root.mkdir(exist_ok=True)
        
        # Création initiale
        (root / "file1.txt").write_text("initial content", encoding="utf-8")
        (root / "file2.txt").write_text("autre contenu", encoding="utf-8")
        (root / "sub").mkdir(exist_ok=True)
        (root / "sub" / "file3.txt").write_text("sub content", encoding="utf-8")
        
        # Premier scan
        sid = self.scan(root)
        _, initial = self.api("POST", "/api/children", {"scan_id": sid})
        initial_files = {r["name"]: r for r in initial["rows"]}
        
        file1_initial_size = next(r["size"] for r in initial["rows"] if r["name"] == "file1.txt")
        self.assertEqual(file1_initial_size, len("initial content"))
        
        # Modification des fichiers
        time.sleep(0.1)  # Assurer que mtime change
        (root / "file1.txt").write_text("modified content with more text", encoding="utf-8")
        (root / "sub" / "file3.txt").write_text("modified sub", encoding="utf-8")
        
        # Refresh
        sid_refreshed = self.scan(root, "/api/refresh")
        self.assertEqual(sid, sid_refreshed, "Le refresh doit réutiliser le même scan ID")
        
        # Vérification
        _, refreshed = self.api("POST", "/api/children", {"scan_id": sid})
        refreshed_files = {r["name"]: r for r in refreshed["rows"]}
        
        # file1.txt doit avoir la nouvelle taille
        file1_new = next(r for r in refreshed["rows"] if r["name"] == "file1.txt")
        self.assertEqual(file1_new["size"], len("modified content with more text"))
        self.assertNotEqual(file1_new["size"], file1_initial_size)
        
        # file2.txt doit être inchangé
        file2_new = next(r for r in refreshed["rows"] if r["name"] == "file2.txt")
        self.assertEqual(file2_new["size"], len("autre contenu"))

    def test_deleted_files_are_removed_from_database(self):
        """Vérifie que les fichiers supprimés sont retirés de la base."""
        root = Path(self.tmp.name) / "test_deleted"
        root.mkdir(exist_ok=True)
        
        # Création initiale
        (root / "keep.txt").write_text("je reste", encoding="utf-8")
        (root / "delete_me.txt").write_text("je serai supprimé", encoding="utf-8")
        (root / "sub").mkdir(exist_ok=True)
        (root / "sub" / "keep_sub.txt").write_text("je reste aussi", encoding="utf-8")
        (root / "sub" / "delete_me_sub.txt").write_text("supprimé aussi", encoding="utf-8")
        
        # Premier scan
        sid = self.scan(root)
        _, initial = self.api("POST", "/api/children", {"scan_id": sid})
        initial_names = {r["name"] for r in initial["rows"]}
        
        self.assertIn("delete_me.txt", initial_names)
        self.assertIn("delete_me_sub.txt", 
                     {r["name"] for r in self.api("POST", "/api/children", 
                      {"scan_id": sid, "id": next(r["id"] for r in initial["rows"] if r["name"] == "sub")})[1]["rows"]})
        
        # Suppression de fichiers
        (root / "delete_me.txt").unlink()
        (root / "sub" / "delete_me_sub.txt").unlink()
        
        # Refresh
        sid_refreshed = self.scan(root, "/api/refresh")
        self.assertEqual(sid, sid_refreshed)
        
        # Vérification
        _, refreshed = self.api("POST", "/api/children", {"scan_id": sid})
        refreshed_names = {r["name"] for r in refreshed["rows"]}
        
        # Les fichiers supprimés ne doivent plus apparaître
        self.assertNotIn("delete_me.txt", refreshed_names)
        self.assertIn("keep.txt", refreshed_names)
        
        # Vérification dans le sous-dossier
        sub_id = next(r["id"] for r in refreshed["rows"] if r["name"] == "sub")
        _, sub_content = self.api("POST", "/api/children", {"scan_id": sid, "id": sub_id})
        sub_names = {r["name"] for r in sub_content["rows"]}
        
        self.assertNotIn("delete_me_sub.txt", sub_names)
        self.assertIn("keep_sub.txt", sub_names)

    def test_deleted_folders_are_removed_recursively(self):
        """Vérifie que la suppression d'un dossier retire tout son contenu."""
        root = Path(self.tmp.name) / "test_folder_delete"
        root.mkdir(exist_ok=True)
        
        # Création
        (root / "keep_folder").mkdir(exist_ok=True)
        (root / "keep_folder" / "file.txt").write_text("keep", encoding="utf-8")
        (root / "delete_folder").mkdir(exist_ok=True)
        (root / "delete_folder" / "file1.txt").write_text("delete1", encoding="utf-8")
        (root / "delete_folder" / "file2.txt").write_text("delete2", encoding="utf-8")
        (root / "delete_folder" / "sub").mkdir(exist_ok=True)
        (root / "delete_folder" / "sub" / "deep.txt").write_text("deep", encoding="utf-8")
        
        # Premier scan
        sid = self.scan(root)
        _, initial = self.api("POST", "/api/children", {"scan_id": sid})
        self.assertIn("delete_folder", {r["name"] for r in initial["rows"]})
        
        # Suppression du dossier entier
        import shutil
        shutil.rmtree(root / "delete_folder")
        
        # Refresh
        self.scan(root, "/api/refresh")
        
        # Vérification
        _, refreshed = self.api("POST", "/api/children", {"scan_id": sid})
        refreshed_names = {r["name"] for r in refreshed["rows"]}
        
        self.assertNotIn("delete_folder", refreshed_names)
        self.assertIn("keep_folder", refreshed_names)
        
        # Vérifier que les compteurs sont corrects
        _, summary = self.api("GET", f"/api/summary/{sid}")
        # keep_folder (1 dir) + file.txt (1 file) + root
        self.assertEqual(summary["folders"], 1)
        self.assertEqual(summary["files"], 1)

    def test_mixed_modifications_and_deletions(self):
        """Test complexe avec modifications, suppressions et ajouts simultanés."""
        root = Path(self.tmp.name) / "test_mixed"
        root.mkdir(exist_ok=True)
        
        # Création initiale
        (root / "modify.txt").write_text("original", encoding="utf-8")
        (root / "delete.txt").write_text("to delete", encoding="utf-8")
        (root / "keep.txt").write_text("unchanged", encoding="utf-8")
        
        # Premier scan
        sid = self.scan(root)
        _, initial = self.api("POST", "/api/children", {"scan_id": sid})
        
        initial_count = len(initial["rows"])
        self.assertEqual(initial_count, 3)
        
        # Modifications multiples
        (root / "modify.txt").write_text("modified content", encoding="utf-8")
        (root / "delete.txt").unlink()
        (root / "new.txt").write_text("newly added", encoding="utf-8")
        
        # Refresh
        self.scan(root, "/api/refresh")
        
        # Vérification
        _, refreshed = self.api("POST", "/api/children", {"scan_id": sid})
        refreshed_dict = {r["name"]: r for r in refreshed["rows"]}
        
        # Vérifications
        self.assertEqual(len(refreshed["rows"]), 3)  # modify, keep, new
        self.assertIn("modify.txt", refreshed_dict)
        self.assertIn("keep.txt", refreshed_dict)
        self.assertIn("new.txt", refreshed_dict)
        self.assertNotIn("delete.txt", refreshed_dict)
        
        # Vérifier la taille modifiée
        self.assertEqual(refreshed_dict["modify.txt"]["size"], len("modified content"))
        self.assertEqual(refreshed_dict["keep.txt"]["size"], len("unchanged"))
        self.assertEqual(refreshed_dict["new.txt"]["size"], len("newly added"))

    def test_file_type_change_handled_correctly(self):
        """Vérifie qu'un changement de type (fichier -> dossier ou inverse) est géré."""
        root = Path(self.tmp.name) / "test_type_change"
        root.mkdir(exist_ok=True)
        
        # Initialement un fichier
        (root / "item.txt").write_text("file content", encoding="utf-8")
        
        # Premier scan
        sid = self.scan(root)
        _, initial = self.api("POST", "/api/children", {"scan_id": sid})
        item = next(r for r in initial["rows"] if r["name"] == "item.txt")
        self.assertEqual(item["kind"], "Fichier")
        
        # Remplacer le fichier par un dossier
        (root / "item.txt").unlink()
        (root / "item.txt").mkdir()
        (root / "item.txt" / "inside.txt").write_text("inside", encoding="utf-8")
        
        # Refresh
        self.scan(root, "/api/refresh")
        
        # Vérification
        _, refreshed = self.api("POST", "/api/children", {"scan_id": sid})
        item_new = next(r for r in refreshed["rows"] if r["name"] == "item.txt")
        self.assertEqual(item_new["kind"], "Dossier")
        self.assertEqual(item_new["kids"], 1)


if __name__ == "__main__":
    unittest.main()
