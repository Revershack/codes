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
import ipaddress
import socket
from concurrent.futures import ThreadPoolExecutor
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


PORTURI_CUNOSCUTE = {
    21: "FTP", 22: "SSH", 23: "Telnet", 53: "DNS", 80: "HTTP",
    443: "HTTPS", 445: "SMB", 631: "Print", 1883: "MQTT",
    3389: "RDP", 5000: "NAS/Web", 8008: "Chromecast", 8080: "HTTP-alt",
    8123: "HomeAssistant", 9100: "Print", 32400: "Plex",
}


def ip_local():
    """IP-ul tău în rețeaua locală, fără să trimită trafic real."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def mac_din_arp():
    """Citește tabela ARP (dacă sistemul permite) -> {ip: mac}."""
    rezultat = {}
    try:
        with open("/proc/net/arp", encoding="utf-8") as f:
            linii = f.readlines()[1:]
        for linie in linii:
            parti = linie.split()
            if len(parti) >= 4 and parti[3] != "00:00:00:00:00:00":
                rezultat[parti[0]] = parti[3]
    except OSError:
        pass
    return rezultat


def sondeaza(ip):
    """Verifică porturile cunoscute pe un IP. Returnează lista celor deschise."""
    deschise = []
    for port in PORTURI_CUNOSCUTE:
        online, _ = verifica(str(ip), port, timeout=0.35)
        if online:
            deschise.append(port)
    return deschise


def descopera_dispozitive(retea_text=None):
    """Descoperă dispozitivele din rețeaua locală (a ta!). Fără root."""
    if retea_text:
        retea = ipaddress.ip_network(retea_text, strict=False)
    else:
        ip = ip_local()
        if not ip:
            print(f"{ROSU}Nu am putut afla IP-ul local. Dă rețeaua manual, "
                  f"ex: --dispozitive 192.168.1.0/24{RESET}")
            return 1
        retea = ipaddress.ip_network(f"{ip}/24", strict=False)
        print(f"IP-ul tău local: {VERDE}{ip}{RESET}")

    gazde = list(retea.hosts())
    print(f"Scanez {retea} ({len(gazde)} adrese) pe porturile cunoscute… "
          f"poate dura ~30-60s.\n")
    macuri = mac_din_arp()
    gasite = []

    with ThreadPoolExecutor(max_workers=64) as executor:
        rezultate = executor.map(sondeaza, gazde)
        for ip, porturi in zip(gazde, rezultate):
            if porturi:
                gasite.append((str(ip), porturi))

    if not gasite:
        print("Niciun dispozitiv găsit cu porturi cunoscute deschise.")
        print("Unele dispozitive (telefoane) nu răspund pe niciun port — normal.")
        return 0

    print(f"{VERDE}Dispozitive găsite: {len(gasite)}{RESET}\n")
    for ip, porturi in gasite:
        try:
            nume = socket.gethostbyaddr(ip)[0]
        except OSError:
            nume = "—"
        servicii = ", ".join(f"{p}/{PORTURI_CUNOSCUTE[p]}" for p in porturi)
        mac = macuri.get(ip, "—")
        print(f"  {VERDE}{ip:<15}{RESET} {nume:<28} MAC: {mac}")
        print(f"  {'':<15} porturi deschise: {servicii}")
    print("\nNotă: telefoanele/tabletele apar doar dacă au un serviciu pornit.")
    return 0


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
    parser.add_argument("--dispozitive", nargs="?", const="", metavar="RETEA",
                        help="Descoperă dispozitivele din rețeaua locală (opțional: 192.168.1.0/24)")
    args = parser.parse_args()

    if args.dispozitive is not None:
        return descopera_dispozitive(args.dispozitive or None)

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
