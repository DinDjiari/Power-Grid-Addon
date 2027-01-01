#!/usr/bin/env python3
"""Zeichnet die Texturen der Wandgeräte und der Hausinstallation (Stil "Kraftwerk 1920").

Alle Pixel stehen hier als Zeichenkarten (ein Zeichen = ein Texel, Farbtabelle PAL).
Jede Karte ist ein benanntes Teil auf einem Blatt; make_house_models.py holt sich die uv-Werte
über den Teilenamen. Aufruf: python3 tools/textures/make_house_textures.py
"""
import os
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                   'src', 'main', 'resources', 'assets', 'pghv', 'textures', 'block')

PAL = {
    # Messing
    'a': '592424', 'b': '724731', 'c': '9e6947', 'd': 'cea05a', 'e': 'e4b763', 'f': 'f7cb6c', 'g': 'ffeb8c',
    'h': '301e0e', 'i': '53381a',
    # Bakelit
    'A': '1a1210', 'B': '2b1d19', 'C': '3a2822', 'D': '4b352c', 'E': '62483b', 'F': '7d6050',
    # Porzellan
    '1': '5d5548', '2': '968c79', '3': 'bdb39e', '4': 'd9d0bd', '5': 'efe8d8',
    # Gusseisen
    'p': '23272a', 'q': '2f3437', 'r': '3d4346', 's': '4d5457', 't': '626b6e', 'u': '7c8688',
    # Kupfer
    'k': '5e2f22', 'l': '7d4231', 'm': 'a75a40', 'n': 'c16c4f', 'o': 'd17859', 'O': 'e8a07e',
    # Email
    'R': '7d1f1b', 'S': 'b5342b', 'T': 'd65a44', 'X': 'a87a1c', 'Y': 'e0b02e', 'Z': 'f2cf5b',
    'U': '274a7c', 'V': '3f6fae', 'W': '6f9bd1', 'G': '2f6332', 'H': '4f9a4c', 'I': '86c46f',
    # Glimmlampe aus / an
    '6': '6e4214', '7': '9a5f1e', '8': 'c98a35', 'L': 'd97a1a', 'M': 'ffb13b', 'N': 'ffe08a',
}

SHEETS = {}   # Blatt -> (Breite, Höhe, [(Teil, Karte)])
PARTS = {}    # Teil -> (Blatt, x, y, b, h)


def sheet(name, w, h, fill, parts):
    """Legt die Teile in Reihen ab (Reihenfolge wie angegeben), Rest mit dem Füllmuster."""
    img = Image.new('RGBA', (w, h))
    fh, fw = len(fill), len(fill[0])
    for y in range(h):
        for x in range(w):
            img.putpixel((x, y), rgb(fill[y % fh][x % fw]))
    free = [(0, 0, w)]      # Regal-Packer: (x, y, Regalhöhe)
    x = y = row = 0
    for part, rows in parts:
        rows = rows.split() if isinstance(rows, str) else rows
        pw, ph = len(rows[0]), len(rows)
        assert all(len(r) == pw for r in rows), (part, [len(r) for r in rows])
        if x + pw > w:
            x, y, row = 0, y + row, 0
        assert y + ph <= h, f'{name}: kein Platz für {part}'
        for j, r in enumerate(rows):
            for i, c in enumerate(r):
                img.putpixel((x + i, y + j), rgb(c))
        PARTS[part] = (name, x, y, pw, ph)
        x, row = x + pw, max(row, ph)
    SHEETS[name] = (w, h, img)


def rgb(c):
    v = PAL[c]
    return (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16), 255)


# ------------------------------------------------------------------ gemeinsame Werkstoffe
# Zeile 0 = hellste Kante ... letzte Zeile = tiefster Schatten; 16 Texel lang.
sheet('wall_parts', 32, 32, ['rq', 'qr'], [
    ('brass', '''gggfggggfgggfggg
                 ffffgffffeffffgf
                 eeeefeeeeeefeeee
                 ddddedddddddeddd
                 ccccdccccdcccccc
                 bbbbbcbbbbbbbcbb'''),
    ('porc', '''5555555555555555
                5555455555545555
                4444454444444544
                3333433333334333
                2222232222222322
                1111211111112111'''),
    ('iron', '''uutuuuuutuuuuutu
                ttttuttttttttstt
                sssstssssssstsss
                rrrrrsrrrrrrsrrr
                qqqqrqqqqqqqqrqq
                pppppqppppppqppp'''),
    ('bak', '''FFEFFFFFFEFFFFEF
               EEEEEDEEEEEEDEEE
               DDDDDCDDDDDDDDCD
               CCCCCCDCCCCCCBCC
               BBBBBCBBBBBBBBBB
               AAAAABAAAAAAAAAA'''),
    ('bak_platte', '''EDDDDDDDDC
                      DCCCCCCCCB
                      DCCCCDCCCB
                      DCCCCCCCCB
                      DCBCCCCCCB
                      DCCCCCCCCB
                      DCCCCCCBCB
                      DCCCCCCCCB
                      DCCCDCCCCB
                      CBBBBBBBBA'''),
    # Ringleisten (5 lang): Facettenenden eine Stufe dunkler, hellste Stelle oben links
    ('ring_brass', '''egffe
                      fgggf
                      effed
                      deedd
                      cdddc
                      bcccb
                      cddcc
                      deeed'''),
    ('ring_porc', '''45554
                     45555
                     44554
                     34443
                     33443
                     23332
                     33433
                     34443'''),
    ('lamelle', '''ttttttts
                   ttttttts
                   srssssrr'''),
    ('ear_bak', '''FE
                   EC'''),
    ('ear_iron', '''ut
                    ts'''),
    ('copper', '''ooOooooOoooooooo
                  nnnonnnnnnonnnnn
                  mmmmmnmmmmmmmnmm
                  llllllmlllllllll
                  kkkkkkkklkkkkkkk'''),
    ('red', '''TTTTTTTT
               SSSSTSSS
               RRRRRRSR'''),
    ('blue', '''WWWWWWWW
                VVVVWVVV
                UUUUUUVU'''),
    ('green', '''IIIIIIII
                 HHHHIHHH
                 GGGGGGHG'''),
    ('yellow', '''ZZZZZZZZ
                  YYYYZYYY
                  XXXXXXYX'''),
    ('lampoff', '''87
                   76'''),
    ('lampon', '''NN
                  NM'''),
])

# ------------------------------------------------------------------ Unterputzdose
sheet('wall_box', 32, 16, ['ss', 'sr'], [
    ('wb_floor', '''tttttttttttt
                    tssssssssssr
                    tsrrrrrrrrsr
                    tsrssssssrsr
                    tsrssssssrsr
                    tsrssssssrsr
                    tsrssssssrsr
                    tsrssssssrsr
                    tsrsttttsrsr
                    tsrrrrrrrrsr
                    tssssssssssq
                    rrrrrrrrrrqq'''),
    ('wb_collar', '''55554
                     54444
                     54443
                     44443
                     43332'''),
])

# ------------------------------------------------------------------ Schalter und Taster
sheet('wall_switch', 32, 16, ['BC', 'CB'], [
    ('sw_floor_on', '''AAAAAAAA
                       AAAAAAAA
                       ABBBBBBA
                       ABBBBBBA
                       AGGGGGGA
                       AGHIIHGA
                       AAGHHGAA
                       AAAAAAAA'''),
    ('sw_floor_off', '''AAAAAAAA
                        AARSSRAA
                        ARSTTSRA
                        ARRRRRRA
                        ABBBBBBA
                        ABBBBBBA
                        AAAAAAAA
                        AAAAAAAA'''),
    ('bt_floor', '''AAAAAAAA
                    AAAAAAAA
                    AAAAAAAB
                    AAAAAAAB
                    AAAAAAAB
                    AAAAAABB
                    AAABBBBB
                    AAAABBBA'''),
    ('knob', '''3554
             5554
             5554
             4443'''),
    ('bt_core', '''ffee
                   feed
                   eedd
                   eddc'''),
])

# ------------------------------------------------------------------ Steckdosen
sheet('outlet_eu', 16, 16, ['43', '34'], [
    ('eu_floor', '''22222222
                    22222222
                    22223333
                    22344443
                    22345443
                    22344443
                    22344444
                    22334444'''),
])
sheet('outlet_us', 32, 16, ['de', 'ed'], [
    # Messingschild mit abgesetzten Ecken (7 x 11), Mitte liegt hinter dem Porzellaneinsatz
    ('us_schild', '''ccfgfcc
                  afggffa
                  fffeeed
                  ffeeeed
                  feeeeed
                  feeeeed
                  feeeeed
                  feeeedc
                  eeeeddc
                  aedddca
                  ccddcbb'''),
    # Bakelitplatte dahinter (8 x 12)
    ('bak_gross', '''EDDDDDDC
                     DCCCCCCB
                     DCCCDCCB
                     DCCCCCCB
                     DCBCCCCB
                     DCCCCCCB
                     DCCCCCCB
                     DCCCCBCB
                     DCCCCCCB
                     DCDCCCCB
                     DCCCCCCB
                     CBBBBBBA'''),
    # Boden des Porzellaneinsatzes (5,5 x 6,5)
    ('us_floor', '''222222
                 222223
                 223333
                 234444
                 234444
                 234444
                 334444'''),
])

# ------------------------------------------------------------------ Hausanschlusskasten
sheet('house_connection_box', 64, 16, ['rs', 'sr'], [
    # Türfeld hinter dem Messingrahmen
    ('hak_feld', '''pppppppp
                 prrrrrrr
                 prssssss
                 prssssss
                 prssssss
                 prssssss
                 prssssss
                 prssssss
                 prssssss'''),
    # Emailschild: gelb, schwarzer Blitz, Messingnieten oben/unten
    ('hak_schild', '''ZZZZZY
                   ZZZAAY
                   ZZAAYX
                   ZAAAAX
                   YYYAAX
                   YYAAYX
                   YYAYYX
                   YXXXXX'''),
    # Gusswand außen (Seiten, 5 tief x 11 hoch, hochkant gezeichnet)
    ('hak_seite', '''ttttt
                     tsssr
                     tssrr
                     tsssr
                     tssrr
                     tsssr
                     tssrr
                     tsssr
                     tssrr
                     tsssr
                     srrrq'''),
    ('hak_dach', '''uuuuuuuuuuuu
                    utttttttttts
                    tstttttsttts
                    tttsttttttst
                    tttttttstttt
                    sssssssssssr'''),
    # Schiefertafel innen
    ('hak_schiefer', '''qqqqqqqqqq
                        qrrrrrrrrq
                        qrrrsrrrrr
                        qrrrrrrrrr
                        qrrrrrrrsr
                        qrsrrrrrrr
                        qrrrrrrrrr
                        qrrrrrsrrr
                        qrrrrrrrrr
                        qrrsrrrrrr
                        qqrrrrrrrr'''),
    # geöffnete Tür: außen und innen (7 breit)
    ('hak_tuer_aus', '''dttttttd
                     tussssur
                     tsrrrrsr
                     tsrrrrsr
                     tsrrrrsr
                     tsrrrrsr
                     tsrrrrsr
                     tsrrrrsr
                     tsrrrrsr
                     tussssur
                     drrrrrrd'''),
    ('hak_tuer_in', '''qqqqqqqq
                    qsssssrq
                    qs4554rq
                    qs5S5Vrq
                    qsAAAArq
                    qsA55Arq
                    qsAAAArq
                    qs5S5Vrq
                    qs4S4Vrq
                    qrrrrrrq
                    qqqqqqqq'''),
    # Unterseite der Messing-Bodenplatte
    ('hak_boden', '''cddddddddddb
                     deeededeeedc
                     dedeeeeedeec
                     deeeedeeeedc
                     bccccccccccb'''),
])

# ------------------------------------------------------------------ Zählerkasten
# Ein Türblatt-Feld je Block: gusseiserne Leisten, Messingzierleiste, Lamellenfeld. Kachelt nahtlos.
sheet('board_door', 16, 16, ['rs'], [
    ('bd_tuer', '''utttttttttttttts
                   tussssssssssssur
                   tsaffffffffffasr
                   tsfppppppppppdsr
                   tsfprrrrrrrrrdsr
                   tsfprrrrrrrrrdsr
                   tsfprrrrrrrrrdsr
                   tsfprrrrrrrrrdsr
                   tsfprrrrrrrrrdsr
                   tsfprrrrrrrrrdsr
                   tsfprrrrrrrrrdsr
                   tsfprrrrrrrrrdsr
                   tsfprrrrrrrrrdsr
                   tsaddddddddddasr
                   tussssssssssssur
                   srrrrrrrrrrrrrrq'''),
])
sheet('board_frame', 64, 16, ['rs', 'sr'], [
    # Rückwand: Bakelittafel mit Messingschrauben
    ('bf_wand', '''DDDDDDDDDDDDDDDC
                   DcCCCCCCCCCCCCcB
                   DCCCCCCCCDCCCCCB
                   DCCDCCCCCCCCCCCB
                   DCCCCCCCCCCCCCCB
                   DCCCCCCCCCCCBCCB
                   DCCCCCBCCCCCCCCB
                   DCCCCCCCCCCCCCCB
                   DCCCCCCCCCCCCCCB
                   DCBCCCCCCCDCCCCB
                   DCCCCCDCCCCCCCCB
                   DCCCCCCCCCCCCCCB
                   DCCCCCCCCCCCCCCB
                   DCCCBCCCCCBCCCCB
                   DcCCCCCCCCCCCCcB
                   CBBBBBBBBBBBBBBA'''),
    # Innenwange des Rahmens: 7 tief (oben = vorn), 16 lang
    ('bf_wange', '''tttttttttttttttt
                    ssssssssssssssss
                    qqqqqqqqqqqqqqqq
                    rrrrrrrrrrrrrrrr
                    rrsrrrrrrrrrrsrr
                    rrrrrrrrrrrrrrrr
                    qqqqqqqqqqqqqqqq'''),
    # Gehäuse außen (nur freistehend sichtbar)
    ('bf_gehaeuse', '''tttttttttttttttt
                       tssssssssssssssr
                       tsusssssssssssur
                       tssrrrrrrrrrrssr
                       tssrssssssssrssr
                       tssrssssssssrssr
                       tssrssssssssrssr
                       tssrssssssssrssr
                       tssrssssssssrssr
                       tssrssssssssrssr
                       tssrssssssssrssr
                       tssrssssssssrssr
                       tssttttttttttssr
                       tsusssssssssssur
                       tssssssssssssssr
                       rrrrrrrrrrrrrrrq'''),
])
sheet('board_rail', 16, 16, ['de'], [
    ('br_schiene', '''gffffffgffffffff
                      cbbccccccbbccccc
                      deeddddddeeddddd
                      bcccccccbccccccc'''),
])
sheet('board_modules', 16, 16, ['43', '34'], [
    # FI-Front (Porzellanwölbung 3 breit)
    ('md_fi', '''554
                 554
                 544
                 544
                 544
                 544
                 543
                 443'''),
    # Hauptschalter-Front (Messingschild 3 breit)
    ('md_haupt', '''fgd
                 fed
                 fed
                 fed
                 fed
                 fed
                 edc
                 dcb'''),
    ('md_seite', '''45554
                    44444
                    34443
                    33433
                    33333
                    23332'''),
    ('md_klemme', '''gfd
                     eac'''),
])

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for n, (w, h, img) in SHEETS.items():
        img.save(os.path.join(OUT, n + '.png'))
        print(n, w, h)
