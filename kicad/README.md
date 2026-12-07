# ADV-2B i KiCad

Kretskortet fra bruksnotat AN-01 (kapittel 7 på /diy). Variant A er grunnbestykningen: 74HC74, 74HC14, 2 × 2N7000 og to flicker-LED-er rett under telyskoppene. Variant B (en Seeed XIAO ESP32-C3 i J2 og J3, med T3, T4 og R7–R12) og NISSE_DETECT (J4, D4, R13) er valgfrie plasser på samme kort. Fastvaren ligger i `fastvare/adv2b/`. Kortformen og silketrykket er de samme som SVG-en på forsiden, skalert så koppene er 38 mm.

Åpne `adv2b.kicad_pro` i KiCad 10.

## Bestille kort

`produksjon/adv2b-gerber.zip` har Gerber- og borefilene. Spesifikasjon: 2 lag, 175,2 × 96,1 mm, 1,6 mm FR4, grønn loddemaske, hvitt silketrykk, ENIG (så kobberringene rundt koppene faktisk ser ut som kobber).

`produksjon/stykkliste.csv` er stykklisten, `produksjon/skjema.pdf` skjemaet, og `kort-*.png` er KiCads 3D-visning.

## Generert, ikke tegnet

Skjema og kort er laget av skriptene i `skript/`:

- `krets.py`: komponenter og nett, fra koblingslisten i AN-01. Felles for skjema og kort.
- `lag_skjema.py`: skjemaet. Hver pinne får en nettlapp eller et VCC/GND-symbol.
- `lag_kort.py`: plassering, ruting med [Freerouting](https://github.com/freerouting/freerouting) (trenger Java 21+), GND-flater og kobberringene.

```bash
PY=~/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
python3 kicad/skript/lag_skjema.py
$PY kicad/skript/lag_kort.py --freerouting freerouting-2.6.0.jar
```

Skriptene overskriver filene. Har du endret noe i KiCad for hånd, gjør endringen i skriptene også, eller slutt å bruke dem.

Sjekk etter endringer:

```bash
KC=~/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
$KC sch erc kicad/adv2b.kicad_sch
$KC pcb drc --schematic-parity kicad/adv2b.kicad_pcb
```
