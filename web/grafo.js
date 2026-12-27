/* La linea come un fiume: il nastro è largo quanto vale il campo in quel momento, e ogni interruzione apre un ramo largo quanto resta. */
import { $, MAXX, NIBIRU, bottoneCarta, breve, calcola, conta, di, esc, ferma, img, nome, num, stato } from "/comune.js";

const PASSO = 196, NODO = 186, ALTA = 181, LARGA = 116;      // distanza tra le carte, altezza della carta grande, larghezza massima del nastro
let linea = 0, aperti = new Set, spostati = {}, vista = { x: 0, y: 0, z: 1 }, nastri = [], nodi = {};

const VERBI = { hand: "Prendi", ss: "Evochi", gy: "Al Cimitero", ban: "Bandita", place: "Posizioni dal Deck", back: "Torna nel Deck", draw: "Peschi" };
const MOLTE = { hand: "Prendi", ss: "Evochi", gy: "Mandi al Cimitero", ban: "Bandisci", place: "Posizioni dal Deck", back: "Rimetti nel Deck", draw: "Peschi" };
const FASE = { 1: "In Draw Phase, ", 2: "In Standby Phase, ", 512: "In End Phase, " };
export function verbo(s) { const v = azione(s), f = s.type === "act" && FASE[s.phase]; return f ? f + v[0].toLowerCase() + v.slice(1) : v }
function azione(s) {
  if (s.type === "ns") return "Evochi Normalmente";
  if (s.type === "ss") return "Evochi Specialmente";
  if (s.res.some(r => r[0] === "spell")) return "Metti tra le Magie";
  if (s.loc === 4) return s.phase === 512 ? "effetto" : "Effetto sul Terreno";
  return { 2: "Attivi dalla mano", 16: "Attivi dal Cimitero", 32: "Attivi da bandita" }[s.loc] || "Attivi";
}
/* Che cosa ottiene una mossa. Le copie uguali stanno su una riga sola, e un mucchio di carte diventa una fila di miniature. */
export function ottiene(s) {
  const tipi = conta(s.res.filter(r => r[0] !== "spell").map(r => r[0])).map(([t]) => [t, conta(s.res.filter(r => r[0] === t).map(r => r[1]))]);
  return tipi.map(([t, carte]) => carte.length > 2
    ? `<div class="mucchio"><span>${MOLTE[t]} ${carte.reduce((n, c) => n + c[1], 0)} carte</span><div>${carte.map(([c]) => bottoneCarta(c)).join("")}</div></div>`
    : carte.map(([c, n]) => `<div class="presa">${bottoneCarta(c)}<div><span>${VERBI[t]}</span> ${n > 1 ? n + " " : ""}${esc(nome(c))}</div></div>`).join("")).join("");
}
const media = l => l.chance ? l.chance.mean : l.v;
const perdita = (L, b) => Math.round((L.v - b.v) * 10) / 10;
const chiave = b => b.at + "_" + b.card;

function carta(s, i, L) {
  const quinta = L && s.sum >= 5 && !L.steps.slice(0, i).some(x => x.sum >= 5);
  const sopra = s.sum ? (quinta ? `<em>${s.sum}ª evocazione: entra Nibiru</em>` : `${s.sum}ª evocazione`) : "";
  const prese = ottiene(s), caso = L && L.chance && s.luck !== undefined && !L.steps.slice(0, i).some(x => x.luck !== undefined) ? `<p class="che caso"><span>Da qui conta il caso: questa è una pescata tipica</span></p>` : "";
  const rischi = L ? L.branches.filter(b => b.at === s.n).map(b => {
    const p = perdita(L, b), regge = p <= .5, k = chiave(b);
    return `<button data-b="${k}" class="${regge ? "regge" : "perde"}" aria-expanded="${aperti.has(k)}">${img(b.card)}<span>${esc(breve(b.card))}<b>${regge ? "regge" : "−" + num(p)}</b></span></button>`;
  }).join("") : "";
  const maxx = L && s.risks[MAXX] !== undefined && !L.steps.slice(0, i).some(x => x.risks[MAXX] !== undefined) ? `<p class="che"><span>Da qui può usare Maxx "C"</span></p>` : "";
  const risposta = L && s.hit ? `<p class="che"><strong class="colpita">${esc(breve(s.hit))} risponde</strong></p>` : "";
  return `<div class="sopra">${sopra}</div>${bottoneCarta(s.code, "grande")}<div class="che"><span>${verbo(s)}</span><strong>${esc(nome(s.code))}</strong></div>${risposta}${prese ? `<div class="prese">${prese}</div>` : ""}${caso}${rischi ? `<div class="rischi">${rischi}</div>` : ""}${maxx}`;
}
function fine(e, ramo) {
  const fila = (a, classe) => a.length ? `<div class="fila ${classe}">${a.map(([c, p]) => bottoneCarta(c, p & 5 ? "" : "coperta")).join("")}</div>` : "";
  const gruppo = (titolo, righe) => righe && `<div>${righe}<span>${titolo}</span></div>`;
  return `<div class="quanto">${num(e.v)}</div><p>${ramo ? "è quello che ti resta, con" : e.chance ? "è il valore con questa pescata e" : "è il valore del campo finale, con"} ${e.lp} LP${e.chance ? `.<br><strong>In media vale ${num(e.chance.mean)}</strong>: su ${e.chance.n} pescate va da ${num(e.chance.min)} a ${num(e.chance.max)}` : ""}</p>${fila(e.field, "")}
    <div class="gruppi">${gruppo("Magie e Trappole", fila(e.st, "magie"))}${gruppo("In mano", fila(e.hand.map(c => [c, 1]), "magie"))}${gruppo("Pronte al Cimitero", fila(e.alive.map(c => [c, 1]), "magie"))}</div>`;
}

/* ---------- nastro ---------- */
const massimo = () => Math.max(1, ...stato.res.lines.flatMap(l => [l.v, l.chance ? l.chance.max : 0, ...l.steps.map(s => s.v), ...l.branches.map(b => b.v)]));
const spesso = (v, m = massimo()) => Math.max(5, Math.max(0, v) / m * LARGA);
/* Un'area che passa per i punti [x, y, spessore], con curve morbide. */
export function area(p) {
  const lato = s => p.map(([x, y, h]) => [x, y + s * h / 2]);
  const curva = q => q.slice(1).map(([x, y], i) => { const [a, b] = q[i], m = (x - a) / 2; return `C${a + m} ${b},${x - m} ${y},${x} ${y}` }).join("");
  const su = lato(-1), giu = lato(1).reverse();
  return `M${su[0]}${curva(su)}L${giu[0]}${curva(giu)}Z`;
}
function disegnaNastri() {
  const m = massimo(), centro = id => { const n = nodi[id]; return [spostati[id][0] + n.cx, spostati[id][1] + n.cy] };
  $("wires").innerHTML = nastri.map(n => {
    const p = n.punti.map(([id, v, dx]) => { const [x, y] = centro(id); return [x + (dx || 0), y, spesso(v, m)] });
    let legame = "";
    if (n.da) {       // dal rischio si esce a sinistra, si scende lungo il bordo della colonna e si entra nella carta che interrompe
      const a = document.querySelector(`[data-b="${n.da}"]`), nodo = spostati[a.closest(".nodo").id], x = nodo[0] + a.offsetLeft, y = nodo[1] + a.offsetTop + a.offsetHeight / 2, [X, Y] = centro(n.punti[0][0]), g = Math.min(x, nodo[0]) - 2, q = 12;
      legame = `<path d="M${x} ${y}H${g + q}Q${g} ${y} ${g} ${y + q}V${Y - q}Q${g} ${Y} ${g + q} ${Y}H${X}" fill="none" stroke="var(--corniola)" stroke-width="3"/>`;
    }
    return legame + `<path d="${area(p)}" fill="var(${n.colore || (n.da ? "--corniola" : "--lapis")})"/>`;
  }).join("");
}

/* ---------- disposizione ---------- */
function costruisci() {
  const L = stato.res.lines[linea], q = Math.max(1, ...stato.res.lines.map(l => Math.max(l.v, ...l.steps.map(s => s.v))));
  $("tabs").innerHTML = stato.res.lines.map((l, i) => {
    const v = [l.start, ...l.steps.map(s => s.v), l.v], p = v.map((x, k) => [k / (v.length - 1) * 56, 15, Math.max(2, x / q * 28)]);
    return `<button data-l="${i}" aria-pressed="${i === linea}"><svg viewBox="0 0 56 30" aria-hidden="true"><path d="${area(p)}" fill="${i === linea ? "currentColor" : "var(--lapis)"}"/></svg><strong>${l.mia ? "La tua linea" + (l.mia > 1 ? " " + l.mia : "") : i ? "Linea " + (i + 1) : "Linea consigliata"}</strong><small>vale ${num(media(l))}${l.chance ? " in media" : ""}, con handtrap ${num(l.expected)}</small></button>`;
  }).join("");
  $("all").hidden = !L.branches.length; $("all").textContent = aperti.size > 1 ? "Chiudi le strade" : "Tutte le strade";
  let h = ""; nodi = {}; nastri = [];
  const metti = (id, x, classe, html, larga, alta) => { h += `<div class="nodo ${classe}" id="${id}">${html}</div>`; nodi[id] = { x, cx: larga / 2, cy: 32 + alta / 2 } };
  L.steps.forEach((s, i) => metti("m" + i, i * PASSO, "", carta(s, i, L), NODO, ALTA));
  metti("mf", L.steps.length * PASSO + 14, "fine", fine(L), 0, 0);
  const ultimo = L.steps.length - 1;
  const caso = L.chance ? L.steps.findIndex(s => s.luck !== undefined) : -1;      // dietro al nastro, fin dove può arrivare la pescata migliore
  if (caso >= 0) nastri.push({ colore: "--lapis-chiaro", punti: [["m" + caso, L.steps[caso].v], ["m" + ultimo, Math.max(L.v, L.chance.max), PASSO - 92]] });
  nastri.push({ punti: L.steps.length ? [["m0", L.start, -112], ...L.steps.map((s, i) => ["m" + i, s.v]), ["m" + ultimo, L.v, PASSO - 92]] : [] });
  const righe = [];
  // le interruzioni più tarde stanno più in alto: così i fili delle altre scendono a sinistra senza attraversarle
  L.steps.slice().reverse().forEach(s => L.branches.filter(b => b.at === s.n && aperti.has(chiave(b))).forEach(b => {
    const k = "r" + chiave(b), resto = b.alt.steps.slice(b.at + 1), qui = b.alt.steps[b.at].v ?? b.alt.start, ids = [k + "n"];
    metti(k + "n", b.at * PASSO, "ramo ferma", `<div class="sopra"></div>${bottoneCarta(b.card, "grande")}<div class="che"><strong>${esc(breve(b.card))}</strong><span>${b.card === NIBIRU ? "svuota il campo" : "ferma"} ${b.card === NIBIRU ? "" : esc(nome(s.code))}</span></div>`, NODO, 117);
    resto.forEach((x, i) => { metti(k + i, (b.at + 1 + i) * PASSO, "ramo", carta(x, b.at + 1 + i, null), NODO, 143); ids.push(k + i) });
    metti(k + "f", (b.at + 1 + resto.length) * PASSO + 14, "fine ramo", fine(b.alt, true), 0, 0);
    nastri.push({ da: chiave(b), punti: [[k + "n", qui], ...resto.map((x, i) => [k + i, x.v]), [ids[ids.length - 1], b.v, PASSO - 92]] }); righe.push([...ids, k + "f"]);
  }));
  $("nodes").innerHTML = h;
  let y = 0; const nuovo = {};
  for (const riga of [[...L.steps.map((_, i) => "m" + i), "mf"], ...righe]) {
    const asse = Math.max(...riga.map(id => nodi[id].cy));
    let fondo = 0;
    for (const id of riga) {
      const e = $(id); let su = y + asse - nodi[id].cy;
      if (e.classList.contains("fine")) su = y + 18;
      nuovo[id] = spostati[id] || [nodi[id].x, su]; e.style.left = nuovo[id][0] + "px"; e.style.top = nuovo[id][1] + "px"; fondo = Math.max(fondo, su + e.offsetHeight);
    }
    y = fondo + 40;
  }
  spostati = nuovo; disegnaNastri();
}
const sposta = () => $("world").style.transform = `translate(${vista.x}px,${vista.y}px) scale(${vista.z})`;
function adatta() {
  const n = [...document.querySelectorAll("#nodes .nodo")]; if (!n.length) return;
  const x0 = Math.min(...n.map(e => e.offsetLeft)) - 24, y0 = Math.min(...n.map(e => e.offsetTop)), x1 = Math.max(...n.map(e => e.offsetLeft + e.offsetWidth)), y1 = Math.max(...n.map(e => e.offsetTop + e.offsetHeight)), s = $("stage").getBoundingClientRect();
  const largo = Math.min(1.1, (s.width - 40) / (x1 - x0));
  vista.z = Math.max(.4, Math.min(largo, Math.max(.7, (s.height - 24) / (y1 - y0))));      // sotto questa misura non si legge più: piuttosto si scorre
  vista.x = Math.max(20, (s.width - (x1 - x0) * vista.z) / 2) - x0 * vista.z; vista.y = Math.max(12, (s.height - (y1 - y0) * vista.z) / 2) - y0 * vista.z; sposta();
}
function mostra(nuova) {
  const vuoto = !stato.res || !stato.res.lines.length; $("empty").hidden = !vuoto; $("riga").hidden = vuoto; aperti = new Set; spostati = {};
  if (vuoto) { $("nodes").innerHTML = $("wires").innerHTML = ""; return }
  const L = stato.res.lines[linea], p = L.branches.slice().sort((a, b) => a.v - b.v)[0]; if (p && perdita(L, p) > .5) aperti.add(chiave(p));
  costruisci(); adatta();
  if (nuova && !matchMedia("(prefers-reduced-motion: reduce)").matches) scorri();
}
/* Dopo un calcolo il nastro principale si disegna una volta, da sinistra a destra: è l'ordine in cui si gioca. */
function scorri() {
  const p = $("wires").querySelector('path[fill="var(--lapis)"]'); if (!p) return;
  const b = p.getBBox(), id = "scopri", ns = "http://www.w3.org/2000/svg", c = document.createElementNS(ns, "clipPath"), r = document.createElementNS(ns, "rect");
  c.id = id; for (const [k, v] of Object.entries({ x: b.x, y: b.y - 10, width: b.width, height: b.height + 20 })) r.setAttribute(k, v);
  c.append(r); $("wires").prepend(c); p.setAttribute("clip-path", `url(#${id})`); r.style.transformOrigin = `${b.x}px 0`;
  r.animate([{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], { duration: 750, easing: "cubic-bezier(.3,.6,.2,1)" }).onfinish = () => { p.removeAttribute("clip-path"); c.remove() };
}

/* ---------- calcolo ---------- */
export const firmaMano = () => JSON.stringify([stato.hand.slice().sort(), stato.deck.main, stato.deck.extra, stato.deck.weights]);
/* Mette accanto alle linee del programma una linea giocata a mano. */
export function aggiungi(e) {
  if (!stato.res || stato.res.per !== firmaMano()) stato.res = { lines: [], per: firmaMano() };
  e.mia = stato.res.lines.filter(l => l.mia).length + 1; stato.res.lines.push(e); linea = stato.res.lines.length - 1; mostra(true);
}
export async function trova() {
  $("go").disabled = true; $("stop").hidden = false; di("Avvio il motore…");
  try {
    const { deck, hand } = stato, r = await calcola("/api/solve", { hand, main: deck.main, extra: deck.extra, weights: deck.weights, depth: $("depth").value, usage: stato.attese }, p =>
      di(p.stage === "ordini" ? `Provo gli ordini di gioco: ${p.step} di ${p.steps}` : p.stage === "pescate" ? `Provo altre pescate: ${p.step} di ${p.steps}` : p.stage === "rischi" ? `Provo le interruzioni: ${p.step} di ${p.steps}` : p.stage ? `Passo ${p.step}, ${p.nodes.toLocaleString("it-IT")} sequenze provate` : "Avvio il motore…"));
    if (!r) return;
    r.per = firmaMano(); stato.res = r; linea = 0; di(r.lines.length ? `${r.nodes.toLocaleString("it-IT")} sequenze provate in ${num(r.secs)} secondi` : "Nessuna mossa trovata."); mostra(true); document.dispatchEvent(new Event("linee"));
  } catch (e) { di(e.message) }
  $("go").disabled = !stato.hand.length; $("stop").hidden = true;
}
$("go").onclick = trova; $("stop").onclick = ferma;

/* ---------- muoversi ---------- */
const zoom = (f, cx, cy) => { const s = $("stage").getBoundingClientRect(); cx ??= s.width / 2; cy ??= s.height / 2; const z = Math.max(.2, Math.min(2.2, vista.z * f)); vista = { x: cx - (cx - vista.x) * z / vista.z, y: cy - (cy - vista.y) * z / vista.z, z }; sposta() };
$("stage").addEventListener("wheel", e => { e.preventDefault(); const s = $("stage").getBoundingClientRect(); zoom(Math.exp(-e.deltaY * .0012), e.clientX - s.left, e.clientY - s.top) }, { passive: false });
$("zi").onclick = () => zoom(1.25); $("zo").onclick = () => zoom(.8); $("fit").onclick = adatta;
let presa = null, mosso = false;
$("stage").onpointerdown = e => { const n = e.target.closest(".nodo"); mosso = false; presa = { x: e.clientX, y: e.clientY, n, da: n ? spostati[n.id].slice() : [vista.x, vista.y], p: e.pointerId } };
$("stage").onpointermove = e => {
  if (!presa) return; const dx = e.clientX - presa.x, dy = e.clientY - presa.y;
  if (!mosso) { if (Math.abs(dx) + Math.abs(dy) < 5) return; mosso = true; $("stage").setPointerCapture(presa.p); $("stage").classList.add("preso") }
  if (presa.n) { const q = spostati[presa.n.id] = [presa.da[0] + dx / vista.z, presa.da[1] + dy / vista.z]; presa.n.style.left = q[0] + "px"; presa.n.style.top = q[1] + "px"; disegnaNastri() }
  else { vista.x = presa.da[0] + dx; vista.y = presa.da[1] + dy; sposta() }
};
$("stage").onpointerup = $("stage").onpointercancel = () => { presa = null; $("stage").classList.remove("preso") };
$("stage").addEventListener("click", e => { if (mosso) { e.stopPropagation(); e.preventDefault(); mosso = false } }, true);
$("stage").addEventListener("click", e => { const b = e.target.closest("[data-b]"); if (!b) return; const k = b.dataset.b; aperti.has(k) ? aperti.delete(k) : aperti.add(k); spostati = {}; costruisci(); document.querySelector(`[data-b="${k}"]`)?.focus() });
$("tabs").onclick = e => { const b = e.target.closest("[data-l]"); if (b) { linea = +b.dataset.l; mostra() } };
$("all").onclick = () => { const L = stato.res.lines[linea], chiudi = aperti.size > 1; aperti = new Set(chiudi ? [] : L.branches.filter(b => perdita(L, b) > .5).map(chiave)); spostati = {}; costruisci(); adatta() };
addEventListener("resize", () => stato.res && adatta());
document.addEventListener("vista", () => stato.res && adatta());
