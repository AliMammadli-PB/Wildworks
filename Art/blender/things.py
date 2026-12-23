"""Things of the island that are carried or found: a hide, a fur coat, the paper map, notes that were left.
  blender -b -P Art/blender/things.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
Our own shapes; surfaces drawn here or CC0 photographs. X forward, Y left, Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from places import *
from island import cloud, big, save, MADE, photo, ramp, keep
pieces.clear()

# ---- fur
def strokes(n, count, long, colours, seed, wide=1, lean=.22): # hair by hair, from the roots of one to the tips of the next; repeats at its edges
    r = np.random.default_rng(seed); im = Image.new('RGB', (n * 2, n * 2), tuple(colours[0])); from PIL import ImageDraw; d = ImageDraw.Draw(im); tone = cloud(256, 1.3, (1, 1), seed); h = Image.new('L', (n * 2, n * 2), 90); dh = ImageDraw.Draw(h); C = np.array(colours, 'f')
    for i in range(count):
        x, y = r.integers(0, n), i * n // count; a = r.normal(0, lean) + 1.1 * (tone[int(y * 255 / n), int(x * 255 / n)] - .5); L = long * r.uniform(.6, 1.3); k = r.uniform(0, len(C) - 1.001) * .55 + tone[(int(y * 255 / n) + 90) % 256, int(x * 255 / n)] * (len(C) - 1) * .45; j = int(k); c = C[j] + (C[j + 1] - C[j]) * (k - j); q = r.uniform(.72, 1.15); e = int(90 + 150 * r.random())
        for ox in (0, n):
            for oy in (0, n):
                X, Y = x + ox, y + oy; m = (X + math.sin(a) * L * .55, Y + math.cos(a) * L * .55); t = (X + math.sin(a * 1.5) * L, Y + math.cos(a * 1.5) * L); d.line([(X, Y), m], fill=tuple(int(v * q * .72) for v in c), width=wide + 1); d.line([m, t], fill=tuple(min(255, int(v * q * 1.12)) for v in c), width=wide); dh.line([(X, Y), m, t], fill=e, width=wide)
    c = np.asarray(im, 'f')[n // 2:n // 2 + n, n // 2:n // 2 + n] / 255; z = np.asarray(h, 'f')[n // 2:n // 2 + n, n // 2:n // 2 + n] / 255; gx, gy = np.roll(z, 1, 1) - np.roll(z, -1, 1), np.roll(z, -1, 0) - np.roll(z, 1, 0); v = np.stack([gx * 1.1, gy * 1.1, np.ones_like(z)], -1); v /= np.linalg.norm(v, axis=-1, keepdims=True); return c, v * .5 + .5
def fur(name, colours, seed, hair=False): m = once(name, lambda: _fur(name, colours, seed)); return m if not hair else once(name + 'Hair', lambda: surface(name + 'Hair', picture(MADE / f'{name}_c.jpg'), None, None, k=.88))
def _fur(name, colours, seed): c, n = strokes(1024, 26000, 62, colours, seed); return surface(name, picture(save(c, name + '_c.jpg')), picture(save(n, name + '_n.jpg'), data=True), None, k=.88)
def deer(hair=False): return fur('DeerFur', [(58, 38, 24), (104, 70, 43), (146, 104, 66), (176, 138, 96)], 4, hair)
def pale_fur(hair=False): return fur('PaleFur', [(112, 98, 82), (164, 148, 126), (204, 192, 170), (226, 218, 202)], 9, hair)
def suede(gain=(1.0, .93, .84)): return once(f'suede{gain[0]}', lambda: ph('brown_leather', gain, .55))
def hairs(spots, mat, long, wide=.5, lie=.8): # single locks over a surface; spots: (place, normal, way the hair runs); they take their colour from the fur's picture
    V, F, uv = [], [], []
    for p, n, w in spots:
        w = (w + n * rnd(.15, lie) + Vector((rnd(-.35, .35), rnd(-.35, .35), rnd(-.1, .2)))).normalized(); s = w.cross(n); s = (s.normalized() if s.length > .01 else Vector((1, 0, 0))) * wide * rnd(.6, 1.2); L = long * rnd(.6, 1.25); i = len(V); m = p + w * L * .55 + n * .12 * L; V += [p - s, p + s, m + s * .7, m - s * .7, p + w * L]; a, b = random.random(), random.random(); q = [(a, b), (a + .012, b), (a + .012, b - .03), (a, b - .03), (a + .006, b - .06)]
        for f in ((0, 1, 2, 3), (3, 2, 4)): F.append(tuple(i + k for k in f)); uv.append([q[k] for k in f])
    G = []
    for i in range(0, len(V), 5): g = (V[i + 1] - V[i]).cross(V[i + 2] - V[i]).normalized() * .012; G += [q - g for q in V[i:i + 5]]; V[i:i + 5] = [q + g for q in V[i:i + 5]]
    k = len(V); F += [tuple(i + k for i in f)[::-1] for f in F]; uv += [w[::-1] for w in uv]; V += G   # both sides, and they shade as the fur they stand on does
    o = shape('hairs', V, F, mat, uv); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); N = [tuple(n) for _, n, _ in spots for _ in range(5)] * 2; o.data.normals_split_custom_set_from_vertices(N); return o
def cloth(line, y0, y1, thick, out, inn, ny=26, edge=0., tile=60., ripple=.5, seed=0.): # a sheet that follows a line in X, Z; its left side is outside. Gives points on the outside for hair
    line = [Vector((x, 0, z)) for x, z in line]; n = len(line); V, F, uv = [], [], []; at = [0]
    [at.append(at[-1] + (b - a).length) for a, b in zip(line, line[1:])]; N = []
    for i in range(n): d = (line[min(i + 1, n - 1)] - line[max(i - 1, 0)]).normalized(); N.append(Vector((-d.z, 0, d.x)))
    for g in (0, 1):
        for i in range(n):
            for j in range(ny + 1):
                t = j / ny; s = min(1, 5 * min(t, 1 - t), 5 * min(i, n - 1 - i) / n * 2); e = edge * noise.noise(Vector((at[i] / 9, (0 if t < .5 else 7), seed))) * (1 if t in (0, 1) else abs(2 * t - 1) ** 3) * (-1 if t < .5 else 1); y = y0 + (y1 - y0) * t + e
                V.append(line[i] + Vector((0, y, 0)) + N[i] * ((thick * (.35 + .65 * s ** .5) if g else 0) + ripple * noise.noise(Vector((at[i] / 11, y / 11, seed + 3)))))
    M = n * (ny + 1); I = lambda g, i, j: g * M + i * (ny + 1) + j
    for i in range(n - 1):
        for j in range(ny):
            for g in (0, 1): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; q = q[::-1] if g else q; F.append(tuple(I(g, *k) for k in q)); uv.append([(k[1] / ny * (y1 - y0) / tile, at[k[0]] / tile) for k in q])
    rim = [(i, 0) for i in range(n)] + [(n - 1, j) for j in range(1, ny + 1)] + [(i, ny) for i in range(n - 2, -1, -1)] + [(0, j) for j in range(ny - 1, 0, -1)]
    for a, b in zip(rim, rim[1:] + rim[:1]): F.append((I(1, *a), I(1, *b), I(0, *b), I(0, *a))[::-1]); uv.append([(a[0] * .1, 0), (a[0] * .1 + .05, 0), (a[0] * .1 + .05, .03), (a[0] * .1, .03)])
    o = shape('cloth', V, F, out, uv); o.data.materials.append(inn); k = (n - 1) * ny * 2; o.data.polygons.foreach_set('material_index', [1 if i < k and i % 2 == 0 else 0 for i in range(len(F))]); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); 
    def on(i, j): a, b = min(int(i), n - 2), min(int(j), ny - 1); u, v = i - a, j - b; return V[I(1, a, b)].lerp(V[I(1, a + 1, b)], u).lerp(V[I(1, a, b + 1)].lerp(V[I(1, a + 1, b + 1)], u), v), N[a].lerp(N[a + 1], u).normalized(), (line[a + 1] - line[a]).normalized()
    return o, on
def turnin(x, z, r, side, n=7): return [(x + side * r * sin(a), z + r - r * cos(a)) for a in [pi * i / n for i in range(n + 1)]]   # half a turn upwards
@piece('Hide')
def f(): # a deer's skin folded in four, hair outside, its edges uneven; a cord round it
    L, r = 21, 2.3; line = [(-L + i * 4.2, 1 + .3 * sin(i)) for i in range(11)] + [(x, z + 1) for x, z in turnin(L, 0, r, 1)][1:] + [(L - i * 4.2, 1 + 2 * r - .5 * sin(i * .7)) for i in range(1, 10)] + [(x, z + 1 + 2 * r) for x, z in turnin(-L + 4, 0, r, -1)][1:] + [(-L + 4 + i * 4.1, 1 + 4 * r + .5 * sin(i * .8)) for i in range(1, 10)]
    o, at = cloth(line[:19], -17, 17, 1.7, suede((1.5, 1.32, 1.1)), deer(), edge=3.4, seed=1.)   # below: its hair looks down and out
    top = [(-L + 1.5 + i * 3.9, 6.6 + 1.1 * sin(i * .55 + .4)) for i in range(11)] + [(x, z) for x, z in [(L + 2.2, 6.2), (L + 3.4, 4.4), (L + 2.8, 2.6)]]; top = top[::-1]; o, at = cloth(top[::-1], -16.4, 16.2, 2.2, deer(), suede((1.5, 1.32, 1.1)), edge=3.2, seed=8.); spots = []
    for _ in range(3800): i, j = rnd(0, len(top) - 1), rnd(0, 26); p, n, w = at(i, j); spots.append((p + Vector((rnd(-2, 2), rnd(-.7, .7), 0)) - n * .25, n, Vector((-.35, .9 if j > 13 else -.9, 0))))
    for _ in range(1500): i = rnd(0, len(top) - 1); j = random.choice((0, 26)); p, n, w = at(i, j); spots.append((p - n * rnd(.2, 1.8), (n + Vector((0, 1 if j else -1, 0))).normalized(), Vector((0, 1 if j else -1, -.35))))
    hairs(spots, deer(True), 2.6, .17, .5)
    for x in (-8, 9): pipe(path((x, -17.4, 3.4), (x + .4, -15.6, 8.4), (x, 0, 10.6), (x - .3, 15.4, 8.6), (x, 17.2, 3.4), (x, 14, .4), (x, 0, .3), (x, -14, .4), (x, -17.4, 3.4), n=5), .45, rope_(), 6, (1, 6))
def lying(outline, thick, cell=1.6, seed=0.): # a soft body lying on the ground, from its outline seen from above: X, Y in cm. Gives (o, height at x, y)
    from PIL import ImageDraw
    import cv2
    k = 4; P = np.array(outline, 'f'); lo = P.min(0) - 6; size = ((P.max(0) - lo + 6) * k).astype(int); im = Image.new('L', tuple(size)); ImageDraw.Draw(im).polygon([tuple((p - lo) * k) for p in P], fill=255); d = cv2.distanceTransform((np.asarray(im) > 0).astype('u1'), cv2.DIST_L2, 5) / k
    def z(x, y): i, j = int((x - lo[0]) * k), int((y - lo[1]) * k); e = d[j, i] if 0 <= j < d.shape[0] and 0 <= i < d.shape[1] else 0; t = min(1, e / 7.); return thick * math.sqrt(max(0, 1 - (1 - t) ** 2)) * (1 + .30 * noise.noise(Vector((x / 13, y / 9, seed))) + .12 * noise.noise(Vector((x / 4, y / 7, seed + 4)))), e
    from mathutils.geometry import delaunay_2d_cdt
    pts, n = [], len(outline)
    for a, b in zip(outline, outline[1:] + outline[:1]): m = max(1, round(math.dist(a, b) / cell)); pts += [(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m) for i in range(m)]
    edge = len(pts); x = lo[0]
    row = 0
    while x < P[:, 0].max():
        y = lo[1] + (row % 2) * cell / 2
        while y < P[:, 1].max(): z(x, y)[1] > cell * .55 and pts.append((x, y)); y += cell
        x += cell * .87; row += 1
    v, _, tri, *_ = delaunay_2d_cdt([Vector(p) for p in pts], [(i, (i + 1) % edge) for i in range(edge)], [], 1, 1e-4); m = len(v); V = [Vector((p.x, p.y, z(p.x, p.y)[0] + .7)) for p in v] + [Vector((p.x, p.y, 0)) for p in v[:edge]]; F = [tuple(t) for t in tri]; F = [f if (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]]).z > 0 else f[::-1] for f in F] + [(i, m + i, m + (i + 1) % edge, (i + 1) % edge) for i in range(edge)]
    return V, F, lambda x, y: z(x, y)[0] + .7
@piece('Coat')
def f(): # a long coat of hide with the wool inside, laid out on its back; its collar to +X
    side = [(46, 9), (45, 20), (30, 27), (8, 24), (-20, 27), (-52, 34)]; out_ = side + [(-55, 12), (-54, 0)]; full = [(47, 0)] + out_ + [(x, -y) for x, y in side[::-1]] + [(46, -9)][:0]
    V, F, h = lying(full, 6.5, 2.0, 2.); body = suede((1.35, 1.10, .86)); o = shape('body', V, F, body, [[(V[k].x / 55, V[k].y / 55) for k in f_] for f_ in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); sharp(o, 1.2)
    fringe_ = []
    for s in (-1, 1):
        a = [(42, 18), (30, 28), (22, 25), (-6, 47), (-12, 54), (-5, 62), (4, 58), (34, 34), (46, 23)]; a = [(x, y * s) for x, y in a]; a = a if s > 0 else a[::-1]; V, F, hs = lying(a, 5.6, 1.8, 6. + s); V = [v + Vector((0, 0, 1.2 * min(1, max(0, (40 - abs(v.y)) / 12)))) for v in V]; o = shape('sleeve', V, F, body, [[(V[k].y / 55, V[k].x / 55) for k in f_] for f_ in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); sharp(o, 1.2)
        fringe_.append(([(-10.5, 47 * s, 3.4), (-14, 53.5 * s, 3.2), (-6.5, 61 * s, 3.2), (-.5, 60 * s, 3.4)], 3.1))
    top = lambda x, y, e=.6: (x, y, h(x, y) + e)
    fringe_ += [([top(27, 4.5, 1), top(34, 9, 1.4), (42, 14, 7.6), (48.5, 9.5, 5.6), (50, 0, 4.8), (48.5, -9.5, 5.6), (42, -14, 7.6), top(34, -9, 1.4), top(27, -4.5, 1)], 4.6), ([(-53, 34, 2.6), (-55, 20, 5), (-55, 0, 5.6), (-55, -20, 5), (-53, -34, 2.6)], 3.2), ([top(x, 3 + .8 * sin(x / 8), 0) for x in range(32, -56, -8)], 2.3)]
    for q, r in fringe_:
        q = path(*q, n=5); pipe(q, lambda t, r=r: r * (.72 + .28 * sin(pi * min(1, max(0, t * 1.0))) ** .4), pale_fur(), 12, (1, 40), lumps=.14); spots = []
        for _ in range(int(sum((Vector(b) - Vector(a)).length for a, b in zip(q, q[1:])) * r * 9)): i = random.randrange(len(q) - 1); p = q[i].lerp(q[i + 1], random.random()); w = (q[i + 1] - q[i]).normalized(); u = w.orthogonal().normalized(); v = w.cross(u); a = rnd(0, 6.28); n = u * cos(a) + v * sin(a); spots.append((p + n * r * .84, n, (n * .5 + w * rnd(-.8, .8) + Vector((0, 0, -.15))).normalized()))
        hairs([s for s in spots if s[0].z > .4], pale_fur(True), 3.0, .17, .9)
    for x in (22, 6, -10, -26): # toggles of antler in loops of cord
        z = h(x, 0) + 2.6; pipe([(x - 1, -6.8, z - 1.2), (x, -2.4, z + .4), (x + .6, 2.4, z + .4)], .62, once('antler', lambda: flat('Antler', (.42, .33, .22), .55)), 8, (.1, 30)); pipe(path((x, 8, z - 1.4), (x + 1.1, 2, z + 1), (x, -4, z + 1.2), (x - 1.1, 2, z + 1), (x, 8, z - 1.4), n=5), .26, rope_(), 5, (1, 5))
    for s in (-1, 1): # seams: a stitched welt at the shoulder and down the side
        pipe([(x, y * s, h(x, y * s) + .15) for x, y in ((40, 21), (30, 21.5), (20, 21), (0, 19), (-25, 21), (-50, 26))], .35, body, 6, (.1, 55)); n = len(parts); o = box((-20, 13 * s, h(-20, 13 * s) + .2), (13, 12, .9), body, (0, 0, .06 * s), 55); soften(o, .4)

# ---- paper
def paper(name, w, h, creases=((), ()), stains=6, seed=3, lines=None, size=1024): # w across, h up, cm; creases as parts of 1
    def make():
        W, H = size, int(size * h / w); r = np.random.default_rng(seed); f = np.asarray(Image.fromarray(cloud(512, 1.5, (1, 1), seed)).resize((W, H), Image.BICUBIC)); g = np.asarray(Image.fromarray(cloud(512, .5, (1, 1), seed + 1)).resize((W, H), Image.BICUBIC)); y, x = np.mgrid[0:H, 0:W]; x, y = x / W, 1 - y / H
        a = np.array([.80, .72, .56], 'f') * (.90 + .12 * f + .07 * (g - .5))[..., None]; e = np.minimum(np.minimum(x, 1 - x) * w, np.minimum(y, 1 - y) * h); a *= (1 - .28 * np.exp(-e / 1.1) * (.5 + f))[..., None]; z = np.zeros((H, W), 'f')
        for ax, q, k in ((x, creases[0], w), (y, creases[1], h)):
            for c in q: d = np.abs(ax - c) * k + .06 * (g - .5); a = a * (1 - .20 * np.exp(-(d / .55) ** 2))[..., None] + .20 * np.exp(-(d / .09) ** 2)[..., None] * (g > .35)[..., None]
        for _ in range(stains): cx, cy, R0 = r.random(), r.random(), r.uniform(.03, .11); d = np.hypot(x - cx, (y - cy) * h / w) + .02 * (f - .5); a *= (1 - .10 * (d < R0) - .12 * np.exp(-((d - R0) / .004) ** 2))[..., None]
        if lines: # a hand that wrote in a hurry; nobody can read it
            im = Image.new('L', (W, H), 0); from PIL import ImageDraw; dr = ImageDraw.Draw(im); X, Y = W * .09, H * .10
            while Y < H * .82:
                X, stop = W * .09, W * r.uniform(.72, .92)
                while X < stop:
                    word = r.uniform(.05, .13) * W; q = [(X + t * word, Y + H * .012 * math.sin(t * word / W * 210 + r.uniform(0, 1)) * r.uniform(.5, 1.5) - (H * .02 if r.random() < .09 else 0)) for t in np.linspace(0, 1, 16)]; dr.line(q, fill=215, width=max(1, size // 380)); X += word + W * .024
                Y += H * lines
            a = a * (1 - np.asarray(im, 'f')[..., None] / 255 * np.array([.78, .74, .60], 'f'))
        return surface(name, picture(save(a, name + '_c.jpg', 95)), None, None, k=.92)
    return once(name, make)
def sheet_(at, nu, nv, front, back, t=.06): # at(u, v): the paper; u to the right and v up as one reads it
    P = [at(i / nu, j / nv) for i in range(nu + 1) for j in range(nv + 1)]; I = lambda i, j: i * (nv + 1) + j; N = [Vector() for _ in P]; q = [(I(i, j), I(i + 1, j), I(i + 1, j + 1), I(i, j + 1)) for i in range(nu) for j in range(nv)]; uv = [[(k // (nv + 1) / nu, k % (nv + 1) / nv) for k in f_] for f_ in q]
    for f_ in q:
        n = (P[f_[1]] - P[f_[0]]).cross(P[f_[3]] - P[f_[0]])
        for k in f_: N[k] += n
    for m, s, mat in ((0, 1, front), (1, -1, back)): o = shape('paper', [p + n.normalized() * (t / 2) * s for p, n in zip(P, N)], q if s > 0 else [f_[::-1] for f_ in q], mat, uv if s > 0 else [w[::-1] for w in uv]); o.data.polygons.foreach_set('use_smooth', [True] * len(q)); sharp(o, .5)
def tent(x, where, up): return sum(s * max(0, 1 - abs(x - c) / .165) for c, s in zip(where, up))
@piece('PaperMap')
def f(): # 60 by 45 cm, folded in three both ways and opened again. Its face looks up, its top edge to +X
    W, H = 60, 45; k = (1 / 3, 2 / 3)
    def at(u, v): e = min(u, 1 - u) * W; g = min(v, 1 - v) * H; c = 1.5 * max(0, 1 - e / 7) ** 2 * (1 if v > .5 else .6) + 1.2 * max(0, 1 - g / 6) ** 2 * (1 if u < .5 else .5) + 2.2 * max(0, 1 - math.hypot((1 - u) * W, (1 - v) * H) / 14) ** 2; return Vector(((v - .5) * H, (.5 - u) * W, .25 + .85 * abs(tent(u, k, (1, .35))) + .55 * abs(tent(v, k, (.4, 1))) + c + .12 * noise.noise(Vector((u * 5, v * 4, 1)))))
    sheet_(at, 36, 27, paper('MapFace', W, H, (k, k), 7, 3, None, 2048), paper('MapBack', W, H, (k, k), 9, 8))
def folded(at_, turn, gap=1.7, mat='NotePaper'): # a sheet of 15 by 20 folded once; the upper half springs open
    n = len(parts); m = paper(mat, 15, 20, ((), (.5,)), 3, 12, .062); b = paper('NoteBack', 15, 20, ((), (.5,)), 3, 14)
    def at(u, v):
        s = (v - .5) * 20; a = abs(s); y = (.5 - u) * 15; w = .10 * noise.noise(Vector((u * 3, v * 3, turn)))
        return Vector((a - 5, y, .08 + w + (.05 * a if s < 0 else gap * (1 - math.exp(-a / 1.3)) + .05 * a + .9 * max(0, a / 10 - .6) ** 2)))
    sheet_(lambda u, v: at(1 - u, v), 10, 24, m, b); moved(n, T(*at_, turn))
@piece('Note')
def f(): # held down by a stone
    folded((0, 0, .1), .35, 1.1); o = middle(one('namaqualand_boulder_04', 900), (.5, .5, 0)); k = 8.6 / (max(o.dimensions) * 100); put(o, (-.6, .8, 1.0), (.12, .05, 1.1), k)
@piece('NoteOrange')
def f(): # rolled up, tied with a strip of the orange canopy
    m, b = paper('NotePaper', 15, 20, ((), (.5,)), 3, 12, .062), paper('NoteBack', 15, 20, ((), (.5,)), 3, 14)
    def at(u, v): a = v * 2 * pi * 2.6; r = 1.15 + .13 * v * 2.6; return Vector((r * cos(a), (u - .5) * 15 + .4 * v, r * sin(a) + 1.62))
    sheet_(at, 6, 70, b, m, .05)
    c = once('orange', lambda: ph('rough_linen', (1.55, .52, .10))); q = [Vector((1.72 * cos(a) * (1 + .03 * sin(3 * a)), 0, 1.62 + 1.7 * sin(a))) for a in [2 * pi * i / 28 for i in range(29)]]
    def ribbon(line, w, up): # flat cloth along a line
        V, F, uv = [], [], []; line = [Vector(p) for p in line]; d = 0
        for i, p in enumerate(line): d += (p - line[i - 1]).length if i else 0; s = Vector((up(i, p))).normalized() * w / 2 * (1 + .18 * noise.noise(p * .7)); V += [p - s, p + s]; uv.append(d)
        G = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(line) - 1)]; W_ = [[(0, uv[i] / 30), (.08, uv[i] / 30), (.08, uv[i + 1] / 30), (0, uv[i + 1] / 30)] for i in range(len(line) - 1)]; o = shape('ribbon', V, G, c, W_); o.data.polygons.foreach_set('use_smooth', [True] * len(G)); m_ = o.modifiers.new('s', 'SOLIDIFY'); m_.thickness = .0012; m_.offset = 0; bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.modifier_apply(modifier='s')
    ribbon(q, 1.7, lambda i, p: (0, 1, .06 * sin(i))); turned((0, -.75, 3.35), [(.3, 0), (.75, .3), (.75, 1.2), (.3, 1.5)], c, (0, 1, 0), 9)
    ribbon(path((.2, .3, 3.5), (2.2, 1.6, 3.6), (4.6, 2.0, 1.3), (7.4, 3.2, .35), (9.6, 3.0, .5), n=6), 1.5, lambda i, p: (-.25, 1, .28 * sin(i * .5))); ribbon(path((-.2, -.2, 3.5), (-2.4, -1.3, 3.4), (-4.4, -1.4, 1.2), (-6.6, -2.8, .3), (-8.0, -2.4, .4), n=6), 1.5, lambda i, p: (.3, 1, .28 * sin(i * .6)))
# ---- the receiver of the film, for the hand
@piece('Receiver')
def f(): # stands upright, its face to +X, 7.4 wide, 12 high; what the scale was is the screen
    with bpy.data.libraries.load(str(ROOT / 'Art/film/Receiver.blend')) as (a, b): b.objects = [n for n in a.objects if n.split('_')[-1] in ('Body', 'Knob')]
    for o in b.objects:
        sc.collection.objects.link(o); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix(); parts.append(o)
        for m in o.data.materials: m.name = m.name.split('.')[0]
        i = next((i for i, m in enumerate(o.data.materials) if m.name.endswith('Scale')), None)
        if i is None: continue
        t = once('screen', lambda: flat('x', (1, 1, 1))); t.name = 'GX_ReceiverScreen'; n = t.node_tree; q = n.nodes['Principled BSDF']; im = n.nodes.new('ShaderNodeTexImage'); im.image = picture(receiver_face()); [n.links.new(im.outputs['Color'], q.inputs[k]) for k in ('Base Color', 'Emission Color')]; q.inputs['Emission Strength'].default_value = 1.; q.inputs['Roughness'].default_value = .25; o.data.materials[i] = t
def receiver_face(): # what it shows until the game draws its own: a line of sound on old green glass
    from PIL import ImageDraw, ImageFilter
    W, H = 1024, 512; im = Image.new('RGB', (W, H), (8, 20, 12)); d = ImageDraw.Draw(im); [d.line((x, 0, x, H), fill=(14, 38, 22), width=2) for x in range(0, W, 64)]; [d.line((0, y, W, y), fill=(14, 38, 22), width=2) for y in range(0, H, 64)]
    q = [(x, 250 + 105 * math.sin(x / 9.) * math.exp(-((x - 600) / 150) ** 2) + 34 * math.sin(x / 5.) * math.exp(-((x - 300) / 90) ** 2) + rnd(-6, 6)) for x in range(0, W, 4)]; light = Image.new('RGB', (W, H)); ImageDraw.Draw(light).line(q, fill=(120, 255, 150), width=6); [ImageDraw.Draw(light).rectangle((60 + i * 34, 440 - i * 8, 82 + i * 34, 470), fill=(110, 240, 140)) for i in range(5)]
    a = np.asarray(im, 'f') + np.asarray(light, 'f') + .8 * np.asarray(light.filter(ImageFilter.GaussianBlur(12)), 'f'); return save(a / 255, 'receiver_screen.jpg')

if __name__ == '__main__': run(('nothing',))
