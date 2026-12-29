"""La modalità Gioca: ogni scelta possibile è accettata dal motore, tornare indietro è esatto, l'avversario risponde solo quando può."""
import random, unittest
from comune import ESEMPIO, c, configura
import engine as E, gioca as T, search as S

EMERGENZA, SOLDATO = c("E - Emergency Call"), c("Elemental HERO Liquid Soldier")

class Gioca(unittest.TestCase):
    def partita(self, seme):
        """Scelte a caso fino a fine turno. Restituisce la configurazione, se chiede per l'avversario, e tutti gli stati visti."""
        R = random.Random(seme); main = ESEMPIO["main"][:]; mano = R.sample(main, 5)
        for x in mano: main.remove(x)
        cfg = {**configura([]), "hand": mano, "deck": main, "seed": seme}; ask, auto, path, visti = seme % 2 == 0, seme % 3 == 0, [], []
        for _ in range(90):
            r = T.table(cfg, path, ask, auto); visti.append(r); self.assertEqual(r["path"][:len(path)], path); p = r["pending"]
            if not p: return cfg, ask, auto, visti
            n = len(p["opts"]); path = r["path"] + [R.sample(range(n), R.randint(p["min"], min(p["max"], n))) if p["kind"] == "pick" else n - 1 if p["kind"] == "idle" and R.random() < .15 else R.randrange(n)]
        self.fail("la partita non finisce")

    def test_partite_a_caso(self):
        """Il motore non rifiuta nessuna scelta mostrata, e la stessa partita rivista come linea vale uguale."""
        tipi = set()
        for seme in range(40):
            with self.subTest(seme):
                cfg, ask, auto, visti = self.partita(seme); fine = visti[-1]; tipi |= {v["pending"]["kind"] for v in visti[:-1]}
                with S.config_file(cfg): e = S.trace(fine["path"], seed=(cfg["seed"], len(fine["path"]), ask))
                self.assertEqual((e["v"], [s["code"] for s in e["steps"]]), (fine["v"], [s["code"] for s in fine["steps"]]))
                for v in visti[::4]: self.assertEqual(T.table(cfg, v["path"], ask, auto), v)       # annullare riporta esattamente lì
        self.assertLessEqual({"idle", "pick", "yn", "chain", "opp"}, tipi)

    def scegli(self, r, t, code=None):
        """La posizione di una scelta, per tipo e carta."""
        return next(i for i, o in enumerate(r["pending"]["opts"]) if o["t"] == t and code in (None, o.get("code")))

    def test_avversario(self):
        """Emergenza: prima può rispondere Fioritura, poi Droll. Con Droll la seconda ricerca non è più possibile."""
        cfg = configura(["E - Emergency Call", "Reinforcement of the Army"]); r = T.table(cfg, [], True, True)
        r = T.table(cfg, r["path"] + [self.scegli(r, "act", EMERGENZA)], True, True); self.assertEqual((r["pending"]["kind"], {o.get("code") for o in r["pending"]["opts"]}), ("opp", {E.ASH, None}))
        fermata = T.table(cfg, r["path"] + [self.scegli(r, "trap", E.ASH)], True, True); self.assertTrue(fermata["steps"][0]["negated"]); self.assertEqual((fermata["steps"][0]["hit"], len(fermata["io"]["hand"])), (E.ASH, 1))
        t = T.table(cfg, fermata["path"] + [self.scegli(fermata, "act", c("Reinforcement of the Army"))], True, True); self.assertEqual(t["pending"]["kind"], "pick")      # Fioritura è già stata usata
        t = T.table(cfg, t["path"] + [[0]], True, True); self.assertEqual([o.get("code") for o in t["pending"]["opts"]], [E.DROLL, None]); t = T.table(cfg, t["path"] + [0], True, True); self.assertEqual([s["hit"] for s in t["steps"]], [E.ASH, E.DROLL])
        r = T.table(cfg, r["path"] + [self.scegli(r, "pass")], True, True); r = T.table(cfg, r["path"] + [[self.scegli(r, "card", SOLDATO)]], True, True); self.assertEqual(r["pending"]["opts"][0]["code"], E.DROLL)
        libera, ferma = (T.table(cfg, r["path"] + [self.scegli(r, *k)], True, True) for k in (("pass",), ("trap", E.DROLL))); rinforzi = lambda t: any(o["t"] == "act" and o["code"] == c("Reinforcement of the Army") for o in t["pending"]["opts"])
        self.assertTrue(rinforzi(libera)); self.assertFalse(rinforzi(ferma))

    def test_ferma_la_copia_giusta(self):
        """Con due Stratos sul Terreno, Veiler e Impermanenza annullano quello che si è attivato, non il primo che trovano."""
        STRATOS = c("Elemental HERO Stratos"); cfg = configura(["A Hero Lives", "Elemental HERO Stratos"]); r = T.table(cfg, [], True, True); r = T.table(cfg, r["path"] + [self.scegli(r, "act", c("A Hero Lives"))], True, True)
        def fino_a_stratos(r):
            while not (r["pending"]["kind"] == "opp" and r["pending"]["chain"] == STRATOS):
                p = r["pending"]; r = T.table(cfg, r["path"] + [[self.scegli(r, "card", STRATOS)] if p["kind"] == "pick" else len(p["opts"]) - 1 if p["kind"] == "opp" else 0], True, True)
            return r
        r = fino_a_stratos(r); r = T.table(cfg, r["path"] + [self.scegli(r, "pass")], True, True); r = T.table(cfg, r["path"] + [[self.scegli(r, "card", c("Elemental HERO Neos"))]], True, True); r = T.table(cfg, r["path"] + [self.scegli(r, "pass")], True, True)
        r = fino_a_stratos(T.table(cfg, r["path"] + [self.scegli(r, "ns", STRATOS)], True, True)); self.assertEqual([x["code"] for x in r["io"]["m"]], [STRATOS, STRATOS])
        for trappola in (E.VEILER, E.IMPERM):
            with self.subTest(trappola): t = T.table(cfg, r["path"] + [self.scegli(r, "trap", trappola)], True, True); self.assertTrue(t["steps"][-1].get("negated")); self.assertEqual(len(t["io"]["hand"]), len(r["io"]["hand"]))

    def test_senza_avversario_non_chiede(self):
        cfg = configura(["E - Emergency Call"]); r = T.table(cfg, [], False, True); r = T.table(cfg, r["path"] + [self.scegli(r, "act", EMERGENZA)], False, True); self.assertEqual(r["pending"]["kind"], "pick")

    def test_finestre_di_risposta(self):
        """Una Magia Rapida si può attivare in Draw Phase solo chiedendo tutte le finestre."""
        cfg = configura(["Mask Change", "Future Silence"], {"main": [c("Dark Magician Girl the Magician's Apprentice")], "extra": [], "weights": {}})
        self.assertEqual(T.table(cfg, [], False, False)["phase"], 1); self.assertEqual(T.table(cfg, [], False, True)["phase"], 4)

    def test_droll_non_risponde_in_draw_phase(self):
        """La stessa ricerca con Future Silence: in Main Phase Droll può rispondere, in Draw Phase no."""
        FS = c("Future Silence"); cfg = configura(["Future Silence"], {"main": [c(n) for n in ("Dark Magician Girl the Magician's Apprentice", "Soul Servant", "Dark Magical Curtain")], "extra": [], "weights": {}})
        for auto, t in ((False, "chain"), (True, "act")):
            r = T.table(cfg, [], True, auto); r = T.table(cfg, r["path"] + [self.scegli(r, t, FS)], True, auto); chiesto = []
            while not (r["done"] or r["pending"]["kind"] in ("idle", "chain")):
                o = r["pending"]["opts"]; chiesto += [x["code"] for x in o if x["t"] == "trap"]; r = T.table(cfg, r["path"] + ([[0]] if r["pending"]["kind"] == "pick" else [len(o) - 1]), True, auto)
            self.assertEqual(r["steps"][0]["code"], FS); self.assertEqual((E.ASH in chiesto, E.DROLL in chiesto, E.DROLL in r["steps"][0]["risks"]), (True, auto, auto))

    def test_fine_turno_posiziona_da_solo(self):
        cfg = configura(["Solemn Judgment", "Mask Change", "Elemental HERO Neos"]); r = T.table(cfg, [], False, True); r = T.table(cfg, r["path"] + [self.scegli(r, "end")], False, True); self.assertTrue(r["done"])
        self.assertEqual({x["code"] for x in r["io"]["s"]}, {c("Solemn Judgment"), c("Mask Change")}); self.assertEqual(r["io"]["hand"], [c("Elemental HERO Neos")])

    def test_dichiarare_tipo_e_attributo(self):
        cfg = configura(["Abyssal Designator"]); r = T.table(cfg, [], False, True); r = T.table(cfg, r["path"] + [self.scegli(r, "act")], False, True); scelte = lambda r: [(o["t"], o["n"]) for o in r["pending"]["opts"]]
        self.assertEqual(scelte(r), [("attr", n) for n in range(7)]); r = T.table(cfg, r["path"] + [4], False, True); self.assertEqual(scelte(r)[:22], [("race", n) for n in range(22)])

    def test_etichette_nelle_due_lingue(self):
        """Il Terreno arriva senza parole di una lingua sola: solo codici, e le etichette degli effetti in italiano e in inglese."""
        r = T.table(configura(["Polymerization", "Elemental HERO Liquid Soldier", "Elemental HERO Neos", "Mask Change"]), [], False, True); testi = {o["code"]: o["text"] for o in r["pending"]["opts"] if o["t"] == "act"}
        self.assertEqual(testi[c("Polymerization")], ["Evoca tramite Fusione", "Fusion Summon"]); self.assertEqual((r["phase"], r["pending"]["hint"]), (4, 0))

    def test_scelta_impossibile(self):
        for path in ([99], [[0, 1]]):
            with self.subTest(path), self.assertRaises(RuntimeError): T.table(configura(["E - Emergency Call"]), path, False, True)

    def test_consiglio_e_giudizio(self):
        cfg = configura(["E - Emergency Call", "Polymerization"], width=8, budget=900); r = T.table(cfg, [], True, True); r = T.table(cfg, r["path"] + [self.scegli(r, "act", EMERGENZA)], True, True); r = T.table(cfg, r["path"] + [self.scegli(r, "pass")], True, True)
        L = T.advice(cfg, r["path"], True)["line"]; self.assertEqual([s["code"] for s in L["steps"][:1]], [EMERGENZA]); self.assertGreater(L["v"], r["v"])
        r = T.table(cfg, r["path"] + [[self.scegli(r, "card", SOLDATO)]], True, True); r = T.table(cfg, r["path"] + [self.scegli(r, "pass")], True, True); r = T.table(cfg, r["path"] + [self.scegli(r, "end")], True, True); self.assertTrue(r["done"])
        e = T.judge(cfg, r["path"], True); self.assertEqual(e["v"], r["v"]); self.assertEqual({b["card"] for b in e["branches"]}, {E.ASH, E.DROLL}); self.assertLess(e["expected"], e["v"])
        self.assertEqual(next(b["v"] for b in e["branches"] if b["card"] == E.DROLL), max(b["v"] for b in e["branches"] if b["card"] == E.DROLL)); self.assertTrue(all(b["alt"]["steps"][0]["hit"] == b["card"] for b in e["branches"]))

if __name__ == "__main__": unittest.main()
