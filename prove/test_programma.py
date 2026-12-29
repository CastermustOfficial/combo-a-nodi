"""Importazione dei mazzi, nomi dei file e servizio locale."""
import http.client, json, os, re, socket, struct, sys, tempfile, threading, time, unittest
from unittest import mock
from comune import ESEMPIO, RADICE, c
import app
sys.path.insert(0, os.path.join(RADICE, "strumenti"))
import impacchetta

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
        cls.srv = app.Servizio(("127.0.0.1", 0), app.H); threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.tmp = tempfile.TemporaryDirectory()
    @classmethod
    def tearDownClass(cls): cls.srv.shutdown(); cls.srv.server_close(); cls.tmp.cleanup()

    def chiedi(self, via, corpo=None, host=None, tipo="application/json"):
        k = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=60); t = {"Host": host or "127.0.0.1"}
        if corpo is not None: t["Content-Type"] = tipo
        k.request("GET" if corpo is None else "POST", via, None if corpo is None else json.dumps(corpo), t); r = k.getresponse(); d = r.read(); k.close()
        return r.status, json.loads(d) if "json" in r.getheader("Content-Type", "") else d

    def test_molte_connessioni_insieme(self):
        """La pagina chiede molti file nello stesso momento: anche se il servizio tarda ad accettarli, nessuno viene rifiutato."""
        s = app.Servizio(("127.0.0.1", 0), app.H); aperte = []
        try:
            for _ in range(40): k = socket.socket(); aperte.append(k); k.settimeout(5); k.connect(("127.0.0.1", s.server_port))
        finally: [k.close() for k in aperte]; s.server_close()

    def test_chi_chiude_prima_non_e_un_guasto(self):
        """Chiudere la pagina a metà di una risposta non riempie la finestra nera di errori."""
        with mock.patch.object(app.Servizio, "handle_error") as guasto:
            for _ in range(5):
                k = socket.create_connection(("127.0.0.1", self.srv.server_port)); k.sendall(b"GET /impronte.bin HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
                k.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("hh" if sys.platform == "win32" else "ii", 1, 0)); k.close()      # chiusura brusca, come quella del browser
            time.sleep(1); self.assertEqual(self.chiedi("/api/usage")[0], 200); self.assertEqual(guasto.call_count, 0)

    def test_solo_questo_computer(self): self.assertEqual(self.chiedi("/api/decks", host="esempio.it")[0], 403)
    def test_rifiuta_moduli_di_altri_siti(self): self.assertEqual(self.chiedi("/api/save", {}, tipo="text/plain")[0], 415)
    def test_file_serviti(self):
        for via in app.STATIC:
            with self.subTest(via): s, d = self.chiedi(via); self.assertEqual(s, 200); self.assertTrue(d)
        self.assertEqual(self.chiedi("/app.py")[0], 404)

    def test_ogni_file_della_pagina_e_servito_e_impacchettato(self):
        """Un file nuovo in web/ deve arrivare sia al browser sia a chi scarica il pacchetto."""
        web = {os.path.relpath(os.path.join(d, f), RADICE).replace(os.sep, "/") for d, _, l in os.walk(os.path.join(RADICE, "web")) for f in l}
        serviti = {os.path.relpath(p, RADICE).replace(os.sep, "/") for p, _ in app.STATIC.values()}
        self.assertEqual(web - serviti, {"web/font/OFL.txt"}); self.assertEqual(web - set(impacchetta.FILE), set()); self.assertEqual(serviti - set(impacchetta.FILE), set())

    def test_collegamenti_del_readme(self):
        """Ogni file citato nel README esiste, ed è anche nel pacchetto: lì il README si legge senza la repo."""
        for nome, immagine in (("README.md", "immagini/linea.webp"), ("README.en.md", "immagini/linea.en.webp")):
            with open(os.path.join(RADICE, nome), encoding="utf-8") as f: citati = {v for v in re.findall(r"\]\(([^)#]+)\)", f.read()) if "://" not in v}
            self.assertIn(immagine, citati)
            for v in citati:
                with self.subTest(v): self.assertTrue(os.path.isfile(os.path.join(RADICE, v))); self.assertIn(v, impacchetta.FILE)

    def test_readme_allineati(self):
        """Le due lingue hanno la stessa struttura: stessi titoli per livello, stessi elenchi, stesse righe di tabella, stessi collegamenti."""
        def forma(nome):
            with open(os.path.join(RADICE, nome), encoding="utf-8") as f: righe = f.read().splitlines()
            return [re.match(r"#+ |- |\d+\. |\||!\[|\*\*|", r)[0] for r in righe if r.strip()], sorted(re.findall(r"\]\((https?://[^)]+)\)", "\n".join(righe)))
        self.assertEqual(forma("README.md"), forma("README.en.md"))

    def test_salva_e_rilegge(self):
        with mock.patch.object(app, "DECKS", os.path.join(self.tmp.name, "mazzi")):
            self.assertEqual(self.chiedi("/api/save", {"name": "Prova è", "main": [1], "extra": [], "weights": {"1": [1, 0, 0, 0]}}), (200, {"name": "Prova è"}))
            self.assertEqual(self.chiedi("/api/decks")[1], ["Prova è"]); self.assertEqual(self.chiedi("/api/deck?name=Prova%20%C3%A8")[1]["main"], [1])

    def test_esempio_in_fondo_all_elenco(self):
        d = os.path.join(self.tmp.name, "ordine"); os.makedirs(d)
        for n in ("Zeta", "Esempio EROE", "Alfa"): open(os.path.join(d, n + ".json"), "w").close()
        with mock.patch.object(app, "DECKS", d): self.assertEqual(self.chiedi("/api/decks")[1], ["Alfa", "Zeta", "Esempio EROE"])

    def test_ricerca_e_testi_nelle_due_lingue(self):
        """Si cerca in entrambe le lingue, e ogni carta porta nome e testo in italiano e in inglese."""
        for via in ("/api/cards?q=Rinforzi%20dell'Esercito", "/api/cards?l=en&q=Reinforcement%20of%20the%20Army"):
            with self.subTest(via): x = self.chiedi(via)[1][0]; self.assertEqual((x["it"], x["en"]), ("Rinforzi dell'Esercito", "Reinforcement of the Army")); self.assertIn("mostro Guerriero", x["testo"][0]); self.assertIn("Warrior monster", x["testo"][1])

    def test_errori_come_codici(self):
        """La pagina sa tradurre ogni errore previsto, e uno imprevisto arriva con il testo tecnico."""
        with open(os.path.join(RADICE, "web", "lingua.js"), encoding="utf-8") as f: testi = f.read()
        for x in app.PREVISTI:
            with self.subTest(x): self.assertIn("e_%s: [" % x, testi); self.assertEqual(app.guasto(ValueError(x)), {"error": x})
        self.assertEqual(app.guasto(KeyError("boh")), {"error": "altro", "detail": "KeyError: 'boh'"}); self.assertEqual(self.chiedi("/api/job?id=0")[1], {"error": "perso"})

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
        self.assertTrue(set(campo) & set(ESEMPIO["extra"])); self.assertEqual(j["result"]["cards"][str(c("Polymerization"))]["it"], "Polimerizzazione")

    def test_simulazione(self):
        i = self.chiedi("/api/simulate", {"decks": [ESEMPIO, {**ESEMPIO, "main": ESEMPIO["main"][1:]}], "n": 10})[1]["id"]
        for _ in range(1200):
            j = self.chiedi("/api/job?id=" + i)[1]
            if j["result"] or j["error"]: break
            time.sleep(.25)
        self.assertIsNone(j["error"]); self.assertEqual([len(h) for h in j["result"]["hands"]], [10, 10])
        for x in j["result"]["hands"][0]: self.assertIn(str(x["hand"][0]), j["result"]["cards"])

    def test_gioca(self):
        """Una partita via rete: si vede il Terreno, si annulla mandando meno scelte, e la linea finita si prova contro le handtrap."""
        E1 = c("E - Emergency Call"); b = {"hand": [E1, c("Elemental HERO Neos")], "main": ESEMPIO["main"], "extra": ESEMPIO["extra"], "path": [], "auto": True}
        t = self.chiedi("/api/table", b)[1]; self.assertEqual(sorted(t["io"]["hand"]), sorted(b["hand"])); i = next(i for i, o in enumerate(t["pending"]["opts"]) if o["t"] == "act" and o["code"] == E1)
        u = self.chiedi("/api/table", {**b, "path": [i]})[1]; self.assertEqual(u["pending"]["kind"], "pick"); self.assertEqual(self.chiedi("/api/table", b)[1], t)
        codice, r = self.chiedi("/api/table", {**b, "path": [999]}); self.assertEqual((codice, r["error"]), (500, "scelta"))
        v = self.chiedi("/api/table", {**b, "path": [i, [0]]})[1]; w = self.chiedi("/api/table", {**b, "path": v["path"] + [len(v["pending"]["opts"]) - 1]})[1]; self.assertTrue(w["done"])
        for via, atteso in (("/api/judge", w["v"]), ("/api/advice", None)):
            j = self.chiedi(via, {**b, "path": w["path"] if atteso else v["path"], "depth": "rapida"})[1]["id"]
            for _ in range(1200):
                k = self.chiedi("/api/job?id=" + j)[1]
                if k.get("result") or k.get("error"): break
                time.sleep(.2)
            self.assertIn("result", k, k.get("error")); L = k["result"]["line"]; self.assertEqual(L["steps"][0]["code"], E1); self.assertIn(str(E1), k["result"]["cards"])
            if atteso: self.assertEqual(L["v"], atteso); self.assertTrue(L["branches"])
            else: self.assertGreaterEqual(L["v"], v["v"])

    def test_handtrap_attese(self):
        self.assertEqual({int(k): v for k, v in self.chiedi("/api/usage")[1].items()}, app.S.USAGE); D = app.E.DROLL
        self.assertEqual(app.usage({}), app.S.USAGE); self.assertEqual(app.usage({"usage": {str(D): 0, "123": 1, str(app.E.ASH): 7}}), {**app.S.USAGE, D: 0, app.E.ASH: 1})

    def test_simulazione_rifiuta_un_mazzo_troppo_piccolo(self): self.assertEqual(self.chiedi("/api/simulate", {"decks": [{"main": [1], "extra": []}]}), (500, {"error": "poche_carte"}))

if __name__ == "__main__": unittest.main()
