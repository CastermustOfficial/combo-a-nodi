/* Il mazzo, la mano, i dettagli di una carta e l'importazione da immagine, file o elenco. */
import { $, C, api, conta, di, esc, img, impara, memoria, nome, stato } from "/comune.js";

let modifica = false;
const copie = (a, c) => a.filter(x => x === c).length;

export function disegna() {
  const { deck, hand } = stato;
  const griglia = (a, extra) => `<div class="griglia">${conta(a).map(([c, n]) => {
    const resto = n - (extra ? 0 : copie(hand, c));
    return `<div class="pezzo ${resto < 1 ? "vuoto" : ""}"><button class="nuda" data-c="${c}" data-x="${extra ? 1 : ""}" title="${esc(nome(c))}">${img(c)}</button><b>${resto}</b><button class="via" data-via="${c}" data-x="${extra ? 1 : ""}" aria-label="Togli una copia di ${esc(nome(c))}">−</button></div>`;
  }).join("")}</div>`;
  $("deck").innerHTML = `<h2>Main Deck <span>${deck.main.length} carte</span></h2>${griglia(deck.main, false)}<h2>Extra Deck <span>${deck.extra.length} carte</span></h2>${griglia(deck.extra, true)}`;
  $("deck").classList.toggle("modifica", modifica);
  const posti = Math.max(5, hand.length);
  $("hand").innerHTML = Array.from({ length: posti }, (_, i) => {
    const t = i - (posti - 1) / 2, stile = `style="--a:${t * 4}deg;--y:${Math.abs(t) * 2}px"`;
    return hand[i] ? `<button class="nuda" data-i="${i}" ${stile} title="Rimetti ${esc(nome(hand[i]))} nel mazzo">${img(hand[i])}</button>` : `<span ${stile}></span>`;
  }).join("");
  $("go").disabled = $("giocala").disabled = !hand.length;
  document.dispatchEvent(new Event("mazzo"));
}

$("deck").onclick = e => {
  const via = e.target.closest("[data-via]"), { deck, hand } = stato;
  if (via) { const a = via.dataset.x ? deck.extra : deck.main; a.splice(a.indexOf(+via.dataset.via), 1); return disegna() }
  const b = e.target.closest("[data-c]"); if (!b) return;
  const c = +b.dataset.c;
  if (b.dataset.x || modifica) return dettagli(c);
  if (hand.length >= 6) return di("La mano ha già 6 carte. Togline una per aggiungerne un’altra.");
  if (copie(hand, c) < copie(deck.main, c)) { hand.push(c); disegna() }
};
$("deck").oncontextmenu = e => { const b = e.target.closest("[data-c]"); if (b) { e.preventDefault(); dettagli(+b.dataset.c) } };
$("hand").onclick = e => { const b = e.target.closest("[data-i]"); if (b) { stato.hand.splice(+b.dataset.i, 1); disegna() } };
$("rnd").onclick = () => { const d = stato.deck.main.slice(); stato.hand = []; while (stato.hand.length < 5 && d.length) stato.hand.push(d.splice(Math.random() * d.length | 0, 1)[0]); disegna() };
$("clr").onclick = () => { stato.hand = []; disegna() };

/* ---------- mazzi salvati ---------- */
export async function apri(n) {
  stato.deck = { weights: {}, ...await api("/api/deck?name=" + encodeURIComponent(n)) }; stato.hand = []; $("dname").value = stato.deck.name;
  await impara([...stato.deck.main, ...stato.deck.extra]); memoria.scrivi("mazzo", n); disegna();
}
export async function elenco(scelto) {
  const l = await api("/api/decks"); $("decks").innerHTML = l.map(n => `<option>${esc(n)}</option>`).join("");
  if (!l.length) return disegna();
  const ultimo = memoria.leggi("mazzo"); $("decks").value = l.includes(scelto) ? scelto : l.includes(ultimo) ? ultimo : l[0]; await apri($("decks").value);
}
$("decks").onchange = e => apri(e.target.value);
$("edit").onclick = () => { modifica = !modifica; $("edit").setAttribute("aria-pressed", modifica); $("edit").textContent = modifica ? "Fine" : "Modifica"; $("editbox").hidden = !modifica; disegna() };
$("save").onclick = async () => { const mano = stato.hand, r = await api("/api/save", { ...stato.deck, name: $("dname").value || stato.deck.name || "Mazzo" }); await elenco(r.name); stato.hand = mano; disegna(); di("Mazzo salvato.") };
let attesa;
$("q").oninput = e => { clearTimeout(attesa); attesa = setTimeout(async () => { const l = await cerca(e.target.value); $("found").innerHTML = l.slice(0, 8).map(c => `<button data-add="${c.id}">${img(c.id)}${esc(c.name)}</button>`).join("") }, 220) };
export async function cerca(q) { const l = await api("/api/cards?q=" + encodeURIComponent(q)); l.forEach(c => C[c.id] = c); return l }
$("found").onclick = e => { const b = e.target.closest("[data-add]"); if (!b) return; const c = +b.dataset.add, a = C[c].extra ? stato.deck.extra : stato.deck.main; if (copie(a, c) < 3) a.push(c); else di("Ne hai già 3 copie."); disegna() };

/* ---------- dettagli di una carta ---------- */
export async function dettagli(c) {
  await impara([c]); const k = C[c]; if (!k) return;
  const w = stato.deck.weights[c] || k.weight, segno = n => n < 0 ? "?" : n;
  $("info").innerHTML = `<button class="chiudi" aria-label="Chiudi">×</button>${img(c)}<h2>${esc(k.name)}</h2><p>${k.kind === "mostro" ? `Livello ${k.level}, ATK ${segno(k.atk)}, DEF ${segno(k.def)}` : k.kind[0].toUpperCase() + k.kind.slice(1)}</p><p>${esc(k.desc).replace(/\n/g, "<br>")}</p>
    <fieldset><legend>Quanto vale per te. Cambia i numeri e ricalcola.</legend>${["Mostro in campo", "Scoperta tra le M/T", "Posizionata", "In mano", "Al Cimitero"].map((t, i) => `<label>${t}<input type="number" step=".5" data-w="${i}" value="${w[i] ?? k.weight[i]}"></label>`).join("")}</fieldset>`;
  $("info").hidden = false; $("info").querySelector(".chiudi").onclick = () => $("info").hidden = true;
  $("info").querySelectorAll("[data-w]").forEach(i => i.onchange = () => { const v = k.weight.map((x, j) => (stato.deck.weights[c] || [])[j] ?? x); v[+i.dataset.w] = +i.value || 0; stato.deck.weights[c] = v });
}
document.addEventListener("click", e => { const b = e.target.closest("[data-info]"); if (b) dettagli(+b.dataset.info) });
addEventListener("keydown", e => { if (e.key === "Escape" && !$("dlg").open) $("info").hidden = true });

/* ---------- importazione: file, trascina, incolla ---------- */
let archivio = null, trovate = [], scelta = -1, titolo = "", avvisato = false;
const nota = t => $("miss").textContent = t;
function apriImporta() { if ($("dlg").open) return; trovate = []; scelta = -1; titolo = ""; avvisato = false; $("txt").value = ""; nota(""); revisione(); $("dlg").showModal() }
$("imp").onclick = apriImporta; $("dclose").onclick = () => $("dlg").close(); $("pickfile").onclick = () => $("file").click();
$("file").onchange = e => { prendi([...e.target.files]); e.target.value = "" };

async function leggiArchivio() {
  if (archivio) return archivio;
  const r = await fetch("/impronte.bin"); if (!r.ok) throw Error("manca l’archivio delle illustrazioni");
  const a = Riconosci.leggiArchivio(await r.arrayBuffer()); a.apprese = (await api("/api/learned")).filter(l => l.v.length === a.d); return archivio = a;
}
const aggiungiTesto = t => { $("txt").value += ($("txt").value ? "\n" : "") + t; nota("Elenco pronto.") };
async function prendi(file) {
  if (!file.length) return;
  apriImporta();
  for (const f of file) try {
    if (f.type.startsWith("image/")) await daImmagine(f); else { const t = await f.text(); if (f.name) titolo = f.name.replace(/\.\w+$/, ""); aggiungiTesto(t) }
  } catch (x) { nota("Non riesco a leggere questo file: " + x.message) }
}
async function daImmagine(f) {
  nota("Cerco le carte…");
  const a = await leggiArchivio(), bm = await createImageBitmap(f), tela = document.createElement("canvas"); tela.width = bm.width; tela.height = bm.height;
  const g = tela.getContext("2d", { willReadFrequently: true }); g.drawImage(bm, 0, 0);
  const im = g.getImageData(0, 0, tela.width, tela.height), riquadri = Riconosci.trovaCarte(im), nuove = [];
  if (!riquadri.length) return nota("Non trovo carte in questa immagine. Ritagliala in modo che si veda solo il mazzo.");
  for (const [i, b] of riquadri.entries()) {
    const r = Riconosci.confronta(im, b, a), c = document.createElement("canvas"); c.width = 124; c.height = 181;
    c.getContext("2d").drawImage(tela, b.x, b.y, b.w, b.h, 0, 0, 124, 181); nuove.push({ ...r, tela: c, id: r.candidati[0].id });
    if (i % 6 === 5) { nota(`Riconosco le carte: ${i + 1} di ${riquadri.length}`); await new Promise(q => setTimeout(q)) }
  }
  await impara(nuove.flatMap(x => x.candidati.map(k => k.id))); trovate.push(...nuove); avvisato = false; revisione(); riassunto();
}
function riassunto() {
  const n = trovate.filter(x => !x.off).length, d = trovate.filter(x => !x.off && !x.sicura).length;
  nota(n ? `${n} carte riconosciute.` + (d ? ` ${d === 1 ? "Una è" : d + " sono"} da controllare: clicca quelle in rosso.` : " Tutte sicure.") + " Puoi aggiungere altre immagini." : "");
}
function revisione() {
  $("dlg").classList.toggle("larga", trovate.length > 0); $("txt").hidden = trovate.length > 0; $("rev").innerHTML = ""; $("pick").hidden = scelta < 0;
  trovate.map((x, i) => [x, i]).sort((p, q) => p[0].sicura - q[0].sicura || p[1] - q[1]).forEach(([x, i]) => {
    const b = document.createElement("button"); b.className = "q" + (x.sicura ? "" : " dub") + (x.off ? " off" : ""); b.dataset.f = i; b.append(x.tela);
    b.insertAdjacentHTML("beforeend", img(x.id) + `<span>${esc(nome(x.id))}</span>`); $("rev").append(b);
  });
  if (scelta < 0) return;
  const x = trovate[scelta], proposta = c => `<button data-k="${c}">${img(c)}<span>${esc(nome(c))}</span></button>`;
  $("pick").innerHTML = `<span></span><div><h3>Quale carta è?</h3><div class="scelte">${x.candidati.map(k => proposta(k.id)).join("")}</div><div class="azioni"><input id="pq" aria-label="Cerca per nome" placeholder="Cerca per nome"><button id="poff">${x.off ? "Rimettila" : "Non è una carta del mazzo"}</button></div><div class="scelte" id="pf"></div></div>`;
  const grande = document.createElement("canvas"); grande.width = x.tela.width; grande.height = x.tela.height; grande.getContext("2d").drawImage(x.tela, 0, 0); $("pick").firstChild.replaceWith(grande);
  $("poff").onclick = () => { x.off = !x.off; scelta = -1; revisione(); riassunto() };
  let t; $("pq").oninput = e => { clearTimeout(t); t = setTimeout(async () => { const l = await cerca(e.target.value); if ($("pf")) $("pf").innerHTML = l.slice(0, 10).map(c => proposta(c.id)).join("") }, 220) };
}
$("rev").onclick = e => { const b = e.target.closest("[data-f]"); if (b) { scelta = +b.dataset.f; revisione(); $("pick").scrollIntoView({ block: "nearest" }) } };
const uguali = (a, b) => { let s = 0; for (let i = 0; i < a.length; i++) s += a[i] * b[i]; return s > .9 };
$("pick").onclick = e => {
  const b = e.target.closest("[data-k]"); if (!b) return;
  const x = trovate[scelta], id = +b.dataset.k;      // le altre copie della stessa illustrazione si correggono insieme
  trovate.filter(y => y === x || !y.sicura && uguali(y.impronta, x.impronta)).forEach(y => { y.manuale = y.candidati[0].id !== id || y.candidati[0].voto < .8; y.id = id; y.sicura = true });
  scelta = -1; revisione(); riassunto();
};
$("doimp").onclick = async () => {
  const dubbie = trovate.filter(x => !x.off && !x.sicura);
  if (dubbie.length && !avvisato) { avvisato = true; return nota(`${dubbie.length === 1 ? "Una carta è" : dubbie.length + " carte sono"} da controllare. Premi di nuovo per ${dubbie.length === 1 ? "lasciarla" : "lasciarle"} fuori dal mazzo.`) }
  dubbie.forEach(x => x.off = true);
  const r = await api("/api/import", { text: $("txt").value }), ids = trovate.filter(x => !x.off).map(x => x.id); await impara([...ids, ...r.main, ...r.extra]);
  const main = [...r.main, ...ids.filter(i => !C[i].extra)], extra = [...r.extra, ...ids.filter(i => C[i].extra)];
  if (!main.length && !extra.length) return nota(r.missing.length ? "Non trovate: " + r.missing.join(", ") : "Aggiungi prima un’immagine, un file o un elenco.");
  const nuove = trovate.filter(x => x.manuale && !x.off).map(x => ({ id: x.id, v: [...x.impronta] }));
  if (nuove.length) { await api("/api/learn", { items: nuove }); if (archivio) archivio.apprese.push(...nuove) }
  stato.deck = { name: titolo || "Mazzo importato", main, extra, weights: {} }; $("dname").value = stato.deck.name; stato.hand = []; disegna();
  if (r.missing.length) { $("txt").value = r.missing.join("\n"); trovate = []; revisione(); nota("Mazzo importato, ma queste righe non le ho trovate: correggile e aggiungile da Modifica.") } else $("dlg").close();
  di(`Importate ${main.length} carte e ${extra.length} di Extra Deck. Premi Salva per tenerle.`);
};
addEventListener("paste", e => {
  const d = e.clipboardData, f = [...d.files]; if (f.length) { e.preventDefault(); return prendi(f) }
  if (/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)) return;
  const t = d.getData("text"); if (t.trim()) { e.preventDefault(); apriImporta(); aggiungiTesto(t) }
});
addEventListener("dragover", e => { if ([...e.dataTransfer.types].includes("Files")) { e.preventDefault(); document.body.classList.add("sopra") } });
addEventListener("dragleave", e => { if (!e.relatedTarget) document.body.classList.remove("sopra") });
addEventListener("drop", e => { e.preventDefault(); document.body.classList.remove("sopra"); prendi([...e.dataTransfer.files]) });
