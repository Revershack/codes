#!/usr/bin/env python3
"""jurnal_evenimente.py — pune evenimentele în ordine și caută tipare.

Unealtă din atelierul lui R3V3R5, Ziua 7. Citește un fișier text cu
evenimente de forma:

    2027-01-01 00:00 Mesaj primit la miezul nopții
    2026-12-31 03:33 Încercare eșuată de autentificare

Apoi le sortează cronologic, arată distanța dintre ele și semnalează
orele care se repetă (tiparul clasic al unui robot sau al unei sarcini
programate) și grupurile de evenimente apropiate în timp.

Nu trimite nimic pe rețea și nu modifică fișierul: doar îl citește.
Folosește-l pe jurnalele sistemelor tale sau ale celor pentru care ai
permisiune clară. Merge cu biblioteca standard, inclusiv în Termux.

Exemple:
    python3 jurnal_evenimente.py evenimente.txt
    python3 jurnal_evenimente.py evenimente.txt --fereastra 10
"""

import argparse
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

# O linie validă: dată, oră (cu secunde opționale), apoi descrierea.
MODEL = re.compile(
    r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}(?::\d{2})?)\s+(.+)$"
)


def citeste(cale: Path):
    """Întoarce (evenimente, linii_necitite). Eveniment = (moment, text)."""
    evenimente = []
    necitite = []
    for linie in cale.read_text(encoding="utf-8", errors="replace").splitlines():
        linie = linie.strip()
        if not linie or linie.startswith("#"):
            continue
        potrivire = MODEL.match(linie)
        if not potrivire:
            necitite.append(linie)
            continue
        data, ora, text = potrivire.groups()
        format_ora = "%Y-%m-%d %H:%M:%S" if len(ora) == 8 else "%Y-%m-%d %H:%M"
        try:
            moment = datetime.strptime(f"{data} {ora}", format_ora)
        except ValueError:
            necitite.append(linie)
            continue
        evenimente.append((moment, text))
    evenimente.sort(key=lambda e: e[0])
    return evenimente, necitite


def distanta(secunde: float) -> str:
    """Transformă secundele într-un text prietenos: 3z 4h, 2h 15m, 40s."""
    secunde = int(secunde)
    zile, rest = divmod(secunde, 86400)
    ore, rest = divmod(rest, 3600)
    minute, sec = divmod(rest, 60)
    if zile:
        return f"{zile}z {ore}h"
    if ore:
        return f"{ore}h {minute}m"
    if minute:
        return f"{minute}m {sec}s"
    return f"{sec}s"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sortează evenimente cu dată/oră și caută tipare în timp."
    )
    parser.add_argument("fisier", help="fișierul text cu evenimente")
    parser.add_argument(
        "--fereastra", type=int, default=5,
        help="minute între evenimente ca să fie considerate un grup (implicit 5)",
    )
    args = parser.parse_args()

    cale = Path(args.fisier)
    if not cale.is_file():
        print(f"Nu găsesc fișierul: {args.fisier}", file=sys.stderr)
        return 1

    evenimente, necitite = citeste(cale)
    if not evenimente:
        print("Niciun eveniment valid găsit. Format: AAAA-LL-ZZ HH:MM descriere")
        return 1

    print(f"Evenimente: {len(evenimente)} | linii necitite: {len(necitite)}")
    print(f"Perioadă: {evenimente[0][0]:%Y-%m-%d %H:%M} → "
          f"{evenimente[-1][0]:%Y-%m-%d %H:%M}\n")

    print("Linia timpului:")
    anterior = None
    for moment, text in evenimente:
        if anterior is None:
            semn = "        "
        else:
            semn = f"+{distanta((moment - anterior).total_seconds()):>7}"
        print(f"  {moment:%Y-%m-%d %H:%M}  {semn}  {text}")
        anterior = moment

    # Tipar 1: aceeași oră:minut în zile diferite = robot / sarcină programată.
    ore = Counter(m.strftime("%H:%M") for m, _ in evenimente)
    repetate = {ora: n for ora, n in ore.items() if n >= 2}
    print()
    if repetate:
        for ora, n in sorted(repetate.items()):
            print(f"  ⚠ Ora {ora} se repetă de {n} ori — "
                  "tipar de robot sau sarcină programată.")
    else:
        print("  Nicio oră repetată: niciun tipar evident de robot.")

    # Tipar 2: grupuri de evenimente apropiate (posibilă activitate în rafală).
    grupuri = []
    grup = [evenimente[0]]
    for eveniment in evenimente[1:]:
        diferenta = (eveniment[0] - grup[-1][0]).total_seconds() / 60
        if diferenta <= args.fereastra:
            grup.append(eveniment)
        else:
            if len(grup) >= 3:
                grupuri.append(grup)
            grup = [eveniment]
    if len(grup) >= 3:
        grupuri.append(grup)

    if grupuri:
        for grup in grupuri:
            print(f"  ⚠ Grup de {len(grup)} evenimente între "
                  f"{grup[0][0]:%H:%M} și {grup[-1][0]:%H:%M} "
                  f"({grup[0][0]:%Y-%m-%d}) — activitate în rafală.")

    if necitite:
        print(f"\nLinii ignorate (fără dată/oră validă): {len(necitite)}")
        for linie in necitite[:5]:
            print(f"  ? {linie[:80]}")

    # Cod 2 dacă am găsit un tipar: alte scripturi pot reacționa automat.
    return 2 if (repetate or grupuri) else 0


if __name__ == "__main__":
    raise SystemExit(main())
