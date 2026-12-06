#!/usr/bin/env python3
"""compila.js and the guard's one-Salva allow, on a fake page (bench/compila.html), offline.

The page is served by Playwright on https://bench.test/PTOF/compila (page.route): no network, no
portal. A POST to the form's action is caught by the route and answered with a stub page, so a
save is seen without leaving the machine. Needs Playwright with Chromium:

    python3 motore/test_compila.py
"""
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
import sys  # noqa: E402
sys.path.insert(0, str(HERE))

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

URL = "https://bench.test/PTOF/compila"
VOCE = "BEN|001|2|1"
PAGINA = {"chiave": "bench/compila", "passi": [
    {"voce": VOCE, "fa": "voce", "spunta": True, "stato": "Presente a regime",
     "approfondimento": "<p>Il team antibullismo è formato dal Dirigente.</p>"},
    {"campo": {"n": "summernoteDescrizione"}, "fa": "html", "valore": "<p>La scuola promuove il <b>benessere</b>.</p>"},
    {"campo": {"n": "referente"}, "fa": "testo", "valore": "Funzione strumentale Area 4"},
    {"campo": {"n": "ordine"}, "fa": "scegli", "valore": "Secondaria"},
    {"campo": {"n": "raccordo", "v": "S"}, "fa": "scegli", "valore": "S"},
]}


@unittest.skipUnless(sync_playwright, "Playwright not installed")
class Compila(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()

    def setUp(self):
        self.ctx = self.browser.new_context()
        self.page = self.ctx.new_page()
        self.posts = []
        html = (HERE / "bench" / "compila.html").read_text()

        def serve(route):
            req = route.request
            if req.method == "POST":
                self.posts.append((req.url, req.post_data))
                route.fulfill(status=200, content_type="text/html", body="<title>salvato</title>")
            elif req.url == URL:
                route.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
            else:
                route.abort()
        self.page.route("**/*", serve)
        self.page.goto(URL)
        for f in ("sidi.js", "crawl.js", "compila.js"):
            self.page.add_script_tag(content=(HERE / f).read_text())

    def tearDown(self):
        self.ctx.close()

    def applica(self, pagina=PAGINA):
        return self.page.evaluate("(p) => COMPILA.applica(p)", pagina)

    def home(self, riga="Triennio di riferimento: 2025 - 2028 Anno di Aggiornamento 2026/27 Stato: IN LAVORAZIONE Versione: 2"):
        # the PTOF home's line, as the portal prints it, in the fake page
        self.page.evaluate("""(r) => { let d = document.getElementById('riga-home');
            if (!d) { d = document.createElement('div'); d.id = 'riga-home'; document.querySelector('#main-container').prepend(d); }
            d.textContent = r; }""", riga)

    def controlla(self, ptof=None):
        return self.page.evaluate("(p) => COMPILA.controllaPiano(p)", ptof or {"triennio": "2025 - 2028", "anno": "2026/27"})

    def test_fills_every_box_and_reads_it_back(self):
        r = self.applica()
        self.assertTrue(r["ok"], r)
        self.assertEqual(r["fatti"], len(PAGINA["passi"]))
        got = self.page.evaluate("""() => ({
            tick: document.querySelector('.chk-voce').checked,
            shown: document.querySelector('.tendina-voce').style.display !== 'none',
            stato: document.querySelector('select.sta-voce').value,
            apr: document.querySelector('input[name^=apr_]').value,
            editor: document.querySelector('.note-editable').innerHTML,
            ordine: document.getElementById('ordine').value,
            raccordo: document.querySelector('input[name=raccordo]:checked').value })""")
        self.assertEqual(got, {"tick": True, "shown": True, "stato": "R", "apr": PAGINA["passi"][0]["approfondimento"],
                               "editor": PAGINA["passi"][1]["valore"], "ordine": "MM", "raccordo": "S"})
        self.assertEqual(self.posts, [])   # filling never sends

    def test_stops_on_a_box_it_cannot_name_once(self):
        bad = {"chiave": "x", "passi": [{"campo": {"n": "nessuno"}, "fa": "testo", "valore": "x"}]}
        r = self.applica(bad)
        self.assertFalse(r["ok"])
        self.assertIn("no box named", r["errore"])
        twice = {"chiave": "x", "passi": [{"campo": {"k": "radio"}, "fa": "scegli", "valore": "S"}]}
        self.assertIn("2 boxes named", self.applica(twice)["errore"])
        novoce = {"chiave": "x", "passi": [{"voce": "BEN|009|9|1", "fa": "voce", "spunta": True}]}
        self.assertIn("no voce BEN|009|9|1", self.applica(novoce)["errore"])

    def test_read_back_takes_the_portals_paragraph_breaks(self):
        # The portal saves «<p>a</p><p>b</p>» as «<p>a</p> \n<p>b</p>»: still the same text
        passo = {"campo": {"n": "summernoteDescrizione"}, "fa": "html", "valore": "<p>Periodo: 2026/27.</p><p>Le classi.</p>"}
        self.page.evaluate("() => { document.querySelector('.note-editable').innerHTML = '<p>Periodo: 2026/27.</p> \\n<p>Le classi.</p>'; }")
        r = self.page.evaluate("(p) => COMPILA.rileggi(p)", {"chiave": "x", "passi": [passo]})
        self.assertTrue(r["ok"], r)
        r = self.page.evaluate("(p) => COMPILA.rileggi(p)", {"chiave": "x", "passi": [dict(passo, valore="<p>Periodo: 2026/28.</p>")]})
        self.assertFalse(r["ok"], r)

    def test_wrong_option_is_an_error(self):
        bad = {"chiave": "x", "passi": [{"campo": {"n": "ordine"}, "fa": "scegli", "valore": "Infanzia"}]}
        r = self.applica(bad)
        self.assertIn("no option «Infanzia»", r["errore"])

    def test_rehearsal_salva_would_send_and_sends_nothing(self):
        self.assertTrue(self.applica()["ok"])
        r = self.page.evaluate("COMPILA.salva({prova: true})")
        self.assertTrue(r["salverebbe"], r)
        self.assertEqual(r["errori"], [])
        self.assertEqual(self.posts, [])

    def test_rehearsal_shows_the_pages_own_refusal(self):
        missing = {"chiave": "x", "passi": [{"voce": VOCE, "fa": "voce", "spunta": True}]}   # ticked, no Stato
        self.assertTrue(self.applica(missing)["ok"])
        r = self.page.evaluate("COMPILA.salva({prova: true})")
        self.assertFalse(r["salverebbe"])
        self.assertTrue(any("Selezionare lo stato" in e for e in r["errori"]), r)

    def test_salva_sends_once_after_a_clean_applica(self):
        self.home()
        self.assertTrue(self.controlla()["ok"])
        self.assertTrue(self.applica()["ok"])
        self.page.evaluate("sessionStorage.ptofAnteprimaScaricata = '2026-12-06T10:00:00Z'")   # a preview read before
        with self.page.expect_navigation():
            self.page.evaluate("() => { COMPILA.salva(); }")
        self.assertEqual(len(self.posts), 1)
        # a save after the preview makes it stale: Pubblica will ask for a new one
        self.assertFalse(self.page.evaluate("!!sessionStorage.ptofAnteprimaScaricata"))
        url, body = self.posts[0]
        self.assertTrue(url.endswith("/PTOF/curricolo/salva/19"), url)
        self.assertIn("referente=Funzione+strumentale+Area+4", body)
        self.assertEqual(self.page.title(), "salvato")
        salvati = self.page.evaluate("JSON.parse(sessionStorage.sidiSalvati)")
        self.assertEqual([x["pagina"] for x in salvati], ["bench/compila"])

    def test_salva_refused_until_the_plan_is_checked(self):
        self.home()
        self.assertTrue(self.applica()["ok"])
        r = self.page.evaluate("COMPILA.salva()")
        self.assertFalse(r["salvato"])
        self.assertIn("not checked in this tab", r["errore"])
        self.assertEqual(self.posts, [])

    def test_the_plan_check_reads_triennio_anno_and_stato(self):
        self.assertIn("no «Triennio", self.controlla()["errore"])   # not the home
        self.home()
        r = self.controlla({"triennio": "2025-2028", "anno": "2026/27"})   # spaces round the dash: the same
        self.assertTrue(r["ok"], r)
        self.assertEqual((r["anno"], r["stato"]), ("2026/27", "IN LAVORAZIONE"))
        self.assertTrue(self.page.evaluate("!!sessionStorage.ptofPianoControllato"))
        r = self.controlla({"triennio": "2025 - 2028", "anno": "2027/28"})   # another year: refused, and the pass is gone
        self.assertFalse(r["ok"])
        self.assertIn("anno 2026/27", r["diversi"][0])
        self.assertFalse(self.page.evaluate("!!sessionStorage.ptofPianoControllato"))
        self.home("Triennio di riferimento: 2022 - 2025 Anno di Aggiornamento 2024/25 Stato: PUBBLICATO Versione: 3")
        r = self.controlla()
        self.assertFalse(r["ok"])
        self.assertEqual(len(r["diversi"]), 3, r)
        self.assertIn("PUBBLICATO", r["diversi"][2])
        self.assertIn("ptof", self.page.evaluate("COMPILA.controllaPiano({})")["errore"])

    def test_salva_refused_without_a_clean_applica(self):
        r = self.page.evaluate("COMPILA.salva()")
        self.assertFalse(r["salvato"])
        self.assertEqual(self.posts, [])

    def test_the_allow_never_opens_pulisci_or_a_deleting_form(self):
        r = self.page.evaluate("""() => {
            SIDI.allow('salva');
            document.getElementById('but-pulisci').click();
            document.getElementById('form-elimina').submit();
            return {blocked: SIDI.blocked.map((b) => b.why), still: SIDI.allowed.salva};
        }""")
        self.assertEqual(len(r["blocked"]), 2, r)
        self.assertTrue(r["still"])          # neither spent the allow
        self.assertEqual(self.posts, [])

    def test_apri_scheda_opens_one_new_record(self):
        self.page.on("dialog", lambda d: self.fail("a dialog reached the user: " + d.message))
        with self.page.expect_navigation():
            self.page.evaluate("() => { COMPILA.apriScheda('PRT|001|1|1'); }")
        self.assertEqual(len(self.posts), 1)
        self.assertTrue(self.posts[0][0].endswith("/PTOF/curricolo/dettaglio/attivita-voce/20/PRT/001/1/1/0"), self.posts[0][0])

    def test_apri_scheda_opens_a_saved_one_by_its_title(self):
        """A scheda already listed under that title opens through its pencil (…/5), never a second
        Aggiungi; an unknown title is a new one (…/0)."""
        self.page.on("dialog", lambda d: self.fail("a dialog reached the user: " + d.message))
        with self.page.expect_navigation():
            self.page.evaluate("() => { COMPILA.apriScheda('PRT|001|1|1', 'VECCHIA attività'); }")
        self.assertEqual(len(self.posts), 1)
        self.assertTrue(self.posts[0][0].endswith("/attivita-voce/20/PRT/001/1/1/5"), self.posts[0][0])

    def test_the_pencil_allow_opens_only_its_own_id(self):
        r = self.page.evaluate("""() => {
            SIDI.allow('aggiungi'); SIDI.allowed.aggiungi = '5';
            window.confirm = () => true;
            document.querySelector('.apri-attivita[data-attivita="0"]').click();   // not the one named
            const f = document.getElementById('frmAttivitaVoce');
            f.action = '/PTOF/curricolo/dettaglio/attivita-voce/20/PRT/001/1/1/5/salva';
            f.submit();
            SIDI.allowed.aggiungi = 'x5';
            f.action = '/PTOF/curricolo/dettaglio/attivita-voce/20/PRT/001/1/1/x5';
            f.submit();
            return SIDI.blocked.map((b) => b.why);
        }""")
        self.assertEqual(len(r), 3, r)
        self.assertEqual(self.posts, [])

    def test_the_aggiungi_allow_never_deletes_an_activity(self):
        r = self.page.evaluate("""() => {
            SIDI.allow('aggiungi');
            window.confirm = () => true;
            document.querySelector('.elimina-attivita').click();
            const f = document.getElementById('frmAttivitaVoce');
            f.action = '/PTOF/curricolo/dettaglio/attivita-voce/20/PRT/001/1/1/5/elimina';
            f.submit();
            return {blocked: SIDI.blocked.map((b) => b.why), still: SIDI.allowed.aggiungi};
        }""")
        self.assertEqual(len(r["blocked"]), 2, r)
        self.assertTrue(r["still"])
        self.assertEqual(self.posts, [])

    # ---- a new record found again once saved (COMPILA.apriNuovo with the plan's ritrova)
    LISTA = """<table id="lista-nuovi">
      <tr><td>Rete di scopo</td><td><a href="#" data-progrete="1"><i class="fa fa-pencil-square-o"></i></a></td></tr>
      <tr><td>Convenzione con il Comune</td><td><a href="#" data-progrete="4"><i class="fa fa-pencil-square-o"></i></a>
          <a href="#" data-progrete-elimina="4"><i class="fa fa-trash"></i></a></td></tr>
      <tr><td>Referente Orientamento e Continuità</td><td><a href="#" class="btn-detail-riga-fzg" data-cod="005" data-prg="9"><i class="fa fa-pencil-square-o"></i></a></td></tr>
      <tr><td>Docente tutor</td><td><a href="#" class="btn-detail-riga-fzg" data-cod="005" data-prg="13"><i class="fa fa-pencil-square-o"></i></a></td></tr>
      <tr><td>Docente tutor</td><td><a href="#" class="btn-detail-riga-fzg" data-cod="003" data-prg="2"><i class="fa fa-pencil-square-o"></i></a></td></tr>
      <tr><td>Piattaforma ELISA</td><td><a href="#" class="btn-dettaglio-pfpd"><input type="hidden" name="item" value="7"><i class="fa fa-pencil-square-o"></i></a></td></tr>
      <tr><td>Registro online</td><td><a href="#" class="btn-detail-servizio-offerto"><i class="fa fa-pencil-square-o"></i></a></td></tr>
      <tr><td>Monitoraggio assenze con messagistica</td><td><a href="#" class="btn-detail-servizio-offerto"><i class="fa fa-pencil-square-o"></i></a></td></tr>
      <tr><td>Prevenire la dispersione scolastica: riconoscere…</td><td><a href="#" data-prgattivita="6"><i class="fa fa-pencil-square-o"></i></a></td></tr>
    </table>
    <a href="#" data-progrete="0" class="btn btn-default">Aggiungi Rete/convenzione</a>"""

    def lista(self):
        self.page.evaluate("(h) => document.querySelector('#main-container').insertAdjacentHTML('beforeend', h)", self.LISTA)

    def ritrova(self, r):
        return self.page.evaluate("(r) => COMPILA.ritrova(r)", r)

    def test_ritrova_finds_a_saved_row_by_its_first_cell(self):
        self.lista()
        self.assertEqual(self.ritrova({"link": "progrete", "titolo": "Convenzione con il  COMUNE"}),
                         [{"titolo": "Convenzione con il Comune", "valore": "4"}])
        # the group's own rows only (dati), with their {cod, prg}
        self.assertEqual([x["valore"] for x in self.ritrova({"link": ".btn-detail-riga-fzg", "titolo": "Docente tutor", "dati": {"cod": "005"}})],
                         [{"cod": "005", "prg": "13"}])
        # a class link by its hidden item, or by its place when it has none
        self.assertEqual(self.ritrova({"link": ".btn-dettaglio-pfpd", "titolo": "Piattaforma ELISA"})[0]["valore"], "7")
        self.assertEqual(self.ritrova({"link": ".btn-detail-servizio-offerto", "titolo": "Monitoraggio assenze con messagistica"})[0]["valore"], "#2")
        # a list that cuts a long title
        self.assertEqual(len(self.ritrova({"link": "prgattivita", "titolo": "Prevenire la dispersione scolastica: riconoscere i segnali e intervenire in tempo"})), 1)

    def test_ritrova_is_exact_not_contained(self):
        """«Referente Orientamento» is not the row «Referente Orientamento e Continuità»; the Aggiungi
        (data 0) and the trash are never a saved row."""
        self.lista()
        self.assertEqual(self.ritrova({"link": ".btn-detail-riga-fzg", "titolo": "Referente Orientamento", "dati": {"cod": "005"}}), [])
        self.assertEqual(self.ritrova({"link": "progrete", "titolo": "Aggiungi Rete/convenzione"}), [])

    def test_apri_nuovo_opens_the_saved_row_not_a_second_record(self):
        self.lista()
        r = self.page.evaluate("COMPILA.apriNuovo('progrete', {link: 'progrete', titolo: 'Convenzione con il Comune'})")
        self.assertTrue(r["aperta"], r)
        self.assertEqual(r["esistente"], "4")
        self.assertTrue(self.page.evaluate("window.__sidiOpened === true"))   # through SIDI.open, the guard's

    def test_apri_nuovo_opens_the_blank_form_when_the_list_has_none(self):
        self.lista()
        r = self.page.evaluate("COMPILA.apriNuovo('progrete', {link: 'progrete', titolo: 'Una rete nuova'})")
        self.assertTrue(r["aperta"], r)
        self.assertIsNone(r["esistente"])
        self.assertFalse(self.page.evaluate("!!window.__sidiOpened"))

    def test_read_back_never_opens_the_blank_form(self):
        self.lista()
        r = self.page.evaluate("COMPILA.apriNuovo('progrete', {link: 'progrete', titolo: 'Una rete nuova'}, {soloEsistente: true})")
        self.assertFalse(r["aperta"])
        self.assertIn("did not land", r["errore"])
        self.assertEqual(self.page.evaluate("SIDI.blocked.length"), 0)
        r = self.page.evaluate("COMPILA.apriNuovo('progrete', null, {soloEsistente: true})")
        self.assertFalse(r["aperta"])

    def test_two_saved_rows_with_one_title_stop(self):
        self.lista()
        self.page.evaluate("""() => document.querySelector('#lista-nuovi').insertAdjacentHTML('beforeend',
            '<tr><td>Rete di scopo</td><td><a href="#" data-progrete="7">x</a></td></tr>')""")
        r = self.page.evaluate("COMPILA.apriNuovo('progrete', {link: 'progrete', titolo: 'Rete di scopo'})")
        self.assertFalse(r["aperta"])
        self.assertIn("2 saved rows", r["errore"])
        self.assertFalse(self.page.evaluate("!!window.__sidiOpened"))

    def test_apri_scheda_unknown_voce(self):
        r = self.page.evaluate("COMPILA.apriScheda('PRT|009|1|1')")
        self.assertFalse(r["aperta"])
        self.assertEqual(self.posts, [])

    def test_label_contains(self):
        ids = self.page.evaluate("(c) => COMPILA.trova(c)", {"l~": "ORDINE di"})
        self.assertEqual([x["n"] for x in ids], ["ordine"], ids)
        self.assertEqual(self.page.evaluate("(c) => COMPILA.trova(c)", {"l~": "ordine di classe"}), [])
        radio = self.page.evaluate("(c) => COMPILA.trova(c)", {"q~": "raccordo con il", "v": "S"})
        self.assertEqual([(x["n"], x["v"]) for x in radio], [("raccordo", "S")])
        stato = self.page.evaluate("(c) => COMPILA.trova(c)", {"q~": "stato di attuazione"})
        self.assertEqual([x["k"] for x in stato], ["select"], stato)
        self.assertIn("Raccordo con il territorio", self.page.evaluate("COMPILA.scheda()")["titoli"])

    def test_coppia_by_its_div_or_its_hidden_number(self):
        """A RAV pair: div.divCoppia#coppiaPT-<area>-<pair> (Ampliamento) or, on the scheda attività, a
        div.divCoppia with no id after the hidden …numPrtTrg holding the pair (read 6 December 2026)."""
        self.page.evaluate("""() => document.querySelector('form').insertAdjacentHTML('beforeend', `
            <div class="divCoppia" id="coppiaPT-2-32"><input type="checkbox" name="prioritaStrategiche.aree[].rows[].checked" value="true"></div>
            <input type="hidden" name="prioritaStrategiche.aree[0].rows[0].numPrtTrg" value="36">
            <div class="divCoppia"><input type="checkbox" name="prioritaStrategiche.aree[0].rows[0].checked" value="true"></div>
            <input type="hidden" name="prioritaStrategiche.aree[0].rows[1].numPrtTrg" value="37">
            <div class="divCoppia"><input type="checkbox" name="prioritaStrategiche.aree[0].rows[1].checked" value="true"></div>`)""")
        for coppia, nome in ((32, "prioritaStrategiche.aree[].rows[].checked"), (36, "prioritaStrategiche.aree[0].rows[0].checked"),
                             (37, "prioritaStrategiche.aree[0].rows[1].checked")):
            self.assertEqual(self.page.evaluate("(c) => COMPILA.trova(c).length", {"coppia": coppia}), 1, coppia)
            r = self.applica({"chiave": "bench/compila", "passi": [{"campo": {"coppia": coppia}, "fa": "spunta", "valore": True}]})
            self.assertTrue(r["ok"], r)
            ticked = self.page.evaluate("() => [...document.querySelectorAll('.divCoppia input:checked')].map((x) => x.name)")
            self.assertEqual(ticked, [nome], coppia)
            self.page.evaluate("() => document.querySelectorAll('.divCoppia input').forEach((x) => { x.checked = false; })")
        self.assertEqual(self.page.evaluate("(c) => COMPILA.trova(c).length", {"coppia": 35}), 0)

    def test_accanto_by_several_hidden_codes(self):
        """Rows whose boxes share name and label, told apart by the codes beside them (Inclusione's
        risorse interne: groupCod and codTip, read on the page's copy 6 December 2026)."""
        self.page.evaluate("""() => document.querySelector('form').insertAdjacentHTML('beforeend', [['01', '01'], ['03', '01'], ['03', '02'], ['04', '01']]
            .map(([g, c], i) => `<div class="riga"><input type="hidden" name="risorseInterne.lista[${i}].groupCod" value="${g}">
              <input type="hidden" name="risorseInterne.lista[${i}].codTip" value="${c}">
              <label><input type="checkbox" name="risorseInterne.lista[${i}].checked" value="true"> Attività individualizzate</label></div>`).join(''))""")
        trova = lambda spec: self.page.evaluate("(c) => COMPILA.trova(c).map((x) => x.n)", {"accanto": spec})
        self.assertEqual(trova("groupCod=03&codTip=01"), ["risorseInterne.lista[].checked"])
        self.assertEqual(len(trova("groupCod=03")), 2)
        self.assertEqual(trova("groupCod=05&codTip=01"), [])
        r = self.applica({"chiave": "bench/compila", "passi": [
            {"campo": {"accanto": "groupCod=04&codTip=01"}, "fa": "spunta", "valore": True}]})
        self.assertTrue(r["ok"], r)
        self.assertEqual(self.page.evaluate("() => [...document.querySelectorAll('.riga input:checked')].map((x) => x.name)"),
                         ["risorseInterne.lista[3].checked"])

    def test_sostituisci_finds_the_words_however_the_box_holds_them(self):
        """The guide quotes the printed PTOF (straight apostrophes, one space); the box may hold curly
        ones, line breaks, &nbsp; or tags between the words (the BES and UNESCO reti)."""
        self.page.evaluate("""() => document.querySelector('form').insertAdjacentHTML('beforeend',
            '<textarea name="appr">I percorsi di quest\\u2019accordo porteranno all\\u2019apertura di uno sportello\\ndi ascolto, al fine di aiutare.</textarea>')""")
        passo = {"campo": {"n": "appr"}, "fa": "sostituisci",
                 "da": "I percorsi di quest'accordo porteranno all'apertura di uno sportello di ascolto",
                 "valore": "È attivo uno sportello di ascolto"}
        r = self.applica({"chiave": "bench/compila", "passi": [passo]})
        self.assertTrue(r["ok"], r)
        self.assertEqual(self.page.evaluate("() => document.querySelector('[name=appr]').value"),
                         "È attivo uno sportello di ascolto, al fine di aiutare.")
        r = self.applica({"chiave": "bench/compila", "passi": [passo]})   # done: a second run changes nothing
        self.assertTrue(r["ok"], r)
        r = self.applica({"chiave": "bench/compila", "passi": [dict(passo, da="parole che non ci sono", valore="x")]})
        self.assertFalse(r["ok"], r)

    def test_fingerprint_in_the_page_is_the_catalogues(self):
        import impronte as catalogo
        recs = catalogo.stored()
        js = self.page.evaluate("(rr) => Object.fromEntries(Object.entries(rr).map(([k, r]) => [k, COMPILA.impronta(r)]))", recs)
        diversi = [k for k, r in recs.items() if js[k] != catalogo.impronte(r)[0]]
        self.assertEqual(diversi, [])
        self.assertGreater(len(recs), 50)

    def test_identities_are_the_catalogues(self):
        ids = self.page.evaluate("(c) => COMPILA.trova(c)", {"n": "ordine"})
        self.assertEqual(len(ids), 1)
        self.assertEqual(ids[0]["k"], "select")


if __name__ == "__main__":
    unittest.main()
