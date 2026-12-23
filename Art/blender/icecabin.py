"""The wagon of the ice station, hollow: the bunk Rauf lay on, the cord he could shut the door with, the set he spoke into, the medicine box Nigar opened after him.
  python Art/blender/icecabin.py [-- names]      after Tools/fetch_polyhaven.py and `git lfs pull` of GX_Blanket; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
IceCabin stands as the closed one of places.py did: same foot, same outside, its door and steps to +X, the origin on the ground in its middle; the floor inside is at 100. IceCabinDoor
has its origin at the foot of its hinge, which is at (306, -43, 102) of the wagon here, (306, 43, 102) in Unreal; it swings outwards. Our own shapes under CC0 photographs; box, stool
and radio are Poly Haven's (CC0). X forward, Y left, Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lakehouse import *
from places import snow_, yellow, white_
from power import grey, rubber
pieces.clear()

L, W, H, Z = 620., 250., 250., 96.; D, HX, HY = L / 2, L / 2 - 4, -43.
CR = 16.                                                          # the round of its long edges
SPOTS = {s: [-D + (i + .5) * 62 for i in range(10) if i % 2 == (1 if s > 0 else 0)] for s in (1, -1)}   # windows, as they were
orange, lining, below, lino_, blue = (lambda: rusty('Orange', (176, 74, 30), .30)), (lambda: rusty('LiningIn', (188, 184, 166), .07, 1024, .55)), (lambda: rusty('LiningLow', (96, 112, 118), .10, 1024, .55)), (lambda: rusty('LinoIce', (88, 78, 64), .20, 1024, .6)), (lambda: once('nylon', lambda: ph('rough_linen', (.20, .40, .72), .30)))

def carry(n, M): [o.data.transform(M) for o in parts[n:]]
def outline(r_, inset): # half the cross-section, from the middle of the floor round to the middle of the roof
    w, h = W / 2 - inset, H / 2 - inset; q = [(0, -h)]
    for a0, cy, cz in ((-pi / 2, w - r_, -h + r_), (0, w - r_, h - r_)): q += [(cy + cos(a0 + t) * r_, cz + sin(a0 + t) * r_) for t in [pi / 2 * i / 5 for i in range(6)]]
    return q + [(0, h)]
def corners(): # floor, roof and the round edges, outer and inner skin; the upright sides are walls with windows
    out, inn = outline(CR, 0), outline(CR - 8, 8); zc = Z + H / 2; m = [orange(), lining()]
    for s in (1, -1):
        for q, mat, flip in ((out, m[0], False), (inn, m[1], True)):
            for i in range(len(q) - 1):
                if i == 6: continue     # the side
                (y0, z0), (y1, z1) = q[i], q[i + 1]; V = [(x, s * y, zc + z) for x in (-D, D) for y, z in ((y0, z0), (y1, z1))]; f = (0, 2, 3, 1) if (s > 0) != flip else (1, 3, 2, 0); o = solid(V, [f], mat); o.data.polygons.foreach_set('use_smooth', [0 < i % 6 < 6 and i not in (0, len(q) - 2)])
def end(x0, x1, door): # one end wall
    zc = Z + H / 2; q = outline(CR, 0)
    for s in (1, -1):
        P = [(s * y, zc + z) for y, z in q]
        if door: P = [(s * 45, Z)] + P[1:-1] + [(s * 45, Z + H)]
        for x, mat, up in ((x1, orange(), 1), (x0, lining(), -1)) if x1 > 0 else ((x1, lining(), 1), (x0, orange(), -1)): V = [(x, y, z) for y, z in P]; f = tuple(range(len(V))); solid(V, [f if (s > 0) == (up > 0) else f[::-1]], mat)
    if door: slab((x0, x1), (-45, 45), (Z + 200, Z + H), orange(), 250); slab((x0, x1), (-45, 45), (Z, Z + 6), orange(), 250)
def pane_(x, s): # a small double window in a rubber seal, ice in its corners
    m = len(parts); w, h = 40, 50
    for a, t in ((1.6, 5), (-9, 3)): [soften(box((a, e * (w / 2 + 1.6), 0), (t, 5.4, h + 8.6), rubber()), 1.) for e in (-1, 1)]; [soften(box((a, 0, e * (h / 2 + 1.6)), (t, w - 2, 5.4), rubber()), 1.) for e in (-1, 1)]
    a, b = w / 2, h / 2; shape('pane', [(-2, -a, -b), (-2, a, -b), (-2, a, b), (-2, -a, b)], [(0, 1, 2, 3)], once('pane', window_glass), [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    ice = crust(); r = random.Random(int(x) + s * 7); V, F = [], []
    for c in range(4): # the corners frozen over
        y0, z0 = ((-a, -b), (a, -b), (a, b), (-a, b))[c]; sy, sz = -math.copysign(1, y0), -math.copysign(1, z0); k = len(V); n = 9; V.append((-2.6, y0, z0))
        for i in range(n + 1): t = pi / 2 * i / n; q = r.uniform(5, 11) * (1.25 if c < 2 else .8); V.append((-2.6, y0 + sy * cos(t) * q, z0 + sz * sin(t) * q))
        for i in range(n): F += [(k, k + 1 + i, k + 2 + i), (k + 2 + i, k + 1 + i, k)]
    solid(V, F, ice, 60); carry_(m, x, s)
def carry_(m, x, s):
    M = Matrix.Translation((x * .01, s * W / 2 * .01, (Z + 154) * .01)) @ Matrix.Rotation(s * pi / 2, 4, 'Z'); [o.data.transform(M) for o in parts[m:]]

@piece('IceCabin')
def f():
    corners(); end(-D, -D + 8, False); end(D - 8, D, True); n = 10
    for s in (1, -1):
        hs = [(x - 20, x + 20, Z + 129, Z + 179) for x in SPOTS[s]]; a, b = sorted((s * (W / 2 - 4), s * W / 2)); round_wall(0, (a, b), -D + .6, D - .6, hs, (Z + CR, Z + H - CR), orange()); a, b = sorted((s * (W / 2 - 8), s * (W / 2 - 4))); round_wall(0, (a, b), -D + .6, D - .6, hs, (Z + 92, Z + H - CR), lining()); round_wall(0, (a, b), -D + .6, D - .6, [], (Z + CR, Z + 92), below())
        y = s * (W / 2 - 9.4); box((0, y, Z + 92), (L - 18, 3, 4), grey()); [pane_(x, s) for x in SPOTS[s]]
        for i in range(1, n): x = -D + i * L / n; soften(box((x, s * (W / 2 + 1.2), Z + H / 2), (9, 2.6, H - 2 * CR + 8), orange()), .8); soften(box((x, s * (W / 2 - 8.6), Z + H / 2), (5, 1.4, H - 2 * CR), lining()), .4)
    [box((-D + i * L / n, 0, Z + H + 1), (9, W - 2 * CR + 4, 2.6), orange()) for i in range(1, n)]; slab((-D + 8, D - 8), (-W / 2 + 9, W / 2 - 9), (Z + 5, Z + 9), lino_(), 250)
    # legs, sills, braces
    for x in (-L * .4, 0, L * .4):
        for s in (-1, 1): rod((x, s * 96, -40), (x, s * 88, Z + 1), 6, bare(), 10); turned((x, s * 96, -3), [(24, 0), (24, 4), (9, 7)], bare(), n=16)
        rod((x, -96, 8), (x, 88, Z - 6), 2.4, bare(), 6)
    [box((0, s * 88, Z - 8), (L - 30, 10, 18), bare()) for s in (-1, 1)]
    # the frame of the door, a landing, steps
    for s in (-1, 1): soften(box((D - 3, s * 47.5, Z + 103), (16, 5.4, 204), rubber()), 1.4)
    soften(box((D - 3, 0, Z + 202), (16, 100, 5.4), rubber()), 1.4); box((D - 4, 0, Z + 7), (14, 90, 3), bare())
    box((D + 60, 0, Z - 2), (112, 150, 4), bare()); [rod((D + 108, s * 70, -40), (D + 108, s * 70, Z + 104), 2.6, yellow(), 8) for s in (-1, 1)]; [rod((D + 8, s * 70, h), (D + 108, s * 70, h), 1.9, yellow(), 8) for s in (-1, 1) for h in (Z + 54, Z + 104)]
    for i in range(4): box((D + 128 + i * 25, 0, Z - 22 - i * 22), (26, 96, 3), bare())
    for s in (-1, 1): box((D + 165, s * 50, Z - 48), (math.hypot(110, 96) + 14, 3, 16), bare(), (0, .72, 0))
    # the flue, the aerial, the dish, the heater's box, drums
    turned((-190, 50, Z + H - 8), [(12, 0), (12, 68), (18, 70), (18, 74), (9, 86)], bare(), n=16); rod((-250, -80, Z + H - 2), (-250, -80, Z + H + 330), 3, grey(), 8); [rod((-295, -80, Z + H + h), (-205, -80, Z + H + h), 1.2, grey(), 6) for h in (310, 270, 230)]; [pipe([(-250, -80, Z + H + 300), p], .5, bare(), 5, (.1, 30)) for p in ((-60, 90, Z + H), (-290, 110, Z + H), (-30, -110, Z + H))]
    turned((180, -40, Z + H + 40), [(4, 0), (30, 6), (52, 20), (60, 30), (58, 30), (50, 21), (28, 8), (2, 2)], white_(), (.7, -.5, .6), 32); rod((180, -40, Z + H), (180, -40, Z + H + 44), 3.4, bare(), 8); box((-60, -W / 2 - 24, Z + 64), (110, 46, 84), grey()); [box((-60, -W / 2 - 47.6, Z + 34 + i * 9), (92, 1.6, 2), bare(), (.7, 0, 0)) for i in range(8)]
    for x, y, a, t in ((-120, 210, 0, 0), (-60, 224, .6, 0), (-90, 270, 1.1, 1.5)): o = middle(one('barrel_03', 4000), (.5, .5, .5)); s = 88 / (o.dimensions.z * 100); put(o, (x, y, 36 if not t else 20), (t, 0, a), s)
    snow(); canopy(); within()
def crust(): # clean snow, blown hard: its own even white and only the grain of the photograph
    def make():
        a = cloud(512, 1.8, seed=6)[..., None]; g_ = photo('snow_02', 'Diffuse', 512).mean(-1, keepdims=True); g_ = np.clip((g_ - g_.mean()) * .35, -.05, .05); return surface('SnowCrust', picture(save((np.array([.80, .84, .89], 'f') * (.93 + .10 * a) + g_).clip(0, 1), 'snowcrust_c.jpg')), picture(SRC / 'snow_02/snow_02_nor_gl.jpg', data=True), k=.75, bump=1.3)
    return once('crust', make)
def snow(): # on the roof; and what the wind has carried in at the door
    N, V, F = 200, [], []; hx, hy, c_ = D + 2, W / 2 - 1, 22.; top = lambda x, y: Z + H + 21 + 9 * noise.noise(Vector((x / 105, y / 80, 5))) + 2.2 * noise.noise(Vector((x / 26, y / 26, 1))) + 7 * noise.noise(Vector((x / 240, 2, 2)))
    def rim(t): # round the roof: a rectangle with round corners, and which way is out
        a = 2 * pi * t; k = max(abs(cos(a)) / hx, abs(sin(a)) / hy); x, y = cos(a) / k, sin(a) / k; ix, iy = max(-hx + c_, min(hx - c_, x)), max(-hy + c_, min(hy - c_, y)); d = Vector((x - ix, y - iy, 0)); d = d.normalized() if d.length > .01 else Vector((1, 0, 0)); return Vector((ix, iy, 0)) + d * c_, d
    for k_ in (0., .3, .6, .82, 1.):
        for i in range(N): p, d = rim(i / N); q = (p - d * 30) * k_; V.append(Vector((q.x, q.y, top(q.x, q.y))))
    for g_, h_ in ((-.6, -.01), (.5, -.03), (.92, -.10), (1., -.34), (.94, -.66), (.8, -.90), (.3, -1.), (-1.2, -.98)): # its thick edge: hangs over here, has broken off there, and turns under
        for i in range(N):
            p, d = rim(i / N); e = noise.noise(Vector((p.x / 46, p.y / 46, 9))); br_ = float(ramp(noise.noise(Vector((p.x / 70, p.y / 70, 3))), .22, .34)); o_ = (9 + 13 * e) * (1 - br_) - 13 * br_; T_ = (24 + 15 * e) * (1 - br_) + 19 * br_; q = p + d * (o_ if g_ == 1. else o_ - (1 - max(g_, -1.2)) * (7 * (1 - br_) + 3 * br_)); z = top(q.x, q.y) + h_ * T_; V.append(Vector((q.x, q.y, z)) + (d * 2.6 + Vector((0, 0, 1.2))) * noise.noise(Vector((q.x / 8, q.y / 8, z / 7))) + d * 3 * noise.noise(Vector((q.x / 21, q.y / 21, z / 12))))
    F = [(k_ * N + i, (k_ + 1) * N + i, (k_ + 1) * N + (i + 1) % N, k_ * N + (i + 1) % N) for k_ in range(len(V) // N - 1) for i in range(N)]; o = shape('snow', V, F, crust(), [[((V[k][0] + .5 * V[k][2]) / 150, (V[k][1] + .6 * V[k][2]) / 150) for k in f_] for f_ in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
    r = random.Random(12); ice = once('icicle', lambda: flat('Icicle', (.62, .74, .80), .08))
    for i in range(64): # icicles in rows where it dripped, none over the door
        p, d = rim(r.choice((.21, .27, .30, .71, .78, .83)) + r.gauss(0, .014))
        if p.x > D - 20 and p.y < 60: continue
        l = r.uniform(5, 30) * r.random() + 4; a = Vector((p.x, p.y, Z + H - 8)) + d * 3; pipe([a, a + Vector((rnd(-.4, .4), 0, -l * .5)), a + Vector((rnd(-.8, .8), 0, -l))], lambda t, l=l: (1.0 + l * .035) * (1 - t) ** .7 + .12, ice, 7, (.1, 60), lumps=.12)
    V, F = [], []; n, m = 30, 14
    for i in range(n + 1):
        for j in range(m + 1): u, v = i / n, j / m * 2 - 1; x = D - 9 - u * 175; w = 44 + 42 * u + 9 * noise.noise(Vector((u * 4, 7, 0))); y = max(-W / 2 + 10, min(W / 2 - 10, 14 * u + v * w)); h = 15 * (1 - u) ** 1.3 * (1 - abs(v) ** 2.4) * (1 + .5 * noise.noise(Vector((x / 40, y / 30, 2)))) ; V.append((x, y, Z + 8.6 + h - (1.2 if h < .8 else 0)))
    F = [(i * (m + 1) + j, i * (m + 1) + j + 1, (i + 1) * (m + 1) + j + 1, (i + 1) * (m + 1) + j) for i in range(n) for j in range(m)]; o = shape('drift', V, F, crust(), [[(V[k][0] / 200, V[k][1] / 200) for k in f_] for f_ in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
def canopy(): # the blue canopy: one end frozen to the roof, the cloth hangs over the corner beside the door; its cord goes in, to the bunk
    # thin cloth let fall over the edge of the roof by Blender itself, so that its folds are real ones
    n, m, S_ = 92, 46, .01; V = []
    for i in range(n + 1):
        for j in range(m + 1): u, v = i / n, j / m; w = 128 - 34 * (1 - u) ; V.append((D - 118 + u * (238 + 50 * noise.noise(Vector((v * 3.1, 4, 4))) + 14 * noise.noise(Vector((v * 14, 4, 4)))), 74 + (v - .5) * w + 3 * sin(v * 17) * (1 - u), Z + H + 39 + (4 * sin(v * 29 + 1.5 * sin(v * 7) + u * 2) + 2 * sin(v * 13 + 1)) * (1 - .6 * u) + 2 * noise.noise(Vector((u * 7, v * 5, 2)))))
    k = m + 1; F = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(n) for j in range(m)]   # torn off unevenly at its low end
    sc = bpy.context.scene; me = bpy.data.meshes.new('cloth'); me.from_pydata([[c * S_ for c in q] for q in V], [], F); co = bpy.data.objects.new('cloth', me); sc.collection.objects.link(co); pin = co.vertex_groups.new(name='pin'); pin.add([q for q in range(len(V)) if q // k < 8], 1., 'REPLACE'); hard = []
    for a, b in (((-D, -W / 2 - 1, Z - 20), (D + 9, W / 2 + 9, Z + H + 30)),):
        c = [(a[0] if x < 0 else b[0], a[1] if y < 0 else b[1], a[2] if z < 0 else b[2]) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; hm = bpy.data.meshes.new('hard'); hm.from_pydata([[q * S_ for q in p] for p in c], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); h = bpy.data.objects.new('hard', hm); sc.collection.objects.link(h); bv = h.modifiers.new('b', 'BEVEL'); bv.width = .07; bv.segments = 4; h.modifiers.new('c', 'COLLISION'); h.collision.thickness_outer = .012; h.collision.cloth_friction = 25; hard.append(h)
    md = co.modifiers.new('cloth', 'CLOTH'); q = md.settings; q.quality = 14; q.mass = .02; q.tension_stiffness = q.compression_stiffness = 60; q.shear_stiffness = 20; q.bending_stiffness = .02; q.air_damping = .4; q.vertex_group_mass = 'pin'; md.collision_settings.distance_min = .012; md.collision_settings.use_self_collision = True; md.collision_settings.self_distance_min = .008; md.point_cache.frame_start, md.point_cache.frame_end = 1, 170
    for f_ in range(1, 171): sc.frame_set(f_)
    ev = co.evaluated_get(bpy.context.evaluated_depsgraph_get()); V = [tuple(c * 100 for c in p.co) for p in ev.data.vertices]
    tips = sorted(V[n * k:], key=lambda p: p[2])[:12:11]   # where its cords are sewn on
    for o in [co, *hard]: bpy.data.objects.remove(o)
    sc.frame_set(1); uv = lambda f_: [((q // k) / n * 3.3, (q % k) / m * 1.3) for q in f_]; nn = [Vector() for _ in V]
    for f_ in F:
        w = (Vector(V[f_[1]]) - Vector(V[f_[0]])).cross(Vector(V[f_[3]]) - Vector(V[f_[0]])).normalized()
        for q in f_: nn[q] += w
    for P, G in ((V, F), ([Vector(p) - w.normalized() * .35 for p, w in zip(V, nn)], [f_[::-1] for f_ in F])): o = shape('canopy', P, G, blue(), [uv(f_) for f_ in G]); o.data.polygons.foreach_set('use_smooth', [True] * len(G))
    print('canopy', [round(min(p[c] for p in V)) for c in range(3)], [round(max(p[c] for p in V)) for c in range(3)])
    for x, y, r in ((D - 112, 66, 62), (D - 62, 104, 30), (D - 74, 44, 22)): lump(lambda q, x=x, y=y, r=r: Vector((x, y, Z + H + 15)) + Vector((q.x * r, q.y * r * .7, max(0, q.z) * 24)) * (1 + .3 * noise.noise(q * 1.7 + Vector((x, 0, 0)))), crust(), (20, 10))
    w = once('cordwhite', lambda: acg('Rope001', (1.25, 1.35, 1.5), .75)); f_ = Z + 9
    for d in (0, 1): pipe(path(tips[d], (D + 14, 26 + d * 6, Z + 128), (D + 2, 35 + d * 2, Z + 101 - d * 3), (D - 60, 22 - d * 2, Z + 82 - d * 12), (60, -14 - d * 5, Z + 72 - d * 15), (-104, -40, Z + 86), n=8), .55, w, 6, (.3, 9))
    lash((-107, -41, Z + 86), 3.1, (0, 0, 1), 3, .55); pipe(path((-107, -38, Z + 85), (-100, -30, Z + 70), (-104, -26, Z + 48), (-98, -30, Z + 40), n=5), .55, w, 6, (.3, 9))
def within():
    f_ = Z + 9; g, wd = grey(), 'Beam'; steel = rusty('BunkGrey', (120, 128, 128), .16, 1024)
    # the double bunk in the far corner
    x0, x1, y0, y1 = -298., -107., -114., -41.
    for x in (x0, x1):
        for y in (y0, y1): rod((x, y, f_), (x, y, f_ + 176), 2.3, steel, 12)
        [rod((x, y0, f_ + z), (x, y1, f_ + z), 1.6, steel, 8) for z in (36, 62, 128, 150, 174)]
    for z in (36, 128):
        for y in (y0, y1): box(((x0 + x1) / 2, y, f_ + z), (x1 - x0, 2.6, 6), steel)
        [box((x0 + 10 + i * 19, (y0 + y1) / 2, f_ + z), (7, y1 - y0 - 3, 1.4), steel) for i in range(10)]
        def tick(q, z=z): e = Vector([math.copysign(abs(c) ** .3, c) for c in q]); return Vector(((x0 + x1) / 2 + e.x * 93, (y0 + y1) / 2 + e.y * 35, f_ + z + 7.4 + e.z * 6 + 1.6 * noise.noise(Vector((e.x * 4, e.y * 2, e.z + z))) - (3 * math.exp(-((e.x * 1.4) ** 2 + (e.y * 1.4) ** 2)) if z < 99 else 0)))
        lump(tick, linen(), (44, 20), tile=.6)
    rod((x1, y1 - 8, f_ + 150), (x1 + .1, y1 - 40, f_ + 150), 1.4, steel, 8); [rod((x1 + 3, y1 - 22 - 16, f_ + z), (x1 + 3, y1 - 6, f_ + z), 1.3, steel, 8) for z in (60, 86, 112)]
    n = len(parts); own('Blanket', (-186, -76, f_ + 52), .05, .80); drape_y(parts[n:], -40, f_ + 52); lump(lambda q: Vector((-276, -78, f_ + 57)) + Vector((math.copysign(abs(q.x) ** .6, q.x) * 16, math.copysign(abs(q.y) ** .5, q.y) * 29, q.z * 6)), linen(), (28, 16), tile=.5)
    # two snapped boards and a strip of canopy: the first splint
    [board((-150 + i * 9, -58 + i * 3, f_ + 55.4 + i * .3), (-196 + i * 8, -66 + i * 5, f_ + 56), 5, 1.5, (0, 0, 1), wd, .3, .4) for i in range(2)]; [lash((-172 + e, -60.6, f_ + 56), (4.6, 4.6), (1, .16, 0), 2, .5) for e in (-14, 14)]
    # the heater under its flue, dead; a pan of ice on it
    box((-190, 50, f_ + 2), (62, 58, 4), bare()); soften(box((-190, 50, f_ + 36), (44, 40, 64), castiron()), 2); [box((-167.6, 50, f_ + 18 + i * 7), (1.6, 30, 3), black_(), (0, .5, 0)) for i in range(5)]; duct([(-190, 50, f_ + 66), (-190, 50, Z + H - 6)], 8, tin()); [hoop((-190, 50, q), 8, (0, 0, 1), castiron(), 2.6) for q in (f_ + 70, f_ + 150)]; turned((-190, 50, Z + H - 12), [(18, 0), (18, 1.6)], castiron(), n=24)
    turned((-176, 38, f_ + 68), [(7, 0), (8, .6), (8.6, 9), (8.2, 9), (7.4, 1.6), (.1, 1.6)], rusty('TinOld', (128, 118, 92), .45, 1024), n=22); turned((-176, 38, f_ + 72), [(7.9, 0), (7.9, 2.4)], crust(), n=22)
    # the radio's table under the windows; the microphone was laid on the floor
    tx0, tx1, ty0, ty1, top = -96., 74., 56., 115., f_ + 76.; [board((tx0, y, top - 1.6), (tx1, y, top - 1.6), q - .3, 3.2, (0, 0, 1), wd, .5, .1) for y, q in widths(ty0, ty1, 20)]; [rod((x, y, f_), (x, y, top - 3), 1.9, steel, 10) for x in (tx0 + 5, tx1 - 5) for y in (ty0 + 5, ty1 - 4)]; [rod((x, ty0 + 5, f_ + 14), (x, ty1 - 4, f_ + 14), 1.3, steel, 8) for x in (tx0 + 5, tx1 - 5)]
    for q in scan('vintage_radio_transceiver', tris=15000, skip=('antenna', 'cable', 'microphone_plug', 'speaker_plug', 'morse_key_plug')):
        if 'microphone' in q.name: middle(q, (.5, .5, 0)); put(q, (-20, 14, f_ + 8.4), (pi / 2, 0, .9), 1.5)
        else: put(q, (-34, 88, top), (0, 0, 0), 1.5)
    pipe(path((-22, 70, top + 9), (-16, 54, top - 6), (-14, 52, f_ + 34), (-6, 44, f_ + 1), (6, 28, f_ + .8), (-6, 18, f_ + 1.6), n=6), .5, rubber(), 6, (.1, 30))
    leaf_((38, 86, top + .4), 21, 29.7, -1.6, once('note', lambda: flat('SheetPlain', (.52, .49, .40), .9)), curl_=1.4); turned((60, 104, top), [(3.6, 0), (4, .4), (4, 8), (3.7, 8), (3.7, .8), (.1, .8)], rusty('MugTin', (150, 150, 140), .28, 1024), n=20)
    o = put(one('metal_stool_01', 4000), (0, 0, 0)); k = 45 / (o.dimensions.z * 100); o.data.transform(Matrix.Translation((.22, .28, (f_) * .01)) @ Matrix.Diagonal((.92, .92, k, 1)))
    # the medicine box: open on the seat across from it, a torn wrapper, a grey sock, an orange thread on it
    sx0, sx1 = 6., 190.; slab((sx0, sx1), (-115, -72), (f_, f_ + 40), below(), 250); [board((sx0 - 1, y, f_ + 42), (sx1 + 1, y, f_ + 42), q - .3, 3.4, (0, 0, 1), wd, .5, .1) for y, q in widths(-115, -69, 23)]; [box((sx0 + 46 + i * 92, -71.6, f_ + 21), (80, 1, 30), below()) for i in range(2)]; [box((sx0 + 46 + i * 92, -70.6, f_ + 30), (12, 1.4, 2.4), bare()) for i in range(2)]
    for q in scan('medical_box'):
        if 'lid' in q.name or 'latch_rings' in q.name: q.data.transform(Matrix.Translation((0, .172, .066)) @ Matrix.Rotation(-1.75, 4, 'X') @ Matrix.Translation((0, -.172, -.066)))
        put(q, (60, -96, f_ + 43.8), (0, 0, pi), .8)
    paper = once('wrap', lambda: flat('WrapPaper', (.55, .52, .44), .85)); [leaf_((92 + i * 7, -90 + i * 6, f_ + 44.1 + i * .3), 11, 14, .5 + i * 1.3, paper, curl_=3.4) for i in range(3)]
    wool = once('wool', lambda: ph('rough_linen', (.42, .42, .44), .7))
    for x, y, a in ((122, -92, .3), (141, -86, -.4)): u, v = Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0)); c = Vector((x, y, f_ + 45.6)); pipe(path(c - v * 13, c - v * 3 + u * .4, c + v * 4, c + v * 8 + u * 5, c + v * 9 + u * 14, n=5), lambda q: 4.4 - 1.5 * max(0, q - .8) * 5 * .5, wool, 12, (1, 40), flat_=.42)
    pipe(path((116, -96, f_ + 47.9), (119, -91, f_ + 48.6), (123, -92, f_ + 48), (124, -87, f_ + 48.5), n=5), .22, once('orange', lambda: flat('ClothOrange', (.62, .17, .03), .85)), 5, (.1, 20))
    # lockers by the door, hooks with a coat of the crew, a shelf with tins, a lamp in the roof, a chart of the winds
    cab, dk = rusty('LockerBlue', (92, 108, 112), .24, 1024, .55), once('dark', lambda: flat('Hollow', (.008, .008, .009), .9)); fy = 74.; z0, z1 = f_ + 9, f_ + 183
    for x in (159, 193, 227, 261): box((x, (fy + 116) / 2 + .6, (z0 + z1) / 2), (1.2, 116 - fy - 1, z1 - z0), cab)
    for z in (z0, z1, z1 - 32): box((210, (fy + 116) / 2 + .6, z), (103, 116 - fy - 1, 1.2), cab)
    box((210, 115.6, (z0 + z1) / 2), (103, 1, z1 - z0), cab); [box((x, y, f_ + 4.5), (3, 3, 9), cab) for x in (160.5, 259.5) for y in (76, 113)]
    for i, open_ in enumerate((0, .62, .05)): # doors of pressed sheet: hinge at -X, folded edges, louvres that let the wet out, a handle, a card with a number
        n = len(parts); w, h = 32., z1 - z0 - 3; vents = [h - 16 - q * 3.4 for q in range(6)] + [14 + q * 3.4 for q in range(4)]
        for a, b in ((0, 11.5), (27.6, h - 35.2), (h - 13, h)): slab((0, w), (-.5, .5), (a, b), cab, 250)
        for a, b in ((0, 7), (w - 7, w)): [slab((a, b), (-.5, .5), (c, d), cab, 250) for c, d in ((11.5, 27.6), (h - 35.2, h - 13))]
        slab((7, w - 7), (.2, .5), (11.5, 27.6), dk, 250); slab((7, w - 7), (.2, .5), (h - 35.2, h - 13), dk, 250); [box((w / 2, -.7, z), (18.2, .35, 3.7), cab, (.55, 0, 0)) for z in vents]
        for a, b, c, d in ((0, .9, 0, h), (w - .9, w, 0, h), (0, w, 0, .9), (0, w, h - .9, h)): slab((a, b), (-.5, 1.8), (c, d), cab, 250)
        slab((4.5, w - 4.5), (-.85, -.5), (32, 33), cab, 250); slab((4.5, w - 4.5), (-.85, -.5), (h - 41, h - 40), cab, 250); [slab((q, q + 1), (-.85, -.5), (32, h - 40), cab, 250) for q in (4.5, w - 5.5)]   # a pressed panel
        box((w - 4.2, -.9, h * .52), (3.4, .7, 13), bare()); pipe([(w - 4.2, -1.2, h * .52 - 4), (w - 4.2, -3.4, h * .52 - 3), (w - 4.2, -3.4, h * .52 + 3), (w - 4.2, -1.2, h * .52 + 4)], .55, bare(), 8, (.1, 30)); [rod((0, -.9, z), (0, -.9, z + 7), .7, bare(), 8) for z in (18, h / 2, h - 26)]
        box((w / 2, -.7, h - 47), (9, .3, 5), bare()); box((w / 2, -.95, h - 47), (7.4, .2, 3.6), once('lockercard', lambda: flat('LockerCard', (.44, .38, .25), .9)))
        for o in parts[n:]:
            for v_ in o.data.vertices: c = v_.co * 100; v_.co.y += .009 * noise.noise(Vector((c.x / 11, c.z / 16, i * 5 + 1))) * min(1, c.x / 8) * min(1, max(0, w - c.x) / 8)   # knocks and dents
        carry(n, Matrix.Translation((1.60 + .34 * i, (fy) * .01, (z0 + 1.5) * .01)) @ Matrix.Rotation(-open_, 4, 'Z'))
    lump(lambda q: Vector((210, 95, z0 + 11)) + Vector((math.copysign(abs(q.x) ** .7, q.x) * 14, q.y * 14, q.z * 10)) * (1 + .3 * noise.noise(q * 2.2)), once('wool', None), (28, 18), tile=1.4)   # somebody's jersey left at the bottom
    lump(lambda q: Vector((236, 96, z1 + 8)) + Vector((q.x * 24, q.y * 13, math.copysign(abs(q.z) ** .8, q.z) * 8)) * (1 + .16 * noise.noise(q * 2.4)), once('kitbag', lambda: ph('rough_linen', (.42, .44, .32), .4)), (28, 16), tile=1.2)
    board((-90, 106, f_ + 178), (60, 106, f_ + 178), 20, 2.4, (0, 0, 1), wd, .4, .1); [box((x, 108, f_ + 172), (2, 14, 10), steel) for x in (-80, 50)]; [turned((-82 + i * 14 + rnd(-2, 2), 107, f_ + 179.4), [(r_, 0), (r_, h_)], rusty(*[('TinOld', (128, 118, 92), .45, 1024), ('TinRed', (140, 52, 40), .3, 1024), ('MugTin', (150, 150, 140), .28, 1024)][i % 3]), n=18) for i, (r_, h_) in enumerate(((4, 11), (4, 11), (5, 7), (3.7, 10), (5, 13), (4, 11), (4.4, 8)))]
    [(turned((x, 0, Z + H - 9), [(14, 0), (14, 3), (11, 4)], steel, (0, 0, -1), 24), lump(lambda q, x=x: Vector((x, 0, Z + H - 12)) + Vector((q.x * 10.6, q.y * 10.6, min(0, q.z) * 7)), once('milk', lambda: flat('LampMilk', (.44, .42, .36), .35)), (20, 12))) for x in (-150, 120)]; rod((-296, 4, Z + H - 10), (296, 4, Z + H - 10), 1.2, steel, 8)

def drape_y(cloths, edge, base): # hangs down over the edge on the side of +Y
    for o in cloths:
        for v in o.data.vertices:
            d = v.co.y * 100 - edge
            if d > 0: a = min(d / 5, pi / 2); h = 5 * (1 - cos(a)) + max(0, d - 5 * pi / 2); v.co.y = (edge + 5 * sin(a) + 1.6 * sin(v.co.x * 14) * min(1, h / 20)) * .01; v.co.z -= h * .01
            if v.co.y * 100 < -112: v.co.y = -1.12 + (v.co.y + 1.12) * .1

@piece('IceCabinDoor')
def f(): # from the hinge along +Y; its outer side to +X
    m = grey(); y0, y1, z1 = 1., 85., 193.; round_wall(1, (-2.4, 2.4), y0, y1, [(26, 60, 128, 172)], (1, z1), m)
    for x in (-3, 3): [box((x, 43, z), (1.4, 74, 6), m) for z in (16, 62, 112, 182)]; [soften(box((x, 43 + e * 18.4, 150), (2.4, 4.6, 50), rubber()), .8) for e in (-1, 1)]; [soften(box((x, 43, 150 + e * 23.4), (2.4, 33, 4.6), rubber()), .8) for e in (-1, 1)]; pipe([(x, 76, 84), (x * 2.6, 76, 84), (x * 2.6, 76, 122), (x, 76, 122)], 1.5, bare(), 8, (.1, 60))
    shape('pane', [(0, 26, 128), (0, 60, 128), (0, 60, 172), (0, 26, 172)], [(0, 1, 2, 3)], once('pane', window_glass), [[(0, 0), (1, 0), (1, 1), (0, 1)]]); [rod((0, 0, z - 7), (0, 0, z + 7), 2, bare(), 10) for z in (24, 100, 172)]

if __name__ == '__main__': run(('Ice',))
