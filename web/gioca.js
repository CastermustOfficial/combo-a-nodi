/* La modalità Gioca: il Terreno, la mano e ogni scelta in mano a una persona. Accanto cresce il nastro della linea giocata, davanti a quello del programma. */
import { $, C, api, bottoneCarta, breve, calcola, esc, img, impara, memoria, nome, num, spiega, stato } from "/comune.js";
import { esiste, scelto, t } from "/lingua.js";
import { disegna as disegnaMazzo } from "/mazzo.js";
import { aggiungi, area, firmaMano, ottiene, trova, verbo } from "/grafo.js";

let g = null, prese = [], pila = null, occupato = false, seme = 7;      // g: ultimo Terreno ricevuto; prese: carte scelte finora; pila: quale mucchio è aperto

$("gioca").innerHTML = `
  <div id="gara"><svg id="nastrini" aria-hidden="true"></svg><p id="punteggio" role="status"></p></div>
  <div id="campo"><div id="avversario" hidden></div><div id="zone"></div><div id="scelta" hidden></div></div>
  <aside id="registro" data-t-aria="tue_mosse"><h2 data-t="tue_mosse"></h2><ol id="mosse"></ol></aside>
  <div id="domanda" role="status"></div>
  <div id="manogioco" data-t-aria="tua_mano"></div>
  <div id="comandigioco">
    <div class="azioni"><button id="indietro" data-t="indietro"></button><button id="dacapo" data-t="ricomincia"></button></div><button id="consiglio" data-t="che_farebbe"></button>
    <label><span data-t="handtrap_avversarie"></span><select id="chiede"><option value="" data-t="non_rispondono"></option><option value="1" data-t="decido_io"></option></select></label>
    <label><span data-t="finestre"></span><select id="finestre"><option value="1" data-t="finestre_utili"></option><option value="" data-t="finestre_tutte"></option></select></label>
    <div class="azioni"><button id="altramano" class="lieve" data-t="altra_mano"></button><button id="rimescola" class="lieve" data-t="rimescola"></button></div>
  </div>
  <div id="nientemano" hidden><strong data-t="quale_mano"></strong><p data-t="quale_mano_testo"></p><div id="manoscelta"></div><div class="azioni"><button id="pescagioca" class="forte" data-t="pesca_cinque"></button><button id="iniziagioco" data-t="gioca_mano"></button></div></div>
  <div id="menu" hidden role="menu"></div>`;
const LARGO = 640;

/* ---------- dialogo col programma ---------- */
const corpo = path => ({ hand: g.mano, main: stato.deck.main, extra: stato.deck.extra, weights: stato.deck.weights, usage: stato.attese, seed: seme, path, ask: !!$("chiede").value, auto: !!$("finestre").value, depth: "rapida" });
async function vaiA(path) {
  if (occupato) return; occupato = true; chiudi();
  try {
    const r = await api("/api/table", corpo(path)); const codici = s => [...s.m, ...s.s].flatMap(x => [x.code, ...(x.mat || [])]).concat(s.gy, s.ban, s.hand, s.extra || [], s.deck || []);
    await impara([...codici(r.io), ...codici(r.lui), ...r.steps.flatMap(s => [s.code, ...s.res.map(x => x[1]), ...(s.hit ? [s.hit] : [])]), ...(r.pending ? r.pending.opts.map(o => o.code) : [])].filter(Boolean));
    g = { ...r, mano: g.mano, per: g.per }; prese = []; disegna();
  } catch (e) { chiedi(`<span>${esc(spiega(e))}</span>`) }
  occupato = false;
}
const scegli = i => vaiA([...g.path, i]);
export function inizia() {
  if (!stato.hand.length) { g = null; return disegna() }
  g = { mano: stato.hand.slice(), per: firmaMano(), path: [] }; vaiA([]);
  if (!stato.res || stato.res.per !== g.per) trova();      // il programma cerca la sua linea mentre giochi
}

/* ---------- Terreno ---------- */
const giocabili = (loc, code, seq) => !g.pending || !["idle", "chain"].includes(g.pending.kind) ? [] : g.pending.opts.map((o, i) => ({ ...o, i })).filter(o => o.loc === loc && o.code === code && (seq === undefined || o.seq === seq));
function posto(x, loc, nomeZona) {
  if (!x) return `<div class="zona" data-zona="${nomeZona}"></div>`;
  const difesa = x.pos & 12, coperta = x.pos & 10, si = giocabili(loc, x.code, x.seq).length;
  return `<div class="zona piena" data-zona="${nomeZona}"><button class="nuda ${difesa && loc === 4 ? "difesa" : ""} ${coperta ? "coperta" : ""} ${si ? "si" : ""}" data-loc="${loc}" data-code="${x.code}" data-seq="${x.seq}" title="${esc(nome(x.code))}">${img(x.code)}</button>${loc === 4 && !coperta ? `<span class="forza">${x.atk}${C[x.code] && C[x.code].type & 0x4000000 ? "" : " / " + x.def}</span>` : ""}${x.mat && x.mat.length ? `<span class="materiali">${t("materiali", x.mat.length)}</span>` : ""}</div>`;
}
function mucchio(loc, carte, titolo) {
  const si = g.pending && ["idle", "chain"].includes(g.pending.kind) && g.pending.opts.some(o => o.loc === loc), cima = carte[carte.length - 1];
  if (!carte.length) return `<div class="zona pila vuota"><span class="forza">${titolo}</span></div>`;
  return `<div class="zona pila"><button class="nuda ${si ? "si" : ""}" data-pila="${loc}" aria-label="${t("pila", titolo, carte.length)}">${loc === 16 || loc === 32 ? img(cima) : `<span class="dorso"></span>`}</button><span class="forza">${titolo} ${carte.length}</span></div>`;
}
function disegna() {
  document.body.classList.toggle("tavolo", !!g && !$("gioca").hidden);
  const vuoto = !g || !g.io; $("nientemano").hidden = !!g; for (const n of ["gara", "campo", "registro", "domanda", "manogioco", "comandigioco"]) $(n).hidden = !g;
  const mano = !!stato.hand.length; $("iniziagioco").hidden = !mano; $("iniziagioco").classList.toggle("forte", mano); $("pescagioca").classList.toggle("forte", !mano); $("manoscelta").innerHTML = g ? "" : stato.hand.map((c, i) => `<button class="nuda" data-leva="${i}" title="${esc(t("rimetti", nome(c)))}">${img(c)}</button>`).join(""); if (vuoto) return;
  const { io, lui } = g, m = q => io.m.find(x => x.seq === q), s = q => io.s.find(x => x.seq === q);
  $("zone").innerHTML = [
    "<i></i><i></i>", posto(m(5), 4, t("z_extra")), "<i></i>", posto(m(6), 4, t("z_extra")), "<i></i>", mucchio(32, io.ban, t("z_bandite")),
    posto(s(5), 8, t("z_terreno")), ...[0, 1, 2, 3, 4].map(q => posto(m(q), 4, t("z_mostro"))), mucchio(16, io.gy, t("z_cimitero")),
    mucchio(64, io.extra, "Extra Deck"), ...[0, 1, 2, 3, 4].map(q => posto(s(q), 8, t("z_magia"))), mucchio(1, io.deck, "Deck")].join("");
  const suo = [...lui.m, ...lui.s]; $("avversario").hidden = !suo.length; $("avversario").innerHTML = suo.length ? `<span>${t("campo_avversario")}</span>${suo.map(x => bottoneCarta(x.code)).join("")}` : "";
  const n = io.hand.length, contate = {};
  $("manogioco").innerHTML = io.hand.map((c, i) => { const x = i - (n - 1) / 2, k = contate[c] = (contate[c] ?? -1) + 1, si = giocabili(2, c).length; return `<button class="nuda ${si ? "si" : ""}" data-loc="2" data-code="${c}" data-copia="${k}" style="--a:${x * 3}deg;--y:${Math.abs(x) * 2}px" title="${esc(nome(c))}">${img(c)}</button>` }).join("");
  $("mosse").innerHTML = g.steps.map(x => `<li><button data-torna="${x.n}" title="${t("torna_prima")}">${img(x.code)}<span><small>${verbo(x)}</small>${esc(nome(x.code))}${x.hit ? `<em>${esc(t("risponde", breve(x.hit)))}</em>` : ""}</span><b>${num(x.v)}</b></button></li>`).join("");
  $("mosse").lastElementChild?.scrollIntoView({ block: "nearest" }); $("indietro").disabled = $("dacapo").disabled = !g.path.length; $("consiglio").disabled = g.done;
  domanda(); gara();
}

/* ---------- la prossima scelta ---------- */
const chiedi = h => $("domanda").innerHTML = h;
const tasto = (o, i, testo, classe = "", titolo = "") => `<button class="${classe}" data-o="${i}" title="${titolo}">${testo}</button>`;
function domanda() {
  const p = g.pending; $("scelta").hidden = true;
  if (!p) return chiedi(`<strong>${t("turno_finito", num(g.v))}</strong><button class="forte" id="provala">${t("provala")}</button>`), $("provala").onclick = giudica;
  const o = p.opts, dopo = p.chain ? esc(nome(p.chain)) : "";
  if (p.kind === "idle") return chiedi(`<span>${t("scegli_dorata", t("n_fase_" + g.phase))}</span>${tasto(0, o.length - 1, t("fine_turno"), "forte", t("fine_turno_aiuto"))}`);
  if (p.kind === "yn") return chiedi(`${o[0].code ? img(o[0].code) : ""}<strong>${scelto(o[0].text) ? esc(scelto(o[0].text)) : esc(t("usare_effetto", nome(o[0].code)))}</strong>${tasto(0, 0, t("si"), "forte")}${tasto(0, 1, t("no"))}`);
  if (p.kind === "option") return chiedi(`<strong>${t("q_" + o[0].t)}</strong>${distinti(o.map(x => opzione(x))).map((x, i) => tasto(o[i], i, esc(x || t("scelta_n", i + 1)))).join("")}`);
  if (p.kind === "chain") return chiedi(`<strong>${p.mine ? t("quale_attivare") : t("vuoi_rispondere", dopo)}</strong>${o.map((x, i) => x.t === "pass" ? tasto(x, i, t(p.mine ? "nessuno" : "passa"), "forte") : tasto(x, i, `${img(x.code)}${esc(nome(x.code))}`, "conimg")).join("")}`);
  if (p.kind === "opp") return chiedi(`<strong class="colpita">${t("avversario_risponde", dopo)}</strong>${o.map((x, i) => x.t === "pass" ? tasto(x, i, t("non_risponde"), "forte") : tasto(x, i, `${img(x.code)}${esc(breve(x.code))}`, "conimg")).join("")}`);
  const uno = p.kind === "unselect" || p.max === 1, visti = new Set;
  chiedi(`<strong>${t("scegli", esiste("s_" + p.hint) ? t("s_" + p.hint) : "")}</strong><span>${p.kind === "unselect" ? "" : p.min === p.max ? (p.min > 1 ? t("n_carte", p.min) : "") : t("da_a", p.min, p.max)}</span>${uno ? "" : `<button class="forte" id="conferma">${t("conferma")}</button>`}${o.map((x, i) => x.t === "finish" ? tasto(x, i, t("basta")) : x.t === "back" ? tasto(x, i, t("torna_indietro")) : "").join("")}${p.kind === "pick" && !p.min && uno ? `<button id="nessuna">${t("nessuna")}</button>` : ""}`);
  $("scelta").hidden = false;
  $("scelta").innerHTML = o.map((x, i) => {
    if (!x.code) return ""; const k = x.code + "_" + x.loc; if (uno && visti.has(k) && x.loc !== 4) return ""; visti.add(k);
    return `<button class="nuda" data-p="${i}" aria-pressed="false">${img(x.code)}<span>${esc(nome(x.code))}<small>${x.con ? t("dell_avversario") : esiste("m_" + x.loc) ? t("m_" + x.loc) : ""}</small></span></button>`;
  }).join("");
  if ($("conferma")) { $("conferma").onclick = () => scegli(prese.slice()); $("conferma").disabled = p.min > 0 }
  if ($("nessuna")) $("nessuna").onclick = () => scegli([]);
}
$("domanda").onclick = e => { const b = e.target.closest("[data-o]"); if (b) scegli(+b.dataset.o) };
$("scelta").onclick = e => {
  const b = e.target.closest("[data-p]"); if (!b) return; const i = +b.dataset.p, p = g.pending;
  if (p.kind === "unselect") return scegli(i); if (p.max === 1) return scegli([i]);
  prese = prese.includes(i) ? prese.filter(x => x !== i) : prese.length < p.max ? [...prese, i] : prese;
  $("scelta").querySelectorAll("[data-p]").forEach(x => x.setAttribute("aria-pressed", prese.includes(+x.dataset.p))); $("conferma").disabled = prese.length < p.min;
};

/* ---------- azioni su una carta ---------- */
const chiudi = () => { $("menu").hidden = true; if (pila) { pila = null; $("scelta").hidden = true } };
/* Due scelte con la stessa scritta si numerano, così non si confondono. */
const distinti = l => l.map((x, i) => x && l.filter(y => y === x).length > 1 ? `${x} (${l.slice(0, i + 1).filter(y => y === x).length})` : x);
const opzione = x => x.t === "pos" ? t("pos_" + x.n) : x.t === "race" ? t("tipi")[x.n] : x.t === "attr" ? t("attributi")[x.n] : x.t === "num" ? String(x.n) : scelto(x.text);
function apriMenu(b, loc, code, seq) {
  const azioni = giocabili(loc, code, seq), copie = loc === 2 ? [...new Map(azioni.map(o => [o.t + (o.text || ["", ""])[1], o])).values()] : azioni, scritte = distinti(copie.map(o => esiste("fa_" + o.t) ? t("fa_" + o.t) : scelto(o.text) ? t("attiva_x", scelto(o.text)) : t("attiva")));
  $("menu").innerHTML = `<strong>${esc(nome(code))}</strong>${copie.map((o, i) => `<button role="menuitem" data-o="${o.i}">${esc(scritte[i])}</button>`).join("")}<button role="menuitem" class="lieve" data-info="${code}">${t("leggi_carta")}</button>`;
  $("menu").hidden = false; const r = b.getBoundingClientRect(), q = $("menu").getBoundingClientRect(), a = $("gioca").getBoundingClientRect();
  $("menu").style.left = Math.max(8, Math.min(r.left + r.width / 2 - q.width / 2, innerWidth - q.width - 8)) - a.left + "px"; $("menu").style.top = Math.max(8, r.top - q.height - 8 < a.top ? r.bottom + 8 : r.top - q.height - 8) - a.top + "px"; $("menu").querySelector("button").focus();
}
$("menu").onclick = e => { const b = e.target.closest("[data-o]"); if (b) scegli(+b.dataset.o); else if (e.target.closest("[data-info]")) $("menu").hidden = true };
function apriPila(loc) {
  if (pila === loc) return chiudi(); if (g.pending && ["pick", "unselect"].includes(g.pending.kind)) return;
  pila = loc; const { io } = g, carte = { 1: io.deck, 16: io.gy, 32: io.ban, 64: io.extra }[loc]; $("menu").hidden = true; $("scelta").hidden = false;
  $("scelta").innerHTML = carte.map(c => `<button class="nuda ${giocabili(loc, c).length ? "si" : ""}" data-loc="${loc}" data-code="${c}">${img(c)}<span>${esc(nome(c))}</span></button>`).join("");
}
$("gioca").addEventListener("click", e => {
  const b = e.target.closest("[data-loc]"), q = e.target.closest("[data-pila]"), r = e.target.closest("[data-torna]");
  if (q) return apriPila(+q.dataset.pila); if (r) return vaiA(g.path.slice(0, primaDi(+r.dataset.torna)));
  if (b) { const loc = +b.dataset.loc; return apriMenu(b, loc, +b.dataset.code, loc === 4 || loc === 8 ? +b.dataset.seq : undefined) }
  if (!e.target.closest("#menu, #scelta, #domanda")) chiudi();
});
addEventListener("keydown", e => { if (e.key === "Escape" && !$("gioca").hidden) chiudi(); if (e.key === "z" && (e.ctrlKey || e.metaKey) && !$("gioca").hidden && g) { e.preventDefault(); $("indietro").click() } });

/* ---------- tornare indietro ---------- */
/* L'inizio della mossa n: l'ultima scelta di Main Phase fatta prima che partisse. */
const primaDi = n => g.marks.filter(([, passi]) => passi <= n).map(([k]) => k).pop() ?? 0;
$("indietro").onclick = () => { if (g) vaiA(g.path.slice(0, g.marks.filter(([k]) => k < g.path.length).map(([k]) => k).pop() ?? 0)) };
$("dacapo").onclick = () => vaiA([]);
$("chiede").onchange = () => { memoria.scrivi("chiede", $("chiede").value); if (g) vaiA([]) };      // le risposte dell'avversario fanno parte della partita: si riparte
$("finestre").onchange = () => { memoria.scrivi("finestre", $("finestre").value); if (g) vaiA(g.path) };
$("rimescola").onclick = () => { seme = 7 + Math.floor(Math.random() * 1e6); vaiA([]) };
$("altramano").onclick = () => { stato.hand = []; g = null; seme = 7; disegnaMazzo(); disegna() };
$("pescagioca").onclick = () => { $("rnd").click(); seme = 7; inizia() }; $("iniziagioco").onclick = () => { seme = 7; inizia() };
$("manoscelta").onclick = e => { const b = e.target.closest("[data-leva]"); if (b) { stato.hand.splice(+b.dataset.leva, 1); disegnaMazzo() } };
$("chiede").value = memoria.leggi("chiede") || ""; $("finestre").value = memoria.leggi("finestre") ?? "1";

/* ---------- il confronto col programma ---------- */
function gara() {
  const L = stato.res && stato.res.per === g.per ? stato.res.lines.find(l => !l.mia) : null, mia = [g.start, ...g.steps.map(s => s.v), g.v], sua = L ? [L.start, ...L.steps.map(s => s.v), L.v] : [];
  const alto = Math.max(12, ...mia, ...sua), n = Math.max(mia.length, sua.length, 8), W = LARGO, punti = v => v.map((x, i) => [i / (n - 1) * W, 24, Math.max(3, Math.max(0, x) / alto * 46)]);
  $("nastrini").setAttribute("viewBox", `0 0 ${W} 48`); $("nastrini").innerHTML = (sua.length ? `<path d="${area(punti(sua))}" fill="var(--lapis-chiaro)"/>` : "") + (mia.length > 1 ? `<path d="${area(punti(mia))}" fill="var(--lapis)"/>` : "");
  $("punteggio").innerHTML = `${t("tu")} <strong>${num(g.v)}</strong><span>${L ? t("arriva", num(L.chance ? L.chance.mean : L.v), !!L.chance) : t("sta_cercando")}</span>`;
}
document.addEventListener("linee", () => { if (g && g.io && !$("gioca").hidden) gara() });
$("consiglio").onclick = async () => {
  const fatte = g.steps.length, qui = g.path; $("consiglio").disabled = true; chiedi(`<span>${t("cerco_qui")}</span>`);
  try {
    const r = await calcola("/api/advice", corpo(qui), () => {}); if (!r || g.path !== qui) return; const x = r.line && r.line.steps[fatte]; domanda();
    $("domanda").insertAdjacentHTML("afterbegin", x ? `<span class="aiuto">${img(x.code)}<span>${t("consiglio", num(r.line.v), verbo(x).replace(/^./, l => l.toLowerCase()), esc(nome(x.code)))}</span></span>` : `<span class="aiuto">${t("consiglio_fine", num(r.line ? r.line.v : g.v))}</span>`);
  } catch (e) { chiedi(`<span>${esc(spiega(e))}</span>`) }
  $("consiglio").disabled = false;
};
async function giudica() {
  chiedi(`<span>${t("provo_handtrap")}</span>`);
  try { const r = await calcola("/api/judge", corpo(g.path), p => p.steps && chiedi(`<span>${t("provo_handtrap", p.step, p.steps)}</span>`)); if (!r) return; document.dispatchEvent(new CustomEvent("vai", { detail: "linee" })); aggiungi(r.line); domanda() } catch (e) { chiedi(`<span>${esc(spiega(e))}</span>`) }
}
$("giocala").onclick = () => { seme = 7; document.dispatchEvent(new CustomEvent("vai", { detail: "gioca" })); if (!g || g.per !== firmaMano()) inizia() };
document.addEventListener("vista", e => { if (e.detail === "gioca" && (!g || g.per !== firmaMano()) && stato.hand.length) inizia(); else if (e.detail === "gioca") disegna(); else document.body.classList.remove("tavolo") });
document.addEventListener("mazzo", () => { if (!g) disegna() });
document.addEventListener("lingua", () => { if (g && g.io) { chiudi(); $("menu").innerHTML = $("scelta").innerHTML = ""; disegna() } });
