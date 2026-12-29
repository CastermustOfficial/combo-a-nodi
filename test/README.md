# Prove

Le prove sono in `prove/`. Servono `bin/` e `data/`, creati da `strumenti/costruisci.py`.

```
python -m unittest discover -s prove -v
```

| Suite | Cosa controlla | Cosa serve |
|---|---|---|
| `test_motore.py` | Chi può rispondere a quale mossa: Fioritura ferma una ricerca ma non Polimerizzazione, Spaccatura spegne Droll, un effetto annullato non fa nulla, Droll risponde anche in catena. Il mazzo è mescolato, e una ricerca non è scambiata per una pescata | Motore e script |
| `test_ricerca.py` | Risultato e ordine delle linee, seconde strade, trappole a fine turno, risultati ripetibili, annullamento, conto delle evocazioni e Nibiru, cache degli stati uguali, pescate giudicate da più mescolate, ordine delle mosse contro Droll, handtrap attese, carte che valgono al Cimitero | Motore e script |
| `test_gioca.py` | Partite a caso: il motore accetta ogni scelta mostrata, tornare indietro riporta esattamente lì, la linea finita vale quanto quella rigiocata. L'avversario risponde solo quando può e ferma la copia giusta, finestre di risposta, consiglio e giudizio. Le scelte arrivano come codici, e le etichette in due lingue | Motore e script |
| `test_etichette.py` | Le formule tradotte per intero, le frasi prese dal testo della carta e, su tutto l'archivio, nessuna etichetta metà in italiano e metà in inglese | Archivio |
| `test_simulazione.py` | Mani ripetibili, varianti allineate carta per carta, risultati già calcolati riusati, avanzamento, valori coerenti | Motore e script |
| `test_programma.py` | Elenchi e `.ydk`, nomi dei file, servizio locale, anche con molte connessioni insieme o chiuse a metà, file della pagina e immagini dei README nel pacchetto, i due README con la stessa struttura, ricerca e testi in due lingue, errori come codici, illustrazioni imparate, un calcolo completo, una simulazione, una partita a mano | Motore e script |
| `test_costruzione.py` | Ogni carta del mazzo di esempio ha script, impronta e testo italiano; i nomi tra virgolette si ritrovano nelle due lingue; la zona dell'illustrazione è la stessa in Python e nella pagina | Archivio e impronte |
| `test_pagina.py` | La pagina in Chrome: niente si copre o esce dallo schermo, cambio di lingua immediato, dizionario completo; importare con file, trascinando e incollando, correggere una carta, calcolare, aprire una seconda strada, avviso sulla quinta evocazione, statistica, confronto con uno scambio, margini d'errore, mani che servono, pescate, handtrap attese, una mano giocata con Droll in risposta, tema | `playwright` e Chrome |

Lo screenshot di `test_pagina.py` è finto: contiene le impronte ingrandite al posto delle illustrazioni, così le prove non hanno bisogno di immagini protette. Se mancano `playwright` o Chrome, in locale quella suite viene saltata; nella CI invece fallisce.

La CI (`.github/workflows/prove.yml`) costruisce tutto da zero su Linux, lancia le prove, crea il pacchetto per Windows e ripete le prove su Windows con la DLL di quel pacchetto. Un tag `v*` pubblica il pacchetto nelle Releases, solo se tutto è verde.
