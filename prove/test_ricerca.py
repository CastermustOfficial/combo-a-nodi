"""La ricerca delle linee: risultato, ordine delle mosse, seconde strade e valore del campo."""
import unittest
from comune import ESEMPIO, c, configura
import engine as E, search as S

EMERGENZA, RINFORZI, SPACCATURA, MACRO, GIUDIZIO = (c(n) for n in ("E - Emergency Call", "Reinforcement of the Army", "Dimensional Fissure", "Macro Cosmos", "Solemn Judgment"))
campo = lambda e: [x for x, _ in e["field"]]
magie = lambda e: [x for x, _ in e["st"]]
fusione = lambda e: any(x in ESEMPIO["extra"] for x in campo(e))

class Ricerca(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mano = ["E - Emergency Call", "Reinforcement of the Army", "Elemental HERO Liquid Soldier", "Polymerization", "Solemn Judgment"]
        cls.linee = S.solve(configura(cls.mano))["lines"]

    def test_arriva_a_un_mostro_dell_extra_deck(self): self.assertTrue(fusione(self.linee[0]))

    def test_seconda_strada_dopo_fioritura(self):
        """Fermata la prima ricerca, la linea deve passare all'altra e arrivare lo stesso all'Extra Deck."""
        e = self.linee[0]; prima = next(s for s in e["steps"] if s["code"] in (EMERGENZA, RINFORZI)); altra = {EMERGENZA: RINFORZI, RINFORZI: EMERGENZA}[prima["code"]]
        ramo = next(b for b in e["branches"] if b["at"] == prima["n"] and b["card"] == E.ASH)
        self.assertIn(altra, [s["code"] for s in ramo["alt"]["steps"][prima["n"] + 1:]]); self.assertTrue(fusione(ramo["alt"]))

    def test_prima_la_mossa_che_protegge(self):
        """Spaccatura spegne Droll: a parità di campo va attivata prima della ricerca."""
        e = S.solve(configura(["E - Emergency Call", "Dimensional Fissure", "Solemn Judgment", "Ash Blossom & Joyous Spring"]))["lines"][0]
        self.assertEqual([s["code"] for s in e["steps"]][:2], [SPACCATURA, EMERGENZA])

    def test_linee_diverse_tra_loro(self):
        self.assertEqual(len(self.linee), len({S.board_key(e) for e in self.linee}))

    def test_ripetibile(self):
        ancora = S.solve(configura(self.mano))["lines"]
        self.assertEqual([(e["v"], e["worst"], e["prefix"]) for e in self.linee], [(e["v"], e["worst"], e["prefix"]) for e in ancora])

    def test_a_fine_turno_posiziona_le_trappole(self):
        e = S.solve(configura(["Elemental HERO Sparkman", "Macro Cosmos", "Solemn Judgment"]))["lines"][0]
        self.assertIn(MACRO, magie(e)); self.assertIn(GIUDIZIO, magie(e))

    def test_non_rinuncia_a_una_ricerca(self):
        """Esporsi alle interruzioni spareggia tra linee pari: non deve nascondere l'effetto di Stratos, che aggiunge una carta."""
        STRATOS = c("Elemental HERO Stratos"); cerca = lambda e: any(s["code"] == STRATOS and "hand" in [v for v, _ in s["res"]] for s in e["steps"])
        for mano in (["Elemental HERO Stratos"], ["Elemental HERO Stratos", "Elemental HERO Sparkman", "Miracle Fusion"]):
            with self.subTest(mano): self.assertTrue(any(cerca(e) for e in S.solve(configura(mano, width=8, budget=1500))["lines"]))

    def test_mano_morta(self):
        e = S.solve(configura(["Ash Blossom & Joyous Spring", "Ash Blossom & Joyous Spring", "Polymerization", "Miracle Fusion"]))["lines"][0]
        self.assertFalse(fusione(e))

    def test_seconda_copia_scoperta_non_conta(self):
        uno = S.solve(configura(["Dimensional Fissure", "Ash Blossom & Joyous Spring"]))["lines"][0]["v"]
        due = S.solve(configura(["Dimensional Fissure", "Dimensional Fissure", "Ash Blossom & Joyous Spring"]))["lines"][0]["v"]
        self.assertLess(due - uno, 1.5)

    def test_annullabile(self):
        class Basta(Exception): pass
        def ferma(**k): raise Basta()
        with self.assertRaises(Basta): S.solve(configura(self.mano), ferma)

class Nibiru(unittest.TestCase):
    """Una mano che arriva a cinque evocazioni: Nibiru entra lì, non prima, e svuota il campo."""
    @classmethod
    def setUpClass(cls):
        cls.linee = S.solve(configura(["Mask Change", "Elemental HERO Liquid Soldier", "Pot of Duality", "A Hero Lives", "Miracle Fusion"]))["lines"]
        cls.e = next(e for e in cls.linee if any(s["sum"] >= 5 for s in e["steps"]))

    def test_conta_le_evocazioni(self):
        n = [s["sum"] for s in self.e["steps"] if s["sum"]]; self.assertEqual(n, sorted(n))
        self.assertEqual(max(n), sum((s["type"] in ("ns", "ss")) + sum(v == "ss" for v, _ in s["res"]) for s in self.e["steps"]))

    def test_entra_dalla_quinta(self):
        quinta = next(s["n"] for s in self.e["steps"] if s["sum"] >= 5)
        for e in self.linee:
            fatte = 0
            for s in e["steps"]:
                fatte = max(fatte, s["sum"])
                if E.NIBIRU in s["risks"]: self.assertGreaterEqual(fatte, 5)
        self.assertTrue(any(E.NIBIRU in s["risks"] and s["n"] >= quinta for s in self.e["steps"]))

    def test_libera_il_campo(self):
        b = next(b for b in self.e["branches"] if b["card"] == E.NIBIRU)
        self.assertLess(b["v"], self.e["v"]); self.assertFalse(set(campo(self.e)) & set(campo(b["alt"])) & set(ESEMPIO["extra"]))

class Cache(unittest.TestCase):
    """Gli stati uguali si cercano una volta sola, e il risultato non cambia."""
    @classmethod
    def setUpClass(cls):
        cls.cfg = configura(["Polymerization", "Elemental HERO Shadow Mist", "Polymerization", "Solemn Judgment", "Elemental HERO Neos"]); cls.r = S.solve(cls.cfg)

    def test_evita_ricerche_doppie(self): self.assertLess(self.r["searched"], self.r["branches"])

    def test_ogni_ramo_e_una_linea_vera(self):
        """Rigiocando le scelte di un ramo, anche preso dalla cache, il motore arriva allo stesso campo."""
        with S.config_file(self.cfg):
            for e in self.r["lines"]:
                for b in e["branches"]:
                    ancora = S.trace(b["alt"]["prefix"], (b["at"], b["card"])); self.assertTrue(ancora["used"])
                    self.assertEqual((ancora["v"], ancora["field"], ancora["hand"]), (b["v"], b["alt"]["field"], b["alt"]["hand"]))
                    self.assertEqual([s["code"] for s in e["steps"][:b["at"] + 1]], [s["code"] for s in b["alt"]["steps"][:b["at"] + 1]])

    def test_valore_dopo_ogni_mossa(self):
        for e in self.r["lines"]:
            self.assertTrue(all(isinstance(s["v"], float) for s in e["steps"])); self.assertGreater(max(s["v"] for s in e["steps"]), e["start"])

class Mazzo(unittest.TestCase):
    def test_misura(self): self.assertEqual((len(ESEMPIO["main"]), len(ESEMPIO["extra"])), (40, 15))

if __name__ == "__main__": unittest.main()
