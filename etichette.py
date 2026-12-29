"""Le etichette degli effetti in italiano. L'archivio di Project Ignis le ha solo in inglese, scritte quasi sempre con le stesse formule:
qui si traducono pezzo per pezzo. Se una parte non è conosciuta si dice solo che cosa fa l'effetto ("Distruggi"), mai una frase mista."""
import functools, re

# ---------- vocabolario ----------
ATTRIBUTI = {"EARTH": "TERRA", "WATER": "ACQUA", "FIRE": "FUOCO", "WIND": "VENTO", "LIGHT": "LUCE", "DARK": "OSCURITÀ", "DIVINE": "DIVINO"}
TIPI = {"Warrior": "Guerriero", "Spellcaster": "Incantatore", "Fairy": "Fata", "Fiend": "Demone", "Zombie": "Zombie", "Machine": "Macchina", "Aqua": "Acqua", "Pyro": "Pyro", "Rock": "Roccia",
        "Winged Beast": "Bestia Alata", "Plant": "Pianta", "Insect": "Insetto", "Thunder": "Tuono", "Dragon": "Drago", "Beast-Warrior": "Guerriero-Bestia", "Beast": "Bestia", "Dinosaur": "Dinosauro",
        "Fish": "Pesce", "Sea Serpent": "Serpente Marino", "Reptile": "Rettile", "Psychic": "Psichico", "Divine-Beast": "Divinità-Bestia", "Wyrm": "Wyrm", "Cyberse": "Cyberso", "Illusion": "Illusione"}
# nome: (singolare, plurale, femminile)
NOMI = {"Spell/Trap Card": ("Carta Magia/Trappola", "Carte Magia/Trappola", 1), "Spell/Trap": ("Magia/Trappola", "Magie/Trappole", 1), "S/T card": ("Magia/Trappola", "Magie/Trappole", 1), "S/T": ("Magia/Trappola", "Magie/Trappole", 1),
        "Spell and Trap": ("Magia e Trappola", "Magie e Trappole", 1), "Spell or Trap": ("Magia o Trappola", "Magie o Trappole", 1), "Spell Card": ("Carta Magia", "Carte Magia", 1), "Trap Card": ("Carta Trappola", "Carte Trappola", 1),
        "Monster Card": ("Carta Mostro", "Carte Mostro", 1), "Spell": ("Magia", "Magie", 1), "Trap": ("Trappola", "Trappole", 1), "Monster Token": ("Segna-Mostro", "Segna-Mostro", 0), "Token": ("Segna-Mostro", "Segna-Mostro", 0),
        "monster": ("mostro", "mostri", 0), "card": ("carta", "carte", 1), "Tuner": ("Tuner", "Tuner", 0), "Xyz Material": ("Materiale Xyz", "Materiali Xyz", 0), "material": ("materiale", "materiali", 0),
        "Spell Counter": ("Segnalino Magia", "Segnalini Magia", 0), "Counter": ("Segnalino", "Segnalini", 0), "counter": ("segnalino", "segnalini", 0), "target": ("bersaglio", "bersagli", 0), "copy": ("copia", "copie", 1), "copie": ("copia", "copie", 1)}
QUALITA = {"Fusion": "Fusione", "Synchro": "Synchro", "Xyz": "Xyz", "Link": "Link", "Ritual": "Rituale", "Pendulum": "Pendulum", "Normal": "Normale", "Effect": "con Effetto", "Flip": "Scoperta", "Gemini": "Gemello", "Union": "Unione",
           "Spirit": "Spirit", "Toon": "Toon", "Tuner": "Tuner", "non-Tuner": "non-Tuner", "Continuous": "Continua", "Field": "Terreno", "Equip": "Equipaggiamento", "Quick-Play": "Rapida", "Counter": "Contro-Trappola"}
STATO = {"face-up": ("scoperto", "scoperti", "scoperta", "scoperte"), "face-down": ("coperto", "coperti", "coperta", "coperte"), "banished": ("bandito", "banditi", "bandita", "bandite"), "Set": ("posizionato", "posizionati", "posizionata", "posizionate"),
         "excavated": ("scavato", "scavati", "scavata", "scavate"), "revealed": ("rivelato", "rivelati", "rivelata", "rivelate"), "discarded": ("scartato", "scartati", "scartata", "scartate"), "drawn": ("pescato", "pescati", "pescata", "pescate"),
         "destroyed": ("distrutto", "distrutti", "distrutta", "distrutte"), "random": ("a caso",) * 4, "other": ("altro", "altri", "altra", "altre"), "equipped": ("equipaggiato", "equipaggiati", "equipaggiata", "equipaggiate"),
         "Special Summoned": ("Evocato Specialmente", "Evocati Specialmente", "Evocata Specialmente", "Evocate Specialmente"), "attacking": ("attaccante", "attaccanti", "attaccante", "attaccanti"), "attached": ("attaccato", "attaccati", "attaccata", "attaccate")}
DOVE = [(r"in your hand", "nella tua mano"), (r"in your (?:GY|Graveyard)", "nel tuo Cimitero"), (r"in (?:your opponent's|the opponent's|their) (?:GY|Graveyard)", "nel Cimitero dell'avversario"), (r"in either (?:player's )?(?:GY|Graveyard)", "in qualsiasi Cimitero"),
        (r"in the (?:GY|Graveyard)s?", "nel Cimitero"), (r"in your Deck", "nel tuo Deck"), (r"in your Extra Deck", "nel tuo Extra Deck"), (r"in your Pendulum Zones?", "nella tua Zona Pendulum"), (r"in (?:your|the) Spell (?:&|and) Trap Zones?", "nella tua Zona Magie & Trappole"),
        (r"in (?:the|your) Field Zone", "nella Zona Terreno"), (r"in (?:the|a|an) Extra Monster Zone", "nella Zona Mostri Extra"), (r"in the Main Monster Zone", "nella Zona Mostri Principale"),
        (r"(?:that )?you control", "che controlli"), (r"(?:that )?(?:your opponent|the opponent|they) controls?", "controllat{} dall'avversario"), (r"on (?:the|either) field", "sul Terreno"), (r"on your (?:side of the )?field", "sul tuo Terreno"),
        (r"on your opponent's (?:side of the )?field", "sul Terreno dell'avversario"), (r"in Attack Position", "in Posizione di Attacco"), (r"in Defense Position", "in Posizione di Difesa"), (r"in face-down Defense Position", "copert{} in Posizione di Difesa"), (r"in face-up Defense Position", "scopert{} in Posizione di Difesa"),
        (r"in face-up Attack Position", "scopert{} in Posizione di Attacco"), (r"in your opponent's hand", "nella mano dell'avversario")]
LUOGO = r"(?:hand|Main Deck|Extra Deck|Deck|GY|Graveyard|banishment|field|Spell & Trap Zone|Pendulum Zone|side of the field)"
DA = {"hand": "dalla {} mano", "Deck": "dal {} Deck", "Main Deck": "dal {} Main Deck", "Extra Deck": "dal {} Extra Deck", "GY": "dal {} Cimitero", "Graveyard": "dal {} Cimitero", "banishment": "dalle {} carte bandite", "field": "dal {} Terreno",
      "side of the field": "dal {} Terreno", "Spell & Trap Zone": "dalla {} Zona Magie & Trappole", "Pendulum Zone": "dalla {} Zona Pendulum"}
IN = {"hand": "alla {} mano", "Deck": "nel {} Deck", "Main Deck": "nel {} Main Deck", "Extra Deck": "nell'Extra Deck", "GY": "al Cimitero", "Graveyard": "al Cimitero", "grave": "al Cimitero", "field": "sul {} Terreno", "side of the field": "sul {} Terreno"}
FEMMINILI = {"hand", "banishment", "Spell & Trap Zone", "Pendulum Zone"}

def pulisci(s): return re.sub(r"\s+", " ", re.sub(r"\s+([.,;:?!])", r"\1", s)).replace(" ' ", " ").strip()

class Frase:
    """Legge una frase inglese da sinistra a destra. Ogni pezzo riconosciuto si toglie da self.s; se resta qualcosa la traduzione è incompleta."""
    def __init__(self, s, nomi): self.s, self.nomi, self.f, self.pl = s, nomi, 0, 0
    def prendi(self, regola, flags=0):
        m = re.match(r"(?:%s)(?![\w])\s*" % regola, self.s, flags)
        if m: self.s = self.s[m.end():]
        return m
    def virgolette(self):
        m = re.match(r'"([^"]+)"\s*', self.s)
        if not m: return None
        self.s = self.s[m.end():]; return '"%s"' % self.nomi(m[1])
    def nomi_e_o(self):
        """Uno o più nomi tra virgolette: "A", "B" o "C"."""
        a = [self.virgolette()]
        if not a[0]: return None
        while True:
            m = re.match(r'(, or |,? and/or |, and |, | or | and |or |and |and/or )(?=")', self.s)
            if not m: return "".join(a)
            k = m[1].strip(" ,"); self.s = self.s[m.end():]; a += [(", " if not k else " e/o " if k == "and/or" else " o " if k == "or" else " e "), self.virgolette() or ""]
    def oggetto(self):
        """Un gruppo nominale con le sue specificazioni, per esempio: 1 "X" monster from your Deck."""
        q = None; art = 0
        m = self.prendi(r"(?:up to (\d+)|(\d+) or more|(\d+)\+|(\d+)|an?|all|both|any number of|another|each|the|this|that|those|these|your|its)")
        if m:
            w = m[0].strip(); n = next((x for x in m.groups() if x), None); self.pl = 1 if n and int(n) != 1 or w in ("all", "both", "any number of", "those", "these") else 0
            q = {"a": "1", "an": "1", "all": "tutt{i} {gli}", "both": "entramb{i} {gli}", "any number of": "un numero qualsiasi di", "another": "un{a}'altr{o}", "each": "ogni", "the": "{il}", "this": "quest{o}", "that": "quel{lo}", "those": "que{i}", "these": "quest{o}", "your": "{il} tu{o}", "its": "{il} su{o}"}.get(w)
            if n: q = "fino a " + n if w.startswith("up to") else n + " o più" if "or more" in w or w.endswith("+") else n
            if n and self.prendi(r"of your"): q += " {dei} tu{oi}"; self.pl = art = 1
            if n and self.prendi(r"(?:of your )?opponent's"): q += " {dei} dell'avversario"; self.pl = 1 if n != "1" else 0; art = 2
        prima, dopo, stato, livello, nome = [], [], [], [], None
        while True:
            x = self.nomi_e_o()
            if x: dopo.append(x); continue
            m = self.prendi(r"Level/Rank (\d+)(?: or (lower|higher))?|Level (\d+)(?: or (lower|higher)|, (\d+), or (\d+)| or (\d+)| and (\d+))?|Rank (\d+)(?: or (lower|higher))?|Link-(\d+)(?: or (lower|higher))?|LINK-(\d+)")
            if m:
                g = m.groups(); alto = {"lower": " o inferiore", "higher": " o superiore"}
                if g[0]: livello.append("di Livello/Rango %s%s" % (g[0], alto.get(g[1], "")))
                elif g[2]: livello.append("di Livello %s%s" % (g[2], alto.get(g[3]) or (", %s o %s" % (g[4], g[5]) if g[4] else " o " + g[6] if g[6] else " e " + g[7] if g[7] else "")))
                elif g[8]: livello.append("di Rango %s%s" % (g[8], alto.get(g[9], "")))
                else: livello.append("Link-%s%s" % (g[10] or g[12], alto.get(g[11], "")))
                continue
            m = self.prendi("|".join(ATTRIBUTI))
            if m: dopo.append(("a", ATTRIBUTI[m[0].strip()])); self.lista(ATTRIBUTI, dopo); continue
            m = self.prendi("(%s)(?:-Type)?" % "|".join(sorted(TIPI, key=len, reverse=True)))
            if m: dopo.append(("t", TIPI[m[1]])); self.lista(TIPI, dopo); continue
            m = self.prendi("|".join(sorted(STATO, key=len, reverse=True)))
            if m: stato.append(m[0].strip()); continue
            m = re.match("(%s)s?(?![\\w/-])\\s*" % "|".join(sorted(NOMI, key=len, reverse=True)), self.s)
            k = self.prendi("(%s)(?=\\s+(?:%s|Monster)s?\\b| or | and |/)" % ("|".join(sorted(QUALITA, key=len, reverse=True)), "|".join(sorted(NOMI, key=len, reverse=True)))) if not (m and m[1] in ("Spell Counter",)) else None
            if k:
                prima.append(k[1])
                while True:
                    z = re.match(r"(, or | or |or |, | and |and |/)(?=(?:%s)\b)" % "|".join(QUALITA), self.s)
                    if not z: break
                    self.s = self.s[z.end():]; y = self.prendi("|".join(sorted(QUALITA, key=len, reverse=True))); prima.append((" o " if "or" in z[1] else " e " if "and" in z[1] else ", " if "," in z[1] else "/") + QUALITA[y[0].strip()])
                continue
            m = re.match("(%s|Monster)(\\(s\\)|s|/s)?(?![\\w/-])\\s*" % "|".join(sorted(NOMI, key=len, reverse=True)), self.s)
            if m: self.s = self.s[m.end():]; nome = (NOMI.get(m[1]) or NOMI["monster"]); self.pl = 1 if m[2] and m[2] != "(s)" or self.pl else 0; break
            break
        if nome is None and any(isinstance(x, tuple) for x in dopo): nome = NOMI["monster"]      # "1 Dinosaur" è un mostro
        if nome is None:
            if self.prendi(r"it|them"): return "@"
            if stato and stato[-1] in ("Set",): return None
            if not any(isinstance(x, str) for x in dopo) or prima or len(dopo) > 1: return None      # soltanto un nome: 1 "X"
        self.f = nome[2] if nome else 0
        testa = (nome[self.pl] if nome else "")
        if prima and nome:
            v = [QUALITA.get(x, x) for x in prima]
            if nome is NOMI["monster"]: testa = "Mostri" if self.pl else "Mostro"
            elif nome in (NOMI["Spell"], NOMI["Trap"], NOMI["Spell Card"], NOMI["Trap Card"]) and v[0] == "Normale": pass
            elif "Contro-Trappola" in v: testa, v = ("Contro-Trappole" if self.pl else "Contro-Trappola"), []
            testa += " " + "".join((" " if i and x[0] not in " ,/" else "") + x for i, x in enumerate(v)) if v else ""
        pezzi = [testa] + [x[1] if isinstance(x, tuple) else x for x in sorted(dopo, key=lambda x: {"t": 1, "a": 2, ",": 3}.get(x[0], 0) if isinstance(x, tuple) else 0)] + livello + [STATO[x][self.f * 2 + self.pl] for x in stato if x != "other"]
        corpo = " ".join(p for p in pezzi if p)
        if "other" in stato: corpo = STATO["other"][self.f * 2 + self.pl] + " " + corpo
        if q is None and nome and not self.pl: q = "{il}" if nome is NOMI["target"] else "1"
        r = self.accorda((q + " " if q else "") + corpo, corpo)
        if art and nome is None: return None
        if art == 2: r = r.replace(" {dei} dell'avversario", "") + " dell'avversario"
        while True:
            x = self.specifica()
            if x is None: return pulisci(r)
            r += x if x[0] == "," else " " + x
    def lista(self, tab, dopo):
        """Seguiti di tipi o attributi: FIRE or WATER, Insect, Plant, or Reptile."""
        while True:
            m = re.match(r"(, or |, and |, | or | and |or |and |and/or |/)(?=(?:%s)\b)" % "|".join(sorted(tab, key=len, reverse=True)), self.s)
            if not m: return
            self.s = self.s[m.end():]; y = self.prendi("(%s)(?:-Type)?" % "|".join(sorted(tab, key=len, reverse=True))); dopo[-1] = (dopo[-1][0], dopo[-1][1] + (" o " if "or" in m[1] else " e " if "and" in m[1] else ", " if "," in m[1] else "/") + tab[y[1]])
    def accorda(self, r, corpo):
        f, p = self.f, self.pl; o = ("o", "i", "a", "e")[f * 2 + p]; c = corpo.lstrip('"').lower(); voc = c[:1] in "aeiou"; esse = bool(re.match(r"s[^aeiou]|z|gn|ps|x", c))
        il = ("l'" if voc else "la ") if f and not p else "le " if f else ("l'" if voc else "lo " if esse else "il ") if not p else ("gli " if voc or esse else "i ")
        r = r.replace("{il} tu{o}", ("la tua" if not p else "le tue") if f else ("il tuo" if not p else "i tuoi")).replace("{il} su{o}", ("la sua" if not p else "le sue") if f else ("il suo" if not p else "i suoi"))
        r = r.replace("{dei} tu{oi}", "delle tue" if f else "dei tuoi")
        r = r.replace("{il} ", il).replace("{gli} ", ("le " if f else "gli " if voc or esse else "i ")).replace("{i}", "e" if f else "i")
        r = r.replace("quel{lo} ", ("quell'" if voc else "quella ") if f else ("quell'" if voc else "quello " if esse else "quel ")).replace("que{i} ", "quelle " if f else "quegli " if voc or esse else "quei ")
        return r.replace("un{a}'altr{o}", "un'altra" if f else "un altro").replace("quest{o}", "quest" + o)
    def luoghi(self, tab, suo):
        """Una o più zone: your hand, Deck, and/or GY."""
        fuori = []
        while True:
            m = re.match(r"(?:your |the |its )?(%s)(?![\w-])\s*" % LUOGO, self.s)
            if not m or m[1] not in tab: return None if not fuori else fuori
            self.s = self.s[m.end():]; f = m[1] in FEMMINILI; fuori.append(tab[m[1]].format("tua" if f and m[1] == "hand" else "tua" if f and m[1] != "banishment" else "tue" if f else "tuo") if suo else tab[m[1]].replace("{} ", ""))
            z = re.match(r"(, and/or |, or |, and |, |and/or |or |and )(?=(?:your |the )?%s)" % LUOGO, self.s)
            if not z: return fuori
            self.s = self.s[z.end():]; fuori.append(" e/o " if "and/or" in z[1] else " o " if "or" in z[1] else " e " if "and" in z[1] else ", ")
    def specifica(self):
        o = ("o", "i", "a", "e")[self.f * 2 + self.pl]
        for a, b in sorted(DOVE, key=lambda x: -len(x[0])):
            if self.prendi(a): return b.replace("{}", o)
        m = re.match(r"from (?:your opponent's|the opponent's|their) (hand|Extra Deck|Deck|GY|Graveyard|side of the field|field)(?![\w-])\s*", self.s)
        if m: self.s = self.s[m.end():]; return DA[m[1]].replace("{} ", "") + " dell'avversario"
        if self.prendi(r"from either (?:player's )?(?:GY|Graveyard)"): return "da qualsiasi Cimitero"
        if self.prendi(r"from (?:among )?(?:your )?banished cards|that is banished"): return "fra le carte bandite"
        m = re.match(r"from (?=(?:your |the )?%s)" % LUOGO, self.s)
        if m:
            t = self.s; self.s = self.s[m.end():]; suo = self.s.startswith("your"); l = self.luoghi(DA, suo)
            if l: return "".join(l)
            self.s = t; return None
        m = self.prendi(r"with (\d+) or (less|more) (ATK/DEF|ATK|DEF)")
        if m: return "con %s o %s %s" % (m[1], "meno" if m[2] == "less" else "più", m[3])
        m = self.prendi(r"with (\d+) (ATK/DEF|ATK|DEF)(?:(?: and|/)\s*(\d+) DEF)?")
        if m: return "con %s %s%s" % (m[1], m[2], " e %s DEF" % m[3] if m[3] else "")
        if self.prendi(r"with (?:different|other) names?(?: from each other)?"): return "con nomi diversi"
        if self.prendi(r"with the same name"): return "con lo stesso nome"
        if self.prendi(r"with a different name"): return "con un nome diverso"
        if self.prendi(r"with different (?:original )?names"): return "con nomi diversi"
        if self.prendi(r"that (?:specifically )?(?:mentions?|lists?)"):
            x = self.nomi_e_o(); return "che menzion%s %s" % ("ano" if self.pl else "a", x) if x else None
        if self.prendi(r"that was Special Summoned this turn"): return "Evocat%s Specialmente in questo turno" % o
        m = re.match(r",? except ", self.s) or re.match(r",? ?except (?=\")", self.s)
        if m:
            t = self.s; self.s = self.s[m.end():]; k = (self.f, self.pl); x = self.nomi_e_o() if self.s[:1] == '"' and not re.match(r'"[^"]+" (?:monster|card|Spell|Trap)', self.s) else self.oggetto(); self.f, self.pl = k
            if x and x != "@": return ", eccetto " + x
            self.s = t; return None
        m = re.match(r"(or|and|and/or) (?=(?:up to )?\d+ |\")", self.s)
        if m:
            t = self.s; self.s = self.s[m.end():]; k = (self.f, self.pl); x = self.oggetto(); self.f, self.pl = k
            if x and x != "@": return {"or": "o ", "and": "e ", "and/or": "e/o "}[m[1]] + x
            self.s = t
        return None

# ---------- verbi ----------
EVOCA = {"Special Summon": "Evoca Specialmente", "Normal Summon": "Evoca Normalmente", "Tribute Summon": "Evoca tramite Tributo", "Fusion Summon": "Evoca tramite Fusione", "Synchro Summon": "Evoca Synchro", "Ritual Summon": "Evoca tramite Rituale",
         "Xyz Summon": "Evoca Xyz", "Link Summon": "Evoca Link", "Pendulum Summon": "Evoca Pendulum", "Flip Summon": "Evoca per Scoperta", "Summon": "Evoca"}
VERBI = {**EVOCA, "Destroy": "Distruggi", "Banish": "Bandisci", "Negate": "Annulla", "Search": "Cerca", "Add": "Aggiungi", "Send": "Manda", "Return": "Riporta", "Shuffle": "Mischia nel Deck", "Set": "Posiziona", "Target": "Scegli come bersaglio", "Equip": "Equipaggia",
         "Attach": "Attacca", "Reveal": "Rivela", "Tribute": "Offri come Tributo", "Select": "Scegli", "Choose": "Scegli", "Take": "Prendi", "Discard": "Scarta", "Detach": "Stacca", "Place": "Metti", "Put": "Metti", "Draw": "Pesca", "Excavate": "Scava", "Remove": "Rimuovi",
         "Move": "Sposta", "Activate": "Attiva", "Halve": "Dimezza", "Double": "Raddoppia", "Flip": "Gira", "Copy": "Copia", "Look at": "Guarda", "Release": "Offri come Tributo", "Recover": "Recupera", "Salvage": "Recupera"}
CLITICO = {"Evoca Specialmente": "Evocalo Specialmente", "Evoca Normalmente": "Evocalo Normalmente", "Distruggi": "Distruggilo", "Bandisci": "Bandiscilo", "Annulla": "Annullalo", "Aggiungi": "Aggiungilo", "Manda": "Mandalo", "Riporta": "Riportalo", "Mischia nel Deck": "Mischialo nel Deck",
           "Posiziona": "Posizionalo", "Equipaggia": "Equipaggialo", "Attacca": "Attaccalo", "Rivela": "Rivelalo", "Offri come Tributo": "Offrilo come Tributo", "Prendi": "Prendilo", "Scarta": "Scartalo", "Metti": "Mettilo", "Evoca": "Evocalo", "Gira": "Giralo", "Attiva": "Attivalo", "Sposta": "Spostalo"}
# Formule fisse, senza maiuscole e senza punto finale.
FISSE = {}
for riga in """search|Cerca
search card|Cerca una carta
search monster|Cerca un mostro
search a card|Cerca una carta
search from deck|Cerca dal Deck
destroy|Distruggi
destruction|Distruggi
destroy card|Distruggi una carta
destroy a card|Distruggi una carta
destroy cards|Distruggi delle carte
destroy monster|Distruggi un mostro
destroy monsters|Distruggi dei mostri
monster destruction|Distruggi un mostro
card destruction|Distruggi una carta
destroy spell/trap|Distruggi una Magia/Trappola
destroy spells/traps|Distruggi Magie/Trappole
s/t destruction|Distruggi una Magia/Trappola
spell/trap destruction|Distruggi una Magia/Trappola
self-destruct|Distruggi questa carta
self destruct|Distruggi questa carta
self destruction|Distruggi questa carta
self-destruction|Distruggi questa carta
negate|Annulla
negate effect|Annulla l'effetto
negate effects|Annulla gli effetti
negate the effect|Annulla l'effetto
negate the effects|Annulla gli effetti
negate that effect|Annulla quell'effetto
negate its effects|Annulla i suoi effetti
negate activation|Annulla l'attivazione
negate the activation|Annulla l'attivazione
negate that activation|Annulla quell'attivazione
negate and destroy|Annulla e distruggi
negate and banish|Annulla e bandisci
negate and search|Annulla e cerca
negate attack|Annulla l'attacco
negate the attack|Annulla l'attacco
negate that attack|Annulla quell'attacco
negate summon|Annulla l'Evocazione
negate the summon|Annulla l'Evocazione
negate special summon|Annulla l'Evocazione Speciale
negate the activation and destroy that card|Annulla l'attivazione e distruggi quella carta
negate the activation, and if you do, destroy that card|Annulla l'attivazione e distruggi quella carta
negate the activation, and if you do, destroy it|Annulla l'attivazione e distruggi quella carta
negate the activation, and if you do, banish that card|Annulla l'attivazione e bandisci quella carta
negate the activation, and if you do, banish it|Annulla l'attivazione e bandisci quella carta
negate that opponent's effect|Annulla quell'effetto dell'avversario
negate the effects of cards your opponent controls|Annulla gli effetti delle carte dell'avversario
inflict damage|Infliggi danni
damage|Infliggi danni
burn|Infliggi danni
deal damage|Infliggi danni
inflict damage to your opponent|Infliggi danni all'avversario
take damage|Subisci danni
gain lp|Guadagna LP
recover|Guadagna LP
recover lp|Guadagna LP
lp recovery|Guadagna LP
increase lp|Guadagna LP
heal|Guadagna LP
pay lp|Paga LP
reduce damage|Riduci i danni
no damage|Nessun danno
add to hand|Aggiungi alla mano
add card|Aggiungi una carta
add a card to your hand|Aggiungi una carta alla mano
add this card to your hand|Aggiungi questa carta alla mano
add this card to hand|Aggiungi questa carta alla mano
add a target to the hand|Aggiungi il bersaglio alla mano
return to hand|Riporta in mano
return to the hand|Riporta in mano
back to hand|Riporta in mano
return hand|Riporta in mano
bounce|Riporta in mano
return to deck|Rimetti nel Deck
return to the deck|Rimetti nel Deck
back to deck|Rimetti nel Deck
return to extra deck|Rimetti nell'Extra Deck
return to the extra deck|Rimetti nell'Extra Deck
return this card to the extra deck|Rimetti questa carta nell'Extra Deck
return this card to the hand|Riporta questa carta in mano
return this card to your hand|Riporta questa carta in mano
return this card from the field to the hand|Riporta questa carta dal Terreno in mano
return to gy|Rimetti nel Cimitero
return to the gy|Rimetti nel Cimitero
return to graveyard|Rimetti nel Cimitero
shuffle|Mischia nel Deck
shuffle to deck|Mischia nel Deck
shuffle into deck|Mischia nel Deck
shuffle into the deck|Mischia nel Deck
shuffle deck|Mischia il Deck
shuffle your deck|Mischia il Deck
banish|Bandisci
banishment|Bandisci
banish card|Bandisci una carta
banish face-down|Bandisci coperta
banish and special summon|Bandisci ed Evoca Specialmente
equip|Equipaggia
equip card|Equipaggia una carta
equip this card|Equipaggia questa carta
unequip|Togli l'equipaggiamento
draw|Pesca
draw card|Pesca una carta
draw cards|Pesca delle carte
draw a card|Pesca una carta
discard|Scarta
discard hand|Scarta la mano
discard card|Scarta una carta
discard your hand|Scarta la mano
mill|Manda carte dal Deck al Cimitero
send to graveyard|Manda al Cimitero
send to gy|Manda al Cimitero
send to the gy|Manda al Cimitero
send to the graveyard|Manda al Cimitero
send to grave|Manda al Cimitero
send from deck to the graveyard|Manda dal Deck al Cimitero
send from deck to gy|Manda dal Deck al Cimitero
send opponent's top deck to grave|Manda al Cimitero la prima carta del Deck dell'avversario
special summon|Evoca Specialmente
special summon itself|Evoca Specialmente questa carta
special summon self|Evoca Specialmente questa carta
special summon this card|Evoca Specialmente questa carta
special summon it|Evocalo Specialmente
special summon itself from hand|Evoca Specialmente questa carta dalla mano
special summon a target|Evoca Specialmente il bersaglio
special summon from hand|Evoca Specialmente dalla mano
special summon from the hand|Evoca Specialmente dalla mano
special summon from your hand|Evoca Specialmente dalla mano
special summon from deck|Evoca Specialmente dal Deck
special summon from the deck|Evoca Specialmente dal Deck
special summon from your deck|Evoca Specialmente dal Deck
special summon from extra deck|Evoca Specialmente dall'Extra Deck
special summon from the extra deck|Evoca Specialmente dall'Extra Deck
special summon from graveyard|Evoca Specialmente dal Cimitero
special summon from the graveyard|Evoca Specialmente dal Cimitero
special summon from the gy|Evoca Specialmente dal Cimitero
special summon from gy|Evoca Specialmente dal Cimitero
special summon from your gy|Evoca Specialmente dal Cimitero
special summon from banishment|Evoca Specialmente un mostro bandito
special summon to your field|Evoca Specialmente sul tuo Terreno
special summon it to your field|Evocalo Specialmente sul tuo Terreno
special summon to your opponent's field|Evoca Specialmente sul Terreno dell'avversario
special summon it to your opponent's field|Evocalo Specialmente sul Terreno dell'avversario
special summon it to the opponent's field|Evocalo Specialmente sul Terreno dell'avversario
special summon this card to your opponent's field|Evoca Specialmente questa carta sul Terreno dell'avversario
special summon token|Evoca Specialmente un Segna-Mostro
special summon a token|Evoca Specialmente un Segna-Mostro
special summon tokens|Evoca Specialmente dei Segna-Mostro
token|Evoca Specialmente un Segna-Mostro
tokens|Evoca Specialmente dei Segna-Mostro
summon token|Evoca Specialmente un Segna-Mostro
special summon this card as a normal monster|Evoca Specialmente questa carta come Mostro Normale
special summon this card as an effect monster|Evoca Specialmente questa carta come Mostro con Effetto
special summon this card as a tuner|Evoca Specialmente questa carta come Tuner
normal summon|Evoca Normalmente
normal summon without tribute|Evoca Normalmente senza Tributo
normal summon without tributing|Evoca Normalmente senza Tributo
normal summon this card without tributing|Evoca Normalmente questa carta senza Tributo
additional normal summon|Evocazione Normale aggiuntiva
extra normal summon|Evocazione Normale aggiuntiva
tribute summon|Evoca tramite Tributo
fusion summon|Evoca tramite Fusione
fusion|Evoca tramite Fusione
synchro summon|Evoca Synchro
ritual summon|Evoca tramite Rituale
xyz summon|Evoca Xyz
link summon|Evoca Link
pendulum summon|Evoca Pendulum
summon|Evoca
destroy and special summon|Distruggi ed Evoca Specialmente
destroy and search|Distruggi e cerca
destroy and draw|Distruggi e pesca
destroy and damage|Distruggi e infliggi danni
destroy and inflict damage|Distruggi e infliggi danni
destroy and banish|Distruggi e bandisci
search and set|Cerca e posiziona
search or special summon|Cerca o Evoca Specialmente
search and discard|Cerca e scarta
draw and discard|Pesca e scarta
select the card to add to your hand or special summon|Scegli se aggiungerla alla mano o Evocarla Specialmente
increase atk|Aumenta l'ATK
increase its atk|Aumenta il suo ATK
increase this card's atk|Aumenta l'ATK di questa carta
gain atk|Aumenta l'ATK
gain attack|Aumenta l'ATK
atk up|Aumenta l'ATK
raise atk|Aumenta l'ATK
increase def|Aumenta la DEF
gain def|Aumenta la DEF
increase atk/def|Aumenta ATK e DEF
increase atk and def|Aumenta ATK e DEF
gain atk/def|Aumenta ATK e DEF
gain atk and def|Aumenta ATK e DEF
decrease atk|Riduci l'ATK
reduce atk|Riduci l'ATK
lower atk|Riduci l'ATK
lower attack|Riduci l'ATK
lose atk|Riduci l'ATK
atk down|Riduci l'ATK
decrease atk/def|Riduci ATK e DEF
reduce atk/def|Riduci ATK e DEF
lose atk/def|Riduci ATK e DEF
loses atk and def|Riduci ATK e DEF
change atk|Cambia l'ATK
change atk/def|Cambia ATK e DEF
change atk and def|Cambia ATK e DEF
change its atk|Cambia il suo ATK
change def|Cambia la DEF
atk change|Cambia l'ATK
halve atk|Dimezza l'ATK
halve atk/def|Dimezza ATK e DEF
double atk|Raddoppia l'ATK
switch atk and def|Scambia ATK e DEF
switch atk/def|Scambia ATK e DEF
swap atk and def|Scambia ATK e DEF
change level|Cambia Livello
increase level|Aumenta il Livello
decrease level|Riduci il Livello
reduce level|Riduci il Livello
change this card's level|Cambia il Livello di questa carta
change its level|Cambia il suo Livello
level change|Cambia Livello
change rank|Cambia Rango
change scale|Cambia la Scala Pendulum
change pendulum scale|Cambia la Scala Pendulum
change name|Cambia nome
change its name|Cambia il suo nome
change attribute|Cambia Attributo
change its attribute|Cambia il suo Attributo
change type|Cambia Tipo
change battle position|Cambia posizione di battaglia
change its battle position|Cambia la sua posizione di battaglia
change position|Cambia posizione di battaglia
battle position change|Cambia posizione di battaglia
change to defense position|Metti in Posizione di Difesa
change to attack position|Metti in Posizione di Attacco
change to face-down defense position|Metti coperto in Posizione di Difesa
change this card to face-down defense position|Metti questa carta coperta in Posizione di Difesa
change it to face-down defense position|Mettilo coperto in Posizione di Difesa
flip into face-down defense position|Metti coperto in Posizione di Difesa
flip face-down|Metti coperto
flip face-up|Gira scoperto
change attack target|Cambia il bersaglio dell'attacco
change target|Cambia bersaglio
change control|Cambia controllo
take control|Prendi il controllo
gain control|Prendi il controllo
switch control|Scambia il controllo
take control of it|Prendine il controllo
return control|Restituisci il controllo
give control|Cedi il controllo
set|Posiziona
set this card|Posiziona questa carta
set card|Posiziona una carta
set it|Posizionala
set a card|Posiziona una carta
set spell/trap|Posiziona una Magia/Trappola
set itself|Posiziona questa carta
place|Metti sul Terreno
place counter|Metti un segnalino
place counters|Metti dei segnalini
add counter|Metti un segnalino
add counters|Metti dei segnalini
place a counter|Metti un segnalino
remove counter|Rimuovi un segnalino
remove counters|Rimuovi dei segnalini
place spell counter|Metti un Segnalino Magia
place spell counters|Metti dei Segnalini Magia
place a-counters|Metti dei Segnalini A
place in pendulum zone|Metti nella Zona Pendulum
place in pend zone|Metti nella Zona Pendulum
place in the pendulum zone|Metti nella Zona Pendulum
place this card in your pendulum zone|Metti questa carta nella tua Zona Pendulum
place this card in the pendulum zone|Metti questa carta nella Zona Pendulum
place this card in your spell & trap zone as a continuous spell|Metti questa carta nella Zona Magie & Trappole come Magia Continua
place this card in your spell & trap zone as a continuous trap|Metti questa carta nella Zona Magie & Trappole come Trappola Continua
place as a continuous trap|Metti come Trappola Continua
place as a continuous spell|Metti come Magia Continua
place it on the top of the deck|Mettila in cima al Deck
place it on the bottom of the deck|Mettila in fondo al Deck
top of the deck|In cima al Deck
top of deck|In cima al Deck
bottom of the deck|In fondo al Deck
bottom of deck|In fondo al Deck
attach|Attacca come materiale
attach as xyz material|Attacca come Materiale Xyz
attach as material|Attacca come materiale
attach material|Attacca un materiale
attach xyz material|Attacca un Materiale Xyz
attach this card|Attacca questa carta come materiale
detach|Stacca un materiale
detach material|Stacca un materiale
detach xyz material|Stacca un Materiale Xyz
excavate|Scava
move|Sposta
reveal|Rivela
reveal card|Rivela una carta
confirm|Guarda
activate|Attiva
activated|Attiva
activate only|Attiva soltanto
activate this card|Attiva questa carta
activate card|Attiva una carta
activate effect|Attiva l'effetto
activate the effect|Attiva l'effetto
activate 1 effect|Attiva 1 effetto
activate an effect|Attiva un effetto
activate 1 of these effects|Attiva 1 di questi effetti
activate 1 of these effects;|Attiva 1 di questi effetti
apply 1 of these effects|Applica 1 di questi effetti
apply effect|Applica l'effetto
apply effects|Applica gli effetti
apply an effect|Applica un effetto
apply the effect|Applica l'effetto
apply these effects in sequence|Applica questi effetti in sequenza
apply both effects, in sequence|Applica entrambi gli effetti, in sequenza
apply both effects|Applica entrambi gli effetti
select effect|Scegli l'effetto
select an effect|Scegli un effetto
select 1 effect|Scegli 1 effetto
copy effect|Copia l'effetto
attack again|Attacca di nuovo
attack twice|Attacca due volte
multiple attacks|Più attacchi
multiple attack|Più attacchi
double attack|Attacca due volte
second attack|Secondo attacco
direct attack|Attacca direttamente
attack directly|Attacca direttamente
attack all monsters|Attacca tutti i mostri
end the battle phase|Termina la Battle Phase
end battle phase|Termina la Battle Phase
coin toss|Lancia una moneta
toss a coin|Lancia una moneta
toss coin|Lancia una moneta
roll a die|Lancia un dado
roll die|Lancia un dado
dice roll|Lancia un dado
destroy this card|Distruggi questa carta
destroy it|Distruggilo
destroy that card|Distruggi quella carta
destroy that monster|Distruggi quel mostro
do not negate|Non annullare
do nothing|Non fare niente
prevent destruction|Evita la distruzione
prevent the destruction|Evita la distruzione
protection|Proteggi
destruction replacement|Sostituisci la distruzione
destroy replace|Sostituisci la distruzione
cannot be destroyed|Non può essere distrutto
cannot be destroyed by battle|Non può essere distrutto in battaglia
cannot attack|Non può attaccare
can be activated this turn|Può essere attivata in questo turno
cannot be activated this turn|Non può essere attivata in questo turno
treat as tuner|Trattalo come Tuner
piercing|Danno da combattimento perforante
piercing damage|Danno da combattimento perforante
hand|Mano
deck|Deck
extra deck|Extra Deck
graveyard|Cimitero
gy|Cimitero
your field|Il tuo Terreno
opponent's field|Il Terreno dell'avversario
your opponent's field|Il Terreno dell'avversario
monster|Mostro
spell|Magia
trap|Trappola
monsters|Mostri
spells|Magie
traps|Trappole
monster card|Carta Mostro
spell card|Carta Magia
trap card|Carta Trappola
yes|Sì
no|No
heads|Testa
tails|Croce
maintain|Mantieni
maintenance|Mantieni
maintenance cost|Paga il costo di mantenimento
pay maintenance cost|Paga il costo di mantenimento
look at your opponent's extra deck|Guarda l'Extra Deck dell'avversario
look at your opponent's hand|Guarda la mano dell'avversario
look at your opponent's set cards|Guarda le carte coperte dell'avversario
look at set card|Guarda una carta coperta
skip draw phase|Salta la Draw Phase
skip your draw phase|Salta la tua Draw Phase
reset|Azzera
reset effect|Azzera l'effetto
handtrap|Dalla mano""".splitlines():
    a, b = riga.split("|"); FISSE[a] = b

CONNETTIVI = [(", and if you do, also ", " e anche "), (", and if you do, ", " e, se lo fai, "), (", also, after that, ", ", poi "), (", also ", " e anche "), (", then ", ", poi "), (", and then ", ", poi "), (" and then ", ", poi "), (", and ", " e "), ("; ", "; "), (" and ", " e "), (" or ", " o "), (", ", ", ")]
INIZI = r"(?=(?:%s)\b)" % "|".join(sorted((v.lower() for v in list(VERBI) + ["inflict", "gain", "increase", "decrease", "reduce", "change", "make", "end", "draw", "pay", "apply", "it gains", "this card gains", "lose", "switch"]), key=len, reverse=True))

def clausola(s, nomi):
    """Una sola azione. None se non si capisce tutta."""
    s = s.strip(); k = s.lower().rstrip(".")
    if k in FISSE: return FISSE[k]
    m = re.fullmatch(r"(?:Inflict |Deal )?(\d+) damage(?: to your opponent)?", s, re.I)
    if m: return "Infliggi %s danni%s" % (m[1], " all'avversario" if "opponent" in s else "")
    m = re.fullmatch(r"(Take|Gain|Recover|Pay|Lose) (\d+) (damage|LP|Life Points)", s, re.I)
    if m: return {"take": "Subisci %s danni", "gain": "Guadagna %s LP", "recover": "Guadagna %s LP", "pay": "Paga %s LP", "lose": "Perdi %s LP"}[m[1].lower()] % m[2]
    m = re.fullmatch(r"Draw (\d+)(?: cards?)?", s, re.I)
    if m: return "Pesca %s cart%s" % (m[1], "a" if m[1] == "1" else "e")
    m = re.fullmatch(r"(Increase|Decrease|Reduce) (this card's|its|the|that monster's)? ?(ATK/DEF|ATK and DEF|ATK|DEF|Level|Rank) by (\d+)", s, re.I)
    if m: return "%s %s%s di %s" % ("Aumenta" if m[1].lower() == "increase" else "Riduci", {"ATK": "l'ATK", "DEF": "la DEF", "Level": "il Livello", "Rank": "il Rango"}.get(m[3], "ATK e DEF"), {"this card's": " di questa carta", "that monster's": " di quel mostro"}.get(m[2], ""), m[4])
    m = re.fullmatch(r"(?:Make )?(this card|it|that monster|the monster) gains? (\d+) (ATK/DEF|ATK and DEF|ATK|DEF)", s, re.I) or re.fullmatch(r"(?:Gain|Increase)()\s?(\d+) (ATK/DEF|ATK and DEF|ATK|DEF)", s, re.I)
    if m: return "%s %s %s" % ({"this card": "Questa carta guadagna", "that monster": "Quel mostro guadagna", "the monster": "Il mostro guadagna", "it": "Guadagna"}.get(m[1].lower(), "Guadagna"), m[2], m[3].replace("and", "e"))
    m = re.fullmatch(r"(?:Change |Reduce )?(?:its |this card's )?(ATK|DEF|Level|Rank)(?: becomes| to) (\d+)", s, re.I)
    if m: return "%s diventa %s" % ({"ATK": "L'ATK", "DEF": "La DEF", "Level": "Il Livello", "Rank": "Il Rango"}.get(m[1], m[1]), m[2])
    m = re.fullmatch(r"(?:Reduce|Change) (?:the )?damage to (\d+)", s, re.I)
    if m: return "I danni diventano %s" % m[1]
    m = re.fullmatch(r"(%s) \((\"[^\"]+\")\)" % "|".join(EVOCA), s)
    if m: return "%s (%s)" % (EVOCA[m[1]], '"%s"' % nomi(m[2][1:-1]))
    m = re.fullmatch(r"(Activate|Apply) (\d+) of (?:these effects|the \"([^\"]+)\" effects);?", s)
    if m: return "%s %s %s" % ("Attiva" if m[1] == "Activate" else "Applica", m[2], 'degli effetti di "%s"' % nomi(m[3]) if m[3] else "di questi effetti")
    m = re.fullmatch(r"(Activate|Apply|Copy)(?: the)? effects? of \"([^\"]+)\"", s)
    if m: return '%s l\'effetto di "%s"' % ({"Activate": "Attiva", "Apply": "Applica", "Copy": "Copia"}[m[1]], nomi(m[2]))
    m = re.fullmatch(r"(Activate|Tribute Summon|Xyz Summon|Normal Summon|Special Summon|Fusion Summon|Summon|Link Summon|Synchro Summon)(?: by)? using (a|another)? ?(.+)", s)
    if m:
        f = Frase(("1 " if m[2] else "") + m[3], nomi); x = f.oggetto()
        return "%s usando %s" % (VERBI[m[1]], ("un altro " + re.sub(r"^1 ", "", x) if m[2] == "another" else x)) if x and x != "@" and not f.s else None
    m = re.fullmatch(r"Tribute Summon (?:by Tributing|with) (.+?)( Tributes?)?", s)
    if m:
        if m[2]: return "Evoca tramite Tributo con %s Tribut%s" % (m[1], "o" if m[1] == "1" else "i") if m[1].isdigit() else None
        f = Frase(m[1], nomi); x = f.oggetto(); return "Evoca tramite Tributo offrendo " + x if x and x != "@" and not f.s else None
    m = re.fullmatch(r"(?:Send|Banish)( face-down)? the top (?:(\d+) )?cards? of (your opponent's|your|each player's|both players') Deck(?: to the (?:GY|Graveyard))?( face-down)?", s) 
    if m: return "%s l%s prim%s %scart%s del %sDeck%s" % ("Bandisci" if s.startswith("Banish") else "Manda al Cimitero", *(("e", "e", m[2] + " ", "e") if m[2] and m[2] != "1" else ("a", "a", "", "a")), "tuo " if m[3] == "your" else "", " dell'avversario" if "opponent" in m[3] else "" if m[3] == "your" else " di ogni giocatore") + (", copert%s" % ("e" if m[2] and m[2] != "1" else "a") if m[1] or m[4] else "")
    m = re.fullmatch(r"(Excavate|Look at|Reveal) the top (?:(\d+) )?cards? of (your opponent's|your) Deck", s)
    if m: return "%s l%s prim%s %scart%s del %sDeck%s" % ({"Excavate": "Scava", "Look at": "Guarda", "Reveal": "Rivela"}[m[1]], *(("e", "e", m[2] + " ", "e") if m[2] and m[2] != "1" else ("a", "a", "", "a")), "tuo " if m[3] == "your" else "", "" if m[3] == "your" else " dell'avversario")
    m = re.fullmatch(r"Discard (\d+) random cards? from your opponent's hand", s)
    if m: return "Scarta %s cart%s a caso dalla mano dell'avversario" % (m[1], "a" if m[1] == "1" else "e")
    m = re.fullmatch(r"(Take|Gain) control of (.+)", s)
    if m:
        if m[2] in ("it", "them"): return "Prendine il controllo"
        f = Frase(m[2], nomi); x = f.oggetto(); return "Prendi il controllo di " + x if x and x != "@" and not f.s else None
    m = re.fullmatch(r"Negate (?:the|its) (activation|effects?)(?: of (.+))?", s) or re.fullmatch(r"Negate (its|the) (?:activation|effects?) of (.+)", s)
    if m:
        x = "";
        if m[2]:
            f = Frase(m[2], nomi); x = f.oggetto()
            if not x or x == "@" or f.s: return None
        return "Annulla %s%s" % ("l'attivazione" if "activation" in s else "gli effetti" if "effects" in s else "l'effetto", " di " + x if x else "")
    m = re.fullmatch(r"Change the battle positions? of (.+)", s)
    if m: f = Frase(m[1], nomi); x = f.oggetto(); return "Cambia la posizione di battaglia di " + x if x and x != "@" and not f.s else None
    m = re.fullmatch(r"Change (.+?) to (face-down Defense|face-up Defense|face-up Attack|Defense|Attack) Position", s)
    if m:
        f = Frase(m[1], nomi); x = f.oggetto()
        if not x or f.s: return None
        o = ("o", "i", "a", "e")[f.f * 2 + f.pl]; p = {"face-down Defense": " copert%s in Posizione di Difesa" % o, "face-up Defense": " scopert%s in Posizione di Difesa" % o, "face-up Attack": " scopert%s in Posizione di Attacco" % o, "Defense": " in Posizione di Difesa", "Attack": " in Posizione di Attacco"}[m[2]]
        return ("Mettilo" if x == "@" else "Metti " + x) + p
    m = re.fullmatch(r"Place (\d+|up to \d+)? ?(.+?)? ?([Cc]ounters?)(?:\(s\))? on (.+)", s)
    if m and (m[1] or not m[2]):
        n = (m[1] or "").replace("up to", "fino a"); n1 = n == "1"; t = m[2] or ""; f = Frase(m[4], nomi); x = f.oggetto()
        if t and not re.fullmatch(r"[A-Z][\w'-]*(?: [A-Z][\w'-]*)*", t) or not x or f.s: return None
        t = {"Spell": "Magia"}.get(t, t); return "Metti %s Segnalin%s%s su %s" % (n or "dei", "o" if n1 else "i", " " + t if t else "", "di esso" if x == "@" else x)
    for v in sorted(VERBI, key=len, reverse=True):
        if not s.startswith(v + " "): continue
        f = Frase(s[len(v) + 1:], nomi); x = f.oggetto(); it = VERBI[v]
        if not x: return None
        r = CLITICO.get(it) if x == "@" else it + " " + x
        if not r: return None
        coda = ""; o = ("o", "i", "a", "e")[f.f * 2 + f.pl]
        while f.s:
            if v == "Attach" and f.prendi(r"as (?:an? )?(?:Xyz )?[Mm]aterials?"): coda += " come materiale"; continue
            if f.prendi(r"to this card as (?:an? )?(?:Xyz )?[Mm]aterials?"): coda += " a questa carta come materiale"; continue
            if v in ("Equip", "Attach") and f.prendi("to"):
                g = Frase(f.s, nomi); y = g.oggetto()
                if not y or y == "@" and f.s.strip() != "it": return None
                coda += " a " + ("esso" if y == "@" else y); f.s = g.s; continue
            if f.prendi(r"to (?:your opponent's|the opponent's|their) hand"): coda += " alla mano dell'avversario"; continue
            if f.prendi(r"to (?:your|the|its owner's|their owner's|the owner's|the owners'|their owners') hand"): coda += " alla tua mano" if v in ("Add",) else " in mano"; continue
            if f.prendi(r"to hand"): coda += " alla mano" if v == "Add" else " in mano"; continue
            if f.prendi(r"to the hand/Extra Deck|to the hand or Extra Deck|to the hand, or (?:into )?the Extra Deck"): coda += " in mano o nell'Extra Deck"; continue
            if f.prendi(r"to the (?:GY|Graveyard)|to (?:GY|Graveyard|your GY)"): coda += " al Cimitero"; continue
            if f.prendi(r"(?:to|into) (?:your|the) Extra Deck"): coda += " nell'Extra Deck"; continue
            if f.prendi(r"(?:to|into) (?:your|the|its owner's|their owner's|the owner's) (?:Main )?Deck|(?:to|into) Deck"): coda += "" if v == "Shuffle" else " nel Deck"; continue
            if f.prendi(r"(?:on|to) (?:the )?top of (?:your|the) Deck"): coda += " in cima al Deck"; continue
            if f.prendi(r"(?:on|to|at) (?:the )?bottom of (?:your|the) Deck"): coda += " in fondo al Deck"; continue
            if f.prendi(r"on (?:the )?top or bottom of (?:your|the) Deck"): coda += " in cima o in fondo al Deck"; continue
            if f.prendi(r"to your opponent's (?:side of the )?field"): coda += " sul Terreno dell'avversario"; continue
            if f.prendi(r"to (?:your|the) (?:side of the )?field"): coda += " sul tuo Terreno"; continue
            if f.prendi(r"to the (?:GY|Graveyard) instead|instead"): coda += " al suo posto"; continue
            if f.prendi(r"as (?:a|an)? ?Continuous (Spell|Trap)s?(?: Cards?)?"): coda += " come Magia Continua" if "Spell" in s else " come Trappola Continua"; continue
            if f.prendi(r"as (?:a|an) (Normal|Effect) Monster"): coda += " come Mostro Normale" if "Normal Monster" in s else " come Mostro con Effetto"; continue
            if f.prendi(r"in (?:your|the) Pendulum Zone"): coda += " nella tua Zona Pendulum"; continue
            if f.prendi(r"in (?:your|the) Spell & Trap Zone"): coda += " nella tua Zona Magie & Trappole"; continue
            if f.prendi(r"face-up"): coda += " scopert" + o; continue
            if f.prendi(r"\(?face-down\)?"): coda += " copert" + o; continue
            if f.prendi(r"without Tribut(?:e|ing)"): coda += " senza Tributo"; continue
            if f.prendi(r"at random"): coda += " a caso"; continue
            if f.prendi(r"during the End Phase|in the End Phase"): coda += " durante la End Phase"; continue
            if f.prendi(r"until the End Phase"): coda += " fino alla End Phase"; continue
            if f.prendi(r"this turn"): coda += " in questo turno"; continue
            if f.prendi(r"from your hand"): coda += " dalla tua mano"; continue
            if f.prendi(r"to destroy") and v == "Target": coda += " da distruggere"; continue
            if f.s[:1] in ".,": f.s = f.s[1:].lstrip(); continue
            y = f.specifica()
            if not y: return None
            coda += " " + y
        if v == "Return" and ("nel Deck" in coda or "Extra Deck" in coda): r = r.replace("Riporta", "Rimetti", 1)
        return pulisci(r + coda)
    return None

TESTE = [(re.compile(r"\b%s\b" % a), b) for a, b in (
    ("Affected by", "Effetto già attivo"), ("[Nn]egate", "Annulla"), ("Fusion Summon", "Evoca tramite Fusione"), ("Synchro Summon", "Evoca Synchro"), ("Xyz Summon", "Evoca Xyz"), ("Link Summon", "Evoca Link"), ("Ritual Summon", "Evoca tramite Rituale"), ("Pendulum Summon", "Evoca Pendulum"),
    ("Tribute Summon", "Evoca tramite Tributo"), ("Normal Summon", "Evoca Normalmente"), ("(?:[Ss]pecial [Ss]ummon|[Ss]ummon)", "Evoca Specialmente"), ("(?:[Dd]estroy|[Dd]estruction)", "Distruggi"), ("[Bb]anish(?:ment)?", "Bandisci"), ("(?:[Ss]earch|[Aa]dd)", "Aggiungi alla mano"),
    ("[Dd]raw", "Pesca"), ("(?:[Ss]end|[Mm]ill)", "Manda al Cimitero"), ("[Ee]quip", "Equipaggia"), ("[Aa]ttach", "Attacca come materiale"), ("[Dd]etach", "Stacca un materiale"), ("[Rr]eturn", "Riporta"), ("[Ss]huffle", "Mischia nel Deck"), ("[Ss]et", "Posiziona"),
    ("(?:[Dd]amage|[Ii]nflict)", "Infliggi danni"), ("(?:LP|Life Points|[Rr]ecover)", "Cambia gli LP"), ("(?:(?:[Tt]ake|[Gg]ain|[Ss]witch|[Cc]hange|[Gg]ive|[Rr]eturn) control|^Control)", "Cambia il controllo"), ("[Ll]evels?", "Cambia Livello"), ("(?:ATK|DEF)", "Cambia ATK o DEF"), ("[Pp]osition", "Cambia posizione di battaglia"), ("[Cc]ounters?", "Segnalini"),
    ("[Dd]iscard", "Scarta"), ("[Tt]ribute", "Offri come Tributo"), ("[Rr]eveal", "Rivela"), ("[Ee]xcavate", "Scava"), ("(?:[Ll]ook|[Cc]onfirm)", "Guarda"), ("[Aa]ttacks?", "Attacco"), ("[Pp]lace", "Metti"), ("[Mm]ove", "Sposta"), ("[Tt]arget", "Scegli un bersaglio"), ("[Nn]ame", "Cambia nome"),
    ("(?:[Ff]lip|[Ss]witch|[Ss]wap)", "Scambia o gira"), ("(?:[Dd]estory|[Dd]estroyed)", "Distruggi"), ("[Tt]ype", "Cambia Tipo"), ("[Aa]ttribute", "Cambia Attributo"), ("[Tt]oken", "Evoca Specialmente un Segna-Mostro"), ("[Ss]ummoned", "Evocato con un effetto"), ("[Cc]oin", "Lancia una moneta"), ("(?:[Dd]ice|[Dd]ie)", "Lancia un dado"), ("[Pp]ay", "Paga"), ("(?:[Aa]ctivate|[Aa]pply|[Ee]ffects?)", "Applica l'effetto"), ("(?:[Ss]elect|[Cc]hoose|[Tt]ake)", "Scegli"), ("(?:[Pp]rotect|[Pp]revent|immunity|indestructible)", "Proteggi"), ("(?:[Cc]annot|[Cc]an't|[Ll]imit|[Ll]ock|[Dd]isable)", "Applica una restrizione"), ("[Cc]opy", "Copia"), ("[Mm]aintain", "Mantieni"), ("[Tt]reat(?:ed)?", "Cambia come viene trattata"))]

def intera(s, nomi):
    """La frase intera, un'azione dopo l'altra. None se un pezzo non è conosciuto."""
    s = s.strip(); r = clausola(s, nomi)
    if r: return r
    for a, b in CONNETTIVI:
        for m in re.finditer(re.escape(a) + INIZI, s, re.I):
            x = clausola(s[:m.start()], nomi)
            if not x: continue
            resto = s[m.end():]; y = intera(resto[:1].upper() + resto[1:], nomi)
            if y: return x + (" ed " if b == " e " and y[0] in "Ee" else b) + (y if y.startswith("Evoc") else y[0].lower() + y[1:])
    return None

def pulita(s): return re.sub(r"\s+", " ", s.replace("“", '"').replace("”", '"')).strip()
def utile(s):
    """Falso per le righe vuote e per le sigle di prova rimaste nell'archivio, come RIRA-JP."""
    s = pulita(s); return bool(re.search(r"[A-Za-z]{2}", s)) and not (re.fullmatch(r"[A-Z0-9]+(?:-[A-Z0-9]+)?", s) and s != "GY")

@functools.lru_cache(None)
def _nota(s, nomi):
    puro = pulita(s)
    if not utile(puro): return "", True
    dom = puro.endswith("?"); x = re.sub(r"^[●•\-]\s*", "", puro).rstrip(".?!; ").strip(); x = x[:1].upper() + x[1:]
    r = intera(x, nomi)
    if r: return r + ("?" if dom else ""), True
    dopo = x.split(": ", 1)[1] if ": " in x else x      # condizione e costo, prima dei due punti e del punto e virgola, non dicono che cosa fa l'effetto
    dopo = dopo.split("; ")[-1]
    trovati = sorted((m.start(), i, b) for i, (e, b) in enumerate(TESTE) for m in [e.search(dopo)] if m)
    return (trovati[0][2] + "…") if trovati else "", False

def frasi(t): return [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n|(?=●)", re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]|\r", "", t).replace("\n", " "))) if x.strip()]
def _chiave(t): return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()

def dal_testo(s, en, it):
    """Le etichette lunghe sono spesso una frase del testo della carta: allora vale la frase che le corrisponde nel testo italiano."""
    if not it or len(s) < 30 or "[ Pendulum" in en: return None      # nelle carte Pendulum i due testi non sono nello stesso ordine
    a, b, k = frasi(en), frasi(it), _chiave(s.strip("●•-?. "))
    if len(a) != len(b): return None
    dove = [i for i, x in enumerate(a) if k in _chiave(x)]
    if len(dove) != 1 or len(_chiave(a[dove[0]])) >= 1.6 * len(k) or re.search(r"\b(the|this|your|you|with|from|can|each|during)\b", re.sub(r'"[^"]*"', "", b[dove[0]])): return None      # più lunga del dovuto, o non tradotta
    return b[dove[0]].strip("● ").rstrip(".")

def traduci(s, nomi=lambda x: x, en="", it=""):
    """L'etichetta in italiano: tradotta per intero, oppure presa dal testo della carta, oppure solo l'azione. Vuota se in inglese non dice niente di utile."""
    r, tutta = _nota(s, nomi)
    return r if tutta else dal_testo(s, en, it) or r
def completa(s, nomi=lambda x: x): return _nota(s, nomi)[1]

# Domande e scelte comuni a tutte le carte: (italiano, inglese).
SISTEMA = {60: ("Testa", "Heads"), 61: ("Croce", "Tails"), 62: ("Effetto di testa", "Heads effect"), 63: ("Effetto di croce", "Tails effect"), 65: ("Usa l'effetto", "Use the effect"), 66: ("Tieni rivelata", "Keep revealed"), 70: ("Carte Mostro", "Monster Cards"), 71: ("Carte Magia", "Spell Cards"),
           72: ("Carte Trappola", "Trap Cards"), 90: ("Evocare Normalmente senza Tributo?", "Normal Summon without Tribute?"), 91: ("Usare l'Evocazione Normale aggiuntiva?", "Use your additional Normal Summon?"), 92: ("Usare un mostro dell'avversario?", "Use an opponent's monster?"),
           93: ("Scegliere altri materiali?", "Choose more materials?"), 94: ("Attivare subito l'effetto di questa carta?", "Activate this card's effect now?"), 98: ("Usare un effetto al posto del costo?", "Apply an effect instead of the cost?"), 210: ("Scegliere altre carte?", "Choose more cards?"),
           573: ("Aggiungi alla mano", "Add to the hand"), 574: ("Manda al Cimitero", "Send to the GY"), 1056: ("Fusione", "Fusion"), 1057: ("Rituale", "Ritual"), 1063: ("Synchro", "Synchro"), 1068: ("Equipaggiamento", "Equip"), 1073: ("Xyz", "Xyz"), 1074: ("Pendulum", "Pendulum"),
           1105: ("Riporta in mano", "Return to the hand"), 1150: ("Attiva", "Activate"), 1151: ("Evoca Normalmente", "Normal Summon"), 1152: ("Evoca Specialmente", "Special Summon"), 1153: ("Posiziona", "Set"), 1160: ("Metti nella Zona Pendulum", "Activate in the Pendulum Zone"),
           1163: ("Evoca Pendulum", "Pendulum Summon"), 1170: ("Evoca tramite Fusione", "Fusion Summon"), 1171: ("Evoca tramite Rituale", "Ritual Summon"), 1172: ("Evoca Synchro", "Synchro Summon"), 1173: ("Evoca Xyz", "Xyz Summon"), 1174: ("Evoca Link", "Link Summon"), 1213: ("Sì", "Yes"), 1214: ("No", "No")}
