"""Yu-Gi-Oh Simulacrum - avvio: python app.py  (si apre da solo nel browser)"""
import json, os, re, sys, threading, time, traceback, urllib.request, urllib.parse, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ROOT = os.path.dirname(os.path.abspath(__file__))
DECKS, IMG, WEB = (os.path.join(ROOT, *p) for p in (("decks",), ("data", "img"), ("web",)))
PORT = 8377
JS = ("principale", "lingua", "comune", "mazzo", "grafo", "statistica", "gioca", "riconosci")
STATIC = {"/": (os.path.join(WEB, "index.html"), "text/html; charset=utf-8"), "/stile.css": (os.path.join(WEB, "stile.css"), "text/css; charset=utf-8"),
          "/font/commissioner.woff2": (os.path.join(WEB, "font", "commissioner.woff2"), "font/woff2"),
          "/impronte.bin": (os.path.join(ROOT, "dati", "impronte.bin"), "application/octet-stream"),
          **{"/%s.js" % n: (os.path.join(WEB, n + ".js"), "text/javascript; charset=utf-8") for n in JS}}
LEARNED = os.path.join(ROOT, "data", "apprese.json")     # illustrazioni corrette a mano dall'utente
import engine as E, search as S, gioca

JOBS = {}

def info(code):
    r = E.row(code)
    if not r: return None
    t = r[3]
    return {"id": code, "it": r[10] or r[9], "en": r[9], "type": t, "level": r[4] & 0xff, "atk": r[7], "def": r[8],
            "testo": [r[13] or r[11], r[11]], "extra": bool(t & E.T_EXTRA), "kind": "mostro" if t & 1 else "magia" if t & 2 else "trappola",
            "weight": S.default_weight(code)}

def find(q, limit=40, lingua="it"):
    """Le carte che contengono q nel nome, in italiano o in inglese. Prima il nome esatto, poi i più corti nella lingua di chi cerca."""
    q = q.strip()
    if not q: return []
    if q.isdigit() and E.row(int(q)): return [int(q)]
    like = "%" + re.sub(r"([%_\\])", r"\\\1", q) + "%"
    with E.DBLOCK:
        rows = E._con.execute("select id from cards where main=1 and (name like ? escape '\\' or name_it like ? escape '\\') order by (coalesce(name_it=? collate nocase,0) or name=? collate nocase) desc, length(%s), id limit ?" % ("name" if lingua == "en" else "coalesce(name_it,name)"), (like, like, q, q, limit)).fetchall()
    return [r[0] for r in rows]

def named(q):
    """La carta che si chiama esattamente così, in italiano o in inglese."""
    q = q.replace("’", "'").strip()
    return [c for c in find(q) if q.casefold() in (E.row(c)[9].casefold(), (E.row(c)[10] or "").casefold())][:1]

def guess(q):
    """Il nome esatto, oppure l'unica carta che lo contiene. Nel dubbio nessuna: non si tira a indovinare."""
    ids = named(q) or find(q.replace("’", "'"))
    return ids if len(ids) == 1 else []

def base(code):
    r = E.row(code)
    return r[1] if r and r[1] and abs(r[1] - code) < 20 else code

def parse_deck(txt):
    """Legge un file .ydk oppure un elenco del tipo '3 Drago Bianco Occhi Blu' / 'Drago Bianco Occhi Blu x3'."""
    main, extra, missing, skip = [], [], [], False
    for line in txt.splitlines():
        l = line.strip().strip("-•*").strip()
        if not l: continue
        if l.startswith("!side"): skip = True; continue
        if l.startswith("#") or l.endswith(":"): continue
        if skip: continue
        n = 1
        if l.isdigit() and len(l) > 3: ids = [base(int(l))] if E.row(int(l)) else []
        else:
            ids = named(l)              # prima il nome intero: esistono carte come "7 Completed"
            if not ids:
                a, b = re.match(r"^(\d+)\s*[x×]?\s+(.*)$", l, re.I), re.match(r"^(.*?)\s*[x×]\s*(\d+)$", l, re.I)
                if a: n, l = int(a[1]), a[2]
                elif b: l, n = b[1], int(b[2])
                ids = guess(l)
        if not ids: missing.append(l); continue
        (extra if E.ctype(ids[0]) & E.T_EXTRA else main).extend([ids[0]] * min(n, 3))
    return {"main": main, "extra": extra, "missing": missing}

def deck_path(name):
    name = re.sub(r"[^\w .\-]", "", name).strip(" .")[:60].strip(" .") or "Deck"
    if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", name): name = "Deck " + name   # nomi riservati di Windows
    return name, os.path.join(DECKS, name + ".json")

def deck_names():
    """I mazzi salvati, con quello di esempio in fondo."""
    names = [f[:-5] for f in os.listdir(DECKS) if f.endswith(".json")] if os.path.isdir(DECKS) else []
    return sorted(names, key=lambda n: (n == "Esempio EROE", n.casefold()))

def read(path):
    with open(path, "rb") as f: return f.read()

def image(code):
    if not E.row(code): raise KeyError(code)
    os.makedirs(IMG, exist_ok=True); f = os.path.join(IMG, "%d.jpg" % code)
    if not os.path.exists(f):
        rq = urllib.request.Request("https://images.ygoprodeck.com/images/cards_small/%d.jpg" % code, headers={"User-Agent": "Mozilla/5.0 (yu-gi-oh-simulacrum, uso personale)"})
        data = urllib.request.urlopen(rq, timeout=15).read()
        with open(f + ".%d" % threading.get_ident(), "wb") as h: h.write(data)
        os.replace(f + ".%d" % threading.get_ident(), f)
    return read(f)

def learned():
    return json.loads(read(LEARNED)) if os.path.exists(LEARNED) else []

def learn(items):
    """Ricorda le illustrazioni che l'utente ha riconosciuto a mano, così la volta dopo sono sicure."""
    old = learned()
    for x in items:
        if E.row(int(x["id"])) and 0 < len(x["v"]) <= 4096: old.append({"id": int(x["id"]), "v": [round(float(n), 4) for n in x["v"]]})
    with open(LEARNED + ".nuovo", "w", encoding="utf-8") as f: json.dump(old[-500:], f)
    os.replace(LEARNED + ".nuovo", LEARNED)

class Stop(Exception): pass
PREVISTI = ("motore", "scelta", "poche_carte", "annullato", "perso")
def guasto(x):
    """Un errore come lo legge la pagina: il codice di uno di quelli previsti, oppure "altro" con il testo tecnico."""
    return {"error": str(x)} if str(x) in PREVISTI else {"error": "altro", "detail": "%s: %s" % (type(x).__name__, x)}
SOLVING = threading.Lock()
def cards_in(x, out):
    """Tutti i codici di carta citati in un risultato, a qualunque profondità."""
    for e in x:
        out.update(e["hand"]); out.update(c for c, _ in e["field"] + e["st"]); out.update(e["gy"]); out.update(e["ban"])
        for s in e["steps"]:
            out.add(s["code"]); out.update(c for _, c in s["res"]); out.update(s["risks"]); out.update([s["hit"]] if "hit" in s else [])
        cards_in([b["alt"] for b in e.get("branches", ())], out)
    return out

def run(job, work):
    """Un calcolo alla volta. work riceve la funzione per segnalare l'avanzamento e restituisce il risultato."""
    def progress(**k):
        if job["stop"]: raise Stop()
        job["progress"] = k
    with SOLVING:
        try:
            if job["stop"]: raise Stop()
            job["result"] = work(progress)
        except Stop: job["error"] = "annullato"
        except Exception as x:
            traceback.print_exc(); job.update(guasto(x))

def start(work):
    for j in JOBS.values(): j["stop"] = True      # il nuovo calcolo ferma il vecchio
    for k in sorted(JOBS)[:-5]: del JOBS[k]
    i = str(time.time_ns()); JOBS[i] = {"stop": False, "progress": {}}
    threading.Thread(target=run, args=(JOBS[i], work), daemon=True).start()
    return {"id": i}

def usage(b):
    """Quanto spesso ci si aspetta ogni handtrap, da 0 a 1. Senza indicazioni valgono i dati di partenza."""
    u = {int(k): max(0., min(1., float(v))) for k, v in (b.get("usage") or {}).items()}
    return {c: u.get(c, p) for c, p in S.USAGE.items()}

def config(b):
    """Mano, mazzo e precisione chiesti dalla pagina."""
    hand, deck = [int(c) for c in b["hand"]], [int(c) for c in b["main"]]
    for c in hand:
        if c in deck: deck.remove(c)
    w, bud, mesc = {"rapida": (8, 1500, 4), "normale": (16, 5000, 6), "accurata": (64, 40000, 10)}.get(b.get("depth"), (16, 5000, 6))
    return dict(hand=hand, deck=deck, extra=[int(c) for c in b["extra"]], seed=int(b.get("seed", 7)), width=w, budget=bud, lines=3, shuffles=mesc, usage=usage(b),
               weights={int(k): [float(x) for x in v] for k, v in b.get("weights", {}).items()})

def with_cards(lines, more=()): return {c: info(c) for c in cards_in(lines, set(more)) if E.row(c)}

def solve(b):
    cfg = config(b)
    def work(progress):
        r = S.solve(cfg, progress); r["cards"] = with_cards(r["lines"], cfg["hand"])
        return r
    return start(work)

# ---------- modalità Gioca ----------
def moves(b):
    """Le scelte fatte finora: un numero per ogni opzione, un elenco di numeri quando si scelgono delle carte."""
    return [[int(j) for j in x] if isinstance(x, list) else int(x) for x in b.get("path", [])]

def table(b):
    try: return gioca.ask_table(config(b), moves(b), bool(b.get("ask")), bool(b.get("auto", True)))
    except RuntimeError as x: raise ValueError("motore" if str(x) == "motore" else "scelta")

def advice(b):
    cfg, path = config(b), moves(b)
    def work(progress):
        r = gioca.advice(cfg, path, bool(b.get("ask")), progress); r["cards"] = with_cards([r["line"]] if r["line"] else [])
        return r
    return start(work)

def judge(b):
    cfg, path = config(b), moves(b)
    def work(progress):
        e = gioca.judge(cfg, path, bool(b.get("ask")), progress); return {"line": e, "cards": with_cards([e])}
    return start(work)

def simulate(b):
    decks = [{"main": [int(c) for c in d["main"]], "extra": [int(c) for c in d["extra"]], "weights": d.get("weights", {})} for d in b["decks"][:2]]
    n = max(10, min(1000, int(b.get("n", 100))))
    if any(len(d["main"]) < 5 for d in decks): raise ValueError("poche_carte")
    def work(progress):
        r = S.simulate(decks, n, int(b.get("seed", 1)), progress, usage(b))
        codes = {c for h in r["hands"] for x in h for c in x["hand"] + x["field"] + [x["by"], x["at"]] if c}
        r["cards"] = {c: info(c) for c in codes if E.row(c)}
        return r
    return start(work)

class Servizio(ThreadingHTTPServer):
    """Di suo tiene in attesa solo 5 connessioni, e Windows rifiuta le altre: se tocca a un pezzo della pagina, la pagina resta vuota."""
    request_queue_size = 128

class H(BaseHTTPRequestHandler):
    def handle(self):
        try: super().handle()
        except ConnectionError: pass      # il browser ha chiuso prima della risposta, per esempio cambiando pagina: non è un guasto
    def log_message(self, *a): pass
    def out(self, data, ctype="application/json; charset=utf-8", code=200, cache=False):
        if not isinstance(data, bytes): data = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "max-age=604800" if cache else "no-store"); self.end_headers(); self.wfile.write(data)
    def ok_host(self):   # solo questo computer
        if self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost"): return True
        self.out({"error": "host"}, code=403); return False
    def do_GET(self):
        if not self.ok_host(): return
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        try:
            if u.path in STATIC: return self.out(read(STATIC[u.path][0]), STATIC[u.path][1])
            if u.path == "/api/learned": return self.out(learned())
            m = re.fullmatch(r"/img/(\d+)\.jpg", u.path)
            if m:
                try: return self.out(image(int(m[1])), "image/jpeg", cache=True)
                except Exception: return self.out(b"", "image/jpeg", 404)
            if u.path == "/favicon.ico": self.send_response(204); return self.end_headers()
            if u.path == "/api/cards": return self.out([info(c) for c in find(q.get("q", [""])[0], lingua=q.get("l", ["it"])[0])])
            if u.path == "/api/info": return self.out([info(int(c)) for c in q.get("ids", [""])[0].split(",") if c.isdigit() and E.row(int(c))])
            if u.path == "/api/decks": return self.out(deck_names())
            if u.path == "/api/usage": return self.out(S.USAGE)
            if u.path == "/api/deck":
                return self.out(json.loads(read(deck_path(q["name"][0])[1])))
            if u.path == "/api/job":
                j = JOBS.get(q.get("id", [""])[0])
                return self.out({k: j.get(k) for k in ("progress", "result", "error", "detail")} if j else {"error": "perso"})
        except Exception as x: return self.out(guasto(x), code=500)
        self.out({"error": "non trovato"}, code=404)
    def do_POST(self):
        if not self.ok_host(): return
        if "application/json" not in self.headers.get("Content-Type", ""): return self.out({"error": "tipo"}, code=415)
        try:
            b = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/import": return self.out(parse_deck(b["text"]))
            if self.path == "/api/learn": learn(b["items"]); return self.out({})
            if self.path == "/api/save":
                name, p = deck_path(b["name"]); os.makedirs(DECKS, exist_ok=True)
                with open(p, "w", encoding="utf-8") as f: json.dump({"name": name, "main": b["main"], "extra": b["extra"], "weights": b.get("weights", {})}, f, indent=1)
                return self.out({"name": name})
            if self.path == "/api/stop":
                if b.get("id") in JOBS: JOBS[b["id"]]["stop"] = True
                return self.out({})
            if self.path == "/api/solve": return self.out(solve(b))
            if self.path == "/api/simulate": return self.out(simulate(b))
            if self.path == "/api/table": return self.out(table(b))
            if self.path == "/api/advice": return self.out(advice(b))
            if self.path == "/api/judge": return self.out(judge(b))
        except Exception as x: return self.out(guasto(x), code=500)
        self.out({"error": "non trovato"}, code=404)

def main():
    url = "http://127.0.0.1:%d/" % PORT
    try: srv = Servizio(("127.0.0.1", PORT), H)
    except OSError:
        print("Il programma è già aperto / The program is already open:", url); webbrowser.open(url); return
    print("Yu-Gi-Oh Simulacrum:", url, "\nLascia aperta questa finestra. Per chiudere: Ctrl+C.\nKeep this window open. To close: Ctrl+C.")
    if "--no-browser" not in sys.argv: threading.Timer(.6, webbrowser.open, (url,)).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: pass

if __name__ == "__main__": main()
