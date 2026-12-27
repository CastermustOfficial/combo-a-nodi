/* La prova su molte mani: quante fanno campo, quante reggono un'interruzione, e due versioni del mazzo a confronto sulle stesse mani. */
import { $, C, breve, calcola, conta, esc, ferma, img, impara, nome, num, stato } from "/comune.js";
import { cerca, disegna as disegnaMazzo } from "/mazzo.js";
import { trova } from "/grafo.js";

let prova = null, soglia = null, scelta = false, scambi = [], quante = 60, gira = false;

/* ---------- conti ---------- */
export const fatto = h => h.v - h.zero;                          // quanto costruisce la mano rispetto a passare subito il turno
export const resta = h => Math.max(0, h.worst - h.zero);         // quanto ne rimane dopo la peggiore interruzione
export const media = a => a.length ? a.reduce((s, x) => s + x, 0) / a.length : 0;
const quantile = (a, q) => { const s = a.slice().sort((x, y) => x - y); return s.length ? s[Math.round((s.length - 1) * q)] : 0 };
export const sogliaBase = mani => Math.max(.5, Math.round(quantile(mani.map(fatto), .75) / 3 * 2) / 2);
/* Intervallo di Wilson al 95% per una quota: regge anche con poche mani e con quote vicine a 0 o a 1. */
export function wilson(k, n) {
  const z = 1.96, p = k / n, d = 1 + z * z / n, c = p + z * z / 2 / n, r = z * Math.sqrt(p * (1 - p) / n + z * z / 4 / n / n);
  return [Math.max(0, (c - r) / d), Math.min(1, (c + r) / d)];
}
/* Differenza media tra mani accoppiate, con il margine al 95% e le mani che servirebbero per vederla. */
export function coppie(a, b, f) {
  const n = Math.min(a.length, b.length), d = Array.from({ length: n }, (_, i) => f(b[i]) - f(a[i])), m = media(d);
  const sd = n > 1 ? Math.sqrt(d.reduce((s, x) => s + (x - m) ** 2, 0) / (n - 1)) : 0, margine = 1.96 * sd / Math.sqrt(n || 1);
  return { m, margine, vera: n > 1 && Math.abs(m) > margine, servono: m ? Math.ceil((1.96 * sd / m) ** 2) : Infinity };
}
window.conti = { wilson, coppie, sogliaBase };

/* ---------- comandi ---------- */
$("statistiche").innerHTML = `
  <form class="prova" id="prova">
    <label>Mani da simulare<select id="quante"><option>100</option><option>300</option><option>1000</option></select></label>
    <label>Confronta con<select id="contro"></select></label>
    <button class="forte" id="simula">Simula</button><button type="button" id="fermasim" hidden>Annulla</button>
    <p id="msgsim" role="status"></p>
  </form>
  <div id="scambi" hidden></div>
  <div id="vuotosim"><h2 class="verdetto">Quanto spesso funziona questo mazzo?</h2><p>Il programma pesca tante mani diverse, gioca il primo turno di ognuna e poi prova a fermarla nel punto peggiore. Con un confronto, le due versioni pescano le stesse mani: cambiano solo le carte scambiate.</p></div>
  <div id="esito" hidden><div id="verdetto"></div><div id="grafici"></div>
    <label class="soglia">Una mano fa campo se costruisce almeno <output id="valsoglia"></output><input type="range" id="soglia" min="0.5" step="0.5"></label>
    <div id="tabelle"></div></div>`;
const suggerimento = Object.assign(document.createElement("div"), { id: "suggerimento", hidden: true }); document.body.append(suggerimento);

function sceltaConfronto() {
  const prima = $("contro").value, altri = [...$("decks").options].map(o => o.value).filter(n => n !== $("decks").value);
  $("contro").innerHTML = `<option value="">Nessun confronto</option><option value="*">Lo stesso mazzo con qualche scambio</option>` + altri.map(n => `<option value="m:${esc(n)}">${esc(n)}</option>`).join("");
  if ([...$("contro").options].some(o => o.value === prima)) $("contro").value = prima;
}
$("contro").onchange = () => { if ($("contro").value === "*" && !scambi.length) scambi.push({ n: 1, togli: 0, metti: 0 }); disegnaScambi() };
function disegnaScambi() {
  $("scambi").hidden = $("contro").value !== "*"; if ($("scambi").hidden) return;
  const { deck } = stato, voci = conta([...deck.main, ...deck.extra]);
  $("scambi").innerHTML = scambi.map((s, i) => `<div class="scambio" data-s="${i}">Togli <input type="number" min="1" max="3" value="${s.n}" aria-label="Quante copie">
    <select aria-label="Carta da togliere"><option value="0">niente</option>${voci.map(([c, n]) => `<option value="${c}" ${c === s.togli ? "selected" : ""}>${esc(nome(c))} (${n})</option>`).join("")}</select>
    e metti <span class="trova"><input aria-label="Carta da mettere" placeholder="Cerca per nome" value="${s.metti ? esc(nome(s.metti)) : ""}"><span class="elenco" hidden></span></span>
    <button type="button" class="lieve" data-togli>Rimuovi</button></div>`).join("") + `<div><button type="button" id="altro">Aggiungi uno scambio</button></div>`;
}
let attesa;
$("scambi").addEventListener("input", e => {
  const r = e.target.closest("[data-s]"), s = scambi[+r.dataset.s];
  if (e.target.type === "number") s.n = Math.max(1, Math.min(3, +e.target.value || 1));
  else if (e.target.tagName === "SELECT") s.togli = +e.target.value;
  else {
    s.metti = 0; clearTimeout(attesa);
    attesa = setTimeout(async () => { const l = await cerca(e.target.value), q = r.querySelector(".elenco"); q.hidden = !l.length; q.innerHTML = l.slice(0, 7).map(c => `<button type="button" data-metti="${c.id}">${img(c.id)}${esc(c.name)}</button>`).join("") }, 220);
  }
});
$("scambi").addEventListener("click", e => {
  const r = e.target.closest("[data-s]"), m = e.target.closest("[data-metti]");
  if (m) scambi[+r.dataset.s].metti = +m.dataset.metti; else if (e.target.closest("[data-togli]")) scambi.splice(+r.dataset.s, 1); else if (e.target.id === "altro") scambi.push({ n: 1, togli: 0, metti: 0 }); else return;
  disegnaScambi();
});
/* Il mazzo dopo gli scambi. Un errore spiega che cosa sistemare. */
export function variante(deck, lista) {
  const main = deck.main.slice(), extra = deck.extra.slice(); let fatti = 0;
  for (const { n, togli, metti } of lista) for (let k = 0; k < n; k++) {
    if (togli) { const a = main.includes(togli) ? main : extra, i = a.indexOf(togli); if (i < 0) throw Error(`Nel mazzo non ci sono abbastanza copie di ${nome(togli)}.`); a.splice(i, 1); fatti++ }
    if (metti) { const a = C[metti].extra ? extra : main; if (a.filter(c => c === metti).length >= 3) throw Error(`Così avresti più di 3 copie di ${nome(metti)}.`); a.push(metti); fatti++ }
  }
  if (!fatti) throw Error("Scegli almeno una carta da togliere o da mettere.");
  return { name: deck.name, main, extra, weights: deck.weights };
}
const firma = d => JSON.stringify([d.main, d.extra, d.weights]);

/* ---------- simulazione ---------- */
const diSim = t => $("msgsim").textContent = t;
$("prova").onsubmit = async e => {
  e.preventDefault(); if (gira) return;
  const { deck } = stato, n = +$("quante").value, contro = $("contro").value; let altro = null, nomeB = "";
  try {
    if (contro === "*") { altro = variante(deck, scambi); nomeB = "Variante" } else if (contro) { nomeB = contro.slice(2); altro = { weights: {}, ...await (await fetch("/api/deck?name=" + encodeURIComponent(nomeB))).json() }; await impara([...altro.main, ...altro.extra]) }
  } catch (x) { return diSim(x.message) }
  const mazzi = [deck, ...(altro ? [altro] : [])].map(d => ({ name: d.name, main: d.main.slice(), extra: d.extra.slice(), weights: { ...d.weights } }));
  prova = { n, mazzi, nomi: [deck.name || "Il mazzo", nomeB], mani: [[], []], firma: firma(deck), finita: false, scambi: contro === "*" }; if (!scelta) soglia = null; quante = 60;
  gira = true; $("simula").disabled = true; $("fermasim").hidden = false; diSim("Avvio il motore…"); const inizio = Date.now();
  try {
    const r = await calcola("/api/simulate", { decks: mazzi.map(({ main, extra, weights }) => ({ main, extra, weights })), n, seed: 1, usage: stato.attese }, p => {
      if (!p.stage) return; const fatte = p.deck * n + p.step, tutte = p.decks * n;
      prova.mani = [p.hands[0], p.hands[1] || []]; const s = (Date.now() - inizio) / 1000, manca = fatte > 4 ? Math.round(s / fatte * (tutte - fatte)) : 0;
      diSim(`${fatte} mani su ${tutte}` + (manca > 1 ? `, ${manca > 90 ? Math.round(manca / 60) + " minuti" : manca + " secondi"} alla fine` : "")); esito();
    });
    if (r) { prova.mani = [r.hands[0], r.hands[1] || []]; prova.finita = true; diSim(`Fatto in ${num(r.secs)} secondi.`); esito() } else diSim("Prova interrotta: è partito un altro calcolo.");
  } catch (x) { diSim(x.message) }
  gira = false; $("simula").disabled = false; $("fermasim").hidden = true;
};
$("fermasim").onclick = ferma;

/* ---------- risultati ---------- */
const fa = h => fatto(h) >= soglia, regge = h => resta(h) >= soglia;
const quota = (k, n) => n === 100 ? String(k) : `${k} (${Math.round(k / n * 100)}%)`;
const con = (x, d = 1) => (x > 0 ? "+" : x < 0 ? "−" : "") + num(Math.abs(x), d);

function esito() {
  const [A, B] = prova.mani; if (!A.length) return;
  $("vuotosim").hidden = true; $("esito").hidden = false;
  if (soglia === null || !scelta) soglia = sogliaBase(A);
  $("soglia").max = Math.max(4, Math.ceil(quantile(A.map(fatto), .9))); $("soglia").value = soglia; $("valsoglia").textContent = num(soglia);
  verdetto(); grafici(); if (prova.finita) tabelle(); else $("tabelle").innerHTML = "";
}
$("soglia").oninput = e => { scelta = true; soglia = +e.target.value; $("valsoglia").textContent = num(soglia); verdetto(); grafici(); if (prova.finita) tabelle() };

function verdetto() {
  const [A, B] = prova.mani, n = A.length, k = A.filter(fa).length, r = A.filter(regge).length;
  if (B.length > 1) {
    const d = coppie(A, B, h => h.v), [a, b] = prova.nomi.map(esc), m = B.length, meglio = d.m > 0 ? prova.scambi ? "La variante" : b : a, x = Math.abs(d.m), diverse = B.filter((h, i) => h.hand.join() !== A[i].hand.join()).length;
    const righe = [["Mani che fanno campo", h => fa(h) ? 100 : 0, "%"], ["Mani che reggono la peggiore interruzione", h => regge(h) ? 100 : 0, "%"], ["Valore medio del campo", h => h.v, ""], ["Valore medio dopo la peggiore interruzione", h => h.worst, ""]].map(([t, f, u]) => {
      const c = coppie(A, B, f), g = u ? 0 : 1; return `<tr><td>${t}</td><td class="n">${num(media(A.slice(0, m).map(f)), g)}${u}</td><td class="n">${num(media(B.map(f)), g)}${u}</td><td class="n">${con(c.m, g)} ± ${num(c.margine, g)}</td></tr>`;
    }).join("");
    $("verdetto").innerHTML = `<h2 class="verdetto">${!d.vera ? `Su ${m} mani la differenza non si vede` : x < .5 ? `Quasi pari: ${meglio === "La variante" ? "la variante" : meglio} lascia un campo che vale ${num(x, 2)} in più` : `${meglio} fa meglio: il campo vale ${num(x)} in più a mano`}</h2>
      <p>${d.vera ? `Con il margine d’errore, il vantaggio vero sta tra ${num(x - d.margine, 2)} e ${num(x + d.margine, 2)}.` : d.margine ? `La differenza misurata è ${con(d.m, 2)}, il margine d’errore ${num(d.margine, 2)}.` : "Tutte le mani finiscono allo stesso modo." + (d.servono > m && d.servono <= 1000 ? ` Se fosse vera, servirebbero circa ${Math.ceil(d.servono / 100) * 100} mani per confermarla.` : "")} ${prova.scambi ? `Lo scambio cambia ${diverse} mani iniziali su ${m}.` : ""}</p>
      <table class="confronto"><thead><tr><th></th><th class="n">${a}</th><th class="n">${b}</th><th class="n">Differenza</th></tr></thead><tbody>${righe}</tbody></table>${prova.scambi && prova.finita ? `<p class="azioni"><button id="usa">Usa la variante</button></p>` : ""}`;
    if ($("usa")) $("usa").onclick = () => { stato.deck = { ...prova.mazzi[1], name: stato.deck.name }; stato.hand = []; scambi = []; $("contro").value = ""; disegnaScambi(); disegnaMazzo(); diSim("Ora il mazzo è la variante. Premi Salva per tenerla.") };
    return;
  }
  const [lo, hi] = wilson(k, n).map(x => Math.round(x * 100));
  $("verdetto").innerHTML = `<h2 class="verdetto">Su ${n} mani, ${quota(k, n)} fanno campo e ${quota(r, n)} reggono anche la peggiore interruzione</h2>
    <p>Il campo vale in media ${num(media(A.map(h => h.v)))}, e ${num(media(A.map(h => h.worst)))} se l’avversario ti ferma nel punto peggiore. I brick sono ${quota(n - k, n)}. Con ${n} mani il margine è ampio: la quota vera di mani che fanno campo sta tra il ${lo}% e il ${hi}%.</p>`;
}

/* Una barra per mano, dalla più ricca alla più povera: chiaro quanto costruisce, pieno quanto resta dopo l'interruzione peggiore. */
function grafici() {
  const serie = prova.mani.filter(m => m.length), alto = Math.max(4, ...serie.flat().map(fatto));
  $("grafici").innerHTML = serie.map((m, j) => `<section class="grafico"><h3>${serie.length > 1 ? esc(prova.nomi[j]) : "Quanto costruisce ogni mano"}</h3>${j ? "" : `<div class="legenda"><span><i style="background:var(--lapis-chiaro)"></i>valore costruito</span><span><i style="background:var(--lapis)"></i>quello che resta dopo la peggiore interruzione</span></div>`}<div class="barre" data-j="${j}"></div></section>`).join("");
  serie.forEach((m, j) => barre($("grafici").querySelector(`[data-j="${j}"]`), m, j, alto));
}
function barre(dove, mani, j, alto) {
  const W = Math.max(280, dove.clientWidth), H = 236, sx = 34, giu = 30, su = 8, h = H - giu - su, ord = mani.slice().sort((a, b) => fatto(b) - fatto(a) || resta(b) - resta(a)), n = ord.length;
  const passo = (W - sx) / n, vuoto = passo > 5 ? 2 : passo > 2.5 ? 1 : 0, y = v => su + h - Math.max(0, v) / alto * h, tacca = [1, 2, 5, 10, 20, 50].find(t => alto / t <= 5) || 100;
  const colonne = f => ord.map((m, i) => { const t = y(f(m)), x = sx + i * passo, l = passo - vuoto, r = Math.min(4, l / 2, su + h - t); return t >= su + h - .5 ? "" : `M${x} ${su + h}V${t + r}q0 ${-r} ${r} ${-r}h${l - 2 * r}q${r} 0 ${r} ${r}V${su + h}z` }).join("");
  const k = ord.filter(fa).length, taglio = sx + k * passo, tacche = []; for (let v = 0; v <= alto; v += tacca) tacche.push(v);
  const sotto = [[sx, taglio, `${k} fanno campo`], [taglio, W, `${n - k} no`]].filter(([a, b, t]) => b - a > t.length * 6.6);
  dove.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${k} mani su ${n} fanno campo. I valori di ogni mano sono nella tabella in fondo.">
    ${tacche.map(v => `<path d="M${sx} ${y(v)}H${W}" stroke="var(--linea)" stroke-width="1"/><text x="${sx - 8}" y="${y(v) + 4.5}" text-anchor="end">${v}</text>`).join("")}
    <path d="${colonne(fatto)}" fill="var(--lapis-chiaro)"/><path d="${colonne(resta)}" fill="var(--lapis)"/>
    <path d="M${sx} ${y(soglia)}H${W}" stroke="var(--inchiostro)" stroke-width="1.5" stroke-dasharray="5 4"/><text x="${W}" y="${y(soglia) - 7}" text-anchor="end">fa campo da ${num(soglia)} in su</text>
    ${sotto.map(([a, b, t]) => `<path d="M${a + 1} ${su + h + 6}H${b - 1}" stroke="var(--secondo)"/><text x="${(a + b) / 2}" y="${H - 5}" text-anchor="middle">${t}</text>`).join("")}
    <rect class="mira" y="${su}" height="${h}" width="${Math.max(2, passo)}" fill="var(--inchiostro)" opacity="0"/><rect class="colpo" x="${sx}" y="0" width="${W - sx}" height="${H}"/></svg>`;
  const mira = dove.querySelector(".mira"), colpo = dove.querySelector(".colpo"), quale = e => { const b = colpo.getBoundingClientRect(); return Math.max(0, Math.min(n - 1, (e.clientX - b.left) / b.width * n | 0)) };
  colpo.onpointermove = e => {
    const i = quale(e), m = ord[i]; mira.setAttribute("x", sx + i * passo); mira.setAttribute("opacity", .14);
    suggerimento.innerHTML = `<div class="fila">${m.hand.map(c => img(c)).join("")}</div>Costruisce <b>${num(fatto(m))}</b>, ne resta <b>${num(resta(m))}</b>${m.by ? `<br>La ferma ${esc(breve(m.by))} su ${esc(nome(m.at))}` : m.moves ? "<br>Nessuna interruzione la rallenta" : "<br>Nessuna giocata"}<br>Clicca per vedere la linea`;
    suggerimento.hidden = false; const q = suggerimento.getBoundingClientRect(); suggerimento.style.left = Math.min(e.clientX + 16, innerWidth - q.width - 12) + "px"; suggerimento.style.top = Math.max(10, e.clientY - q.height - 14) + "px";
  };
  colpo.onpointerleave = () => { suggerimento.hidden = true; mira.setAttribute("opacity", 0) };
  colpo.onclick = e => { suggerimento.hidden = true; apriMano(ord[quale(e)], j) };
}

/* ---------- tabelle ---------- */
const cella = (c, testo = nome(c)) => `<td><div class="con">${img(c)}<span>${esc(testo)}</span></div></td>`;
function tabelle() {
  const [A, B] = prova.mani, n = A.length;
  const campo = conta(A.flatMap(h => [...new Set(h.field)])).sort((a, b) => b[1] - a[1]).slice(0, 8);
  const peso = [...new Set(A.flatMap(h => h.hand))].map(c => { const s = A.filter(h => h.hand.includes(c)), o = A.filter(h => !h.hand.includes(c)); return { c, n: s.length, d: media(s.map(h => h.v)) - media(o.map(h => h.v)) } }).filter(x => x.n >= 5 && x.n < n).sort((a, b) => b.d - a.d);
  const grande = Math.max(1, ...peso.map(x => Math.abs(x.d))), chi = conta(A.filter(h => h.by && h.v - h.worst > .5).map(h => h.by + "_" + h.at)).sort((a, b) => b[1] - a[1]).slice(0, 8), quinta = A.filter(h => h.summons >= 5).length;
  const cambiate = B.length ? B.map((h, i) => ({ a: A[i], b: h, d: h.v - A[i].v })).filter(x => x.a.hand.join() !== x.b.hand.join()).sort((x, y) => Math.abs(y.d) - Math.abs(x.d)).slice(0, 30) : [];
  const fila = h => `<div class="fila">${h.hand.map(c => img(c)).join("")}</div>`;
  $("tabelle").innerHTML = `
    ${cambiate.length && prova.scambi ? `<section class="mani"><h3>Le mani che cambiano di più</h3><table><thead><tr><th>${esc(prova.nomi[0])}</th><th class="n">Campo</th><th>${esc(prova.nomi[1])}</th><th class="n">Campo</th><th class="n">Differenza</th></tr></thead><tbody>${cambiate.slice(0, 8).map(x => `<tr><td>${fila(x.a)}</td><td class="n">${num(x.a.v)}</td><td>${fila(x.b)}</td><td class="n">${num(x.b.v)}</td><td class="n">${con(x.d)}</td></tr>`).join("")}</tbody></table></section>` : ""}
    <div class="colonne">
      <section><h3>Che cosa resta in campo</h3><p>In quante mani ogni mostro c’è a fine turno.</p><table><thead><tr><th>Carta</th><th class="n">Mani</th></tr></thead><tbody>${campo.map(([c, k]) => `<tr>${cella(c)}<td class="n">${quota(k, n)}</td></tr>`).join("") || `<tr><td>Nessun mostro</td><td></td></tr>`}</tbody></table></section>
      <section><h3>Chi ti ferma</h3><p>L’interruzione che fa più male a ogni mano. In ${quota(quinta, n)} mani arrivi alla quinta evocazione, quindi Nibiru può entrare.</p><table><thead><tr><th>Interruzione</th><th>Usata su</th><th class="n">Mani</th></tr></thead><tbody>${chi.map(([k, m]) => { const [b, a] = k.split("_").map(Number); return `<tr>${cella(b, breve(b))}<td>${esc(nome(a))}</td><td class="n">${quota(m, n)}</td></tr>` }).join("") || `<tr><td>Nessuna</td><td></td><td></td></tr>`}</tbody></table></section>
    </div>
    <section class="mani"><h3>Quanto pesa ogni carta nella mano iniziale</h3><p class="nota">Il campo medio delle mani con la carta, meno quello delle mani senza. Con poche mani è solo un’indicazione.</p><table><thead><tr><th>Carta</th><th class="n">Mani</th><th></th><th class="n">Differenza</th></tr></thead><tbody>${peso.map(x => `<tr>${cella(x.c)}<td class="n">${x.n}</td><td><div class="scarto"><i class="${x.d < 0 ? "meno" : ""}" style="width:${Math.abs(x.d) / grande * 50}%"></i></div></td><td class="n">${con(x.d)}</td></tr>`).join("")}</tbody></table></section>
    <details class="mani" id="tuttemani"><summary>Tutte le mani, dalla peggiore</summary><div></div></details>`;
  $("tuttemani").ontoggle = elencoMani;
}
function elencoMani() {
  if (!$("tuttemani").open) return;
  const voci = prova.mani.flatMap((m, j) => m.map(h => ({ h, j }))).sort((a, b) => fatto(a.h) - fatto(b.h) || resta(a.h) - resta(b.h)), due = prova.mani[1].length;
  $("tuttemani").lastElementChild.innerHTML = `<table><thead><tr><th>Mano</th>${due ? "<th>Mazzo</th>" : ""}<th class="n">Costruisce</th><th class="n">Ne resta</th><th>La ferma</th><th class="n">Evocazioni</th><th></th></tr></thead><tbody>${voci.slice(0, quante).map(({ h, j }) => `<tr><td><div class="fila">${h.hand.map(c => img(c)).join("")}</div></td>${due ? `<td>${esc(prova.nomi[j])}</td>` : ""}<td class="n">${num(fatto(h))}</td><td class="n">${num(resta(h))}</td><td>${h.by ? esc(breve(h.by)) : "nessuno"}</td><td class="n">${h.summons}</td><td><button data-mano="${h.i}" data-j="${j}">Vedi la linea</button></td></tr>`).join("")}</tbody></table>${voci.length > quante ? `<p><button id="altremani">Mostra altre mani</button></p>` : ""}`;
  if ($("altremani")) $("altremani").onclick = () => { quante += 60; elencoMani() };
}
$("tabelle").onclick = e => { const b = e.target.closest("[data-mano]"); if (b) apriMano(prova.mani[+b.dataset.j].find(h => h.i === +b.dataset.mano), +b.dataset.j) };

/* Apre una mano della prova nella vista delle linee, con il mazzo che l'ha pescata. */
function apriMano(h, j) {
  const m = prova.mazzi[j]; if (firma(m) !== firma(stato.deck)) { stato.deck = { ...m, main: m.main.slice(), extra: m.extra.slice(), weights: { ...m.weights } }; $("dname").value = stato.deck.name }
  stato.hand = h.hand.slice(); disegnaMazzo(); document.dispatchEvent(new CustomEvent("vai", { detail: "linee" })); trova();
}
document.addEventListener("mazzo", () => {
  sceltaConfronto(); disegnaScambi();
  if (prova && prova.finita && !gira) { const suo = prova.mazzi.some(m => firma(m) === firma(stato.deck)); if (!suo) diSim("Il mazzo è cambiato dopo questa prova. Premi Simula per rifarla.") }
});
document.addEventListener("vista", e => { if (e.detail === "statistiche" && prova) esito() });
addEventListener("resize", () => prova && !$("statistiche").hidden && grafici());
