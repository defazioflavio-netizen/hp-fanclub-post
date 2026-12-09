# Harry Potter Fan Club Italiano: post automatici

- `post/<data>/<slot>/`: i post pronti (immagini e `post.json`), creati ogni giorno da Claude.
- `generatore/`: modelli grafici, generatore delle immagini e `ISTRUZIONI.md`, cioè le regole su tono, format e contenuti (modificabili).
- `bot/pubblica.py`: gira ogni 15 minuti su GitHub Actions. Manda le anteprime su Telegram (✅/❌) e pubblica su Instagram alle 7:30 e alle 17:30.
- `stato/stato.json`: tiene traccia di cosa è già stato pubblicato.

Secret necessari (Settings → Secrets and variables → Actions): `TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID`, `IG_TOKEN`.

Su Telegram puoi scrivere **/stato** al bot per vedere i prossimi post in programma.
