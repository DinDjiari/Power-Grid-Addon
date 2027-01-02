#!/usr/bin/env python3
"""Modelle der Trafo-Kühllüfter und des HV-Voltmeters aus einer Beschreibung (Texturen: make_fan_textures.py).

Lüfter: EINE Beschreibung des ganzen 2x2-Lüfters in globalen Koordinaten, daraus entstehen part0..3 x slot0..2,
rotor und das Item. Globale Lage wie im Spiel bei facing = north: x nach links (von vorn gesehen), y nach oben,
Nabe bei (0,16), z = Abstand von der Vorderkante des Feldes (0..16/3). Maße siehe HvCoolingFanBlock.java.
Die Anschlusspins (pin_*) und die Datenbuchse (socket_*) werden unverändert aus den vorhandenen Dateien übernommen.
Aufruf: python3 tools/textures/make_fan_models.py   (nach make_fan_textures.py)
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_fan_textures import REGIONS, SHEETS  # noqa: E402

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src/main/resources/assets/pghv')
MODELS = os.path.join(ASSETS, 'models')
SLOT = 16.0 / 3.0
T675 = math.tan(math.radians(11.25))  # halbe Kantenlänge eines 16-Ecks je Radius
T225 = math.tan(math.radians(22.5))   # halbe Kantenlänge eines 8-Ecks je Radius


def r4(v):
    v = round(v, 4)
    return int(v) if v == int(v) else v


# ------------------------------------------------------------------------------------------------- Flächen
def corners(f, a, b):
    """Ecken einer Fläche von außen gesehen: oben links, unten links, unten rechts, oben rechts."""
    (x1, y1, z1), (x2, y2, z2) = a, b
    return {'north': [(x2, y2, z1), (x2, y1, z1), (x1, y1, z1), (x1, y2, z1)],
            'south': [(x1, y2, z2), (x1, y1, z2), (x2, y1, z2), (x2, y2, z2)],
            'west': [(x1, y2, z1), (x1, y1, z1), (x1, y1, z2), (x1, y2, z2)],
            'east': [(x2, y2, z2), (x2, y1, z2), (x2, y1, z1), (x2, y2, z1)],
            'up': [(x1, y2, z1), (x1, y2, z2), (x2, y2, z2), (x2, y2, z1)],
            'down': [(x1, y1, z2), (x1, y1, z1), (x2, y1, z1), (x2, y1, z2)]}[f]


NORMAL = {'north': (0, 0, -1), 'south': (0, 0, 1), 'west': (-1, 0, 0), 'east': (1, 0, 0), 'up': (0, 1, 0), 'down': (0, -1, 0)}
FACE = {v: k for k, v in NORMAL.items()}


class El:
    """Quader im Entwurfssystem. faces: Flächenname -> (Region oder (Region,u,v,w,h), Drehung 0/90/180/270).
    angle/axis/origin: Drehung des Elements. Die Textur haftet am ungeschnittenen Quader (Schnitt an Blockgrenzen)."""

    def __init__(self, name, a, b, faces, angle=0, axis='z', origin=(0, 16, 0), item=True, parts=None):
        self.name, self.item, self.angle, self.axis, self.origin, self.only = name, item, angle, axis, origin, parts
        self.a, self.b = tuple(map(float, a)), tuple(map(float, b))
        self.ua, self.ub = self.a, self.b
        self.faces = {}
        for k, v in faces.items():
            for f in {'sides': ('west', 'east', 'up', 'down'), 'ns': ('north', 'south'), 'we': ('west', 'east'),
                      'ud': ('up', 'down'), 'hor': ('north', 'south', 'west', 'east')}.get(k, (k,)):
                self.faces[f] = v

    def clip(self, axis, lo, hi):
        a, b = list(self.a), list(self.b)
        a[axis], b[axis] = max(a[axis], lo), min(b[axis], hi)
        if b[axis] - a[axis] < 1e-6:
            return None
        e = El.__new__(El)
        e.__dict__.update(self.__dict__)
        e.a, e.b, e.faces = tuple(a), tuple(b), dict(self.faces)
        # Schnittflächen liegen an der Blockgrenze am Nachbarteil an und fallen weg
        for f, n in NORMAL.items():
            if n[axis] and abs((b if n[axis] > 0 else a)[axis] - (self.b if n[axis] > 0 else self.a)[axis]) > 1e-6:
                e.faces.pop(f, None)
        return e

    def uv(self, f, p, spec, sheet):
        """Texel-Koordinate (Blatt) des Punkts p auf Fläche f."""
        reg, turn = spec if isinstance(spec, tuple) and isinstance(spec[1], int) and len(spec) == 2 else (spec, 0)
        c = corners(f, self.ua, self.ub)

        def frac(p0, p1):
            d = [q - s for s, q in zip(p0, p1)]
            n = sum(x * x for x in d)
            return sum((q - s) * x for s, q, x in zip(c[0], p, d)) / n, math.sqrt(n)
        fh, w = frac(c[0], c[3])
        fv, h = frac(c[0], c[1])
        if turn == 0:
            s, t, sw, th = fh, fv, w, h
        elif turn == 90:
            s, t, sw, th = fv, 1 - fh, h, w
        elif turn == 180:
            s, t, sw, th = 1 - fh, 1 - fv, w, h
        else:
            s, t, sw, th = 1 - fv, fh, h, w
        if isinstance(reg, str):
            x, y, rw, rh = REGIONS[sheet][reg]
            # passt ungefähr: ganze Region; sonst Ausschnitt in 1 Texel je Pixel
            uw = rw if abs(sw - rw) <= .8 else min(sw, rw)
            uh = rh if abs(th - rh) <= .8 else min(th, rh)
        else:
            n, ou, ov, uw, uh = reg
            x, y, rw, rh = REGIONS[sheet][n]
            assert ou + uw <= rw + 1e-6 and ov + uh <= rh + 1e-6, (self.name, f, reg, rw, rh)
            x, y = x + ou, y + ov
        return x + s * uw, y + t * uh

    def emit(self, sheet, key, size, M=((1, 0, 0), (0, 1, 0), (0, 0, 1)), scale=(1, 1, 1), shift=(0, 0, 0)):
        """JSON-Element nach Abbildung p -> M * p * scale + shift (M: Achsentausch mit Vorzeichen, det +1)."""
        def fwd(p):
            return tuple(sum(M[i][j] * p[j] * scale[j] for j in range(3)) + shift[i] for i in range(3))

        def inv(q):
            d = [q[i] - shift[i] for i in range(3)]
            return tuple(sum(M[i][j] * d[i] for i in range(3)) / scale[j] for j in range(3))
        A, B = fwd(self.a), fwd(self.b)
        a, b = tuple(map(min, A, B)), tuple(map(max, A, B))
        out = {'name': self.name, 'from': [r4(v) for v in a], 'to': [r4(v) for v in b]}
        assert all(-16 <= v <= 32 for v in a + b), (self.name, a, b)
        if self.angle:
            ax = 'xyz'.index(self.axis)
            col = [M[i][ax] for i in range(3)]
            i = next(i for i in range(3) if col[i])
            assert abs(self.angle) in (22.5, 45)
            out['rotation'] = {'angle': self.angle * col[i], 'axis': 'xyz'[i], 'origin': [r4(v) for v in fwd(self.origin)]}
        k = 16.0 / size
        out['faces'] = {}
        for f, spec in self.faces.items():
            n = tuple(sum(M[i][j] * NORMAL[f][j] for j in range(3)) for i in range(3))
            tf = FACE[n]
            want = [self.uv(f, inv(c), spec, sheet) for c in corners(tf, a, b)]
            for rot in (0, 1):
                p, q = want[(4 - rot) % 4], want[(6 - rot) % 4]
                u = [(p[0], p[1]), (p[0], q[1]), (q[0], q[1]), (q[0], p[1])]
                if all(abs(u[(i + rot) % 4][j] - want[i][j]) < 1e-6 for i in range(4) for j in (0, 1)):
                    break
            else:
                raise AssertionError((self.name, f, want))
            # 1/50 Texel Abstand zur Nachbarregion gegen Farbsäume
            e = .02
            (u1, v1), (u2, v2) = p, q
            u1, u2 = (u1 + e, u2 - e) if u1 < u2 else (u1 - e, u2 + e)
            v1, v2 = (v1 + e, v2 - e) if v1 < v2 else (v1 - e, v2 + e)
            d = {'uv': [r4(v * k) for v in (u1, v1, u2, v2)]}
            if rot:
                d['rotation'] = 90
            d['texture'] = '#' + key
            out['faces'][tf] = d
        return out


# ------------------------------------------------------------------------- radiale Elemente um die Nabe (0,16)
def radial(name, deg, r0, r1, t0, t1, z0, z1, front=None, back=None, outer=None, inner=None, tp=None, tm=None,
           along='t', item=True, hub=(0, 16)):
    """Quader in Richtung deg (0 = oben, im Uhrzeigersinn von vorn), Radius r0..r1, tangential t0..t1
    (+t = Drehrichtung des Rotors, von vorn im Uhrzeigersinn). Front-/Rücktextur: along='t' -> Textur-u läuft
    tangential, Zeile 0 außen; along='r' -> Textur-u läuft von der Nabe nach außen, Zeile 0 = Vorderkante (+t)."""
    base = int(((deg + 45) % 360) // 90)
    ang = (deg - base * 90 + 180) % 360 - 180
    if ang > 45 - 1e-9 and ang != 45:
        raise ValueError(deg)
    hx, hy = hub
    # von vorn gesehen: oben (+y), rechts (-x), unten (-y), links (+x); Uhrzeigersinn-Tangente
    R = {0: ((0, 1), (-1, 0)), 1: ((-1, 0), (0, -1)), 2: ((0, -1), (1, 0)), 3: ((1, 0), (0, 1))}[base]
    (rx, ry), (tx, ty) = R
    P = [(hx + rx * r + tx * t, hy + ry * r + ty * t) for r, t in ((r0, t0), (r1, t1))]
    a = (min(P[0][0], P[1][0]), min(P[0][1], P[1][1]), z0)
    b = (max(P[0][0], P[1][0]), max(P[0][1], P[1][1]), z1)
    dirs = {(1, 0): 'east', (-1, 0): 'west', (0, 1): 'up', (0, -1): 'down'}
    f_out, f_in = dirs[(rx, ry)], dirs[(-rx, -ry)]
    f_tp, f_tm = dirs[(tx, ty)], dirs[(-tx, -ty)]
    faces = {}
    # Drehung der Texturen so, dass Zeile 0 außen (along t) bzw. u radial nach außen (along r) liegt
    tt = {0: 0, 1: 90, 2: 180, 3: 270}          # Textur-oben zeigt in Blickrichtung oben/rechts/unten/links
    if front:
        turn = tt[base] if along == 't' else {0: 270, 1: 0, 2: 90, 3: 180}[base]
        faces['north'] = (front, turn)
    if back:
        # Rückseite: links/rechts getauscht
        b2 = {0: 0, 1: 3, 2: 2, 3: 1}[base]
        turn = tt[b2] if along == 't' else {0: 270, 1: 0, 2: 90, 3: 180}[b2]
        faces['south'] = (back, turn)
    side = {'up': 180, 'down': 0, 'west': 270, 'east': 90}   # Zeile 0 zur Front (z klein)
    top0 = {'up': 0, 'down': 180, 'west': 270, 'east': 90}
    for f, s in ((f_out, outer), (f_in, inner), (f_tp, tp), (f_tm, tm)):
        if s:
            faces[f] = (s, top0[f])
    return El(name, a, b, faces, angle=ang, item=item)


def light(deg, names):
    """Hell/mittel/dunkel je nach Lage am Ring, Licht von oben links (Bildschirmrichtung -45 Grad)."""
    c = math.cos(math.radians(deg + 45))
    return names[0] if c > .5 else names[-1] if c < -.5 else names[len(names) // 2]


def ring(name, n, r0, r1, z0, z1, fronts, back=None, outer=None, inner=None, jog=.03, item=True):
    """Ring aus n Kanten (8 oder 16); jede zweite Kante minimal versetzt, damit sich nichts überlagert."""
    h = r1 * (T675 if n == 16 else T225)
    out = []
    for k in range(n):
        d = 360.0 / n * k
        j = jog * (k % 2)
        out.append(radial(f'{name}_{k}', d, r0, r1, -h, h, z0 + j, z1 - j, front=light(d, fronts), back=back,
                          outer=outer, inner=inner, item=item))
    return out


def box(name, x0, y0, z0, x1, y1, z1, faces, **kw):
    return El(name, (x0, y0, z0), (x1, y1, z1), faces, **kw)


# ------------------------------------------------------------------------------------------- Andesit-Lüfter
def andesite():
    E = []
    for sx in (1, -1):
        for sy in (1, -1):
            n = ('o' if sy > 0 else 'u') + ('l' if sx > 0 else 'r')
            xo, yo = sx * 16, 16 + sy * 16                # Außenecke
            X = lambda p, q: sorted((xo - sx * p, xo - sx * q))
            Y = lambda p, q: sorted((yo - sy * p, yo - sy * q))

            def b(name, p, q, z, faces, **kw):
                (x0, x1), (y0, y1) = X(p[0], p[1]), Y(q[0], q[1])
                E.append(box(f'{name}_{n}', x0, y0, z[0], x1, y1, z[1], faces, **kw))
            term = sx > 0 > sy
            b('eckblock', (0, 6), (0, 6), (1.3 if term else .5, SLOT),
              {'north': 'corner_f', 'south': 'corner_b', 'up': 'corner_s', 'down': ('corner_s', 180), 'west': ('corner_s', 270), 'east': ('corner_s', 90)})
            if not term:
                b('winkel_h', (0, 6), (0, 2), (0, .5), {'north': 'arm_h', 'sides': ('arm_h', 0, 0, 2, .5)})
                b('winkel_v', (0, 2), (2, 6), (0, .5), {'north': 'arm_v', 'sides': ('arm_v', 0, 0, 2, .5)})
                b('schraube', (2.6, 5.4), (2.6, 5.4), (.1, .5), {'north': 'screw', 'sides': ('screw_s', 0, 0, 3, .5)})
            # Schienen, 1 px hinter die Eckblöcke zurückgesetzt, mit Versteifungsrippen nach außen
            b('schiene_h', (6, 16), (.95, 3.4), (1.6, 4.4), {'ns': 'bar_h', 'ud': 'bar_s'})
            b('schiene_v', (.95, 3.4), (6, 16), (1.6, 4.4), {'ns': 'bar_v', 'west': ('bar_s', 270), 'east': ('bar_s', 90)})
            for i, p in enumerate((8, 12)):
                b(f'rippe_h{i}', (p, p + 1.5), (0, 1), (1.3, 4.8), {'ns': ('arm_v', 0, 0, 1.5, 1), 'we': ('bar_s', 0, 0, 3.5, 1), 'ud': ('arm_s', 90)}, item=False)
                b(f'rippe_v{i}', (0, 1), (p, p + 1.5), (1.3, 4.8), {'ns': ('arm_v', 0, 0, 1, 1.5), 'we': ('arm_s', 0), 'ud': ('bar_s', 0, 0, 1, 3)}, item=False)
    E += ring('luftring', 16, 13, 14.9, 1.0, 4.9, ('ring_l', 'ring_m', 'ring_d'), 'ring_m', 'ring_o', 'tube')
    # Sterngitter: acht kräftige Gussstreben, Nabenring
    for k in range(8):
        d = 45 * k
        t = 'spoke_l' if light(d + 90, 'abc') != 'c' else 'spoke_d'
        E.append(radial(f'strebe_{k}', d, 4.9, 14.2, -.7, .7, .35, 1.03, front=t, back=t, tp=('spoke_s', 0, 0, 9, .7), tm=('spoke_s', 0, 0, 9, .7), outer=('spoke_s', 0, 0, 1.4, .7), along='r'))
    E += ring('nabenring', 8, 3.9, 5.5, .2, 1.1, ('hubr_l', 'hubr_l', 'hubr_d'), 'hubr_d', 'hubr_s', 'hubr_s')
    # Rückseite: Motor auf vier Streben
    E.append(box('motor', -4, 13, 4.1, 4, 19, 5.25, {'south': ('motor_b', 0, 1, 8, 6), 'we': ('motor_s', 0, 0, 1.15, 2), 'north': ('motor_s', 0, 0, 8, 2), 'ud': ('motor_s', 0, 0, 8, 1.15)}))
    E.append(box('motor_o', -3, 19, 4.1, 3, 20, 5.25, {'south': ('motor_b', 1, 0, 6, 1), 'sides': ('motor_s', 0, 0, 6, 1.15)}))
    E.append(box('motor_u', -3, 12, 4.1, 3, 13, 5.25, {'south': ('motor_b', 1, 7, 6, 1), 'sides': ('motor_s', 0, 0, 6, 1.15)}))
    for k in range(4):
        E.append(radial(f'halter_{k}', 45 + 90 * k, 4, 14, -1, 1, 4.15, 5.05, front='strut', back='strut', tp=('strut_s', 0, 0, 10, .9), tm=('strut_s', 0, 0, 10, .9), along='r'))
    # Klemmenplatte unter den beiden Anschlusspins
    E.append(box('klemmenplatte', 5, 0, .8, 16, 5, 1.3, {'north': 'term_f', 'sides': ('term_s', 0, 0, 5, .5)}))
    return E


def item_pins():
    """Vereinfachte Anschlussbolzen nur für das Item (im Block sind es die pin_*-Elemente)."""
    return [box(f'bolzen_{n}', x, 1, -1.2, x + 3, 4, .8, {'north': 'pin_i', 'we': ('pin_s', 0, 0, 2, 2), 'ud': ('pin_s', 90)})
            for n, x in (('plus', 11), ('minus', 6))]


def andesite_rotor():
    E = []
    for k in range(8):
        d, j = 45 * k, .04 * (k % 2)
        E.append(radial(f'blatt_{k}', d, 3.5, 11.8, -1.5, 1.5, 2.0 + j, 2.7 + j, front='body', back='body2', outer=('tip', 0, 0, 3, .7), along='r'))
        E.append(radial(f'vorderkante_{k}', d, 4.5, 11.3, 1.5, 2.7, 1.3 + j, 2.3 + j, front=('lead', 0, 0, 6.8, 1), back=('trail', 0, 0, 6.8, 1), tp='edge', tm='edge', outer=('tip', 0, 0, 1.2, 1), inner=('tip', 2, 0, 1.2, 1), along='r'))
        E.append(radial(f'hinterkante_{k}', d, 6, 11.5, -3.1, -1.5, 2.4 + j, 3.5 + j, front=('trail', 0, 0, 5.5, 1.6), back=('trail', 0, 0, 5.5, 1.6), tp='edge', tm='edge', outer=('tip', 0, 0, 1.6, 1), inner=('tip', 2, 0, 1.6, 1), along='r'))
    E += hub(1.25, 3.9)
    return E


def hub(z0, z1, cap=.35):
    """Nabe (8 px) mit Kappe (5 px) und Mutter, ohne Drehung: bleibt als Pixelkreis lesbar."""
    s = ('hub_s', 0, 0, 3, 2.6)
    return [
        box('nabe', -4, 14, z0, 4, 18, z1, {'ns': ('hub_f', 0, 2, 8, 4), 'sides': s}),
        box('nabe_o', -3, 18, z0, 3, 19, z1, {'ns': ('hub_f', 1, 1, 6, 1), 'sides': s}),
        box('nabe_u', -3, 13, z0, 3, 14, z1, {'ns': ('hub_f', 1, 6, 6, 1), 'sides': s}),
        box('nabe_oo', -2, 19, z0, 2, 20, z1, {'ns': ('hub_f', 2, 0, 4, 1), 'sides': s}),
        box('nabe_uu', -2, 12, z0, 2, 13, z1, {'ns': ('hub_f', 2, 7, 4, 1), 'sides': s}),
        box('kappe', -2.5, 14.5, cap, 2.5, 17.5, z0, {'north': ('cap_f', 0, 1, 5, 3), 'sides': ('cap_s', 0, 0, 2, .9)}),
        box('kappe_o', -1.5, 17.5, cap, 1.5, 18.5, z0, {'north': ('cap_f', 1, 0, 3, 1), 'sides': ('cap_s', 0, 0, 2, .9)}),
        box('kappe_u', -1.5, 13.5, cap, 1.5, 14.5, z0, {'north': ('cap_f', 1, 4, 3, 1), 'sides': ('cap_s', 0, 0, 2, .9)}),
        box('mutter', -1, 15, cap - .3, 1, 17, cap, {'north': 'nut', 'sides': ('nut_s', 0, 0, 2, .3)}),
    ]


# -------------------------------------------------------------------------------------------- Messing-Lüfter
def brass():
    E = []
    R, D, TH = 14.9, 15.5, 2.6                # Rahmen: Halbmaß, Abstand der Eckschrägen von der Nabe, Stärke
    leg = D * math.sqrt(2) - R                # hier trifft die Schräge die Außenkante
    for sx in (1, -1):
        n = 'l' if sx > 0 else 'r'
        X = lambda p, q: sorted((sx * (16 - p), sx * (16 - q)))
        x0, x1 = X(0, 6)
        front = 1.3
        E.append(box(f'sockel_{n}', x0, 0, front, x1, 6, SLOT, {'north': 'block_g', 'south': 'block_f', 'up': 'block_s', 'down': ('block_s', 180), 'west': ('block_s', 270), 'east': ('block_s', 90)}))
        x0, x1 = X(16 - R, 16 - R + TH)
        for part, (y0, y1) in (('u', (6, 16)), ('o', (16, 16 + leg))):
            E.append(box(f'saeule_{part}{n}', x0, y0, 1.5, x1, y1, 4.6, {'north': ('col_f', 0, 0, 3, y1 - y0), 'south': ('col_f', 0, 0, 3, y1 - y0), 'west': ('col_s', 270), 'east': ('col_s', 90)}))
        # obere Ecke unter 45 Grad abgeschrägt
        h = (R - leg) / math.sqrt(2)
        d = -45 if sx > 0 else 45
        E.append(radial(f'schraege_{n}', d, D - TH, D, -h, h, 1.45, 4.65, front='cham_f', back='cham_f', outer='col_s', inner='col_s'))
        for i, dd in enumerate((-22.5, 22.5)):
            E.append(radial(f'laschen_{n}{i}', d + dd, 13.2, 16.5, -1.7, 1.7, 1.1, 4.9, front='joint', back='joint', outer=('joint_s', 0, 0, 4, 2), inner=('joint_s', 0, 0, 4, 2), tp=('joint_s', 0, 0, 3, 2), tm=('joint_s', 0, 0, 3, 2), item=i == 0))
        x0, x1 = X(6, 16)
        E.append(box(f'schwelle_{n}', x0, .5, 1.5, x1, 3, 4.6, {'ns': ('bar_d', 0, 0, 10, 2.5), 'ud': ('col_s', 0, 0, 10, 3.1)}))
    E.append(box('scheitel', -leg, 16 + R - TH, 1.5, leg, 16 + R, 4.6, {'north': ('bar_f', 0, 0, 12, 3), 'south': ('bar_f', 0, 0, 12, 3), 'up': ('col_s', 0, 0, 12, 3.1), 'down': ('col_s', 0, 0, 12, 3.1)}))
    E += ring('duese', 16, 12.4, 14.6, 1.0, 4.9, ('ring_l', 'ring_m', 'ring_d'), 'ring_m', 'ring_o', 'tube')
    # Drahtkorb: zwei Ringe, vier Diagonalen
    E += ring('korb_a', 16, 9.0, 9.9, .25, .85, ('wire_l', 'wire_l', 'wire_d'), 'wire_d', 'wire_s', 'wire_s', item=False)
    E += ring('korb_i', 8, 4.6, 5.5, .25, .85, ('wire_l', 'wire_l', 'wire_d'), 'wire_d', 'wire_s', 'wire_s')
    for k in range(4):
        E.append(radial(f'draht_{k}', 45 + 90 * k, 5, 13.5, -.45, .45, .4, 1.1, front=('wire_l', 0, 0, 6, 1), back=('wire_d', 0, 0, 6, 1), tp=('wire_s', 0, 0, 6, .6), tm=('wire_s', 0, 0, 6, .6), along='r'))
    E.append(box('motor', -4, 13, 4.1, 4, 19, 5.25, {'south': ('motor_b', 0, 1, 8, 6), 'we': ('motor_s', 0, 0, 1.15, 2), 'north': ('motor_s', 0, 0, 8, 2), 'ud': ('motor_s', 0, 0, 8, 1.15)}))
    E.append(box('motor_o', -3, 19, 4.1, 3, 20, 5.25, {'south': ('motor_b', 1, 0, 6, 1), 'sides': ('motor_s', 0, 0, 6, 1.15)}))
    E.append(box('motor_u', -3, 12, 4.1, 3, 13, 5.25, {'south': ('motor_b', 1, 7, 6, 1), 'sides': ('motor_s', 0, 0, 6, 1.15)}))
    for k in range(4):
        E.append(radial(f'halter_{k}', 45 + 90 * k, 4, 14, -1, 1, 4.15, 5.05, front='strut', back='strut', tp=('strut_s', 0, 0, 10, .9), tm=('strut_s', 0, 0, 10, .9), along='r'))
    E.append(box('klemmenplatte', 5, 0, .8, 16, 5, 1.3, {'north': 'term_f', 'sides': ('term_s', 0, 0, 5, .5)}))
    E.append(box('buchsenplatte', -12, 0, .55, -4, 7.2, 1.15, {'north': 'sock_f', 'sides': ('sock_s', 0, 0, 7, .6)}))
    E.append(box('schraube_r', -15.4, 1.6, .9, -12.6, 4.4, 1.3, {'north': 'screw', 'sides': ('screw_s', 0, 0, 3, .4)}))
    # Reglerskala im Scheitel und Typenschild
    E.append(box('skala', -4, 26, .1, 4, 31, 1.2, {'north': ('gauge_f', 0, 1, 8, 5), 'sides': ('gauge_s', 0, 0, 5, 1), 'south': ('gauge_s', 0, 0, 8, 1)}))
    E.append(box('skala_o', -3, 31, .1, 3, 32, 1.2, {'north': ('gauge_f', 1, 0, 6, 1), 'sides': ('gauge_s', 0, 0, 6, 1), 'south': ('gauge_s', 0, 0, 6, 1)}))
    E.append(box('typenschild', -4, 0, .4, 5, 3, .9, {'north': 'plate_f', 'sides': ('plate_s', 0, 0, 3, .5)}))
    return E


def brass_rotor():
    E = []
    for k in range(16):
        d, j = 22.5 * k, .04 * (k % 2)
        E.append(radial(f'blatt_{k}', d, 3.2, 11.9, -1.2, .4, 2.1 + j, 3.4 + j, front='body', back='trail', outer=('tip', 1, 0, 1.6, 1), tm='trail', along='r'))
        E.append(radial(f'vorderkante_{k}', d, 3.6, 11.6, .4, 1.4, 1.35 + j, 2.5 + j, front='lead', back='trail', tp='edge', tm='edge', outer=('tip', 0, 0, 1, 1), along='r'))
    E += hub(1.25, 3.9)
    return E


# ----------------------------------------------------------------------------------------------- Ausgabe Lüfter
PARTS = {0: (0, 0), 1: (-16, 0), 2: (0, 16), 3: (-16, 16)}


def split(elements):
    """Verteilt die globalen Elemente auf die vier Blöcke; achsparallele werden an den Blockgrenzen geschnitten."""
    parts = {p: [] for p in PARTS}
    for e in elements:
        if e.angle:
            c = [(p + q) / 2 - o for p, q, o in zip(e.a, e.b, e.origin)]
            w = math.radians(e.angle)
            x, y = c[0] * math.cos(w) - c[1] * math.sin(w), c[0] * math.sin(w) + c[1] * math.cos(w)
            parts[(0 if x > 0 else 1) + (2 if y > 0 else 0)].append(e)
            continue
        for p, (px, py) in PARTS.items():
            q = e.clip(0, px, px + 16)
            q = q and q.clip(1, py, py + 16)
            if q:
                parts[p].append(q)
    return parts


def write(path, model):
    with open(os.path.join(MODELS, path + '.json'), 'w', encoding='utf-8') as f:
        f.write('{\n')
        keys = [k for k in model if k != 'elements']
        for k in keys:
            f.write(f'  {json.dumps(k)}: {json.dumps(model[k], ensure_ascii=False)},\n')
        f.write('  "elements": [\n' + ',\n'.join('    ' + json.dumps(e, ensure_ascii=False) for e in model['elements']) + '\n  ]\n}\n')
    print(f'{path}: {len(model["elements"])} Elemente')


def kept(path, prefixes):
    """Unveränderliche Elemente (Anschlusspins, Datenbuchse) aus der vorhandenen Datei."""
    j = json.load(open(os.path.join(MODELS, path + '.json'), encoding='utf-8'))
    return [e for e in j['elements'] if e['name'].startswith(prefixes)]


CREDIT = 'pghv, eigene Modelle und Texturen (tools/textures/make_fan_models.py); Anschlusspins powergrid:block/wire_connector (referenziert)'


def fan(name, sheet, elements, rotor):
    size, rsize = SHEETS[sheet][1], SHEETS[sheet + '_rotor'][1]
    tex = {'1': 'powergrid:block/wire_connector', 'fan': f'pghv:block/{sheet}', 'particle': f'pghv:block/{sheet}'}
    parts = split(elements)
    for p, (px, py) in PARTS.items():
        for s in range(3):
            path = f'block/{name}/part{p}_slot{s}'
            keep = kept(path, ('pin_', 'socket_'))
            t = {k: v for k, v in tex.items() if k != '1' or p == 0}
            if any(e['name'].startswith('socket_') for e in keep):
                t['socket'] = 'pghv:block/data_socket'
            write(path, {'credit': CREDIT, 'render_type': 'minecraft:cutout', 'textures': t,
                         'elements': [e.emit(sheet, 'fan', size, shift=(-px, -py, s * SLOT)) for e in parts[p]] + keep})
    # Rotor: Nabe bei (8,8,8), Rotorebene = Mitte der Platte
    write(f'block/{name}/rotor', {'credit': CREDIT, 'render_type': 'minecraft:cutout',
          'textures': {'rotor': f'pghv:block/{sheet}_rotor', 'particle': f'pghv:block/{sheet}'},
          'elements': [e.emit(sheet + '_rotor', 'rotor', rsize, shift=(8, -8, 8 - SLOT / 2)) for e in rotor]})
    # Item: halbe Größe, Front nach Süden (Inventaransicht zeigt die Vorderseite)
    flip, sc, sh = ((-1, 0, 0), (0, 1, 0), (0, 0, -1)), (.5, .5, 1), (8, 0, 8 + SLOT / 2)
    it = [e.emit(sheet, 'fan', size, flip, sc, sh) for e in elements + item_pins() if e.item]
    it += [e.emit(sheet + '_rotor', 'rotor', rsize, flip, sc, sh) for e in rotor]
    write(f'item/{name}', {'parent': 'block/block', 'credit': CREDIT, 'render_type': 'minecraft:cutout',
          'textures': {'fan': f'pghv:block/{sheet}', 'rotor': f'pghv:block/{sheet}_rotor', 'particle': f'pghv:block/{sheet}'},
          'display': {
              'gui': {'rotation': [25, 340, 0], 'translation': [0, 0, 0], 'scale': [.85, .85, .85]},
              'ground': {'rotation': [0, 0, 0], 'translation': [0, 3, 0], 'scale': [.45, .45, .45]},
              'fixed': {'rotation': [0, 180, 0], 'translation': [0, 0, 0], 'scale': [.9, .9, .9]},
              'thirdperson_righthand': {'rotation': [75, 45, 0], 'translation': [0, 2.5, 0], 'scale': [.4, .4, .4]},
              'firstperson_righthand': {'rotation': [0, 45, 0], 'translation': [0, 0, 0], 'scale': [.45, .45, .45]},
              'firstperson_lefthand': {'rotation': [0, 225, 0], 'translation': [0, 0, 0], 'scale': [.45, .45, .45]}},
          'elements': it})


# ---------------------------------------------------------------------------------------------- HV-Voltmeter
# Bauart: liegende Bakelittrommel (Achse z, zwei Zifferblätter: Nord und Süd) auf Gusssockel, links und rechts je ein
# Porzellanstützer, der die Anschlussklemme trägt. Klemmen liegen in den Terminal-Boxen von GaugeBlock
# (x 0..2 / 14..16, y 13..15, z 6..10), alles innerhalb der bisherigen Außenmaße.
def volt_body():
    E = [box('sockel', 1, 0, 1, 15, 1.5, 15, {'hor': ('base_f', 0, 0, 14, 1.5), 'ud': 'base_t'}),
         box('sattel', 4.5, 1.5, 3, 11.5, 4.2, 13, {'ns': 'saddle_f', 'we': 'saddle_s'})]
    for i, (x, z) in enumerate(((1.5, 1.5), (12, 1.5), (1.5, 12), (12, 12))):
        E.append(box(f'schraube_{i}', x, 1.5, z, x + 2.5, 1.9, z + 2.5, {'up': 'screw', 'hor': ('screw_s', 0, 0, 2.5, .4)}))
    h = 5 * T225
    for i, ang in enumerate((0, 45)):
        j = .02 * i
        o = (8, 8, 0)
        E.append(box(f'trommel_s{i}', 3, 8 - h, 2.4 + j, 13, 8 + h, 13.6 - j, {'we': 'drum_b' if not i else 'drum_c', 'ns': ('drum_e', 0, 0, 10, 4)}, angle=ang, origin=o))
        E.append(box(f'trommel_h{i}', 8 - h, 3, 2.44 + j, 8 + h, 13, 13.56 - j, {'up': ('drum_a', 90), 'down': ('drum_c', 90), 'ns': ('drum_e', 0, 0, 4, 10)}, angle=ang, origin=o))
    for s in (0, 1):
        n = 'minus' if s == 0 else 'plus'
        X = (lambda p, q: (p, q)) if s == 0 else (lambda p, q: (16 - q, 16 - p))

        def b(name, p, q, y0, y1, z0, z1, faces):
            x0, x1 = X(p, q)
            E.append(box(f'{name}_{n}', x0, y0, z0, x1, y1, z1, faces))
        b('fuss', 0, 3.2, .05, 2, 5, 11, {'up': 'foot_t', 'down': 'foot_t', 'ns': 'foot_f', 'we': 'foot_s'})
        b('stuetzer', .6, 2.2, 2, 13, 7.2, 8.8, {'hor': ('core', 0, 0, 2, 11)})
        for i, y in enumerate((3, 5.5, 8, 10.5)):
            b(f'schirm{i}', 0, 2.9, y, y + 1, 6.5, 9.5, {'hor': 'shed_s', 'up': 'shed_t', 'down': 'shed_d'})
        b('klemme', 0, 2.4, 12.9, 13.7, 6, 10, {'up': 'clamp_t', 'down': 'clamp_t', 'hor': ('clamp_s', 0, 0, 2, .8)})
        b('bolzen', .25, 1.9, 13.7, 15, 6.6, 9.4, {'up': 'stud', 'ns': ('stud_s', 0, 0, 2, 1.3), 'we': ('stud_s', 0, 0, 3, 1.3)})
    E.append(box('bereichsschild', 5, 12.9, 5, 11, 13.7, 11, {'up': 'plate', 'hor': ('plate_s', 0, 0, 6, .8)}))
    return E


def volt_head():
    """Kopf an der Ostseite (x = 16), wird vom HvGaugeRenderer auf beide Zifferblattseiten gedreht (ohne Alpha)."""
    E = []
    h = 6 * T225
    for k in range(8):
        d = 45 * k
        base = k // 2
        ang = -45 * (k % 2)
        cy, cz = {0: (1, 0), 1: (0, -1), 2: (-1, 0), 3: (0, 1)}[base]
        ty, tz = {0: (0, -1), 1: (-1, 0), 2: (0, 1), 3: (1, 0)}[base]
        ys = sorted((8 + cy * 5 - ty * h, 8 + cy * 6 + ty * h)) if cy else sorted((8 - h, 8 + h))
        zs = sorted((8 + cz * 5, 8 + cz * 6)) if cz else sorted((8 - h, 8 + h))
        if cy:
            ys = sorted((8 + cy * 5, 8 + cy * 6))
        turn = {0: 0, 1: 90, 2: 180, 3: 270}[base]
        f_out = {0: 'up', 1: 'north', 2: 'down', 3: 'south'}[base]
        f_in = {0: 'down', 1: 'south', 2: 'up', 3: 'north'}[base]
        # Zeile 0 der Seitentextur zur Front (x groß)
        st = {'up': 90, 'down': 90, 'north': 270, 'south': 90}
        st = {'up': 90, 'down': 90, 'north': 270, 'south': 90}
        j = .03 * (k % 2)
        E.append(El(f'messingring_{k}', (13.2 + j, ys[0], zs[0]), (16 - j, ys[1], zs[1]),
                    {'east': (light(d, ('bez_l', 'bez_m', 'bez_d')), turn), 'west': ('bez_i', turn), f_out: ('bez_o', st[f_out]), f_in: (('bez_i', 0, 0, 5, 1), st[f_in])},
                    angle=ang, axis='x', origin=(0, 8, 8)))
    full = El('zifferblatt', (15, 3, 3), (15.2, 13, 13), {'east': 'dial'})
    for n, (y0, y1, w) in {'m': (5, 11, 5), 'o1': (11, 12, 4.3), 'o2': (12, 13, 3.3), 'u1': (4, 5, 4.3), 'u2': (3, 4, 3.3)}.items():
        e = full.clip(1, y0, y1).clip(2, 8 - w, 8 + w)
        e.name, e.faces = f'zifferblatt_{n}', {'east': 'dial'}
        E.append(e)
    E.append(box('zeigernabe', 15.2, 5.0, 5.0, 16.5, 6.5, 6.5, {'east': 'pivot', 'ud': 'pivot_s', 'ns': 'pivot_s'}))
    return E


def voltmeter():
    sheet, size = 'hv_voltmeter', SHEETS['hv_voltmeter'][1]
    tex = {'2': 'pghv:block/hv_voltmeter', 'particle': 'pghv:block/hv_voltmeter'}
    write('block/hv_voltmeter', {'parent': 'block/block', 'credit': CREDIT_V, 'textures': tex, 'elements': [e.emit(sheet, '2', size) for e in volt_body()]})
    write('block/gauge/hv_voltage_head', {'credit': CREDIT_V, 'textures': tex, 'elements': [e.emit(sheet, '2', size) for e in volt_head()]})
    turn = ((0, 0, 1), (0, 1, 0), (-1, 0, 0))
    it = [e.emit(sheet, '2', size, turn, shift=(0, 0, 16)) for e in volt_body()] + [e.emit(sheet, '2', size) for e in volt_head()]
    # Zeiger in Nullstellung, gleiche Lage wie create:block/gauge/dial (zeichnet im Spiel der Renderer)
    it.append(box('zeiger', 15.75, 5.25, 5.75, 16.45, 6.25, 10.75, {'east': 'needle', 'ud': ('needle', 90), 'ns': 'needle_s'}).emit(sheet, '2', size))
    third, zero = {'rotation': [75, 45, 0], 'translation': [0, 2.5, 0], 'scale': [.375, .375, .375]}, [0, 0, 0]
    write('item/hv_voltmeter', {'parent': 'block/block', 'credit': CREDIT_V, 'textures': tex, 'display': {
        'gui': {'rotation': [30, -135, 0], 'translation': zero, 'scale': [.625, .625, .625]},
        'ground': {'rotation': zero, 'translation': [0, 3, 0], 'scale': [.25, .25, .25]},
        'fixed': {'rotation': [0, 90, 0], 'translation': zero, 'scale': [.5, .5, .5]},
        'thirdperson_righthand': third, 'thirdperson_lefthand': third,
        'firstperson_righthand': {'rotation': [0, -165, 0], 'translation': zero, 'scale': [.4, .4, .4]},
        'firstperson_lefthand': {'rotation': [0, 23, 0], 'translation': zero, 'scale': [.4, .4, .4]}}, 'elements': it})


CREDIT_V = 'pghv, eigenes Modell und eigene Textur (tools/textures/make_fan_models.py)'


if __name__ == '__main__':
    fan('cooling_fan', 'fan_andesite', andesite(), andesite_rotor())
    fan('brass_cooling_fan', 'fan_brass', brass(), brass_rotor())
    voltmeter()
