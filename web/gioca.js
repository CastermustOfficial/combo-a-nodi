/* La modalità Gioca: il Terreno, la mano e ogni scelta in mano a una persona. Accanto cresce il nastro della linea giocata, davanti a quello del programma. */
import { $, C, api, bottoneCarta, breve, calcola, esc, img, impara, memoria, nome, num, stato } from "/comune.js";
import { disegna as disegnaMazzo } from "/mazzo.js";
import { aggiungi, area, firmaMano, ottiene, trova, verbo } from "/grafo.js";

let g = null, prese = [], pila = null, occupato = false, seme = 7;      // g: ultimo Terreno ricevuto; prese: carte scelte finora; pila: quale mucchio è aperto
const MUCCHI = { 1: "Deck", 2: "mano", 4: "Terreno", 8: "Magie e Trappole", 16: "Cimitero", 32: "bandite", 64: "Extra Deck", 128: "materiali" };
const FA = { ns: "Evoca Normalmente", ss: "Evoca Specialmente", sset: "Posiziona", mset: "Posiziona coperto", repos: "Cambia posizione" };

$("gioca").innerHTML = `
  <div id="gara"><svg id="nastrini" aria-hidden="true"></svg><p id="punteggio" role="status"></p></div>
  <div id="campo"><div id="avversario" hidden></div><div id="zone"></div><div id="scelta" hidden></div></div>
  <aside id="registro" aria-label="Le tue mosse"><h2>Le tue mosse</h2><ol id="mosse"></ol></aside>
  <div id="domanda" role="status"></div>
  <div id="manogioco" aria-label="La tua mano"></div>
  <div id="comandigioco">
    <div class="azioni"><button id="indietro">Annulla</button><button id="dacapo">Ricomincia</button></div><button id="consiglio">Che cosa farebbe il programma?</button>
    <label>Handtrap avversarie<select id="chiede"><option value="">Non rispondono</option><option value="1">Decido io</option></select></label>
    <label>Finestre di risposta<select id="finestre"><option value="1">Solo quelle utili</option><option value="">Tutte, anche in Draw Phase</option></select></label>
    <div class="azioni"><button id="altramano" class="lieve">Altra mano</button><button id="rimescola" class="lieve">Rimescola il mazzo</button></div>
  </div>
  <div id="nientemano" hidden><strong>Con quale mano vuoi giocare?</strong><p>Clicca le carte del mazzo a sinistra, oppure pescane cinque a caso.</p><div id="manoscelta"></div><div class="azioni"><button id="pescagioca" class="forte">Pesca cinque carte</button><button id="iniziagioco">Gioca questa mano</button></div></div>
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
  } catch (e) { chiedi(`<span>${esc(e.message)}</span>`) }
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
  return `<div class="zona piena" data-zona="${nomeZona}"><button class="nuda ${difesa && loc === 4 ? "difesa" : ""} ${coperta ? "coperta" : ""} ${si ? "si" : ""}" data-loc="${loc}" data-code="${x.code}" data-seq="${x.seq}" title="${esc(nome(x.code))}">${img(x.code)}</button>${loc === 4 && !coperta ? `<span class="forza">${x.atk}${C[x.code] && C[x.code].type & 0x4000000 ? "" : " / " + x.def}</span>` : ""}${x.mat && x.mat.length ? `<span class="materiali">${x.mat.length} mat.</span>` : ""}</div>`;
}
function mucchio(loc, carte, titolo) {
  const si = g.pending && ["idle", "chain"].includes(g.pending.kind) && g.pending.opts.some(o => o.loc === loc), cima = carte[carte.length - 1];
  if (!carte.length) return `<div class="zona pila vuota"><span class="forza">${titolo}</span></div>`;
  return `<div class="zona pila"><button class="nuda ${si ? "si" : ""}" data-pila="${loc}" aria-label="${titolo}, ${carte.length} carte">${loc === 16 || loc === 32 ? img(cima) : `<span class="dorso"></span>`}</button><span class="forza">${titolo} ${carte.length}</span></div>`;
}
function disegna() {
  document.body.classList.toggle("tavolo", !!g && !$("gioca").hidden);
  const vuoto = !g || !g.io; $("nientemano").hidden = !!g; for (const n of ["gara", "campo", "registro", "domanda", "manogioco", "comandigioco"]) $(n).hidden = !g;
  const mano = !!stato.hand.length; $("iniziagioco").hidden = !mano; $("iniziagioco").classList.toggle("forte", mano); $("pescagioca").classList.toggle("forte", !mano); $("manoscelta").innerHTML = g ? "" : stato.hand.map((c, i) => `<button class="nuda" data-leva="${i}" title="Rimetti ${esc(nome(c))} nel mazzo">${img(c)}</button>`).join(""); if (vuoto) return;
  const { io, lui } = g, m = q => io.m.find(x => x.seq === q), s = q => io.s.find(x => x.seq === q);
  $("zone").innerHTML = [
    "<i></i><i></i>", posto(m(5), 4, "Mostro Extra"), "<i></i>", posto(m(6), 4, "Mostro Extra"), "<i></i>", mucchio(32, io.ban, "Bandite"),
    posto(s(5), 8, "Terreno"), ...[0, 1, 2, 3, 4].map(q => posto(m(q), 4, "Mostro")), mucchio(16, io.gy, "Cimitero"),
    mucchio(64, io.extra, "Extra Deck"), ...[0, 1, 2, 3, 4].map(q => posto(s(q), 8, "Magia o Trappola")), mucchio(1, io.deck, "Deck")].join("");
  const suo = [...lui.m, ...lui.s]; $("avversario").hidden = !suo.length; $("avversario").innerHTML = suo.length ? `<span>Campo dell’avversario</span>${suo.map(x => bottoneCarta(x.code)).join("")}` : "";
  const n = io.hand.length, contate = {};
  $("manogioco").innerHTML = io.hand.map((c, i) => { const t = i - (n - 1) / 2, k = contate[c] = (contate[c] ?? -1) + 1, si = giocabili(2, c).length; return `<button class="nuda ${si ? "si" : ""}" data-loc="2" data-code="${c}" data-copia="${k}" style="--a:${t * 3}deg;--y:${Math.abs(t) * 2}px" title="${esc(nome(c))}">${img(c)}</button>` }).join("");
  $("mosse").innerHTML = g.steps.map(x => `<li><button data-torna="${x.n}" title="Torna a prima di questa mossa">${img(x.code)}<span><small>${verbo(x)}</small>${esc(nome(x.code))}${x.hit ? `<em>${esc(breve(x.hit))} risponde</em>` : ""}</span><b>${num(x.v)}</b></button></li>`).join("");
  $("mosse").lastElementChild?.scrollIntoView({ block: "nearest" }); $("indietro").disabled = $("dacapo").disabled = !g.path.length; $("consiglio").disabled = g.done;
  domanda(); gara();
}

/* ---------- la prossima scelta ---------- */
const chiedi = h => $("domanda").innerHTML = h;
const tasto = (o, i, testo, classe = "", titolo = "") => `<button class="${classe}" data-o="${i}" title="${titolo}">${testo}</button>`;
function domanda() {
  const p = g.pending; $("scelta").hidden = true;
  if (!p) return chiedi(`<strong>Turno finito: il campo vale ${num(g.v)}.</strong><button class="forte" id="provala">Provala contro le handtrap</button>`), $("provala").onclick = giudica;
  const o = p.opts, dopo = p.chain ? ` a ${esc(nome(p.chain))}` : "";
  if (p.kind === "idle") return chiedi(`<span>${g.phase}. Scegli una carta con il bordo dorato.</span>${tasto(0, o.length - 1, "Fine turno", "forte", "Posiziona le Trappole e le Magie Rapide rimaste in mano, poi passa")}`);
  if (p.kind === "yn") return chiedi(`${o[0].code ? img(o[0].code) : ""}<strong>${o[0].text ? esc(o[0].text) : `Vuoi usare l’effetto di ${esc(nome(o[0].code))}?`}</strong>${tasto(0, 0, "Sì", "forte")}${tasto(0, 1, "No")}`);
  if (p.kind === "option") return chiedi(`<strong>${{ pos: "In quale posizione?", race: "Quale Tipo di mostro?", attr: "Quale Attributo?", num: "Quale numero?" }[o[0].t] || "Quale effetto?"}</strong>${o.map((x, i) => tasto(x, i, esc(x.text || "Scelta " + (i + 1)))).join("")}`);
  if (p.kind === "chain") return chiedi(`<strong>${p.mine ? "Quale effetto vuoi attivare?" : `Vuoi rispondere${dopo}?`}</strong>${o.map((x, i) => x.t === "pass" ? tasto(x, i, p.mine ? "Nessuno" : "Passa", "forte") : tasto(x, i, `${img(x.code)}${esc(nome(x.code))}`, "conimg")).join("")}`);
  if (p.kind === "opp") return chiedi(`<strong class="colpita">L’avversario può rispondere${dopo}</strong>${o.map((x, i) => x.t === "pass" ? tasto(x, i, "Non risponde", "forte") : tasto(x, i, `${img(x.code)}${esc(breve(x.code))}`, "conimg")).join("")}`);
  const uno = p.kind === "unselect" || p.max === 1, visti = new Set;
  chiedi(`<strong>Scegli ${p.title || "una carta"}</strong><span>${p.kind === "unselect" ? "" : p.min === p.max ? (p.min > 1 ? `${p.min} carte` : "") : `da ${p.min} a ${p.max} carte`}</span>${uno ? "" : `<button class="forte" id="conferma">Conferma</button>`}${o.map((x, i) => x.t === "finish" ? tasto(x, i, "Basta così") : x.t === "back" ? tasto(x, i, "Torna indietro") : "").join("")}${p.kind === "pick" && !p.min && uno ? `<button id="nessuna">Nessuna</button>` : ""}`);
  $("scelta").hidden = false;
  $("scelta").innerHTML = o.map((x, i) => {
    if (!x.code) return ""; const k = x.code + "_" + x.loc; if (uno && visti.has(k) && x.loc !== 4) return ""; visti.add(k);
    return `<button class="nuda" data-p="${i}" aria-pressed="false">${img(x.code)}<span>${esc(nome(x.code))}<small>${x.con ? "dell’avversario" : MUCCHI[x.loc] || ""}</small></span></button>`;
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
function apriMenu(b, loc, code, seq) {
  const azioni = giocabili(loc, code, seq), copie = loc === 2 ? [...new Map(azioni.map(o => [o.t + (o.text || ""), o])).values()] : azioni;
  $("menu").innerHTML = `<strong>${esc(nome(code))}</strong>${copie.map(o => `<button role="menuitem" data-o="${o.i}">${FA[o.t] || (o.text ? `Attiva: ${esc(o.text)}` : "Attiva")}</button>`).join("")}<button role="menuitem" class="lieve" data-info="${code}">Leggi la carta</button>`;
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
  const b = e.target.closest("[data-loc]"), q = e.target.closest("[data-pila]"), t = e.target.closest("[data-torna]");
  if (q) return apriPila(+q.dataset.pila); if (t) return vaiA(g.path.slice(0, primaDi(+t.dataset.torna)));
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
  $("punteggio").innerHTML = `Tu <strong>${num(g.v)}</strong><span>${L ? `il programma arriva a ${num(L.chance ? L.chance.mean : L.v)}${L.chance ? " in media" : ""}` : "il programma sta cercando la sua linea"}</span>`;
}
document.addEventListener("linee", () => { if (g && g.io && !$("gioca").hidden) gara() });
$("consiglio").onclick = async () => {
  const fatte = g.steps.length, qui = g.path; $("consiglio").disabled = true; chiedi(`<span>Cerco da qui…</span>`);
  try {
    const r = await calcola("/api/advice", corpo(qui), () => {}); if (!r || g.path !== qui) return; const x = r.line && r.line.steps[fatte]; domanda();
    $("domanda").insertAdjacentHTML("afterbegin", x ? `<span class="aiuto">${img(x.code)}<span>Da qui il programma arriva a ${num(r.line.v)}. Prossima mossa: ${verbo(x).replace(/^./, l => l.toLowerCase())} <strong>${esc(nome(x.code))}</strong></span></span>` : `<span class="aiuto">Da qui il programma chiuderebbe il turno, con ${num(r.line ? r.line.v : g.v)}.</span>`);
  } catch (e) { chiedi(`<span>${esc(e.message)}</span>`) }
  $("consiglio").disabled = false;
};
async function giudica() {
  chiedi("<span>Provo le handtrap…</span>");
  try { const r = await calcola("/api/judge", corpo(g.path), p => p.steps && chiedi(`<span>Provo le handtrap: ${p.step} di ${p.steps}</span>`)); if (!r) return; document.dispatchEvent(new CustomEvent("vai", { detail: "linee" })); aggiungi(r.line); domanda() } catch (e) { chiedi(`<span>${esc(e.message)}</span>`) }
}
$("giocala").onclick = () => { seme = 7; document.dispatchEvent(new CustomEvent("vai", { detail: "gioca" })); if (!g || g.per !== firmaMano()) inizia() };
document.addEventListener("vista", e => { if (e.detail === "gioca" && (!g || g.per !== firmaMano()) && stato.hand.length) inizia(); else if (e.detail === "gioca") disegna(); else document.body.classList.remove("tavolo") });
document.addEventListener("mazzo", () => { if (!g) disegna() });
