#!/usr/bin/env python3
"""analizor_loguri.py — cine a bătut la ușa calculatorului tău?

O unealtă simplă de Linux, din atelierul lui R3V3R5.
Citește un fișier de log (jurnal) al propriului calculator sau server
și îți arată, pe scurt:
  - câte linii are logul și câte par suspecte;
  - ce adrese IP apar cel mai des;
  - ce adrese au multe încercări eșuate / acces refuzat
    (posibilă ghicire de parole sau scanare) — le marchează cu ⚠.

Nu trimite nimic pe rețea și nu modifică fișierul: doar îl citește.
Folosește-l doar pe logurile sistemelor tale sau ale celor pentru
care ai permisiune clară.

Exemple:
    python3 analizor_loguri.py /var/log/auth.log
    python3 analizor_loguri.py server.log --prag 3
    python3 analizor_loguri.py server.log --top 5
"""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

# O adresă IPv4 are forma 192.168.1.10 — patru numere separate de puncte.
# Expresia de mai jos o „pescuiește” din orice linie de log.
MODEL_IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")

# Cuvinte care, într-un log, înseamnă de obicei „ceva n-a mers”:
# autentificare eșuată, acces refuzat, utilizator invalid, eroare.
# Le căutăm fără să conteze literele mari/mici (de aceea .lower()).
CUVINTE_SUSPECTE = (
    "failed",
    "failure",
    "denied",
    "invalid",
    "refused",
    "error",
    "401",  # cod HTTP: neautorizat
    "403",  # cod HTTP: interzis
)


def este_suspecta(linia: str) -> bool:
    """Spune dacă o linie de log pare o încercare eșuată / refuzată."""
    text = linia.lower()
    return any(cuvant in text for cuvant in CUVINTE_SUSPECTE)


def analizeaza(cale: Path):
    """Citește logul linie cu linie și numără aparițiile.

    Returnează (total_linii, linii_suspecte, aparitii_ip, suspecte_ip),
    unde ultimele două sunt contoare (Counter): adresă IP -> număr.
    Citim linie cu linie, nu tot fișierul odată, ca să meargă
    și pe loguri mari fără să umplem memoria.
    """
    total = 0
    suspecte = 0
    aparitii_ip: Counter = Counter()
    suspecte_ip: Counter = Counter()

    with cale.open("r", encoding="utf-8", errors="replace") as fisier:
        for linia in fisier:
            total += 1
            suspecta = este_suspecta(linia)
            if suspecta:
                suspecte += 1
            for ip in MODEL_IP.findall(linia):
                aparitii_ip[ip] += 1
                if suspecta:
                    suspecte_ip[ip] += 1

    return total, suspecte, aparitii_ip, suspecte_ip


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Analizează un log și arată cine a bătut repetat la ușă."
    )
    parser.add_argument("log", help="fișierul de log de analizat")
    parser.add_argument(
        "--prag",
        type=int,
        default=5,
        help="de la câte linii suspecte marcăm o adresă cu ⚠ (implicit 5)",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="câte adrese arătăm în clasament (implicit 10)",
    )
    args = parser.parse_args(argv)

    cale = Path(args.log)
    if not cale.is_file():
        print(f"Eroare: nu găsesc fișierul {cale}", file=sys.stderr)
        return 1

    total, suspecte, aparitii_ip, suspecte_ip = analizeaza(cale)

    print(f"Log analizat: {cale}")
    print(f"Linii totale: {total} | linii suspecte: {suspecte}")
    print(f"Adrese IP diferite: {len(aparitii_ip)}")

    if not aparitii_ip:
        print("\nNicio adresă IP în log. Nimeni n-a bătut la ușă — sau logul e gol.")
        return 0

    print(f"\nCele mai active adrese (top {args.top}):")
    for ip, numar in aparitii_ip.most_common(args.top):
        rele = suspecte_ip.get(ip, 0)
        semn = "  ⚠ ATENȚIE: multe încercări eșuate" if rele >= args.prag else ""
        print(f"  {ip:<16} {numar:>5} apariții | {rele:>5} suspecte{semn}")

    periculoase = [ip for ip, n in suspecte_ip.items() if n >= args.prag]
    if periculoase:
        print(
            f"\n⚠ {len(periculoase)} adresă(e) peste pragul de {args.prag} "
            "încercări suspecte."
        )
        print("Ce faci: verifică dacă recunoști adresele, întărește parolele,")
        print("activează autentificarea în doi pași și închide serviciile nefolosite.")
        return 2  # cod diferit de 0: alte scripturi pot reacționa automat

    print("\n✅ Nicio adresă nu a trecut pragul de alarmă. Ușa e liniștită.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
