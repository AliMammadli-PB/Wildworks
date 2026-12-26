"""What looked like a toy from near by, made anew: live coals, the iron ore that stands out of the ground, the heap of it that rides on a belt, two wheels, a bed of salt, a dry branch.
  blender -b -P Art/blender/mended.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
Each wears one baked surface (goods.py), but the salt, whose pictures repeat. These take the place of the pieces of the same names in camping.py, heaps.py, road.py, wreck.py, beds.py and nature.py: do not run those for them. Our own shapes; centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ores import *
import goods, ores, heaps, camping
from island import disc, n2
pieces.clear()

def real(g): # where a point lies in the whole thing, and which way its skin looks up; own() speaks of the lump alone
    n = g.new('NewGeometry'); p = g.new('SeparateXYZ'); g.put(p.inputs[0], n.outputs['Position']); q = g.new('SeparateXYZ'); g.put(q.inputs[0], n.outputs['Normal']); return g.mul(p.outputs[2], 100.), q.outputs[2]
def scatter(o, at, turn): o.data.transform(Matrix.Translation(Vector(at) * .01) @ Euler_(*turn)); o.data.update(); return o

# ---- live coals
def charcoal(g, hearth=False): # hearth: the heart of a camp fire, hot where its logs meet however high that is; wood that burned: its grain is still there, shrunk apart across it into small blocks; ash lies on top, and fire looks out of the deepest cracks
    own(g); z, up = real(g); a, b, f = g.fog(2.2, 6, .65), g.fog(.7, 6, .7, off=9.), g.fog(.16, 5, .7); grain = g.fog(.17, 5, .7, off=3., stretch=(16, 1, 1)); ring = g.fog(.42, 3, .6, off=8., stretch=(26, 1, 1))
    check = g.do('MINIMUM', g.cells(1., 'DISTANCE_TO_EDGE', .35, (4.2, .8, .8)), g.mul(g.cells(1., 'DISTANCE_TO_EDGE', .30, (.75, 1.9, 1.9)), 1.3)); wide = g.ramp(a, .32, .72, .008, .075); split = g.sub(1, g.ramp(check, .0, wide)); near = g.sub(1, g.ramp(check, 0., .26)); open_ = g.hollow(1.1); shut = g.sub(1, g.ramp(open_, .25, .80))
    c = g.mix(grain, (.0065, .0062, .0062), (.034, .032, .031)); c = g.mix(g.mul(g.ramp(ring, .55, .7), .5), c, (.060, .058, .058)); c = g.mix(split, c, (.004, .0035, .003))
    lie = g.add(g.mul(up, .62), g.add(g.mul(g.sub(a, .5), 1.5), g.mul(g.sub(b, .5), .9))); ash_ = g.mul(g.ramp(lie, .26, .84), g.sub(1, g.mul(split, .70)), g.ramp(f, .22, .55, .45, 1.)); film = g.mul(g.ramp(b, .45, .7), .22)
    if hearth: ash_ = g.mul(ash_, .78)
    c = g.mix(film, c, (.17, .165, .16)); c = g.mix(ash_, c, g.mix(f, (.15, .145, .138), (.38, .37, .355)))
    alive = g.ramp(g.fog(3.6, 4, .55, off=21.), .47, .66); low = g.ramp(z, 5., .8); low = g.top(low, hot_(g)) if hearth else low; heat = g.add(g.mul(split, alive, g.ramp(low, 0, 1, .45, .95), g.ramp(b, .30, .60, .35, 1.)), g.mul(shut, low, g.ramp(b, .40, .66), .62)); heat = g.add(heat, g.mul(near, alive, low, .20)); heat = g.mul(g.do('MINIMUM', heat, 1.), g.sub(1, g.mul(ash_, .85)))
    r = g.new('ValToRGB'); g.put(r.inputs[0], heat); e = r.color_ramp.elements; e[0].position, e[0].color = .10, (0, 0, 0, 1); e[1].position, e[1].color = 1., (1., .30, .045, 1); [setattr(r.color_ramp.elements.new(p), 'color', (*q, 1)) for p, q in ((.35, (.10, .006, .0005)), (.65, (.52, .060, .004)))]; goods.GLOW[g.m.name] = r.outputs[0]
    return c, g.mix(ash_, g.ramp(grain, .3, .7, .55, .78), .96), 0., g.add(g.mul(split, -.10), g.add(g.mul(grain, .035), g.add(g.mul(ash_, g.add(.02, g.mul(f, .03))), g.mul(ring, .025))))
def hot_(g): # near the middle of the fire
    n = g.new('NewGeometry'); p = g.new('SeparateXYZ'); g.put(p.inputs[0], n.outputs['Position']); return g.ramp(g.mul(100., g.do('SQRT', g.add(g.mul(p.outputs[0], p.outputs[0]), g.mul(p.outputs[1], p.outputs[1])))), 19., 5.)
def cinders(g): # fine grey ash with crumbs of coal in it, warm where a coal lies on it
    a, b, f = g.fog(5, 6, .62), g.fog(1.1, 6, .7), g.fog(.14, 5, .72); c = g.mix(a, (.105, .100, .095), (.25, .24, .228)); c = g.mix(g.mul(g.ramp(b, .5, .75), .5), c, (.36, .35, .335)); crumb = g.do('MAXIMUM', g.mul(g.ramp(g.cells(.36, warp=.7), .34, .24), g.ramp(g.fog(1.9, 5, off=5.), .46, .58)), g.mul(g.ramp(g.cells(.95, warp=.9), .36, .28), g.ramp(g.fog(3.1, 5, off=15.), .48, .58))); c = g.mix(crumb, c, g.mix(f, (.010, .0095, .009), (.050, .047, .045))); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(1.6), .3, .9)), .6), c, (.045, .040, .037))
    h = g.mul(g.sub(1, g.ramp(g.hollow(1.3), .12, .55)), g.ramp(b, .35, .6)); goods.GLOW[g.m.name] = g.mix(h, (0., 0., 0.), (.34, .030, .002)); return c, .96, 0., g.add(g.mul(f, .05), g.add(g.mul(b, .10), g.mul(crumb, .10)))
def coal_bits(sizes, m): # broken from burnt branches: longer than wide, flat where they split along the grain, square where they snapped
    for s in sizes:
        e = lambda k=.12: rnd(-k, k); long = s * rnd(1.15, 1.7); rock((long, s * rnd(.72, 1.), s * rnd(.55, .85)), m, int(50 + 42 * s), 4, [((1, e(.25), e(.25)), rnd(.72, .9)), ((-1, e(.25), e(.25)), rnd(.72, .9)), ((e(), .5, 1), rnd(.74, .95)), ((e(), 1, -.4), rnd(.74, .95)), ((e(), -.8, .6), rnd(.74, .95)), ((e(), -.3, -1), rnd(.74, .95))], .80, .05, .03, 1, None, notch=2 if s > 2.4 else 0, grit=.9, fineness=6 if s > 2.4 else 5)
@good('Embers', reach=.5)
def f():
    random.seed(11); bed = lambda x, y, t: .75 * (1 - t ** 2.2) + .28 * n2(x * .32, y * .32) + .12 * n2(x * 1.1, y * 1.1, 4) - .75 * t ** 5 + .1; m = stuff('charcoal', charcoal, 0); sizes = [rnd(3.4, 4.6) for _ in range(13)] + [rnd(2.2, 3.4) for _ in range(20)] + [rnd(1., 2.) for _ in range(28)]; coal_bits(sizes, m); L = list(parts)
    settle(11.5, .7); [o.data.update() for o in parts]; d = disc(bed, 18.8, stuff('cinders', cinders, 0), 128, 54, 60.); d['tris'] = 900
pieces['Embers'] = lambda make=pieces['Embers']: (make(), setattr(parts[0].data.materials[0], 'name', 'GX_Ember')) # the name the game looks for to light it

def burnt(points, radius, sides, lumps): # what is left of a log: charcoal from the bark inwards, thinner to its point, parted into blocks
    q = path(*points, n=12) if len(points) > 2 else [Vector(p) for p in points]; k, n = len(q), 56; L = [0.]; [L.append(L[-1] + (b - a).length) for a, b in zip(q, q[1:])]; off = Vector((rnd(0, 300), rnd(0, 300), rnd(0, 300))); up = (q[1] - q[0]).orthogonal().normalized(); V, own_ = [], []; fine = max(2, int(L[-1] / k / .35)); Q = [(i, j / fine) for i in range(k - 1) for j in range(fine)] + [(k - 2, 1.)]
    for i, f_ in Q:
        w = (q[i + 1] - q[i]).normalized(); w = w.lerp((q[min(i + 2, k - 1)] - q[i + 1]).normalized() if i + 2 < k else w, f_ * .5).normalized(); up = (up - w * up.dot(w)).normalized(); s = w.cross(up); l = L[i] + (L[i + 1] - L[i]) * f_; t = l / L[-1]; r = radius(t) * 1.07 * (1 if t < .985 else .55); p = q[i].lerp(q[i + 1], f_)
        for j in range(n): a = 2 * pi * j / n; c_ = Vector((l * .16, cos(a) * r * .32, sin(a) * r * .32)) + off; e = 1 + .20 * noise.noise(c_ * .9) + .10 * noise.noise(c_ * 2.6) - .13 * max(0, 1 - abs(noise.noise(Vector((l * .05, cos(a) * 1.9, sin(a) * 1.9)) + off)) * 7); V.append(p + (up * cos(a) + s * sin(a)) * r * e); own_.append((l + off.x, cos(a) * r * e + off.y, sin(a) * r * e + off.z))
    N_ = len(Q); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(N_ - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((N_ - 1) * n, N_ * n))]; o = upright(quads(V, F, stuff('hearth', hearth, 0), True, 3.)); tag(o, 'own', own_); o['tris'] = 620; return o
def hearth(g): return charcoal(g, True)
LAID = []
def strewn(n, r, size, z=1.5): # coals in the ash of a camp fire, each sunk a little in it, none in another
    bed = parts[0]; bpy.context.view_layer.update()
    for _ in range(n):
        s = rnd(*size) * 1.55
        for _ in range(40):
            a, q = rnd(0, 2 * pi), r * math.sqrt(rnd(0, 1)); x, y = q * cos(a), q * sin(a)
            if all(math.hypot(x - u, y - v) > (s + w) * .52 for u, v, w in LAID): break
        LAID.append((x, y, s)); m = len(parts); coal_bits([s], stuff('hearth', hearth, 0)); o = parts[m]; o['tris'] = int(24 + 22 * s); o.data.transform(Euler_(rnd(-.3, .3), rnd(-.3, .3), rnd(0, 6.28))); hit = bed.ray_cast(Vector((x, y, 200)) * .01, Vector((0, 0, -1))); low = min(v.co.z for v in o.data.vertices) * 100; o.data.transform(Matrix.Translation((x * .01, y * .01, ((hit[1].z * 100 if hit[0] else 1.) - low - s * .16) * .01)))
@piece('Campfire')
def f(): # the ring of stones, the logs and the ash are those of camping.py; all that burns wears one baked surface, GX_Ember, which the game lights
    camping.charred, camping.coals = burnt, strewn; LAID.clear(); goods.KNOWN.clear(); camping.campfire(); rest = [o for o in parts if not o.data.materials[0].name.startswith('S_')]; parts[:] = [o for o in parts if o not in rest]; goods.bake('Campfire', reach=.5); parts[0].data.materials[0].name = 'GX_Ember'; parts[:] = rest + parts

# ---- iron ore in the ground: banded stone that parts along its beds and breaks across them in blocks
def lode(g):
    own(g); z, up = real(g); x, y, h = g.xyz; a, b, f = g.fog(26., 7, .62), g.fog(6.5, 7, .7, .4, 17.), g.fog(1.1, 7, .74); bed = g.add(h, g.add(g.mul(g.sub(g.fog(90., 3, .5), .5), 16.), g.mul(g.sub(g.fog(5., 5, .7, off=5.), .5), 1.3)))
    def beds(scale, off, detail): n = g.new('TexNoise', noise_dimensions='1D'); g.put(n.inputs['W'], g.add(g.mul(bed, scale), off)); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = .72; return n.outputs[0]
    thick, thin_ = beds(.105, 3.1, 6.), beds(.85, 40., 4.); jasper = g.ramp(g.add(thick, g.mul(g.sub(thin_, .5), .30)), .53, .60); lines = g.ramp(thin_, .38, .62)
    steel = g.mix(g.add(g.mul(a, .5), g.mul(lines, .5)), (.026, .025, .027), (.088, .082, .083)); red = g.mix(lines, (.058, .026, .021), (.128, .056, .040)); c = g.mix(g.mul(jasper, .85), steel, red); c = g.mix(g.mul(g.ramp(f, .50, .72), .40), c, (.165, .145, .135)); c = g.mix(g.ramp(f, .42, .26, 0, .5), c, (.018, .016, .016))
    shut = g.sub(1, g.ramp(g.hollow(9.), .30, .92)); low = g.ramp(z, 46., -4.); drip = g.fog(5., 6, .68, off=31., stretch=(1, 1, 7)); rust_ = g.ramp(g.add(g.mul(shut, .62), g.add(g.mul(low, .34), g.add(g.mul(g.sub(b, .5), .9), g.mul(g.sub(drip, .5), .8)))), .30, .72); c = g.mix(g.mul(rust_, g.ramp(f, .2, .6, .5, 1.), .85), c, g.mix(f, (.105, .040, .020), (.250, .110, .050)))
    dust = g.mul(g.ramp(up, .55, .95), g.ramp(b, .42, .66), .55); c = g.mix(dust, c, (.205, .150, .115)); moss = g.mul(g.ramp(g.fog(3.4, 7, .74, .5, 12.), .60, .68), g.ramp(up, -.1, .6), g.ramp(g.fog(38., 3, off=3.), .50, .62), .8); c = g.mix(moss, c, g.mix(f, (.16, .165, .135), (.33, .33, .28)))
    e = g.mul(g.edge(.9), g.ramp(b, .38, .56), .5); c = g.mix(e, c, (.185, .165, .155)); glint = g.mul(g.sub(1, jasper), g.sub(1, rust_), g.sub(1, dust), g.ramp(b, .4, .6)); chip = g.ramp(g.cells(5.2, 'DISTANCE_TO_EDGE', .9), 0., .10)
    return c, g.mix(glint, g.ramp(f, .3, .7, .74, .92), g.ramp(f, .3, .7, .42, .62)), 0., g.add(g.add(g.mul(jasper, .45), g.mul(lines, .28)), g.add(g.mul(f, .55), g.add(g.mul(b, .9), g.mul(chip, .30))))
def shelves(p, off): # every bed ends a little further in or out than the next, and along each it broke off in blocks
    n = noise.noise; w = p.z + 4 * n(p * .012 + off); k = math.floor(w / 13. + .9 * n(Vector((w * .05, off.x, 0)))); h = lambda *q: n(Vector((q[0] * 7.31 + off.x, q[1] * 3.17 + k * 5.13, q[2] * 1.9 + off.y))); i, j = math.floor(p.x / 38. + .5 * h(1, 0, 0) + .25 * n(p * .03)), math.floor(p.y / 44. + .5 * h(2, 0, 0) + .25 * n(p * .03 + off)); u = Vector((p.x, p.y, 0)); r = max(1., u.length); u /= r; s = 8. * h(k, 0, 1) + 10. * h(i, j, k) + 5. * h(j, i + k, 3); s -= max(0, .9 - abs((w / 13. + .9 * n(Vector((w * .05, off.x, 0)))) % 1 - .0) * 6) * 2.6
    return p + u * s * min(1, r / 30) + Vector((0, 0, 3.4 * h(i, j, 9) * (1 if p.z > 0 else 0)))
WITHIN = [] # the blocks, as bodies one can ask for their skin
def hidden(p, n): # under the ground, or inside another block
    if p.z < -7.5: return True
    p = p * .01; near = [t.find_nearest(p)[3] for t in WITHIN]; its = near.index(min(near)); return any(d > .03 and all(crossed(t, p, w) % 2 for w in (Vector((.31, .22, 1)), Vector((-.9, .35, .2)), Vector((.4, -1, .1)))) for i, (t, d) in enumerate(zip(WITHIN, near)) if i != its)
def crossed(t, p, w): # how often a line from here passes the skin: an odd number from inside
    n, w = 0, w.normalized()
    while n < 60:
        q = t.ray_cast(p, w)[0]
        if q is None: break
        n += 1; p = q + w * 1e-5
    return n
@good('OutcropIronOre', size=4096, reach=5., margin=.0015, cut=hidden)
def f(): # a ledge of it with a lower shoulder, what broke off lying at its foot
    random.seed(23); m = stuff('lode', lode, 0); e = lambda k=.12: rnd(-k, k)
    def block(dims, at, turn, tris, form, cuts=5, fineness=7, move=shelves, low=.84): o = rock(dims, m, tris, cuts, form, low, .035, .012, 5, move, notch=2, grit=1., fineness=fineness); return scatter(o, at, turn)
    side = lambda k: [((1, e(), .10), k), ((-1, e(), .16), k), ((e(), 1, .14), k), ((e(), -1, .10), k), ((.7, .7, .1), k * 1.12), ((-.7, .7, .1), k * 1.08), ((.8, -.6, .1), k * 1.05)]
    block((150, 150, 172), (-13, 21, 54), (.13, -.16, .35), 4300, side(.84) + [((.25, -.15, 1), .80)]); block((128, 118, 108), (26, -44, 28), (.17, -.12, -.25), 2500, side(.86) + [((.2, -.25, 1), .72)]); block((84, 74, 70), (-56, -40, 14), (.08, -.22, 1.), 1100, side(.88) + [((-.2, -.2, 1), .74)], fineness=6)
    for d, at, t in (((52, 40, 27), (62, -76, 4), (.2, .25, .6)), ((44, 36, 24), (-42, -84, 3), (-.25, .1, 2.)), ((38, 27, 20), (12, -97, 1), (.1, -.3, 1.1)), ((46, 34, 26), (72, 32, 3), (.3, .2, 2.6)), ((30, 24, 16), (-80, 6, 0), (.2, .1, .4)), ((22, 17, 12), (38, -97, -2), (.3, 0, 2.2)), ((18, 15, 11), (-14, -99, -2), (0, .3, 1.7)), ((20, 16, 12), (84, -36, -2), (.2, .2, 0)), ((40, 32, 22), (-64, 70, 2), (.1, .2, 1.3)), ((24, 18, 13), (30, 96, -1), (.2, 0, .5))): block(d, at, t, int(90 + 5 * d[0]), [((0, 0, 1), .8), ((0, 0, -1), .8)] + side(.86)[:4], 6, 6, None, .74)
    from mathutils.bvhtree import BVHTree
    WITHIN[:] = [BVHTree.FromPolygons([v.co for v in o.data.vertices], [tuple(q.vertices) for q in o.data.polygons]) for o in parts[:3]]

# ---- the same ore in the tub that rides on a belt: lumps of GX_IronOre's own stone
@good('HeapIronOre', size=1024, reach=.6)
def f():
    random.seed(5); heaps.random.seed(5); m = stuff('iron ore', iron, 0)
    def one(s, tris, fineness): return rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.66, .84)), m, tris, 10, [((0, 0, 1), .66), ((0, .1, -1), .7)], .70, .035, .022, 6, None, .5, grit=.85, notch=4, fineness=fineness)
    L = [one(12.4 * (1 - .42 * i / 28) * rnd(.9, 1.1), 92, 6) for i in range(28)]; heaps.fall(L)
    for i in range(24): o = one(rnd(1.8, 4.), 16, 4); scatter(o, (rnd(-16, 16), rnd(-14, 14), rnd(1., 7.)), (rnd(0, 6), rnd(0, 6), 0)); heaps.within(o)

# ---- wheels
def dusted(g, c, r, much, tone=(.23, .175, .125)): # the road on it: thick in the corners, thin where it rubs
    a, f = g.fog(7, 6, .65, off=40.), g.fog(.5, 6, .7, off=41.); k = g.mul(g.ramp(g.add(g.mul(g.sub(1, g.ramp(g.hollow(2.2), .25, .95)), .9), g.add(g.mul(g.sub(a, .5), 1.2), g.mul(g.sub(f, .5), .6))), .02, .75), much); return g.mix(k, c, g.mix(f, tuple(v * .75 for v in tone), tuple(v * 1.25 for v in tone))), g.mix(k, r, .92), k
def far_(g, axis=1): x, y, z = g.xyz; p, q = ((y, z), (x, z), (x, y))[axis]; return g.do('SQRT', g.add(g.mul(p, p), g.mul(q, q))), g.do('ARCTAN2', q, p)
def tyre_(R0, R1, mould=True, axis=1): # rubber: mould lines, a ring of raised marks, fine cracks of age. R0, R1: where the side of it begins and ends
    def make(g):
        if axis == 'own': own(g)
        r, a = far_(g, 2 if axis == 'own' else axis); f, b = g.fog(.4, 5, .7), g.fog(5, 6, .65, off=2.); t = g.do('DIVIDE', g.sub(r, R0), R1 - R0); rib = g.do('MAXIMUM', g.ramp(g.do('ABSOLUTE', g.sub(t, .20)), .035, .015), g.ramp(g.do('ABSOLUTE', g.sub(t, .72)), .030, .012)); teeth = g.mul(g.ramp(g.do('SINE', g.mul(a, 150.)), -.2, .2), g.ramp(g.do('ABSOLUTE', g.sub(t, .80)), .045, .035))
        cell = g.do('FLOOR', g.mul(a, 22.)); n = g.new('TexWhiteNoise', noise_dimensions='1D'); g.put(n.inputs['W'], cell); word = g.do('SINE', g.add(g.mul(a, 2.), .6)); stroke = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.do('FRACT', g.mul(a, 22.)), .5)), .40, .34), g.ramp(word, .35, .42), g.ramp(g.do('ABSOLUTE', g.sub(t, .46)), .115, .105)); hole = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.do('FRACT', g.mul(a, 22.)), .5)), .10, .16, 1, 0), g.ramp(g.do('ABSOLUTE', g.sub(t, g.add(.40, g.mul(n.outputs[0], .12)))), .055, .045)); mark_ = g.mul(stroke, g.sub(1, hole)) if mould else 0.
        crack_ = g.mul(g.ramp(g.cells(1.1, 'DISTANCE_TO_EDGE', .7), .035, .0), g.ramp(g.fog(6., 4, off=7.), .50, .66)); c = g.mix(b, (.016, .0155, .015), (.040, .038, .036)); c = g.mix(g.mul(crack_, .7), c, (.006, .006, .006)); c = g.mix(g.mul(g.edge(.25), .5), c, (.075, .070, .064)); c, k, d = dusted(g, c, g.ramp(f, .3, .7, .74, .90), .80)
        h = g.add(g.mul(rib, .10), g.add(g.mul(teeth, .06), g.add(g.mul(f, .012), g.mul(crack_, -.05)))); return c, k, 0., g.add(h, g.mul(mark_, .085)) if mould else h
    return make
def enamel(tone, amount, size=60.): # paint on steel that chipped and rusted
    def make(g):
        a, b, f = g.fog(9, 6, .62), g.fog(1.6, 7, .72, off=5.), g.fog(.3, 5, .7); c = g.mix(a, tuple(v * .78 for v in tone), tone); c = g.mix(g.mul(g.ramp(b, .5, .75), .25), c, tuple(v * .55 for v in tone)); shut = g.sub(1, g.ramp(g.hollow(2.0), .25, .9)); rc, rm = rust(g, g.add(g.mul(shut, .34), g.add(g.mul(g.edge(.3), .42), g.ramp(g.fog(7, 7, .7, .8, 3.), .40, .74, 0., amount))), size, .025)
        lip = g.mul(g.ramp(rm, .15, .5), g.ramp(rm, .85, .5)); c = g.mix(g.mul(lip, .4), c, (.13, .06, .03)); c = g.mix(rm, c, rc); c, r, k = dusted(g, c, g.mix(rm, g.ramp(f, .3, .7, .38, .52), .88), .55); return c, r, 0., g.add(g.mul(rm, -.018), g.add(g.mul(rm, f, .05), g.mul(b, .006)))
    return make
def raw(g): # forged steel, brown and greasy
    a, f = g.fog(2.5, 6, .65), g.fog(.3, 5, .7); c = g.mix(a, (.030, .024, .020), (.105, .070, .048)); c = g.mix(g.mul(g.edge(.12), g.ramp(a, .35, .55)), c, (.20, .17, .145)); return c, g.ramp(f, .3, .7, .55, .80), 0., g.mul(f, .03)
def lathe_(prof, mat, n=72, axis=(0, 1, 0), at=(0, 0, 0), angle=.6): # a closed ring turned about an axis: prof is a loop of (radius, along)
    w = Vector(axis).normalized(); u = Vector((1, 0, 0)) if abs(w.x) < .9 else Vector((0, 1, 0)); u = (u - w * u.dot(w)).normalized(); v = w.cross(u); at = Vector(at); k = len(prof); V = [at + (u * cos(a) + v * sin(a)) * r + w * h for a in [i * 2 * pi / n for i in range(n)] for r, h in prof]; F = [(i * k + j, ((i + 1) % n) * k + j, ((i + 1) % n) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(n) for j in range(k)]; o = quads(V, F, mat, True, angle); upright(o); return o
def upright(o): b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free(); return o
def less(o, tools): # what the punch took out
    for t in tools: m = o.modifiers.new('b', 'BOOLEAN'); m.operation, m.object, m.solver = 'DIFFERENCE', t, 'EXACT'; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='b'); parts.remove(t); bpy.data.objects.remove(t)
    sharp(o, .6); return o
def nut(at, axis, m, r=1.35, h=1.3): # six sides on a washer, the end of its bolt standing out
    turned(at, [(r * 1.5, 0), (r * 1.5, .25), (r * 1.15, .3)], m, axis, 16); p = Vector(at) + Vector(axis) * .28; turned(p, [(r * 1.12, 0), (r * 1.12, h * .85), (r * .92, h), (.55, h)], m, axis, 6); turned(p + Vector(axis) * h, [(.62, -.1), (.62, .55), (.45, .7), (.01, .7)], m, axis, 10)
@good('TruckWheel', margin=.002)
def f(): # its outer side is +Y. A steel disc pressed deep between hub and rim, eight holes for the brakes to breathe, five nuts, a valve; the drum behind
    random.seed(3); R, w = 37., 17.; rub = stuff('tyre', tyre_(24., 35.5), .15); steel_ = stuff('cream', enamel((.42, .365, .24), .64)); dark_ = stuff('raw', raw)
    prof = [(.625, -.40), (.655, -.455), (.72, -.492), (.80, -.50), (.89, -.485), (.945, -.455), (.978, -.40), (.985, -.2), (.988, 0), (.985, .2), (.978, .40), (.945, .455), (.89, .485), (.80, .50), (.72, .492), (.655, .455), (.625, .40), (.60, .30), (.60, -.30)]; lathe_([(R * r, w * y) for r, y in prof], rub, 72, angle=1.)
    for i in range(36):
        for sy in (-1, 1): a = (i + .25 * sy) * 2 * pi / 36; soften(box((R * .987 * cos(a), sy * w * .27, R * .987 * sin(a)), (R * 2 * pi / 36 * .62, w * .40, 2.6), rub, (0, -a + pi / 2, sy * .32)), .3)
        a = (i + .5) * 2 * pi / 36; soften(box((R * .985 * cos(a), 0, R * .985 * sin(a)), (R * 2 * pi / 36 * .5, w * .15, 2.4), rub, (0, -a + pi / 2, 0)), .3)
    lathe_([(24.0, 7.5), (23.6, 7.95), (23.0, 7.8), (22.5, 6.6), (22.2, 5.2), (20.6, 4.2), (20.3, 2.), (20.3, -3.), (20.8, -4.4), (22.2, -5.4), (22.5, -6.6), (23.0, -7.8), (23.6, -7.95), (24.0, -7.5), (23.1, -6.4), (22.9, -5.), (21.3, -3.8), (20.9, -2.6), (20.9, 1.6), (21.2, 3.6), (22.9, 4.9), (23.1, 6.4)], steel_)
    d = lathe_([(20.5, 1.2), (19.6, .2), (18.4, -.9), (16.8, -1.5), (15., -1.2), (13.2, .2), (11.9, 1.5), (10.8, 2.1), (6.4, 2.1), (6.4, 1.4), (10.6, 1.4), (11.5, .9), (12.7, -.4), (14.6, -1.9), (16.8, -2.2), (18.7, -1.6), (20.0, -.5), (20.5, .3)], steel_, 72); less(d, [turned((16.6 * cos(a), -6, 16.6 * sin(a)), [(.01, 0), (1.75, 0), (1.75, 10), (.01, 10)], steel_, (0, 1, 0), 18) for a in [(i + .5) * 2 * pi / 8 for i in range(8)]])
    turned((0, 0, 0), [(6.5, 0), (6.5, 2.6), (5.9, 3.2), (5.6, 5.6), (5.3, 6.6), (4.4, 7.2), (3.9, 7.0), (3.6, 7.3), (.01, 7.5)], dark_, (0, 1, 0), 32); [nut((8.7 * cos(a), 2.1, 8.7 * sin(a)), (0, 1, 0), dark_) for a in [i * 2 * pi / 5 + .3 for i in range(5)]]
    lathe_([(17.4, -2.9), (18.2, -3.4), (18.2, -7.9), (17.6, -8.3), (16.2, -8.3), (16., -7.6), (6.2, -7.2), (6., -8.6), (4.2, -8.9), (4.1, -6.), (4.1, -3.)], dark_, 48); [nut((11. * cos(a), -7.4, 11. * sin(a)), (0, -1, 0), dark_, .9, .8) for a in [i * 2 * pi / 6 for i in range(6)]]; turned((0, -9., 0), [(4.2, 0), (3.6, .1), (3.4, -1.), (.01, -1.)], dark_, (0, 1, 0), 20)
    pipe(path((20.4, 2.5, 0), (19.6, 4.2, .1), (19.3, 6.6, .2), n=3), .38, rub, 8); turned((19.3, 6.4, .2), [(.52, 0), (.52, 1.3), (.3, 1.5), (.01, 1.5)], dark_, (0, 1, 0), 10)

@good('PlaneWheel', margin=.003)
def f(): # it lies on its side, the sprung leg it was torn off with stands up from it. The leg itself is the old one's, made round at its edges
    random.seed(8); rub = stuff('plane tyre', tyre_(16.5, 30., axis='own'), .15); cast = stuff('cast', enamel((.17, .168, .15), .40, 30.)); leg = stuff('leg', enamel((.165, .165, .135), .72, 45.)); dark_ = stuff('raw', raw); n = Vector((0, .1045, .9945)); c = Vector((0, 0, 5.9)); T = Matrix.Translation(c * .01) @ n.to_track_quat('Z', 'Y').to_matrix().to_4x4(); first = len(parts)
    P = [(16.2 + 7.0 + 7.0 * cos(t) * (1 if cos(t) > 0 else 1.0), 9.7 * sin(t)) for t in [i * 2 * pi / 26 for i in range(26)]]; P = [(r, max(-8.9, min(8.9, h * (1.06 if abs(h) > 5 else 1)))) for r, h in P]; t = lathe_(P, rub, 72, (0, 0, 1), angle=1.5)
    for s in (1, -1): lathe_([(17.4, s * 5.2), (17.2, s * 6.5), (16.4, s * 6.9), (15.7, s * 6.3), (15.2, s * 4.8), (13.6, s * 3.5), (8.6, s * 3.0), (6.6, s * 4.2), (5.4, s * 6.4), (4.3, s * 6.6), (4.2, s * 1.), (15.5, s * 1.)], cast, 60, (0, 0, 1)); [soften(box((11. * cos(a), 11. * sin(a), s * 3.7), (5.4, 1.1, 1.6), cast, (0, 0, a)), .3) for a in [i * pi / 4 for i in range(8)]]; [nut((13. * cos(a), 13. * sin(a), s * 3.6), (0, 0, s), dark_, .62, .6) for a in [(i + .5) * pi / 4 for i in range(8)]]
    turned((0, 0, -7.6), [(.01, 0), (2.2, 0), (2.6, .5), (2.6, 17.), (2.2, 17.4), (.01, 17.4)], dark_, (0, 0, 1), 20); lathe_([(4.4, 7.), (9.2, 7.), (9.2, 7.6), (4.4, 7.6)], dark_, 40, (0, 0, 1)); soften(box((8.4, 0, 8.4), (4.6, 5.4, 3.), dark_), .5); pipe(path((9., 1.5, 9.8), (7., 4., 13.), (1., 7., 15.), (-3., 12., 21.), n=5), .42, rub, 8); pipe(path((22.6, 0, 9.2), (21.2, .3, 8.2), n=2), .35, dark_, 7)
    for o in parts[first:]: tag(o, 'own', [tuple(v.co * 100) for v in o.data.vertices]); o.data.transform(T)
    rows = ((-5, 5, 4.9, 18.5), (-6.2, 4.6, 15., 23.4), (-7.5, 4.1, 25.4, 28.1), (-8.7, 3.7, 35.7, 33.), (-9.9, 3.3, 45.3, 38.), (-11., 3., 53.8, 43.5), (-11.9, 2.9, 61., 49.6), (-12.7, 2.9, 67.1, 56.2), (-13.5, 2.9, 72.5, 63.), (-14.2, 3., 77.8, 69.9), (-15., 3., 83.4, 76.6)); V = [q for x0, x1, y, z in rows for q in ((x0, y, z), (x1, y, z), (x1, y - 2.6, z + 1.), (x0, y - 2.6, z + 1.))]; k = len(rows)
    q = upright(quads(V, [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(k - 1) for j in range(4)] + [(3, 2, 1, 0), (4 * k - 4, 4 * k - 3, 4 * k - 2, 4 * k - 1)], leg, True, .9)); m = q.modifiers.new('b', 'BEVEL'); m.width, m.segments, m.limit_method, m.angle_limit = .006, 3, 'ANGLE', .9; bpy.context.view_layer.objects.active = q; bpy.ops.object.modifier_apply(modifier='b'); q.data.polygons.foreach_set('use_smooth', [True] * len(q.data.polygons))
    lay = Vector((0, -.43, .90)); soften(box((0, 5.2, 16.6), (12.4, 8.5, 5.4), dark_, (.43, 0, 0)), .6); rod((0, .6, 12.), (0, 2.6, 17.), 3.2, dark_, 16); [nut((x, y, z), lay, dark_, .85, .9) for x in (-3., 3.) for y, z in ((5.2, 20.1), (10.4, 22.6))]; [nut((x, 77.6, 72.9), Vector((0, -.77, .64)), dark_, .85, .9) for x in (-10., -1.)]

# ---- salt: a dried pool by the sea
def brine(): # the bed under the crust: damp grey sand, white where it dried
    def make(): a, b, f = (goods_cloud(b_, s_) for b_, s_ in ((1.7, 3), (1.1, 8), (.5, 12))); k = np.clip((a * .7 + b * .5 - .52) * 5, 0, 1)[..., None]; c = (.24 + .16 * b + .08 * f)[..., None] * np.array([1.12, 1., .84]) * (1 - k) + (.50 + .20 * f)[..., None] * np.array([1.02, 1., .95]) * k; z = a * 2 + b * 1.5 + f * .5; nx, ny = np.roll(z, 1, 1) - np.roll(z, -1, 1), np.roll(z, -1, 0) - np.roll(z, 1, 0); v = np.stack([nx * 5, ny * 5, np.ones_like(z)], 2); v /= np.linalg.norm(v, axis=2, keepdims=True); return surface('SaltBed', picture(save(c, 'saltbed_c.jpg')), picture(save(v * .5 + .5, 'saltbed_n.jpg'), data=True), None, k=.85)
    return once('SaltBed', make)
def goods_cloud(beta, seed): return cloud(1024, beta, seed=seed)
def crust(): # salt that dried in the sun: coarse white grains, blisters, sand blown over it, hair cracks
    def make():
        n = 2048; a, b, f, h = (cloud(n, q, seed=s_) for q, s_ in ((1.8, 21), (1.2, 22), (.6, 23), (.25, 24))); w = cloud(n, 1.7, seed=25); gy, gx = np.gradient(w); hair = np.clip(1 - np.abs(w - .5) / (np.hypot(gx, gy) + 1e-5) / 1.6, 0, 1) * np.clip((a - .42) * 6, 0, 1); w = cloud(n, 1.5, seed=26); gy, gx = np.gradient(w); hair = np.maximum(hair, .7 * np.clip(1 - np.abs(w - .47) / (np.hypot(gx, gy) + 1e-5) / 1.2, 0, 1) * np.clip((b - .5) * 6, 0, 1))
        sand = np.clip((a * .8 + b * .6 - .88) * 4.5, 0, 1) * (.35 + .65 * f); c = (.70 + .16 * b + .09 * f)[..., None] * np.array([1., .985, .955]); c = c * (1 - .55 * sand[..., None]) + np.array([.42, .33, .225]) * (.55 * sand[..., None]); c *= (1 - .62 * hair)[..., None]; z = b * 7 + f * 3.4 + h * 1.2 - hair * 1.4; nx, ny = np.roll(z, 1, 1) - np.roll(z, -1, 1), np.roll(z, -1, 0) - np.roll(z, 1, 0); v = np.stack([nx * 1.6, ny * 1.6, np.ones_like(z)], 2); v /= np.linalg.norm(v, axis=2, keepdims=True); return surface('SaltPan', picture(save(c, 'saltpan_c.jpg')), picture(save(v * .5 + .5, 'saltpan_n.jpg'), data=True), None, k=.72)
    return once('SaltPan', make)
def crystal(): return once('SaltCrystal', lambda: flat('SaltCrystal', (.62, .59, .57), .22))
@piece('OutcropSalt')
def f(): # the crust broke into plates with raised rims; round the edge they thin out and lie loose, in the middle the ground pushed them up against each other
    from scipy.spatial import Voronoi
    r = random.Random(14); top = crust(); bed = lambda x, y, t: 6.4 * (1 - t ** 2.6) - 6. * t ** 9 + 1.6 * n2(x * .03, y * .03, 2) + .7 * n2(x * .11, y * .11, 5); d = disc(bed, 138, brine(), 84, 22, 110.); P = []
    while len(P) < 105:
        p = (r.uniform(-175, 175), r.uniform(-175, 175)); q = math.hypot(p[0] - 6, p[1] + 4); k = 15 if q < 40 else 27
        if all(math.hypot(p[0] - a, p[1] - b) > k for a, b in P) or r.random() < .0004: P.append(p)
        elif r.random() < .002: P.append((r.uniform(-175, 175), 260 + len(P)))
    bpy.context.view_layer.update(); vor = Voronoi(np.array(P + [(900 * cos(a), 900 * sin(a)) for a in (0, 1, 2, 3, 4, 5)]))
    for i, c in enumerate(P):
        R = vor.regions[vor.point_region[i]]; far = math.hypot(*c)
        if -1 in R or not R or far > 141 + 9 * n2(c[0] * .05, c[1] * .05, 9): continue
        W = [Vector((*vor.vertices[j], 0)) for j in R]; mid = Vector((*c, 0)); W.sort(key=lambda p: math.atan2(p.y - c[1], p.x - c[0])); size = sum((p - mid).length for p in W) / len(W)
        if size > 60: continue
        core = max(0, 1 - math.hypot(c[0] - 6, c[1] + 4) / 46); rim = max(0, (far - 92) / 45); shrink = 1 - (1.5 + 5 * rim * r.random()) / size; t = r.uniform(4.6, 6.6) * (1 - .30 * rim); lean = .52 * core * r.uniform(.6, 1.2) + .13 * rim * r.random() + .025; a = math.atan2(c[1] + 4, c[0] - 6) if core else r.uniform(0, 6.3); hz = lambda x, y: bed(x, y, min(1, math.hypot(x, y) / 138)); up = Vector((hz(c[0] - 9, c[1]) - hz(c[0] + 9, c[1]), hz(c[0], c[1] - 9) - hz(c[0], c[1] + 9), 18)).normalized(); rot = Matrix.Rotation(-lean, 3, Vector((-sin(a), cos(a), 0))) @ Vector((0, 0, 1)).rotation_difference(up).to_matrix(); at = Vector((c[0], c[1], bed(c[0], c[1], min(1, far / 138)) + t * .30 + 7.5 * core)); u0 = r.uniform(0, 5)
        m = max(3, int(size / 7.)); L = []
        for p, q in zip(W, W[1:] + W[:1]):
            for j in range(m if (q - p).length > 9 else 2): k = j / (m if (q - p).length > 9 else 2); s_ = p.lerp(q, k) - mid; s_ *= shrink * (1 - .06 * (abs(2 * k - 1) ** 6)); s_ += s_.normalized() * (2.0 * n2(s_.x * .11 + u0, s_.y * .11) + 1.0 * n2(s_.x * .35, s_.y * .35 + u0)); L.append(s_)
        lift = lambda q: (lambda h_: h_[1].z * 100 if h_[0] else -9.)(d.ray_cast(Vector((q.x, q.y, 200)) * .01, Vector((0, 0, -1)))); at.z += max(0, max(lift(w_) - w_.z for w_ in [at + rot @ (p * e) for p in L for e in (.4, .75, 1.)]) - t * .15) # no plate goes under the bed it lies on
        n = len(L); rings = [(.55, .42, 0), (.80, .50, 0), (.91, .80, 0), (.97, .84, 0), (1.01, .50, 1), (.985, .05, 1), (1.03, -.22, 1), (.95, -.50, 1)]; V, UV = [Vector((0, 0, t * .5))], [(c[0] / 95, c[1] / 95)]
        run_ = [0.]; [run_.append(run_[-1] + (q_ - p_).length) for p_, q_ in zip(L, L[1:])]
        for e, z, drop in rings:
            for jj, p in enumerate(L): q = p * e; q += Vector((n2(q.y * .22, z * 3, u0), n2(q.x * .22, z * 3, u0 + 4), 0)) * (1.1 if e > .95 else 0); q.z = t * z + .55 * n2(q.x * .09 + u0, q.y * .09) + .28 * n2(q.x * .3, q.y * .3, u0); V.append(q); UV.append((run_[jj] / 95 + u0, (t * z + c[1]) / 95) if drop else ((c[0] + q.x) / 95, (c[1] + q.y) / 95))
        F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)] + [(1 + g_ * n + j, 1 + (g_ + 1) * n + j, 1 + (g_ + 1) * n + (j + 1) % n, 1 + g_ * n + (j + 1) % n) for g_ in range(len(rings) - 1) for j in range(n)]; uv_ = []
        for fc in F: # the sides go on where the top ends, on a picture of their own
            tops, sides_ = [v for v in fc if v < 1 + 4 * n], [v for v in fc if v >= 1 + 4 * n]
            for v in fc: j = (v - 1) % n; j_ = n if j == 0 and any((w - 1) % n == n - 1 for w in fc if w) else j; whole = run_[-1] + (L[0] - L[-1]).length; rs = whole if j_ == n else run_[j]; g_ = (v - 1) // n; uv_.append(((rs / 95 + u0), (t * rings[g_][1] + c[1]) / 95) if sides_ else UV[v])
        o = mesh('plate', [at + rot @ q for q in V], F, top, uv_); parts.append(o); sharp(o, .75)
    bpy.context.view_layer.update()
    for _ in range(90): a, q = r.uniform(0, 6.3), r.gauss(1.0, .35); s = r.uniform(.9, 3.2); x, y = (6 + 34 * q * cos(a), -4 + 30 * q * sin(a)) if r.random() < .55 else (128 * cos(a) * r.uniform(.8, 1.05), 128 * sin(a) * r.uniform(.8, 1.05)); hit = d.ray_cast(Vector((x, y, 200)) * .01, Vector((0, 0, -1))); hit[0] and soften(box((x, y, hit[1].z * 100 + s * .3), (s, s * r.uniform(.7, 1), s * r.uniform(.6, 1)), crystal(), (r.uniform(-.5, .5), r.uniform(-.5, .5), a), 40), .12)

# ---- a dry branch: it fell with its fork, lost most of its bark and split as it dried
def weathered(g):
    own(g); u, v, w = g.attr('limb'); a, b = g.fog(3., 6, .65), g.fog(.8, 6, .7, off=4.); long = lambda s, o_, d=5: (lambda n: (g.put(n.inputs['Vector'], (lambda q: (g.put(q.inputs[0], g.mul(g.do('COSINE', u), s)), g.put(q.inputs[1], g.mul(g.do('SINE', u), s)), g.put(q.inputs[2], g.add(g.mul(v, .16), o_)), q.outputs[0])[-1])(g.new('CombineXYZ'))), setattr(n.inputs['Scale'], 'default_value', 1), setattr(n.inputs['Detail'], 'default_value', d), setattr(n.inputs['Roughness'], 'default_value', .7), n.outputs[0])[-1])(g.new('TexNoise'))
    grain, split_ = long(6., 3.), long(2.2, 40., 3); crack_ = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(split_, .5)), .020, .004), g.ramp(a, .42, .58)); wood_ = g.mix(grain, (.075, .058, .042), (.265, .215, .160)); wood_ = g.mix(g.mul(g.ramp(a, .5, .72), .5), wood_, (.30, .275, .235)); wood_ = g.mix(crack_, wood_, (.022, .017, .013))
    left = g.ramp(g.add(g.add(g.fog(6., 6, .62, off=11.), g.mul(g.sub(b, .5), .28)), g.mul(w, -.6)), .425, .455); fur = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(long(3.6, 60., 4), .5)), .0, .055), g.ramp(g.do('ABSOLUTE', g.sub(g.fog(1.5, 5, .7, off=33.), .5)), .0, .03, .55, 1.)); bark = g.mix(b, (.040, .030, .022), (.150, .115, .085)); bark = g.mix(g.mul(g.sub(1, fur), .8), bark, (.018, .013, .010)); bark = g.mix(g.mul(g.ramp(g.fog(1.6, 6, .7, off=20.), .56, .66), .75), bark, (.27, .285, .225)); c = g.mix(left, wood_, bark)
    under = g.sub(1, g.ramp(g.hollow(1.6), .3, .9)); c = g.mix(g.mul(under, .5), c, (.035, .026, .018)); c = g.mix(g.ramp(w, .5, .9), c, g.mix(grain, (.20, .135, .080), (.46, .36, .25))); return c, g.ramp(grain, .3, .7, .74, .92), 0., g.add(g.mul(left, g.add(.10, g.mul(fur, .07))), g.add(g.mul(grain, .055), g.mul(crack_, -.12)))
def limb(q, r0, r1, m, tris, seed, snapped=True): # a bough along q: bends at old knots, thins, ends in splinters
    q = path(*q, n=14); k, n = len(q), 40; V, A = [], []; L = [0.]; [L.append(L[-1] + (b - a).length) for a, b in zip(q, q[1:])]; up = (q[1] - q[0]).orthogonal().normalized(); off = Vector((seed * 3.7, seed * 1.3, 0)); rows = []
    for i in range(k):
        w = (q[min(i + 1, k - 1)] - q[max(i - 1, 0)]).normalized(); up = (up - w * up.dot(w)).normalized(); s = w.cross(up); t = L[i] / L[-1]; r = r0 + (r1 - r0) * t ** .8; r *= 1 + .16 * noise.noise(Vector((L[i] * .16, seed, 0))) + .22 * max(0, noise.noise(Vector((L[i] * .30, seed, 9)))); rows.append((q[i], up.copy(), s, w, r, L[i]))
    def row(p, up, s, w, r, l, e, torn, tag_): 
        for j in range(n): a = 2 * pi * j / n; d = up * cos(a) + s * sin(a); f_ = 1 + .11 * noise.noise(Vector((cos(a) * 1.3, sin(a) * 1.3, l * .10)) + off) + .05 * noise.noise(Vector((cos(a) * 3.5, sin(a) * 3.5, l * .07)) + off); V.append(p + d * r * f_ * e + w * torn * (noise.noise(Vector((cos(a) * 2.6, sin(a) * 2.6, seed))) + .6 * noise.noise(Vector((cos(a) * 7, sin(a) * 7, seed * 2.))))); A.append((a, l, tag_))
    ends = ((.05, .55), (.45, .85), (.82, .75), (.97, .5)); p, u_, s, w, r, l = rows[0]
    for e, tn in ends: row(p, u_, s, w, r, l, e, tn * r * 1.5, 1.)
    [row(*q_, 1., 0. if 0 < i < k - 1 else rows[i][4] * .7, 0.) for i, q_ in enumerate(rows)]; p, u_, s, w, r, l = rows[-1]
    for e, tn in ends[::-1]: row(p, u_, s, w, r, l, e, tn * r * 1.8, 1.)
    N_ = len(V) // n; F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(N_ - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((N_ - 1) * n, N_ * n))]; o = upright(quads(V, F, m, True, 1.2)); tag(o, 'limb', A); mark(o, off * 10); o['tris'] = tris; return o
@good('DryBranch', size=1024, reach=.35, margin=.004)
def f(): # its thick end to -Y; it lies on three points and stands off the ground between them
    random.seed(4); m = stuff('weathered', weathered, 0)
    limb([(-2.5, -26, 2.2), (-.5, -14, 4.0), (1.5, -4, 5.0), (-.5, 6, 4.0), (-4.5, 15, 4.4), (-7, 25.5, 7.6)], 2.5, .75, m, 1100, 1.); limb([(1., -3, 4.9), (5., 2.5, 6.2), (8.5, 9.5, 4.6), (10.5, 17, 2.), (13.2, 22.5, 1.4)], 1.65, .5, m, 700, 2.)
    limb([(-1.2, 7.5, 4.2), (-5, 9.5, 7.4), (-9, 11.5, 11.8), (-12.6, 11, 16.6)], .95, .32, m, 380, 3.); limb([(8., 8.2, 4.8), (8.8, 11.5, 8.4), (7.4, 15.5, 12.4)], .62, .26, m, 240, 4.); limb([(-.4, -13, 3.8), (-4.6, -11.5, 4.6), (-9.6, -12.5, 3.), (-13.4, -9.5, .9)], .9, .34, m, 320, 5.); limb([(-5.4, 18.5, 5.2), (-3, 21.5, 8.6), (-2.6, 24.8, 11.4)], .5, .22, m, 160, 6.)

if __name__ == '__main__': run(tuple(pieces))
