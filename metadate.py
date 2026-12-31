#!/usr/bin/env python3
"""metadate.py — ce spune o poză despre tine, înainte s-o postezi.

O unealtă simplă din atelierul lui R3V3R5 (Ziua 6: cum a devenit anonim).
Pozele poartă adesea date ascunse — metadate: modelul telefonului,
ora exactă, uneori chiar locul (GPS) unde au fost făcute. Unealta le
arată și, la cerere, le curăță din imaginile TALE, fără să atingă
originalul: scrie o copie curată, cu sufixul _curat.

Merge pe JPEG și PNG, doar cu biblioteca standard Python — nimic de
instalat, merge și în Termux pe telefon.

Exemple:
    python3 metadate.py poza.jpg            # arată metadatele
    python3 metadate.py --curata poza.jpg   # scrie poza_curat.jpg
"""

import argparse
import struct
import sys
from pathlib import Path

# Segmente JPEG care pot purta date personale: EXIF/XMP (APP1),
# comentarii (COM) și alte extensii (APP2-APP15, în afară de APP0/JFIF).
SEGMENTE_SUSPECTE = {0xE1, 0xFE} | set(range(0xE2, 0xF0))
# Bucăți PNG care pot purta text/date: tEXt, iTXt, zTXt, eXIf, tIME.
BUCATI_SUSPECTE = {b"tEXt", b"iTXt", b"zTXt", b"eXIf", b"tIME"}


def segmente_jpeg(date: bytes):
    """Parcurge segmentele unui JPEG: (marcaj, început, sfârșit)."""
    if not date.startswith(b"\xff\xd8"):
        return None
    i = 2
    while i + 4 <= len(date):
        if date[i] != 0xFF:
            break
        marcaj = date[i + 1]
        if marcaj == 0xDA:  # SOS: de aici începe imaginea propriu-zisă
            yield marcaj, i, len(date)
            return
        lungime = struct.unpack(">H", date[i + 2:i + 4])[0]
        yield marcaj, i, i + 2 + lungime
        i += 2 + lungime


def bucati_png(date: bytes):
    """Parcurge bucățile unui PNG: (tip, început, sfârșit)."""
    if not date.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    i = 8
    while i + 8 <= len(date):
        lungime = struct.unpack(">I", date[i:i + 4])[0]
        tip = date[i + 4:i + 8]
        yield tip, i, i + 12 + lungime
        i += 12 + lungime
        if tip == b"IEND":
            return


def texte_lizibile(date: bytes, minim: int = 4) -> list[str]:
    """Scoate șirurile de text vizibile dintr-un bloc de octeți."""
    rezultate, curent = [], bytearray()
    for octet in date + b"\x00":
        if 32 <= octet < 127:
            curent.append(octet)
        else:
            if len(curent) >= minim:
                rezultate.append(curent.decode("ascii", "replace"))
            curent = bytearray()
    return rezultate


def analizeaza(cale: Path) -> int:
    date = cale.read_bytes()
    gasite = []
    if date.startswith(b"\xff\xd8"):
        print(f"{cale.name}: JPEG, {len(date)} octeți")
        for marcaj, start, stop in segmente_jpeg(date):
            if marcaj in SEGMENTE_SUSPECTE:
                nume = "COM (comentariu)" if marcaj == 0xFE else f"APP{marcaj - 0xE0}"
                texte = texte_lizibile(date[start + 4:stop])
                gasite.append((nume, stop - start, texte[:6]))
    elif date.startswith(b"\x89PNG"):
        print(f"{cale.name}: PNG, {len(date)} octeți")
        for tip, start, stop in bucati_png(date):
            if tip in BUCATI_SUSPECTE:
                texte = texte_lizibile(date[start + 8:stop - 4])
                gasite.append((tip.decode(), stop - start, texte[:6]))
    else:
        print(f"{cale.name}: format necunoscut (doar JPEG/PNG).")
        return 1
    if not gasite:
        print("Nicio metadată suspectă găsită. Poza vorbește puțin despre tine. ✅")
        return 0
    for nume, marime, texte in gasite:
        print(f"  ⚠ {nume}: {marime} octeți")
        for text in texte:
            print(f"      „{text}”")
    print("Atenție: metadatele pot conține telefonul, ora și chiar locul (GPS).")
    print("Curăță-le înainte de postare:  python3 metadate.py --curata", cale.name)
    return 2


def curata(cale: Path) -> int:
    date = cale.read_bytes()
    if date.startswith(b"\xff\xd8"):
        bucati = [date[:2]]
        eliminate = 0
        for marcaj, start, stop in segmente_jpeg(date):
            if marcaj in SEGMENTE_SUSPECTE:
                eliminate += stop - start
                continue
            bucati.append(date[start:stop])
        rezultat = b"".join(bucati)
    elif date.startswith(b"\x89PNG"):
        bucati = [date[:8]]
        eliminate = 0
        for tip, start, stop in bucati_png(date):
            if tip in BUCATI_SUSPECTE:
                eliminate += stop - start
                continue
            bucati.append(date[start:stop])
        rezultat = b"".join(bucati)
    else:
        print(f"{cale.name}: format necunoscut (doar JPEG/PNG).")
        return 1
    destinatie = cale.with_name(cale.stem + "_curat" + cale.suffix)
    destinatie.write_bytes(rezultat)
    print(f"Copie curată: {destinatie.name} ({len(rezultat)} octeți, "
          f"eliminați {eliminate} octeți de metadate). Originalul neatins.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Arată/curăță metadatele din pozele tale (JPEG/PNG).")
    parser.add_argument("--curata", action="store_true",
                        help="scrie o copie fără metadate (originalul rămâne)")
    parser.add_argument("fisiere", nargs="+", help="imaginile tale de verificat")
    args = parser.parse_args()
    cod = 0
    for nume in args.fisiere:
        cale = Path(nume)
        if not cale.is_file():
            print(f"Nu găsesc fișierul: {nume}")
            cod = 1
            continue
        rezultat = curata(cale) if args.curata else analizeaza(cale)
        cod = max(cod, rezultat) if not args.curata else cod
    return cod


if __name__ == "__main__":
    raise SystemExit(main())
