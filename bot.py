"""IKEA-bingo: Slack-bot som kommenterar loggmeddelanden vars versala ord
råkar vara IKEA-produktnamn.

Kräver två tokens (se .env.example):
  SLACK_BOT_TOKEN   xoxb-...   (bot-token, scope chat:write)
  SLACK_APP_TOKEN   xapp-...   (app-level token för Socket Mode, scope connections:write)

Kör:  python bot.py
"""

import logging
import os

from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from matcher import Matcher

load_dotenv()
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("ikea-bingo")

# Cooldown per produktnamn (sek) – hindrar spam när samma ort loggas ofta.
COOLDOWN = int(os.environ.get("IKEA_COOLDOWN", "3600"))

matcher = Matcher(cooldown_sekunder=COOLDOWN)
app = App(token=os.environ["SLACK_BOT_TOKEN"])


@app.event("message")
def pa_meddelande(event, client, logger):
    # Ignorera botmeddelanden, redigeringar och trådsvar-brus.
    if event.get("bot_id") or event.get("subtype"):
        return
    text = event.get("text", "")
    if not text:
        return

    for traff in matcher.hitta(text):
        logger.info("Träff: %s (%s)", traff["namn"], traff["typ"])
        client.chat_postMessage(
            channel=event["channel"],
            thread_ts=event["ts"],          # svara i tråd så kanalen inte spammas
            text=matcher.kommentar(traff),
        )


def main():
    handler = SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])
    log.info("IKEA-bingo startar (cooldown=%ss, %d produktnamn)…",
             COOLDOWN, len(matcher.produkter))
    handler.start()


if __name__ == "__main__":
    main()
