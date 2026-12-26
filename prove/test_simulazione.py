"""La simulazione di molte mani: mani uguali tra varianti, risultati ripetibili, misure sensate."""
import unittest
from comune import ESEMPIO, c
import search as S

STRATOS, SPARKMAN = c("Elemental HERO Stratos"), c("Elemental HERO Sparkman")

class Mani(unittest.TestCase):
    def test_pesca_cinque_carte_diverse_del_mazzo(self):
        for i in range(200):
            p = S.deal(ESEMPIO["main"], i, 1); self.assertEqual(len(set(p)), 5); self.assertTrue(all(0 <= k < 40 for k in p))

    def test_ogni_carta_esce_con_la_giusta_frequenza(self):
        """3 copie su 40 stanno in 5 carte il 33,8% delle volte."""
        n = 4000; k = sum(any(ESEMPIO["main"][x] == STRATOS for x in S.deal(ESEMPIO["main"], i, 1)) for i in range(n)); self.assertAlmostEqual(k / n, .338, delta=.03)

    def variante(self):
        m = ESEMPIO["main"][:]; m.remove(SPARKMAN); return m + [STRATOS]

    def test_una_variante_cambia_solo_le_mani_con_la_carta_cambiata(self):
        a, b = ESEMPIO["main"], S.align(ESEMPIO["main"], self.variante()); posto = [i for i in range(40) if a[i] != b[i]]; self.assertEqual(len(posto), 1)
        for i in range(200):
            p, q = S.deal(a, i, 1), S.deal(b, i, 1); self.assertEqual(p, q)
            if posto[0] not in p: self.assertEqual([a[k] for k in p], [b[k] for k in q])

    def test_allinea_mazzi_di_misura_diversa(self):
        for altro in (ESEMPIO["main"][:-3], ESEMPIO["main"] + [STRATOS] * 4, self.variante()): self.assertEqual(sorted(S.align(ESEMPIO["main"], altro)), sorted(altro))

class Simulazione(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.visti = []; cls.r = S.simulate([ESEMPIO], 12, 3, lambda **k: cls.visti.append((k["step"], len(k["hands"][0])))); cls.h = cls.r["hands"][0]

    def test_una_riga_per_mano(self): self.assertEqual([x["i"] for x in self.h], list(range(12))); self.assertEqual(self.visti[-1], (12, 12))

    def test_misure_coerenti(self):
        for x in self.h:
            with self.subTest(x["i"]):
                self.assertGreaterEqual(x["v"], x["zero"] - .6); self.assertLessEqual(x["worst"], x["v"]); self.assertEqual(x["by"] is None, x["worst"] == x["v"]); self.assertEqual(len(x["hand"]), 5)

    def test_ripetibile_senza_cache(self):
        S._hands.clear(); self.assertEqual(S.simulate([ESEMPIO], 12, 3)["hands"][0], self.h)

    def test_la_seconda_volta_non_ricalcola(self):
        passi = []; S.simulate([ESEMPIO], 12, 3, lambda **k: passi.append(k)); self.assertEqual(passi, [])

if __name__ == "__main__": unittest.main()
