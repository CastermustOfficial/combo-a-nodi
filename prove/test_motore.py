"""Le regole che contano per i rischi: chi può rispondere a quale mossa, secondo il motore vero."""
import unittest
from comune import ESEMPIO, c, configura
import engine as E, search as S

EMERGENZA, POLIMERIZZAZIONE = c("E - Emergency Call"), c("Polymerization")

class Rischi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.con = S.solve(configura(["E - Emergency Call", "Dimensional Fissure", "Solemn Judgment", "Ash Blossom & Joyous Spring"]))["lines"][0]
        cls.senza = S.solve(configura(["E - Emergency Call", "Elemental HERO Liquid Soldier", "Polymerization", "Solemn Judgment"]))["lines"][0]

    def mossa(self, linea, codice): return next(s for s in linea["steps"] if s["code"] == codice and s["type"] == "act")

    def test_fioritura_ferma_la_ricerca_ma_non_polimerizzazione(self):
        self.assertIn(E.ASH, self.mossa(self.senza, EMERGENZA)["risks"])
        self.assertNotIn(E.ASH, self.mossa(self.senza, POLIMERIZZAZIONE)["risks"])

    def test_spaccatura_spegne_droll(self):
        self.assertIn(E.DROLL, self.mossa(self.senza, EMERGENZA)["risks"])
        self.assertNotIn(E.DROLL, self.mossa(self.con, EMERGENZA)["risks"])

    def test_effetto_annullato_non_fa_nulla(self):
        n = self.mossa(self.senza, EMERGENZA)["n"]; self.assertTrue(self.senza["steps"][n]["res"])
        fermata = next(b for b in self.senza["branches"] if b["card"] == E.ASH and b["at"] == n)["alt"]["steps"][n]
        self.assertTrue(fermata.get("negated")); self.assertEqual(fermata["res"], [])

    def test_nessun_errore_negli_script(self): self.assertEqual(E.LOGS, [])

class Caso(unittest.TestCase):
    """Il mazzo è mescolato davvero, e il programma sa da dove conta il caso."""
    def mazzo(self, seme):
        d = E.Duel([ESEMPIO["main"][0]], ESEMPIO["main"][1:], ESEMPIO["extra"], seme); d.advance(); r = [x for x, _ in d.snapshot()[E.DECK]]; d.close(); return r

    def test_il_mazzo_e_mescolato(self):
        ordini = [self.mazzo(s) for s in range(60)]
        for o in ordini: self.assertEqual(sorted(o), sorted(ESEMPIO["main"][1:]))
        self.assertEqual(len({tuple(o) for o in ordini}), 60); self.assertGreater(len({o[-1] for o in ordini}), 10)      # la carta in cima cambia
        ultima = ESEMPIO["main"][-1]; self.assertLess(sum(o[-1] == ultima for o in ordini), 15)                            # e non è sempre l'ultima dell'elenco

    def test_stesso_seme_stesso_ordine(self): self.assertEqual(self.mazzo(5), self.mazzo(5))

    def test_una_ricerca_non_e_caso_una_pescata_si(self):
        with S.config_file(configura(["E - Emergency Call", "Pot of Duality"])):
            viste = {}
            for e in S.beam(S.Here, width=8, budget=600)[0]:
                for s in e["steps"]: viste.setdefault(s["code"], set()).add("luck" in s)
        self.assertEqual(viste[EMERGENZA], {False}); self.assertEqual(viste[c("Pot of Duality")], {True})

class Finestre(unittest.TestCase):
    """Droll può rispondere anche a quello che il giocatore attiva subito dopo aver preso una carta."""
    MAZZO = {"main": [c(n) for n in ("Dark Magical Curtain", "Dark Magician Girl", "Soul Servant", "Dark Magician Girl the Magician's Apprentice", "Dark Magician")], "extra": [], "weights": {}}
    def test_droll_in_catena(self):
        with S.config_file(configura(["Magician's Rod"], self.MAZZO)): s = [s for e in S.beam(S.Here, width=8, budget=600)[0] for s in e["steps"] if s["code"] == c("Dark Magical Curtain")]
        self.assertTrue(s); self.assertTrue(all(E.DROLL in x["risks"] for x in s))

if __name__ == "__main__": unittest.main()
