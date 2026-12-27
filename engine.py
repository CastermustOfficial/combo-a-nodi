"""Driver del motore di EDOPro (ocgcore): gioca il primo turno ed espone ogni decisione."""
import ctypes as C, sqlite3, os, struct, itertools, sys, threading, zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
_lib = os.path.join(ROOT, "bin", "ocgcore.dll" if sys.platform == "win32" else "libocgcore.so")
if not os.path.exists(_lib): raise SystemExit("Manca il motore: scarica la versione pronta dalla pagina Releases, oppure lancia strumenti/costruisci.py.")
lib = C.CDLL(_lib)

DECK, HAND, MZONE, SZONE, GRAVE, REMOVED, EXTRA, OVERLAY = 1, 2, 4, 8, 0x10, 0x20, 0x40, 0x80
FU_ATK, FD_ATK, FU_DEF, FD_DEF = 1, 2, 4, 8
MR5 = 0x800 | 0x2000 | 0x4000 | 0x8000 | 0x20000
T_MONSTER, T_SPELL, T_TRAP, T_QUICK, T_CONT, T_FIELD = 1, 2, 4, 0x10000, 0x20000, 0x80000
T_EXTRA = 0x40 | 0x2000 | 0x800000 | 0x4000000

# carte che l'avversario "ha in mano": il motore dice da solo quando può usarle
ASH, DROLL, VEILER, IMPERM, OGRE, MAXX, NIBIRU = 14558127, 94145021, 97268402, 10045474, 59438930, 23434538, 27204311
OPP_HAND = [ASH, DROLL, VEILER, IMPERM, OGRE, MAXX, NIBIRU]
AFTER = {DROLL, NIBIRU}          # si usano dopo la risoluzione, non in catena
ON_FIELD_ONLY = {VEILER, IMPERM}  # contano solo se l'effetto parte da un mostro sul Terreno

class CardData(C.Structure):
    _fields_ = [("code", C.c_uint32), ("alias", C.c_uint32), ("setcodes", C.POINTER(C.c_uint16)),
                ("type", C.c_uint32), ("level", C.c_uint32), ("attribute", C.c_uint32), ("race", C.c_uint64),
                ("attack", C.c_int32), ("defense", C.c_int32), ("lscale", C.c_uint32), ("rscale", C.c_uint32),
                ("link_marker", C.c_uint32)]
class Player(C.Structure):
    _fields_ = [("startingLP", C.c_uint32), ("startingDrawCount", C.c_uint32), ("drawCountPerTurn", C.c_uint32)]
DataReader = C.CFUNCTYPE(None, C.c_void_p, C.c_uint32, C.POINTER(CardData))
ScriptReader = C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p, C.c_char_p)
LogHandler = C.CFUNCTYPE(None, C.c_void_p, C.c_char_p, C.c_int)
DataDone = C.CFUNCTYPE(None, C.c_void_p, C.POINTER(CardData))
class Options(C.Structure):
    _fields_ = [("seed", C.c_uint64 * 4), ("flags", C.c_uint64), ("team1", Player), ("team2", Player),
                ("cardReader", DataReader), ("payload1", C.c_void_p), ("scriptReader", ScriptReader), ("payload2", C.c_void_p),
                ("logHandler", LogHandler), ("payload3", C.c_void_p), ("cardReaderDone", DataDone), ("payload4", C.c_void_p),
                ("enableUnsafeLibraries", C.c_uint8)]
class NewCard(C.Structure):
    _fields_ = [("team", C.c_uint8), ("duelist", C.c_uint8), ("code", C.c_uint32), ("con", C.c_uint8),
                ("loc", C.c_uint32), ("seq", C.c_uint32), ("pos", C.c_uint32)]
class QueryInfo(C.Structure):
    _fields_ = [("flags", C.c_uint32), ("con", C.c_uint8), ("loc", C.c_uint32), ("seq", C.c_uint32), ("overlay_seq", C.c_uint32)]

lib.OCG_CreateDuel.argtypes = [C.POINTER(C.c_void_p), C.POINTER(Options)]
lib.OCG_DestroyDuel.argtypes = [C.c_void_p]
lib.OCG_DestroyDuel.restype = None
lib.OCG_DuelNewCard.argtypes = [C.c_void_p, C.POINTER(NewCard)]
lib.OCG_DuelNewCard.restype = None
lib.OCG_StartDuel.argtypes = [C.c_void_p]
lib.OCG_StartDuel.restype = None
lib.OCG_DuelProcess.argtypes = [C.c_void_p]
lib.OCG_DuelGetMessage.argtypes = [C.c_void_p, C.POINTER(C.c_uint32)]
lib.OCG_DuelGetMessage.restype = C.c_void_p
lib.OCG_DuelSetResponse.argtypes = [C.c_void_p, C.c_void_p, C.c_uint32]
lib.OCG_DuelSetResponse.restype = None
lib.OCG_LoadScript.argtypes = [C.c_void_p, C.c_char_p, C.c_uint32, C.c_char_p]
lib.OCG_DuelQueryLocation.argtypes = [C.c_void_p, C.POINTER(C.c_uint32), C.POINTER(QueryInfo)]
lib.OCG_DuelQueryLocation.restype = C.c_void_p

# ---------- archivio carte ----------
_con = sqlite3.connect(os.path.join(ROOT, "data", "cards.db"), check_same_thread=False)
DBLOCK, _row = threading.Lock(), {}
def row(code):
    if code not in _row:
        with DBLOCK: _row[code] = _con.execute("select id,alias,setcode,type,level,attribute,race,atk,def,name,name_it,desc,strs from cards where id=?", (code,)).fetchone()
    return _row[code]
def name(code):
    r = row(code); return (r[10] or r[9]) if r else str(code)
def ctype(code):
    r = row(code); return r[3] if r else 0
def text(code):
    r = row(code); return r[11] if r else ""
def effect_label(desc):
    r = row(desc >> 20)
    if not r or not r[12]: return ""
    s = r[12].split("\x1f"); i = desc & 0xfffff
    return s[i] if i < len(s) else ""

_bufs = {}
@DataReader
def _reader(payload, code, out):
    r = row(code); d = out.contents
    if not r: d.code = 0; return
    _, alias, setcode, typ, level, attr, race, atk, df = r[:9]
    if code not in _bufs:
        sc = [x for x in ((setcode >> (16 * i)) & 0xffff for i in range(4)) if x] + [0]
        _bufs[code] = (C.c_uint16 * len(sc))(*sc)
    d.code, d.alias, d.setcodes, d.type = code, alias, C.cast(_bufs[code], C.POINTER(C.c_uint16)), typ
    d.level, d.lscale, d.rscale = level & 0xff, (level >> 24) & 0xff, (level >> 16) & 0xff
    d.attribute, d.race, d.attack = attr, race, atk
    if typ & 0x4000000: d.defense, d.link_marker = 0, df
    else: d.defense, d.link_marker = df, 0
@DataDone
def _done(payload, data): pass

_zip = zipfile.ZipFile(os.path.join(ROOT, "bin", "scripts.zip"))
_names, _scache = set(_zip.namelist()), {}
@ScriptReader
def _sreader(payload, duel, nm):
    n = os.path.basename(nm.decode())
    if n not in _scache: _scache[n] = _zip.read(n) if n in _names else None
    buf = _scache[n]
    return lib.OCG_LoadScript(duel, buf, len(buf), nm) if buf is not None else 0
LOGS = []
@LogHandler
def _log(payload, s, t):
    if t == 0 and len(LOGS) < 50: LOGS.append(s.decode(errors="replace"))

class R:
    __slots__ = ("b", "i")
    def __init__(s, b): s.b, s.i = b, 0
    def u8(s): v = s.b[s.i]; s.i += 1; return v
    def u16(s): v = struct.unpack_from("<H", s.b, s.i)[0]; s.i += 2; return v
    def u32(s): v = struct.unpack_from("<I", s.b, s.i)[0]; s.i += 4; return v
    def u64(s): v = struct.unpack_from("<Q", s.b, s.i)[0]; s.i += 8; return v
    def loc(s): return (s.u8(), s.u8(), s.u32(), s.u32())
def i32(*v): return struct.pack("<" + "i" * len(v), *v)
def cards_resp(ix): return struct.pack("<iI" + "I" * len(ix), 0, len(ix), *ix)
MAX_COMBOS = 30

MESCOLA = b"pcall(Duel.ShuffleDeck, 0)"      # con lo stesso seme, lo stesso ordine

class Duel:
    """interrupt = (n, codice): l'avversario usa quella carta sull'n-esima attivazione del giocatore."""
    def __init__(self, hand, deck, extra, seed=7, interrupt=None):
        self.d = C.c_void_p()
        o = Options()
        for i in range(4): o.seed[i] = seed * 1000003 + i + 1
        o.flags = MR5
        o.team1 = Player(8000, 0, 1); o.team2 = Player(8000, 0, 1)
        o.cardReader, o.scriptReader, o.logHandler, o.cardReaderDone = _reader, _sreader, _log, _done
        if lib.OCG_CreateDuel(C.byref(self.d), C.byref(o)) != 0: raise RuntimeError("creazione duello fallita")
        for f in (b"constant.lua", b"utility.lua"): _sreader(None, self.d, f)
        def add(team, code, loc, pos=FD_ATK):
            lib.OCG_DuelNewCard(self.d, C.byref(NewCard(team, 0, code, team, loc, 0, pos)))
        for c in deck: add(0, c, DECK)
        for c in extra: add(0, c, EXTRA)
        for c in hand: add(0, c, HAND)
        for _ in range(10): add(1, 89631139, DECK)
        for c in OPP_HAND: add(1, c, HAND)
        # Il motore non mescola all'inizio: senza questa riga si pescherebbero sempre le ultime carte dell'elenco.
        lib.OCG_LoadScript(self.d, MESCOLA, len(MESCOLA), b"mescola"); lib.OCG_StartDuel(self.d)
        self.interrupt, self.used = interrupt, False
        self.steps, self.chain = [], []   # mosse del giocatore; catena in corso (indici di mossa, None = avversario)
        self.solving, self.after = None, None
        self.lp, self.done, self.win, self.turn, self.summons = 8000, False, False, 0, 0
        self.k = 0                        # decisioni prese finora (aggiornato da chi cerca)
        self.ending, self.phase = False, 0
        self.choice = ()                  # l'ultima scelta del giocatore
        self.picked = False               # nell'effetto in corso il giocatore ha già scelto delle carte
        self.path, self.keys, self.marks = [], [], []     # scelte fatte: posizione, contenuto, e dove comincia ogni mossa

    def close(self):
        if self.d: lib.OCG_DestroyDuel(self.d); self.d = None

    def advance(self):
        while not self.done:
            st = lib.OCG_DuelProcess(self.d)
            ln = C.c_uint32(); p = lib.OCG_DuelGetMessage(self.d, C.byref(ln))
            buf = C.string_at(p, ln.value) if ln.value else b""
            i, pend = 0, None
            while i < len(buf):
                size = struct.unpack_from("<I", buf, i)[0]; i += 4
                r = self._handle(buf[i:i + size]); i += size
                if r is not None: pend = r
            if self.done: break
            if pend is not None:
                if pend[0] == 1:
                    self.respond(self._opponent(pend[1], pend[2])); continue
                return pend[1], pend[2]
            if st == 0: self.done = True
        return None

    def respond(self, data): lib.OCG_DuelSetResponse(self.d, data, len(data))

    # ---------- avversario ----------
    def _opponent(self, kind, opts):
        if kind == "chain":
            n = len(self.steps) - 1
            inchain = bool(self.chain) and self.chain[-1] is not None
            if n >= 0:
                s = self.steps[self.chain[-1]] if inchain else self.steps[n]
                for o in opts:
                    if o[0][0] != "chain": continue
                    c = o[0][1]
                    if c in AFTER:
                        if self.chain: continue
                    elif not inchain: continue
                    if c in ON_FIELD_ONLY and not (s["loc"] == MZONE and s["type"] == "act"): continue
                    if c not in s["risks"]: s["risks"][c] = self.k
                    if self.interrupt and not self.used and self.interrupt == (s["n"], c):
                        self.used = True; s["hit"] = c
                        return o[1]
            for o in opts:
                if o[0][0] == "pass": return o[1]
            return opts[0][1]
        if kind in ("cards", "unselect") and self.steps:   # bersaglio di Impermanenza/Veiler
            want = self.steps[-1]["code"]
            for o in opts:
                if any(isinstance(x, tuple) and x[0] == want for x in o[0]) or (len(o[0]) > 1 and o[0][1] == want): return o[1]
        if kind == "yn": return opts[1][1]
        return opts[0][1]

    # ---------- messaggi ----------
    def _step(self, typ, code, loc, desc=0):
        self.steps.append({"n": len(self.steps), "type": typ, "code": code, "loc": loc, "desc": desc,
                           "k": self.k, "res": [], "risks": {}, "phase": self.phase, "sum": 0})
        return len(self.steps) - 1
    def _cur(self):
        if self.solving is not None:
            return self.steps[self.solving] if self.solving >= 0 else None
        if self.chain: return self.steps[self.chain[-1]] if self.chain[-1] is not None else None
        return self.steps[-1] if self.steps else None

    def _luck(self):
        """Segna sulla mossa in corso che da qui conta il caso, e quante scelte erano già state fatte."""
        s = self._cur()
        if s is not None: s.setdefault("luck", self.k)

    def _handle(self, m):
        r = R(m); t = r.u8()
        if t == 40:
            p = r.u8(); self.turn += 1
            if p != 0: self.done = True
            return None
        if t == 41: self.phase = r.u16(); return None
        if t == 5:
            if r.u8() == 0 and self.turn: self.win = self.done = True
            return None
        if t == 1: raise RuntimeError("risposta rifiutata dal motore")
        if t == 70:
            code = r.u32(); loc = r.loc(); r.u8(); tl = r.u8(); r.u32(); desc = r.u64()
            self.picked = False
            self.chain.append(self._step("act", code, tl, desc) if loc[0] == 0 else None); return None
        if t == 72:
            i = r.u8() - 1; self.picked = False
            self.solving = (self.chain[i] if self.chain[i] is not None else -1) if i < len(self.chain) else None
            return None
        if t == 73: self.solving = None; return None
        if t == 74: self.chain = []; self.solving = None; return None
        if t in (75, 76):
            i = r.u8() - 1
            if i < len(self.chain) and self.chain[i] is not None: self.steps[self.chain[i]]["negated"] = True
            return None
        if t in (60, 62):
            code = r.u32(); loc = r.loc()
            if loc[0] != 0: return None
            self.summons += 1          # il conto che fa Nibiru: Evocazioni Normali e Speciali del turno
            if t == 60: self._step("ns", code, HAND)
            elif self.solving is not None or self.chain:
                s = self._cur()
                if s: s["res"].append(("ss", code))
            else: self._step("ss", code, getattr(self, "_from", {}).get(code, HAND))
            if self.steps: (self._cur() or self.steps[-1])["sum"] = self.summons
            return None
        if t == 50:
            code = r.u32(); a = r.loc(); b = r.loc(); why = r.u32()
            if not code or b[1] == 0: return None
            self._from = getattr(self, "_from", {}); self._from[code] = a[1]
            if a[0] == 0 and not self.picked and (a[1] == DECK or a[1] == EXTRA and b[1] in (GRAVE, REMOVED)): self._luck()   # nessuno l'ha scelta
            if a[0] == 0 and b[0] == 0 and a[1] != b[1]:
                s = self._cur(); v = None
                if b[1] == HAND and a[1] in (DECK, GRAVE, REMOVED) and not why & 0x2000000: v = "hand"
                elif b[1] == GRAVE and a[1] in (DECK, EXTRA, HAND): v = "gy"
                elif b[1] == REMOVED: v = "ban"
                elif b[1] == SZONE and a[1] == DECK: v = "place"
                elif b[1] == SZONE and a[1] == HAND and ctype(code) & T_MONSTER: v = "spell"
                elif b[1] in (DECK, EXTRA) and a[1] != DECK: v = "back"
                if s and v and not (v in ("ban", "gy") and code == s["code"] and ctype(code) & 6): s["res"].append((v, code))
            return None
        if t == 90:
            p = r.u8(); n = r.u32(); cs = []
            for _ in range(n): cs.append(r.u32()); r.u32()
            s = self._cur()
            if p == 0 and s: s["res"] += [("draw", c) for c in cs]; self._luck()
            return None
        if t == 81 and len(self.choice) > 2 and len({x[0] for x in self.choice[1:]}) == 1: return None      # una a caso tra carte uguali: nessun caso
        if t in (30, 81, 130, 131):       # carte in cima al mazzo rivelate, carte prese a caso, monete e dadi
            if t != 30 or r.u8() == 0: self._luck()
            return None
        if t in (91, 92, 94, 100):
            p = r.u8(); v = r.u32()
            if p == 0: self.lp = v if t == 94 else self.lp + v if t == 92 else self.lp - v
            return None
        if t in (10, 11, 12, 13, 14, 15, 16, 18, 19, 20, 21, 22, 23, 24, 25, 26, 140, 141, 142, 143): return self._select(t, r)
        return None

    # ---------- decisioni ----------
    def _select(self, t, r):
        p = r.u8(); opts = []
        if p == 0 and t in (15, 20, 23, 26): self.picked = True
        if t == 11:
            cats = []
            for k in range(5):
                lst = []
                for _ in range(r.u32()):
                    code = r.u32(); r.u8(); loc = r.u8(); r.u8() if k == 2 else r.u32(); lst.append((code, loc))
                cats.append(lst)
            acts = []
            for _ in range(r.u32()):
                code = r.u32(); r.u8(); loc = r.u8(); r.u32(); desc = r.u64(); r.u8(); acts.append((code, loc, desc))
            r.u8(); ep = r.u8()
            for i, (c, l, d) in enumerate(acts): opts.append((("act", c, l, d), i32((i << 16) | 5)))
            for i, (c, l) in enumerate(cats[1]): opts.append((("ss", c, l), i32((i << 16) | 1)))
            for i, (c, l) in enumerate(cats[0]): opts.append((("ns", c, l), i32(i << 16)))
            for i, (c, l) in enumerate(cats[4]): opts.append((("sset", c, l), i32((i << 16) | 4)))
            opts.append((("end",), i32(7 if ep else 6)))
            return p, "idle", opts
        if t == 10: return p, "auto", [(("ep",), i32(3))]
        if t == 12:
            code = r.u32(); r.loc(); d = r.u64(); return p, "yn", [(("yes", code, d), i32(1)), (("no", code, d), i32(0))]
        if t == 13:
            d = r.u64(); return p, "yn", [(("yes", 0, d), i32(1)), (("no", 0, d), i32(0))]
        if t == 14: return p, "option", [(("opt", r.u64()), i32(i)) for i in range(r.u8())]
        if t == 16:
            r.u8(); forced = r.u8(); r.u32(); r.u32()
            for i in range(r.u32()):
                code = r.u32(); loc = r.loc(); d = r.u64(); r.u8(); opts.append((("chain", code, loc[1], d), i32(i)))
            if not forced: opts.append((("pass",), i32(-1)))
            return p, "chain", opts
        if t in (15, 20):
            r.u8(); mn = r.u32(); mx = r.u32(); cs = []
            for _ in range(r.u32()):
                code = r.u32()
                if t == 15: cs.append((code, r.loc()[1], 1))
                else: r.u8(); l = r.u8(); r.u32(); cs.append((code, l, r.u8()))
            return p, "cards", self._combos(cs, mn, mx, t == 20)
        if t == 26:
            fin = r.u8(); can = r.u8(); r.u32(); r.u32(); seen = set()
            for i in range(r.u32()):
                x = (r.u32(), r.loc()[1])
                if x not in seen: seen.add(x); opts.append((("pick",) + x, i32(1, i)))
            if fin or can or not opts: opts.append((("finish",), i32(-1)))
            return p, "unselect", opts
        if t == 23:
            mode = r.u8(); acc = r.u32(); mn = r.u32(); mx = r.u32()
            must = [(r.u32(), r.loc()[1], r.u32()) for _ in range(r.u32())]
            cs = [(r.u32(), r.loc()[1], r.u32()) for _ in range(r.u32())]
            return p, "sum", self._sums(must, cs, acc, mn, mx, mode)
        if t in (18, 24): n = r.u8(); return p, "auto", [(("place",), self._place(p, r.u32(), n))]
        if t == 19:
            code = r.u32(); pos = r.u8(); q = row(code)
            order = (FU_DEF, FU_ATK, FD_DEF, FD_ATK) if q and q[8] > q[7] >= 0 else (FU_ATK, FU_DEF, FD_DEF, FD_ATK)
            return p, "auto", [(("pos",), i32(next(x for x in order if pos & x)))]
        if t in (21, 25): return p, "auto", [(("sort",), struct.pack("<b", -1))]
        if t == 22:
            r.u16(); left = r.u16(); out = []
            for _ in range(r.u32()):
                r.u32(); r.u8(); r.u8(); r.u8(); a = min(r.u16(), left); out.append(a); left -= a
            return p, "auto", [(("counter",), struct.pack("<" + "h" * len(out), *out))]
        if t == 140:
            n = r.u8(); av = r.u64(); return p, "auto", [(("race",), struct.pack("<Q", sum([1 << i for i in range(64) if av >> i & 1][:n])))]
        if t == 141:
            n = r.u8(); av = r.u32(); return p, "auto", [(("attr",), struct.pack("<I", sum([1 << i for i in range(32) if av >> i & 1][:n])))]
        if t == 142: return p, "auto", [(("declare",), i32(89631139))]
        return p, "auto", [(("num",), i32(0))]

    def _place(self, p, flag, cnt):
        free, out = ~flag, []
        for who, base in ((p, 0), (1 - p, 16)):
            for loc, sh, seqs in ((MZONE, 0, range(7)), (SZONE, 8, range(8))):
                for s in seqs:
                    if free >> (base + sh + s) & 1: out.append(struct.pack("<BBB", who, loc, s))
                    if len(out) == cnt: return b"".join(out)
        raise RuntimeError("nessuna zona libera")

    def _combos(self, cs, mn, mx, trib):
        mx = min(mx, len(cs)); mn = min(mn, mx); out, seen = [], set()
        for k in (range(max(mn, 1), mx + 1) if mx - mn < 3 else list(range(max(mn, 1), mn + 2)) + [mx]):
            for cb in itertools.combinations(range(len(cs)), k):
                if trib and sum(cs[i][2] for i in cb) < mn: continue
                sig = tuple(sorted(cs[i][:2] for i in cb))
                if sig in seen: continue
                seen.add(sig); out.append((("sel",) + sig, cards_resp(list(cb))))
                if len(out) >= MAX_COMBOS: return out
        if mn == 0: out.append((("sel",), i32(-1)))
        return out

    def _sums(self, must, cs, acc, mn, mx, mode):
        vals = lambda v: [v & 0xffff] + ([v >> 16] if v >> 16 else [])
        out, seen, base = [], set(), [vals(m[2]) for m in must]
        for k in range(1, len(cs) + 1):
            if mx and k > mx: break
            if mx and k < mn: continue
            for cb in itertools.combinations(range(len(cs)), k):
                ps = base + [vals(cs[i][2]) for i in cb]; tot = {0}
                for v in ps: tot = {a + b for a in tot for b in v}
                if mode == 0: ok = acc in tot
                else: ms = [min(v) for v in ps]; ok = max(tot) >= acc and sum(ms) - min(ms) < acc
                sig = tuple(sorted(cs[i][:2] for i in cb))
                if not ok or sig in seen: continue
                seen.add(sig); out.append((("sel",) + sig, cards_resp(list(cb))))
                if len(out) >= MAX_COMBOS: return out
        return out

    def snapshot(self):
        res = {}
        for loc in (HAND, MZONE, SZONE, GRAVE, REMOVED, EXTRA, DECK):
            ln = C.c_uint32(); q = QueryInfo(3, 0, loc, 0, 0)
            p = lib.OCG_DuelQueryLocation(self.d, C.byref(ln), C.byref(q)); b = C.string_at(p, ln.value)
            cs, i = [], 4
            while i < len(b):
                sz = struct.unpack_from("<H", b, i)[0]
                if sz == 0: i += 2; continue
                code = pos = 0
                while True:
                    fsz, flag = struct.unpack_from("<HI", b, i)
                    if flag == 1: code = struct.unpack_from("<I", b, i + 6)[0]
                    elif flag == 2: pos = struct.unpack_from("<I", b, i + 6)[0]
                    i += 2 + fsz
                    if flag == 0x80000000: break
                cs.append((code, pos))
            res[loc] = cs
        return res
