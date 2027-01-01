#!/usr/bin/env python3
"""Runde 3D-Kabel (OBJ, NeoForge-Lader neoforge:obj): verlegtes Erdkabel und die drei Kabel-Gegenstände.

Aussehen: glatter, mattschwarzer Gummimantel in den Farbtönen der Power-Grid-Kabel (eigene Pixel), Enden wie bei
einem echten armierten Erdkabel stufenweise abgesetzt: Mantel, Stahldrahtbewehrung, Innenmantel, drei Adern.
Maße in Modellpixeln (16 = 1 Block). Jede Mantelfläche bekommt ihren Farbton nach der Lage zum Licht oben links.
Start ohne Argumente schreibt textures/block/cable_parts.png, models/block/cable_segment/*, models/item/*cable*.
"""
import json
import math
import os

from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'main', 'resources', 'assets', 'pghv')
SHEET_W, SHEET_H = 64, 32

# ------------------------------------------------------------------ Werkstoffe: je 8 Farbtöne dunkel -> hell
TONES = {
    'mantel': ['151412', '1d1b18', '25221e', '2d2a24', '35312a', '3f3a31', '4b453a', '5f584c'],
    'stahl': ['33393c', '454c4f', '586063', '6c7577', '828c8d', '9aa5a4', 'b3bebb', 'cdd6d2'],
    'ader': ['6b6b6b', '808080', '949494', 'a8a8a8', 'bcbcbc', 'd0d0d0', 'e6e6e6', 'ffffff'],
    'messing': ['592424', '724731', '8a5a3b', 'a87a48', 'cea05a', 'e4b763', 'f7cb6c', 'ffeb8c'],
    'muffe': ['1e2224', '272c2f', '30363a', '3a4145', '454d51', '525b5f', '616b6f', '757f82'],
    'daten': ['1f1a16', '2a241f', '352d27', '40372f', '4b4138', '574c41', '655a4d', '776c5e'],
}
ORIGIN = {'mantel': (0, 0), 'stahl': (16, 0), 'ader': (32, 0), 'messing': (48, 0), 'muffe': (0, 16), 'daten': (16, 16)}
# Muster je Tonzeile (2 x 16 Texel): '.' Grundton, '+' ein Ton heller, '-' ein Ton dunkler, '*' Aufdruck
PATTERN = {
    'mantel': ['....+.......-.....+....', '..-.......+.......-.....', '.+......-......+........', '.....-........+....-....',
               '...+.......-.......+....', '.........+........-.....', '.-......+.......-....+..', '......+.........-.......'],
    'stahl': ['####+###########', '================'],
    'ader': ['#+-=#+-=#+-=#+-=', '-=#+-=#+-=#+-=#+'],
    'messing': ['....+.......-...', '.-........+.....'],
    'muffe': ['..+......-......', '.......-.....+..'],
    'daten': ['+..-.+..-.+..-..', '..-.+..-.+..-.+.'],
}
CUT = [  # Schnittfläche 5 x 5
    'mmmmm',
    'mgagm',
    'mgggm',
    'magam',
    'mmmmm']


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def sheet():
    im = Image.new('RGBA', (SHEET_W, SHEET_H), rgb('2b2823'))
    for name, tones in TONES.items():
        ox, oy = ORIGIN[name]
        pat = PATTERN[name]
        for k in range(8):
            for r in range(2):
                line = pat[(2 * k + r) % len(pat)]
                for x in range(16):
                    c = line[(x + 5 * k) % 16 if name == 'mantel' else x % len(line)]
                    im.putpixel((ox + x, oy + 2 * k + r), rgb(tones[max(0, min(7, k + {'+': 1, '-': -1, '#': 2, '=': -2}.get(c, 0)))]))
    # Sonderzeilen: Meteraufdruck (Erdkabel) und blaue Kennlinie (Datenkabel), je 16 x 2
    for x in range(16):
        im.putpixel((48 + x, 16), rgb('655e51' if x in (3, 5, 6, 9, 11, 12) else '3b362d'))
        im.putpixel((48 + x, 17), rgb('3b362d' if x % 7 else '332f28'))
        im.putpixel((48 + x, 18), rgb('3c6391' if x % 4 < 2 else '40372f'))
        im.putpixel((48 + x, 19), rgb('40372f' if x % 4 else '352d27'))
    for y, line in enumerate(CUT):
        for x, c in enumerate(line):
            im.putpixel((32 + x, 16 + y), rgb({'m': '23201d', 'g': '6c6557', 'a': 'c9764f'}[c]))
    for i, c in enumerate(('b5342b', 'e0b02e', '3f6fae')):  # Kontakte rot, gelb, blau; Kennfaden
        for x in range(2):
            for y in range(2):
                im.putpixel((40 + 2 * i + x, 16 + y), rgb(c))
    return im


def mantle():
    """textures/block/cable_mantle.png: reiner Mantel, nur für die Abbaupartikel."""
    im = Image.new('RGBA', (16, 16))
    for y in range(16):
        for x in range(16):
            k = (3, 4, 5, 4)[y // 4] + {'+': 1, '-': -1}.get(PATTERN['mantel'][y % 8][x], 0)
            im.putpixel((x, y), rgb(TONES['mantel'][k]))
    return im


def hanging_data_cable():
    """textures/block/data_cable.png: Spalte = Fläche (0 oben, dann rundum), Spalte 1 = Kennlinie; rechts Wiederholung."""
    im = Image.new('RGBA', (16, 16))
    tones = (6, 5, 3, 2, 1, 2, 3, 5)
    for x in range(16):
        side = x % 8
        for y in range(16):
            c = PATTERN['daten'][side % 2][y]
            k = tones[side] + {'+': 1, '-': -1}.get(c, 0)
            im.putpixel((x, y), rgb('3c6391') if side == 1 and y % 4 < 2 else rgb(TONES['daten'][max(0, min(7, k))]))
    return im


# ------------------------------------------------------------------ Geometrie
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def mul(a, k): return tuple(x * k for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a):
    n = math.sqrt(dot(a, a)) or 1
    return mul(a, 1 / n)


def arc(p, d, turn, radius, deg=90, steps=5):
    """Bogen ab Punkt p in Richtung d, gedreht zur Richtung turn; liefert die Punkte ohne Startpunkt."""
    c = add(p, mul(turn, radius))
    out = []
    for i in range(1, steps + 1):
        a = math.radians(deg * i / steps)
        out.append(add(c, add(mul(turn, -radius * math.cos(a)), mul(d, radius * math.sin(a)))))
    return out


def resample(pts, step):
    """Gleichmäßige Stützpunkte auf einem Linienzug."""
    L = [0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + math.dist(a, b))
    n = max(1, round(L[-1] / step))
    out, j = [], 0
    for i in range(n + 1):
        s = L[-1] * i / n
        while j < len(L) - 2 and L[j + 1] < s:
            j += 1
        t = (s - L[j]) / ((L[j + 1] - L[j]) or 1)
        out.append(add(pts[j], mul(sub(pts[j + 1], pts[j]), t)))
    return out


class Mesh:
    def __init__(self, light):
        self.faces = []  # (Punkte, uv, Normale, Aderfarbe oder None)
        self.light = norm(light)

    def tone(self, n, base=0.0):
        return max(0, min(7, round(3.6 + base + 3.3 * dot(n, self.light))))

    def quad(self, P, uv, tint=None, n=None):
        n = n or norm(cross(sub(P[1], P[0]), sub(P[2], P[0])))
        self.faces.append((P, uv, n, tint))

    def strip_uv(self, mat, tone, u, length):
        ox, oy = ORIGIN[mat]
        u %= 16
        if u + length > 16:
            u = max(0, 16 - length)
        e = .03
        return ox + u + e, oy + 2 * tone + e, ox + min(16, u + length) - e, oy + 2 * tone + 2 - e

    def tube(self, pts, r, mat, sides=8, tint=None, caps=(None, None), base=0.0, taper=None, up=None, u=0.0, line=None):
        """Rundes Rohr entlang pts; r = Abstand der Flächen von der Achse (taper: eigener Radius je Punkt).
        line = (Fläche, Zeile): Aufdruck (0) bzw. Kennlinie (1) auf dieser Längsfläche."""
        T = [norm(sub(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)])) for i in range(len(pts))]
        for i in (0, -1):  # Endschnitte genau rechtwinklig, damit Nachbarblöcke ohne Fuge anschließen
            k = max(range(3), key=lambda j: abs(T[i][j]))
            if abs(T[i][k]) > .97:
                T[i] = tuple(math.copysign(1, T[i][k]) if j == k else 0.0 for j in range(3))
        ref = up or ((0, 0, 1) if abs(T[0][2]) < .8 else (0, 1, 0))
        N = norm(sub(ref, mul(T[0], dot(ref, T[0]))))
        rings = []
        for i, (p, t) in enumerate(zip(pts, T)):
            N = norm(sub(N, mul(t, dot(N, t))))  # Rahmen mitführen, damit sich das Rohr nicht verdreht
            B = cross(t, N)
            R = (taper[i] if taper else r) / math.cos(math.pi / sides)
            rings.append([add(p, add(mul(N, R * math.cos(a)), mul(B, R * math.sin(a))))
                          for a in (math.pi * (2 * k + 1) / sides for k in range(sides))])
        for i in range(len(pts) - 1):
            length = math.dist(pts[i], pts[i + 1])
            for k in range(sides):
                a, b = rings[i], rings[i + 1]
                P = [a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]]
                n = norm(cross(sub(P[2], P[0]), sub(P[3], P[1])))
                mid = mul(add(add(P[0], P[1]), add(P[2], P[3])), .25)
                if dot(n, sub(mid, mul(add(pts[i], pts[i + 1]), .5))) < 0:
                    P.reverse()
                    n = mul(n, -1)
                    a0 = 1
                else:
                    a0 = 0
                u1, v1, u2, v2 = self.strip_uv(mat, self.tone(n, base), u, length)
                if line and k == line[0]:
                    u1, u2 = u1 - ORIGIN[mat][0] + 48, u2 - ORIGIN[mat][0] + 48
                    v1, v2 = 16.03 + 2 * line[1], 17.97 + 2 * line[1]
                uv = [(u1, v1), (u1, v2), (u2, v2), (u2, v1)]
                self.quad(P, uv[::-1] if a0 else uv, tint, n)
            u += length
        for end, cap in zip((0, -1), caps):
            if cap:
                self.cap(rings[end], pts[end], mul(T[end], -1 if end == 0 else 1), cap, tint, base)
        return u

    def cap(self, ring, c, n, mat, tint, base):
        sides = len(ring)
        if mat == 'schnitt':
            R = max(math.dist(c, p) for p in ring)
            s = norm(sub(ring[0], c)); b = cross(n, s)
            uv = lambda p: (34.5 + 2.4 * dot(sub(p, c), b) / R, 18.5 - 2.4 * dot(sub(p, c), s) / R)
        else:
            u1, v1, u2, v2 = self.strip_uv(mat, self.tone(n, base), 3, 2)
            uv = lambda p: ((u1 + u2) / 2, (v1 + v2) / 2)
        for k in range(0, sides, 2):
            P = [c, ring[k], ring[(k + 1) % sides], ring[(k + 2) % sides]]
            if dot(cross(sub(P[1], P[0]), sub(P[2], P[0])), n) < 0:
                P = [P[0], P[3], P[2], P[1]]
            self.quad(P, [uv(p) for p in P], tint, n)

    def box(self, a, b, mat, base=0.0, tint=None, skip='', color=None):
        (x1, y1, z1), (x2, y2, z2) = a, b
        F = {'u': [(x1, y2, z1), (x1, y2, z2), (x2, y2, z2), (x2, y2, z1)], 'd': [(x1, y1, z2), (x1, y1, z1), (x2, y1, z1), (x2, y1, z2)],
             'n': [(x2, y2, z1), (x2, y1, z1), (x1, y1, z1), (x1, y2, z1)], 's': [(x1, y2, z2), (x1, y1, z2), (x2, y1, z2), (x2, y2, z2)],
             'w': [(x1, y2, z1), (x1, y1, z1), (x1, y1, z2), (x1, y2, z2)], 'e': [(x2, y2, z2), (x2, y1, z2), (x2, y1, z1), (x2, y2, z1)]}
        for f, P in F.items():
            if f in skip:
                continue
            n = norm(cross(sub(P[1], P[0]), sub(P[2], P[0])))
            if color is not None:
                x = 40 + 2 * color
                uv = [(x + .5, 16.5), (x + .5, 17.5), (x + 1.5, 17.5), (x + 1.5, 16.5)]
            else:
                u1, v1, u2, v2 = self.strip_uv(mat, self.tone(n, base), 2, max(.5, math.dist(P[1], P[2])))
                uv = [(u1, v1), (u1, v2), (u2, v2), (u2, v1)]
            self.quad(P, uv, tint, n)

    def merge(self, other):
        self.faces += other.faces

    def obj(self, lib):
        v, vt, vn, out = [], [], [], [f'mtllib {lib}']
        def idx(store, x):
            x = tuple(round(c, 5) + 0.0 for c in x)
            if x not in store[1]:
                store[1][x] = len(store[1]) + 1
            return store[1][x]
        V, VT, VN = (0, {}), (0, {}), (0, {})
        groups = {}
        for P, uv, n, tint in self.faces:
            groups.setdefault(tint, []).append(' '.join('%d/%d/%d' % (idx(V, mul(p, 1 / 16)), idx(VT, (t[0] / SHEET_W, t[1] / SHEET_H)), idx(VN, n))
                                                         for p, t in zip(P, uv)))
        for p in V[1]: out.append('v %g %g %g' % p)
        for p in VT[1]: out.append('vt %g %g' % p)
        for p in VN[1]: out.append('vn %g %g %g' % p)
        for tint, fs in sorted(groups.items(), key=lambda g: -1 if g[0] is None else g[0]):
            out.append('o %s' % ('kabel' if tint is None else f'ader{tint}'))
            out.append('usemtl %s' % ('kabel' if tint is None else f'ader{tint}'))
            out += ['f ' + f for f in fs]
        return '\n'.join(out) + '\n'


# ------------------------------------------------------------------ verlegtes Erdkabel
SUN = (-.35, .85, -.4)
R, Y = 2.2, 2.22
BEND = 5.0


def ground(pts, caps=(None, None), up=(0, 1, 0), line=None):
    m = Mesh(SUN)
    m.tube(pts, R, 'mantel', caps=caps, up=up, line=line, base=-.3)
    return m


def saddle(m):
    """Verzinkte Schelle quer über das Kabel (Kabel läuft entlang z), zwei Laschen mit Messingschraube."""
    m.tube([(8, Y, 7.1), (8, Y, 8.9)], R + .28, 'stahl', caps=('stahl', 'stahl'), up=(0, 1, 0), base=-.6)
    for s in (-1, 1):
        x1, x2 = sorted((8 + s * (R - .3), 8 + s * (R + 2.1)))
        m.box((x1, 0.02, 7.1), (x2, .75, 8.9), 'stahl', base=-.8, skip='d')
        c = 8 + s * (R + 1.25)
        m.box((c - .5, .75, 7.5), (c + .5, 1.15, 8.5), 'messing', skip='d')


def segments():
    N, E, S, W, U, D = (0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0), (0, 1, 0), (0, -1, 0)
    dirs = {'north': N, 'east': E, 'south': S, 'west': W, 'up': U, 'down': D}
    c = (8, Y, 8)
    edge = {k: ((8 + 8 * d[0], Y, 8 + 8 * d[2]) if d[1] == 0 else (8, 16 if d[1] > 0 else 0, 8)) for k, d in dirs.items()}
    out = {}
    # gerade Stücke
    for name, a, b in (('straight_ns', 'north', 'south'), ('straight_ew', 'west', 'east')):
        m = ground([edge[a], c, edge[b]], line=(0, 0))
        s = Mesh(SUN)
        if name == 'straight_ew':
            s2 = Mesh(SUN)
            swap = lambda p: (p[2], p[1], p[0])
            s.light = swap(s.light)
            saddle(s)
            for P, uv, n, t in s.faces:
                s2.faces.append(([swap(p) for p in P][::-1], uv[::-1], swap(n), t))
            m.merge(s2)
        else:
            saddle(s)
            m.merge(s)
        out[name] = m
    out['straight_ud'] = ground([(8, 0, 8), (8, 8, 8), (8, 16, 8)], up=(0, 0, 1))
    # Bögen in der Ebene
    for a, b in (('north', 'east'), ('east', 'south'), ('south', 'west'), ('west', 'north')):
        da, db = dirs[a], dirs[b]
        p = add(c, mul(da, BEND))
        out[f'bend_{a}_{b}'] = ground([edge[a], p] + arc(p, mul(da, -1), db, BEND, steps=6) + [edge[b]])
    # Bögen nach oben und unten
    for a in ('north', 'east', 'south', 'west'):
        da = dirs[a]
        p = add(c, mul(da, BEND))
        out[f'bend_{a}_up'] = ground([edge[a], p] + arc(p, mul(da, -1), U, BEND, steps=6) + [(8, 16, 8)])
        p = add(c, mul(da, Y))
        out[f'bend_{a}_down'] = ground([edge[a], p] + arc(p, mul(da, -1), D, Y, steps=5))
    # Abzweige und Enden: Muffe in der Mitte, einzelne Arme
    m = Mesh(SUN)
    for a, b in (((8, Y + .1, 4.2), (8, Y + .1, 11.8)), ((4.2, Y + .11, 8), (11.8, Y + .11, 8))):
        m.tube([a, b], R + .55, 'muffe', caps=('muffe', 'muffe'), up=(0, 1, 0))
    m.box((6.6, 4.4, 6.6), (9.4, 5.3, 9.4), 'messing', skip='d')
    out['joint'] = m
    for k, d in dirs.items():
        out[f'arm_{k}'] = ground([edge[k], (8, Y, 8)] if k not in ('up', 'down') else [edge[k], c], up=(0, 1, 0) if d[1] == 0 else (0, 0, 1))
        if d[1] == 0:
            out[f'end_{k}'] = ground([edge[k], add(c, mul(d, -2))], caps=(None, 'schnitt'))
        else:
            out[f'end_{k}'] = ground([edge[k], (8, 0.02 if d[1] > 0 else 2, 8)], caps=(None, 'schnitt'), up=(0, 0, 1))
    out['stub'] = Mesh(SUN)
    out['stub'].tube([(8, Y, 4.5), (8, Y, 11.5)], R, 'mantel', caps=('schnitt', 'schnitt'), up=(0, 1, 0))
    return out


def blockstate():
    K = ('north', 'east', 'south', 'west', 'up', 'down')
    exact = lambda *on: {k: ('true' if k in on else 'false') for k in K}
    parts = []
    def put(model, *when):
        parts.append({'when': when[0] if len(when) == 1 else {'OR': list(when)}, 'apply': {'model': f'pghv:block/cable_segment/{model}'}})
    put('stub', exact())
    for k in K:
        put(f'end_{k}', exact(k))
    put('straight_ns', exact('north', 'south'))
    put('straight_ew', exact('east', 'west'))
    put('straight_ud', exact('up', 'down'))
    for a, b in (('north', 'east'), ('east', 'south'), ('south', 'west'), ('west', 'north')):
        put(f'bend_{a}_{b}', exact(a, b))
    for a in K[:4]:
        put(f'bend_{a}_up', exact(a, 'up'))
        put(f'bend_{a}_down', exact(a, 'down'))
    from itertools import combinations
    put('joint', *[{k: 'true' for k in t} for t in combinations(K, 3)])
    for k in K:
        put(f'arm_{k}', *[{x: 'true' for x in (k,) + t} for t in combinations([o for o in K if o != k], 2)])
    return {'multipart': parts}


# ------------------------------------------------------------------ Gegenstände
LAMP = (-.5, .62, .6)


def bezier(p, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        k = ((1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3)
        out.append(tuple(sum(k[j] * p[j][d] for j in range(4)) for d in range(3)))
    return out


def item_underground():
    m = Mesh(LAMP)
    up, right, z = (0, 1, 0), (1, 0, 0), 8
    r, B = 2.3, 3.1
    a = (3.3, 2.6, z)
    p1 = add(a, (0, .6, 0))
    path = [a, p1] + arc(p1, up, right, B, steps=5)
    p2 = add(path[-1], (1.5, 0, 0))
    path += [p2] + arc(p2, right, up, B, steps=5)
    top = add(path[-1], (0, .5, 0))
    path.append(top)
    m.tube(path, r, 'mantel', caps=('mantel', 'mantel'), up=(0, 0, 1), base=.5)
    # abgesetztes Ende: Stahldrähte, Innenmantel, drei Adern
    y = lambda d: add(top, (0, d, 0))
    m.tube([y(-.2), y(2.3)], r - .95, 'mantel', caps=(None, 'mantel'), up=(0, 0, 1), base=1.2)
    for k in range(12):  # einzelne, leicht aufgebogene Stahldrähte
        w = math.pi * (2 * k + 1) / 12
        ring = lambda d, o: add(y(d), (o * math.cos(w), 0, o * math.sin(w)))
        m.tube([ring(-.2, r - .55), ring(.9, r - .5), ring(1.8, r - .05 + .25 * (k % 2))], .3, 'stahl', sides=4, caps=(None, 'stahl'),
               up=(math.cos(w), 0, math.sin(w)), base=.6)
    for i, (dx, dz) in enumerate(((-.85, -.1), (0, .55), (.85, -.1))):
        s = (-1, 0, 1)[i]
        pts = [add(y(2.3), (dx * .9, 0, dz)), add(y(3.1), (dx * 1.15, 0, dz)), add(y(4.1), (dx * 1.5 + .35 * s, 0, dz)), add(y(5.1), (dx * 1.5 + 1.0 * s, 0, dz))]
        m.tube(pts, .62, 'ader', sides=6, tint=i + 1, caps=(None, 'ader'), up=(0, 0, 1), base=.4)
    for i, (dx, dz) in enumerate(((-.95, -.2), (0, .6), (.95, -.2))):  # kurzes Ende unten
        m.tube([add(a, (dx, 0, dz)), add(a, (dx * 1.25, -1.7, dz))], .6, 'ader', sides=6, tint=i + 1, caps=(None, 'ader'), up=(0, 0, 1), base=.3)
    return m


def item_bare():
    m = Mesh(LAMP)
    line = resample(bezier([(2.0, 2.6, 8), (10.5, .8, 8), (5.5, 15.2, 8), (14.0, 13.4, 8)]), .8)
    n = len(line)
    for i in range(3):
        pts = []
        for j, p in enumerate(line):
            t = norm(sub(line[min(j + 1, n - 1)], line[max(j - 1, 0)]))
            side = cross((0, 0, 1), t)
            fray = max(0, 1 - min(j, n - 1 - j) / 2.6)
            a = 2 * math.pi * (i / 3 + min(max(j, 2), n - 3) * .8 / 6.6)
            o = 1.02 + .6 * fray
            pts.append(add(p, add(mul(side, o * math.cos(a)), (0, 0, o * (1 - .5 * fray) * math.sin(a)))))
        m.tube(pts, .95, 'ader', sides=6, tint=i + 1, caps=('ader', 'ader'), up=(0, 0, 1),
               taper=[.95 - .25 * max(0, 1 - min(j, n - 1 - j) / 2) for j in range(n)], base=.3)
    return m


def item_data():
    m = Mesh(LAMP)
    up, left, z = (0, 1, 0), (-1, 0, 0), 8
    B, r = 3.0, 1.55
    a = (12.2, 4.9, z)
    path = [a] + arc(a, up, left, B, steps=5)
    p2 = add(path[-1], (-2.4, 0, 0))
    path += [p2] + arc(p2, left, up, B, steps=5)
    m.tube(path, r, 'daten', caps=('daten', 'daten'), up=(0, 0, 1), line=(0, 1))
    for p, s in ((path[0], -1), (path[-1], 1)):
        y = lambda d: add(p, (0, s * d, 0))
        m.tube([y(-.6), y(.5)], r + .3, 'mantel', caps=('mantel', 'mantel'), up=(0, 0, 1))      # Knickschutz
        m.tube([y(.5), y(1.5)], r + .85, 'messing', caps=('messing', 'messing'), up=(0, 0, 1))     # Überwurfmutter
        m.tube([y(1.5), y(3.0)], r + .5, 'messing', caps=(None, 'mantel'), up=(0, 0, 1), base=-.7)  # Hülse
        for i, dx in enumerate((-1, 0, 1)):
            c = y(3.0)
            lo, hi = sorted((c[1], c[1] + s * 1.0))
            m.box((c[0] + dx - .35, lo, z - .1), (c[0] + dx + .35, hi, z + .6), 'ader', color=i)
    return m


DISPLAY = {
    'gui': {'rotation': [12, -18, 0], 'translation': [0, 0, 0], 'scale': [1, 1, 1]},
    'ground': {'rotation': [0, 0, 0], 'translation': [0, 2, 0], 'scale': [.55, .55, .55]},
    'fixed': {'rotation': [0, 180, 0], 'translation': [0, 0, 0], 'scale': [1, 1, 1]},
    'head': {'rotation': [0, 180, 0], 'translation': [0, 13, 7], 'scale': [1, 1, 1]},
    'thirdperson_righthand': {'rotation': [0, -90, 40], 'translation': [0, 4, 1.5], 'scale': [.75, .75, .75]},
    'thirdperson_lefthand': {'rotation': [0, 90, -40], 'translation': [0, 4, 1.5], 'scale': [.75, .75, .75]},
    'firstperson_righthand': {'rotation': [0, -20, 8], 'translation': [-1.2, 3.6, -1], 'scale': [.5, .5, .5]},
    'firstperson_lefthand': {'rotation': [0, -20, 8], 'translation': [-1.2, 3.6, -1], 'scale': [.5, .5, .5]},
}
ITEMS = {'underground_cable': item_underground, 'bare_cable': item_bare, 'data_cable': item_data}


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', newline='\n') as f:
        f.write(text)


def main():
    sheet().save(os.path.join(ROOT, 'textures', 'block', 'cable_parts.png'))
    mantle().save(os.path.join(ROOT, 'textures', 'block', 'cable_mantle.png'))
    hanging_data_cable().save(os.path.join(ROOT, 'textures', 'block', 'data_cable.png'))
    mtl = 'newmtl kabel\nmap_Kd #0\n'
    write(f'{ROOT}/models/block/cable_segment/cable.mtl', mtl)
    write(f'{ROOT}/models/item/cable/cable.mtl', mtl + ''.join(f'\nnewmtl ader{i}\nmap_Kd #0\nneoforge_TintIndex {i}\n' for i in (1, 2, 3)))
    for name, m in segments().items():
        write(f'{ROOT}/models/block/cable_segment/{name}.obj', m.obj('cable.mtl'))
        write(f'{ROOT}/models/block/cable_segment/{name}.json', json.dumps({
            'parent': 'minecraft:block/block', 'loader': 'neoforge:obj', 'model': f'pghv:models/block/cable_segment/{name}.obj',
            'textures': {'0': 'pghv:block/cable_parts', 'particle': 'pghv:block/cable_mantle'}}, indent=2) + '\n')
    write(f'{ROOT}/blockstates/cable_segment.json', json.dumps(blockstate(), indent=2) + '\n')
    for name, f in ITEMS.items():
        write(f'{ROOT}/models/item/cable/{name}.obj', f().obj('cable.mtl'))
        write(f'{ROOT}/models/item/{name}.json', json.dumps({
            'loader': 'neoforge:obj', 'model': f'pghv:models/item/cable/{name}.obj', 'gui_light': 'front',
            'textures': {'0': 'pghv:block/cable_parts', 'particle': 'pghv:block/cable_mantle'}, 'display': DISPLAY}, indent=2) + '\n')


if __name__ == '__main__':
    main()
