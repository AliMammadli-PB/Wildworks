"""The house again, board by board: every board carries one plank of the photograph, its grain along it, so that no wall looks like brick.
  blender -b -P Art/blender/house.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
The pieces of Art/blender/factory.py keep their names and measures (a cell is 3 m, a wall 289.4 cm high, 13 thick; a deck's top is at 0). New: a pitched roof over the
same cells: RoofSlope rises 200 cm over one cell along +X, RoofPeak has its ridge over the middle
of one cell, along Y, 100 cm up, at the same pitch, so it also closes a roof of three cells; RoofRidge covers the line where two slopes meet, 200 cm up; GableSlope and GablePeak close them (they stand
in the plane Y = 0, as wide as the cell along X). Axes as in the game's file: X forward, Y left, Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from found import *
from island import keep, once, box, rod
from PIL import Image
import planks
pieces.clear()
MADE = SRC / 'made'

def shape(name, V, F, mat, uv): o = mesh(name, V, F, mat, [q for f in uv for q in f], False); parts.append(o); return o   # uv: for every face its corners

# ---- wood. kind: (scan, do its planks run along the picture?, where they part, how wide the picture is in cm, colour, how much of its red is gone)
P1, P2 = (.038, .115, .191, .268, .346, .422, .500, .576, .654, .730, .808, .886, .964), (.004, .122, .242, .350, .458, .562, .664, .776, .884, .988)
WOOD = {'Board': ('weathered_brown_planks', True, P1, 200, (1.12, 1.10, 1.06), .5), 'Shake': ('weathered_brown_planks', True, P1, 200, (.72, .72, .72), .78), 'Beam': ('brown_planks_03', False, P2, 200, (.86, .74, .62), 0.)}
FINE = 1024     # points across a picture of planks two metres wide; a house one lives in sets it to 2048
def wood(kind):
    f, _, _, _, gain, grey = WOOD[kind]
    def make():
        if f == 'planks': c, n, a = planks.pictures(); return surface(kind, picture(c, gain, grey), picture(n, data=True), picture(a, data=True))
        for k in ('Diffuse', 'nor_gl', 'arm'):
            n = 1024 if k == 'arm' else FINE; p = MADE / f'{f}_{k}_{n // 1024}k.jpg'
            p.exists() or keep(Image.open(SRC / f / f'{f}_{k}.jpg').convert('RGB').resize((n, n), Image.LANCZOS), p)
        return surface(kind, picture(MADE / f'{f}_Diffuse_{FINE // 1024}k.jpg', gain, grey), picture(MADE / f'{f}_nor_gl_{FINE // 1024}k.jpg', data=True), picture(MADE / f'{f}_arm_1k.jpg', data=True))
    return once('w' + kind, make)
def long(rows, gain, grey=0.): return 'planks', True, tuple(i / planks.ROWS for i in range(rows[0], rows[1] + 1)), planks.LONG, gain, grey      # an entry of WOOD that takes whole planks of planks.py: no joint and no change of tone across a board
def cutend(gain=(1., 1., 1.)): # the end of a timber or a log that has stood in the weather: four of them on one picture, each with its own heart, rings and drying cracks
    from scipy.ndimage import gaussian_filter as soft
    paths = [MADE / f'cutend_{k}.jpg' for k in ('c', 'n', 'arm')]
    if not all(p.exists() for p in paths):
        r = np.random.default_rng(4); n = 512; C, H = np.zeros((n * 2, n * 2, 3), 'f'), np.zeros((n * 2, n * 2), 'f'); cloud = lambda s: (lambda q: q / q.std())(soft(r.standard_normal((n, n)).astype('f'), s, mode='wrap'))
        for k in range(4):
            x, y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)); x, y = x - r.uniform(-.28, .28), y - r.uniform(-.28, .28); a = np.arctan2(y, x)
            R = np.hypot(x, y * r.uniform(.88, 1.12)) + .016 * cloud(46) + .003 * cloud(9) + .012 * np.sin(2 * a + k); edges = np.cumsum(r.uniform(.022, .060, 60)); i = np.clip(np.searchsorted(edges, R.ravel()).reshape(R.shape), 0, 59); lo = np.r_[0, edges][i]; t = np.clip((R - lo) / (edges[i] - lo), 0, 1)
            late = t ** 3 * (1 - np.clip((t - .93) / .07, 0, 1)) * r.uniform(.6, 1., 60)[i]; crack = np.zeros((n, n), 'f')
            for j in range(r.integers(9, 14)): # from the heart outward, or in from the rim; widest where the wood dried most
                b = r.uniform(-pi, pi); near, far = (0., r.uniform(.45, 1.5)) if j < 3 else (r.uniform(.25, .8), 1.7); d = np.abs((a - b + pi) % (2 * pi) - pi + .035 * np.sin(R * 14 + j) + .010 * cloud(5)) * R; wide = (.011 if j < 3 else .008) * r.uniform(.5, 1.5) * np.clip((R - near) / .12, 0, 1) * np.clip((far - R) / .3, 0, 1); crack = np.maximum(crack, np.clip((wide - d) / .006 + .3, 0, 1) * (wide > .001))
            fine = np.clip(soft(r.standard_normal((n, n)).astype('f'), .8) * 3, -1, 1); damp = np.clip(.5 + .35 * cloud(60), 0, 1); base = np.array([.47, .40, .32], 'f') * (1 - damp[..., None] * .22) + np.array([.02, .02, .025], 'f') * cloud(24)[..., None]
            c = base * (1 - .52 * late[..., None] + .05 * fine[..., None]) * (1 - .80 * crack[..., None]) * (1 - .22 * np.exp(-(R / .05) ** 2))[..., None]; h = .55 * late + .10 * fine - 2.6 * crack; at = np.s_[(k // 2) * n:(k // 2 + 1) * n, (k % 2) * n:(k % 2 + 1) * n]; C[at], H[at] = c, h
        gy, gx = np.gradient(soft(H, .7)); N = np.dstack([-gx * 1.6, gy * 1.6, np.ones_like(H)]); N /= np.linalg.norm(N, axis=2, keepdims=True); A = np.dstack([1 - np.clip(-H, 0, 1) * .6, .84 + .10 * np.clip(-H, 0, 1), H * 0])
        for q, p in zip((C, N * .5 + .5, A), paths): keep(Image.fromarray((np.clip(q, 0, 1) * 255).astype('uint8')), p)
    return surface('CutEnd', picture(paths[0], gain), picture(paths[1], data=True), picture(paths[2], data=True))
def endmap(): # one of the four, turned and mirrored by chance: takes -.5 .. .5 across the end
    i, k, m = random.randrange(4), random.randrange(4), random.choice((-1, 1))
    def at(x, y):
        x *= m
        for _ in range(k): x, y = -y, x
        return (i % 2 + .5 + x * .94) / 2, (i // 2 + .5 + y * .94) / 2
    return at
def iron(): return once('iron', lambda: flat('Iron', (.035, .032, .030), .55, .7))
# ---- the timber pieces wear one picture, planks.py: every board on them is another plank of it, in one length. OLD_WAY: what other files build with the functions below keeps the two pictures it had
OLD_WAY, SPLIT, bag = True, .3, {}
def pick(rows): # no plank comes again before all of its kind have been
    if not bag.get(rows): q = list(range(*rows)); random.shuffle(q); bag[rows] = q
    return bag[rows].pop()
def planks_(): return once('planks', lambda: (lambda p: surface('Boards', picture(p[0], data=False), picture(p[1], data=True), picture(p[2], data=True)))(planks.pictures()))
def painted(o, tones): # a tone for every corner of every face: M_Timber multiplies the picture by it
    c = o.data.color_attributes.new('Tone', 'FLOAT_COLOR', 'CORNER'); o.data.color_attributes.active_color = c; c.data.foreach_set('color', [v for q in tones for k in q for v in (k, k * .99, k * .975, 1.)]); return o
def damp(k=.52): # the rain splashes up from the ground: the feet of all boards are dark and a little green, up to an uneven height, the posts most of all. After all the boards of a piece are there
    r = random.Random(len(parts))
    for o in parts:
        c = o.data.color_attributes.get('Tone')
        if not c: continue
        z = [v.co.z * 100 for v in o.data.vertices]; high = r.uniform(15, 27) * (1.25 if min(z) < 1 and max(z) > 200 else 1); wet = k * r.uniform(.75, 1.1)
        for l, v in zip(o.data.loops, c.data): f = wet * math.exp(-(max(z[l.vertex_index], 0) / high) ** 1.6); q = v.color; v.color = (q[0] * (1 - f), q[1] * (1 - f * .88), q[2] * (1 - f * 1.12), 1)
def timber(a, b, w, t, face, kind, bev, warp, row=None, tone=None, split=None, start=None, turn=None):
    a, b, up = Vector(a), Vector(b), Vector(face).normalized(); way = (b - a).normalized(); L = (b - a).length; side = up.cross(way).normalized(); up = way.cross(side); beam, shake = kind == 'Beam', kind == 'Shake'
    k = pick(dict(Board=planks.BOARDS, Beam=planks.BEAMS, Shake=(15, 18))[kind]) if row is None else row; v0, v1 = (k + .07) / planks.ROWS, (k + .93) / planks.ROWS; u0 = random.random() if start is None else start; flip = random.random() < .5 if turn is None else turn
    tone = tone or (rnd(.84, .98) if beam else rnd(.82, 1.)); split = split if split is not None else (0 if shake or L < 90 or w < 9 else (rnd(8, 26) if random.random() < SPLIT * (.5 if beam else 1) else 0)); end = random.random() < .5
    m = rnd(-.22, .22) * w; ring = [(-w / 2 + bev, -t / 2)] + [(m, -t / 2)] * bool(split) + [(w / 2 - bev, -t / 2), (w / 2, -t / 2 + bev), (w / 2, t / 2 - bev), (w / 2 - bev, t / 2)] + [(m, t / 2)] * bool(split) + [(-w / 2 + bev, t / 2), (-w / 2, t / 2 - bev), (-w / 2, -t / 2 + bev)]; n = len(ring)
    at = [0., L]
    if L > 60 and not shake: at += [12., 26.] + ([L * i / round(L / 70) for i in range(1, round(L / 70))] if w > 6 else [L / 2])
    if split: at.append(L - split if end else split)
    at = sorted(set(at)); at = [q for i, q in enumerate(at) if q in (0., L, 12., 26., split, L - split) or min(abs(q - o) for o in at if o != q) > 9]; bow = 0. if beam or shake else rnd(-.22, .22) * min(1, L / 200); s0, s1 = rnd(-warp, warp), rnd(-warp, warp); V, R = [], []
    for l in at:
        g = l / L; e = a + way * l + side * bow * math.sin(pi * g); inner = 0 < l < L and not shake; tight = (rnd(0, .22), rnd(0, .22)) if inner else (0., 0.); twist = s0 + (s1 - s0) * g; R.append(len(V))
        V += [e + side * (x - math.copysign(tight[x > 0], x) if abs(x) > w * .3 else x) + up * (y * (1 - (.02 if inner and beam else 0)) + twist * x / w * 2) for x, y in ring]
    lens = [0.]
    for i in range(n): p, q = ring[i], ring[(i + 1) % n]; lens.append(lens[-1] + math.hypot(p[0] - q[0], p[1] - q[1]))
    half = lens[-1] / 2; F, uv, T = [], [], []
    def tex(l, v): v = v / half; v = v if v <= 1 else 2 - v; return u0 + l / planks.LONG, 1 - (v0 + (v1 - v0) * (1 - v if flip else v))
    def face_(f, q, c): F.append(f); uv.append(q); T.append(c)
    gap = rnd(.25, .8) / 2; torn = (0 if not end else len(at) - 1) if split else None; bm, tm = 1, 6      # where the two halves of a split end part
    if split:
        B = R[torn]; far = {}
        for j in (bm, tm): far[j] = len(V); V.append(V[B + j] + side * gap); V[B + j] = V[B + j] - side * gap       # far: the half on the side of +side
    for i in range(len(at) - 1):
        for j in range(n):
            k_ = (j + 1) % n; p = lambda e, j_: far[j_] if split and i + e == torn and j_ in (bm, tm) and 1 <= j <= 5 else R[i + e] + j_
            face_((p(0, j), p(0, k_), p(1, k_), p(1, j)), [tex(at[i], lens[j]), tex(at[i], lens[j + 1]), tex(at[i + 1], lens[j + 1]), tex(at[i + 1], lens[j])], [tone] * 4)
    for e in (0, len(at) - 1):
        ways = [[R[e] + j for j in range(n)]] if e != torn or not split else [[far[1], *(R[e] + j for j in (2, 3, 4, 5)), far[6]], [R[e] + j for j in (6, 7, 8, 9, 0, 1)]]
        for f in ways:
            q = [tex(at[e] + (Vector(V[i]) - a).dot(up) * .8, ((Vector(V[i]) - a).dot(side) / w + .5) * half * .9) for i in f]; face_(*((f[::-1], q[::-1]) if not e else (f, q)), [tone * (.62 if not shake else .8)] * len(f))
        if e == torn and split:
            root = R[1] if not e else R[e - 1]
            for x, turn in ((far, 0), ({1: R[e] + 1, 6: R[e] + 6}, 1)):
                f = [root + 1, root + 6, x[6], x[1]]; f = f if bool(turn) == bool(e) else f[::-1]; face_(f, [tex(at[e] + (0 if i in x.values() else 6), .3 * half + (i in (root + 6, x[6])) * t * .8) for i in f], [tone * .38] * 4)
    return painted(shape('board', V, F, planks_(), uv), T)
def board(a, b, w, t, face, kind='Board', bev=.5, warp=.25, **kw): # from a to b (cm), w wide, t thick; face: the way its broad side looks
    if not OLD_WAY: return timber(a, b, w, t, face, kind, bev, warp, **kw)
    a, b, up = Vector(a), Vector(b), Vector(face).normalized(); way = (b - a).normalized(); L = (b - a).length; side = up.cross(way).normalized(); up = way.cross(side); _, along, cuts_, tile, _, _ = WOOD[kind]
    i = random.randrange(len(cuts_) - 1); c0, c1 = cuts_[i] + .006, cuts_[i + 1] - .006; u0 = random.random(); flip = random.random() < .5; skew = rnd(-warp, warp), rnd(-warp, warp)
    ring = [(-w / 2 + bev, -t / 2), (w / 2 - bev, -t / 2), (w / 2, -t / 2 + bev), (w / 2, t / 2 - bev), (w / 2 - bev, t / 2), (-w / 2 + bev, t / 2), (-w / 2, t / 2 - bev), (-w / 2, -t / 2 + bev)]
    q = [0, w - 2 * bev, w, w + t - 2 * bev, w + t, w * 2 + t - 2 * bev, w * 2 + t, w * 2 + 2 * t - 2 * bev, 2 * w + 2 * t]; V, F, uv = [], [], []
    for e, s in ((a, skew[0]), (b, skew[1])): V += [e + side * x + up * (y + s * x / w * 2) for x, y in ring]
    def tex(l, v): v = v / (w + t); v = v if v <= 1 else 2 - v; v = c0 + (c1 - c0) * (1 - v if flip else v); return (u0 + l / tile, 1 - v) if along else (v, u0 + l / tile)
    for j in range(8): n = (j + 1) % 8; F.append((j, n, 8 + n, 8 + j)); uv.append([tex(0, q[j]), tex(0, q[j + 1]), tex(L, q[j + 1]), tex(L, q[j])])
    for r0, l in ((0, 0), (8, 5)): f = tuple(range(r0, r0 + 8)); F.append(f[::-1] if not r0 else f); p = [tex(l + (ring[m][1] + t / 2) * .8, (ring[m][0] + w / 2) * .95) for m in range(8)]; uv.append(p[::-1] if not r0 else p)
    return shape('board', V, F, wood(kind), uv)
def nail(p, face, r=.55):
    p, n = Vector(p), Vector(face).normalized(); u = n.orthogonal().normalized(); v = n.cross(u); V = [p + (u * cos(i * pi / 3) + v * sin(i * pi / 3)) * r + n * .25 for i in range(6)] + [p + (u * cos(i * pi / 3) + v * sin(i * pi / 3)) * r * 1.2 for i in range(6)]; shape('nail', V, [tuple(range(6))] + [(6 + i, 6 + (i + 1) % 6, (i + 1) % 6, i) for i in range(6)], iron(), [[(0, 0)] * 6] + [[(0, 0)] * 4] * 6)
def widths(x0, x1, w): # boards that are not all the same width
    n = round((x1 - x0) / w); c = [x0] + sorted(x0 + (x1 - x0) * (i + rnd(-.16, .16)) / n for i in range(1, n)) + [x1]; return [((p + q) / 2, q - p) for p, q in zip(c, c[1:])]

def tongues(C, at, half): # loose strips in the joints: no daylight between two boards. C: widths(); at(q, e): the middle of the joint at q, at either end
    if not OLD_WAY: [board(at(q + d / 2, 0), at(q + d / 2, 1), 2.6, .8, half, bev=.1, warp=0, tone=.42, split=0) for q, d in C[:-1]]

# ---- walls: upright boards, a batten over every joint, a frame of beams round them. The wall stands along Y
def frame(posts=True):
    for s in (-1, 1): board((0, s * 143.7, 0), (0, s * 143.7, 289.4), 12.6, 13, (1, 0, 0), 'Beam', 1., 0)
    board((0, -137, 282.6), (0, 137, 282.6), 13, 12.6, (0, 0, 1), 'Beam', 1., 0); board((0, -137, 7), (0, 137, 7), 13, 13.6, (0, 0, 1), 'Beam', 1., 0)
def siding(y0, y1, z0, z1, w=19):
    C = widths(y0, y1, w)
    for y, d in C: board((rnd(-.35, .35), y, z0), (rnd(-.35, .35), y, z1), d - (.3 if OLD_WAY else rnd(.4, 1.1)), 3.6, (1, 0, 0)); [nail((s * 2.0, y + rnd(-.3, 1) * d * .22, z), (s, 0, 0)) for s in (-1, 1) for z in ((z0 + 9, z1 - 9) if z1 - z0 > 40 else (z0 + 6,))]
    for y, d in C[:-1]: [board((s * 2.7, y + d / 2, z0), (s * 2.7, y + d / 2, z1), 4.2, 1.8, (s, 0, 0), bev=.35, warp=.05) for s in (-1, 1)]
def rail(y0, y1, z, s): board((s * 4.6, y0, z), (s * 4.6, y1, z), 11.5, 2.6, (s, 0, 0), 'Beam', .6, 0); [nail((s * 5.9, y0 + (y1 - y0) * k, z + e), (s, 0, 0), .7) for k in (.06, .5, .94) for e in (-2.6, 2.6)]
@piece('Wall')
def f():
    frame(); siding(-138.6, 138.6, 13.6, 276.8); rail(-137, 137, 145, 1); rail(-137, 137, 145, -1); y, z = 137 * .93, 124
    board((-4.6, -y, 20), (-4.6, y, 138), 10, 2.4, (-1, 0, 0), 'Beam', .5, 0); damp()   # the brace, on the inner side
@piece('Window')
def f():
    frame(); [siding(a, b, 13.6, 276.4) for a, b in ((-138.6, -50), (50, 138.6))]; siding(-50, 50, 13.6, 97, 20); siding(-50, 50, 217, 276.4, 20)
    for s in (-1, 1): board((0, s * 46.6, 97), (0, s * 46.6, 217), 6.4, 12.4, (1, 0, 0), 'Beam', .6, 0); [rail(s * 50, s * 137, 145, e) for e in (-1, 1)]
    board((1.4, -54, 97.6), (1.4, 54, 97.6), 18.6, 5, (0, 0, 1), 'Beam', .8, 0); board((0, -53, 215), (0, 53, 215), 13.4, 6, (0, 0, 1), 'Beam', .6, 0)
    board((0, 0, 100), (0, 0, 212), 4, 4.4, (1, 0, 0), 'Beam', .5, 0); board((0, -43.4, 157), (0, 43.4, 157), 4, 4.4, (1, 0, 0), 'Beam', .5, 0)
    sill(); damp()
    for y0, y1 in ((-43.4, -2), (2, 43.4)): # putty holds the panes: a bevelled line round each, on the outer side, cracked away here and there
        for z0, z1 in ((100.1, 154.9), (159.1, 212)):
            for (y, z), (dy, dz), (iy, iz), l in (((y0, z0), (1, 0), (0, 1), y1 - y0), ((y0, z1), (1, 0), (0, -1), y1 - y0), ((y0, z0), (0, 1), (1, 0), z1 - z0), ((y1, z0), (0, 1), (-1, 0), z1 - z0)): putty(y, z, dy, dz, iy, iz, l)
    pane = once('pane', window_glass); shape('pane', [(0, -43.4, 100), (0, 43.4, 100), (0, 43.4, 212), (0, -43.4, 212)], [(0, 1, 2, 3)], pane, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
def sill(): # outside: a board that leans outward and sheds the rain, longer than the window is wide, on two brackets; inside the plain board that was there
    board((11.2, -57, 95.0), (11.2, 57, 95.0), 14.5, 3.4, (.17, 0, 1), 'Beam', .9, 0, split=0); [board((9.0, s * 40, 81), (9.0, s * 40, 93.4), 7, 4.6, (0, 1, 0), 'Beam', .7, 0, split=0) for s in (-1, 1)]; [nail((13.5, y, 96.3), (.17, 0, 1), .6) for y in (-50, -16, 18, 51)]
def putty(y, z, dy, dz, iy, iz, l):
    n = max(3, round(l / 9)); V, F = [], []; gone = {random.randrange(n)} if random.random() < .45 else set()
    for i in range(n + 1): k = i / n * l; w = 1.15 + rnd(-.22, .22); V += [(.15, y + dy * k + iy * w, z + dz * k + iz * w), (1.25 + rnd(-.12, .12), y + dy * k, z + dz * k)]
    for i in range(n):
        if i not in gone: q = (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2); a, b, c = (Vector(V[j]) for j in q[:3]); F.append(q if (b - a).cross(c - b).x > 0 else q[::-1])
    shape('putty', V, F, once('puttym', lambda: flat('Putty', (.21, .19, .155), .92)), [[(0, 0)] * 4] * len(F))
def window_glass(): # old glass: clear in the middle, dust in its corners
    m = bpy.data.materials.new('GX_ClearPane'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.62, .66, .62, 1); b.inputs['Roughness'].default_value = .08; b.inputs['Alpha'].default_value = .16; m.surface_render_method = 'BLENDED'; m.use_backface_culling = False; return m
@piece('Door')
def f(): # the leaf only: it swings. The handle is on the side of +Y
    sharp_ = [0, 2, 3, 4, 6, 7, 8, 10]; bag[planks.BOARDS] = random.sample(sharp_, 8) + random.sample(sharp_, 8)       # one stands close to a door: the rows with the finest grain
    C = widths(-64.6, 64.8, 18.4); tongues(C, lambda y, e: (0, y, (7.6, 268.2)[e]), (1, 0, 0))
    for y, d in C: board((0, y, 7), (0, y, 268.8), d - (.3 if OLD_WAY else rnd(.4, .9)), 4, (1, 0, 0)); [nail((s * 2.1, y, z), (s, 0, 0)) for s in (-1, 1) for z in (32, 48, 227, 243)]
    for z in (40, 235): board((3.4, -59, z), (3.4, 59, z), 14, 3, (1, 0, 0), 'Beam', .6, 0); [nail((4.9, y, z + e), (1, 0, 0), .8) for y in (-50, -17, 17, 50) for e in (-3, 3)]
    board((3.4, 50, 53), (3.4, -50, 222), 13, 2.8, (1, 0, 0), 'Beam', .6, 0)
    for z in (40, 235): box((-2.6, -38, z), (.9, 50, 4.6), iron()); rod((-1.5, -63.4, z - 6), (-1.5, -63.4, z + 6), 1.7, iron(), 10); [nail((-3.0, y, z), (-1, 0, 0), .9) for y in (-56, -40, -22)]
    # a latch that works: a plate and a grip on either side, a thumb piece through the leaf, a bar on the side of +X that falls into the keeper on the jamb (DoorFrame has it)
    k = iron(); wear = once('worn', lambda: flat('IronWorn', (.16, .15, .14), .34, .9))
    for s, x in ((1, 2.2), (-1, -2.2)):
        for z, h in ((150, 9.5), (124, 7.)): shape('plate', [(x + s * e, 52 + p * (2.6 if abs(q) < 1 else 1.1), z + q * h / 2) for e in (0, .5) for p, q in ((-1, -.55), (-.6, -1.), (.6, -1.), (1, -.55), (1, .55), (.6, 1.), (-.6, 1.), (-1, .55))], [tuple(range(8))[::-1 if s > 0 else 1], tuple(range(8, 16))[::1 if s > 0 else -1]] + [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i)[::1 if s > 0 else -1] for i in range(8)], k, [[(0, 0)] * 8] * 2 + [[(0, 0)] * 4] * 8); [nail((x + s * .5, 52, z + q * h * .36), (s, 0, 0), .55) for q in (-1, 1)]
        pipe(path((x + s * .4, 52, 124), (x + s * 4.4, 52, 127.5), (x + s * 5.4, 52, 137), (x + s * 4.4, 52, 146.5), (x + s * .4, 52, 150), n=5), lambda t: .62 + .38 * math.sin(pi * t), wear, 9, (.1, 30))
    shape('thumb', [(-2.4, 50.8, 153.2), (-2.4, 53.2, 153.2), (-5.6, 50.2, 152.2), (-5.6, 53.8, 152.2), (-6.4, 50.8, 152.9), (-6.4, 53.2, 152.9)] + [(-2.4, 50.8, 152.6), (-2.4, 53.2, 152.6), (-5.6, 50.2, 151.6), (-5.6, 53.8, 151.6), (-6.4, 50.8, 152.3), (-6.4, 53.2, 152.3)], [(0, 1, 3, 2), (2, 3, 5, 4), (7, 6, 8, 9), (9, 8, 10, 11), (0, 2, 8, 6), (2, 4, 10, 8), (3, 1, 7, 9), (5, 3, 9, 11), (4, 5, 11, 10)], wear, [[(0, 0)] * 4] * 9); pipe([(-3, 52, 152.9), (4.6, 52, 152.9)], .5, wear, 7, (.1, 30))
    box((3.1, 53.3, 154.4), (.8, 23., 2.6), wear); box((2.7, 42.4, 154.4), (.9, 3.6, 4.6), k); nail((3.6, 42.4, 154.4), (1, 0, 0), .9)       # the bar turns on this pin
    for y in (57.6, 60.6): box((3.4, y, 155), (2.2, .7, 7.6), k)
    box((4.3, 59.1, 158.4), (.5, 3.7, .7), k); box((4.3, 59.1, 151.6), (.5, 3.7, .7), k)       # the guide it moves in
    damp()
@piece('DoorFrame')
def f():
    frame(); [siding(a, b, 13.6, 276.4) for a, b in ((-138.6, -72), (72, 138.6))]; [rail(s * 73, s * 137, 145, e) for s in (-1, 1) for e in (-1, 1)]
    for s in (-1, 1): board((0, s * 69, 14), (0, s * 69, 270), 6.4, 12.4, (1, 0, 0), 'Beam', .6, 0)
    board((0, -72, 273), (0, 72, 273), 12.4, 7, (0, 0, 1), 'Beam', .6, 0)
    for z in (152.4, 157.2): box((3.3, 65.1, z), (2.6, 1.7, 1.), iron())
    box((1.8, 65.4, 154.8), (.7, 1., 11.), iron()); damp()      # the keeper the door's bar falls into

# ---- decks and stairs
def plate(top): # a deck lies 10.6 cm over the wall's top: a beam round its edge fills that, or daylight shows between them
    for s in (-1, 1): board((s * 144.4, -149.9, (top - 12.6) / 2), (s * 144.4, 149.9, (top - 12.6) / 2), 10.8, 12.6 + top, (0, 0, 1), 'Beam', .4, 0); board((-138.9, s * 144.4, (top - 12.4) / 2), (138.9, s * 144.4, (top - 12.4) / 2), 10.6, 12.4 + top, (0, 0, 1), 'Beam', .4, 0)
def flooring(z, t): # boards along Y, some of them in two lengths
    C = widths(-150, 150, 21.4); tongues(C, lambda x, e: (x, (-149, 149)[e], z - t / 2), (0, 0, 1))
    for x, d in C:
        cuts_ = ([-150, random.choice((-50, 50)) + rnd(-3, 3), 150] if random.random() < .6 else [-150, 150]) if OLD_WAY else ([-150, random.choice((-100, 100)), 150] if random.random() < .34 else [-150, 150])      # one length from edge to edge, some joints, each over a joist. Where two floors meet nothing shows: M_Timber lets the plank go on into the next piece
        gap, same = d - (.35 if OLD_WAY else rnd(.4, .9)), dict(row=pick(planks.BOARDS), tone=rnd(.80, .92) * (1 + .09 * math.exp(-(x / 65) ** 2)), turn=random.random() < .5); u0 = random.random()      # a joint cuts one plank in two: the tone may not change at the edge of the piece, where the next one goes on
        for a, b in zip(cuts_, cuts_[1:]): board((x, a + (.15 if OLD_WAY or a > -149 else 0), z - t / 2), (x, b - (.15 if OLD_WAY or b < 149 else 0), z - t / 2), gap, t, (0, 0, 1), warp=.06, **({} if OLD_WAY else dict(same, start=u0 + (a + 150) / planks.LONG))); [nail((x + e * d * .28, y, z - .12), (0, 0, 1), .5) for y in (([a + 7, b - 7] if OLD_WAY else [q for q in (a + 3, b - 3) if abs(q) < 140]) + [q for q in (-100, 0, 100) if a + 20 < q < b - 20]) for e in (-1, 1)]
@piece('Floor')
def f(): flooring(0, 5); plate(-4.9); [board((-141.5, y, -7.5), (141.5, y, -7.5), 11, 4.9, (0, 0, 1), 'Beam', .6, 0) for y in (-100, 0, 100)]
def masonry_(deep=False): # deep: for the wall whose stones stand out, its joints in the shade; the wall of laid stones. In the photograph one pale block and two orange ones catch the eye again and again: they take the colour of the others here
    def make():
        from scipy.ndimage import gaussian_filter as soft; p = MADE / 'masonry_c.jpg'; f = 'castle_wall_slates'
        if not p.exists():
            c = np.asarray(Image.open(SRC / f / f'{f}_Diffuse.jpg').convert('RGB'), 'f') / 255; low = soft(c, (16, 16, 0), mode='wrap'); wide = soft(c, (34, 34, 0), mode='wrap'); mean = c.mean((0, 1)); L = wide.mean(2)
            pale = np.clip((L - L.mean() - 2.2 * L.std()) / (1.2 * L.std()), 0, 1); warm = low[..., 0] - low[..., 2]; warm = np.clip((warm - warm.mean() - 2.6 * warm.std()) / (1.4 * warm.std()), 0, 1); k = np.clip(soft(np.maximum(pale, warm), 9, mode='wrap') * 1.7, 0, 1)[..., None]
            keep(Image.fromarray((np.clip(c * (1 - k) + c * mean * .92 / low * k, 0, 1) * 255).astype('uint8')), p, 95)
        if deep:
            q, p = p, MADE / 'masonry_deep_c.jpg'
            if not p.exists(): c = np.asarray(Image.open(q).convert('RGB'), 'f') / 255; h = np.asarray(Image.fromarray(stones()).resize(c.shape[1::-1], Image.BILINEAR)); keep(Image.fromarray((np.clip(c * (1 - .50 * np.clip((.62 - h) / .45, 0, 1)[..., None] * np.array([.94, 1, 1.08], 'f')), 0, 1) * 255).astype('uint8')), p, 95)
        return surface('Masonry', picture(p, (1., .97, .92)), picture(SRC / f / f'{f}_nor_gl.jpg', data=True), picture(SRC / f / f'{f}_arm.jpg', data=True))
    return once('masonry', make)
def stones(): # the height that belongs to the photograph, 0 .. 1
    from scipy.ndimage import gaussian_filter as soft; H = np.asarray(Image.open(SRC / 'castle_wall_slates/castle_wall_slates_disp.png').convert('I;16'), 'f') / 65535; H = soft(H, 2., mode='wrap'); lo, hi = np.percentile(H, (4, 96)); return np.clip((H - lo) / (hi - lo), 0, 1)
def laid(at, along, out, a, b, c, r, square=.34, tones=((.74, .69, .585), (.87, .79, .655))): # one stone that is really there: a long, b deep, c high (halves), its edges broken
    S = Vector((r.uniform(0, 99), r.uniform(0, 99), 0)); w, o, cuts = Vector(along), Vector(out), [(Vector([r.gauss(0, 1) for _ in range(3)]).normalized(), r.uniform(1.0, 1.25)) for _ in range(8)]
    def f(q):
        p = Vector([math.copysign(abs(x) ** square, x) for x in q])
        for n, d in cuts: k = p.dot(n) - d; p = p - n * k * .85 if k > 0 else p
        p *= 1 + .05 * noise.noise(q * 2.6 + S) + .025 * noise.noise(q * 7 + S); return Vector(at) + w * p.x * a + o * p.y * b + Vector((0, 0, p.z * c))
    k = r.randrange(2); o = lump(f, once(f'laid{k}', lambda: ph('rock_pitted_mossy', tones[k], .8)), (16, 10), tile=1.7); b = bmesh.new(); b.from_mesh(o.data)
    for e in b.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(4) < .6
    b.to_mesh(o.data); b.free(); return o
def corners(z0, z1, courses, few, seed, big=True): # the corners are of large stones laid by turns along either side; a few more, larger than the rest, in each wall. big=False: no larger than the wall's own, for a piece that may stand beside another, where its corner is the middle of a wall
    r = random.Random(seed)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cut = np.cumsum([0] + [r.uniform(.72, 1.35) for _ in range(courses)]); cut = z0 + cut / cut[-1] * (z1 - z0)      # courses of unequal height
            for k in range(courses):
                if not big and r.random() < .42: continue       # there the wall itself shows
                h = cut[k + 1] - cut[k]; lies = (k + (sx * sy > 0)) % 2; l, d = ((r.uniform(31, 43) if lies == (sx > 0) else r.uniform(17, 25)), r.uniform(12, 18)) if big else (r.uniform(11, 17), r.uniform(7.5, 11)); hx, hy = (l, d) if lies else (d, l); laid((sx * (150.9 - hx), sy * (150.9 - hy), (cut[k] + cut[k + 1]) / 2), (1, 0, 0), (0, 1, 0), hx, hy, h * .5 - .4, r, .2, **({} if big else dict(tones=((.68, .655, .56), (.79, .765, .655)))))
    for side in range(4):
        got = []; way, out = ((1, 0, 0), (0, 1, 0)) if side % 2 else ((0, 1, 0), (1, 0, 0)); s = 1 if side < 2 else -1
        while len(got) < few:
            a, c = r.uniform(12, 23), r.uniform(7, 10); u, z = r.uniform(-92, 92), r.uniform(z0 + c + 2, z1 - c - 2)
            if any(abs(u - p) < a + q + 6 and abs(z - m) < c + n + 4 for p, q, m, n in got): continue
            got.append((u, a, z, c)); laid(Vector(way) * u + Vector(out) * s * 144.4 + Vector((0, 0, z)), way, out, a, 6., c, r, **({} if big else dict(tones=((.68, .655, .56), (.79, .765, .655)))))
SIDES = (0., .37, .71, .18)      # where the picture begins on each side of the wall
def relief(top, z0, z1, cap): # four sides of the wall, its stones standing out of the joints as they did before the camera: the height that belongs to the photograph. top: a rim over z0, hidden by what lies there
    H = stones(); n = len(H)
    m = 72; Z = [top] * bool(top) + list(np.linspace(z0, z1, round((z0 - z1) / 4) + 1)); V, F, uv = [], [], []
    ways = [((0, 1), (1, 0)), ((-1, 0), (0, 1)), ((0, -1), (-1, 0)), ((1, 0), (0, -1))]      # along the side, and out of it: round against the clock
    for s, (w, o) in enumerate(ways):
        base = len(V)
        for z in Z:
            for i in range(m + 1):
                t = i / m * 2 - 1; u, v = i * 299 / m / 200 + SIDES[s], z / 200; h = H[int((1 - v % 1) * n) % n, int(u % 1 * n) % n]; edge = min(1, (1 - abs(t)) / .06)
                # at its corners the wall is as wide as the cell: two pieces side by side leave no slot
                d = 147.4 if z == top else 146.6 + (3.6 * h + .8 * noise.noise(Vector((u * 5, v * 5, s)))) * edge + 3.2 * (1 - edge); k = t * (147.4 if z == top else 149.8); V.append((w[0] * k + o[0] * d, w[1] * k + o[1] * d, z))
        for r in range(len(Z) - 1):
            for i in range(m):
                a, b = base + r * (m + 1) + i, base + (r + 1) * (m + 1) + i; F.append((a, b, b + 1, a + 1)); uv.append([((q % (m + 1)) * 299 / m / 200 + SIDES[s], Z[r + e] / 200) for q, e in ((a - base, 0), (b - base, 1), (b + 1 - base, 1), (a + 1 - base, 0))])
    if cap: c = 147.4; b = len(V); V += [(-c, -c, top), (c, -c, top), (c, c, top), (-c, c, top)]; F.append((b, b + 1, b + 2, b + 3)); uv.append([(x / 200, y / 200) for x, y, _ in V[b:]])
    o = shape('masonry', V, F, masonry_(True), uv); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); return o
@piece('Base')
def f(): # a wall of laid stones under a floor of boards
    flooring(0, 6); relief(-6, -7.5, -66, True); corners(-63, -8, 4, 2, 5, False)
@piece('Footing')
def f(): # the same wall, two metres more of it, for a floor on a slope: set where the Base is; the next one stands 200 lower, and the stones go on
    relief(None, -60, -260, False); corners(-260, -60, 14, 6, 7, False)
@piece('Stairs')
def f(): # up along +X, a storey high
    for s in (-1, 1): board((-150, s * 68, -7), (150, s * 68, 293), 26, 6.4, (0, s, 0), 'Beam', .9, 0)
    for i in range(15): x, z = -140 + i * 20, 10 + i * 20; board((x - 6.6, -65.2, z), (x - 6.6, 65.2, z), 13.4, 4.6, (0, 0, 1), warp=.05); board((x + 7.2, -65.2, z), (x + 7.2, 65.2, z), 13.4, 4.6, (0, 0, 1), warp=.05); [nail((x + e, s * 60, z + 2.3), (0, 0, 1), .5) for e in (-7, 7) for s in (-1, 1)]

# ---- roofs: split shingles, laid in rows, each row over the joints of the one below
def shingles(at, x0, x1, y0, y1, up_, rows): # at(x, y, h): a point on the roof, h over it; the rows run along Y, the eaves are at x0
    d = (x1 - x0) / rows; z_ = at(0, 0, 0)[0] * .1; joints = []
    for r in range(rows + 1):
        y = y0 - rnd(0, 9)
        while y < y1:
            w = rnd(9, 19); a, b = max(y0, y), min(y1, y + w); y += w + .25
            if b - a < 2: continue
            e = x0 + r * d + rnd(-1.6, .6); t = min(x1, e + d * 1.55)
            if t - e < 6 or e > x1 - 3: continue
            if OLD_WAY: board(at(e, (a + b) / 2, 2.6), at(t, (a + b) / 2, .75), b - a, 1.7, up_, 'Shake', .3, .25); continue
            joints.append((b, e, min(x1, e + d))); y_ = (a + b) / 2; lift = rnd(.7, 2.0) if random.random() < .09 and r else 0; g = noise.noise(Vector((e * .012 + 7, y_ * .016, z_))) + (.16 if r < 2 else 0) + rnd(-.12, .12)       # a few have come loose and stand up; moss keeps to patches, most of it by the eaves
            new = random.random() < .006; c = .8 if new else .90 + rnd(-.05, .05) - .24 * max(0, noise.noise(Vector((e * .0035 + 5, y_ * .055, 3 + z_))) - .06)       # the water has run down in streaks
            board(at(e, y_, 2.6 + lift), at(t, y_, .75), max(2, b - a - rnd(0, .5)), 1.7, up_, 'Shake', .3, .4, row=18 if g > .20 else 8 if new else None, tone=max(.5, c))
    if not OLD_WAY: mossy(at, x0, x1, y0, y1, d, z_, joints)
def mossy(at, x0, x1, y0, y1, d, z_, joints): # small tufts of moss in the joints and along the lower edges of the shingles: a skin over a fine net that dives under them all round, so that its edge is theirs. No tuft is larger than a hand: every piece has them in the same places, and nobody shall see it
    c, S = 2.1, Vector((7, 0, z_)); nx, ny = int((x1 - x0 - 8) / c), int((y1 - y0 - 4) / c); at_, V, uv, T, F = {}, [], [], [], []; rows = {}
    for y, a, b in joints: rows.setdefault(round((a - x0) / d), []).append((y, a, b))
    def swell(x, y):
        p = Vector((x, y, 0)); k = int((x - x0 + 1.6) // d); near = 9.
        for q, a, b in rows.get(k, ()): # how far to the joint beside, and to the edge of the shingle
            if abs(q - y) < 12: near = min(near, abs(q - y) + .6 * max(0, a - x), abs(x - a + .8) * 1.15)
        wide = noise.noise(p * .013 + S); return .62 * noise.noise(p * .115 + S) + .20 * noise.noise(p * .32 + S) + .34 * math.exp(-(near / 2.6) ** 2) + .36 * wide - .46 + (.05 if x < x0 + 2 * d else 0)
    def point(i, j):
        if (i, j) not in at_:
            x, y = x0 + 4 + i * c, y0 + 2 + j * c; q = swell(x, y); k = max(0., min(1., (q + .05) / .2)); lies = (x - x0) % d / d; at_[i, j] = len(V); V.append(at(x, y, 1.1 + (2.5 - lies * .9) * min(1, k * 2.6) + .7 * k + (.5 * noise.noise(Vector((x * .3, y * .3, z_))) if k else 0))); m = j % 10; uv.append((x / planks.LONG, (m if m <= 5 else 10 - m) * c / planks.LONG)); T.append(.46 + .24 * k)
        return at_[i, j]
    G = {(i, j): swell(x0 + 4 + i * c, y0 + 2 + j * c) for i in range(nx + 1) for j in range(ny + 1)}
    for i in range(nx):
        for j in range(ny):
            if max(G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]) > -.05: F.append((point(i, j), point(i + 1, j), point(i + 1, j + 1), point(i, j + 1)))
    if not F: return
    A, B, C = (Vector(V[i]) for i in F[0][:3]); F = F if (B - A).cross(C - A).dot(Vector(at(0, 0, 1)) - Vector(at(0, 0, 0))) > 0 else [f[::-1] for f in F]
    o = shape('moss', V, F, planks_(), [[(uv[i][0], 1 - (19 + .1) / planks.ROWS - uv[i][1]) for i in f] for f in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); painted(o, [[T[i] for i in f] for f in F])
@piece('Roof')
def f(): # flat: it carries what stands on it, so its top is at 0
    for x, d in widths(-150, 150, 25): board((x, -150, -6.6), (x, 150, -6.6), d - .3, 3, (0, 0, 1), warp=0)
    plate(-7.9); [board((-138.8, y, -11.5), (138.8, y, -11.5), 10, 6.6, (0, 0, 1), 'Beam', .6, 0) for y in (-72, 0, 72)]
    shingles(lambda x, y, h: (x, y, -5 + h), -149, 150, -150, 150, (0, 0, 1), 11)
def pitch(x0, x1, z0, z1, rows, rafters=True): # one slope from its eaves to its top
    way = Vector((x1 - x0, 0, z1 - z0)).normalized(); up_ = Vector((-way.z, 0, way.x)) if way.x > 0 else Vector((way.z, 0, -way.x)); L = math.hypot(x1 - x0, z1 - z0); o = Vector((x0, 0, z0)); at = lambda s, y, h: o + way * s + Vector((0, y, 0)) + up_ * h
    n = round(L / 24)
    for i in range(n): s = (i + .5) * L / n; board(at(s, -150, -1.8), at(s, 150, -1.8), L / n - .4, 3, up_, warp=0)
    for y in (-143, -72, 0, 72, 143): board(at(3, y, -9.6), at(L - (3 if rafters else 0), y, -9.6), 9, 12.4, up_, 'Beam', .7, 0)
    k = 1 if x1 > x0 else -1; board((x0 + k * 1.5, -150, 5.3), (x0 + k * 1.5, 150, 5.3), 12.5, 4, (1, 0, 0), bev=.4, warp=0)   # between the rafters, on top of the wall
    shingles(at, -9, L, -150, 150, up_, rows)
    return at, L
@piece('RoofSlope')
def f(): pitch(-150, 150, 14, 214, 13)
@piece('RoofPeak')
def f():
    pitch(-150, 0, 14, 114, 7); pitch(150, 0, 14, 114, 7)
    ridge(114)
def ridge(z):
    for s in (-1, 1): board((s * 6.5, -150, z + .5), (s * 6.5, 150, z + .5), 15, 2.4, (s * .55, 0, .83), 'Beam', .5, 0)
    board((0, -150, z - 16), (0, 150, z - 16), 5, 20, (0, 0, 1), 'Beam', .8, 0)
@piece('RoofRidge')
def f(): ridge(214)
def gable(top): # closes the end of a roof: boards cut to its slope. top(x): the height of its lower side
    C = widths(-150, 150, 19)
    for x, d in C:
        a, b = x - d / 2 + .15, x + d / 2 - .15; h0, h1 = top(a), top(b)
        if max(h0, h1) < 5: continue
        o = board((x, rnd(-.3, .3), 0), (x, 0, max(h0, h1)), b - a, 3.6, (0, 1, 0), warp=.1)
        for v in o.data.vertices:
            k = (v.co.x * 100 - a) / (b - a); v.co.z *= max(1., h0 + (h1 - h0) * k) / max(h0, h1)
    for x, d in C[:-1]:
        h = top(x + d / 2)
        if h > 6: [board((x + d / 2, s * 2.7, 0), (x + d / 2, s * 2.7, h - 2), 4.2, 1.8, (0, s, 0), bev=.35, warp=0) for s in (-1, 1)]
    board((-149.5, 0, 4), (149.5, 0, 4), 12.6, 8, (0, 0, 1), 'Beam', .8, 0)
@piece('GableSlope')
def f(): gable(lambda x: (x + 150) * 2 / 3 + 11.5); board((145.6, 0, 8), (145.6, 0, 205), 8.8, 8, (0, 1, 0), 'Beam', .6, 0)
@piece('GablePeak')
def f(): gable(lambda x: (150 - abs(x)) * 100 / 150 + 11.5); [board((s * 146, 0, 8), (s * 2, 0, 104), 10, 6, (0, 1, 0), 'Beam', .6, 0) for s in (-1, 1)]

@piece('RoofBack')
def f(): # closes the high side of a RoofSlope that meets no other: it stands along Y in the plane X = 150 of the slope, on top of the wall, 205 high
    C = widths(-150, 150, 19); T = 211.5
    for y, d in C: board((150 + rnd(-.3, .3), y, 0), (150, y, T), d - .3, 3.6, (1, 0, 0), warp=.1); [nail((150 + s * 2.0, y + rnd(-.3, 1) * d * .22, z), (s, 0, 0)) for s in (-1, 1) for z in (14, T - 12)]
    for y, d in C[:-1]: [board((150 + s * 2.7, y + d / 2, 0), (150 + s * 2.7, y + d / 2, T - 3), 4.2, 1.8, (s, 0, 0), bev=.35, warp=.05) for s in (-1, 1)]
    board((150, -149.5, 4), (150, 149.5, 4), 12.6, 8, (0, 0, 1), 'Beam', .8, 0)
    for s in (-1, 1): board((150 + s * 4.6, -149.5, 108), (150 + s * 4.6, 149.5, 108), 11.5, 2.6, (s, 0, 0), 'Beam', .6, 0)
@piece('Bench')
def f(): # a carpenter's bench: thick planks on beams, a shelf below, a vice, and the work that lies on it
    top = 83.5
    for y, d in widths(-32.5, 32.5, 16): board((-66.5 + rnd(-.6, .6), y, top - 3), (66.5 + rnd(-.6, .6), y, top - 3 + rnd(-.12, .12)), d - .35, 6, (0, 0, 1), bev=.7, warp=.12); [nail((x, y + e * d * .25, top - .05), (0, 0, 1), .8) for x in (-55, 55) for e in (-1, 1)]
    for x in (-55, 55):
        [board((x, s * 25, 0), (x, s * 25, top - 6), 9.5, 9.5, (1, 0, 0), 'Beam', .9, 0) for s in (-1, 1)]; board((x, -20.2, 72), (x, 20.2, 72), 10.5, 5, (1, 0, 0), 'Beam', .6, 0); board((x, -20.2, 17), (x, 20.2, 17), 8, 6, (1, 0, 0), 'Beam', .6, 0)
    for s in (-1, 1): board((-50.2, s * 26, 71.5), (50.2, s * 26, 71.5), 11.5, 4.2, (0, s, 0), 'Beam', .6, 0)
    board((-50.2, 25, 17), (50.2, 25, 17), 7, 5, (0, 1, 0), 'Beam', .6, 0); board((-50.2, -25, 17), (50.2, -25, 17), 7, 5, (0, 1, 0), 'Beam', .6, 0)
    for x, d in widths(-50, 50, 15): board((x, -29, 22.2), (x, 29, 22.2), d - .8, 2.6, (0, 0, 1), warp=.15)
    put(middle(one('bench_vice_01'), (.5, .5, 0)), (47, 14, top - 14.6), (0, 0, pi / 2), 1.); put(middle(one('cross_pein_hammer')), (4, -19, top + 1.7), (pi / 2, 0, .5), 1.)
    put(middle(one('wooden_bucket_01'), (.5, .5, 0)), (30, 1, 23.5), (0, 0, .7), .72)
    for i, (x, y, l, w, a) in enumerate(((-24, 8, 74, 14, .1), (-30, 9, 52, 11, -.09))): v = Vector((cos(a), sin(a), 0)) * l / 2; c = Vector((x, y, top + 1.5 + i * 2.9)); board(c - v, c + v, w, 2.8, (0, 0, 1), warp=.1)
    for i in range(5): y = -14 + (i % 3) * 14 + rnd(-1, 1); z = 25.2 + 3.3 * (i // 3); board((-47 + rnd(0, 4), y, z), (6 + rnd(-5, 5), y + rnd(-2, 2), z), 12.5, 3, (0, 0, 1), warp=.1)

if __name__ == '__main__': OLD_WAY = False; run(('Gable', 'DoorFrame', 'RoofBack', 'Footing'))
