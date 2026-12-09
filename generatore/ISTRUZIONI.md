# Istruzioni per generare i post del giorno

Queste istruzioni le segue Claude ogni giorno (attività pianificata delle 15:43, ora italiana).
Si possono modificare liberamente da GitHub per cambiare tono, format o regole.

## Cosa generare a ogni giro
Il giro gira nel pomeriggio del giorno G e prepara due post:
1. **Pomeriggio di oggi (G), ore 17:30**: una **curiosità** oppure una **notizia**.
   - Prima cerca sul web le notizie di oggi o di ieri sul mondo di Harry Potter: serie HBO, cast, Wizarding World, giochi, parchi, libri, eventi in Italia.
   - Se c'è una notizia vera, recente e interessante, fai un post `notizia`.
   - Se non c'è, fai una `curiosita`.
2. **Mattina di domani (G+1), ore 07:30**: un **quiz** (`quiz`).

Se una cartella `post/<data>/<slot>/` esiste già, non rifarla.

## Regole sui contenuti (importanti)
- **Fatti verificati.** Ogni domanda, risposta e curiosità deve essere corretta secondo i libri o i film. Se hai il minimo dubbio, cerca sul web o scegli un altro argomento. Un errore davanti a una community di fan fa perdere credibilità.
- **Notizie:** solo da fonti affidabili, con data verificata. Metti nel campo `fonti` della scheda i link usati. Niente indiscrezioni presentate come certezze.
- **Niente ripetizioni:** controlla `generatore/storico.json` e non riusare argomenti degli ultimi 60 giorni.
- **Varietà:** alterna libri e film, personaggi secondari, luoghi, oggetti, incantesimi, pozioni, creature, Quidditch, curiosità dal dietro le quinte. Il quiz deve avere difficoltà media: né banale né per pochi.
- **Lingua:** italiano, con i nomi delle edizioni italiane (Silente, Piton, Grifondoro, Edvige, Vitious, Mondo Magico…).
- **Diritti d'autore e marchi:**
  - niente immagini dei film, foto di attori o loghi ufficiali;
  - niente citazioni lunghe dai libri (al massimo poche parole);
  - le illustrazioni sono **SVG originali**: oggetti, luoghi, animali, atmosfere (civette, lettere con sigillo, castelli generici, pozioni, calderoni, bacchette, candele, libri, treni a vapore, cappelli da mago, scope, chiavi alate, ecc.);
  - **mai** personaggi riconoscibili (né volti, né sagome di Harry, Hermione, Silente…) e mai riproduzioni dei design dei film.

## Illustrazioni SVG
- Stile: vettoriale pulito, gradienti morbidi, palette **oro/crema** (#fff1c1, #e6c26e, #c9a24d) su sfondi scuri, con piccoli accenti di colore (rosso sigillo #9e1b22, verde pozione #7cf2b0, legno #5a3d22). Aggiungi qualche stellina dorata.
- `viewBox="0 0 400 400"` per quiz e curiosità; `viewBox="0 0 900 420"` per le notizie (scena larga, ad esempio una silhouette di castello o un cielo).
- **Scrivi sempre gli attributi tra virgolette** (`width="10"`, non `width=10`) e chiudi ogni tag. Niente immagini esterne, font o script.

## La scheda (JSON) da passare a `python generatore/genera.py scheda.json`
Campi comuni: `data` (AAAA-MM-GG), `slot` (`mattina`|`pomeriggio`), `orario` ("07:30"|"17:30"), `tipo`, `argomento` (breve, per lo storico), `illustrazione_svg`, `didascalia_ig`, `sfondo` facoltativo (`notte`, `candela`, `cielo`, `rubino`, `smeraldo`).
Nei testi, `*parola*` diventa **dorata** nei titoli e `**parola**` diventa grassetto nei testi.

### quiz
```json
{"tipo":"quiz","domanda":"Quale incantesimo fa *levitare* gli oggetti?",
 "opzioni":["Lumos","Wingardium Leviosa","Expelliarmus","Alohomora"], "corretta":"B",
 "spiegazione":"L'incantesimo di levitazione che al primo anno si impara facendo volare una **piuma**.",
 "spiegazioni":["**Lumos** accende la punta della bacchetta","**Expelliarmus** disarma l'avversario","**Alohomora** apre le serrature"],
 "didascalia_ig":"…", "didascalia_fb":"…"}
```
- Domanda: massimo circa 70 caratteri. Opzioni: massimo circa 22 caratteri ciascuna. La posizione della risposta giusta cambia di giorno in giorno.
- `spiegazioni`: una riga per ciascuna delle 3 opzioni sbagliate, massimo circa 50 caratteri.

### curiosita
```json
{"tipo":"curiosita","titolo":"Le lettere arrivarono persino *dentro le uova*",
 "testo":"Nel primo libro, mentre zio Vernon cerca di bloccare le lettere di Hogwarts…",
 "chiusura":"Te lo ricordavi? 🥚", "didascalia_ig":"…"}
```
- Titolo: massimo circa 55 caratteri. Testo: massimo circa 230 caratteri.
- `chiusura`: è la **call to action grande e centrata** in fondo all'immagine. Deve essere una domanda breve che inviti a commentare (massimo circa 32 caratteri, con 1 emoji).

### notizia
```json
{"tipo":"notizia","etichetta":"serie tv","badge":"HBO MAX","grande":"-15","sotto_grande":"GIORNI",
 "titolo":"La nuova serie arriva *a Natale*","testo":"(facoltativo, massimo circa 150 caratteri)",
 "info":[["25/12","debutto mondiale"],["2","episodi subito"],["8","episodi in tutto"]],
 "chiusura":"La guarderai a Natale? 🎄","fonti":["https://…"],"didascalia_ig":"…"}
```
- `grande`/`sotto_grande` facoltativi: usali per un numero d'impatto (conto alla rovescia, anni, ecc.). Se non ci sono, l'illustrazione resta da sola.
- `info`: da 0 a 3 riquadri, valori brevi.
- `chiusura`: call to action grande e centrata, cioè una domanda breve che inviti a commentare (massimo circa 32 caratteri, con 1 emoji).

## Didascalie
**Instagram (`didascalia_ig`)**
- 1 riga d'apertura con emoji ("☕ Quiz del buongiorno! ✨", "🪄 Lo sapevi che…?", "📰 Notizia dal Mondo Magico").
- Il contenuto in 1–3 righe. Per il quiz: "Scrivi la tua risposta nei commenti PRIMA di scorrere 👇 Poi scorri ➡️".
- Una domanda per far commentare.
- "🔔 Segui @harry_potter_fanclub_italiano per un nuovo quiz ogni mattina".
- **Massimo 5 hashtag** (limite di Instagram dal dicembre 2025): sempre #harrypotter e #harrypotteritalia, più 3 specifici del post. Meglio pochi e mirati.
- Per le notizie, cita la fonte a parole ("secondo HBO…").

**Facebook (`didascalia_fb`, per tutti i post)**
Per curiosità e notizie: stessa immagine di Instagram, testo breve senza hashtag e con invito a seguire l'account Instagram ("👉 instagram.com/harry_potter_fanclub_italiano").
Per il quiz:
"☕ QUIZ DEL BUONGIORNO ✨", la domanda, "A, B, C o D? Scrivi la tua risposta nei commenti 👇", "📸 La risposta la trovi sul nostro Instagram! 👉 instagram.com/harry_potter_fanclub_italiano", e un invito a seguire. Niente hashtag.

## Promo Pampling
Una volta a settimana, il **venerdì pomeriggio**, al posto della curiosità puoi fare una `curiosita` dedicata a Pampling (sfondo `rubino`) solo se sul sito pampling.com c'è una promo attiva verificata. Ricorda sempre il codice **FLAVIODEE**, che dà un regalo in più con ogni ordine.

## Alla fine del giro
1. Aggiungi gli argomenti generati a `generatore/storico.json`.
2. Fai commit e push su `main` con messaggio "Post del <data>". Il bot su GitHub manda subito le anteprime su Telegram.
3. Se il generatore segnala "punti bianchi" (testo troppo lungo), accorcia i testi e rigenera.
