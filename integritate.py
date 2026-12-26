#!/usr/bin/env python3
"""integritate.py — amprenta digitală a fișierelor tale (SHA-256).

O unealtă simplă de Linux, din atelierul lui R3V3R5.
Îți spune dacă un fișier a fost modificat, comparându-i amprenta
cu una salvată anterior. Dacă o singură literă se schimbă,
amprenta devine complet alta.

Exemple:
    python3 integritate.py jurnal.txt            # arată amprenta
    python3 integritate.py --salveaza jurnal.txt # salvează amprenta
    python3 integritate.py --verifica jurnal.txt # verifică dacă s-a schimbat
"""

import argparse
import hashlib
import sys
from pathlib import Path


def amprenta(path: Path) -> str:
    """Calculează SHA-256 citind fișierul în bucăți (merge și pe fișiere mari)."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for bucata in iter(lambda: f.read(8192), b""):
            h.update(bucata)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Amprenta SHA-256 a unui fișier.")
    parser.add_argument("fisier", help="fișierul de verificat")
    grup = parser.add_mutually_exclusive_group()
    grup.add_argument("--salveaza", action="store_true",
                      help="salvează amprenta în <fisier>.sha256")
    grup.add_argument("--verifica", action="store_true",
                      help="compară amprenta cu cea salvată")
    args = parser.parse_args()

    path = Path(args.fisier)
    if not path.is_file():
        print(f"Fișierul nu există: {path}", file=sys.stderr)
        return 1

    digest = amprenta(path)
    fisier_amprenta = path.with_suffix(path.suffix + ".sha256")

    if args.salveaza:
        fisier_amprenta.write_text(digest + "\n", encoding="utf-8")
        print(f"Amprentă salvată în {fisier_amprenta}")
        print(digest)
        return 0

    if args.verifica:
        if not fisier_amprenta.is_file():
            print("Nu există o amprentă salvată. Rulează mai întâi --salveaza.",
                  file=sys.stderr)
            return 1
        salvata = fisier_amprenta.read_text(encoding="utf-8").strip()
        if digest == salvata:
            print(f"OK: {path} nu a fost modificat.")
            return 0
        print(f"ATENȚIE: {path} S-A SCHIMBAT față de amprenta salvată!")
        return 2

    print(f"{digest}  {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
