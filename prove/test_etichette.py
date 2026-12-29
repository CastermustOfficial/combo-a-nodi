"""Le etichette degli effetti in italiano: formule tradotte per intero, frasi prese dal testo della carta, mai italiano e inglese mescolati."""
import re, unittest
from comune import c
import engine as E, etichette as T

CASI = {
    "Special Summon 1 \"Elemental HERO\" monster from your Deck": 'Evoca Specialmente 1 mostro "EROE Elementale" dal tuo Deck',
    "Add 1 \"Blue-Eyes\" Spell/Trap from your Deck to your hand": 'Aggiungi 1 Magia/Trappola "Occhi Blu" dal tuo Deck alla tua mano',
    "Special Summon 2 monsters with different names from your GY?": "Evoca Specialmente 2 mostri con nomi diversi dal tuo Cimitero?",
    "Destroy all monsters your opponent controls": "Distruggi tutti i mostri controllati dall'avversario",
    "Destroy all Spells and Traps on the field": None,
    "Add 1 of your banished monsters to your hand": "Aggiungi 1 dei tuoi mostri banditi alla tua mano",
    "Special Summon 1 Level 4 or lower FIRE Dragon monster from your hand or GY in Defense Position": "Evoca Specialmente 1 mostro Drago FUOCO di Livello 4 o inferiore dalla tua mano o dal tuo Cimitero in Posizione di Difesa",
    "Fusion Summon 1 Fusion Monster from your Extra Deck": "Evoca tramite Fusione 1 Mostro Fusione dal tuo Extra Deck",
    "Return 1 card on the field to the hand": "Riporta 1 carta sul Terreno in mano",
    "Shuffle 1 card from your hand into the Deck, then draw 1 card": "Mischia nel Deck 1 carta dalla tua mano, poi pesca 1 carta",
    "Negate the activation, and if you do, destroy that card": "Annulla l'attivazione e distruggi quella carta",
    "Destroy this card and Special Summon 1 monster from your hand": "Distruggi questa carta ed Evoca Specialmente 1 mostro dalla tua mano",
    "Inflict 500 damage to your opponent": "Infliggi 500 danni all'avversario",
    "Excavate the top 3 cards of your Deck": "Scava le prime 3 carte del tuo Deck",
    "Change 1 monster to face-down Defense Position": "Metti 1 mostro coperto in Posizione di Difesa",
}
INGLESE = re.compile(r"\b(the|of|your|you|with|from|to|and|cards?|monsters?|this|that|its|their|is|are|was|by|or|if|when|during|until|each|both|other|another|can|cannot|opponent|field|hand|Summon|Destroy|Send|Return|Target|Banish|Negate|Search|Set|Activate|Counters?)\b")

class Etichette(unittest.TestCase):
    def test_formule(self):
        for en, it in CASI.items():
            with self.subTest(en):
                if it is None: self.assertTrue(T.traduci(en, E.italian).endswith("…")); continue      # non la conosce tutta: dice solo l'azione
                self.assertEqual(T.traduci(en, E.italian), it)

    def test_mai_mescolate(self):
        """Su tutto l'archivio: nessuna parola inglese fuori dalle virgolette, e quasi nessuna etichetta resta muta."""
        n = muta = 0
        for i, s in E._con.execute("select id,strs from cards where main=1 and strs<>''").fetchall():
            for k in range(len(s.split("\x1f"))):
                it, en = E.effect_label(i << 20 | k)
                if not en: self.assertEqual(it, ""); continue
                n += 1; muta += not it; m = INGLESE.search(re.sub(r'"[^"]*"', "", it)); self.assertIsNone(m, (en, it))
        self.assertGreater(n, 15000); self.assertLess(muta / n, .02)

    def test_frase_del_testo(self):
        """Una frase lunga copiata dal testo della carta diventa la frase italiana che le corrisponde."""
        en = 'You can discard 1 card; draw 1 card. If this card is sent to the GY while you control no monsters: You can Special Summon it.'; it = "Puoi scartare 1 carta; pesca 1 carta. Se questa carta viene mandata al Cimitero mentre non controlli mostri: puoi Evocarla Specialmente."
        s = "If this card is sent to the GY while you control no monsters: You can Special Summon it"; self.assertEqual(T.traduci(s, str, en, it), "Se questa carta viene mandata al Cimitero mentre non controlli mostri: puoi Evocarla Specialmente")
        self.assertEqual(T.traduci(s, str, en, it + " Un'altra frase."), "Evoca Specialmente…")      # le frasi non corrispondono: non si indovina

    def test_sigle_e_vuote(self):
        for s in ("", "-", "RIRA-JP", "DP22", "?"):
            with self.subTest(s): self.assertFalse(T.utile(s)); self.assertEqual(T.traduci(s), "")

    def test_domande_comuni(self): self.assertEqual(E.effect_label(60), ["Testa", "Heads"]); self.assertEqual(E.effect_label(9999), ["", ""])

if __name__ == "__main__": unittest.main()
