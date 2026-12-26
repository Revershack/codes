#!/usr/bin/env python3
"""
monitor_retea.py — Monitor de rețea pentru Termux / Linux (fără root)
Autor: R3V3R5

Ce face:
  - Verifică periodic dacă gazdele tale răspund (TCP connect, fără ping/root)
  - Măsoară timpul de răspuns (latența) în milisecunde
  - Te anunță când o gazdă CADE sau REVINE (schimbare de stare)
  - Scrie totul într-un jurnal (log) cu dată și oră

Exemple:
  python3 monitor_retea.py
  python3 monitor_retea.py 192.168.1.1 8.8.8.8:53 google.com:443
  python3 monitor_retea.py --interval 10 --log retea.log 192.168.1.1
  python3 monitor_retea.py --o-data 192.168.1.1 1.1.1.1:53

Notă: folosește-l pe rețeaua ta sau cu permisiune. Nu scanează porturi
în masă — verifică doar gazdele pe care le dai tu, câte un port fiecare.
"""

import argparse
import socket
import sys
import time
from datetime import datetime

# Gazde implicite: routerul (ghicit) + DNS public + un site cunoscut
GAZDE_IMPLICITE = ["192.168.1.1:80", "8.8.8.8:53", "1.1.1.1:53", "google.com:443"]

VERDE = "\033[92m"
ROSU = "\033[91m"
GALBEN = "\033[93m"
RESET = "\033[0m"


def parseaza_gazda(text):
    """'host' -> (host, 80) ; 'host:port' -> (host, port)"""
    if ":" in text:
        host, _, port = text.rpartition(":")
        try:
            return host, int(port)
        except ValueError:
            raise SystemExit(f"Port invalid în '{text}'. Exemplu corect: 192.168.1.1:80")
    return text, 80


def verifica(host, port, timeout=2.0):
    """Încearcă o conexiune TCP. Returnează (online: bool, latenta_ms|None)."""
    inceput = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            latenta = (time.perf_counter() - inceput) * 1000
            return True, latenta
    except OSError:
        return False, None


def acum():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def scrie_log(cale, linie):
    if cale:
        with open(cale, "a", encoding="utf-8") as f:
            f.write(linie + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="Monitor de rețea simplu, fără root — ideal pentru Termux."
    )
    parser.add_argument("gazde", nargs="*", help="Gazde de monitorizat, ex: 192.168.1.1 8.8.8.8:53")
    parser.add_argument("--interval", type=int, default=30, help="Secunde între verificări (implicit 30)")
    parser.add_argument("--timeout", type=float, default=2.0, help="Timeout per gazdă, secunde (implicit 2)")
    parser.add_argument("--log", default="monitor_retea.log", help="Fișier jurnal (implicit monitor_retea.log; '-' = fără jurnal)")
    parser.add_argument("--o-data", action="store_true", help="Verifică o singură dată și ieși")
    args = parser.parse_args()

    gazde = [parseaza_gazda(g) for g in (args.gazde or GAZDE_IMPLICITE)]
    log = None if args.log == "-" else args.log
    stare = {}  # (host, port) -> bool, pentru detectarea schimbărilor

    print(f"{VERDE}🟢 Monitor rețea R3V3R5{RESET} — {len(gazde)} gazde, "
          f"verificare la {args.interval}s. Ctrl+C pentru oprire.\n")

    try:
        while True:
            for host, port in gazde:
                online, latenta = verifica(host, port, args.timeout)
                cheie = (host, port)
                veche = stare.get(cheie)

                if online:
                    text = f"[{acum()}] {VERDE}ONLINE {RESET} {host}:{port}  {latenta:.0f} ms"
                    if veche is False:
                        text += f"  {GALBEN}← A REVENIT{RESET}"
                else:
                    text = f"[{acum()}] {ROSU}OFFLINE{RESET} {host}:{port}"
                    if veche is True:
                        text += f"  {GALBEN}← A CĂZUT{RESET}"

                print(text, flush=True)
                # În jurnal scriem fără coduri de culoare
                scrie_log(log, text.replace(VERDE, "").replace(ROSU, "")
                          .replace(GALBEN, "").replace(RESET, ""))
                stare[cheie] = online

            if args.o_data:
                break
            print("─" * 46, flush=True)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print(f"\n{VERDE}Monitor oprit. Semnalul continuă…{RESET}")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
