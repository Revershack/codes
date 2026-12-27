#!/usr/bin/env python3
"""scut_phishing.py — scutul anti-phishing al lui R3V3R5.

Analizează un link sau un mesaj suspect și îți arată semnalele de alarmă:
urgență falsă, domeniu care imită unul cunoscut, adresă IP în loc de nume,
link scurtat, cereri de parolă sau de cod. Nu deschide linkul — îl citește
doar ca text, deci e sigur de rulat pe orice mesaj primit.

Exemple:
    python3 scut_phishing.py "https://banca-mea-secure.example/login"
    python3 scut_phishing.py --text "URGENT! Contul tău va fi șters azi!"
"""

import argparse
import re
import sys
from urllib.parse import urlparse

# Cuvinte care creează panică — arma preferată a escrocilor.
CUVINTE_URGENTA = [
    "urgent", "imediat", "azi", "acum", "șters", "sters", "blocat",
    "suspendat", "expiră", "expira", "ultima șansă", "ultima sansa",
    "verifică acum", "verifica acum", "acțiune necesară", "actiune necesara",
]

# Lucruri pe care nicio firmă serioasă nu ți le cere prin mesaj.
CERERI_PERICULOASE = [
    "parola", "parolă", "codul primit", "cod de verificare", "pin",
    "datele cardului", "numărul cardului", "numarul cardului", "cvv",
]

# Servicii de scurtare a linkurilor: ascund destinația reală.
DOMENII_SCURTATE = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd"}


def analizeaza(text: str) -> tuple[int, list[str]]:
    """Returnează (scor de risc, lista semnalelor de alarmă găsite)."""
    scor = 0
    semnale: list[str] = []
    jos = text.lower()

    # 1. Urgența falsă: te grăbește ca să nu gândești.
    gasite = [c for c in CUVINTE_URGENTA if c in jos]
    if gasite:
        scor += 2
        semnale.append(f"Urgență falsă: {', '.join(gasite)} — panica oprește gândirea.")

    # 2. Cereri de secrete: parola și codurile nu se dau nimănui.
    gasite = [c for c in CERERI_PERICULOASE if c in jos]
    if gasite:
        scor += 3
        semnale.append(f"Îți cere secrete: {', '.join(gasite)} — nu le da niciodată.")

    # 3. Verificăm fiecare link din text, fără să-l deschidem.
    for link in re.findall(r"https?://[^\s\"'<>]+", text):
        parti = urlparse(link)
        gazda = (parti.hostname or "").lower()

        if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", gazda):
            scor += 3
            semnale.append(f"Link spre o adresă IP ({gazda}), nu spre un nume de firmă.")

        if gazda in DOMENII_SCURTATE:
            scor += 2
            semnale.append(f"Link scurtat ({gazda}): destinația reală e ascunsă.")

        if "@" in parti.netloc:
            scor += 3
            semnale.append("Link cu @: partea dinainte e decor, contează ce e după @.")

        if gazda.count("-") >= 2:
            scor += 1
            semnale.append(f"Domeniu plin de cratime ({gazda}): imitațiile le adoră.")

        if parti.scheme == "http":
            scor += 1
            semnale.append("Link http, fără s: conexiunea nu e criptată.")

    return scor, semnale


def verdict(scor: int) -> str:
    if scor == 0:
        return "VERDE: niciun semnal clasic de phishing. Totuși, verifică expeditorul."
    if scor <= 3:
        return "GALBEN: fii prudent. Intră pe site tastând tu adresa, nu din mesaj."
    return "ROȘU: aproape sigur phishing. Nu da click, nu răspunde, șterge mesajul."


def main() -> int:
    parser = argparse.ArgumentParser(description="Scut anti-phishing: analizează un link sau un mesaj suspect.")
    parser.add_argument("text", nargs="*", help="linkul sau mesajul de verificat")
    args = parser.parse_args()

    text = " ".join(args.text).strip()
    if not text:
        print("Dă-mi un link sau un mesaj de verificat.", file=sys.stderr)
        print('Exemplu: python3 scut_phishing.py "https://exemplu-suspect.example/login"',
              file=sys.stderr)
        return 1

    scor, semnale = analizeaza(text)
    print(f"Scor de risc: {scor}")
    for semnal in semnale:
        print(f"  ⚠ {semnal}")
    print(verdict(scor))
    return 0 if scor <= 3 else 2


if __name__ == "__main__":
    raise SystemExit(main())
