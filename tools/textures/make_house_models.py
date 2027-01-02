#!/usr/bin/env python3
"""Baut die Modell-JSONs der Wandgeräte und der Hausinstallation aus Werkstoff-Kästen.

uv-Werte kommen aus den Teilenamen von make_house_textures.py (1 Texel = 1 Modellpixel).
Aufruf: python3 tools/textures/make_house_models.py
"""
import json
import math
import os
import make_house_textures as T

ASSETS = os.path.join(T.OUT, '..', '..')
MATS = {'brass': 6, 'porc': 6, 'iron': 6, 'bak': 6, 'copper': 5, 'red': 3, 'blue': 3, 'green': 3, 'yellow': 3}
N = {'n': 'north', 's': 'south', 'e': 'east', 'w': 'west', 'u': 'up', 'd': 'down'}


def r4(v):
    v = round(v, 4)
    return int(v) if v == int(v) else v


class Model:
    def __init__(self, particle, textures=None, parent='block/block', render='minecraft:cutout'):
        self.particle, self.el, self.extra = particle, [], textures or {}
        self.parent, self.render, self.used, self.display = parent, render, {}, None

    def key(self, sheet):
        if sheet not in self.used:
            self.used[sheet] = sheet.split('_')[0][0] + sheet.split('_')[-1]
        return '#' + self.used[sheet]

    def face(self, f, a, b, spec):
        """spec: 'werkstoff:zeile[:start]' oder (teil, u, v[, drehung[, breite, höhe]])"""
        dx, dy, dz = (b[i] - a[i] for i in range(3))
        w, h = {'n': (dx, dy), 's': (dx, dy), 'e': (dz, dy), 'w': (dz, dy), 'u': (dx, dz), 'd': (dx, dz)}[f]
        rot, flip = 0, False
        if isinstance(spec, str):
            p = spec.split(':')
            part, row, u0 = p[0], int(p[1]), float(p[2]) if len(p) > 2 else 0
            _, _, _, pw, ph = T.PARTS[part]
            if f in 'ew':                      # Zeile 'row' liegt an der Vorderkante
                rot = 90 if f == 'e' else 270
            elif h > w and f in 'ns':
                rot = 90
            elif h > w and f in 'ud' and w <= 1:
                rot = 90
            if f == 'd':
                flip = True
            u, v, fw, fh = u0, row, (h if rot else w), (w if rot else h)
            fh, fw = min(fh, ph - v), min(fw, pw - u)
        else:
            part, u, v = spec[:3]
            rot = spec[3] if len(spec) > 3 else 0
            fw, fh = (h, w) if rot in (90, 270) else (w, h)
            if len(spec) > 5:
                fw, fh = spec[4], spec[5]
        sheet, px, py, pw, ph = T.PARTS[part]
        assert u >= -1e-6 and v >= -1e-6 and u + fw <= pw + 1e-6 and v + fh <= ph + 1e-6, (part, u, v, fw, fh, pw, ph)
        sw, sh, _ = T.SHEETS[sheet]
        uv = [(px + u) * 16 / sw, (py + v) * 16 / sh, (px + u + fw) * 16 / sw, (py + v + fh) * 16 / sh]
        if flip:
            uv[1], uv[3] = uv[3], uv[1]
        out = {'uv': [r4(x) for x in uv], 'texture': self.key(sheet)}
        if rot:
            out['rotation'] = rot
        return out

    def box(self, name, a, b, mat=None, skip='', rot=None, glow=False, shade=True, **faces):
        """mat 'werkstoff:zeile' = Vorderseite; Seiten eine Stufe dunkler. faces n=..., u=... überschreiben."""
        a, b = list(a), list(b)
        e = {'name': name, 'from': [r4(x) for x in a], 'to': [r4(x) for x in b]}
        if rot:
            ax, ang, org = rot
            e['rotation'] = {'angle': ang, 'axis': ax, 'origin': [r4(x) for x in org]}
        if not shade:
            e['shade'] = False
        if glow:
            e['neoforge_data'] = {'block_light': 15, 'sky_light': 15}
        e['faces'] = {}
        for f in 'nsewud':
            if f in skip and f not in faces:
                continue
            spec = faces.get(f)
            if spec is None:
                if mat is None:
                    continue
                m, row = mat.split(':')[:2]
                k = {'n': 0, 's': 1, 'e': 1, 'w': 1, 'u': 0, 'd': 2}[f]
                spec = f'{m}:{min(int(row) + k, MATS[m] - 1)}'
            e['faces'][N[f]] = self.face(f, a, b, spec)
        self.el.append(e)
        return e

    def ring(self, name, cx, cy, r, t, z1, z2, mat, inner=3, skip='s', dark=0):
        """Achteck-Ring: 4 gerade und 4 um 45 Grad gedrehte Leisten, Licht von oben links.
        Vorderseiten aus ring_<mat>, eine Zeile je Lage; Seitenflächen aus dem Werkstoff."""
        L = r * math.tan(math.radians(22.5))
        org = (cx, cy, 8)
        dz = 0.02           # gedrehte Leisten minimal zurück: keine deckungsgleichen Flächen
        part = 'ring_' + mat
        out = {0: 1, 1: 1, 2: 2, 3: 3, 4: 4, 5: 4, 6: 3, 7: 2}     # Zeile der Außenseite je Lage
        u0 = (5 - min(5, 2 * L)) / 2

        def put(nm, lage, where, ang):
            z = z1 + (dz if ang else 0)
            o, i = f'{mat}:{out[lage]}', f'{mat}:{min(inner, MATS[mat] - 1)}'
            w = min(2 * L, 5)
            if where in 'ou':
                top = where == 'o'
                y1, y2 = (cy + r - t, cy + r) if top else (cy - r, cy - r + t)
                a, b = (cx - L, y1, z), (cx + L, y2, z2)
                f = {'n': (part, u0, lage, 0, w, 1), 'u': o if top else i, 'd': i if top else o}
                sk = 'ew' + skip
            else:
                left = where == 'l'
                x1, x2 = (cx + r - t, cx + r) if left else (cx - r, cx - r + t)
                a, b = (x1, cy - L, z), (x2, cy + L, z2)
                f = {'n': (part, u0, lage, 90, w, 1), 'e': o if left else i, 'w': i if left else o}
                sk = 'ud' + skip
            self.box(f'{name}_{nm}', a, b, skip=sk, rot=('z', ang, org) if ang else None, **f)
        put('o', 0, 'o', 0)
        put('ol', 1, 'o', -45)
        put('l', 2, 'l', 0)
        put('ul', 3, 'u', 45)
        put('u', 4, 'u', 0)
        put('ur', 5, 'u', -45)
        put('r', 6, 'r', 0)
        put('or', 7, 'o', 45)

    def screw(self, name, cx, cy, z, d=0.9, mat='brass', depth=0.25, ang=45, slot=True):
        """Schlitzschraube: gedrehter Kopf mit dunklem Schlitz."""
        h = d / 2
        self.box(name, (cx - h, cy - h, z - depth), (cx + h, cy + h, z), f'{mat}:1', skip='s', rot=('z', ang, (cx, cy, z)))
        if slot:
            s = 0.14
            self.box(name + '_schlitz', (cx - h, cy - s, z - depth - 0.03), (cx + h, cy + s, z - depth), skip='seud w'.replace(' ', ''),
                     rot=('z', ang, (cx, cy, z)), n='brass:5')

    def pins(self, source):
        """Anschlusspins unverändert aus dem bisherigen Modell übernehmen."""
        for e in source:
            self.el.append(e)
        self.used_pin = True

    def dump(self, path):
        tex = {k: f'pghv:block/{s}' for s, k in self.used.items()}
        tex.update(self.extra)
        tex['particle'] = f'pghv:block/{self.particle}'
        j = {'credit': 'pghv - DinDjiari', 'parent': self.parent}
        if self.render:
            j['render_type'] = self.render
        j['textures'] = tex
        if self.display:
            j['display'] = self.display
        j['elements'] = self.el
        write(path, j)
        print(f'{path}: {len(self.el)} Elemente')


def write(path, j):
    f = os.path.join(ASSETS, 'models', path + '.json')
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(compact(j) + '\n')


def compact(j):
    """JSON mit Einrückung, aber uv/from/to/faces kompakt in einer Zeile."""
    import re
    s = json.dumps(j, indent=2, ensure_ascii=False)
    s = re.sub(r'\[\s+([^\[\]{}]*?)\s+\]', lambda m: '[' + re.sub(r'\s+', ' ', m.group(1)) + ']', s)
    return re.sub(r'\{\s+("uv"[^{}]*?)\s+\}', lambda m: '{' + re.sub(r'\s+', ' ', m.group(1)) + '}', s)


def old_pins(path):
    """Pins aus dem vorhandenen Modell lesen (auch nach erneutem Lauf unverändert)."""
    with open(os.path.join(ASSETS, 'models', path + '.json'), encoding='utf-8') as fh:
        return [e for e in json.load(fh)['elements'] if str(e.get('name', '')).startswith('pin_')]


PIN_TEX = {'1': 'powergrid:block/wire_connector'}


def rosette(m, floor, ear='bak'):
    """Gemeinsamer Unterbau: achteckiger Messingring auf Bakelitplatte mit vier Schraubohren."""
    p = 3.25
    m.box('platte', (p, p, 15.5), (16 - p, 16 - p, 16), f'{ear}:3', n=('bak_platte', .25, .25), s=('bak_platte', .25, .25))
    for i, (x, y) in enumerate([(p, p), (16 - p - 1.75, p), (p, 16 - p - 1.75), (16 - p - 1.75, 16 - p - 1.75)]):
        m.box(f'ohr_{i}', (x, y, 14.75), (x + 1.75, y + 1.75, 15.5), f'{ear}:1', skip='s', n=(f'ear_{ear}', 0, 0))
    for i, (x, y) in enumerate([(4, 4), (12, 4), (4, 12), (12, 12)]):
        m.screw(f'schraube_{i}', x, y, 14.75)
    m.ring('messingring', 8, 8, 5, 1, 14, 15.5, 'brass')
    m.box('boden', (4, 4, 15.4), (12, 12, 15.5), skip='sewud', n=(floor, 0, 0))


def wall_switch(on):
    m = Model('wall_switch')
    rosette(m, 'sw_floor_on' if on else 'sw_floor_off')
    rot = ('x', 22.5 if on else -22.5, (8, 8, 14))
    m.box('wippe_hals', (7, 7, 12.5), (9, 9, 15), 'brass:2', skip='s', rot=rot)
    m.box('wippe_knebel', (6, 6.25, 12.05), (10, 9.75, 13.25), 'porc:1', rot=rot, n=('knob', 0, .25))
    m.box('wippe_kappe', (6.75, 7, 11.65), (9.25, 9, 12.05), 'porc:0', skip='s', rot=rot)
    m.dump('block/wall_switch_' + ('on' if on else 'off'))


def wall_button(on):
    m = Model('wall_switch')
    rosette(m, 'bt_floor')
    d = 0.5 if on else 0
    lamp = 'lampon' if on else 'lampoff'
    m.ring('knopf', 8, 8, 3, 1, 13 + d, 15, 'brass')
    m.box('knopf_mitte', (6, 6, 13.2 + d), (10, 10, 13.6 + d), 'brass:2', skip='sewud', n=('bt_core', 0, 0))
    m.box('glimmlampe', (7, 7, 12.7 + d), (9, 9, 13.2 + d), skip='s', glow=on, shade=not on,
          n=(lamp, 0, 0), u=(lamp, 0, 0, 0, 2, .5), d=(lamp, 0, 1, 0, 2, .5), e=(lamp, 0, 0, 0, .5, 2), w=(lamp, 1, 0, 0, .5, 2))
    m.dump('block/wall_button_' + ('on' if on else 'off'))


def outlet_eu():
    m = Model('outlet_eu')
    rosette(m, 'eu_floor')
    m.ring('porzellantopf', 8, 8, 4, 1, 13.5, 15.4, 'porc')
    for nm, y in (('oben', 10.1), ('unten', 4.9)):
        m.box('schutzkontakt_' + nm, (7.25, y, 13.9), (8.75, y + 1, 15.4), 'brass:1', skip='s')
    for nm, x in (('l', 6.6), ('r', 9.4)):
        m.box('loch_' + nm, (x - .5, 7.4, 15.3), (x + .5, 8.6, 15.4), skip='sewud', n='bak:5')
    m.screw('mittelschraube', 8, 8, 15.4, d=.8, depth=.2)
    m.dump('block/outlet_eu')


def outlet_us():
    """Einzelsteckdose, hochkant: Messingschild mit abgesetzten Ecken auf Bakelitplatte, in der Mitte ein
    Porzellaneinsatz mit geraden Seiten. Der Stecker sitzt in der Blockmitte (x/y 6..10) in der Vertiefung."""
    m = Model('outlet_us')
    m.box('platte', (4, 2, 15.5), (12, 14, 16), 'bak:2', n=('bak_gross', 0, 0), s=('bak_gross', 0, 0))
    t = 'us_schild'
    m.box('schild_o', (4.5, 11, 14.5), (11.5, 12.75, 15.5), 'brass:1', skip='sd', n=(t, 0, .75))
    m.box('schild_oo', (5.5, 12.75, 14.5), (10.5, 13.5, 15.5), 'brass:1', skip='sd', n=(t, 1, 0))
    m.box('schild_u', (4.5, 3.25, 14.5), (11.5, 5, 15.5), 'brass:3', skip='su', n=(t, 0, 8.5))
    m.box('schild_uu', (5.5, 2.5, 14.5), (10.5, 3.25, 15.5), 'brass:3', skip='su', n=(t, 1, 10.25))
    m.box('schild_l', (11, 5, 14.5), (11.5, 11, 15.5), 'brass:1', skip='sudw', n=(t, 0, 2.5))
    m.box('schild_r', (4.5, 5, 14.5), (5, 11, 15.5), 'brass:3', skip='sude', n=(t, 6.5, 2.5))
    # Porzellaneinsatz 6,5 x 7,5 mit gebrochenen Ecken
    x1, x2, y1, y2, c, w, z1, z2 = 4.75, 11.25, 4.25, 11.75, 1.25, .75, 13.5, 15.4
    R, i = 'ring_porc', 'porc:3'
    m.box('einsatz_o', (x1 + c, y2 - w, z1), (x2 - c, y2, z2), skip='sew', n=(R, .5, 0), u='porc:1', d=i)
    m.box('einsatz_u', (x1 + c, y1, z1), (x2 - c, y1 + w, z2), skip='sew', n=(R, .5, 4), u=i, d='porc:4')
    m.box('einsatz_l', (x2 - w, y1 + c, z1), (x2, y2 - c, z2), skip='sud', n=(R, 0, 2, 90), e='porc:2', w=i)
    m.box('einsatz_r', (x1, y1 + c, z1), (x1 + w, y2 - c, z2), skip='sud', n=(R, 0, 6, 90), w='porc:3', e=i)
    h = c / math.sqrt(2)
    for nm, px, py, top, ang, lage, out in (('ol', x2 - c / 2, y2 - c / 2, True, -45, 1, 1), ('or', x1 + c / 2, y2 - c / 2, True, 45, 7, 2),
                                            ('ul', x2 - c / 2, y1 + c / 2, False, 45, 3, 3), ('ur', x1 + c / 2, y1 + c / 2, False, -45, 5, 4)):
        a, b = ((px - h, py - w, z1 + .02), (px + h, py, z2)) if top else ((px - h, py, z1 + .02), (px + h, py + w, z2))
        o = f'porc:{out}'
        m.box('einsatz_' + nm, a, b, skip='sew', rot=('z', ang, (px, py, 8)), n=(R, 1.5, lage), u=o if top else i, d=i if top else o)
    m.box('boden', (5.25, 4.75, 15.4), (10.75, 11.25, 15.5), skip='sewud', n=('us_floor', .25, .25))
    for nm, x, lo in (('l', 9.4, 7.5), ('r', 6.6, 7.9)):
        m.box(f'schlitz_{nm}', (x - .4, lo, 15.3), (x + .4, 9.9, 15.4), skip='sewud', n='bak:5')
    m.box('erdloch', (7.4, 5.7, 15.3), (8.6, 6.8, 15.4), skip='sewud', n='bak:5')
    for nm, y in (('o', 12.55), ('u', 3.45)):
        m.screw('schraube_' + nm, 8, y, 14.5, d=1.1, depth=.3)
    m.dump('block/outlet_us')


def wall_box():
    pins = old_pins('block/wall_box')
    m = Model('wall_box', dict(PIN_TEX))
    p = 2.25
    m.box('platte', (p, p, 15), (16 - p, 16 - p, 16), 'iron:3', n=('wb_floor', .25, .25), s=('wb_floor', .25, .25))
    for i, (x, y) in enumerate([(p, p), (16 - p - 2, p), (p, 16 - p - 2), (16 - p - 2, 16 - p - 2)]):
        m.box(f'ohr_{i}', (x, y, 14.25), (x + 2, y + 2, 15), 'iron:1', skip='s', n=('ear_iron', 0, 0))
    for i, (x, y) in enumerate([(3.1, 3.1), (12.9, 3.1), (3.1, 12.9), (12.9, 12.9)]):
        m.screw(f'schraube_{i}', x, y, 14.25, d=1.25)
    m.ring('deckelring', 8, 8, 6, .75, 13.75, 15, 'brass')
    for nm, x in (('l', 5.5), ('n', 10.5)):
        m.box(f'porzellan_{nm}_o', (x - 1.5, 9.5, 13.5), (x + 1.5, 10.5, 15), 'porc:1', skip='sd', n=('wb_collar', 1, 0))
        m.box(f'porzellan_{nm}_m', (x - 2.5, 6.5, 13.5), (x + 2.5, 9.5, 15), 'porc:1', skip='s', n=('wb_collar', 0, 1))
        m.box(f'porzellan_{nm}_u', (x - 1.5, 5.5, 13.5), (x + 1.5, 6.5, 15), 'porc:2', skip='su', n=('wb_collar', 1, 4))
        m.box(f'kennung_{nm}', (x - .9, 11, 14.5), (x + .9, 12, 15), ('red' if nm == 'l' else 'blue') + ':1', skip='s')
    m.pins(pins)
    m.dump('block/wall_box')


# ------------------------------------------------------------------ Hausanschlusskasten
def hak_shell(m):
    """Dach, Rippen und Bodenplatte: bei offenem und geschlossenem Kasten gleich."""
    m.box('dach', (2, 14, 10.75), (14, 14.6, 16), 'iron:0', u=('hak_dach', 0, 0), d=('hak_dach', 0, .75))
    m.box('dachkappe', (2.75, 14.6, 11.75), (13.25, 15, 16), 'iron:0', skip='d', u=('hak_dach', 0, 1))
    m.box('bodenplatte', (2.25, 3, 11.25), (13.75, 3.5, 16), 'brass:2', d=('hak_boden', .25, .25))
    for i, y in enumerate((5, 7.5, 10)):
        m.box(f'rippe_l{i}', (13.5, y, 12.25), (14, y + 1.25, 15.5), 'iron:1', skip='sw')
        m.box(f'rippe_r{i}', (2, y, 12.25), (2.5, y + 1.25, 15.5), 'iron:1', skip='se')


SEITE = ('hak_seite', 0, .25)


def hak_closed():
    pins = old_pins('block/hak_closed')
    m = Model('house_connection_box', dict(PIN_TEX))
    m.box('kasten', (2.5, 3.5, 11.75), (13.5, 14, 16), 'iron:2', skip='ud', e=SEITE, w=SEITE, n=('bf_gehaeuse', 2.5, 2.5), s=('bf_gehaeuse', 2.5, 2.5))
    hak_shell(m)
    m.box('tuerfeld', (4, 4.75, 11.25), (12, 13, 11.75), skip='sewud', n=('hak_feld', 0, .5))
    m.box('rahmen_o', (3, 12.75, 10.75), (13, 13.75, 11.75), 'iron:0', skip='s')
    m.box('rahmen_u', (3, 4, 10.75), (13, 5, 11.75), 'iron:2', skip='s')
    m.box('rahmen_l', (12, 5, 10.75), (13, 12.75, 11.75), 'iron:0', skip='sud')
    m.box('rahmen_r', (3, 5, 10.75), (4, 12.75, 11.75), 'iron:2', skip='sud')
    for i, (x, y) in enumerate(((2.9, 12.35), (11.6, 12.35), (2.9, 3.9), (11.6, 3.9))):
        m.box(f'eckbeschlag_{i}', (x, y, 10.6), (x + 1.5, y + 1.5, 10.8), 'brass:' + ('1' if y > 8 else '2'), skip='s')
    m.box('schild', (5, 4.9, 10.85), (11, 12.9, 11.25), 'yellow:1', skip='s', n=('hak_schild', 0, 0))
    for i, y in enumerate((5.6, 10.15)):
        m.box(f'scharnier_{i}', (2.25, y, 10.5), (3.5, y + 1.75, 11.9), 'brass:2', skip='s')
    m.box('riegelplatte', (11.75, 7.5, 10.65), (13.25, 10.25, 10.8), 'brass:2', skip='s')
    m.box('riegel', (11.25, 8.4, 10.5), (13, 9.35, 10.65), 'red:1', skip='s')
    m.pins(pins)
    m.dump('block/hak_closed')


def hak_open(on):
    name = 'block/hak_open_' + ('on' if on else 'off')
    pins = old_pins(name)
    m = Model('house_connection_box', dict(PIN_TEX))
    m.box('rueckwand', (2.5, 3.5, 14), (13.5, 14, 16), 'iron:4', skip='ud', n=('bf_gehaeuse', 2.5, 2.5), s=('bf_gehaeuse', 2.5, 2.5), e=('hak_seite', 0, .25), w=('hak_seite', 3, .25))
    m.box('wand_l', (12.75, 3.5, 11.25), (13.5, 14, 14), 'brass:1', skip='sud', e=('hak_seite', 0, .25), w='iron:3')
    m.box('wand_r', (2.5, 3.5, 11.25), (3.25, 14, 14), 'brass:3', skip='sud', w=('hak_seite', 0, .25), e='iron:3')
    m.box('wand_u', (3.25, 3.5, 11.25), (12.75, 4.25, 14), 'brass:3', skip='sewd', u='iron:2')
    m.box('wand_o', (3.25, 13.6, 11.25), (12.75, 14, 14), 'brass:1', skip='sewu', d='iron:4')
    hak_shell(m)
    m.box('schiefer', (3.5, 4.5, 13.5), (12.5, 13.5, 14), 'iron:3', skip='s', n=('hak_schiefer', .5, 1))
    # Messerschalter: Porzellansockel, Kontaktgabeln, Gelenk, Messer, roter Griff
    m.box('sockel_o', (6, 11, 13), (10, 12.75, 13.5), 'porc:1', skip='s')
    m.box('sockel_u', (6, 5.25, 13), (10, 7, 13.5), 'porc:2', skip='s')
    for nm, x in (('l', 8.5), ('r', 6.5)):
        m.box(f'gabel_{nm}', (x, 11.25, 12.25), (x + 1, 12.25, 13), 'brass:1', skip='s')
    m.box('gelenk_sockel', (6, 7.75, 13), (10, 10.25, 13.5), 'porc:1', skip='s')
    m.box('gelenk', (6.25, 8.4, 12), (9.75, 9.6, 13), 'brass:1', skip='s')
    y1, y2, g1, g2 = (9, 11.75, 11.5, 13.5) if on else (6.25, 9, 4.5, 6.5)
    for nm, x in (('l', 8.35), ('r', 7.1)):
        m.box(f'hebel_messer_{nm}', (x, y1, 12.15), (x + .55, y2, 12.9), 'copper:0', skip='s')
    m.box('hebel_griff', (7, g1, 11.25), (9, g2, 12.25), 'red:1')
    for nm, x in (('l', 4.25), ('n', 10.25)):
        m.box(f'isolator_{nm}', (x, 4.75, 12.75), (x + 1.5, 6.25, 13.5), 'porc:1', skip='s')
        m.box(f'klemme_{nm}', (x + .35, 5.1, 12.35), (x + 1.15, 5.9, 12.75), 'copper:0', skip='s')
        m.box(f'kennung_{nm}', (x, 7, 13.35), (x + 1.5, 7.75, 13.5), ('red' if nm == 'l' else 'blue') + ':1', skip='s')
    # offene Tür rechts (Schirm), Schild außen, Schaltplan innen
    m.box('door', (1.5, 3.75, 4), (2, 13.75, 11), 'iron:1', w=('hak_tuer_aus', .5, .5), e=('hak_tuer_in', .5, .5))
    m.box('tuer_schild', (1.3, 4.75, 4.5), (1.5, 12.75, 10.5), 'yellow:1', skip='e', w=('hak_schild', 0, 0))
    for i, y in enumerate((5.25, 10.5)):
        m.box(f'scharnier_{i}', (1.75, y, 10.6), (2.75, y + 2, 11.6), 'brass:1')
    m.pins(pins)
    m.dump(name)


# ------------------------------------------------------------------ Zählerkasten
def board():
    B = 'block/board/'
    m = Model('board_door')
    g = ('bf_gehaeuse', 0, 0)
    m.box('back', (0, 0, 7), (16, 16, 16), n=('bf_wand', 0, 0), s=g, e=(*g, 0, 9, 16), w=(*g, 0, 9, 16), u=(*g, 0, 16, 9), d=(*g, 0, 16, 9))
    m.dump(B + 'back')

    m = Model('board_door')
    m.box('rail_o', (0, 8.25, 6), (16, 9, 6.35), 'brass:1', skip='sew', n=('br_schiene', 0, 0))
    m.box('rail', (0, 7.5, 6.35), (16, 8.5, 7), skip='sewud', n=('br_schiene', 0, 1))
    m.box('rail_u', (0, 7, 6), (16, 7.75, 6.35), 'brass:3', skip='sew', n=('br_schiene', 0, 2))
    m.dump(B + 'rail')

    # Rahmen: Gussleiste, innen Messingstab, an beiden Enden halbe Messingschellen
    # (zwei Nachbarn ergeben eine Stoßlasche, an den Ecken ein Winkelbeschlag)
    for top in (True, False):
        m = Model('board_door')
        y = 15 if top else 0
        o, i = ('u', 'd') if top else ('d', 'u')
        m.box('f', (0, y, 0), (16, y + 1, 7), skip='sew', n='iron:1' if top else 'iron:2', **{o: ('bf_gehaeuse', 0, 0), i: ('bf_wange', 0, 0)})
        yy = y if top else y + .6
        m.box('stab', (3, yy, -.2), (13, yy + .4, 0), 'brass:1', skip='sew')
        for nm, x in (('l', 13), ('r', 0)):
            m.box('schelle_' + nm, (x, y, -.35), (x + 3, y + 1, 0), 'brass:1' if top else 'brass:2', skip='sew')
            xs = 14.25 if nm == 'l' else 1.75
            m.screw('schraube_' + nm, xs, y + .5, -.35, d=.7, depth=.1)
        m.dump(B + ('frame_up' if top else 'frame_down'))
    for left in (True, False):
        m = Model('board_door')
        x = 15 if left else 0
        o, i = ('e', 'w') if left else ('w', 'e')
        m.box('f', (x, 0, .02), (x + 1, 16, 7), skip='sud', n='iron:1' if left else 'iron:2',
              **{o: ('bf_gehaeuse', 0, 0), i: ('bf_wange', 0, 0, 90 if i == 'e' else 270, 16, 6.98)})
        xx = x if left else x + .6
        m.box('stab', (xx, 3, -.2), (xx + .4, 13, 0), 'brass:1', skip='sud')
        for nm, y in (('o', 13), ('u', 0)):
            m.box('schelle_' + nm, (x, y, -.3), (x + 1, y + 3, 0), 'brass:1' if left else 'brass:2', skip='sud')
            ys = 14.25 if nm == 'o' else 1.75
            m.screw('schraube_' + nm, x + .5, ys, -.3, d=.7, depth=.1)
        m.dump(B + ('frame_left' if left else 'frame_right'))

    m = Model('board_door')
    door_parts(m)
    m.dump(B + 'door')
    m = Model('board_door')
    handle_parts(m)
    m.dump(B + 'handle')


def door_parts(m, z=0.25):
    """Ein Türfeld je Block: Gussleisten außen, Messingzierleiste, vertieftes Lamellenfeld."""
    t = 'bd_tuer'
    m.box('feld', (3, 3, 1.2), (13, 13, 1.25), skip='ewuds', n=(t, 3, 3))
    m.box('leiste_o', (0, 14, z), (16, 16, 1.25), skip='ewuds', n=(t, 0, 0))
    m.box('leiste_u', (0, 0, z), (16, 2, 1.25), skip='ewuds', n=(t, 0, 14))
    m.box('leiste_l', (14, 2, z), (16, 14, 1.25), skip='ewuds', n=(t, 0, 2))
    m.box('leiste_r', (0, 2, z), (2, 14, 1.25), skip='ewuds', n=(t, 14, 2))
    zz = z - .25
    m.box('zier_o', (2, 13, zz), (14, 14, 1.25), 'brass:1', skip='s', n=(t, 2, 2))
    m.box('zier_u', (2, 2, zz), (14, 3, 1.25), 'brass:3', skip='s', n=(t, 2, 13))
    m.box('zier_l', (13, 3, zz), (14, 13, 1.25), 'brass:1', skip='sud', n=(t, 2, 3))
    m.box('zier_r', (2, 3, zz), (3, 13, 1.25), 'brass:3', skip='sud', n=(t, 13, 3))
    for i in range(4):
        y = 3.9 + i * 2.2
        m.box(f'lamelle_{i}', (4, y, .5), (12, y + 1.6, .75), 'iron:1', skip='s', rot=('x', 22.5, (8, y + .8, .65)),
              n=('lamelle', 0, .6), u=('lamelle', 0, 0))


def handle_parts(m):
    m.box('h', (1, 5.5, -.15), (2.5, 10.5, .25), 'brass:2', skip='s')
    m.box('griff_o', (1.25, 9.4, -.75), (2.25, 10.25, -.15), 'brass:1', skip='s')
    m.box('griff_u', (1.25, 5.75, -.75), (2.25, 6.6, -.15), 'brass:3', skip='s')
    m.box('griff', (1.3, 6.1, -1), (2.2, 9.9, -.4), 'porc:0')


def module(main, on):
    m = Model('board_modules')
    # Bakelitfuß, Porzellankörper, gewölbte Front, Messingklemmen oben und unten
    m.box('fuss', (12.25, 3, 5), (15.75, 13, 6), 'bak:2')
    m.box('body', (12.25, 4, 2.5), (15.75, 12, 5), 'porc:2', skip='s')
    front = 'md_haupt' if main else 'md_fi'
    m.box('front', (12.5, 4, 1.5), (15.5, 12, 2.5), 'brass:2' if main else 'porc:1', skip='s', n=(front, 0, 0))
    for nm, x in (('l', 14.15), ('r', 12.65)):
        m.box(f'klemme_o{nm}', (x, 12, 2.75), (x + 1.2, 13, 5), 'brass:1', skip='sd')
        m.box(f'klemme_u{nm}', (x, 3, 2.75), (x + 1.2, 4, 5), 'brass:2', skip='su')
    if main:
        m.box('schlitz', (13.25, 4.25, 1.4), (14.75, 10.25, 1.5), skip='sewud', n='bak:5')
        y = 7 if on else 4
        m.box('lever', (12.75, y + .75, .5), (15.25, y + 2.75, 1.4), 'red:1', skip='s')
        m.box('lever_arm', (13.4, y, .9), (14.6, y + 3.5, 1.45), 'brass:1', skip='s')
    else:
        m.box('schlitz', (13.25, 4.25, 1.4), (14.75, 10, 1.5), skip='sewud', n='bak:5')
        y = 7.5 if on else 4.5
        m.box('lever', (13.25, y, .75), (14.75, y + 2.5, 1.4), 'blue:1', skip='s')
    m.box('fenster_rahmen', (13, 10.35, 1.3), (15, 11.75, 1.5), 'brass:2' if not main else 'bak:3', skip='s')
    m.box('fenster', (13.4, 10.65, 1.2), (14.6, 11.45, 1.3), 'green:0' if on else 'red:1', skip='s')
    m.dump('block/board/' + ('main_switch' if main else 'rcd') + ('_on' if on else '_off'))


# ------------------------------------------------------------------ Inventar- und Handansichten
def rmat(rot):
    a, b, c = (math.radians(x) for x in rot)
    X = [[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]
    Y = [[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]
    Z = [[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]
    mul = lambda p, q: [[sum(p[i][k] * q[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mul(mul(X, Y), Z)


def load_elements(path):
    with open(os.path.join(ASSETS, 'models', path + '.json'), encoding='utf-8') as fh:
        return json.load(fh)['elements']


def display(elements, gui_rot, fill=15.0, centre_pins=True):
    """gui: Bauteil mittig und so groß, dass es 'fill' Pixel des Feldes ausfüllt.
    Boden/Hand: Werte von block/block, nur auf die Bauteilmitte verschoben."""
    pts = [(e[a][0], e[b][1], e[c][2]) for e in elements for a in ('from', 'to') for b in ('from', 'to') for c in ('from', 'to')]
    R = rmat(gui_rot)
    q = [[sum(R[i][k] * (p[k] - 8) for k in range(3)) for i in range(3)] for p in pts]
    lo, hi = [min(p[i] for p in q) for i in range(3)], [max(p[i] for p in q) for i in range(3)]
    sc = round(min(fill / (hi[0] - lo[0]), fill / (hi[1] - lo[1])), 3)
    mid = [(lo[i] + hi[i]) / 2 for i in range(3)]
    d = {'gui': {'rotation': list(gui_rot), 'translation': [r4(round(-mid[0] * sc, 2)), r4(round(-mid[1] * sc, 2)), 0], 'scale': [sc] * 3}}
    c = [(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 - 8 for i in range(3)]
    for key, rot, tr, s in (('ground', (0, 0, 0), (0, 3, 0), .4), ('thirdperson_righthand', (75, 45, 0), (0, 2.5, 0), .375),
                            ('firstperson_righthand', (0, 45, 0), (0, 0, 0), .4), ('firstperson_lefthand', (0, 225, 0), (0, 0, 0), .4)):
        M = rmat(rot)
        off = [-s * sum(M[i][k] * c[k] for k in range(3)) for i in range(3)]
        d[key] = {'rotation': list(rot), 'translation': [r4(round(tr[i] + off[i], 2)) for i in range(3)], 'scale': [s] * 3}
    # Rahmen: bei Drehung 0 sieht der Betrachter die Nordseite. Rückseite des Bauteils auf die Rahmenplatte
    # setzen (sie liegt 1 Einheit hinter dem Nullpunkt), sonst verschwinden flache Wandgeräte darin.
    size = max(max(p[i] for p in pts) - min(p[i] for p in pts) for i in (0, 1))
    s, back = round(min(1.4, 14 / size), 3), max(p[2] for p in pts) - 8
    d['fixed'] = {'rotation': [0, 0, 0], 'translation': [r4(round(-c[0] * s, 2)), r4(round(-c[1] * s, 2)), r4(round(.9 - back * s, 2))], 'scale': [s] * 3}
    return d


def items():
    for name, parent, rot, fill in (
            ('wall_box', 'wall_box', (20, 205, 0), 15.5), ('wall_switch', 'wall_switch_off', (15, 205, 0), 14),
            ('wall_button', 'wall_button_off', (15, 205, 0), 14), ('outlet_eu', 'outlet_eu', (15, 205, 0), 14),
            ('outlet_us', 'outlet_us', (15, 205, 0), 15), ('house_connection_box', 'hak_closed', (20, 205, 0), 15.5),
            ('rcd', 'board/rcd_on', (15, 200, 0), 15.5), ('main_switch', 'board/main_switch_on', (15, 200, 0), 15.5)):
        write('item/' + name, {'parent': 'pghv:block/' + parent, 'display': display(load_elements('block/' + parent), rot, fill)})
    # Zählerkasten: geschlossener 1x1-Kasten, flacher als der Block, damit die Tür das Bild bestimmt
    m = Model('board_door', render=None)
    g = ('bf_gehaeuse', 0, 0)
    m.box('gehaeuse', (0, 0, 1.25), (16, 16, 7), skip='n', s=g, e=(*g, 0, 5.75, 16), w=(*g, 0, 5.75, 16), u=(*g, 0, 16, 5.75), d=(*g, 0, 16, 5.75))
    for part in ('frame_up', 'frame_down', 'frame_left', 'frame_right', 'door', 'handle'):
        with open(os.path.join(ASSETS, 'models', 'block', 'board', part + '.json'), encoding='utf-8') as fh:
            j = json.load(fh)
        for e in j['elements']:
            if e['name'] == 'f':
                e = dict(e, to=e['to'][:2] + [1.25], faces={k: v for k, v in e['faces'].items() if k == 'north'})
            e = json.loads(json.dumps(e))
            e['name'] = part + '_' + e['name']
            for f in e['faces'].values():
                sheet = j['textures'][f['texture'][1:]].split('/')[-1]
                f['texture'] = m.key(sheet)
            m.el.append(e)
    m.display = display(m.el, (15, 205, 0), 15.5)
    m.dump('item/distribution_board')


if __name__ == '__main__':
    wall_box()
    for on in (True, False):
        wall_switch(on)
        wall_button(on)
        hak_open(on)
        module(True, on)
        module(False, on)
    outlet_eu()
    outlet_us()
    hak_closed()
    board()
    items()
