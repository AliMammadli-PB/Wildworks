"""What the company left on the dry pan: the tower over the well with its floor and winch; and the column that carries the player's platforms.
  python Art/blender/rig.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
RigTower: the origin is on the ground under the middle of the tower, its stair goes down along +X; the floor is 230 high. Column: one metre, from 0 down to -100; the game stretches
it to the ground, so nothing on it may look wrong when it is ten times as long. Our own shapes under CC0 photographs. X forward, Y left, Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lakehouse import *
from bridge import steps, ring_of
from island import disc
from power import grey, rubber
from places import yellow_old
pieces.clear()

FL, TOP, B0, B1 = 230., 2050., 250., 62.      # the floor; the crown; half the foot of the tower, half its head
paint_, rust_, dark_ = (lambda: rusty('RigGrey', (128, 134, 130), .56, 1024)), (lambda: rusty('RigFrame', (120, 46, 32), .58, 1024)), bare
def corner(k, z): sx, sy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[k % 4]; h = B0 + (B1 - B0) * (z - FL) / (TOP - FL); return Vector((sx * h, sy * h, z))
def el(a, b, w, mat, t=1.): # an L of rolled steel in any direction, its edge outwards from the middle of the tower
    a, b = Vector(a), Vector(b); way = (b - a).normalized(); out = ((a + b) / 2); out.z = 0; out = (out - way * out.dot(way)); out = out.normalized() if out.length > 1 else way.orthogonal().normalized(); s = way.cross(out).normalized()
    p, q = (-out + s).normalized(), (-out - s).normalized()
    for d, n in ((p, q), (q, p)): V = [e + d * u * w + n * v * t for e in (a, b) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]; F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)]; solid(V, F if d.cross(n).dot(way) > 0 else [f_[::-1] for f_ in F], mat)
def beam(a, b, h, w, mat): # a rolled girder: web and two flanges, level
    a, b = Vector(a), Vector(b); L = (b - a).length; m = len(parts); box((0, 0, h / 2 - 1), (L, w, 2), mat); box((0, 0, 1 - h / 2), (L, w, 2), mat); box((0, 0, 0), (L, 1.6, h - 4), mat); turn = math.atan2(b.y - a.y, b.x - a.x); moved(m, T(*((a + b) / 2), turn))

@piece('RigTower')
def f():
    p, r, b, wd = paint_(), rust_(), dark_(), 'Grey'; con = conc()
    # four footings, legs of the floor, girders
    for sx in (-1, 1):
        for sy in (-1, 1): soften(box((sx * 250, sy * 250, -30), (110, 110, 92), con), 3); beam_post((sx * 250, sy * 250, 14), FL - 34, r)
        for a, c in (((sx * 250, -250, 20), (sx * 250, 250, FL - 40)), ((sx * 250, 250, 20), (sx * 250, -250, FL - 40)), ((-250, sx * 250, 20), (250, sx * 250, FL - 40)), ((250, sx * 250, 20), (-250, sx * 250, FL - 40))): el(a, c, 8, r, 1.2)
    for y in (-330, -250, -100, 100, 250, 330): beam((-345, y, FL - 20), (345, y, FL - 20), 26, 15, r)
    for x in (-340, 340): beam((x, -338, FL - 20), (x, 338, FL - 20), 26, 15, r)
    # the floor of thick planks, some gone; a steel plate with the hole in the middle; oil
    for x, d in widths(-352, 352, 24):
        for y0, y1 in ((-344, rnd(-20, 40)), (None, 344)):
            y0 = last if y0 is None else y0; last = y1
            if abs(x) < 80 and y0 < 80 and y1 > -80: [board((x, s * 80, FL - 3.5), (x, s * 344, FL - 3.5), d - .7, 6, (0, 0, 1), 'Floor', .8, .5) for s in (-1, 1)] if y1 == 344 else None; continue
            if random.random() < .05 and abs(x) > 120: continue
            board((x, y0 + .4, FL - 3.5), (x, y1 - .4, FL - 3.5), d - .7, 6, (0, 0, 1), 'Floor', .8, .5)
    round_wall(0, (-80, 80), -80, -18, [], (FL - 4, FL), b); round_wall(0, (-80, 80), 18, 80, [], (FL - 4, FL), b); [slab((-18, 18), sorted((s * 18, s * 80)), (FL - 4, FL), b, 250) for s in (-1, 1)]
    turned((0, 0, FL), [(46, 0), (46, 9), (43, 12), (20, 12), (16, 12), (16, 2)], p, n=36); [bolt((cos(a) * 36, sin(a) * 36, FL + 12), (0, 0, 1), 2.) for a in [i * pi / 5 for i in range(10)]]
    # below: the well's head with its wheels, and what has run out of it
    for z, q in ((-10, 26), (28, 34), (36, 34), (84, 34), (92, 34), (140, 30)): turned((0, 0, z), [(q, 0), (q, 7)], b, n=24)
    turned((0, 0, -10), [(17, 0), (17, 172), (12, 176), (12, 236)], p, n=20)
    for z, a in ((62, 0), (112, pi / 2)):
        w = Vector((cos(a), sin(a), 0)); rod(Vector((0, 0, z)) - w * 62, Vector((0, 0, z)) + w * 62, 7, p, 12); [flange(Vector((0, 0, z)) + w * s * 40, w, 14) for s in (-1, 1)]
        for s in (-1, 1): c = Vector((0, 0, z)) + w * s * 74; u = Vector((-w.y, w.x, 0)); rod(c - w * s * 12, c, 2, b, 8); ring_of(c, u, (0, 0, 1), 19, 1.8, red_()); [rod(c, c + (u * cos(t) + Vector((0, 0, 1)) * sin(t)) * 19, 1.2, red_(), 6) for t in [i * pi / 2.5 for i in range(5)]]
    disc(lambda x, y, t: 1.6 - 2.6 * t ** 4 + .4 * noise.noise(Vector((x / 30, y / 30, 1))), 190, once('oilblack', lambda: flat('OilBlack', (.012, .010, .008), .08)), 48, 12, 100.)
    # the tower: legs, rings and crosses, closer to each other the higher
    Z = [FL]; k = 0
    while Z[-1] < TOP - 60: Z.append(min(TOP, Z[-1] + 250 * .93 ** k)); k += 1
    Z[-1] = TOP
    for i, (z0, z1) in enumerate(zip(Z, Z[1:])):
        for k in range(4):
            el(corner(k, z0), corner(k, z1), 15 - i * .55, r, 1.8); el(corner(k, z1), corner(k + 1, z1), 9 - i * .3, r, 1.)
            if k == 3 and i == 0: continue       # open towards the stair
            if (k + i) % 7 != 5: el(corner(k, z0), corner(k + 1, z1), 7 - i * .2, r, .9)
            if (k * 2 + i) % 9 != 4: el(corner(k + 1, z0), corner(k, z1), 7 - i * .2, r, .9)
        [box(corner(k, z1) * 1. - Vector((math.copysign(4, corner(k, z1).x), math.copysign(4, corner(k, z1).y), 0)), (22 - i, 22 - i, 20 - i), r) for k in range(4)]
    # the crown with its wheels; the block that hangs in the lines, and the hook
    for s in (-1, 1): beam((-86, s * 34, TOP + 12), (86, s * 34, TOP + 12), 22, 12, p); beam((s * 64, -84, TOP + 12), (s * 64, 84, TOP + 12), 22, 12, p)
    for y in (-22, -8, 8, 22): turned((0, y - 4, TOP + 40), [(4, 0), (37, 0), (33, 2), (33, 6), (37, 8), (4, 8)], b, (0, 1, 0), 28)
    rod((0, -46, TOP + 40), (0, 46, TOP + 40), 4, b, 12); [box((0, s * 40, TOP + 32), (30, 6, 34), p) for s in (-1, 1)]; [rod((s * 80, -80, TOP + 22), (s * 80, 80, TOP + 22), 0.1, p, 3) for s in ()]; fence([(-88, -88, TOP + 23), (88, -88, TOP + 23), (88, 88, TOP + 23), (-88, 88, TOP + 23), (-88, -88, TOP + 23)], yellow_old(), 90, gone=.1)
    hz = 1120.; o = Vector((6, 0, hz)); [box(o + Vector((0, s * 21, 0)), (52, 4, 92), yellow_old()) for s in (-1, 1)]; [turned(o + Vector((0, y - 4, 14)), [(4, 0), (29, 0), (26, 2), (26, 6), (29, 8), (4, 8)], b, (0, 1, 0), 24) for y in (-12, 0, 12)]; soften(box(o + Vector((0, 0, -52)), (34, 40, 22), yellow_old()), 2)
    rod(o + Vector((0, 0, -62)), o + Vector((0, 0, -88)), 5, b, 12); pipe([o + Vector((sin(a) * 17, 0, -106 + cos(a) * 17)) for a in [i * pi / 10 - .2 for i in range(17)]], lambda t: 6.2 - 3.4 * t, b, 10, (.2, 100)); cab = rusty('Cable', (70, 66, 60), .5, 1024)
    [rod((s * 29 + 6 * (1 if 1 else 0) - 6 * 0, y, hz + 14), (s * 33, y * 1.8, TOP + 40), .9, cab, 5) for y in (-12, 0, 12) for s in (-1, 1)]
    pipe([(-37, -22, TOP + 40), (-120, -10, 900), (-228, 0, FL + 78)], .9, cab, 5, (.1, 40)); pipe([(37, 22, TOP + 40), (150, 150, 1100), (228, 236, FL + 40)], .9, cab, 5, (.1, 40))
    # the board of the man up there, pipes leaning against it
    mz = 1230.; h = B0 + (B1 - B0) * (mz - FL) / (TOP - FL); [board((-h - 58 + i * 21, -h, mz), (-h - 58 + i * 21, h, mz), 20, 5, (0, 0, 1), wd, .6, .5) for i in range(4)]; [el((-h - 66, s * h, mz - 5), (-h + 40, s * h, mz - 5), 8, r) for s in (-1, 1)]; [el((-h - 60, s * h, mz - 6), (-h + 2, s * h, mz - 100), 6, r) for s in (-1, 1)]; fence([(-h + 20, -h - 3, mz + 3), (-h - 66, -h - 3, mz + 3), (-h - 66, h + 3, mz + 3), (-h + 20, h + 3, mz + 3)], yellow_old(), 92, gone=.08)
    [rod((-h + 26, -40 + i * 13, mz + 4), (-h + 66, -40 + i * 13, mz + 4), 1.6, b, 6) for i in range(7)]
    for i in range(6): a = Vector((-150 + (i % 2) * 14, -60 + i * 14, FL + 1)); e = Vector((-h + 40 + (i % 2) * 9, -34 + i * 13, mz + 92 + rnd(-9, 9))); rod(a, e, 5.4, b, 10); [turned(a + (e - a) * q, [(5.4, -9), (7, -7), (7, 7), (5.4, 9)], b, (e - a), 12) for q in (.33, .66, .985)]
    # irons to climb by, up one leg, in a cage of hoops
    for i in range(int((TOP - FL) / 31)): z = FL + 24 + i * 31; c = corner(2, z); d = Vector((-c.x, 0, 0)).normalized(); rod(c + d * 12 + Vector((0, -7, 0)), c + d * 52 + Vector((0, -7, 0)), 1.2, b, 5)
    [rod(corner(2, FL + 10) + Vector((q, -7, 0)), corner(2, TOP - 6) + Vector((q, -7, 0)), 1.9, b, 6) for q in (12, 52)]
    # the winch in its frame, with its brake; a bench of tools; the tongs that hang from a line
    x = -228.; [box((x, s * 74, FL + 46), (96, 8, 92), p) for s in (-1, 1)]; rod((x, -112, FL + 58), (x, 104, FL + 58), 6, b, 14); turned((x, -62, FL + 58), [(44, 0), (44, 5), (25, 5.4), (25, 118), (44, 119), (44, 124)], p, (0, 1, 0), 32)
    pipe([(x + cos(a) * (26.4 + (1.6 if a > 80 else 0)), -55 + ((a if a <= 80 else 160 - a) * 1.8 / (2 * pi) * 4.6), FL + 58 + sin(a) * (26.4 + (1.6 if a > 80 else 0))) for a in [i * pi / 8 for i in range(int(110 / pi * 8))]], 1., cab, 5, (.1, 40)); turned((x, 82, FL + 58), [(38, 0), (38, 12), (30, 12), (30, 2)], b, (0, 1, 0), 28); ring_of((x, 88, FL + 58), (1, 0, 0), (0, 0, 1), 40, 2.2, red_())
    pipe(path((x + 30, 92, FL + 30), (x + 56, 96, FL + 44), (x + 74, 96, FL + 96), (x + 82, 96, FL + 132), n=5), 2.2, red_(), 8, (.1, 60)); [soften(box((x - 4, s * 74, FL + 97), (104, 12, 6), p), 1.) for s in (-1, 1)]; soften(box((x - 20, -150, FL + 38), (120, 56, 76), rusty('MotorGreen', (54, 74, 62), .42, 1024)), 4); [box((x - 20 - 44 + i * 9.6, -120.6, FL + 38), (2, 3, 60), b) for i in range(10)]; turned((x - 46, -150, FL + 76), [(6, 0), (6, 54), (8, 55), (8, 58)], b, n=14)
    n = len(parts); [soften(box((q * 30, 0, 0), (62, 9, 15), b), 2) for q in (0, 1)]; pipe([(58 + 15 * cos(a), 15 * sin(a), 0) for a in [i * pi / 9 + .5 for i in range(14)]], 4.4, b, 8, (.2, 60)); moved(n, T(96, 96, FL + 118, 2.4, .16)); pipe([(82, 108, FL + 122), (110, 120, 900), corner(0, 1000)], .8, cab, 5, (.1, 40))
    # the rail, a hut of tin for the shift, its sign; the stair, a slide for the pipes
    fence([(348, -62, FL), (348, -342, FL), (-348, -342, FL)], yellow_old(), 108, gone=.06); fence([(-348, 342, FL), (348, 342, FL), (348, 62, FL)], yellow_old(), 108, gone=.06); fence([(-348, -342, FL), (-348, 150, FL)], yellow_old(), 108, gone=.1)
    hut(); steps((352 + 9 * 25, 0, 2), (-1, 0, 0), FL - 2, 10, 25, 104, p)
    plate_(Vector((349.5, 200, FL + 62)))
    for i in range(3): rod((-90 + i * 26, 352, FL - 8), (-130 + i * 26, 640, 14), 6, b, 10)
    [box((-86, y, z), (110, 10, 10), r) for y, z in ((400, FL - 50), (560, FL - 158))]; [rod((-60 + i * 15 + rnd(-3, 3), 480, 11 + (0 if i < 5 else 11)), (-66 + i * 15 + rnd(-3, 3), 900 + rnd(-30, 30), 11 + (0 if i < 5 else 11)), 5.4, b, 10) for i in (3, 4, 6, 7, 8, 9)]
def beam_post(at, top, mat): # an upright girder
    x, y, z = at; [box((x + s * 13, y, (z + top) / 2), (2, 28, top - z), mat) for s in (-1, 1)]; box((x, y, (z + top) / 2), (26, 1.8, top - z), mat); box((x, y, z + 1.5), (44, 44, 3), mat); [bolt((x + a * 17, y + c * 17, z + 3), (0, 0, 1), 2.) for a in (-1, 1) for c in (-1, 1)]
def plate_(at): n = len(parts); plate_x(0, 0, 0, 118, 66, sign('RigSign', 118, 66, (('QUYU 07', .15), ('ODLA İŞLƏMƏK', .075), ('QADAĞANDIR', .075)), (222, 214, 190), (150, 30, 24), 768, (150, 30, 24))); moved(n, T(at.x + 5, at.y, at.z))
def hut(): # corrugated sheets on a frame, open towards the well
    x0, x1, y0, y1, h = -344., -150., 168., 338., 214.; t = tin(); fr = rust_()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): el((x, y, FL), (x, y, FL + h - (18 if y < 200 else 0)), 7, fr)
    for i in range(3): wavy((x0 + i * 65, y1 + 2, FL + 2), (1, 0, 0), (0, 0, 1), h - 6, 67, t); 
    for i in range(3): wavy((x0 - 2, y1 - i * 57, FL + 2), (0, -1, 0), (0, 0, 1), h - 8 - 6 * i, 59, t)
    for i in range(3): i != 1 and wavy((x1 + 2, y0 + i * 57, FL + (2 if i else 2)), (0, 1, 0), (0, 0, 1), h - 20 + 6 * i, 59, t)
    for i in range(4): wavy((x0 - 14 + i * 56, y0 - 16, FL + h - 16), (1, 0, 0), (0, y1 - y0 + 34, 20), y1 - y0 + 36, 60, t)
    board((x0 + 10, y1 - 26, FL + 78), (x1 - 40, y1 - 26, FL + 78), 40, 4, (0, 0, 1), 'Floor', .7, .3); [rod((x, y1 - 40, FL), (x, y1 - 40, FL + 76), 2, bare(), 8) for x in (x0 + 20, x1 - 52)]
    n = len(parts); [gauge_(0, -26 + i * 18, 0, 7.4, (2.4, .5, 1.7, 2.9)[i]) for i in range(4)]; box((-1.6, 1, 0), (3, 84, 24), green_()); moved(n, T(x0 + 70, y1 - 3, FL + 132, -pi / 2)); log((x0 + 60, y1 - 78, FL), (x0 + 60, y1 - 78, FL + 44), 15)
    turned((x1 - 70, y1 - 24, FL + 80), [(3.6, 0), (4, .4), (4, 8), (3.7, 8), (3.7, .8), (.1, .8)], rusty('MugTin', (150, 150, 140), .28, 1024), n=20); [turned((x0 + 24 + i * 15, y1 - 22, FL + 80), [(6, 0), (6, 15), (5, 17)], rusty('TinRed', (140, 52, 40), .3, 1024), n=16) for i in range(2)]

@piece('Column')
def f(): # an H of rolled steel with its paint run down in long streaks; stretched downwards by the game, so it has no feature that shows it
    g = rusty('Girder', (66, 88, 74), .34)
    for s in (-1, 1): soften(box((s * 24, 0, -50), (4, 56, 100), g), .5)
    box((0, 0, -50), (44, 5, 100), g)
    for s in (-1, 1):
        for y in (-1, 1): box((s * 21, y * 4.2, -50), (3.6, 3.6, 100), g)      # the round where web and flange meet

if __name__ == '__main__': run(('Rig',))
