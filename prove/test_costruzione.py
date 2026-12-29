"""L'archivio costruito: carte sceglibili, script e impronte coerenti tra loro e con il programma."""
import re, os, unittest, zipfile
from comune import ESEMPIO, RADICE, impronte
import engine as E

class Archivio(unittest.TestCase):
    def test_ogni_carta_del_mazzo_ha_script_e_impronta(self):
        z = set(zipfile.ZipFile(os.path.join(RADICE, "bin", "scripts.zip")).namelist()); ids = set(impronte()[0])
        for x in {*ESEMPIO["main"], *ESEMPIO["extra"]}:
            r = E.row(x)
            with self.subTest(r[9]):
                self.assertIn(x, ids)
                if r[3] & 0x20 or not r[3] & 1: self.assertIn("c%d.lua" % x, z)     # effetto, Magia o Trappola

    def test_nomi_unici(self):
        n = [r[0] for r in E._con.execute("select name from cards where main=1")]; self.assertEqual(len(n), len(set(n))); self.assertGreater(len(n), 13000)

    def test_testi_italiani(self):
        """Quasi tutte le carte hanno il testo italiano, e i nomi tra virgolette si ritrovano nelle due lingue."""
        n, it = E._con.execute("select count(*),count(desc_it) from cards where main=1").fetchone(); self.assertGreater(it / n, .9)
        self.assertEqual([E.italian(x) for x in ("Blue-Eyes", "Elemental HERO", "Dark Magician", "Parola che non esiste")], ["Occhi Blu", "EROE Elementale", "Mago Nero", "Parola che non esiste"])
        for x in {*ESEMPIO["main"], *ESEMPIO["extra"]}:
            with self.subTest(E.row(x)[9]): self.assertTrue(E.row(x)[13]); self.assertNotEqual(E.row(x)[13], E.row(x)[11])

    def test_carte_avversarie_presenti(self):
        for x in E.OPP_HAND: self.assertIsNotNone(E.row(x))

    def test_zona_uguale_in_python_e_nella_pagina(self):
        with open(os.path.join(RADICE, "web", "riconosci.js"), encoding="utf-8") as f: js = re.search(r"x0: ([.\d]+), x1: ([.\d]+), y0: ([.\d]+), y1: ([.\d]+)", f.read()).groups()
        with open(os.path.join(RADICE, "strumenti", "impronte.py"), encoding="utf-8") as f: py = re.search(r"= \(([.\d]+), ([.\d]+), ([.\d]+), ([.\d]+)\), (\d+), (\d+)", f.read()).groups()
        self.assertEqual(js, py[:4]); self.assertEqual(tuple(map(int, py[4:])), impronte()[1:3])

if __name__ == "__main__": unittest.main()
