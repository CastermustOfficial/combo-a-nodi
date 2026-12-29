# Analisi

Le decisioni prese, con le prove che le sostengono.

## Usare il motore di EDOPro invece di riscrivere le regole

Le regole delle carte sono già scritte negli script di Project Ignis: 13.857 file, tra quelli delle singole carte e quelli comuni, che qui vengono precompilati. Il programma non contiene regole sue, quindi una linea trovata è legale per EDOPro.

Anche i rischi vengono dal motore. L'avversario ha in mano Fioritura di Cenere, Droll, Effect Veiler, Impermanenza Infinita, Ghost Ogre, Maxx "C" e Nibiru: a ogni mossa il motore dice da solo quali può usare. Così emerge, senza scriverlo da nessuna parte, che Spaccatura Dimensionale impedisce Droll e che Fioritura non ferma Polimerizzazione. Lo controlla `test_motore.py`.

## Come cerca le linee

1. Da ogni decisione di Main Phase si provano tutte le scelte. Si tengono le situazioni migliori (16 con la precisione normale) e si riparte da quelle.
2. Ogni situazione si raggiunge rigiocando il duello dall'inizio, perché il motore non sa copiare un duello in corso. Il duello resta però aperto finché la strada è una sola: si riparte da capo soltanto per le alternative.
3. Per ogni mossa che può essere fermata si rigioca la linea, si usa davvero quella carta contro il giocatore e si cerca di nuovo da lì.
4. Prima di scegliere, le linee migliori si provano anche in altri ordini: si anticipano una, due o tre mosse di fila, se così cambia chi si espone per primo. Serve perché, di due ordini che portano allo stesso campo, la ricerca ne tiene uno solo.
5. La linea consigliata è quella con il **valore atteso** più alto: il campo finale, meno quello che si perde con ogni handtrap usata nel momento peggiore, pesato per la probabilità di trovarsela contro. A parità vince l'ordine che lascia meno occasioni all'avversario.

**Quanto è probabile una handtrap.** Si parte da quanto è giocata in Master Duel ai ranghi più alti, dalla [rilevazione del 4 dicembre 2026](https://www.masterduelmeta.com/articles/news/december-04-2026/card-usage-update/): Fioritura e Droll oltre l'80%, Impermanenza oltre il 40%, Ghost Ogre oltre il 30%, Effect Veiler oltre il 25%. I valori di partenza sono 90, 80, 55, 35 e 20: il 55 mette insieme Impermanenza ed Effect Veiler, che fermano le stesse mosse, e il 20 di Nibiru è una stima, perché in quell'elenco non compare. Ognuno si moltiplica per 33,8%, la probabilità di avere almeno una di 3 copie tra 5 carte su 40. Nella pagina si possono cambiare.

**Un esempio di ordine.** Mano con Macchina Tombola, Scudo della Dinastia del Millennio e Necrovalle:

| Prima mossa | Campo | Con Fioritura | Con Droll | Con Ghost Ogre |
|---|---|---|---|---|
| Macchina Tombola | 21,5 | 19,2 | 8,0 | 18,7 |
| Scudo | 20,7 | 18,4 | 20,7 | 17,9 |

Scudo per primo costa 0,8 punti e rende inutile Droll, perché quando può entrare Ankh del Millennio è già in mano.

**Un esempio di seconda strada.** Mazzo di esempio, mano con E - Emergenza, Rinforzi dell'Esercito, Soldato Liquido, Polimerizzazione e Giudizio Solenne: se Fioritura ferma E - Emergenza, la ricerca passa a Rinforzi dell'Esercito e il campo scende solo da 13,3 a 13,0.

## Le carte al Cimitero

Alcune carte servono mentre sono già al Cimitero. Il quinto valore di ogni carta si ricava dal testo:

- **2,5** se un suo effetto funziona dal Cimitero e riguarda l'avversario: vale come una handtrap in mano;
- **0,9** se funziona dal Cimitero ma non riguarda l'avversario;
- **0** negli altri casi. Gli effetti che partono quando la carta arriva al Cimitero non contano: hanno già fatto il loro lavoro.

Con Necrovalle scoperta il Cimitero vale zero.

**Un esempio.** Mano con Cuore degli Occhi Blu, Spaccatura Dimensionale, Scudo della Dinastia del Millennio, Ankh del Millennio e Il Drago Alato di Ra - Modalità Sfera. Prima Cuore restava in mano e il campo valeva 21,5. Ora la linea scarta Cuore, che va al Cimitero e prende un secondo Ankh, e solo dopo attiva Spaccatura: 23,7. Se Fioritura ferma Cuore non viene aggiunta nessuna carta, quindi Droll non può rispondere, e da Spaccatura in poi non può più entrare: restano 23,4.

## La modalità Gioca

1. **Niente in memoria.** Ogni richiesta porta con sé tutte le scelte fatte, e il duello viene rigiocato dall'inizio. Così annullare una mossa vuol dire mandarne una in meno, e non può restare niente di sbagliato in sospeso. In 160 partite a caso su quattro mazzi la risposta più lenta è arrivata in 22 millisecondi.
2. **Tutte le scelte.** La ricerca salta le scelte che portano allo stesso risultato; chi gioca le vede tutte, comprese le posizioni e i mostri posizionati coperti. Restano automatici la zona del Terreno e il nome da dichiarare, quando un effetto lo chiede.
3. **L'avversario.** Con "Decido io" la partita si ferma soltanto quando il motore gli offre una handtrap in risposta a una carta di chi gioca. Impermanenza ed Effect Veiler prendono di mira quella carta.
4. **Il confronto è alla pari.** La linea giocata a mano passa dalle stesse funzioni che valutano e mettono alla prova quelle del programma.

## Le due lingue

1. **Un dizionario solo.** Tutti i testi della pagina stanno in `web/lingua.js`, con italiano e inglese uno accanto all'altro. Il servizio manda codici, non frasi: così la lingua si cambia all'istante, anche con una linea aperta o una partita in corso, senza rifare nessun conto. La prima volta vale la lingua del browser: italiano per chi ce l'ha, inglese per tutti gli altri.
2. **I testi delle carte.** L'archivio di Project Ignis è solo in inglese. I testi italiani vengono da IgnisMulti e, dove mancano, da YGOPRODeck: li hanno 13.693 carte su 14.506. Le altre non sono ancora tradotte in nessuna delle due fonti, e restano in inglese. Il programma continua a stimare i valori dal testo inglese, quindi la lingua non cambia nessun risultato.
3. **Gli archetipi.** I nomi tra virgolette compaiono nello stesso ordine nei testi delle due lingue. Confrontandoli carta per carta si ottengono 7.481 coppie, come "Blue-Eyes" e "Occhi Blu"; vale la traduzione usata nella maggioranza delle carte.
4. **Le etichette degli effetti.** Sono quelle del menu "Attiva: …", e in italiano non le ha nessuna fonte. Sono scritte quasi sempre con le stesse formule, quindi `etichette.py` le traduce pezzo per pezzo. Quelle lunghe sono spesso una frase del testo della carta: allora si prende la frase corrispondente del testo italiano. Se una parte resta sconosciuta si dice solo l'azione, con i puntini.

**Misura** del 29/12/2026. Gli script usano un'etichetta come scelta in 17.358 punti: il 73,7% è tradotto per intero, l'1,1% resta senza etichetta e nel resto si legge soltanto l'azione. In nessun caso l'etichetta è metà in italiano e metà in inglese.

## Le pescate

Il motore non mescola il mazzo da solo: lo fa il programma prima di cominciare, con un seme fisso, così la stessa mano dà sempre lo stesso risultato.

Mescolare non basta. La ricerca prova tutte le strade e vede già le carte che pescherà, quindi sceglierebbe la pescata quando è fortunata. Per questo:

1. Il programma riconosce dove comincia il caso: una pescata, carte rivelate dalla cima del mazzo, carte prese a caso, monete e dadi. Una ricerca non conta, e nemmeno una scelta a caso tra carte uguali.
2. Le scelte fatte fin lì restano, il mazzo si mescola in 6 modi nuovi (4 con la precisione rapida, 10 con l'accurata) e il seguito si cerca di nuovo ogni volta. La pescata della ricerca iniziale non entra nella media.
3. La giocata vale la media. Nel grafo si vede la pescata più vicina alla media, con il minimo e il massimo.
4. Accanto resta la linea migliore senza pescare, quando è tra le prime.

Nella simulazione le mescolate di prova sono 3. Se la giocata che pesca conviene in media, per quella mano vale la prima delle tre, non la migliore.

## Dove andava il tempo

Misure del 26/12/2026 con un solo processo, prima della versione 0.3.0: il mazzo non era ancora mescolato, e i valori dei campi non si confrontano con quelli di oggi.

1. Circa il 70% del tempo serviva a creare i duelli, non a giocarli. Per questo sono arrivati prima i duelli tenuti aperti, un mazzo avversario di 10 carte invece di 30 e un gestore della memoria fatto apposta per gli script. A parità di risultato la mano dell'esempio è passata da 8,1 a 5,4 secondi.
2. Gli stati uguali raggiunti in ordine diverso sono dal 25 al 35% e la ricerca li scartava già. Mancava lo stesso controllo sulle seconde strade: ora, se due interruzioni portano allo stesso stato, il seguito si cerca una volta sola e poi si rigioca per verifica. In tre mani di prova le ricerche passano da 25 a 18, da 18 a 11 e da 22 a 11.
3. Con lo spareggio corretto (errore 9) la ricerca prova più strade: la stessa mano richiede 2.846 sequenze e circa 12 secondi. Più processori si dividono il lavoro.
4. Tenere più situazioni aperte aiuta poco in media: su 30 mani il campo passa da 11,82 con 16 a 11,93 con 32. Su una mano singola può contare: in quella dell'esempio 64 situazioni trovano una linea da 15,8 invece di 13,4. Per questo la precisione accurata ora ne tiene 64, il doppio di prima.

## Nibiru

Il programma conta le Evocazioni Normali e Speciali del turno, come fa la carta. Il motore offre Nibiru all'avversario dalla quinta in poi, in ogni finestra: si provano la prima e l'ultima, perché la prima ferma lo sviluppo e l'ultima toglie di più. Sulla mano con Cambio di Maschera, Soldato Liquido, Giara della Dualità, Un Eroe Sopravvive e Fusione Miracolo il campo passa da 14,7 a 4,0.

## La simulazione di molte mani

- **Quanto costruisce una mano**: il valore del campo finale meno quello che si avrebbe passando subito il turno. Così una mano piena di handtrap non sembra una buona partenza solo perché le handtrap valgono qualcosa.
- **Fa campo**: costruisce almeno la soglia. In partenza la soglia è un terzo di quanto costruisce una mano buona (il terzo quartile), arrotondata al mezzo punto; si può spostare. Sotto la soglia la mano è un brick.
- **Regge**: dopo l'interruzione che fa più male, ne resta ancora almeno la soglia.
- **Margine delle quote**: intervallo di Wilson al 95%, che resta valido anche con poche mani e quote vicine a 0 o a 100.
- **Confronto**: ogni posto del mazzo riceve un numero a caso che dipende solo dal posto e dalla mano. Due versioni pescano quindi le stesse carte, tranne quelle cambiate, e il caso pesa molto meno. Il margine è 1,96 volte l'errore standard delle differenze mano per mano.

**Misura** del 27/12/2026. 100 mani del mazzo di esempio, precisione rapida: 70 fanno campo, 30 sono brick, 6 reggono la peggiore interruzione. Campo medio 12,3, che scende a 8,2. Con un solo processo sono serviti 744 secondi. Nelle prime 12 mani contare Droll anche in catena ha allungato il calcolo del 15% rispetto alla versione 0.3.0, senza cambiare nessun campo.

## Come riconosce le carte in uno screenshot

1. **Riquadri.** Le carte di Master Duel hanno un bordo grigio su fondo scuro. Si prende il minimo dei tre canali, si cercano le zone chiare collegate e si tiene il gruppo più numeroso con le proporzioni di una carta e la stessa misura.
2. **Impronta.** La parte dell'illustrazione che i badge non coprono diventa una griglia di 16×14 punti a colori, a media nulla.
3. **Confronto.** Correlazione normalizzata con 14.454 impronte di 14.277 carte. Le 40 migliori si riprovano con piccoli spostamenti, per allineare bene.
4. **Dubbio.** Una carta è sicura con almeno 0,80 di somiglianza e 0,08 di vantaggio sulla seconda.

Per gli screenshot la correlazione normalizzata basta: le carte sono dritte e tutte della stessa misura. RANSAC servirà per le foto, dove va stimata la prospettiva.

**Misura su 5 screenshot veri di Master Duel, 168 carte, 3 formati diversi:**

| | Riquadri trovati | Sicure | Da controllare |
|---|---|---|---|
| Solo illustrazioni stampate | 168 su 168 | 153 | 15 |
| Con le 8 illustrazioni di Master Duel | 168 su 168 | 166 | 2 |

Nessuna delle carte sicure era sbagliata: la somiglianza più bassa tra quelle giuste è 0,89, la più alta tra le seconde classificate è 0,72. Le 8 illustrazioni aggiunte vengono da uno di questi screenshot, quindi per le sue 10 carte la seconda riga non è una prova indipendente; lo è per le altre 3, che stanno in uno screenshot diverso. Questi screenshot non sono nella repo perché mostrano mazzi personali.

## Licenza AGPL-3.0

Il programma carica il motore di edo9300 e distribuisce gli script di Project Ignis, entrambi AGPL-3.0. La stessa licenza per tutto il progetto è la scelta che li rispetta senza dubbi.
