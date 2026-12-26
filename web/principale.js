/* Avvio della pagina, cambio di vista e tema. */
import { $, di, memoria } from "/comune.js";
import { elenco } from "/mazzo.js";
import "/grafo.js";
import "/statistica.js";

function vai(v) {
  for (const n of ["linee", "statistiche"]) $(n).hidden = n !== v;
  document.querySelectorAll("[data-vista]").forEach(b => b.setAttribute("aria-pressed", b.dataset.vista === v)); $("info").hidden = true;
  document.dispatchEvent(new CustomEvent("vista", { detail: v }));
}
document.querySelectorAll("[data-vista]").forEach(b => b.onclick = () => vai(b.dataset.vista));
document.addEventListener("vai", e => vai(e.detail));

const scuro = () => (document.documentElement.dataset.tema || (matchMedia("(prefers-color-scheme: dark)").matches ? "scuro" : "chiaro")) === "scuro";
const scrittaTema = () => $("tema").textContent = scuro() ? "Tema chiaro" : "Tema scuro";
$("tema").onclick = () => { const t = scuro() ? "chiaro" : "scuro"; document.documentElement.dataset.tema = t; memoria.scrivi("tema", t); scrittaTema() };
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", scrittaTema); scrittaTema();

elenco().catch(e => di(e.message));
