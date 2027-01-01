#!/usr/bin/env python3
"""Erzeugt die Blockmodelle des Kabel-Pakets (Kabelbox, Datenstecker-Box; Kabel: make_cable_3d.py) passend zur
Blattaufteilung aus make_cable_textures.py. Aufruf: python3 tools/textures/make_cable_models.py
Außenmaße, Klemmen (y 13..16) und Kabelanschluss (5 x 4 px, Boden) entsprechen den Hitboxen im Java-Code.
"""
import json
import os
import make_cable_textures as T

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                    '../../src/main/resources/assets/pghv/models/block'))
SIDES = ('north', 'east', 'south', 'west')


def r4(v):
    v = round(v, 4)
    return int(v) if v == int(v) else v


class Model:
    def __init__(self, sheet, key):
        self.sheet, self.key, self.size = sheet, key, T.SHEETS[sheet].size[0]
        self.elements = []

    def uv(self, region, x=0, y=0, w=None, h=None, flip=False):
        rx, ry, rw, rh = T.LAYOUT[self.sheet][region]
        w = rw - x if w is None else w
        h = rh - y if h is None else h
        assert x >= 0 and y >= 0 and x + w <= rw + 1e-6 and y + h <= rh + 1e-6, (region, x, y, w, h)
        k = 16 / self.size
        u1, v1, u2, v2 = (rx + x) * k, (ry + y) * k, (rx + x + w) * k, (ry + y + h) * k
        if flip:
            u1, u2 = u2, u1
        return [r4(c) for c in (u1, v1, u2, v2)]

    def add(self, name, a, b, faces):
        """faces: {'north east': ('region', x, y, w, h, {'flip':, 'tint':, 'cull':, 'rot':})}"""
        out = {}
        for keys, spec in faces.items():
            spec = (spec,) if isinstance(spec, str) else tuple(spec)
            opt = spec[-1] if isinstance(spec[-1], dict) else {}
            args = [s for s in spec if not isinstance(s, dict)]
            for f in keys.split():
                face = {'uv': self.uv(*args, flip=opt.get('flip', False)), 'texture': '#' + self.key}
                if 'rot' in opt:
                    face['rotation'] = opt['rot']
                if 'cull' in opt:
                    face['cullface'] = opt['cull']
                if 'tint' in opt:
                    face['tintindex'] = opt['tint']
                out[f] = face
        e = {'name': name, 'from': [r4(c) for c in a], 'to': [r4(c) for c in b]}
        e['faces'] = out
        self.elements.append(e)


def write(path, head, elements):
    data = dict(head)
    data['elements'] = elements
    text = json.dumps(data, indent=2)
    with open(f'{OUT}/{path}.json', 'w', newline='\n') as f:
        f.write(text + '\n')


# ---------------------------------------------------------------------------------------------------------------
def octagon(m, name, half, y0, y1, side, top=None, down=None, step=0.02):
    """Achteckige Scheibe um (8, 8) aus drei Quadern. half = Halbmaße je Quader: (hx, hz).
    step: Höhenversatz je Quader, damit sich keine Flächen in derselben Ebene überlappen."""
    for n, (hx, hz) in enumerate(half):
        e = n * step
        w = T.LAYOUT[m.sheet][side][2]
        f = {'north south': (side, w / 2 - hx, 0, 2 * hx, None), 'east west': (side, w / 2 - hz, 0, 2 * hz, None)}
        for face, reg in (('up', top), ('down', down)):
            if reg:
                r = T.LAYOUT[m.sheet][reg][2]
                f[face] = (reg, r / 2 - hx, r / 2 - hz, 2 * hx, 2 * hz)
        m.add(f'{name}_{n}', (8 - hx, y0 - (e if down else 0), 8 - hz), (8 + hx, y1 + e, 8 + hz), f)


def cable_box():
    m = Model('cable_box', '0')
    # Grundplatte mit vier Sechskantschrauben, darauf der Fußring
    m.add('base', (1, 0, 1), (15, 1, 15), {'north east south west': 'base_side', 'up': 'base_top',
                                          'down': ('base_top', {'cull': 'down'})})
    for n, (x, z) in enumerate(((1.5, 1.5), (12.5, 1.5), (12.5, 12.5), (1.5, 12.5))):
        m.add(f'bolt{n}', (x, 1, z), (x + 2, 1.75, z + 2), {'north east south west': 'bolt_side', 'up': 'bolt_top'})
    octagon(m, 'foot', ((6, 4), (5, 5), (4, 6)), 1, 2, 'foot_side', 'foot_top')
    # Kupferkessel, darauf der Messingflansch mit Gusseisendeckel
    octagon(m, 'drum', ((6, 3), (4.5, 4.5), (3, 6)), 2.04, 8.96, 'drum', step=0)
    octagon(m, 'lid', ((7, 3), (5, 5), (3, 7)), 9, 10, 'lid_side', 'lid_top', 'lid_top')
    # drei Porzellan-Durchführungen: Strunk mit Messingring, drei Schirme, eingefärbte Aderkappe
    for i, cx in enumerate((3.5, 8, 12.5)):
        cz = 8
        m.add(f'terminal{i}_core', (cx - 1, 10, cz - 1), (cx + 1, 15, cz + 1), {'north east south west': 'core'})
        for k, (y, r) in enumerate(((10.4, 2), (11.8, 1.75), (13.2, 1.5))):
            m.add(f'terminal{i}_shed{k}', (cx - r, y, cz - r), (cx + r, y + 0.8, cz + r), {
                'north east south west': 'shed_side', 'up': 'shed_top', 'down': 'shed_top'})
        m.add(f'terminal{i}_cap', (cx - 1.5, 15, cz - 1.5), (cx + 1.5, 16, cz + 1.5), {
            'north east south west': ('cap_side', {'tint': i}), 'up': ('cap_top', {'tint': i, 'cull': 'up'}),
            'down': ('cap_top', {'tint': i})})
    # Stopfbuchse: Gusseisenring, Messing-Überwurfmutter mit echter Öffnung, Gummidichtung
    m.add('gland_ring_a', (3.5, 0, 1.25), (12.5, 4, 3.5), {'north': ('ring_front', 0, 2, 9, 4), 'up': 'ring_edge',
          'east west': ('ring_front', 0, 2, 2, 4)})
    m.add('gland_ring_b', (4.5, 0, 1.2), (11.5, 5.5, 2), {'north': ('ring_front', 1, 0, 7, 6), 'up': ('ring_edge', 1, 0, 7, 1),
          'east west': ('ring_front', 0, 1, 1, 5)})
    for n, x in (('left', 10.5), ('right', 4.5)):      # Achtkantmutter: Wangen, Schrägen, Oberteil
        c = 11.5 - x - 1
        m.add(f'gland_nut_{n}', (x, 1, 0), (x + 1, 3, 1.2), {'north': ('nut_front', c, 2, 1, 2), 'up': ('nut_top', c, 0, 1, 2),
              'down': ('nut_top', c, 1, 1, 1), 'east west': ('nut_side', 0, 1, 2, 2)})
    for n, x in (('left', 9.5), ('right', 5.5)):
        c = 11.5 - x - 1
        m.add(f'gland_bevel_{n}', (x, 0, 0.05), (x + 1, 4, 1.2), {'north': ('nut_front', c, 1, 1, 4), 'up': ('nut_top', c, 0, 1, 2),
              'east west': 'nut_side'})
    m.add('gland_nut_top', (6.5, 4, 0), (9.5, 5, 1.2), {'north': ('nut_front', 2, 0, 3, 1), 'up': ('nut_top', 2, 0, 3, 2),
          'east west': ('nut_side', 0, 0, 2, 1), 'down': ('nut_top', 2, 1, 3, 1)})
    m.add('gland_seal', (6.5, 0, 0.7), (9.5, 4, 1.2), {'north': ('nut_front', 2, 1, 3, 4)})
    # Emailschilder mit Blitz vorn und an den Seiten, Typenschild hinten
    edge = ('sign_side', 0, 0, 1, 5)
    m.add('sign_front', (6, 5.75, 1.6), (10, 8.75, 2), {'north': 'sign_front', 'east west': ('sign_front', 0, 0, 1, 3),
          'down': ('sign_front', 0, 2, 4, 1)})
    m.add('sign_east', (14, 3, 5.5), (14.4, 8, 10.5), {'east': 'sign_side', 'north south': edge, 'up down': edge})
    m.add('sign_west', (1.6, 3, 5.5), (2, 8, 10.5), {'west': 'sign_side', 'north south': edge, 'up down': edge})
    m.add('type_plate', (5, 3.5, 14), (11, 7.5, 14.4), {'south': 'plate', 'east west': ('plate', 0, 0, 1, 4),
          'up': ('plate', 0, 0, 6, 1), 'down': ('plate', 0, 3, 6, 1)})
    write('cable_box', {'parent': 'block/block', 'texture_size': [64, 64],
                        'textures': {'0': 'pghv:block/cable_box', 'particle': 'pghv:block/cable_box'}}, m.elements)


# ---------------------------------------------------------------------------------------------------------------
# Erdkabel: Achtkant aus zwei gekreuzten Quadern (breit 5 x 2, hoch 3 x 4). Die Textur ist an den Weltkoordinaten
# ausgerichtet (Texel = Koordinate + 0,5), damit die Armierung über alle Teile durchläuft.
# ---------------------------------------------------------------------------------------------------------------
def data_socket_box():
    path = f'{OUT}/data_socket_box.json'
    old = json.load(open(path))
    pins = [e for e in old['elements'] if e['name'].startswith('pin_')]   # Klemmen unverändert übernehmen
    m = Model('data_socket_box', 'box')
    # Wandplatte aus Gusseisen, schmaleres Messinggehäuse mit Schlitzen, runder Bakelitdeckel
    m.add('back_plate', (4, 1, 15), (12, 11, 16), {'north south': 'back', 'east west': 'back_side', 'up': ('back', 0, 0, 8, 1),
          'down': ('back', 0, 9, 8, 1)})
    m.add('housing', (5, 1, 11), (11, 10, 15), {'north': 'body_front', 'east west': 'body_side', 'down': ('body_side', 0, 4, 4, 4)})
    m.add('lid_a', (4, 5, 10), (12, 10, 11.5), {'north south': ('lid', 0, 0, 8, 5), 'down': 'lid_edge',
          'up': 'lid_edge', 'east west': ('lid', 0, 0, 1, 5)})
    m.add('lid_b', (5, 4, 10.02), (11, 5, 11), {'north south': ('lid', 1, 5, 6, 1), 'down': ('lid_edge', 1, 0, 6, 1),
          'east west': ('lid', 1, 5, 1, 1)})
    m.add('lid_c', (6, 3, 10.04), (10, 4, 11), {'north south': ('lid', 2, 6, 4, 1), 'down': ('lid_edge', 2, 0, 4, 1),
          'east west': ('lid', 2, 6, 1, 1)})
    # Typenschild unten
    m.add('type_plate', (5, 1, 10.6), (11, 3, 11), {'north': 'plate', 'up': 'plate_edge', 'down': 'plate_edge',
          'east west': ('plate', 0, 0, 1, 2)})
    # Klemmenblock aus Porzellan unter den drei Anschlüssen, davor +, - und Steuerzeichen als Relief
    m.add('terminal_block', (4, 10, 9.75), (12, 11.5, 15), {'north south': 'block_front', 'up': 'block_top',
          'down': 'block_top', 'east west': ('block_front', 0, 0, 5, 2)})
    for n, (c, x, y, w, h) in enumerate((('red', 5.1, 10.75, 1.2, .4), ('red', 5.1, 10.75, .4, 1.2),
                                         ('blue', 8, 10.75, 1.2, .4), ('yellow', 10.9, 10.75, .8, .8))):
        z = 9.5 + (.01 if n == 1 else 0)
        m.add(f'mark_{n}', (x - w / 2, y - h / 2, z), (x + w / 2, y + h / 2, 9.75), {'north east west up down': c})
    # runder Messing-Steckverbinder: Ring mit versenktem Bakelit-Einsatz und drei Kontakten
    def sock(x, y, w, h):
        return {'uv': [x, y, x + w, y + h], 'texture': '#socket'}
    def bar(name, a, b, **f):
        m.elements.append({'name': name, 'from': list(a), 'to': list(b), 'faces': f})
    bar('socket_ring_top', (6, 9, 9), (10, 10, 10), north=sock(1, 0, 4, 1), up=sock(1, 6, 4, 1), down=sock(1, 7, 4, 1),
        east=sock(8, 0, 1, 1), west=sock(8, 0, 1, 1))
    bar('socket_ring_bottom', (6, 4, 9), (10, 5, 10), north=sock(1, 5, 4, 1), up=sock(1, 6, 4, 1), down=sock(1, 7, 4, 1),
        east=sock(8, 5, 1, 1), west=sock(8, 5, 1, 1))
    bar('socket_ring_left', (10, 5, 9), (11, 9, 10), north=sock(0, 1, 1, 4), east=sock(7, 1, 1, 4), west=sock(8, 1, 1, 4),
        up=sock(0, 6, 1, 1), down=sock(0, 8, 1, 1))
    bar('socket_ring_right', (5, 5, 9), (6, 9, 10), north=sock(5, 1, 1, 4), west=sock(7, 1, 1, 4), east=sock(8, 1, 1, 4),
        up=sock(5, 6, 1, 1), down=sock(5, 8, 1, 1))
    bar('socket_insert', (6, 5, 9.5), (10, 9, 10), north=sock(1, 1, 4, 4))
    write('data_socket_box', {k: v for k, v in old.items() if k != 'elements'}, m.elements + pins)


if __name__ == '__main__':
    cable_box()
    data_socket_box()
