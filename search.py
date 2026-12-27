"""Cerca le linee del turno 1 con il motore vero e simula molte mani. A ogni stato si arriva rigiocando
la lista di scelte ("prefisso"), quindi il lavoro si divide bene su più core."""
from collections import Counter, OrderedDict
import hashlib, math, multiprocessing, os, pickle, random, re, tempfile, time
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from engine import (ASH, DROLL, GRAVE, HAND, IMPERM, MAXX, MZONE, NIBIRU, OGRE, REMOVED, SZONE, T_CONT, T_FIELD, T_MONSTER, T_QUICK,
                    T_TRAP, VEILER, Duel, cards_resp, ctype, i32, row, text)

HANDTRAPS = {ASH, DROLL, VEILER, IMPERM, OGRE, MAXX, NIBIRU, 73642296, 52038441, 42141493, 84192580, 87126721, 24508238}
FLOOD = re.compile(r"is banished instead|cannot be banished|(opponent|neither player|both players|players?) (can ?not|can only)|negate any card effect", re.I)

# Effetti che funzionano mentre la carta è già al Cimitero: non quelli che partono quando ci arriva. Se riguardano l'avversario sono un'interruzione.
FROM_GRAVE = re.compile(r"this card (is )?(in|from) (your|the) (GY|Graveyard)", re.I)
ON_OPPONENT = re.compile(r"during (your opponent's|either player's) turn|quick effect|your opponent (normal|special|activates|adds|declares|attacks)|from your opponent's extra deck", re.I)
def grave_weight(tx):
    ss = [s for s in re.split(r"(?<=[.●])\s", tx) if FROM_GRAVE.search(s)]
    return 0 if not ss else 2.5 if any(ON_OPPONENT.search(s) for s in ss) else .9

def default_weight(code):
    """Valore di una carta: [in campo, scoperta M/T, posizionata, in mano, al Cimitero]. Stima dal testo, modificabile dall'utente."""
    return board_weight(code) + [grave_weight(text(code))]

def board_weight(code):
    t, tx, r = ctype(code), text(code), row(code)
    neg = "negate" in tx
    if t & T_MONSTER:
        v = 1 + max(0, min(r[7], 4500)) / 1500
        if neg and "Quick Effect" in tx: v += 6
        elif neg: v += 1.5
        if FLOOD.search(tx): v += 2.5
        if "Quick Effect" in tx and not neg: v += 2
        if re.search(r"cannot be destroyed|unaffected|cannot be targeted|cannot target", tx, re.I): v += 1
        if code in HANDTRAPS: return [1, .5, 0, 2.5]
        return [round(v, 1), .5, 0, .6]
    if t & T_TRAP:
        s = 3 + (1.5 if neg or FLOOD.search(tx) or "Destroy all" in tx else 0)
        return [0, 5 if FLOOD.search(tx) else 1.5, s, s * .5]
    if FLOOD.search(tx) and t & (T_CONT | T_FIELD): return [0, 5, .3, 1.2]
    if t & (T_CONT | T_FIELD): return [0, 1.5, .3, .8]
    return [0, 0, 3 if t & T_QUICK else .3, 1.8 if t & T_QUICK else .8]

G = {}   # configurazione del processo di lavoro
def setup(path):
    """Ogni processo ricarica la configurazione solo quando cambia mano o mazzo."""
    if G.get("_path") != path:
        with open(path, "rb") as f: cfg = pickle.load(f)
        G.clear(); G.update(cfg); G["_path"] = path
def weight(code):
    w = G["weights"].get(code)
    if w is None: w = G["weights"][code] = default_weight(code)
    elif len(w) < 5: w = G["weights"][code] = [*w, *default_weight(code)[len(w):]]      # mazzi salvati prima che il Cimitero contasse
    return w

NECROVALLEY = 47355498
def value(d):
    s = d.snapshot(); v = 0.0
    for c, p in s[MZONE]: v += weight(c)[0] * (1 if p & 5 else .3)
    up = set()
    for c, p in s[SZONE]:
        v += weight(c)[1 if p & 5 else 2] * (.1 if p & 5 and c in up else 1)   # una seconda copia scoperta non aggiunge nulla
        if p & 5: up.add(c)
    seen = set()
    for c, p in s[HAND]:
        v += weight(c)[3] * (.4 if c in seen else 1); seen.add(c)
    if NECROVALLEY not in up:      # Necrovalle spegne gli effetti dal Cimitero
        seen = set()
        for c, _ in s[GRAVE]: v += weight(c)[4] * (.4 if c in seen else 1); seen.add(c)
    v += (d.lp - 8000) / 1000 * .4
    if d.win: v += 1000
    return v, s

# Pesi piccoli apposta: servono solo a scegliere tra linee pari. Se fossero grandi, il programma rinuncerebbe a cercare carte per non esporsi.
EXPO = {ASH: .05, DROLL: .04, IMPERM: .03, OGRE: .025, MAXX: .005, NIBIRU: .02}
def exposure(d):
    """A parità di risultato vince l'ordine che lascia meno occasioni all'avversario."""
    return sum(EXPO.get(c, 0) for x in d.steps for c in x["risks"]) + .002 * len(d.steps)

def closing(opts):
    """Fine turno: prima posiziona Trappole e Magie Rapide, dalla più utile, poi passa."""
    sets = [o for o in opts if o[0][0] == "sset" and ctype(o[0][1]) & (T_TRAP | T_QUICK)]
    return max(sets, key=lambda o: weight(o[0][1])[2]) if sets else opts[-1]

NEGATE = re.compile(r"negate (that|the) (activation|effect)", re.I)
def options(d, kind, opts):
    """Toglie doppioni e scelte inutili; le carte da posizionare si mettono da sole a fine turno."""
    if kind == "idle":
        if d.ending: return [closing(opts)]
        opts = [o for o in opts if o[0][0] != "sset" and not (o[0][0] == "act" and o[0][1] in HANDTRAPS)]
    elif kind == "chain":
        mine = d.chain and d.chain[-1] is not None      # l'ultimo effetto della catena è mio: non lo annullo da solo
        opts = [o for o in opts if not (o[0][0] == "chain" and (o[0][1] in HANDTRAPS or mine and NEGATE.search(text(o[0][1]))))] or opts
    out, seen = [], set()
    for o in opts:
        if o[0] not in seen: seen.add(o[0]); out.append(o)
    return out

def resume(d, path, log=None):
    """Porta avanti un duello seguendo le scelte in path, date come posizione o come contenuto. Si ferma alla prima decisione senza risposta (None a turno finito).
    In log, se c'è, annota quanto vale il campo a ogni decisione di Main Phase."""
    i = 0
    while True:
        r = d.advance()
        if r is None: return None
        if log is not None and r[0] == "idle" and not d.ending: log.append((len(d.steps), value(d)[0]))
        opts = by_hand(d, *r) if d.by_hand() else options(d, *r)
        if r[0] == "idle" and len(opts) > 1: d.marks.append((len(d.keys), len(d.steps)))
        if len(opts) == 1: ch = opts[0]
        elif i == len(path): return r[0], opts, r[1]
        elif isinstance(path[i], list):      # carte scelte a mano, per posizione
            if r[0] != "pick" or any(not 0 <= j < len(opts) for j in path[i]): raise RuntimeError("linea non ripetibile")
            ch = picked(opts, path[i]); d.k += 1; d.path.append(path[i]); d.keys.append(ch[0]); i += 1
        else:
            j = path[i] if isinstance(path[i], int) else next((n for n, o in enumerate(opts) if o[0] == path[i]), len(opts))
            if j >= len(opts): raise RuntimeError("linea non ripetibile")
            ch = opts[j]; i += 1; d.k += 1; d.path.append(j); d.keys.append(ch[0])
        answer(d, ch, r[1])

# ---------- a mano ----------
# Nella modalità Gioca le prime d.free scelte le fa una persona: vede tutte le possibilità, e se d.ask è vero decide anche per l'avversario.
def picked(opts, ix): return ("sel",) + tuple(opts[j][0][1:3] for j in ix), cards_resp(ix) if ix else i32(-1)

def by_hand(d, kind, opts):
    if kind == "idle" and d.ending: return [closing(opts)]
    if kind == "pick" and d.limits[0] == len(opts): return [picked(opts, list(range(len(opts))))]      # vanno prese tutte: non c'è scelta
    if kind == "pick" and len(opts) == 1: return opts * 2      # una carta sola, ma si può anche non prenderla
    return opts

def answer(d, ch, raw):
    if ch[0][0] == "trap": d.use_trap(ch[0][1])
    if ch[0][0] == "end": d.ending = True; ch = closing(raw)
    d.choice = ch[0] if ch[0][0] == "sel" else (); d.respond(ch[1])

def duel(seed=None, interrupt=None):
    """seed può essere (seme, scelte fatte a mano, se chiede anche per l'avversario)."""
    s, free, ask = seed if isinstance(seed, (tuple, list)) else (seed, 0, False)
    d = Duel(G["hand"], G["deck"], G["extra"], G["seed"] if s is None else s, interrupt); d.free, d.ask = free, ask
    return d

def upto(seed, k):
    """Lo stesso seme, ma con al massimo k scelte fatte a mano: dopo un'interruzione continua il programma."""
    return (seed[0], min(seed[1], k), seed[2]) if isinstance(seed, (tuple, list)) else seed

def play(prefix, interrupt=None, seed=None):
    """Un duello portato fino a dove arrivano le scelte. Il seme decide come è mescolato il mazzo."""
    d = duel(seed, interrupt)
    try: return d, resume(d, prefix)
    except RuntimeError: d.close(); raise

def sig(d, pend, s):
    acts = sorted((x["code"], x["desc"], x["type"]) for x in d.steps)
    st = [(l, sorted(s[l])) for l in (MZONE, SZONE)] + [(l, sorted(c for c, _ in s[l])) for l in (HAND, GRAVE, REMOVED)]
    return hashlib.blake2b(repr((st, acts, pend[0], [o[0] for o in pend[1]], d.lp, d.used)).encode(), digest_size=12).digest()

def pack(d, prefix):
    v, s = value(d)
    return {"v": round(v, 2), "x": round(v - exposure(d), 3), "prefix": prefix, "steps": d.steps, "lp": d.lp, "win": d.win, "used": d.used,
            "field": s[MZONE], "st": s[SZONE], "hand": [c for c, _ in s[HAND]], "gy": [c for c, _ in s[GRAVE]], "alive": [] if any(c == NECROVALLEY and p & 5 for c, p in s[SZONE]) else sorted({c for c, _ in s[GRAVE] if weight(c)[4] > 0}), "ban": [c for c, _ in s[REMOVED]]}

def expand(task):
    """Da una scelta fino alla prossima decisione di Main Phase (o a fine turno).
    Il duello resta aperto finché la strada è una sola: si riparte da capo soltanto per le alternative."""
    path, prefix, cap, interrupt, seed = task
    setup(path)
    leaves, ends, stack, seen, n = [], [], [prefix], set(), 0
    while stack and len(leaves) < cap and n < cap * 8:
        p = stack.pop(); d = None
        try:
            d, pend = play(p, interrupt, seed)
            while True:
                n += 1
                if pend is None: ends.append(pack(d, p)); break
                v, s = value(d); v -= exposure(d); g = sig(d, pend, s)
                if g in seen: break
                seen.add(g)
                if pend[0] == "idle": leaves.append((p, len(pend[1]), v, g)); break
                stack.extend(p + [j] for j in reversed(range(1, len(pend[1]))))
                if n >= cap * 8: break
                p = p + [0]; d.k += 1; answer(d, pend[1][0], pend[2]); pend = resume(d, [])
        except RuntimeError: pass
        finally:
            if d: d.close()
    return leaves, ends, n

def beam(pool, root=(), interrupt=None, width=20, cap=12, budget=6000, depth=30, tick=None, seed=None):
    root = list(root); ends = {}; nodes = 0; seen = set()
    try: d, pend = play(root, interrupt, seed)
    except RuntimeError: return [], 0
    if pend is None: r = pack(d, root); d.close(); return [r], 1
    n0 = len(pend[1]); d.close()
    front = [(root, n0)]
    for step in range(depth):
        tasks = [(G["_path"], p + [i], cap, interrupt, seed) for p, n, *_ in front for i in range(n)]
        if not tasks or nodes > budget: break
        cand = {}
        for leaves, es, n in pool.map(expand, tasks, chunksize=max(1, len(tasks) // 40)):
            nodes += n
            for e in es:
                key = (tuple(sorted(e["field"])), tuple(sorted(e["st"])), tuple(sorted(e["hand"])))
                if key not in ends or ends[key]["x"] < e["x"]: ends[key] = e
            for l in leaves:
                if l[3] not in seen and (l[3] not in cand or cand[l[3]][2] < l[2]): cand[l[3]] = l
        seen.update(cand)
        front = sorted(cand.values(), key=lambda l: -l[2])[:width]
        if tick: tick(step + 1, nodes, max((e["v"] for e in ends.values()), default=0))
    return sorted(ends.values(), key=lambda e: -e["x"]), nodes

def trace(prefix, interrupt=None, seed=None):
    """Rigioca una linea e scrive su ogni mossa il valore del campo subito dopo."""
    seed = G["seed"] if seed is None else seed; d = duel(seed, interrupt); log = []
    try:
        if resume(d, prefix, log) is not None: raise RuntimeError("linea incompleta")
        r = pack(d, list(prefix))
    finally: d.close()
    for s in r["steps"]: s["v"] = round(next((v for n, v in log if n > s["n"]), r["v"]), 2)
    r["start"] = round(log[0][1], 2) if log else r["v"]; r["seed"] = seed
    return r

class Here:
    """Fa il lavoro nel processo corrente, con la stessa interfaccia del gruppo di processi."""
    @staticmethod
    def map(f, tasks, chunksize=1): return map(f, tasks)

_pool = None
def pool_():
    """Un solo gruppo di processi per tutta la vita del programma."""
    global _pool
    if _pool is None: _pool = ProcessPoolExecutor(max(1, min(12, (os.cpu_count() or 2) - 1)), mp_context=multiprocessing.get_context("spawn"))
    return _pool

def board_key(e): return tuple(sorted(c for c, _ in e["field"])), tuple(sorted(c for c, _ in e["st"]))

def same_plan(e, t):
    """Stesso campo finale, oppure la stessa linea con qualche mossa in meno."""
    if board_key(e) == board_key(t): return True
    a = Counter((s["code"], s["desc"]) for s in e["steps"]); b = Counter((s["code"], s["desc"]) for s in t["steps"])
    return not (a - b)

# Quanto spesso l'avversario gioca ogni handtrap. Dati di Master Duel ai ranghi più alti, 4/12/2026 (masterduelmeta.com): Fioritura e Droll
# oltre l'80%, Impermanenza oltre il 40% ed Effect Veiler, che ferma le stesse mosse, oltre il 25%, Ghost Ogre oltre il 30%. Nibiru è sotto il 25%.
USAGE = {ASH: .9, DROLL: .8, IMPERM: .55, OGRE: .35, NIBIRU: .2}
IN_HAND = 1 - math.comb(37, 5) / math.comb(40, 5)      # avere almeno una di 3 copie nelle prime 5 carte, con 40 carte: 33,8%
def threats(): return {c: u for c, u in G.get("usage", USAGE).items() if u > 0}

def expected(e):
    """Quanto vale davvero una linea: il campo, meno quello che si perde con ogni handtrap usata nel momento peggiore, pesato per quanto è probabile."""
    if "chance" in e: return e["chance"]["expected"]
    loss = {}
    for b in e["branches"]: loss[b["card"]] = max(loss.get(b["card"], 0), e["v"] - b["v"])
    return round(e["v"] - sum(IN_HAND * u * loss.get(c, 0) for c, u in threats().items()), 2)

def merit(e):
    """L'ordine tra linee già provate: il valore atteso e, a parità, chi si espone meno."""
    return e["expected"], e["x"] - e["v"]

def risks(e):
    """Le interruzioni da provare su una linea: (mossa, carta, scelte fatte fin lì).
    Nibiru si può usare in ogni momento dopo la quinta evocazione: si provano la prima occasione e l'ultima."""
    out = [(s["n"], c, s["risks"][c]) for s in e["steps"] for c in threats() if c in s["risks"]]
    nib = [x for x in out if x[1] == NIBIRU]
    return [x for x in out if x[1] != NIBIRU or x in (nib[0], nib[-1])]

def root_state(task):
    """Lo stato subito dopo un'interruzione: se due ordini diversi portano qui, il seguito si calcola una volta sola."""
    path, prefix, n, card, seed = task
    setup(path)
    try: d, pend = play(prefix, (n, card), seed)
    except RuntimeError: return None
    try:
        if not d.used: return None
        return seed, sig(d, pend, value(d)[1]) if pend else hashlib.blake2b(repr(prefix).encode() + bytes([n]), digest_size=12).digest()
    finally: d.close()

def after(task):
    """La miglior seconda strada dopo un'interruzione, tutta in un processo."""
    path, prefix, n, card, seed, width, budget = task
    setup(path)
    ends, m = beam(Here, prefix, (n, card), width=width, cap=8, budget=budget, seed=seed)
    best = next((e for e in ends if e["used"]), None)
    return (trace(best["prefix"], (n, card), seed) if best else None), m

def follow(task):
    """Applica a questa linea il seguito già trovato per uno stato uguale; None se non torna."""
    path, prefix, n, card, seed, suffix, expected = task
    setup(path)
    try: r = trace(prefix + suffix, (n, card), seed)
    except RuntimeError: return None
    return r if r["used"] and abs(r["v"] - expected) < 1e-6 else None

def branches(pool, lines, width, budget, tick=lambda i, n, m: None, known=None):
    """Riempie e["branches"] di ogni linea. Restituisce (sequenze provate, rami, rami davvero cercati).
    In known restano gli stati già cercati, per chi prova le linee una alla volta."""
    path, todo = G["_path"], []
    for e in lines:
        e["branches"] = []
        for n, c, k in risks(e): todo.append((e, n, c, e["prefix"][:k]))
    job = lambda i: (path, todo[i][3], todo[i][1], todo[i][2], upto(todo[i][0]["seed"], len(todo[i][3])))
    roots = list(pool.map(root_state, map(job, range(len(todo))))); nodes = len(todo); found = {} if known is None else known; first = {}; old = set(found)
    for i, g in enumerate(roots):
        if g is not None and g not in old: first.setdefault(g, i)
    order = list(first.items())
    results = pool.map(after, [job(i) + (width, budget) for _, i in order])
    for j, ((g, i), (alt, m)) in enumerate(zip(order, results)):
        nodes += m; found[g] = (alt, len(todo[i][3])); tick(j + 1, len(order), nodes)
    same = [i for i, g in enumerate(roots) if g is not None and first.get(g) != i and found[g][0]]
    copies = dict(zip(same, pool.map(follow, [job(i) + (found[roots[i]][0]["prefix"][found[roots[i]][1]:], found[roots[i]][0]["v"]) for i in same])))
    for i, (e, n, c, p) in enumerate(todo):
        g = roots[i]
        if g is None: continue
        alt = found[g][0] if first.get(g) == i else copies.get(i)
        if alt is None and first.get(g) != i: alt, m = next(iter(pool.map(after, [job(i) + (width, budget)]))); nodes += m
        if alt: e["branches"].append({"at": n, "card": c, "v": alt["v"], "alt": alt})
    for e in lines:
        e["worst"] = min((b["v"] for b in e["branches"]), default=e["v"])
        e["expected"] = expected(e)
    return nodes, len(todo), len(order)

# ---------- il caso ----------
def chance(e):
    """Quante scelte vengono prima che conti il caso (una pescata, una carta presa a caso); None se non conta mai."""
    return next((s["luck"] for s in e["steps"] if "luck" in s), None)

def decisions(task):
    """Le scelte di una linea per contenuto: con un altro ordine del mazzo le posizioni non valgono più."""
    path, prefix, seed = task
    setup(path); d, _ = play(prefix, seed=seed); d.close()
    return d.keys

def redraw(task):
    """La stessa giocata con il mazzo mescolato in un altro modo: le scelte prima della pescata restano, il seguito si cerca di nuovo."""
    path, keys, seed, width, budget = task
    setup(path)
    try: d, _ = play(keys, seed=seed); d.close()
    except RuntimeError: return None, 1
    ends, m = beam(Here, d.path, width=width, cap=8, budget=budget, seed=seed)
    return (trace(ends[0]["prefix"], seed=seed) if ends else None), m

def threatened(e):
    """Le mosse che l'avversario può fermare, nell'ordine in cui si giocano: due linee con la stessa sequenza rischiano allo stesso modo."""
    return tuple((s["code"], s["desc"], s["type"]) for s in e["steps"] if threats().keys() & s["risks"].keys())

def varied(es, n):
    """Al massimo n linee, la migliore per ogni ordine dei rischi. Prima una per ogni mossa d'apertura, poi le altre."""
    best = {}
    for e in sorted(es, key=lambda e: -e["x"]): best.setdefault(threatened(e), e)
    seen = Counter(); out = []
    for k, e in best.items(): out.append((seen[k[:1]], -e["x"], len(out), e)); seen[k[:1]] += 1
    return [e for *_, e in sorted(out, key=lambda t: t[:3])[:n]]

def candidates(pool, ends, n):
    """Le linee da mettere alla prova: quelle in cui il caso non conta e, a parte, le giocate che portano a una pescata.
    Una linea che pesca non si può giudicare da una pescata sola: la ricerca ha già visto le carte e sceglie quelle fortunate."""
    lucky, seen = {}, []
    for e in ends:
        k = chance(e)
        if k is not None and e["prefix"][:k] not in seen and len(seen) < 8 * n: seen.append(e["prefix"][:k])
    for keys in pool.map(decisions, [(G["_path"], p, G["seed"]) for p in seen]):
        lucky.setdefault(tuple(sorted(map(repr, keys))), keys)      # gli stessi passi in un altro ordine sono la stessa giocata
    return [e for e in ends if chance(e) is None], list(lucky.values())[:n]

def moves(task):
    """Divide una linea in mosse: per ognuna le sue scelte, e se l'avversario può fermarla. Dice anche quale è la prima dopo il caso."""
    path, prefix, seed = task
    setup(path); d, _ = play(prefix, seed=seed); d.close(); out = []; luck = chance({"steps": d.steps})
    for (k, n), (k2, n2) in zip(d.marks, d.marks[1:] + [(len(d.keys), len(d.steps))]):
        out.append((d.keys[k:k2], bool([1 for s in d.steps[n:n2] if threats().keys() & s["risks"].keys()])))
    return out, 0 if luck is None else sum(k < luck for k, _ in d.marks)

def reorder(task):
    """Gioca le stesse mosse in un altro ordine. None se una mossa non è più possibile."""
    path, order, seed = task
    setup(path); todo = [list(b) for b in order]; now = []
    d = Duel(G["hand"], G["deck"], G["extra"], G["seed"] if seed is None else seed)
    try:
        while True:
            r = d.advance()
            if r is None: return pack(d, d.path) if not todo else None
            opts = options(d, *r)
            keys = [o[0] for o in opts]
            if r[0] == "idle":
                if not todo and len(opts) == 1: j = 0      # resta solo da passare il turno
                else:
                    now = todo.pop(0) if todo else [None]
                    if now[0] not in keys: return None
                    j = keys.index(now.pop(0))
            else:      # le scelte dentro una mossa si ripetono quando esistono ancora; altrimenti si prende la prima
                k = next((k for k, x in enumerate(now) if x in keys), None); j = 0 if k is None else keys.index(now[k])
                if k is not None: now = now[k + 1:]
            if len(opts) > 1: d.k += 1; d.path.append(j); d.keys.append(opts[j][0])
            answer(d, opts[j], r[1])
    except RuntimeError: return None
    finally: d.close()

def reorders(pool, lines, each=40):
    """Per ogni linea, le stesse mosse in ordini diversi: si anticipano una, due o tre mosse di fila, se cambia chi si espone per primo.
    Serve perché la ricerca, di due ordini che portano allo stesso campo, ne tiene uno solo."""
    tasks, who = [], []
    for i, (blocks, first) in enumerate(pool.map(moves, [(G["_path"], e["prefix"], e["seed"]) for e in lines])):
        seen = Counter([tuple(n for n, b in enumerate(blocks) if b[1])] * 3); m = len(blocks) - 1; new = []
        for size in (1, 2, 3):
            for a in range(first + 1, m - size + 1):
                for to in range(first, a):
                    o = [*range(to), *range(a, a + size), *range(to, a), *range(a + size, m + 1)]; k = tuple(n for n in o if blocks[n][1])
                    if seen[k] < 3: seen[k] += 1; new.append(o)
        for o in new[:each]: tasks.append((G["_path"], [blocks[n][0] for n in o], lines[i]["seed"])); who.append(lines[i])
    out = []
    for e, old in zip(pool.map(reorder, tasks), who):
        if e is not None: e["seed"] = old["seed"]; out.append(e)
    return out

def shuffles(pool, plans, n, width, budget, tick=lambda i, n, m: None):
    """Prova ogni giocata con n mescolate nuove. Restituisce, per ognuna, le linee ottenute, e le sequenze provate."""
    tasks = [(G["_path"], keys, G["seed"] + 101 * (j + 1), width, budget) for keys in plans for j in range(n)]; out, nodes = [], 0
    for i, (e, m) in enumerate(pool.map(redraw, tasks)): out.append(e); nodes += m; tick(i + 1, len(tasks), nodes)
    return [[e for e in out[i * n:(i + 1) * n] if e] for i in range(len(plans))], nodes

def judge(pool, sure, groups, width, budget, tick=lambda i, n, m: None):
    """Prova contro le handtrap le linee sicure e tutte le pescate di ogni giocata, ognuna nei due ordini migliori.
    Restituisce le linee, le sequenze provate e, per ogni giocata, l'ordine scelto in ogni pescata.
    Di una giocata che pesca si mostra la pescata più vicina alla media, con la media e gli estremi di tutte."""
    alts = [[varied([e] + [x for x in more if x["seed"] == e["seed"]], 2) for e in es] for es in groups for more in [reorders(pool, es, 12)]]
    done = branches(pool, sure + [x for g in alts for a in g for x in a], width, budget, tick); out, picks = list(sure), []
    for g in alts:
        best = [max(a, key=merit) for a in g]; vs = [e["v"] for e in best]; m = sum(vs) / len(vs); picks.append(best)
        e = dict(min(best, key=lambda e: abs(e["v"] - m)))
        if max(vs) - min(vs) >= .05:
            e["expected"] = round(sum(x["expected"] for x in best) / len(best), 2); e["chance"] = {"n": len(vs), "mean": round(m, 2), "min": min(vs), "max": max(vs), "expected": e["expected"]}
        out.append(e)
    return out, done[0], picks

class config_file:
    """Scrive la configurazione su disco, così ogni processo la carica una volta sola."""
    def __init__(self, cfg): self.cfg = cfg
    def __enter__(self):
        fd, self.path = tempfile.mkstemp(suffix=".combo")
        with os.fdopen(fd, "wb") as f: pickle.dump(self.cfg, f)
        setup(self.path); return self.path
    def __exit__(self, *a): os.remove(self.path)

def guarded(f):
    def run(*a, **k):
        global _pool
        try: return f(*a, **k)
        except BrokenProcessPool:
            _pool = None
            raise RuntimeError("il motore si è fermato su una carta. Riprova o cambia una carta.")
    return run

@guarded
def solve(cfg, progress=lambda **k: None):
    """1) linee migliori  2) per ogni mossa negabile, la miglior seconda strada  3) ordine per tenuta."""
    t0 = time.time()
    with config_file(cfg):
        pool = pool_()
        ends, nodes = beam(pool, width=cfg["width"], budget=cfg["budget"], tick=lambda s, n, b: progress(stage="linee", step=s, nodes=n, best=b))
        small = dict(width=max(6, cfg["width"] // 3), budget=cfg["budget"] // 6); n = cfg["lines"]
        sure, plans = candidates(pool, ends, n)
        found, m = shuffles(pool, plans, cfg.get("shuffles", 6), **small, tick=lambda i, n, k: progress(stage="pescate", step=i, steps=n, nodes=nodes + k)); nodes += m
        for e in sure: e["seed"] = cfg["seed"]
        found = sorted(filter(None, found), key=lambda es: -sum(e["x"] for e in es) / len(es))[:2]; first = varied(sure, 2 * n)
        trial, m, _ = judge(pool, varied(first + reorders(pool, first[:2]), 3 * n), found, 5, cfg["budget"] // 20, lambda i, n, k: progress(stage="ordini", step=i, steps=n, nodes=nodes + k)); nodes += m
        top = []
        for e in sorted(trial, key=merit, reverse=True):
            # la stessa linea senza la pescata resta: è l'alternativa sicura
            if len(top) < n and not any(("chance" in e) == ("chance" in t) and same_plan(e, t) for t in top): top.append(e)
        top = [{**trace(e["prefix"], seed=e["seed"]), **({"chance": e["chance"]} if "chance" in e else {})} for e in top]
        m, tried, searched = branches(pool, top, **small, tick=lambda i, n, k: progress(stage="rischi", step=i, steps=n, nodes=nodes + k, best=top[0]["v"]))
    top.sort(key=merit, reverse=True)
    return {"lines": top, "nodes": nodes + m, "branches": tried, "searched": searched, "secs": round(time.time() - t0, 1)}

# ---------- simulazione di molte mani ----------
SIM = dict(width=8, budget=900, shuffles=3, orders=3)
def deal(slots, i, seed, size=5):
    """La mano numero i. Ogni posto del mazzo riceve un numero a caso che dipende solo dal posto e dalla mano:
    così due varianti dello stesso mazzo pescano le stesse carte, tranne quelle cambiate."""
    r = random.Random("%d/%d" % (seed, i)); keys = [r.random() for _ in range(80)]
    return sorted(range(len(slots)), key=lambda k: keys[k])[:size]

def align(base, other):
    """Mette le carte di other negli stessi posti di base; le differenze occupano i posti rimasti liberi."""
    left = Counter(other); out = []
    for c in base:
        if left[c] > 0: left[c] -= 1; out.append(c)
        else: out.append(None)
    new = list(left.elements())
    out = [c if c is not None else (new.pop(0) if new else None) for c in out] + new
    return [c for c in out if c is not None] if len(other) < len(base) else out

def one_hand(task):
    """Una mano della simulazione: linea migliore e peggior interruzione, con la precisione rapida."""
    path, i, picks, seed = task
    setup(path); deck = G["slots"]
    G["hand"] = [deck[k] for k in picks]; s = set(picks); G["deck"] = [c for k, c in enumerate(deck) if k not in s]; G["seed"] = seed * 1000 + i + 1
    d, pend = play([])
    try:
        zero = value(d)[0]
        if pend and pend[0] == "idle": answer(d, pend[1][-1], pend[2]); resume(d, []); zero = value(d)[0]
    finally: d.close()
    ends, nodes = beam(Here, width=SIM["width"], budget=SIM["budget"])
    sure, plans = candidates(Here, ends, 1); found, m = shuffles(Here, plans, SIM["shuffles"], 5, SIM["budget"] // 6); nodes += m
    for e in sure: e["seed"] = G["seed"]
    first = varied(sure, SIM["orders"])
    e, known = None, {}
    for x in sorted(varied(first + reorders(Here, first[:1], 12), SIM["orders"]), key=lambda x: -x["v"]):
        if e and x["v"] <= e["expected"]: break      # le handtrap possono solo togliere: le linee che restano non possono superarla
        nodes += branches(Here, [x], 5, SIM["budget"] // 6, known=known)[0]; e = x if e is None else max(e, x, key=merit)
    if found and found[0] and sum(x["v"] for x in found[0]) / len(found[0]) > e["expected"]:
        (x,), m, picks = judge(Here, [], found[:1], 5, SIM["budget"] // 6); nodes += m
        if merit(x) > merit(e): e = picks[0][0]      # la giocata che pesca si sceglie se in media conviene; poi vale la pescata che capita, non la migliore
    w = min(e["branches"], key=lambda b: b["v"], default=None)
    return {"i": i, "hand": G["hand"], "v": e["v"], "zero": round(zero, 2), "worst": min(e["worst"], e["v"]), "by": w["card"] if w and w["v"] < e["v"] else None,
            "at": e["steps"][w["at"]]["code"] if w and w["v"] < e["v"] else None, "field": [c for c, _ in e["field"]], "moves": len(e["steps"]),
            "summons": max((s["sum"] for s in e["steps"]), default=0), "nodes": nodes}

_hands = OrderedDict()      # mani già simulate: rifare una prova o cambiare solo la variante non ricalcola il resto
@guarded
def simulate(decks, n=100, seed=1, progress=lambda **k: None, usage=None):
    """Simula n mani per ogni mazzo. I mazzi dopo il primo sono allineati al primo, quindi le mani si confrontano a coppie."""
    t0 = time.time(); out = []; base = decks[0]["main"]
    for j, deck in enumerate(decks):
        slots = base if j == 0 else align(base, deck["main"])
        w = {int(k): list(v) for k, v in deck.get("weights", {}).items()}
        key = hashlib.blake2b(repr((slots, sorted(deck["extra"]), sorted(w.items()), seed, sorted(SIM.items()), sorted((usage or USAGE).items()))).encode(), digest_size=12).digest()
        cfg = dict(slots=slots, hand=[], deck=[], extra=deck["extra"], seed=1, weights=w, usage=usage or USAGE); res = [_hands.get((key, i)) for i in range(n)]
        miss = [i for i in range(n) if res[i] is None]
        with config_file(cfg) as path:
            for r in pool_().map(one_hand, [(path, i, deal(slots, i, seed), seed) for i in miss], chunksize=1):
                res[r["i"]] = r; _hands[(key, r["i"])] = r
                while len(_hands) > 20000: _hands.popitem(last=False)
                progress(stage="mani", deck=j, decks=len(decks), step=sum(x is not None for x in res), steps=n, hands=out + [[x for x in res if x]])
        out.append(res)
    return {"hands": out, "n": n, "seed": seed, "secs": round(time.time() - t0, 1)}
