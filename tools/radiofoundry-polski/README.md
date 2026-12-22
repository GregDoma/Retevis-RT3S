# Język polski w RadioFoundry (Retevis RT3S)

Autor tłumaczenia i zmian: **Greg M0SQQ**.
Oprogramowanie: [RadioFoundry](https://github.com/radiofoundry/radiofoundry), © 2026 The RadioFoundry Authors, licencja MIT.
Pliki w tym katalogu są na licencji MIT, tak jak RadioFoundry. Czcionki: Spleen (Frederic Cambus, BSD-2-Clause)
i JetBrains Mono (OFL-1.1).

| Plik | Zawartość |
|---|---|
| `pl.po` | Polskie teksty menu radia (1274). W RadioFoundry: `core/ui/lang/pl.po` |
| `radiofoundry-polski-M0SQQ.patch` | Komplet zmian względem commita `4491f2135f51` (2026-12-22) |

Sam plik `pl.po` nie wystarcza. Czcionki RadioFoundry mają tylko litery Latin-1, więc bez reszty łatki nie ma
ą ć ę ł ń ś ź ż.

## Co zmienia łatka

- `CONFIG_LANG_PL` dodaje polski do firmware, `CONFIG_LANG_DEFAULT_PL` uruchamia radio po polsku. Instalator WWW
  tworzy z nich pozycję w polu **Radio language**.
- 16 polskich liter pod kodami 0x90–0x9F we wszystkich czcionkach oprócz 5x8 (tam litery bez ogonków).
- Gotowe wiadomości tekstowe są bez polskich liter, bo są wysyłane w eter.
- Strona instalatora nie jest przetłumaczona, tylko menu radia.

## Budowanie dla RT3S 5 W

```
git clone --recurse-submodules https://github.com/radiofoundry/radiofoundry
cd radiofoundry
git checkout 4491f2135f5103e5c533deee477cd1a9b83d6002
git submodule update --init
git apply /ścieżka/radiofoundry-polski-M0SQQ.patch
tools/install-arm-toolchain.sh
make BOARD=mduv380 CONFIG_LANG_ES=n CONFIG_LANG_PL=y CONFIG_LANG_DEFAULT_PL=y
```

Hiszpański trzeba wyłączyć, bo oba języki razem nie mieszczą się w 720 KB. Domyślne `POWER=5w` jest dla RT3S; wersja
10 W steruje innymi wyprowadzeniami i nie wolno jej wgrywać do RT3S.

## Stan sprawdzenia (2026-12-22)

- Kompilacja RT3S 5 W: 730 392 B z 737 280 B. Kompilator xPack GCC 15.2.1, a nie paczka Arm 15.2.rel1 używana
  przez RadioFoundry.
- `tools/i18n.py --check`, testy językowe, `gfxTest`, `uiFlowTest` i ścisła budowa strony: bez błędów.
- Symulator, ekran 160x128: 0 błędów układu. Na ekranach innych radii kilka dłuższych nazw jest skracanych.
- SHA-256 pliku próbnego `RadioFoundry_RT3S_5W_PL_M0SQQ.bin`: `2803df4e9f4282044138c61b703b67f71f90581ef2464565a33d9908faa4bffa`.
- **Nie sprawdzono na radiu.**
- Obraz nie zawiera kodeka AMBE. Trzeba go wziąć z fabrycznego firmware TYT MD-UV380 lub Retevis RT3S
  (lista w `docs/spec/codec-mduv380.md` RadioFoundry), np. `MD-UV380(CSV)-V19.74.bin` ze strony TYT.
  - Instalator WWW: własny `.bin` w „Use my own firmware build” i plik fabryczny w kroku „Voice Codec”. Pliku
    z dołączonym kodekiem instalator WWW nie przyjmuje.
  - Program `rfoundry`: `tools/codec_extract.py --stock PLIK_FABRYCZNY --board mduv380 --image OBRAZ.bin -o WYNIK.bin`,
    potem `rfoundry flash WYNIK.bin --stock PLIK_FABRYCZNY`.
  - Kodek z MD-9600, używany przez OpenGD77, nie jest uznawany dla RT3S i zostaje nadpisany przy instalacji.
  - Kodek jest zastrzeżony (DVSI). Złożonego pliku nie wolno umieszczać w tym repo.
