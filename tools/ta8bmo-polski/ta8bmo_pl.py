#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Polskie menu dla firmware TA8BMO All Mode (OpenGD77 dla MD-UV380/MD-UV390/RT3S).

Autor modyfikacji: M0SQQ (Greg).
Firmware: TA8BMO All Mode, na bazie OpenGD77 (VK3KYY, F1RMB i inni).
Tłumaczenie pól 0-278: polish.h z OpenGD77 (SQ7PTE), pola 279-294: M0SQQ.

Źródła v2.x nie są opublikowane, a każdy plik v2.x ma jeden język menu.
Skrypt bierze oficjalny plik z angielskim menu (..._EN.bin) i wpisuje polską
tabelę tekstów (stringsTable_t: znacznik GD77LANG, wersja 3, 295 pól po 17 B)
dokładnie w miejsce angielskiej. Kod, adresy ani rozmiar pliku się nie zmieniają.

Zabezpieczenia (skrypt przerywa, jeśli którekolwiek nie jest spełnione):
  - w pliku jest dokładnie jeden znacznik GD77LANG z wersją 0x00000003,
  - wszystkie 295 pól ma bajt 0 na końcu, a ich angielska treść zgadza się
    co do bajtu z kolumną EN w pl_ta8bmo.tsv (czyli układ tabeli jest ten sam),
  - każdy polski tekst ma najwyżej 16 bajtów po zamianie na kodowanie czcionki,
  - po zapisie różnią się tylko bajty wewnątrz tabeli.

Użycie:
  python3 ta8bmo_pl.py WEJSCIE_EN.bin WYJSCIE_PL.bin

Skrypt niczego nie wgrywa do radia.
"""
import argparse
import hashlib
import os
import sys

MAGIC = b"GD77LANG"
VERSION = b"\x00\x00\x00\x03"
FIELD_LEN = 17
FIELDS = 295

# Polskie litery -> kody znaków czcionki OpenGD77 (HX8353E_charset.h).
# ó/Ó są w Latin-1 (0xF3/0xD3), reszta jest przemapowana.
FONT_PL = {
    "Ą": 0o203, "ą": 0o204, "Ę": 0o205, "ę": 0o206, "Ł": 0o207, "ł": 0o210,
    "Ń": 0o211, "ń": 0o213, "Ś": 0o214, "ś": 0o215, "Ź": 0o217, "ź": 0o220,
    "Ż": 0o221, "ż": 0o222, "Ć": 0o201, "ć": 0o202,
}
FONT_PL_REV = {v: k for k, v in FONT_PL.items()}

TSV_DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pl_ta8bmo.tsv")


def font_encode(text):
    out = bytearray()
    for ch in text:
        if ch in FONT_PL:
            out.append(FONT_PL[ch])
        else:
            code = ord(ch)
            if code < 0x20 or code > 0xFF or 0x7F <= code < 0xA0:
                raise ValueError("znak spoza czcionki: %r w %r" % (ch, text))
            out.append(code)
    return bytes(out)


def font_decode(data):
    return "".join(FONT_PL_REV.get(c, bytes([c]).decode("latin-1")) for c in data)


def load_tsv(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            idx, name, en, pl = line.split("\t")
            rows.append((int(idx), name, en, pl))
    if [r[0] for r in rows] != list(range(FIELDS)):
        raise ValueError("TSV musi mieć pola 0..%d po kolei" % (FIELDS - 1))
    return rows


def find_table(fw):
    first = fw.find(MAGIC)
    if first < 0 or fw.find(MAGIC, first + 1) >= 0:
        raise ValueError("znacznik GD77LANG nie występuje dokładnie raz")
    if fw[first + 8:first + 12] != VERSION:
        raise ValueError("inna wersja tabeli: %s" % fw[first + 8:first + 12].hex())
    start = first + 12
    end = start + FIELDS * FIELD_LEN
    if end > len(fw):
        raise ValueError("tabela wychodzi poza plik")
    return start, end


def patch(fw, rows):
    start, end = find_table(fw)
    out = bytearray(fw)
    for idx, name, en, pl in rows:
        off = start + idx * FIELD_LEN
        field = fw[off:off + FIELD_LEN]
        if field[-1] != 0:
            raise ValueError("pole %d (%s) nie kończy się zerem" % (idx, name))
        cur = font_decode(field.split(b"\0")[0])
        if cur != en:
            raise ValueError("pole %d (%s): w pliku %r, oczekiwano %r - to nie jest "
                             "plik EN o znanym układzie" % (idx, name, cur, en))
        enc = font_encode(pl)
        if not 0 < len(enc) <= FIELD_LEN - 1:
            raise ValueError("pole %d (%s): %r ma %d B (dozwolone 1..16)" % (idx, name, pl, len(enc)))
        out[off:off + FIELD_LEN] = enc + b"\0" * (FIELD_LEN - len(enc))
    changed = [i for i in range(len(fw)) if fw[i] != out[i]]
    if len(out) != len(fw) or any(i < start or i >= end for i in changed):
        raise ValueError("zmiana poza tabelą - przerwano")
    return bytes(out), start, end, changed


def main():
    ap = argparse.ArgumentParser(description="Polskie menu dla TA8BMO All Mode v2.x (plik EN -> PL)")
    ap.add_argument("wejscie", help="oficjalny plik ..._EN.bin")
    ap.add_argument("wyjscie", help="plik wynikowy z polskim menu")
    ap.add_argument("--tsv", default=TSV_DEFAULT, help="tabela tłumaczeń (domyślnie pl_ta8bmo.tsv)")
    a = ap.parse_args()

    fw = open(a.wejscie, "rb").read()
    try:
        out, start, end, changed = patch(fw, load_tsv(a.tsv))
    except ValueError as e:
        print("BŁĄD: %s" % e, file=sys.stderr)
        return 1
    if os.path.exists(a.wyjscie) and os.path.samefile(a.wejscie, a.wyjscie):
        print("BŁĄD: plik wyjściowy nie może nadpisać wejściowego", file=sys.stderr)
        return 1
    with open(a.wyjscie, "wb") as f:
        f.write(out)
    print("Wejście : %s  sha256 %s" % (a.wejscie, hashlib.sha256(fw).hexdigest()))
    print("Wyjście : %s  sha256 %s" % (a.wyjscie, hashlib.sha256(out).hexdigest()))
    print("Tabela  : 0x%X-0x%X w pliku (adres 0x%08X), %d pól" % (start, end, 0x0800C000 + start, FIELDS))
    print("Zmienione bajty: %d, wszystkie wewnątrz tabeli; rozmiar bez zmian (%d B)" % (len(changed), len(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
