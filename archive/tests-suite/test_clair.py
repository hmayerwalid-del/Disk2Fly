"""Tests d'intégration : lancent le vrai serveur sur un port libre avec une base temporaire.

    python -m unittest discover -s tests -v
"""
import http.client
import json
import os
import re
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["DISK2FLY_PERMANENT"] = "1"          # pas de corbeille dans les tests
import app  # noqa: E402


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Disk2FlyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.port = free_port()
        cls.db = Path(cls.tmp.name) / "t.sqlite3"
        app.configure(cls.port, cls.db)
        cls.server = app.make_server()
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.token = re.search(r'const t="([^"]+)"', cls.call("GET", "/", token=None)[2].decode()).group(1)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    # --- client HTTP minimal
    @classmethod
    def call(cls, method, path, body=None, token="auto", headers=None, host=None, raw_body=None):
        conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=30)
        h = {"Host": host or f"127.0.0.1:{cls.port}"}
        if token == "auto":
            token = cls.token
        if token:
            h["X-Disk2Fly-Token"] = token
        if body is not None or raw_body is not None:
            h["Content-Type"] = "application/json"
        h.update(headers or {})
        data = raw_body if raw_body is not None else (json.dumps(body) if body is not None else None)
        conn.request(method, path, data, h)
        r = conn.getresponse()
        payload = r.read()
        conn.close()
        return r.status, dict(r.getheaders()), payload

    def api(self, method, path, body=None, **kw):
        status, _, payload = self.call(method, path, body, **kw)
        return status, json.loads(payload or b"{}")

    def make_tree(self, name):
        root = Path(self.tmp.name) / name
        for rel, content in {"data_1/f.txt": "aaa", "dataX1/g.txt": "bbbb", "keep/h.txt": "cc",
                             "keep/sub/i.log": "d" * 50, "é accentué/ü.pdf": "x" * 10}.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        return root

    def scan(self, root, route="/api/scan", exclusions=None):
        status, res = self.api("POST", route, {"path": str(root), "exclusions": exclusions or {}})
        self.assertEqual(status, 200, res)
        sid = res["job"]
        for _ in range(200):
            _, meta = self.api("GET", f"/api/job/{sid}")
            if meta["status"] in ("done", "interrupted"):
                break
            time.sleep(0.05)
        self.assertEqual(meta["status"], "done", meta)
        return sid

    def rows(self, sid):
        status, _, payload = self.call("POST", "/api/results", {"scan_id": sid})
        self.assertEqual(status, 200)
        return json.loads(payload)

    # ───────────── colonne « Évolution » : comparaison avec le scan précédent ─────────────
    def children(self, sid, folder_id=None, **extra):
        body = {"scan_id": sid, "compare": True, "limit": 100, **extra}
        if folder_id is not None:
            body["id"] = folder_id
        status, res = self.api("POST", "/api/children", body)
        self.assertEqual(status, 200, res)
        return res

    def test_evolution_against_previous_full_scan(self):
        root = self.make_tree("evo_scan")
        sid1 = self.scan(root)
        self.assertIsNone(self.children(sid1)["cmp"])                 # rien à comparer au premier scan
        (root / "keep" / "h.txt").write_text("c" * 1000)              # grossit
        (root / "dataX1" / "g.txt").write_text("")                    # rétrécit
        (root / "nouveau").mkdir()
        (root / "nouveau" / "n.bin").write_bytes(b"n" * 500)         # nouveau dossier
        sid2 = self.scan(root)
        self.assertNotEqual(sid1, sid2)
        res = self.children(sid2)
        self.assertEqual(res["cmp"]["kind"], "scan")
        by = {r["name"]: r for r in res["rows"]}
        self.assertEqual(by["keep"]["prev"], 2 + 50)
        self.assertEqual(by["keep"]["size"], 1000 + 50)
        self.assertEqual(by["dataX1"]["prev"], 4)
        self.assertEqual(by["dataX1"]["size"], 0)
        self.assertEqual(by["data_1"]["prev"], by["data_1"]["size"])  # inchangé
        self.assertIsNone(by["nouveau"]["prev"])                      # absent avant
        self.assertEqual(res["cmp"]["self_prev"], res["self_size"] - (1000 - 2) - (0 - 4) - 500)
        # sous-dossier : rapprochement par nom dans le même dossier
        sub = self.children(sid2, by["keep"]["id"])
        names = {r["name"]: r for r in sub["rows"]}
        self.assertEqual(names["h.txt"]["prev"], 2)
        self.assertEqual(names["sub"]["prev"], 50)
        # dossier qui n'existait pas avant : tout est « nouveau »
        fresh = self.children(sid2, by["nouveau"]["id"])
        self.assertIsNone(fresh["cmp"]["self_prev"])
        self.assertTrue(all(r["prev"] is None for r in fresh["rows"]))
        # tri par évolution : ce qui a le plus grossi d'abord
        top = self.children(sid2, sort=[{"key": "delta", "dir": "desc"}])
        self.assertEqual(top["rows"][0]["name"], "keep")
        # sans demande de comparaison, ni colonne ni coût supplémentaire
        plain = self.api("POST", "/api/children", {"scan_id": sid2})[1]
        self.assertIsNone(plain["cmp"])
        self.assertNotIn("prev", plain["rows"][0])

    def test_evolution_after_quick_refresh_and_cleanup(self):
        root = self.make_tree("evo_refresh")
        sid = self.scan(root)
        self.assertIsNone(self.children(sid)["cmp"])
        (root / "keep" / "h.txt").write_text("c" * 300)
        (root / "ajout.txt").write_text("z" * 40)
        self.assertEqual(self.scan(root, "/api/refresh"), sid)       # mise à jour sur place
        res = self.children(sid)
        self.assertEqual(res["cmp"]["kind"], "refresh")
        by = {r["name"]: r for r in res["rows"]}
        self.assertEqual(by["keep"]["prev"], 52)
        self.assertEqual(by["keep"]["size"], 350)
        self.assertIsNone(by["ajout.txt"]["prev"])
        self.assertEqual(by["data_1"]["prev"], 3)
        # les tailles d'avant sont celles de la dernière actualisation seulement
        self.assertEqual(self.scan(root, "/api/refresh"), sid)
        by2 = {r["name"]: r for r in self.children(sid)["rows"]}
        self.assertEqual(by2["keep"]["prev"], 350)
        # supprimer l'analyse supprime aussi ces tailles
        self.api("POST", "/api/scans/delete", {"scan_id": sid})
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM baseline WHERE sid=?", (sid,)).fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM baseline_info WHERE sid=?", (sid,)).fetchone()[0], 0)

    def test_evolution_column_hooks_in_interface(self):
        html = (Path(app.__file__).parent / "index.html").read_text(encoding="utf-8")
        for hook in ('data-sort="delta"', "function evoCell", "function updateCmpNote", 'id="cmpNote"', "compare: true"):
            self.assertIn(hook, html, f"élément manquant : {hook}")

    # ───────────── onglet « Changements » et couleurs d'évolution du treemap ─────────────
    def changes(self, sid, **extra):
        status, res = self.api("POST", "/api/changes", {"scan_id": sid, **extra})
        self.assertEqual(status, 200, res)
        return res

    def test_changes_unavailable_until_a_second_analysis(self):
        root = self.make_tree("chg_none")
        sid = self.scan(root)
        res = self.changes(sid)
        self.assertFalse(res["available"])
        self.assertEqual(res["reason"], "none")
        self.assertEqual(res["rows"], [])
        self.assertEqual(self.api("POST", "/api/changes", {"scan_id": 99999})[0], 404)

    def test_changes_list_filters_sort_and_summary(self):
        root = self.make_tree("chg_full")
        self.scan(root)
        (root / "keep" / "h.txt").write_text("c" * 1000)             # grossit  (+998)
        (root / "dataX1" / "g.txt").write_text("")                   # rétrécit (−4)
        (root / "nouveau").mkdir()
        (root / "nouveau" / "n.bin").write_bytes(b"n" * 500)         # nouveau
        sid = self.scan(root)
        res = self.changes(sid)
        self.assertTrue(res["available"])
        self.assertEqual(res["kind"], "scan")
        sm = res["summary"]                                           # fichiers seulement : pas de double compte
        self.assertEqual((sm["up"]["count"], sm["up"]["bytes"]), (1, 998))
        self.assertEqual((sm["down"]["count"], sm["down"]["bytes"]), (1, 4))
        self.assertEqual((sm["new"]["count"], sm["new"]["bytes"]), (1, 500))
        self.assertEqual(sm["same"], 3)
        self.assertEqual(sm["dirs_changed"], 3)                       # keep, dataX1, nouveau
        self.assertEqual(sm["root_size"] - sm["root_prev"], 998 - 4 + 500)
        names = lambda r: [x["name"] for x in r["rows"]]
        self.assertEqual(names(res), ["keep", "h.txt", "nouveau", "n.bin", "dataX1", "g.txt"])   # plus forte hausse d'abord
        self.assertEqual(res["total"], 6)
        # un élément inchangé n'apparaît jamais
        self.assertNotIn("data_1", names(res))
        self.assertEqual(names(self.changes(sid, status="up")), ["keep", "h.txt"])
        self.assertEqual(names(self.changes(sid, status="down")), ["dataX1", "g.txt"])
        self.assertEqual(names(self.changes(sid, status="new")), ["nouveau", "n.bin"])
        self.assertEqual(names(self.changes(sid, what="files")), ["h.txt", "n.bin", "g.txt"])
        self.assertEqual(names(self.changes(sid, what="dirs")), ["keep", "nouveau", "dataX1"])
        self.assertEqual(names(self.changes(sid, what="files", status="up", min_delta=999)), [])
        self.assertEqual(names(self.changes(sid, what="files", min_delta=400)), ["h.txt", "n.bin"])
        self.assertEqual(names(self.changes(sid, what="files", sort="delta_asc")), ["g.txt", "n.bin", "h.txt"])
        self.assertEqual(names(self.changes(sid, what="files", sort="path")), ["g.txt", "h.txt", "n.bin"])
        self.assertEqual(names(self.changes(sid, what="files", sort="size")), ["h.txt", "n.bin", "g.txt"])
        self.assertEqual(names(self.changes(sid, q="ext:bin")), ["n.bin"])      # même langage de recherche que l'Explorateur
        # pagination ; les pages suivantes n'ont pas besoin de recalculer le résumé
        page = self.changes(sid, what="files", limit=2, offset=2, skip_summary=True)
        self.assertEqual((names(page), page["total"], page["summary"]), (["g.txt"], 3, None))
        # chaque ligne porte la taille d'avant et le chemin de son dossier
        row = {x["name"]: x for x in res["rows"]}["h.txt"]
        self.assertEqual((row["prev"], row["size"]), (2, 1000))
        self.assertIsNone({x["name"]: x for x in res["rows"]}["n.bin"]["prev"])
        self.assertTrue(row["path"].endswith(os.sep.join(["keep", "h.txt"])))
        self.assertEqual(row["parent_id"], {x["name"]: x for x in res["rows"]}["keep"]["id"])
        # requêtes malveillantes : jamais d'erreur 500
        self.assertEqual(self.api("POST", "/api/changes", {"scan_id": sid, "q": "x') OR 1=1 --", "sort": "1;DROP TABLE entries", "status": "'"})[0], 200)

    def test_changes_after_quick_refresh(self):
        root = self.make_tree("chg_refresh")
        sid = self.scan(root)
        (root / "keep" / "h.txt").write_text("c" * 300)
        (root / "ajout.txt").write_text("z" * 40)
        self.assertEqual(self.scan(root, "/api/refresh"), sid)
        res = self.changes(sid, what="files")
        self.assertEqual(res["kind"], "refresh")
        self.assertEqual([x["name"] for x in res["rows"]], ["h.txt", "ajout.txt"])

    def test_treemap_gives_previous_sizes_only_when_asked(self):
        root = self.make_tree("chg_treemap")
        sid1 = self.scan(root)
        _, first = self.api("POST", "/api/treemap", {"scan_id": sid1, "compare": True})
        self.assertIsNone(first["cmp"])                                # premier scan : rien à comparer
        (root / "keep" / "h.txt").write_text("c" * 1000)
        (root / "nouveau").mkdir()
        (root / "nouveau" / "n.bin").write_bytes(b"n" * 500)
        sid2 = self.scan(root)
        _, res = self.api("POST", "/api/treemap", {"scan_id": sid2, "compare": True})
        by = {r["name"]: r for r in res["rows"]}
        self.assertEqual(res["cmp"]["kind"], "scan")
        self.assertEqual(by["keep"]["prev"], 52)
        self.assertIsNone(by["nouveau"]["prev"])
        self.assertEqual(by["data_1"]["prev"], by["data_1"]["size"])
        _, plain = self.api("POST", "/api/treemap", {"scan_id": sid2})
        self.assertIsNone(plain["cmp"])
        self.assertNotIn("prev", plain["rows"][0])

    def test_changes_and_treemap_colors_hooks_in_interface(self):
        html = (Path(app.__file__).parent / "index.html").read_text(encoding="utf-8")
        for hook in ('id="changesView"', 'data-tab="changes"', "/api/changes", "function chgLoad", "function chgRender",
                     'id="tmLegend"', 'value="evo"', "const OKC", "function tmPaint", "function tmLab", "function tmLegend",
                     "compare: true"):
            self.assertIn(hook, html, f"élément manquant : {hook}")

    def test_row_context_menu_hooks_in_interface(self):
        html = (Path(app.__file__).parent / "index.html").read_text(encoding="utf-8")
        for hook in ('data-act="${act}"', "function openRowMenu", "function compareRowDuplicates", "function copyText",
                     "askDelete(rows)", "deleteTargets", '"ContextMenu"', 'k === " "'):
            self.assertIn(hook, html, f"élément manquant : {hook}")

    # ───────────── sécurité ─────────────
    def test_security_gates(self):
        self.assertEqual(self.call("GET", "/api/scans", token=None)[0], 403)
        self.assertEqual(self.call("GET", "/api/scans", token="mauvais")[0], 403)
        self.assertEqual(self.call("GET", "/api/scans", host="evil.example:8765")[0], 403)
        self.assertEqual(self.call("GET", "/api/scans", headers={"Origin": "http://evil.example"})[0], 403)
        # POST « simple » cross-site : text/plain, avec ou sans jeton
        self.assertEqual(self.call("POST", "/api/delete", token=None, raw_body="{}", headers={"Content-Type": "text/plain"})[0], 403)
        self.assertEqual(self.call("POST", "/api/delete", raw_body="{}", headers={"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.call("GET", "/api/scans")[0], 200)

    def test_bad_requests_get_clean_errors(self):
        self.assertEqual(self.call("POST", "/api/scan", raw_body="{oops")[0], 400)
        self.assertEqual(self.call("POST", "/api/scan", raw_body="[1]")[0], 400)
        self.assertEqual(self.call("POST", "/api/scan", headers={"Content-Length": "abc"}, raw_body="{}")[0], 400)
        self.assertEqual(self.call("POST", "/api/results", {"scan_id": "zzz"})[0], 404)
        self.assertEqual(self.call("POST", "/api/scan", {"path": "/nexiste/pas"})[0], 400)

    # ───────────── analyse ─────────────
    def test_scan_results_tree_order_and_sizes(self):
        root = self.make_tree("tree1")
        sid = self.scan(root)
        data = self.rows(sid)
        paths = [r["path"] for r in data["rows"]]
        self.assertEqual(data["rows"][0]["parent"], None)
        self.assertEqual(data["rows"][0]["depth"], 0)
        # parents toujours avant leurs enfants, enfants regroupés sous leur parent
        for r in data["rows"][1:]:
            self.assertLess(paths.index(r["parent"]), paths.index(r["path"]))
        keep = next(r for r in data["rows"] if r["name"] == "keep")
        self.assertEqual(keep["size"], 2 + 50)
        self.assertEqual(data["rows"][0]["size"], 3 + 4 + 2 + 50 + 10)
        self.assertEqual((data["files"], data["folders"]), (5, 5))
        sub = [r["path"] for r in data["rows"] if r["path"].startswith(str(root / "keep"))]
        idx = [paths.index(p) for p in sub]
        self.assertEqual(idx, list(range(idx[0], idx[0] + len(idx))))
        self.assertEqual(next(r for r in data["rows"] if r["name"] == "ü.pdf")["type"], "pdf")

    def test_summary(self):
        sid = self.scan(self.make_tree("tree2"))
        _, summ = self.api("GET", f"/api/summary/{sid}")
        self.assertEqual({e["label"] for e in summ["extensions"]}, {"txt", "log", "pdf"})
        self.assertEqual(sum(o["value"] for o in summ["owners"]), 11)
        self.assertEqual(summ["sizes"][0]["label"], "< 100 Ko")

    def test_exclusions(self):
        root = self.make_tree("tree3")
        data = self.rows(self.scan(root, exclusions={"extensions": "txt;log", "paths": "keep"}))
        names = {r["name"] for r in data["rows"]}
        self.assertNotIn("f.txt", names)
        self.assertNotIn("i.log", names)
        self.assertNotIn("keep", names)
        self.assertIn("ü.pdf", names)

    def test_one_scan_per_root_and_in_place_refresh(self):
        root = self.make_tree("tree4")
        sid1 = self.scan(root)
        sid2 = self.scan(root)                                   # second scan complet : l'ancien est purgé
        self.assertNotEqual(sid1, sid2)
        self.assertEqual(self.call("POST", "/api/results", {"scan_id": sid1})[0], 404)
        (root / "keep" / "nouveau.bin").write_bytes(b"z" * 1000)
        (root / "data_1" / "f.txt").unlink()
        sid3 = self.scan(root, "/api/refresh")
        self.assertEqual(sid3, sid2)                              # mise à jour SUR PLACE : pas de copie
        data = self.rows(sid3)
        names = {r["name"] for r in data["rows"]}
        self.assertIn("nouveau.bin", names)
        self.assertNotIn("f.txt", names)
        self.assertEqual(data["rows"][0]["size"], 4 + 2 + 50 + 10 + 1000)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM scans WHERE root=?", (str(root.resolve()),)).fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM pending").fetchone()[0], 0)

    def test_pause_and_resume(self):
        root = Path(self.tmp.name) / "big"
        for d in range(150):
            for f in range(20):
                p = root / f"d{d}" / f"f{f}.dat"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"x")
        status, res = self.api("POST", "/api/scan", {"path": str(root)})
        sid = res["job"]
        status, _ = self.api("POST", "/api/pause", {"scan_id": sid})
        if status == 200:
            time.sleep(0.6)
            _, meta = self.api("GET", f"/api/job/{sid}")
            self.assertIn(meta["status"], ("paused", "done"))
            if meta["status"] == "paused":
                n1 = meta["files"]
                time.sleep(0.4)
                self.assertEqual(self.api("GET", f"/api/job/{sid}")[1]["files"], n1)   # vraiment à l'arrêt
                self.assertEqual(self.api("POST", "/api/resume", {"scan_id": sid})[0], 200)
        for _ in range(300):
            _, meta = self.api("GET", f"/api/job/{sid}")
            if meta["status"] == "done":
                break
            time.sleep(0.05)
        self.assertEqual(meta["status"], "done")
        self.assertEqual((meta["files"], meta["folders"]), (3000, 150))
        self.assertEqual(self.rows(sid)["rows"][0]["size"], 3000)

    # ───────────── suppression ─────────────
    def test_delete_validation_and_index_consistency(self):
        root = self.make_tree("tree5")
        sid = self.scan(root)
        victim = root / "data_1"
        status, res = self.api("POST", "/api/delete", {"scan_id": sid, "paths": [str(victim), str(victim / "f.txt")]})
        self.assertEqual(status, 200)
        self.assertTrue(all(r["ok"] for r in res["results"]), res)
        self.assertFalse(victim.exists())
        self.assertTrue((root / "dataX1" / "g.txt").exists())
        names = {r["name"] for r in self.rows(sid)["rows"]}
        self.assertIn("g.txt", names)                             # régression : joker `_` du LIKE
        self.assertNotIn("data_1", names)
        self.assertEqual(self.rows(sid)["rows"][0]["size"], 4 + 2 + 50 + 10)

    def test_delete_is_refused_outside_the_index(self):
        root = self.make_tree("tree6")
        outside = Path(self.tmp.name) / "tree6_voisin"
        outside.mkdir()
        (outside / "precieux.txt").write_text("à ne pas toucher")
        sid = self.scan(root)
        (root / "keep" / "apparu_apres.txt").write_text("pas dans l'index")
        targets = [str(outside), str(outside / "precieux.txt"), str(root), str(root / ".." / "tree6_voisin"),
                   str(root / "keep" / "apparu_apres.txt"), "/", "../..", ""]
        _, res = self.api("POST", "/api/delete", {"scan_id": sid, "paths": targets})
        self.assertFalse(any(r["ok"] for r in res["results"]), res)
        self.assertTrue((outside / "precieux.txt").exists())
        self.assertTrue((root / "keep" / "apparu_apres.txt").exists())
        self.assertEqual(self.api("POST", "/api/delete", {"scan_id": sid, "paths": []})[0], 400)
        self.assertEqual(self.api("POST", "/api/delete", {"scan_id": "999999", "paths": [str(root)]})[0], 404)

    def test_symlink_escape_refused(self):
        root = self.make_tree("tree7")
        target = Path(self.tmp.name) / "tree7_cible"
        target.mkdir()
        (target / "x.txt").write_text("x")
        try:
            os.symlink(target, root / "lien")
        except (OSError, NotImplementedError):
            self.skipTest("liens symboliques indisponibles")
        sid = self.scan(root)
        names = {r["name"] for r in self.rows(sid)["rows"]}
        self.assertNotIn("lien", names)                           # dossiers-liens ignorés à l'analyse
        _, res = self.api("POST", "/api/delete", {"scan_id": sid, "paths": [str(root / "lien" / "x.txt")]})
        self.assertFalse(res["results"][0]["ok"])
        self.assertTrue((target / "x.txt").exists())

    def test_delete_scans_and_shrink(self):
        sid = self.scan(self.make_tree("tree8"))
        status, res = self.api("POST", "/api/scans/delete", {"scan_id": sid})
        self.assertEqual((status, res["ids"]), (200, [sid]))
        self.assertEqual(self.call("GET", f"/api/job/{sid}")[0], 404)


    # ───────────── arrêt réel d'un scan ─────────────
    def big_tree(self, name, dirs=150, files=20):
        root = Path(self.tmp.name) / name
        for d in range(dirs):
            for f in range(files):
                p = root / f"d{d}" / f"f{f}.dat"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"x")
        return root

    def wait_status(self, sid, wanted, tries=200):
        for _ in range(tries):
            _, meta = self.api("GET", f"/api/job/{sid}")
            if meta["status"] in wanted:
                return meta
            time.sleep(0.05)
        self.fail(f"statut {meta['status']} au lieu de {wanted}")

    def test_stop_ends_the_thread_and_scan_can_resume(self):
        root = self.big_tree("stop1")
        _, res = self.api("POST", "/api/scan", {"path": str(root)})
        sid = res["job"]
        t0 = time.time()
        status, out = self.api("POST", "/api/stop", {"scan_id": sid})
        if status == 409:                                         # trop rapide : déjà terminé
            self.skipTest("scan terminé avant l'arrêt")
        self.assertEqual((status, out["status"]), (200, "interrupted"))
        self.assertLess(time.time() - t0, 5)
        self.assertNotIn(int(sid), app.JOBS)                      # le thread est bien terminé
        meta = self.wait_status(sid, ("interrupted",))
        self.assertIn("Arrêté", meta["message"])
        with sqlite3.connect(self.db) as db:                      # rien d'orphelin, reprise possible
            self.assertGreater(db.execute("SELECT COUNT(*) FROM pending WHERE sid=?", (int(sid),)).fetchone()[0], 0)
        self.assertEqual(self.api("POST", "/api/resume", {"scan_id": sid})[0], 200)
        meta = self.wait_status(sid, ("done",), 400)
        self.assertEqual((meta["files"], meta["folders"]), (3000, 150))
        self.assertEqual(self.api("POST", "/api/stop", {"scan_id": sid})[0], 409)   # déjà terminé

    def test_stop_while_paused(self):
        root = self.big_tree("stop2")
        _, res = self.api("POST", "/api/scan", {"path": str(root)})
        sid = res["job"]
        if self.api("POST", "/api/pause", {"scan_id": sid})[0] != 200:
            self.skipTest("scan terminé avant la pause")
        time.sleep(0.5)
        status, out = self.api("POST", "/api/stop", {"scan_id": sid})
        self.assertIn(status, (200, 409))
        if status == 200:
            self.assertEqual(self.wait_status(sid, ("interrupted",))["status"], "interrupted")
            self.assertNotIn(int(sid), app.JOBS)

    def test_stop_unknown_scan(self):
        self.assertEqual(self.api("POST", "/api/stop", {"scan_id": "999999"})[0], 404)

    # ───────────── chargement paresseux ─────────────
    def test_children_pagination_sort_and_kids(self):
        root = self.make_tree("lazy1")
        sid = self.scan(root)
        _, top = self.api("POST", "/api/children", {"scan_id": sid})
        self.assertEqual(top["root"]["kids"], 4)
        self.assertEqual(top["total"], 4)
        by_name = {r["name"]: r for r in top["rows"]}
        self.assertEqual(by_name["keep"]["kids"], 2)              # h.txt + sub
        self.assertEqual(by_name["keep"]["size"], 52)
        self.assertGreater(top["self_size"], 0)                    # base des barres de proportion
        self.assertEqual(top["self_size"], sum(r["size"] for r in top["rows"]))
        _, big = self.api("POST", "/api/children", {"scan_id": sid, "sort": [{"key": "size", "dir": "desc"}]})
        self.assertEqual([r["name"] for r in big["rows"]][0], "keep")
        _, page = self.api("POST", "/api/children", {"scan_id": sid, "limit": 2, "offset": 2})
        self.assertEqual((len(page["rows"]), page["total"]), (2, 4))
        _, inner = self.api("POST", "/api/children", {"scan_id": sid, "id": by_name["keep"]["id"]})
        self.assertEqual({r["name"] for r in inner["rows"]}, {"h.txt", "sub"})
        self.assertEqual(inner["rows"][0]["parent"], inner["path"])
        self.assertEqual(self.api("POST", "/api/children", {"scan_id": sid, "id": 99999999})[0], 404)

    def test_folder_scan_states(self):
        root = self.make_tree("states")
        Path(root, "vide").mkdir()
        sid = self.scan(root)
        _, top = self.api("POST", "/api/children", {"scan_id": sid})
        by_name = {r["name"]: r for r in top["rows"]}
        self.assertEqual(top["self"], {"st": "done", "empty": False})
        self.assertEqual((by_name["keep"]["st"], by_name["keep"]["empty"]), ("done", False))
        self.assertEqual((by_name["vide"]["st"], by_name["vide"]["empty"]), ("done", True))
        # simule un scan interrompu : « vide » jamais listé, « keep » avec un descendant en attente
        sub = next(r for r in self.api("POST", "/api/children", {"scan_id": sid, "id": by_name["keep"]["id"]})[1]["rows"]
                   if r["name"] == "sub")
        with closing(app.connect()) as db:
            db.execute("INSERT INTO pending VALUES(?,?,?)", (int(sid), by_name["vide"]["id"], by_name["vide"]["path"]))
            db.execute("INSERT INTO pending VALUES(?,?,?)", (int(sid), sub["id"], sub["path"]))
            db.commit()
        app._ANC_CACHE.clear()
        _, top = self.api("POST", "/api/children", {"scan_id": sid, "dirs_only": True})
        by_name = {r["name"]: r for r in top["rows"]}
        self.assertEqual(by_name["vide"]["st"], "queued")
        self.assertEqual(by_name["keep"]["st"], "partial")
        self.assertFalse(by_name["vide"]["empty"])                 # pas « vide » : simplement pas encore lu
        _, own = self.api("POST", "/api/children", {"scan_id": sid, "id": by_name["vide"]["id"]})
        self.assertEqual(own["self"]["st"], "queued")
        with closing(app.connect()) as db:                         # ne pas polluer les autres tests
            db.execute("DELETE FROM pending WHERE sid=?", (int(sid),))
            db.commit()
        app._ANC_CACHE.clear()

    def test_top_biggest(self):
        root = Path(self.tmp.name) / "tops"
        (root / "d").mkdir(parents=True)
        (root / "d" / "big.bin").write_bytes(b"x" * 500)
        (root / "mid.bin").write_bytes(b"y" * 100)
        (root / "small.bin").write_bytes(b"z" * 5)
        sid = self.scan(str(root))
        _, res = self.api("POST", "/api/top", {"scan_id": sid})
        self.assertEqual([r["name"] for r in res["rows"]][:2], ["d", "big.bin"])
        self.assertNotIn(root.name, [r["name"] for r in res["rows"]])      # racine exclue
        _, res = self.api("POST", "/api/top", {"scan_id": sid, "kind": "files", "limit": 2})
        self.assertEqual([r["name"] for r in res["rows"]], ["big.bin", "mid.bin"])
        _, res = self.api("POST", "/api/top", {"scan_id": sid, "kind": "dirs"})
        self.assertEqual([r["name"] for r in res["rows"]], ["d"])
        self.assertEqual(self.api("POST", "/api/top", {"scan_id": 99999})[0], 404)

    def test_treemap_children(self):
        root = Path(self.tmp.name) / "tmap"
        (root / "d" / "sub").mkdir(parents=True)
        (root / "d" / "sub" / "big.bin").write_bytes(b"x" * 500)
        (root / "d" / "mid.bin").write_bytes(b"y" * 100)
        (root / "zero.bin").write_bytes(b"")
        (root / "small.bin").write_bytes(b"z" * 5)
        sid = self.scan(str(root))
        _, res = self.api("POST", "/api/treemap", {"scan_id": sid})
        self.assertEqual([r["name"] for r in res["rows"]], ["d", "small.bin"])   # taille nulle non dessinée
        self.assertEqual(res["rows"][0]["kind"], "Dossier")
        self.assertEqual(res["rows"][0]["size"], 600)
        self.assertEqual(res["self_size"], 605)
        self.assertEqual(res["empty"], 1)
        self.assertEqual(len(res["trail"]), 1)
        self.assertEqual(res["others"], {"count": 0, "size": 0})
        _, res = self.api("POST", "/api/treemap", {"scan_id": sid, "limit": 1})  # le reste est résumé
        self.assertEqual([r["name"] for r in res["rows"]], ["d"])
        self.assertEqual(res["others"], {"count": 1, "size": 5})
        d_id = res["rows"][0]["id"]
        _, res = self.api("POST", "/api/treemap", {"scan_id": sid, "id": d_id})   # descente d'un niveau
        self.assertEqual([r["name"] for r in res["rows"]], ["sub", "mid.bin"])
        self.assertEqual([n["name"] for n in res["trail"]], [str(root), "d"])
        self.assertEqual(self.api("POST", "/api/treemap", {"scan_id": sid, "id": res["rows"][1]["id"]})[0], 404)  # fichier
        self.assertEqual(self.api("POST", "/api/treemap", {"scan_id": 99999})[0], 404)

    def test_duplicate_groups_and_members(self):
        root = Path(self.tmp.name) / "dupes"
        for d in ("a", "b", "c"):
            (root / d).mkdir(parents=True)
        for d in ("a", "b", "c"):
            (root / d / "Photo.JPG").write_bytes(b"x" * 100)
        (root / "a" / "solo.txt").write_bytes(b"y" * 10)
        (root / "b" / "report.pdf").write_bytes(b"z" * 50)
        (root / "c" / "report.pdf").write_bytes(b"z" * 60)
        sid = self.scan(str(root))
        _, res = self.api("POST", "/api/dupgroups", {"scan_id": sid, "keys": ["name"]})
        by = {g["name"].lower(): g for g in res["groups"]}
        self.assertEqual(res["total"], 2)
        self.assertEqual((by["photo.jpg"]["copies"], by["photo.jpg"]["wasted"]), (3, 200))
        self.assertEqual((by["report.pdf"]["size_min"], by["report.pdf"]["size_max"]), (50, 60))
        _, res = self.api("POST", "/api/dupgroups", {"scan_id": sid, "keys": ["name", "size"]})
        self.assertEqual(res["total"], 1)                          # les deux report.pdf diffèrent par la taille
        _, res = self.api("POST", "/api/dupgroups", {"scan_id": sid, "keys": ["name"], "q": "REPORT", "min_copies": 2})
        self.assertEqual([g["name"] for g in res["groups"]], ["report.pdf"])
        _, none = self.api("POST", "/api/dupgroups", {"scan_id": sid, "keys": ["name"], "q": "%"})
        self.assertEqual(none["total"], 0)                         # « % » est littéral, pas un joker
        _, res = self.api("POST", "/api/dupgroups", {"scan_id": sid, "keys": ["name"], "min_copies": 3})
        self.assertEqual(res["total"], 1)
        group = by["photo.jpg"]
        _, mem = self.api("POST", "/api/dupmembers", {"scan_id": sid, "keys": ["name"], "vals": group["vals"]})
        self.assertEqual(mem["total"], 3)
        self.assertEqual({Path(r["path"]).parent.name for r in mem["rows"]}, {"a", "b", "c"})
        self.assertEqual(self.api("POST", "/api/dupmembers", {"scan_id": sid, "keys": ["name"], "vals": []})[0], 400)

    def test_query_search_language_and_filters(self):
        root = self.make_tree("lazy2")
        sid = self.scan(root)
        q = lambda **kw: self.api("POST", "/api/query", {"scan_id": sid, **kw})[1]
        names = lambda res: sorted(r["name"] for r in res["rows"])
        self.assertEqual(names(q(q="ext:txt")), ["f.txt", "g.txt", "h.txt"])
        self.assertEqual(names(q(q="ext:txt -chemin:keep")), ["f.txt", "g.txt"])
        self.assertEqual(names(q(q="taille:>=10 ext:log")), ["i.log"])
        self.assertEqual(names(q(q="taille:>1ko")), [])
        self.assertEqual(names(q(q="ü.pdf")), ["ü.pdf"])
        self.assertEqual(names(q(q="chemin:é accentué type:fichier")), ["ü.pdf"])   # « accentué » = terme libre
        self.assertEqual(names(q(q="nom:sub type:dossier")), ["sub"])
        self.assertEqual(names(q(min=10, max=50, kind="Fichier")), ["i.log", "ü.pdf"])
        self.assertEqual(names(q(type="pdf")), ["ü.pdf"])
        self.assertEqual(q(q="ext:txt")["total"], 3)
        res = q(q="ext:log")
        self.assertEqual(res["rows"][0]["relative"], os.path.join("keep", "sub", "i.log"))
        self.assertEqual(res["rows"][0]["parent"], str(root.resolve() / "keep" / "sub"))

    def test_query_is_injection_proof(self):
        sid = self.scan(self.make_tree("lazy3"))
        for evil in ["'; DROP TABLE entries; --", 'nom:"x" OR 1=1', "taille:>1; DELETE FROM scans", "%_", "ext:\\"]:
            status, res = self.api("POST", "/api/query", {"scan_id": sid, "q": evil, "type": evil, "from": evil,
                                                         "sort": [{"key": evil, "dir": evil}]})
            self.assertEqual(status, 200, evil)
        self.assertEqual(self.api("POST", "/api/query", {"scan_id": sid, "q": "ext:txt"})[1]["total"], 3)

    def test_duplicates(self):
        root = self.make_tree("lazy4")
        (root / "keep" / "g.txt").write_text("zzzz")              # même nom que dataX1/g.txt, même taille
        sid = self.scan(root)
        _, res = self.api("POST", "/api/duplicates", {"scan_id": sid, "keys": ["name", "size"], "kind": "Fichier"})
        self.assertEqual(sorted(r["relative"] for r in res["rows"]),
                         sorted([os.path.join("dataX1", "g.txt"), os.path.join("keep", "g.txt")]))
        self.assertEqual(self.api("POST", "/api/duplicates", {"scan_id": sid, "keys": []})[0], 400)
        self.assertEqual(self.api("POST", "/api/duplicates", {"scan_id": sid, "keys": ["nimporte"]})[0], 400)

    def test_back_to_back_scans_never_get_a_false_409(self):
        roots = [self.make_tree(f"enchaine{i}") for i in range(6)]
        for root in roots:                                        # chaque scan démarre dès que le précédent est « terminé »
            self.scan(root)
        for _ in range(3):
            self.scan(roots[0])

    # ───────────── explorateur : arbre, volet droit, filtres ─────────────
    def test_tree_lists_only_folders_and_flags_subfolders(self):
        sid = self.scan(self.make_tree("arbre1"))
        _, top = self.api("POST", "/api/children", {"scan_id": sid, "dirs_only": True})
        self.assertTrue(all(r["kind"] == "Dossier" for r in top["rows"]))
        self.assertEqual(top["total"], 4)
        by_name = {r["name"]: r for r in top["rows"]}
        self.assertEqual(by_name["keep"]["kids"], 1)                # sub
        self.assertEqual(by_name["data_1"]["kids"], 0)              # que des fichiers : pas de flèche
        _, keep = self.api("POST", "/api/children", {"scan_id": sid, "id": by_name["keep"]["id"], "dirs_only": True})
        self.assertEqual([r["name"] for r in keep["rows"]], ["sub"])

    def test_folder_pane_filters_apply_to_selected_folder_only(self):
        sid = self.scan(self.make_tree("arbre2"))
        _, top = self.api("POST", "/api/children", {"scan_id": sid})
        keep = next(r for r in top["rows"] if r["name"] == "keep")
        _, all_rows = self.api("POST", "/api/children", {"scan_id": sid, "id": keep["id"], "with_kids": False})
        self.assertEqual({r["name"] for r in all_rows["rows"]}, {"h.txt", "sub"})
        self.assertTrue(all(r["kids"] == 0 for r in all_rows["rows"]))          # pas de comptage inutile
        _, only_txt = self.api("POST", "/api/children", {"scan_id": sid, "id": keep["id"], "apply_filters": True, "q": "ext:txt"})
        self.assertEqual([r["name"] for r in only_txt["rows"]], ["h.txt"])
        _, none = self.api("POST", "/api/children", {"scan_id": sid, "id": keep["id"], "apply_filters": True, "q": "ext:pdf"})
        self.assertEqual((none["rows"], none["total"]), ([], 0))                # le pdf est dans un autre dossier
        _, free = self.api("POST", "/api/children", {"scan_id": sid, "id": keep["id"], "apply_filters": True, "q": "keep"})
        self.assertEqual(free["total"], 0)                                      # mot libre = nom seul, pas le chemin parent
        _, injected = self.api("POST", "/api/children", {"scan_id": sid, "apply_filters": True, "q": "'; DROP TABLE entries;--"})
        self.assertEqual(injected["total"], 0)
        self.assertEqual(self.api("GET", f"/api/summary/{sid}")[0], 200)

    def test_folder_pane_server_pagination_and_default_order(self):
        root = Path(self.tmp.name) / "arbre3"
        for i in range(7):
            (root / f"f{i}.txt").parent.mkdir(parents=True, exist_ok=True)
            (root / f"f{i}.txt").write_text("x" * i)
        (root / "zdossier").mkdir()
        sid = self.scan(root)
        _, p1 = self.api("POST", "/api/children", {"scan_id": sid, "limit": 3, "offset": 0})
        _, p2 = self.api("POST", "/api/children", {"scan_id": sid, "limit": 3, "offset": 3, "total": p1["total"]})
        self.assertEqual(p1["total"], p2["total"])
        self.assertEqual(p1["rows"][0]["name"], "zdossier")                     # dossiers d'abord, comme l'Explorateur
        names = [r["name"] for r in p1["rows"] + p2["rows"]]
        self.assertEqual(names, ["zdossier", "f0.txt", "f1.txt", "f2.txt", "f3.txt", "f4.txt"])

    def test_trail_gives_ancestors_root_first(self):
        sid = self.scan(self.make_tree("arbre4"))
        _, top = self.api("POST", "/api/children", {"scan_id": sid})
        keep = next(r for r in top["rows"] if r["name"] == "keep")
        _, inner = self.api("POST", "/api/children", {"scan_id": sid, "id": keep["id"]})
        sub = next(r for r in inner["rows"] if r["name"] == "sub")
        _, trail = self.api("POST", "/api/trail", {"scan_id": sid, "id": sub["id"]})
        self.assertEqual(trail["ids"], [top["root"]["id"], keep["id"], sub["id"]])
        self.assertEqual(self.api("POST", "/api/trail", {"scan_id": sid, "id": 99999999})[0], 404)

    def test_resolve_pasted_path_goes_to_folder(self):
        root = self.make_tree("arbre5")
        sid = self.scan(root)
        _, top = self.api("POST", "/api/children", {"scan_id": sid})
        keep = next(r for r in top["rows"] if r["name"] == "keep")
        _, inner = self.api("POST", "/api/children", {"scan_id": sid, "id": keep["id"]})
        sub = next(r for r in inner["rows"] if r["name"] == "sub")
        ask = lambda path: self.api("POST", "/api/resolve", {"scan_id": sid, "path": path})
        status, res = ask(str(root / "keep" / "sub"))
        self.assertEqual((status, res["id"]), (200, sub["id"]))
        self.assertEqual(ask(str(root))[1]["id"], top["root"]["id"])                       # la racine elle-même
        self.assertEqual(ask(str(root / "keep") + os.sep)[1]["id"], keep["id"])            # séparateur final ignoré
        self.assertEqual(ask('  "' + str(root / "KEEP" / "Sub") + '"  ')[1]["id"], sub["id"])  # guillemets, casse
        self.assertEqual(ask(str(root / "keep" / "h.txt"))[1]["id"], keep["id"])           # un fichier mène à son dossier
        self.assertEqual(ask(str(root / "keep" / "nope"))[0], 404)                         # absent de l'analyse
        self.assertEqual(ask(str(root) + "-autre")[0], 404)                                # préfixe trompeur
        self.assertEqual(ask(str(Path(self.tmp.name)))[0], 404)                            # au-dessus de la racine
        self.assertEqual(ask("   ")[0], 400)
        self.assertEqual(self.api("POST", "/api/resolve", {"scan_id": 99999, "path": str(root)})[0], 404)

    def test_cleanup_presets(self):
        root = Path(self.tmp.name) / "nettoyage"
        for rel, size in {"gros.bin": 5000, "vieux.txt": 30, "recent.txt": 30, "tmp/a.log": 40, "tmp/cache/b.log": 60,
                          "app/node_modules/m.js": 70, "app/node_modules/dep/node_modules/n.js": 10}.items():
            f = root / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(b"x" * size)
        (root / "vide").mkdir()
        (root / "pas_vide" / "vide2").mkdir(parents=True)
        long_ago = time.time() - 3 * 365 * 86400
        os.utime(root / "vieux.txt", (long_ago, long_ago))
        sid = self.scan(root)
        ask = lambda key=None: self.api("POST", "/api/cleanup", {"scan_id": sid, "key": key, "big_size": 1000})[1]
        summary = {x["key"]: x for x in ask()["summary"]}
        self.assertEqual((summary["big"]["count"], summary["big"]["size"]), (1, 5000))
        self.assertEqual((summary["old"]["count"], summary["old"]["size"]), (1, 30))
        self.assertEqual(summary["empty"]["count"], 2)                         # « vide » et « vide2 » ; « pas_vide » contient un dossier
        self.assertEqual((summary["junk"]["count"], summary["junk"]["size"]), (2, 100 + 80))   # tmp (cache inclus) + node_modules racine
        self.assertEqual(sorted(r["name"] for r in ask("junk")["rows"]), ["node_modules", "tmp"])
        self.assertEqual(ask("big")["rows"][0]["name"], "gros.bin")
        self.assertEqual(ask("old")["rows"][0]["name"], "vieux.txt")
        self.assertEqual(sorted(r["name"] for r in ask("empty")["rows"]), ["vide", "vide2"])
        self.assertEqual(ask("n'importe quoi")["rows"], [])
        self.assertEqual(self.api("POST", "/api/cleanup", {"scan_id": 99999})[0], 404)

    # ───────────── robustesse : favicon, base d'une ancienne version, erreurs ─────────────
    def test_favicon_is_not_a_404(self):
        status, _, body = self.call("GET", "/favicon.ico", token=None)
        self.assertEqual((status, body), (204, b""))

    def test_old_schema_database_is_set_aside_not_fatal(self):
        """Reproduit les 500 de /api/scans et /api/scan : base d'une ancienne version (colonnes manquantes)."""
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / "clair.sqlite3"
            with sqlite3.connect(old) as db:
                db.execute("CREATE TABLE scans(id INTEGER PRIMARY KEY, root TEXT, status TEXT, created TEXT, updated TEXT)")
                db.execute("INSERT INTO scans VALUES(1,'C:\\','done','2025-01-01','2025-01-01')")
            saved_db = app.DB_PATH
            try:
                app.DB_PATH = old
                self.assertIsNotNone(app.quarantine_incompatible_db())
                self.assertEqual(len(list(Path(tmp).glob("clair.sqlite3.ancienne-*"))), 1)   # conservée, pas supprimée
                app.init_storage()                                                          # repart d'une base neuve
                with closing(app.connect()) as db:
                    self.assertEqual(db.execute("SELECT COUNT(*) FROM scans").fetchone()[0], 0)
                    db.execute("SELECT mode, next_id, exclude_json, stats_json FROM scans")  # colonnes attendues présentes
                self.assertIsNone(app.quarantine_incompatible_db())                         # idempotent : base saine
            finally:
                app.DB_PATH = saved_db

    def test_internal_error_message_names_the_cause(self):
        saved = app.api_children
        try:
            app.api_children = lambda data: (_ for _ in ()).throw(sqlite3.OperationalError("no such column: mode"))
            status, res = self.api("POST", "/api/children", {"scan_id": "1"})
        finally:
            app.api_children = saved
        self.assertEqual(status, 500)
        self.assertIn("OperationalError", res["error"])
        self.assertIn("no such column: mode", res["error"])

    # ───────────── ouverture d'un dossier : retour visuel et rapidité (interface) ─────────────
    def test_folder_opening_feedback_and_speed_hooks(self):
        html = (Path(app.__file__).parent / "index.html").read_text(encoding="utf-8")
        for hook in ('id="listCard"', 'id="openNote"', 'id="openBar"', "function beginOpening", "function endOpening",
                     "function prefetchFolder", "function openTreeChildren", "tr.opening", "busy-open"):
            self.assertIn(hook, html, f"élément manquant : {hook}")
        # le contenu du dossier et l'arborescence se chargent en parallèle (plus d'attente en série dans navigateTo)
        nav = html[html.index("async function navigateTo"):]
        nav = nav[: nav.index("\n}\n")]
        self.assertNotIn("await loadTreeChildren", nav)
        # le 2e clic d'un double-clic ne rouvre pas une ligne du nouveau dossier
        self.assertIn("e.detail < 2", html)

    # ───────────── taille de la base ─────────────
    # ───────────── doublons par contenu (hachage) ─────────────
    def wait_hash(self, job, limit=10.0):
        end = time.time() + limit
        while time.time() < end:
            _, st = self.api("POST", "/api/dupcontent/status", {"job": job})
            if st["status"] != "running":
                return st
            time.sleep(0.05)
        self.fail("comparaison de contenu trop longue")

    def test_content_duplicates_hash_filters_false_positives(self):
        root = Path(self.tmp.name) / "content"
        for d in ("a", "b", "c"):
            (root / d).mkdir(parents=True)
        big = os.urandom(200_000)                                     # > 64 Ko : même début, queue différente ci-dessous
        (root / "a" / "video.bin").write_bytes(big)
        (root / "b" / "copie-renommee.bin").write_bytes(big)          # vrai doublon, autre nom
        (root / "c" / "video.bin").write_bytes(big[:150_000] + b"Z" * 50_000)   # même nom, même taille, début identique
        (root / "a" / "petit.txt").write_bytes(b"x" * 100)
        (root / "b" / "petit.txt").write_bytes(b"y" * 100)            # faux positif « même nom, même taille »
        (root / "c" / "mini.txt").write_bytes(b"x" * 100)             # vrai doublon (fichier plus court que le début lu)
        (root / "a" / "vide1").write_bytes(b"")
        (root / "b" / "vide2").write_bytes(b"")                       # fichiers vides : jamais des doublons
        sid = self.scan(str(root))
        _, by_name = self.api("POST", "/api/dupgroups", {"scan_id": sid, "keys": ["name", "size"]})
        self.assertEqual(by_name["total"], 2)                         # les deux faux positifs sont dans l'ancienne méthode
        status, st = self.api("POST", "/api/dupcontent/start", {"scan_id": sid})
        self.assertEqual(status, 200, st)
        done = self.wait_hash(st["job"])
        self.assertEqual(done["status"], "done", done)
        _, res = self.api("POST", "/api/dupcontent/results", {"job": st["job"]})
        self.assertEqual(res["groups"], 2)
        by_size = {g["size"]: g for g in res["rows"]}
        self.assertEqual({Path(m["path"]).name for m in by_size[200_000]["members"]}, {"video.bin", "copie-renommee.bin"})
        self.assertEqual(by_size[200_000]["wasted"], 200_000)
        self.assertNotIn(str(root / "c" / "video.bin"), [m["path"] for m in by_size[200_000]["members"]])
        self.assertEqual({Path(m["path"]).name for m in by_size[100]["members"]}, {"petit.txt", "mini.txt"})
        self.assertEqual(res["wasted"], 200_100)
        self.assertEqual(res["files"], 4)

    def test_content_duplicates_filters_cancel_and_guards(self):
        root = Path(self.tmp.name) / "content2"
        root.mkdir()
        for n in ("one.dat", "two.dat", "three.log"):
            (root / n).write_bytes(b"q" * 4096)
        sid = self.scan(str(root))
        _, st = self.api("POST", "/api/dupcontent/start", {"scan_id": sid, "type": "dat"})
        self.assertEqual(self.wait_hash(st["job"])["status"], "done")
        _, res = self.api("POST", "/api/dupcontent/results", {"job": st["job"]})
        self.assertEqual((res["groups"], res["files"]), (1, 2))      # .log écarté par le filtre d'extension
        _, st = self.api("POST", "/api/dupcontent/start", {"scan_id": sid, "min_size": 10_000})
        self.assertEqual(self.wait_hash(st["job"])["groups"], 0)     # taille minimale
        # annulation immédiate : le thread se termine et le statut le dit
        _, st = self.api("POST", "/api/dupcontent/start", {"scan_id": sid})
        self.api("POST", "/api/dupcontent/cancel", {"job": st["job"]})
        self.assertIn(self.wait_hash(st["job"])["status"], ("cancelled", "done"))
        # garde-fous
        self.assertEqual(self.api("POST", "/api/dupcontent/status", {"job": "inconnu"})[0], 404)
        self.assertEqual(self.api("POST", "/api/dupcontent/start", {"scan_id": 999999})[0], 404)
        self.assertEqual(self.api("POST", "/api/dupcontent/start", {"scan_id": sid}, token=None)[0], 403)

    def test_content_duplicates_ignore_files_changed_since_scan(self):
        root = Path(self.tmp.name) / "content3"
        root.mkdir()
        (root / "a.bin").write_bytes(b"k" * 5000)
        (root / "b.bin").write_bytes(b"k" * 5000)
        sid = self.scan(str(root))
        (root / "b.bin").write_bytes(b"k" * 4000)                    # modifié depuis l'analyse : taille périmée
        _, st = self.api("POST", "/api/dupcontent/start", {"scan_id": sid})
        done = self.wait_hash(st["job"])
        self.assertEqual((done["status"], done["groups"], done["errors"]), ("done", 0, 1))

    def test_v3_interface_hooks(self):
        html = (Path(app.__file__).parent / "index.html").read_text(encoding="utf-8")
        for hook in ('id="selBar"', "function selStats", "function dedupeRows", 'id="selAllFiltered"', "clair.ui.layout.v1",
                     "function saveLayout", 'id="savedFilters"', "clair.filters.v1", 'id="dcRun"', "/api/dupcontent/start",
                     "function dcAfterDelete", "Supprimer ${fr(st.n)}"):
            self.assertIn(hook, html, f"élément manquant : {hook}")

    def test_database_stays_small(self):
        root = Path(self.tmp.name) / "taille"
        for d in range(100):
            for f in range(50):
                p = root / f"dossier_numero_{d}" / "sous_dossier" / f"un_fichier_assez_long_{f}.txt"
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"x" * (f + 1))
        sid = self.scan(root)
        with sqlite3.connect(self.db) as db:
            n = db.execute("SELECT COUNT(*) FROM entries WHERE sid=?", (int(sid),)).fetchone()[0]
            pages = db.execute("PRAGMA page_count").fetchone()[0] - db.execute("PRAGMA freelist_count").fetchone()[0]
            size = pages * db.execute("PRAGMA page_size").fetchone()[0]
        self.assertEqual(n, 1 + 100 + 100 + 5000)
        self.assertLess(size / n, 160, f"{size / n:.0f} octets/entrée")


if __name__ == "__main__":
    unittest.main()
