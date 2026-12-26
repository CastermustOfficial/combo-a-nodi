# Combo a nodi

Dai al programma un mazzo di Yu-Gi-Oh! e una mano: lui prova le giocate del primo turno con il motore di EDOPro e disegna la linea migliore come un grafo, con le immagini delle carte.

- **Oro**: una carta porta all'altra.
- **Rosso**: l'avversario ti ferma in quel punto, e questa è la miglior giocata che ti resta.
- **Ordine**: la linea consigliata tiene conto sia del campo finale sia di quanto regge se viene fermata.

## Avvio su Windows

1. Installa [Python](https://www.python.org/downloads/) 3.8 o successivo, a 64 bit. Non servono altri pacchetti.
2. Scarica `combo-a-nodi-windows.zip` dalla pagina Releases ed estrailo.
3. Fai doppio clic su `Avvia.bat`. Il programma si apre nel browser: lascia aperta la finestra nera.

Il programma risponde solo al tuo computer. Usa Internet soltanto per scaricare l'immagine di una carta la prima volta che appare.

## Uso

**Importare un mazzo.** Premi "Importa" e scegli un file, oppure trascinalo sulla pagina, oppure incollalo con Ctrl+V. Vanno bene:

- uno o più screenshot del mazzo;
- un file `.ydk`;
- un elenco, una carta per riga, con i nomi in italiano o in inglese (`3 Drago Bianco Occhi Blu`).

Le carte di cui il riconoscimento non è sicuro appaiono in rosso: cliccale e scegli quella giusta. La volta dopo quell'illustrazione sarà riconosciuta da sola.

**I tuoi mazzi.** "Salva" li mette nella cartella `decks/`, sul tuo computer. Git li ignora: nella repo c'è solo il mazzo di esempio.

**Calcolare.** Clicca le carte del mazzo per metterle in mano, poi premi "Calcola". Con il tasto destro su una carta vedi il testo e quanto vale; puoi cambiare i numeri e ricalcolare.

**Muoversi nel grafo.** Trascina lo sfondo per spostarti, usa la rotella per lo zoom, trascina la barra di un nodo per spostarlo.

## Limiti

- Calcola solo il primo turno di chi comincia.
- Prova una sola interruzione alla volta: Fioritura di Cenere, Droll, Impermanenza Infinita e Ghost Ogre. Maxx "C" è soltanto segnalata.
- Il valore di un campo è una stima ricavata dal testo delle carte.
- Le mosse sono legali secondo EDOPro, ma nei mazzi con combo lunghe la linea migliore in assoluto può sfuggire.
- Le pescate dipendono dall'ordine del mazzo, che è fisso: sono segnate come "a caso".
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
| `search.py` | Cerca le linee, le seconde strade e l'ordine migliore |
| `app.py` | Servizio locale, mazzi e importazione |
| `web/index.html` | La pagina |
| `web/riconosci.js` | Riconosce le carte in uno screenshot |
| `strumenti/` | Costruiscono motore, archivio, impronte e pacchetto |

Lo storico del progetto è in cinque cartelle: [`errori/`](errori/README.md), [`piano/`](piano/README.md), [`idea/`](idea/README.md), [`test/`](test/README.md) e [`analisi/`](analisi/README.md).

## Licenza e crediti

Il codice è distribuito con licenza [AGPL-3.0](LICENSE), la stessa del motore che usa.

- Motore: [ygopro-core](https://github.com/edo9300/ygopro-core) di edo9300, AGPL-3.0.
- Script delle carte: [CardScripts](https://github.com/ProjectIgnis/CardScripts) di Project Ignis, AGPL-3.0.
- Archivio delle carte: [BabelCDB](https://github.com/ProjectIgnis/BabelCDB) di Project Ignis.
- Nomi italiani e immagini: [YGOPRODeck](https://ygoprodeck.com/). Le immagini non sono incluse nella repo.

Yu-Gi-Oh! e i testi delle carte appartengono ai rispettivi proprietari. Questo è un progetto di appassionati, senza legami con Konami.
