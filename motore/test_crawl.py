#!/usr/bin/env python3
"""crawl.js and the sidi.js guard on a fake page (bench/pagina.html), offline.

The page is served by Playwright on https://bench.test/PTOF/pagina (page.route): no network, no
portal. Needs Playwright with Chromium:

    python3 motore/test_crawl.py
"""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import impronte as catalogo  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

URL = "https://bench.test/PTOF/pagina"


@unittest.skipUnless(sync_playwright, "Playwright not installed")
class Crawl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.ctx = self.browser.new_context(accept_downloads=True)
        self.page = self.ctx.new_page()
        self.requests = []
        html = (HERE / "bench" / "pagina.html").read_text()

        def serve(route):
            self.requests.append(route.request.url)
            if route.request.url == URL:
                route.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
            else:
                route.abort()
        self.page.route("**/*", serve)
        self.page.goto(URL)
        self.page.add_script_tag(content=(HERE / "sidi.js").read_text())
        self.page.add_script_tag(content=(HERE / "crawl.js").read_text())
        self.summary = self.page.evaluate("SIDI.crawl('bench/pagina')")
        self.rec = self.page.evaluate("SIDI.catalogo('bench/pagina')")
        self.campi = {(f["n"] or f.get("id") or f["l"]): f for f in self.rec["campi"]}

    def tearDown(self):
        self.ctx.close()

    def test_summary_is_short(self):
        self.assertEqual(self.summary["key"], "bench/pagina")
        self.assertIsInstance(self.summary["campi"], int)   # counts only, never the record

    def test_the_side_menu_is_read_outside_the_fingerprint(self):
        """Every side-menu entry, so `catalogo.py check` can hold the menu to PAGINE; a commented-out
        entry is not in the DOM, and the menu is not the page's structure."""
        self.assertEqual(self.rec["menuVoci"], [{"p": "curricolo/04", "t": "Curricolo di Istituto"},
                                                {"p": "curricolo/06", "t": "Ampliamento dell'offerta formativa"}])
        senza = {k: v for k, v in self.rec.items() if k != "menuVoci"}
        self.assertEqual(catalogo.impronte(senza), catalogo.impronte(self.rec))
        html = (HERE / "bench" / "pagina.html").read_text()
        self.assertEqual([p for p, _ in catalogo.menu_html(html)], ["curricolo/04", "curricolo/06"])

    def test_attachment_slots_in_page_order(self):
        self.assertEqual(self.rec["allegati"], ["Piano di prova.pdf", ""])
        html = (HERE / "bench" / "pagina.html").read_text()
        self.assertEqual(catalogo.allegati_html(html), ["Piano di prova.pdf", ""])

    def test_rav_pairs_read_outside_the_fingerprint(self):
        """«Priorità desunte dal RAV»: each pair's hidden texts, number, area code and year (its div's
        class), for rav_sintesi.py; the school's data, so neither fingerprint moves."""
        self.assertNotIn("coppie", self.rec)   # a page with none: no key
        self.page.evaluate("""() => {
          const m = document.querySelector('form') || document.body;
          for (const [a, n, p, t] of [[21, 101, 'Migliorare gli esiti.', 'Ridurre i voti bassi.'], [25, 103, 'Il clima.', '']]) {
            const d = document.createElement('div');
            d.className = 'row divCoppia 202627 ' + a; d.id = 'coppiaPT-' + a + '-' + n;
            d.innerHTML = '<input type="hidden" name="textAreaPriorita-' + a + '-' + n + '">' +
              (t ? '<input type="hidden" name="textAreaTraguardi-' + a + '-' + n + '">' : '');
            m.appendChild(d);
            d.querySelector('[name^=textAreaPriorita]').value = p;
            if (t) d.querySelector('[name^=textAreaTraguardi]').value = t;
          }
        }""")
        self.page.evaluate("SIDI.crawl('bench/coppie')")
        rec = self.page.evaluate("SIDI.catalogo('bench/coppie')")
        self.assertEqual(rec["coppie"], [
            {"area": 21, "n": 101, "anno": "202627", "priorita": "Migliorare gli esiti.", "traguardo": "Ridurre i voti bassi."},
            {"area": 25, "n": 103, "anno": "202627", "priorita": "Il clima.", "traguardo": ""}])
        self.assertEqual(catalogo.impronte(rec), catalogo.impronte(self.rec))   # the same page before the pairs
        self.assertEqual(rec["campi"], self.rec["campi"])

    def test_header_never_read(self):
        self.assertNotIn("UTENTE DI PROVA", json.dumps(self.rec))

    def test_label_from_title_block_and_required(self):
        f = self.campi["titolo"]
        self.assertEqual(f["l"], "Titolo dell'iniziativa")
        self.assertTrue(f.get("req"))
        self.assertEqual(f["max"], 100)
        self.assertEqual(f["len"], len("Leggere insieme"))

    def test_label_for_and_select_options(self):
        self.assertEqual(self.campi["referente"]["l"], "Referente")
        f = self.campi["ordine"]
        self.assertEqual(f["k"], "select")
        self.assertEqual(f["opt"], ["-- Seleziona --", "Primaria", "Secondaria"])

    def test_checkbox_text_after_and_group(self):
        boxes = [f for f in self.rec["campi"] if f["n"] == "lista[].flag"]
        self.assertEqual({f["l"] for f in boxes}, {"Informatica", "Scienze"})
        self.assertTrue(all(f["g"] == "Laboratori" for f in boxes))
        self.assertEqual([f.get("on") for f in boxes if f["l"] == "Informatica"], [1])

    def test_hidden_block_and_script(self):
        f = self.campi["reteScelta"]
        self.assertEqual(f["blk"], "#bloccoRete")
        self.assertIs(f["vis"], False)
        self.assertTrue(f.get("js"))

    def test_repeated_rows_merge(self):
        f = self.campi["righe[].posti"]
        self.assertEqual((f["x"], f["pieni"]), (2, 1))
        self.assertIn("righe[].id", self.rec["nascosti"])

    def test_grid_choices_carry_their_row(self):
        radios = [f for f in self.rec["campi"] if f["n"].startswith("rsp_AMB")]
        self.assertEqual({(f["n"], f["l"], f["righe"][0]) for f in radios if f["v"] == "PR"},
                         {("rsp_AMB|001|1|1", "Presente", "Wi-Fi"), ("rsp_AMB|001|2|1", "Presente", "Aule flessibili")})
        f = self.campi["lista[].checked"]
        self.assertEqual((f["x"], f["on"]), (2, 1))
        self.assertEqual(f["righe"], ["1. · valorizzazione delle competenze linguistiche",
                                      "2. · potenziamento delle competenze matematiche"])
        self.assertNotIn("righe", self.campi["righe[].posti"])   # a number box: not a choice
        f = self.campi["aree[].rows[].flag"]   # a block, not a table row: the PdM's divCoppia
        self.assertEqual(f["righe"], ["Priorità Migliorare gli esiti in italiano", "Priorità Ridurre la variabilità tra le classi"])
        self.assertNotIn("righe", self.campi["lista[].flag"])   # labelled boxes side by side: the label is enough

    def test_modal_field(self):
        f = self.campi["numPosti"]
        self.assertEqual(f["mod"], "modalAggiungi")

    def test_voci(self):
        v = {x["k"]: x for x in self.rec["voci"]}
        self.assertTrue(v["BEN|001|1|1"]["on"])
        self.assertEqual(v["BEN|001|1|1"]["stato"], "Presente a regime")
        self.assertIsNone(v["BEN|001|2|1"].get("on"))
        self.assertEqual(v["BEN|001|1|1"]["max"], {"apr": 4000})   # the voce's own text limit
        self.assertIsNone(v["BEN|001|2|1"].get("max"))

    def test_limit_from_a_data_attribute_is_outside_the_fingerprint(self):
        f = self.campi["sintesi"]
        self.assertEqual(f.get("maxd"), 1500)
        self.assertIsNone(f.get("max"))
        bare = json.loads(json.dumps(self.rec))
        for x in bare["campi"]:
            x.pop("maxd", None)
        for x in bare["voci"]:
            x.pop("max", None)
        self.assertEqual(catalogo.impronte(bare)[0], catalogo.impronte(self.rec)[0])
        self.assertEqual(self.rec["statiVoce"][1:], ["Presente a regime", "In fase di attivazione"])

    def test_guard_verdicts(self):
        a = {x["t"] or x.get("d"): x for x in self.rec["azioni"]}
        self.assertFalse(a["Ampliamento"].get("guard"))
        self.assertFalse(a["modifica"].get("guard"))
        self.assertIn("new empty item", a["Nuova iniziativa"]["guard"])
        self.assertIn("save or delete", a["Salva"]["guard"])
        self.assertIn("delete", a["fa fa-trash"]["guard"])
        self.assertIn("Salva sezione", a["Salva sezione"]["guard"])

    def test_notes_tables_limits(self):
        self.assertTrue(any("campi obbligatori" in n for n in self.rec["note"]))
        self.assertEqual(self.rec["tabelle"][0], {"col": ["Classe", "Posti"], "righe": 2})
        self.assertTrue(self.rec.get("limiti"))

    def test_fingerprint_ignores_values_not_labels(self):
        fp, st = self.rec["fp"], self.rec["statoFp"]
        self.page.evaluate("document.getElementById('referente').value = 'Una docente'")
        self.page.evaluate("SIDI.crawl('bench/pagina')")
        r2 = self.page.evaluate("SIDI.catalogo('bench/pagina')")
        self.assertEqual(r2["fp"], fp)
        self.assertNotEqual(r2["statoFp"], st)
        self.page.evaluate("document.querySelector('label[for=referente]').textContent = 'Docente referente'")
        self.page.evaluate("SIDI.crawl('bench/pagina')")
        r3 = self.page.evaluate("SIDI.catalogo('bench/pagina')")
        self.assertNotEqual(r3["fp"], fp)
        d = catalogo.diff(self.rec, r3)
        self.assertIn("struttura", d)

    def test_crawl_clicks_and_sends_nothing(self):
        self.page.evaluate("SIDI.crawl('bench/pagina')")
        self.assertEqual(self.requests, [URL])
        self.assertEqual(self.page.evaluate("SIDI.blocked.length"), 0)
        self.assertEqual(self.page.url, URL)

    def test_guard_stops_save_and_fetch(self):
        self.page.click("#but-salva")
        self.page.click("input[type=submit]")
        self.page.evaluate("fetch('/PTOF/ajax/x').catch(() => 0)")
        self.assertEqual(self.page.evaluate("SIDI.blocked.length"), 3)
        self.assertEqual(self.requests, [URL])

    def test_title_skips_the_site_banner(self):
        self.assertEqual(self.rec["titolo"], "Pagina di prova")

    def test_crawl_session_paste_is_enough_to_crawl(self):
        """sidi_paste.py --crawl-session and --crawl, as pasted in the pane: same record."""
        import subprocess
        paste = lambda *a: subprocess.run([sys.executable, str(HERE / "sidi_paste.py"), *a],
                                          capture_output=True, text=True, check=True).stdout
        page = self.ctx.new_page()
        page.route("**/*", lambda route: route.fulfill(status=200, content_type="text/html; charset=utf-8",
                   body=(HERE / "bench" / "pagina.html").read_text()) if route.request.url == URL else route.abort())
        page.goto(URL)
        page.evaluate("sessionStorage.clear()")
        self.assertIn("SIDI ready", page.evaluate(paste("--crawl-session")))
        self.assertIn("crawl ready", page.evaluate(paste("--crawl")))
        page.evaluate("SIDI.crawl('bench/pagina')")
        rec = page.evaluate("SIDI.catalogo('bench/pagina')")
        self.assertEqual(catalogo.impronte(rec), catalogo.impronte(self.rec))
        self.assertEqual(page.evaluate("SIDI.PAGINE"), None)   # the data tables stayed out
        page.close()

    def test_dove_reads_and_installs_nothing(self):
        import subprocess
        js = subprocess.run([sys.executable, str(HERE / "sidi_paste.py"), "--dove"], capture_output=True,
                            text=True, check=True).stdout
        out = self.page.evaluate(js)
        self.assertEqual(out["stato"], "altro")
        self.assertNotIn("?", out["url"])
        self.assertEqual(out["catalogo"], 1)
        self.assertEqual(self.requests, [URL])

    def test_export_as_text_comes_back_whole(self):
        """The fallback when the pane drops the download: tagged gzip parts, rebuilt by catalogo.py."""
        self.assertIn("SIDI.allow", self.page.evaluate("SIDI.catalogoTesto()"))
        self.page.evaluate("SIDI.allow('catalogo')")
        info = self.page.evaluate("SIDI.catalogoTesto()")
        self.assertEqual(info["pagine"], 1)
        self.assertFalse(self.page.evaluate("SIDI.allowed.catalogo"))   # one export per OK
        parti = [self.page.evaluate(f"SIDI.catalogoParte({i})") for i in range(1, info["parti"] + 1)]
        self.assertTrue(all(p.startswith("SIDICAT ") for p in parti))
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            t = Path(d) / "sessione.jsonl"   # as a transcript holds them: inside JSON strings
            t.write_text("\n".join(json.dumps({"content": [{"type": "text", "text": json.dumps(p)}]}) for p in parti))
            _, raw = catalogo.ricostruisci([t])
        self.assertEqual([p["key"] for p in json.loads(raw)["pagine"]], ["bench/pagina"])
        self.assertEqual(self.requests, [URL])

    def test_editor_limits_are_read(self):
        self.assertIsNone(self.rec.get("editor"))   # no Summernote on the bench page
        self.page.evaluate("""() => {
            window.jQuery = { summernote: { options: { maxTextLength: 0, cleaner: { limitChars: 0 } } } };
            const d = document.createElement('div'); d.className = 'note-editor';
            document.getElementById('frm').appendChild(d); }""")
        self.page.evaluate("SIDI.crawl('bench/pagina')")
        rec = self.page.evaluate("SIDI.catalogo('bench/pagina')")
        self.assertEqual(rec["editor"], {"maxTextLength": 0, "limitChars": 0})
        self.assertEqual(catalogo.editori({"bench/pagina": rec}), [])
        rec["editor"]["limitChars"] = 4000
        self.assertEqual(len(catalogo.editori({"bench/pagina": rec})), 1)

    def test_export_needs_allow_then_saves_one_file(self):
        self.assertIn("SIDI.allow", self.page.evaluate("SIDI.catalogoEsporta()"))
        self.page.evaluate("SIDI.allow('catalogo')")
        with self.page.expect_download() as dl:
            self.page.evaluate("SIDI.catalogoEsporta()")
        d = dl.value
        self.assertRegex(d.suggested_filename, r"^sidi-catalogo-\d{4}-\d{2}-\d{2}\.json$")
        data = json.loads(Path(d.path()).read_text())
        self.assertEqual([p["key"] for p in data["pagine"]], ["bench/pagina"])
        self.assertEqual(catalogo.private_hits(json.dumps(data), ["UTENTE"]), [])
        self.assertFalse(self.page.evaluate("SIDI.allowed.catalogo"))   # one export per OK
        self.assertEqual(self.requests, [URL])


if __name__ == "__main__":
    unittest.main()
