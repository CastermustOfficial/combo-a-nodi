# Yu-Gi-Oh Simulacrum

[Italiano](README.md) · English

Give the program a Yu-Gi-Oh! Deck and a hand: it tries the first-turn plays with the EDOPro engine and draws the best line as a river of cards.

![The recommended line: seven plays joined by a blue ribbon that widens, the fifth summon marked, and a red branch showing what is left after Nibiru](immagini/linea.en.webp)

- **Blue ribbon**: the line. At every point it is as wide as the field is worth at that moment.
- **Red ribbon**: the opponent stops you there, and this is the best play you have left.
- **Fifth summon**: the card from which the opponent can use Nibiru is marked.
- **Play**: you try the hand on the field yourself, with or without the opponent's handtraps, and compare your line with the program's.
- **Statistics**: how many hands work, how many are bricks, how many survive an interruption, and whether one version of the Deck is better than another.
- **Italian and English**: the page, the card names and the card texts. You change the language at the top right.

## Getting started on Windows

1. Install [Python](https://www.python.org/downloads/) 3.8 or later, 64-bit. No other packages are needed.
2. Download `yu-gi-oh-simulacrum-windows.zip` from the Releases page and extract it.
3. Double-click `Start.bat`. The program opens in the browser: keep the black window open.

The program only answers your own computer. It uses the Internet only to download the picture of a card the first time it appears.

## How to use it

**Importing a Deck.** Press "Import" and choose a file, or drag it onto the page, or paste it with Ctrl+V. These all work:

- one or more screenshots of the Deck;
- a `.ydk` file;
- a list, one card per line, with names in English or Italian (`3 Blue-Eyes White Dragon`).

Cards the program is not sure about appear in red: click them and pick the right one. Next time that artwork will be recognized by itself.

**Your Decks.** "Save" puts them in the `decks/` folder, on your computer. Git ignores them: the repository only holds the example Deck.

**Solving.** Click the cards in the Deck to put them in the hand, then press "Solve". Right-click a card in the Deck to see its text and how much it is worth; you can change the numbers and solve again.

**Reading the line.** Under each card you see what can stop it and how much you lose. Click an interruption to open or close its follow-up; "All follow-ups" opens them together.

**Draws and other random effects.** A play that draws is tried again with the Deck shuffled in different ways: 4, 6 or 10 times, depending on the precision. The graph shows the draw closest to the average, and at the end you find the average, the lowest and the highest value.

**Expected handtraps.** At the top right you say how many opponents out of 100 play each handtrap. The program tries the same plays in different orders and recommends the one that leaves you with the most on average.

**Moving around the graph.** Drag the background to move, use the wheel to zoom, drag a card to move it.

**Playing a hand.** In "Play" you put the cards you want in the hand, or draw five. Cards with a golden border can be used: click one to see what it can do. The engine only accepts legal plays.

- **Going back**: "Undo" or Ctrl+Z take back the last play; clicking a play in the list on the right goes back to before that play.
- **Opponent's handtraps**: with "I decide" the program stops every time the opponent can respond, and you choose whether and with what.
- **Comparison**: at the top your ribbon grows in front of the program's. "What would the program do?" looks for the best continuation from where you are.
- **At the end of the turn**: "End turn" sets the Traps and Quick-Play Spells left in the hand by itself. Then "Test it against handtraps" puts your line next to the program's and shows how much you lose to each interruption.

![Play mode: Sunrise and Stratos on the field, four cards in the hand, and the program asks whether the opponent responds to Stratos with Ash Blossom, Veiler, Impermanence or Ghost Ogre](immagini/gioca.en.webp)

**Simulating many hands.** In "Statistics" choose how many hands and press "Simulate". The program draws the hands, plays the first turn of each one and tries to stop it at the worst point. Click a bar to see the line of that hand.

![The statistics over 100 hands of the example Deck: 70 work and 6 also survive the worst interruption, with one bar for each hand](immagini/statistiche.en.webp)

**Comparing two versions.** In "Compare with" choose another saved Deck, or the same Deck with some swaps. Both versions draw the same hands, except for the swapped cards. The program says how much the field changes and with what margin of error; if the difference is too small to see, it says so.

## Limits

- It only solves the first turn of the player who goes first.
- It tries one interruption at a time: Ash Blossom & Joyous Spring, Droll, Infinite Impermanence, Ghost Ogre and Nibiru. Maxx "C" is only pointed out.
- The value of a field is an estimate taken from the card texts.
- The plays are legal according to EDOPro, but in Decks with long combos the very best line can be missed.
- The simulation uses the fast precision. It is meant for comparing Decks, not for finding the best line of a hand.
- A draw is judged from a few shuffles: two lines with close values can swap places with other draws.
- In Italian the most unusual effect labels only name the action, for example "Distruggi…" ("Destroy…"). Cards never released in Italian stay in English.
- In "Play" the program picks by itself the zone a card goes to and, if an effect asks for it, the name to declare. The opponent cannot respond with Maxx "C".
- Recognition works on screenshots. Photos of real cards are not supported yet.

## Building from source

You need Git and Python on 64-bit Linux or Windows. The versions of engine, scripts and card archive are pinned in `strumenti/costruisci.py`.

```
pip install -r strumenti/requisiti.txt
python strumenti/costruisci.py
python app.py
```

Run the tests with `python -m unittest discover -s prove -v`; the details are in [`test/`](test/README.md), in Italian like the rest of the project notes.

## How it is made

| Part | What it does |
|---|---|
| `engine.py` | Talks to the engine: plays a turn and exposes every decision |
| `search.py` | Looks for lines and follow-ups, simulates many hands |
| `gioca.py` | Carries a duel forward choice by choice, for Play mode |
| `etichette.py` | Translates the effect labels into Italian |
| `app.py` | Local service, Decks and import |
| `web/index.html`, `web/stile.css` | The page and its look, with a light and a dark theme |
| `web/lingua.js` | All the texts of the page, in Italian and English |
| `web/grafo.js` | The line as a river of cards |
| `web/gioca.js` | The field, the hand and the choices of the person playing |
| `web/statistica.js` | Simulation of many hands and comparison |
| `web/mazzo.js` | Deck, hand, card details and import |
| `web/riconosci.js` | Recognizes the cards in a screenshot |
| `strumenti/` | Build the engine, the archive, the fingerprints and the package |

The history of the project is in five folders, in Italian: [`errori/`](errori/README.md) (mistakes), [`piano/`](piano/README.md) (plan), [`idea/`](idea/README.md) (ideas), [`test/`](test/README.md) (tests) and [`analisi/`](analisi/README.md) (analysis).

## License and credits

The code is released under the [AGPL-3.0](LICENSE) license, the same as the engine it uses.

- Engine: [ygopro-core](https://github.com/edo9300/ygopro-core) by edo9300, AGPL-3.0.
- Card scripts: [CardScripts](https://github.com/ProjectIgnis/CardScripts) by Project Ignis, AGPL-3.0.
- Card archive: [BabelCDB](https://github.com/ProjectIgnis/BabelCDB) by Project Ignis.
- Italian card texts: [IgnisMulti](https://github.com/Team13fr/IgnisMulti) by Team13fr.
- Italian names and pictures: [YGOPRODeck](https://ygoprodeck.com/). The program downloads the pictures when they are needed; in the repository, cards appear only in the three screenshots of this page and in those of the Italian one.
- Typeface: [Commissioner](https://github.com/kosbarts/Commissioner) by Kostas Bartsokas, SIL Open Font License 1.1, in `web/font/`.

Yu-Gi-Oh! and the card texts belong to their respective owners. This is a fan project, not affiliated with Konami.
