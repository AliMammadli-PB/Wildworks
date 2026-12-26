"""Light for the first house, and a pipe for a kiln under any other roof.
  blender -b -P Art/blender/lights.py [-- names]      after Tools/fetch_polyhaven.py and Tools/fetch_ambientcg.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
WallTorch: its origin lies on the wall, which is the plane X = 0; it leans out to +X. ClayLamp: its origin under its foot, the spout to +X. HangLamp: its origin at the under side of
the beam, it hangs down from there. FluePipe: 100 long, its foot at 0, one stands on the next. FlueCollar: goes round the pipe where it leaves a roof. FlueCap: stands on the last
pipe. None has a flame of its own: the game lights them at the points this file prints. Centimetres, X forward, Y left, Z up."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from homestead import *
from places import rope_
from found import dark
pieces.clear()
char = lambda: once('charred', lambda: ph('bark_brown_02', (.13, .12, .115), .85))
tallow = lambda: once('tallow', lambda: flat('Tallow', (.17, .105, .04), .30))
oak = lambda: once('oldwood', lambda: ph('bark_brown_02', (.78, .68, .58), .5))
def lit(name, *points): print('WW flame of', name, *('(%.1f, %.1f, %.1f)' % tuple(p) for p in points), flush=True)

CLOTH = (.46, .34, .22)
STRIPS = ((1., 1., 5.4, -7.5, 12., 5.6), (7., -1., 2.6, -5., 9.5, 4.6))      # each strip of cloth: where it starts, which way it winds, turns, from, to, width
def scorched(): # the strips laid out flat, one over the other, burnt more and more towards the flame: the edge of the burn runs through the threads
    from scipy.ndimage import gaussian_filter as soft, map_coordinates as at_; from PIL import Image; made = SRC / 'made'; made.mkdir(exist_ok=True); W, H = 4096, 256; r = np.random.default_rng(5); got = {'c': [], 'n': [], 'arm': []}
    load = lambda k: np.asarray(Image.open(SRC / 'rough_linen' / f'rough_linen_{k}.jpg').convert('RGB'), 'f')[::-1] / 255; linen = {'c': load('Diffuse'), 'n': load('nor_gl'), 'arm': load('arm')}
    cloud = lambda s_: (lambda q: (q - q.mean()) / q.std())(soft(r.standard_normal((512, 512)).astype('f'), s_, mode='wrap')); clouds = 1.5 * cloud(34) + .9 * cloud(11) + .35 * cloud(3.5)       # round the head, and 512 / 30 to a centimetre along it
    for S, lean, turns, l0, l1, wide in STRIPS:
        t, e = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H - .5); q = lean * t * turns * 2 * pi + S; h = l0 + (l1 - l0) * t + e * wide; n = linen['c'].shape[0]
        lay = [(e + .5) * .12 * n + S * .1 * n, t * turns * .62 * n]; pic = {k: np.dstack([at_(v[..., c], lay, order=1, mode='grid-wrap') for c in range(3)]) for k, v in linen.items()}
        c = pic['c']; thread = c.mean(2) - soft(c.mean(2), 6); c = c + (c.mean(2, keepdims=True) - c) * .3; c = c * np.array(CLOTH, 'f')
        h = h + at_(clouds, [q / (2 * pi) * 512, h * 17], order=1, mode='grid-wrap') - 5 * thread - 1.2 * np.clip(np.abs(e) - .40, 0, 1) * 10 * thread
        k = np.interp(h, (-4.5, -1.2, 1.2, 4.2), (1, .56, .20, .075))[..., None]; brown = np.clip(1 - np.abs(h + 1.6) / 2.4, 0, 1)[..., None]; c = c * (1 - brown * np.array([.02, .10, .22], 'f')); c = (c + (c.mean(2, keepdims=True) - c) * np.clip((h[..., None] - .5) / 3, 0, .85)) * k ** .45
        got['c'].append(c); got['n'].append(pic['n']); a = pic['arm'].copy(); a[..., 1] = a[..., 1] + (.93 - a[..., 1]) * np.clip((h + 2) / 5, 0, 1); got['arm'].append(a)
    for k, v in got.items(): Image.fromarray((np.clip(np.vstack(v)[::-1], 0, 1) * 255).astype('uint8')).save(made / f'scorched_{k}.jpg', quality=93)
    return surface('ScorchedCloth', picture(made / 'scorched_c.jpg'), picture(made / 'scorched_n.jpg', data=True), picture(made / 'scorched_arm.jpg', data=True))
@piece('WallTorch')
def f(): # a stave with a head of bark and cord soaked in pitch, in a holder of split oak
    hewn((2.6, 0, -25), (2.6, 0, 25), 13, 5.2, (1, 0, 0), 'Beam', wave=.3)
    for z in (-19, 19): turned((5, 0, z), [(1.5, 0), (1.4, .7), (.9, 1.1)], cut_(), (1, 0, 0), 10)      # pegs that hold it to the wall
    a, b = Vector((8.5, 0, -30)), Vector((30, 0, 34)); way = (b - a).normalized(); at = lambda q: a + way * q; L = (b - a).length
    for z, reach in ((-14, 14.2), (9, 21.8)): # two arms with a fork at their end, the stave tied into it
        x = a.x + (z - a.z) * way.x / way.z; hewn((3, 0, z - 1), (x - 1.5, 0, z), 5.4, 5.6, (0, 0, 1), 'Beam', wave=.2)
        for s in (-1, 1): pipe(path((x - 5, s * 2.2, z), (x, s * 4.2, z + .3), (x + 5.5, s * 3.7, z + .8), n=4), lambda t: 1.7 - .5 * t, oak(), 9, (.3, 40), lumps=.08)
        lash(at((z - a.z) / way.z), (4.1), way, 3, .55)
    pipe([at(L * i / 8) + Vector((0, .5 * sin(i * 1.3), 0)) for i in range(9)], lambda t: 2.5 + .35 * t, oak(), 14, (.5, 60), ends=ringed(), lumps=.10)
    side = Vector((0, 1, 0)); out = way.cross(side); wrap = once('wrap', lambda: ph('rough_linen', CLOTH, .3)); burnt = once('scorched', scorched)
    lump(lambda d: at(L + 4 + d.z * 11.5) + (side * d.x + out * d.y) * (4.4 + .5 * noise.noise(d * 3)), char(), (18, 12))      # what is wound, and round it strips of old cloth soaked in pitch, each turn over the last
    for row, (S, lean, turns, l0, l1, wide) in enumerate(STRIPS):
        n, m = int(turns * 48), 9; V, F, uv, off = [], [], [], []
        for i in range(n + 1):
            t = i / n; q = lean * t * turns * 2 * pi + S; l = L + l0 + (l1 - l0) * t; r0 = 2.9 + 2.5 * math.sin(pi * min(1, .10 + t * .82)) ** .7 + (.9 if S > 2 else 0); u = side * cos(q) + out * sin(q)
            for j in range(m + 1): e = j / m - .5; w = r0 + .85 * (.5 - e) - .5 * (abs(e) > .45) + .55 * noise.noise(Vector((q * 1.4, e * 3, S))) + .25 * noise.noise(Vector((q * 5, e * 5, S))); V.append(at(l + e * wide * (1 + .25 * noise.noise(Vector((q, S, 4))))) + u * w); off.append(u * .28)
        K = len(V); V += [v - o for v, o in zip(V, off)]
        for i in range(n):
            for j in range(m): a_ = i * (m + 1) + j; f_ = (a_, a_ + 1, a_ + m + 2, a_ + m + 1); g = [((i + x) / n, (row + .01 + .98 * (j + y) / m) / 2) for x, y in ((0, 0), (0, 1), (1, 1), (1, 0))]; f_, g = (f_, g) if lean < 0 else (f_[::-1], g[::-1]); F += [f_, tuple(v + K for v in f_[::-1])]; uv += [g, g[::-1]]
        o = shape('strip', V, F, burnt, uv); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
        if (o.data.polygons[0].normal).dot(off[0]) < 0: o.data.flip_normals()
    for q, l, n in ((.6, 13, 8), (2.7, 9, 6)): # two ends that have come loose and hang
        u = side * cos(q) + out * sin(q); p0 = at(L - 6) + u * 4.6; T = Vector((-u.y, u.x, 0)).normalized(); V = [p0 + u * (1.6 * sin(i / n * 2.6) + .5 * noise.noise(Vector((i, q, 0)))) + Vector((0, 0, -l * i / n)) + T * (e * (3.6 - 1.4 * i / n) + .7 * noise.noise(Vector((i * .7, q, 5)))) for i in range(n + 1) for e in (-.5, 0, .5)]; K = len(V)
        F = [(i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3) for i in range(n) for j in range(2)]; F += [tuple(v + K for v in f_[::-1]) for f_ in F]; V += [v - u * .25 for v in V]; o = shape('end', V, F, wrap, [[(v % K % 3 * .02, v % K // 3 * .02) for v in f_] for f_ in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
    lash(at(L - 4), 3.7, way, 3, .5); lit('WallTorch', at(L + 12))

def clay_lamp(p, turn=0., k=1.): # a pinched bowl of burnt clay: tallow, a wick in its spout, soot round it
    n, S = 40, rnd(0, 99); M = Matrix.Rotation(turn, 3, 'Z'); prof = [(0, 0), (4.0, 0), (4.6, .5), (6.6, 2.0), (7.7, 4.0), (7.9, 5.6), (7.6, 6.2), (7.2, 5.9), (6.9, 4.4), (6.7, 3.9)]; V, F, uv = [], [], []
    for r_, h in prof:
        for i in range(n):
            t = 2 * pi * i / n; e = max(0, cos(t)) ** 9 * min(1, h / 4.4); r = r_ * (1 + .03 * noise.noise(Vector((cos(t) * 1.3, sin(t) * 1.3, h / 5 + S)))) + e * 5.8 * min(1, r_ / 5); V.append(Vector(p) + M @ Vector((cos(t) * r, sin(t) * r * (1 - .10 * e), h + .9 * e * (h > 4))) * k)
    for q in range(len(prof) - 1):
        for i in range(n): j = (i + 1) % n; F.append((q * n + i, q * n + j, q * n + n + j, q * n + n + i)); uv.append([(S + e / n, u * .035) for e, u in ((i, q), (i + 1, q), (i + 1, q + 1), (i, q + 1))])
    clay = once('fired', lambda: fired(FIRED)); o = shape('lamp', V, F, clay, uv); [o.data.materials.append(dark(clay, k_)) for k_ in (.62, .36, .15)]; o.data.polygons.foreach_set('use_smooth', [True] * len(F))
    for i, f_ in enumerate(o.data.polygons):
        g = 6.2 - min(i % n, n - 1 - i % n) + 1.1 * noise.noise(Vector((i % n * .7, i // n * .9, S))) - max(0, 4 - i // n) * 1.3; f_.material_index = max(0, min(3, int(g / 1.6)))
    m = [v for v in V[-n:]]; shape('tallow', [v + Vector((0, 0, .02)) for v in m], [tuple(range(n))], tallow(), [[(v.x / 30, v.y / 30) for v in m]])
    P = lambda *q: Vector(p) + M @ Vector(q) * k
    pipe(path(P(3, .6, 4.3), P(7, .1, 4.7), P(11.2, 0, 6.6), P(12.8, 0, 8.0), n=5), lambda t: (.62 - .2 * t) * k, char(), 9, (.2, 10), lumps=.2)
    pipe(path(P(-7.1, 0, 5.4), P(-10.6, 0, 5.8), P(-11.4, 0, 3.6), P(-9.6, 0, 1.9), P(-6.3, 0, 1.9), n=5), lambda t: .85 * k, clay, 10, (.25, 60), lumps=.08)      # a loop for the finger
    return P(12.9, 0, 9.3)
@piece('ClayLamp')
def f(): lit('ClayLamp', clay_lamp((0, 0, 0)))
@piece('HangLamp')
def f(): # a cross of two hewn arms on four cords from a ring of rope over a peg, a clay lamp on each arm
    z = -40.; hewn((-37, 0, z), (37, 0, z), 7.4, 5.4, (0, 0, 1), 'Beam', wave=.3); hewn((0, -37, z + 1.2), (0, 37, z + 1.2), 7.2, 5.2, (0, 0, 1), 'Beam', wave=.3)
    turned((0, 0, -7), [(1.7, 0), (2.3, .6), (2.1, 3), (1.7, 7.2)], oak(), n=14); knot = Vector((0, 0, -9.5)); lash((0, 0, -4), 2.6, (0, 0, 1), 3, .5)
    pipe([knot + Vector((cos(a) * 2.0, sin(a) * 2.0, 1.2 * sin(a * 2))) for a in [i * pi / 8 for i in range(33)]], .8, rope_(), 8, (1, 14)); P = []
    for i in range(4):
        a = i * pi / 2; u = Vector((cos(a), sin(a), 0)); top = z + (1.2 if i % 2 else 0) + 2.6; e = u * 19 + Vector((0, 0, top - 1)); pipe(path(Vector((0, 0, -3)) + u * 2.6, knot + u * 2.4, knot.lerp(e, .5) + Vector((0, 0, -.6)), e, n=6), .62, rope_(), 8, (1, 12)); lash(u * 19 + Vector((0, 0, top - 2.6)), 4.3, u, 2, .55)
        P.append(clay_lamp(u * 29.5 + Vector((0, 0, top - .1)), a, .82))
    lit('HangLamp', *P)
@piece('FluePipe')
def f(): flue(0, 0, 0, 100, l=25., foot=False, lip=False)
COLLAR = [(14.4, 10.6), (15.0, 11.9), (16.4, 12.5), (18.0, 12.0), (19.6, 10.4), (21.6, 8.0), (24.2, 5.8), (27.4, 3.9), (30.6, 2.0), (33.4, -.6), (35.4, -4.2), (36.5, -9), (36.8, -15), (36.4, -22), (35.4, -30)]      # from the pipe outward and down
def pressed(): # clay worked round a pipe by hand: how deep the fingers went, and its picture: turns along X, from the pipe (top) to the lower edge along Y
    from scipy.ndimage import gaussian_filter as soft, map_coordinates as at_; from PIL import Image; W, H, r = 2048, 1024, np.random.default_rng(9)
    P = np.array(COLLAR, 'f'); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; full = d[-1]; s_ = (np.arange(H) + .5) / H * full; R = np.interp(s_, d, P[:, 0]); turn = np.arange(W) / W * 2 * pi; T, S = np.meshgrid(turn, s_); round_ = R[:, None]      # centimetres down from the mouth, and out from the middle
    X, Y = np.cos(T) * round_, np.sin(T) * round_; Z = np.interp(s_, d, P[:, 1])[:, None] * np.ones_like(T)
    def cloud(s, n=160, size=90.): v = np.random.default_rng(int(s * 100)).standard_normal((n, n, 48)).astype('f'); v = soft(v, s, mode='wrap'); v = (v - v.mean()) / v.std(); return at_(v, [(q / size * n) for q in (X, Y, Z)], order=1, mode='grid-wrap')      # a cloud in space has no seam round the pipe
    G = np.zeros((H, W), 'f')      # the fingers: hands of four, drawn down and outward, each pushing a rim before it
    for row, (s0, long) in enumerate(((8.2, 4.4), (16.5, 5.), (26, 5.4), (36, 5.4), (46, 5.))):
        here = float(np.interp(s0, s_, R)); hands = max(5, round(2 * pi * here / 14.5))
        for h in range(hands):
            if r.random() < .42: continue
            size, only = r.uniform(.6, 1.35), r.integers(1, 5)
            a0, lean, by = (h + r.uniform(-.2, .2) + row * .5) / hands * 2 * pi, r.uniform(-.9, .9), s0 + r.uniform(-4.5, 4.5)
            for f in range(only):
                off = (f - 1.5) * 2.25; u = ((T - a0 + pi) % (2 * pi) - pi) * round_ - off; v = S - by - (1.0 if f in (1, 2) else 0) + .0; q = u - lean * v; deep = r.uniform(.4, 1.25) * (.8 if f == 3 else 1)
                G += -1.0 * deep * np.exp(-(q / .95) ** 4 * .7) * np.exp(-np.abs(v / (long * size * .55)) ** 3) + .42 * deep * np.exp(-((v - long * size * .62) / .9) ** 2) * np.exp(-(q / 1.2) ** 2) + .22 * np.exp(-((np.abs(q) - 1.25) / .35) ** 2) * np.exp(-np.abs(v / (long * size * .5)) ** 3)
    G = np.clip(G, -1.45, .9) * np.clip((S - 2.2) / 2.5, 0, 1); lumps = .42 * cloud(9.) + .18 * cloud(3.); deepness = .70 * G + lumps * np.clip(S / 8, 0, 1)
    made = SRC / 'made'; made.mkdir(exist_ok=True); cloudy = cloud(5.); fine = soft(r.standard_normal((H, W)).astype('f'), (2.4, 1.1), mode=('nearest', 'wrap')); fine /= fine.std(); grit = np.clip(cloud(.62) - 2.0, 0, 1); web = cloud(4.2); hair = np.clip(1 - np.abs(web + .5 * cloud(1.6)) / .035, 0, 1) * np.clip(cloud(6.) - .5, 0, 1) * .7; draw = soft(r.standard_normal((H, W)).astype('f'), (40, 1.6), mode=('nearest', 'wrap')); draw /= draw.std()
    tone = np.clip(.5 + .24 * cloudy + .03 * G, 0, 1)[..., None]; c = np.array([.35, .27, .195], 'f') * (1 - tone) + np.array([.53, .43, .325], 'f') * tone; c = c * (1 + .035 * fine + .045 * draw)[..., None] * (1 - .62 * hair - .03 * np.clip(-G, 0, 1))[..., None] + grit[..., None] * .10
    soot = np.clip((9.5 - S + 3.2 * cloudy + 1.4 * draw) / 8., 0, 1) ** 1.2; streak = np.clip(.8 * cloud(3.1) + .6 * draw - .55, 0, 1) * np.clip((30 - S) / 20, 0, 1) * .5; dark_ = np.clip(soot + streak * (1 - soot), 0, .94)[..., None]; c = c * (1 - dark_) + np.array([.055, .052, .05], 'f') * dark_
    low = np.clip((S - 36 + 3 * cloudy) / 12, 0, 1)[..., None]; c = c * (1 - .28 * low * np.array([1., .9, 1.05], 'f'))      # damp at the foot
    h = 1.0 * G + .022 * fine + .03 * draw + .16 * grit * 2 - .35 * hair; step = np.array([full / H, 1.]); gy = np.gradient(h, axis=0) / (full / H); gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 / (2 * pi * round_ / W); N = np.dstack([-gx * .8, gy * .8, np.ones_like(h)]); N /= np.linalg.norm(N, axis=2, keepdims=True); A = np.dstack([np.clip(1 + .14 * np.minimum(G, 0) - .5 * hair, 0, 1), np.clip(.86 + .05 * soot + .04 * fine - .10 * low[..., 0], 0, 1), h * 0])
    for k, v in zip(('c', 'n', 'arm'), (c, N * .5 + .5, A)): Image.fromarray((np.clip(v, 0, 1) * 255).astype('uint8')).save(made / f'pressed_{k}.jpg', quality=93)
    return deepness, d, surface('PressedClay', *(picture(made / f'pressed_{k}.jpg', data=k != 'c') for k in ('c', 'n', 'arm')))
@piece('FlueCollar')
def f(): # clay laid round the pipe on the roof, deep enough for a steep one: pressed on by hand, finger by finger, black where the smoke comes past
    deep, d, clay = pressed(); full = d[-1]; n, m = 128, 46; V, F, uv = [], [], []; P = [Vector((r_, h)) for r_, h in COLLAR]
    def on(s): k = max(0, min(len(P) - 2, int(np.searchsorted(d, s) - 1))); t = (s - d[k]) / (d[k + 1] - d[k]); a, b, c, e = P[max(0, k - 1)], P[k], P[k + 1], P[min(len(P) - 1, k + 2)]; return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3)
    for q in range(m + 1):
        s = full * q / m; p, a, b = on(s), on(max(0, s - .4)), on(min(full, s + .4)); out = Vector((-(b - a).y, (b - a).x)).normalized(); out = out if out.y > 0 or out.x > 0 else -out
        for i in range(n): g = float(deep[min(1023, int(s / full * 1024)), int(i / n * 2048) % 2048]); t = 2 * pi * i / n; w = p + out * g; V.append(Vector((cos(t) * w.x, sin(t) * w.x, w.y)))
    for q in range(m):
        for i in range(n): j = (i + 1) % n; F.append((q * n + i, q * n + n + i, q * n + n + j, q * n + j)); uv.append([(i / n, 1 - q / m), (i / n, 1 - (q + 1) / m), ((i + 1) / n, 1 - (q + 1) / m), ((i + 1) / n, 1 - q / m)])
    o = shape('collar', V, F, clay, uv); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
@piece('FlueCap')
def f(): # the last pipe, a hat of clay on three feet over its mouth
    flue(0, 0, 0, 50, l=25., foot=False); clay = once('fired', None)
    for i in range(3): a = i * 2 * pi / 3 + .4; pipe([(cos(a) * 14.2, sin(a) * 14.2, 48), (cos(a) * 15.2, sin(a) * 15.2, 63)], lambda t: 2.0 + .3 * t, clay, 10, (.3, 60), lumps=.08)
    o = turned((0, 0, 61), [(19.6, 0), (20.6, .5), (20.9, 1.7), (15, 6.4), (8, 10.4), (3.4, 12.6), (3.2, 14.4), (3.6, 16), (2.6, 17.4), (.3, 18)], clay, n=32); turned((0, 0, 60.4), [(.3, 7), (12, 3.4), (19.6, .4)][::-1], once('inpipe', None), n=32)
    print('WW mouth of FlueCap: 0 0 57', flush=True)

if __name__ == '__main__': run(('FlueCollar',))
