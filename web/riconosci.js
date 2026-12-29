/* Riconosce le carte in uno screenshot. Nessuna dipendenza: funziona nel browser e in Node.
   1) trova i rettangoli delle carte dal loro bordo chiaro; 2) riduce ogni illustrazione a una piccola impronta;
   3) la confronta con quelle di tutte le carte (correlazione normalizzata), spostandola di poco per allinearla. */
(function (radice) {
"use strict";
const ZONA = { x0: .135, x1: .855, y0: .265, y1: .695 };   // parte dell'illustrazione che i badge non coprono mai
const PROPORZIONE = 86 / 124;

/* Archivio: "IMP1", numero, larghezza, altezza, identificativi, impronte a 8 bit con segno. */
function leggiArchivio(buf) {
  const v = new DataView(buf);
  if (String.fromCharCode(v.getUint8(0), v.getUint8(1), v.getUint8(2), v.getUint8(3)) !== "IMP1") throw Object.assign(Error("Archivio delle impronte non valido"), { codice: "impronte" });
  const n = v.getUint32(4, true), w = v.getUint16(8, true), h = v.getUint16(10, true), d = w * h * 3;
  const ids = new Uint32Array(buf.slice(12, 12 + n * 4)), dati = new Int8Array(buf, 12 + n * 4, n * d), norme = new Float32Array(n);
  for (let i = 0; i < n; i++) { let s = 0; for (let k = i * d; k < (i + 1) * d; k++) s += dati[k] * dati[k]; norme[i] = Math.sqrt(s) || 1; }
  return { n, w, h, d, ids, dati, norme, apprese: [] };
}

/* Riquadri delle componenti chiare: "min" dei tre canali, perché il bordo è grigio e lo sfondo è colorato o scuro. */
function componenti(min, W, H, soglia) {
  const et = new Int32Array(W * H), pila = new Int32Array(W * H), out = []; let n = 0;
  for (let s = 0; s < W * H; s++) {
    if (et[s] || min[s] < soglia) continue;
    let c = 0, x0 = W, x1 = 0, y0 = H, y1 = 0; pila[c++] = s; et[s] = ++n;
    while (c) {
      const p = pila[--c], x = p % W, y = (p - x) / W;
      if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        const X = x + dx, Y = y + dy, q = Y * W + X;
        if (X >= 0 && Y >= 0 && X < W && Y < H && !et[q] && min[q] >= soglia) { et[q] = n; pila[c++] = q; }
      }
    }
    out.push({ x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1 });
  }
  return out;
}

const mediana = a => a.slice().sort((p, q) => p - q)[a.length >> 1];

/* Il gruppo più numeroso di riquadri con le proporzioni di una carta e la stessa misura. */
function trovaCarte(img) {
  const { width: W, height: H, data } = img, min = new Uint8Array(W * H);
  for (let i = 0, p = 0; i < W * H; i++, p += 4) min[i] = Math.min(data[p], data[p + 1], data[p + 2]);
  let migliore = [];
  for (const soglia of [55, 70, 85, 100, 120, 145]) {
    const c = componenti(min, W, H, soglia).filter(b => b.h >= 40 && Math.abs(b.w / b.h / PROPORZIONE - 1) < .07);
    for (const r of c) {
      const g = c.filter(b => Math.abs(b.h / r.h - 1) < .04 && Math.abs(b.w / r.w - 1) < .05);
      if (g.length > migliore.length) migliore = g;
    }
  }
  if (!migliore.length) return [];
  const w = mediana(migliore.map(b => b.w)), h = mediana(migliore.map(b => b.h));
  const carte = completa(migliore, w, h, img);
  carte.sort((a, b) => a.y - b.y); let riga = -1, y = -1e9;
  for (const b of carte) { if (b.y - y > h * .5) { riga++; y = b.y; } b.riga = riga; }
  return carte.sort((a, b) => a.riga - b.riga || a.x - b.x);
}

/* Quanto varia la luminosità dentro un riquadro: uno spazio vuoto è quasi uniforme, una carta no. */
function contrasto(img, x, y, w, h) {
  const { width: W, height: H, data } = img; let n = 0, s = 0, q = 0;
  for (let j = Math.max(0, y | 0); j < Math.min(H, y + h); j += 2) for (let i = Math.max(0, x | 0); i < Math.min(W, x + w); i += 2) {
    const p = (j * W + i) * 4, l = .3 * data[p] + .59 * data[p + 1] + .11 * data[p + 2]; n++; s += l; q += l * l;
  }
  return n ? Math.sqrt(Math.max(0, q / n - s * s / n / n)) : 0;
}

/* Colonne e righe sono regolari: dove manca un riquadro (bordo scuro, coperto o illustrazione a tutta carta) lo aggiunge.
   In fondo a una riga lo aggiunge solo se lì c'è davvero qualcosa. */
function completa(g, w, h, img) {
  const W = img.width, H = img.height;
  const gruppi = (v, t) => { const o = []; for (const x of v.slice().sort((a, b) => a - b)) { const u = o[o.length - 1]; if (u && x - u[u.length - 1] < t) u.push(x); else o.push([x]); } return o.map(mediana); };
  const col = gruppi(g.map(b => b.x), w * .3), rig = gruppi(g.map(b => b.y), h * .3), out = [];
  for (const y of rig) {
    const pres = col.map(x => g.find(b => Math.abs(b.x - x) < w * .3 && Math.abs(b.y - y) < h * .3));
    let ultima = -1; pres.forEach((b, i) => { if (b) ultima = i; });
    for (let i = 0; i < col.length; i++) { const b = pres[i]; if (!b && i > ultima && contrasto(img, col[i], y, w, h) < 24) continue; out.push(b ? { x: b.x, y: b.y, w, h } : { x: col[i], y, w, h, dedotta: true }); }
  }
  return out.filter(b => b.x >= 0 && b.y >= 0 && b.x + w <= W + 2 && b.y + h <= H + 2);
}

/* Media di area della zona dell'illustrazione, a media nulla per canale. */
function impronta(img, b, a, dx, dy) {
  const { width: W, height: H, data } = img, f = new Float32Array(a.d), X = b.x + dx + ZONA.x0 * b.w, Y = b.y + dy + ZONA.y0 * b.h;
  const pw = (ZONA.x1 - ZONA.x0) * b.w / a.w, ph = (ZONA.y1 - ZONA.y0) * b.h / a.h, m = [0, 0, 0];
  for (let j = 0; j < a.h; j++) for (let i = 0; i < a.w; i++) {
    const x0 = Math.max(0, Math.round(X + i * pw)), x1 = Math.min(W, Math.max(x0 + 1, Math.round(X + (i + 1) * pw)));
    const y0 = Math.max(0, Math.round(Y + j * ph)), y1 = Math.min(H, Math.max(y0 + 1, Math.round(Y + (j + 1) * ph)));
    let r = 0, g = 0, bl = 0, n = 0;
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { const p = (y * W + x) * 4; r += data[p]; g += data[p + 1]; bl += data[p + 2]; n++; }
    const k = (j * a.w + i) * 3; n = n || 1; f[k] = r / n; f[k + 1] = g / n; f[k + 2] = bl / n; m[0] += r / n; m[1] += g / n; m[2] += bl / n;
  }
  let s = 0; for (let k = 0; k < a.d; k++) { f[k] -= m[k % 3] / (a.w * a.h); s += f[k] * f[k]; }
  s = Math.sqrt(s) || 1; for (let k = 0; k < a.d; k++) f[k] /= s;
  return f;
}

function somiglianza(f, a, i) { let s = 0; const o = i * a.d; for (let k = 0; k < a.d; k++) s += f[k] * a.dati[o + k]; return s / a.norme[i]; }
function conAppresa(f, v) { let s = 0; for (let k = 0; k < f.length; k++) s += f[k] * v[k]; return s; }

/* Le carte più simili al riquadro: tutte al primo passaggio, poi solo le 40 migliori con piccoli spostamenti. */
function confronta(img, b, a) {
  const f = impronta(img, b, a, 0, 0), voti = new Float32Array(a.n); for (let i = 0; i < a.n; i++) voti[i] = somiglianza(f, a, i);
  const top = Array.from(voti.keys()).sort((p, q) => voti[q] - voti[p]).slice(0, 40), best = new Map(), passo = Math.max(1, b.w * .012);
  let impr = f, max = -1;
  for (const dy of [0, -1, 1, -2, 2]) for (const dx of [0, -1, 1, -2, 2]) {
    const g = dx || dy ? impronta(img, b, a, dx * passo, dy * passo) : f;
    const segna = (id, s) => { if (!(best.get(id) >= s)) best.set(id, s); if (s > max) { max = s; impr = g; } };
    for (const i of top) segna(a.ids[i], somiglianza(g, a, i));
    for (const l of a.apprese) segna(l.id, conAppresa(g, l.v));
  }
  const ord = [...best].sort((p, q) => q[1] - p[1]).slice(0, 6).map(([id, voto]) => ({ id, voto }));
  const sicura = ord.length > 0 && ord[0].voto >= .8 && (ord.length < 2 || ord[0].voto - ord[1].voto >= .08);
  return { riquadro: b, candidati: ord, sicura, impronta: impr };
}

const api = { leggiArchivio, trovaCarte, impronta, confronta, ZONA };
if (typeof module !== "undefined" && module.exports) module.exports = api; else radice.Riconosci = api;
})(typeof self !== "undefined" ? self : this);
