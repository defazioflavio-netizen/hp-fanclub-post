# Istruzioni per generare i post del giorno

Queste istruzioni le segue Claude ogni giorno (attività pianificata delle 15:43, ora italiana).
Si possono modificare liberamente da GitHub per cambiare tono, format o regole.

## Cosa generare a ogni giro
Il giro gira nel pomeriggio del giorno G e prepara due post:
1. **Pomeriggio di oggi (G), ore 17:30**: una **curiosità** oppure una **notizia**.
   - Prima cerca sul web le notizie di oggi o di ieri sul mondo di Harry Potter: serie HBO, cast, Wizarding World, giochi, parchi, libri, eventi in Italia.
   - **Priorità alle notizie che fanno hype e sono di tendenza**: quelle di cui parlano i fan in questi giorni (serie HBO: cast, trailer, foto dal set, date, episodi; nuovi giochi; annunci ufficiali; eventi e mostre in Italia; anniversari importanti). Cerca su più fonti e scegli quella con più risonanza, non la prima che trovi.
   - Se c'è una notizia vera, recente e di tendenza, fai un post `notizia`. Titolo e call to action devono creare attesa e voglia di commentare.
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
- Quiz: `viewBox="0 0 400 400"`, con un soggetto centrale. Curiosità e notizie: scena completa 940×520 o 940×560 (vedi sotto).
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

### curiosita (sfondo dorato, fisso)
```json
{"tipo":"curiosita","titolo":"Le lettere di Hogwarts arrivarono *dentro le uova!*",
 "testo":"Nel primo libro, mentre zio Vernon cerca di bloccarle, le lettere arrivano anche **arrotolate dentro le uova** consegnate a casa!",
 "chiusura":"🥚 Te lo ricordavi?", "illustrazione_svg":"<svg viewBox=\"0 0 940 520\" …>", "didascalia_ig":"…", "didascalia_fb":"…"}
```
- `titolo`: si deve capire **subito, anche dalla miniatura nel feed**, di cosa parla il post (massimo circa 60 caratteri, la parte chiave tra *asterischi*).
- `testo`: una riga di dettaglio (massimo circa 140 caratteri).
- `sopratitolo` (facoltativo): una riga dorata in maiuscolo sopra il titolo.
- Per la promo Pampling si può aggiungere `"sfondo":"rubino"` ed `"etichetta_grande":"🧦 PAMPLING"`.

### notizia (sfondo blu, fisso)
```json
{"tipo":"notizia","sopratitolo":"SERIE HBO DI HARRY POTTER","titolo":"arriva tra *16* giorni",
 "dettagli":"📅 **25 dicembre** · primi **2 episodi** subito su HBO Max · **8** in tutto",
 "chiusura":"🎄 La guarderai a Natale?","fonti":["https://…"], "illustrazione_svg":"<svg viewBox=\"0 0 940 560\" …>", "didascalia_ig":"…", "didascalia_fb":"…"}
```
- `sopratitolo`: **di cosa si parla**, in maiuscolo e breve (massimo circa 28 caratteri), ad esempio "SERIE HBO DI HARRY POTTER", "HOGWARTS LEGACY 2", "MOSTRA A MILANO".
- `titolo`: **la notizia** in pochissime parole (massimo circa 30 caratteri). Il numero o la parola chiave tra *asterischi* diventa rossa.
- `dettagli`: una riga con le informazioni essenziali (massimo circa 90 caratteri).

### Regole comuni a curiosità e notizie
- `chiusura` è la **call to action**: il pulsante dorato centrale, a cui il generatore aggiunge sotto "Scrivilo nei commenti 👇". Deve essere una domanda breve che inviti a commentare, con 1 emoji all'inizio (massimo circa 30 caratteri).
- **L'illustrazione è una scena completa**, non un'icona: un ambiente con più elementi, luce, profondità e primo piano/sfondo, che racconti l'argomento a colpo d'occhio. Per esempio un soggiorno natalizio con la TV accesa sul castello, una tavola con uova e lettere che volano, una biblioteca a lume di candela, un binario con treno a vapore e fumo, un'aula di pozioni con calderoni.
- `viewBox="0 0 940 520"` (curiosità) o `"0 0 940 560"` (notizia), con sfondo pieno su tutta l'area. Sempre senza personaggi riconoscibili.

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
