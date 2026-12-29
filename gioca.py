"""La modalità Gioca: un duello portato avanti a mano, con il Terreno da disegnare. Il server non tiene niente in memoria:
ogni richiesta rigioca le scelte fatte finora, quindi annullare una mossa vuol dire mandarne una in meno."""
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
import engine as E, search as S

def option(k):
    """Una scelta possibile, come la legge la pagina. Le parole le mette la pagina, nella sua lingua: qui solo codici, e le etichette degli effetti in entrambe."""
    t = k[0]
    if t == "act": return {"t": t, "code": k[1], "loc": k[2], "seq": k[4], "text": E.effect_label(k[3])}
    if t in ("ss", "ns", "sset", "mset", "repos"): return {"t": t, "code": k[1], "loc": k[2], "seq": k[3]}
    if t == "chain": return {"t": t, "code": k[1], "loc": k[2], "seq": k[4], "text": E.effect_label(k[3])}
    if t in ("yes", "no"): return {"t": t, "code": k[1], "text": E.effect_label(k[2])}
    if t == "opt": return {"t": t, "text": E.effect_label(k[1])}
    if t in ("pos", "race", "attr", "num"): return {"t": t, "n": k[1]}
    if t == "card": return {"t": t, "code": k[1], "loc": k[2], "seq": k[3], "con": k[4]}
    if t == "pick": return {"t": t, "code": k[1], "loc": k[2]}
    if t == "trap": return {"t": t, "code": k[1]}
    return {"t": t}

def side(d, who):
    b = d.board(who); codes = lambda l: [x["code"] for x in b[l]]
    r = {"m": b[E.MZONE], "s": b[E.SZONE], "gy": codes(E.GRAVE), "ban": codes(E.REMOVED), "hand": codes(E.HAND)}
    if who == 0: r.update(extra=codes(E.EXTRA), deck=sorted(codes(E.DECK)))      # ordinato: l'ordine vero si scopre solo pescando
    return r

def table(cfg, path, ask, auto):
    """Il Terreno dopo le scelte in path, e la prossima scelta da fare. Con auto passa da solo quando nessuna carta risponde a quello che è appena successo."""
    S.G.clear(); S.G.update(cfg); S.G["_path"] = None; log = []
    d = S.duel((cfg["seed"], 1 << 30, ask))
    try:
        pend = S.resume(d, path, log)
        while auto and pend and pend[0] == "chain" and d.spe == 0 and pend[1][-1][0] == ("pass",):
            d.k += 1; d.path.append(len(pend[1]) - 1); d.keys.append(("pass",)); S.answer(d, pend[1][-1], pend[2]); pend = S.resume(d, [], log)
        v, s = S.value(d)
        for x in d.steps: x["v"] = round(next((w for n, w in log if n > x["n"]), v), 2)
        r = {"path": d.path, "marks": d.marks, "io": side(d, 0), "lui": side(d, 1), "lp": d.lp, "v": round(v, 2), "start": round(log[0][1], 2) if log else round(v, 2), "steps": d.steps,
             "phase": d.phase, "summons": d.summons, "win": d.win, "done": pend is None, "pending": None}
        if pend:
            kind, opts, _ = pend; last = d.chain[-1] if d.chain else None
            r["pending"] = {"kind": kind, "opts": [option(o[0]) for o in opts[:1 if kind == "pick" and len(opts) == 2 and opts[0] is opts[1] else None]],
                            "min": d.limits[0], "max": d.limits[1], "hint": d.hint if kind in ("pick", "unselect") else 0, "chain": d.steps[last]["code"] if last is not None else 0, "mine": kind == "chain" and d.spe > 0}
        return r
    finally: d.close()

_one = None
def ask_table(*a):
    """Il Terreno ha un processo tutto suo: risponde subito anche mentre gli altri calcolano."""
    global _one
    if _one is None: _one = ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn"))
    try: return _one.submit(table, *a).result(timeout=60)
    except BrokenProcessPool: _one = None; raise RuntimeError("motore")

@S.guarded
def advice(cfg, path, ask, progress=lambda **k: None):
    """La migliore continuazione da qui, cercata come fa il programma."""
    with S.config_file(cfg) as p:
        pool = S.pool_(); seed = (cfg["seed"], len(path), ask)
        ends, nodes = S.beam(pool, path, width=cfg["width"], budget=cfg["budget"], seed=seed, tick=lambda s, n, b: progress(stage="linee", step=s, nodes=n, best=b))
        return {"line": list(pool.map(retrace, [(p, ends[0]["prefix"], seed)]))[0] if ends else None, "nodes": nodes}

def retrace(task):
    p, prefix, seed = task; S.setup(p); return S.trace(prefix, seed=seed)

@S.guarded
def judge(cfg, path, ask, progress=lambda **k: None):
    """Una linea giocata a mano, provata contro le handtrap come quelle del programma."""
    with S.config_file(cfg) as p:
        pool = S.pool_(); e = list(pool.map(retrace, [(p, path, (cfg["seed"], len(path), ask))]))[0]
        S.branches(pool, [e], max(6, cfg["width"] // 3), cfg["budget"] // 6, lambda i, n, k: progress(stage="rischi", step=i, steps=n, nodes=k))
        return e
