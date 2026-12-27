"""Crea combo-a-nodi-windows.zip, pronto da scaricare: programma, motore per Windows, script, archivio e impronte."""
import os, sys, zipfile

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = ["Avvia.bat", "README.md", "LICENSE", "app.py", "engine.py", "search.py", "gioca.py", "bin/ocgcore.dll", "bin/scripts.zip", "data/cards.db",
        "dati/impronte.bin", "decks/Esempio EROE.json", "web/index.html", "web/stile.css", "web/font/commissioner.woff2", "web/font/OFL.txt",
        *("web/%s.js" % n for n in ("principale", "comune", "mazzo", "grafo", "statistica", "gioca", "riconosci")),
        "immagini/linea.webp", "immagini/gioca.webp", "immagini/statistiche.webp",
        *(d + "/README.md" for d in ("errori", "piano", "idea", "test", "analisi"))]

def main():
    mancano = [f for f in FILE if not os.path.exists(os.path.join(RADICE, f))]
    if mancano: sys.exit("Mancano: " + ", ".join(mancano) + ". Lancia prima strumenti/costruisci.py --tutto.")
    out = os.path.join(RADICE, "costruzione", "combo-a-nodi-windows.zip"); os.makedirs(os.path.dirname(out), exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in FILE:
            with open(os.path.join(RADICE, f), "rb") as h: b = h.read()
            if f.endswith(".bat"): b = b.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            z.writestr("combo-a-nodi/" + f, b)
    print(out, "%.1f MB" % (os.path.getsize(out) / 1e6))

if __name__ == "__main__": main()
