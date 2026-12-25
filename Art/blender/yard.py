"""The tall and the late: refinery, wind turbine, pylon, sawyer's stand, drone and its deck, the box where chips grow, the small star. Of the same parts as works.py and plant.py.
  blender -b -P Art/blender/yard.py [-- names]       Writes Art/genesis/works/GX_<Name>.glb; then Tools/works_import.py
Moving parts turn about their own origin: Rotor about X, Blades and Grab about Z."""
import subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from plant import *

pieces.clear()

def rail(pts, z, h=96, mat='yellow', gap=None): # posts at the points, two bars and a board for the feet
    p = [Vector((*q, z)) for q in pts]; [tube([q, q + Vector((0, 0, h))], 1.5, S(mat), 7) for q in p]
    for k in (h * .5, h): tube([q + Vector((0, 0, k)) for q in p], 1.5, S(mat), 7)
    for a, b in zip(p, p[1:]): strut(a + Vector((0, 0, 4)), b + Vector((0, 0, 4)), sq(.6, 8), S(mat))
def cage(at, yaw, z0, z1): # hoops round a ladder; the ladder's own place, as given to ladder()
    q = len(parts); U = [(0, 10), (12, 18), (28, 15), (35, 0), (28, -15), (12, -18), (0, -10)]; n = max(1, round((z1 - z0) / 52))
    [tube([(u, v, z0 + (z1 - z0) * i / n) for u, v in U], .9, S('yellow'), 5) for i in range(n + 1)]; [strut((u, v, z0), (u, v, z1), sq(2, .5), S('yellow')) for u, v in U[1:-1]]; set_down(q, (*at, 0), yaw)

def hoop(at, prof, mat, n=72): # a ring with this closed profile [(radius, z)], no lids
    k = len(prof); return mesh([(at[0] + a * cos(2 * pi * i / n), at[1] + a * sin(2 * pi * i / n), at[2] + z) for i in range(n) for a, z in prof], [(i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(n) for j in range(k)], mat, .7)

# ---- oil into fuel and plastic: two columns with decks, a drum, a cooler; the flare
@piece('Refinery', 4096)
def f():
    base(134, 134, 12, 'zinc', deck='dark'); A, B = (-24, 22), (34, -30)
    for (x, y), r, foot, top, mat in ((A, 25, 47, 613, 'white'), (B, 19, 39, 361, 'zinc')):
        lathe((x, y, 12), [(r + 6, 0), (r + 6, 3), (r + 3, 3), (r + .4, foot - 12)], S('dark'), 'z', 48); ring((x, y, 15), 'z', r + 4.4, 12, b=1.2); [box((x + (r + 3) * cos(a), y + (r + 3) * sin(a), 20), (5, 1.2, 12), S('dark'), (0, 0, a)) for a in [2 * pi * i / 12 for i in range(12)]]
        z = foot; k = 0
        while z < top - 2: # sheets of cladding, one over the other
            h = min(47 + 11 * (k % 3), top - z); lathe((x, y, z), [(r, 0), (r, h), (r + .5, h - 1.6)][:2], S(mat), 'z', 48); lathe((x, y, z + h - 1), [(r, 0), (r + .8, .3), (r + .8, 2.2), (r, 2.5)], S('steel' if k % 2 else mat), 'z', 48); [lathe((x + (r + .4) * cos(2.1 * k), y + (r + .4) * sin(2.1 * k), z + h - 2), [(1.2, 0), (1.2, 4)], S('steel'), 'z', 8)]; z += h; k += 1
        lathe((x, y, top), [(r, 0), (r * .92, r * .30), (r * .7, r * .56), (r * .36, r * .72), (r * .3, r * .74), (r * .3, r * 1.05)], S(mat), 'z', 48)
        for z in (top * .28, top * .72): q = len(parts); lathe((r, 0, z), [(8, 0), (8, 4), (11, 4), (11, 6), (11, 9), (3, 10)], S('cast'), 'x', 22); ring((r + 9, 0, z), 'x', 9.4, 10, b=.9); strut((r - 5, -13, z + 9), (r + 9, 0, z + 12), sq(1.6), S('cast')); set_down(q, (x, y, 0), -.7 if mat == 'zinc' else 2.4)
    for (x, y), h, r, r0, hole, gap in ((A, 316, 58, 25, pi, .46), (B, 262, 44, 19, .14, .62)): # decks with a rail; a gap where the ladder comes up
        n = 24; ways = [hole + gap + (2 * pi - 2 * gap) * i / n for i in range(n + 1)]; rim = [(x + cos(a) * r, y + sin(a) * r) for a in ways]; inn = [(x + cos(a) * r0, y + sin(a) * r0) for a in ways]; V = [(*p, z) for z in (h - 1.4, h + 1.4) for p in rim + inn]; m = n + 1
        mesh(V, [q for i in range(n) for q in ((i, i + 1, m + i + 1, m + i), (2 * m + i, 2 * m + i + 1, 3 * m + i + 1, 3 * m + i), (i, i + 1, 2 * m + i + 1, 2 * m + i), (m + i, m + i + 1, 3 * m + i + 1, 3 * m + i))] + [(0, m, 3 * m, 2 * m), (n, m + n, 3 * m + n, 2 * m + n)], S('zinc')); [tube([(x + cos(a) * k, y + sin(a) * k, h + 1.6) for a in ways], .5, S('dark'), 4) for k in range(int(r0) + 5, int(r) - 2, 5)]
        rail([(x + cos(a) * (r - 1.6), y + sin(a) * (r - 1.6)) for a in [hole + gap + .04 + (2 * pi - 2 * gap - .08) * i / 12 for i in range(13)]], h); [plate([(r0 - .5, h - 2), (r - 3, h - 2), (r - 3, h - 6), (r0 - .5, h - 30)], -.6, .6, S('dark')).data.transform(Matrix.Translation((x * .01, y * .01, 0)) @ Matrix.Rotation(hole + pi / 4 + i * pi / 2, 4, 'Z')) for i in range(4)]
    ladder(-56, 22, 13, 414, pi); cage((-56, 22), pi, 150, 300); ladder(-51.6, 22, 414, 600, pi); cage((-51.6, 22), pi, 440, 598); ladder(60, -26, 13, 356, .0); cage((60, -26), 0, 130, 246)
    # a drum lying at the back, a cooler standing at the side
    [box((x, 58 - 1, 17), (7, 24, 12), S('dark')) for x in (-42, 24)]; drum((-60, 53, 38), 14, 104, 'zinc', 'x', 34); bands((0, 53, 38), 'x', 14, (-40, -8, 26), 'steel'); gauge((44.6, 53, 40), 0, 4.4); drum((48, 34, 13), 15, 74, 'blue', 'z', 34); [lathe((48, 34, z), [(17, 0), (17, 2), (17, 4.2)], S('blue'), 'z', 34) for z in (22, 72)]; ring((48, 34, 76), 'z', 16, 12, b=.8)
    # pipes from one to the other
    pipe([(-24, 22, 636), (-24, 22, 664), (34, 22, 664), (34, -30, 640), (34, -30, 384)], 5, 'zinc', 20, 18); pipe([(1, 26, 470), (14, 26, 470), (14, -26, 440), (14, -26, 300), (18, -28, 300)], 4, 'zinc', 12, 16); pipe([(0, 28, 250), (48, 34, 250), (48, 34, 90)], 4.4, 'zinc', 14, 16); pipe([(-4, 36, 120), (6, 50, 120), (6, 53, 54)], 3.4, 'copper', 8, 14); pipe([(44, 34, 14), (44, 8, 18), (30, 6, 30), (30, -14, 44)], 3.6, 'zinc', 8, 14, False)
    wheel((14, 0, 466), (0, 0, 1), 7); lathe((14, 0, 452), [(5, 0), (5, 6), (1.4, 7), (1.4, 14)], S('cast'), 'z', 14); wheel((57, 34, 160), (1, 0, 0), 6.5); lathe((48, 34, 154), [(7, 0), (7, 12)], S('cast'), 'z', 16)
    tube([(-46, 30, 40)] + arc((-52, 38, 40), (-58, 46, 40), (-58, 46, 54), 5) + [(-58, 46, 700)], 4.4, S('hot'), 16); lathe((-58, 46, 698), [(5, 0), (8, 6), (8, 20), (6, 26), (6, 20)], S('hot'), 'z', 22); [(lathe((-58, 46, z), [(6.6, 0), (6.6, 4)], S('dark'), 'z', 16), strut((-54, 42, z + 2), (-42, 34, z + 2), sq(4), S('dark'))) for z in (130, 250, 380, 500, 590)]; [tube([(-58 + 6.4 * cos(a), 46 + 6.4 * sin(a), z) for z in (600, 716)], .7, S('copper'), 5) for a in (2,)]
    for s in (-1, 1): port((s * 68, 0, 62), (s, 0, 0), 22, 8); wheel((s * 52, 0, 80), (0, 0, 1), 6.5); lathe((s * 52, 0, 68), [(4, 0), (4, 6), (1.2, 6), (1.2, 12)], S('cast'), 'z', 12)
    tube([(48, 0, 62)] + arc((44, 0, 62), (34, 0, 62), (34, -10, 62), 6) + [(34, -14, 62)], 7, S('zinc'), 16); tube([(-48, 0, 62)] + arc((-40, 0, 62), (-32, 0, 62), (-28, 6, 62), 6), 7, S('zinc'), 16)
    cabinet((-24, -50, 13), -pi / 2, 40, 20, 92, 'paint', True); hose([(-24, -44, 105), (-10, -36, 122), (12, -34, 118), (18, -32, 104)], 1.4); gauge((35, -50.4, 150), -pi / 2, 5); q = len(parts); sign((25.1, 0, 176), 0, 20, 'mind'); tag((25.1, 0, 152), 0, 16, 9); wrap(q, 25); set_down(q, (-24, 22, 0), -pi / 2); [box((s * 66.6, k * 42, 7), (.5, 36, 7), S('hazard')) for s in (-1, 1) for k in (-1, 1)]

# ---- wind
R_ = lambda z: 25 - 11 * (z - 19) / 711   # the tower's radius at a height
def cable_(a, z): # along the outside of the tower
    p = lambda b, h, o=1.3: ((R_(h) + o) * cos(b), (R_(h) + o) * sin(b), h); tube([p(a, 727, -2)] + [p(a, h) for h in (720, 600, 480, 360, 240, 150, z + 24)] + [p(a - .16, z + 13), p(a - .36, z + 5, 1.6), p(.62, z, 1.9), (24, 12.4, z - 1)], 1.2, S('black'), 7)
@piece('Windmill')
def f():
    soft(box((0, 0, 4), (128, 128, 26), S('concrete')), 1.6); lathe((0, 0, 17), [(37, 0), (37, 3), (27, 3.4), (26, 8)], S('zinc'), 'z', 40); ring((0, 0, 20), 'z', 32, 20, b=1.7)
    P = [(25 - 11 * (z - 19) / 711, z) for z in (20, 258, 500, 730)]; lathe((0, 0, 0), P, S('white'), 'z', 48); [(lathe((0, 0, z), [(r, 0), (r + 1.2, .4), (r + 1.2, 1.9), (r + 1.2, 3.6), (r, 4)], S('white'), 'z', 48)) for z, r in ((256, 21.3), (498, 17.6))]
    q = len(parts); soft(box((24.0, 0, 66), (4, 26, 64), S('white')), 1.2); soft(box((26, 0, 66), (1.4, 20, 56), S('paint')), .6); [lathe((26, 9.4, z), [(1, 0), (1, 6)], S('zinc'), 'z', 8) for z in (46, 82)]; box((27.4, -6, 66), (1.4, 2, 8), S('black')); sign((26.8, 1, 80), 0, 9); tag((26.8, 1, 60), 0, 10, 6); [box((33 + 7 * i, 0, 28 - 7 * i), (9, 26, 1.4), S('zinc')) for i in range(2)]; [plate([(25, 17), (44, 17), (44, 20.3), (37, 20.3), (37, 27.3), (25, 27.3)], y - .4, y + .4, S('zinc')) for y in (-12, 12)]; set_down(q, (0, 0, 0), 0)
    for i, z0 in enumerate((20, 86, 160, 258, 340, 420, 500, 580, 656)): # plates rolled and welded: a seam round, one up and down
        z1 = (86, 160, 256, 340, 420, 498, 580, 656, 726)[i]; r = lambda z: 25 - 11 * (z - 19) / 711; a = 1.3 + 2.1 * i; c, d = cos(a), sin(a); strut((c * (r(z0) + .1), d * (r(z0) + .1), z0), (c * (r(z1) + .1), d * (r(z1) + .1), z1), sq(1.1, .5), S('white'), (c, d, 0)); i % 3 and lathe((0, 0, z0 - .6), [(r(z0), 0), (r(z0) + .3, .3), (r(z0) + .3, .9), (r(z0), 1.2)], S('white'), 'z', 48)
    lathe((0, 0, 104), [(21.6 + 2.1, 0), (21.6 + 2.35, .2), (21.6 + 2.1, 11.8), (21.6 + 1.8, 12)], S('yellow'), 'z', 48)
    for i in range(12): # the black of the band, wound round the tower at one angle
        P = [((24.22 - .0216 * z) * cos(a), (24.22 - .0216 * z) * sin(a), 104 + z) for z in (.3, 4.1, 7.9, 11.7) for a in [2 * pi * (i + k / 8) / 12 + z / 24 for k in range(5)]]; o = mesh(P, [(r * 5 + k, r * 5 + k + 1, r * 5 + k + 6, r * 5 + k + 5) for r in range(3) for k in range(4)], S('hazard2')); f_ = o.data.polygons[0]; f_.normal.dot(f_.center - Vector((0, 0, f_.center.z))) < 0 and o.data.flip_normals()
    cable_(1.1, 72); cable_(1.24, 60); [box(((R_(z) + 1.2) * cos(1.17), (R_(z) + 1.2) * sin(1.17), z), (1.6, 8, 2.4), S('zinc'), (0, 0, 1.17)) for z in range(118, 720, 62)]   # from the house on top all the way down, under clamps, round and into the cabinet
    tube([(24, 11, 44), (25, 15, 42)] + arc((26, 18, 40), (27, 26, 19), (20, 36, 18.6), 6) + arc((12, 46, 18.6), (0, 61, 18.6), (0, 62.5, 30), 6) + [(0, 62.8, 60), (0, 62.8, 92), (0, 64, 100), (0, 66, 104)], 1.5, S('black'), 9); lathe((24, 12.6, 44), [(2.4, 0), (2.4, 2.4)], S('black'), 'y', 12); [box((0, 62.8, z), (5, 5.4, 1.6), S('zinc')) for z in (50, 84)]; soft(box((17, 39, 18), (7, 3, 3.4), S('zinc')), .3)   # its own cable, over the slab to the post with the plug; [lathe((x * 52, y * 52, 17), [(3.4, 0), (3.4, 1), (1.6, 1.2), (1.6, 6)], S('zinc2'), 'z', 10) for x in (-1, 1) for y in (-1, 1)]
    for i in range(48): z = 100 + i * 13; r = 25 - 11 * (z - 19) / 711; tube([(-r + 3, -8, z), (-r - 6, -8, z), (-r - 6, 8, z), (-r + 3, 8, z)], .8, S('zinc'), 5)
    # the house on top
    lathe((0, 0, 726), [(16, 0), (18, 1), (18, 5), (14, 6)], S('zinc'), 'z', 36); sec = [(-17, -14), (-19, -8), (-19, 10), (-15, 18), (15, 18), (19, 10), (19, -8), (17, -14)]; V = [(x, y * k, 749 + z * k + d) for x, k, d in ((-58, .74, 3), (-54, .88, 2), (-30, 1, 0), (28, 1, 0), (42, .9, -1), (46, .78, -2)) for y, z in sec]; F = [(i * 8 + j, i * 8 + (j + 1) % 8, i * 8 + 8 + (j + 1) % 8, i * 8 + 8 + j) for i in range(5) for j in range(8)] + [tuple(range(8)), tuple(range(40, 48))]; mesh(V, F, S('white'), .7)
    strut((-54, 0, 751.6), (42, 0, 751.6), sq(38.6, .8), S('dark')); slats((-58.2, 0, 753), pi, 20, 16, 6, 'dark'); [slats((-14, s * 19, 753), s * pi / 2, 34, 11, 5, 'dark') for s in (-1, 1)]; soft(box((-18, 0, 768.4), (40, 20, 3), S('white')), .6); lathe((44, 0, 744), [(13, 0), (13, 4), (9, 6), (9, 14)], S('cast'), 'x', 28)
    tube([(-44, 0, 766), (-44, 0, 797)], 1, S('zinc'), 7); lathe((-44, 0, 794), [(1.4, 0), (1.4, 5)], S('black'), 'z', 10); [(tube([(-44, 0, 796), (-44 + 9 * cos(a), 9 * sin(a), 796)], .5, S('zinc'), 5), lathe((-44 + 9 * cos(a), 9 * sin(a), 794), [(1, 0), (2.4, 2), (2.4, 4)], S('black'), 'z', 9)) for a in (.3, 2.4, 4.5)]; lathe((-34, 0, 768), [(3, 0), (3, 2)], S('black'), 'z', 14); lathe((-34, 0, 770), [(2.6, 0), (2.6, 4), (1.6, 6)], red_(), 'z', 14)
@piece('Rotor', 1024)
def f(): # turns about X, its hub at the origin
    lathe((-14, 0, 0), [(15, 0), (17, 2), (17, 18), (16, 26), (12.6, 34), (7, 40), (2, 42.6)], S('white'), 'x', 36); lathe((-16, 0, 0), [(13, 0), (13, 3)], S('cast'), 'x', 24); n, N = 16, 20
    for k in range(3):
        V = []; q = len(parts)
        for i in range(N + 1):
            t = i / N; r = 10 + 240 * t; c = 12 if t < .04 else 13 + 14 * sin(min(1, (t - .04) / .14) * pi / 2) if t < .18 else 27 - 22 * ((t - .18) / .82) ** .9; tw = .72 * (1 - t) ** 1.6 + .05; th = 11 if t < .04 else max(.8, 11 - 60 * (t - .04)) if t < .12 else max(.7, 6 * (1 - t)); rnd = 1 if t < .06 else 0
            for j in range(n): # round at the root, a wing further out
                u = 2 * pi * j / n; e = cos(u); w = sin(u) * (1 if rnd else (.62 + .52 * e - .14 * e * e)); y, x = e * c / 2 - (0 if rnd else c * .12), w * th / 2; V.append((x * cos(tw) + y * sin(tw) - 1.8 * t * t * 3, y * cos(tw) - x * sin(tw), r))
        mesh(V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(N) for j in range(n)] + [tuple(range(n)), tuple(range(N * n, N * n + n))], S('white'), .9); lathe((0, 0, 14), [(8.2, 0), (8.2, 4)], S('cast'), 'z', 22); m = Matrix.Rotation(k * 2 * pi / 3, 4, 'X'); [o.data.transform(m) for o in parts[q:]]
def feet(a, c, a0, lean, K): # two gussets inside the angle of the leg, against its flanges, leaning in with it
    O = [(2.4, 26), (19, 26), (19, 28.4), (9.4, 52), (2.4, 52)]; n = len(O)
    for turn in (0, 1):
        V = [(u + lean * (h - 20), v + lean * (h - 20), h) for v in (1.1, 2.1) for u, h in O]; V = [(v, u, h) if turn else (u, v, h) for u, v, h in V]
        mesh([(a * (a0 - x), c * (a0 - y), h) for x, y, h in V], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], S(K), .3)
@piece('Tower')
def f(): # 22 m of lattice for the long lines. Wires hang from the ends of its arms
    H, a0, a1 = 2200, 118, 26; w = lambda h: a1 + (a0 - a1) * max(0, 1 - h / 1500) ** 1.15; z = [20]; K = 'zinc2'
    while z[-1] < H - 60: z.append(min(H, z[-1] + max(78, w(z[-1]) * 1.55)))
    z[-1] = H
    for a in (-1, 1):
        for c in (-1, 1):
            soft(box((a * a0, c * a0, -8), (92, 92, 28), S('concrete')), 1.6); lathe((a * a0, c * a0, 5), [(43, 0), (42, 1.5), (31, 17), (30, 19)], S('concrete'), 'z', 4); soft(box((a * a0, c * a0, 25), (30, 30, 2.4), S(K)), .3); feet(a, c, a0, (w(20) - w(z[1])) / (z[1] - 20), K); [bolt((a * a0 + i * 9, c * a0 + j * 9, 26), 'z', S(K), 1.6) for i in (-1, 1) for j in (-1, 1)]
            for p, q in zip(z, z[1:]): t = 10 if p < 1500 else 7.5; strut((a * w(p), c * w(p), p), (a * w(q), c * w(q), q), [(u * -a * c, v) for u, v in angle(t, 1.2)][::1 if a * c < 0 else -1], S(K), (-a, 0, 0)); [bolt((a * w(p) - a * 5, c * w(p) + c * .4, p + d), 'y', S(K), .9, c) for d in (-8, 0, 8) if p > 20]
    L = lambda a, b, t: strut(a, b, angle(t, max(.5, t * .12)), S(K))
    for p, q in zip(z, z[1:]):
        for s in (-1, 1):
            for x in (0, 1): g = lambda u, h, d=0.: (u * w(h), s * (w(h) - d), h) if x else (s * (w(h) - d), u * w(h), h); L(g(-1, p), g(1, q), 4.4); L(g(1, p, 1.5), g(-1, q, 1.5), 4.4); L(g(-1, q), g(1, q), 4.8)
    for h, r in ((1640, 330), (1890, 270), (2120, 210)):
        for s in (-1, 1):
            tip = (0, s * r, h + 10)
            for x in (-1, 1): L((x * w(h), s * w(h), h), tip, 5.6); L((x * w(h + 62), s * w(h + 62), h + 62), tip, 4.6)
            for i, t in enumerate((.25, .5, .75)): p = [tuple(v0 + (v1 - v0) * t for v0, v1 in zip((x * w(h + k), s * w(h + k), h + k), tip)) for x in (-1, 1) for k in (0, 62)]; [L(p[c], p[d], 3) for c, d in ((0, 1), (2, 3), (0, 2), (1, 3), (0, 3) if i % 2 else (1, 2))]
            tube([(0, s * r, h + 12), (0, s * r, h - 82)], 1.1, S('steel'), 6); [lathe((0, s * r, h - 6 - 8 * i), [(2.6, 2.4), (3, 0), (8, -2.6), (9.4, -3.4), (8.6, -3.6), (3, -2.8)], S('red'), 'z', 20) for i in range(9)]; soft(box((0, s * r, h - 84), (26, 4, 6), S('steel')), .6)
    tube([(0, 0, H + 18), (0, 0, H + 85)], 2.4, S(K), 8); [L((x * w(H), y * w(H), H), (0, 0, H + 24), 4) for x in (-1, 1) for y in (-1, 1)]; lathe((0, 0, H + 85), [(4, 0), (4, 2)], S('black'), 'z', 14); lathe((0, 0, H + 87), [(3.4, 0), (3.4, 6), (2, 8)], red_(), 'z', 14)
    for i in range(52): s = 1 if i % 2 else -1; h = 260 + i * 36; tube([(w(h) - 1, -w(h), h), (w(h) + 14, -w(h) + 6 * s, h), (w(h) + 14.6, -w(h) + 6 * s, h + 3)], 1, S(K), 6)
    [L((w(h) - 2, w(h), h), (w(h) - 2, -w(h), h), 4) for h in (192, 228)]; q = len(parts); soft(box((0, 0, 0), (1.2, 60, 44), S('sign')), .3); sign((.7, 14, 0), 0, 25); tag((.7, -16, 0), 0, 22, 14); set_down(q, (w(210) + 2, 0, 210), 0)

# ---- the sawyer's stand: a log on the bench under the blade, the pile it is fed from, young firs to plant in their place
def logs(): # from sawlogs.py, with their own photographed bark and ends
    path = OUT / 'sheets/SawLogs.glb'; path.parent.mkdir(parents=True, exist_ok=True); me = str(Path(__file__).with_name('sawlogs.py'))
    if not path.exists(): subprocess.run([bpy.app.binary_path, '-b', '-P', me, '--', str(path)] if bpy.app.binary_path else [sys.executable, me, str(path)], check=True)
    bring_in(path)
def fir(x, y, z, h): # a seedling: a crooked stem, whorls of drooping twigs with needles on both sides, paler at the tips
    R = random.uniform; lean = Vector((R(-.10, .10), R(-.10, .10), 0)); at = lambda t: Vector((x, y, z)) + lean * h * t * t + Vector((.4 * sin(5 * t), .3 * sin(7 * t), h * t)); tube([at(k / 5) for k in range(6)], .42, S('bark'), 5); n = random.randint(5, 7)
    for i in range(n):
        t = .12 + .80 * (i + R(-.2, .2)) / n; L = h * .42 * (1 - t) * R(.8, 1.15) + 1.6; m = random.randint(4, 6); f = R(0, 6.3)
        for k in range(m):
            a = f + 2 * pi * k / m + R(-.3, .3); d = Vector((cos(a), sin(a), 0)); e = Vector((-sin(a), cos(a), 0)); l = L * R(.7, 1.1); rise = .55 * t + R(-.05, .2); P = [at(t) + d * l * g + Vector((0, 0, l * (rise * g - .45 * g * g))) for g in (0, .4, .75, 1.)]; V, F = [], []
            for g, (p0, p1) in enumerate(zip(P, P[1:])): # needles as narrow blades, swept forward
                for q in (.15, .6):
                    for s in (-1, 1): b = p0.lerp(p1, q); c = len(V); wd = (.30 * l + .7) * (1 - .22 * g) * .62; V += [b, b + e * s * wd + d * wd * .75 + Vector((0, 0, R(-.2, .5))), b + d * wd * .42 + Vector((0, 0, .25))]; F += [(c, c + 1, c + 2)]
            c = len(V); V += [P[2], P[3] + d * .8, P[2] + e * .5]; F += [(c, c + 1, c + 2)]; o = mesh(V + [v + Vector((0, 0, -.10)) for v in V], F + [tuple(len(V) + q for q in f_[::-1]) for f_ in F], S('leaf2' if i >= n - 2 and k % 2 else 'leaf'))
def heap(x, y, z, r, h): # sawdust as it falls: low, lumpy, ragged at its edge, with chips strewn round it
    n, m = 28, 7; edge = [1 + .16 * math.sin(3 * a + x) + .11 * math.sin(5 * a + y) + random.uniform(-.06, .06) for a in [2 * pi * i / n for i in range(n)]]; V = [(x, y, z + h * .92)]
    for j in range(1, m + 1):
        t = j / m
        for i in range(n): a = 2 * pi * i / n; q = r * t * (1 + (edge[i] - 1) * t); V.append((x + q * cos(a), y + q * sin(a), z + max(0, h * (1 - t ** 1.5) * random.uniform(.72, 1.18)) if j < m else z - .1))
    mesh(V, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + j * n + i, 1 + (j + 1) * n + i, 1 + (j + 1) * n + (i + 1) % n, 1 + j * n + (i + 1) % n) for j in range(m - 1) for i in range(n)], S('wood2'), .9)
    for i in range(int(r * 1.8)): a = random.uniform(0, 2 * pi); q = r * random.uniform(.35, 1.45); box((x + q * cos(a), y + q * sin(a), z + .25 + max(0, h * (1 - min(1, q / r) ** 1.5))), (random.uniform(1., 2.6), random.uniform(.5, 1.1), .3), S('wood'), (random.uniform(-.3, .3), random.uniform(-.3, .3), a * 3))
@piece('Forester')
def f():
    base(134, 190, 12, 'green', deck='steel'); K = 'green'; soft(box((-2, 0, 35), (112, 56, 42), S(K)), 1.6); box((0, 0, 59.4), (132, 48, 2.6), S('rubber')); [lathe((x, -24.6, 57.4), [(2.2, 0), (2.2, 49.2)], S('zinc'), 'y', 12) for x in (-63, 63)]; mouth(1, 0, 'yellow'); [slats((-26, s * 28, 36), s * pi / 2, 44, 24, 7, K) for s in (-1, 1)]; [bolts((26, s * 28.1, 36), 'y', 40, 30, 3, 3, s=s) for s in (-1, 1)]; tag((26, -28.2, 40), -pi / 2, 14, 8)
    q = len(parts); logs()
    for o in parts[q:]: # the pile lies inside its posts, the log on the bench ends behind the gate
        pile = sum((o.matrix_world @ v.co).y for v in o.data.vertices) / len(o.data.vertices) > .3; o.data.transform(o.matrix_world.inverted() @ Matrix.Translation((0, -.034, 0) if pile else (.06, 0, 0)) @ o.matrix_world)
    # the gate where the seedlings come in: low and short, for the mast stands beside it
    for s in (-1, 1): soft(box((-64.4, s * 24.6, 76), (8.4, 1.2, 38), S('yellow')), .25); box((-68, s * 26, 76), (1.2, 3.6, 38), S('yellow')); [bolt((-68.6, s * 26, z), 'x', S('zinc'), .65, -1) for z in (63, 76, 89)]
    soft(box((-64.4, 0, 95.4), (8.4, 50.4, 1.2), S('yellow')), .25); box((-68, 0, 96.4), (1.2, 55.6, 4.4), S('hazard')); [box((-62 + .5 * (i % 2), -19.8 + i * 7.9, 78.4), (.45, 7.7, 32.4), S('rubber'), (0, random.uniform(-.05, .05), 0)) for i in range(6)]
    [soft(box((x, s * 14, 67), (7, 5, 15), S('cast')), .6) for x in (-52, -22) for s in (-1, 1)]; [(tube([(x, s * 16, 70), (x, s * 26, 70)], 2, S('steel'), 10), lathe((x, s * 25, 70), [(3.6, 0), (3.6, s * 2)], S('cast'), 'y', 6)) for x in (-52, -22) for s in (-1, 1)]
    n = 40; V = []; [V.extend([(16 + r * cos(2 * pi * (i + e) / n), y, 94 + r * sin(2 * pi * (i + e) / n)) for i in range(n) for r, e in ((30.6, 0), (33.4, .15), (30.6, .3))]) for y in (-.5, .5)]; m = 3 * n; mesh(V, [tuple(range(m)), tuple(range(m, 2 * m))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)], S('steel'))
    lathe((16, -4, 94), [(8, 0), (8, 8)], S('cast'), 'y', 20); lathe((16, 3, 94), [(4, 0), (4, 12)], S('steel'), 'y', 14); motor((16, 44, 94), (0, -1, 0), 10, 34, 'blue'); box((16, 30, 72), (26, 30, 3), S('dark')); [strut((16 + s * 10, 30, 56), (16 + s * 10, 30, 72), sq(6), S('dark'), (1, 0, 0)) for s in (-1, 1)]
    hood = [(16 + r * cos(a), 94 + r * sin(a)) for r, ks in ((36, range(13)), (22, range(12, -1, -1))) for a in [-.35 + 1.75 * k / 12 for k in ks]]; [plate(hood, s * 5 - .5, s * 5 + .5, S('yellow')) for s in (-1, 1)]; [box((16 + 36 * cos(a), 0, 94 + 36 * sin(a)), (1, 11, 6.2), S('yellow'), (0, -a, 0)) for a in [-.35 + 1.75 * (k + .5) / 12 for k in range(12)]]; hose([(44.6, 0, 112), (53, -6, 116), (54, -26, 108), (46, -40, 70)], 4.6, 'black', 12); drum((46, -40, 14), 9, 56, 'zinc', n=22)
    [soft(box((41 + 2 * i, -3 + 1.5 * i, 62.3 + 2.8 * i), (46, 15, 2.6), S('wood')), .3) for i in range(2)]; [heap(*q) for q in ((14, -14, 60.4, 10, 2.2), (6, -34, 13, 14, 3.4), (21, -35, 13, 10, 2.4), (26, 16, 60.4, 6, 1.2))]   # boards off the saw on their way out; its dust
    for x in (-48, 40): [strut((x, y, 13), (x, y, 92), hbeam(5, 5), S('yellow'), (1, 0, 0)) for y in (34.4, 93.8)]; strut((x, 34, 14.4), (x, 94, 14.4), hbeam(6, 5), S('yellow'))
    cabinet((-31, -70, 14), -pi / 2, 46, 34, 92, K, True); soft(box((-31, -68, 108.4), (52, 42, 2), S('dark')), .5); stop((-8.2, -74, 88)); slats((-55, -70, 60), pi, 26, 40, 9, K); beacon((-46, -76, 109))
    q = len(parts); Y = 'yellow2'; lathe((0, 0, 13), [(16, 0), (16, 3), (10, 4), (9, 10), (9, 58), (9.4, 58.6), (9.4, 59.8), (9, 60.4), (9, 112), (9.4, 112.6), (9.4, 113.8), (9, 114.4), (9, 170), (11, 171), (11, 175), (11, 183)], S(Y), 'z', 30); ring((0, 0, 16), 'z', 13, 8, b=1.2)   # the mast: tube in three lengths, bolted flanges, ribs at the foot
    [plate([(8.6, 16.5), (15, 16.5), (15, 19), (9.8, 36), (8.6, 36)], -.6, .6, S(Y)).data.transform(Matrix.Rotation(i * pi / 4, 4, 'Z')) for i in range(8)]
    for z in (92, 158): lathe((0, 0, z - 2.4), [(9, 0), (13, 0), (13, 2.2), (13, 2.6), (13, 4.8), (9, 4.8)], S(Y), 'z', 30); lathe((0, 0, z - .1), [(13.1, 0), (13.1, .3)], S('ink'), 'z', 30); ring((0, 0, z + 2.4), 'z', 11.2, 8, b=.8); ring((0, 0, z - 2.4), 'z', 11.2, 8, b=.8, s=-1)
    lathe((0, 0, 134), [(9.1, 0), (9.35, .2), (9.35, 13.8), (9.1, 14)], S('hazard'), 'z', 30); lathe((0, 0, 188), [(11.2, 0), (12, .6), (11.8, 3), (11.1, 5)], S('grease'), 'z', 30); [tube([(11 * cos(a), 11 * sin(a), 189), (10.4 * cos(a), 10.4 * sin(a), 180 - d), (9.3 * cos(a), 9.3 * sin(a), 172 - d)], .45, S('grease'), 5) for a, d in ((.4, 0), (1.3, 5), (2.9, 2), (4.4, 7), (5.5, 1))]
    for i, m in enumerate(('black', 'black', 'zinc')): t = 2.2 + .22 * i; c, d = cos(t), sin(t); L = 38.4 + 2.8 * i; hose([(-11 + 5 * i, -19.4, L)] + [(14.2 * cos(b), 14.2 * sin(b), L) for b in (4.2, 3.75, 3.3, 2.85)][:4 if i < 2 else 3] + [(c * 13.9, d * 13.9, L + 9), (c * 13.9, d * 13.9, 66), (c * 14, d * 14, 92), (c * 13.9, d * 13.9, 130), (c * 14, d * 14, 160), (c * 12.6, d * 12.6, 184)], .9, m, 7)
    soft(box((-6, -19.6, 41), (20, 1.6, 14), S('zinc')), .3); [bolt((-6 + j * 8.4, -18.8, 41 + k * 5.4), 'y', S('zinc'), .7) for j in (-1, 1) for k in (-1, 1)]   # the lines go round the foot into a plate on the cabinet's back
    for z in (54, 78, 116, 172): lathe((0, 0, z), [(9.1, 0), (9.5, 0), (9.5, 2.4), (9.1, 2.4)], S('zinc2'), 'z', 30); w = len(parts); soft(box((12.2, 0, z + 1.2), (6.4, 9.4, 2.2), S('zinc2')), .3); bolt((15.4, 0, z + 1.2), 'x', S('steel'), .7); set_down(w, (0, 0, 0), 2.42)
    tag((9.1, 0, 122), 0, 8, 6); w = len(parts); soft(box((11.6, 0, 76), (6, 13, 17), S('dark')), .6); bolts((14.6, 0, 76), 'x', 10, 14, 2, 2, r=.6); lathe((14.6, 0, 79), [(2.4, 0), (2.4, .8), (1.6, 1), (1.6, 2.2)], S('red'), 'x', 14); set_down(w, (0, 0, 0), -1.2); set_down(q, (-46, -34, 0))
    soft(box((33, -72, 36), (46, 40, 3), S('zinc')), .4); [strut((33 + a * 20, -72 + c * 17, 13), (33 + a * 20, -72 + c * 17, 35), sq(4), S('zinc'), (1, 0, 0)) for a in (-1, 1) for c in (-1, 1)]; [box((33 + s * 22, -72, 40), (1, 40, 6), S('zinc')) for s in (-1, 1)]; [box((33, -72 + s * 19.6, 40), (44, 1, 6), S('zinc')) for s in (-1, 1)]
    for i in range(3):
        for j in range(3): x, y = 19 + 14 * i, -60 - 12 * j; lathe((x, y, 37.6), [(3.6, 0), (4.8, 8.4), (5.2, 8.4), (5.2, 9.6), (4.6, 9.6), (4.6, 8.6)], S('black' if (i + j) % 3 else 'hot'), 'z', 12); lathe((x, y, 45), [(4.5, 0), (4.2, .9), (1.4, 1.5)], S('soil'), 'z', 12); fir(x + random.uniform(-.6, .6), y + random.uniform(-.6, .6), 45.6, random.uniform(17, 34))
    [box((x, s * 94.6, 7), (40, .6, 7), S('hazard')) for x in (-40, 40) for s in (-1, 1)]
@piece('Grab', 1024)
def f(): # turns about Z on the mast, from log to log
    lathe((0, 0, -4), [(12.4, 0), (12.4, 14), (8, 17)], S('dark'), 'z', 24); ring((0, 0, 11.4), 'z', 10, 6, b=.8); K = 'yellow2'
    strut((2, 0, 14), (40, 0, 27), sq(10, 11), S(K)); strut((38, 0, 26.6), (100, 0, 15), [(-4, -4.4), (4, -4.4), (4, 4.4), (-4, 4.4)], S(K)); [plate([(32, 17), (46, 17), (46, 34), (34, 34)], s * 5.4, s * 6.4, S(K)) for s in (-1, 1)]; lathe((39, -7.4, 26), [(2.6, 0), (2.6, 14.8)], S('steel'), 'y', 12)
    tube([(8, 0, 4), (28, 0, 12)], 3.4, S('dark'), 14); tube([(26, 0, 11.2), (42, 0, 18)], 1.8, S('steel'), 10); lathe((104, -8, 14), [(6, 0), (6, 16)], S('cast'), 'y', 18); [bolt((104, s * 8, 14), 'y', S('zinc'), 2, s) for s in (-1, 1)]; lathe((104, 0, -20), [(3, 0), (3, 30)], S('steel'), 'z', 14); lathe((104, 0, -28), [(6, 0), (9, 2), (9, 9), (5, 12)], S('cast'), 'z', 18)
    A, M, Z = Vector((2, 0, 14)), Vector((40, 0, 27)), Vector((100, 0, 15)); n1, n2 = Vector((-.324, 0, .946)), Vector((.196, 0, .981))   # flanges welded along the box, plates over the knee, a ram on its back, bands, clips, plates
    for s in (-1, 1): strut(A + n1 * 5.9 * s, M + n1 * 5.9 * s, sq(12.6, 1.1), S(K)); strut(A.lerp(M, .96) + n2 * 5.0 * s, Z + n2 * 4.8 * s, sq(10.4, 1.), S(K)); [strut(M.lerp(Z, t) + Vector((0, s * 4.3, 0)), M.lerp(Z, t + .012) + Vector((0, s * 4.3, 0)), sq(1.2, 8.6), S(K)) for t in (.18, .46, .74)]; [bolt((x, s * 6.4, z), 'y', S('zinc'), .8, s) for x, z in ((35, 20), (44, 20), (43.6, 31), (36, 31))]; lathe((39, s * 7.4, 26), [(3.8, 0), (3.8, .8 * s), (2.2, 1.6 * s)], S('grease'), 'y', 14)
    strut(M.lerp(Z, .80), M.lerp(Z, .93), sq(8.7, 9.5), S('hazard')); tube([M.lerp(Z, .06) + n2 * 9.6, M.lerp(Z, .50) + n2 * 9.6], 2.6, S('dark'), 14); tube([M.lerp(Z, .5) + n2 * 9.6, M.lerp(Z, .72) + n2 * 9.2], 1.3, S('steel'), 10); [soft(box(M.lerp(Z, t) + n2 * 7.4, (4, 5, 6), S(K), (0, .197, 0)), .4) for t in (.05, .74)]; tube([M.lerp(Z, .49) + n2 * 9.6, M.lerp(Z, .515) + n2 * 9.6], 3.1, S('cast'), 14)
    [box((x, 0, z), (1.8, 15.4, 1.2), S('zinc2')) for x, z in ((30, 30.4), (62, 28.6), (84, 24.8))]; tag((24, -5.3, 21.6), -pi / 2, 9, 5); sign((58, -4.3, 22.6), -pi / 2, 6, 'mind'); sign((58, 4.3, 22.6), pi / 2, 6, 'mind')
    [hose([(6, s * 5, 16), (30, s * 7.4, 30), (62, s * 6, 30), (96, s * 6, 22), (106, s * 7, 4), (104, s * 7, -18)], 1, 'black', 6) for s in (-1, 1)]
    for s in (-1, 1):
        A = [(3, -26), (19, -36), (21, -46), (19, -54), (8, -64)]
        for k in (-5, 0, 5): o = [(104 + k, s * y, z) for y, z in A]; [strut(p, q, sq(1.4, 4.6 - i * .7), S('steel'), (1, 0, 0)) for i, (p, q) in enumerate(zip(o, o[1:]))]
        tube([(98, s * 19, -37), (110, s * 19, -37)], 1.6, S('cast'), 8); tube([(98, s * 20, -48), (110, s * 20, -48)], 1.2, S('steel'), 8); tube([(104, s * 6, -23), (104, s * 17, -33)], 1.8, S('steel'), 10)

# ---- by air
@piece('DronePort')
def f(): # belts go in below, the drone stands on the deck above
    base(136, 136, 10, 'paint'); K = 'paint'; soft(box((0, 0, 33), (106, 112, 46), S(K)), 1.); [soft(box((s * 41.5, 0, 84), (23, 112, 56), S(K)), 1.) for s in (-1, 1)]; soft(box((0, 36, 84), (62, 40, 56), S(K)), .6); soft(box((0, -40.5, 109.6), (62, 31, 4.8), S(K)), .4); [soft(box((s * 28.5, -4.5, 109.6), (5, 41, 4.8), S(K)), .4) for s in (-1, 1)]   # open over the lift
    # the lift: goods come in on rollers, a fork takes the crate up two masts to the hatch in the deck
    [lathe((-27 + 6 * i, -24, 58.6), [(.8, 0), (.8, 1), (2, 1), (2, 37), (.8, 37), (.8, 38)], S('zinc'), 'y', 14) for i in range(10)]; [strut((-30, y, 58.6), (30, y, 58.6), sq(1.6, 5), S('yellow')) for y in (-25.6, 15.2)]; [box((s * 29.8, -5, 78), (.8, 40, 34), S('ink')) for s in (-1, 1)]; [box((s * (29.2 - .3 * (i % 2)), -22 + 5.7 * i, 78), (.4, 5.5, 32), S('rubber')) for s in (-1, 1) for i in range(7)]
    for s in (-1, 1): strut((s * 21, 12, 57), (s * 21, 12, 167), hbeam(6, 7), S('steel'), (0, 1, 0)); [box((s * 14 + (.9 if i % 2 else 0), 13.4, 58 + 3 * i), (1.5, .6, 2.4), S('dark')) for i in range(34)]; lathe((s * 14 - 2, 13.4, 160), [(3.4, 0), (3.4, 4)], S('cast'), 'x', 16); box((s * 21, 9.4, 86), (8, 3, 14), S('yellow')); [lathe((s * 21, 7.6, z), [(1.8, 0), (1.8, 2)], S('zinc'), 'y', 12) for z in (81, 91)]; strut((s * 11, 8, 80.4), (s * 11, -20, 80.4), sq(5, 2), S('steel'))
    box((0, 9, 86), (46, 2.4, 9), S('yellow')); box((0, 9, 83), (40, 2.8, 2.6), S('hazard')); lathe((-20, 13.4, 160), [(1.4, 0), (1.4, 40)], S('steel'), 'x', 12); soft(box((0, -6, 88), (30, 25, 13), S('wood')), .4); [box((x, -6, 88), (2.2, 25.6, 13.6), S('black')) for x in (-9, 9)]; [box((0, -6 + k * 12.7, z), (30, .4, .4), S('ink')) for k in (-1, 1) for z in (85.6, 90.4)]
    box((0, -30, 106.4), (44, 3, 1.4), light('GX_Tube', (.95, .97, 1.), 6.)); [box((0, -30 + 2.6 * s, 106), (46, .6, 2.6), S('zinc')) for s in (-1, 1)]; [box((s * 30.4, -56.2, 84), (2, .8, 56), S('hazard')) for s in (-1, 1)]; [box((0, -56.2, z), (62, .8, 2.4), S('hazard')) for z in (57.4, 108.4)]; [strut((-30, -54.6, z), (30, -54.6, z), sq(1.8), S('yellow')) for z in (68, 78)]; soft(box((34.6, -57, 84), (6, 3, 12), S('yellow')), .5); [lathe((34.6, -58.4, 87 - 3.4 * i), [(1.2, 0), (1.2, -.8)], S(m), 'y', 12) for i, m in enumerate(('green', 'red', 'black'))]; mouth(1, 0, 'yellow'); mouth(-1, 0, 'yellow'); bolts((0, 56.1, 60), 'y', 102, 92, 5, 5, s=1); bolts((0, -56.1, 33), 'y', 102, 40, 5, 3, s=-1); slats((22, 56, 74), pi / 2, 54, 40, 10, K); slats((14, -56, 33), -pi / 2, 58, 28, 7, K); cabinet((-32, 54, 30), pi / 2, 34, 8, 70, 'yellow', True); cabinet((-42, -54, 62), -pi / 2, 19, 7, 38, 'yellow', False, False); tag((22, 56, 30), pi / 2, 20, 11); tag((-34, -56, 34), -pi / 2, 18, 10); sign((41.6, -56, 104), -pi / 2, 8, 'mind')
    for s in (-1, 1): strut((-60, s * 57, 119), (60, s * 57, 119), hbeam(8, 14), S('yellow')); strut((s * 57, -56, 119), (s * 57, 56, 119), hbeam(8, 14), S('yellow'))
    for x in (-1, 1):
        for y in (-1, 1): strut((x * 52, y * 52, 112), (x * 100, y * 100, 162), sq(7), S('yellow')); strut((x * 52, y * 52, 112), (x * 52, y * 52, 164), sq(7), S('yellow'), (1, 0, 0)); strut((x * 50, y * 52, 112), (x * 6, y * 104, 162), sq(4), S('yellow')); strut((x * 52, y * 50, 112), (x * 104, y * 6, 162), sq(4), S('yellow'))
    for k in (-104, -52, 52, 104): strut((-117, k, 164.4), (117, k, 164.4), hbeam(5, 7), S('zinc'))
    for s in (-1, 1): strut((s * 33, 0, 164.4), (s * 117, 0, 164.4), hbeam(5, 7), S('zinc')); strut((s * 31, -50, 164.4), (s * 31, 50, 164.4), hbeam(5, 7), S('zinc'))   # they leave the way up to the hatch free
    soft(box((0, 0, 171.4), (236, 236, 6.6), S('dark')), .4); [box((k, 0, 174.8), (.5, 234, .3), S('ink')) for k in (-79, -40, 40, 79)]; [box((0, k, 174.8), (234, .5, .3), S('ink')) for k in (-79, 0, 79)]
    C_ = channel(5, 15), [(-u, v) for u, v in channel(5, 15)][::-1]   # the back of the channel looks out, on all four sides
    for s in (-1, 1): strut((-121, s * 119.4, 171), (121, s * 119.4, 171), C_[s > 0], S('hazard')); strut((s * 119.4, -117, 171), (s * 119.4, 117, 171), C_[s < 0], S('hazard'))
    for r, w, m in ((84, 5, 'yellow'), (58, 2.6, 'white')): n = 64; V = [((r + d) * cos(2 * pi * i / n), (r + d) * sin(2 * pi * i / n), 175.) for d in (-w / 2, w / 2) for i in range(n)]; V += [(x, y, 175.35) for x, y, _ in V]; mesh(V, [(i + 2 * n, (i + 1) % n + 2 * n, (i + 1) % n + 3 * n, i + 3 * n) for i in range(n)] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [(i + a, (i + 1) % n + a, (i + 1) % n + a + 2 * n, i + a + 2 * n) for a in (0, n) for i in range(n)], S(m))
    soft(box((0, -5, 175.2), (56, 44, .9), S('steel')), .2); [box((0, -5 + s * 22.6, 175.4), (60, 3, 1.4), S('hazard')) for s in (-1, 1)]; [box((s * 28.6, -5, 175.4), (3, 42, 1.4), S('hazard')) for s in (-1, 1)]; box((0, -5, 175.7), (55, .8, .3), S('ink')); [soft(box((s * 20, -5 + k * 20, 176), (6, 3, 1.4), S('cast')), .2) for s in (-1, 1) for k in (-1, 1)]; [box((s * 13, -5 + k * 8.4, 175.75), (6, 15, .4), S('white')) for s in (-1, 1) for k in (-1, 1)]; box((0, -1, 175.75), (20, 5, .4), S('white')); box((0, -9, 175.75), (20, 5, .4), S('white'))
    for x in (-1, 1):
        for y in (-1, 1): lathe((x * 110, y * 110, 174.6), [(5, 0), (5, 1.4), (4, 2), (4, 8)], S('black'), 'z', 16); lathe((x * 110, y * 110, 182.6), [(3.4, 0), (3.4, 4), (2.2, 6)], amber(), 'z', 16)
    tube([(-112, -60, 174), (-112, -60, 262)], 2.2, S('zinc'), 10); lathe((-112, -60, 256), [(4, 0), (4, 7), (2, 9)], S('black'), 'z', 14); [(tube([(-112, -60, 262), (-112 + 20 * cos(a), -60 + 20 * sin(a), 262)], .8, S('zinc'), 6), lathe((-112 + 20 * cos(a), -60 + 20 * sin(a), 258.4), [(1.4, 0), (4.4, 3.4), (4.6, 6.6)], S('black'), 'z', 12)) for a in (0, 2.1, 4.2)]; soft(box((-112, -60, 210), (9, 13, 18), S('paint')), .6); ladder(59, 47, 12, 112, 0)
    tube([(112, 92, 174), (112, 92, 214)], 1.6, S('zinc'), 8); lathe((112, 92, 210), [(6, 0), (5.4, -12), (4, -26), (3, -36)], S('sign2'), 'x', 12)
@piece('Drone', 1024)
def f(): # a carrier: four motors on arms of tube, a crate under it. Stands on its skids at 0
    V = [(x, y * k, z) for x, k, z0, z1 in ((-33, .6, 18, 27), (-26, .92, 15, 31), (8, 1, 15, 32), (24, .86, 15.4, 30), (35, .5, 17.4, 25)) for y, z in ((-14, z0), (-17, (z0 + z1) / 2), (-13, z1 - 1), (-7, z1), (7, z1), (13, z1 - 1), (17, (z0 + z1) / 2), (14, z0))]; soft(mesh(V, [(i * 8 + j, i * 8 + (j + 1) % 8, i * 8 + 8 + (j + 1) % 8, i * 8 + 8 + j) for i in range(4) for j in range(8)] + [tuple(range(8)), tuple(range(32, 40))], S('white'), .5), .5)
    soft(box((-2, 0, 32.2), (34, 17, 4), S('dark')), 1.2); [box((-2, y, 34.3), (30, .6, .4), S('ink')) for y in (-6, -3, 0, 3, 6)]; soft(box((-24, 0, 31.4), (10, 16, 3), S('yellow')), .8); lathe((-8, 0, 34), [(3.4, 0), (3.4, 1.4), (2, 2.6)], S('black'), 'z', 14)
    lathe((33, 0, 17), [(5, 0), (5.6, 1), (5.6, 7), (4.4, 8.4)], S('black'), 'x', 20); lathe((41.2, 0, 17), [(3.2, 0), (3.2, .4), (1, .9)], lit('Lens'), 'x', 16); soft(box((33, 0, 23), (6, 5, 5), S('dark')), .8)
    for s in (-1, 1): [strut((a, s * 17.3 * k, 23.4), (b, s * 17.3 * k2, 23.4), sq(.5, .5), S('ink'), (0, s, 0)) for a, k, b, k2 in ((-26, .93, 8, 1.), (8, 1., 24, .87))]; box((-9, s * 16.9, 23.4), (.4, 1, 12), S('ink')); box((11, s * 16.6, 23.4), (.4, 1, 12), S('ink')); soft(box((-17.6, s * 16.3, 26.4), (8, 1.4, 4.4), S('dark')), .4); [box((-20 + 1.6 * i, s * 17.1, 26.4), (.7, .3, 3.2), S('ink')) for i in range(4)]; [bolt((x, s * 16.7, z), 'y', S('zinc'), .4, s) for x in (-7, 9) for z in (19.6, 27.4)]; box((1.2, s * 17.0, 20), (9, .5, 2.4), S('hazard')); box((25, s * 6, 29.6), (7, 2, .5), S('yellow'), (0, .3, 0))
    [bolt((x, y, 31.6), 'z', S('zinc'), .5) for x in (-16, 13) for y in (-10.4, 10.4)]; tube([(-20, 5, 32), (-22, 7, 35), (-16, 10, 33.6), (-8, 11.5, 32)], .5, S('black'), 6); tube([(-28, 0, 32), (-31, 0, 45)], .4, S('black'), 5)
    for x in (-1, 1):
        for y in (-1, 1):
            tube([(x * 14, y * 9, 22), (x * 48, y * 48, 24.4)], 2.1, S('black'), 12); tube([(x * 20, y * 16, 22.4), (x * 24, y * 20.6, 22.7)], 2.9, S('alu'), 12); lathe((x * 52, y * 52, 19.4), [(4.6, 0), (5.6, .8), (5.6, 5), (5, 5.4), (5, 9), (5.6, 9.4), (4.4, 11)], S('alu'), 'z', 22); [box((x * 52 + 5.1 * cos(a), y * 52 + 5.1 * sin(a), 26.6), (.6, 1.1, 3.4), S('copper'), (0, 0, a)) for a in [2 * pi * i / 12 for i in range(12)]]; lathe((x * 52, y * 52, 30), [(1.2, 0), (1.2, 2.4)], S('steel'), 'z', 8)
            hoop((x * 52, y * 52, 25), [(33.2, 0), (34.4, -.4), (35.2, 1.2), (35.2, 7), (34.6, 8.2), (33.6, 8.4), (33.2, 6.4)], S('dark' if x > 0 else 'sign2')); hoop((x * 52, y * 52, 28), [(35.1, 0), (35.5, 0), (35.5, 1.6), (35.1, 1.6)], S('hazard')); [soft(box((x * 52 + 34.6 * cos(a), y * 52 + 34.6 * sin(a), 27.4), (3.4, 4, 5), S('alu'), (0, 0, a)), .4) for a in (0, 2.09, 4.19)]; [tube([(x * 52 + 4 * cos(a), y * 52 + 4 * sin(a), 22), (x * 52 + 34 * cos(a), y * 52 + 34 * sin(a), 27)], .6, S('dark'), 5) for a in (0, 2.09, 4.19)]; lathe((x * 52, y * 52, 17.4), [(1.5, 0), (2, 1), (2, 2)], green_() if x < 0 else red_(), 'z', 10)
    for y in (-1, 1): tube([(-33, y * 22, 3.6), (-30, y * 22, 1.6), (30, y * 22, 1.6), (34, y * 22, 4.6)], 1.5, S('black'), 9); [tube([(x, y * 11, 17), (x, y * 20, 6), (x, y * 22, 1.6)], 1.1, S('alu'), 8) for x in (-18, 18)]
    soft(box((0, 0, 9), (34, 26, 11), S('wood')), .4); [box((x, 0, 9), (2.4, 26.6, 11.6), S('black')) for x in (-10, 10)]; [box((0, s * 13.1, z), (34, .5, .4), S('ink')) for s in (-1, 1) for z in (7, 11)]; [box((0, s * 10, 15.2), (30, 1.4, 1.4), S('alu')) for s in (-1, 1)]
@piece('Blades', 256)
def f(): # turns about Z
    lathe((0, 0, -1), [(2.8, 0), (2.8, 2.4), (1.2, 3.4)], S('alu'), 'z', 16)
    for s in (-1, 1): V = [(s * x, s * (y * c + o), z + y * c * .22 * k) for x, c, o, k in ((1.6, 1.8, 0, 1.), (6, 3.4, .4, 1.5), (13, 4.0, .6, 1.2), (24, 3.0, .3, .8), (31.6, 1.7, -.3, .5)) for y, z in ((-1, 0), (0, .6), (1, .1), (0, -.1))]; mesh(V, [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(4) for j in range(4)] + [(0, 1, 2, 3), (16, 17, 18, 19)], S('black'), .7); box((s * 29.4, 0, .2), (3.4, 3.2, .7), S('yellow'))

# ---- after the end
@piece('Synth')
def f(): # a clean box: a bed of light with wafers on it, a gantry with needles, gas behind
    base(136, 136, 12, 'white'); K = 'white'; soft(box((0, 0, 34), (116, 116, 44), S(K)), 1.6); mouth(1, 0, K); mouth(-1, 0, K); [box((x, s * 58.2, 34), (.6, .4, 40), S('ink')) for x in (-20, 20) for s in (-1, 1)]; [slats((s * 40, 58, 34), pi / 2, 26, 28, 8, K) for s in (-1, 1)]; slats((-40, -58, 34), -pi / 2, 26, 28, 8, K)
    for y in (-64, 64): # two more ways in
        lathe((-65, y - 24, 59.4), [(.8, 0), (.8, 1), (2.2, 1), (2.2, 47), (.8, 47), (.8, 48)], S('zinc'), 'y', 12); box((-57, y, 59.6), (16, 46, 1), S('steel')); [soft(box((-58, y + s * 25, 63), (19, 1.2, 12), S('zinc')), .3) for s in (-1, 1)]
        e = 1 if y > 0 else -1; soft(box((-46.6, y, 69.6), (6, 51.6, 27.6), S(K)), .8); box((-49.7, y, 68.6), (.4, 46, 19), S('ink')); [box((-50 - .4 * (i % 2), y - 19 + 7.6 * i, 68.8), (.4, 7.4, 18.6), S('rubber'), (0, random.uniform(-.04, .04), 0)) for i in range(6)]; box((-49.9, y, 81), (.8, 51.6, 4), S('hazard'))   # what lies on the table goes in behind the strips
        strut((-52, e * 62, 13), (-52, e * 84, 57), sq(4), S('zinc'), (1, 0, 0)); box((-52, e * 72, 57.8), (22, 32, 1.6), S('zinc')); box((-52, e * 62.6, 13), (9, 8, 1.4), S('zinc')); [bolt((-52 + k, e * 64.6, 13.6), 'z', S('zinc'), .9) for k in (-3, 3)]
    soft(box((0, 0, 97), (82, 108, 5), S('dark')), .8); box((0, 0, 99.8), (62, 84, 1), lit('Bed'))
    for x in (-1, 1):
        for y in (-1, 1): strut((x * 41, y * 54, 56), (x * 41, y * 54, 206), sq(5), S('alu'), (1, 0, 0)); [box((x * 41, y * 54, z), (7, 7, 3), S('zinc')) for z in (100, 203)]
    soft(box((0, 0, 212), (94, 120, 15), S(K)), 2.2, 2); [slats((0, s * 60, 212), s * pi / 2, 62, 10, 4, K) for s in (-1, 1)]; [box((x, 0, 204.2), (5, 96, .5), light('GX_Tube', (.95, .97, 1.), 6.)) for x in (-32, 32)]; [box((s * 43, y, 128), (.7, 1.2, 54), S('alu')) for s in (-1, 1) for y in (-27, 27)] ; [box((s * 43, 0, 154), (1, 104, 2), S('alu')) for s in (-1, 1)]
    for s in (-1, 1): strut((-39, s * 48, 172), (39, s * 48, 172), sq(6, 5), S('alu')); box((0, s * 48, 175), (76, 2, 1.2), S('steel')); soft(box((-8, s * 47, 176), (17, 12, 6), S('dark')), .6)
    soft(box((-8, 0, 173), (12, 90, 9), S('yellow')), .8); box((-1.7, 0, 173), (.6, 84, 2), S('steel')); soft(box((-10, -8, 165), (20, 24, 12), S('dark')), .8); [lathe((-10, -8 + s * 7, 154), [(1.6, 0), (1.6, 8)], S('steel'), 'z', 14) for s in (-1, 1)]; lathe((-10, -8, 154), [(3.4, 0), (3.4, 8)], S('steel'), 'z', 18); soft(box((-10, -8, 142.5), (18, 22, 25), S('alu')), 1.4); box((-.8, -8, 144.5), (.4, 14, 10), S('ink')); lathe((-10, -8, 123), [(6, 0), (7, 1), (7, 8)], S('dark'), 'z', 20); [lathe((-10 + 3.2 * k, -8, 103.8 + abs(k) * 3.4), [(.3, 0), (.5, 6), (1.2, 8), (1.2, 20)], S('copper'), 'z', 10) for k in (-1, 0, 1)]   # let down on its slide till the middle needle all but touches a part
    hose([(-14, 40, 172), (-22, 30, 188), (-24, 6, 184), (-17, -4, 154)], 1.6, 'black', 8); [(box((-20 + 10 * i, 24 - 16 * j, 101.4), (7.4, 7.4, 1.6), S('dark')), box((-20 + 10 * i, 24 - 16 * j, 102.6), (5.6, 5.6, .8), S('copper' if (i + j) % 2 else 'steel'))) for i in range(5) for j in range(4)]
    for i in range(3): x = -34 + 23 * i; drum((x + 34 - 6 * i, 65, 13), 7.6, 92, ('red', 'blue', 'green')[i], n=24, dome=.7); lathe((x + 34 - 6 * i, 65, 104), [(2, 0), (2, 5), (3, 5), (3, 8)], S('copper'), 'z', 10); tube([(x + 34 - 6 * i, 65, 110), (x + 34 - 6 * i, 64, 128), (x + 34 - 6 * i, 58, 140), (x + 34 - 6 * i, 56, 212)], 1.1, S('copper'), 7)
    box((17, 66, 74), (64, 18, 2), S('zinc')); cabinet((34, -60, 26), -pi / 2, 38, 8, 74, 'paint', True, False); stop((8, -58.4, 46), -pi / 2); tower_light((40, -52, 219)); sign((-20, -58.2, 47), -pi / 2, 9, 'mind'); tag((0, -58.2, 30), -pi / 2, 12, 7)
@piece('Fusion')
def f(): # a small tokamak: a ring in a cage of coils, a column through its middle, water in at the front
    soft(box((0, 0, 8), (134, 188, 16), S('concrete')), 1.6); K = 'alu'; lathe((0, 0, 14), [(34, 0), (34, 4), (28, 5), (28, 14), (24, 16)], S('dark'), 'z', 48); ring((0, 0, 18), 'z', 31, 16, b=1.2); lathe((0, 0, 28), [(13, 0), (13, 160)], S('copper'), 'z', 32); [lathe((0, 0, z), [(14, 0), (14, 4)], S('dark'), 'z', 32) for z in range(40, 180, 17)]; lathe((0, 0, 184), [(24, 0), (28, 2), (28, 10), (22, 13), (12, 14), (12, 20)], S('dark'), 'z', 48); ring((0, 0, 195.6), 'z', 24.4, 14, b=1.)
    n, m = 48, 16; torus = lambda R, r, z, mat, n=48, m=16: mesh([((R + r * cos(2 * pi * j / m)) * cos(2 * pi * i / n), (R + r * cos(2 * pi * j / m)) * sin(2 * pi * i / n), z + r * sin(2 * pi * j / m)) for i in range(n) for j in range(m)], [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(n) for j in range(m)], mat, 1.2)
    torus(42, 18.6, 104, S('steel')); torus(58.6, 4.6, 104, lit('Plasma'), 60, 10); [torus(61.0, 1.1, 104 + d, S('copper'), 60, 6) for d in (-5.8, 5.8)]   # the star itself, seen through a slit between two irons, with clamps across it at uneven places
    for i in range(12):
        for d, w in (((-.17, 2.4),) if i % 2 else ((.17, 2.4),)): a = i * pi / 6 + d; box((62.6 * cos(a), 62.6 * sin(a), 104), (1.6, w, 12), S('cast' if i % 4 else 'steel'), (0, 0, a))
    def coil(R, r, z, mat, turns): # wound, turn beside turn: each a groove and a round back
        m, k = 3 * turns, 10; g = lambda i: r * (1.13 if i % 3 else .97); return mesh([((R + g(i) * cos(2 * pi * j / k)) * cos(2 * pi * i / m), (R + g(i) * cos(2 * pi * j / k)) * sin(2 * pi * i / m), z + g(i) * sin(2 * pi * j / k)) for i in range(m) for j in range(k)], [(i * k + j, ((i + 1) % m) * k + j, ((i + 1) % m) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(m) for j in range(k)], S(mat), 1.)
    [coil(46, 3.5, z, 'copper', 72) for z in (75, 133)]
    for i in range(24): a = 2 * pi * (i + .5) / 24; q = len(parts); [box((r0, 0, z), (1.2 if r0 != 46 else 9.6, 2.2, 9.6 if r0 != 46 else 1.2), S('zinc')) for z0 in (75, 133) for r0, z in ((41, z0), (51, z0), (46, z0 + 4.6), (46, z0 - 4.6))] if i % 2 else None; box((61, 0, 104 + (9 if i % 2 else -9)), (3.4, 7, 5), S('cast')); [bolt((62.7, s * 2, 104 + (9 if i % 2 else -9)), 'x', S('steel'), .6) for s in (-1, 1)]; set_down(q, (0, 0, 0), a)
    for z, m in ((90, 'blue'), (118, 'red')): # rings of pipe that feed and drain the jacket, with a tee, a union and a hose at every coil
        torus(64.6, 1.9, z, S(m), 48, 8)
        for i in range(12): a = i * pi / 6; c, d = cos(a), sin(a); tube([(c * 64.6, d * 64.6, z), (c * 60, d * 60, z + (3 if z < 104 else -3)), (c * 54, d * 54, z + (4 if z < 104 else -4))], 1.1, S('zinc'), 7); lathe((c * 64.6, d * 64.6, z - 2.6), [(2.6, 0), (2.6, 5.2)], S('zinc'), 'z', 8)
    for i in range(6): # ports with windows and what looks through them
        a = i * pi / 3; q = len(parts); lathe((56, 0, 104), [(9, 0), (9, 7), (11.6, 7), (11.6, 9.4), (8.2, 9.8), (7.6, 9.2)], S('zinc'), 'x', 28); ring((65.4, 0, 104), 'x', 10, 12, b=.55); lathe((65.2, 0, 104), [(7.6, 0), (7.6, .4)], lit('Plasma'), 'x', 24); [box((66, 0, 104), (.6, 15.6, .8), S('dark')), box((66, 0, 104), (.6, .8, 15.6), S('dark'))]; set_down(q, (0, 0, 0), a)
    for i in range(12):
        a = i * pi / 6; q = len(parts); O = [(17, 60), (30, 54), (52, 58), (66, 74), (70, 104), (66, 134), (52, 150), (30, 154), (17, 148)]; I = [(20, 70), (32, 64), (49, 67), (58, 79), (62.5, 104), (58, 129), (49, 141), (32, 144), (20, 138)]
        V = [(x, y, z) for y in (-3.6, 3.6) for x, z in O + I]; k = len(O); mesh(V, [(j, j + 1, k + j + 1, k + j) for j in range(k - 1)] + [(2 * k + j, 2 * k + j + 1, 3 * k + j + 1, 3 * k + j) for j in range(k - 1)] + [(b + j, b + j + 1, 2 * k + b + j + 1, 2 * k + b + j) for b in (0, k) for j in range(k - 1)] + [(0, k, 3 * k, 2 * k), (k - 1, 2 * k - 1, 4 * k - 1, 3 * k - 1)], S('dark')); soft(box((68.4, 0, 104), (6, 10, 15), S('zinc')), .8); [bolt((71.4, s * 3, 104 + d), 'x', S('steel'), .8) for s in (-1, 1) for d in (-4.6, 4.6)]; [box((30, 0, z), (12, 9.4, 4), S('zinc')) for z in (56.4, 151.8)]; [strut((u[0] + .3, 0, u[1]), (v[0] + .3, 0, v[1]), sq(4.2, 1.6), S('steel' if i % 3 else 'copper'), (0, 1, 0)) for u, v in zip(O[2:7], O[3:8])]; [box((56.4, s * 3.9, z), (9, .7, 3), S('zinc')) for s in (-1, 1) for z in (68, 140)]; [bolt((x, s * 3.7, z), 'y', S('zinc'), .8, s) for s in (-1, 1) for x, z in ((25, 60), (41, 57), (62, 76), (66, 92), (66, 116), (62, 132), (41, 151), (25, 149))]; strut((57, 0, 17), (57, 0, 64), sq(5), S('dark'), (1, 0, 0)) if i % 2 else None; set_down(q, (0, 0, 0), a + pi / 12)
    for x in (-1, 1):
        for y in (-1, 1): box((x * 58, y * 82, 17), (15, 15, 2), S('yellow')); [bolt((x * 58 + i * 5, y * 82 + j * 5, 18), 'z', S('zinc'), 1.) for i in (-1, 1) for j in (-1, 1)]; strut((x * 58, y * 82, 18), (x * 58, y * 82, 196), hbeam(9, 9), S('yellow'), (1, 0, 0)); strut((x * 58, y * 82, 198), (x * 14, y * 14, 199.6), hbeam(7, 8), S('yellow')); e_ = lambda d, z: (x * (58 - .543 * d), y * (82 - .84 * d), z); strut(e_(3, 165), e_(33, 196), sq(4), S('yellow')); soft(box((x * 58, y * 82, 168), (11.4, 11.4, 11), S('yellow')), .5); [bolt((x * 58 + i * 3, y * 82 - y * 5.8, z), 'y', S('zinc'), .9, -y) for i in (-1, 1) for z in (165, 171)]; [bolt((x * 58 - x * 5.8, y * 82 + i * 3, z), 'x', S('zinc'), .9, -x) for i in (-1, 1) for z in (165, 171)]; soft(box(e_(28.5, 194), (15, 8, 1.6), S('yellow'), (0, 0, math.atan2(y * .84, x * .543))), .3)   # the brace lands on a collar round the post and on a plate under the beam
    for s in (-1, 1): strut((-54, s * 82, 200), (54, s * 82, 200), hbeam(8, 9), S('yellow')); strut((s * 58, -78, 200), (s * 58, 78, 200), hbeam(8, 9), S('yellow'))
    # the beam that lights it: a wide barrel straight at the ring, its tank and pump, on a stand of its own
    lathe((0, -63, 104), [(9, 0), (9, -3), (12.6, -3), (12.6, -5.4), (9.6, -5.6), (9.6, -14), (13.4, -14), (13.4, -16.4), (13, -16.6), (13, -30), (13.4, -30), (13.4, -31.6), (6, -33)], S('white'), 'y', 36); ring((0, -67.4, 104), 'y', 11, 14, b=.7); ring((0, -78.4, 104), 'y', 11.6, 14, b=.7); [lathe((0, y, 104), [(13, 0), (13.5, 0), (13.5, 1.6), (13, 1.6)], S('steel'), 'y', 36) for y in (-84, -90)]
    [strut((x, -86, 17), (x * .8, -86, 93), sq(4), S('yellow'), (0, 1, 0)) for x in (-11, 11)]; strut((-10, -86, 50), (10, -86, 50), sq(3), S('yellow')); lathe((0, -86, 116), [(4, 0), (4, 6), (6, 6), (6, 8), (5, 8.4), (5, 20), (3, 22)], S('blue'), 'z', 20); hose([(5, -86, 128), (16, -88, 126), (18, -88, 90), (18, -87, 20)], 1.6, 'black', 8); sign((0, -96.3, 104), -pi / 2, 7, 'mind')
    port((-68, 0, 62), (-1, 0, 0), 14, 8); tube([(-55, 0, 62)] + arc((-50, 0, 62), (-42, 0, 62), (-40, 0, 48), 6) + arc((-40, 0, 38), (-40, 0, 27), (-28, 0, 26), 6), 6, S('zinc'), 16)
    for x in (30, -2): drum((x, -80, 17), 12, 84, 'blue' if x > 0 else 'zinc', n=30, dome=.5) if x > 0 else drum((-36, -78, 17), 12, 84, 'zinc', n=30, dome=.5)
    for i in range(12): # the current: thick cables from the head of the column down to every coil, tied together on the way
        c, d = cos(i * pi / 6 + pi / 12), sin(i * pi / 6 + pi / 12); hose([(c * 20, d * 20, 192), (c * 34, d * 34, 188), (c * 44, d * 44, 172), (c * 47, d * 47, 154)], 1.5, ('black', 'red', 'black', 'blue')[i % 4], 7)
    for s in (-1, 1): # trays along the frame, full of cable, and a rack of pipes under them
        [strut((-54, s * 74 + k * 5, 189), (54, s * 74 + k * 5, 189), sq(.7, 5), S('zinc')) for k in (-1, 1)]; [box((x, s * 74, 187), (2, 10, .6), S('zinc')) for x in range(-50, 51, 10)]; [tube([(-55, s * 74 - 3.4 + 1.7 * k, 188.4 + (k % 2) * .9), (-18, s * 74 - 3.2 + 1.7 * k, 188.6), (20, s * 74 - 3.4 + 1.6 * k, 188.4 + (k % 2)), (55, s * 74 - 3.4 + 1.7 * k, 188.4)], .95, S(('black', 'red', 'black', 'blue', 'black')[k]), 6) for k in range(5)]
        [hose([(x, s * 74, 188), (x * .9, s * 62, 180), (x * .7, s * 50, 168), (x * .62, s * 44, 152)], 1.2, 'black', 6) for x in (-34, 0, 36)]
        for i, m in enumerate(('zinc', 'blue')): pipe([(-60, s * (58 - 7 * i), 17), (-60, s * (58 - 7 * i), 30 + 6 * i), (52, s * (58 - 7 * i), 30 + 6 * i), (52, s * (40 - 7 * i), 30 + 6 * i), (30, s * (32 - 5 * i), 30 + 6 * i)], 2.2, m, 5, 9)
        [box((x, s * 54.6, 34), (2, 14, 14), S('dark')) for x in (-30, 10)]; [box((x, s * 54.6, 22), (3, 4, 12), S('dark')) for x in (-30, 10)]
        for x in (-1, 1): [bolt((x * 58 + i * 3, s * 82 - s * 4.6, z), 'y', S('zinc'), .9, -s) for i in (-1, 1) for z in (26, 40, 176, 190)]; plate([(x * 53, 184), (x * 53, 196), (x * 38, 196)], s * 82 - .7, s * 82 + .7, S('yellow'))
    for i in range(16): a = 2 * pi * i / 16; bolt((21 * cos(a), 21 * sin(a), 30), 'z', S('zinc'), 1.)
    [pipe([(x, -79, 100), (x, -79, 116), (x * .8, -62, 122)], 2.8, 'zinc', 6, 12) for x in (30, -36)]; cabinet((34, 82, 17), pi / 2, 50, 22, 104, 'paint', True); cabinet((-26, 82, 17), pi / 2, 40, 20, 84, 'dark', False); [hose([(26 + 8 * i, 78, 121), (24 + 6 * i, 70, 140), (18 + 4 * i, 52, 158), (10 + 3 * i, 24, 190)], 1.7, ('black', 'red', 'blue')[i], 8) for i in range(3)]; gauge((-46, -65.4, 80), pi, 5); stop((58.8, 82, 96)); beacon((58, 82, 205)); beacon((-58, -82, 205)); [box((x, s * 94.2, 9), (44, .5, 8), S('hazard')) for x in (-38, 38) for s in (-1, 1)]

if __name__ == '__main__': go()
