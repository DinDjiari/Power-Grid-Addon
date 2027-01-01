#!/usr/bin/env python3
"""Texturen der Trafo-Kühllüfter und des HV-Voltmeters (eigene Pixel-Art, Stil „Kraftwerk 1920“).

Jede Fläche ist eine Zeichenkarte (1 Zeichen = 1 Texel = 1 Modellpixel). Die Karten werden in feste
Atlas-Blätter gepackt; make_fan_models.py liest die Lage der Flächen aus REGIONS und baut die Modelle dazu.
Aufruf: python3 tools/textures/make_fan_textures.py   (schreibt textures/block/fan_*.png und hv_voltmeter.png)
"""
import os
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                   'src/main/resources/assets/pghv/textures/block')

PAL = {
    # Gusseisen
    '0': '23272a', '1': '2f3437', '2': '3d4346', '3': '4d5457', '4': '626b6e', '5': '7c8688',
    # Andesit, Blech
    'a': '505351', 'b': '60635f', 'c': '707570', 'd': '828784', 'e': '8f9691', 'f': '9aa49d', 'z': 'bac6be',
    # Messing
    'q': '592424', 'r': '724731', 's': '9e6947', 't': 'cea05a', 'u': 'e4b763', 'v': 'f7cb6c', 'w': 'ffeb8c',
    'x': '301e0e', 'y': '53381a',
    # Kupfer
    'g': '5e2f22', 'h': '7d4231', 'i': 'a75a40', 'j': 'c16c4f', 'k': 'd17859', 'l': 'e8a07e',
    # Bakelit
    'A': '1a1210', 'B': '2b1d19', 'C': '3a2822', 'D': '4b352c', 'E': '62483b', 'F': '7d6050',
    # Porzellan
    'P': '5d5548', 'Q': '968c79', 'R': 'bdb39e', 'S': 'd9d0bd', 'T': 'efe8d8',
    # Email: Rot, Gelb, Blau, Grün
    'm': '7d1f1b', 'n': 'b5342b', 'o': 'd65a44', 'M': 'a87a1c', 'N': 'e0b02e', 'O': 'f2cf5b',
    'J': '274a7c', 'K': '3f6fae', 'G': '2f6332', 'H': '4f9a4c',
}

# ---------------------------------------------------------------------------------------------- Andesit-Lüfter
ANDESITE = {
    # Eckblock aus Gusseisen
    'corner_f': ['444443', '433321', '433221', '432221', '432211', '321110'],
    'corner_s': ['544443', '433332', '322221', '322221', '211110'],
    # Eckwinkel aus Andesit, Niete am Ende
    'arm_h': ['ffffee', 'dcccbc'],
    'arm_v': ['fd', 'fc', 'ec', 'cb'],
    'arm_s': ['edcb', 'cbba'],
    'screw': ['wvu', 'xxx', 'tts'],
    'screw_s': ['uts', 'srr'],
    # Rahmenschiene mit Nieten
    'bar_h': ['feeeeeeeee', 'dddfddddfd', 'bbbabbbbab'],
    'bar_v': ['fdb', 'edb', 'edb', 'efa', 'edb', 'edb', 'edb', 'edb', 'efa', 'edb'],
    'bar_s': ['eeeeeeeeee', 'cccccccccc', 'bbbbbbbbbb'],
    # Luftring: Stirnseite hell/mittel/dunkel, Rohrinnenseite, außen
    'ring_l': ['555555', '343333'],
    'ring_m': ['444444', '323332'],
    'ring_d': ['333333', '434444'],
    'tube': ['33333', '22222', '11111', '00000'],
    'ring_o': ['444444', '333333', '222222', '111111'],
    # Gusseisernes Sterngitter
    'spoke_l': ['5555555555', '3333333333'],
    'spoke_d': ['4444444444', '2222222222'],
    'spoke_s': ['3333333333'],
    'hubr_l': ['5555', '3332'],
    'hubr_d': ['3333', '4454'],
    'hubr_s': ['2222'],
    # Motor und Streben auf der Rückseite
    'motor_b': ['.344443.', '35555443', '45311344', '45100144', '44100133', '44311333', '34444332', '.333322.'],
    'motor_s': ['44444444', '22222222'],
    'strut': ['4444444444', '2222222222'],
    'strut_s': ['3333333333'],
    # Klemmenplatte aus Bakelit mit Plus/Minus-Marken (Plus links, Minus rechts)
    'term_f': ['FEEnEEEEKEE', 'EDDDDDDDDDC', 'EDDDDDDDDCB', 'EDDDDDDDDCB', 'DCCCCCCCCBA'],
    'term_s': ['EEEEEEEEEED', 'CCCCCCCCCCB'],
    'corner_b': ['544444', '433331', '43uv31', '43qs31', '433331', '211110'],
    'pin_i': ['lkj', 'kkj', 'jji'],
    'pin_s': ['5k', '3i'],
}

ANDESITE_ROTOR = {
    'lead': ['zzzzzzzzf'],
    'body': ['fffffffff', 'eeeeeeeee', 'ddddddddd'],
    'body2': ['bbbbbbbbb', 'bbbbbbbbb', 'aaaaaaaaa'],
    'trail': ['cccccccbb', 'bbbbbbbba'],
    'edge': ['bbbbbbbbb'],
    'tip': ['edcb'],
    'hub_f': ['.ffffff.', 'feeeeedc', 'feddddcb', 'feddddcb', 'feddddcb', 'feddddcb', 'edcccbba', '.cbbbba.'],
    'hub_s': ['ddd', 'ccc', 'bbb'],
    'cap_f': ['.lkk.', 'lkkji', 'kkkji', 'kjjih', '.iih.'],
    'cap_s': ['kj', 'ih'],
    'nut': ['uq', 'qs'],
    'nut_s': ['ts'],
}

# ---------------------------------------------------------------------------------------------- Messing-Lüfter
BRASS = {
    'block_f': ['qsssss', 'swvvvu', 'svyyyt', 'svyxxt', 'svyxxt', 'rutttt'],
    'block_s': ['svvvvs', 'syyyyr', 'sxxxxr', 'sxxxxr', 'rrrrrr'],
    'col_f': ['svt', 'svt', 'svt', 'svt', 'svt', 'qwq', 'svt', 'svt', 'svt', 'svt', 'svt', 'svt'],
    'col_s': ['vvvvvvvvvvvv', 'yyyyyyyyyyyy', 'xxxxxxxxxxxx', 'ssssssssssss'],
    'bar_f': ['ssssssssssss', 'wvvvvvvvvvvu', 'tttttttttttt'],
    'bar_d': ['uvvvvvvvvvvv', 'tttttttttttt', 'rrrrrrrrrrrr'],
    'cham_f': ['ssssssssssss', 'wvvvvvvvvvvu', 'tttttttttttt'],
    'joint': ['qssq', 'svtr', 'strr', 'qrrq'],
    'joint_s': ['srrq', 'rqqq'],
    # Einlaufdüse, drei Stufen
    'ring_l': ['uwwwww', 'vvvvvv', 'ssssss'],
    'ring_m': ['tvvvvv', 'uuuuuu', 'rrrrrr'],
    'ring_d': ['tttttt', 'tttttt', 'ssssss'],
    'tube': ['ttttt', 'sssss', 'rrrrr', 'yyyyy'],
    'ring_o': ['uuuuuu', 'tttttt', 'ssssss', 'rrrrrr'],
    # Drahtkorb
    'wire_l': ['vvvvvv'],
    'wire_d': ['tttttt'],
    'wire_s': ['ssssss'],
    'strut': ['vvvvvvvvvv', 'ssssssssss'],
    'strut_s': ['rrrrrrrrrr'],
    'motor_b': ['.rssssr.', 'rvvvvutr', 'sv1221ts', 'sv2012ts', 'su2102ts', 'su1221ss', 'rttttssr', '.rrrrrr.'],
    'motor_s': ['tttttttt', 'rrrrrrrr'],
    # Klemmenplatte
    'term_f': ['FEEnEEEEKEE', 'EDDDDDDDDDC', 'EDDDDDDDDCB', 'EDDDDDDDDCB', 'DCCCCCCCCBA'],
    'term_s': ['EEEEEEEEEED', 'CCCCCCCCCCB'],
    # Grundplatte hinter der Datenbuchse
    'sock_f': ['qssssssq', 'svvvvvus', 'svBBBBts', 'suBNKBts', 'suBBBBts', 'suBnBBts', 'sutttttr', 'qrrrrrrq'],
    'sock_s': ['vvuvvvuv'],
    # Reglerskala im Scheitel, Typenschild unten
    'gauge_f': ['.qssssq.', 'qvTTTTtq', 'sTPTTnos', 'sTTPTTnr', 'sSSSPSSr', 'qrrrrrrq'],
    'gauge_s': ['vvuvvvuv'],
    'plate_f': ['qsssssssq', 'svyvyyvyr', 'qrrrrrrrq'],
    'plate_s': ['vuvvvuvvuv'],
    'screw': ['wvu', 'xxx', 'tts'],
    'screw_s': ['uts', 'srr'],
    'block_g': ['qsssss', 'swvvvu', 'svuuut', 'svuuut', 'svuuut', 'rutttt'],
    'pin_i': ['lkj', 'kkj', 'jji'],
    'pin_s': ['5k', '3i'],
}

BRASS_ROTOR = {
    'lead': ['lllllllkk'],
    'body': ['kkkkkkkkj', 'jjjjjjjji'],
    'trail': ['hhhhhhhhh'],
    'edge': ['iiiiiiiii'],
    'tip': ['kjih'],
    'hub_f': ['.EEEEEE.', 'EDDDDDDB', 'EDCCCCCB', 'EDCCCCCB', 'EDCCCCCB', 'EDCCCCCB', 'DCBBBBBA', '.BBBBBB.'],
    'hub_s': ['EEE', 'CCC', 'BBB'],
    'cap_f': ['.wvv.', 'wwvvt', 'vvvut', 'vuuts', '.tts.'],
    'cap_s': ['ut', 'sr'],
    'nut': ['lk', 'kh'],
    'nut_s': ['ih'],
}

# ---------------------------------------------------------------------------------------------- HV-Voltmeter
VOLTMETER = {
    # Zifferblatt: Zeigerdrehpunkt unten rechts, Nullstellung links, Vollausschlag oben
    'dial': ['SSSSSSSSSS',
             'SSSSSnonSS',
             'SSSSQTTTTS',
             'SSSBTTTTTS',
             'SSQTTNTTTS',
             'SBTTNMTTTS',
             'SQTTMTTTTS',
             'SBTTTTTTTS',
             'SSTTTTTTSS',
             'RSSSSSSSSR'],
    'bez_l': ['swwws', 'uuttu'],
    'bez_m': ['svvvs', 'ttstt'],
    'bez_d': ['rttsr', 'vuuvu'],
    'bez_o': ['vvuvv', 'ttstt', 'rrqrr'],
    'bez_i': ['rrrrr'],
    'pivot': ['ts', 'sr'],
    'pivot_s': ['sr'],
    # Bakelittrommel: Länge 11, Breite 4, Messingbänder
    'drum_a': ['EEtEEEEEtEE', 'EDtDDDDDtDD', 'EDtDDDDDtDD', 'DCsCCCCCsCC'],
    'drum_b': ['DDtDDDDDtDD', 'DCsCCCCCsCC', 'DCsCCCCCsCC', 'CBsBBBBBsBB'],
    'drum_c': ['CCsCCCCCsCC', 'CBrBBBBBrBB', 'CBrBBBBBrBB', 'BArAAAAArAA'],
    'drum_e': ['BBBBBBBBBB'] * 10,
    # Sockel
    'base_f': ['55455455545544', '32223222322231'],
    'base_t': ['55555555555555', '54444444444443', '54333333333343', '54333333333343', '54333333333343', '54333333333343',
               '54333333333343', '54333333333343', '54333333333343', '54333333333343', '54333333333343', '54333333333343',
               '54444444444433', '43333333333332'],
    'foot_t': ['555', '543', '543', '543', '543', '333'],
    'foot_f': ['555', '321'],
    'foot_s': ['545545', '322221'],
    'saddle_f': ['4444444', '3322233', '2211122'],
    'saddle_s': ['4444444444', '3323323323', '2112112112'],
    'screw': ['wvu', 'xxx', 'tts'],
    'screw_s': ['uts'],
    # Porzellanstützer
    'core': ['SRQ'] * 11,
    'shed_t': ['TTS', 'TSR', 'SRQ'],
    'shed_s': ['TSR'],
    'shed_d': ['QQP', 'QPP', 'PPP'],
    # Anschlussklemme
    'clamp_t': ['vu', 'ut', 'ut', 'ts'],
    'clamp_s': ['vuut'],
    'stud': ['kj', 'kj', 'ji'],
    'stud_s': ['lkj', 'jih'],
    # Bereichsschild mit Blitz
    'plate': ['qssssq', 'sNNONs', 'sNNANs', 'sOAANr', 'sNANNr', 'qrrrrq'],
    'plate_s': ['vuvvuv'],
    'needle': ['11111'],
    'needle_s': ['1'],
}

SHEETS = {
    'fan_andesite': (ANDESITE, 64, 'c'),
    'fan_andesite_rotor': (ANDESITE_ROTOR, 32, 'c'),
    'fan_brass': (BRASS, 64, 's'),
    'fan_brass_rotor': (BRASS_ROTOR, 32, 'i'),
    'hv_voltmeter': (VOLTMETER, 64, 'C'),
}


def pack(maps, size):
    """Regalpackung in fester Reihenfolge (hoch zuerst): Name -> (x, y, w, h)."""
    pos, x, y, row = {}, 0, 0, 0
    for name in sorted(maps, key=lambda n: (-len(maps[n]), -len(maps[n][0]), n)):
        h, w = len(maps[name]), len(maps[name][0])
        assert all(len(r) == w for r in maps[name]), f'{name}: ungleiche Zeilenlänge'
        if x + w > size:
            x, y, row = 0, y + row, 0
        assert y + h <= size, f'Blatt voll bei {name}'
        pos[name] = (x, y, w, h)
        x, row = x + w, max(row, h)
    return pos


REGIONS = {sheet: pack(maps, size) for sheet, (maps, size, _) in SHEETS.items()}


def rgb(c):
    p = PAL[c]
    return tuple(int(p[i:i + 2], 16) for i in (0, 2, 4))


def draw(sheet):
    maps, size, fill = SHEETS[sheet]
    # Unbenutzte Texel in Grundfarbe: kein Farbsaum in den Mipmaps.
    im = Image.new('RGBA', (size, size), rgb(fill) + (255,))
    for name, (x, y, w, h) in REGIONS[sheet].items():
        for j, line in enumerate(maps[name]):
            for i, c in enumerate(line):
                # '.' = nie sichtbare Ecke, Nachbarfarbe statt Loch (das Voltmeter wird ohne Alpha gezeichnet)
                im.putpixel((x + i, y + j), rgb(fill if c == '.' else c) + (255,))
    return im


if __name__ == '__main__':
    for s in SHEETS:
        draw(s).save(os.path.join(OUT, s + '.png'))
        print(s, SHEETS[s][1], max(y + h for x, y, w, h in REGIONS[s].values()), 'Zeilen belegt')
