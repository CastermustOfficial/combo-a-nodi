# Analisi

Le decisioni prese, con le prove che le sostengono.

## Usare il motore di EDOPro invece di riscrivere le regole

Le regole delle carte sono già scritte negli script di Project Ignis: 13.857 file, tra quelli delle singole carte e quelli comuni, che qui vengono precompilati. Il programma non contiene regole sue, quindi una linea trovata è legale per EDOPro.

Anche i rischi vengono dal motore. L'avversario ha in mano Fioritura di Cenere, Droll, Effect Veiler, Impermanenza Infinita, Ghost Ogre, Maxx "C" e Nibiru: a ogni mossa il motore dice da solo quali può usare. Così emerge, senza scriverlo da nessuna parte, che Spaccatura Dimensionale impedisce Droll e che Fioritura non ferma Polimerizzazione. Lo controlla `test_motore.py`.

## Come cerca le linee

1. Da ogni decisione di Main Phase si provano tutte le scelte. Si tengono le situazioni migliori (16 con la precisione normale) e si riparte da quelle.
2. Ogni situazione si raggiunge rigiocando il duello dall'inizio: costa di più, ma non serve copiare lo stato del motore e il lavoro si divide bene su più processi.
3. Per ogni mossa che può essere fermata si rigioca la linea, si usa davvero quella carta contro il giocatore e si cerca di nuovo da lì.
4. La linea consigliata ha il punteggio `0,55 × campo + 0,45 × campo nel caso peggiore`. A parità di campo vince l'ordine che lascia meno occasioni all'avversario.

I pesi 0,55 e 0,45 sono una scelta, non una misura: vanno calibrati quando ci saranno risultati di partite vere.

**Tempi misurati il 26/12/2026, con un solo processo.** Mazzo di esempio, mano con E - Emergenza, Rinforzi dell'Esercito, Soldato Liquido, Polimerizzazione e Giudizio Solenne: 1.336 sequenze in 8,1 secondi. Cinque mani di un mazzo con combo lunghe: da 8 a 98 secondi. Con più core il lavoro si divide.

**Un esempio di seconda strada.** Con quella mano, se Fioritura ferma E - Emergenza la ricerca passa a Rinforzi dell'Esercito e il campo perde solo 0,5 punti su 14,9.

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
