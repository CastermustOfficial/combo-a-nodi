"""Le regole che contano per i rischi: chi può rispondere a quale mossa, secondo il motore vero."""
import unittest
from comune import c, configura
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

if __name__ == "__main__": unittest.main()
