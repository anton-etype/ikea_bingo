# IKEA-bingo 🛋️

En Slack-bot som läser loggmeddelanden och, när ett versalt ord råkar vara ett
IKEA-produktnamn (t.ex. `STOCKHOLM`, `HEMNES`, `MALM`), svarar med en kul
kommentar i tråd.

## Hur det funkar

```
Loggkanal → message-event (Socket Mode) → matcher.py → svar i tråd
```

- **`build_dataset.py`** – engångsskript som bygger `ikea_products.json` ur
  Kaggle-datasetet (`ikea-us-products-dataset/ikea_sample_file.json`).
- **`matcher.py`** – plockar ut versala ord, slår upp mot produktnamnen,
  respekterar stopplista (`stopwords.txt`) och cooldown per namn.
- **`translations.json`** – svenska översättningar av kategorier och de
  vanligaste produkttyperna. Okända typer visas på engelska (gemener).
  Fyll bara på fler rader för högre täckning – ingen kodändring behövs.
- **`bot.py`** – Slack-lyssnare (slack_bolt, Socket Mode).

## Kom igång

```bash
pip install -r requirements.txt
python build_dataset.py          # skapar ikea_products.json (1501 namn)
python matcher.py "Deploy till STOCKHOLM klar, HEMNES svarar 200"   # test utan Slack
```

### Slack-app (engångs)

1. Skapa en app på <https://api.slack.com/apps>.
2. **Socket Mode** → slå på. Skapa en app-level token med scope
   `connections:write` → `SLACK_APP_TOKEN` (`xapp-…`).
3. **OAuth & Permissions** → bot-scope `chat:write`. Installera i workspace →
   `SLACK_BOT_TOKEN` (`xoxb-…`).
4. **Event Subscriptions** → slå på → prenumerera på bot-eventet
   `message.channels` (och `message.groups` för privata kanaler).
5. Bjud in boten i loggkanalerna: `/invite @ikea-bingo`.

### Kör

```bash
cp .env.example .env             # fyll i era tokens
python bot.py
```

## Drift

Kör som långkörande tjänst (systemd/container). Socket Mode kräver bara
**utgående** anslutning – ingen publik URL behövs.

## Justera

- **Färre/fler träffar:** redigera `stopwords.txt` eller `min_len` i `matcher.py`.
- **Spamskydd:** `IKEA_COOLDOWN` (sek) i `.env`.
- **Roligare svar:** `KOMMENTAR_MALLAR` i `matcher.py`.
