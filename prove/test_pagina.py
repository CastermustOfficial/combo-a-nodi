"""La pagina vera in Chrome: importare con file, trascinando e incollando, correggere una carta, calcolare e vedere il grafo,
simulare molte mani, confrontare due versioni del mazzo.
Servono playwright e Chrome. In locale, se mancano, la prova viene saltata; nella CI è obbligatoria."""
import base64, os, re, shutil, tempfile, threading, unittest
from http.server import ThreadingHTTPServer
from unittest import mock
from comune import ESEMPIO, RADICE, c, finto_mazzo, impronte, png
import app
try: from playwright.sync_api import sync_playwright
except ImportError:
    if os.environ.get("CI"): raise
    sync_playwright = None

EVENTO = """([b64,nome,tipo,come])=>{const b=Uint8Array.from(atob(b64),c=>c.charCodeAt(0)),d=new DataTransfer();d.items.add(new File([b],nome,{type:tipo}));
 dispatchEvent(come==="paste"?new ClipboardEvent("paste",{clipboardData:d,bubbles:true,cancelable:true}):new DragEvent("drop",{dataTransfer:d,bubbles:true,cancelable:true}))}"""

@unittest.skipIf(sync_playwright is None, "playwright non installato")
class Pagina(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        try: cls.br = cls.pw.chromium.launch(channel="chrome", args=["--no-sandbox"])
        except Exception as x:
            cls.pw.stop()
            if os.environ.get("CI"): raise
            raise unittest.SkipTest("Chrome non disponibile: %s" % str(x).splitlines()[0])
        cls.tmp = tempfile.TemporaryDirectory()
        mazzi = os.path.join(cls.tmp.name, "mazzi"); os.makedirs(mazzi)     # mai i mazzi salvati da chi lancia le prove
        shutil.copy(os.path.join(RADICE, "decks", "Esempio EROE.json"), mazzi)
        cls.finti = [mock.patch.object(app, "DECKS", mazzi), mock.patch.object(app, "LEARNED", os.path.join(cls.tmp.name, "apprese.json")), mock.patch.object(app, "image", lambda code: b"")]
        for f in cls.finti: f.start()
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), app.H); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        ids = impronte()[0]; cls.codici = ESEMPIO["main"][:12] + ESEMPIO["extra"][:3]; cls.indici = [ids.index(x) for x in cls.codici]
        cls.immagine = png(*finto_mazzo(cls.indici))
    @classmethod
    def tearDownClass(cls):
        cls.br.close(); cls.pw.stop(); cls.srv.shutdown(); cls.srv.server_close(); [f.stop() for f in cls.finti]; cls.tmp.cleanup()

    def setUp(self):
        self.p = self.br.new_page(viewport={"width": 1500, "height": 900}, locale="it-IT"); self.errori = []; self.p.on("pageerror", lambda e: self.errori.append(str(e)))
        self.p.goto("http://127.0.0.1:%d/" % self.srv.server_port); self.p.wait_for_selector("#deck .pezzo")
    def tearDown(self): self.p.close(); self.assertEqual(self.errori, [])
    def manda(self, dati, nome, tipo, come): self.p.evaluate(EVENTO, [base64.b64encode(dati).decode(), nome, tipo, come])
    def mazzo(self): return self.p.evaluate("[stato.deck.main,stato.deck.extra]")

    def test_pagina_vuota_in_ordine(self):
        """All'apertura la mano sta in fondo e l'invito a scegliere le carte sopra, senza coprirsi; nella vista Gioca niente esce dallo schermo."""
        lati = lambda s: self.p.evaluate("s => { const r = document.querySelector(s).getBoundingClientRect(); return [r.top, r.bottom, r.right] }", s)
        a, b = lati("#empty p"), lati("#pedana"); self.assertLess(a[1], b[0]); self.assertAlmostEqual(b[1], 900, delta=1); self.assertGreater(b[0], 600)
        for lingua in ("it", "en"):
            with self.subTest(lingua):
                self.p.select_option("#lingua", lingua); self.p.click("[data-vista=gioca]")
                if self.p.is_visible("#pescagioca"): self.p.click("#pescagioca")
                self.p.wait_for_selector("#manogioco button", timeout=60000); self.assertLessEqual(lati("#gara")[1], lati("#zone")[0]); self.assertLessEqual(lati("#zone")[1], lati("#domanda")[0])
                self.assertEqual(self.p.evaluate("[...document.querySelectorAll('#comandigioco *')].filter(e => e.getBoundingClientRect().right > innerWidth).length"), 0)
        self.p.evaluate("localStorage.clear()")

    def test_screenshot_in_tre_modi(self):
        for come in ("paste", "drop", "file"):
            with self.subTest(come):
                if come == "file": self.p.click("#imp"); self.p.set_input_files("#file", {"name": "mazzo.png", "mimeType": "image/png", "buffer": self.immagine})
                else: self.manda(self.immagine, "mazzo.png", "image/png", come)
                self.p.wait_for_function("document.querySelector('#miss').textContent.includes('Tutte sicure')", timeout=60000)
                self.p.click("#doimp"); self.p.wait_for_function("!document.querySelector('#dlg').open")
                self.assertEqual(self.mazzo(), [self.codici[:12], self.codici[12:]])

    def test_ydk_trascinato(self):
        self.manda(b"#main\n89631139\n89631139\n#extra\n23995346\n", "Il mio.ydk", "", "drop")
        self.p.wait_for_function("document.querySelector('#miss').textContent==='Elenco pronto.'"); self.p.click("#doimp"); self.p.wait_for_function("!document.querySelector('#dlg').open")
        self.assertEqual(self.mazzo(), [[89631139] * 2, [23995346]]); self.assertEqual(self.p.input_value("#dname"), "Il mio")

    def test_carta_dubbia_corretta_e_imparata(self):
        px, W, H = finto_mazzo(self.indici[:3]); b = bytearray(px)
        for y in range(30 + 33, 30 + 86):                      # la prima carta diventa un'illustrazione sconosciuta
            for x in range(25 + 12, 25 + 74): q = (y * W + x) * 3; b[q:q + 3] = bytes(((x * 7 + y * 3) % 256, (x * y) % 256, (y * 11) % 256))
        strana = png(bytes(b), W, H); self.manda(strana, "a.png", "image/png", "paste")
        self.p.wait_for_selector("#rev .q.dub"); self.assertEqual(self.p.locator("#rev .q.dub").count(), 1)
        self.p.click("#doimp"); self.assertTrue(self.p.evaluate("document.querySelector('#dlg').open")); self.assertIn("da controllare", self.p.inner_text("#miss"))
        self.p.click("#rev .q.dub"); self.p.fill("#pq", "Drago Bianco Occhi Blu"); self.p.click("#pf [data-k='89631139']")
        self.assertEqual(self.p.locator("#rev .q.dub").count(), 0); self.p.click("#doimp"); self.p.wait_for_function("!document.querySelector('#dlg').open")
        self.assertEqual(self.mazzo()[0][0], 89631139)
        self.p.reload(); self.p.wait_for_selector("#deck .pezzo"); self.manda(strana, "a.png", "image/png", "paste")
        self.p.wait_for_function("document.querySelector('#miss').textContent.includes('Tutte sicure')", timeout=60000)

    def test_carta_dubbia_non_confermata_resta_fuori(self):
        px, W, H = finto_mazzo(self.indici[:3]); b = bytearray(px)
        for y in range(30 + 33, 30 + 86):
            for x in range(25 + 12, 25 + 74): q = (y * W + x) * 3; b[q:q + 3] = bytes(((x * 5) % 256, (x + y * 13) % 256, (x * y * 3) % 256))
        self.manda(png(bytes(b), W, H), "a.png", "image/png", "drop"); self.p.wait_for_selector("#rev .q.dub")
        self.p.click("#doimp"); self.p.click("#doimp"); self.p.wait_for_function("!document.querySelector('#dlg').open"); self.assertEqual(self.mazzo(), [self.codici[1:3], []])

    def test_immagine_senza_carte(self):
        self.manda(png(bytes(300 * 200 * 3), 300, 200), "nero.png", "image/png", "paste"); self.p.wait_for_function("document.querySelector('#miss').textContent.startsWith('Non trovo carte')")

    def pesca(self, *nomi):
        for n in nomi: self.p.click("#deck button[data-c='%d']" % c(n))
    def linea(self, *nomi, precisione="rapida"):
        self.pesca(*nomi); self.p.select_option("#depth", precisione); self.p.click("#go"); self.p.wait_for_selector(".nodo.fine", timeout=180000)

    def test_calcolo_e_grafo(self):
        self.linea("E - Emergency Call", "Elemental HERO Liquid Soldier", "Polymerization")
        L = self.p.evaluate("stato.res.lines[0]"); self.assertEqual(self.p.locator(".nodo:not(.ramo):not(.fine)").count(), len(L["steps"]))
        self.assertEqual(self.p.inner_text("#mf .quanto"), ("%.1f" % L["v"]).replace(".", ","))
        k = self.p.locator("[data-b]").first; prima = self.p.locator(".nodo.ferma").count(), self.p.locator("#wires path").count()
        k.click(); dopo = self.p.locator(".nodo.ferma").count(), self.p.locator("#wires path").count()
        self.assertEqual(abs(dopo[0] - prima[0]), 1); self.assertEqual(abs(dopo[1] - prima[1]), 2)        # un filo e un nastro per ogni seconda strada

    def test_nastro_largo_quanto_il_campo(self):
        """All'ultima carta il nastro è spesso in proporzione al valore finale."""
        self.linea("E - Emergency Call", "Elemental HERO Liquid Soldier", "Polymerization")
        alto = self.p.evaluate("document.querySelector(`#wires path[fill='var(--lapis)']`).getBBox().height"); L = self.p.evaluate("stato.res.lines")
        m = max(v for l in L for v in [l["v"], l.get("chance", {}).get("max", 0), *(s["v"] for s in l["steps"]), *(b["v"] for b in l["branches"])]); g = max(L[0]["v"], L[0]["start"], *(s["v"] for s in L[0]["steps"]))
        self.assertAlmostEqual(alto, max(5, g / m * 116), delta=1.5)

    def test_pescata(self):
        """La giocata che pesca dice la media e gli estremi, e le copie uguali non si ripetono."""
        self.linea("Pot of Duality", "Solemn Judgment", "Ash Blossom & Joyous Spring", "Elemental HERO Neos")
        i, L = next((i, L) for i, L in enumerate(self.p.evaluate("stato.res.lines")) if "chance" in L); self.p.click("#tabs [data-l='%d']" % i)
        t = self.p.inner_text("#mf"); it = lambda v: ("%.1f" % v).replace(".", ","); self.assertIn("su %d pescate va da %s a %s" % (L["chance"]["n"], it(L["chance"]["min"]), it(L["chance"]["max"])), t.replace("\n", " "))
        self.assertEqual(self.p.locator(".nodo:not(.ramo) .caso").count(), 1); self.assertEqual(self.p.locator("#wires path[fill='var(--lapis-chiaro)']").count(), 1)

    def test_molte_carte_diventano_miniature(self):
        r = self.p.evaluate("""async () => { const { ottiene } = await import('/grafo.js'); const [a, b, c] = stato.deck.main.filter((x, i, l) => l.indexOf(x) === i);
          return [ottiene({ res: [['ban', a], ['ban', b], ['ban', c], ['ban', c], ['draw', a], ['draw', a]] }), ottiene({ res: [['hand', a]] })] }""")
        self.assertIn("Bandisci 4 carte", r[0]); self.assertEqual(r[0].count("Peschi"), 1); self.assertIn("2 ", r[0].split("Peschi")[1]); self.assertNotIn("mucchio", r[1])

    def test_handtrap_attese(self):
        D = app.E.DROLL; self.p.click("#apriattese"); self.p.fill("[data-attesa='%d']" % D, "0"); self.p.click("#fineattese"); self.p.reload(); self.p.wait_for_selector("#deck .pezzo")
        self.linea("E - Emergency Call", "Elemental HERO Liquid Soldier", "Polymerization"); carte = {b["card"] for L in self.p.evaluate("stato.res.lines") for b in L["branches"]}
        self.assertIn(app.E.ASH, carte); self.assertNotIn(D, carte)
        self.p.click("#apriattese"); self.p.click("#ripristina"); self.assertEqual(self.p.input_value("[data-attesa='%d']" % D), "80"); self.p.click("#fineattese")

    def test_quinta_evocazione(self):
        """Il nodo della quinta evocazione, e solo quello, avverte che può entrare Nibiru."""
        self.linea("Mask Change", "Elemental HERO Liquid Soldier", "Pot of Duality", "A Hero Lives", "Miracle Fusion")
        for i, L in enumerate(self.p.evaluate("stato.res.lines")):
            self.p.click("#tabs [data-l='%d']" % i); quinta = next((s["n"] for s in L["steps"] if s["sum"] >= 5), None)
            segnati = self.p.evaluate("[...document.querySelectorAll('.nodo:not(.ramo) .sopra em')].map(e => [e.closest('.nodo').id, e.textContent])")
            if quinta is None: self.assertEqual(segnati, [])
            else: self.assertEqual([x for x, _ in segnati], ["m%d" % quinta]); self.assertIn("Nibiru", segnati[0][1])
        self.assertTrue(any(s["sum"] >= 5 for L in self.p.evaluate("stato.res.lines") for s in L["steps"]))

    def simula(self):
        self.p.click("[data-vista='statistiche']"); self.p.evaluate("document.querySelector('#quante').innerHTML = '<option>10</option>'")

    def test_statistica(self):
        self.simula(); self.p.click("#simula"); self.p.wait_for_function("document.querySelector('#msgsim').textContent.startsWith('Fatto')", timeout=500000)
        t = self.p.inner_text("#verdetto .verdetto"); m = re.match(r"Su 10 mani, (\d+) \(\d+%\) fanno campo e (\d+) \(\d+%\) reggono", t); self.assertTrue(m, t)
        self.p.click("#tuttemani summary"); self.p.wait_for_selector("#tuttemani tbody tr"); self.assertEqual(self.p.locator("#tuttemani tbody tr").count(), 10)
        righe = self.p.evaluate("[...document.querySelectorAll('#tuttemani tbody tr')].map(r => [...r.querySelectorAll('td.n')].slice(0, 2).map(x => +x.textContent.replace(',', '.')))")
        soglia = float(self.p.input_value("#soglia")); self.assertEqual((sum(a >= soglia for a, _ in righe), sum(b >= soglia for _, b in righe)), (int(m[1]), int(m[2])))
        self.assertEqual([a for a, _ in righe], sorted(a for a, _ in righe))
        mano = self.p.evaluate("[...document.querySelectorAll('#tuttemani tbody tr:last-child .fila img')].map(x => +x.src.match(/(\\d+).jpg/)[1])")
        self.p.locator("#tuttemani [data-mano]").last.click(); self.assertTrue(self.p.is_visible("#linee")); self.assertEqual(self.p.evaluate("stato.hand"), mano)
        self.p.wait_for_selector(".nodo.fine", timeout=180000)

    def test_confronto_con_uno_scambio(self):
        vecchia, nuova = c("Pot of Duality"), c("Pot of Prosperity"); self.simula(); self.p.select_option("#contro", "*")
        self.p.fill(".scambio input[type=number]", "2"); self.p.select_option(".scambio select", str(vecchia)); self.p.fill(".scambio .trova input", "Giara della Prosperità"); self.p.click(".scambio [data-metti='%d']" % nuova)
        self.p.click("#simula"); self.p.wait_for_function("document.querySelector('#msgsim').textContent.startsWith('Fatto')", timeout=500000)
        self.assertEqual(self.p.locator(".confronto tbody tr").count(), 4); self.assertEqual(self.p.locator(".barre svg").count(), 2)
        self.p.click("#usa"); m = self.p.evaluate("stato.deck.main"); self.assertEqual((m.count(vecchia), m.count(nuova), len(m)), (ESEMPIO["main"].count(vecchia) - 2, 2, len(ESEMPIO["main"])))

    def test_scambio_impossibile(self):
        self.simula(); self.p.select_option("#contro", "*"); self.p.click("#simula"); self.assertIn("Scegli almeno una carta", self.p.inner_text("#msgsim"))
        self.p.fill(".scambio input[type=number]", "3"); self.p.select_option(".scambio select", str(c("Pot of Duality"))); self.p.click("#simula"); self.assertIn("abbastanza copie", self.p.inner_text("#msgsim"))

    def carta_in_mano(self, code, azione):
        self.p.locator("#manogioco [data-code='%d']" % code).first.click(); self.p.locator("#menu [data-o]", has_text=azione).first.click()

    def test_gioca(self):
        """Una partita a mano: cerco una carta, annullo, la rifaccio con Droll in risposta, e porto la linea accanto a quella del programma."""
        E1, SOLDATO = c("E - Emergency Call"), c("Elemental HERO Liquid Soldier"); self.pesca("E - Emergency Call", "Elemental HERO Neos"); self.p.click("#giocala"); self.p.wait_for_selector("#manogioco button", timeout=60000)
        self.carta_in_mano(E1, "Attiva"); self.p.locator("#scelta [title], #scelta button", has_text="Soldato Liquido").first.click(); self.p.wait_for_selector("#manogioco [data-code='%d']" % SOLDATO)
        self.assertEqual(self.p.locator("#mosse li").count(), 1); self.assertEqual(self.p.locator("[data-pila='16']").count(), 1); self.p.click("#indietro"); self.p.wait_for_selector("#manogioco [data-code='%d']" % E1); self.assertEqual(self.p.locator("#mosse li").count(), 0)
        self.p.select_option("#chiede", "1"); self.p.wait_for_timeout(500); self.carta_in_mano(E1, "Attiva"); self.p.wait_for_selector("#domanda .colpita"); self.assertIn("Fioritura", self.p.inner_text("#domanda")); self.p.locator("#domanda button", has_text="Non risponde").click()
        self.p.locator("#scelta button", has_text="Soldato Liquido").first.click(); self.p.locator("#domanda button", has_text="Droll").click(); self.p.wait_for_selector("#mosse em"); self.assertIn("Droll", self.p.inner_text("#mosse em"))
        self.carta_in_mano(SOLDATO, "Evoca Normalmente"); self.p.wait_for_selector("#zone [data-loc='4'][data-code='%d']" % SOLDATO); self.p.wait_for_selector("#provala")          # senza altre mosse il turno finisce da solo
        v = self.p.inner_text("#punteggio strong"); self.p.click("#provala"); self.p.wait_for_selector("#linee:not([hidden]) .nodo.fine", timeout=180000)
        t = self.p.locator("#tabs [aria-pressed='true']").inner_text(); self.assertIn("La tua linea", t); self.assertIn(v, t); self.assertEqual(self.p.inner_text("#mf .quanto"), v); self.assertIn("Droll risponde", self.p.inner_text("#m0"))
        self.p.evaluate("localStorage.clear()")

    def test_lingue(self):
        """Il cambio di lingua riscrive subito tutto quello che si vede, numeri e nomi delle carte compresi, e resta alla riapertura."""
        self.linea("E - Emergency Call", "Elemental HERO Liquid Soldier", "Polymerization"); v = self.p.evaluate("stato.res.lines[0].v"); self.assertEqual(self.p.inner_text("#go"), "Calcola"); self.assertIn("sequenze provate", self.p.inner_text("#msg"))
        self.p.select_option("#lingua", "en"); self.assertEqual((self.p.inner_text("#go"), self.p.inner_text("#mf .quanto"), self.p.get_attribute("html", "lang")), ("Solve", "%.1f" % v, "en"))
        self.assertIn("sequences tried", self.p.inner_text("#msg")); self.assertIn("Recommended line", self.p.inner_text("#tabs")); self.assertIn("E - Emergency Call", self.p.inner_text("#m0")); self.assertEqual(self.p.get_attribute("#q", "placeholder"), "Search by name")
        self.p.click("#deck button[data-c='%d']" % c("Polymerization"), button="right"); self.p.wait_for_selector("#info:not([hidden])"); self.assertIn("Fusion Summon 1 Fusion Monster", self.p.inner_text("#info"))
        self.p.select_option("#lingua", "it"); self.p.wait_for_function("document.querySelector('#info h2').textContent === 'Polimerizzazione'"); self.assertIn("Mostro Fusione", self.p.inner_text("#info"))
        self.p.select_option("#lingua", "en"); self.p.reload(); self.p.wait_for_selector("#deck .pezzo"); self.assertEqual(self.p.inner_text("#go"), "Solve"); self.p.evaluate("localStorage.clear()")

    def test_lingua_del_browser(self):
        """La prima volta vale la lingua del browser: italiano per chi ce l'ha, inglese per tutti gli altri."""
        for codice, atteso in (("it-CH", "Calcola"), ("en-GB", "Solve"), ("fr-FR", "Solve")):
            with self.subTest(codice): p = self.br.new_page(locale=codice); p.goto(self.p.url); p.wait_for_selector("#deck .pezzo"); self.assertEqual(p.inner_text("#go"), atteso); p.close()

    def test_dizionario(self):
        """Ogni voce esiste nelle due lingue, con gli stessi valori da inserire, e la pagina non ne usa di sconosciute."""
        r = self.p.evaluate("""async () => { const { TESTI: T } = await import('/lingua.js'); return Object.entries(T).map(([k, v]) => [k, v.length, ...v.map(x => typeof x === 'function' ? 'f' + x.length : Array.isArray(x) ? 'l' + x.length : typeof x)]) }""")
        for k, n, *tipi in r:
            with self.subTest(k): self.assertEqual(n, 2); self.assertEqual(tipi[0], tipi[1])
        note = {x[0] for x in r}; usate = set()
        for f in os.listdir(os.path.join(RADICE, "web")):
            if f.endswith((".js", ".html")):
                with open(os.path.join(RADICE, "web", f), encoding="utf-8") as h: s = h.read()
                usate |= set(re.findall(r'data-t(?:-\w+)?="(\w+)"', s)) | set(re.findall(r'\bt\("(\w+)"[,)]', s))
        self.assertGreater(len(usate), 150); self.assertEqual(usate - note, set())

    def test_conti(self):
        """Wilson contro i valori noti, e il margine delle coppie contro il conto fatto a mano."""
        lo, hi = self.p.evaluate("conti.wilson(71, 100)"); self.assertAlmostEqual(lo, .6146, 3); self.assertAlmostEqual(hi, .7899, 3)
        self.assertEqual(self.p.evaluate("conti.wilson(0, 10)")[0], 0)
        r = self.p.evaluate("conti.coppie([1, 2, 3, 4], [2, 2, 5, 4], x => x)")      # differenze 1, 0, 2, 0
        self.assertAlmostEqual(r["m"], .75); self.assertAlmostEqual(r["margine"], 1.96 * (2.75 / 3) ** .5 / 2); self.assertFalse(r["vera"])
        self.assertTrue(self.p.evaluate("conti.coppie([1, 2, 3, 4], [2, 3, 4, 5], x => x).vera"))

    def test_mani_che_servono(self):
        """Una differenza che non si vede ancora ma è alla portata dice quante mani servono; una fuori portata no."""
        f = lambda d, m: self.p.evaluate("async ([d, m]) => (await import('/statistica.js')).quantoVale(d, m)", [d, m])
        self.assertIn("servirebbero circa 400 mani", f({"m": .3, "margine": .59, "vera": False, "servono": 387}, 100)); self.assertNotIn("servirebbero", f({"m": .01, "margine": .59, "vera": False, "servono": 9000}, 100))
        self.assertEqual(f({"m": 0, "margine": 0, "vera": False, "servono": None}, 100), "Tutte le mani finiscono allo stesso modo.")

    def test_tema(self):
        fondo = lambda: self.p.evaluate("getComputedStyle(document.body).backgroundColor"); a = fondo(); self.p.click("#tema"); b = fondo(); self.assertNotEqual(a, b)
        self.p.reload(); self.p.wait_for_selector("#deck .pezzo"); self.assertEqual(fondo(), b); self.p.evaluate("localStorage.clear()")

if __name__ == "__main__": unittest.main()
