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
                    ancora = S.trace(b["alt"]["prefix"], (b["at"], b["card"]), b["alt"]["seed"]); self.assertTrue(ancora["used"])
                    self.assertEqual((ancora["v"], ancora["field"], ancora["hand"]), (b["v"], b["alt"]["field"], b["alt"]["hand"]))
                    self.assertEqual([s["code"] for s in e["steps"][:b["at"] + 1]], [s["code"] for s in b["alt"]["steps"][:b["at"] + 1]])

    def test_valore_dopo_ogni_mossa(self):
        for e in self.r["lines"]:
            self.assertTrue(all(isinstance(s["v"], float) for s in e["steps"])); self.assertGreater(max(s["v"] for s in e["steps"]), e["start"])

class Pescate(unittest.TestCase):
    """Una linea che pesca si giudica da più mescolate, non dalla pescata che la ricerca ha già visto."""
    @classmethod
    def setUpClass(cls):
        cls.cfg = configura(["Pot of Duality", "Solemn Judgment", "Ash Blossom & Joyous Spring", "Elemental HERO Neos"], width=8, budget=1500, shuffles=6)
        cls.linee = S.solve(cls.cfg)["lines"]; cls.e = next(e for e in cls.linee if "chance" in e)

    def test_media_ed_estremi(self):
        k = self.e["chance"]; self.assertEqual(k["n"], 6); self.assertLess(k["min"], k["max"]); self.assertTrue(k["min"] <= k["mean"] <= k["max"]); self.assertTrue(k["min"] <= self.e["v"] <= k["max"])
        self.assertLessEqual(self.e["expected"], k["mean"])

    def test_non_mostra_la_pescata_della_ricerca(self): self.assertNotEqual(self.e["seed"], self.cfg["seed"])

    def test_resta_anche_la_linea_senza_pescare(self): self.assertTrue(any(S.chance(e) is None for e in self.linee))

    def test_pescate_diverse_con_la_stessa_giocata(self):
        with S.config_file(self.cfg):
            _, giocate = S.candidates(S.Here, S.beam(S.Here, width=8, budget=600)[0], 1); (es,), _ = S.shuffles(S.Here, giocate, 6, 5, 200)
        presa = [next(s for s in e["steps"] if "luck" in s) for e in es]; self.assertEqual({s["code"] for s in presa}, {c("Pot of Duality")})
        self.assertGreater(len({tuple(x for _, x in s["res"]) for s in presa}), 2)

class Ordine(unittest.TestCase):
    """Due ordini portano allo stesso campo: si consiglia quello che regge meglio contro le handtrap vere.
    Macchina Tombola per prima lascia che Droll fermi Scudo; con Scudo per primo Droll arriva quando Ankh è già in mano."""
    SCUDO, TOMBOLA = c("Shield of the Millennium Dynasty"), c("Bingo Machine, Go!!!")
    MAZZO = {"main": [c(n) for n in ("Left Leg of the Forbidden One", "Right Leg of the Forbidden One", "Left Arm of the Forbidden One", "Right Arm of the Forbidden One", "Exodia the Forbidden One",
                                     *["Millennium Ankh"] * 3, *["Heart of the Blue-Eyes"] * 3, "Exxod Fires of Rage", *["Elemental HERO Neos"] * 3)],
             "extra": [c("The Unstoppable Exodia Incarnate")] * 2, "weights": {}}
    MANO = ["Bingo Machine, Go!!!", "Shield of the Millennium Dynasty", "Elemental HERO Neos"]

    def test_prima_la_mossa_che_spegne_droll(self):
        e = S.solve(configura(self.MANO, self.MAZZO))["lines"][0]; self.assertEqual(e["steps"][0]["code"], self.SCUDO)
        droll = [b["v"] for b in e["branches"] if b["card"] == E.DROLL]; self.assertTrue(droll); self.assertGreater(min(droll), e["v"] - .5)

    def test_tutti_gli_ordini_danno_una_linea_vera(self):
        with S.config_file(configura(self.MANO, self.MAZZO)) as path:
            e = max(S.beam(S.Here, width=8, budget=1500)[0], key=lambda e: len({s["code"] for s in e["steps"]} & {self.SCUDO, self.TOMBOLA}) * 100 + e["v"]); e["seed"] = 7; altri = S.reorders(S.Here, [e]); self.assertTrue(altri)
            self.assertGreater(len({S.threatened(x) for x in altri} - {S.threatened(e)}), 0)
            for x in altri: self.assertEqual(S.trace(x["prefix"])["v"], x["v"])

    def test_handtrap_che_non_ci_si_aspetta(self):
        """A zero non si prova; senza nessuna handtrap la linea vale quanto il suo campo."""
        r = S.solve(configura(self.MANO, self.MAZZO, usage={E.ASH: 1, E.DROLL: 0})); self.assertEqual({b["card"] for e in r["lines"] for b in e["branches"]}, {E.ASH})
        for e in S.solve(configura(self.MANO, self.MAZZO, usage={}))["lines"]: self.assertEqual((e["branches"], e["expected"]), ([], e["v"]))

class Mazzo(unittest.TestCase):
    def test_misura(self): self.assertEqual((len(ESEMPIO["main"]), len(ESEMPIO["extra"])), (40, 15))

if __name__ == "__main__": unittest.main()
