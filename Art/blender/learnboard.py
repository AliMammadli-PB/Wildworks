"""The learning board in the player's house (GenesisLearn.cpp): planks in a dark frame, sheets of drawings pinned to them, twine from one to the next, a narrow shelf with charcoal.
  blender -b --factory-startup -P Art/blender/learnboard.py [-- LearnBoard]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_LearnBoard.glb and its icon.
112 x 84 cm, 13 deep. Its back lies at X 0, its middle at the origin, it looks along +X; Y to the right of whoever stands before it, Z up, centimetres. The sheets come from
learnsheets.py; the wood is Poly Haven's (CC0), all shapes and drawings are our own."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from housethings import *
from power import turned
from learnsheets import SHEETS, WIDE, TALL, places
pieces.clear()
def sheets(): p = ROOT / 'Art/genesis/drawings/Learn.jpg'; return once('learnsheets', lambda: surface('LearnSheets', picture(p), k=.88)), {n: (x / WIDE, 1 - (y + h) / TALL, w / WIDE, h / TALL) for n, (x, y, w, h) in places().items()}
def pinned(mat, rect, name, y, z, turn, on=3.0, pins=((-1, 1), (1, 1))): # a sheet on the boards: held above, loose below
    w, h = SHEETS[name]; n = 8; s = rnd(0, 99); lift_ = lambda u, v: .18 + 1.5 * max(0, .75 - v) ** 2 * (.5 + abs(u - .5) * 2.2) + .16 * noise.noise((u * 3 + s, v * 3, 0)); c, q = cos(turn), sin(turn); u0, v0, du, dv = rect
    V = [(on + lift_(i / n, j / n), y + (i / n - .5) * w * c - (j / n - .5) * h * q, z + (i / n - .5) * w * q + (j / n - .5) * h * c) for j in range(n + 1) for i in range(n + 1)]; F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    B = len(V); V += [(x - .06, a, b) for x, a, b in V]; F += [tuple(B + k for k in f[::-1]) for f in F]     # it has a back
    parts.append(mesh('sheet', V, F, mat, [(u0 + (k % B % (n + 1)) / n * du, v0 + (k % B // (n + 1)) / n * dv) for f in F for k in f])); out = []
    for a, b in pins: p = Vector((on + .35, y + a * (w / 2 - 1.5) * c - b * (h / 2 - 1.2) * q, z + a * (w / 2 - 1.5) * q + b * (h / 2 - 1.2) * c)); ball(p + Vector((.5, 0, 0)), .62, tint('Pin', (.30, .055, .035), .45)); rod(p - Vector((1, 0, 0)), p + Vector((.4, 0, 0)), .14, iron()); out.append(p + Vector((.62, 0, 0)))
    return out
def ball(at, r, mat): n, m = 10, 6; V = [Vector(at) + Vector((cos(pi * j / m) * r, sin(pi * j / m) * cos(2 * pi * i / n) * r, sin(pi * j / m) * sin(2 * pi * i / n) * r)) for j in range(m + 1) for i in range(n)]; parts.append(mesh('ball', V, [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(m) for i in range(n)], mat, [(0, 0)] * (4 * n * m)))
def twine(a, b, sag): a, b = Vector(a), Vector(b); pipe([a.lerp(b, t / 14) + Vector((.25 * sin(pi * t / 14), 0, -sag * 4 * (t / 14) * (1 - t / 14))) for t in range(15)], .17, tint('Twine', (.36, .070, .045), .9), 6, (.3, 8))

@piece('LearnBoard')
def f():
    WOOD['Plank'] = ('brown_planks_03', False, P2, 200, (1.20, .98, .74), .12); HW, HH = 56, 42
    for y, d in widths(-HW + 4, HW - 4, 17.4): board((1.7, y, -HH + 3), (1.7, y, HH - 3), d - .35, 2.3, (1, 0, 0), 'Plank', .35, .12)
    for z in (-26, 26): board((.35, -HW + 4, z), (.35, HW - 4, z), 40 if z < 0 else 48, .5, (1, 0, 0), 'Frame', .1, 0)     # behind the joints, or the wall shines through them
    for s in (-1, 1): hewn((2.6, s * (HW - 2.9), -HH), (2.6, s * (HW - 2.9), HH), 5.8, 5.0, (1, 0, 0), 'Frame', wave=.25)
    hewn((2.9, -HW - 1.5, HH - 2.9), (2.9, HW + 1.5, HH - 2.9), 6.0, 5.4, (1, 0, 0), 'Frame', wave=.25)
    for y in (-HW + 2.9, HW - 2.9): [rod((4.6, y + a, HH - 2.9 + b), (6.0, y + a, HH - 2.9 + b), .55, iron()) for a, b in ((-1.1, 1.0), (1.1, -1.0))]
    board((6.4, -HW - 1.5, -HH + 1.2), (6.4, HW + 1.5, -HH + 1.2), 12.6, 2.6, (0, 0, 1), 'Fresh', .5, .1)      # the shelf, a lath before it so that nothing rolls off
    board((12.4, -HW - 1, -HH + 3.4), (12.4, HW + 1, -HH + 3.4), 2.4, .9, (1, 0, 0), 'Frame', .2, .05)
    mat, at = sheets(); hold = {}
    for name, y, z, turn in (('gears', -35.5, 14.5, .035), ('mill', -8.5, 16.5, -.03), ('panel', 17.2, 25.5, .04), ('belt', 32, 7.5, -.035), ('kiln', -39.5, -18.5, -.05), ('wire', -13, -11.5, .05), ('tally', 6.5, -13.5, -.10)): hold[name] = pinned(mat, at[name], name, y, z, turn, pins=((0, 1),) if name == 'tally' else ((-1, 1), (1, 1)))
    [twine(hold[a][i], hold[b][j], g) for a, i, b, j, g in (('kiln', 1, 'wire', 0, 1.6), ('wire', 1, 'panel', 0, 2.2), ('panel', 1, 'belt', 1, 1.2), ('gears', 1, 'mill', 0, .7), ('mill', 1, 'panel', 0, .8))]
    # on the shelf: a clay cup with charcoal and a brush of twigs, a coil of twine, two lumps of ore, a stub of a candle
    z = -HH + 2.6; k = len(parts); cup = tint('Cup', (.24, .098, .052), .85); turned((6.6, 30, z), [(3.0, 0), (3.5, .6), (3.7, 4), (3.4, 7.6), (3.7, 8.4), (3.2, 8.5), (3.0, 7.6), (3.1, 1)], cup, n=22)
    for a, l in ((.3, 15), (1.6, 13.4), (2.9, 14.6), (4.4, 12.6), (5.5, 15.8)): p = Vector((6.6 + 1.6 * cos(a), 30 + 1.6 * sin(a), z + 1.4)); hewn(p, p + Vector((1.1 * cos(a), 2.3 * sin(a), l)), .8, .8, (1, 0, 0), 'Split', wave=.06) if l > 13 else pipe([p, p + Vector((.9 * cos(a), 1.8 * sin(a), l))], .45, tint('Coal', (.018, .017, .016), .9), 7, (.3, 9))
    for i in range(7): r = 3.1 + .28 * (i % 2); pipe([(6.6 + r * cos(q), 14 + r * sin(q), z + .55 + i * .62) for q in [2 * pi * j / 20 for j in range(21)]], .42, tint('Hemp', (.24, .17, .09), .95), 6, (.3, 8))
    for y, x, r, c in ((-20, 6.4, 3.1, (.045, .105, .075)), (-27, 7.4, 2.3, (.10, .042, .026))):
        V, F = [], []; n, m = 14, 9
        for j in range(m + 1):
            for i in range(n): d = Vector((sin(pi * j / m) * cos(2 * pi * i / n), sin(pi * j / m) * sin(2 * pi * i / n), cos(pi * j / m))); q = r * (1 + .42 * noise.noise(d * 1.7 + Vector((y, 0, 0))) + .16 * noise.noise(d * 5 + Vector((0, y, 0)))); V.append(Vector((x, y, z + r * .72)) + Vector((d.x * q, d.y * q * 1.15, d.z * q * .78)))
        parts.append(mesh('ore', V, [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for j in range(m) for i in range(n)], tint(f'Ore{r}', c, .75), [(0, 0)] * (4 * n * m), False))
    turned((6.4, -43, z), [(4.4, 0), (4.6, .5), (4.4, .9), (2.2, .7)], cup, n=22); turned((6.4, -43, z + .6), [(1.9, 0), (1.95, 4.6), (1.6, 5.4), (.9, 5.0), (.2, 4.9)], tint('Wax', (.60, .50, .32), .55), n=16); pipe([(6.4, -43, z + 5.4), (6.5, -42.9, z + 6.9)], .16, tint('Coal', (.018, .017, .016), .9), 5, (.3, 9))
    split_(); join_tints()

if __name__ == '__main__':
    run(()); import json; p = OUT / 'models.json'; d = json.loads(p.read_text(encoding='utf-8'))
    for o in finished: d[o.name[3:]] = {'place': "on a wall of the player's house, hung there by GenesisLearn.cpp", 'bump': 'none', 'axe': False, 'note': 'its back at X 0, its middle at the origin, it looks along +X', 'triangles': sum(len(f.vertices) - 2 for f in o.data.polygons)}
    dump = lambda v: json.dumps(v, ensure_ascii=False); p.write_text('{\n' + ',\n'.join(f' {dump(k)}: {dump(v)}' for k, v in d.items()) + '\n}\n', encoding='utf-8')
