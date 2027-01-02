# Aussehen „Kraftwerk 1920“

Von Tom im Januar 2027 freigegeben. Leitidee: Elektrotechnik aus der Dampf- und Kraftwerkszeit, passend zu Create und
Create: Power Grid. Messing, Bakelit, Porzellan, Gusseisen und Kupfer statt glatter weißer Plastikflächen.

## Paletten (dunkel nach hell)
| Werkstoff | Farbwerte |
|---|---|
| Messing | 592424 (Ecken), 724731, 9e6947, cea05a, e4b763, f7cb6c, ffeb8c; vertieft 301e0e, 53381a |
| Bakelit | 1a1210, 2b1d19, 3a2822, 4b352c, 62483b, 7d6050 |
| Porzellan | 5d5548, 968c79, bdb39e, d9d0bd, efe8d8 |
| Gusseisen | 23272a, 2f3437, 3d4346, 4d5457, 626b6e, 7c8688 |
| Andesit | 505351, 60635f, 707570, 828784, 8f9691, 9aa49d |
| Kabelmantel | 151412, 1d1b18, 25221e, 2d2a24, 35312a, 3f3a31, 4b453a, 5f584c |
| Kupfer | 5e2f22, 7d4231, a75a40, c16c4f, d17859, e8a07e |

## Regeln
- 16 Texel je Block, harte Pixel, Licht von oben links, dunkle farbstichige Kontur, 3 bis 5 Töne je Werkstoff.
- Familienmerkmal: Messingkante mit dunkler Ecke (592424) und Schlitzschrauben in den Ecken.
- Farbakzente haben Bedeutung: Rot = Aus/Gefahr oder Plus, Blau = Minus/N, Gelb = Warnung, Grün = Ein.
- Keine Pixel aus Minecraft, Create oder Power Grid. Fremde Texturen nur per Verweis (derzeit nur
  `powergrid:block/wire_connector` für die Anschlusspins).
- Außenmaße, Pins, Klickflächen, Dateinamen und Blockstate-Properties bleiben, sie hängen am Java-Code.

## Erzeugung
Modelle und Texturen stammen aus `tools/textures/`. JSONs und PNGs nicht von Hand ändern, sondern das Skript, und immer
zuerst `make_*_textures.py`, dann `make_*_models.py` starten (Python 3 mit Pillow):
- `house`: Unterputz-Geräte, Hausanschlusskasten, Zähler-/Sicherungskasten, FI, Hauptschalter
- `fan`: beide Lüfter, HV-Voltmeter
- `cable`: Kabelbox, Datenstecker-Box, Datenbuchse, Datenstecker
- `make_cable_3d.py` (eigenständig): alle Kabel als runde OBJ-Netze, verlegt und als Gegenstand
