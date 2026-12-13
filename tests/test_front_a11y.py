"""Tests d'accessibilité / petit écran de l'interface (index.html).

Les tests statiques tournent avec la bibliothèque standard seule ; les tests
navigateur exigent Playwright Python + Chromium et sont ignorés s'il est absent.

    python -m unittest tests.test_front_a11y -v
"""
import http.client
import json
import os
import re
import socket
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["DISK2FLY_PERMANENT"] = "1"          # pas de corbeille dans les tests
import app  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
    HAS_PLAYWRIGHT = True
except Exception:  # pragma: no cover
    HAS_PLAYWRIGHT = False

INDEX = Path(__file__).resolve().parent.parent / "index.html"
HTML = INDEX.read_text(encoding="utf-8")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# ───────────── helpers de contraste ─────────────
def _rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _lin(c: int) -> float:
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def _lum(h: str) -> float:
    r, g, b = (_lin(c) for c in _rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg: str, bg: str) -> float:
    """Ratio de contraste WCAG entre deux couleurs #rrggbb."""
    a, b = sorted((_lum(fg), _lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def mix(a: str, b: str, t: float) -> str:
    """Interpolation linéaire de a vers b (t=0 → a, t=1 → b), renvoie #rrggbb."""
    ra, rb = _rgb(a), _rgb(b)
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ra, rb))


def final_block() -> str:
    m = re.search(r'<style id="a11y-petit-ecran">(.*?)</style>', HTML, re.S)
    return m.group(1) if m else ""


def token(name: str) -> str:
    """Valeur d'un jeton déclaré dans :root du bloc a11y-petit-ecran."""
    block = final_block()
    root = re.search(r":root\s*\{(.*?)\}", block, re.S)
    if not root:
        raise AssertionError("bloc <style id=\"a11y-petit-ecran\"> ou :root introuvable")
    m = re.search(re.escape(name) + r"\s*:\s*(#[0-9a-fA-F]{6})\b", root.group(1))
    if not m:
        raise AssertionError(f"jeton {name} absent ou pas en hexadécimal littéral")
    return m.group(1).lower()


def rgb_css(h: str) -> str:
    r, g, b = _rgb(h)
    return f"rgb({r}, {g}, {b})"


def hc_token(name: str) -> str:
    """Valeur d'un jeton redéclaré dans le bloc @media (prefers-contrast: more)."""
    block = final_block()
    i = block.find("prefers-contrast:more")
    if i < 0:
        raise AssertionError("bloc @media (prefers-contrast: more) absent du style a11y-petit-ecran")
    root = re.search(r":root\s*\{([^}]*)\}", block[i:])
    if not root:
        raise AssertionError(":root introuvable dans le bloc prefers-contrast:more")
    m = re.search(re.escape(name) + r"\s*:\s*(#[0-9a-fA-F]{6})\b", root.group(1))
    if not m:
        raise AssertionError(f"jeton {name} absent du bloc prefers-contrast:more ou pas en hexadécimal littéral")
    return m.group(1).lower()


# ───────────── tests statiques ─────────────
class ContrastTokens(unittest.TestCase):
    def test_contrast_tokens(self):
        self.assertGreaterEqual(contrast(token("--muted"), "#e2dffb"), 4.5)        # --vp2
        self.assertGreaterEqual(contrast(token("--muted"), "#f7f6ff"), 4.5)
        self.assertGreaterEqual(contrast(token("--field-border"), "#ffffff"), 3.0)
        self.assertGreaterEqual(contrast(token("--field-border"), "#fbfcfa"), 3.0)
        self.assertGreaterEqual(contrast(token("--focus-light"), "#ffffff"), 4.5)
        for bg in ("#3d32a8", "#251c70", "#5647e0"):                               # bandeaux sombres
            self.assertGreaterEqual(contrast(token("--focus-ring-in"), bg), 3.0)
        for bg in ("#ffe9a0", "#f6a91c"):                                          # onglet actif doré
            self.assertGreaterEqual(contrast(token("--focus-ring-out"), bg), 3.0)

    def test_primary_gradient_pin(self):
        """Caractérisation : le texte blanc du bouton .primary reste lisible (avant et après)."""
        mid = mix("#7466f2", "#33269f", 0.30)      # zone sous le texte du bouton
        self.assertGreaterEqual(contrast("#ffffff", mid), 4.5)
        self.assertIn("linear-gradient(#7466f2,#33269f)", HTML)   # le dégradé n'a pas bougé

    def test_final_block_is_last_style_in_head(self):
        head = HTML[:HTML.index("</head>")]
        styles = re.findall(r"<style\b([^>]*)>", head)
        self.assertTrue(styles)
        self.assertIn('id="a11y-petit-ecran"', styles[-1])


# ───────────── base des tests navigateur ─────────────
@unittest.skipUnless(HAS_PLAYWRIGHT, "playwright absent")
class BrowserCase(unittest.TestCase):
    @classmethod
    def http(cls, method, path, body=None, token="auto"):
        conn = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=30)
        h = {"Host": f"127.0.0.1:{cls.port}"}
        tok = getattr(cls, "token", None) if token == "auto" else token
        if tok:
            h["X-Disk2Fly-Token"] = tok
        data = None
        if body is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(body)
        conn.request(method, path, data, h)
        r = conn.getresponse()
        payload = r.read()
        conn.close()
        return r.status, payload

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.port = free_port()
        cls.db = Path(cls.tmp.name) / "t.sqlite3"
        app.configure(cls.port, cls.db)
        cls.server = app.make_server()
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.token = re.search(r'const t="([^"]+)"', cls.http("GET", "/", token=None)[1].decode()).group(1)
        root = Path(cls.tmp.name) / "arbre"
        for rel, size in {"alpha/a.txt": 30, "alpha/b.log": 4000, "alpha/sub/c.pdf": 9000,
                          "beta/d.txt": 120, "beta/e.bin": 70000, "beta/sub/f.txt": 5}.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"x" * size)
        status, payload = cls.http("POST", "/api/scan", {"path": str(root), "exclusions": {}})
        assert status == 200, payload
        cls.scan_id = json.loads(payload)["job"]
        for _ in range(200):
            _, p = cls.http("GET", f"/api/job/{cls.scan_id}")
            if json.loads(p)["status"] in ("done", "interrupted"):
                break
            time.sleep(0.05)
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.server.server_close()
        cls.tmp.cleanup()

    def open_page(self, width, height=800, *, reduced_motion=False, layout=None, load_scan=True, contrast="no-preference"):
        ctx = self.browser.new_context(
            viewport={"width": width, "height": height},
            reduced_motion="reduce" if reduced_motion else "no-preference",
            contrast=contrast,
            device_scale_factor=1,
        )
        self.addCleanup(ctx.close)
        if layout is not None:
            ctx.add_init_script(
                "try{localStorage.setItem('clair.ui.layout.v1',%s)}catch(e){}" % json.dumps(json.dumps(layout)))
        page = ctx.new_page()
        page.goto(f"http://127.0.0.1:{self.port}/")
        if load_scan:
            page.select_option("#savedScans", str(self.scan_id))
            page.wait_for_selector("#tree .tnode", state="attached")   # attaché : l'Explorateur peut être masqué (onglet restauré)
            page.wait_for_selector("#listCard tbody tr", state="attached")   # les lignes du tableau suivent l'arbre d'un tick
        return page

    def kbd_focus(self, page, selector):
        """Focus au clavier : une touche (Maj) précède focus() pour que la modalité soit « clavier » et que
        :focus-visible s'applique. Tab puis Maj+Tab ne ramènerait pas sur un onglet à tabindex=-1."""
        page.keyboard.press("Shift")
        page.focus(selector)
        self.assertTrue(page.evaluate("(s)=>document.activeElement===document.querySelector(s)", selector),
                        f"le focus n'est pas sur {selector}")
        self.assertTrue(page.evaluate("(s)=>document.querySelector(s).matches(':focus-visible')", selector),
                        f"{selector} n'est pas :focus-visible")

    def computed(self, page, selector, prop):
        return page.evaluate("([s,p])=>getComputedStyle(document.querySelector(s)).getPropertyValue(p)",
                             [selector, prop])

    def attr(self, page, selector, name):
        return page.evaluate("([s,n])=>document.querySelector(s).getAttribute(n)", [selector, name])


# ───────────── Task 1 : anneaux de focus ─────────────
class FocusRings(BrowserCase):
    def test_tab_ring_two_tone_and_fits_padding(self):
        page = self.open_page(1280)
        for sel in ('.tab[data-tab="explorer"]', '.tab[data-tab="top"]'):   # actif (doré) ET inactif
            self.kbd_focus(page, sel)
            self.assertEqual(self.computed(page, sel, "outline-style"), "solid", sel)
            width = float(self.computed(page, sel, "outline-width").rstrip("px"))
            offset = float(self.computed(page, sel, "outline-offset").rstrip("px"))
            shadow = self.computed(page, sel, "box-shadow")
            self.assertGreaterEqual(width, 2, sel)
            self.assertNotEqual(shadow, "none", sel)
            spread = float(re.findall(r"-?\d+(?:\.\d+)?px", shadow)[3].rstrip("px"))
            self.assertLessEqual(width + offset + spread, 5, f"{sel} : anneau rogné par .tabs (padding 5px)")

    def test_field_ring(self):
        page = self.open_page(1280)
        for sel in ("#search", "#minSizeUnit", "#rootPath"):
            self.kbd_focus(page, sel)
            self.assertEqual(self.computed(page, sel, "outline-style"), "solid", sel)
            self.assertGreaterEqual(float(self.computed(page, sel, "outline-width").rstrip("px")), 2, sel)

    def test_field_border_token_applied(self):
        page = self.open_page(1280)
        self.assertEqual(self.computed(page, "#search", "border-top-color"), rgb_css(token("--field-border")))


# ───────────── Task 2 : onglets principaux ─────────────
class MainTabs(BrowserCase):
    def test_roles_and_initial_state(self):
        page = self.open_page(1280)
        info = page.evaluate("""()=>{
          const tabs=[...document.querySelectorAll('.tabs[role=tablist] [role=tab]')];
          return {n:tabs.length,
            sel:tabs.filter(t=>t.getAttribute('aria-selected')==='true').map(t=>[t.id,t.getAttribute('tabindex')]),
            others:tabs.filter(t=>t.getAttribute('aria-selected')!=='true').map(t=>t.getAttribute('tabindex')),
            panels:tabs.map(t=>{const p=document.getElementById(t.getAttribute('aria-controls'));
              return p&&p.getAttribute('role')==='tabpanel'&&p.getAttribute('aria-labelledby')===t.id;})}}""")
        self.assertEqual(info["n"], 11)
        self.assertEqual(info["sel"], [["tab-explorer", "0"]])
        self.assertEqual(set(info["others"]), {"-1"})
        self.assertTrue(all(info["panels"]), info["panels"])

    def test_arrows_move_focus_only(self):
        page = self.open_page(1280)
        active = lambda: page.evaluate("document.activeElement.id")
        self.kbd_focus(page, "#tab-explorer")
        page.keyboard.press("ArrowRight")
        self.assertEqual(active(), "tab-duplicates")
        self.assertEqual(self.attr(page, "#tab-explorer", "aria-selected"), "true")
        self.assertFalse(page.evaluate("document.getElementById('explorerView').hidden"))
        for _ in range(10):
            page.keyboard.press("ArrowRight")
        self.assertEqual(active(), "tab-explorer")                 # bouclage
        page.keyboard.press("End")
        self.assertEqual(active(), "tab-favorites")
        page.keyboard.press("Home")
        self.assertEqual(active(), "tab-explorer")
        page.keyboard.press("ArrowLeft")
        self.assertEqual(active(), "tab-favorites")                # bouclage arrière
        self.kbd_focus(page, "#tab-treemap")
        page.keyboard.press("Enter")
        self.assertEqual(self.attr(page, "#tab-treemap", "aria-selected"), "true")
        self.assertEqual(self.attr(page, "#tab-treemap", "tabindex"), "0")
        self.assertEqual(self.attr(page, "#tab-explorer", "aria-selected"), "false")
        self.assertFalse(page.evaluate("document.getElementById('treemapView').hidden"))
        self.assertTrue(page.evaluate("document.getElementById('explorerView').hidden"))

    def test_arrows_do_not_drive_explorer_cursor(self):
        page = self.open_page(1280)
        state = lambda: page.evaluate("""()=>[[...document.querySelectorAll('.tnode.sel')].map(n=>n.id||n.textContent),
                                              document.querySelectorAll('tr.kbd').length]""")
        page.wait_for_selector(".tnode.sel")
        before = state()
        self.kbd_focus(page, "#tab-explorer")
        for k in ("ArrowDown", "ArrowUp", "ArrowRight"):
            page.keyboard.press(k)
        self.assertEqual(state()[1], before[1])
        # le dernier ArrowRight a déplacé le focus sur l'onglet suivant, sans toucher à l'arbre
        self.assertEqual(page.evaluate("document.activeElement.id"), "tab-duplicates")
        self.assertEqual(state()[0], before[0])

    def test_programmatic_click_syncs_aria(self):
        page = self.open_page(1280)
        page.evaluate("document.querySelector('.tab[data-tab=\"top\"]').click()")
        self.assertEqual(self.attr(page, "#tab-top", "aria-selected"), "true")
        self.assertEqual(self.attr(page, "#tab-top", "tabindex"), "0")
        self.assertEqual(self.attr(page, "#tab-explorer", "aria-selected"), "false")
        self.assertEqual(self.attr(page, "#tab-explorer", "tabindex"), "-1")

    def test_restored_tab_has_aria_state(self):
        page = self.open_page(1280, layout={"tab": "treemap"})
        self.assertEqual(self.attr(page, "#tab-treemap", "aria-selected"), "true")
        self.assertEqual(self.attr(page, "#tab-treemap", "tabindex"), "0")
        self.assertEqual(self.attr(page, "#tab-explorer", "aria-selected"), "false")
        self.assertEqual(self.attr(page, "#tab-explorer", "tabindex"), "-1")

    def test_focused_tab_scrolls_into_view_on_narrow_screen(self):
        page = self.open_page(375)
        self.kbd_focus(page, "#tab-explorer")
        page.keyboard.press("End")
        page.wait_for_timeout(300)
        inside = page.evaluate("""()=>{const a=document.getElementById('tab-favorites').getBoundingClientRect(),
          b=document.querySelector('.tabs').getBoundingClientRect();
          return a.left>=b.left-1&&a.right<=b.right+1}""")
        self.assertTrue(inside)

    def test_static_markup(self):
        self.assertNotIn('<nav class="tabs"', HTML)
        self.assertIn('role="tablist" aria-label="Pages statistiques"', HTML)


class ResultAnnouncement(unittest.TestCase):
    def test_dedicated_live_region_and_debounce(self):
        self.assertIn('id="resultLive" role="status" aria-live="polite" aria-atomic="true"', HTML)
        self.assertRegex(HTML, r"\.sr-only\{[^}]*clip")
        self.assertIn("function announceResults", HTML)
        self.assertIn("setTimeout(() => {", HTML[HTML.index("function announceResults"):HTML.index("function renderRows")])
        # le compteur visuel #pageInfo reste muet : une seule zone annonce les résultats
        self.assertNotIn('id="pageInfo" role', HTML)


# ───────────── Task 3 : cartes de Nettoyage ─────────────
class CleanCards(BrowserCase):
    def open_cleanup(self):
        page = self.open_page(1280)
        page.click("#tab-cleanup")
        page.wait_for_selector(".clean-card")
        return page

    def test_roles(self):
        page = self.open_cleanup()
        info = page.evaluate("""()=>{const c=[...document.querySelectorAll('#cleanCards [role=tab]')];
          const on=c.filter(x=>x.getAttribute('aria-selected')==='true');
          return {n:c.length, ids:c.map(x=>x.id), on:on.map(x=>[x.dataset.key,x.getAttribute('tabindex')]),
                  others:c.filter(x=>!on.includes(x)).map(x=>x.getAttribute('tabindex')),
                  panel:[document.getElementById('cleanPanel').getAttribute('role'),
                         document.getElementById('cleanPanel').getAttribute('aria-labelledby')]}}""")
        self.assertEqual(info["n"], 4)
        self.assertEqual(sorted(info["ids"]), sorted(f"clean-tab-{k}" for k in ("big", "old", "empty", "junk")))
        self.assertEqual(len(info["on"]), 1)
        self.assertEqual(info["on"][0][1], "0")
        self.assertEqual(set(info["others"]), {"-1"})
        self.assertEqual(info["panel"], ["tabpanel", f"clean-tab-{info['on'][0][0]}"])

    def test_keyboard_keeps_focus_after_rerender(self):
        page = self.open_cleanup()
        self.kbd_focus(page, "#clean-tab-big")
        page.keyboard.press("ArrowRight")
        self.assertEqual(page.evaluate("document.activeElement.dataset.key"), "old")
        self.assertEqual(self.attr(page, "#clean-tab-old", "aria-selected"), "false")
        page.keyboard.press("Enter")
        page.wait_for_selector(".clean-card.on[data-key=old]")
        self.assertEqual(page.evaluate("document.activeElement.id"), "clean-tab-old")   # pas <body>
        self.assertEqual(self.attr(page, "#clean-tab-old", "tabindex"), "0")
        self.assertEqual(self.attr(page, "#cleanPanel", "aria-labelledby"), "clean-tab-old")


# ───────────── Task 4 : tiroir de filtres ─────────────
class FiltersDrawer(BrowserCase):
    def vis(self, page, sel):
        return page.locator(sel).is_visible()

    def inert(self, page):
        return page.evaluate("document.getElementById('filtersPanel').hasAttribute('inert')")

    def test_closed_below_breakpoint(self):
        for w in (1099, 760, 375):
            page = self.open_page(w)
            self.assertTrue(self.vis(page, "#filtersToggle"), w)
            self.assertEqual(self.attr(page, "#filtersToggle", "aria-expanded"), "false", w)
            self.assertFalse(self.vis(page, "#filtersPanel"), w)
            self.assertTrue(self.inert(page), w)
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), w, f"défilement horizontal à {w}")

    def test_desktop_unchanged_at_1100(self):
        page = self.open_page(1100)
        self.assertFalse(self.vis(page, "#filtersToggle"))
        self.assertTrue(self.vis(page, "#filtersPanel"))
        self.assertFalse(self.inert(page))
        self.assertEqual(self.computed(page, "#filtersPanel", "position"), "sticky")
        self.assertEqual(len(self.computed(page, "#explorerView", "grid-template-columns").split(" ")), 2)

    def test_open_close_flow(self):
        page = self.open_page(1000)
        stored = lambda: page.evaluate("localStorage.getItem('clair.ui.layout.v1')")
        before = stored()
        active = lambda: page.evaluate("document.activeElement.id")
        page.click("#filtersToggle")
        self.assertTrue(self.vis(page, "#filtersPanel"))
        self.assertEqual(self.attr(page, "#filtersToggle", "aria-expanded"), "true")
        self.assertEqual(active(), "filtersPanel")
        page.keyboard.press("Escape")
        page.wait_for_selector("#filtersPanel", state="hidden")
        self.assertEqual(active(), "filtersToggle")
        self.assertEqual(self.attr(page, "#filtersToggle", "aria-expanded"), "false")
        page.click("#filtersToggle")                                  # voile
        page.mouse.click(990, 400)
        page.wait_for_selector("#filtersPanel", state="hidden")
        page.click("#filtersToggle")                                  # bouton Fermer
        page.click("#filtersClose")
        page.wait_for_selector("#filtersPanel", state="hidden")
        self.assertEqual(stored(), before)

    def test_crossing_breakpoint_while_open(self):
        page = self.open_page(1000)
        page.click("#filtersToggle")
        self.assertTrue(self.vis(page, "#filtersPanel"))
        page.set_viewport_size({"width": 1200, "height": 800})
        page.wait_for_function("() => document.getElementById('filtersToggle').getAttribute('aria-expanded') === 'false'")
        self.assertTrue(self.vis(page, "#filtersPanel"))
        self.assertFalse(self.inert(page))
        self.assertFalse(self.vis(page, "#filtersScrim"))
        self.assertEqual(self.attr(page, "#filtersToggle", "aria-expanded"), "false")
        page.set_viewport_size({"width": 1000, "height": 800})
        page.wait_for_selector("#filtersPanel", state="hidden")
        self.assertTrue(self.inert(page))

    def test_reduced_motion_disables_transition(self):
        page = self.open_page(1000, reduced_motion=True)
        self.assertEqual(self.computed(page, "#filtersPanel", "transition-duration"), "0s")


# ───────────── Task 5 : tiroir — modalité, focus, compteur, étiquettes, tactile ─────────────
class FiltersDrawerAccess(BrowserCase):
    DIALOG = ("role", "aria-modal", "aria-label")

    def dialog_attrs(self, page):
        return [self.attr(page, "#filtersPanel", a) for a in self.DIALOG]

    def test_dialog_semantics_only_when_open_in_drawer_mode(self):
        page = self.open_page(1000)
        self.assertEqual(self.dialog_attrs(page), [None, None, None])
        page.click("#filtersToggle")
        self.assertEqual(self.dialog_attrs(page), ["dialog", "true", "Filtres"])
        page.keyboard.press("Escape")
        page.wait_for_selector("#filtersPanel", state="hidden")
        self.assertEqual(self.dialog_attrs(page), [None, None, None])
        page = self.open_page(1280)
        self.assertEqual(self.dialog_attrs(page), [None, None, None])

    def test_focus_trap_skips_disabled_controls(self):
        page = self.open_page(1000)
        page.click("#filtersToggle")
        n = page.evaluate("""()=>[...document.querySelectorAll('#filtersPanel button,#filtersPanel input,#filtersPanel select,#filtersPanel textarea,#filtersPanel a[href]')]
              .filter(e=>!e.disabled&&e.getClientRects().length>0).length""")
        self.assertTrue(page.evaluate("document.getElementById('sfDelete').disabled"))
        inside = "document.getElementById('filtersPanel').contains(document.activeElement)"
        for _ in range(n + 3):
            page.keyboard.press("Tab")
            self.assertTrue(page.evaluate(inside))
            self.assertNotEqual(page.evaluate("document.activeElement.id"), "sfDelete")
        page.focus("#filtersClose")
        page.keyboard.press("Tab")
        self.assertEqual(page.evaluate("document.activeElement.id"), "resetFilters")
        page.focus("#filtersPanel")
        page.keyboard.press("Shift+Tab")
        self.assertEqual(page.evaluate("document.activeElement.id"), "filtersClose")

    def test_page_scroll_locked_while_open_and_released(self):
        page = self.open_page(1000)
        has = lambda: page.evaluate("document.documentElement.classList.contains('drawer-open')")
        ov = lambda: page.evaluate("getComputedStyle(document.documentElement).overflow")
        page.click("#filtersToggle")
        self.assertTrue(has())
        self.assertEqual(ov(), "hidden")
        page.keyboard.press("Escape")
        self.assertFalse(has())
        page.click("#filtersToggle")
        page.set_viewport_size({"width": 1200, "height": 800})
        page.wait_for_function("() => !document.documentElement.classList.contains('drawer-open')")   # l'événement matchMedia est asynchrone
        self.assertNotEqual(ov(), "hidden")

    def test_badge_follows_programmatic_changes(self):
        page = self.open_page(1000)
        state = lambda: (page.evaluate("document.getElementById('filtersCount').hidden"),
                         page.evaluate("document.getElementById('filtersCount').textContent"),
                         self.attr(page, "#filtersToggle", "aria-label"))
        self.assertEqual((state()[0], state()[2]), (True, "Filtres"))
        page.click("#filtersToggle")
        page.fill("#search", "pdf")
        self.assertEqual(state(), (False, "1", "Filtres, 1 actif"))
        page.fill("#minSize", "5")
        page.uncheck("#hideSystem")
        self.assertEqual(state(), (False, "3", "Filtres, 3 actifs"))
        page.click("#resetFilters")                       # ne touche pas hideSystem
        self.assertEqual(state()[1], "1")
        page.check("#hideSystem")
        self.assertEqual(state()[0:2], (True, "0"))
        page.fill("#search", "pdf")
        page.fill("#sfName", "pdfs")
        page.click("#sfSave")
        page.click("#resetFilters")
        self.assertEqual(state()[1], "0")
        page.select_option("#savedFilters", index=1)
        self.assertEqual(state()[1], "1")
        self.assertEqual(page.input_value("#search"), "pdf")

    def test_labels_have_accessible_names(self):
        page = self.open_page(1280)
        for sel in ("#search", "#typeFilter", "#ownerFilter", "#kindFilter"):
            self.assertGreaterEqual(page.evaluate("(s)=>document.querySelector(s).labels.length", sel), 1, sel)
        names = {}
        for sel in ("#minSize", "#maxSize", "#minSizeUnit", "#maxSizeUnit", "#dateFrom", "#dateTo", "#hideSystem"):
            names[sel] = self.attr(page, sel, "aria-label")
            self.assertTrue(names[sel], sel)
        self.assertNotEqual(names["#minSizeUnit"], names["#maxSizeUnit"])

    def test_touch_sizes_in_drawer(self):
        for w in (375, 320):
            page = self.open_page(w)
            page.click("#filtersToggle")
            px = lambda sel, prop: float(self.computed(page, sel, prop).rstrip("px"))
            self.assertGreaterEqual(px("#search", "font-size"), 16, w)
            self.assertGreaterEqual(px("#search", "height"), 40, w)
            self.assertGreaterEqual(px(".filters .field label", "font-size"), 12, w)
            self.assertLessEqual(*page.evaluate("[document.getElementById('filtersPanel').scrollWidth,document.getElementById('filtersPanel').clientWidth]"))

    def test_desktop_sizes_unchanged(self):
        page = self.open_page(1280)
        self.assertEqual(self.computed(page, "#search", "height"), "26px")


# ───────────── Task 6 : audit final des contrastes (corrections issues de l'audit) ─────────────
def css_to_hex(value: str) -> str:
    """Couleur calculée par Chromium (rgb(...) ou color(srgb r g b)) → #rrggbb."""
    nums = [float(x) for x in re.findall(r"[\d.]+", value)[:3]]
    if value.strip().startswith("color(srgb"):
        nums = [x * 255 for x in nums]
    return "#" + "".join(f"{round(x):02x}" for x in nums)


class AuditTokens(unittest.TestCase):
    def test_summary_and_button_border_tokens(self):
        # sous-titre des pages : le fond du bandeau descend jusqu'à #cdc7f8 (dernier arrêt du dégradé)
        for bg in ("#dedafc", "#cdc7f8"):
            self.assertGreaterEqual(contrast(token("--muted-heading"), bg), 4.5, bg)
        # bordure des boutons secondaires : 3:1 sur la page, les cartes et le bandeau de page
        for bg in ("#ffffff", "#f7f6ff", "#ece9ff", "#cdc7f8"):
            self.assertGreaterEqual(contrast(token("--btn-border"), bg), 3.0, bg)


class AuditFixes(BrowserCase):
    def test_secondary_buttons_use_border_token(self):
        page = self.open_page(1280)
        res = page.evaluate("""()=>[...document.querySelectorAll('button.secondary')].filter(b=>b.getClientRects().length)
          .map(b=>[b.id||b.className, b.classList.contains('danger'), getComputedStyle(b).borderTopColor])""")
        self.assertTrue(res)
        normal = [r for r in res if not r[1]]
        self.assertTrue(normal)
        for name, _, col in normal:
            self.assertEqual(col, rgb_css(token("--btn-border")), name)
        for name, _, col in (r for r in res if r[1]):
            self.assertNotEqual(col, rgb_css(token("--btn-border")), name)     # « danger » garde sa bordure rouge

    def test_page_heading_summary_color(self):
        page = self.open_page(1280)
        page.click('.tab[data-tab="top"]')
        self.assertEqual(self.computed(page, ".page-heading p", "color"), rgb_css(token("--muted-heading")))

    def test_explorer_toolbar_is_not_clipped(self):
        """Contrôle visuel : aucun bouton de la barre d'outils ne doit sortir du cadre (« Supprimer » était rogné)."""
        for w in (1280, 1099, 768, 375):
            page = self.open_page(w)
            res = page.evaluate("""()=>{const t=document.querySelector('.toolbar'),tr=t.getBoundingClientRect();
              const out=[...t.children].filter(c=>c.getClientRects().length&&c.getBoundingClientRect().right>tr.right+1).map(c=>c.id||c.className);
              return {scroll:t.scrollWidth,client:t.clientWidth,out}}""")
            self.assertEqual(res["out"], [], f"{w}px : {res}")
            self.assertLessEqual(res["scroll"], res["client"] + 1, f"{w}px : {res}")

    def test_visual_touches(self):
        page = self.open_page(1280)
        self.assertEqual(self.computed(page, ".wm", "opacity"), "0.035")
        self.assertEqual(self.computed(page, "#scanControl", "opacity"), "0.55")
        self.assertEqual(self.computed(page, "#scanControl", "border-top-style"), "solid")
        hero = page.evaluate("""()=>{const b=document.querySelector('.hero .scan-actions .danger'),c=getComputedStyle(b);
          return [c.backgroundColor,c.marginLeft,c.borderTopWidth]}""")
        self.assertEqual(hero, ["rgba(0, 0, 0, 0)", "10px", "1px"])
        d, t = page.evaluate("""()=>[document.querySelector('#deleteBtn').getBoundingClientRect().right,
          document.querySelector('.toolbar').getBoundingClientRect().right]""")
        self.assertGreater(d, t - 20)          # collé au bord droit de la barre
        page.hover("tbody tr >> nth=0")
        self.assertEqual(page.evaluate("()=>getComputedStyle(document.querySelector('tbody tr:hover')).backgroundColor"), "rgb(235, 231, 255)")

    def test_small_screen_touches(self):
        page = self.open_page(375)
        self.assertEqual(self.computed(page, "#filtersToggle", "display"), "flex")
        w = page.evaluate("()=>[document.querySelector('#filtersToggle').getBoundingClientRect().width,document.querySelector('#filtersToggle').parentElement.clientWidth]")
        self.assertAlmostEqual(w[0], w[1], delta=2)
        self.assertIn("blur(2px)", self.computed(page, "#filtersScrim", "backdrop-filter"))
        self.assertIn("linear-gradient", self.computed(page, ".tabs", "background-image"))
        self.assertGreaterEqual(contrast(css_to_hex(self.computed(page, "#favTabCount", "color")), "#e3a62e"), 4.5)

    def test_tree_toggle_color(self):
        page = self.open_page(1280)
        col = css_to_hex(self.computed(page, "#tree .tt", "color"))
        self.assertGreaterEqual(contrast(col, "#e2dffb"), 4.5)

    def test_size_marker_glyphs_have_3_to_1_on_tree_panel(self):
        page = self.open_page(1280)
        cols = page.evaluate("""()=>SIZE_TIERS.map(t=>{const s=document.createElement('span');s.className='szm';s.style.setProperty('--c',t.color);
          document.body.appendChild(s);const c=getComputedStyle(s).color;s.remove();return [t.label,c]})""")
        self.assertEqual(len(cols), 6)
        for label, c in cols:
            self.assertGreaterEqual(contrast(css_to_hex(c), "#e2dffb"), 3.0, label)


class UsageUpdates(BrowserCase):
    def test_sticky_checkbox_and_name_columns(self):
        page = self.open_page(1280)
        info = page.evaluate("""()=>{const sc=document.querySelector('#listCard .table-scroll');sc.scrollLeft=300;
          const c1=document.querySelector('#listCard tbody tr td:nth-child(1)').getBoundingClientRect(),
                c2=document.querySelector('#listCard tbody tr td:nth-child(2)').getBoundingClientRect(),
                h2=document.querySelector('#listCard thead th:nth-child(2)').getBoundingClientRect(), s=sc.getBoundingClientRect();
          return {scrollable:sc.scrollWidth>sc.clientWidth, left1:c1.left-s.left, left2:c2.left-s.left, w1:c1.width, hleft:h2.left-s.left}}""")
        self.assertTrue(info["scrollable"])
        self.assertAlmostEqual(info["left1"], 0, delta=2)                 # case à cocher collée à gauche
        self.assertAlmostEqual(info["left2"], info["w1"], delta=2)        # « Nom » juste à côté
        self.assertAlmostEqual(info["hleft"], info["w1"], delta=2)        # et son en-tête aussi

    def test_active_filter_chips(self):
        page = self.open_page(1280)
        self.assertTrue(page.is_hidden("#activeChips"))
        page.fill("#search", "pdf"); page.fill("#minSize", "10")
        page.evaluate("applyFilters()")
        labels = page.eval_on_selector_all("#activeChips button", "b=>b.map(x=>x.textContent)")
        self.assertEqual(len(labels), 2, labels)
        self.assertTrue(any("pdf" in l for l in labels) and any("10" in l for l in labels))
        page.click("#activeChips button >> nth=0")
        self.assertEqual(page.input_value("#search"), "")
        self.assertEqual(page.eval_on_selector_all("#activeChips button", "b=>b.length"), 1)
        self.assertTrue(page.evaluate("document.activeElement.closest('#activeChips')!==null"))   # le focus reste dans les pastilles
        page.click("#activeChips button")
        self.assertTrue(page.is_hidden("#activeChips"))

    def test_more_menu_on_small_screens(self):
        page = self.open_page(375)
        self.assertTrue(page.is_visible("#moreBtn"))
        self.assertFalse(page.is_visible("#favAddBtn"))
        page.click("#moreBtn")
        self.assertEqual(page.get_attribute("#moreBtn", "aria-expanded"), "true")
        for i in ("favAddBtn", "exportBtn", "openBtn"):
            self.assertTrue(page.is_visible("#" + i), i)
        page.keyboard.press("Escape")
        self.assertTrue(page.is_hidden("#moreMenu"))
        self.assertTrue(page.evaluate("document.activeElement.id==='moreBtn'"))
        page.set_viewport_size({"width": 1280, "height": 800})                 # retour au bureau : boutons à leur place
        self.assertTrue(page.is_hidden("#moreBtn"))
        self.assertTrue(page.evaluate("document.querySelector('#exportBtn').parentElement.classList.contains('toolbar')"))

    def test_active_tab_in_address(self):
        page = self.open_page(1280)
        page.click('.tab[data-tab="top"]')
        self.assertEqual(page.evaluate("location.hash"), "#top")
        page.click('.tab[data-tab="explorer"]')
        self.assertEqual(page.evaluate("location.hash"), "")
        page.evaluate("location.hash='#extensions'")
        page.wait_for_function("document.querySelector('.tab.active').dataset.tab==='extensions'")
        page.reload(); page.wait_for_selector(".tab.active")
        self.assertEqual(page.evaluate("document.querySelector('.tab.active').dataset.tab"), "extensions")

    def test_site_colored_scrollbars(self):
        css = INDEX.read_text(encoding="utf-8") if "INDEX" in globals() else Path(__file__).resolve().parents[1].joinpath("index.html").read_text(encoding="utf-8")
        self.assertIn("::-webkit-scrollbar-thumb{background:linear-gradient(#7466f2,#4a3cc8)", css)
        self.assertIn(".toolbar{scrollbar-width:auto}", css)      # sinon Chromium ignore les ::-webkit-scrollbar de cette barre
        self.assertGreaterEqual(contrast("#7466f2", "#ece9ff"), 3.0)
        self.assertGreaterEqual(contrast("#4a3cc8", "#ece9ff"), 3.0)



# ───────────── Task 7 : rattrapage palette héritée (audit de contraste) ─────────────
class HeritageColorContrast(unittest.TestCase):
    """Vérification statique des correctifs de couleurs héritées (non-violettes)."""
    def test_fav_star_contrast(self):
        # étoile favoris (gris foncé, ≥ 4.5:1 sur blanc et fonds clairs)
        block = final_block()
        m = re.search(r'\.fav-star\{color:(#[0-9a-fA-F]{6})\}', block)
        self.assertTrue(m, ".fav-star non trouvée dans le bloc a11y")
        col = m.group(1).lower()
        self.assertGreaterEqual(contrast(col, "#ffffff"), 4.5, f"fav-star {col} vs blanc")
        self.assertGreaterEqual(contrast(col, "#f7f6ff"), 4.5, f"fav-star {col} vs fond clair")
        # étoile favoris active (or foncé, ≥ 4.5:1)
        m2 = re.search(r'\.fav-star\.is-fav\{color:(#[0-9a-fA-F]{6})\}', block)
        self.assertTrue(m2, ".fav-star.is-fav non trouvée")
        col2 = m2.group(1).lower()
        self.assertGreaterEqual(contrast(col2, "#ffffff"), 4.5, f"fav-star.is-fav {col2} vs blanc")
    
    def test_local_badge_contrast(self):
        # badge TRAITEMENT LOCAL (vert renforcé, ≥ 4.5:1 sur blanc)
        block = final_block()
        m = re.search(r'\.local\{color:(#[0-9a-fA-F]{6})\}', block)
        self.assertTrue(m, ".local non trouvé dans le bloc a11y")
        col = m.group(1).lower()
        self.assertGreaterEqual(contrast(col, "#ffffff"), 4.5, f".local {col} vs blanc")
    
    def test_danger_button_border(self):
        # boutons danger : bordure renforcée (≥ 3:1 pour composant non-texte selon WCAG 2.2)
        block = final_block()
        m = re.search(r'button\.danger.*?\{.*?border-color:(#[0-9a-fA-F]{6})', block, re.S)
        self.assertTrue(m, "button.danger border-color non trouvée")
        border = m.group(1).lower()
        self.assertGreaterEqual(contrast(border, "#ffffff"), 3.0, f"danger border {border} vs blanc")
        # ctx-item.danger : texte renforcé
        m2 = re.search(r'\.ctx-item\.danger\{color:(#[0-9a-fA-F]{6})\}', block)
        self.assertTrue(m2, ".ctx-item.danger non trouvé")
        col = m2.group(1).lower()
        self.assertGreaterEqual(contrast(col, "#ffffff"), 4.5, f"ctx-item.danger {col} vs blanc")


@unittest.skipUnless(HAS_PLAYWRIGHT, "playwright absent")
class HeritageColorBrowser(BrowserCase):
    """Tests navigateur pour les corrections de palette héritée."""
    def test_fav_star_rendered_contrast(self):
        page = self.open_page(1280)
        # créer un élément .fav-star temporaire pour lire la couleur calculée
        col = page.evaluate("""()=>{
            const btn = document.createElement('button');
            btn.className = 'fav-star';
            btn.textContent = '☆';
            document.body.appendChild(btn);
            const c = getComputedStyle(btn).color;
            btn.remove();
            return c;
        }""")
        # convertir rgb(...) en hex et vérifier le ratio
        col_hex = css_to_hex(col)
        self.assertGreaterEqual(contrast(col_hex, "#ffffff"), 4.5, 
                                f".fav-star rendu {col_hex} vs blanc")
    
    def test_danger_button_border_rendered(self):
        page = self.open_page(1280)
        # bouton #stopBtn (danger) : lire la bordure
        border_col = page.evaluate("""()=>{
            const btn = document.getElementById('stopBtn');
            return getComputedStyle(btn).borderTopColor;
        }""")
        border_hex = css_to_hex(border_col)
        self.assertGreaterEqual(contrast(border_hex, "#ffffff"), 3.0,
                                f"danger button border {border_hex} vs blanc")


if __name__ == "__main__":
    unittest.main()


# ───────────── onglet « Changements » et couleurs du treemap ─────────────
CONTRAST_JS = """()=>{const lin=c=>{c/=255;return c<=.04045?c/12.92:((c+.055)/1.055)**2.4};
  const lum=s=>{const m=s.match(/\\d+/g).map(Number);return .2126*lin(m[0])+.7152*lin(m[1])+.0722*lin(m[2])};
  const cr=(a,b)=>{const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
  let worst=99,n=0;
  document.querySelectorAll('#tmBox .tm-cell:not(.other)').forEach(c=>{const cs=getComputedStyle(c);
    for(const col of cs.backgroundImage.match(/rgb\\([^)]*\\)/g)){worst=Math.min(worst,cr(cs.color,col))}n++});
  return {worst,n}}"""


@unittest.skipUnless(HAS_PLAYWRIGHT, "playwright absent")
class TreemapColorsWithoutComparison(BrowserCase):
    """Un seul scan : pas de comparaison possible, le mode « évolution » retombe sur la taille et le dit."""

    def test_modes_keep_text_readable_and_legend_explains(self):
        page = self.open_page(1280, 1000)
        page.click("#tab-treemap")
        page.wait_for_selector("#tmBox .tm-cell")
        for mode in ("type", "size", "evo"):
            page.select_option("#tmColor", mode)
            got = page.evaluate(CONTRAST_JS)
            self.assertGreater(got["n"], 0)
            self.assertGreaterEqual(got["worst"], 4.5, f"mode {mode} : texte illisible sur une partie du dégradé")
            self.assertTrue(page.evaluate("document.getElementById('tmLegend').textContent.trim().length>0"))
        self.assertIn("Aucune analyse précédente", page.inner_text("#tmLegend"))
        # chaque case porte un dégradé interne, pas une couleur plate
        self.assertIn("linear-gradient", page.evaluate("getComputedStyle(document.querySelector('#tmBox .tm-cell:not(.other)')).backgroundImage"))

    def test_changes_tab_explains_when_nothing_to_compare(self):
        page = self.open_page(1280, 900)
        page.click("#tab-changes")
        page.wait_for_selector("#chgEmpty strong")
        self.assertIn("Pas encore de comparaison", page.inner_text("#chgEmpty"))
        self.assertEqual(page.evaluate("document.querySelectorAll('#chgRows tr').length"), 0)


@unittest.skipUnless(HAS_PLAYWRIGHT, "playwright absent")
class ChangesWithComparison(BrowserCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        root = Path(cls.tmp.name) / "arbre"
        (root / "alpha" / "b.log").write_bytes(b"x" * 6000)         # 4000 → 6000 : grossit
        (root / "beta" / "e.bin").write_bytes(b"x" * 1000)          # 70000 → 1000 : rétrécit
        (root / "beta" / "nouveau.txt").write_bytes(b"x" * 300)     # nouveau
        status, payload = cls.http("POST", "/api/refresh", {"path": str(root), "exclusions": {}})
        assert status == 200, payload
        for _ in range(200):
            _, p = cls.http("GET", f"/api/job/{cls.scan_id}")
            if json.loads(p)["status"] == "done":
                break
            time.sleep(0.05)

    def test_tab_lists_filters_and_opens_in_explorer(self):
        page = self.open_page(1280, 1000)
        page.click("#tab-changes")
        page.wait_for_selector("#chgRows tr")
        txt = lambda sel: page.inner_text(sel).strip()
        self.assertEqual((txt("#chgNAll"), txt("#chgNUp"), txt("#chgNDown"), txt("#chgNNew")), ("3", "1", "1", "1"))
        names = lambda: page.evaluate("[...document.querySelectorAll('#chgRows .name-text')].map(e=>e.textContent)")
        self.assertEqual(names(), ["b.log", "nouveau.txt", "e.bin"])            # plus forte hausse d'abord
        page.click('#chgCards [data-st="down"]')
        page.wait_for_function("()=>document.querySelectorAll('#chgRows tr').length===1")
        self.assertEqual(names(), ["e.bin"])
        self.assertEqual(self.attr(page, '#chgCards [data-st="down"]', "aria-pressed"), "true")
        self.assertEqual(self.attr(page, '#chgCards [data-st="all"]', "aria-pressed"), "false")
        page.click('#chgCards [data-st="all"]')
        page.fill("#chgQ", "ext:log")
        page.wait_for_function("()=>document.querySelectorAll('#chgRows tr').length===1")
        self.assertEqual(names(), ["b.log"])
        page.click("#chgRows tr")                                               # ouvre le dossier du fichier dans l'Explorateur
        page.wait_for_function("()=>document.getElementById('explorerView').hidden===false")
        self.assertEqual(self.attr(page, "#tab-explorer", "aria-selected"), "true")

    def test_treemap_evolution_colors_and_contrast(self):
        page = self.open_page(1280, 1000)
        page.click("#tab-changes")
        page.wait_for_selector("#chgRows tr")
        page.click("#chgTreemap")                                               # bouton « Voir dans le treemap »
        page.wait_for_selector("#tmBox .tm-cell")
        self.assertEqual(page.eval_on_selector("#tmColor", "e=>e.value"), "evo")
        legend = page.inner_text("#tmLegend")
        self.assertIn("nouveau", legend)
        self.assertNotIn("Aucune analyse précédente", legend)
        got = page.evaluate(CONTRAST_JS)
        self.assertGreaterEqual(got["worst"], 4.5)
        # la cellule « beta » a grossi/rétréci : un dossier est coloré par son évolution, pas en brun uniforme
        colors = page.evaluate("[...document.querySelectorAll('#tmBox .tm-cell:not(.other)')].map(c=>getComputedStyle(c).backgroundImage)")
        self.assertGreater(len(set(colors)), 1)



# ───────────── Task 6 : contraste renforcé (prefers-contrast: more) ─────────────
class HighContrastTokens(unittest.TestCase):
    def test_prefers_contrast_more_tokens(self):
        # texte discret : AAA (7:1) sur ses fonds habituels (arbre, cartes claires)
        for bg in ("#e2dffb", "#f7f6ff", "#ece9ff"):
            self.assertGreaterEqual(contrast(hc_token("--muted"), bg), 7.0, bg)
        self.assertGreaterEqual(contrast(hc_token("--muted"), "#cdc7f8"), 4.5)   # bandeau foncé : AA
        for bg in ("#dedafc", "#cdc7f8"):
            self.assertGreaterEqual(contrast(hc_token("--muted-heading"), bg), 4.5, bg)
        # bordures : 3:1 minimum, partout où elles s'affichent
        for bg in ("#ffffff", "#fbfcfa", "#ece9ff", "#cdc7f8"):
            self.assertGreaterEqual(contrast(hc_token("--field-border"), bg), 3.0, bg)
            self.assertGreaterEqual(contrast(hc_token("--btn-border"), bg), 3.0, bg)
        # plus sombres que les valeurs par défaut : le renforcement est réel
        for t in ("--muted", "--muted-heading", "--field-border", "--btn-border", "--focus-light"):
            self.assertGreater(contrast(hc_token(t), "#ffffff"), contrast(token(t), "#ffffff"), t)
        # bordures épaissies dans le même bloc
        hc = final_block()[final_block().find("prefers-contrast:more"):]
        self.assertIn("border-width:2px", hc)
        self.assertEqual(hc.count("border-width:2px"), 2)

    def test_default_block_untouched(self):
        # hors prefers-contrast: more, les jetons par défaut ne bougent pas
        self.assertEqual(token("--muted"), "#5f56a8")
        self.assertEqual(token("--field-border"), "#7f75c9")
        self.assertEqual(token("--btn-border"), "#6d62bf")


@unittest.skipUnless(HAS_PLAYWRIGHT, "playwright absent")
class HighContrastBrowser(BrowserCase):
    def test_darker_tokens_and_thicker_borders(self):
        page = self.open_page(1280, contrast="more")
        # champs : bordure assombrie et doublée
        self.assertEqual(self.computed(page, "#search", "border-top-color"), rgb_css(hc_token("--field-border")))
        self.assertEqual(self.computed(page, "#search", "border-top-width"), "2px")
        # boutons secondaires : bordure du jeton, 2 px (visible au bureau, hors tiroir)
        info = page.evaluate("""()=>{const b=document.getElementById('resetFilters');
          const c=getComputedStyle(b);return [c.borderTopColor,c.borderTopWidth]}""")
        self.assertEqual(info[0], rgb_css(hc_token("--btn-border")))
        self.assertEqual(info[1], "2px")
        # textes discrets assombris
        self.assertEqual(self.computed(page, ".page-heading p", "color"), rgb_css(hc_token("--muted-heading")))
        col = css_to_hex(self.computed(page, "#tree .tt", "color"))
        self.assertEqual(col, hc_token("--muted"))

    def test_no_preference_unchanged(self):
        page = self.open_page(1280)
        self.assertEqual(self.computed(page, "#search", "border-top-color"), rgb_css(token("--field-border")))
        self.assertEqual(self.computed(page, "#search", "border-top-width"), "1px")
