"""Afișează un fișier text literă cu literă, în stil terminal.

Exemple:
    python reda.py                     # proiect.txt, verde, viteza implicită
    python reda.py mesaj.txt           # alt fișier
    python reda.py --speed 0.01        # tastare mai rapidă
    python reda.py --speed 0           # afișare instantanee
    python reda.py --color cyan        # altă culoare
"""

import argparse
import sys
import time
from pathlib import Path

from colorama import Fore, Style, init

COLORS = {
    "green": Fore.GREEN,
    "cyan": Fore.CYAN,
    "red": Fore.RED,
    "yellow": Fore.YELLOW,
    "magenta": Fore.MAGENTA,
    "white": Fore.WHITE,
}


def print_like_typing(text: str, color: str, speed: float) -> None:
    """Afișează textul caracter cu caracter, cu o pauză între caractere."""
    try:
        for char in text:
            print(color + char, end="", flush=True)
            if speed > 0:
                time.sleep(speed)
    except KeyboardInterrupt:
        print(Style.RESET_ALL + "\n[oprit de utilizator]")
        raise SystemExit(130)
    finally:
        # Resetăm culoarea ca terminalul să nu rămână verde după script.
        print(Style.RESET_ALL)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Afișează un fișier text literă cu literă, în culoare."
    )
    parser.add_argument(
        "file", nargs="?", default="proiect.txt",
        help="fișierul de afișat (implicit: proiect.txt)",
    )
    parser.add_argument(
        "--speed", type=float, default=0.05,
        help="pauza dintre caractere, în secunde (implicit: 0.05; 0 = instant)",
    )
    parser.add_argument(
        "--color", choices=COLORS, default="green",
        help="culoarea textului (implicit: green)",
    )
    args = parser.parse_args()

    if args.speed < 0:
        parser.error("--speed nu poate fi negativ")

    init()  # necesar mai ales pe Windows

    path = Path(args.file)
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"Fișierul nu există: {path}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"Nu pot citi fișierul {path}: {error}", file=sys.stderr)
        return 1

    print_like_typing(text, COLORS[args.color], args.speed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
