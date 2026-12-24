"""The camp: a fire that has burned, a pot over it, a water bottle, a wool blanket, a rack where meat dries, a bed; and stains of soot for the ground and walls.
  blender -b -P Art/blender/camping.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
Our own shapes; surfaces drawn here or CC0 photographs. X forward, Y left, Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from things import *
from found import dark, sooted, fieldstone, rocks, twin
from island import disc, n2, chain, rusty
pieces.clear()
GROUND = MADE.parents[1] / 'genesis/ground'

def ember(name='Ember', heat=5.): # burnt wood: split along its grain, grey ash on its back, fire in the splits and all over its belly. The picture goes once round a log, its top at 0 and 1; its length lies upright
    def make():
        n = 1024; y, x = np.mgrid[0:n, 0:n] / n; low = .5 - .5 * np.cos(2 * pi * x)   # 0 on top, 1 underneath
        line = lambda beta, long, seed: np.abs(cloud(n, beta, (1, long), seed) - .5) * 2   # 0 along threads that run with the grain
        wide = .5 + 1.1 * cloud(n, 1.8, (1, 2), 21); deep = 1 - ramp(line(1.75, 7, 4), 0, .075 * wide); fine_ = 1 - ramp(line(1.25, 9, 14), 0, .10); check = (1 - ramp(np.abs(cloud(n, 1.7, (5, 1), 31) - .5) * 2, 0, .035)) * ramp(cloud(n, 1.8, seed=33), .55, .72); crack = np.clip(np.maximum(deep, check * .7), 0, 1)
        patch = cloud(n, 1.9, (1, 1.6), 9); dust = cloud(n, 1.1, (1, 2.5), 12); ash = np.clip(ramp(1 - low + 1.0 * (patch - .5) + .45 * (dust - .5), .66, 1.12), 0, 1) * .9 * (1 - .8 * crack) * (1 - .35 * fine_)
        fibre = cloud(n, .9, (1, 8), 2); c = (.012 + .030 * fibre)[..., None] * np.array([1.05, 1, .97]) * (1 - .6 * crack[..., None]); grey = (.20 + .26 * dust + .10 * fibre)[..., None] * np.array([1.02, 1, .96]); c = c * (1 - ash[..., None]) + grey * ash[..., None]
        warm = ramp(low + 1.2 * (patch[::-1] - .5), .02, .60); belly = ramp(low + .9 * (cloud(n, 1.6, (1, 2.5), 17) - .5), .52, 1.05); crust = ramp(cloud(n, 1.25, (1, 5), 23), .34, .66)
        halo = 1 - ramp(line(1.75, 7, 4), 0, .30 * wide); g = np.clip(crack * warm + .28 * halo ** 2 * warm + belly * (.16 + .62 * crust), 0, 1) * (1 - .75 * ash); e = np.stack([g ** 1.1, g ** 2.3 * .40, g ** 4 * .10], 2)
        z = -crack * .9 - fine_ * .25 + fibre * .3 + ash * .25; nx, ny = np.roll(z, 1, 1) - np.roll(z, -1, 1), np.roll(z, -1, 0) - np.roll(z, 1, 0); v = np.stack([nx * 2, ny * 2, np.ones_like(z)], 2); v /= np.linalg.norm(v, axis=2, keepdims=True)
        m = surface(name, picture(save(c, name + '_c.jpg')), picture(save(v * .5 + .5, name + '_n.jpg'), data=True), None, k=.95); t = m.node_tree; i = t.nodes.new('ShaderNodeTexImage'); i.image = picture(save(e, name + '_e.jpg')); b = t.nodes['Principled BSDF']; t.links.new(i.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = heat; return m
    return once(name, make)
def charred(points, radius, sides, lumps): # a burnt length with its ash on top, whichever way it lies
    k = len(parts); o = pipe(points, radius, ember(), sides, (1, 26), lumps=lumps); top = max(range(sides), key=lambda j: o.data.vertices[j].co.z) / sides; v = rnd(0, 1)
    for q in o.data.uv_layers[0].data: q.uv = (q.uv[0] - top, q.uv[1] + v)
    return o
def ash(): # fine grey, with crumbs of coal
    def make(): n = 1024; a = cloud(n, 1.3, seed=3); f = cloud(n, .5, seed=8); c = (.16 + .30 * a + .10 * f)[..., None] * np.array([1.02, 1., .96]); c = c * (1 - ramp(cloud(n, .75, seed=12), .82, .9)[..., None] * .85); return surface('Ash', picture(save(c, 'ash_c.jpg')), None, None, k=1.)
    return once('ash', make)
def wool(name, ground, bands, seed=1): # twill of thick yarn with bands across; one tile is 100 cm
    def make():
        n = 1024; y, x = np.mgrid[0:n, 0:n]; k = 128; u, v = x * k / n, y * k / n; tw = .5 + .5 * np.sin(2 * pi * (u + v) / 2); fine = np.random.default_rng(seed).random((n, n)); fuzz = big((fine[::2, ::2] * 255).astype('u1'), n) / 255; c = np.tile(np.array(ground, 'f') / 255, (n, n, 1))
        for lo, hi, col in bands: w = ((y / n > lo) & (y / n < hi))[..., None]; c = np.where(w, np.array(col, 'f') / 255, c)
        c = c * (.72 + .30 * tw + .22 * (fuzz - .5) - .22 * (1 - cloud(n, 1.5, seed=seed)))[..., None]; z = tw * .5 + fuzz * .35; nx, ny = np.roll(z, 1, 1) - np.roll(z, -1, 1), np.roll(z, -1, 0) - np.roll(z, 1, 0); q = np.stack([nx, ny, np.ones_like(z)], 2); q /= np.linalg.norm(q, axis=2, keepdims=True)
        return surface(name, picture(save(c, name + '_c.jpg')), picture(save(q * .5 + .5, name + '_n.jpg'), data=True), None, k=1.)
    return once(name, make)
def grey_wool(): return wool('Wool', (92, 88, 78), [(.08, .16, (150, 58, 40)), (.20, .225, (196, 184, 156)), (.84, .92, (150, 58, 40)), (.775, .80, (196, 184, 156))])
def linen(): return once('linen_', lambda: ph('rough_linen', (1.05, .98, .84), .2))
def iron_pot(): return once('potiron', lambda: rusty('Pot', (34, 33, 33), .10, 1024, .62))
def stick(a, b, r, bend=2., soot=None): # a pole cut in the wood
    a, b = Vector(a), Vector(b); s = (b - a).orthogonal().normalized() * rnd(-bend, bend); o = pipe(path(a, a.lerp(b, .35) + s, a.lerp(b, .7) - s * .6, b, n=5), lambda t: r * (1.08 - .22 * t), logwood(), 10, (.4, 45), once('cut', lambda: acg('TreeEnd001', (.9, .78, .62))), lumps=.12); return o
def skin_(name, at, nu, nv, mat, tile, thick=.8): # a sheet with both its sides; at(u, v) in cm
    P = [[Vector(at(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]; N = [[(P[min(i + 1, nu)][j] - P[max(i - 1, 0)][j]).cross(P[i][min(j + 1, nv)] - P[i][max(j - 1, 0)]).normalized() for j in range(nv + 1)] for i in range(nu + 1)]; m = (nu + 1) * (nv + 1); I = lambda i, j: i * (nv + 1) + j
    V = [P[i][j] + N[i][j] * thick / 2 for i in range(nu + 1) for j in range(nv + 1)] + [P[i][j] - N[i][j] * thick / 2 for i in range(nu + 1) for j in range(nv + 1)]; F, uv = [], []; at_ = lambda i, j: (i / nu * tile[0], j / nv * tile[1])
    for i in range(nu):
        for j in range(nv): q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; F += [tuple(I(*k) for k in q), tuple(m + I(*k) for k in q[::-1])]; uv += [[at_(*k) for k in q], [at_(*k) for k in q[::-1]]]
    rim = [(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)] + [(i, nv) for i in range(nu, 0, -1)] + [(0, j) for j in range(nv, 0, -1)]
    for a, b in zip(rim, rim[1:] + rim[:1]): F.append((m + I(*a), m + I(*b), I(*b), I(*a))); uv.append([at_(*a), at_(*b), at_(*b), at_(*a)])
    o = shape(name, V, F, mat, uv); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); return o
def coals(n, r, size, z=1.5):
    for a, rr in [(rnd(0, 2 * pi), r * math.sqrt(rnd(0, 1))) for _ in range(n)]:
        o = lump(lambda d, c=Vector((rr * cos(a), rr * sin(a), z + rnd(0, 2.5))), s=rnd(*size), q=rnd(0, 50): c + Vector((d.x * 1.25, d.y, d.z * .75)) * s * (1 + .25 * noise.noise(d * 1.6 + Vector((q, 0, 0)))), ember(), (9, 6), 1.)
        for q in o.data.uv_layers[0].data: q.uv = (.13 + (1 - q.uv[1]) * .74, q.uv[0] * .4 + a)   # from its top to its foot as on a log: ash above, fire below

@piece('Campfire')
def f(): # a ring of stones, black on the side of the fire; logs burnt to a point in the middle; ash and live coals. The flame stands at its middle
    disc(lambda x, y, t: (3.2 * (1 - t) ** .7 + 1.2 * n2(x / 9, y / 9)) * (1 - t ** 6) - .8 * t ** 6 + .1, 44, ash(), 40, 12, 60.)
    for i in range(11): a = i * 2 * pi / 11 + rnd(-.06, .06); fieldstone(((44 + rnd(-2, 2)) * cos(a), (44 + rnd(-2, 2)) * sin(a), 7 + rnd(-1, 2)), rnd(24, 31), a + pi / 2 + rnd(-.3, .3), rnd(.8, 1.))
    bpy.context.view_layer.update()
    for o in parts[1:]:
        o.data.transform(o.matrix_world); o.matrix_world.identity(); m = o.modifiers.new('s', 'SUBSURF'); m.levels = 1; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='s')
        sooted(o, lambda p, n: (41 - math.hypot(p.x, p.y)) / 9 - (p.x * n.x + p.y * n.y) / max(1, math.hypot(p.x, p.y)) * .5 + .15)
    for i in range(5): # logs: bark at the outer end, embers where they meet
        a = i * 2 * pi / 5 + rnd(-.2, .2); u = Vector((cos(a), sin(a), 0)); lo, hi = u * rnd(32, 38) + Vector((0, 0, 5.5)), u * -3 + Vector((rnd(-2, 2), rnd(-2, 2), 21 + 3.2 * i * .6)); mid = lo.lerp(hi, rnd(.38, .5)); r = rnd(3.4, 4.4); end = acg_end()
        pipe([lo.lerp(mid, t / 4) for t in range(5)], r, dark(logwood(), .45), 11, (.4, 45), end, lumps=.16); charred([lo.lerp(mid, .92)] + [mid.lerp(hi, t / 6) for t in range(1, 7)], lambda t, r=r: r * (1.03 - .55 * t ** 1.6), 11, .32)
    for i in range(3): a = i * 2.2 + .5; charred([(cos(a) * -20 + 8 * sin(a) * t, sin(a) * -20 - 8 * cos(a) * t + 0, 4.4) for t in (0,)] + [(cos(a) * (-20 + 11 * t), sin(a) * (-20 + 11 * t), 4.6 + .4 * t) for t in (1, 2, 3)], lambda t: 3. * (1 - .35 * abs(2 * t - 1) ** 3), 10, .34)
    coals(46, 21, (1.3, 3.)); coals(16, 33, (.7, 1.5), 1.)
def acg_end(): return once('cut', lambda: acg('TreeEnd001', (.9, .78, .62)))
@piece('Embers')
def f(): coals(34, 15, (1.2, 2.9)); disc(lambda x, y, t: 1.6 * (1 - t ** 2) + .1, 20, ash(), 24, 5, 60.)   # a heap 40 cm across, for the mouth of a kiln or a forge
@piece('CookPot')
def f(): # stands over the campfire, its middle at the fire's: three poles, a chain, an iron pot, soup and a ladle
    top = Vector((0, 0, 128))
    for i in range(3): a = i * 2 * pi / 3 + .5; u = Vector((cos(a), sin(a), 0)); stick(u * 71, top - u * 9 + Vector((0, 0, 16 + 4 * i)), 2.6, 1.6)
    lash(top - Vector((0, 0, 1)), 5.6, (0, 0, 1), 5, 1.0); pot = iron_pot(); z = 47; chain([(0, 0, 122), (0, 0, z + 41)], pot, .45, 5.)
    turned((0, 0, z), [(4, 0), (11.5, 1.2), (16, 5), (18.2, 10.5), (18, 16), (16.6, 20.5), (17.2, 22), (18.2, 23), (18, 23.8), (16.8, 23.8), (15.8, 21.5), (16.8, 16), (16.9, 11)], pot, n=36); [pipe([(cos(a) * 11, sin(a) * 11, z + 2), (cos(a) * 13.5, sin(a) * 13.5, z - 4)], 1.1, pot, 7) for a in (0, 2.1, 4.2)]
    [turned((0, s * 18.2, z + 20.5), [(1.6, -1.2), (1.6, 1.2)], pot, (1, 0, 0), 10) for s in (-1, 1)]; pipe([(0, -19 * cos(t), z + 21 + 21 * sin(t)) for t in [i * pi / 16 for i in range(17)]], .55, pot, 7)
    soup = once('soup', lambda: flat('Soup', (.115, .050, .018), .16)); disc(lambda x, y, t: z + 18.2 + .25 * n2(x / 3, y / 3), 16.6, soup, 28, 7); n = len(parts)
    bits = [once(f'bit{i}', lambda c=c: flat(f'Bit{i}', c, .4)) for i, c in enumerate(((.46, .30, .10), (.42, .12, .03), (.16, .055, .03), (.10, .16, .04)))]
    for i in range(22): a, r = rnd(0, 6.3), 14.5 * math.sqrt(rnd(0, 1)); lump(lambda d, c=Vector((r * cos(a), r * sin(a), z + 18.2)), s=rnd(1., 2.1), q=i * 3.: c + Vector((d.x, d.y, d.z * .55)) * s * (1 + .3 * noise.noise(d * 1.4 + Vector((q, 0, 0)))), bits[i % 4], (9, 6))
    wood_ = once('spoon', lambda: ph('brown_planks_03', (1.1, .95, .75))); pipe(path((6, 4, z + 17), (10.5, 8, z + 24), (17, 14, z + 34), (20, 17, z + 40), n=4), lambda t: 1.0 - .25 * sin(pi * t), wood_, 8, (.3, 40)); lump(lambda d: Vector((5, 3, z + 16.6)) + Vector((d.x * 4, d.y * 3.2, d.z * 1.4)), wood_, (12, 8), .3)
@piece('Bottle')
def f(): # an army canteen: dented steel, a felt cover, a cap on a chain, a strap. 21 cm, stands
    steel = once('canteen', lambda: rusty('Canteen', (120, 122, 116), .03, 1024, .38)); felt = wool('Felt', (74, 76, 56), [], 5); prof = [(3, 0), (6.4, .5), (7.4, 1.6), (7.7, 5), (7.8, 10), (7.4, 13.4), (6.2, 15.8), (4, 17.2), (2.5, 17.8), (2.2, 19.4), (2.2, 19.8)]
    def oval(o): o.data.transform(Matrix.Diagonal((.58, 1, 1, 1))); return o
    o = oval(turned((0, 0, 0), prof, steel, n=36)); g = oval(turned((0, 0, 0), [(3, -.15), (6.7, .2), (7.8, 1.5), (8.05, 5), (8.15, 10), (7.9, 12.2), (7.75, 12.9), (7.5, 12.8)], felt, n=36)); g.data.uv_layers[0].data.foreach_set('uv', [c * 6 for u in g.data.uv_layers[0].data for c in u.uv])
    turned((0, 0, 19.2), [(2.5, 0), (2.7, .2), (2.7, 2.2), (2.3, 2.7), (.6, 2.8)], black_paint(), n=20); [turned((2.72 * cos(a), 2.72 * sin(a), 19.5), [(.2, 0), (.2, 1.8)], black_paint(), n=5) for a in [i * pi / 7 for i in range(14)]]; chain(path((0, 2.6, 21), (0, 5, 20), (0, 5.4, 17.6), (0, 4, 16.8), n=3), steel, .1, .8)
    lea = suede((.95, .8, .62)); strap(path((0, -8.3, 13), (0, -8.35, 6), (0, -7.9, .6), (0, -3, -.05), (0, 3, -.05), (0, 7.9, .6), (0, 8.35, 6), (0, 8.3, 13), n=4), 2.2, lea); strap([(4.9 * cos(t) * 1.0, 8.35 * sin(t), 9.2) for t in [i * 2 * pi / 40 for i in range(41)]], 1.5, lea, (0, 0, 1))
    strap(path((0, 8.4, 12.6), (.5, 11, 14), (3, 13.6, 9), (6, 13.5, 1.5), (9, 10.5, .3), (12, 3, .3), (11.5, -5, .3), (8, -11.5, .3), (4, -12.5, 2), (1, -11, 9), (0, -8.4, 12.6), n=5), 1.8, lea, None); box((4.95, 0, 9.2), (.5, 2.6, 2.2), once('brassy', brass))
def black_paint(): return once('blackcap', lambda: flat('Bakelite', (.022, .02, .018), .42))
def strap(q, w, mat, up=(1, 0, 0), t=.3): # a flat band along points; up: which way its width looks; None: it lies as a band falls
    q = [Vector(p) for p in q]; V, F, uv, d = [], [], [], [0.]
    for a, b in zip(q, q[1:]): d.append(d[-1] + (b - a).length)
    for i, p in enumerate(q):
        way = (q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]).normalized(); s = Vector(up) if up else (way.cross(Vector((0, 0, 1))).normalized() * abs(way.z < .8) + Vector((.3, 0, 0))).normalized(); s = (s - way * s.dot(way)).normalized(); n = way.cross(s) * t / 2; V += [p + s * w / 2 + n, p - s * w / 2 + n, p - s * w / 2 - n, p + s * w / 2 - n]
    for i in range(len(q) - 1):
        for j in range(4): k = (j + 1) % 4; F.append((i * 4 + j, i * 4 + 4 + j, i * 4 + 4 + k, i * 4 + k)); a, b = (0, .1) if j == 0 else (0, .02) if j % 2 else (.1, 0); uv.append([(a, d[i] / 40), (a, d[i + 1] / 40), (b, d[i + 1] / 40), (b, d[i] / 40)])
    return shape('strap', V, F, mat, uv)
@piece('BlanketRoll')
def f(): # rolled and tied, 62 cm long; lies along Y
    n = len(parts); at = lambda u, v: Vector(((3.2 + 6.2 * v + .35 * n2(u * 6, v * 9)) * cos(v * 2 * pi * 4.2), (u - .5) * (60 + 2 * n2(v * 7)) + .6 * n2(v * 11, 4), (3.2 + 6.2 * v + .35 * n2(u * 6, v * 9)) * sin(v * 2 * pi * 4.2) * .92 + 8.9)); skin_('roll', at, 14, 110, grey_wool(), (.62, 1.9), .9)
    [strap([((9.75) * cos(t), y, 9.0 * sin(t) + 8.9) for t in [i * 2 * pi / 28 for i in range(29)]], 2.4, suede((.95, .8, .62)), (0, 1, 0), .4) or box((0, y, 18.4), (2.6, 3.4, .5), brass()) for y in (-17, 17)]
@piece('Blanket')
def f(): # spread to sleep on: 190 by 78, on dry grass, one corner thrown back, the roll of a coat for the head
    at = lambda u, v: Vector(((u - .5) * 190 + 2.5 * n2(v * 4, 2), (v - .5) * 78 + 2.2 * n2(u * 6, 7), 4.5 * min(1, 7 * min(u, 1 - u, v, 1 - v)) ** .6 + 1.7 * n2(u * 13 + v * 3, v * 5) + .9 * abs(n2(u * 5, v * 17, 3)) + .9))
    def fold(u, v): p = at(u, v); k = (u - .80) * 1.9 + (v - .62) * .8; d = max(0, k); return p if d <= 0 else at(u - 1.05 * d, v - .55 * d) + Vector((0, 0, 1.6 + 2.6 * math.sqrt(min(1, d * 6)) * (1 - .5 * d)))
    skin_('spread', at, 74, 34, grey_wool(), (1.9, 1.), .8); straw = [straw_(k) for k in range(3)]
    for i in range(260): a = rnd(0, 2 * pi); s = max(abs(cos(a)) / 95, abs(sin(a)) / 39); p = Vector((cos(a) / s, sin(a) / s, .5)) * 1.; p.z = rnd(.3, 1.6); w = Vector((cos(a) + rnd(-.9, .9), sin(a) + rnd(-.9, .9), rnd(-.05, .10))) * rnd(5, 12); pipe([p - w * .6, p + w * .45], .13, straw[i % 3], 3, (.2, 30))
    o = lump(lambda d: Vector((-78, 0, 9)) + Vector((d.x * 13, max(-1, min(1, d.y * 1.35)) * 27, d.z * 7.)) * (1 + .13 * noise.noise(d * 2.6) + .05 * noise.noise(d * 7)), linen(), (30, 20), 1.6)
@piece('DryRack')
def f(): # two pairs of crossed poles, bars, strips of meat; 170 long
    for x in (-74, 74):
        for s in (-1, 1): stick((x + rnd(-3, 3), s * 46, -4), (x + rnd(-2, 2), -s * 9, 158 + rnd(-4, 5)), 2.7)
        lash((x, 0, 137), 5., (0, 0, 1), 4, .8)
    bars = [((-88, 0, 143), (88, 2, 144)), ((-86, 21, 104), (86, 20, 106)), ((-86, -20, 105), (87, -21, 104))]; [stick(a, b, 1.9, 1.2) for a, b in bars]
    for a, b in bars[1:]: [lash((x, a[1], a[2]), 2.6, (1, 0, 0), 3, .55) for x in (-73, 73)]
    raw, done = once('meat0', lambda: ph('brown_leather', (1.0, .34, .26), k=.4)), once('meat1', lambda: ph('brown_leather', (.55, .27, .20)))
    for (a, b), n in zip(bars, (15, 13, 14)):
        for i in range(n):
            x = -64 + 128 * (i + rnd(.25, .75)) / n; y, z = a[1], a[2] + 1.6; L1, L2, w, q, m = rnd(17, 34), rnd(12, 28), rnd(2.6, 5.), rnd(0, 99), rnd(0, 1)
            def at(u, v, x=x, y=y, z=z, L1=L1, L2=L2, w=w, q=q):
                s = (v - L1 / (L1 + L2)) * (L1 + L2); k = 1.9; e = w * (.55 + .45 * sin(pi * min(1, max(0, .06 + v * .9)))) * (1 + .3 * n2(v * 5, q)); X = x + (u - .5) * e + 1.6 * n2(v * 3, q + 9)
                if abs(s) < k * 1.6: return (X, y + k * sin(s / k), z + k * cos(s / k))
                d = 1 if s > 0 else -1; h = abs(s) - k * 1.6; return (X, y + d * (k + .5 * n2(h / 6, q + d) + .04 * h * (u - .5) * 4), z - h)
            skin_('strip', at, 3, 18, raw if m < .3 else done, (.18, .8), .7)
@piece('Bed')
def f(): # logs tied with rope, a sack of straw, a sheet, a wool blanket, a pillow. The head is at -X as before
    for x in (-98, 98):
        for y in (-49, 49): stick((x, y, 0), (x, y, 74 if x < 0 else 52), 4.6, .5)
        stick((x, -56, 27), (x, 56, 27), 3.8, .8); lash((x, -49, 27), (6.3), (0, 0, 1), 3, .9); lash((x, 49, 27), (6.3), (0, 0, 1), 3, .9)
    stick((-98, -54, 62), (-98, 54, 63), 3.4, .8); [stick((-108, y, 31), (108, y, 31), 4.0, .9) for y in (-42, 42)]; [stick((x, -46, 35.5), (x, 46, 35.5), 2.1, .8) for x in range(-84, 90, 14)]
    sack = lambda c, a, p, bump: lump(lambda d: Vector(c) + Vector([math.copysign(abs(d[i]) ** p[i], d[i]) * a[i] for i in range(3)]) * (1 + bump * noise.noise(d * 3.1 + Vector(c))), linen(), (52, 30), 4.)
    sack((0, 0, 44), (93, 42, 8.5), (.38, .38, .75), .05); sack((-72, 0, 57), (17, 31, 7), (.6, .6, .85), .12); top = lambda x, y: 52.6 + 1.2 * n2(x / 16, y / 13) + .9 * n2(x / 7, y / 21, 3)
    def over(u, v): # hangs over both sides and the foot
        x = -40 + 140 * u + 1.8 * n2(v * 5, 3); s = (v - .5) * 128 + 2 * n2(u * 5, 8); y = max(-43.5, min(43.5, s)); h = abs(s) - 43.5; X = min(x, 94.5); f = x - 94.5; z = top(X, y); wave = 1.6 * n2(x / 9, 5 if s > 0 else 9)
        if h > 0: y += math.copysign(1.2 + min(1.4, h) + wave * min(1, h / 9), s); z -= max(0, h - .8)
        if f > 0: X += 1.0 + min(1., f); z -= max(0, f - .8) * (1 if h <= 0 else .3)
        return (X, y, z + .8)
    skin_('blanket', over, 60, 60, grey_wool(), (1.4, 1.28), .9); fold = lambda u, v: Vector(over(.0 + .10 * abs(u - .5) * 2, v)) + Vector((0, 0, 1.1 + .9 * (u > .5) + .9 * cos(pi * (u - .5)))); skin_('fold', fold, 12, 50, linen(), (.4, 2.), .5)

def stains(): # for decals: black in the middle, feathers out; alpha says how much
    n = 1024; y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1; a = np.arctan2(y, x); r = np.hypot(x, y); f = big(cloud(512, 1.7, seed=21), n); g = big(cloud(512, 1.0, seed=22), n); ray = big(np.repeat(cloud(512, 1.2, seed=23)[:1], 512, 0), n); spoke = ray[0, ((a / 2 / pi + .5) * (n - 1)).astype(int)]
    ground = np.clip(1.25 - r * 1.35 + (f - .5) * .55 + (spoke - .5) * .5 * r, 0, 1) ** 1.3 * np.clip((1 - r) * 6, 0, 1) * (.75 + .25 * g)
    h = (1 - y) / 2; wide = .16 + .62 * h ** .8; wall = np.clip(1.2 - np.abs(x + .10 * (f - .5)) / wide * 1.05 + (f - .5) * .6 * (.4 + h), 0, 1) ** 1.2 * np.clip(1.15 - h * 1.1 + (g - .5) * .3, 0, 1) * np.clip((1 - np.abs(x)) * 6, 0, 1) * np.clip(h * 14, 0, 1) * np.clip((1 - h) * 6, 0, 1)
    for name, al in (('Soot_Ground', ground), ('Soot_Wall', wall)): c = np.dstack([(.020 + .035 * g * (1 - al))[..., None] * np.array([1.05, 1, .95]), al * .94]); Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype('u1'), 'RGBA').save(GROUND / f'{name}.png')

if __name__ == '__main__':
    only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if not only or 'stains' in only: stains()
    run(('nothing',))
