# Analisi

Le decisioni prese, con le prove che le sostengono.

## Usare il motore di EDOPro invece di riscrivere le regole

Le regole delle carte sono già scritte negli script di Project Ignis: 13.857 file, tra quelli delle singole carte e quelli comuni, che qui vengono precompilati. Il programma non contiene regole sue, quindi una linea trovata è legale per EDOPro.

Anche i rischi vengono dal motore. L'avversario ha in mano Fioritura di Cenere, Droll, Effect Veiler, Impermanenza Infinita, Ghost Ogre, Maxx "C" e Nibiru: a ogni mossa il motore dice da solo quali può usare. Così emerge, senza scriverlo da nessuna parte, che Spaccatura Dimensionale impedisce Droll e che Fioritura non ferma Polimerizzazione. Lo controlla `test_motore.py`.

## Come cerca le linee

1. Da ogni decisione di Main Phase si provano tutte le scelte. Si tengono le situazioni migliori (16 con la precisione normale) e si riparte da quelle.
2. Ogni situazione si raggiunge rigiocando il duello dall'inizio, perché il motore non sa copiare un duello in corso. Il duello resta però aperto finché la strada è una sola: si riparte da capo soltanto per le alternative.
3. Per ogni mossa che può essere fermata si rigioca la linea, si usa davvero quella carta contro il giocatore e si cerca di nuovo da lì.
4. La linea consigliata ha il punteggio `0,55 × campo + 0,45 × campo nel caso peggiore`. A parità di campo vince l'ordine che lascia meno occasioni all'avversario; il peso di questo spareggio è al massimo 0,17 punti a mossa.

I pesi 0,55 e 0,45 sono una scelta, non una misura: vanno calibrati quando ci saranno risultati di partite vere.

**Un esempio di seconda strada.** Mazzo di esempio, mano con E - Emergenza, Rinforzi dell'Esercito, Soldato Liquido, Polimerizzazione e Giudizio Solenne: se Fioritura ferma E - Emergenza, la ricerca passa a Rinforzi dell'Esercito e il campo vale ancora 14,5, contro 13,4 senza interruzione. Vale di più solo perché le due strade pescano carte diverse con Soldato Liquido: le pescate sono il primo motivo per non fidarsi di una differenza piccola tra due linee.

## Dove andava il tempo

Misure del 26/12/2026 con un solo processo.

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

**Misura.** 100 mani del mazzo di esempio, precisione rapida: 74 fanno campo, 26 sono brick, 6 reggono la peggiore interruzione. Campo medio 13,0, che scende a 8,3. Con un solo processo servono circa 4 minuti.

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

Nessuna delle carte sicure era sbagliata: la somiglianza più bassa tra quelle giuste è 0,89, la più alta tra le seconde classificate è 0,72. Le 8 illustrazioni aggiunte vengono da uno di questi screenshot, quindi per le sue 10 carte la seconda riga non è una prova indipendente; lo è per le altre 3, che stanno in uno screenshot diverso. Gli screenshot non sono nella repo perché contengono illustrazioni protette.

## Licenza AGPL-3.0

Il programma carica il motore di edo9300 e distribuisce gli script di Project Ignis, entrambi AGPL-3.0. La stessa licenza per tutto il progetto è la scelta che li rispetta senza dubbi.
