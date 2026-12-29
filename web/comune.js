/* Parti in comune: dialogo col programma, carte conosciute, numeri scritti come si usa in ogni lingua. */
import { esiste, lingua, locale, scrivi, t } from "/lingua.js";
export const $ = id => document.getElementById(id);
export const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
export const stato = { deck: { name: "", main: [], extra: [], weights: {} }, hand: [], res: null, job: null };
window.stato = stato;

/* Un errore del programma: tiene il codice, così il testo segue la lingua anche dopo. */
const errore = j => Object.assign(Error(j.error), { codice: j.error, dettaglio: j.detail });
export const spiega = e => e.codice && esiste("e_" + e.codice) && e.codice !== "altro" ? t("e_" + e.codice) : e.codice ? t("e_altro", e.dettaglio || e.codice) : e.testo ? e.testo() : e.message;
/* Un errore della pagina, con la funzione che lo scrive. */
export const errata = f => Object.assign(Error(f()), { testo: f });

export async function api(via, corpo) {
  const r = await fetch(via, corpo ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) } : {});
  const j = await r.json();
  if (j && j.error && !via.startsWith("/api/job")) throw errore(j);
  return j;
}

export const C = {};
export const nome = c => C[c] ? C[c][lingua] : String(c);
export async function impara(ids) {
  ids = [...new Set(ids)].filter(i => !C[i]);
  if (ids.length) (await api("/api/info?ids=" + ids)).forEach(c => C[c.id] = c);
}
export const img = (c, classe = "") => `<img class="carta ${classe}" src="/img/${c}.jpg" alt="${esc(nome(c))}" draggable="false">`;
export const bottoneCarta = (c, classe = "", altro = "") => `<button class="nuda ${classe}" data-info="${c}" title="${esc(nome(c))}" ${altro}>${img(c)}</button>`;

export const num = (n, d = 1) => n.toLocaleString(locale(), { minimumFractionDigits: d, maximumFractionDigits: d });
export const intero = n => n.toLocaleString(locale());
export const percento = u => Math.round(u * 100);
export const conta = a => { const m = new Map; a.forEach(c => m.set(c, (m.get(c) || 0) + 1)); return [...m] };
/* Scrive un messaggio sotto la mano. Si passa una funzione, così il messaggio cambia lingua con la pagina. */
export const di = f => scrivi($("msg"), f);
export const memoria = {
  leggi(k) { try { return localStorage.getItem(k) } catch (e) { return null } },
  scrivi(k, v) { try { localStorage.setItem(k, v) } catch (e) { /* la pagina funziona anche senza */ } },
};

/* Avvia un calcolo e lo segue fino alla fine. Un calcolo nuovo ferma quello prima. */
export async function calcola(via, corpo, avanza) {
  const { id } = await api(via, corpo); stato.job = id;
  for (;;) {
    await new Promise(r => setTimeout(r, 300));
    if (stato.job !== id) return null;
    let j;
    try { j = await api("/api/job?id=" + id) } catch (e) { throw errore({ error: "muto" }) }
    if (j.error) throw errore(j);
    if (j.result) { Object.assign(C, j.result.cards); return j.result }
    avanza(j.progress || {});
  }
}
export const ferma = () => stato.job && api("/api/stop", { id: stato.job });

/* Nomi brevi delle carte che interrompono. */
export const breve = c => esiste("b_" + c) ? t("b_" + c) : nome(c);
export const MAXX = 23434538, NIBIRU = 27204311;
