"""Cerca le linee del turno 1 con il motore vero. Ogni stato viene rigiocato da zero
seguendo la lista di scelte ("prefisso"), quindi il lavoro si divide bene su più core."""
from collections import Counter
import multiprocessing, re, hashlib, os, time, pickle, tempfile
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from engine import (ASH, DROLL, GRAVE, HAND, IMPERM, MAXX, MZONE, NIBIRU, OGRE, REMOVED, SZONE, T_CONT, T_FIELD, T_MONSTER, T_QUICK,
                    T_TRAP, VEILER, Duel, ctype, row, text)

HANDTRAPS = {ASH, DROLL, VEILER, IMPERM, OGRE, MAXX, NIBIRU, 73642296, 52038441, 42141493, 84192580, 87126721, 24508238}
FLOOD = re.compile(r"is banished instead|cannot be banished|(opponent|neither player|both players|players?) (can ?not|can only)|negate any card effect", re.I)

def default_weight(code):
    """Valore di una carta: (in campo, scoperta M/T, posizionata, in mano). Stima dal testo, modificabile dall'utente."""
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
    return w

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
    v += (d.lp - 8000) / 1000 * .4
    if d.win: v += 1000
    return v, s

EXPO = {ASH: .5, DROLL: .4, IMPERM: .3, OGRE: .25, MAXX: .05, NIBIRU: .2}
def exposure(d):
    """A parità di risultato vince l'ordine che lascia meno occasioni all'avversario."""
    return sum(EXPO.get(c, 0) for x in d.steps for c in x["risks"]) + .02 * len(d.steps)

def closing(opts):
    """Fine turno: prima posiziona Trappole e Magie Rapide, dalla più utile, poi passa."""
    sets = [o for o in opts if o[0][0] == "sset" and ctype(o[0][1]) & (T_TRAP | T_QUICK)]
    return max(sets, key=lambda o: weight(o[0][1])[2]) if sets else opts[-1]

def options(d, kind, opts):
    """Toglie doppioni e scelte inutili; le carte da posizionare si mettono da sole a fine turno."""
    if kind == "idle":
        if d.ending: return [closing(opts)]
        opts = [o for o in opts if o[0][0] != "sset" and not (o[0][0] == "act" and o[0][1] in HANDTRAPS)]
    elif kind == "chain":
        opts = [o for o in opts if not (o[0][0] == "chain" and o[0][1] in HANDTRAPS)] or opts
    out, seen = [], set()
    for o in opts:
        if o[0] not in seen: seen.add(o[0]); out.append(o)
    return out

def play(prefix, interrupt=None):
    d = Duel(G["hand"], G["deck"], G["extra"], G["seed"], interrupt)
    while True:
        r = d.advance()
        if r is None: return d, None
        opts = options(d, *r)
        if len(opts) == 1: ch = opts[0]
        elif d.k == len(prefix): return d, (r[0], opts)
        else:
            i = prefix[d.k]
            if i >= len(opts): d.close(); raise RuntimeError("linea non ripetibile")
            ch = opts[i]; d.k += 1
        if ch[0][0] == "end": d.ending = True; ch = closing(r[1])
        d.respond(ch[1])

def sig(d, pend, s):
    acts = sorted((x["code"], x["desc"], x["type"]) for x in d.steps)
    st = [(l, sorted(s[l])) for l in (MZONE, SZONE)] + [(l, sorted(c for c, _ in s[l])) for l in (HAND, GRAVE, REMOVED)]
    return hashlib.blake2b(repr((st, acts, pend[0], [o[0] for o in pend[1]], d.lp, d.used)).encode(), digest_size=12).digest()

def pack(d, prefix):
    v, s = value(d)
    return {"v": round(v, 2), "x": round(v - exposure(d), 3), "prefix": prefix, "steps": d.steps, "lp": d.lp, "win": d.win, "used": d.used,
            "field": s[MZONE], "st": s[SZONE], "hand": [c for c, _ in s[HAND]], "gy": [c for c, _ in s[GRAVE]], "ban": [c for c, _ in s[REMOVED]]}

def expand(task):
    """Da una scelta fino alla prossima decisione di Main Phase (o a fine turno)."""
    path, prefix, cap, interrupt = task
    setup(path)
    leaves, ends, stack, seen, n = [], [], [prefix], set(), 0
    while stack and len(leaves) < cap and n < cap * 8:
        p = stack.pop(); n += 1
        try: d, pend = play(p, interrupt)
        except RuntimeError: continue
        if pend is None: ends.append(pack(d, p)); d.close(); continue
        v, s = value(d); v -= exposure(d); g = sig(d, pend, s); d.close()
        if g in seen: continue
        seen.add(g)
        if pend[0] == "idle" : leaves.append((p, len(pend[1]), v, g, d.used))
        else: stack.extend(p + [j] for j in reversed(range(len(pend[1]))))
    return leaves, ends, n

def beam(pool, root=(), interrupt=None, width=20, cap=12, budget=6000, depth=30, tick=None):
    root = list(root); ends = {}; nodes = 0; seen = set()
    try: d, pend = play(root, interrupt)
    except RuntimeError: return [], 0
    if pend is None: r = pack(d, root); d.close(); return [r], 1
    n0 = len(pend[1]); d.close()
    front = [(root, n0, 0, b"", False)]
    for step in range(depth):
        tasks = [(G["_path"], p + [i], cap, interrupt) for p, n, *_ in front for i in range(n)]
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

RISK_CARDS = (ASH, DROLL, IMPERM, OGRE)
def solve(cfg, progress=lambda **k: None):
    """1) linee migliori  2) per ogni mossa negabile, la miglior seconda strada  3) ordine per tenuta."""
    t0 = time.time(); fd, path = tempfile.mkstemp(suffix=".combo")
    with os.fdopen(fd, "wb") as f: pickle.dump(cfg, f)
    try:
        setup(path); return _solve(cfg, progress, pool_(), t0)
    except BrokenProcessPool:
        global _pool; _pool = None
        raise RuntimeError("il motore si è fermato su una carta di questa mano. Riprova o cambia una carta.")
    finally:
        os.remove(path)

def _solve(cfg, progress, pool, t0):
    ends, nodes = beam(pool, width=cfg["width"], budget=cfg["budget"],
                       tick=lambda s, n, b: progress(stage="linee", step=s, nodes=n, best=b))
    top = []
    for e in ends:
        if any(same_plan(e, t) for t in top): continue
        top.append(e)
        if len(top) == cfg["lines"]: break
    cache = {}
    for li, e in enumerate(top):
        e["branches"] = []
        todo = [(s["n"], c, s["risks"][c]) for s in e["steps"] for c in RISK_CARDS if c in s["risks"]]
        for j, (n, c, k) in enumerate(todo):
            progress(stage="rischi", line=li + 1, lines=len(top), step=j + 1, steps=len(todo), nodes=nodes, best=top[0]["v"])
            key = (tuple(e["prefix"][:k]), n, c)
            if key not in cache:
                alt, m = beam(pool, e["prefix"][:k], (n, c), width=max(6, cfg["width"] // 3), cap=8, budget=cfg["budget"] // 6)
                nodes += m; cache[key] = next((a for a in alt if a["used"]), None)
            a = cache[key]
            if a: e["branches"].append({"at": n, "card": c, "v": a["v"], "alt": a})
        worst = min((b["v"] for b in e["branches"]), default=e["v"])
        e["worst"] = worst; e["robust"] = round(.55 * e["v"] + .45 * min(worst, e["v"]), 2)
    top.sort(key=lambda e: -e["robust"])
    return {"lines": top, "nodes": nodes, "secs": round(time.time() - t0, 1)}
