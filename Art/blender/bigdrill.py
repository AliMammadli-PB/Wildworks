"""The miner that stands on a bed of ore: a derrick over the hole, a drill head that rides up and down in it, an auger, a trough and a crusher that gives the ore to the belt.
  blender -b -P Art/blender/bigdrill.py [-- names]       after Tools/fetch_polyhaven.py; WW_QUICK=1: a look only
Writes Art/genesis/works/GX_<Name>.glb, as works.py does; then Tools/works_import.py. The small miner (works.py, Miner and Drill) stays for the ones that stand in saved games.
Centimetres, X forward, Blender's Y: in the game it is -Y. Kept by the code (GenesisBelt.cpp): the belt leaves at x +150, its top at z 62; the post with the plug at x -62, y -124; the hole at x -20.
MinerHead slides along Z, its origin is the hole at the ground when the head is right up; MinerAuger slides with it and turns about Z."""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy   # mathutils comes with it, so it goes first
from mathutils import noise
from works import *
import works
pieces.clear(); HX = -20.; M = 58. # the hole, and half the side of the mast
rod = lambda a, b, r, mat, n=10: tube([a, b], r, S(mat), n)
def flangebolts(at, axis, w, h, s=1): bolts(at, axis, w, h, 2, 2, r=1., s=s)
FACE = dict(front=0., left=pi / 2, back=pi, right=-pi / 2)
def strip(a, b, face, kind='Calm', w=1.8): # the thin light that tells from afar how it does
    n = Vector((cos(FACE[face]), sin(FACE[face]), 0)); a, b = Vector(a), Vector(b); up = (0, 0, 1) if abs((b - a).normalized().z) < .5 else n; strut(a, b, sq(w + 2.4, 1.6) if up == n else [(-.8, -w / 2 - 1.2), (.8, -w / 2 - 1.2), (.8, w / 2 + 1.2), (-.8, w / 2 + 1.2)], S('ink'), up); d = (b - a).normalized() * 1.2; a, b = a + n * .7 + d, b + n * .7 - d; strut(a, b, sq(w, .6) if up == n else [(-.3, -w / 2), (.3, -w / 2), (.3, w / 2), (-.3, w / 2)], lit(kind), up)
def halo(loops, rim): # a band round each outline [(across, up)], the letter on its left: bright at the letter, nothing at its outer edge
    V, F, fade = [], [], []
    for q in loops:
        n, m = len(q), len(V)
        for k, a in enumerate(q):
            u, v = (a - q[k - 1]).normalized(), (q[(k + 1) % n] - a).normalized(); w = Vector((u.y + v.y, -u.x - v.x)); w = w.normalized() if w.length > 1e-4 else Vector((v.y, -v.x)); w /= max(.5, w.dot(Vector((v.y, -v.x))))
            for d, f in ((-.15, 1.), (rim, 0.)): e = a + w * d; V.append((.1, e.x, e.y)); fade.append(f)
        F += [(m + 2 * k, m + 2 * k + 1, m + 2 * ((k + 1) % n) + 1, m + 2 * ((k + 1) % n)) for k in range(n)]
    o = mesh(V, F, lit('Halo')); o.data.attributes.new('fade', 'FLOAT', 'POINT').data.foreach_set('value', fade)
def outlines(faces, at): # the open edges of a flat mesh, walked with the face on the left
    side = {(f[k - 1], f[k]) for f in faces for k in range(len(f))}; nxt = {a: b for a, b in side if (b, a) not in side}; out = []
    while nxt:
        a, b = nxt.popitem(); q = [a]
        while b != q[0]: q.append(b); b = nxt.pop(b)
        out.append([at(i) for i in q])
    return out
def title(t, at, face, h, mat='figure', rim=0.): # slim figures, h tall. The number of a machine has a dim light behind it, of the strip's green, so that it is read in shade and at night too
    if not rim and mat == 'figure' and h >= 17 and len(t) == 2 and t.isdigit() and int(t) <= 26: title(t, at, face, h, None, max(1.3, h * .034))
    c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = h * .0137; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.resolution_u = 5 if rim else 8; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); q = len(parts); up = {}; P = lambda i: Vector((me.vertices[i].co.x * 100, me.vertices[i].co.y * 100))
    def root(i):
        while up.setdefault(i, i) != i: i = up[i]
        return i
    for e in me.edges: a, b = map(root, e.vertices); up[a] = b
    bars = set()
    for g in sorted({root(i) for i in range(len(me.vertices))}): # a one is a bare bar in this face: it is drawn anew with its stroke at the top, so that 11 is not two bars
        X, Y = zip(*[P(v.index) for v in me.vertices if root(v.index) == g]); x, X1, y, y1 = min(X), max(X), max(Y), min(Y); w = X1 - x
        if w < h * .3 and y - y1 > h * .6:
            bars.add(g); s = min(w, h * .14); one_ = [Vector(k) for k in ((X1, y), (x, y), (x - h * .15, y - h * .13), (x - h * .15, y - h * .13 - s), (x, y - s * 1.05), (x, y1), (X1, y1))]
            halo([one_], rim) if rim else mesh([(.4, *k) for k in one_], [tuple(range(7))], S(mat))
    rest = [tuple(p.vertices) for p in me.polygons if root(p.vertices[0]) not in bars]
    if rest and rim: halo(outlines(rest, P), rim)
    elif rest: own = sorted({i for f in rest for i in f}); at_ = {v: k for k, v in enumerate(own)}; mesh([(.4, *P(i)) for i in own], [tuple(at_[i] for i in f) for f in rest], S(mat))
    for o in parts[q:]: # a sheet has no inside, so mesh() may have turned its face to the wall, and the game does not draw a back
        [p.flip() for p in [p for p in o.data.polygons if p.normal.x < 0]]; o.data.update()
    set_down(q, at, FACE[face])
def round_on(objs): # figures laid round a tank whose axis is Z through the middle: what was sideways becomes a way along its skin
    for o in objs:
        for v in o.data.vertices: r, a = v.co.x, v.co.y / v.co.x; v.co.x, v.co.y = r * cos(a), r * sin(a)
def service(path, way, r=2.6): # the player's wire goes in at the socket; from there a conduit under the deck and up a wall to a head above the roof, where the cable to the pole begins. way: from the pipe to its wall
    p = [Vector(v) for v in path]; pipe([tuple(v) for v in p], r, 'dark', 12, 18, False); foot, top = p[-2], p[-1]; w = Vector(way); n = max(2, round((top.z - foot.z - 40) / 95)); K_ = S('dark')
    for i in range(n): z = foot.z + 40 + (top.z - foot.z - 110) * i / (n - 1); c = Vector((top.x, top.y, z)); lathe(c, [(r, -2), (r + .9, -2), (r + .9, 2), (r, 2)], S('steel'), 'z', 24); w.length > 0 and strut(c + w.normalized() * r, c + w, sq(5, 1.4), K_)
    head(top, r)
def head(top, r=2.6): # the insulator on the end of the conduit, the copper bolt the cable is tied to
    top = Vector(top); lathe(top, [(r, -10), (r + 1.4, -10), (r + 1.4, -2), (r + 3.4, -1), (r + 3.4, 1), (1.6, 1)], S('steel'), 'z', 28); lathe(top, [(1.6, 1), (5.4, 2), (5.8, 4), (3, 5.4), (4.9, 8), (5.2, 10), (2.7, 11.4), (4.4, 14), (4.6, 16), (2.2, 17.4), (1.4, 18)], S('brick2'), 'z', 30); lathe(top, [(1.2, 17), (1.2, 25), (2.3, 25), (2.3, 28), (.4, 28.6)], S('copper'), 'z', 20); HEADS.append(tuple(round(v, 1) for v in top + Vector((0, 0, 26))))
HEADS = [] # where the cable is tied, one for each machine
def rail(pts, z, h=92, mat='yellow', posts=True): # tubes round an edge: hand, knee and a kick plate
    P = [Vector((*p, z)) for p in pts]
    for k, r in ((h, 2.), (h * .52, 1.6)): tube([p + Vector((0, 0, k)) for p in P], r, S(mat), 8)
    for a, b in zip(P, P[1:]):
        strut(a + Vector((0, 0, 6)), b + Vector((0, 0, 6)), sq(.8, 11), S(mat)); n = max(1, round((b - a).length / 62))
        for i in range(n + 1): q = a.lerp(b, i / n); rod(q, q + Vector((0, 0, h)), 1.9, mat, 8); lathe(q, [(4, 0), (4, 1.2)], S(mat), 'z', 8)
def grate(x0, x1, y0, y1, z): # bars on edge, held in a frame
    n = int((x1 - x0) / 5); [box((x0 + (i + .5) * (x1 - x0) / n, (y0 + y1) / 2, z), (.7, y1 - y0, 3), S('zinc2')) for i in range(n)]; m = max(2, int((y1 - y0) / 16)); [box(((x0 + x1) / 2, y0 + (i + .5) * (y1 - y0) / m, z + .6), (x1 - x0, .8, 1.4), S('zinc2')) for i in range(m)]
    [box(((x0 + x1) / 2, y, z), (x1 - x0 + 1, 1.2, 6), S('dark')) for y in (y0, y1)]; [box((x, (y0 + y1) / 2, z), (1.2, y1 - y0 + 1, 6), S('dark')) for x in (x0, x1)]
def lamp(at, yaw, tilt=.55): # a flood light on its fork
    q = len(parts); soft(box((0, 0, 0), (9, 26, 19), S('black')), 1.2); [box((-6, y, 0), (5, .8, 16), S('black')) for y in range(-10, 11, 4)]; box((4.7, 0, 0), (.5, 22, 15), lit('Tube')); [box((5.4, y, 0), (.5, .6, 16), S('zinc')) for y in (-6, 0, 6)]; [o.data.transform(Matrix.Rotation(tilt, 4, 'Y')) for o in parts[q:]]
    [box((0, s * 14.2, -5), (4, .8, 16), S('zinc')) for s in (-1, 1)]; box((0, 0, -13), (4, 29.2, .9), S('zinc')); rod((0, 0, -13), (0, 0, -22), 1.6, 'zinc'); set_down(q, at, yaw)
def jack(x, y): # an outrigger: a box beam, a cylinder in a striped sleeve, a foot that finds the ground
    sx, sy = (1 if x > 0 else -1), (1 if y > 0 else -1); soft(box((x, y, 46), (22, 22, 46), S('hazard')), .8); lathe((x, y, 69), [(8.6, 0), (8.6, 3), (6.4, 4), (6.4, 17), (4, 18)], S('dark'), 'z', 16); hose([(x, y - sy * 5, 84), (x - sx * 8, y - sy * 14, 86), (x - sx * 16, y - sy * 20, 62), (x - sx * 18, y - sy * 22, 30)], 1.2)
    lathe((x, y, -16), [(6, 0), (6, 42)], S('steel'), 'z', 16); lathe((x, y, -25), [(20, 0), (20, 3), (17, 5), (9, 9), (9, 12)], S('cast'), 'z', 20); [box((x + cos(a) * 12, y + sin(a) * 12, -16.5), (11, 1.4, 7), S('cast'), (0, 0, a)) for a in [pi / 4 + i * pi / 2 for i in range(4)]]; flangebolts((x + sx * 11.4, y, 46), 'x', 14, 34, sx)
def lumps(where, n, r, seed, mats=('rubble',)): # broken rock
    R = random.Random(seed)
    for _ in range(n):
        s = R.uniform(*r); b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=2, radius=1)
        cut = [(Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized(), R.uniform(.55, .85)) for _ in range(8)]
        for v in b.verts: d = v.co.normalized(); v.co = d * min([k / max(d.dot(a), .05) for a, k in cut] + [1.1]) * (1 + .13 * noise.noise(d * 2.6 + Vector((_ * 3.7, seed, 0))))
        me = bpy.data.meshes.new('l'); b.to_mesh(me); b.free(); V = [tuple(v.co * s) for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; turn(mesh(V, F, S(R.choice(mats)), .35), (R.uniform(0, 6), R.uniform(0, 6), R.uniform(0, 6)), where(R))

@piece('MinerBig', 4096)
def f():
    K, Y = 'paint', 'yellow'
    # the skid: two runners of heavy beam turned up at their ends, cross beams, plates to walk on
    for s in (-1, 1):
        strut((-138, s * 84, 11), (138, s * 84, 11), hbeam(16, 22, 1.8), S('dark')); [box((x, s * 92.6, 11), (1.6, 6.5, 18), S('dark')) for x in range(-120, 121, 40)]; [plate([(e * 138, 0), (e * 138, 22), (e * 152, 22), (e * 152, 13)][::e], s * 84 - 8, s * 84 + 8, S('dark')) for e in (-1, 1)]; [lathe((e * 146, s * 84 - 9, 16), [(3.2, 0), (3.2, 18)], S('steel'), 'y', 12) for e in (-1, 1)]
    [strut((x, -78, 13), (x, 78, 13), hbeam(12, 17, 1.4), S('dark')) for x in (-132, -92, HX - M, HX + M, 78, 130)]; [box((x, y, 22.6), (w, d, 1.1), S('zinc2')) for x, y, w, d in ((-112, 0, 52, 150), (58, 62, 116, 38), (58, -62, 116, 38))]
    [box((x, y, 23.4), (4.6, .9, .5), S('zinc2'), (0, 0, .78 if (i + j) % 2 else -.78)) for i, x in enumerate(range(4, 114, 9)) for j, y in enumerate((-76, -68, -60, -52, 52, 60, 68, 76))]
    for x in (-124, 118):
        for y in (-1, 1): strut((x, y * 74, 40), (x, y * 112, 40), sq(13, 13), S(K)); jack(x, y * 112); soft(box((x, y * 80, 32), (20, 14, 22), S('dark')), .6)
    # the mast: four corners of angle steel on bolted shoes, tied and crossed, open at the front where the head is seen
    top = 604
    for x in (-1, 1):
        for y in (-1, 1):
            strut((HX + x * M, y * M, 22), (HX + x * M, y * M, top), [(a * y, -b * x) for a, b in angle(13, 1.5)][::-x * y], S('blue2'), (1, 0, 0)); box((HX + x * (M - 5), y * (M - 5), 23.6), (30, 30, 2.4), S('blue2')); [bolt((HX + x * (M - 5) + a * 11, y * (M - 5) + b * 11, 24.8), 'z', S('zinc'), 1.5) for a in (-1, 1) for b in (-1, 1) if (a, b) != (-x, -y)]
            plate([(HX + x * M, 26), (HX + x * (M + 17), 26), (HX + x * M, 58)][::x], y * M - .8, y * M + .8, S('blue2')); [bolt((HX + x * (M + .8), y * (M - 7), z), 'x', S('zinc'), 1.1, x) for z in (246, 262, 368, 384, 484, 500)]
    levels = (252, 374, 490, 598)
    for z in levels: [strut((HX - M, y * M, z), (HX + M, y * M, z), channel(9, 13), S('blue2')) for y in (-1, 1)]; strut((HX - M, -M, z), (HX - M, M, z), channel(9, 13), S('blue2'))
    for z in (252, 598): strut((HX + M, -M, z), (HX + M, M, z), channel(9, 13), S('blue2'))
    for lo, hi in zip(levels, levels[1:]):
        for y in (-1, 1): # crossed angles with a plate where they meet
            for a, b in ((-1, 1), (1, -1)): strut((HX + a * (M - 4), y * (M + 1.2 + (1.3 if a > 0 else 0)), lo + 9), (HX + b * (M - 4), y * (M + 1.2 + (1.3 if a > 0 else 0)), hi - 9), sq(1.1, 8), S('blue2'), (0, y, 0)) if False else strut((HX + a * (M - 4), y * (M + 1.2 + (1.3 if a > 0 else 0)), lo + 9), (HX + b * (M - 4), y * (M + 1.2 + (1.3 if a > 0 else 0)), hi - 9), sq(1.1, 8), S('blue2'))
            lathe((HX, y * M + y * 3, (lo + hi) / 2), [(9, 0), (9, 1.2 * y)][::y], S('blue2'), 'y', 8); [bolt((HX + p, y * M + y * 4.2, (lo + hi) / 2 + q), 'y', S('zinc'), 1., y) for p, q in ((-5, 0), (5, 0), (0, 5), (0, -5))]
        for a, b in ((-1, 1), (1, -1)): strut((HX - M - 1.2 - (1.3 if a > 0 else 0), a * (M - 4), lo + 9), (HX - M - 1.2 - (1.3 if a > 0 else 0), b * (M - 4), hi - 9), sq(8, 1.1), S('blue2'), (1, 0, 0))
    for y in (-1, 1): # below the platform: knees, and one long brace on each side
        [strut((HX + x * (M - 2), y * (M + 1.5), 196), (HX + x * 14, y * (M + 1.5), 246), angle(7, 1), S('blue2')) for x in (-1, 1)]; strut((HX - M + 4, y * (M + 1.5), 34), (HX + M - 4, y * (M + 1.5), 118), sq(1.2, 9), S('blue2')); strut((HX - M + 2, y * M, 122), (HX + M - 2, y * M, 122), angle(8, 1), S('blue2'))
    for y in (-1, 1): # the rails the head runs on
        strut((HX + 40, y * 47, 232), (HX + 40, y * 47, 600), hbeam(7, 8, 1.2), S('steel'), (1, 0, 0)); [strut((HX + 40, y * 47, z), (HX + 40, y * M, z), sq(6, 8), S('blue2')) for z in (262, 374, 490, 588)]
    # the crown: two wheels with their ropes, a cap against the rain, a lamp for whatever flies
    for x in (-24, 24): strut((HX + x, -M, 611), (HX + x, M, 611), hbeam(10, 14, 1.4), S('dark'))
    for y in (-22, 22):
        lathe((HX - 14, y, 628), [(5, 0), (5, 1), (19, 1), (19, 2.5), (16.5, 4), (16.5, 5.5), (19, 7), (19, 8.5), (5, 8.5), (5, 9.5)], S('cast'), 'y', 32); [box((HX - 14 + cos(a) * 11, y + 4.7, 628 + sin(a) * 11), (13, 9.6, 2.4), S('cast'), (0, -a, 0)) for a in ()]; [soft(box((HX - 14, y + k, 622), (15, 2, 30), S('dark')), .5) for k in (-3, 12.4)]; bolt((HX - 14, y + 13.4, 628), 'y', S('zinc'), 2.2)
        [rod((HX - 14 + e * 17.6, y + 4.7, 628), (HX - 14 + e * 17.6, y + 4.7, 118 if e < 0 else 560), .8, 'zinc', 6) for e in (-1, 1)]
    soft(box((HX - 14, 4, 652), (54, 74, 2), S('blue2'), (0, .06, 0)), .5); [rod((HX - 14 + a * 24, 4 + b * 34, 617), (HX - 14 + a * 24, 4 + b * 34, 652), 1.4, 'zinc') for a in (-1, 1) for b in (-1, 1)]; beacon((HX - 14, 4, 653), 3.6); rod((HX + 40, 48, 600), (HX + 40, 48, 690), 1., 'zinc', 6); lathe((HX + 40, 48, 690), [(1.8, 0), (1.2, 5)], S('red'), 'z', 8)
    # the platform round it, its rail, the ladder in its hoops
    z = 262; x0, x1, y0, y1 = HX - 155, HX + M + 8, -150, 150 # wide enough to walk on: 81 between the mast and the rail, a man takes 68
    [strut((x0 + 2, y, z - 12), (x1 - 2, y, z - 12), channel(8, 14), S('dark')) for y in (y0 + 3, y1 - 3)]; [strut((x, y0 + 3, z - 12), (x, y1 - 3, z - 12), channel(8, 14), S('dark')) for x in (x0 + 3, HX - M, HX + M)]
    for q in ((x0, HX - M - 7, y0, y1), (HX - M - 5, x1, M + 8, y1), (HX - M - 5, x1, y0, -M - 8)): grate(*q, z - 2.5)
    rail([(x1, 66), (x1, y1 - 1), (x0 + 1, y1 - 1), (x0 + 1, 24)], z); rail([(x0 + 1, -36), (x0 + 1, y0 + 1), (x1, y0 + 1), (x1, -66)], z); [strut((HX + a * M, b * (M + 2), 196), (HX + a * M, b * (y1 - 4), 246), sq(7, 7), S('blue2'), (1, 0, 0)) for a in (-1, 1) for b in (-1, 1)]; [strut((HX - M, b * 46, 196), (x0 + 6, b * 46, 246), sq(7, 7), S('blue2')) for b in (-1, 1)]
    # The player climbs it (GenesisLadder.cpp has the same numbers): rungs every 25 from 38 to the deck, 52 between the stiles, which go on 104 over the deck to
    # hold on to; the cage begins over a man's head and leaves him 80 behind the rungs.
    lx = x0 - 14; ym = -6
    for y in (ym - 26, ym + 26):
        strut((lx, y, 2), (lx, y, z + 104), sq(5, 2.4), S(Y), (0, 1, 0)); strut((lx, y, z - 6), (x0 + 3, y, z - 6), sq(3, 5), S(Y)); strut((lx, y, z + 90), (x0 + 1, y + (4 if y > ym else -4), z + 90), sq(3, 3), S(Y)); box((lx, y, 1.6), (15, 11, 1.4), S('dark')); [bolt((lx + e * 5, y, 2.3), 'z', S('zinc'), 1.1) for e in (-1, 1)]
        strut((lx, y, 132), (HX - M - 1, y, 132), sq(3, 4), S(Y))
    for i in range(10): k = 38 + i * 25; rod((lx, ym - 26, k), (lx, ym + 26, k), 1.5, 'zinc', 12); [lathe((lx, ym + s * 24.8, k), [(2.5, 0), (2.5, -s * 1.2)][::s], S('zinc'), 'y', 12) for s in (-1, 1)]
    hoop = lambda k: [(lx, ym - 26, k)] + [(lx - 40 - 40 * sin(a), ym - 40 * cos(a), k) for a in [pi * i / 14 for i in range(15)]] + [(lx, ym + 26, k)]
    [tube(hoop(k), 1.6, S(Y), 8) for k in (222, 270, 318, 364)]; [rod(hoop(222)[i], hoop(364)[i], 1.1, Y, 8) for i in (2, 5, 8, 11, 14)]
    [lamp((x1 + 3, s * 92, z + 116), s * .25, .62) for s in (-1, 1)]; [rod((x1 + 2, s * 92, z + 90), (x1 + 3, s * 92, z + 96), 1.6, 'zinc') for s in (-1, 1)]
    # the mouth of the hole: a collar in a striped guard, half open to the front, water to lay the dust
    lathe((HX, 0, 4), [(33, 0), (41, 0), (41, 18), (45, 18), (45, 21), (33, 21)], S('cast'), 'z', 40, .5); lathe((HX, 0, 4), [(32.9, 21), (32.9, 0), (30, 0), (30, 21.4)], S('cast'), 'z', 40); ring((HX, 0, 25), 'z', 41.5, 16, b=1.)
    C = 47.; w = [(C * cos(a), C * sin(a)) for a in [pi * .30 + i * pi * 1.40 / 24 for i in range(25)]]; w += [(x * (C - 1.2) / C, y * (C - 1.2) / C) for x, y in w[::-1]]; o = beam(w, 24, 62, S('hazard')); o.data.transform(Matrix(((0, 1, 0, HX * .01), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1))))
    tube([(HX + (C + 1.5) * cos(a), (C + 1.5) * sin(a), 68) for a in [pi * .3 + i * pi * 1.4 / 24 for i in range(25)]], 1.7, S('blue'), 8); [lathe((HX + 46 * cos(a), 46 * sin(a), 64), [(.8, 0), (1.5, 1), (1.5, 4)], S('copper'), 'z', 8) for a in [pi * .36 + i * pi * 1.28 / 8 for i in range(9)]]; [rod((HX + C * cos(a), C * sin(a), 58), (HX + (C + 1.5) * cos(a), (C + 1.5) * sin(a), 68), 1., 'zinc', 6) for a in (pi * .4, pi * .8, pi * 1.2, pi * 1.6)]
    # what comes up slides onto a trough with a ribbed belt that carries it into the crusher; the pieces that ride there are the game's (GenesisLodes.cpp), of the ore that is dug
    a, b = Vector((HX + 40, 0, 27)), Vector((88, 0, 126)); d = (b - a).normalized(); up = Vector((-d.z, 0, d.x))
    for s in (-1, 1): strut(a + Vector((0, s * 25, 6)), b + Vector((0, s * 25, 6)), channel(4, 22, 1.), S('blue2')); [bolt(a.lerp(b, k) + Vector((0, s * 27.2, 6)), 'y', S('zinc'), 1.1, s) for k in (.06, .28, .5, .72, .94)]; strut(a.lerp(b, .55) + Vector((0, s * 25, -6)), (54, s * 32, 23), sq(6, 6), S('blue2')); strut(a.lerp(b, .55) + Vector((0, s * 25, -6)), (24, s * 32, 23), sq(4, 4), S('blue2'))
    strut(a + up * 2, b + up * 2, sq(45, 2.2), S('rubber')); strut(a - up * 8, b - up * 8, sq(45, 1.6), S('rubber')); [strut(a.lerp(b, k) + up * 4.6 - d * .8, a.lerp(b, k) + up * 4.6 + d * .8, sq(43, 4), S('rubber')) for k in [i / 9 for i in range(1, 9)]]; [lathe(p + Vector((0, -23, 0)) - up * 3, [(4.6, 0), (4.6, 46)], S('zinc'), 'y', 16) for p in (a, a.lerp(b, .5), b)]
    pm = a.lerp(b, .72); motor((pm.x, -32, pm.z), (0, -1, 0), 8, 27, 'blue'); soft(strut((pm.x, -28.6, pm.z), (b.x, -28.6, b.z), sq(3.4, 15), S('hazard')), .5); [lathe((e.x, -30.6, e.z), [(2.4, 0), (2.4, -1)], S('zinc'), 'y', 10) for e in (pm, b)]   # what drives it: a small motor, its chain under a guard
    lumps(lambda R: (lambda t, r: (HX + r * cos(t), r * sin(t), R.uniform(25, 29)))(R.uniform(-1., 1.), R.uniform(35, 48)), 20, (2.6, 6), 6)
    # the crusher: a hopper over a cast jaw, a flywheel with its belts, a hood to the belt
    fx = 103; soft(box((fx, 0, 78), (50, 86, 96), S(K)), 1.6); [box((fx, s * 43.6, 78 + k), (46, 2.6, 4), S(K)) for s in (-1, 1) for k in (-34, 0, 34)]; [box((fx + k, s * 43.6, 78), (4, 2.4, 88), S(K)) for s in (-1, 1) for k in (-21, 21)]
    H0 = [(fx - 25, -36), (fx + 22, -36), (fx + 22, 36), (fx - 25, 36)]; H1 = [(fx - 34, -48), (fx + 34, -48), (fx + 34, 48), (fx - 34, 48)]
    for i in range(4): # four plates that lean out
        j = (i + 1) % 4; (p, q), (r, s), (u, v), (m, n) = H0[i], H0[j], H1[i], H1[j]; hi = 172 if i != 3 else 150; k = (hi - 125) / 47; A = [(p, q, 125), (r, s, 125), (r + (m - r) * k, s + (n - s) * k, hi), (p + (u - p) * k, q + (v - q) * k, hi)]; c = Vector((fx, 0, 148)); nrm = (Vector(A[1]) - Vector(A[0])).cross(Vector(A[3]) - Vector(A[0])).normalized(); mesh(A + [tuple(Vector(e) + nrm * 1.6) for e in A], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], S('yellowsheet'))
        if i != 3: strut(A[3], A[2], angle(5, 1), S('blue2'))
        for t in (.12, .37, .63, .88): e = Vector(A[3]).lerp(Vector(A[2]), t).lerp(Vector(A[0]).lerp(Vector(A[1]), t), .12) + nrm * 1.4; tube([e, e + nrm * 1.3], 1.15, S('zinc'), 6)
    lumps(lambda R: (lambda u, v: (fx - 1 + 14.5 * u, 27 * v, 148 + 19 * (1 - max(u * u, v * v)) + R.uniform(-2, 1)))(R.uniform(-1, 1), R.uniform(-1, 1)), 95, (4, 8.5), 8); lumps(lambda R: (fx + R.uniform(-19, 19), R.uniform(-30, 30), R.uniform(150, 162)), 60, (1.6, 3.2), 9); box((fx, 0, 149), (56, 82, 2), S('ink'))   # filled to a heap: one sees from the ground that it holds stone
    fy = 60; lathe((fx - 2, 45, 96), [(4, 0), (4, 6), (31, 6), (31, 8), (26, 9), (26, 13), (31, 14), (31, 16), (9, 16), (9, 20), (4, 21), (4, 24)], S('cast'), 'y', 40); [lathe((fx - 2 + 17 * cos(t), 60.5, 96 + 17 * sin(t)), [(5, 0), (5, .9)], S('ink'), 'y', 14) for t in [2 * pi * i / 6 for i in range(6)]]; tube([(fx - 2 + 34 * cos(t), 56, 96 + 34 * sin(t)) for t in [pi * (-.15 + 1.3 * i / 20) for i in range(21)]], 1.4, S(Y), 6); [rod((fx - 2 + 34 * cos(t), 56, 96 + 34 * sin(t)), (fx - 2 + 34 * cos(t), 44, 96 + 34 * sin(t)), 1., Y, 6) for t in (0, pi * .5, pi)]
    motor((52, 74, 44), (0, -1, 0), 13, 40, 'blue'); soft(box((52, 58, 28), (34, 40, 8), S('dark')), .5); lathe((52, 74, 44), [(6, 0), (9, 1), (9, 7), (6, 8)], S('cast'), 'y', 18); [tube([(52 + 2, 77 + k, 53), (fx - 8, 54 + k * .6, 124)], .9, S('rubber'), 6) for k in (0, 2.4)]; [tube([(52, 77 + k, 35), (fx - 4, 54 + k * .6, 68)], .9, S('rubber'), 6) for k in (0, 2.4)]
    q = len(parts); mouth(1, 0, K); set_down(q, (82, 0, 0)); sign((fx + 25.4, 24, 114), 0, 15, 'mind'); tag((fx + 25.4, -20, 114), 0, 18, 11); [strut((fx + 20, s * 32, 70), (130, s * 32, 60), sq(5, 5), S('dark')) for s in (-1, 1)]
    # behind: the power pack, its fan, the oil in its tank, and the hoses that climb the mast
    soft(box((-116, 28, 62), (44, 92, 78), S('blue2')), 2.4, 2); soft(box((-116, 28, 102.6), (48, 96, 3), S('blue2')), 1.); slats((-116, 74.4, 62), pi / 2, 34, 52, 9, 'dark'); slats((-138.4, 44, 58), pi, 40, 46, 8, 'dark'); sign((-138.4, 4, 84), pi, 12); tag((-138.4, 4, 62), pi, 14, 8); [box((-138.8, y, 66), (1.2, 1, 66), S('ink')) for y in (17, 67)]; [soft(box((-139.6, 20, z), (2, 3, 7), S('black')), .4) for z in (48, 80)]
    lathe((-116, 28, 104), [(25, 0), (25, 7), (23, 8), (23, 3), (6, 3), (6, 5)], S('dark'), 'z', 36); [box((-116 + cos(t) * 14, 28 + sin(t) * 14, 107), (17, 6, .8), S('cast'), (.5, 0, t)) for t in [2 * pi * i / 7 for i in range(7)]]; [tube([(-116 + r * cos(t), 28 + r * sin(t), 112.4) for t in [2 * pi * i / 28 for i in range(29)]], .45, S('zinc'), 5) for r in (6, 11, 16, 21, 25)]; [rod((-116 - 25 * cos(t), 28 - 25 * sin(t), 112), (-116 + 25 * cos(t), 28 + 25 * sin(t), 112), .5, 'zinc', 5) for t in (0, pi / 3, 2 * pi / 3)]
    lathe((-134, -46, 48), [(3, 0), (19, 3), (21, 6), (21, 40), (19, 43), (3, 46)][::1], S(K), 'x', 28); [lathe((x, -46, 48), [(21.6, 0), (21.6, 3)], S('zinc'), 'x', 28) for x in (-126, -106)]; [box((x, -46, 27), (4, 34, 10), S('dark')) for x in (-124, -104)]; lathe((-112, -46, 68), [(4, 0), (4, 3), (5, 3), (5, 6)], S('black'), 'z', 14); gauge((-88, -46, 54), 0, 6)
    pipe([(-96, -30, 40), (-84, -30, 40), (-84, 0, 40), (-94, 12, 40)], 2.2, 'zinc', 6)
    [hose([(-96, 4 + i * 6, 96), (-86, 2 + i * 5, 116), (HX - M - 9, -14 + i * 6, 150), (HX - M - 9, -14 + i * 6, 250), (HX - M - 9, -14 + i * 6, 420)], 1.7) for i in range(5)]; [box((HX - M - 8, -2, z), (7, 36, 3), S('zinc')) for z in (170, 230, 300, 374, 414)]; [hose([(HX - M - 8, -14 + i * 6, 418), (HX - 40, -14 + i * 5, 440), (HX - 34, -10 + i * 4, 400), (HX - 30, -10 + i * 4, 360)], 1.6, ends=False) for i in ()]
    # beside it: the desk with its screen, spare rods in a rack, a chest for tools, an extinguisher
    cabinet((40, 96, 24), pi / 2, 52, 22, 112, K, True); stop((78, 104, 108), pi / 2); box((74, 100, 108), (22, 3, 14), S('blue2')); box((40, 90, 26), (60, 34, 4), S('dark')); tower_light((22, 92, 138))
    for x in (4, 84): strut((x, -92, 22), (x, -92, 116), sq(7, 7), S('blue2'), (1, 0, 0)); [strut((x, -90, k), (x, -112, k + 4), sq(5, 4), S('blue2')) for k in (52, 78, 104)]
    for j, k in enumerate((56, 82, 108)): [(lathe((-24, -99 - i * 9.4, k + 4 + i * 1.4), [(3, 0), (4.4, 2), (4.4, 108), (5.6, 110), (5.6, 120), (3.2, 122)], S('steel' if (i + j) % 2 else 'cast'), 'x', 14)) for i in range(2)]
    [soft(box((x, -103, 83), (3, 26, 84), S(K)), .6, 2) for x in (-27, 101)]; [strut((-27, -91, k), (101, -91, k), sq(4, 5), S(K)) for k in (46, 120)]; [strut((x, -113.6, k), (x, -113.6, k + 13), sq(3, 5), S(K), (1, 0, 0)) for x in (4, 84) for k in (54, 80, 106)]; [box((x, -116.4, 83), (3.2, .8, 80), S('yellow')) for x in (-27, 101)]   # a plate closes each end, so no rod slides out or meets a shoulder
    soft(box((44, -64, 34), (46, 24, 22), S(K)), 1.); box((44, -64, 45.8), (47, 25, 1.6), S('blue2')); [soft(box((44 + s * 13, -77, 42), (4, 1.6, 6), S('zinc')), .3) for s in (-1, 1)]; lathe((HX + M + 9, 44, 126), [(5, 0), (6.4, 2), (6.4, 36), (4, 41), (1.8, 42), (1.8, 46)], S('red'), 'z', 16); hose([(HX + M + 9, 44, 170), (HX + M + 16, 40, 166), (HX + M + 17, 37, 146)], .9, ends=False); [box((HX + M + 6, 44, z), (8, 14, 2), S('zinc')) for z in (134, 156)]
    sign((HX + M + 2, -36, 252), 0, 11, 'mind'); box((HX + M + 5, 0, 252), (1, 52, 12), S('hazard'))

    service([(-62, -122, 8), (-62, -122, 28), (-62, -43, 28), (-62, -43, 700)], (0, 9, 0)); soft(box((-62, -115, 14), (16, 24, 20), S(K)), 1., 2); soft(box((-62, -116, -8), (26, 30, 24), S('concrete')), 1.2, 2); [bolt((-62 + s * 9.6, -125, 4), 'z', S('zinc'), 1.2) for s in (-1, 1)]   # from the player's plug up the mast
    soft(box(((x0 + x1) / 2, y0 - 1, z + 50), (62, 2.4, 44), S(K)), .8, 2); title('13', ((x0 + x1) / 2, y0 - 2.4, z + 50), 'right', 32); strip((x0 + 4, y0 - 1, z - 9), (x1 - 4, y0 - 1, z - 9), 'right', 'LedGreen', 2.4)
@piece('MinerHead')
def f(): # origin: the hole at the ground with the head right up. Down by 150 at the most
    z = 508; Y = 'yellow'
    soft(box((8, 0, z), (56, 78, 34), S('cast')), 3., 2); [box((8, 0, z + k), (58.6, 80.6, 2.2), S('cast')) for k in (-8, 8)]; [bolt((x, s * 40.5, z + k), 'y', S('zinc'), 1.2, s) for s in (-1, 1) for x in (-12, 0, 12, 26) for k in (-12.5, 12.5)]
    for s in (-1, 1): # the slides with their rollers
        soft(box((40, s * 38, z), (13, 5, 86), S(Y)), .8); [lathe((40 + e * 8, s * 41, z + k), [(1.5, 0), (4.6, 0), (4.6, 6 * s), (1.5, 6 * s)][::s], S('steel'), 'y', 16) for e in (-1, 1) for k in (-36, 36)]; [bolts((40, s * 40.6, z + k), 'y', 7, 16, 2, 2, s=s) for k in (-16, 16)]
        motor((6, s * 21, z + 17), (0, 0, 1), 15, 48, 'blue'); hose([(-14, s * 22, z + 40), (-26, s * 20, z + 34), (-32, s * 12, z - 10), (-30, s * 6, z - 24)], 1.8)
    soft(box((37.2, 0, z), (3, 60, 26), S(Y)), .6); sign((38.8, 17, z - 5), 0, 14); tag((38.8, -12, z), 0, 24, 13); lathe((0, 0, z - 38), [(9, 0), (15, 0), (15, 5), (12, 7), (12, 22)], S('cast'), 'z', 28); ring((0, 0, z - 33), 'z', 13.4, 10, b=.8); lathe((0, 0, z + 17), [(8, 0), (8, 8), (5, 10), (5, 22)], S('steel'), 'z', 18)
    for s in (-1, 1): soft(box((12, s * 6, z + 74), (18, 3, 32), S('dark')), .6)
    lathe((12, -9, z + 82), [(4, 0), (4, 18)], S('steel'), 'y', 14); [box((x, 0, z + 62), (4, 62, 6), S('dark')) for x in (6, 18)]; [rod((12, s * 27, z + 16), (12, s * 27, z + 62), 2, 'dark') for s in (-1, 1)]

@piece('MinerAuger')
def f(): # origin as the head's; turns about Z
    lathe((0, 0, 236), [(6.4, 0), (6.4, 236)], S('steel'), 'z', 20); [lathe((0, 0, k), [(6.4, 0), (8.6, 2), (8.6, 14), (6.4, 16)], S('cast'), 'z', 6, .4) for k in (240, 350, 440)]
    R, hi, lo = 27., 236., 44.; turns = 6.2; n = int(turns * 28); V, F = [], []
    for i in range(n + 1): k = min(1, i / 26); R = 7.4 + 19.6 * k * k * (3 - 2 * k); a = -2 * pi * turns * i / n; z = hi - (hi - lo) * i / n; V += [(6.5 * cos(a), 6.5 * sin(a), z + 1.4), (R * cos(a), R * sin(a), z + 1.1), (R * cos(a), R * sin(a), z - 1.1), (6.5 * cos(a), 6.5 * sin(a), z - 1.4)]
    F = [q for i in range(1, n + 1) for k in (4 * i,) for q in ((k - 4, k - 3, k + 1, k), (k - 3, k - 2, k + 2, k + 1), (k - 2, k - 1, k + 3, k + 2))]; mesh(V, F, S('steel'), 1.2)
    lathe((0, 0, lo - 6), [(8, 0), (8, hi - lo + 10)], S('cast'), 'z', 18); lathe((0, 0, lo - 24), [(1, 0), (9, 14), (12, 22), (8, 26)], S('cast'), 'z', 12)
    for i in range(3): # three wings with teeth
        t = 2 * pi * i / 3; q = len(parts); soft(box((14, 0, lo - 8), (26, 5, 13), S('cast'), (0, -.42, 0)), .7); [lathe((9 + k * 6.4, 1, lo - 22 + k * 2.6), [(.5, 0), (2.4, 5), (2.4, 10)], S('steel'), 'z', 8) for k in range(3)]; set_down(q, (0, 0, 0), t)
    lumps(lambda Q: (lambda a, r, i: (r * cos(a), r * sin(a), hi - (hi - lo) * i + 3.4))(*(lambda i: (-2 * pi * turns * i, Q.uniform(11, 22), i))(Q.uniform(.17, .97))), 70, (1.8, 4.6), 11)

def wheel(): # the flywheel of the crusher turns in the game: cut out of the finished model, it goes on wearing that one's sheet
    import numpy as N
    out = Path(os.environ.get('WW_OUT', ROOT / 'Art/genesis/works')); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(out / 'GX_MinerBig.glb')); save = dict(export_format='GLB', export_yup=True, export_vertex_color='ACTIVE', use_selection=True, export_animations=False)
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        me = o.data; co = N.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) * 100; one, w = N.unique(N.round(co, 2), axis=0, return_inverse=True); w = w.ravel(); up = list(range(len(one)))
        def root(a):
            while up[a] != a: up[a] = up[up[a]]; a = up[a]
            return a
        for e in me.edges: up[root(w[e.vertices[0]])] = root(w[e.vertices[1]])
        r = N.array([root(k) for k in w]); ok = N.ones(len(one), bool); N.logical_and.at(ok, r, (N.hypot(co[:, 0] - 101, co[:, 2] - 96) < 31.6) & (co[:, 1] > 44.4) & (co[:, 1] < 70)); v = ok[r]
        if v.sum() < 50: continue
        bpy.context.view_layer.objects.active = o; o.select_set(True); [f.__setattr__('select', False) for f in (*me.polygons, *me.edges)]; me.vertices.foreach_set('select', v); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='VERT'); bpy.ops.object.mode_set(mode='OBJECT'); me.vertices.foreach_set('select', v); before = set(bpy.data.objects)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT'); q = next(x for x in bpy.data.objects if x not in before); q.data.transform(Matrix.Translation((-1.01, -.57, -.96))); q.name = q.data.name = 'GX_MinerWheel'
        [x.select_set(x is not q) for x in bpy.data.objects]; bpy.ops.export_scene.gltf(filepath=str(out / 'GX_MinerBig.glb'), export_image_format='AUTO', **save); [x.select_set(x is q) for x in bpy.data.objects]; bpy.ops.export_scene.gltf(filepath=str(out / 'GX_MinerWheel.glb'), export_image_format='NONE', **save); print('WW wheel', len(q.data.polygons), [m.name for m in q.data.materials]); return
    print('WW wheel: it was cut out before')
if __name__ == '__main__':
    works.only = only
    if 'wheel' not in only: go()
    if not only or 'wheel' in only or 'MinerBig' in only: wheel()
