/* Il mazzo, la mano, i dettagli di una carta e l'importazione da immagine, file o elenco. */
import { $, C, api, conta, di, errata, esc, img, impara, memoria, nome, spiega, stato } from "/comune.js";
import { lingua, scelto, scrivi, t } from "/lingua.js";

let modifica = false;
const copie = (a, c) => a.filter(x => x === c).length;

export function disegna() {
  const { deck, hand } = stato;
  const griglia = (a, extra) => `<div class="griglia">${conta(a).map(([c, n]) => {
    const resto = n - (extra ? 0 : copie(hand, c));
    return `<div class="pezzo ${resto < 1 ? "vuoto" : ""}"><button class="nuda" data-c="${c}" data-x="${extra ? 1 : ""}" title="${esc(nome(c))}">${img(c)}</button><b>${resto}</b><button class="via" data-via="${c}" data-x="${extra ? 1 : ""}" aria-label="${esc(t("togli_copia", nome(c)))}">−</button></div>`;
  }).join("")}</div>`;
  $("deck").innerHTML = `<h2>Main Deck <span>${t("n_carte", deck.main.length)}</span></h2>${griglia(deck.main, false)}<h2>Extra Deck <span>${t("n_carte", deck.extra.length)}</span></h2>${griglia(deck.extra, true)}`;
  $("deck").classList.toggle("modifica", modifica); $("edit").textContent = t(modifica ? "fine" : "modifica");
  const posti = Math.max(5, hand.length);
  $("hand").innerHTML = Array.from({ length: posti }, (_, i) => {
    const x = i - (posti - 1) / 2, stile = `style="--a:${x * 4}deg;--y:${Math.abs(x) * 2}px"`;
    return hand[i] ? `<button class="nuda" data-i="${i}" ${stile} title="${esc(t("rimetti", nome(hand[i])))}">${img(hand[i])}</button>` : `<span ${stile}></span>`;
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
  if (hand.length >= 6) return di(() => t("mano_piena"));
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
export const nomeMazzo = n => n === "Esempio EROE" ? t("mazzo_esempio") : n;
const voci = l => l.map(n => `<option value="${esc(n)}">${esc(nomeMazzo(n))}</option>`).join("");
export async function elenco(quale) {
  const l = await api("/api/decks"); $("decks").innerHTML = voci(l);
  if (!l.length) return disegna();
  const ultimo = memoria.leggi("mazzo"); $("decks").value = l.includes(quale) ? quale : l.includes(ultimo) ? ultimo : l[0]; await apri($("decks").value);
}
$("decks").onchange = e => apri(e.target.value);
$("edit").onclick = () => { modifica = !modifica; $("edit").setAttribute("aria-pressed", modifica); $("editbox").hidden = !modifica; disegna() };
$("save").onclick = async () => { const mano = stato.hand, r = await api("/api/save", { ...stato.deck, name: $("dname").value || stato.deck.name || t("mazzo_senza_nome") }); await elenco(r.name); stato.hand = mano; disegna(); di(() => t("mazzo_salvato")) };
let attesa;
$("q").oninput = e => { clearTimeout(attesa); attesa = setTimeout(async () => { const l = await cerca(e.target.value); $("found").innerHTML = l.slice(0, 8).map(c => `<button data-add="${c.id}">${img(c.id)}${esc(nome(c.id))}</button>`).join("") }, 220) };
export async function cerca(q) { const l = await api(`/api/cards?l=${lingua}&q=${encodeURIComponent(q)}`); l.forEach(c => C[c.id] = c); return l }
$("found").onclick = e => { const b = e.target.closest("[data-add]"); if (!b) return; const c = +b.dataset.add, a = C[c].extra ? stato.deck.extra : stato.deck.main; if (copie(a, c) < 3) a.push(c); else di(() => t("tre_copie")); disegna() };

/* ---------- dettagli di una carta ---------- */
let aperta = 0;
export async function dettagli(c) {
  await impara([c]); const k = C[c]; if (!k) return; aperta = c;
  const w = stato.deck.weights[c] || k.weight, segno = n => n < 0 ? "?" : n, link = k.type & 0x4000000;
  const dati = k.kind === "mostro" ? t("mostro_dati", link ? "Link-" + k.level : `${t(k.type & 0x800000 ? "rango" : "livello")} ${k.level}`, segno(k.atk), link ? null : segno(k.def)) : t(k.kind);
  $("info").innerHTML = `<button class="chiudi" aria-label="${t("chiudi")}">×</button>${img(c)}<h2>${esc(nome(c))}</h2><p>${dati}</p><p>${esc(scelto(k.testo)).replace(/\n/g, "<br>")}</p>
    <fieldset><legend>${t("valori_titolo")}</legend>${[0, 1, 2, 3, 4].map(i => `<label>${t("v" + i)}<input type="number" step=".5" data-w="${i}" value="${w[i] ?? k.weight[i]}"></label>`).join("")}</fieldset>`;
  $("info").hidden = false; $("info").querySelector(".chiudi").onclick = () => $("info").hidden = true;
  $("info").querySelectorAll("[data-w]").forEach(i => i.onchange = () => { const v = k.weight.map((x, j) => (stato.deck.weights[c] || [])[j] ?? x); v[+i.dataset.w] = +i.value || 0; stato.deck.weights[c] = v });
}
document.addEventListener("click", e => { const b = e.target.closest("[data-info]"); if (b) dettagli(+b.dataset.info) });
addEventListener("keydown", e => { if (e.key === "Escape" && !$("dlg").open) $("info").hidden = true });

/* ---------- importazione: file, trascina, incolla ---------- */
let archivio = null, trovate = [], scelta = -1, titolo = "", avvisato = false;
const nota = f => scrivi($("miss"), f);
function apriImporta() { if ($("dlg").open) return; trovate = []; scelta = -1; titolo = ""; avvisato = false; $("txt").value = ""; nota(() => ""); revisione(); $("dlg").showModal() }
$("imp").onclick = apriImporta; $("dclose").onclick = () => $("dlg").close(); $("pickfile").onclick = () => $("file").click();
$("file").onchange = e => { prendi([...e.target.files]); e.target.value = "" };

async function leggiArchivio() {
  if (archivio) return archivio;
  const r = await fetch("/impronte.bin"); if (!r.ok) throw errata(() => t("e_impronte"));
  const a = Riconosci.leggiArchivio(await r.arrayBuffer()); a.apprese = (await api("/api/learned")).filter(l => l.v.length === a.d); return archivio = a;
}
const aggiungiTesto = x => { $("txt").value += ($("txt").value ? "\n" : "") + x; nota(() => t("elenco_pronto")) };
async function prendi(file) {
  if (!file.length) return;
  apriImporta();
  for (const f of file) try {
    if (f.type.startsWith("image/")) await daImmagine(f); else { const x = await f.text(); if (f.name) titolo = f.name.replace(/\.\w+$/, ""); aggiungiTesto(x) }
  } catch (x) { nota(() => t("file_illeggibile", spiega(x))) }
}
async function daImmagine(f) {
  nota(() => t("cerco_carte"));
  const a = await leggiArchivio(), bm = await createImageBitmap(f), tela = document.createElement("canvas"); tela.width = bm.width; tela.height = bm.height;
  const g = tela.getContext("2d", { willReadFrequently: true }); g.drawImage(bm, 0, 0);
  const im = g.getImageData(0, 0, tela.width, tela.height), riquadri = Riconosci.trovaCarte(im), nuove = [];
  if (!riquadri.length) return nota(() => t("nessuna_carta"));
  for (const [i, b] of riquadri.entries()) {
    const r = Riconosci.confronta(im, b, a), c = document.createElement("canvas"); c.width = 124; c.height = 181;
    c.getContext("2d").drawImage(tela, b.x, b.y, b.w, b.h, 0, 0, 124, 181); nuove.push({ ...r, tela: c, id: r.candidati[0].id });
    if (i % 6 === 5) { nota(() => t("riconosco", i + 1, riquadri.length)); await new Promise(q => setTimeout(q)) }
  }
  await impara(nuove.flatMap(x => x.candidati.map(k => k.id))); trovate.push(...nuove); avvisato = false; revisione(); riassunto();
}
function riassunto() {
  const n = trovate.filter(x => !x.off).length, d = trovate.filter(x => !x.off && !x.sicura).length;
  nota(() => n ? t("riconosciute", n, d) : "");
}
function revisione() {
  $("dlg").classList.toggle("larga", trovate.length > 0); $("txt").hidden = trovate.length > 0; $("rev").innerHTML = ""; $("pick").hidden = scelta < 0;
  trovate.map((x, i) => [x, i]).sort((p, q) => p[0].sicura - q[0].sicura || p[1] - q[1]).forEach(([x, i]) => {
    const b = document.createElement("button"); b.className = "q" + (x.sicura ? "" : " dub") + (x.off ? " off" : ""); b.dataset.f = i; b.append(x.tela);
    b.insertAdjacentHTML("beforeend", img(x.id) + `<span>${esc(nome(x.id))}</span>`); $("rev").append(b);
  });
  if (scelta < 0) return;
  const x = trovate[scelta], proposta = c => `<button data-k="${c}">${img(c)}<span>${esc(nome(c))}</span></button>`;
  $("pick").innerHTML = `<span></span><div><h3>${t("quale_carta")}</h3><div class="scelte">${x.candidati.map(k => proposta(k.id)).join("")}</div><div class="azioni"><input id="pq" aria-label="${t("cerca_nome")}" placeholder="${t("cerca_nome")}"><button id="poff">${t(x.off ? "rimettila" : "non_carta")}</button></div><div class="scelte" id="pf"></div></div>`;
  const grande = document.createElement("canvas"); grande.width = x.tela.width; grande.height = x.tela.height; grande.getContext("2d").drawImage(x.tela, 0, 0); $("pick").firstChild.replaceWith(grande);
  $("poff").onclick = () => { x.off = !x.off; scelta = -1; revisione(); riassunto() };
  let fra; $("pq").oninput = e => { clearTimeout(fra); fra = setTimeout(async () => { const l = await cerca(e.target.value); if ($("pf")) $("pf").innerHTML = l.slice(0, 10).map(c => proposta(c.id)).join("") }, 220) };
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
  if (dubbie.length && !avvisato) { avvisato = true; return nota(() => t("da_controllare", dubbie.length)) }
  dubbie.forEach(x => x.off = true);
  const r = await api("/api/import", { text: $("txt").value }), ids = trovate.filter(x => !x.off).map(x => x.id); await impara([...ids, ...r.main, ...r.extra]);
  const main = [...r.main, ...ids.filter(i => !C[i].extra)], extra = [...r.extra, ...ids.filter(i => C[i].extra)];
  if (!main.length && !extra.length) return nota(() => r.missing.length ? t("non_trovate", r.missing.join(", ")) : t("niente_da_importare"));
  const nuove = trovate.filter(x => x.manuale && !x.off).map(x => ({ id: x.id, v: [...x.impronta] }));
  if (nuove.length) { await api("/api/learn", { items: nuove }); if (archivio) archivio.apprese.push(...nuove) }
  stato.deck = { name: titolo || t("mazzo_importato"), main, extra, weights: {} }; $("dname").value = stato.deck.name; stato.hand = []; disegna();
  if (r.missing.length) { $("txt").value = r.missing.join("\n"); trovate = []; revisione(); nota(() => t("righe_mancanti")) } else $("dlg").close();
  di(() => t("importate", main.length, extra.length));
};
addEventListener("paste", e => {
  const d = e.clipboardData, f = [...d.files]; if (f.length) { e.preventDefault(); return prendi(f) }
  if (/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)) return;
  const x = d.getData("text"); if (x.trim()) { e.preventDefault(); apriImporta(); aggiungiTesto(x) }
});
addEventListener("dragover", e => { if ([...e.dataTransfer.types].includes("Files")) { e.preventDefault(); document.body.classList.add("sopra") } });
addEventListener("dragleave", e => { if (!e.relatedTarget) document.body.classList.remove("sopra") });
addEventListener("drop", e => { e.preventDefault(); document.body.classList.remove("sopra"); prendi([...e.dataTransfer.files]) });

/* ---------- cambio di lingua ---------- */
document.addEventListener("lingua", () => {
  for (const o of $("decks").options) o.textContent = nomeMazzo(o.value);
  disegna(); $("found").innerHTML = ""; if ($("dlg").open) revisione(); if (!$("info").hidden && aperta) dettagli(aperta);
});
