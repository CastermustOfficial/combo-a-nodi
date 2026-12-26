"""Importazione dei mazzi, nomi dei file e servizio locale."""
import http.client, json, os, tempfile, threading, time, unittest
from http.server import ThreadingHTTPServer
from unittest import mock
from comune import ESEMPIO, c
import app

class Elenchi(unittest.TestCase):
    def test_ydk(self):
        r = app.parse_deck("#created by prova\n#main\n89631139\n89631139\n#extra\n23995346\n!side\n14558127\n")
        self.assertEqual(r, {"main": [89631139] * 2, "extra": [23995346], "missing": []})

    def test_quantita_prima_dopo_e_in_italiano(self):
        a = c("Blue-Eyes White Dragon")
        for riga in ("3 Drago Bianco Occhi Blu", "3x Blue-Eyes White Dragon", "Drago Bianco Occhi Blu x3", "- 3 drago bianco occhi blu"):
            with self.subTest(riga): self.assertEqual(app.parse_deck(riga)["main"], [a] * 3)

    def test_nome_che_comincia_con_un_numero(self): self.assertEqual(app.parse_deck("7 Completed")["main"], [c("7 Completed")])
    def test_apostrofo_tipografico(self): self.assertEqual(app.parse_deck("Rinforzi dell’Esercito")["main"], [c("Reinforcement of the Army")])
    def test_nome_ambiguo_non_viene_indovinato(self): self.assertEqual(app.parse_deck("2 Occhi Blu"), {"main": [], "extra": [], "missing": ["Occhi Blu"]})
    def test_carta_trattata_come_un_altra(self): self.assertEqual(len(app.parse_deck("Fallen of the White Dragon")["main"]), 1)
    def test_caratteri_jolly(self): self.assertEqual(app.find("%"), [i for i in app.find("%") if "%" in (app.E.row(i)[9] + (app.E.row(i)[10] or ""))])

class NomiDeiFile(unittest.TestCase):
    def test_resta_nella_cartella(self):
        for n in ("..\\..\\x", "../../x", "/etc/x", "C:\\x", "", "...", "CON", "nul.txt"):
            with self.subTest(n):
                nome, p = app.deck_path(n)
                self.assertEqual(os.path.dirname(os.path.abspath(p)), os.path.abspath(app.DECKS)); self.assertNotIn(nome.upper().split(".")[0], ("CON", "NUL", ""))

class Servizio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), app.H); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.tmp = tempfile.TemporaryDirectory()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.srv.server_close(); cls.tmp.cleanup()

    def chiedi(self, via, corpo=None, host=None, tipo="application/json"):
        k = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=60); t = {"Host": host or "127.0.0.1"}
        if corpo is not None: t["Content-Type"] = tipo
        k.request("GET" if corpo is None else "POST", via, None if corpo is None else json.dumps(corpo), t); r = k.getresponse(); d = r.read(); k.close()
        return r.status, json.loads(d) if "json" in r.getheader("Content-Type", "") else d

    def test_solo_questo_computer(self): self.assertEqual(self.chiedi("/api/decks", host="esempio.it")[0], 403)
    def test_rifiuta_moduli_di_altri_siti(self): self.assertEqual(self.chiedi("/api/save", {}, tipo="text/plain")[0], 415)
    def test_file_serviti(self):
        for via in ("/", "/riconosci.js", "/impronte.bin"):
            with self.subTest(via): s, d = self.chiedi(via); self.assertEqual(s, 200); self.assertTrue(d)
        self.assertEqual(self.chiedi("/app.py")[0], 404)

    def test_salva_e_rilegge(self):
        with mock.patch.object(app, "DECKS", os.path.join(self.tmp.name, "mazzi")):
            self.assertEqual(self.chiedi("/api/save", {"name": "Prova è", "main": [1], "extra": [], "weights": {"1": [1, 0, 0, 0]}}), (200, {"name": "Prova è"}))
            self.assertEqual(self.chiedi("/api/decks")[1], ["Prova è"]); self.assertEqual(self.chiedi("/api/deck?name=Prova%20%C3%A8")[1]["main"], [1])

    def test_esempio_in_fondo_all_elenco(self):
        d = os.path.join(self.tmp.name, "ordine"); os.makedirs(d)
        for n in ("Zeta", "Esempio EROE", "Alfa"): open(os.path.join(d, n + ".json"), "w").close()
        with mock.patch.object(app, "DECKS", d): self.assertEqual(self.chiedi("/api/decks")[1], ["Alfa", "Zeta", "Esempio EROE"])

    def test_impara_una_illustrazione(self):
        with mock.patch.object(app, "LEARNED", os.path.join(self.tmp.name, "apprese.json")):
            self.assertEqual(self.chiedi("/api/learned")[1], [])
            self.chiedi("/api/learn", {"items": [{"id": 89631139, "v": [.123456, -1]}, {"id": 1, "v": [1]}]})
            self.assertEqual(self.chiedi("/api/learned")[1], [{"id": 89631139, "v": [.1235, -1.0]}])

    def test_calcolo_completo(self):
        mano = [c(n) for n in ("E - Emergency Call", "Elemental HERO Liquid Soldier", "Polymerization")]
        i = self.chiedi("/api/solve", {"hand": mano, "main": ESEMPIO["main"], "extra": ESEMPIO["extra"], "weights": ESEMPIO["weights"], "depth": "rapida"})[1]["id"]
        for _ in range(240):
            j = self.chiedi("/api/job?id=" + i)[1]
            if j["result"] or j["error"]: break
            time.sleep(.25)
        self.assertIsNone(j["error"]); campo = [x for x, _ in j["result"]["lines"][0]["field"]]
        self.assertTrue(set(campo) & set(ESEMPIO["extra"])); self.assertEqual(j["result"]["cards"][str(c("Polymerization"))]["name"], "Polimerizzazione")

if __name__ == "__main__": unittest.main()
