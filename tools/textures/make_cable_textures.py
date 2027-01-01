#!/usr/bin/env python3
"""Zeichnet die Texturen von Kabelbox, Datenstecker-Box und Datenstecker für pghv (Kabel: make_cable_3d.py).

Eigene Pixel-Art aus expliziten Zeichenkarten (ein Zeichen = ein Texel, Farben siehe PAL).
Aufruf: python3 tools/textures/make_cable_textures.py   (beliebig oft wiederholbar)
Ausgabe: src/main/resources/assets/pghv/textures/block/...
Die Blattaufteilung (Regionen) wird von make_cable_models.py mitbenutzt.
"""
import os
from PIL import Image

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    '../../src/main/resources/assets/pghv/textures'))

PAL = {
    '.': None,
    # Gusseisen
    '0': '23272a', '1': '2f3437', '2': '3d4346', '3': '4d5457', '4': '626b6e', '5': '7c8688',
    # Verzinkter Stahl (Andesit-Töne)
    '6': '707570', '7': '828784', '8': '8f9691', '9': '9aa49d',
    # Kupfer
    'a': '5e2f22', 'b': '7d4231', 'c': 'a75a40', 'd': 'c16c4f', 'e': 'd17859', 'f': 'e8a07e',
    # Messing (M = dunkle Ecke, T/U = vertieft)
    'M': '592424', 'N': '724731', 'O': '9e6947', 'P': 'cea05a', 'Q': 'e4b763', 'R': 'f7cb6c', 'S': 'ffeb8c',
    'T': '301e0e', 'U': '53381a',
    # Porzellan
    'v': '5d5548', 'w': '968c79', 'x': 'bdb39e', 'y': 'd9d0bd', 'z': 'efe8d8',
    # Bakelit
    'A': '1a1210', 'B': '2b1d19', 'C': '3a2822', 'D': '4b352c', 'E': '62483b', 'F': '7d6050',
    # Gummi
    'g': '1f1a16', 'h': '312c26', 'i': '423932', 'j': '5b5346', 'k': '7c7464',
    # Email: Rot, Gelb, Blau
    'r': '7d1f1b', 's': 'b5342b', 't': 'd65a44', 'G': 'a87a1c', 'H': 'e0b02e', 'I': 'f2cf5b',
    'l': '274a7c', 'm': '3f6fae', 'n': '6f9bd1',
    # Graustufen für eingefärbte Flächen (Aderfarbe)
    'W': 'ffffff', 'X': 'dcdcdc', 'Y': 'acacac', 'Z': '787878', 'V': '4c4c4c',
}


def rows(text):
    return [r.strip() for r in text.strip().splitlines() if r.strip()]


# ---------------------------------------------------------------------------------------------------------------
# Kabelbox (64 x 64): Endverschluss-Kessel. Grundrisse sind an den Weltkoordinaten ausgerichtet.
# ---------------------------------------------------------------------------------------------------------------
BOX = {
    # Grundplatte 14 x 14 (x/z 1..15), Gusseisen
    'base_top': '''
        54444444444443
        43333333333332
        43333333333332
        43333333333332
        43333333333332
        43333333333332
        43333333333332
        43333333333332
        43333333333332
        43333333333332
        43333333333332
        43333333333332
        43333333333332
        32222222222221''',
    'base_side': '''
        32222222222221''',
    'bolt_top': '''
        SQ
        PN''',
    'bolt_side': '''
        QO''',
    # Fußring (Achteck 12 x 12)
    'foot_top': '''
        444444444443
        433333333332
        433333333332
        433333333332
        433333333332
        433333333332
        433333333332
        433333333332
        433333333332
        433333333332
        433333333332
        322222222222''',
    'foot_side': '''
        234444333221''',
    # Kupferkessel 12 x 7: Zylinderschattierung, Nietreihe oben, Falz in der Mitte
    'drum': '''
        bbccccccccbb
        cdeffeeddccb
        cdffdefdedcb
        cdeffeeddccb
        bccddccccbba
        cdeffeeddccb
        bcdededcdcbb''',
    # Deckelflansch aus Messing (Achteck 14 x 14) mit eingelassener Gusseisenplatte
    'lid_top': '''
        ....RRSSRR....
        ..RRP4444QPP..
        ..R4433333OP..
        .RP433333332O.
        R433333333332O
        R433333333332O
        S433333333332O
        S433333333332O
        R433333333332O
        Q433333333332N
        .Q3333333332N.
        ..P333333322N.
        ..PO3222222N..
        ....OPPPON....''',
    'lid_side': '''
        NPQRRSRRQQPPON''',
    # Porzellan-Durchführung: Strunk (oberste Reihe Messingring), Schirme
    'core': '''
        RO
        yw
        xw
        yw
        xv''',
    'shed_top': '''
        zzzy
        zyyx
        zyyx
        yxxw''',
    'shed_side': '''
        zyxw''',
    # Aderkappe: Graustufen, wird mit der Aderfarbe eingefärbt (Schlitzschraube)
    'cap_top': '''
        WWX
        YVZ
        XXY''',
    'cap_side': '''
        WXZ''',
    # Stopfbuchse: Gusseisenring, Messing-Überwurfmutter, Gummidichtung mit rundem Loch
    'ring_front': '''
        .4554443.
        454333332
        533333332
        433333332
        433333322
        333322221''',
    'ring_edge': '''
        443333322
        332222221''',
    'nut_front': '''
        ..RSR..
        .Rh0hP.
        RjggghO
        QhggghO
        .PhhhN.''',
    'nut_top': '''
        RQRPQPO
        OPNPNON''',
    'nut_side': '''
        RO
        PN
        QO
        PN''',
    # Emailschilder (Blitz)
    'sign_front': '''
        IIAH
        IAAH
        HAHG''',
    'sign_side': '''
        IHHHH
        HIAIG
        HAAIG
        HAIIG
        HGGGG''',
    # Typenschild hinten
    'plate': '''
        NQRRQN
        QUTUTP
        QTUTTP
        NPPPON''',
}

# ---------------------------------------------------------------------------------------------------------------
# Datenbuchse / Datenstecker / Datenstecker-Box
# ---------------------------------------------------------------------------------------------------------------
# data_socket: x 0..6 / y 0..6 Stirnfläche (Ecken frei), x 6..9 Seiten, y 6..9 Ober-/Unterseite (fest, auch Lüfter!)
# Kontakte: Rot = Plus, Blau = Minus, Gelb = Steuerung
DATA_SOCKET = rows('''
    .RSSR.PQO.......
    SCHHCPQRP.......
    SCBBCOOPN.......
    RtCCmOQRP.......
    QsCClNOPN.......
    .PONN.PQO.......
    RSRRRQ..........
    PQPQPO..........
    NONONN..........
    ................
    ................
    ................
    ................
    ................
    ................
    ................''')

# data_plug: x 0..4 Kontaktseite, 4..8 Mantel (passt in jeder Drehung), 8..12 Rückseite mit Kabeleinführung
DATA_PLUG = rows('''
    NQQNNPPNNQQN....
    QmtPPSOPQhgP....
    PHIOPOSPPghO....
    NPONNPPNNPON....
    ................
    ................
    ................
    ................
    ................
    ................
    ................
    ................
    ................
    ................
    ................
    ................''')

SBOX = {
    # Wandplatte aus Gusseisen
    'back': '''
        54444443
        4P2222P3
        4N2222N2
        42222222
        42222222
        42222222
        42222222
        4P2222P2
        4N2222N2
        32222221''',
    'back_side': '''
        4
        3
        3
        3
        3
        3
        3
        3
        2
        1''',
    # Gehäuse: Messing mit Kühlschlitzen
    'body_side': '''
        OPPN
        QTTO
        QPPO
        QTTO
        QPPO
        QTTO
        QPPO
        QPPO
        OOON''',
    'body_front': '''
        OPPPPN
        QPPPPO
        QPPPPO
        QPPPPO
        QPPPPO
        QPPPPO
        QPPPPO
        QPPPPO
        NOOOON''',
    # Runder Bakelitdeckel 8 x 7
    'lid': '''
        45555443
        54333332
        43333332
        43333332
        43333322
        .333222.
        ..2221..''',
    'lid_edge': '''
        45555443''',
    # Klemmenblock aus Porzellan
    'block_top': '''
        xyyyyyyx
        yyyyyyyx
        yyyyyyyx
        yyyyyyyw
        yzzzzzyx''',
    'block_front': '''
        zzzzzzyx
        yyyyyyxw''',
    'red': '''
        s''',
    'blue': '''
        m''',
    'yellow': '''
        H''',
    'plate': '''
        SRRRRQ
        QTUTUP''',
    'plate_edge': '''
        RQQQQP''',
}


# ---------------------------------------------------------------------------------------------------------------
# Blattaufteilung: einfache Regalpackung, Reihenfolge = Reihenfolge im Wörterbuch
# ---------------------------------------------------------------------------------------------------------------
def pack(regions, size, fill):
    img = Image.new('RGBA', (size, size), rgba(fill))
    pos, x, y, h = {}, 0, 0, 0
    for name, text in sorted(regions.items(), key=lambda kv: (-len(rows(kv[1])), kv[0])):
        r = rows(text)
        w = len(r[0])
        assert all(len(q) == w for q in r), (name, [len(q) for q in r])
        if x + w > size:
            x, y, h = 0, y + h, 0
        assert y + len(r) <= size, name
        draw(img, r, x, y)
        pos[name] = (x, y, w, len(r))
        x, h = x + w, max(h, len(r))
    return img, pos


def rgba(c):
    v = PAL[c]
    return (0, 0, 0, 0) if v is None else tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def draw(img, r, x0=0, y0=0):
    for y, line in enumerate(r):
        for x, c in enumerate(line):
            if c != '.':
                img.putpixel((x0 + x, y0 + y), rgba(c))


def sheet(r, size=16):
    assert len(r) == size and all(len(q) == size for q in r), [(i, len(q)) for i, q in enumerate(r)]
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw(img, r)
    return img


LAYOUT = {}
SHEETS = {}
for _name, _reg, _size, _fill in (('cable_box', BOX, 64, '2'), ('data_socket_box', SBOX, 32, 'O')):
    SHEETS[_name], LAYOUT[_name] = pack(_reg, _size, _fill)


def main():
    for name, img in SHEETS.items():
        img.save(f'{OUT}/block/{name}.png')
    for name, r in (('data_socket', DATA_SOCKET), ('data_plug', DATA_PLUG)):
        sheet(r).save(f'{OUT}/block/{name}.png')


if __name__ == '__main__':
    main()
