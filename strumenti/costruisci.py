"""Costruisce da zero le parti che non stanno nella repo: motore, script compilati e archivio carte.

Uso:  python strumenti/costruisci.py            solo per questo sistema
      python strumenti/costruisci.py --tutto    libreria per Linux e per Windows (da Linux)

Servono git e il pacchetto ziglang (pip install ziglang), che fa da compilatore C++.
"""
import argparse, glob, json, os, re, shutil, sqlite3, subprocess, sys, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor

RADICE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAVORO = os.path.join(RADICE, "costruzione")
# Versioni fissate: per aggiornare le carte si cambiano questi numeri e si rilanciano le prove.
FONTI = {
    "motore": ("https://github.com/edo9300/ygopro-core.git", "e7f3e9b461c09c1aca63a291883bb33ac21d6f58"),
    "script": ("https://github.com/ProjectIgnis/CardScripts.git", "f9c46a68b3ef03cf1c39bc5a6a8679e80ccacbf6"),
    "archivio": ("https://github.com/ProjectIgnis/BabelCDB.git", "7511a6c94794fb69d437744ee98af42a852ce138"),
}
# Testi italiani: indirizzo, con la versione fissata, e file da leggere. A parità di carta vale l'ultimo.
ITALIANO = ("https://raw.githubusercontent.com/Team13fr/IgnisMulti/d4388224709539c7af20bd498cfe7054c0296cd2/Italiano/", ("release-blzd.cdb", "cards.cdb"))
LUA = ("lapi lauxlib lbaselib lcode lctype ldebug ldo ldump lfunc lgc liolib llex lmathlib lmem lobject lopcodes "
       "lparser lstate lstring lstrlib ltable ltablib ltm lundump lvm lzio").split()
BERSAGLI = {"linux": ("x86_64-linux-gnu.2.28", "libocgcore.so"), "win32": ("x86_64-windows-gnu", "ocgcore.dll")}
# Nomi italiani letti sulle carte in Master Duel e assenti dall'elenco di YGOPRODeck.
NOMI = {
    "Millennium Ankh": "Ankh del Millennio",
    "Shield of the Millennium Dynasty": "Scudo della Dinastia del Millennio",
    "Golem that Guards the Millennium Treasures": "Golem che fa la Guardia ai Tesori del Millennio",
    "Heart of the Blue-Eyes": "Cuore degli Occhi Blu",
    "Sengenjin Wakes from a Millennium": "Sengenjin si Risveglia da un Millennio",
    "Exxod Fires of Rage": "Fuochi della Rabbia Exxod",
    "Wedju Temple": "Tempio Wedju",
    "The Unstoppable Exodia Incarnate": "L'Inarrestabile Exodia Incarnato",
    "Mound of the Bound Creator": "Monte del Creatore di Legami",
    "The Winged Dragon of Ra - Sphere Mode": "Drago Alato di Ra – Modalità Sfera",
}
DUMP = r'''
#include "lua.h"
#include "lauxlib.h"
#include <cstdio>
#include <iostream>
#include <string>
static int scrivi(lua_State*, const void* p, size_t n, void* f) { return fwrite(p, 1, n, (FILE*)f) != n; }
int main() {
    lua_State* L = luaL_newstate(); std::string da, a; int errori = 0;
    while(std::getline(std::cin, da) && std::getline(std::cin, a)) {
        if(luaL_loadfile(L, da.c_str())) { fprintf(stderr, "%s\n", lua_tostring(L, -1)); lua_pop(L, 1); ++errori; continue; }
        FILE* f = fopen(a.c_str(), "wb");
        if(!f || lua_dump(L, scrivi, f, 1)) { fprintf(stderr, "non scritto: %s\n", a.c_str()); ++errori; }
        if(f) fclose(f);
        lua_pop(L, 1);
    }
    return errori != 0;
}
'''

# Sostituisce l'allocatore di Lua: la ricerca crea migliaia di duelli brevi, e chiedere la memoria
# al sistema per ogni oggetto costa più della partita. Blocchi grandi, riusati dentro lo stesso duello.
ALLOCATORE = r'''
#include <cstdlib>
#include <cstring>
struct arena { char* cur; char* end; void* blocchi; void* liberi[33]; size_t vivi; };
static void* arena_prendi(arena* a, size_t n) {
  size_t k = (n + 15) >> 4;
  if (k > 32) return malloc(n);
  if (void* p = a->liberi[k]) { a->liberi[k] = *(void**)p; return p; }
  size_t b = k << 4;
  if ((size_t)(a->end - a->cur) < b) {
    const size_t g = 1 << 19; char* m = (char*)malloc(g); if (!m) return NULL;
    *(void**)m = a->blocchi; a->blocchi = m; a->cur = m + 16; a->end = m + g;
  }
  void* p = a->cur; a->cur += b; return p;
}
static void arena_lascia(arena* a, void* p, size_t n) {
  size_t k = (n + 15) >> 4;
  if (k > 32) free(p); else { *(void**)p = a->liberi[k]; a->liberi[k] = p; }
}
static void *l_alloc (void *ud, void *ptr, size_t osize, size_t nsize) {
  arena* a = (arena*)ud;
  if (nsize == 0) {
    if (!ptr) return NULL;
    a->vivi -= osize; arena_lascia(a, ptr, osize);
    if (a->vivi == 0) { void* b = a->blocchi; while (b) { void* n = *(void**)b; free(b); b = n; } free(a); }
    return NULL;
  }
  if (!ptr) { void* p = arena_prendi(a, nsize); if (p) a->vivi += nsize; return p; }
  size_t ko = (osize + 15) >> 4, kn = (nsize + 15) >> 4;
  if (ko == kn && ko <= 32) { a->vivi += nsize - osize; return ptr; }
  if (ko > 32 && kn > 32) { void* p = realloc(ptr, nsize); if (p) a->vivi += nsize - osize; return p; }
  void* p = arena_prendi(a, nsize); if (!p) return NULL;
  memcpy(p, ptr, osize < nsize ? osize : nsize); arena_lascia(a, ptr, osize); a->vivi += nsize - osize; return p;
}
'''

def con_allocatore(testo):
    """lauxlib.c con il nuovo allocatore. Si ferma se il sorgente di Lua non è più quello previsto."""
    i = testo.index("static void *l_alloc"); j = testo.index("\n}", i) + 2
    chiamata = "lua_newstate(l_alloc, NULL)"
    if testo.count(chiamata) != 1: sys.exit("lauxlib.c è cambiato: va rivisto ALLOCATORE.")
    return testo[:i] + ALLOCATORE.strip() + testo[j:].replace(chiamata, "lua_newstate(l_alloc, calloc(1, sizeof(arena)))")

def esegui(*comando, **k):
    subprocess.run(comando, check=True, **k)

def scarica():
    for nome, (url, versione) in FONTI.items():
        d = os.path.join(LAVORO, nome)
        if not os.path.isdir(os.path.join(d, ".git")):
            os.makedirs(d, exist_ok=True); esegui("git", "init", "-q", d); esegui("git", "-C", d, "remote", "add", "origin", url)
        esegui("git", "-C", d, "fetch", "-q", "--depth", "1", "origin", versione)
        esegui("git", "-C", d, "checkout", "-q", "--force", versione)
        if nome == "motore": esegui("git", "-C", d, "submodule", "update", "-q", "--init", "--depth", "1")
        print("scaricato", nome, versione[:10], flush=True)

def zig(*argomenti): esegui(sys.executable, "-m", "ziglang", "c++", *argomenti)

def compila(sistema):
    """Compila motore e Lua (come C++) per il sistema indicato; restituisce la cartella degli oggetti."""
    bersaglio, libreria = BERSAGLI[sistema]
    core = os.path.join(LAVORO, "motore"); lua = os.path.join(core, "lua"); ogg = os.path.join(LAVORO, "oggetti-" + sistema)
    os.makedirs(ogg, exist_ok=True)
    testa = open(os.path.join(lua, "luaconf-customize.h"), encoding="utf-8").read()
    sorgenti = glob.glob(os.path.join(core, "*.cpp"))
    for b in LUA:
        f = os.path.join(ogg, "lua_%s.cpp" % b)
        with open(os.path.join(lua, "src", b + ".c"), encoding="utf-8") as h: testo = h.read()
        with open(f, "w", encoding="utf-8") as h: h.write(testa + (con_allocatore(testo) if b == "lauxlib" else testo))
        sorgenti.append(f)
    opz = ["-target", bersaglio, "-std=c++17", "-O3", "-w", "-fno-rtti", "-DOCGCORE_EXPORT_FUNCTIONS",
           "-I" + os.path.join(lua, "src"), "-I" + core] + (["-fPIC"] if sistema == "linux" else [])
    def uno(f): zig(*opz, "-c", f, "-o", os.path.join(ogg, os.path.basename(f)[:-4] + ".o"))
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex: list(ex.map(uno, sorgenti))
    os.makedirs(os.path.join(RADICE, "bin"), exist_ok=True)
    zig("-target", bersaglio, "-shared", "-s", "-o", os.path.join(RADICE, "bin", libreria), *(os.path.join(ogg, os.path.basename(f)[:-4] + ".o") for f in sorgenti))
    for f in glob.glob(os.path.join(RADICE, "bin", "*.lib")) + glob.glob(os.path.join(RADICE, "bin", "*.pdb")): os.remove(f)
    print("compilato bin/" + libreria, flush=True)
    return ogg

def script(ogg):
    """Precompila gli script Lua: caricarli già compilati rende la ricerca molto più veloce."""
    lua = os.path.join(LAVORO, "motore", "lua"); f = os.path.join(ogg, "precompila.cpp"); bersaglio = BERSAGLI[sys.platform][0]
    with open(f, "w", encoding="utf-8") as h: h.write(open(os.path.join(lua, "luaconf-customize.h"), encoding="utf-8").read() + DUMP)
    prog = os.path.join(ogg, "precompila.exe")
    zig("-target", bersaglio, "-std=c++17", "-O2", "-w", "-I" + os.path.join(lua, "src"), f, *glob.glob(os.path.join(ogg, "lua_*.o")), "-o", prog)
    base, dest, visti, righe = os.path.join(LAVORO, "script"), os.path.join(LAVORO, "compilati"), set(), []
    shutil.rmtree(dest, ignore_errors=True); os.makedirs(dest)
    for d in ("", "official", "pre-release"):       # a parità di nome vale il primo trovato
        for p in sorted(glob.glob(os.path.join(glob.escape(os.path.join(base, d)), "**" if d else "", "*.lua"), recursive=True)):
            n = os.path.basename(p)
            if n not in visti: visti.add(n); righe += [p, os.path.join(dest, n)]
    esegui(prog, input="\n".join(righe) + "\n", text=True)
    with zipfile.ZipFile(os.path.join(RADICE, "bin", "scripts.zip"), "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for n in sorted(visti): z.write(os.path.join(dest, n), n)
    print("precompilati", len(visti), "script", flush=True)

def prendi(url, f):
    """Scarica un file una volta sola."""
    if not os.path.exists(f):
        rq = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (yu-gi-oh-simulacrum)"})
        with urllib.request.urlopen(rq, timeout=180) as r, open(f + ".nuovo", "wb") as h: shutil.copyfileobj(r, h)
        os.replace(f + ".nuovo", f)
    return f

def testi_italiani():
    """Nome e testo italiano di ogni carta: (nomi, testi). I nomi vengono prima da YGOPRODeck, i testi prima da IgnisMulti, che ha anche gli effetti Pendulum."""
    nomi, testi = {}, {}
    for n in ITALIANO[1]:
        c = sqlite3.connect(prendi(ITALIANO[0] + n, os.path.join(LAVORO, "it-" + n)))
        for i, nome, testo in c.execute("select id,name,desc from texts"): nomi[i] = nome; testi[i] = testo
        c.close()
    with open(prendi("https://db.ygoprodeck.com/api/v7/cardinfo.php?language=it", os.path.join(LAVORO, "ygoprodeck_it.json")), encoding="utf-8") as h:
        for c in json.load(h)["data"]: nomi[c["id"]] = c["name"]; testi.setdefault(c["id"], c["desc"])
    return nomi, testi

def italiano(testi, codici, inglese):
    """La prima versione davvero tradotta: le illustrazioni alternative spesso hanno solo quella inglese, e allora vale la carta originale."""
    puliti = [re.sub(r"\n-{5,}\n", "\n\n", (testi.get(c) or "").replace("\r", "")).replace("[ Mostro Pendulum con Effetto ]\n ", "[ Effetto Pendulum ]\n").replace("[ Mostro con Effetto ]\n ", "[ Effetto del mostro ]\n").strip() for c in codici]
    return next((t for t in puliti if t and t != inglese.replace("\r", "").strip()), None)

def citazioni(o):
    """I nomi tra virgolette (archetipi, carte citate) nelle due lingue: nei testi della stessa carta compaiono nello stesso ordine."""
    voti = {}
    for en, it in o.execute("select desc,desc_it from cards where desc_it is not null"):
        a, b = (re.findall(r'"([^"]+)"', t) for t in (en, it))
        if len(a) == len(b):
            for x, y in zip(a, b): v = voti.setdefault(x, {}); v[y] = v.get(y, 0) + 1
    scelte = {x: max(v.items(), key=lambda k: (k[1], k[0])) for x, v in voti.items()}
    return {x: y for x, (y, n) in scelte.items() if n * 2 > sum(voti[x].values())}

def archivio():
    """Riunisce i database di Project Ignis in data/cards.db. main=1 indica le carte che si possono scegliere."""
    try: it, testi = testi_italiani()
    except Exception as x: print("ATTENZIONE: testi italiani non scaricati (%s): restano quelli inglesi" % x, file=sys.stderr); it, testi = {}, {}
    os.makedirs(os.path.join(RADICE, "data"), exist_ok=True)
    out = os.path.join(RADICE, "data", "cards.db"); tmp = out + ".nuovo"
    if os.path.exists(tmp): os.remove(tmp)
    o = sqlite3.connect(tmp); visti = set()
    o.execute("create table cards(id integer primary key,alias,setcode,type,level,attribute,race,atk,def,name,name_it,desc,strs,main,desc_it)")
    file = [p for p in glob.glob(os.path.join(LAVORO, "archivio", "*.cdb")) if not any(x in os.path.basename(p) for x in ("rush", "skill", "goat", "unofficial"))]
    colonne = ",".join("t.str%d" % i for i in range(1, 17))
    for p in sorted(file, key=lambda p: (os.path.basename(p) != "cards.cdb", os.path.basename(p))):
        c = sqlite3.connect(p)
        for r in c.execute("select d.id,d.alias,d.setcode,d.type,d.level,d.attribute,d.race,d.atk,d.def,t.name,t.desc," + colonne + " from datas d join texts t on d.id=t.id order by d.id"):
            scelta = r[1] == 0 and r[0] < 300000000 and not r[3] & 0x4000 and r[9] not in visti   # 0x4000: segnalini
            if scelta: visti.add(r[9])
            o.execute("insert or ignore into cards values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (*r[:10], NOMI.get(r[9]) or italiano(it, r[:2], r[9]),
                      r[10].replace("\r", ""), "\x1f".join(x or "" for x in r[11:]).rstrip("\x1f"), int(scelta), italiano(testi, r[:2], r[10])))
        c.close()
    # Carte con un nome proprio ma trattate come un'altra, per esempio "Fallen of the White Dragon".
    for i, nome, alias in o.execute("select id,name,alias from cards where alias>0 and main=0 and id<300000000 and not type&0x4000").fetchall():
        b = o.execute("select name from cards where id=?", (alias,)).fetchone()
        if b and b[0] != nome and nome not in visti and "(" not in nome and abs(i - alias) >= 20:
            visti.add(nome); o.execute("update cards set main=1 where id=?", (i,))
    o.execute("create table citazioni(en text primary key,it) without rowid"); o.executemany("insert into citazioni values(?,?)", sorted(citazioni(o).items()))
    o.execute("create index per_nome on cards(name)"); o.execute("create index per_nome_it on cards(name_it)")
    o.commit(); o.execute("vacuum"); n, tradotte = o.execute("select count(*),count(desc_it) from cards").fetchone(); o.close(); os.replace(tmp, out)
    print("archivio:", n, "carte,", tradotte, "con il testo italiano", flush=True)

def main():
    a = argparse.ArgumentParser(description="Costruisce motore, script e archivio carte."); a.add_argument("--tutto", action="store_true", help="compila anche per l'altro sistema")
    tutto = a.parse_args().tutto
    if sys.platform not in BERSAGLI: sys.exit("Sistema non supportato: servono Windows o Linux a 64 bit.")
    os.makedirs(LAVORO, exist_ok=True); scarica(); script(compila(sys.platform))
    if tutto:
        for s in BERSAGLI:
            if s != sys.platform: compila(s)
    archivio()

if __name__ == "__main__": main()
