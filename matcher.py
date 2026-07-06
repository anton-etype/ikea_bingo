"""Matchar versala ord i ett loggmeddelande mot IKEA-produktnamn.

Fristående från Slack – kan testas direkt:
    python matcher.py "Deploy klar till STOCKHOLM och MALMÖ, HEMNES svarar 200"
"""

import json
import random
import re
import time
from pathlib import Path

PRODUCTS_FILE = Path(__file__).with_name("ikea_products.json")
STOPWORDS_FILE = Path(__file__).with_name("stopwords.txt")
TRANSLATIONS_FILE = Path(__file__).with_name("translations.json")

# Ett kandidatord: helt versalt (inkl. ÅÄÖ m.fl.), minst MIN_LEN tecken.
TOKEN_RE = re.compile(r"[A-ZÅÄÖÉÈÀÜÆØ][A-ZÅÄÖÉÈÀÜÆØ0-9]{2,}")

# Mallarna använder "som {typ}" (inte "en {typ}") för att slippa en/ett-genus.
KOMMENTAR_MALLAR = [
    "☝️ *{namn}* finns faktiskt som {typ} hos IKEA.",
    "Visste ni att *{namn}* också finns som {typ} hos IKEA? 🛋️",
    "IKEA-varning 🚨 *{namn}* säljs även som {typ}.",
    "*{namn}*? Den har jag hemma – finns som {typ} hos IKEA. 🪑",
    "Nämnde någon *{namn}*? IKEA säljer den som {typ}. 🧾",
    "Psst 🤫 *{namn}* går att mecka ihop själv – som {typ} hos IKEA. 🔩",
    "Deploy till *{namn}* klar ✅ Nästa steg: montera den som {typ} enligt manualen. 📄",
    "REA! 🏷️ Just nu: *{namn}* som {typ} hos IKEA – buggar och montering ingår inte.",
    "Byt ut din trasiga *{namn}* idag! 🛒 Finns som {typ} på ett IKEA nära dig.",
    "Varför starta om *{namn}* när du kan köpa en ny? 😏 Finns som {typ} hos IKEA.",
    "Skandinavisk design möter serverhall 🇸🇪 *{namn}* finns som {typ} hos IKEA.",
    "Fri frakt på *{namn}*! 📦 ...i alla fall som {typ} från IKEA.",
    "Din *{namn}* förtjänar en paus ☕ Ta en kanelbulle och kika på den som {typ} på IKEA.",
    "Uptime? Snarare *upp*montering 🔧 *{namn}* finns som {typ} i IKEA-katalogen.",
    "*{namn}* nere igen? 😤 Uppgradera till träversionen – finns som {typ} hos IKEA.",
]


class Matcher:
    def __init__(self, cooldown_sekunder: int = 3600, min_len: int = 3):
        self.produkter = json.loads(PRODUCTS_FILE.read_text(encoding="utf-8"))
        self.cooldown = cooldown_sekunder
        self.min_len = min_len
        self.stopord = self._las_stopord()
        self._senast: dict[str, float] = {}   # namn -> senaste träfftid
        tr = json.loads(TRANSLATIONS_FILE.read_text(encoding="utf-8"))
        self.kat_sv = tr["kategorier"]
        self.typ_sv = tr["typer"]

    def _las_stopord(self) -> set[str]:
        if not STOPWORDS_FILE.exists():
            return set()
        rader = STOPWORDS_FILE.read_text(encoding="utf-8").splitlines()
        return {r.strip().upper() for r in rader
                if r.strip() and not r.startswith("#")}

    def _kandidater(self, text: str) -> set[str]:
        return {t for t in TOKEN_RE.findall(text) if len(t) >= self.min_len}

    def hitta(self, text: str, nu: float | None = None) -> list[dict]:
        """Returnerar träffar som inte ligger i cooldown eller på stopplistan.

        Uppdaterar cooldown-tiden för varje returnerad träff.
        """
        nu = time.time() if nu is None else nu
        traffar = []
        for namn in self._kandidater(text):
            if namn in self.stopord or namn not in self.produkter:
                continue
            if nu - self._senast.get(namn, 0.0) < self.cooldown:
                continue
            self._senast[namn] = nu
            info = self.produkter[namn]
            traffar.append({"namn": namn, **info})
        return traffar

    def kommentar(self, traff: dict) -> str:
        # Översätt om möjligt, annars faller vi tillbaka på engelska (gemener).
        typ = self.typ_sv.get(traff["typ"], traff["typ"].lower())
        mall = random.choice(KOMMENTAR_MALLAR)
        return mall.format(namn=traff["namn"], typ=typ)


if __name__ == "__main__":
    import sys
    text = " ".join(sys.argv[1:]) or "Deploy klar till STOCKHOLM, HEMNES svarar 200 OK"
    m = Matcher()
    print(f"Laddade {len(m.produkter)} produktnamn, {len(m.stopord)} stopord.\n")
    print("Text:", text, "\n")
    for t in m.hitta(text):
        print(m.kommentar(t))
