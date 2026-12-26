"""La pagina vera in Chrome: importare con file, trascinando e incollando, correggere una carta, calcolare e vedere il grafo.
Servono playwright e Chrome. In locale, se mancano, la prova viene saltata; nella CI è obbligatoria."""
import base64, os, shutil, tempfile, threading, unittest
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
        self.p = self.br.new_page(viewport={"width": 1500, "height": 900}); self.errori = []; self.p.on("pageerror", lambda e: self.errori.append(str(e)))
        self.p.goto("http://127.0.0.1:%d/" % self.srv.server_port); self.p.wait_for_selector("#deck .t")
    def tearDown(self): self.p.close(); self.assertEqual(self.errori, [])
    def manda(self, dati, nome, tipo, come): self.p.evaluate(EVENTO, [base64.b64encode(dati).decode(), nome, tipo, come])
    def mazzo(self): return self.p.evaluate("[deck.main,deck.extra]")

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
        self.p.reload(); self.p.wait_for_selector("#deck .t"); self.manda(strana, "a.png", "image/png", "paste")
        self.p.wait_for_function("document.querySelector('#miss').textContent.includes('Tutte sicure')", timeout=60000)

    def test_carta_dubbia_non_confermata_resta_fuori(self):
        px, W, H = finto_mazzo(self.indici[:3]); b = bytearray(px)
        for y in range(30 + 33, 30 + 86):
            for x in range(25 + 12, 25 + 74): q = (y * W + x) * 3; b[q:q + 3] = bytes(((x * 5) % 256, (x + y * 13) % 256, (x * y * 3) % 256))
        self.manda(png(bytes(b), W, H), "a.png", "image/png", "drop"); self.p.wait_for_selector("#rev .q.dub")
        self.p.click("#doimp"); self.p.click("#doimp"); self.p.wait_for_function("!document.querySelector('#dlg').open"); self.assertEqual(self.mazzo(), [self.codici[1:3], []])

    def test_immagine_senza_carte(self):
        self.manda(png(bytes(300 * 200 * 3), 300, 200), "nero.png", "image/png", "paste"); self.p.wait_for_function("document.querySelector('#miss').textContent.startsWith('Non trovo carte')")

    def test_calcolo_e_grafo(self):
        for n in ("E - Emergency Call", "Elemental HERO Liquid Soldier", "Polymerization"): self.p.click("#deck button[data-c='%d']" % c(n))
        self.p.click("#go"); self.p.wait_for_selector(".n.end", timeout=120000)
        self.assertGreaterEqual(self.p.locator(".n").count(), 4); self.assertGreater(self.p.locator("#wires path").count(), 2)
        k = self.p.locator("[data-b]").first; prima = self.p.locator(".neg").count(); k.click(); self.assertNotEqual(self.p.locator(".neg").count(), prima)

if __name__ == "__main__": unittest.main()
