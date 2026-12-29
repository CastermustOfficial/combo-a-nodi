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

## 12. Le carte al Cimitero non valevano niente

- **Cosa è successo**: Cuore degli Occhi Blu restava in mano a fine turno. Dal Cimitero può rimuovere un mostro dell'avversario, ma per il programma scartarlo voleva solo dire perdere una carta. In più attivava prima Spaccatura Dimensionale, con cui Cuore sarebbe stato bandito.
- **Come ce ne siamo accorti**: l'autore ha provato una mano del suo mazzo e ha segnalato che tenerlo in mano non ha senso.
- **Correzione**: ogni carta ha un quinto valore, quello al Cimitero, stimato dagli effetti che funzionano mentre è già lì. Con Necrovalle attiva vale zero. Sulla stessa mano la linea ora scarta Cuore prima di Spaccatura.
- **Regola**: una zona che il motore conosce e il punteggio ignora va dichiarata o contata. Prove: `Cimitero`.

## 13. Il programma annullava le proprie carte

- **Cosa è successo**: tra le linee proposte ce n'era una in cui L'Inarrestabile Exodia Incarnato annullava la Spaccatura Dimensionale appena attivata dallo stesso giocatore.
- **Come ce ne siamo accorti**: rileggendo la seconda linea della mano dell'errore 12.
- **Correzione**: in risposta a un proprio effetto le carte che annullano non vengono più proposte.
- **Regola**: dopo una correzione si leggono tutte le linee, non solo quella consigliata. Prova: `test_non_annulla_le_proprie_carte`.

## 14. Droll spariva quando la mossa dopo rispondeva alla ricerca

- **Cosa è successo**: Verga del Mago aggiungeva Dark Magical Curtain, attivata subito dopo. Droll può rispondere in quel momento, ma nel grafo non compariva. Il programma guardava Droll soltanto a catena vuota, e lì la carta appena attivata aveva già aperto una nuova catena.
- **Come ce ne siamo accorti**: l'autore ha chiesto se in quella linea l'avversario non potesse usare Droll.
- **Correzione**: Droll è contata anche in catena, se arriva subito dopo la ricerca. La stessa domanda valeva per Future Silence, dove invece la risposta è no: era attivata in Draw Phase, e lì Droll non può rispondere. La pagina non lo diceva: ora la fase è scritta sulla mossa.
- **Regola**: quando il motore offre una risposta e il programma la scarta, la ragione va scritta e provata. Prove: `test_droll_in_catena` e `test_droll_non_risponde_in_draw_phase`.

## 15. Veiler e Impermanenza annullavano la copia sbagliata

- **Cosa è successo**: con due Stratos sul Terreno, se l'avversario fermava il secondo il programma prendeva di mira il primo. L'effetto si risolveva lo stesso e l'interruzione sembrava innocua.
- **Come ce ne siamo accorti**: rileggendo il codice per descrivere la modalità Gioca.
- **Correzione**: il bersaglio è la copia che si è appena attivata, riconosciuta dalla sua zona e non solo dal nome.
- **Regola**: una carta in gioco si indica con la zona, mai solo con il codice. Prova: `test_ferma_la_copia_giusta`.

## 16. Le mani che servono per vedere una differenza non comparivano mai

- **Cosa è successo**: nel confronto tra due mazzi la frase "servirebbero circa 400 mani per confermarla" era attaccata al caso sbagliato, quello in cui tutte le mani finiscono allo stesso modo. Lì il numero non esiste, quindi la frase non poteva uscire.
- **Come ce ne siamo accorti**: traducendo i testi in inglese, dove ogni frase va messa accanto al suo caso.
- **Correzione**: la frase accompagna una differenza misurata che il margine d'errore copre ancora, se bastano al massimo 1000 mani.
- **Regola**: un messaggio con una condizione ha una prova in cui compare e una in cui non compare. Prova: `test_mani_che_servono`.

## 17. All'apertura la mano copriva il testo

- **Cosa è successo**: prima del primo calcolo la zona della mano stava a metà pagina, sopra "Che cosa fa questa mano?". La riga delle linee è nascosta finché non c'è un risultato, e il resto saliva di un posto nella griglia. Nella vista Gioca il Terreno copriva di qualche punto il nastro in alto.
- **Come ce ne siamo accorti**: guardando le schermate fatte per controllare l'inglese. Le schermate di prima erano tutte con una linea già calcolata.
- **Correzione**: ogni parte ha la sua riga fissa, e l'altezza delle zone tiene conto di tutto lo spazio occupato dal resto.
- **Regola**: si guarda anche la pagina vuota, che è la prima che si vede. Prova: `test_pagina_vuota_in_ordine`.

## 18. Ogni tanto la pagina restava vuota

- **Cosa è successo**: su Windows la CI è fallita una volta sola, su codice che poco prima era passato. In una prova la pagina non era mai comparsa. Il servizio locale teneva in attesa solo 5 connessioni, il valore di partenza di Python, e Windows rifiuta quelle in più. La pagina chiede molti file insieme: se viene rifiutato uno dei suoi moduli, non parte.
- **Come ce ne siamo accorti**: la Release 0.5.0 non è stata pubblicata. Sul PC dell'autore, con il servizio fermo e 20 connessioni insieme, ne venivano rifiutate 15; con il processore occupato, 6 pagine su 20 non partivano. Con 128 posti nessuna connessione è stata rifiutata e tutte le pagine sono partite.
- **Correzione**: 128 connessioni in attesa. In più, se il browser chiude prima di aver ricevuto la risposta, il servizio non riempie più la finestra nera di errori.
- **Regola**: una prova che fallisce solo qualche volta non si rilancia e basta: prima si cerca il perché. Prove: `test_molte_connessioni_insieme` e `test_chi_chiude_prima_non_e_un_guasto`.
