#!/usr/bin/env python3
"""porturi_deschise.py — ce uși sunt deschise pe propriul tău calculator?

O unealtă simplă de Linux, din atelierul lui R3V3R5.
Verifică porturile cunoscute DOAR pe propriul calculator (127.0.0.1,
adică „localhost”) și îți arată care ascultă. Un port deschis pe care
nu-l recunoști e ca o ușă întredeschisă într-o casă pe care o credeai
încuiată: merită să afli cine a deschis-o.

Regula de aur: verificăm doar sistemele noastre sau pe cele pentru
care avem permisiune clară. Aici, gazda e fixată la 127.0.0.1 tocmai
ca unealta să rămână un instrument de apărare și învățare.

Exemple:
    python3 porturi_deschise.py              # porturile cunoscute
    python3 porturi_deschise.py 22 80 8080   # doar porturile alese de tine
"""

import socket
import sys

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


def port_deschis(port: int, timeout: float = 0.4) -> bool:
    """Încearcă o conectare scurtă; True dacă cineva răspunde pe port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        # connect_ex întoarce 0 la reușită, altfel un cod de eroare.
        return s.connect_ex((GAZDA, port)) == 0


def main(argv: list[str]) -> int:
    # Dacă utilizatorul dă porturi, le verificăm pe acelea; altfel lista cunoscută.
    if argv:
        try:
            porturi = sorted({int(p) for p in argv})
        except ValueError:
            print("Porturile trebuie să fie numere, de exemplu: 22 80 8080",
                  file=sys.stderr)
            return 1
        if any(not 1 <= p <= 65535 for p in porturi):
            print("Un port e un număr între 1 și 65535.", file=sys.stderr)
            return 1
    else:
        porturi = sorted(PORTURI_CUNOSCUTE)

    print(f"Verific {len(porturi)} porturi pe {GAZDA} (propriul calculator)…\n")
    deschise = []
    for port in porturi:
        if port_deschis(port):
            deschise.append(port)
            serviciu = PORTURI_CUNOSCUTE.get(port, "serviciu necunoscut")
            print(f"  🔓 {port:>5}  DESCHIS  — {serviciu}")

    print()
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
