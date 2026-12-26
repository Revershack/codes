#!/usr/bin/env python3
"""
dorks.py — Generator de Google Dorks pentru auditul domeniului TĂU
Autor: R3V3R5

Un "dork" e o căutare avansată care scoate la iveală ce Google a indexat
despre un domeniu: fișiere expuse din greșeală, pagini de login, backup-uri,
erori, subdomenii. Hackerii etici le folosesc la recon; proprietarii, ca să
se curețe înainte să le găsească altcineva.

Scriptul GENEREAZĂ dork-urile și linkurile de căutare — tu le deschizi în
browser și analizezi rezultatele. Nu scrapează Google (ar fi blocat oricum).

Exemple:
  python3 dorks.py example.com
  python3 dorks.py example.com --categorie fisiere
  python3 dorks.py example.com --html raport.html   # raport cu linkuri clickabile
  python3 dorks.py example.com --deschide 3         # deschide dork-ul nr. 3 (Termux)

Categorii: toate, fisiere, login, erori, subdomenii, documente, cod
Regula R3V3R5: domeniul tău sau cu permisiune. Ce găsești expus, raportezi
responsabil — nu descarci date ale altora.
"""

import argparse
import html
import subprocess
import sys
import urllib.parse

VERDE = "\033[92m"
GALBEN = "\033[93m"
CYAN = "\033[96m"
RESET = "\033[0m"

# (categorie, descriere, sablon cu {d} = domeniu)
DORKS = [
    # Fișiere expuse din greșeală — aur pentru audit
    ("fisiere", "Fișiere de configurare expuse", "site:{d} ext:env OR ext:ini OR ext:conf OR ext:config"),
    ("fisiere", "Backup-uri și arhive", "site:{d} ext:sql OR ext:bak OR ext:zip OR ext:tar OR ext:gz"),
    ("fisiere", "Log-uri publice", "site:{d} ext:log"),
    ("fisiere", "Directoare listate (index of)", "site:{d} intitle:\"index of\""),
    ("fisiere", "Fișiere .git expuse", "site:{d} inurl:.git"),
    ("fisiere", "Chei și parole în pagini indexate", "site:{d} \"password\" OR \"api_key\" OR \"secret\" filetype:txt"),
    # Pagini de autentificare și administrare
    ("login", "Pagini de login", "site:{d} inurl:login OR inurl:signin OR intitle:login"),
    ("login", "Panouri de administrare", "site:{d} inurl:admin OR inurl:dashboard OR inurl:wp-admin"),
    ("login", "phpMyAdmin / baze de date web", "site:{d} inurl:phpmyadmin OR intitle:phpMyAdmin"),
    # Erori care trădează tehnologia
    ("erori", "Erori SQL indexate", "site:{d} \"SQL syntax\" OR \"mysql_fetch\" OR \"ORA-\""),
    ("erori", "Erori PHP / stack traces", "site:{d} \"Fatal error\" OR \"Warning:\" \"on line\""),
    ("erori", "Pagini de debug/test", "site:{d} inurl:test OR inurl:debug OR inurl:dev OR inurl:staging"),
    # Suprafață de atac: subdomenii și pagini
    ("subdomenii", "Toate paginile indexate", "site:{d}"),
    ("subdomenii", "Subdomenii (fără www)", "site:*.{d} -www"),
    ("subdomenii", "Parametri în URL (posibile puncte de intrare)", "site:{d} inurl:?id= OR inurl:?page= OR inurl:?file="),
    # Documente publice
    ("documente", "PDF-uri și documente", "site:{d} ext:pdf OR ext:doc OR ext:xls OR ext:ppt"),
    ("documente", "Documente cu mențiunea confidențial", "site:{d} \"confidențial\" OR \"confidential\" OR \"intern\""),
    ("documente", "Adrese de e-mail indexate", "site:{d} \"@{d}\""),
    # Cod sursă scăpat pe web
    ("cod", "Cod pe GitHub cu domeniul", "site:github.com \"{d}\""),
    ("cod", "Paste-uri cu domeniul", "site:pastebin.com \"{d}\""),
    ("cod", "Chei API în cod public", "\"{d}\" \"api_key\" OR \"apikey\" OR \"secret_key\""),
]

CATEGORII = sorted({c for c, _, _ in DORKS})


def link_cautare(dork):
    return "https://www.google.com/search?q=" + urllib.parse.quote_plus(dork)


def genereaza(domeniu, categorie):
    return [(cat, desc, sablon.format(d=domeniu))
            for cat, desc, sablon in DORKS
            if categorie in ("toate", cat)]


def raport_html(domeniu, dorks, cale):
    randuri = "\n".join(
        f'<tr><td>{i}</td><td>{html.escape(cat)}</td>'
        f'<td>{html.escape(desc)}</td>'
        f'<td><code>{html.escape(dork)}</code></td>'
        f'<td><a href="{link_cautare(dork)}" target="_blank">Caută</a></td></tr>'
        for i, (cat, desc, dork) in enumerate(dorks, 1))
    continut = f"""<!DOCTYPE html>
<html lang="ro"><head><meta charset="utf-8">
<title>Dorks R3V3R5 — {html.escape(domeniu)}</title>
<style>body{{background:#0a0f0a;color:#c8ffc8;font-family:monospace;padding:20px}}
a{{color:#00ff66}}table{{border-collapse:collapse;width:100%}}
td,th{{border:1px solid #1f3d1f;padding:8px;text-align:left;vertical-align:top}}
code{{color:#ffe27a}}</style></head><body>
<h1>🟢 Google Dorks — {html.escape(domeniu)}</h1>
<p>Audit propriu / cu permisiune. Apasă „Caută” și analizează rezultatele.</p>
<table><tr><th>#</th><th>Categorie</th><th>Ce caută</th><th>Dork</th><th></th></tr>
{randuri}</table></body></html>"""
    with open(cale, "w", encoding="utf-8") as f:
        f.write(continut)


def main():
    parser = argparse.ArgumentParser(
        description="Generează Google Dorks pentru auditul unui domeniu")
    parser.add_argument("domeniu", help="Domeniul de auditat, ex: example.com")
    parser.add_argument("--categorie", default="toate",
                        choices=["toate"] + CATEGORII,
                        help="Doar o categorie de dorks")
    parser.add_argument("--html", metavar="FISIER",
                        help="Salvează raport HTML cu linkuri clickabile")
    parser.add_argument("--deschide", type=int, metavar="N",
                        help="Deschide dork-ul nr. N în browser (Termux)")
    args = parser.parse_args()

    domeniu = args.domeniu.strip().lower()
    for prefix in ("https://", "http://"):
        if domeniu.startswith(prefix):
            domeniu = domeniu[len(prefix):]
    domeniu = domeniu.split("/")[0]

    dorks = genereaza(domeniu, args.categorie)
    print(f"{VERDE}🟢 DORKS R3V3R5{RESET} → {domeniu} "
          f"({len(dorks)} căutări, categoria: {args.categorie})\n")

    categorie_curenta = None
    for i, (cat, desc, dork) in enumerate(dorks, 1):
        if cat != categorie_curenta:
            categorie_curenta = cat
            print(f"{CYAN}── {cat.upper()} {'─' * max(0, 40 - len(cat))}{RESET}")
        print(f"{i:>3}. {desc}")
        print(f"     {GALBEN}{dork}{RESET}")

    if args.html:
        raport_html(domeniu, dorks, args.html)
        print(f"\nRaport HTML salvat: {args.html} (deschide-l în browser)")

    if args.deschide:
        if not 1 <= args.deschide <= len(dorks):
            print(f"\nNumăr invalid: alege între 1 și {len(dorks)}.")
            return 1
        url = link_cautare(dorks[args.deschide - 1][2])
        print(f"\nDeschid: {url}")
        for comanda in (["termux-open-url", url], ["xdg-open", url]):
            try:
                subprocess.run(comanda, check=False)
                break
            except FileNotFoundError:
                continue

    print(f"\n{VERDE}Sfat de profesor:{RESET} începe cu categoria 'fisiere'. "
          "Dacă găsești ceva expus pe domeniul tău, șterge-l și cere "
          "deindexarea din Google Search Console.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
