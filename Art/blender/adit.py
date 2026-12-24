"""The closed mine's entrance: a tunnel driven into a hillside, its rock face, its bank of earth, its timber, rails and a tub.
  blender -b -P Art/blender/adit.py      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_MineEntrance.glb, as found.py does.
Opens to +X, ground at Z 0. It brings its own hillside: Tools/island_make.py raises the land behind it and leaves a trench free for the tunnel, 780 deep and 200 to each side,
which this model roofs over. Its edges run down into the land. Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mine import *
from scipy.ndimage import label, binary_closing
pieces.clear(); DEEP, WIDE, TALL = 740., 122., 244.
def turf(): return once('turf', lambda: surface('Turf', picture(ROOT / 'Art/island/surfaces/forest_ground_04_c.jpg', (.80, .84, .66)), picture(ROOT / 'Art/island/surfaces/forest_ground_04_n.jpg', data=True), None, k=.85))
def earth(): return once('earth', lambda: surface('Earth', picture(ROOT / 'Art/island/surfaces/dry_ground_rocks_c.jpg', (.40, .39, .36)), picture(ROOT / 'Art/island/surfaces/dry_ground_rocks_n.jpg', data=True), None, k=.85))
def cliff(): return once('cliffstone', lambda: ph('rock_face_03', (.80, .76, .70), .6))
def land(x, y): # the knoll of Tools/island_make.py in this model's own directions; Y there is -Y here
    f, r = x, -y; e = smooth; return (430 + 60 * N.sin(f / 330 + 1) * N.sin(r / 410)) * e((-f - 40 - .22 * N.abs(r)) / 380) * (1 - e((N.abs(r) - 550) / 1500))
def waves(x, y, s, seed): # soft noise over a grid
    r = N.random.default_rng(seed); q = N.zeros_like(x)
    for _ in range(9): a = r.uniform(0, 6.283); q += N.sin((x * N.cos(a) + y * N.sin(a)) / s * r.uniform(.6, 1.7) + r.uniform(0, 6.283))
    return q / 3.
def skin(x, y): # how high the hill stands
    ay = N.abs(y); edge = N.maximum(smooth((ay - 420) / 330), smooth((-x - 720) / 190)); cover = 46 * (1 - edge) - 120 * edge + 12 * waves(x, y, 95, 3) * (1 - edge)
    face = (418 + 34 * waves(x * 0, y, 120, 5)) * smooth((-x + 26 + 20 * waves(y, y * 0, 80, 8)) / 150) * (1 - smooth((ay - 215 - .75 * N.clip(-x - 40, 0, 260) + 26 * waves(x, y, 130, 9)) / 250)) * (1 - smooth((-x - 420) / 330)); low = -34 + 36 * (1 - smooth((N.hypot((x - 40) / 230, y / 215) - .45) / .55))
    back = smooth((-x - 30 - .2 * ay) / 120); return N.maximum(N.maximum((land(x, y) + cover) * back - 60 * (1 - back), face - 60 * (1 - smooth(face / 110))), low)
def hill():
    S = 8.; g = [N.arange(-912, 289, S), N.arange(-760, 761, S), N.arange(-40, 561, S)]; X, Y, Z = N.meshgrid(*g, indexing='ij'); P = N.stack([X, Y, Z], -1).reshape(-1, 3); H = skin(X[..., 0], Y[..., 0]); gx, gy = N.gradient(H, S); lean = N.sqrt(1 + gx ** 2 + gy ** 2)
    f = (.62 * hewn(P, 120, 5) + .5 * hewn(P, 52, 6) + .3 * hewn(P, 24, 7)).reshape(X.shape); steep = smooth((lean - 1.25) / 1.1)[..., None]; out = (Z - H[..., None]) / lean[..., None] - 30 * steep + f * steep * 1.15      # over 0 outside
    out = N.maximum(out, (Z - H[..., None] - 44) / 3); shut = binary_closing(N.pad(out < 0, 6), iterations=5)[6:-6, 6:-6, 6:-6]; out[shut & (out >= 0)] = -3.      # no arches or holes one sees the sky through
    inside = N.maximum(bore(Y, Z, WIDE, TALL, 40.) + (.24 * hewn(P, 46, 15) + .2 * hewn(P, 20, 16)).reshape(X.shape) + 3, -X - DEEP + 40 * N.sin(Z / 50) + .14 * N.abs(Y))
    D = N.maximum(out, -inside)      # rock where under 0
    part, many = label(D < 0); size = N.bincount(part.ravel()); size[0] = 0; D[(part != size.argmax()) & (D < 0)] = 1.      # nothing hangs in the air
    floor = N.array([[2.4 * n2(x / 70, y / 70, 4) + 1.2 * n2(x / 18, y / 18, 4) for y in g[1]] for x in g[0]])[..., None]; D = N.where((X < 40) & (N.abs(Y) < WIDE + 30), N.minimum(D, N.maximum(Z - floor, X - 40)), D)
    V, F, _, _ = marching_cubes(D, 0., spacing=(S,) * 3); V += (g[0][0], g[1][0], g[2][0]); a, b, c = (V[F[:, i]] for i in range(3)); n = N.cross(b - a, c - a); n /= N.linalg.norm(n, axis=1, keepdims=True) + 1e-9; mid = (a + b + c) / 3
    up = n[(mid[:, 0] < -300) & (mid[:, 2] > 330)][:, 2].mean()
    if up < 0: F = F[:, ::-1]; n = -n
    lie = n.copy()      # how the land lies about each face, not the face alone: rock, earth and turf meet along clean edges
    for _ in range(4):
        q = N.zeros_like(V); [N.add.at(q, F[:, i], lie) for i in range(3)]; lie = q[F].sum(1); lie /= N.linalg.norm(lie, axis=1, keepdims=True) + 1e-9
    hollow = (N.abs(mid[:, 1]) < WIDE + 26) & (mid[:, 2] < TALL + 30) & (mid[:, 0] < 4); k = n2; j = N.array([12 * n2(q[0] / 40, q[1] / 40, 2) for q in mid])
    way = (mid[:, 2] < 16) & (n[:, 2] > .6) & (N.abs(mid[:, 1]) < 190 + j) ; above = mid[:, 2] - land(mid[:, 0], mid[:, 1]); side = (N.abs(mid[:, 1]) > 330) | (mid[:, 0] < -640); soil = side & (above < 30 + 1.6 * j) & ~hollow      # where the hill's own ground meets the model: a skirt of earth
    rocky = (lie[:, 2] < .64 + j * .012) & ~way & ~soil; bare_ = ~rocky & ~way & ~hollow & (soil | (lie[:, 2] < .84 + j * .01)); under = n[:, 2] < -.2
    ax = N.abs(n * (1, 1, .9)).argmax(1)
    for sel, mat, t in ((rocky | (hollow & ~way), cliff(), 300.), (way, mud(), 200.), (bare_, earth(), 220.), (~rocky & ~way & ~bare_ & ~hollow, turf(), 240.)):
        f_ = F[sel]; used, inv = N.unique(f_, return_inverse=True); f_ = inv.reshape(-1, 3); v = V[used]; A = ax[sel] if mat is cliff() else ax[sel] * 0 + 2; T = v[f_]; uv = N.where((A == 2)[:, None, None], T[:, :, :2], N.where((A == 1)[:, None, None], T[:, :, (0, 2)], T[:, :, (1, 2)])) / t
        o = mesh('hill', v.tolist(), f_.tolist(), mat, uv.reshape(-1, 2).tolist()); o.data.set_sharp_from_angle(angle=.6 if mat is cliff() else 1.4); parts.append(o)
    seam = side & (N.abs(above) < 13) & (mid[:, 2] > -12); return mid[~rocky & ~way & ~hollow], n[~rocky & ~way & ~hollow], mid[seam], n[seam]
def grass(mid, n, many, seed, all_=False): # tufts along the lip of the rock and over the bank: they hide where stone meets turf
    r = N.random.default_rng(seed); w = (n[:, 2] < .93) * 3. + .35; w *= all_ or (mid[:, 2] > 25) * (N.abs(mid[:, 1]) < 640) * (mid[:, 0] > -420); I = r.choice(len(mid), many, p=w / w.sum()); G = [[], [], []], [[], [], []]
    for i in I:
        p, m = mid[i], n[i]
        for _ in range(r.integers(9, 15)):
            k = r.integers(0, 3); V, F = G[0][k], G[1][k]; a = r.uniform(0, 6.283); q = p + (r.normal(0, 7), r.normal(0, 7), -3); L = r.uniform(14, 34); d = N.array((N.cos(a), N.sin(a), 0)); s = N.array((-N.sin(a), N.cos(a), 0)) * r.uniform(.28, .55); out = d * L * r.uniform(.2, .55) + m * (1, 1, 0) * L * .45; t = q + out * .45 + (0, 0, L * .62); e = q + out * 1.15 + (0, 0, L * r.uniform(.55, .95)); j = len(V); V += [q - s, q + s, t + s * .7, t - s * .7, e]; F += [(j, j + 1, j + 2, j + 3), (j + 3, j + 2, j + 4), (j + 3, j + 2, j + 1, j), (j + 4, j + 2, j + 3)]
    for k in range(3): c = ((.070, .082, .026), (.105, .100, .042), (.050, .066, .022))[k]; parts.append(mesh('tuft', [tuple(v) for v in G[0][k]], G[1][k], once(f'blade{k}', lambda: flat(f'Blade{k}', c, .9)), [(0, 0)] * sum(len(q) for q in G[1][k]), False))
def rubble(list_, seed): # as lumps_ of the mine, but small ones get few faces
    for few, (lo, hi) in ((2000, (75, 1e9)), (700, (34, 75)), (240, (0, 34))):
        for k, (kind, x, y, z, long, turn) in enumerate(list_):
            if not lo <= long < hi: continue
            o = middle(one(f'namaqualand_boulder_0{kind}', few), (.5, .5, .3)); v = N.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); m = N.empty_like(v).ravel(); o.data.vertices.foreach_get('normal', m); top = N.ptp(v, 0).max(); v *= (1, .86, .74); v += m.reshape(-1, 3) * (hewn(v, top * .42, seed * 40 + k, .45) * .45 + hewn(v, top * .17, seed * 40 + k + 1, .4) * .25)[:, None]; o.data.vertices.foreach_set('co', v.ravel()); o.data.update(); o.data.set_sharp_from_angle(angle=.5); q = long / 100 / top; put(o, (x, y, z), (n2(k, seed) * .5, n2(k, seed, 5) * .5, turn), q); o.data.materials.clear(); o.data.materials.append(cliff()); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons)); u = o.data.uv_layers[0].data
            for p in o.data.polygons:
                a = max(range(3), key=lambda i: abs(p.normal[i])); i0, i1 = ((1, 2), (0, 2), (0, 1))[a]
                for l in p.loop_indices: c = o.data.vertices[o.data.loops[l].vertex_index].co; u[l].uv = (c[i0] / 1.6, c[i1] / 1.6)
def tub(at, turn, tilt=0.):
    n = len(parts); V = [(-62, -34, 24), (62, -34, 24), (62, 34, 24), (-62, 34, 24), (-74, -46, 84), (74, -46, 84), (74, 46, 84), (-74, 46, 84)]; I = [(x * .955, y * .93, z + (3 if z < 50 else 0)) for x, y, z in V]; Q = [(4, 5, 6, 7), (3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]; iron_ = rusty('TubIron', (86, 84, 78), .7, 1024); solid(V, Q[1:], iron_); solid(I, [(0, 1, 2, 3)] + [f_[::-1] for f_ in Q[2:]], iron_)
    [box((x, y, 84), d, iron_) for x, y, d in ((0, 46, (152, 5, 5)), (0, -46, (152, 5, 5)), (74, 0, (5, 96, 5)), (-74, 0, (5, 96, 5)))]; [box((x, s * 41, 54), (5, 3, 60), iron_, (s * -.2, 0, 0)) for x in (-40, 0, 40) for s in (-1, 1)]
    for x in (-36, 36): rod((x, -40, 16), (x, 40, 16), 3, iron_, 10); [turned((x, s * 27, 16), [(13, 0), (13, 7), (16.5, 7.4), (16.5, 9.5)], iron_, (0, -s, 0), 24) for s in (-1, 1)]
    r = random.Random(4); rubble([(r.choice((3, 4, 5)), r.uniform(-48, 48), r.uniform(-26, 26), r.uniform(58, 76), r.uniform(28, 46), r.uniform(0, 6)) for _ in range(16)], 21)
    moved(n, T(*at, turn))

def stripes(at, w, h, turn): # slanting bars painted on a plate w to each side and h up and down: they end where the plate ends
    for i in range(-2, 3):
        q = [(i * 19 + side * 4.6 - .7 * z, z) for side, z in ((-1, -h), (1, -h), (1, h), (-1, h))]
        for s in (-1, 1):
            cut = []
            for (a, b), (c, d) in zip(q, q[1:] + q[:1]):
                if a * s <= w: cut.append((a, b))
                if (a * s <= w) != (c * s <= w): t = (s * w - a) / (c - a); cut.append((s * w, b + (d - b) * t))
            q = cut
            if not q: break
        if len(q) > 2: solid([(at[0], at[1] + y * cos(turn) - z * sin(turn), at[2] + y * sin(turn) + z * cos(turn)) for y, z in q], [tuple(range(len(q)))], black_())
@piece('MineEntrance')
def f():
    from island import rusty, solid; globals().update(rusty=rusty, solid=solid)
    mid, n, seam, sn = hill(); grass(mid, n, 1000, 2); grass(seam, sn, 620, 12, True)      # the seam with the hill lies under grass, soil and stones
    r = N.random.default_rng(14); rubble([(r.choice((3, 4, 5)), *(seam[i] + (r.normal(0, 12), r.normal(0, 12), -d * .08)), d, r.uniform(0, 6)) for i, d in zip(r.choice(len(seam), 74), N.minimum(9 + r.exponential(15, 74), 70))], 15)
    # props every 150 cm: two legs that lean inwards, a cap, wedges, boards behind them
    for i in range(5):
        x = 6 - i * 150; e = rnd(-3, 3); w = WIDE - 14; hang = -9 if i == 3 else 0
        [post((x + e, s * (w + 4), -14), (x, s * (w - 9), TALL - 34), 12.5 if i else 14.5) for s in (-1, 1)]; post((x + 1, -w - 12, TALL - 22 + hang), (x - 1, w + 12, TALL - 22), 13.5 if i else 16)
        [board((x + 9, s * (w - 24), TALL - 36), (x - 9, s * (w - 24), TALL - 36), 9, 5, (0, 0, 1), 'Beam', .6, 1) for s in (-1, 1)]
        if i < 4:
            for y, d in widths(-w + 4, w - 4, 25):
                if random.random() < .86: board((x + 6, y, TALL - 6 + rnd(-1, 1)), (x - 156, y + rnd(-3, 3), TALL - 6 + rnd(-1, 1)), d - rnd(.8, 4), 4, (0, 0, 1), 'Beam', .6, .6)
            for s in (-1, 1):
                for z in range(34, 200, 27):
                    if random.random() < .72: board((x + 4, s * (w + 15 - z * .03), z + rnd(-3, 3)), (x - 154, s * (w + 15 - z * .03), z + rnd(-3, 3)), 21 - rnd(0, 4), 4, (0, s, 0), 'Beam', .6, .6)
    # shut: two boards across, one that came loose, a plate that says keep out by its colours. One sees in between them
    for z, a, b, k in ((66, -126, 130, .05), (150, -130, 126, -.08)): board((23, a, z), (23, b, z + (b - a) * k), 21, 4, (1, 0, 0), 'Board', .6, .5); [nail((25.4, y, z + (y - a) * k + e), (1, 0, 0), .9) for y in (a + 20, b - 20) for e in (-4, 4)]
    board((26, -112, 196), (40, -58, 4), 19, 4, (1, .1, 0), 'Board', .6, .5); box((29, 10, 150), (1.2, 70, 38), rusty('KeepOut', (206, 158, 30), .3, 512), (.05, 0, 0)); stripes((29.65, 10, 150), 34.6, 18.6, .05)
    # rails out of the dark, sleepers half sunk
    for i in range(16): x = -712 + i * 62 + rnd(-5, 5); board((x, -54, 1.5), (x + rnd(-4, 4), 54 + rnd(-4, 6), 1.5), 16, 9, (0, 0, 1), 'Tarred', .8, .5)
    rail = rusty('Rail', (92, 86, 80), .75, 1024); [box(((a + b) / 2, s * 31, z), (b - a, w, h), rail) for s, b in ((-1, 262), (1, 236)) for a in (-735,) for z, w, h in ((7, 6.5, 1.2), (11, 1.4, 8), (16, 4.2, 2.6))]
    tub((150, 0, 2.5), .02)
    # what came down: at the foot of the face, beside the way, and the end of the tunnel, where the roof fell
    r = random.Random(12); L = []
    for s in (-1, 1):
        L += [(r.choice((3, 4, 5)), 62 + r.uniform(-20, 26), s * (190 + r.uniform(-10, 20)), 14, r.uniform(95, 125), r.uniform(0, 6)), (5, 28, s * 265, 26, 150, r.uniform(0, 6)), (4, 20, s * 372, 12, 120, r.uniform(0, 6))]
        for _ in range(26): u = r.random() ** 1.6; d = 30 + 62 * (1 - u) * r.random() + 12; L.append((r.choice((3, 4, 5)), 48 + 170 * u * r.uniform(.4, 1), s * r.uniform(142, 420 - 170 * u), d * .10, d, r.uniform(0, 6)))
        for _ in range(12): d = r.uniform(10, 26); L.append((r.choice((3, 4, 5)), r.uniform(-660, -30), s * r.uniform(62, 96), d * .15, d, r.uniform(0, 6)))
    L += [(r.choice((3, 4, 5)), -DEEP + 20 + r.uniform(0, 95) * (1 - z / 260), r.uniform(-95, 95), z, r.uniform(60, 115), r.uniform(0, 6)) for z in (14, 16, 20, 60, 66, 70, 110, 118, 160, 168, 205)]
    rubble(L, 8)
if __name__ == '__main__': run(('Mine',))
