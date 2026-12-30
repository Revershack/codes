#!/usr/bin/env python3
"""backup_zilnic.py — copie de siguranță automată, cu rotație.

O unealtă simplă de Linux, din atelierul lui R3V3R5.
Împachetează un folder într-o arhivă ZIP cu data și ora în nume,
calculează amprenta SHA-256 a arhivei și păstrează doar ultimele
N copii, ca discul să nu se umple. Perfectă de programat zilnic
cu cron, ca apărarea să lucreze și când dormi.

Exemple:
    python3 backup_zilnic.py ~/documente ~/backup
    python3 backup_zilnic.py ~/documente ~/backup --pastreaza 14
    # în crontab (crontab -e), în fiecare noapte la 03:30:
    # 30 3 * * * python3 ~/backup_zilnic.py ~/documente ~/backup
"""

import argparse
import hashlib
import sys
import zipfile
from datetime import datetime
from pathlib import Path


def amprenta(path: Path) -> str:
    """Calculează SHA-256 citind fișierul în bucăți."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for bucata in iter(lambda: f.read(8192), b""):
            h.update(bucata)
    return h.hexdigest()


def fa_backup(sursa: Path, destinatie: Path, prefix: str) -> tuple[Path, int]:
    """Creează arhiva ZIP și returnează (calea arhivei, nr. de fișiere)."""
    moment = datetime.now().strftime("%Y%m%d-%H%M%S")
    arhiva = destinatie / f"{prefix}_{moment}.zip"
    # Dacă rulezi de două ori în aceeași secundă, nu suprascrie copia veche.
    contor = 2
    while arhiva.exists():
        arhiva = destinatie / f"{prefix}_{moment}_{contor}.zip"
        contor += 1

    numar = 0
    with zipfile.ZipFile(arhiva, "w", zipfile.ZIP_DEFLATED) as zip_:
        for fisier in sorted(sursa.rglob("*")):
            # Sărim folderele și legăturile simbolice: arhivăm doar fișiere reale.
            if fisier.is_symlink() or not fisier.is_file():
                continue
            # În arhivă, căile pornesc cu numele folderului-sursă,
            # ca la dezarhivare să nu se împrăștie fișierele peste tot.
            zip_.write(fisier, Path(sursa.name) / fisier.relative_to(sursa))
            numar += 1
    return arhiva, numar


def rotatie(destinatie: Path, prefix: str, pastreaza: int) -> list[Path]:
    """Șterge copiile vechi, păstrând cele mai noi `pastreaza` arhive.

    Atinge DOAR fișiere numite <prefix>_*.zip din folderul de destinație
    (plus amprenta lor .sha256) — nimic altceva nu e șters vreodată.
    """
    copii = sorted(destinatie.glob(f"{prefix}_*.zip"),
                   key=lambda p: p.stat().st_mtime)
    de_sters = copii[:-pastreaza] if len(copii) > pastreaza else []
    for veche in de_sters:
        veche.unlink()
        amprenta_veche = veche.with_suffix(".zip.sha256")
        if amprenta_veche.exists():
            amprenta_veche.unlink()
    return de_sters


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Copie de siguranță ZIP, cu dată în nume și rotație.")
    parser.add_argument("sursa", help="folderul de salvat")
    parser.add_argument("destinatie", help="folderul unde ajung copiile")
    parser.add_argument("--pastreaza", type=int, default=7,
                        help="câte copii păstrăm (implicit 7)")
    parser.add_argument("--prefix", default="backup",
                        help="prefixul numelui arhivei (implicit: backup)")
    args = parser.parse_args()

    sursa = Path(args.sursa).expanduser().resolve()
    destinatie = Path(args.destinatie).expanduser().resolve()

    if not sursa.is_dir():
        print(f"Folderul-sursă nu există: {sursa}", file=sys.stderr)
        return 1
    if args.pastreaza < 1:
        print("--pastreaza trebuie să fie cel puțin 1.", file=sys.stderr)
        return 1
    # Destinația în interiorul sursei ar însemna backup la backup, la infinit.
    if destinatie == sursa or sursa in destinatie.parents:
        print("Destinația nu poate fi în interiorul folderului-sursă.",
              file=sys.stderr)
        return 1

    destinatie.mkdir(parents=True, exist_ok=True)
    arhiva, numar = fa_backup(sursa, destinatie, args.prefix)

    digest = amprenta(arhiva)
    arhiva.with_suffix(".zip.sha256").write_text(
        f"{digest}  {arhiva.name}\n", encoding="utf-8")

    sterse = rotatie(destinatie, args.prefix, args.pastreaza)

    marime_kb = arhiva.stat().st_size / 1024
    print(f"Backup creat: {arhiva}")
    print(f"Fișiere arhivate: {numar} | mărime: {marime_kb:.1f} KB")
    print(f"SHA-256: {digest}")
    if sterse:
        print(f"Copii vechi șterse (rotație, păstrăm {args.pastreaza}): "
              f"{len(sterse)}")
    print("Gata. Apărarea bună lucrează și când dormi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
