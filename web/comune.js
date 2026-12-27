/* Parti in comune: dialogo col programma, carte conosciute, numeri scritti all'italiana. */
export const $ = id => document.getElementById(id);
export const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
export const stato = { deck: { name: "", main: [], extra: [], weights: {} }, hand: [], res: null, job: null };
window.stato = stato;

export async function api(via, corpo) {
  const r = await fetch(via, corpo ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) } : {});
  const j = await r.json();
  if (j && j.error && !via.startsWith("/api/job")) throw Error(j.error);
  return j;
}

export const C = {};
export const nome = c => C[c] ? C[c].name : String(c);
export async function impara(ids) {
  ids = [...new Set(ids)].filter(i => !C[i]);
  if (ids.length) (await api("/api/info?ids=" + ids)).forEach(c => C[c.id] = c);
}
export const img = (c, classe = "") => `<img class="carta ${classe}" src="/img/${c}.jpg" alt="${esc(nome(c))}" draggable="false">`;
export const bottoneCarta = (c, classe = "", altro = "") => `<button class="nuda ${classe}" data-info="${c}" title="${esc(nome(c))}" ${altro}>${img(c)}</button>`;

export const num = (n, d = 1) => n.toLocaleString("it-IT", { minimumFractionDigits: d, maximumFractionDigits: d });
export const percento = u => Math.round(u * 100);
export const conta = a => { const m = new Map; a.forEach(c => m.set(c, (m.get(c) || 0) + 1)); return [...m] };
export const di = t => $("msg").textContent = t;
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
    try { j = await api("/api/job?id=" + id) } catch (e) { throw Error("Il programma non risponde. Controlla che la finestra nera sia ancora aperta.") }
    if (j.error) throw Error(j.error);
    if (j.result) { Object.assign(C, j.result.cards); return j.result }
    avanza(j.progress || {});
  }
}
export const ferma = () => stato.job && api("/api/stop", { id: stato.job });

/* Nomi brevi delle carte che interrompono. */
const BREVI = { 14558127: "Fioritura", 94145021: "Droll", 10045474: "Impermanenza", 59438930: "Ghost Ogre", 27204311: "Nibiru", 97268402: "Veiler", 23434538: 'Maxx "C"' };
export const breve = c => BREVI[c] || nome(c);
export const MAXX = 23434538, NIBIRU = 27204311;
