# Yu-Gi-Oh Simulacrum

Italiano · [English](README.en.md)

Dai al programma un mazzo di Yu-Gi-Oh! e una mano: lui prova le giocate del primo turno con il motore di EDOPro e disegna la linea migliore come un fiume di carte.

![La linea consigliata: sette giocate unite da un nastro blu che si allarga, la quinta evocazione segnata e un ramo rosso che mostra cosa resta dopo Nibiru](immagini/linea.webp)

- **Nastro blu**: è la linea. In ogni punto è largo quanto vale il campo in quel momento.
- **Nastro rosso**: l'avversario ti ferma in quel punto, e questa è la miglior giocata che ti resta.
- **Quinta evocazione**: la carta da cui l'avversario può usare Nibiru è segnata.
- **Gioca**: provi tu la mano sul Terreno, con o senza handtrap avversarie, e confronti la tua linea con quella del programma.
- **Statistiche**: quante mani fanno campo, quante sono brick, quante reggono un'interruzione, e se una versione del mazzo è migliore di un'altra.
- **Italiano e inglese**: pagina, nomi e testi delle carte. La lingua si cambia in alto a destra.

## Avvio su Windows

1. Installa [Python](https://www.python.org/downloads/) 3.8 o successivo, a 64 bit. Non servono altri pacchetti.
2. Scarica `yu-gi-oh-simulacrum-windows.zip` dalla pagina Releases ed estrailo.
3. Fai doppio clic su `Avvia.bat`. Il programma si apre nel browser: lascia aperta la finestra nera.

Il programma risponde solo al tuo computer. Usa Internet soltanto per scaricare l'immagine di una carta la prima volta che appare.

## Uso

**Importare un mazzo.** Premi "Importa" e scegli un file, oppure trascinalo sulla pagina, oppure incollalo con Ctrl+V. Vanno bene:

- uno o più screenshot del mazzo;
- un file `.ydk`;
- un elenco, una carta per riga, con i nomi in italiano o in inglese (`3 Drago Bianco Occhi Blu`).

Le carte di cui il riconoscimento non è sicuro appaiono in rosso: cliccale e scegli quella giusta. La volta dopo quell'illustrazione sarà riconosciuta da sola.

**I tuoi mazzi.** "Salva" li mette nella cartella `decks/`, sul tuo computer. Git li ignora: nella repo c'è solo il mazzo di esempio.

**Calcolare.** Clicca le carte del mazzo per metterle in mano, poi premi "Calcola". Con il tasto destro su una carta del mazzo vedi il testo e quanto vale; puoi cambiare i numeri e ricalcolare.

**Leggere la linea.** Sotto ogni carta c'è chi può fermarla e quanto perdi. Clicca un'interruzione per aprire o chiudere la sua seconda strada; "Tutte le strade" le apre insieme.

**Pescate e altri effetti a caso.** Una giocata che pesca viene riprovata con il mazzo mescolato in modi diversi: 4, 6 o 10 volte, secondo la precisione. Il grafo mostra la pescata più vicina alla media, e in fondo trovi la media, il minimo e il massimo.

**Handtrap attese.** In alto a destra dici quanti avversari su 100 giocano ogni handtrap. Il programma prova la stessa giocata in ordini diversi e consiglia quella che, in media, ti lascia di più.

**Muoversi nel grafo.** Trascina lo sfondo per spostarti, usa la rotella per lo zoom, trascina una carta per spostarla.

**Giocare una mano.** In "Gioca" metti in mano le carte che vuoi, oppure pescane cinque. Le carte con il bordo dorato si possono usare: cliccane una per vedere che cosa può fare. Il motore accetta solo mosse legali.

- **Tornare indietro**: "Annulla" o Ctrl+Z tolgono l'ultima mossa; cliccando una mossa nell'elenco a destra torni a prima di quella mossa.
- **Handtrap avversarie**: con "Decido io" il programma si ferma ogni volta che l'avversario può rispondere, e scegli se e con che cosa.
- **Confronto**: in alto il tuo nastro cresce davanti a quello del programma. "Che cosa farebbe il programma?" cerca la continuazione migliore da dove sei.
- **A fine turno**: "Fine turno" posiziona da solo le Trappole e le Magie Rapide rimaste in mano. Poi "Provala contro le handtrap" mette la tua linea accanto a quelle del programma e mostra quanto perdi a ogni interruzione.

![La modalità Gioca: Sunrise e Stratos sul Terreno, quattro carte in mano, e il programma chiede se l'avversario risponde a Stratos con Fioritura, Veiler, Impermanenza o Ghost Ogre](immagini/gioca.webp)

**Simulare molte mani.** In "Statistiche" scegli quante mani e premi "Simula". Il programma pesca le mani, gioca il primo turno di ognuna e prova a fermarla nel punto peggiore. Clicca una barra per vedere la linea di quella mano.

![La statistica su 100 mani del mazzo di esempio: 70 fanno campo e 6 reggono anche la peggiore interruzione, con una barra per ogni mano](immagini/statistiche.webp)

**Confrontare due versioni.** In "Confronta con" scegli un altro mazzo salvato, oppure lo stesso mazzo con qualche scambio. Le due versioni pescano le stesse mani, tranne le carte cambiate. Il programma dice quanto cambia il campo e con quale margine d'errore; se la differenza è troppo piccola per vederla, lo dice.

## Limiti

- Calcola solo il primo turno di chi comincia.
- Prova una sola interruzione alla volta: Fioritura di Cenere, Droll, Impermanenza Infinita, Ghost Ogre e Nibiru. Maxx "C" è soltanto segnalata.
- Il valore di un campo è una stima ricavata dal testo delle carte.
- Le mosse sono legali secondo EDOPro, ma nei mazzi con combo lunghe la linea migliore in assoluto può sfuggire.
- La simulazione usa la precisione rapida. Serve a confrontare mazzi, non a trovare la linea migliore di una mano.
- Una pescata si giudica da poche mescolate: due linee con valori vicini possono scambiarsi di posto con altre pescate.
- In italiano le etichette più insolite degli effetti dicono solo l'azione, per esempio "Distruggi…". Le carte mai uscite in italiano restano in inglese.
- In "Gioca" il programma sceglie da solo la zona del Terreno in cui va una carta e, se un effetto lo chiede, il nome da dichiarare. L'avversario non può rispondere con Maxx "C".
- Il riconoscimento funziona sugli screenshot. Le foto di carte vere non sono ancora supportate.

## Costruire dai sorgenti

Servono Git e Python su Linux o Windows a 64 bit. Le versioni di motore, script e archivio sono fissate in `strumenti/costruisci.py`.

```
pip install -r strumenti/requisiti.txt
python strumenti/costruisci.py
python app.py
```

Le prove si lanciano con `python -m unittest discover -s prove -v`; i dettagli sono in [`test/`](test/README.md).

## Come è fatto

| Parte | Cosa fa |
|---|---|
| `engine.py` | Parla con il motore: gioca un turno ed espone ogni decisione |
| `search.py` | Cerca le linee e le seconde strade, simula molte mani |
| `gioca.py` | Porta avanti un duello scelta per scelta, per la modalità Gioca |
| `etichette.py` | Traduce in italiano le etichette degli effetti |
| `app.py` | Servizio locale, mazzi e importazione |
| `web/index.html`, `web/stile.css` | La pagina e il suo aspetto, con tema chiaro e scuro |
| `web/lingua.js` | Tutti i testi della pagina, in italiano e in inglese |
| `web/grafo.js` | La linea come fiume di carte |
| `web/gioca.js` | Il Terreno, la mano e le scelte di chi gioca |
| `web/statistica.js` | Simulazione di molte mani e confronto |
| `web/mazzo.js` | Mazzo, mano, dettagli delle carte e importazione |
| `web/riconosci.js` | Riconosce le carte in uno screenshot |
| `strumenti/` | Costruiscono motore, archivio, impronte e pacchetto |

Lo storico del progetto è in cinque cartelle: [`errori/`](errori/README.md), [`piano/`](piano/README.md), [`idea/`](idea/README.md), [`test/`](test/README.md) e [`analisi/`](analisi/README.md).

## Licenza e crediti

Il codice è distribuito con licenza [AGPL-3.0](LICENSE), la stessa del motore che usa.

- Motore: [ygopro-core](https://github.com/edo9300/ygopro-core) di edo9300, AGPL-3.0.
- Script delle carte: [CardScripts](https://github.com/ProjectIgnis/CardScripts) di Project Ignis, AGPL-3.0.
- Archivio delle carte: [BabelCDB](https://github.com/ProjectIgnis/BabelCDB) di Project Ignis.
- Testi italiani delle carte: [IgnisMulti](https://github.com/Team13fr/IgnisMulti) di Team13fr.
- Nomi italiani e immagini: [YGOPRODeck](https://ygoprodeck.com/). Il programma scarica le immagini quando servono; nella repo le carte appaiono solo nei tre screenshot di questa pagina e in quelli della pagina inglese.
- Carattere: [Commissioner](https://github.com/kosbarts/Commissioner) di Kostas Bartsokas, licenza SIL Open Font 1.1, in `web/font/`.

Yu-Gi-Oh! e i testi delle carte appartengono ai rispettivi proprietari. Questo è un progetto di appassionati, senza legami con Konami.
