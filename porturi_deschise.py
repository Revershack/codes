#!/usr/bin/env python3
"""porturi_deschise.py — ce uși sunt deschise pe propriul tău calculator?

O unealtă simplă de Linux, din atelierul lui R3V3R5.
Verifică porturile DOAR pe propriul calculator (127.0.0.1, adică
„localhost”) și îți arată care ascultă. Un port deschis pe care nu-l
recunoști e ca o ușă întredeschisă într-o casă pe care o credeai
încuiată: merită să afli cine a deschis-o.

Regula de aur: verificăm doar sistemele noastre sau pe cele pentru
care avem permisiune clară. Aici, gazda e fixată la 127.0.0.1 tocmai
ca unealta să rămână un instrument de apărare și învățare.

Exemple:
    python3 porturi_deschise.py              # porturile cunoscute
    python3 porturi_deschise.py 22 80 8080   # doar porturile alese de tine
    python3 porturi_deschise.py 1-1024       # un interval de porturi
    python3 porturi_deschise.py --toate      # TOATE porturile, 1-65535
"""

import socket
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

# Porturile pe care le verificăm implicit și serviciul obișnuit al fiecăruia.
PORTURI_CUNOSCUTE = {
    21: "FTP (transfer fișiere, vechi și nesigur)",
    22: "SSH (acces la distanță în terminal)",
    23: "Telnet (vechi, fără criptare)",
    25: "SMTP (trimitere e-mail)",
    53: "DNS (agenda internetului)",
    80: "HTTP (site-uri fără criptare)",
    110: "POP3 (e-mail vechi)",
    143: "IMAP (e-mail)",
    443: "HTTPS (site-uri cu criptare)",
    3306: "MySQL (bază de date)",
    5432: "PostgreSQL (bază de date)",
    5900: "VNC (ecran la distanță)",
    8000: "server web de test (frecvent la Python)",
    8080: "server web alternativ / proxy",
    8765: "server de test (exemplul din poveste)",
}

GAZDA = "127.0.0.1"  # doar propriul calculator. Întotdeauna.
FIRE = 300           # câte porturi verificăm în paralel (fără root, merge și în Termux)


def port_deschis(port: int, timeout: float = 0.3) -> bool:
    """Încearcă o conectare scurtă; True dacă cineva răspunde pe port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        # connect_ex întoarce 0 la reușită, altfel un cod de eroare.
        return s.connect_ex((GAZDA, port)) == 0


def citeste_porturi(argv: list[str]) -> list[int] | None:
    """Transformă argumentele în lista de porturi; None dacă e o eroare."""
    if "--toate" in argv:
        return list(range(1, 65536))
    if not argv:
        return sorted(PORTURI_CUNOSCUTE)
    porturi: set[int] = set()
    for arg in argv:
        try:
            if "-" in arg:  # interval, de exemplu 1-1024
                inceput, sfarsit = arg.split("-", 1)
                porturi.update(range(int(inceput), int(sfarsit) + 1))
            else:
                porturi.add(int(arg))
        except ValueError:
            print("Porturile trebuie să fie numere sau intervale, "
                  "de exemplu: 22 80 8080 sau 1-1024 sau --toate",
                  file=sys.stderr)
            return None
    if any(not 1 <= p <= 65535 for p in porturi):
        print("Un port e un număr între 1 și 65535.", file=sys.stderr)
        return None
    return sorted(porturi)


def scaneaza(porturi: list[int]) -> list[int]:
    """Verifică porturile în paralel și întoarce lista celor deschise."""
    deschise = []
    verificate = 0
    total = len(porturi)
    # Thread-urile lucrează în același timp: pe localhost, un port închis
    # refuză conexiunea instant, deci 65.535 de uși se verifică rapid.
    with ThreadPoolExecutor(max_workers=FIRE) as executor:
        sarcini = {executor.submit(port_deschis, p): p for p in porturi}
        for sarcina in as_completed(sarcini):
            verificate += 1
            if total > 1000 and verificate % 10000 == 0:
                print(f"  … {verificate}/{total} porturi verificate "
                      f"({verificate * 100 // total}%)")
            if sarcina.result():
                deschise.append(sarcini[sarcina])
    return sorted(deschise)


def main(argv: list[str]) -> int:
    porturi = citeste_porturi(argv)
    if porturi is None:
        return 1

    print(f"Verific {len(porturi)} porturi pe {GAZDA} (propriul calculator)…\n")
    inceput = time.time()
    deschise = scaneaza(porturi)
    durata = time.time() - inceput

    for port in deschise:
        serviciu = PORTURI_CUNOSCUTE.get(port, "serviciu necunoscut")
        print(f"  🔓 {port:>5}  DESCHIS  — {serviciu}")

    print(f"\nScanare terminată în {durata:.1f} secunde.")
    if deschise:
        print(f"Am găsit {len(deschise)} port(uri) deschis(e): "
              + ", ".join(str(p) for p in deschise))
        print("Întreabă-te pentru fiecare: știu ce program îl ține deschis?")
        print("Dacă nu recunoști unul, caută procesul cu:  ss -tlnp")
    else:
        print("✅ Niciun port din listă nu ascultă. Casa e încuiată.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
