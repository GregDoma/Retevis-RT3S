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
  - po zapisie różnią się tylko bajty wewnątrz tabeli i dwóch poprawek niżej.

Dodatkowo (decyzja M0SQQ):
  - usunięta flaga turecka na stronie Credits (Developed by / TA8BMO):
    oba wywołania BL funkcji rysującej flagę (półksiężyc + gwiazda) zastąpione
    dwiema instrukcjami NOP (4 B na wywołanie). Funkcję rozpoznaje 16-bajtowy
    prolog; skrypt wymaga dokładnie jednej takiej funkcji, dokładnie dwóch
    wywołań i instrukcji "movs r0,#imm" przed każdym,
  - napis "All Mode vX.Y.Z" na tej stronie zamieniony na "vX.Y.Z PL M0SQQ"
    (ta sama długość, kredyt TA8BMO zostaje),
  - usunięte zdjęcie TA8BMO (ostatnia strona Credits): dane zdjęcia
    (96x171, 8 bit szarości, 16416 B) zastąpione obrazem ze znakiem M0SQQ
    (znak_m0sqq_96x171.gray, generator gen_znak.py). Kod rysujący bez zmian;
    skrypt znajduje adres zdjęcia w instrukcji ldr pętli rysującej.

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
FLASH_BASE = 0x0800C000

# Prolog funkcji rysującej flagę (v2.0.4): push.w {r4-r11,lr}; mov r1,r0; mov r4,r0;
# sub sp,#0x14; movs r3,#1; movs r2,#15; movs r0,#0x4d
FLAG_FUNC_SIG = bytes.fromhex("2de9f04f0146044685b001230f224d20")
NOP2 = b"\x00\xbf\x00\xbf"

# Pętla rysująca zdjęcie (v2.0.4), środek i koniec - bez instrukcji BL, więc
# niezależne od adresów: cmp r0,#0; ite eq; moveq fp,#0; movne fp,#0xff; movs r7,#0;
# adds r6,#0x1f; movs r1,#0xa0; cmp r4,#0x7f; bhi; add sl,r7,r2; mla sb,r1,r4,r6; mov r8,#0
PHOTO_LOOP_SIG = bytes.fromhex("00280cbf4ff0000b4ff0ff0b00271f36a0217f2c1bd807eb020a01fb04694ff00008")
# adds r7,#0x60; movw r3,#0x4020; cmp r7,r3; add r4,r4,#1; bne
PHOTO_LOOP_END = bytes.fromhex("603744f220039f4204f10104dad1")
PHOTO_SIZE = 96 * 171
ZNAK_DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "znak_m0sqq_96x171.gray")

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


def bl_target(fw, off):
    h1 = fw[off] | (fw[off + 1] << 8)
    h2 = fw[off + 2] | (fw[off + 3] << 8)
    if (h1 & 0xF800) != 0xF000 or (h2 & 0xD000) != 0xD000:
        return None
    s = (h1 >> 10) & 1
    i1 = 1 - (((h2 >> 13) & 1) ^ s)
    i2 = 1 - (((h2 >> 11) & 1) ^ s)
    imm = (s << 24) | (i1 << 23) | (i2 << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
    if s:
        imm -= 1 << 25
    return off + 4 + imm


def find_flag_calls(fw):
    hits = [i for i in range(0, len(fw) - len(FLAG_FUNC_SIG), 2) if fw.startswith(FLAG_FUNC_SIG, i)]
    if len(hits) != 1:
        raise ValueError("funkcja flagi: %d dopasowań prologu (oczekiwano 1)" % len(hits))
    func = hits[0]
    calls = [i for i in range(0, len(fw) - 4, 2) if bl_target(fw, i) == func]
    if len(calls) != 2:
        raise ValueError("funkcja flagi: %d wywołań BL (oczekiwano 2)" % len(calls))
    for c in calls:
        if fw[c - 1] != 0x20:  # movs r0,#imm tuż przed BL
            raise ValueError("wywołanie flagi 0x%X: brak movs r0,#imm przed BL" % (FLASH_BASE + c))
    return func, calls


def find_photo(fw):
    def once(pat, what):
        hits = [i for i in range(len(fw) - len(pat)) if fw.startswith(pat, i)]
        if len(hits) != 1:
            raise ValueError("%s: %d dopasowań (oczekiwano 1)" % (what, len(hits)))
        return hits[0]
    sig = once(PHOTO_LOOP_SIG, "pętla zdjęcia")
    end = once(PHOTO_LOOP_END, "koniec pętli zdjęcia") + len(PHOTO_LOOP_END)
    if not 0 < end - sig < 0x80:
        raise ValueError("pętla zdjęcia: nieoczekiwany układ")
    ldr = sig - 2  # ldr r2,[pc,#imm] - adres zdjęcia
    if fw[ldr + 1] != 0x4A:
        raise ValueError("pętla zdjęcia: brak ldr r2,[pc,#imm]")
    lit = ((ldr + 4) & ~3) + fw[ldr] * 4
    photo = int.from_bytes(fw[lit:lit + 4], "little") - FLASH_BASE
    if not (0 <= photo and photo + PHOTO_SIZE <= len(fw)):
        raise ValueError("pętla zdjęcia: adres zdjęcia poza plikiem")
    if int.from_bytes(fw[end - 12:end - 8], "little") != 0x0320F244 or PHOTO_SIZE != 0x4020:
        raise ValueError("pętla zdjęcia: inny rozmiar zdjęcia niż 96x171")
    return sig, photo


def find_version_string(fw):
    key = b"All Mode v"
    i = fw.find(key)
    if i < 0 or fw.find(key, i + 1) >= 0:
        raise ValueError("napis 'All Mode v...' nie występuje dokładnie raz")
    end = fw.index(b"\0", i)
    old = fw[i:end].decode("ascii")
    new = ("v%s PL M0SQQ" % old[len("All Mode v"):]).encode("ascii")
    if len(new) > len(old):
        raise ValueError("nowy napis dłuższy niż %r" % old)
    return i, end + 1, old, new + b"\0" * (end + 1 - i - len(new))


def patch(fw, rows, znak):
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
    allowed = set(range(start, end))
    func, calls = find_flag_calls(fw)
    for c in calls:
        out[c:c + 4] = NOP2
        allowed.update(range(c, c + 4))
    vs, ve, vold, vnew = find_version_string(fw)
    out[vs:ve] = vnew
    allowed.update(range(vs, ve))
    if len(znak) != PHOTO_SIZE:
        raise ValueError("obraz znaku ma %d B, oczekiwano %d" % (len(znak), PHOTO_SIZE))
    psig, photo = find_photo(fw)
    out[photo:photo + PHOTO_SIZE] = znak
    allowed.update(range(photo, photo + PHOTO_SIZE))
    changed = [i for i in range(len(fw)) if fw[i] != out[i]]
    if len(out) != len(fw) or any(i not in allowed for i in changed):
        raise ValueError("zmiana poza dozwolonymi obszarami - przerwano")
    info = {"flag_func": func, "flag_calls": calls, "version": (vs, vold, vnew.rstrip(b"\0").decode()),
            "photo": (psig, photo)}
    return bytes(out), start, end, changed, info


def main():
    ap = argparse.ArgumentParser(description="Polskie menu dla TA8BMO All Mode v2.x (plik EN -> PL)")
    ap.add_argument("wejscie", help="oficjalny plik ..._EN.bin")
    ap.add_argument("wyjscie", help="plik wynikowy z polskim menu")
    ap.add_argument("--tsv", default=TSV_DEFAULT, help="tabela tłumaczeń (domyślnie pl_ta8bmo.tsv)")
    ap.add_argument("--znak", default=ZNAK_DEFAULT, help="obraz 96x171 szarości w miejsce zdjęcia")
    a = ap.parse_args()

    fw = open(a.wejscie, "rb").read()
    try:
        out, start, end, changed, info = patch(fw, load_tsv(a.tsv), open(a.znak, "rb").read())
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
    print("Tabela  : 0x%X-0x%X w pliku (adres 0x%08X), %d pól" % (start, end, FLASH_BASE + start, FIELDS))
    print("Flaga   : funkcja 0x%08X, wywołania %s -> NOP" % (
        FLASH_BASE + info["flag_func"], ", ".join("0x%08X" % (FLASH_BASE + c) for c in info["flag_calls"])))
    vs, vold, vnew = info["version"]
    print("Napis   : 0x%08X %r -> %r" % (FLASH_BASE + vs, vold, vnew))
    psig, photo = info["photo"]
    print("Zdjęcie : dane 0x%08X (%d B, pętla 0x%08X) -> obraz znaku M0SQQ" % (
        FLASH_BASE + photo, PHOTO_SIZE, FLASH_BASE + psig))
    print("Zmienione bajty: %d, wszystkie w dozwolonych obszarach; rozmiar bez zmian (%d B)" % (len(changed), len(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
