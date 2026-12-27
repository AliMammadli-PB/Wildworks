"""The house on the lake where Rauf was brought: logs, a roof of split shakes, a stove whose door was left open, a bed and the crutch that was cut for him.
  python Art/blender/lakehouse.py [-- names]      after Tools/fetch_polyhaven.py and `git lfs pull` of GX_Blanket and GX_BlanketRoll; writes Art/genesis/found/GX_<Name>.glb.
LakeHouse: the origin is on the floor behind the door, where the first floor piece of the old one lay; the floor's top is at 0, the door in the wall at +X, the room runs from there to
-Y (+Y in Unreal). LakeWinch: the hauling gear behind the house, its origin on the ground in the middle; the cable leaves it along +X. Our own shapes under CC0 photographs; bed,
lamp, bucket, basket and axe are Poly Haven's (CC0). X forward, Y left, Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import house
from posts import *
from places import logwood, lash
from island import bare
pieces.clear(); house.FINE = 2048

X, Y0, Y1, EAVES, RISE = 161., -461., 161., 226., 146.      # the middle of the log walls; how high they are; what the roof rises to its ridge
R, LAY = 11.5, 19.; Y = (Y0 + Y1) / 2; REACH = 62.          # a log, one course, how far the roof hangs over
WOOD['Grey'] = ('weathered_brown_planks', True, P1, 200, (.92, .90, .86), .8); WOOD['Floor'] = ('brown_planks_03', False, P2, 200, (.80, .72, .62), .25)
peeled = lambda: once('peeled', lambda: ph('bark_brown_02', (1.30, 1.16, 1.00), .62))      # barked logs, gone grey-brown
cut_ = lambda: once('cut', lambda: ph('brown_planks_03', (.95, .86, .74), .25))
ringed = lambda: once('ringed', lambda: cutend((1.28, 1.18, 1.05)))      # the end of a log, with its rings
castiron = lambda: rusty('StoveIron', (44, 42, 40), .22, 1024, .55)
linen = lambda: once('linen', lambda: ph('rough_linen', (.74, .68, .56), .2))
DOORWAY, PANES = (-46., 46., -30., 190.), (-346., -254., 88., 172.)       # from, to, foot, top: both in the wall at +X
BACK, SIDE = (-420., -340., 92., 168.), (-40., 40., 92., 162.)            # in the wall at -X along Y; in the far end along X

PANE = []
LAMP = []      # the chimney of the oil lamp: glass, so it goes with the panes
def peel(k): return once(f'peeled{k}', lambda: ph('bark_brown_02', ((1.62, 1.46, 1.27), (1.33, 1.19, 1.03), (1.80, 1.68, 1.52), (1.46, 1.25, 1.01))[k], (.62, .55, .72, .45)[k]))   # barked logs, each gone its own way
def log(a, b, r=R, seed=0.):
    a, b = Vector(a), Vector(b); n = max(2, round((b - a).length / 60)); L = (b - a).length; s = random.uniform(0, 99); thin_ = random.choice((-1, 1)); bow = rnd(-1.1, 1.1); side = (b - a).cross(Vector((0, 0, 1))); side = side.normalized() if side.length > 1 else Vector((1, 0, 0))
    k = len(parts); pipe([a.lerp(b, i / n) + side * bow * sin(pi * i / n) + Vector((0, 0, rnd(-.8, .8) if 0 < i < n else 0)) for i in range(n + 1)], lambda t: r * (1 + thin_ * .07 * (t - .5) * min(1.6, L / 300) + .035 * sin(t * 9 + s)), peel(random.randrange(4)), 14, (2, rnd(135, 190)), ends=ringed(), lumps=.075)
    o = parts[k]; u, v = random.random(), random.random(); d = o.data.uv_layers.active.data; q = np.empty(len(d) * 2, 'f'); d.foreach_get('uv', q); q[0::2] += u; q[1::2] = q[1::2] * thin_ + v; d.foreach_set('uv', q)   # its own piece of the picture
    for o in parts[k + 1:]: # and each end its own heart
        at, d = endmap(), o.data.uv_layers.active.data
        for q in d: q.uv = at(q.uv[0] - .5, q.uv[1] - .5)
    for _ in range(int(L / 90)): # where branches were cut off
        t = random.uniform(.06, .94); w = (b - a).normalized(); x = random.uniform(0, 6.3); u_ = w.orthogonal().normalized(); d_ = u_ * cos(x) + w.cross(u_) * sin(x); turned(a.lerp(b, t) + side * bow * sin(pi * t) + d_ * (r - .9), [(rnd(1.6, 2.6), 0), (1.7, 1.5)], cut_(), d_, 8)
daub = lambda: once('daub', lambda: ph('brown_mud_03', (1.35, 1.34, 1.30), .55))
def chink(p, q, up=0.): # clay pressed into a joint, cracked, here and there fallen out so that the moss shows
    p, q = Vector(p), Vector(q); L = (q - p).length; at = 0.; w = (q - p).normalized()
    while at < L - 4:
        l = min(L - at, rnd(26, 95)); n = max(2, int(l / 9)); pipe([p + w * (at + l * i / n) + Vector((0, 0, rnd(-.7, .7))) for i in range(n + 1)], lambda t: 3.3 * min(1, .45 + 5 * t, .45 + 5 * (1 - t)), daub(), 7, (.2, 80), lumps=.32); at += l + (rnd(5, 16) if random.random() < .22 else rnd(0, .6))
def wall(along, at, lo, hi, holes, up=0.): # logs one on the other; along: 0 in X, 1 in Y
    k = 0; put_ = lambda u, z, d=0.: (u, at + d, z) if not along else (at + d, u, z)
    while True:
        z = -8 + up + k * LAY
        if z > EAVES - 4: break
        for zz, bits, a, ends in ((z, [], lo - 24 - rnd(0, 7), 24 + rnd(0, 7)), (z + LAY / 2, [], lo + R, -R)):
            for p, q, f, t in holes:
                if f - (R * .6 if ends > 0 else 3) < zz < t + (R * .6 if ends > 0 else 3): bits.append((a, p)); a = q
            bits.append((a, hi + ends))
            if ends > 0: [log(put_(p, z), put_(q, z), R * rnd(.93, 1.09)) for p, q in bits]
            elif z + LAY < EAVES - 4: [chink(put_(p, zz, s * 7.4), put_(q, zz, s * 7.4)) for p, q in bits for s in (-1, 1)]
        k += 1
    # moss pressed between them, so that no light comes through
    t = 4.; round_wall(along, (at - t, at + t), lo, hi, [(p, q, f, t_) for p, q, f, t_ in holes], (-20, EAVES + 7), once('mosswall', lambda: acg('Moss002', (.36, .33, .23), .5)))
def roof_z(x): return EAVES + 16 + RISE * (1 - abs(x) / X)      # the lower side of the roof boards
def casing(along, at, hole, sill=True): # planks round an opening
    p, q, f, t = hole; d = 15.; put_ = lambda u, z: (at, u, z) if along else (u, at, z); face = (1, 0, 0) if along else (0, 1, 0)
    for u in (p + 1.5, q - 1.5): board(put_(u, f), put_(u, t), 2 * d, 4, (0, 1, 0) if along else (1, 0, 0), 'Beam', .6, .1)
    board(put_(p - 2, t - 1.5), put_(q + 2, t - 1.5), 2 * d + 1.4, 4, (0, 0, 1), 'Beam', .6, .1); sill and board(put_(p - 6, f + 1), put_(q + 6, f + 1), 2 * d + 6, 4.4, (0, 0, 1), 'Beam', .8, .2)
def window(along, at, hole):
    casing(along, at, hole); p, q, f, t = (hole[0] + 4, hole[1] - 4, hole[2] + 3.4, hole[3] - 3.6); put_ = lambda u, z: (at, u, z) if along else (u, at, z); face = (1, 0, 0) if along else (0, 1, 0); m = (p + q) / 2
    for u in (p + 2.4, m, q - 2.4): board(put_(u, f), put_(u, t), 4.6, 4, face, 'Beam', .5, 0)
    for z in (f + 2.4, (f + t) / 2, t - 2.4): board(put_(p, z), put_(q, z), 4.6, 3.6, face, 'Beam', .5, 0)
    PANE.append([put_(p, f), put_(q, f), put_(q, t), put_(p, t)])
def own(name, at, turn=0., size=1.): # a model we have made before, as part of this one
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(OUT / f'GX_{name}.glb')); new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.type != 'MESH': continue
        w = o.matrix_world.copy(); o.parent = None; o.matrix_world = Matrix(); o.data.transform(Matrix.Translation(Vector(at) * .01) @ Matrix.Rotation(turn, 4, 'Z') @ Matrix.Diagonal((size, size, size, 1)) @ w); parts.append(o)
    [bpy.data.objects.remove(o) for o in new if o.type != 'MESH']

@piece('LakeHouse')
def f():
    # stones under the corners and between them, down into the slope
    r = random.Random(5)
    for a, b in (((X, Y0), (-X, Y0)), ((X, Y1), (X, Y0)), ((-X, Y1), (X, Y1)), ((-X, Y0), (-X, Y1))):
        a, b = Vector((*a, 0)), Vector((*b, 0)); n = round((b - a).length / 40)
        L = (b - a).length; w = (b - a).normalized(); out = Vector((w.y, -w.x, 0)); z = -19.
        for h in (21, 17, 25, 19, 22): # field stones laid dry: courses of different height, in each long and short ones, small ones driven into the joints
            u = -14 + r.uniform(-9, 0)
            while u < L + 12:
                l = r.choice((22, 30, 38, 47, 58)) * r.uniform(.85, 1.15); fieldstone(a + w * (u + l / 2) + out * r.uniform(-2, 5) + Vector((0, 0, z - h / 2 + r.uniform(-1.5, 1.5))), w, out, l * .55, 17, h * .58 * r.uniform(.92, 1.12), r)
                if r.random() < .55: fieldstone(a + w * (u + l) + out * (12 + r.uniform(-3, 2)) + Vector((0, 0, z - r.uniform(1, h))), w, out, r.uniform(4, 8), 6, r.uniform(3, 6), r)
                u += l
            z -= h
        m = (a + b) / 2; box((m.x, m.y, -66), (abs(b.x - a.x) + 18, abs(b.y - a.y) + 18, 92), once('dark', None) if 'dark' in mats else black_())
    berm(r); wall(1, X, Y0, Y1, [PANES, DOORWAY]); wall(1, -X, Y0, Y1, [BACK]); wall(0, Y0, -X, X, [SIDE], LAY / 2); wall(0, Y1, -X, X, [], LAY / 2)
    window(1, X, PANES); window(1, -X, BACK); window(0, Y0, SIDE); casing(1, X, (DOORWAY[0], DOORWAY[1], -1, DOORWAY[3]))
    for y, d in widths(Y0 + 8, Y1 - 8, 22): board((-X + 8, y, -2.6), (X - 8, y, -2.6), d - .5, 5, (0, 0, 1), 'Floor', .5, .15)
    # beams from wall to wall, the roof: rafters, boards, shakes, a ridge, moss
    for y in (-10, -160, -300): log((-X - 20, y, EAVES + 4), (X + 20, y, EAVES + 4), 9)
    log((0, Y0 - 44, EAVES + RISE - 2), (0, Y1 + 44, EAVES + RISE - 2), 9); [log((s * X, Y0 - 44, EAVES + 6), (s * X, Y1 + 44, EAVES + 6), 10) for s in (-1, 1)]
    k = RISE / X; far = X + REACH; ya, yb = Y0 - 46, Y1 + 46
    for s in (-1, 1):
        way = Vector((-s, 0, k)).normalized(); up_ = Vector((s * k, 0, 1)).normalized(); o = Vector((s * far, 0, EAVES + 16 - REACH * k)); L = far * math.hypot(1, k); at = lambda u, y, h, o=o, way=way, up_=up_: o + way * u + Vector((0, y, 0)) + up_ * h
        n = 9
        for i in range(n): y = ya + 14 + (yb - ya - 28) * i / (n - 1); board(at(4, y, 2), at(L - 2, y, 2), 8, 10, up_, 'Beam', .7, .1)
        for u, d in widths(0, L, 25): board(at(u, ya, 8.6), at(u, yb, 8.6), d - .8, 2.6, up_, 'Grey', .3, .2)
        q = [at(1, ya + 1, 10.3), at(1, yb - 1, 10.3), at(L, yb - 1, 10.3), at(L, ya + 1, 10.3)]; solid(q + [v - up_ * .4 for v in q], [(0, 1, 2, 3), (7, 6, 5, 4)] if s < 0 else [(3, 2, 1, 0), (4, 5, 6, 7)], once('felt', lambda: flat('BarkFelt', (.05, .042, .034), .95)))   # bark under the shakes: no light comes through
        # shakes, some of them gone
        rows = 13; d = L / rows
        for q in range(rows + 1):
            y = ya - rnd(0, 8)
            while y < yb:
                w = rnd(11, 21); a, b = max(ya, y), min(yb, y + w); y += w + .4; e = max(-7, -7 + q * d + rnd(-1.8, .8)); t = min(L, e + d * 1.6)
                if b - a < 3 or t - e < 6 or e > L - 3 or random.random() < .025: continue
                board(at(e, (a + b) / 2, 13.4 + rnd(0, .5)), at(t, (a + b) / 2, 11.0), b - a, 1.7, up_, 'Shake', .3, .5)
        for i, (u, y, l, w) in enumerate(((60, -380, 90, 150), (120, -40, 110, 130), (34, 90, 60, 170), (180, -260, 84, 120), (40, -190, 70, 120), (205, 110, 60, 96)) if s < 0 else ((36, -420, 62, 110), (150, 120, 90, 90), (24, -120, 50, 190), (200, -330, 60, 90))): cushion(at(u, y, 14.2), way, Vector((0, 1, 0)) if way.cross(Vector((0, 1, 0))).dot(up_) > 0 else Vector((0, -1, 0)), l, w, i * 3.1 + s, 6.)
        g = random.Random(11 + s) # and single clumps where water stands: at the butts of the shakes, more towards the eaves and in the shade
        for _ in range(1500 if s < 0 else 800):
            u, y = L * g.random() ** 1.5, g.uniform(ya + 4, yb - 4); q = round((u + 5) / d) * d - 5 + g.gauss(0, 2.4)
            if 1 < q < L - 8 and noise.noise(Vector((q / 70, y / 95, s * 3))) + .5 * noise.noise(Vector((q / 22, y / 26, 5))) > g.uniform(-.35, .6): clump(at(q, y, 13.6), way, Vector((0, -s, 0)), g.uniform(1.6, 4.6), g.uniform(.7, 1.9), g)
        board((s * 8, ya, EAVES + 16 + RISE + 15), (s * 8, yb, EAVES + 16 + RISE + 15), 19, 2.6, up_, 'Beam', .5, .1)
        for y in (ya + 2, yb - 2): board(at(-6, y, 3), at(L, y, 3), 3, 17, up_, 'Grey', .4, .1)
    # the gables: upright boards
    for y, g in ((Y0, -1), (Y1, 1)):
        for x, d in widths(-X - 8, X + 8, 19):
            h0, h1 = roof_z(x - d / 2), roof_z(x + d / 2); 
            if max(h0, h1) < EAVES + 14: continue
            o = board((x, y + g * rnd(1, 2), EAVES + 6), (x, y + g * 1.5, max(h0, h1) + 2), d - .4, 3.2, (0, 1, 0), 'Grey', .4, .2); [setattr(v.co, 'z', min(v.co.z, (roof_z(v.co.x * 100) + 3) * .01)) for v in o.data.vertices]
    porch(); inside()
def berm(r): # earth that rain and boots have heaped against the stones, with what fell out of the wall lying in it
    cx, cy, hx, hy = 0., (Y0 + Y1) / 2, X + 14, (Y1 - Y0) / 2 + 14; N, V = 180, []; steps_ = ((-8, 17), (4, 14), (13, 8), (26, 3), (42, -2), (64, -16)); P = []
    for i in range(N):
        t = 4 * i / N; k, f = int(t), t - int(t); c = ((hx, -hy), (hx, hy), (-hx, hy), (-hx, -hy)); a, b = Vector((*c[k], 0)), Vector((*c[(k + 1) % 4], 0)); p = a.lerp(b, f); P.append((p, Vector((p.x / hx, p.y / hy, 0))))
    out = lambda p: Vector((max(-1, min(1, p.x / hx)) ** 9, max(-1, min(1, p.y / hy)) ** 9, 0)).normalized()
    for o_, h in steps_:
        for p, _ in P: q = p + out(p) * o_ * (1 + .35 * noise.noise(Vector((p.x / 50, p.y / 50, 2)))); V.append(Vector((q.x + cx, q.y + cy, -62 + h * (1 + .7 * noise.noise(Vector((q.x / 45, q.y / 45, 5)))) + 2.4 * noise.noise(Vector((q.x / 11, q.y / 11, 8))))))
    F = [(k * N + i, k * N + (i + 1) % N, (k + 1) * N + (i + 1) % N, (k + 1) * N + i)[::-1] for k in range(len(steps_) - 1) for i in range(N)]; o = shape('berm', V, F, once('earth', lambda: ph('brown_mud_03', (.74, .70, .62), .25)), [[(V[k][0] / 170, V[k][1] / 170) for k in f] for f in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
    for _ in range(70):
        p, _u = r.choice(P); d = out(p); a = r.uniform(0, 6.3); s = r.uniform(2.5, 9) ** 1.0; fieldstone(p + Vector((cx, cy, 0)) + d * (6 + abs(r.gauss(0, 17))) + Vector((0, 0, -60 + r.uniform(-2, 5))), Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0)), s * 1.3, s, s * .7, r)
    for _ in range(46): p, _u = r.choice(P); d = out(p); clump(p + Vector((cx, cy, 0)) + d * r.uniform(2, 22) + Vector((0, 0, -50 + r.uniform(-3, 2))), Vector((1, 0, 0)), Vector((0, 1, 0)), r.uniform(4, 9), r.uniform(2, 4), r)
def fieldstone(at, w, out, a, b, c, r): # split stone: flat faces, blunt edges
    S = Vector((r.uniform(0, 99), r.uniform(0, 99), 0)); cuts = [(Vector([r.gauss(0, 1) for _ in range(3)]).normalized(), r.uniform(.70, .95)) for _ in range(9)]; ti = r.uniform(-.12, .12); w2 = w * cos(ti) + Vector((0, 0, 1)) * sin(ti); up_ = Vector((0, 0, 1)) * cos(ti) - w * sin(ti)
    def f_(q):
        p = Vector([math.copysign(abs(x) ** .55, x) for x in q])
        for n, d in cuts: k = p.dot(n) - d; p = p - n * k * .92 if k > 0 else p
        p *= 1 + .07 * noise.noise(q * 2.6 + S) + .03 * noise.noise(q * 7 + S); return at + w2 * p.x * a * 1.08 + out * p.y * b + up_ * p.z * c
    k = r.randrange(3); sharp(lump(f_, once(f'stone{k}', lambda: ph('rock_pitted_mossy', ((.60, .585, .55), (.46, .46, .455), (.68, .63, .56))[k], (.62, .7, .5)[k])), (18, 12), tile=1.7), .6)
def porch():
    e = -14.; [board((X + 16 + 17 * (i + .5), -92 + rnd(-3, 3), e), (X + 16 + 17 * (i + .5), 92 + rnd(-3, 3), e), 16, 4.6, (0, 0, 1), 'Grey', .6, .5) for i in range(7)]; [log((X + x, y, -110), (X + x, y, e - 2), 8) for x in (28, 126) for y in (-80, 80)]; [board((X + 14, y, e - 7), (X + 138, y, e - 7), 9, 9, (0, 0, 1), 'Beam', .7, 0) for y in (-80, 0, 80)]
    for i in range(3): board((X + 152 + i * 26, -46, e - 22 * (i + 1) + 1), (X + 152 + i * 26, 46, e - 22 * (i + 1) + 1), 27, 5, (0, 0, 1), 'Grey', .7, .4)
    for s in (-1, 1): board((X + 134, s * 41, e - 10), (X + 228, s * 41, e - 90), 16, 5, (0, s, 0), 'Beam', .6, 0)
    # its roof on two thin trunks: it goes on where the house's one ends
    for s in (-1, 1): log((X + 124, s * 84, e), (X + 124, s * 84, 176), 6)
    log((X + 124, -106, 180), (X + 124, 106, 180), 6.4); a, b = Vector((X + 152, 0, 176)), Vector((X + 34, 0, 214)); way = (b - a).normalized(); up_ = Vector((-way.z, 0, way.x)); up_ = up_ if up_.z > 0 else -up_; L = (b - a).length
    for y in (-88, 0, 88): board(a + Vector((0, y, 8)), b + Vector((0, y, 8)), 7, 8, up_, 'Beam', .6, 0)
    for u, d in widths(0, L, 24): p = a + way * u + up_ * 13.4; board(p + Vector((0, -108, 0)), p + Vector((0, 108, 0)), d - .8, 2.4, up_, 'Grey', .3, .2)
    for q in range(6):
        y = -110 - rnd(0, 6)
        while y < 110: w = rnd(11, 20); c = min(y + w, 111); o = -5 + q * L / 6 + rnd(-1.5, 1); board(a + way * o + up_ * 17.6 + Vector((0, (y + c) / 2, 0)), a + way * min(L, o + L / 6 * 1.6) + up_ * 15.4 + Vector((0, (y + c) / 2, 0)), max(2, c - y), 1.7, up_, 'Shake', .3, .5); y += w + .4
    # the door, open against the wall: boards on two straps
    n = len(parts); [board((0, 4 + i * 16.6 + 8, 1), (0, 4 + i * 16.6 + 8, 186), 16.2, 4, (1, 0, 0), 'Grey', .5, .3) for i in range(5)]; [board((-3.4, 5, z), (-3.4, 86, z), 13, 3, (1, 0, 0), 'Beam', .5, 0) for z in (30, 160)]; board((-3.2, 8, 40), (-3.2, 82, 150), 12, 2.6, (1, 0, 0), 'Beam', .5, 0)
    [box((2.8, 30, z), (.7, 58, 4.6), bare()) for z in (30, 160)]; [bolt((3, y, z), (1, 0, 0), .8) for y in (8, 30, 52) for z in (30, 160)]; pipe(path((2.4, 76, 88), (7.4, 77, 94), (7.4, 77, 106), (2.4, 76, 112), n=4), 1.1, bare(), 8, (.1, 60)); moved(n, T(X + 17, 48, 0, -.10))
    # against the wall: split wood under the window, an axe in its block, a bucket, a basket
    for row in range(4):
        for i in range(15 - row): p = Vector((X + 33, -378 + row * 5 + i * 11.2 + rnd(-1, 1), -53 + 9.4 * row)); a = rnd(0, 6.3); V = [p + Vector((x, cos(a + q) * 6.6, sin(a + q) * 6.2)) for x in (-19 + rnd(-2, 2), 19 + rnd(-2, 2)) for q in (0, 1.9, 3.9)]; solid(V, [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], peeled(), 120); solid(V, [(2, 1, 0), (3, 4, 5)], cut_(), 40)
    log((X + 96, -240, -110), (X + 96, -240, -20), 21); o = one('wooden_axe_03', 2500); put(o, (X + 92, -240, -10), (pi - .5, 0, .6), 1.15)
def drape(cloths, edge, r_): # what reaches beyond the edge of the bed hangs down
    for o in cloths:
        for v in o.data.vertices:
            d = v.co.x * 100 - edge
            if d > 0: a = min(d / 5, pi / 2); h = 5 * (1 - cos(a)) + max(0, d - 5 * pi / 2); v.co.x = (edge + 5 * sin(a) + 1.6 * sin(v.co.y * 14) * min(1, h / 20)) * .01; v.co.z -= h * .01
def inside():
    st = castiron(); b = black_(); cx, cy = -104., -232.
    # flat stones, the stove on its feet, its door hanging open, ash on the stones, the pipe through the roof
    for x, y, w, d in ((-128, -262, 47, 51), (-79, -262, 49, 51), (-128, -210, 47, 52), (-79, -210, 49, 52), (-46, -236, 15, 98)): soften(box((x, y, 1.6), (w - 1.2, d - 1.2, 3.6), once('hearth', lambda: ph('castle_wall_slates', (.60, .58, .55), .4))), .8)
    w, d, h, z = 58., 44., 46., 18.; t = 1.4   # it looks to +X; hollow
    for s in (-1, 1): box((cx, cy + s * (d / 2), z + h / 2), (w, t * 2, h), st); [turned((cx + e * 23, cy + s * 16, 3), [(2.6, 0), (2, 3), (2.6, 15)], st, n=12) for e in (-1, 1)]
    box((cx, cy, z), (w + 2, d + 4, 2.6), st); box((cx - w / 2, cy, z + h / 2), (2.6, d, h), st); soften(box((cx, cy, z + h + 1.4), (w + 8, d + 9, 3.4), st), 1.); fx = cx + w / 2
    round_wall(1, (fx - 2.6, fx), cy - d / 2, cy + d / 2, [(cy - 14, cy + 14, z + 11, z + 35)], (z, z + h), st); box((fx + .4, cy, z + 5.4), (1.4, 18, 4), b)
    n = len(parts); soften(box((1.2, 14, 0), (2.4, 30, 26), st), .7); box((2.8, 14, 0), (1, 20, 16), st); pipe([(2, 25, 0), (6.5, 25, 0), (6.5, 25, -5)], .9, bare(), 8, (.1, 30)); [rod((0, -1, q - 2.4), (0, -1, q + 2.4), 1.3, bare(), 8) for q in (-8, 8)]; moved(n, T(fx + .4, cy - 14.6, z + 23, -1.95))
    ash = once('ash', lambda: ph('concrete_floor_02', (.95, .93, .90), .6)); lump(lambda q: Vector((cx + 4, cy, z + 5)) + Vector((q.x * 22, q.y * 17, max(-.2, q.z) * 8)) * (1 + .2 * noise.noise(q * 2.4)), ash, (22, 10), tile=.8); lump(lambda q: Vector((fx + 14, cy + 2, 3.4)) + Vector((q.x * 13, q.y * 11, max(0, q.z) * 2.6)) * (1 + .3 * noise.noise(q * 2.4)), ash, (20, 8), tile=.8)
    for p, q in (((cx - 12, cy - 9, z + 11), (cx + 20, cy - 3, z + 13)), ((cx - 10, cy + 9, z + 12), (cx + 18, cy + 4, z + 14))): pipe([p, q], 3.4, b, 8, (1, 60), lumps=.12)
    pt = roof_z(cx) + 96; duct([(cx - 12, cy, z + h + 3), (cx - 12, cy, pt)], 7.4, tin()); [hoop((cx - 12, cy, q), 7.4, (0, 0, 1), st, 2.6) for q in (z + h + 5, 150, 226)]; turned((cx - 12, cy, pt - 4), [(8, 0), (15, 3), (15.4, 5), (4, 16)], tin(), n=20); turned((cx - 12, cy, roof_z(cx - 12) + 6), [(26, 0), (24, 14), (9, 24)], tin(), n=20)
    turned((cx + 12, cy - 6, z + h + 3.2), [(9, 0), (11, 2), (11.6, 11), (8, 16), (5, 17.4)], rusty('KettleBlue', (54, 78, 98), .20, 1024, .35), n=24); turned((cx + 12, cy - 6, z + h + 20.4), [(5.4, 0), (4.4, 1.4), (1.2, 2), (1.6, 4)], st, n=16); pipe(path((cx + 21, cy - 6, z + h + 9), (cx + 29, cy - 6, z + h + 13), (cx + 32, cy - 6, z + h + 20), n=5), lambda q: 2.4 - 1.1 * q, rusty('KettleBlue', None, 0), 10, (.1, 60)); pipe([(cx + 12 + 11 * cos(a), cy - 6, z + h + 15 + 14 * sin(a)) for a in [i * pi / 12 for i in range(13)]], .55, bare(), 6, (.1, 30))
    # split wood by the stove
    for i in range(7): y, q = cy - 58 - (i % 3) * 12 - (i // 3) * 5, 8 + (i // 3) * 10; a = rnd(0, 6); V = [Vector((cx - 20 + x, y + cos(a + g) * 6.4, q + sin(a + g) * 5.6)) for x in (rnd(-2, 2), 40 + rnd(-2, 2)) for g in (0, 1.9, 3.9)]; solid(V, [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], peeled(), 120); solid(V, [(2, 1, 0), (3, 4, 5)], cut_(), 40)
    # the bed along the wall, straw under linen, a blanket half on the floor; the crutch beside it
    o = put(one('old_bed_frame', 9000), (-98, 40, 0), (0, 0, 0), 1.02)
    def sag(q): e = Vector([math.copysign(abs(c) ** .3, c) for c in q]); return Vector((-98 + e.x * 41, 40 + e.y * 93, 50 + e.z * 6.4 + 1.8 * noise.noise(Vector((e.x * 2, e.y * 4, e.z))) - 3.4 * math.exp(-((e.x * 1.6) ** 2 + (e.y * 1.3) ** 2))))
    lump(sag, linen(), (44, 22), tile=.6); lump(lambda q: Vector((-98, 114, 61)) + Vector((math.copysign(abs(q.x) ** .5, q.x) * 29, math.copysign(abs(q.y) ** .6, q.y) * 16, q.z * 6.5)) + Vector((0, 0, 1.6 * noise.noise(q * 2.2))), linen(), (32, 18), tile=.5)
    n = len(parts); own('Blanket', (-92, 14, 58.6), pi / 2 + .06, .80); drape(parts[n:], -53, .5); own('BlanketRoll', (-112, 112, 66), 1.4, .7)
    foot, tip = Vector((-34, -74, 0)), Vector((-50, -58, 116)); way = (tip - foot).normalized(); pipe([foot, foot.lerp(tip, .4) + Vector((1.4, 0, 0)), foot.lerp(tip, .72) + Vector((-.8, 1, 0))], lambda q: 2.1 + .4 * q, peeled(), 10, (.4, 90), ends=cut_(), lumps=.06)
    fork = foot.lerp(tip, .72) + Vector((-.8, 1, 0)); side = Vector((.72, .69, 0)); arms = [fork + way * 34 + side * e * 11 for e in (-1, 1)]; [pipe(path(fork - way * 2, fork + way * 14 + side * e * 5, a, n=4), 1.7, peeled(), 9, (.4, 90), ends=cut_(), lumps=.05) for e, a in zip((-1, 1), arms)]; pipe([arms[0] - side * 4, arms[1] + side * 4], 1.9, peeled(), 9, (.4, 90), ends=cut_()); rag = linen(); pipe([arms[0].lerp(arms[1], q) for q in (.12, .5, .88)], lambda q: 4.2 - abs(q - .5) * 1.4, rag, 12, (1, 60), lumps=.16); [lash(a - way * .5, 2.9, side, 3, .5) for a in arms]; board(fork + way * 9 - side * 6, fork + way * 9 + side * 6, 3.4, 2.4, way, 'Beam', .4, 0)
    # the table under the far window: on it a lamp, a mug, a bowl, a strip of bandage; the note lies at (-30, -332)
    top = 76.; [board((x, -446, top - 2), (x, -300, top - 2), q - .4, 4, (0, 0, 1), 'Beam', .7, .15) for x, q in widths(-86, 26, 23)]
    for x in (-74, 14):
        for y in (-434, -314): board((x, y, 0), (x, y, top - 4), 8, 8, (1, 0, 0), 'Beam', .7, 0)
        board((x, -430, top - 10), (x, -318, top - 10), 11, 3.4, (1, 0, 0), 'Beam', .4, 0); board((x, -430, 16), (x, -318, 16), 7, 4, (1, 0, 0), 'Beam', .4, 0)
    [board((-70, y, top - 10), (10, y, top - 10), 11, 3.4, (0, 1, 0), 'Beam', .4, 0) for y in (-436, -312)]
    o = [q for q in scan('vintage_oil_lamp', tris=5000, skip=('flame',))]; [put(q, (-66, -420, top), (0, 0, 0), .62) for q in o]; LAMP[:] = [q for q in o if 'glass' in q.data.materials[0].name]; parts[:] = [q for q in parts if q not in LAMP]; turned((-12, -414, top), [(3.6, 0), (4, .4), (4, 8), (3.7, 8), (3.7, .8), (.1, .8)], rusty('MugTin', (150, 150, 140), .28, 1024), n=20); turned((-58, -352, top), [(5, 0), (11, 3), (13.4, 7), (13, 7), (10.4, 3.6), (4.6, .9), (.1, .8)], cut_(), n=28); pipe([(-57, -353, top + 3), (-46, -340, top + 9)], .7, cut_(), 6, (.2, 60))
    cloth = once('bandage', lambda: ph('rough_linen', (1.5, 1.48, 1.40), .7)); turned((6, -392, top), [(4, 0), (4.4, .6), (4.4, 6.6), (4, 7), (1.2, 7), (1.1, 5.4)], cloth, n=20); q = path((9.6, -390, top + .25), (15, -376, top + .6), (10, -360, top + .25), (17, -346, top + .3), n=5); V = [p + Vector((0, 0, h)) + Vector((3, 1, 0)) * e for p in q for h, e in ((0, -1), (.12, 1))]; F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(q) - 1)]; solid(V, F, cloth, 60); solid([v - Vector((0, 0, .08)) for v in V], [g[::-1] for g in F], cloth, 60)
    turned((58, -372, 40), [(.1, 0), (15.5, 0), (17.4, .8), (17.6, 3.6), (16.6, 4.6), (.1, 4.2)], cut_(), n=32)      # a stool on three legs let into its seat
    for q in (.5, 2.6, 4.7): pipe([(58 + cos(q) * 16.5, -372 + sin(q) * 16.5, 0), (58 + cos(q) * 10, -372 + sin(q) * 10, 41)], lambda t: 1.9 + .5 * t, cut_(), 10, (.3, 60), lumps=.04)
    for q in (.5, 2.6, 4.7): u, v = (Vector((58 + cos(g) * 13.6, -372 + sin(g) * 13.6, 18)) for g in (q, q + 2.095)); pipe([u, v], 1.1, cut_(), 8, (.3, 40))
    log((-128, -372, 0), (-128, -372, 41), 16)   # and a block to sit on
    # a shelf by the door with what a fisherman leaves, pegs with a coat of oilskin and a net, two rods over the beams
    board((-60, 140, 150), (110, 140, 150), 23, 3, (0, 0, 1), 'Beam', .6, .2); [board((x, 128 + 20, 116), (x, 130, 147), 4, 4, (1, 0, 0), 'Beam', .4, 0) for x in (-44, 94)]
    jar_ = once('jarclear', lambda: flat('JarGreen', (.10, .17, .13), .12)); [turned((x, 141, 151.6), [(r_, 0), (r_ + .4, 1), (r_ + .4, h_), (r_ * .7, h_ + 3), (r_ * .7, h_ + 5)], jar_ if i % 2 else rusty('TinOld', (128, 118, 92), .45, 1024), n=18) for i, (x, r_, h_) in enumerate(((-46, 5, 13), (-31, 4.4, 9), (-17, 5.4, 15), (2, 4.6, 10), (16, 5, 12)))]; put(one('wicker_basket_01', 5000), (74, 141, 151.6), (0, 0, .1), .9); put(one('wooden_bucket_02', 3000), (118, 108, 0), (0, 0, .6), .62)
    for y in (74, 98, 122): pipe([(148, y, 158), (136, y, 162)], 1.5, cut_(), 8, (.2, 40))
    cork = once('cork', lambda: ph('rough_linen', (1.05, .74, .42), .1)); P = lambda i, j: Vector((137 - 2.4 * sin(i * .9 + j * .3) - .004 * j * j, 98 + (i - 12) * (2.05 - .035 * j) + 1.2 * sin(j * .5), 160.6 - 5.5 * abs(sin((i - 12) * pi / 11.7)) * (1 - j / 40) - j * 4.7))      # over its three pegs
    net(P, 24, 22, .24, cord('NetOld', (.40, .35, .25)), .03)
    for j, r_ in ((0, 1.), (22, .8)): pipe([P(i, j) for i in range(0, 25)], r_, cord('NetRope', (.46, .39, .27)), 8, (.2, 20))      # the rope it hangs by, and the one along its foot
    for i in (3, 6, 9, 15, 18, 21): a = P(i, 0); w = (P(i + 1, 0) - P(i - 1, 0)).normalized(); turned(a - w * 3.4, [(1.1, .8), (2.7, 1.1), (3.1, 3.4), (2.7, 5.7), (1.1, 6)], cork, w, 16)      # cork floats, threaded on the upper one
    for k_ in (0, 1): a = Vector((-96 + k_ * 14, -330, EAVES + 17)); pipe([a, a + Vector((6, 165, 2)), a + Vector((3, 340, 3))], lambda q: 1.7 - 1.2 * q, cut_(), 7, (.2, 90))
    # herbs drying on the beam
    green = [once(f'herb{i}', lambda c=c: flat(f'Herb{i}', c, .95)) for i, c in enumerate(((.13, .13, .055), (.17, .14, .07), (.10, .115, .05)))]
    for x in (34, 48, 63, 79):
        lash((x, -160, EAVES - 9), 1.5, (0, 0, 1), 2, .35); pipe([(x, -160, EAVES - 9), (x, -160, EAVES + 2)], .3, cord(), 5)
        for _ in range(26): a, l = rnd(0, 6.3), rnd(13, 25); t = Vector((cos(a), sin(a), 0)) * rnd(1.5, 6.4); q = [Vector((x, -160, EAVES - 6)), Vector((x, -160, EAVES - 9)) + t * .12, Vector((x, -160, EAVES - 9 - l * .55)) + t * .5, Vector((x, -160, EAVES - 9 - l)) + t]; m = random.choice(green); pipe(q, .22, m, 3, (.1, 30)); [solid([p + Vector((rnd(-2, 2), rnd(-2, 2), rnd(-2, 2))) for _ in range(3)], [(0, 1, 2), (2, 1, 0)], m) for p in (q[2], q[2].lerp(q[3], .5), q[3], q[3])]

@piece('LakeHousePanes')
def f(): # the glass alone, with the origin of the house: so the house itself can be Nanite
    if not PANE: pieces['LakeHouse'](); parts.clear()
    [shape('pane', q, [(0, 1, 2, 3)], once('pane', window_glass), [[(0, 0), (1, 0), (1, 1), (0, 1)]]) for q in PANE[:3]]
    for q in LAMP: q.data.materials.clear(); q.data.materials.append(once('pane', window_glass)); parts.append(q)      # and that of the lamp on the table

@piece('LakeWinch')
def f(): # one stands at the crank and hauls the cart in over the water; the small gear has lost four of its teeth
    for k in range(4): mats[f'peeled{k}'] = ph('bark_brown_02', ((.98, .93, .86), (.82, .78, .72), (1.10, 1.06, .99), (.88, .82, .74))[k], (.80, .75, .85, .7)[k])   # out in the rain: grey
    for s in (-1, 1): log((-150, s * 52, 4), (120, s * 52, 4), 12); log((-70, s * 52, 6), (-10, s * 52, 132), 9); log((62, s * 52, 6), (6, s * 52, 132), 9); log((-34, s * 52, 66), (28, s * 52, 66), 7)
    [log((x, -78, 20), (x, 78, 20), 9) for x in (-128, 96)]; log((-2, -74, 136), (-2, 74, 136), 9); st, g = rusty('WinchIron', (74, 84, 80), .62, 1024), bare()
    # the drum with its cable, on an axle in two bearings
    c = Vector((-2, 0, 84)); rod(c + Vector((0, -86, 0)), c + Vector((0, 78, 0)), 3.2, g, 14); turned(c + Vector((0, -34, 0)), [(27, 0), (27, 3), (15, 3.2), (15, 64.8), (27, 65), (27, 68)], st, (0, 1, 0), 32); [turned(c + Vector((0, s * 52 - 6, 0)), [(8, 0), (8, 12)], st, (0, 1, 0), 14) for s in (-1, 1)]
    q = [c + Vector((cos(a) * (16.4 + (1.9 if a > 88 else 0)), -29 + (a * 1.95 / (2 * pi) if a <= 88 else (176 - a) * 1.95 / (2 * pi)), sin(a) * (16.4 + (1.9 if a > 88 else 0)))) for a in [i * pi / 9 for i in range(int(88 / pi * 9) + 60)]]; e = q[-1]; cab = rusty('Cable', (70, 66, 60), .5, 1024); pipe(q, 1., cab, 6, (.1, 40))
    pipe(path(e, e + Vector((40, 2, -8)), (150, -8, 30), (230, -14, 6), (330, -20, 3), n=6), 1., cab, 6, (.1, 40))
    # the great wheel and the pinion, teeth round them
    def gear(at, r, n, wide, gone=(), spokes=6):
        at = Vector(at); prof = 2 * pi * r / n; m = len(parts); [pipe([at + Vector((cos(a) * (r - 4), y, sin(a) * (r - 4))) for a in [i * 2 * pi / 40 for i in range(41)]], 3.2, st, 6, (.2, TILE_), flat_=1.) for y in (-wide * .28, wide * .28)]; turned(at + Vector((0, -wide / 2 - 1, 0)), [(6, 0), (6, wide + 2)], st, (0, 1, 0), 16)
        for i in range(n):
            a = 2 * pi * i / n; o = box((0, 0, 0), (5.5 if i not in gone else 1.4, wide, prof * .5), st if i not in gone else g); o.data.transform(Matrix.Translation((at + Vector((cos(a) * (r + (1.6 if i not in gone else -.6)), 0, sin(a) * (r + (1.6 if i not in gone else -.6))))) * .01) @ Matrix.Rotation(-a, 4, 'Y'))
        for i in range(spokes): a = 2 * pi * i / spokes + .2; u = Vector((cos(a), 0, sin(a))); o = box((0, 0, 0), (r - 8, wide * .5, 5), st); o.data.transform(Matrix.Translation((at + u * (r / 2)) * .01) @ Matrix.Rotation(-a, 4, 'Y'))
    TILE_ = 250.; gear(c + Vector((0, 70, 0)), 39, 44, 7); p = c + Vector((-46.5, 70, 14)); gear(p, 9.4, 11, 8, (2, 3, 4, 5), 0); rod(p + Vector((0, -128, 0)), p + Vector((0, 24, 0)), 2.6, g, 12); [log((-49, s * 52, 60), (-49, s * 52, 104), 6) for s in (-1, 1)]; [turned(p + Vector((0, y, 0)), [(6, 0), (6, 10)], st, (0, 1, 0), 14) for y in (-127, -23)]
    a = p + Vector((0, 24, 0)); pipe([a, a + Vector((-20, 2, 30))], 2.2, g, 10, (.1, 60)); rod(a + Vector((-20, 2, 30)), a + Vector((-20, 34, 30)), 1.6, g, 10); turned(a + Vector((-20, 8, 30)), [(2.4, 0), (2.9, 6), (2.9, 18), (2.4, 24)], cut_(), (0, 1, 0), 14)
    # teeth that broke off, in the grass; a pan for grease
    [box((-60 + rnd(-24, 24), 72 + rnd(-12, 16), 1.6), (5.5, 8, 3), st, (rnd(-.4, .4), rnd(-.3, .3), rnd(0, 3))) for _ in range(4)]; turned((-100, 34, 16.5), [(8, 0), (9, .6), (9.6, 9), (9.2, 9), (8.6, 1.4), (.1, 1.4)], rusty('TinOld', (128, 118, 92), .45, 1024), n=20)

if __name__ == '__main__': run(('Lake',))
