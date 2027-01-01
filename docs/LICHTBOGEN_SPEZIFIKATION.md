# Lichtbogen am Hochspannungstrafo – Spezifikation

Discord-Wunsch (MagicPheonix 2026-12-10, präzisiert von Olbapablo26 2026-12-19): „if the transformer has more or a
higher voltage running through it, it can arc to things like people“ – „electricity jumping through the air if the
voltage gets too high without/not close enough ground“. **Werte und Aussehen sind ein Vorschlag, Tom gibt sie frei.**

## Verhalten
- Gilt für Power Grids kleinen und mittleren Trafo (`transformer_small`, `transformer_medium`). In der Praxis trifft es
  den mittleren: Die Wicklung des kleinen brennt in Power Grid schon ab etwa 7 kV durch (Kernverluste über 1 kW), er zieht
  nur dann einen Bogen, wenn sein ganzes Netz über 10 kV gegen Erde liegt. Der mittlere hält ungekühlt etwa 145 kV aus.
- Ab **10 kV** an einem Anschluss schlägt ein Lichtbogen auf Spieler und Mobs über, die zu nahe kommen.
- **Warnung:** Im 1,5-fachen Abstand knistert und funkt der Anschluss, bevor etwas passiert.
- **Überschlag:** Lichtbogen vom Anschluss zum Ziel, Knall, Funken, Rauch. Das Ziel bekommt Schaden und wird vom Trafo
  weggestoßen. Danach lädt der Trafo 1 bis 1,5 s nach.
- **Erdung schützt:** Steht ein Erdungsstab (Power Grid `grounding_rod`) oder Blitzableiter im Warnabstand des
  Anschlusses, springt der Bogen dorthin und verletzt niemanden.
- **Abschirmung:** Blöcke zwischen Anschluss und Ziel halten den Bogen auf (Mauer, Glas, Trafohaus).
- Mobs schließt Dorfbewohner und Haustiere ein. Ein erhobener Schild Richtung Trafo fängt den Bogen ab.
- Der Bogen nimmt immer das nächste Ziel, auch wenn es unverwundbar ist (z. B. ein Kreativspieler).
- Im Kreativmodus sieht man den Bogen, bekommt aber keinen Schaden. Zuschauer und Rüstungsständer sind kein Ziel.
- Der Bogen ist ein Effekt: Er belastet das Netz nicht und löst keine Sicherung aus.

## Werte
Maßgebliche Spannung je Anschluss: der höhere Wert aus Spannung gegen Erde und Spannung über der Wicklung (so wie das
Voltmeter sie anzeigt). Der geerdete Anschluss einer Wicklung zieht keinen Bogen.

- Reichweite = 1,5 Blöcke × √(U / 10 kV), höchstens 8 Blöcke
- Schaden = 6 × √(U / 10 kV) (1 Herz = 2), vor Rüstung

| Spannung | Bogen bis | Warnung bis | Schaden |
|---|---|---|---|
| unter 10 kV | – | – | – |
| 10 kV | 1,5 Blöcke | 2,3 Blöcke | 3 Herzen |
| 20 kV | 2,1 Blöcke | 3,2 Blöcke | 4,2 Herzen |
| 50 kV | 3,4 Blöcke | 5,0 Blöcke | 6,7 Herzen |
| 110 kV | 5,0 Blöcke | 7,5 Blöcke | 9,9 Herzen |
| 230 kV | 7,2 Blöcke | 10,8 Blöcke | 14,4 Herzen (tödlich ohne Rüstung) |
| ab 285 kV | 8 Blöcke | 12 Blöcke | ab 16 Herzen |

## Aussehen und Ton
- Bogen: Power Grids eigener Lichtbogen-Effekt (wie Funkenstrecke und Electrozapper), vier Stränge übereinander,
  0,4 s lang flackernd, dazu Funken an beiden Enden und Rauch am Ziel.
- Ton `pghv:block.transformer.arc` (Knall und 100-Hz-Brummen) und `pghv:block.transformer.corona` (Knistern).
- Todesmeldung: „… kam einem Hochspannungstrafo zu nahe“.
- Bilder aus dem Spiel: `docs/screenshots/lichtbogen_*.png` (Warnung, 20 kV, 110 kV, Erdungsstab).

## Config (`config/pghv-server.toml`, Abschnitt `arcs`)
- `enabled` (true), `minVoltage` (10000 V), `maxRange` (8 Blöcke), `damageMultiplier` (1,0; 0 = nur Effekt)

## Technik
`arc/TransformerArcBehaviour` wird über Creates `BlockEntityBehaviourEvent` an Power Grids Trafos gehängt (kein Mixin),
läuft nur auf dem Server alle 5 Ticks und speichert nichts. Formeln: `arc/ArcPhysics`.
