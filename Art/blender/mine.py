"""The mine under the mountain, on a grid of 4 m: cells of hewn rock, timber, rails, a tub, a lift, a pump.
  blender -b -P Art/blender/mine.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
A cell of rock is seen from its inside only; its middle is the origin, its floor the zero level. Every opening has one outline, the same from its left and its right, so that any cell meets any other in any turn. Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from places import *
from house import nail
from island import n2
from power import soften, black_, turned, angle_, flange, bolt, sharp, bare, grey, green, yellow, red, steel, rubber
import numpy as N
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
pieces.clear(); STEP, HALF, HIGH, SHAFT = 5., 140., 262., 118.
def stone(): return once('minestone', lambda: ph('rock_face_03', (.60, .56, .52), .5))
def mud(): return once('minemud', lambda: surface('MineFloor', picture(ROOT / 'Art/island/surfaces/rocky_trail_c.jpg', (.52, .50, .48)), picture(ROOT / 'Art/island/surfaces/rocky_trail_n.jpg', data=True), None, k=.72))
def hewn(P, size, seed, tilt=.38): # rock broken along flat faces: each point belongs to the nearest of many small planes
    r = N.random.default_rng(seed); lo, hi = P.min(0) - size, P.max(0) + size; n = int(N.prod((hi - lo) / size) * 1.1) + 8; S = r.uniform(lo, hi, (n, 3)); G = r.normal(0, tilt, (n, 3)); o = r.uniform(-.5, .5, n) * size * .30; _, i = cKDTree(S).query(P, workers=-1); return N.clip(o[i] + (G[i] * (P - S[i])).sum(1), -size * .4, size * .4)
def rough(P, seed): return .30 * hewn(P, 52, seed) + .27 * hewn(P, 21, seed + 1) + .2 * hewn(P, 9, seed + 2)
smooth = lambda t: (lambda t: t * t * (3 - 2 * t))(N.clip(t, 0, 1))
def bore(a, z, half=HALF, high=HIGH, r=62.): # how far outside the outline of a gallery; a: from its middle line
    x, y = N.abs(a) - (half - r), z - (high - r); return N.hypot(N.maximum(x, 0), N.maximum(y, 0)) + N.minimum(N.maximum(x, y), 0) - r
def soft(a, b, k=28.): h = N.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def rock(void, box_, gates, seed, floor=True, top=False): # void(x, y, z): under 0 where it is hollow; box_: half the size, height; gates: the sides that open: (axis, sign)
    hx, hy, H = box_; g = [N.arange(-h, h + .1, STEP) for h in (hx, hy)] + [N.arange(-25 if floor else 0, H + .1, STEP)]; X, Y, Z = N.meshgrid(*g, indexing='ij'); P = N.stack([X, Y, Z], -1).reshape(-1, 3); f = rough(P, seed)
    for ax, s in gates: # near an opening: the roughness all openings share
        d = (hx if ax == 0 else hy) - s * P[:, ax]; w = smooth(d / 60); near = w < 1; a = N.minimum(N.abs(P[near, 1 - ax]), 200); q = rough(N.vstack([N.stack([a * 0, a, N.minimum(P[near, 2], 320)], 1), ((0, 0, -30), (0, 200, 320))]), 900)[:-2]; f[near] = f[near] * w[near] + q * (1 - w[near])
    if top: # shafts stand on one another, in any turn
        for e, s in ((H, -1), (0, 1)) if top == 2 else ((H, -1),): d = s * (P[:, 2] - e); w = smooth(d / 60); near = w < 1; a = N.sort(N.abs(P[near, :2]), 1); q = rough(N.vstack([N.stack([a[:, 0], a[:, 1], a[:, 0] * 0], 1), ((0, 0, 0), (200, 200, 0))]), 950)[:-2]; f[near] = f[near] * w[near] + q * (1 - w[near])
    D = (void(X, Y, Z).ravel() + f + 5).reshape(X.shape)
    if floor: # trodden mud; at the openings flat
        w = N.ones_like(X)
        for ax, s in gates: w *= smooth(((hx if ax == 0 else hy) - s * (X if ax == 0 else Y)) / 60)
        c = N.array([[2.6 * n2(x / 70, y / 70, seed) + 1.3 * n2(x / 18, y / 18, seed) for y in g[1]] for x in g[0]])[..., None] * w; D = N.maximum(D, c - Z)
    V, F, _, _ = marching_cubes(D, 0., spacing=(STEP,) * 3); V += (g[0][0], g[1][0], g[2][0]); a, b, c = (V[F[:, i]] for i in range(3)); n = N.cross(b - a, c - a); n /= N.linalg.norm(n, axis=1, keepdims=True) + 1e-9; mid = (a + b + c) / 3
    ix = N.clip(N.round((mid - (g[0][0], g[1][0], g[2][0])) / STEP).astype(int), 1, N.array(D.shape) - 2); grad = N.stack([D[ix[:, 0] + 1, ix[:, 1], ix[:, 2]] - D[ix[:, 0] - 1, ix[:, 1], ix[:, 2]], D[ix[:, 0], ix[:, 1] + 1, ix[:, 2]] - D[ix[:, 0], ix[:, 1] - 1, ix[:, 2]], D[ix[:, 0], ix[:, 1], ix[:, 2] + 1] - D[ix[:, 0], ix[:, 1], ix[:, 2] - 1]], 1)
    if (n * grad).sum() > 0: F = F[:, ::-1]; n = -n    # the faces look into the hollow
    low = (n[:, 2] > .55) & (mid[:, 2] < 14) if floor else N.zeros(len(F), bool); ax = N.abs(n * (1, 1, .9)).argmax(1)
    for sel, mat, t in ((~low, stone(), 240.), (low, mud(), 200.)):
        if not sel.any(): continue
        f_ = F[sel]; used, inv = N.unique(f_, return_inverse=True); f_ = inv.reshape(-1, 3); v = V[used]; A = ax[sel] if mat is stone() else ax[sel] * 0 + 2; T = v[f_]; uv = N.where((A == 2)[:, None, None], T[:, :, :2], N.where((A == 1)[:, None, None], T[:, :, (0, 2)], T[:, :, (1, 2)])) / t
        o = mesh('cell', v.tolist(), f_.tolist(), mat, uv.reshape(-1, 2).tolist()); o.data.set_sharp_from_angle(angle=.62); parts.append(o)
along = lambda X, Y, Z: bore(Y, Z); across = lambda X, Y, Z: bore(X, Z); W4 = (200, 200, 305)
def lumps_(list_, seed): # fallen rock: scanned boulders in the stone of the mine. kind, x, y, z, long, turn
    for k, (kind, x, y, z, long, turn) in enumerate(list_):
        o = middle(one(f'namaqualand_boulder_0{kind}', 2600), (.5, .5, .3)); s = long / 100 / max(o.dimensions); put(o, (x, y, z), (n2(k, seed) * .5, n2(k, seed, 5) * .5, turn), s); o.data.materials.clear(); o.data.materials.append(stone()); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons)); u = o.data.uv_layers[0].data
        for p in o.data.polygons:
            a = max(range(3), key=lambda i: abs(p.normal[i])); i0, i1 = ((1, 2), (0, 2), (0, 1))[a]
            for l in p.loop_indices: c = o.data.vertices[o.data.loops[l].vertex_index].co; u[l].uv = (c[i0] / 2.4, c[i1] / 2.4)
def post(a, b, r=10.5): return pipe([Vector(a), (Vector(a) + Vector(b)) / 2 + Vector((rnd(-1, 1), rnd(-1, 1), 0)), Vector(b)], lambda t: r * (1 - .06 * t), logwood(), 14, (1.4, 80), ends=once('cut', lambda: acg('TreeEnd001')), lumps=.06)

pieces['MineStraight'] = lambda: rock(along, W4, ((0, 1), (0, -1)), 11)
pieces['MineStraight2'] = lambda: rock(along, W4, ((0, 1), (0, -1)), 47)
def bend(): # from -X to +Y
    def void(X, Y, Z): r = N.hypot(X + 200, Y - 200); return bore(r - 200, Z)
    rock(void, W4, ((0, -1), (1, 1)), 21)
pieces['MineBend'] = bend
pieces['MineJunction'] = lambda: rock(lambda X, Y, Z: soft(bore(Y, Z), N.maximum(bore(X, Z), -Y - 60)), W4, ((0, 1), (0, -1), (1, 1)), 31)
pieces['MineCross'] = lambda: rock(lambda X, Y, Z: soft(bore(Y, Z), bore(X, Z)), W4, ((0, 1), (0, -1), (1, 1), (1, -1)), 35)
def dead(): # open to -X; the roof came down
    rock(lambda X, Y, Z: N.maximum(bore(Y, Z), X - 95 + 26 * N.sin(Z / 60) + .12 * N.abs(Y)), W4, ((0, -1),), 41); r = random.Random(8)
    lumps_([(4, 60, -55, 38, 150, .4), (3, 55, 62, 30, 140, 2.), (2, 20, 10, 34, 150, 1.1), (5, 70, 8, 105, 165, .2), (4, 78, -70, 140, 120, 2.7), (3, 82, 70, 130, 125, 4.), (5, 88, 0, 185, 170, 1.5), (4, 92, 60, 215, 100, .9), (3, 90, -58, 218, 105, 3.1), (5, -18, -62, 14, 80, 2.2), (3, -28, 58, 10, 66, .6), (4, -52, -8, 8, 52, 5.)] + [(r.choice((3, 4, 5)), 30 - r.random() ** .7 * 150, r.uniform(-105, 105), 2, r.uniform(12, 34), r.uniform(0, 6)) for _ in range(26)], 3)
    post((-30, -104, 96), (62, 70, 12), 10); post((-10, 108, -10), (6, 92, 138), 10); board((-70, 20, 14), (40, -40, 62), 21, 4, (.3, 0, 1), 'Beam', .6, 1.); board((-60, 80, 6), (30, 52, 28), 21, 4, (0, .2, 1), 'Beam', .6, 1.)
pieces['MineEnd'] = dead
def room(): # 12 by 12 m, open in the middle of each side; two pillars of rock were left to hold the roof
    def void(X, Y, Z):
        q = N.maximum(N.abs(X), N.abs(Y)); c = (N.abs(X) ** 6 + N.abs(Y) ** 6) ** (1 / 6.); hall = N.maximum(c - 555, bore(q * 0, Z, 400, 285)); hall = N.maximum(hall, Z - 285 + 40 * N.clip((c - 380) / 180, 0, 1) ** 2); d = soft(hall, soft(bore(Y, Z), bore(X, Z)))
        for x, y, r in ((-215, 185, 78), (225, -200, 88)): d = N.maximum(d, r + 34 * (N.abs(Z - 135) / 135) ** 2.5 - N.hypot(X - x, Y - y))
        return d
    rock(void, (600, 600, 320), ((0, 1), (0, -1), (1, 1), (1, -1)), 51)
pieces['MineRoom'] = room
def shaft_(X, Y): return N.maximum(N.abs(X), N.abs(Y)) - SHAFT
def shafttimber(z0, z1): # corner posts, rings of beams, two rails the cage runs on
    c = SHAFT - 13
    for x in (-1, 1):
        for y in (-1, 1): board((x * c, y * c, z0), (x * c, y * c, z1), 16, 16, (1, 0, 0), 'Tarred', .9, 0)
        board((0, x * (c + 1), z0), (0, x * (c + 1), z1), 11, 7, (0, 1, 0), 'Beam', .6, 0)
    for z in N.arange(z0 + 100, z1, 200.): [board((-c + 8, s * (c + 2), z), (c - 8, s * (c + 2), z), 17, 10, (0, 1, 0), 'Tarred', .8, .3) for s in (-1, 1)]; [board((s * (c + 2), -c + 8, z), (s * (c + 2), c - 8, z), 17, 10, (1, 0, 0), 'Tarred', .8, .3) for s in (-1, 1)]
def shaft(): # its foot: galleries to -X and +X, open above
    rock(lambda X, Y, Z: soft(bore(Y, Z), shaft_(X, Y), 20), (200, 200, 400), ((0, 1), (0, -1)), 61, top=1); shafttimber(270, 400)
    [board((sx * (SHAFT - 13), s * (SHAFT - 13), 0), (sx * (SHAFT - 13), s * (SHAFT - 13), 270), 16, 16, (1, 0, 0), 'Tarred', .9, 0) for sx in (-1, 1) for s in (-1, 1)]; [board((0, s * (SHAFT - 12), 0), (0, s * (SHAFT - 12), 270), 11, 7, (0, 1, 0), 'Beam', .6, 0) for s in (-1, 1)]
    [board((sx * (SHAFT - 11), -SHAFT + 6, 262), (sx * (SHAFT - 11), SHAFT - 6, 262), 19, 15, (1, 0, 0), 'Tarred', .8, .3) for sx in (-1, 1)]
pieces['MineShaft'] = shaft
def up(): rock(lambda X, Y, Z: shaft_(X, Y), (200, 200, 400), (), 71, False, 2); shafttimber(0, 400)
pieces['MineShaftUp'] = up

# ---- what stands in it
def timber(): # one set of props under a cap, boards behind and over them to the next set, 2 m on (-X to +X)
    H, w = 226, 104
    for x in (-98, ): [post((x + rnd(-2, 2), s * (w + 9), -14), (x, s * (w - 5), H - 6)) for s in (-1, 1)]; post((x, -w - 16, H + 3), (x, w + 16, H + 3), 11.5); [board((x, s * (w - 14), H - 12), (x, s * (w - 46), H - 7), 12, 8, (1, 0, 0), 'Beam', .6, 0) for s in (-1, 1)]; [nail((x + 11, s * (w - 3), H - 18 + e), (1, 0, 0), 1.1) for s in (-1, 1) for e in (0, 8)]
    gone = {2, 7}
    for i, (y, d) in enumerate(widths(-w - 12, w + 12, 21)):
        if i not in gone: board((-104 + rnd(-6, 4), y, H + 17 + rnd(-1, 1)), (103 + rnd(-6, 4), y + rnd(-2, 2), H + 18 + rnd(-1.5, 1.5)), d - rnd(1, 3), 3.6, (0, 0, 1), 'Beam', .6, .9)
    for s in (-1, 1):
        for i, z in enumerate((44, 92, 138, 186)):
            if (s, i) != (1, 1): board((-104, s * (w + 18 - z * .06), z + rnd(-3, 3)), (102, s * (w + 18 - z * .06), z + rnd(-6, 6)), 21 - rnd(0, 3), 3.6, (0, s, 0), 'Beam', .6, .9)
    board((-90, w + 8, 95), (20, w + 6, 60), 20, 3.6, (0, 1, .1), 'Beam', .6, .9)
pieces['MineTimber'] = timber
G_ = 31. # half the gauge
def railbar(q, mat): # a flat-footed rail along points
    prof = [(-3.4, 7), (3.4, 7), (3.4, 8), (.8, 9), (.8, 13.6), (2.1, 14.6), (2.1, 17), (-2.1, 17), (-2.1, 14.6), (-.8, 13.6), (-.8, 9), (-3.4, 8)]; m = len(prof); V, F, U = [], [], []; q = [Vector(p) for p in q]; l = 0
    for i, p in enumerate(q):
        w = (q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]).normalized(); s = Vector((-w.y, w.x, 0)); l += (p - q[i - 1]).length if i else 0; V += [p + s * a + Vector((0, 0, b)) for a, b in prof]; U.append(l / 250)
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(len(q) - 1) for j in range(m)]; uv = [[(U[i], j * .02), (U[i], j * .02 + .02), (U[i + 1], j * .02 + .02), (U[i + 1], j * .02)] for i in range(len(q) - 1) for j in range(m)]; shape('rail', V, F + [tuple(range(m))[::-1], tuple(range(len(V) - m, len(V)))], mat, uv + [[(0, 0)] * m] * 2)
def sleeper(p, w, half=52): w = Vector(w).normalized(); s = Vector((-w.y, w.x, 0)); p = Vector(p); a = rnd(-3, 3); board(p - s * (half + a), p + s * (half - a), 14.5, 9, (0, 0, 1), 'Tarred', .9, .5); [bolt(p + s * (e * G_ + d) + Vector((0, 0, 6.6)), (0, 0, 1), 1.5) for e in (-1, 1) for d in (-4.6, 4.6)]
def rails():
    for i in range(6): sleeper((-166.7 + i * 66.7, rnd(-1.5, 1.5), 2.4), (1, rnd(-.03, .03), 0))
    for s in (-1, 1): railbar([(-200, s * G_, 0), (0, s * G_, 0), (200, s * G_, 0)], bare()); [box((x, s * G_ + e, 11), (34, 1.1, 5), bare()) for x in (0,) for e in (-1.6, 1.6)]
pieces['MineRails'] = rails
def railbend(): # from -X to +Y, as MineBend
    at = lambda r, t: (-200 + r * sin(t), 200 - r * cos(t), 0)
    for i in range(5): t = (i + .5) / 5 * pi / 2; p = at(200, t); sleeper((p[0], p[1], 2.4), (cos(t), sin(t), 0))
    for r in (200 - G_, 200 + G_): railbar([at(r, t * pi / 40) for t in range(21)], bare())
pieces['MineRailsBend'] = railbend
def tub(x0=54, x1=70, y0=30, y1=44, z0=36, z1=96):
    out = [(x0, y0, z0), (x1, y1, z1)]; V = [(sx * a, sy * b, z) for a, b, z in out for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; soften(solid(V, QUADS_[1:], bare()), 1.5); I = [(x * .97, y * .95, z + (2 if z < 50 else 0)) for x, y, z in V]; solid(I, [(0, 1, 2, 3)] + [f_[::-1] for f_ in QUADS_[2:]], bare())
    for s in (-1, 1): soften(box((0, s * (y1 + 1), z1), (2 * x1 + 7, 6, 5), bare()), 1); soften(box((s * (x1 + 1), 0, z1), (6, 2 * y1 + 7, 5), bare()), 1)
    for x in (-36, 0, 36): # straps with rivets
        for s in (-1, 1): a, b = Vector((x, s * (y0 + .6), z0 + 1)), Vector((x * 1.12, s * (y1 + .6), z1 - 2)); m = (a + b) / 2; box(m, (6, 1.2, (b - a).length), bare(), (-s * math.atan2(y1 - y0, z1 - z0), 0, 0)); [bolt(a.lerp(b, t) + Vector((0, s * .5, 0)), (0, s, -.25), .9) for t in (.12, .37, .62, .87)]
    for s in (-1, 1): a, b = Vector((s * (x0 + .6), 0, z0 + 1)), Vector((s * (x1 + .6), 0, z1 - 2)); box((a + b) / 2, (1.2, 7, (b - a).length), bare(), (0, s * math.atan2(x1 - x0, z1 - z0), 0))
def cart():
    tub()
    for s in (-1, 1): soften(box((0, s * 19, 30), (128, 7, 11), bare()), .8); [soften(box((x, s * 19, 21), (13, 9, 11), bare()), 1) for x in (-38, 38)]
    for s in (-1, 1): soften(box((s * 66, 0, 30), (7, 58, 13), bare()), 1); turned((s * 69, 0, 30), [(5, 0), (5, 4), (9, 5), (9.5, 8), (8, 9.5)], bare(), (s, 0, 0), 20); pipe(path((s * 72, -14, 26), (s * 80, -14, 22), (s * 82, -9, 21), (s * 76, -6, 23)), 1.2, bare(), 8)
    pipe(path((-71, -26, 90), (-86, -26, 100), (-88, -20, 101), (-88, 20, 101), (-86, 26, 100), (-71, 26, 90), n=5), 1.6, bare(), 8)
pieces['MineCart'] = cart
def axle(): rod((0, -36, 0), (0, 36, 0), 2.6, bare(), 12); [turned((0, s * 25.5, 0), [(15.4, 0), (15.6, 1.2), (13.2, 2.4), (12.8, 9), (11, 9), (10.4, 6), (5.5, 5.4), (5.2, 11), (3, 11.4)], bare(), (0, s, 0), 32) for s in (-1, 1)]
pieces['MineCartAxle'] = axle
def ore(): o = paint(heap(tris=5200, size=1.9), pale, 'TubStone', 1024); o.data.transform(Matrix.Translation((0, 0, .72)) @ Matrix.Diagonal((1.42, .92, .8, 1)))
pieces['MineCartLoad'] = ore
def cage(): # it runs between the guides of the shaft: they are at -Y and +Y, one gets in at -X and +X
    X, Y, Z = 82, 84, 232; m = red()
    for sx in (-1, 1):
        for sy in (-1, 1): angle_((sx * X, sy * Y, 0), (sx * X, sy * Y, Z), 8, m, .9, (-sx, -sy))
    for z in (4, Z - 4): [soften(box((0, s * Y, z), (2 * X, 5, 9), m), .6) for s in (-1, 1)]; [soften(box((s * X, 0, z), (5, 2 * Y, 9), m), .6) for s in (-1, 1)]
    for s in (-1, 1): # sides: a rail, mesh of flat iron, shoes on the guide
        box((0, s * Y, 104), (2 * X, 2, 6), m); box((0, s * (Y - 1), 54), (2 * X - 6, .5, 92), bare())
        for i in range(17): a = -X + 6 + i * 9.6; rod((a, s * (Y - 1), 108), (a, s * (Y - 1), Z - 8), .45, bare(), 6)
        for i in range(12): z = 116 + i * 9.6; rod((-X + 4, s * (Y - .4), z), (X - 4, s * (Y - .4), z), .45, bare(), 6)
        for z in (16, Z - 16): [soften(box((e * 9.5, s * (Y + 8), z), (4, 18, 18), bare()), .7) for e in (-1, 1)]; box((0, s * (Y + 1), z), (26, 3, 20), bare()); [bolt((e * 9.5, s * (Y + 3), z + d), (0, s, 0), 1.2) for e in (-1, 1) for d in (-5, 5)]
    [board((-X + 2, y, 8), (X - 2, y, 8), d - .8, 4, (0, 0, 1), 'Beam', .4, .3) for y, d in widths(-Y + 3, Y - 3, 19)]; [box((0, s * G_, 10.6), (2 * X - 2, 6, 1.4), bare()) for s in (-1, 1)]; [box((0, s * (G_ - 5), 12.4), (2 * X - 2, 1.2, 4.6), bare()) for s in (-1, 1)]
    solid([(-X, -Y, Z), (X, -Y, Z), (X, Y, Z), (-X, Y, Z), (-X, -Y, Z + 1.4), (X, -Y, Z + 1.4), (X, Y, Z + 1.4), (-X, Y, Z + 1.4)], QUADS_, bare())
    for sx in (-1, 1): # a folding gate, pushed aside
        for i in range(6): rod((sx * (X + 3), -Y + 7 + i * 3.2, 14), (sx * (X + 3), -Y + 7 + i * 3.2, 178), .8, bare(), 6)
        for z in (30, 80, 130, 170): box((sx * (X + 3), -Y + 15, z), (1.4, 18, 2.4), bare())
        rod((sx * (X + 3), -Y, 182), (sx * (X + 3), Y, 182), 1.3, bare())
    for sx in (-1, 1): [rod((sx * (X - 6), sy * (Y - 6), Z + 1), (0, 0, Z + 62), 1.7, bare(), 8) for sy in (-1, 1)]
    turned((0, 0, Z + 56), [(5, 0), (6, 2), (6, 12), (3.4, 15), (3.2, 30)], bare(), n=20); soften(box((30, Y - 7, 150), (15, 8, 22), yellow()), 1); turned((30, Y - 11, 154), [(3.2, 0), (3.2, 2.5), (2.4, 3.4)], green(), (0, -1, 0), 16); turned((30, Y - 11, 145), [(3.2, 0), (3.2, 2.5), (2.4, 3.4)], red(), (0, -1, 0), 16)
    turned((0, 0, Z - 1), [(11, 0), (11, -3), (8, -8), (0.5, -10)][::-1], once('lampwhite', lambda: flat('MineLamp', (.9, .82, .62), .4, 0, 0.)), n=20)
pieces['MineLift'] = cage
def pump(): # a motor turns a wheel in a snail of iron; the water comes from below and goes up the wall behind (-X)
    [soften(box((0, s * 21, 6), (150, 9, 12), bare()), 1) for s in (-1, 1)]; [soften(box((x, 0, 7), (9, 40, 8), bare()), .8) for x in (-66, 0, 66)]
    turned((-62, 0, 40), [(19, 0), (22, 2), (22.5, 5), (22.5, 50), (22, 53), (19, 55)], green(), (1, 0, 0), 32)
    for i in range(16): a = i * pi / 8 + .2; soften(box((-34, 24 * cos(a), 40 + 24 * sin(a)), (44, 1., 5), green(), (a - pi / 2, 0, 0)), .3)   # cooling ribs
    turned((-70, 0, 40), [(17, 0), (20.5, 1.5), (20.5, 9)], bare(), (1, 0, 0), 28); soften(box((-36, 0, 67), (24, 18, 13), green()), 1.5); pipe(path((-36, 9, 67), (-36, 24, 66), (-38, 30, 40), (-40, 34, 3), (-90, 40, 1)), 1.5, rubber(), 8); [soften(box((x, s * 15, 17), (12, 9, 13), green()), 1) for x in (-56, -14) for s in (-1, 1)]
    rod((-8, 0, 40), (32, 0, 40), 3.1, steel(), 14); turned((4, 0, 40), [(9, 0), (9, 5.5), (5, 6), (5, 7.5), (9, 8), (9, 13.5)], bare(), (1, 0, 0), 22); soften(box((25, 0, 28), (12, 16, 24), bare()), 2); turned((18, 0, 40), [(9, 0), (10, 2), (10, 12), (9, 14)], bare(), (1, 0, 0), 22)
    n = 48; V, F, U = [], [], [] # the snail
    for i in range(n + 1):
        t = i / n; a = -pi / 2 + t * 2 * pi; R = 20 + 13 * t; r = 6.5 + 6 * t
        for j in range(16): b = j * pi / 8; q = R + r * cos(b); V.append((48 + r * .95 * sin(b), q * cos(a), 40 + q * sin(a)))
    for i in range(n):
        for j in range(16): F.append((i * 16 + j, i * 16 + (j + 1) % 16, (i + 1) * 16 + (j + 1) % 16, (i + 1) * 16 + j)); U.append([(i / n * .8, j / 60), (i / n * .8, (j + 1) / 60), ((i + 1) / n * .8, (j + 1) / 60), ((i + 1) / n * .8, j / 60)])
    o = shape('snail', V, F, green(), U); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); import bmesh; b_ = bmesh.new(); b_.from_mesh(o.data); bmesh.ops.recalc_face_normals(b_, faces=b_.faces); b_.to_mesh(o.data); b_.free()
    turned((38, 0, 40), [(24, 0), (26, 1.5), (26, 18), (24, 19.5), (15, 21), (13, 27), (13, 34)], green(), (1, 0, 0), 32); [bolt((58, 22 * cos(a), 40 + 22 * sin(a)), (1, 0, 0), 1.4) for a in [k * pi / 5 for k in range(10)]]; flange((74, 0, 40), (1, 0, 0), 18)
    P = pipe(path((75, 0, 40), (96, 0, 40), (106, 0, 34), (108, 0, 20), (108, 0, -30), n=6), 11, grey(), 24, (.3, 250)); flange((108, 0, 8), (0, 0, 1), 18)
    pipe(path((48, 32, 40), (48, 33, 60), (48, 33, 84), (40, 33, 100), (24, 33, 104), (-90, 33, 104), (-104, 33, 110), (-108, 33, 124), (-108, 33, 262), n=6), 9.5, grey(), 24, (.3, 250)); [flange(*q) for q in (((48, 33, 66), (0, 0, 1), 17), ((-20, 33, 104), (1, 0, 0), 17), ((-108, 33, 190), (0, 0, 1), 17))]
    turned((10, 33, 104), [(14, -7), (15, -5), (15, 5), (14, 7)], green(), (1, 0, 0), 24); rod((10, 33, 112), (10, 33, 134), 1.8, steel(), 10); pipe([Vector((10 + 15 * cos(a), 33 + 15 * sin(a), 134)) for a in [k * pi / 12 for k in range(25)]], 1.5, red(), 8); [rod((10, 33, 134), (10 + 15 * cos(a), 33 + 15 * sin(a), 134), 1.1, red(), 6) for a in (0, 2 * pi / 3, 4 * pi / 3)]
    turned((-60, 33, 113), [(1.4, 0), (1.4, 6)], bare(), n=10); turned((-60, 28.5, 126), [(7, 0), (7.4, .6), (7.4, 4), (6.6, 4.8)][::1], bare(), (0, 1, 0), 24); turned((-60, 28.2, 126), [(6.4, 0), (6.4, .4)], once('dial', lambda: flat('Dial', (.62, .60, .52), .4)), (0, 1, 0), 24); box((-58.5, 27.9, 127.5), (5, .3, .7), black_(), (0, -.8, 0))
    [rod((-36 + e * 60, 33, 14 if e else 12), (-36 + e * 60, 33, 96), 2.2, bare()) for e in (-1, 0)]
pieces['MinePump'] = pump

# ---- the dam: heavy timbers across a gallery that held back the water of the last room, a door in it, and the key to the pump's filter
WET = 171.   # so high the water stood
def rusted(): return once('minerust', lambda: ph('rusty_metal_05', (.62, .56, .52)))
def drowned(o, k=1.): # its wood by height: dry and grey over the water's line, a crust of rust along it, black with water below
    import bmesh
    me = o.data; z = [v.co.z * 100 for v in me.vertices]; line = WET + rnd(-2., 2.); cuts_ = [c for c in (line - 5 - rnd(0, 4), line, line + rnd(5, 13)) if min(z) < c < max(z)]; b = bmesh.new(); b.from_mesh(me)
    for c in cuts_: bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, c * .01), plane_no=(rnd(-.05, .05), rnd(-.09, .09), 1))
    b.to_mesh(me); b.free(); base = me.materials[0]; at_ = (line - 7, line + .5, line + 7); me.materials.clear(); [me.materials.append(m) for m in (dark(base, .24 * k), crusted(base), dark(base, .55 * k), dark(base, .85 * k))]
    for f in me.polygons: f.material_index = sum(f.center.z * 100 > q for q in at_)
def crusted(m): # rust and lime that the water left
    n = m.name + '_Crust'
    if n not in mats: mats[n] = c = dark(m, .8001).copy(); c.name = n; q = next(q for q in c.node_tree.nodes if q.type == 'MIX'); q.inputs[7].default_value = (.62, .37, .22, 1)
    return mats[n]
def strap(a, b, w, face, n=4): # a flat iron with bolts through the timber
    a, b, up = Vector(a), Vector(b), Vector(face).normalized(); way = (b - a).normalized(); side = up.cross(way); t = .5; V = [p + side * e * w / 2 + up * h for p in (a, b) for e, h in ((-1, -t), (1, -t), (1, t), (-1, t))]; L = (b - a).length / 200; q = rnd(0, 1)
    shape('strap', V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)], rusted(), [[(q, e), (q + .05, e), (q + .05, e + L), (q, e + L)] for e in (0, .1, .2, .3)] + [[(q, 0), (q + .05, 0), (q + .05, .01), (q, .01)]] * 2); [turned(a.lerp(b, (i + .5) / n) + up * t, [(1.7, 0), (1.7, .9), (1.1, 1.5)], rusted(), up, 6) for i in range(n)]
def gate(): # in the plane x = 0; the water stood on the side of +X
    beam_ = lambda *q, **k: drowned(board(*q, 'Beam', 1.1, .5), **k); z = -10.; row = 0
    while z < 286: # timbers laid on one another from wall to wall, left out where the door is
        d = min(rnd(21, 27), 290 - z); m = z + d / 2; out = 172 - max(0, z + d - 205) * .45
        for y0, y1 in (((-out, -57), (57, out)) if z < 203 else ((-out, out),)): beam_((rnd(-.7, .7), y0, m), (rnd(-.7, .7), y1, m + rnd(-.6, .6)), d - rnd(.2, .9), 13.5, (1, 0, 0))
        z += d; row += 1
        if z < 203 < z + 27: z_ = z; z = max(z, 203.) if 203 - z < 6 else z
    [box((0, s * 112, 118), (5, 106, 250), black_()) for s in (-1, 1)]; box((0, 0, 240), (5, 210, 44), black_())   # clay and tar between the timbers: no light comes through
    for s in (-1, 1): # posts at the door and by the walls, on both sides, held by irons; struts on the dry side against the push
        beam_((0, s * 64.5, -8), (0, s * 64.5, 226), 17, 23, (1, 0, 0)); [beam_((x, s * 121, -8), (x, s * 121, 246), 17, 12, (1, 0, 0)) for x in (-13, 13)]; beam_((-104, s * 121, -6), (-20, s * 121, 168), 15, 15, (1, 0, -.5)); beam_((-112, s * 121, 3), (-18, s * 121, 3), 17, 12, (0, 0, 1))
        for h in (34, 112, 188): strap((-7.4, s * 74, h), (-7.4, s * 113, h + rnd(-1, 1)), 6, (-1, 0, 0), 3); strap((7.4, s * 74, h), (7.4, s * 113, h + rnd(-1, 1)), 6, (1, 0, 0), 3)
        [strap((s2 * 12.1, s * 64.5, 40), (s2 * 12.1, s * 64.5, 196), 5, (s2, 0, 0), 6) for s2 in (-1, 1)]
    beam_((0, -80, 214.), (0, 80, 214.), 22, 25, (1, 0, 0)); [strap((s * 13.1, -76, 214), (s * 13.1, 76, 214), 6, (s, 0, 0), 6) for s in (-1, 1)]
    for h in (40, 160): turned((9.5, -55.2, h - 6), [(1.7, 0), (1.7, 4.4)], rusted(), (0, 0, 1), 12); box((6.5, -55.8, h - 3.8), (7, 2.2, 4), rusted())   # the pins the door hangs on
    box((-2, 55.6, 104), (14, 1.2, 12), rusted()); r = random.Random(4)
    for i in range(16): y = r.choice((-1, 1)) * r.uniform(62, 150); fallen_ = r.uniform(9, 20); o = fieldstone((r.uniform(6, 40), y, 1), fallen_, r.uniform(0, 6), .7); m = dark(o.data.materials[0], .3); o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(m)   # silt and stones the water left at its foot
def leaf_(): # the door alone: its hinge is the origin, closed it reaches to y 109 at x -11..-2, and swings to +X (from +Y towards +X)
    for y, d in widths(-1., 109., 18): drowned(board((-6, y, 1.6), (-6, y, 201.), d - .4, 6.4, (1, 0, 0), 'Beam', .7, .2), k=.9)
    for h in (40, 160): strap((-2.2, 0, h), (-2.2, 101, h), 7.5, (1, 0, 0), 6); turned((0, 0, h - 4), [(2.9, 0), (2.9, 8)], rusted(), (0, 0, 1), 14)
    for h in (22, 100, 178): drowned(board((-10.6, 4, h), (-10.6, 106, h), 15, 3.6, (1, 0, 0), 'Beam', .7, .2), k=.9); [turned((-12.4, y, h), [(1.6, 0), (1.6, .8), (1., 1.4)], rusted(), (-1, 0, 0), 6) for y in (14, 38, 72, 96)]
    for s, x in ((-1, -12.6), (1, -2.4)): strap((x, 100, 112), (x, 100, 142), 6, (s, 0, 0), 2); pipe(path((x, 100, 116), (x + s * 6, 100, 119), (x + s * 6, 100, 135), (x, 100, 138), n=5), 1.05, rusted(), 10, (.1, 40))
def key(): # it opens the filter's valve: a T handle, a square socket. Old, but oiled every week
    iron_ = once('keyiron', lambda: ph('metal_plate', (.40, .39, .38), .7)) if (SRC / 'metal_plate').exists() else bare(); R = 1.25; z = 2.05
    turned((-14.6, 0, z), [(1.55, 0), (R, 1.2), (R, 26), (1.5, 27)], iron_, (1, 0, 0), 20)
    turned((-16.4, -9.6, z), [(.55, 0), (1.0, .35), (1.18, 1.1), (1.0, 2.2), (.98, 7.2), (1.75, 8.3), (1.9, 9.6), (1.75, 10.9), (.98, 12), (1.0, 17), (1.18, 18.1), (1.0, 18.85), (.55, 19.2)], iron_, (0, 1, 0), 20)
    a, b, w, i = 11.6, 17.6, 2.05, 1.25; q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; V = [(a - 1.4, y * 1.2, z + h * 1.2) for y, h in q] + [(a, y * w, z + h * w) for y, h in q] + [(b, y * w, z + h * w) for y, h in q] + [(b, y * i, z + h * i) for y, h in q] + [(a + 1.2, y * i, z + h * i) for y, h in q]
    F = [(3, 2, 1, 0)] + [(k * 4 + j, k * 4 + (j + 1) % 4, k * 4 + 4 + (j + 1) % 4, k * 4 + 4 + j) for k in range(4) for j in range(4)] + [(16, 17, 18, 19)]; o = shape('socket', V, F, iron_, [[(V[k][0] / 60 + V[k][1] / 60, V[k][2] / 60) for k in f] for f in F]); m = o.modifiers.new('b', 'BEVEL'); m.width = .0022; m.segments = 2; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='b'); sharp(o)
    turned((9.6, 0, z), [(1.3, 0), (1.62, .3), (1.62, 1.3), (1.3, 1.6)], iron_, (1, 0, 0), 20)
pieces['MineGate'], pieces['MineGateDoor'], pieces['FilterKey'] = gate, leaf_, key
if __name__ == '__main__': run(('Mine',))
