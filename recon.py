#!/usr/bin/env python3
"""
recon.py — Recunoaștere (recon) etică pentru un domeniu, din Termux/Linux
Autor: R3V3R5

Primul pas al oricărui hacker etic: înțelege ținta ÎNAINTE să o atingi.
Scriptul adună doar informații publice, la fel ca un browser obișnuit:

  1. Adresele IP ale domeniului (DNS)
  2. Certificatul TLS: cine l-a emis, când expiră, pentru ce domenii e valabil
  3. Anteturile HTTP de securitate (HSTS, CSP, X-Frame-Options...) + scor
  4. Tehnologiile vizibile din anteturi (Server, X-Powered-By)
  5. Porturile comune deschise (doar verifică dacă răspund, nu exploatează)
  6. robots.txt — ce căi ascunde site-ul de motoarele de căutare

Exemple:
  python3 recon.py example.com
  python3 recon.py revershack.github.io
  python3 recon.py example.com --fara-porturi

Regula R3V3R5: folosește-l pe domeniile tale sau cu permisiune scrisă.
Recon-ul pasiv e legal și normal; testarea activă fără acord nu e.
"""

import argparse
import socket
import ssl
import sys
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

VERDE = "\033[92m"
ROSU = "\033[91m"
GALBEN = "\033[93m"
CYAN = "\033[96m"
RESET = "\033[0m"

PORTURI = {
    21: "FTP", 22: "SSH", 25: "SMTP", 53: "DNS", 80: "HTTP",
    110: "POP3", 143: "IMAP", 443: "HTTPS", 3306: "MySQL",
    5432: "PostgreSQL", 6379: "Redis", 8080: "HTTP-alt",
    8443: "HTTPS-alt", 27017: "MongoDB",
}

ANTETURI_SECURITATE = {
    "Strict-Transport-Security": "Forțează HTTPS (HSTS)",
    "Content-Security-Policy": "Blochează scripturi injectate (CSP)",
    "X-Frame-Options": "Protecție anti-clickjacking",
    "X-Content-Type-Options": "Blochează ghicirea tipului de fișier",
    "Referrer-Policy": "Controlează ce URL se scurge spre alte site-uri",
    "Permissions-Policy": "Limitează camera/microfonul/geolocația",
}


def titlu(text):
    print(f"\n{CYAN}── {text} {'─' * max(0, 44 - len(text))}{RESET}")


def dns(domeniu):
    titlu("DNS")
    try:
        info = socket.getaddrinfo(domeniu, None)
        adrese = sorted({x[4][0] for x in info})
        for ip in adrese:
            print(f"  {VERDE}{ip}{RESET}")
        return adrese
    except socket.gaierror as e:
        print(f"  {ROSU}Nu am putut rezolva domeniul: {e}{RESET}")
        return []


def certificat(domeniu):
    titlu("Certificat TLS")
    context = ssl.create_default_context()
    try:
        with socket.create_connection((domeniu, 443), timeout=5) as sock:
            with context.wrap_socket(sock, server_hostname=domeniu) as tls:
                cert = tls.getpeercert()
                print(f"  Versiune TLS: {VERDE}{tls.version()}{RESET}")
        emitent = dict(x[0] for x in cert.get("issuer", []))
        print(f"  Emis de: {emitent.get('organizationName', '?')}")
        expira = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z")
        expira = expira.replace(tzinfo=timezone.utc)
        zile = (expira - datetime.now(timezone.utc)).days
        culoare = VERDE if zile > 30 else (GALBEN if zile > 7 else ROSU)
        print(f"  Expiră: {expira:%Y-%m-%d} ({culoare}{zile} zile rămase{RESET})")
        san = [v for tip, v in cert.get("subjectAltName", []) if tip == "DNS"]
        if san:
            print(f"  Domenii acoperite: {', '.join(san[:8])}"
                  + (" …" if len(san) > 8 else ""))
    except (OSError, ssl.SSLError) as e:
        print(f"  {GALBEN}Fără TLS pe 443 sau eroare: {e}{RESET}")


def anteturi(domeniu):
    titlu("Anteturi HTTP + securitate")
    cerere = urllib.request.Request(
        f"https://{domeniu}/", headers={"User-Agent": "R3V3R5-recon/1.0"})
    try:
        with urllib.request.urlopen(cerere, timeout=8) as raspuns:
            headere = raspuns.headers
            print(f"  Status: {VERDE}{raspuns.status}{RESET}  URL final: {raspuns.url}")
    except urllib.error.HTTPError as e:
        headere = e.headers
        print(f"  Status: {GALBEN}{e.code}{RESET}")
    except (urllib.error.URLError, OSError) as e:
        print(f"  {ROSU}Nu am putut deschide https://{domeniu}/ : {e}{RESET}")
        return

    for nume in ("Server", "X-Powered-By", "Via"):
        if headere.get(nume):
            print(f"  {nume}: {GALBEN}{headere[nume]}{RESET}  ← tehnologie vizibilă")

    scor = 0
    for nume, explicatie in ANTETURI_SECURITATE.items():
        if headere.get(nume):
            scor += 1
            print(f"  {VERDE}✓{RESET} {nume} — {explicatie}")
        else:
            print(f"  {ROSU}✗{RESET} {nume} — LIPSEȘTE ({explicatie})")
    total = len(ANTETURI_SECURITATE)
    culoare = VERDE if scor >= 5 else (GALBEN if scor >= 3 else ROSU)
    print(f"  Scor securitate anteturi: {culoare}{scor}/{total}{RESET}")


def porturi(domeniu):
    titlu("Porturi comune")
    def verifica(port):
        try:
            with socket.create_connection((domeniu, port), timeout=1.2):
                return port
        except OSError:
            return None
    with ThreadPoolExecutor(max_workers=16) as executor:
        deschise = [p for p in executor.map(verifica, PORTURI) if p]
    if not deschise:
        print("  Niciun port comun deschis (sau firewall activ).")
    for port in deschise:
        avertisment = ""
        if port in (3306, 5432, 6379, 27017):
            avertisment = f"  {ROSU}← bază de date expusă la internet!{RESET}"
        elif port == 21:
            avertisment = f"  {GALBEN}← FTP trimite parole în clar{RESET}"
        print(f"  {VERDE}{port:<6}{RESET} {PORTURI[port]}{avertisment}")


def robots(domeniu):
    titlu("robots.txt")
    try:
        cerere = urllib.request.Request(
            f"https://{domeniu}/robots.txt",
            headers={"User-Agent": "R3V3R5-recon/1.0"})
        with urllib.request.urlopen(cerere, timeout=8) as raspuns:
            linii = raspuns.read().decode("utf-8", "ignore").splitlines()
        cai = [l.split(":", 1)[1].strip() for l in linii
               if l.lower().startswith("disallow:") and l.split(":", 1)[1].strip()]
        if cai:
            print("  Căi ascunse de motoarele de căutare (interesant la recon):")
            for cale in cai[:15]:
                print(f"    {GALBEN}{cale}{RESET}")
        else:
            print("  Există, dar fără căi Disallow.")
    except (urllib.error.URLError, OSError):
        print("  Nu există sau nu e accesibil.")


def main():
    parser = argparse.ArgumentParser(
        description="Recon etic pentru un domeniu: DNS, TLS, anteturi, porturi, robots.txt")
    parser.add_argument("domeniu", help="Domeniul de analizat, ex: example.com")
    parser.add_argument("--fara-porturi", action="store_true",
                        help="Sari peste verificarea porturilor")
    args = parser.parse_args()

    domeniu = args.domeniu.strip().lower()
    for prefix in ("https://", "http://"):
        if domeniu.startswith(prefix):
            domeniu = domeniu[len(prefix):]
    domeniu = domeniu.split("/")[0]

    print(f"{VERDE}🟢 RECON R3V3R5{RESET} → {domeniu}")
    print("Doar informații publice. Domeniul tău sau cu permisiune!")
    if not dns(domeniu):
        return 1
    certificat(domeniu)
    anteturi(domeniu)
    if not args.fara_porturi:
        porturi(domeniu)
    robots(domeniu)
    print(f"\n{VERDE}Recon terminat. Cunoașterea e putere — folosește-o cu reguli.{RESET}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
