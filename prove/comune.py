"""Parti in comune alle prove: carte per nome, mazzo di riferimento e un'immagine finta di un mazzo."""
import json, os, struct, sys, zlib

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RADICE)
import app

def c(nome):
    """Codice della carta con quel nome inglese esatto."""
    ids = app.named(nome)
    assert ids, "carta assente dall'archivio: " + nome
    return ids[0]

with open(os.path.join(RADICE, "decks", "Esempio EROE.json"), encoding="utf-8") as f: ESEMPIO = json.load(f)

def configura(mano, mazzo=ESEMPIO, **k):
    """Le carte in mano escono dal mazzo; quelle che il mazzo non ha si aggiungono e basta."""
    hand = [c(n) for n in mano]; deck = mazzo["main"][:]
    for x in hand:
        if x in deck: deck.remove(x)
    return {**dict(hand=hand, deck=deck, extra=mazzo["extra"], seed=7, width=16, budget=5000, lines=3,
                   weights={int(a): b for a, b in mazzo["weights"].items()}), **k}

def impronte():
    with open(os.path.join(RADICE, "dati", "impronte.bin"), "rb") as f: b = f.read()
    n, w, h = struct.unpack_from("<IHH", b, 4); assert b[:4] == b"IMP1"
    ids = struct.unpack_from("<%dI" % n, b, 12); d = w * h * 3
    assert len(b) == 12 + n * 4 + n * d, "archivio delle impronte troncato"
    return ids, w, h, lambda i: struct.unpack_from("<%db" % d, b, 12 + n * 4 + i * d)

def finto_mazzo(indici, colonne=10, w=86, h=124, passo=(101, 140), margine=(25, 30)):
    """Uno screenshot finto: fondo scuro, bordo grigio e, al posto dell'illustrazione, l'impronta ingrandita.
    Contiene codici veri ma nessuna immagine protetta."""
    ids, iw, ih, dati = impronte(); righe = -(-len(indici) // colonne)
    W, H = margine[0] * 2 + passo[0] * (colonne - 1) + w, margine[1] * 2 + passo[1] * (righe - 1) + h
    px = bytearray(bytes((9, 38, 58)) * (W * H)); ax0, ax1, ay0, ay1 = (round(v) for v in (.135 * w, .855 * w, .265 * h, .695 * h))
    for k, i in enumerate(indici):
        X, Y, f = margine[0] + k % colonne * passo[0], margine[1] + k // colonne * passo[1], dati(i)
        for y in range(h):
            for x in range(w):
                bordo = min(x, y, w - 1 - x, h - 1 - y)
                if bordo < 3: col = (150, 150, 175)
                elif ax0 <= x < ax1 and ay0 <= y < ay1:
                    q = ((y - ay0) * ih // (ay1 - ay0) * iw + (x - ax0) * iw // (ax1 - ax0)) * 3; col = tuple(128 + v for v in f[q:q + 3])
                else: col = (120, 60, 30)
                p = ((Y + y) * W + X + x) * 3; px[p:p + 3] = bytes(col)
    return bytes(px), W, H

def png(px, W, H):
    def pezzo(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    righe = b"".join(b"\0" + px[y * W * 3:(y + 1) * W * 3] for y in range(H))
    return b"\x89PNG\r\n\x1a\n" + pezzo(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) + pezzo(b"IDAT", zlib.compress(righe)) + pezzo(b"IEND", b"")
