# Errori

Storico degli errori commessi. Non si cancella niente: si aggiunge in fondo.

## 1. A fine turno le trappole restavano in mano

- **Cosa è successo**: scegliendo di finire il turno, la ricerca passava subito, senza posizionare le Trappole.
- **Come ce ne siamo accorti**: provando 14 mani a caso, una mano con due Trappole finiva con il campo vuoto.
- **Correzione**: `closing()` in `search.py` posiziona Trappole e Magie Rapide, dalla più utile, prima di passare.
- **Regola**: ogni tipo di scelta tolto dalla ricerca per farla correre va rimesso da qualche altra parte. Prova: `test_a_fine_turno_posiziona_le_trappole`.

## 2. La seconda Spaccatura Dimensionale valeva quanto la prima

- **Cosa è successo**: due copie scoperte della stessa carta sommavano per intero il loro valore, e la linea consigliata sprecava una carta.
- **Come ce ne siamo accorti**: nella stessa prova, una mano con due Spaccature aveva un valore troppo alto.
- **Correzione**: dalla seconda copia scoperta in poi il valore conta un decimo.
- **Regola**: quando si sommano dei valori, ci si chiede se due copie valgono davvero il doppio. Prova: `test_seconda_copia_scoperta_non_conta`.

## 3. Mancavano due carte dall'archivio

- **Cosa è successo**: "Spell Shattering Sword" e "Fallen of the White Dragon" non si potevano scegliere. La prima sta in un database separato, la seconda è registrata come variante di Fallen of Albaz.
- **Come ce ne siamo accorti**: importando un mazzo di 40 carte ne risultavano 38.
- **Correzione**: `costruisci.py` legge anche i database e gli script delle carte recenti, e accetta le varianti con un nome proprio.
- **Regola**: un'importazione dice sempre quali righe non ha trovato. Prove: `test_carta_trattata_come_un_altra` e `test_ogni_carta_del_mazzo_ha_script_e_impronta`.

## 4. Un nome incompleto diventava una carta a caso

- **Cosa è successo**: nell'elenco, "Occhi Blu" veniva sostituito dalla carta con il nome più corto che lo contiene.
- **Come ce ne siamo accorti**: rileggendo il codice prima di pubblicarlo.
- **Correzione**: vale il nome esatto, oppure l'unica carta che lo contiene; negli altri casi la riga risulta non trovata.
- **Regola**: nel dubbio non si indovina, si chiede. Prova: `test_nome_ambiguo_non_viene_indovinato`.

## 5. Le carte Xyz in fondo a una riga non venivano viste

- **Cosa è successo**: in uno screenshot con 58 carte ne risultavano 54. Le quattro mancanti hanno il bordo scuro e chiudevano la riga, dove nessun riquadro vicino le segnalava.
- **Come ce ne siamo accorti**: confrontando il numero di riquadri con il conteggio scritto nello screenshot.
- **Correzione**: in fondo a una riga si aggiunge un riquadro se in quel punto l'immagine non è uniforme.
- **Regola**: il riconoscimento si misura contando le carte su screenshot veri, non guardando se "sembra giusto".

## 6. Alcune illustrazioni di Master Duel non venivano riconosciute

- **Cosa è successo**: Master Duel mostra per alcune carte un'illustrazione diversa da quella stampata, e il riconoscimento cercava solo quella stampata.
- **Come ce ne siamo accorti**: su 5 screenshot veri, 15 carte su 168 erano incerte, e 10 di queste stavano in un solo screenshot.
- **Correzione**: `strumenti/illustrazioni_md.json` contiene le impronte di 8 illustrazioni di Master Duel, controllate a mano una per una. Le altre si insegnano al programma correggendole.
- **Regola**: una carta incerta non entra mai nel mazzo in silenzio. Prove: `test_carta_dubbia_corretta_e_imparata` e `test_carta_dubbia_non_confermata_resta_fuori`.

## 7. Un mazzo personale era finito nella repo

- **Cosa è successo**: il mazzo di esempio, usato anche dalle prove, era quello vero dell'autore, pubblicato senza chiederglielo.
- **Come ce ne siamo accorti**: l'ha segnalato lui dopo la pubblicazione.
- **Correzione**: al suo posto c'è un mazzo di esempio costruito apposta, e `.gitignore` esclude tutti gli altri mazzi salvati.
- **Regola**: prima di pubblicare si chiede quali dati personali contiene la repo. Un file dell'autore non diventa un esempio senza il suo sì.

## 8. Una prova dipendeva dai mazzi salvati sul computer

- **Cosa è successo**: `test_calcolo_e_grafo` apriva il primo mazzo dell'elenco. Dove c'erano mazzi personali falliva.
- **Come ce ne siamo accorti**: passava su Linux e falliva sul PC di sviluppo, prima del push.
- **Correzione**: la suite della pagina usa una cartella temporanea con il solo mazzo di esempio.
- **Regola**: una prova non legge mai i dati di chi la lancia.

## 9. Il programma rinunciava a cercare carte per non esporsi

- **Cosa è successo**: tra due linee doveva spareggiare quella con meno occasioni per l'avversario, ma il peso era troppo grande. L'effetto di Stratos costava 1,5 punti, e la carta che aggiunge alla mano ne vale 0,6: da solo non veniva mai proposto.
- **Come ce ne siamo accorti**: nella prima statistica su 100 mani Stratos risultava la carta peggiore del mazzo di esempio.
- **Correzione**: i pesi sono dieci volte più piccoli. Sulle stesse 40 mani il campo medio passa da 12,29 a 12,91 e quelle che fanno campo da 24 a 30.
- **Regola**: uno spareggio non deve mai pesare più della differenza che spareggia. Prova: `test_non_rinuncia_a_una_ricerca`.

## 10. Il mazzo non veniva mai mescolato

- **Cosa è successo**: il motore riceve le carte nell'ordine dell'elenco e non le mescola da solo. Chi pescava senza aver prima cercato una carta trovava sempre le ultime dell'elenco, e la statistica ereditava lo stesso difetto.
- **Come ce ne siamo accorti**: l'autore ha visto Giara della Prodigalità pescare due copie della stessa carta, l'ultima del suo elenco.
- **Correzione**: il mazzo si mescola prima di cominciare. In più, una linea che pesca non si giudica più dalla pescata che la ricerca ha già visto, ma dalla media di più mescolate.
- **Regola**: quando un risultato dipende dal caso si controlla che il caso ci sia davvero. Prove: `test_il_mazzo_e_mescolato` e `Pescate`.

## 11. Il programma consigliava di esporsi a Droll senza motivo

- **Cosa è successo**: con Macchina Tombola e Scudo della Dinastia del Millennio in mano consigliava prima Macchina Tombola. Droll in risposta portava il campo da 21,5 a 8,0. Con Scudo per primo il campo vale 20,7 e Droll non toglie niente.
- **Come ce ne siamo accorti**: l'ha segnalato l'autore, che gioca Scudo per primo.
- **Correzione**: di due ordini che portano allo stesso campo la ricerca ne teneva uno solo, scelto prima di provare le handtrap. Ora gli ordini diversi si provano davvero, e ogni perdita pesa quanto è probabile quella handtrap.
- **Regola**: una scelta tra due linee si fa dopo averle provate, non con una stima fatta prima. Prova: `test_prima_la_mossa_che_spegne_droll`.
