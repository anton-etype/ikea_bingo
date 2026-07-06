"""Bygger ikea_products.json ur Kaggle-datasetet.

Datasetet (ikea-us-products-dataset/ikea_sample_file.json) är en JSON-array
där varje produkt har:
  - product_title:  "MALM High bed frame/4 storage boxes - white Full"
  - breadcrumbs:    "Products/Furniture/Beds/Bed frames/MALM High bed frame..."

Produktnamnet står först i versaler. Sista breadcrumb-elementet innehåller
namn + produkttyp utan färg-/storleksvariant och är därför renare än titeln.
Kombinamn ("BILLY / OXBERG", "GODMORGON/TOLKEN") splittas så varje enskilt
namn kan matchas var för sig.

Resultat (ikea_products.json):
  { "MALM": {"typ": "High bed frame/4 storage boxes",
             "kategori": "Furniture",
             "exempel": "MALM High bed frame..."}, ... }
"""

import json
import re
from pathlib import Path

SRC = Path("ikea-us-products-dataset/ikea_sample_file.json")
DST = Path("ikea_products.json")

# Ett namn-token: inleds med versal bokstav (inkl. ÅÄÖ m.fl.), följt av
# versaler/siffror/+. Ex: MALM, BESTÅ, IKEA, 365+ hanteras via efterföljande +.
NAME_TOKEN = r"[A-ZÅÄÖÉÈÀÜÆØ][A-ZÅÄÖÉÈÀÜÆØ0-9]*\+?"
# Ledande namndel: ett eller flera namn-token separerade med / (ev. mellanslag).
LEADING_NAMES = re.compile(rf"^((?:{NAME_TOKEN})(?:\s*/\s*{NAME_TOKEN})*)\s+(.*)$")
SINGLE_TOKEN = re.compile(rf"^{NAME_TOKEN}$")

# Avslutande mått/antal att skala bort, ex: '82 7/8x92 7/8 "', ', set of 3'.
TRAILING_DIM = re.compile(r"[\d/x×.,\s\"]+$")

# Generiska "namn" som inte är riktiga produktnamn att skämta om.
SKIP = {"IKEA"}


def clean_type(typ: str) -> str:
    """Skalar bort färg-/storleksvariant så bara produkttypen blir kvar."""
    typ = typ.split(" - ", 1)[0]            # klipp vid färg-/variantdelen
    typ = TRAILING_DIM.sub("", typ)          # ta bort avslutande mått
    return typ.strip(" ,/")


def parse_entry(title: str, crumbs: str):
    """Returnerar (lista_av_namn, typ, kategori) eller None."""
    # Använd sista breadcrumb-elementet om det finns (renare än titeln).
    source = title
    kategori = ""
    if crumbs:
        parts = [p.strip() for p in crumbs.split("/") if p.strip()]
        # breadcrumbs delas på "/" vilket även splittrar kombinamn i sista
        # elementet – bygg ihop svansen från den punkt där namndelen börjar.
        # Enklare: ta toppkategori från index 1 och använd titeln för namn/typ.
        if len(parts) >= 2 and parts[0].lower() == "products":
            kategori = parts[1]

    m = LEADING_NAMES.match(source)
    if not m:
        return None
    namndel, typ = m.group(1), clean_type(m.group(2).strip())
    # Splitta kombinamn och behåll bara giltiga enskilda token.
    namn = [n.strip() for n in namndel.split("/")]
    namn = [n for n in namn if SINGLE_TOKEN.match(n) and n not in SKIP and len(n) >= 2]
    if not namn:
        return None
    # Trimma bort en avslutande ", 2-seat" e.d. är ok att behålla – ger färg åt skämtet.
    return namn, typ, kategori


def main():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    produkter = {}
    for d in data:
        res = parse_entry(d.get("product_title", ""), d.get("breadcrumbs", ""))
        if not res:
            continue
        namn, typ, kategori = res
        for n in namn:
            # Behåll första (ofta mest representativa) förekomsten; fyll i
            # kategori/typ om en tidigare post saknade det.
            if n not in produkter:
                produkter[n] = {"typ": typ, "kategori": kategori,
                                "exempel": d.get("product_title", "")}
            else:
                if not produkter[n]["kategori"] and kategori:
                    produkter[n]["kategori"] = kategori

    DST.write_text(json.dumps(produkter, ensure_ascii=False, indent=1,
                              sort_keys=True), encoding="utf-8")
    print(f"Skrev {len(produkter)} produktnamn till {DST}")
    # Liten stickprovsutskrift.
    for n in ["MALM", "BILLY", "OXBERG", "STOCKHOLM", "HEMNES", "KALLAX"]:
        if n in produkter:
            print(f"  {n}: {produkter[n]['typ']}  [{produkter[n]['kategori']}]")


if __name__ == "__main__":
    main()
