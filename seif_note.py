#!/usr/bin/env python3
"""seif_note.py — seif local criptat pentru note și secrete.

Unealtă din atelierul lui R3V3R5, doar biblioteca standard Python
(merge și în Termux). Notele stau într-un singur fișier, criptate cu
o parolă principală pe care o știi doar tu. Nimic nu pleacă pe rețea.

Cum e protejat fișierul:
  - cheia se derivă din parolă cu PBKDF2-HMAC-SHA256 (200.000 de runde,
    sare aleatoare de 16 octeți) — ghicirea parolei devine lentă;
  - conținutul e criptat cu un flux de octeți generat prin HMAC-SHA256
    în mod contor, cu nonce aleator la fiecare salvare;
  - un MAC (HMAC) verifică integritatea: parolă greșită sau fișier
    modificat = refuz, nu date stricate.

Onest, ca un profesor: e o unealtă educațională și practică pentru
note personale, dar pentru parolele importante folosește un manager
dedicat și auditat (Bitwarden, KeePass). Și ține minte: dacă uiți
parola principală, seiful nu se mai deschide. Nici pentru tine.

Folosire:
  python3 seif_note.py adauga "Titlu" "textul notei"
  python3 seif_note.py lista
  python3 seif_note.py arata "Titlu"
  python3 seif_note.py sterge "Titlu"
  Optiune: --seif alt_fisier.json (implicit: seif.json)
  Parola se cere interactiv; pentru automatizări proprii o poți da
  prin variabila de mediu SEIF_PAROLA (atenție: rămâne în istoric).
"""
import argparse
import base64
import getpass
import hashlib
import hmac
import json
import os
import sys
from pathlib import Path

RUNDE = 200_000


def deriva_chei(parola: str, sare: bytes) -> tuple[bytes, bytes]:
    material = hashlib.pbkdf2_hmac(
        "sha256", parola.encode(), sare, RUNDE, dklen=64)
    return material[:32], material[32:]  # cheie criptare, cheie MAC


def flux(cheie: bytes, nonce: bytes, lungime: int) -> bytes:
    iesire, contor = bytearray(), 0
    while len(iesire) < lungime:
        iesire += hmac.new(cheie, nonce + contor.to_bytes(8, "big"),
                           hashlib.sha256).digest()
        contor += 1
    return bytes(iesire[:lungime])


def cripteaza(note: dict, parola: str) -> dict:
    sare, nonce = os.urandom(16), os.urandom(16)
    cheie_criptare, cheie_mac = deriva_chei(parola, sare)
    clar = json.dumps(note, ensure_ascii=False).encode()
    cifrat = bytes(a ^ b for a, b in zip(clar, flux(cheie_criptare, nonce, len(clar))))
    mac = hmac.new(cheie_mac, sare + nonce + cifrat, hashlib.sha256).digest()
    b64 = lambda x: base64.b64encode(x).decode()
    return {"versiune": 1, "runde": RUNDE, "sare": b64(sare),
            "nonce": b64(nonce), "date": b64(cifrat), "mac": b64(mac)}


def decripteaza(pachet: dict, parola: str) -> dict:
    b64d = base64.b64decode
    sare, nonce = b64d(pachet["sare"]), b64d(pachet["nonce"])
    cifrat, mac = b64d(pachet["date"]), b64d(pachet["mac"])
    cheie_criptare, cheie_mac = deriva_chei(parola, sare)
    asteptat = hmac.new(cheie_mac, sare + nonce + cifrat, hashlib.sha256).digest()
    if not hmac.compare_digest(mac, asteptat):
        raise ValueError("Parolă greșită sau seif modificat. Acces refuzat.")
    clar = bytes(a ^ b for a, b in zip(cifrat, flux(cheie_criptare, nonce, len(cifrat))))
    return json.loads(clar.decode())


def cere_parola(nou: bool = False) -> str:
    din_mediu = os.environ.get("SEIF_PAROLA")
    if din_mediu:
        return din_mediu
    parola = getpass.getpass("Parola principală a seifului: ")
    if nou and parola != getpass.getpass("Repetă parola: "):
        print("Parolele nu coincid.", file=sys.stderr)
        raise SystemExit(1)
    if len(parola) < 8:
        print("Parola e prea scurtă (minim 8 caractere; o frază lungă e mai bună).",
              file=sys.stderr)
        raise SystemExit(1)
    return parola


def main() -> int:
    p = argparse.ArgumentParser(description="Seif local criptat pentru note.")
    p.add_argument("--seif", default="seif.json", help="fișierul seifului")
    sub = p.add_subparsers(dest="comanda", required=True)
    a = sub.add_parser("adauga"); a.add_argument("titlu"); a.add_argument("text")
    sub.add_parser("lista")
    ar = sub.add_parser("arata"); ar.add_argument("titlu")
    st = sub.add_parser("sterge"); st.add_argument("titlu")
    args = p.parse_args()

    cale = Path(args.seif)
    exista = cale.exists()
    parola = cere_parola(nou=not exista)
    try:
        note = decripteaza(json.loads(cale.read_text()), parola) if exista else {}
    except (ValueError, KeyError, json.JSONDecodeError) as e:
        print(f"🔒 {e}", file=sys.stderr)
        return 1

    if args.comanda == "adauga":
        note[args.titlu] = args.text
        cale.write_text(json.dumps(cripteaza(note, parola), indent=2))
        print(f"🔐 Notă salvată criptat: {args.titlu} ({len(note)} note în seif)")
    elif args.comanda == "lista":
        print("\n".join(f"  🔑 {t}" for t in sorted(note)) or "Seiful e gol.")
    elif args.comanda == "arata":
        if args.titlu not in note:
            print("Nu există o notă cu acest titlu.", file=sys.stderr)
            return 1
        print(note[args.titlu])
    elif args.comanda == "sterge":
        if note.pop(args.titlu, None) is None:
            print("Nu există o notă cu acest titlu.", file=sys.stderr)
            return 1
        cale.write_text(json.dumps(cripteaza(note, parola), indent=2))
        print(f"🗑️ Notă ștearsă: {args.titlu}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
