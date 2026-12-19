# Polskie menu dla TA8BMO All Mode (v2.x)

Autor modyfikacji: **M0SQQ** (Greg).
Firmware: [TA8BMO All Mode](https://github.com/TA8BMO/OpenGD77-TA8BMO), na bazie
OpenGD77 (Kai DG4KLU, Roger VK3KYY, Daniel F1RMB i inni). Tłumaczenie pól 0–278:
`polish.h` z OpenGD77 (SQ7PTE), pola 279–294 i narzędzie: M0SQQ.
Licencja jak OpenGD77: bez użytku komercyjnego.

## Dlaczego łatka, a nie build

- W repo TA8BMO jest tylko kod **v1.2**. Kod v2.0 i nowszych nie jest opublikowany
  (README TA8BMO, sekcja *License*).
- Od v2.0 każdy plik ma **jeden język menu** (TR, EN, ES, RU, DE, FR, PT), wybierany
  w webowym loaderze. Polskiego nie ma.
- Tabela tekstów menu w v2.0.4 ma ten sam format co w v1.2 (`stringsTable_t`,
  znacznik `GD77LANG`, wersja 3, pola po 17 B): 279 pól z v1.2 + 16 nowych
  (Digital Modes, A/B Listening, Fox Hunt…), razem 295. Kod odwołuje się do pól
  przez przesunięcie od początku tabeli, nie przez treść.

`ta8bmo_pl.py` bierze oficjalny plik **EN** i wpisuje polską tabelę w to samo
miejsce. Rozmiar pliku się nie zmienia.

Dodatkowo, na stronie Credits (Developed by / TA8BMO):
- **flaga turecka usunięta**: oba wywołania funkcji rysującej flagę (półksiężyc
  i gwiazda, `drawTurkishFlag` z v1.2) zastąpione dwiema instrukcjami NOP
  (2 x 4 B kodu). Funkcja zostaje w pliku, ale nikt jej nie woła. Wynik tej
  funkcji (void) nie jest dalej używany, kolejna wywoływana funkcja nie czyta r0.
- **znak M0SQQ**: napis `All Mode v2.0.4` zamieniony na `v2.0.4 PL M0SQQ`
  (ta sama długość, 15 znaków). Napis jest używany tylko na tej stronie.
  Kredyt „Developed by TA8BMO” zostaje.
- **zdjęcie TA8BMO usunięte, w jego miejscu znak M0SQQ** (ostatnia strona Credits,
  przewijany tekst): dane zdjęcia (96x171, 8 bit szarości, 16 416 B, w v2.0.4 bajt
  w bajt jak `photoTA8BMO.h` z v1.2) zastąpione obrazem `znak_m0sqq_96x171.gray`
  (czarne tło, biały napis M0SQQ; generator `gen_znak.py`, Pillow + DejaVu Sans Bold).
  Kod rysujący bez zmian. Adres zdjęcia skrypt bierze z instrukcji `ldr` pętli
  rysującej, rozpoznanej po wzorcu bez adresów.

## Użycie

```
python3 tools/ta8bmo-polski/ta8bmo_pl.py OpenMDUV380_TA8BMO_v2.0.4_MD-UV390_5W_EN.bin TA8BMO_v2.0.4_5W_PL.bin
```

Plik wejściowy: z [wydań TA8BMO](https://github.com/TA8BMO/OpenGD77-TA8BMO/releases),
wariant `_EN.bin`. RT3S / MD-UV380 = wariant **5W**; `PLUS_10W` tylko dla MD-UV390 Plus 10W.

Skrypt przerywa pracę, jeśli: pętla rysująca zdjęcie lub jej koniec nie występuje
dokładnie raz albo rozmiar zdjęcia ≠ 96x171, prolog funkcji flagi nie występuje dokładnie raz,
nie ma dokładnie dwóch jej wywołań poprzedzonych `movs r0,#imm`, napis
`All Mode v…` nie występuje dokładnie raz, znacznik `GD77LANG` nie występuje dokładnie raz,
wersja tabeli ≠ 3, którekolwiek z 295 pól różni się od kolumny EN w
`pl_ta8bmo.tsv`, polski tekst ma więcej niż 16 bajtów albo zmiana wypadłaby
poza tabelę. Plik DE, FR itd. albo inna wersja z innym układem zostanie odrzucony.

Sprawdzone na v2.0.4 (2026-12-19):

| Wejście (EN) | sha256 wejścia | sha256 wyniku (PL) |
| --- | --- | --- |
| `..._MD-UV390_5W_EN.bin` (890 320 B) | `ccebb478…a44655dc` | `777ea9df…347ec438` |
| `..._MD-UV390_PLUS_10W_EN.bin` (890 280 B) | `c8194bc2…db31932e` | `25997c1a…43c336ea` |

18 005 zmienionych bajtów: zdjęcie 0x080C8511 (16 283 B różnicy), tabela 0xC6304–0xC769B (adres 0x080D2304, 1699 B), wywołania
flagi (5W: 0x0803FA7A i 0x0803FACA; 10W: 0x0803FA8E i 0x0803FADE, 8 B), napis
wersji (5W: 0x0806D0D8; 10W: 0x0806D082).

## Co zostaje po angielsku

Tylko tabela menu jest po polsku. Teksty nowych ekranów TA8BMO wpisane w kodzie
(ok. 126 miejsc `LANG3/4/5`), wbudowana instrukcja i opisy w menu głównym zostają
po angielsku, bo w pliku EN są po angielsku. Nowe ekrany TA8BMO mogą skracać
dłuższe polskie nazwy (efekt tylko wizualny).

## Tłumaczenia

`pl_ta8bmo.tsv` (UTF-8): `indeks<TAB>pole<TAB>EN<TAB>PL`. Polskie litery skrypt
zamienia na kody czcionki OpenGD77 (ą=\204, ł=\210 itd., ó = Latin-1 0xF3).
Czcionka 6x8 w v2.0.4 jest bajt w bajt taka jak w źródle v1.2.

## Wgrywanie

Skrypt niczego nie wgrywa. Wgrywa użytkownik, webowym loaderem TA8BMO:
**Choose my own file…**, model **5W**. Przed wgraniem: kopia kodpluga i obecnego
firmware. Zgodności ustawień i kodpluga przy przejściu z innego firmware
(np. SP7TQ/M0SQQ) na TA8BMO **nie sprawdzono**.
