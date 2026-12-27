/* Avvio della pagina, cambio di vista e tema. */
import { $, api, breve, di, esc, impara, img, memoria, percento, stato } from "/comune.js";
import { elenco } from "/mazzo.js";
import "/grafo.js";
import "/statistica.js";
import "/gioca.js";

function vai(v) {
  for (const n of ["linee", "gioca", "statistiche"]) $(n).hidden = n !== v;
  document.querySelectorAll("[data-vista]").forEach(b => b.setAttribute("aria-pressed", b.dataset.vista === v)); $("info").hidden = true;
  document.dispatchEvent(new CustomEvent("vista", { detail: v }));
}
document.querySelectorAll("[data-vista]").forEach(b => b.onclick = () => vai(b.dataset.vista));
document.addEventListener("vai", e => vai(e.detail));

const scuro = () => (document.documentElement.dataset.tema || (matchMedia("(prefers-color-scheme: dark)").matches ? "scuro" : "chiaro")) === "scuro";
const scrittaTema = () => $("tema").textContent = scuro() ? "Tema chiaro" : "Tema scuro";
$("tema").onclick = () => { const t = scuro() ? "chiaro" : "scuro"; document.documentElement.dataset.tema = t; memoria.scrivi("tema", t); scrittaTema() };
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", scrittaTema); scrittaTema();

/* ---------- quanto spesso ci si aspetta ogni handtrap ---------- */
const base = await api("/api/usage"), codici = Object.keys(base).map(Number); await impara(codici);
try { stato.attese = { ...base, ...JSON.parse(memoria.leggi("attese") || "{}") } } catch (e) { stato.attese = { ...base } }
const NOTE = { 10045474: "conta anche Effect Veiler, che ferma le stesse mosse" };
function disegnaAttese() {
  $("listaattese").innerHTML = codici.sort((a, b) => stato.attese[b] - stato.attese[a]).map(c => `<label>${img(c)}<span>${esc(breve(c))}${NOTE[c] ? `<small>${NOTE[c]}</small>` : ""}</span><input type="number" min="0" max="100" step="5" value="${percento(stato.attese[c])}" data-attesa="${c}"></label>`).join("");
}
const salvaAttese = () => memoria.scrivi("attese", JSON.stringify(stato.attese));
$("apriattese").onclick = () => { disegnaAttese(); $("attese").showModal() };
$("listaattese").onchange = e => { stato.attese[e.target.dataset.attesa] = Math.max(0, Math.min(100, +e.target.value || 0)) / 100; e.target.value = percento(stato.attese[e.target.dataset.attesa]); salvaAttese() };
$("ripristina").onclick = () => { stato.attese = { ...base }; salvaAttese(); disegnaAttese() };
$("fineattese").onclick = () => $("attese").close();

elenco().catch(e => di(e.message));
