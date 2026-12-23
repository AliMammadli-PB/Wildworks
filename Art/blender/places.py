"""What stands at the places the island's map names, and two boats to reach Lamp Rock.
  blender -b -P Art/blender/places.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
Our own shapes under CC0 photographs. X forward (a door, a bow), Y left, Z up, centimetres; the ground is at 0."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from power import *
from house import pitch, ridge
from island import cloud, keep, big, photo, ramp, save, MADE, solid, glass, WHITE, fence, rust
pieces.clear()
def moved(n, M): [o.data.transform(Matrix.Translation(M.translation * .01) @ M.to_3x3().to_4x4()) for o in parts[n:]]   # M: a turn and a way in centimetres
def T(x=0, y=0, z=0, turn=0, pitch_=0, roll=0): return Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Rotation(pitch_, 4, 'Y') @ Matrix.Rotation(roll, 4, 'X')
def drum(prof, mat, n=48, tile=600., at=(0, 0, 0), turns=None): # round about the upright, the picture at its true size. prof: (radius, height)
    R = turns or max(1, round(2 * pi * max(r for r, _ in prof) / tile)); at = Vector(at); V = [at + Vector((cos(2 * pi * i / n) * r, sin(2 * pi * i / n) * r, h)) for r, h in prof for i in range(n)]; q = [0]
    [q.append(q[-1] + math.hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(prof, prof[1:])]
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(prof) - 1) for i in range(n)]; uv = [[(i / n * R, q[k] / tile), ((i + 1) / n * R, q[k] / tile), ((i + 1) / n * R, q[k + 1] / tile), (i / n * R, q[k + 1] / tile)] for k in range(len(prof) - 1) for i in range(n)]
    o = shape('drum', V, F, mat, uv); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); sharp(o, .6); return o
def washed(name='Whitewash', color=(214, 210, 198), worn=.42): # a wall of stones under old lime
    def make():
        n = 2048; c, nm = (np.tile(photo('castle_wall_slates', k, n // 2), (2, 2, 1)) for k in ('Diffuse', 'nor_gl')); f = big(cloud(1024, 1.15, (1, 1), 21), n); g = big(cloud(1024, 1.5, (3, .5), 4), n); lum = c.mean(-1); keep = ramp(lum * .5 + f * .8 - worn, -.02, .10)[..., None]
        lime = np.array(color, 'f') / 255 * (.80 + .24 * lum[..., None]) * (1 - .22 * g[..., None]); halo = ramp(lum * .5 + f * .8 - worn, .05, .32)[..., None]; lime = lime * (.86 + .14 * halo); a = c * .8 * (1 - keep) + lime * keep; soft = nm * (1 - keep * .45) + np.array([.5, .5, 1.], 'f') * keep * .45
        return surface(name, picture(save(a, name + '_c.jpg')), picture(save(soft, name + '_n.jpg'), data=True), None, k=.9)
    return once(name, make)
def brass(): return once('brass', lambda: flat('Brass', (.50, .34, .12), .32, 1.))
def snow_(): # the snow that lies on the island
    def make():
        for k in 'c', 'n', 'arh': keep(Image.open(ROOT / f'Art/island/surfaces/snow_02_{k}.jpg').convert('RGB').resize((1024, 1024), Image.LANCZOS), MADE / f'snowcap_{k}.jpg')
        return surface('SnowCap', picture(MADE / 'snowcap_c.jpg'), picture(MADE / 'snowcap_n.jpg', data=True), picture(MADE / 'snowcap_arh.jpg', data=True))
    return once('snowcap', make)

def crust(): # clean snow, blown hard: its own even white and only the grain of the photograph
    def make():
        a = cloud(512, 1.8, seed=6)[..., None]; g_ = photo('snow_02', 'Diffuse', 512).mean(-1, keepdims=True); g_ = np.clip((g_ - g_.mean()) * .35, -.05, .05); return surface('SnowCrust', picture(save((np.array([.80, .84, .89], 'f') * (.93 + .10 * a) + g_).clip(0, 1), 'snowcrust_c.jpg')), picture(SRC / 'snow_02/snow_02_nor_gl.jpg', data=True), k=.75, bump=1.3)
    return once('crust', make)
def snowcap(hx, hy, z, seed=0., deep=15., lean=(.55, .6), cr=16.): # what the wind has left on a flat roof with round edges: packed deep on the lee side, scoured to nothing on the other, its edge broken off steeply. Gives its rim, its depth
    N, V = 320, []; nz = lambda x, y, s, k: noise.noise(Vector((x / s, y / s, seed + k)))
    def T(x, y): return max(1.2, deep * (1 + .62 * (lean[0] * x / hx + lean[1] * y / hy)) + deep * .55 * nz(x, y, 90, 1) + 2.2 * nz(x, y, 22, 2) + 1.4 * sin((x * .8 - y * .5) / 13 + 2 * nz(x, y, 60, 5)) * float(ramp(deep, 4, 14)))
    def rim(t):
        a = 2 * pi * t; k = max(abs(cos(a)) / hx, abs(sin(a)) / hy); x, y = cos(a) / k, sin(a) / k; c_ = 20.; ix, iy = max(-hx + c_, min(hx - c_, x)), max(-hy + c_, min(hy - c_, y)); d = Vector((x - ix, y - iy, 0)); d = d.normalized() if d.length > .01 else Vector((1, 0, 0)); p = Vector((ix, iy, 0)) + d * c_; h = T(p.x, p.y)
        back = 5 - 10 * float(ramp(h, 5, 17)) + 40 * float(ramp(h, 9, 1.5)) + 9 * nz(p.x, p.y, 38, 3) + 15 * max(0, nz(p.x, p.y, 17, 4) - .12) + 3 * nz(p.x, p.y, 6, 7); return p - d * back, d, back, h
    drop = lambda back: 0. if back >= cr else cr - math.sqrt(max(0, cr * cr - min(cr, cr - back) ** 2))   # how far the round edge of the roof has fallen here
    ring = [rim(i / N) for i in range(N)]
    for k_ in (0., .25, .5, .72, .88, .96, 1.):
        for p, d, back, h in ring: q = (p - d * 14) * k_; V.append(Vector((q.x, q.y, z + T(q.x, q.y))))
    for inn, f_ in ((5, .99), (.6, .93), (-1.4, .70), (.2, .42), (-1.8, .20), (.5, -.04), (10, -.06)): # the lip, the broken face, back under
        for p, d, back, h in ring:
            q = p + d * (-inn + (2.6 * nz(p.x, p.y, 7, 10 + f_ * 4) + 1.2 * nz(p.x, p.y, 3, 20 + f_ * 5)) * min(1, h / 9)); foot = z - drop(back); V.append(Vector((q.x, q.y, foot + (z + T(q.x, q.y) - foot) * f_ + (.8 * nz(p.x, p.y, 5, 30 + f_) if 0 < f_ < .95 else 0))))
    F = [(k_ * N + i, (k_ + 1) * N + i, (k_ + 1) * N + (i + 1) % N, k_ * N + (i + 1) % N) for k_ in range(len(V) // N - 1) for i in range(N)]; o = shape('snow', V, F, crust(), [[((V[k][0] + .5 * V[k][2]) / 150, (V[k][1] + .6 * V[k][2]) / 150) for k in f_] for f_ in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); sharp(o, .75); return rim, T
def skin_of(m): # the colour picture of a scan's material as numbers, and its normal map
    b = m.node_tree.nodes['Principled BSDF']; seek = lambda n, seen=0: n.image if n.type == 'TEX_IMAGE' else next((i for i in (seek(l.from_node) for q in n.inputs for l in q.links) if i), None)
    im, nm = (next((seek(l.from_node) for l in b.inputs[k].links), None) for k in ('Base Color', 'Normal')); a = np.empty(len(im.pixels), 'f'); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], -1)[::-1, :, :3]; return a, nm
def tone(o, goal, grey, name): # a scanned stone brought to the colour of its neighbours
    m = o.data.materials[0]; k = 'tone_' + name
    if k not in mats: a, nm = skin_of(m); a = a + (a.mean(-1, keepdims=True) - a) * grey; a = a * (np.array(goal, 'f') / a.reshape(-1, 3).mean(0)); mats[k] = surface('Toned' + name, picture(save(a.clip(0, 1), f'toned_{name}_c.jpg')), nm, k=.9)
    o.data.materials[0] = mats[k]; return o
def drum(at, turn, k, size=1.): # an oil drum; k: which of them. Each with its own paint, rust, dents
    o = middle(one('barrel_03', 4000), (.5, .5, .5)); s = 88 / (o.dimensions.z * 100) * size; name = f'drum{k}'
    if name not in mats:
        a, nm = skin_of(o.data.materials[0]); n = a.shape[0]; lum = a.mean(-1, keepdims=True); paint_, worn = (((.20, .30, .38), .50), ((.42, .20, .13), .72), ((.40, .36, .25), .42), ((.20, .30, .38), .85))[k]; r_ = np.asarray(Image.fromarray((rust(1024)[0].clip(0, 1) * 255).astype('u1')).resize((n, n)), 'f') / 255
        f = cloud(n, 1.25, seed=40 + k); keep_ = ramp(f + .35 * lum[..., 0] / lum.max(), worn, worn + .07)[..., None]; halo = ramp(f + .35 * lum[..., 0] / lum.max(), worn, worn + .3)[..., None]; fade = .8 + .4 * cloud(n, 1.7, seed=60 + k)[..., None]
        p = np.array(paint_, 'f') * (.55 + .8 * lum / lum.mean() * .6) * fade; p = p * halo + (p * .5 + np.array([.36, .20, .11], 'f') * .5) * (1 - halo); mats[name] = surface('Drum' + str(k), picture(save((p * keep_ + r_ * (1 - keep_)).clip(0, 1), name + '_c.jpg')), nm, picture(save(np.repeat(.88 - .34 * keep_, 3, -1), name + '_r.jpg'), data=True))
    for i in range(len(o.data.materials)): o.data.materials[i] = mats[name]
    R = o.dimensions.x / 2; r = random.Random(k * 7 + 2)
    for _ in range(3): # dents
        a, h, w, d = r.uniform(0, 6.3), r.uniform(-.28, .28) * o.dimensions.z, r.uniform(.09, .17) * R * 3.2, r.uniform(.05, .13) * R; c = Vector((cos(a) * R, sin(a) * R, h))
        for v in o.data.vertices: q = (v.co - c).length / w; v.co -= Vector((cos(a), sin(a), 0)) * d * max(0, 1 - q * q)
    put(o, at, turn, s); return o
yellow_old = lambda: rusty('YellowOld', (182, 136, 44), .52, 1024, .6)   # the paint of a railing that has stood in weather and rust

# ---- the lighthouse: 21 m, lime over stone, a red gallery and a lamp that can turn by itself
def tower_r(z): return 330 - 120 * (z / 1480) ** .8
# Inside: a floor at 14, an iron stair along the wall, 92 wide, twice round and up through a quarter of the lamp room's floor (1490).
WALL, IN, STAIR = 30., 14., 92.
def inner_r(z): return tower_r(min(max(z, 0), 1430)) - WALL
def stairs(): # for every tread: its height, where it begins and ends, the radii of its two edges. The last ten are steep, as on a ship: so the hatch need not be larger
    low, steep, top = 67, 10, 1490.; end = pi / 4 + 4 * pi; start = .95; H = [IN + (top - 260 - IN) * (k + 1) / low for k in range(low)] + [top - 260 + 26. * (k + 1) for k in range(steep)]; clear = [min(inner_r(h + 175) - 2, 168. if k >= low - 3 else 999) - STAIR for k, h in enumerate(H)]   # the wall leans in: 92 at the height of the head
    R = [min(inner_r(h) - 2, 168.) if k >= low else inner_r(h) - 2 for k, h in enumerate(H)]; g = [1. / (q + STAIR / 2) for q in clear]; up = [21. * q for q in g[low:]]; k_ = (end - start - sum(up)) / sum(g[:low]); step = [k_ * q for q in g[:low]] + up; a, out = start, []
    for h, q, c, d in zip(H, R, clear, step): out.append((h, a, a + d, c, q)); a += d
    return out
HATCH = lambda: (stairs()[-1][2] - 1.68, stairs()[-1][2])
SILLS = lambda: [((q := stairs()[k])[1] % (2 * pi), q[0] + 128) for k in (9, 27, 36, 45, 54, 63)]   # a window every few steps, breast high for who climbs
def carve(o, tools): # cuts these bodies out of it; the cut wears what the tool wears
    for t in tools:
        parts[:] = [p for p in parts if p is not t]; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        m = o.modifiers.new('cut', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = t; m.material_mode = 'TRANSFER'; bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(t)
    return o
def spiral(at, n, mat, tile=100.): # a band between two lines: at(i) gives its two points
    q = [at(i) for i in range(n + 1)]; V = [p for a in q for p in a]; F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]; l = [0.]; [l.append(l[-1] + (Vector(b[0]) - Vector(a[0])).length / tile) for a, b in zip(q, q[1:])]; w = (Vector(q[0][1]) - Vector(q[0][0])).length / tile
    return shape('band', V, F, mat, [[(l[i], 0), (l[i + 1], 0), (l[i + 1], w), (l[i], w)] for i in range(n)])
def tread(): return once('tread', lambda: ph('rusty_metal_04', (.50, .44, .40), .2))
def holes(st, limit=None): # tools for the door and the windows
    out = [box((330, 0, 128.5), (130, 106, 229), st, tile=600)]
    for a, h in SILLS(): n = len(parts); box((tower_r(h) - 12, 0, h), (90, 46, 80), st, tile=600); moved(n, T(turn=a)); out.append(parts[-1])
    return out
def climb():
    S = stairs(); m = tread(); pol = lambda r_, a, h: (cos(a) * r_, sin(a) * r_, h); n = 5
    for k, (h, a, b, ri, ro) in enumerate(S): # each tread a plate with a turned down edge
        b2 = b + (.10 if k < 67 else .03); q = [a - .012 + (b2 - a) * i / n for i in range(n + 1)]; V = [pol(r_, t, z) for z in (h, h - 3.2) for t in q for r_ in (ri, ro)]; w = 2 * (n + 1); F = []
        for i in range(n): x = 2 * i; F += [(x, x + 1, x + 3, x + 2), (w + x + 2, w + x + 3, w + x + 1, w + x), (x + 2, w + x + 2, w + x, x), (x + 1, w + x + 1, w + x + 3, x + 3)]
        F += [(1, 0, w, w + 1), (2 * n, 2 * n + 1, w + 2 * n + 1, w + 2 * n)]; solid(V, F, m, 90.)
    line = lambda side: [(k_, a) for k_, a in enumerate([q[1] for q in S] + [S[-1][2]])]
    def edge(i, inside, up): k = min(i // 2, len(S) - 1); h, a, b, ri, ro = S[k]; hp = S[k - 1][0] if k else IN; f = (i % 2) / 2 if i < 2 * len(S) else 1.; h2 = hp + (h - hp) * f; r_ = (ri - 1.2) if inside else ro + 1.; return pol(r_, a + (b - a) * f, max(IN - 6, h2 + up))
    N = 2 * len(S)
    for inside in (1, 0): # the two strings
        lo, hi = -14, 13; side = (lambda e: lambda i: (Vector(edge(i, inside, lo)) + Vector(e(i)), Vector(edge(i, inside, hi)) + Vector(e(i)))); off = lambda i: (0, 0, 0); a_ = side(off); spiral(a_, N, m) if inside else None
        back = lambda i: tuple(Vector((p.x, p.y, 0)).normalized() * (-1.2 if inside else -1.2) + p for p in a_(i)); f2 = lambda i: tuple(reversed(back(i))); spiral(f2, N, m); spiral(lambda i: (a_(i)[1], back(i)[1]), N, m); spiral(lambda i: (back(i)[0], a_(i)[0]), N, m)
    rail = [Vector(edge(i, True, 96)) for i in range(2, N + 1)]; pipe(rail, 2.1, red(), 10, (.2, 60)); pipe([Vector(edge(i, True, 52)) for i in range(2, N + 1)], 1.1, m, 6, (.2, 60))
    for i in range(2, N + 1, 2): rod(edge(i, True, 0), edge(i, True, 96), 1.1, m, 6)
    q = Vector(edge(2, True, 0)); rod((q.x, q.y, IN), (q.x, q.y, edge(2, True, 0)[2] + 100), 2.8, red(), 10); turned((q.x, q.y, edge(2, True, 0)[2] + 98), [(2.8, 0), (4.4, 3), (4.4, 6), (.4, 9)], red(), n=12)
    for k in range(4, len(S), 6): h, a, b, ri, ro = S[k]; z = h - 14; rod(pol(ro - 1, a, z), pol(inner_r(z) + 6, a, z), 2.4, m, 8); rod(pol(ri + 6, a, h - 4), pol(inner_r(h - 74) + 3, a, h - 74), 1.7, m, 8) if h > 330 else None   # held by the wall
def lamp_floor():
    a, b = HATCH(); n = 96; A = [a + (b - a) * i / 24 for i in range(25)] + [b + (a + 2 * pi - b) * i / 72 for i in range(1, 73)]; R = [0.01, 74., 168., 322.]; m = tread(); w = len(R); z0, z1 = 1478., 1490.; V = [(cos(t) * r_, sin(t) * r_, z) for z in (z0, z1) for t in A for r_ in R]; o = len(A) * w; P = lambda i, k, u: u * o + i * w + k; F = []
    for i in range(96):
        for k in range(3):
            if i < 24 and k == 1: continue
            F += [(P(i, k, 1), P(i, k + 1, 1), P(i + 1, k + 1, 1), P(i + 1, k, 1)), (P(i + 1, k, 0), P(i + 1, k + 1, 0), P(i, k + 1, 0), P(i, k, 0))]
        F.append((P(i, 3, 0), P(i + 1, 3, 0), P(i + 1, 3, 1), P(i, 3, 1)))
        if i < 24: F += [(P(i, 1, 0), P(i + 1, 1, 0), P(i + 1, 1, 1), P(i, 1, 1)), (P(i + 1, 2, 0), P(i, 2, 0), P(i, 2, 1), P(i + 1, 2, 1))]
    F += [(P(0, 1, 0), P(0, 1, 1), P(0, 2, 1), P(0, 2, 0)), (P(24, 2, 0), P(24, 2, 1), P(24, 1, 1), P(24, 1, 0))]; solid(V, F, m, 120.)
    # the lid stands open at the far end; a rail between the opening and the lamp
    c, s_ = cos(a), sin(a); n0 = len(parts); box((121, -2.4, 1490 + 43), (90, 1.2, 86), m); [box((x, -1.2, 1533), (4, 1.6, 86), m) for x in (80, 121, 162)]; [rod((x, -2.4, 1488), (x, -2.4, 1494), 2.2, iron(), 8) for x in (92, 150)]; pipe([(112, .2, 1566), (112, 5, 1566), (130, 5, 1566), (130, .2, 1566)], .8, iron(), 6, (.1, 30)); moved(n0, T(turn=a))
    q = [(cos(a + (b - .12 - a) * i / 16) * 72, sin(a + (b - .12 - a) * i / 16) * 72) for i in range(17)]; [pipe([(x, y, h) for x, y in q], 1.6 if h > 1560 else 1.1, red(), 8, (.2, 60)) for h in (1536, 1578)]; [rod((x, y, 1488), (x, y, 1578), 1.4, red(), 7) for x, y in q[::4]]
@piece('Lighthouse')
def f():
    z = [0, 40, 60, 200, 420, 700, 980, 1240, 1430]; st = washed('FootStone', (150, 146, 136), .75); wall = [(tower_r(h), h) for h in z] + [(tower_r(1430), 1477)] + [(inner_r(h), h) for h in (1477, 1430, 1240, 980, 700, 420, 200, 60, 0)]; ring = lambda q: q + q[:1]
    for body, mat in ((ring([(372, -120), (372, 30), (354, 52), (318, 58), (318, -120)]), st), (ring(wall), washed()), (ring([(tower_r(h) + 1.2, h) for h in (820, 900, 1010)] + [(tower_r(h) - 6, h) for h in (1010, 900, 820)]), washed('RedBand', (142, 52, 38), .46))): carve(drum(body, mat), holes(st))
    floor_ = once('floorstone', lambda: ph('concrete_floor_02', (.80, .77, .72))); solid([(0, 0, IN)] + [(cos(i * pi / 24) * 304, sin(i * pi / 24) * 304, IN) for i in range(48)], [(0, i + 1, (i + 1) % 48 + 1) for i in range(48)], floor_, 300.); solid([(290, -53, IN), (382, -53, IN), (382, 53, IN), (290, 53, IN)], [(0, 1, 2, 3)], st, 300.); climb(); lamp_floor()
    drum([(210, 1410), (232, 1440), (262, 1462), (268, 1470), (268, 1478)], washed()); [box((cos(a) * 280, sin(a) * 280, 1466), (76, 5, 22), red(), (0, -.3, a)) for a in [i * pi / 7 for i in range(14)]]
    for i in range(20):
        a, b = i * pi / 10, (i + 1) * pi / 10; p = lambda q, h: (cos(q) * 314, sin(q) * 314, h); rod(p(a, 1488), p(a, 1592), 2.2, red(), 7)
        for h in (1524, 1557, 1592): rod(p(a, h), p(b, h), 1.5 if h < 1590 else 2.4, red(), 6)
    drum([(176, 1488), (176, 1560), (182, 1562), (182, 1570), (170, 1572)], red(), 36, 250)
    for i in range(12):
        a, b, m = i * pi / 6, (i + 1) * pi / 6, (i + .5) * pi / 6; rod((cos(a) * 172, sin(a) * 172, 1568), (cos(a) * 172, sin(a) * 172, 1796), 3.2, red(), 6)
        q = [(cos(t) * 171, sin(t) * 171, h) for h in (1570, 1794) for t in (a, b)]
        if i != 7: shape('pane', [q[0], q[1], q[3], q[2]], [(0, 1, 2, 3)], once('pane', window_glass), [[(0, 0), (1, 0), (1, 1), (0, 1)]])
        rod(q[0][:2] + (1682,), q[1][:2] + (1682,), 1.8, red(), 6)
    drum([(176, 1790), (204, 1794), (204, 1802), (190, 1812), (165, 1862), (118, 1906), (60, 1930), (24, 1938), (24, 1952)], red(), 36, 250); drum([(0, 1789), (190, 1791)], red(), 36, 250); turned((0, 0, 1950), [(20, 0), (30, 12), (30, 24), (18, 38), (4, 44), (3, 150), (.4, 172)], bare(), n=18)
    # a door in a frame of stone, two steps (its leaf is LighthouseDoor), windows up the wall
    [box((352, s * 66, 122), (56, 26, 244), st) for s in (-1, 1)]; box((352, 0, 258), (60, 170, 30), st); [box((396 + i * 34, 0, 2 - i * 18), (48, 190 - 10 * i, 26), st) for i in range(3)]
    for a, h in SILLS():
        n = len(parts); r = tower_r(h) - 2; [box((r + 6, s * 30, h), (22, 14, 92), st) for s in (-1, 1)]; box((r + 6, 0, h + 50), (22, 80, 16), st); box((r + 10, 0, h - 46), (34, 84, 12), st)
        x = r - 10; [box((x, s * 21.4, h), (5, 3.4, 80), bare()) for s in (-1, 1)]; [box((x, 0, h + s * 38.4), (5, 46, 3.4), bare()) for s in (-1, 1)]; box((x, 0, h), (3, 42, 3), bare()); box((x, 0, h), (3, 3, 76), bare()); shape('pane', [(x, -20, h - 37), (x, 20, h - 37), (x, 20, h + 37), (x, -20, h + 37)], [(0, 1, 2, 3)], once('pane', window_glass), [[(0, 0), (1, 0), (1, 1), (0, 1)]]); moved(n, T(turn=a))
    c = lambda h: Vector((cos(.55) * (tower_r(max(h, 0)) + 2.5), sin(.55) * (tower_r(max(h, 0)) + 2.5), h)); pipe([c(h) for h in (110, 300, 600, 900, 1200, 1420)], 2.4, grey(), 8, (.1, 200)); n = len(parts); box((tower_r(110) + 12, 0, 130), (26, 60, 84), grey()); box((tower_r(110) + 25.6, 0, 130), (1.6, 54, 78), grey()); box((tower_r(110) + 27, 17, 130), (3, 3, 14), bare()); box((tower_r(110) + 26.7, -8, 148), (.6, 20, 18), yellow()); moved(n, T(turn=.55))
    # the keeper's store, against its back
    n = len(parts); wall = washed(); [box((x, y, 112), dims, wall, tile=600) for x, y, dims in ((-148, 0, (34, 330, 264)), (17, -148, (296, 33, 264)), (17, 148, (296, 33, 264)))]; pitch(-168, 0, 236, 346, 8); pitch(156, 0, 242, 346, 8); ridge(346)
    [solid([(-164, -164 * s, 240), (0, -164 * s, 340), (164, -164 * s, 240), (-164, -134 * s, 240), (0, -134 * s, 340), (164, -134 * s, 240)], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)] if s < 0 else [(2, 1, 0), (3, 4, 5), (1, 4, 3, 0), (2, 5, 4, 1), (0, 3, 5, 2)], wall, 600) for s in (-1, 1)]
    box((-166, 0, 150), (4, 62, 56), black_()); [box((-168, s * 36, 150), (10, 10, 76), st) for s in (-1, 1)]; [box((-168, 0, 150 + s * 33), (10, 80, 10), st) for s in (-1, 1)]; [box((-169, 0, 150), (3, d, h), bare()) for d, h in ((62, 4), (4, 56))]; moved(n, T(-430))
@piece('LighthouseDoor')
def f(): # the leaf only. Its hinge is the origin, at the foot; shut it reaches from there to +Y and looks to +X. In the tower it stands at (344, -52, 15) and opens inwards
    for y, d in widths(0, 104, 17.5): board((0, y, 1), (0, y, 226), d - .35, 4.4, (1, 0, 0), 'Beam'); [nail((s_ * 2.3, y, z), (s_, 0, 0)) for s_ in (-1, 1) for z in (30, 42, 184, 196)]
    for z in (36, 190): board((-3.6, 4, z), (-3.6, 100, z), 15, 3, (-1, 0, 0), 'Beam', .6, 0); box((2.9, 37, z), (1., 74, 6), iron()); rod((1.5, -.5, z - 7), (1.5, -.5, z + 7), 1.8, iron(), 10); [nail((3.4, y, z), (1, 0, 0), .9) for y in (12, 36, 62)]
    board((-3.6, 12, 48), (-3.6, 92, 178), 13, 2.8, (-1, 0, 0), 'Beam', .6, 0)
    for x, e in ((2.8, 1), (-2.8, -1)): box((x, 93, 104), (1.2, 7, 24), iron()); turned((x + e * .5, 93, 108), [(1, 0), (1, 4), (3.2, 5), (3.2, 8), (1, 9)], brass(), (e, 0, 0), 14)
@piece('LighthouseLens')
def f(): # goes at the same place as the tower and turns about its middle; its two beams go to +X and -X
    turned((0, 0, 1490), [(50, 0), (50, 8), (22, 18), (20, 92), (44, 100), (62, 104), (62, 110)], green(), n=28); ring = lambda r, z, t, h: drum([(r, z - h), (r + t, z), (r, z + h)], once('lens', lambda: glassy()), 32)
    for i in range(-7, 8): z = 1682 + i * 10.4; ring(58 - abs(i) ** 2 * .42, z, 6 - abs(i) * .15, 4.9)
    for s in (-1, 1):
        [pipe([Vector((s * (63 + (3 - k) * 1.6), cos(a) * r, 1682 + sin(a) * r)) for a in [i * pi / 14 for i in range(29)]], 3.3, once('lens', lambda: glassy()), 6, (1, 50)) for k, r in enumerate((14, 24, 34, 44))]; turned((s * 63, 0, 1682), [(12, 0), (9, 5), (4, 8)], once('lens', lambda: glassy()), (s, 0, 0), 24)
        for y in (-1, 1): rod((s * 46, y * 46, 1600), (s * 46, y * 46, 1766), 1.8, brass(), 8)
    turned((0, 0, 1596), [(68, 0), (68, 5), (60, 7)], brass(), n=32); turned((0, 0, 1764), [(60, 0), (68, 2), (68, 7), (30, 18), (8, 22)], brass(), n=32); turned((0, 0, 1600), [(6, 0), (6, 50), (4, 54)], bare(), n=12); turned((0, 0, 1656), [(5, 0), (12, 14), (15, 28), (11, 42), (4, 50)], once('bulb', lambda: flat('LampGlow', (.95, .86, .66), .3)), n=18)
def glassy(): m = window_glass(); m.name = 'GX_ClearLens'; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.60, .78, .72, 1); b.inputs['Alpha'].default_value = .42; b.inputs['Roughness'].default_value = .05; return m

# ---- the test board at the foot of the lighthouse. Its origin is on the floor, its back to the wall at -X; whoever reads it looks to -X, so +Y is on the right
BOARD_LAMPS = [(y, 184.) for y in (-33, 33)]; CREW_LAMPS = [((i - 2.5) * 4.6, 123.4) for i in range(6)]   # one over each plate; under the relay six small white ones, the six in the boat
def bakelite(): return once('bakelite', lambda: flat('Bakelite', (.020, .017, .015), .38))
def china(): return once('china', lambda: flat('Porcelain', (.62, .60, .54), .25))
def copper_(): return once('copper_', lambda: flat('CopperBar', (.52, .25, .13), .36, 1.))
def slate(): # the slab all of it is screwed to: old electrician's slate, dusty, with two enamel plates
    def make():
        from PIL import ImageDraw, ImageFont, ImageFilter
        n = 1024; c = photo('concrete_floor_02', 'Diffuse', n).mean(-1); c = (c - c.mean()) / c.std(); f = big(cloud(512, 1.4, (1, 1), 31), n); a = np.array([.085, .090, .092], 'f') * (1 + .22 * c[..., None] + .5 * (f[..., None] - .5)); y = np.linspace(0, 1, n)[:, None, None]; a = a + np.array([.10, .092, .076], 'f') * ramp(f, .5, .95)[..., None] * .5 * (.35 + y); im = Image.fromarray((np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype('uint8'))
        font = next(q for q in ('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') if Path(q).exists()); px = lambda y_, z: ((y_ + 62) / 124 * n, (196 - z) / 108 * n)
        for y_, word in ((-33, 'ƏSAS'), (33, 'EHTİYAT')):
            w, h = 380, 116; q = Image.new('RGB', (w * 2, h * 2), (206, 200, 182)); d = ImageDraw.Draw(q); d.rounded_rectangle((10, 10, w * 2 - 11, h * 2 - 11), 16, outline=(26, 24, 22), width=7); d.text((w, h + 2), word, (24, 22, 20), ImageFont.truetype(font, 118), anchor='mm'); [d.ellipse((x - 13, h - 13, x + 13, h + 13), (92, 70, 46)) for x in (40, w * 2 - 41)]
            q = q.resize((w, h), Image.LANCZOS); e = np.asarray(q, 'f'); r_ = big(cloud(256, 1.3, (1, 1), 40 + int(y_)), 512)[:h, :w, None]; rim = np.minimum.reduce([*np.mgrid[:h, :w], h - 1 - np.mgrid[:h, :w][0], w - 1 - np.mgrid[:h, :w][1]])[..., None]; chip = ramp(r_ + .45 * np.exp(-rim / 7.), .90, .98); e = e * (.86 + .2 * r_) * (1 - chip) + np.array([84, 50, 30], 'f') * chip; u, v = px(y_, 168); im.paste(Image.fromarray(np.clip(e, 0, 255).astype('uint8')), (int(u - w / 2), int(v - h / 2)))
        keep(im, MADE / 'relayboard_c.jpg'); return surface('RelayBoard', picture(MADE / 'relayboard_c.jpg'), None, None, k=.62)
    return once('relayboard', make)
@piece('RelayBoard')
def f():
    box((14, 0, 142), (4, 124, 108), slate()); parts.pop(); solid([(12, -62, 88), (12, 62, 88), (12, 62, 196), (12, -62, 196), (16, -62, 88), (16, 62, 88), (16, 62, 196), (16, -62, 196)], [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], bakelite()); shape('slab', [(16, -62, 88), (16, 62, 88), (16, 62, 196), (16, -62, 196)], [(0, 1, 2, 3)], slate(), [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    m = tread(); [(box((9.6, s_ * 55, 101), (4.6, 5, 202), m), box((1, s_ * 55, 206), (22, 5, 1.2), m), box((1, s_ * 55, 94), (22, 5, 1.2), m), box((9, s_ * 55, .6), (16, 12, 1.2), m)) for s_ in (-1, 1)]; [turned((16, y, z), [(2., 0), (2., .5), (1.4, 1.1), (.1, 1.2)], brass(), (1, 0, 0), 12) for y in (-57.5, 57.5) for z in (92.5, 191.5)]
    for y, z in BOARD_LAMPS: turned((16, y, z), [(5., 0), (5., 1.), (4.1, 1.8), (3.8, 3.), (3.2, 3.)], brass(), (1, 0, 0), 28)
    for y, z in CREW_LAMPS: turned((16, y, z), [(1.75, 0), (1.75, .7), (1.45, 1.1), (1.2, 1.1)], brass(), (1, 0, 0), 16)
    # the relay behind its glass
    [box((21, y, 143), (10, 1.4, 26), bakelite()) for y in (-15.3, 15.3)]; [box((21, 0, z), (10, 32, 1.4), bakelite()) for z in (130.7, 155.3)]; [box((26.2, y, 143), (.8, 2.6, 26), brass()) for y in (-14.7, 14.7)]; [box((26.2, 0, z), (.8, 32, 2.6), brass()) for z in (131.3, 154.7)]
    shape('pane', [(26, -13.6, 132.4), (26, 13.6, 132.4), (26, 13.6, 153.6), (26, -13.6, 153.6)], [(0, 1, 2, 3)], once('pane', window_glass), [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    turned((20, -4.5, 135.5), [(4.2, 0), (4.2, .8), (3.4, .8), (3.4, 9.2), (4.2, 9.2), (4.2, 10)], bakelite(), n=20); turned((20, -4.5, 136.4), [(3.62 + .07 * (i % 2), i * .27) for i in range(31)], copper_(), n=20); turned((20, -4.5, 145.4), [(1.3, 0), (1.3, 1.2), (.1, 1.2)], iron(), n=12); box((17, -1, 134.6), (2, 22, 1.8), brass()); box((18.6, 8.4, 141), (4.2, 1.6, 13), iron()); [box((19.6, -11.6, z), (4.2, 3.2, 1.1), brass()) for z in (144.6, 150.6)]
    # a knife switch with two throws; its blade is RelaySwitch
    box((17.2, 0, 109), (2.4, 58, 17), bakelite())
    for y in (-22, 22): [(box((20.6, y, z + e), (5.6, 3.4, .5), copper_()), box((18.8, y, z + e), (1.4, 5, 1.2), copper_())) for z in (104, 114) for e in (-.75, .75)]
    for z in (104, 114): [box((20.4, 0, z + e), (5.2, 3.4, .5), copper_()) for e in (-.75, .75)]; rod((21, 0, z - 1.5), (21, 0, z + 1.5), .6, brass(), 8)
    for y in (-46, -37, 37, 46): box((18.4, y, 109), (4.8, 6.2, 17), china()); [turned((20.8, y, z), [(2.1, 0), (2.1, 1.6), (1.3, 2.2), (.1, 2.2)], brass(), (1, 0, 0), 12) for z in (103.5, 114.5)]; turned((22, y, 105), [(1.2, 0), (1.2, 8)], china(), n=10)
    # cloth covered wires, and the pipe they come in by
    for k in (-1, 1): [pipe(path((17, k * 13.4, 131), (17, k * 13.4, 127), (17, k * (22 + 3 * q), 124 - 2 * q), (17, k * (22 + 3 * q), 118), n=5), .42, black_(), 6, (.2, 20)) for q in (0, 1)]   # the lamps' own wires run behind the slab
    for y in (-46, -37, 37, 46): pipe(path((18, y, 100), (17.4, y, 92), (13, y * .8, 84), (9, y * .28, 70), (8, y * .1, 52), n=5), .6, black_(), 6, (.2, 20))
    turned((8, 0, 0), [(3.6, 0), (3.6, 52), (4.6, 52), (4.6, 56), (3.2, 57)], grey(), n=16)
@piece('RelaySwitch')
def f(): # the blade: hinge at the origin, upright; it looks to +X, straight out. Turned 80 degrees it lies in one of the two throws
    for z in (-5, 5): box((11.5, 0, z), (23, 2.6, .7), copper_())
    box((21.5, 0, 0), (3, 3.4, 14), bakelite()); turned((23, 0, 0), [(.9, 0), (1.1, 2), (1.7, 5), (1.9, 9), (1.5, 12), (.2, 13)], bakelite(), (1, 0, 0), 18)
@piece('RelayArm')
def f(): # the piece of iron the coil pulls down: hinge at the origin, along Y; it reaches to -Y. At rest it stands 6 degrees up
    box((0, -8, 0), (3.6, 17, .7), iron()); box((0, -18.4, 0), (2.2, 4, .5), brass()); turned((0, -20, .2), [(.8, 0), (.8, .6), (.1, .7)], copper_(), n=10)
@piece('BoardLamp')
def f(): # the lamp of one side, its foot at the origin, glass to +X; one stands over each plate
    turned((0, 0, 0), [(3.1, 0), (3.25, .9), (3.1, 2.6), (2.2, 4.1), (1., 4.9), (.05, 5.)], once('lampglass', lambda: flat('BoardLampGlass', (.36, .16, .05), .12)), (1, 0, 0), 24)

@piece('CrewLamp')
def f(): # a small white one; six stand in a row under the relay
    turned((0, 0, 0), [(1.1, 0), (1.15, .5), (1., 1.2), (.6, 1.7), (.05, 1.9)], once('crewglass', lambda: flat('CrewLampGlass', (.62, .60, .54), .12)), (1, 0, 0), 18)
# ---- boats. The waterline is at 0
def lash(at, r, way, turns=4, g=1.5): # a rope round something
    at, w = Vector(at), Vector(way).normalized(); u = w.orthogonal().normalized(); v = w.cross(u); pipe([at + (u * cos(a) + v * sin(a)) * (r[0] if isinstance(r, tuple) else r) + w * (a / 2 / pi - turns / 2) * g * 2 for a in [i * pi / 6 for i in range(turns * 12 + 1)]], g, rope_(), 6, (1, 14))
def rope_(): return once('rope', lambda: acg('Rope001', (1.1, 1.0, .85)))
def logwood(): return once('logwood', lambda: ph('bark_brown_02', (1.12, 1.0, .92), .55))
@piece('Raft')
def f():
    cut = once('cut', lambda: acg('TreeEnd001')); y = -96
    for i in range(8):
        r = rnd(12, 14.5); y += r; L = rnd(296, 322) / 2; e = rnd(-8, 8); a = rnd(-1.5, 1.5); pipe([(e - L, y - a, -4), (e - L * .3, y, -3 + rnd(-1, 1)), (e + L * .4, y + a, -3 + rnd(-1, 1)), (e + L, y + a, -4)], lambda t, r=r: r * (1.04 - .1 * t), logwood(), 14, (2, 90), ends=cut, lumps=.07); y += r - .6
    m = y / 2 - 48; W = y
    for x in (-112, 0, 112):
        pipe([(x + 2, -100, 15), (x, 0, 16), (x - 1, W + 4, 15)], 5.4, logwood(), 10, (1, 90), ends=cut, lumps=.08)
        yy = -84
        while yy < W: lash((x, yy, 13), 8.6, (rnd(-.25, .25), 1, 0), 3, 1.1); yy += 26
    for x in (-72, -52, -32, 32, 52, 72): board((x, -92, 13.5), (x + rnd(-2, 2), W - 4, 13.5), 18.4, 3, (0, 0, 1), 'Board', .6, 1.2)
    # a steering oar in a fork, a coil of rope, a box tied on
    for s in (-1, 1): rod((-142, m + s * 6, 8), (-146, m + s * 15, 62), 3.2, logwood(), 8)
    pipe([(-60, m - 4, 104), (-150, m, 56), (-240, m + 3, 8)], 2.7, wood('Beam'), 9, (.2, 180)); board((-222, m + 2.4, 18), (-292, m + 5, -20), 19, 3, (.35, 1, .1), 'Beam', .8, 0)
    n = len(parts); o = middle(one('wooden_crate_02'), (.5, .5, 0)); put(o, (52, W - 44, 16), (0, 0, .14), .62); [lash((86 + 0, -58, 17 + k * 2.6), 15 - k * .8, (0, 0, 1), 3, 1.2) for k in range(2)]
@piece('Rowboat')
def f(): # 4.4 m, planks over planks, once painted; a motor on its stern
    L, B = 220, 76; hull_ = painted('BoatBlue', (62, 96, 108), .42); inner = painted('BoatWhite', (190, 184, 166), .52)
    beam = lambda t: B * (max(0, 1 - max(0, (t - .42) / .58) ** 2.4)) ** .72 * (.80 + .20 * min(1, t / .42)); sheer_ = lambda t: 40 + 20 * max(0, (t - .3) / .7) ** 2 + 5 * max(0, (.3 - t) / .3) ** 2; keel = lambda t: -19 + 62 * max(0, (t - .72) / .28) ** 2.6 + 3 * max(0, .2 - t) * 5
    def at(t, v, out=0.): # v: 0 keel .. 1 edge
        b, z0, z1 = beam(t), keel(t), sheer_(t); a = v * pi / 2; y = b * sin(a) ** .72 * (.72 + .28 * v); z = z0 + (z1 - z0) * (1 - cos(a) ** 1.25 * 1) ** 1.05 if v else z0; return Vector((-L + t * 2 * L, y + out * sin(a), z - out * cos(a)))
    def half_(t, z): return next((at(t, v / 60).y for v in range(61) if at(t, v / 60).z >= z), 0) # how far the side is at this height
    ns, nt = 7, 28
    for s in (-1, 1):
        for k in range(ns):
            V, F, uv = [], [], []; c0 = P1[k % 12] + .008; c1 = P1[k % 12 + 1] - .008; j = random.random()
            for i in range(nt + 1):
                t = i / nt; v0, v1 = max(0, k / ns - .02), (k + 1) / ns; p = [at(t, v0, 2.6), at(t, v1, 1.5), at(t, v1, 0), at(t, v0, 0)]; V += [Vector((q.x, max(.0, q.y) * s, q.z)) for q in p]
            for i in range(nt):
                for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)): q = (i * 4 + a, i * 4 + b, i * 4 + 4 + b, i * 4 + 4 + a); u0, u1 = j + i / nt * 2.2, j + (i + 1) / nt * 2.2; w = {(0, 1): (c0, c1), (1, 2): (c1, c1 - .01), (2, 3): (c1, c0), (3, 0): (c0, c0 + .01)}[(a, b)]; z = [(u0, 1 - w[0]), (u0, 1 - w[1]), (u1, 1 - w[1]), (u1, 1 - w[0])]; F.append(q if s < 0 else q[::-1]); uv.append(z if s < 0 else z[::-1])
            o = shape('strake', V, F, hull_, uv); o.data.materials.append(inner); o.data.polygons.foreach_set('material_index', [1 if i % 4 == 2 else 0 for i in range(len(F))]); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); sharp(o, .8)
        edge = [at(i / nt, 1) for i in range(nt + 1)]; pipe([Vector((p.x, p.y * s, p.z)) for p in edge], 2.8, wood('Beam'), 7, (.12, 180))
        for i in range(2, 12): t = i / 13; pipe([Vector((q.x, q.y * s, q.z)) for q in [at(t, v / 10, -1.6) for v in range(11)]], 1.7, inner, 6, (.1, 180))
    V = [at(0, i / 10) for i in range(11)]; V = [Vector((p.x + 1, p.y, p.z)) for p in V] + [Vector((p.x + 1, -p.y, p.z)) for p in V[:0:-1]]; n = len(V); V += [p + Vector((-4, 0, 0)) for p in V]; F = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    shape('stern', V, F, hull_, [[((V[i].y + 80) / 200, V[i].z / 700 + .55) for i in f_] for f_ in F]); [board((keelx(t0, L), 0, keel(t0) - 4), (keelx(t1, L), 0, keel(t1) - 4), 4.6, 8, (0, 0, 1), 'Beam', .6, 0) for t0, t1 in zip([i / 14 for i in range(14)], [(i + 1.04) / 14 for i in range(14)])]
    for t, h in ((.12, 14), (.40, 14), (.68, 18)): [board((-L + t * 2 * L + d, -half_(t + d / 440, h - 1.5) + .5, h), (-L + t * 2 * L + d, half_(t + d / 440, h - 1.5) - .5, h), 13, 3, (0, 0, 1), 'Board', .6, .2) for d in (-6.8, 6.8)]
    for i in range(9): x = 78 + i * 12.4; board((x, -half_((x + L) / 2 / L, -1), -1), (x, half_((x + L) / 2 / L, -1), -1), 11.8, 2, (0, 0, 1), 'Board', .4, .1)
    for y in (-39, -26, -13, 0, 13, 26, 39): board((-217, y, -1), (71, y, -1), 12.4, 2, (0, 0, 1), 'Board', .4, .2)
    for s in (-1, 1): # oars, laid in
        pipe([(-150, s * 30, 18), (90, s * 24, 22)], 2.1, wood('Beam'), 8, (.15, 180)); board((60, s * 24.6, 21.4), (126, s * 22, 24), 14, 1.8, (0, 0, 1), 'Beam', .5, 0); q = at(.44, 1); turned((q.x, s * q.y, q.z + 1), [(2.6, 0), (2.6, 2), (1, 3), (1, 8)], bare(), n=10); pipe([Vector((q.x + 5 * cos(a), s * q.y, q.z + 13 + 5 * sin(a))) for a in [pi * .7 + i * pi * 1.6 / 10 for i in range(11)]], .8, bare(), 6, (.1, 30))
    # the motor
    n = len(parts); o = box((0, 0, 24), (40, 25, 27), red()); soften(o, 5); o = box((0, 0, 9), (34, 22, 8), black_()); soften(o, 2); box((3, 0, -22), (10, 6, 56), grey()); box((-3, 0, -40), (30, 14, 1.4), grey()); turned((-12, 0, -52), [(2, 0), (4.6, 5), (4.8, 20), (2.4, 30)], grey(), (1, 0, 0), 14); solid([(8, -1, -54), (-6, -1, -54), (-2, -1, -70), (8, 1, -54), (-6, 1, -54), (-2, 1, -70)], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], grey()); [box((-13, cos(a) * 6, -52 + sin(a) * 6), (1.2, 11, 5), brass(), (a, .5, 0)) for a in (0, 2.09, 4.19)]
    pipe(path((16, 0, 14), (30, 3, 18), (56, 5, 20), n=4), 1.7, black_(), 8, (.1, 30)); turned((56, 5, 20), [(2.4, 0), (2.4, 12)], rubber(), (1, .05, .05), 10); [box((11, y, 0), (9, 4, 18), grey()) for y in (-7, 7)]; turned((0, 0, 37), [(4, 0), (4, 2.4), (3, 3)], black_(), n=16); moved(n, T(-L - 9, 0, 34))
    [lash((150, 4, 4 + k * 2.4), 14 - k, (0, 0, 1), 3, 1.1) for k in range(2)]; pipe(path((165, 6, 5), (186, 2, 26), (200, 0, 50), n=5), 1.1, rope_(), 6, (1, 14)); turned((196, 0, 52), [(3, 0), (3, 8), (4.4, 9), (4.4, 11)], bare(), n=12); moved(0, T(0, 0, 7))   # it floats high: its floor is over the water, so no sea shows inside
def keelx(t, L): return -L + t * 2 * L
def painted(name, color, worn): # the planks of house.py under old paint
    def make():
        n = 1024; f = 'weathered_brown_planks'; c = photo(f, 'Diffuse', n); g = c.mean(-1, keepdims=True); c = (c * .4 + g * .6) * 1.1; h = big(cloud(512, 1.25, (.35, 2.4), 33), n); keep = ramp(h * .8 + g[..., 0] * .5 - worn, -.02, .06)[..., None]; p = np.array(color, 'f') / 255 * (.72 + .5 * g)
        return surface(name, picture(save(c * (1 - keep) + p * keep, name + '_c.jpg')), picture(save(photo(f, 'nor_gl', n), name + '_n.jpg'), data=True), None, k=.72)
    return once(name, make)

# ---- the closed shaft
@piece('MineEntrance')
def f(): # opens to +X. Its back goes into the hill; rocks lie over the timber
    H, W, N = 236, 118, 5
    for i in range(N):
        x = -i * 118; e = rnd(-2, 2); [pipe([(x, s * (W + 14), -30), (x + e, s * (W - 6), H - 8)], 13.5, logwood(), 12, (1.5, 90), ends=once('cut', lambda: acg('TreeEnd001')), lumps=.07) for s in (-1, 1)]; pipe([(x + 1, -W - 34, H + 4), (x - 1, 0, H + 2), (x, W + 34, H + 4)], 15, logwood(), 12, (1.5, 90), ends=once('cut', lambda: acg('TreeEnd001')), lumps=.07)
        if i < N - 1:
            for y, d in widths(-W - 20, W + 20, 22): board((x + 8, y, H + 20 + rnd(-1, 1)), (x - 126, y, H + 20 + rnd(-1, 1)), d - rnd(.6, 2.5), 4, (0, 0, 1), 'Beam', .6, .6)
            for s in (-1, 1): [board((x + 6, s * (W + 27 - z * .085), z), (x - 124, s * (W + 27 - z * .085), z), 23.4 - rnd(0, 2), 4, (0, s, 0), 'Beam', .6, .6) for z in range(8, H, 24)]
    solid([(-460, -128, -5), (-460, 128, -5), (-460, 116, 246), (-460, -116, 246)], [(0, 1, 2, 3)], black_()); solid([(-460, -135, 1), (60, -135, 1), (60, 135, 1), (-460, 135, 1)], [(0, 1, 2, 3)], once('pit', lambda: ph('brown_mud_03', (.55, .52, .5))), 200)
    # shut: boards across, one hangs, a plate that says keep out by its colours
    for z, a, b, k in ((60, -126, 128, .05), (112, -128, 124, -.07), (168, -122, 126, .03)): board((20, a, z), (20, b, z + (b - a) * k), 22, 4, (1, 0, 0), 'Board', .6, .5); [nail((22.2, y, z + (y - a) * k + e), (1, 0, 0), .9) for y in (a + 12, b - 12) for e in (-4, 4)]
    board((24, -120, 204), (30, 20, 96), 20, 4, (1, 0, .05), 'Board', .6, .5); box((26, 6, 142), (1.2, 74, 40), yellow(), (.06, 0, 0)); [box((26.8, -22 + i * 19, 142), (.6, 8, 38), black_(), (.62, 0, 0)) for i in range(4)]
    # rails, sleepers, and a tub that was left
    for i in range(11): board((-250 + i * 66 + rnd(-4, 4), -52, 3), (-250 + i * 66 + rnd(-4, 4), 52 + rnd(-4, 6), 3), 15, 9, (0, 0, 1), 'Tarred', .8, .5)
    for s in (-1, 1): [box((100, s * 31, z), (720, w, h), bare()) for z, w, h in ((8, 6.5, 1.2), (12, 1.4, 8), (17, 4.2, 2.6))]
    n = len(parts); V = [(-62, -34, 24), (62, -34, 24), (62, 34, 24), (-62, 34, 24), (-74, -46, 84), (74, -46, 84), (74, 46, 84), (-74, 46, 84)]; I = [(x * .955, y * .93, z + (3 if z < 50 else 0)) for x, y, z in V]; solid(V, QUADS_, bare()); solid(I, [(0, 1, 2, 3)] + [f_[::-1] for f_ in QUADS_[2:]], bare())
    [box((x, y, 84), d, bare()) for x, y, d in ((0, 46, (152, 5, 5)), (0, -46, (152, 5, 5)), (74, 0, (5, 96, 5)), (-74, 0, (5, 96, 5)))]
    for x in (-36, 36): rod((x, -40, 16), (x, 40, 16), 3, bare(), 10); [turned((x, s * 27, 16), [(13, 0), (13, 7), (16.5, 7.4), (16.5, 9.5)], bare(), (0, -s, 0), 24) for s in (-1, 1)]
    o = paint(heap(tris=3600, size=1.9), pale, 'TubStone', 1024); o.data.transform(Matrix.Translation((0, 0, .56)) @ Matrix.Diagonal((1.5, 1, .8, 1))); moved(n, T(290, 0, 3.5, .0))
    # the rock round it
    for x, y, z, s, a, kind in ((-110, -252, -20, 2.5, .3, 'namaqualand_boulder_05'), (-120, 258, -25, 2.6, 2.2, 'namaqualand_boulder_05'), (-120, -90, 236, 1.9, 1.1, 'namaqualand_boulder_03'), (-90, 70, 238, 1.7, 3.9, 'boulder_01'), (-250, 60, 226, 2.6, 2.6, 'namaqualand_boulder_05'), (48, -205, -12, .9, 5., 'boulder_01'), (70, 212, -14, .7, 1.6, 'boulder_01'), (-330, -190, 0, 3.2, 4.4, 'namaqualand_boulder_05'), (-340, 200, -10, 3.4, .9, 'namaqualand_boulder_05'), (-400, 0, 190, 3.0, 5.6, 'namaqualand_boulder_05'), (-200, -210, 140, 1.6, 5.6, 'namaqualand_boulder_04'), (-190, 215, 150, 1.6, 2.6, 'namaqualand_boulder_04')):
        o = middle(one(kind, 7000), (.5, .5, 0)); d = max(o.dimensions) * 100; put(o, (x, y, z), (rnd(-.2, .2), rnd(-.2, .2), a), s * 130 / d); tone(o, (.40, .36, .30), .45, kind)
QUADS_ = [(4, 5, 6, 7), (3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]

# ---- the weather mast
@piece('WeatherMast')
def f(): # 14 m of lattice on three guys, instruments at the top, a screen with slats beside it
    r = 26; C = [Vector((cos(a), sin(a), 0)) * r for a in (0, 2 * pi / 3, 4 * pi / 3)]; H = 1400; n = 28; turned((0, 0, -30), [(52, 0), (50, 42), (46, 46)], once('beton', lambda: ph('concrete_floor_02')), n=20)
    band = lambda z: red() if int(z / 200) % 2 == 0 else white_()
    for k in range(7): [rod(c + Vector((0, 0, 16 + k * 198)), c + Vector((0, 0, 16 + (k + 1) * 198)), 2.4, band(k * 200 + 1), 8) for c in C]
    for i in range(n):
        z0, z1 = 16 + i * H / n * .99, 16 + (i + 1) * H / n * .99
        for j in range(3): a, b = C[j], C[(j + 1) % 3]; a, b = (a, b) if i % 2 else (b, a); rod(a + Vector((0, 0, z0)), b + Vector((0, 0, z1)), .9, band(z0), 5); rod(C[j] + Vector((0, 0, z1)), C[(j + 1) % 3] + Vector((0, 0, z1)), .9, band(z0), 5)
    for a in (pi / 3, pi, 5 * pi / 3):
        d = Vector((cos(a), sin(a), 0)); box(d * 640 + Vector((0, 0, 2)), (46, 46, 20), once('beton', lambda: ph('concrete_floor_02')), (0, 0, a)); rod(d * 640, d * 632 + Vector((0, 0, 26)), 1.6, bare(), 6)
        for h in (700, 1330): p, q = d * 632 + Vector((0, 0, 24)), d * 18 + Vector((0, 0, h)); pipe([p.lerp(q, t) - Vector((0, 0, 26 * 4 * t * (1 - t))) for t in [i / 8 for i in range(9)]], .55, bare(), 5, (.1, 30)); m = p.lerp(q, .06); rod(m, p.lerp(q, .10), 1.6, bare(), 6)
    t = Vector((0, 0, 1402)); rod(t, t + Vector((0, 0, 60)), 2, grey(), 8); rod(t + Vector((0, -110, 40)), t + Vector((0, 110, 40)), 1.8, grey(), 8); a = t + Vector((0, 108, 40)); rod(a, a + Vector((0, 0, 26)), 1.2, grey(), 8); turned(a + Vector((0, 0, 24)), [(3, 0), (3, 7), (1, 9)], black_(), n=12)
    for q in (0, 2.09, 4.19):
        e = a + Vector((cos(q) * 17, sin(q) * 17, 29)); rod(a + Vector((0, 0, 29)), e, .6, grey(), 6); turned(e, [(6, 0), (5.6, 3), (4, 5.4), (1.4, 6.6)], black_(), (sin(q), -cos(q), 0), 14)
    b = t + Vector((0, -108, 40)); rod(b, b + Vector((0, 0, 22)), 1.2, grey(), 8); rod(b + Vector((-26, 0, 23)), b + Vector((30, 0, 23)), .9, grey(), 6); box(b + Vector((-30, 0, 23)), (24, .8, 20), red()); turned(b + Vector((30, 0, 23)), [(2.4, 0), (.3, 9)], black_(), (1, 0, 0), 10); turned(t + Vector((0, 0, 60)), [(4, 0), (4, 6), (2, 10)], once('beacon', lambda: flat('Beacon', (.5, .03, .02), .2)), n=14)
    n = len(parts); [box((x * 24, y * 24, 62), (5, 5, 124), white_()) for x in (-1, 1) for y in (-1, 1)]; [box((s * 27, 0, 128 + i * 7), (7, 52, 1.2), white_(), (0, s * .75, 0)) for s in (-1, 1) for i in range(8)]; [box((0, s * 27, 128 + i * 7), (52, 7, 1.2), white_(), (-s * .75, 0, 0)) for s in (-1, 1) for i in range(8)]; [box((x * 28, y * 28, 152), (4, 4, 62), white_()) for x in (-1, 1) for y in (-1, 1)]; box((0, 0, 153), (44, 44, 50), black_()); box((0, 0, 185), (76, 76, 3), white_(), (0, .07, 0)); box((0, 0, 122), (60, 60, 3), white_()); moved(n, T(230, 170, 0, .4))
    n = len(parts); [rod((-30, s * 40, -20), (-30, s * 40, 150), 2.6, grey(), 8) for s in (-1, 1)]; box((0, 0, 120), (74, 118, 3), grey(), (0, .7, 0)); [box((.1 + math.sin(.7) * 1.8 + cos(.7) * u, v, 120 + cos(.7) * 1.8 - math.sin(.7) * u), (33, 27, .6), once('cells', lambda: flat('SolarCell', (.012, .02, .06), .12)), (0, .7, 0)) for u in (-17.4, 17.4) for v in (-43, -14.4, 14.4, 43)]; box((-34, 0, 66), (26, 60, 74), grey()); box((-20.6, 0, 66), (1.4, 54, 68), grey()); box((-19.4, 20, 66), (2.6, 3, 12), bare()); moved(n, T(-190, 130, 0, -.6))
def white_(): return rusty('White', WHITE, .22, 1024)

# ---- the reed huts
def straw_(k): return once(f'straw{k}', lambda: flat(f'Straw{k}', ((.36, .27, .13), (.27, .20, .10), (.44, .35, .19))[k], .95))
def fringe(q, out, n, long, jitter=.35): # loose ends of reed along a closed or open line, hanging outwards. q(t), out(t): place and way
    for k in range(3):
        V, F = [], []
        for i in range(n // 3): t = random.random(); p, w = q(t), out(t); w = (w + Vector((rnd(-jitter, jitter), rnd(-jitter, jitter), rnd(-jitter, jitter)))).normalized(); s = w.cross(Vector((0, 0, 1))).normalized() * rnd(.35, .8); L = long * rnd(.5, 1.2); j = len(V); V += [p - s, p + s, p + w * L]; F += [(j, j + 1, j + 2), (j + 2, j + 1, j)]
        parts.append(mesh('fringe', V, F, straw_(k), [(0, 0)] * len(F) * 3, False))
def thatch(): return once('thatch', lambda: acg('ThatchedRoof001A', (1.0, .95, .85)))
def reedwall(q, foot, h, r=3.2): # bundles side by side along points
    for a, b in zip(q, q[1:]):
        a, b = Vector(a), Vector(b); n = round((b - a).length / (r * 1.75))
        for i in range(n): p = a.lerp(b, (i + .5) / n); pipe([(p.x + rnd(-1, 1), p.y + rnd(-1, 1), foot), (p.x + rnd(-.6, .6), p.y + rnd(-.6, .6), foot + h * .5), (p.x + rnd(-1, 1), p.y + rnd(-1, 1), foot + h + rnd(-6, 6))], r * rnd(.85, 1.12), thatch(), 6, (.12, 120))
@piece('ReedHut1')
def f(): # round, on short piles over wet ground, its door to +X
    R, z = 190, 46; [pipe([(x, y, -70), (x, y, z - 8)], 8, logwood(), 9, (1, 90), lumps=.08) for x, y in [(cos(a) * 178, sin(a) * 178) for a in [i * pi / 5 for i in range(10)]] + [(0, 0), (90, 0), (-90, 0), (300, -60), (300, 60)]]
    for x, d in widths(-206, 206, 17): h = math.sqrt(max(0, 212 ** 2 - x * x)); h > 20 and board((x, -h, z - 3), (x, h, z - 3), d - .6, 5, (0, 0, 1), 'Board', .6, .6)
    [board((206 + 17 * (i + .5), -78 + rnd(-4, 4), z - 3), (206 + 17 * (i + .5), 78 + rnd(-4, 4), z - 3), 16, 5, (0, 0, 1), 'Board', .6, .6) for i in range(7)]; [board((330 + i * 24, -40, z - 24 - i * 22), (330 + i * 24, 40, z - 24 - i * 22), 20, 5, (0, 0, 1), 'Board', .6, .4) for i in range(2)]; [board((318, s * 34, z - 6), (376, s * 34, -10), 14, 5, (0, s, 0), 'Beam', .5, 0) for s in (-1, 1)]
    q = [(cos(a) * R, sin(a) * R, 0) for a in [.27 + i * (2 * pi - .54) / 26 for i in range(27)]]; reedwall(q, z, 170); [pipe([(p[0] * (1 + .02 * s), p[1] * (1 + .02 * s), z + h) for p in q], 2.2, wood('Beam'), 6, (.12, 180)) for h in (38, 110) for s in (-1, 1)]
    for s in (-1, 1): pipe([(R * cos(.25), s * R * sin(.25), z - 4), (R * cos(.25), s * R * sin(.25), z + 186)], 5.6, logwood(), 9, (1, 90))
    pipe([(R * cos(.25), -62, z + 178), (R * cos(.25), 62, z + 178)], 5, logwood(), 9, (1, 90)); wob = lambda a, k: 1 + .035 * noise.noise(Vector((cos(a) * 2, sin(a) * 2, k)))
    n = 40; V, F, uv = [], [], []; prof = [(190, 184), (246, 168), (252, 176), (236, 200), (170, 262), (100, 326), (40, 376), (14, 392), (10, 410)]
    for k, (r, h) in enumerate(prof): V += [(cos(2 * pi * i / n) * r * wob(2 * pi * i / n, k * .4), sin(2 * pi * i / n) * r * wob(2 * pi * i / n, k * .4), z + h - 0 + 5 * noise.noise(Vector((cos(2 * pi * i / n) * 3, sin(2 * pi * i / n) * 3, k)))) for i in range(n)]
    for k in range(len(prof) - 1):
        for i in range(n): j = (i + 1) % n; F.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i)); uv.append([(i / n * 7, k * .28), ((i + 1) / n * 7, k * .28), ((i + 1) / n * 7, k * .28 + .28), (i / n * 7, k * .28 + .28)])
    F.append(tuple(range((len(prof) - 1) * n, len(prof) * n))); uv.append([(0, 0)] * n); o = shape('roof', V, F, thatch(), uv); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
    drum([(0, z + 340), (60, z + 318), (190, z + 184)], thatch(), 24, 90)
    for r, h, m, l in ((248, 172, 2400, 26), (205, 230, 900, 22), (138, 290, 700, 20), (72, 348, 420, 18), (20, 390, 160, 20)): fringe(lambda t, r=r, h=h: Vector((cos(t * 2 * pi) * r, sin(t * 2 * pi) * r, z + h + rnd(-6, 4))), lambda t: Vector((cos(t * 2 * pi), sin(t * 2 * pi), -.95)), m, l)
    lash((0, 0, z + 398), 13, (0, 0, 1), 4, 1.6); [lash((R * cos(.25), s * R * sin(.25), z + 176), 7.4, (0, 0, 1), 3, 1.1) for s in (-1, 1)]
@piece('ReedHut2')
def f(): # a low roof on poles, open in front, half fallen: where fish were smoked
    L, D, H = 330, 230, 190
    for x in (-L / 2, 0, L / 2): pipe([(x, -D / 2, -50), (x + 3, -D / 2, H * .62)], 7, logwood(), 9, (1, 90), lumps=.06); x < L / 2 and pipe([(x, D / 2, -50), (x - 2, D / 2 + 3, H)], 7, logwood(), 9, (1, 90), lumps=.06)
    pipe([(L / 2 + 22, D / 2 + 30, 6), (L / 2 - 90, D / 2 + 4, 48)], 7, logwood(), 9, (1, 90), lumps=.06)
    sag = lambda x: 0 if x < 40 else (x - 40) * .62
    top = lambda x, y, h=0: Vector((x, y, H * .62 + (H * .40) * (y + D / 2) / D - sag(x) * max(0, (y + D / 2) / D) ** 1.2 + h)); [pipe([top(x, y, 4) for x in range(-190, 200, 38)], 5.4, logwood(), 8, (1, 90)) for y in (-D / 2, D / 2)]; [pipe([top(x, y, 11) for y in (-D / 2 - 34, 0, D / 2 + 34)], 3.8, logwood(), 7, (1, 90)) for x in range(-180, 200, 45)]
    nx, ny = 22, 12; V, F, uv = [], [], []
    for g in (0, 1):
        for i in range(nx + 1):
            for j in range(ny + 1): x = -205 + i * 410 / nx; y = -D / 2 - 44 + j * (D + 88) / ny; e = 1 if 0 < i < nx and 0 < j < ny else .35; V.append(top(x, y, 15 + g * 17 * e + 5 * noise.noise(Vector((x / 40, y / 40, g))) * g))
    N = (nx + 1) * (ny + 1); I = lambda g, i, j: g * N + i * (ny + 1) + j
    for i in range(nx):
        for j in range(ny):
            if x_hole(i, j): continue
            for g in (0, 1): q = [I(g, i, j), I(g, i + 1, j), I(g, i + 1, j + 1), I(g, i, j + 1)]; w = [(a / nx * 4, b / ny * 2.6) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]; F.append(tuple(q if g else q[::-1])); uv.append(w if g else w[::-1])
            for d, (a, b) in (((-1, 0), ((i, j + 1), (i, j))), ((1, 0), ((i + 1, j), (i + 1, j + 1))), ((0, -1), ((i, j), (i + 1, j))), ((0, 1), ((i + 1, j + 1), (i, j + 1)))):
                u, v = i + d[0], j + d[1]
                if 0 <= u < nx and 0 <= v < ny and not x_hole(u, v): continue
                F.append((I(0, *a), I(0, *b), I(1, *b), I(1, *a))); uv.append([(0, 0), (.3, 0), (.3, .15), (0, .15)])
    o = shape('roof', V, F, thatch(), uv); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); sharp(o, 1.)
    fringe(lambda t: top(-205 + 410 * t, -D / 2 - 44, 22 + rnd(-6, 4)), lambda t: Vector((0, -1, -.8)), 1500, 28); fringe(lambda t: top(-205, -D / 2 - 40 + (D + 80) * t, 22), lambda t: Vector((-1, 0, -.6)), 700, 22); fringe(lambda t: top(205, -D / 2 - 40 + (D + 80) * t, 22), lambda t: Vector((1, 0, -.6)), 700, 22); fringe(lambda t: top(-200 + 400 * random.random(), -D / 2 - 40 + (D + 80) * t, 34), lambda t: Vector((0, -1, -.15)), 1500, 30, .25)
    reedwall([(-L / 2, -D / 2, 0), (L / 2, -D / 2, 0)], -4, H * .6); reedwall([(-L / 2, -D / 2, 0), (-L / 2, D / 2 - 70, 0)], -4, H * .68); [rod((x, 10, 40), (x, 10, 122), 2.4, logwood(), 7) for x in (-110, -10)]; rod((-125, 10, 118), (5, 10, 118), 2, logwood(), 7); rod((-125, 10, 84), (5, 10, 84), 2, logwood(), 7)
def x_hole(i, j): return (i, j) in ((15, 6), (16, 6), (16, 7), (15, 7), (17, 7), (17, 8), (16, 8), (5, 9))
@piece('ReedWalk')
def f(): # 3 m of a footway on poles, end to end over the wet
    for x in (-110, 40): [pipe([(x + rnd(-3, 3), s * 44, -120), (x, s * 38, 62 if s > 0 else 34)], 5, logwood(), 8, (1, 90), lumps=.06) for s in (-1, 1)]; pipe([(x + 6, -56, 22), (x + 6, 56, 22)], 4.4, logwood(), 8, (1, 90)); [lash((x + 3, s * 39, 23), 7.6, (0, 0, 1), 3, 1.) for s in (-1, 1)]
    for y in (-22, 0, 22): board((-150, y, 29), (150, y + rnd(-1, 1), 29), 20, 4.4, (0, 0, 1), 'Board', .6, .8)

# ---- the ice station: two old cabins on legs
def cabin(L, mat, door=True):
    W, H, z = 250, 250, 96; o = box((0, 0, z + H / 2), (L, W, H), mat); soften(o, 14); n = round(L / 62)
    for i in range(1, n): x = -L / 2 + i * L / n; o = box((x, 0, z + H / 2), (9, W + 5, H + 5), mat); soften(o, 3)
    for x in (-L * .4, 0, L * .4):
        for s in (-1, 1): rod((x, s * 96, -40), (x, s * 88, z + 4), 6, bare(), 10); turned((x, s * 96, -3), [(24, 0), (24, 4), (9, 7)], bare(), n=16)
        rod((x - 0, -96, 8), (x, 88, z - 6), 2.4, bare(), 6)
    [box((0, s * 88, z - 8), (L - 30, 10, 18), bare()) for s in (-1, 1)]
    for s in (-1, 1):
        for i in range(n):
            if i % 2 == (0 if s > 0 else 1) and not (door and s > 0 and i == n - 1):
                x = -L / 2 + (i + .5) * L / n; o = box((x, s * (W / 2 + 1), z + 154), (46, 7, 56), rubber()); soften(o, 3); o = box((x, s * (W / 2 + 3), z + 154), (36, 5, 46), glass()); soften(o, 1.5)
    snowcap(L / 2 + 1, W / 2 + 1, z + H, 7., 14.); return W, H, z
# IceCabin, the larger one that can be entered: icecabin.py
@piece('IceShed')
def f(): # the smaller one, without a door to the front; drifts have reached its window
    cabin(370, rusty('Blue', (44, 84, 112), .30, 1024), False); n, m = 64, 26; V = []   # wind from -Y-X: a steep lee, a long tail
    for j in range(m + 1):
        for i in range(n):
            a = 2 * pi * i / n; t = j / m; w = 1 + .16 * noise.noise(Vector((cos(a) * 1.6, sin(a) * 1.6, 3))); x, y = -70 + cos(a) * 470 * t * w, -205 + sin(a) * 250 * t * w; h = 138 * (1 - t * t) ** 1.7 * (.7 + .3 * cos(a - .4) * min(1, t * 2.2)) + 34 * (1 - t) * noise.noise(Vector((x / 150, y / 70, 1))) + 5 * (1 - t) * noise.noise(Vector((x / 40, y / 14, 6)))
            V.append((x, y, h - 14 * t ** 3))
    F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)[::-1] for j in range(m) for i in range(n)]; o = shape('drift', V, F, crust(), [[(V[k][0] / 200, V[k][1] / 200) for k in f_] for f_ in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))

if __name__ == '__main__': run(('Light', 'Mine', 'Weather', 'Ice', 'ReedH', 'ReedW'))
