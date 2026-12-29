"""Crea dati/impronte.bin: una piccola impronta dell'illustrazione di ogni carta, usata da web/riconosci.js.

Scarica le miniature da YGOPRODeck (al massimo 14 al secondo) in costruzione/immagini, che resta fuori dalla repo:
nell'archivio finiscono solo le impronte, da cui l'illustrazione non si può ricostruire.
Servono numpy e opencv-python-headless, e data/cards.db creato da strumenti/costruisci.py.
"""
import json, os, queue, sqlite3, struct, sys, threading, time, urllib.error, urllib.request
import cv2, numpy as np

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMMAGINI = os.path.join(RADICE, "costruzione", "immagini")
ZONA, LARGHEZZA, ALTEZZA, AL_SECONDO = (.135, .855, .265, .695), 16, 14, 14     # ZONA uguale a web/riconosci.js

def scarica(ids):
    os.makedirs(IMMAGINI, exist_ok=True)
    coda, blocco, prossima, assenti, fermo = queue.Queue(), threading.Lock(), [time.time()], [], threading.Event()
    for i in ids:
        if not os.path.exists(os.path.join(IMMAGINI, "%d.jpg" % i)): coda.put((i, 0))
    def lavora():
        while not fermo.is_set():
            try: i, prove = coda.get_nowait()
            except queue.Empty: return
            with blocco: t = max(prossima[0], time.time()); prossima[0] = t + 1 / AL_SECONDO
            time.sleep(max(0, t - time.time())); f = os.path.join(IMMAGINI, "%d.jpg" % i)
            try:
                rq = urllib.request.Request("https://images.ygoprodeck.com/images/cards_small/%d.jpg" % i, headers={"User-Agent": "Mozilla/5.0 (yu-gi-oh-simulacrum)"})
                with urllib.request.urlopen(rq, timeout=30) as r: b = r.read()
                with open(f + ".parte", "wb") as h: h.write(b)
                os.replace(f + ".parte", f)
            except urllib.error.HTTPError as e:
                if e.code in (403, 429): fermo.set(); print("Il sito ha chiesto di rallentare: riprova più tardi.", file=sys.stderr)
                else: assenti.append(i)
            except OSError:
                if prove < 4: coda.put((i, prove + 1))
                else: assenti.append(i)
    fili = [threading.Thread(target=lavora) for _ in range(40)]
    for x in fili: x.start()
    for x in fili: x.join()
    if fermo.is_set(): sys.exit(1)
    return assenti

def impronta(im):
    """Riduce la zona dell'illustrazione a 16x14 punti, a media nulla per canale, in interi a 8 bit."""
    h, w = im.shape[:2]; x0, x1, y0, y1 = ZONA
    a = im[round(y0 * h):round(y1 * h), round(x0 * w):round(x1 * w), ::-1]      # da BGR a RGB
    a = cv2.resize(a, (LARGHEZZA, ALTEZZA), interpolation=cv2.INTER_AREA).astype(np.float32); a -= a.mean((0, 1))
    m = np.abs(a).max()
    return np.round(a * 127 / m).astype(np.int8).tobytes() if m >= 1 else None

def main():
    con = sqlite3.connect(os.path.join(RADICE, "data", "cards.db"))
    nome = dict(con.execute("select id,name from cards")); scelte = {n: i for i, n in con.execute("select id,name from cards where main=1")}
    righe = [r[0] for r in con.execute("select id from cards where id<100000000 and not type&0x4000 order by id")]
    assenti = scarica(righe); ids, dati = [], []
    for i in righe:
        im = cv2.imread(os.path.join(IMMAGINI, "%d.jpg" % i)) if os.path.exists(os.path.join(IMMAGINI, "%d.jpg" % i)) else None
        p = impronta(im) if im is not None else None
        if p and nome[i] in scelte: ids.append(scelte[nome[i]]); dati.append(p)     # le illustrazioni alternative portano alla stessa carta
    # Illustrazioni che Master Duel mostra diverse da quelle stampate, prese da uno screenshot e controllate a mano.
    with open(os.path.join(RADICE, "strumenti", "illustrazioni_md.json"), encoding="utf-8") as f:
        for x in json.load(f): ids.append(x["id"]); dati.append(np.array(x["v"], np.int8).tobytes())
    os.makedirs(os.path.join(RADICE, "dati"), exist_ok=True)
    with open(os.path.join(RADICE, "dati", "impronte.bin"), "wb") as f:
        f.write(b"IMP1" + struct.pack("<IHH", len(ids), LARGHEZZA, ALTEZZA) + struct.pack("<%dI" % len(ids), *ids) + b"".join(dati))
    print("impronte:", len(ids), "- carte diverse:", len(set(ids)), "- immagini assenti:", len(assenti))

if __name__ == "__main__": main()
