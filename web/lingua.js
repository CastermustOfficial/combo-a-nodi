/* Tutti i testi della pagina, in italiano e in inglese. Ogni voce è [italiano, inglese]; una funzione riceve i valori da inserire.
   Nell'HTML: data-t per il testo, data-t-title, data-t-aria e data-t-ph per title, aria-label e placeholder. */
export const LINGUE = ["it", "en"];
const carte = n => `${n} ${n === 1 ? "carta" : "carte"}`, cards = n => `${n} ${n === 1 ? "card" : "cards"}`;

export const TESTI = {
  /* testata */
  mazzo: ["Mazzo", "Deck"], viste: ["Viste", "Views"], linee: ["Linee", "Lines"], gioca: ["Gioca", "Play"], statistiche: ["Statistiche", "Statistics"],
  handtrap_attese: ["Handtrap attese", "Expected handtraps"], tema_scuro: ["Tema scuro", "Dark theme"], tema_chiaro: ["Tema chiaro", "Light theme"], lingua: ["Lingua", "Language"],
  mazzo_esempio: ["Esempio EROE", "HERO example"],
  /* mazzo e mano */
  il_mazzo: ["Il mazzo", "The Deck"], importa: ["Importa", "Import"], modifica: ["Modifica", "Edit"], fine: ["Fine", "Done"], salva: ["Salva", "Save"], nome_mazzo: ["Nome del mazzo", "Deck name"],
  aggiungi_carta: ["Aggiungi una carta", "Add a card"], cerca_nome: ["Cerca per nome", "Search by name"], n_carte: [carte, cards], togli_copia: [n => `Togli una copia di ${n}`, n => `Remove a copy of ${n}`],
  rimetti: [n => `Rimetti ${n} nel mazzo`, n => `Put ${n} back in the Deck`], mano_piena: ["La mano ha già 6 carte. Togline una per aggiungerne un’altra.", "The hand already has 6 cards. Remove one to add another."],
  mazzo_senza_nome: ["Mazzo", "Deck"], mazzo_salvato: ["Mazzo salvato.", "Deck saved."], tre_copie: ["Ne hai già 3 copie.", "You already have 3 copies."], tua_mano: ["La tua mano", "Your hand"],
  pesca_caso: ["Pesca a caso", "Draw at random"], svuota: ["Svuota", "Clear"], precisione: ["Precisione", "Precision"], rapida: ["Rapida", "Fast"], normale: ["Normale", "Normal"], accurata: ["Accurata", "Thorough"], calcola: ["Calcola", "Solve"], annulla: ["Annulla", "Cancel"],
  vuoto_titolo: ["Che cosa fa questa mano?", "What does this hand do?"], vuoto_testo: ["Clicca cinque carte del mazzo, oppure pescane cinque a caso. Poi premi Calcola.", "Click five cards in the Deck, or draw five at random. Then press Solve."],
  /* dettagli di una carta */
  dettagli: ["Dettagli della carta", "Card details"], chiudi: ["Chiudi", "Close"], magia: ["Magia", "Spell"], trappola: ["Trappola", "Trap"],
  mostro_dati: [(l, a, d) => `${l}, ATK ${a}${d === null ? "" : `, DEF ${d}`}`, (l, a, d) => `${l}, ATK ${a}${d === null ? "" : `, DEF ${d}`}`], livello: ["Livello", "Level"], rango: ["Rango", "Rank"],
  valori_titolo: ["Quanto vale per te. Cambia i numeri e ricalcola.", "How much it is worth to you. Change the numbers and solve again."], v0: ["Mostro in campo", "Monster on the field"], v1: ["Scoperta tra le M/T", "Face-up Spell/Trap"], v2: ["Posizionata", "Set"], v3: ["In mano", "In the hand"], v4: ["Al Cimitero", "In the GY"],
  /* importazione */
  importa_titolo: ["Importa un mazzo", "Import a Deck"], trascina: ["Trascina qui uno screenshot, un file .ydk o un elenco", "Drop a screenshot, a .ydk file or a list here"], incolla: ["Oppure incollalo con Ctrl+V.", "Or paste it with Ctrl+V."], scegli_file: ["Scegli file", "Choose file"],
  elenco: ["Elenco delle carte", "Card list"], elenco_esempio: ["Oppure scrivi l’elenco, una carta per riga: 3 Drago Bianco Occhi Blu", "Or type the list, one card per line: 3 Blue-Eyes White Dragon"], usa_mazzo: ["Usa questo mazzo", "Use this Deck"],
  elenco_pronto: ["Elenco pronto.", "List ready."], file_illeggibile: [x => `Non riesco a leggere questo file: ${x}`, x => `This file can’t be read: ${x}`], cerco_carte: ["Cerco le carte…", "Looking for cards…"],
  nessuna_carta: ["Non trovo carte in questa immagine. Ritagliala in modo che si veda solo il mazzo.", "No cards found in this image. Crop it so that only the Deck is visible."], riconosco: [(i, n) => `Riconosco le carte: ${i} di ${n}`, (i, n) => `Recognizing cards: ${i} of ${n}`],
  riconosciute: [(n, d) => `${n === 1 ? "Una carta riconosciuta" : n + " carte riconosciute"}.${d ? ` ${d === 1 ? "Una è" : d + " sono"} da controllare: clicca quelle in rosso.` : " Tutte sicure."} Puoi aggiungere altre immagini.`,
    (n, d) => `${cards(n)} recognized.${d ? ` ${d === 1 ? "One needs" : d + " need"} checking: click the red ones.` : " All certain."} You can add more images.`],
  quale_carta: ["Quale carta è?", "Which card is it?"], rimettila: ["Rimettila", "Put it back"], non_carta: ["Non è una carta del mazzo", "Not a card of the Deck"],
  da_controllare: [n => `${n === 1 ? "Una carta è" : n + " carte sono"} da controllare. Premi di nuovo per ${n === 1 ? "lasciarla" : "lasciarle"} fuori dal mazzo.`, n => `${n === 1 ? "One card needs" : n + " cards need"} checking. Press again to leave ${n === 1 ? "it" : "them"} out of the Deck.`],
  non_trovate: [l => `Non trovate: ${l}`, l => `Not found: ${l}`], niente_da_importare: ["Aggiungi prima un’immagine, un file o un elenco.", "Add an image, a file or a list first."], mazzo_importato: ["Mazzo importato", "Imported Deck"],
  righe_mancanti: ["Mazzo importato, ma queste righe non le ho trovate: correggile e aggiungile da Modifica.", "Deck imported, but these lines were not found: correct them and add them from Edit."],
  importate: [(m, e) => `${m === 1 ? "Importata" : "Importate"} ${carte(m)} e ${e} di Extra Deck. Premi Salva per tenerle.`, (m, e) => `Imported ${cards(m)} and ${e} for the Extra Deck. Press Save to keep them.`],
  /* handtrap attese */
  attese_testo: ["Quanti avversari su 100 le giocano. Il programma sceglie la linea contando quanto perdi con ognuna e quanto è probabile che l’abbiano in mano. A 0 non viene provata.",
    "How many opponents out of 100 play each one. The program picks the line by weighing how much you lose to each and how likely it is to be in their hand. At 0 it is not tried."],
  partenza: ["Valori di partenza", "Default values"], fatto: ["Fatto", "Done"], conta_veiler: ["conta anche Effect Veiler, che ferma le stesse mosse", "also counts Effect Veiler, which stops the same plays"],
  /* linee */
  linee_trovate: ["Linee trovate", "Lines found"], strade_aiuto: ["Le seconde strade dopo ogni interruzione", "The follow-up after each interruption"], tutte_strade: ["Tutte le strade", "All follow-ups"], chiudi_strade: ["Chiudi le strade", "Close follow-ups"],
  adatta: ["Adatta", "Fit"], riduci: ["Riduci", "Zoom out"], ingrandisci: ["Ingrandisci", "Zoom in"], linea_consigliata: ["Linea consigliata", "Recommended line"], linea_n: [n => `Linea ${n}`, n => `Line ${n}`], tua_linea: [n => "La tua linea" + (n > 1 ? " " + n : ""), n => "Your line" + (n > 1 ? " " + n : "")],
  vale: [(v, m, h) => `vale ${v}${m ? " in media" : ""}, con handtrap ${h}`, (v, m, h) => `worth ${v}${m ? " on average" : ""}, ${h} with handtraps`],
  prendi: ["Prendi", "Add"], evochi: ["Evochi", "Summon"], al_cimitero: ["Al Cimitero", "To the GY"], bandita: ["Bandita", "Banished"], posizioni_deck: ["Posizioni dal Deck", "Set from the Deck"], torna_deck: ["Torna nel Deck", "Back to the Deck"], peschi: ["Peschi", "Draw"],
  mandi: ["Mandi al Cimitero", "Send to the GY"], bandisci: ["Bandisci", "Banish"], rimetti_deck: ["Rimetti nel Deck", "Return to the Deck"],
  fase_1: ["In Draw Phase, ", "In the Draw Phase, "], fase_2: ["In Standby Phase, ", "In the Standby Phase, "], fase_512: ["In End Phase, ", "In the End Phase, "], n_fase_1: ["Draw Phase", "Draw Phase"], n_fase_2: ["Standby Phase", "Standby Phase"], n_fase_4: ["Main Phase 1", "Main Phase 1"], n_fase_256: ["Main Phase 2", "Main Phase 2"], n_fase_512: ["End Phase", "End Phase"],
  evochi_norm: ["Evochi Normalmente", "Normal Summon"], evochi_spec: ["Evochi Specialmente", "Special Summon"], metti_magie: ["Metti tra le Magie", "Place as a Spell"], effetto: ["effetto", "effect"], effetto_terreno: ["Effetto sul Terreno", "Effect on the field"],
  attivi: ["Attivi", "Activate"], attivi_2: ["Attivi dalla mano", "Activate from the hand"], attivi_16: ["Attivi dal Cimitero", "Activate from the GY"], attivi_32: ["Attivi da bandita", "Activate while banished"],
  evocazione_n: [n => `${n}ª evocazione`, n => `Summon ${n}`], entra_nibiru: [n => `${n}ª evocazione: entra Nibiru`, n => `Summon ${n}: Nibiru is live`], caso: ["Da qui conta il caso: questa è una pescata tipica", "Luck matters from here: this is a typical draw"], regge: ["regge", "holds"], maxx: ['Da qui può usare Maxx "C"', 'Maxx "C" is live from here'],
  risponde: [n => `${n} risponde`, n => `${n} responds`], resta_con: ["è quello che ti resta, con", "is what you have left, with"], valore_pescata: ["è il valore con questa pescata e", "is the value with this draw and"], valore_campo: ["è il valore del campo finale, con", "is the value of the final field, with"],
  media_vale: [(m, n, a, b) => `<strong>In media vale ${m}</strong>: su ${n} pescate va da ${a} a ${b}`, (m, n, a, b) => `<strong>On average it is worth ${m}</strong>: over ${n} draws it goes from ${a} to ${b}`],
  magie_trappole: ["Magie e Trappole", "Spells and Traps"], in_mano: ["In mano", "In the hand"], pronte_cimitero: ["Pronte al Cimitero", "Ready in the GY"], svuota_campo: ["svuota il campo", "clears the field"], ferma: [n => `ferma ${n}`, n => `stops ${n}`],
  avvio: ["Avvio il motore…", "Starting the engine…"], provo_ordini: [(a, b) => `Provo gli ordini di gioco: ${a} di ${b}`, (a, b) => `Trying play orders: ${a} of ${b}`], provo_pescate: [(a, b) => `Provo altre pescate: ${a} di ${b}`, (a, b) => `Trying other draws: ${a} of ${b}`],
  provo_rischi: [(a, b) => `Provo le interruzioni: ${a} di ${b}`, (a, b) => `Trying interruptions: ${a} of ${b}`], passo: [(p, n) => `Passo ${p}, ${n} sequenze provate`, (p, n) => `Step ${p}, ${n} sequences tried`],
  calcolato: [(n, s) => `${n} sequenze provate in ${s} secondi`, (n, s) => `${n} sequences tried in ${s} seconds`], nessuna_mossa: ["Nessuna mossa trovata.", "No plays found."],
  /* Gioca */
  tue_mosse: ["Le tue mosse", "Your plays"], ricomincia: ["Ricomincia", "Start over"], indietro: ["Annulla", "Undo"], che_farebbe: ["Che cosa farebbe il programma?", "What would the program do?"], handtrap_avversarie: ["Handtrap avversarie", "Opponent’s handtraps"],
  non_rispondono: ["Non rispondono", "Never respond"], decido_io: ["Decido io", "I decide"], finestre: ["Finestre di risposta", "Response windows"], finestre_utili: ["Solo quelle utili", "Only useful ones"], finestre_tutte: ["Tutte, anche in Draw Phase", "All, even in the Draw Phase"],
  altra_mano: ["Altra mano", "Another hand"], rimescola: ["Rimescola il mazzo", "Reshuffle Deck"], quale_mano: ["Con quale mano vuoi giocare?", "Which hand do you want to play?"], quale_mano_testo: ["Clicca le carte del mazzo a sinistra, oppure pescane cinque a caso.", "Click cards in the Deck on the left, or draw five at random."],
  pesca_cinque: ["Pesca cinque carte", "Draw five cards"], gioca_mano: ["Gioca questa mano", "Play this hand"],
  m_1: ["Deck", "Deck"], m_2: ["mano", "hand"], m_4: ["Terreno", "field"], m_8: ["Magie e Trappole", "Spells and Traps"], m_16: ["Cimitero", "GY"], m_32: ["bandite", "banished"], m_64: ["Extra Deck", "Extra Deck"], m_128: ["materiali", "materials"],
  z_extra: ["Mostro Extra", "Extra Monster"], z_bandite: ["Bandite", "Banished"], z_terreno: ["Terreno", "Field"], z_mostro: ["Mostro", "Monster"], z_cimitero: ["Cimitero", "GY"], z_magia: ["Magia o Trappola", "Spell or Trap"],
  fa_ns: ["Evoca Normalmente", "Normal Summon"], fa_ss: ["Evoca Specialmente", "Special Summon"], fa_sset: ["Posiziona", "Set"], fa_mset: ["Posiziona coperto", "Set face-down"], fa_repos: ["Cambia posizione", "Change position"],
  materiali: [n => `${n} mat.`, n => `${n} mat.`], pila: [(t, n) => `${t}, ${carte(n)}`, (t, n) => `${t}, ${cards(n)}`], campo_avversario: ["Campo dell’avversario", "Opponent’s field"], torna_prima: ["Torna a prima di questa mossa", "Go back to before this play"],
  turno_finito: [v => `Turno finito: il campo vale ${v}.`, v => `Turn over: the field is worth ${v}.`], provala: ["Provala contro le handtrap", "Test it against handtraps"], scegli_dorata: [f => `${f}. Scegli una carta con il bordo dorato.`, f => `${f}. Pick a card with a golden border.`],
  fine_turno: ["Fine turno", "End turn"], fine_turno_aiuto: ["Posiziona le Trappole e le Magie Rapide rimaste in mano, poi passa", "Sets the Traps and Quick-Play Spells left in the hand, then passes"], usare_effetto: [n => `Vuoi usare l’effetto di ${n}?`, n => `Use the effect of ${n}?`],
  si: ["Sì", "Yes"], no: ["No", "No"], q_pos: ["In quale posizione?", "In which position?"], q_race: ["Quale Tipo di mostro?", "Which monster Type?"], q_attr: ["Quale Attributo?", "Which Attribute?"], q_num: ["Quale numero?", "Which number?"], q_opt: ["Quale effetto?", "Which effect?"], scelta_n: [n => `Scelta ${n}`, n => `Choice ${n}`],
  quale_attivare: ["Quale effetto vuoi attivare?", "Which effect do you want to activate?"], vuoi_rispondere: [n => n ? `Vuoi rispondere a ${n}?` : "Vuoi rispondere?", n => n ? `Respond to ${n}?` : "Do you want to respond?"], nessuno: ["Nessuno", "None"], passa: ["Passa", "Pass"],
  avversario_risponde: [n => n ? `L’avversario può rispondere a ${n}` : "L’avversario può rispondere", n => n ? `The opponent can respond to ${n}` : "The opponent can respond"], non_risponde: ["Non risponde", "No response"],
  scegli: [x => `Scegli ${x || "una carta"}`, x => `Choose ${x || "a card"}`], da_a: [(a, b) => `da ${a} a ${b} carte`, (a, b) => `from ${a} to ${b} cards`], conferma: ["Conferma", "Confirm"], basta: ["Basta così", "That’s all"], torna_indietro: ["Torna indietro", "Go back"], nessuna: ["Nessuna", "None"], dell_avversario: ["dell’avversario", "opponent’s"],
  attiva: ["Attiva", "Activate"], attiva_x: [x => `Attiva: ${x}`, x => `Activate: ${x}`], leggi_carta: ["Leggi la carta", "Read the card"], tu: ["Tu", "You"], arriva: [(v, m) => `il programma arriva a ${v}${m ? " in media" : ""}`, (v, m) => `the program reaches ${v}${m ? " on average" : ""}`], sta_cercando: ["il programma sta cercando la sua linea", "the program is looking for its line"],
  cerco_qui: ["Cerco da qui…", "Searching from here…"], consiglio: [(v, m, n) => `Da qui il programma arriva a ${v}. Prossima mossa: ${m} <strong>${n}</strong>`, (v, m, n) => `From here the program reaches ${v}. Next play: ${m} <strong>${n}</strong>`], consiglio_fine: [v => `Da qui il programma chiuderebbe il turno, con ${v}.`, v => `From here the program would end the turn, with ${v}.`],
  provo_handtrap: [(a, b) => b ? `Provo le handtrap: ${a} di ${b}` : "Provo le handtrap…", (a, b) => b ? `Trying the handtraps: ${a} of ${b}` : "Trying the handtraps…"],
  pos_1: ["In Attacco", "Attack"], pos_2: ["Coperto in Attacco", "Face-down Attack"], pos_4: ["In Difesa", "Defense"], pos_8: ["Coperto in Difesa", "Face-down Defense"],
  tipi: [["Guerriero", "Incantatore", "Fata", "Demone", "Zombie", "Macchina", "Acqua", "Pyro", "Roccia", "Bestia Alata", "Pianta", "Insetto", "Tuono", "Drago", "Bestia", "Guerriero-Bestia", "Dinosauro", "Pesce", "Serpente Marino", "Rettile", "Psichico", "Divinità-Bestia", "Divinità Creatrice", "Wyrm", "Cyberso", "Illusione"],
    ["Warrior", "Spellcaster", "Fairy", "Fiend", "Zombie", "Machine", "Aqua", "Pyro", "Rock", "Winged Beast", "Plant", "Insect", "Thunder", "Dragon", "Beast", "Beast-Warrior", "Dinosaur", "Fish", "Sea Serpent", "Reptile", "Psychic", "Divine-Beast", "Creator God", "Wyrm", "Cyberse", "Illusion"]],
  attributi: [["TERRA", "ACQUA", "FUOCO", "VENTO", "LUCE", "OSCURITÀ", "DIVINO"], ["EARTH", "WATER", "FIRE", "WIND", "LIGHT", "DARK", "DIVINE"]],
  s_500: ["un mostro da Tributare", "a monster to Tribute"], s_501: ["che cosa scartare", "what to discard"], s_502: ["che cosa distruggere", "what to destroy"], s_503: ["che cosa bandire", "what to banish"], s_504: ["che cosa mandare al Cimitero", "what to send to the GY"], s_505: ["che cosa far tornare in mano", "what to return to the hand"],
  s_506: ["che cosa aggiungere alla mano", "what to add to your hand"], s_507: ["che cosa rimettere nel Deck", "what to return to the Deck"], s_508: ["che cosa evocare", "what to Summon"], s_509: ["che cosa Evocare Specialmente", "what to Special Summon"], s_510: ["che cosa posizionare", "what to Set"],
  s_511: ["i materiali per la Fusione", "the Fusion Materials"], s_512: ["i materiali Synchro", "the Synchro Materials"], s_513: ["i materiali Xyz", "the Xyz Materials"], s_518: ["che cosa equipaggiare", "what to equip"], s_519: ["il materiale Xyz da staccare", "the Xyz Material to detach"], s_520: ["di che cosa prendere il controllo", "what to take control of"],
  s_526: ["che cosa rivelare", "what to reveal"], s_527: ["che cosa mettere sul Terreno", "what to place on the field"], s_531: ["i mostri da Tributare", "the monsters to Tribute"], s_532: ["da dove staccare un materiale", "where to detach a material from"], s_533: ["i materiali Link", "the Link Materials"], s_551: ["un bersaglio", "a target"], s_555: ["un effetto", "an effect"],
  s_556: ["un effetto da risolvere", "an effect to resolve"], s_575: ["che cosa annullare", "what to negate"],
  /* statistiche */
  mani_simulare: ["Mani da simulare", "Hands to simulate"], confronta: ["Confronta con", "Compare with"], simula: ["Simula", "Simulate"], sim_titolo: ["Quanto spesso funziona questo mazzo?", "How often does this Deck work?"],
  sim_testo: ["Il programma pesca tante mani diverse, gioca il primo turno di ognuna e poi prova a fermarla nel punto peggiore. Con un confronto, le due versioni pescano le stesse mani: cambiano solo le carte scambiate.",
    "The program draws many different hands, plays the first turn of each one, then tries to stop it at the worst point. In a comparison, both versions draw the same hands: only the swapped cards change."],
  soglia: ["Una mano fa campo se costruisce almeno", "A hand works if it builds at least"], nessun_confronto: ["Nessun confronto", "No comparison"], stesso_scambi: ["Lo stesso mazzo con qualche scambio", "The same Deck with some swaps"],
  togli: ["Togli", "Remove"], quante_copie: ["Quante copie", "How many copies"], carta_togliere: ["Carta da togliere", "Card to remove"], niente: ["niente", "nothing"], e_metti: ["e metti", "and add"], carta_mettere: ["Carta da mettere", "Card to add"], rimuovi: ["Rimuovi", "Delete"], aggiungi_scambio: ["Aggiungi uno scambio", "Add a swap"],
  poche_copie: [n => `Nel mazzo non ci sono abbastanza copie di ${n}.`, n => `The Deck doesn’t have enough copies of ${n}.`], troppe_copie: [n => `Così avresti più di 3 copie di ${n}.`, n => `That would make more than 3 copies of ${n}.`], scegli_scambio: ["Scegli almeno una carta da togliere o da mettere.", "Choose at least one card to remove or add."],
  variante: ["Variante", "Variant"], la_variante: ["La variante", "The variant"], il_tuo_mazzo: ["Il mazzo", "The Deck"],
  avanzamento: [(a, b, s) => `${a} mani su ${b}${s > 1 ? `, ${s > 90 ? Math.round(s / 60) + " minuti" : s + " secondi"} alla fine` : ""}`, (a, b, s) => `${a} hands of ${b}${s > 1 ? `, ${s > 90 ? Math.round(s / 60) + " minutes" : s + " seconds"} left` : ""}`],
  fatto_in: [s => `Fatto in ${s} secondi.`, s => `Done in ${s} seconds.`], interrotta: ["Prova interrotta: è partito un altro calcolo.", "Test stopped: another calculation has started."],
  t_campo: ["Mani che fanno campo", "Hands that work"], t_reggono: ["Mani che reggono la peggiore interruzione", "Hands that survive the worst interruption"], t_medio: ["Valore medio del campo", "Average field value"], t_dopo: ["Valore medio dopo la peggiore interruzione", "Average value after the worst interruption"],
  non_si_vede: [n => `Su ${n} mani la differenza non si vede`, n => `Over ${n} hands no difference shows`], quasi_pari: [(m, x) => `Quasi pari: ${m} lascia un campo che vale ${x} in più`, (m, x) => `Nearly even: ${m} leaves a field worth ${x} more`], fa_meglio: [(m, x) => `${m} fa meglio: il campo vale ${x} in più a mano`, (m, x) => `${m} does better: the field is worth ${x} more per hand`],
  vantaggio: [(a, b) => `Con il margine d’errore, il vantaggio vero sta tra ${a} e ${b}.`, (a, b) => `Given the margin of error, the true advantage is between ${a} and ${b}.`], misurata: [(d, m) => `La differenza misurata è ${d}, il margine d’errore ${m}.`, (d, m) => `The measured difference is ${d}, the margin of error ${m}.`],
  tutte_uguali: ["Tutte le mani finiscono allo stesso modo.", "Every hand ends the same way."], servono: [n => ` Se fosse vera, servirebbero circa ${n} mani per confermarla.`, n => ` If it were real, it would take about ${n} hands to confirm it.`], scambio_cambia: [(a, b) => `Lo scambio cambia ${a} mani iniziali su ${b}.`, (a, b) => `The swap changes ${a} opening hands out of ${b}.`],
  differenza: ["Differenza", "Difference"], usa_variante: ["Usa la variante", "Use the variant"], ora_variante: ["Ora il mazzo è la variante. Premi Salva per tenerla.", "The Deck is now the variant. Press Save to keep it."],
  verdetto: [(n, k, r) => `Su ${n} mani, ${k} fanno campo e ${r} reggono anche la peggiore interruzione`, (n, k, r) => `Out of ${n} hands, ${k} work and ${r} also survive the worst interruption`],
  verdetto_testo: [(m, w, b, n, lo, hi) => `Il campo vale in media ${m}, e ${w} se l’avversario ti ferma nel punto peggiore. I brick sono ${b}. Con ${n} mani il margine è ampio: la quota vera di mani che fanno campo sta tra il ${lo}% e il ${hi}%.`,
    (m, w, b, n, lo, hi) => `The field is worth ${m} on average, and ${w} if the opponent stops you at the worst point. Bricks: ${b}. With ${n} hands the margin is wide: the true share of hands that work is between ${lo}% and ${hi}%.`],
  quanto_costruisce: ["Quanto costruisce ogni mano", "How much each hand builds"], l_costruito: ["valore costruito", "value built"], l_resta: ["quello che resta dopo la peggiore interruzione", "what is left after the worst interruption"], fanno_campo: [n => `${n} fanno campo`, n => `${n} work`], n_no: [n => `${n} no`, n => `${n} don’t`],
  grafico_aria: [(k, n) => `${k} mani su ${n} fanno campo. I valori di ogni mano sono nella tabella in fondo.`, (k, n) => `${k} hands out of ${n} work. The values of each hand are in the table at the bottom.`], campo_da: [s => `fa campo da ${s} in su`, s => `works from ${s} up`],
  costruisce_resta: [(a, b) => `Costruisce <b>${a}</b>, ne resta <b>${b}</b>`, (a, b) => `Builds <b>${a}</b>, <b>${b}</b> left`], la_ferma_su: [(a, b) => `La ferma ${a} su ${b}`, (a, b) => `Stopped by ${a} on ${b}`], nessuna_rallenta: ["Nessuna interruzione la rallenta", "No interruption slows it down"], nessuna_giocata: ["Nessuna giocata", "No plays"], clicca_linea: ["Clicca per vedere la linea", "Click to see the line"],
  cambiano: ["Le mani che cambiano di più", "The hands that change the most"], campo: ["Campo", "Field"], resta_campo: ["Che cosa resta in campo", "What stays on the field"], resta_campo_testo: ["In quante mani ogni mostro c’è a fine turno.", "In how many hands each monster is there at the end of the turn."], carta: ["Carta", "Card"], mani: ["Mani", "Hands"], nessun_mostro: ["Nessun mostro", "No monsters"],
  chi_ferma: ["Chi ti ferma", "What stops you"], chi_ferma_testo: [q => `L’interruzione che fa più male a ogni mano. In ${q} mani arrivi alla quinta evocazione, quindi Nibiru può entrare.`, q => `The interruption that hurts each hand the most. In ${q} hands you reach the fifth summon, so Nibiru is live.`], interruzione: ["Interruzione", "Interruption"], usata_su: ["Usata su", "Used on"],
  quanto_pesa: ["Quanto pesa ogni carta nella mano iniziale", "How much each card matters in the opening hand"], quanto_pesa_testo: ["Il campo medio delle mani con la carta, meno quello delle mani senza. Con poche mani è solo un’indicazione.", "The average field of the hands with the card, minus that of the hands without it. With few hands it is only a hint."],
  tutte_mani: ["Tutte le mani, dalla peggiore", "All hands, worst first"], mano: ["Mano", "Hand"], costruisce: ["Costruisce", "Builds"], ne_resta: ["Ne resta", "Left"], la_ferma: ["La ferma", "Stopped by"], evocazioni: ["Evocazioni", "Summons"], nessuna_ferma: ["nessuno", "nothing"], vedi_linea: ["Vedi la linea", "See the line"], altre_mani: ["Mostra altre mani", "Show more hands"],
  mazzo_cambiato: ["Il mazzo è cambiato dopo questa prova. Premi Simula per rifarla.", "The Deck has changed since this test. Press Simulate to run it again."],
  /* carte che interrompono, con il nome che si usa giocando */
  b_14558127: ["Fioritura", "Ash Blossom"], b_94145021: ["Droll", "Droll"], b_10045474: ["Impermanenza", "Impermanence"], b_59438930: ["Ghost Ogre", "Ghost Ogre"], b_27204311: ["Nibiru", "Nibiru"], b_97268402: ["Veiler", "Veiler"], b_23434538: ['Maxx "C"', 'Maxx "C"'],
  /* errori: i codici arrivano dal programma */
  e_muto: ["Il programma non risponde. Controlla che la finestra nera sia ancora aperta.", "The program is not responding. Check that the black window is still open."], e_annullato: ["Calcolo annullato.", "Calculation cancelled."], e_scelta: ["Questa scelta non è possibile.", "This choice is not possible."],
  e_poche_carte: ["Servono almeno 5 carte nel Main Deck.", "The Main Deck needs at least 5 cards."], e_perso: ["Questo calcolo non c’è più: rifallo.", "This calculation is gone: run it again."], e_motore: ["Il motore si è fermato su una carta. Riprova, o cambia una carta.", "The engine stopped on a card. Try again, or change a card."],
  e_impronte: ["manca l’archivio delle illustrazioni, o è rovinato", "the artwork archive is missing or damaged"], e_altro: [x => `Qualcosa non ha funzionato: ${x}`, x => `Something went wrong: ${x}`],
};

const leggi = () => { try { return localStorage.getItem("lingua") } catch (e) { return null } };
export let lingua = LINGUE.includes(leggi()) ? leggi() : /^it\b/i.test(navigator.language) ? "it" : "en";
const quale = () => LINGUE.indexOf(lingua);
export const locale = () => lingua === "it" ? "it-IT" : "en-US";
/* Il testo di una voce. Una voce che manca si vede subito, col suo nome. */
export function t(voce, ...valori) { const v = (TESTI[voce] || [])[quale()]; return v === undefined ? `[${voce}]` : typeof v === "function" ? v(...valori) : v }
export const esiste = voce => voce in TESTI;
/* Un testo che il programma manda già nelle due lingue: [italiano, inglese]. */
export const scelto = coppia => coppia ? coppia[quale()] : "";

/* Traduce i testi fissi di una parte della pagina. */
export function applica(parte = document) {
  const ogni = (a, f) => parte.querySelectorAll(`[${a}]`).forEach(e => f(e, t(e.getAttribute(a))));
  ogni("data-t", (e, x) => e.textContent = x); ogni("data-t-title", (e, x) => e.title = x); ogni("data-t-aria", (e, x) => e.setAttribute("aria-label", x)); ogni("data-t-ph", (e, x) => e.placeholder = x);
}
/* Un messaggio che cambia da solo: si passa la funzione che lo scrive, e al cambio di lingua viene riscritto. */
const vivi = new Map;
export function scrivi(e, f) { vivi.set(e, f); e.textContent = f() }

export function cambia(nuova) {
  lingua = nuova; try { localStorage.setItem("lingua", nuova) } catch (e) { /* vale fino alla chiusura della pagina */ }
  document.documentElement.lang = nuova; applica(); for (const [e, f] of vivi) e.textContent = f();
  document.dispatchEvent(new Event("lingua"));
}
document.documentElement.lang = lingua;
