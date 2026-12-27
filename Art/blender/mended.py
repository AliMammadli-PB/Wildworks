"""What looked like a toy from near by, made anew: live coals, the ores and the clay that stand out of the ground, the heaps that ride on a belt, two wheels, a bed of salt, a dry branch.
  blender -b -P Art/blender/mended.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
Each wears one baked surface (goods.py), but the salt, whose pictures repeat. These take the place of the pieces of the same names in camping.py, road.py, wreck.py, beds.py and nature.py: do not run those for them. Our own shapes; centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ores import *
import goods, ores, heaps, camping, cv2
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
    a, b, f = g.fog(5, 6, .62), g.fog(1.1, 6, .7), g.fog(.14, 5, .72); c = g.mix(a, (.105, .100, .095), (.25, .24, .228)); c = g.mix(g.mul(g.ramp(b, .5, .75), .5), c, (.36, .35, .335)); where = g.new('NewGeometry'); at = g.new('SeparateXYZ'); g.put(at.inputs[0], where.outputs['Position']); out = g.mul(100., g.do('SQRT', g.add(g.mul(at.outputs[0], at.outputs[0]), g.mul(at.outputs[1], at.outputs[1])))); near = g.top(g.ramp(g.add(out, g.mul(g.sub(a, .5), 9.)), 19., 11.), g.mul(g.sub(1, g.ramp(g.hollow(2.4), .45, .95)), .9)); crumb = g.do('MAXIMUM', g.mul(g.ramp(g.cells(.36, warp=.7), .34, .24), g.ramp(g.fog(1.9, 5, off=5.), .46, .58)), g.mul(g.ramp(g.cells(.95, warp=.9), .36, .28), g.ramp(g.fog(3.1, 5, off=15.), .48, .58))); crumb = g.mul(crumb, g.top(near, g.ramp(g.fog(2.6, 3, off=44.), .59, .66, 0., .8))); c = g.mix(crumb, c, g.mix(f, (.010, .0095, .009), (.050, .047, .045))); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(1.6), .3, .9)), .6), c, (.045, .040, .037))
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
def hidden(p, n, low=-7.5): # under the ground, or inside another block
    if p.z < low: return True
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

# ---- the other ores in the ground, each broken as its own stone breaks
def built(seed, m, big, small, shape, move, low=.80): # big: (dims, at, turn, tris, top); small ones lie at the foot. What nobody can see of them goes
    from mathutils.bvhtree import BVHTree
    random.seed(seed); e = lambda k=.14: rnd(-k, k)
    for d, at, t, tris, top in big: o = rock(d, m, tris, shape['cuts'], [((1, e(), e()), rnd(.80, .92)), ((-1, e(), e()), rnd(.80, .92)), ((e(), 1, e()), rnd(.80, .92)), ((e(), -1, e()), rnd(.80, .92)), (top, .80)], low, shape['coarse'], shape['fine'], shape['dent'], move, notch=shape['notch'], grit=1., fineness=7); scatter(o, at, t)
    WITHIN[:] = [BVHTree.FromPolygons([v.co for v in o.data.vertices], [tuple(q.vertices) for q in o.data.polygons]) for o in parts]
    for d, at, t in small: scatter(rock(d, m, int(80 + 5 * d[0]), 7, [((0, 0, 1), .8), ((0, 0, -1), .8), ((1, .2, 0), .85), ((-1, 0, .2), .85)], .72, .04, .015, 4, None, notch=2, grit=1., fineness=6), at, t)
def joints(size, deep): # the rock is parted by cracks that cross it: along each a groove, and each block between stands a little out or back
    def move(p, off):
        n = noise.noise; w = p + 9. * Vector((n(p * .016 + off), n(p * .016 + off + Vector((7, 0, 0))), n(p * .016 + off + Vector((0, 9, 0))))); d, at = noise.voronoi(Vector((w.x / size, w.y / size, w.z / size * 1.35)) + off * .1); gap = d[1] - d[0]; u = p.normalized(); c = at[0]; s = deep * 1.25 * n(c * 5.3); s -= deep * .60 * max(0, 1 - gap / .06) ** 1.5 * max(0, min(1, .35 + 2.2 * n(p * .021 + off * 3))); return p + u * s * min(1, p.length / 25)
    return move
def weather(g, z, up, b, f, c, lichen=(.30, .31, .26), dust_=(.21, .165, .125)): # dust on what lies flat, lichen in places, soil at the foot
    dust = g.mul(g.ramp(up, .5, .95), g.ramp(b, .40, .66), .5); c = g.mix(dust, c, dust_); moss = g.mul(g.ramp(g.fog(3.4, 7, .74, .5, 12.), .60, .68), g.ramp(up, -.1, .6), g.ramp(g.fog(38., 3, off=3.), .50, .62), .8); c = g.mix(moss, c, g.mix(f, tuple(v * .55 for v in lichen), lichen)); soil = g.mul(g.ramp(g.add(z, g.mul(g.sub(b, .5), 34.)), 16., -2.), .75); return g.mix(soil, c, g.mix(f, (.095, .066, .045), (.20, .15, .105))), g.top(dust, g.top(moss, soil))
def gossan(g): # copper ore as it stands in the open: a brown, rusty cap leached by rain; green crusts where water came out of its cracks and ran down; blue in few places
    own(g); z, up = real(g); a, b, f = g.fog(30., 7, .62), g.fog(6.5, 7, .7, .4, 17.), g.fog(1.1, 7, .74); c = g.mix(a, (.070, .056, .044), (.190, .155, .120)); c = g.mix(g.mul(g.ramp(f, .50, .72), .40), c, (.29, .25, .205)); c = g.mix(g.ramp(f, .42, .26, 0, .55), c, (.045, .036, .030))
    shut = g.sub(1, g.ramp(g.hollow(9.), .30, .92)); drip = g.fog(5., 7, .68, off=31., stretch=(1, 1, 8)); crack = g.ramp(g.do('ABSOLUTE', g.sub(g.fog(26., 6, .58, .8, 41.), .5)), .034, .004); rust_ = g.ramp(g.add(g.mul(g.ramp(z, 60., 165.), .34), g.add(g.mul(shut, .40), g.add(g.mul(g.sub(b, .5), .9), g.mul(g.sub(drip, .5), .7)))), .13, .46); c = g.mix(g.mul(rust_, g.ramp(f, .2, .6, .5, 1.), .85), c, g.mix(f, (.095, .036, .017), (.235, .108, .046)))
    where = g.ramp(g.fog(46., 4, .55, off=57.), .38, .56); rag = g.add(g.mul(where, .55), g.add(g.mul(shut, .42), g.add(g.mul(g.sub(drip, .5), 1.1), g.add(g.mul(g.sub(b, .5), .8), g.mul(crack, .30))))); skin_ = g.mul(g.ramp(rag, .47, .72), g.ramp(f, .24, .5, .35, 1.)); knob = g.cells(1.9, warp=.6); green = g.mix(g.fog(3.6, 7, .7, off=3.), (.026, .088, .060), (.085, .190, .130)); green = g.mix(g.mul(g.ramp(f, .55, .78), .55), green, (.30, .43, .34)); green = g.mix(g.mul(g.ramp(knob, .30, .62), .5), green, (.012, .050, .034)); near = g.mul(g.ramp(rag, .26, .46), g.sub(1, skin_)); c = g.mix(g.mul(near, .7), c, g.mix(f, (.060, .032, .017), (.17, .10, .05))); c = g.mix(g.mul(skin_, .92), c, green)
    az = g.mul(g.ramp(g.fog(4.2, 6, .7, .4, 23.), .60, .67), g.ramp(rag, .36, .54)); c = g.mix(g.mul(az, .85), c, g.mix(f, (.012, .030, .105), (.040, .090, .25))); c, k = weather(g, z, up, b, f, c); e = g.mul(g.edge(.9), g.ramp(b, .38, .56), .4); c = g.mix(e, c, (.33, .29, .245))
    return c, g.mix(g.top(skin_, az), g.ramp(f, .3, .7, .78, .95), g.ramp(f, .3, .7, .52, .74)), 0., g.add(g.mul(f, .60), g.add(g.mul(b, 1.0), g.add(g.mul(skin_, g.add(.18, g.mul(g.sub(1, knob), .35))), g.mul(crack, -.55))))
@good('OutcropCopperOre', size=4096, reach=5., margin=.0015, cut=hidden)
def f():
    built(31, stuff('gossan', gossan, 0), (((146, 140, 176), (-14, 20, 72), (.10, -.12, .30), 3900, (.35, -.30, 1)), ((122, 104, 112), (42, -50, 30), (.14, .16, -.35), 2200, (.30, -.45, 1)), ((92, 84, 82), (-62, -46, 18), (.10, -.20, .9), 1300, (-.35, -.25, 1))),
        (((46, 38, 28), (74, 44, 3), (.2, .1, .4)), ((40, 32, 24), (-20, -92, 2), (-.2, .15, 1.9)), ((34, 26, 20), (18, -102, 0), (.2, -.2, .8)), ((26, 22, 15), (-92, -4, 0), (.2, .2, .3)), ((24, 18, 14), (92, -14, -1), (.1, .3, 2.2)), ((42, 34, 24), (-72, 58, 2), (.1, .2, 1.3)), ((20, 15, 11), (-58, -98, -1), (0, .3, 1.7)), ((17, 14, 10), (64, -108, -1), (.2, .2, 0))), dict(cuts=8, coarse=.06, fine=.014, dent=9, notch=3), joints(46., 9.))
def norite(g): # ilmenite in the rock it came up with: black and heavy with a dull steel shine, grains that break in flat faces; the pale feldspar lies between them in lenses, not in stripes
    own(g); z, up = real(g); a, b, f = g.fog(26., 7, .62), g.fog(6., 7, .7, .4, 17.), g.fog(1., 7, .74); face = g.grey(g.cells(2.3, warp=.5, out=1)); c = g.mix(g.add(g.mul(face, .55), g.mul(a, .45)), (.019, .019, .022), (.066, .066, .073)); c = g.mix(g.ramp(f, .56, .74, 0, .45), c, (.135, .130, .130))
    lens = g.add(g.fog(15., 7, .70, .7, 9., (1, 1, 2.6)), g.mul(g.sub(g.fog(2.2, 6, .7, off=3.), .5), .42)); pale = g.mul(g.ramp(lens, .60, .67), g.ramp(g.fog(1.7, 6, .74, .4, 77.), .34, .52)); seed = g.mul(g.ramp(g.cells(2.6, warp=.7), .26, .15), g.ramp(g.fog(11., 5, off=19.), .46, .60)); pale = g.top(pale, g.mul(seed, .8)); c = g.mix(g.mul(pale, .85), c, g.mix(f, (.155, .145, .130), (.37, .355, .325)))
    shut = g.sub(1, g.ramp(g.hollow(8.), .30, .92)); drip = g.fog(5., 6, .68, off=31., stretch=(1, 1, 7)); rust_ = g.ramp(g.add(g.mul(shut, .55), g.add(g.mul(g.ramp(z, 46., -4.), .28), g.add(g.mul(g.sub(b, .5), .9), g.mul(g.sub(drip, .5), .8)))), .36, .74); c = g.mix(g.mul(rust_, g.ramp(f, .2, .6, .4, 1.), .72), c, g.mix(f, (.070, .040, .026), (.170, .098, .060))); c, k = weather(g, z, up, b, f, c, (.27, .28, .25)); e = g.mul(g.edge(.8), g.ramp(b, .38, .56), .5); c = g.mix(e, c, (.155, .150, .148))
    lit = g.mul(g.ramp(face, .52, .66), g.sub(1, pale), g.sub(1, rust_), g.sub(1, k)); return c, g.mix(lit, g.ramp(f, .3, .7, .66, .88), g.ramp(f, .3, .7, .30, .46)), 0., g.add(g.mul(f, .50), g.add(g.mul(b, .8), g.add(g.mul(face, .30), g.mul(pale, -.22))))
@good('OutcropTitanium', size=4096, reach=5., margin=.0015, cut=hidden)
def f():
    built(47, stuff('norite', norite, 0), (((112, 104, 118), (30, 10, 46), (.10, .20, .25), 2900, (.45, -.25, 1)), ((104, 92, 96), (-50, 14, 32), (-.12, -.16, -.40), 2300, (-.30, -.35, 1)), ((84, 62, 62), (-8, -36, 14), (.18, .05, .15), 1300, (.1, -.45, 1)), ((62, 54, 50), (84, -22, 10), (.1, .22, .9), 800, (.4, -.2, 1))),
        (((34, 26, 20), (-66, -46, 2), (.2, .1, .4)), ((28, 22, 16), (38, -62, 1), (-.2, .15, 1.9)), ((22, 16, 13), (-38, -66, 0), (.2, -.2, .8)), ((26, 20, 15), (-104, -8, 1), (.2, .2, .3)), ((18, 14, 11), (66, -62, -1), (.1, .3, 2.2)), ((24, 19, 14), (102, 28, 0), (.1, .2, 1.3)), ((14, 11, 8), (8, -70, -1), (0, .3, 1.7))), dict(cuts=8, coarse=.05, fine=.016, dent=12, notch=5), joints(40., 8.))
def reef(g): # a vein of milky quartz standing out of its rusty wall rock: cracked, iron stained in the cracks, worn dull outside, glassy where it broke
    own(g); z, up = real(g); a, b, f = g.fog(26., 7, .62), g.fog(6., 7, .7, .4, 17.), g.fog(1., 7, .74); crack = g.ramp(g.cells(13., 'DISTANCE_TO_EDGE', .8), .055, .0); fine_ = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.fog(9., 6, .62, 1., 41.), .5)), .018, .002), g.ramp(b, .4, .6)); c = g.mix(a, (.21, .205, .20), (.43, .415, .395)); c = g.mix(g.ramp(b, .44, .70, 0, .8), c, (.155, .160, .165)); c = g.mix(g.mul(g.ramp(f, .55, .74), .35), c, (.60, .585, .56))
    shut = g.sub(1, g.ramp(g.hollow(9.), .30, .92)); drip = g.fog(5., 6, .68, off=31., stretch=(1, 1, 7)); stain = g.ramp(g.add(g.mul(shut, .50), g.add(g.mul(crack, .34), g.add(g.mul(fine_, .25), g.add(g.mul(g.sub(b, .5), .9), g.mul(g.sub(drip, .5), .85))))), .16, .58); c = g.mix(g.mul(stain, g.ramp(f, .2, .6, .45, 1.), .85), c, g.mix(f, (.200, .100, .042), (.42, .27, .135)))
    wall = g.ramp(g.add(g.fog(44., 6, .60, .5, 71.), g.mul(g.ramp(z, 40., 0.), .16)), .50, .54); rock_ = g.mix(b, (.085, .066, .052), (.215, .175, .14)); rock_ = g.mix(g.mul(g.ramp(f, .5, .72), .5), rock_, (.30, .265, .225)); c = g.mix(g.mul(wall, .95), c, rock_); c, k = weather(g, z, up, b, f, c, (.25, .26, .22)); clean = g.mul(g.sub(1, wall), g.sub(1, k), g.sub(1, stain), g.ramp(b, .42, .58))
    return c, g.mix(clean, g.ramp(f, .3, .7, .66, .88), g.ramp(f, .3, .7, .24, .40)), 0., g.add(g.mul(f, .40), g.add(g.mul(b, .8), g.add(g.mul(crack, -.50), g.add(g.mul(fine_, -.12), g.mul(wall, -.25)))))
def druse_(g): # the crystals of it: one cannot look through them (they are drawn with the rock), so what makes them look clear is in the surface: dark and grey where they would be clear, white veils and cracks, milk and rust at the root, wet shine
    c, r, k, h = quartz(g); ores.GLASS.pop(g.m.name, None); goods.GLASS.pop('S_quartz', None); t, long, _ = g.attr('grown'); veil, f = g.fog(3.2, 7, .70, 1., 3.), g.fog(.8, 5, .7); deep = g.mix(g.fog(5., 4, off=8.), (.150, .150, .145), (.310, .305, .290)); milky = g.ramp(g.add(g.mul(g.sub(1, t), .75), g.mul(g.sub(veil, .5), 1.5)), .22, .80); c = g.mix(milky, deep, g.mix(veil, (.42, .41, .39), (.66, .645, .62))); crack = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.fog(4., 4, .6, 1.6, 9.), .5)), .012, .0), g.ramp(g.fog(5., 2, off=4.), .46, .6)); c = g.mix(g.mul(crack, .8), c, (.72, .72, .72)); c = g.mix(g.mul(g.ramp(t, .34, .0), g.ramp(g.fog(4., 6, .7, off=17.), .38, .60), .8), c, (.36, .19, .085)); c = g.mix(g.mul(g.edge(.35), .5), c, (.66, .66, .655)); return c, g.add(.07, g.add(g.mul(milky, .10), g.mul(g.ramp(f, .5, .8), .10))), 0., h
@good('OutcropQuartz', size=2048, reach=5., margin=.002, cut=hidden)
def f(): # crystals stand in the hollows between the blocks and lean out of them
    built(53, stuff('reef', reef, 0), (((118, 108, 170), (-10, 22, 66), (.08, -.14, .35), 3300, (.30, -.35, 1)), ((108, 92, 104), (38, -48, 28), (.12, .15, -.30), 1900, (.25, -.40, 1)), ((86, 78, 78), (-62, -36, 18), (.10, -.22, .8), 1200, (-.30, -.30, 1))),
        (((42, 34, 26), (72, 40, 3), (.2, .1, .4)), ((36, 28, 22), (-14, -92, 2), (-.2, .15, 1.9)), ((28, 22, 17), (-88, 18, 0), (.2, .2, .3)), ((22, 17, 13), (76, -92, -1), (.1, .3, 2.2)), ((38, 30, 22), (-62, 62, 2), (.1, .2, 1.3)), ((18, 14, 10), (-58, -90, -1), (0, .3, 1.7))), dict(cuts=8, coarse=.05, fine=.012, dent=8, notch=4), joints(42., 8.))
    q = stuff('druse', druse_, 0); big = [t for t in WITHIN]
    def grow(at, way_, n, long, r): # a cluster out of one crack: the middle ones longest
        at, way_ = Vector(at), Vector(way_).normalized(); hits = [t.ray_cast(at * .01, -way_) for t in big]; hits = [h for h in hits if h[0] is not None]
        if not hits: return
        foot = min(hits, key=lambda h: h[3])[0] * 100; s = way_.orthogonal().normalized(); t = way_.cross(s)
        for i in range(n): a, w = i * 2.4, math.sqrt((i + .3) / n); out = (s * cos(a) + t * sin(a)) * w; k = long * (1 - .55 * w) * rnd(.75, 1.15); crystal_(foot + out * r * n ** .5 * .72 - way_ * long * .16, way_ + out * rnd(.35, .75) + Vector((rnd(-.1, .1),) * 3), k, r * rnd(.55, 1.15) * (1 - .3 * w), q)
    for at, w, n, long, r in (((38, -60, 200), (.25, -.55, 1), 11, 62, 8.6), ((-48, -52, 170), (-.45, -.5, 1), 10, 50, 7.4), ((66, -150, 110), (.35, -1, .45), 8, 38, 6.), ((-14, 0, 260), (-.1, -.35, 1), 8, 34, 5.8), ((-90, -120, 70), (-.6, -.8, .4), 7, 28, 4.8), ((60, 120, 120), (.5, 1, .5), 8, 40, 6.4)): grow(at, w, n, long, r)

def clod(g): return bank(g, True)
def bank(g, loose=False): # loose: what fell from it, too small to crack
    # clay in the ground: laid down in beds, red and grey; its top dried pale and cracked, its cut side still damp, smeared by the spade, dark at the foot
    own(g); z, up = real(g); a, b, f = g.fog(30., 6, .62), g.fog(7., 7, .7, off=4.), g.fog(1.2, 6, .74); lay = g.add(z, g.add(g.mul(g.sub(g.fog(80., 3, .5), .5), 16.), g.mul(g.sub(b, .5), 3.))); n = g.new('TexNoise', noise_dimensions='1D'); g.put(n.inputs['W'], g.mul(lay, .085)); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 5; n.inputs['Roughness'].default_value = .7; bed = n.outputs[0]
    top_ = g.ramp(g.add(up, g.mul(g.sub(b, .5), .5)), .45, .80); top_ = g.mul(top_, .45) if loose else top_; c = g.mix(b, (.128, .054, .030), (.240, .108, .062)); c = g.mix(g.mul(g.ramp(bed, .52, .60), .75), c, g.mix(b, (.150, .110, .082), (.265, .205, .155))); c = g.mix(g.mul(g.ramp(bed, .42, .36), .6), c, (.098, .038, .022)); smear = g.fog(5., 6, .62, .4, 9., (1, 1, 6)); c = g.mix(g.mul(g.ramp(smear, .42, .68), g.sub(1, top_), .35), c, (.215, .105, .064))
    dry = g.mul(g.ramp(g.add(g.mul(top_, .55), g.add(g.mul(g.sub(a, .5), .9), g.add(g.mul(g.edge(4.), .22), g.mul(g.sub(b, .5), .5)))), .16, .52), .9); c = g.mix(g.mul(dry, .8), c, g.mix(f, (.225, .122, .076), (.36, .225, .152))); net = g.do('MINIMUM', g.cells(11., 'DISTANCE_TO_EDGE', .6), g.mul(g.cells(4.4, 'DISTANCE_TO_EDGE', .6), 1.7)); crack = 0. if loose else g.mul(g.sub(1, g.ramp(net, .004, .038)), g.ramp(dry, .35, .8), g.ramp(g.fog(34., 5, .6, off=66.), .36, .56, .12, 1.)); c = c if loose else g.mix(g.mul(crack, .85), c, (.070, .034, .022))
    grit = g.mul(g.ramp(g.cells(2.2, warp=.5), .22, .14), g.ramp(g.fog(9., 5, off=41.), .5, .6)); c = g.mix(g.mul(grit, .8), c, g.mix(a, (.12, .10, .085), (.36, .32, .27))); shut = g.sub(1, g.ramp(g.hollow(9.), .28, .92)); c = g.mix(g.mul(shut, .55), c, (.066, .029, .018)); wet = g.mul(g.ramp(g.add(z, g.mul(g.sub(a, .5), 40.)), 30., 2.), g.sub(1, dry)); c = g.mix(g.mul(wet, .55), c, (.075, .032, .020))
    return c, g.mix(dry, g.mix(wet, g.ramp(b, .3, .7, .62, .80), g.ramp(b, .3, .7, .36, .54)), .93), 0., g.add(g.mul(f, .35), g.add(g.mul(b, 1.0), g.add(g.mul(smear, g.sub(1, top_), .9), g.add(g.mul(crack, -.95) if not loose else 0., g.mul(grit, .30)))))
def slumped(size, deep): # clay parts along drying cracks, stands up and down in columns, and slides: joints(), but rounded, and the foot runs out
    part = joints(size, deep)
    def move(p, off): q = part(p, off); k = max(0, (-p.z - 6) / 60); return Vector((q.x * (1 + .22 * k), q.y * (1 + .22 * k), q.z)) + Vector((2.6 * noise.noise(p * .05 + off), 2.6 * noise.noise(p * .05 + off * 2), 0))
    return move
@good('OutcropClay', size=4096, reach=5., margin=.0015, cut=lambda p, n: hidden(p, n, -44.)) # wide and low: on a slope of 20 degrees one side comes half a metre out of the ground
def f(): # a low bank dug from its +X side: two benches, the face of the cut standing steep, and what fell from it
    from mathutils.bvhtree import BVHTree
    random.seed(61); m, m2 = stuff('bank', bank, 0), stuff('clod', clod, 0); e = lambda k=.1: rnd(-k, k)
    for d, at, t, tris, form, seed_ in (((236, 214, 190), (-28, -6, -14), (0, -.07, .12), 3600, [((.06, .05, 1), .84), ((1, .1, .16), .80), ((-.75, .1, .8), .88), ((-.2, -1, .42), .86), ((-.1, 1, .5), .86), ((.7, .8, .2), .92), ((.75, -.75, .2), .92)], 0), ((176, 150, 124), (44, -22, -18), (.03, .06, -.2), 2400, [((-.03, .05, 1), .80), ((1, -.1, .34), .84), ((.2, -1, .45), .84), ((.1, 1, .5), .86)], 1), ((104, 96, 98), (46, 62, -20), (.1, .1, .5), 1100, [((.1, .1, 1), .78), ((1, .2, .5), .84), ((.1, 1, .6), .84)], 2)): scatter(rock(d, m, tris, 5, form, .90, .055, .014, 3, slumped(44., 9.), melt=1.9 if d[0] > 150 else 1.5, notch=1, fineness=7), at, t)
    WITHIN[:] = [BVHTree.FromPolygons([v.co for v in o.data.vertices], [tuple(q.vertices) for q in o.data.polygons]) for o in parts]
    for _ in range(22): # clods, the biggest nearest to the face
        a, k = rnd(-1.25, 1.25), rnd(0, 1); q = 104 + 46 * k; s = 36 * (1 - .72 * k) * rnd(.45, 1.15); x, y = 18 + q * cos(a) * .92, -8 + q * sin(a) * .95; scatter(rock((s * rnd(1., 1.3), s * rnd(.8, 1.), s * rnd(.6, .8)), m2, int(60 + 6 * s), 7, [((0, 0, -1), .7)], .74, .08, .02, 4, None, melt=max(.45, s * .035), notch=2, fineness=6), (x, y, s * .16 - 1.5), (e(.3), e(.3), rnd(0, 6)))

# ---- the same ore in the tub that rides on a belt: lumps of GX_IronOre's own stone
@good('HeapIronOre', size=1024, reach=.6)
def f():
    random.seed(9); heaps.random.seed(9); m = stuff('iron ore', iron, 0); e = lambda: rnd(-.35, .35)
    def one(s, tris, fineness): return rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.66, .84)), m, tris, 7, [((e(), e(), 1), rnd(.60, .70)), ((e(), e(), -1), rnd(.62, .74)), ((1, e(), e()), rnd(.62, .80)), ((-1, e(), e()), rnd(.62, .80)), ((e(), 1, e()), rnd(.60, .78)), ((e(), -1, e()), rnd(.60, .78))], .66, .022, .018, 5, None, .75, grit=.8, notch=4, fineness=fineness) # broken on every side, no lump is left round
    L = [one(13.7 * (1 - .42 * i / 31) * rnd(.9, 1.1), 83, 6) for i in range(31)]; heaps.fall(L)
    for i in range(24): o = one(rnd(1.8, 4.), 16, 4); scatter(o, (rnd(-16, 16), rnd(-14, 14), rnd(1., 7.)), (rnd(0, 6), rnd(0, 6), 0)); heaps.within(o)

# ---- the other heaps for the tub, each of its item's own stone, broken like it; no two lumps of one tone
def lumpwise(recipe, tones, much=.5, dull=0.): # tones: what whole lumps lean to, one more, another less; dull: rubbed against each other they lose their gloss and carry their own powder
    def make(g):
        c, r, k, h = recipe(g); one, two = g.fog(140., 1, off=61.), g.fog(95., 1, off=7.); c = g.mix(g.mul(g.ramp(one, .50, .66), much), c, tones[0]); c = g.mix(g.mul(g.ramp(two, .50, .66), much), c, tones[1])
        if dull: f, b = g.fog(.20, 6, .74, off=71.), g.fog(1.5, 7, .72, off=77.); powder = g.mul(g.ramp(b, .34, .62, .35, 1.), dull); c = g.mix(g.mul(powder, .55), c, g.mix(f, (.40, .385, .365), (.70, .68, .655))); r = g.mix(powder, r, g.ramp(f, .3, .7, .62, .88)); h = g.add(h, g.mul(powder, g.mul(f, .11)))
        return c, r, k, h
    return make
def loam(g): # clay dug wet: smeared smooth by the spade, torn rough where it parted, paler and cracked where it dries first
    own(g); a, b, f = g.fog(4.5, 6, .62), g.fog(1.2, 7, .7, off=4.), g.fog(.25, 6, .74); smear = g.fog(1.1, 5, .6, .4, 9., (6, 1, 1)); torn = g.ramp(g.add(g.fog(5., 5, .62, off=33.), g.mul(g.sub(b, .5), .5)), .46, .58); dry = g.mul(g.ramp(g.add(a, g.mul(g.edge(.9), .30)), .50, .74), .85); crack = g.mul(g.sub(1, g.ramp(g.cells(2.4, 'DISTANCE_TO_EDGE', .55), .008, .055)), g.ramp(g.fog(3.6, 4, off=17.), .52, .64)); grit = g.mul(g.ramp(g.cells(.55, warp=.4), .20, .13), g.ramp(g.fog(1.6, 5, off=41.), .5, .6))
    c = g.mix(b, (.150, .066, .038), (.265, .125, .073)); c = g.mix(g.mul(g.ramp(smear, .4, .7), .35), c, (.205, .098, .058)); c = g.mix(g.mul(dry, .75), c, g.mix(f, (.32, .185, .118), (.46, .30, .205))); c = g.mix(g.mul(crack, .8), c, (.062, .030, .020)); c = g.mix(g.mul(grit, .8), c, g.mix(a, (.12, .10, .085), (.42, .37, .31))); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(1.6), .25, .9)), .5), c, (.070, .032, .021))
    return c, g.mix(dry, g.mix(torn, g.ramp(b, .3, .7, .44, .60), .80), .92), 0., g.add(g.mul(torn, g.add(g.mul(b, .20), g.mul(f, .10))), g.add(g.mul(smear, .05), g.add(g.mul(crack, -.10), g.mul(grit, .04))))
def greened(g): # the item's own stone, its malachite drawn sharper: thin veins along the cracks, crusts with a clear rim round them
    c, r, k, h = copper(g); b, f = g.fog(1.3, 7, .72, off=51.), g.fog(.16, 5, .72, off=52.); part = g.fog(9., 3, .5, off=53.); vein = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.fog(3.4, 5, .58, .7, 54.), .5)), .022, .010), g.ramp(part, .42, .52)); rag = g.add(g.mul(g.sub(b, .5), 1.0), g.add(g.mul(part, .9), g.mul(g.sub(1, g.ramp(g.hollow(1.1), .25, .9)), .22))); crust = g.mul(g.ramp(rag, .545, .59), g.ramp(f, .28, .40, .25, 1.)); lip = g.mul(g.ramp(rag, .50, .545), g.sub(1, crust)); knob = g.cells(.42, warp=.5)
    green = g.mix(g.fog(.8, 6, .7, off=55.), (.016, .070, .044), (.060, .165, .108)); green = g.mix(g.mul(g.ramp(knob, .34, .16), .6), green, (.150, .300, .215)); c = g.mix(g.mul(lip, .75), c, (.060, .030, .016)); m = g.top(crust, vein); c = g.mix(g.mul(m, .93), c, green); return c, g.mix(m, r, g.ramp(f, .3, .7, .50, .74)), g.mul(k, g.sub(1, m)), g.add(h, g.add(g.mul(crust, g.add(.05, g.mul(g.sub(.4, knob), .07))), g.mul(vein, -.02)))
def flowers(g): # sulphur through and through: waxy yellow, small sharp crystals on it, paler dust in the hollows, honey where it is thick
    own(g); a, b, f = g.fog(4., 6, .62), g.fog(1.2, 7, .72, off=4.), g.fog(.2, 6, .74); tooth = g.cells(.34, warp=.3); face = g.grey(g.cells(.62, warp=.4, out=1)); some = g.ramp(g.fog(2.4, 5, off=9.), .42, .58); c = g.mix(a, (.52, .36, .035), (.72, .56, .085)); c = g.mix(g.mul(g.ramp(face, .45, .7), .45), c, (.80, .67, .16)); c = g.mix(g.mul(g.ramp(b, .54, .72), .6), c, (.42, .245, .020)); shut = g.sub(1, g.ramp(g.hollow(1.2), .25, .9)); dust = g.mul(g.ramp(g.add(g.mul(shut, .8), g.mul(g.sub(b, .5), .9)), .22, .55), .75); c = g.mix(dust, c, g.mix(f, (.66, .57, .22), (.84, .77, .42))); c = g.mix(g.mul(g.ramp(tooth, .22, .05), some, .5), c, (.88, .78, .30)); c = g.mix(g.mul(shut, .35), c, (.20, .115, .014)); c = g.mix(g.mul(g.edge(.12), .45), c, (.86, .76, .30))
    return c, g.mix(dust, g.mix(some, g.ramp(f, .3, .7, .52, .72), g.ramp(face, .4, .7, .24, .44)), .90), 0., g.add(g.mul(f, .06), g.add(g.mul(b, .15), g.mul(some, g.add(g.mul(tooth, -.13), g.mul(face, .07)))))
def halite(g): # rock salt from the pit: grey and grainy, broken grains with shining faces, light in its thin edges, red clay where it lay lowest
    own(g); a, b, f = g.fog(5., 6, .6), g.fog(1.3, 7, .72, .4, 7.), g.fog(.2, 6, .72); grain = g.cells(.55, warp=.35, out=1); face = g.grey(grain); rim_ = g.ramp(g.cells(.55, 'DISTANCE_TO_EDGE', .35), .0, .09); deep = g.ramp(g.add(g.hollow(2.6, True), g.mul(g.sub(b, .5), .5)), .20, .80); c = g.mix(deep, (.62, .585, .545), g.mix(a, (.255, .250, .250), (.43, .41, .39))); c = g.mix(g.ramp(face, .40, .66, 0, .5), c, (.60, .58, .555)); c = g.mix(g.ramp(face, .42, .26, 0, .45), c, (.20, .195, .195)); c = g.mix(g.mul(g.sub(1, rim_), .30), c, (.66, .645, .62)); warm = g.ramp(g.fog(7., 6, .68, .5, 15.), .50, .66); c = g.mix(g.mul(warm, .55), c, (.42, .235, .165)); z, up = real(g); dirt = g.ramp(g.add(g.mul(g.sub(1, g.ramp(g.hollow(1.5), .25, .9)), .7), g.add(g.ramp(z, 7., 0., 0., .5), g.mul(g.sub(b, .5), .7))), .35, .80); c = g.mix(g.mul(dirt, .72), c, g.mix(f, (.15, .085, .058), (.30, .20, .145))); c = g.mix(g.mul(g.edge(.14), .45), c, (.80, .78, .75))
    shine = g.mul(g.ramp(face, .54, .60), g.sub(1, dirt)); return c, g.mix(shine, g.ramp(f, .3, .7, .56, .80), .16), 0., g.add(g.mul(face, .13), g.add(g.mul(rim_, .05), g.add(g.mul(f, .05), g.mul(b, .14))))
def lowered_(L, sink=.55): # the fall reckons with hulls, so a lump may lie on the air in another's notch: from the lowest up, each goes straight down until it is well seated on what lies under it
    from mathutils.bvhtree import BVHTree
    down, done = Vector((0, 0, -1)), []; tree = lambda o: BVHTree.FromPolygons([v.co for v in o.data.vertices], [tuple(f.vertices) for f in o.data.polygons]); worst = 0.
    for o in sorted(L, key=lambda o: min(v.co.z for v in o.data.vertices)):
        for _ in range(24): # held up by nothing but the wall of the tub: towards the middle, until its weight lies over another
            c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices)
            if min(v.co.z for v in o.data.vertices) < .012 or any(t.ray_cast(c, down)[0] is not None for t, *_ in done): break
            o.data.transform(Matrix.Translation(Vector((c.x, c.y, 0)).normalized() * -.005))
        V = [v.co for v in o.data.vertices]; own_ = tree(o); lo, hi = ([f(v[k] for v in V) for k in range(3)] for f in (min, max)); gap = lo[2]
        for t, W, a, b in done:
            if a[0] > hi[0] or b[0] < lo[0] or a[1] > hi[1] or b[1] < lo[1]: continue
            for v in V[::3]: h = t.ray_cast(v, down); gap = min(gap, h[3]) if h[0] is not None else gap
            for v in W[::3]: h = own_.ray_cast(v, -down); gap = min(gap, h[3]) if h[0] is not None else gap
        c = (Vector(lo) + Vector(hi)) / 2; foot = own_.ray_cast(Vector((c.x, c.y, lo[2] - .01)), -down)[0]; under = [h[3] for h in (t.ray_cast(foot, down) for t, *_ in done) if h[0] is not None] if foot else []; worst = max(worst, gap); d = min(lo[2], max(gap + sink * .01, min(gap + .022, min(under, default=0.) - .006))) # one corner alone does not carry it: up to 2 cm deeper, till its middle rests
        if d > 0: o.data.transform(Matrix.Translation((0, 0, -d))); o.data.update()
        done.append((tree(o), [v.co.copy() for v in o.data.vertices], [min(v.co[k] for v in o.data.vertices) for k in range(3)], [max(v.co[k] for v in o.data.vertices) for k in range(3)]))
    print(f'WW lumps let down: the widest gap was {worst * 100:.1f} cm', flush=True)
def heaped(seed, recipe, make, n, size, light, crumbs=44, less=.42): # make(size, triangles, fineness, material) -> a lump
    random.seed(seed); heaps.random.seed(seed); m = stuff(recipe[0], recipe[1], 0); sizes = [size * (1 - less * i / n) * rnd(.9, 1.1) if i % 3 else size * rnd(.40, .62) for i in range(n)]; sizes[0] = size * 1.12; L = [make(s, int(light * (.35 + .72 * s / size)), 6, m) for s in sizes]; heaps.fall(L)
    for i in range(crumbs): o = make(rnd(1.8, 4.), 16, 4, m); scatter(o, (rnd(-16, 16), rnd(-14, 14), rnd(1., 7.)), (rnd(0, 6), rnd(0, 6), 0)); heaps.within(o); L.append(o)
    lowered_(L)
def six(k0, k1, tilt=.35): e = lambda: rnd(-tilt, tilt); return [((e(), e(), 1), rnd(k0, k1)), ((e(), e(), -1), rnd(k0, k1)), ((1, e(), e()), rnd(k0, k1)), ((-1, e(), e()), rnd(k0, k1)), ((e(), 1, e()), rnd(k0, k1)), ((e(), -1, e()), rnd(k0, k1))]
@good('HeapCopperOre', size=1024, reach=.6)
def f(): heaped(4, ('copper heap', lumpwise(greened, ((.085, .062, .046), (.30, .25, .20)), .30)), lambda s, tris, fine, m: rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.66, .84)), m, tris, 7, six(.62, .80), .66, .03, .018, 4, None, .7, coat=malachite, grit=.8, notch=3, fineness=fine), 31, 13.7, 83)
@good('HeapTitanium', size=1024, reach=.6)
def f(): heaped(12, ('titanium heap', lumpwise(ilmenite, ((.105, .070, .050), (.030, .030, .034)), .5)), lambda s, tris, fine, m: rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.68, .86)), m, tris, 8, six(.62, .80), .66, .03, .022, 8, None, .6, grit=.9, notch=5, fineness=fine), 31, 13.7, 83)
@good('HeapSulfur', size=1024, reach=.6)
def f(): heaped(6, ('sulphur heap', lumpwise(flowers, ((.74, .62, .17), (.47, .31, .035)), .40)), lambda s, tris, fine, m: rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.66, .84)), m, tris, 9, six(.62, .82), .66, .05, .030, 7, None, .65, grit=1., notch=3, fineness=fine), 30, 13.7, 85, 30)
@good('HeapSalt', size=1024, reach=.6)
def f(): heaped(8, ('salt heap', lumpwise(halite, ((.40, .27, .205), (.30, .30, .305)), .40)), lambda s, tris, fine, m: rock((s * rnd(.95, 1.15), s * rnd(.70, .92), s * rnd(.55, .76)), m, tris, 3, six(.80, .95, .10), .90, .04, .022, 2, None, .8, grit=1.1, notch=7, fineness=fine), 29, 13.6, 88, 30)
@good('HeapClay', size=1024, reach=.8)
def f(): heaped(3, ('loam', lumpwise(loam, ((.13, .062, .040), (.33, .19, .125)), .45)), lambda s, tris, fine, m: rock((s * rnd(1., 1.25), s * rnd(.8, 1.), s * rnd(.62, .84)), m, tris, 6, six(.70, .92), .74, .10, .03, 5, None, .75, melt=.42 if s > 5 else .25, notch=1, fineness=fine), 20, 14.6, 130, 40, .5)
@good('HeapSand', size=1024, reach=.6)
def f(): # shovelled in: it ran out into a round cone, slid a little on two sides and thins to nothing at its foot; a few pebbles rolled down
    random.seed(7); m = stuff('sand', sand, 0); n, k, N_ = 360, 150, noise.noise; V = []
    def hill(a, t): # t: 0 the top, 1 the foot
        e = Vector((cos(a), sin(a), 0)); R = 17.3 * (1 + .035 * N_(e * 1.3) + .025 * N_(e * 4. + Vector((3, 0, 0))) * t + .015 * N_(e * 15.) * t); X, Y = heaps.inner(0.); r = min(R * t, (X - .2) / max(1e-6, abs(e.x)), (Y - .2) / max(1e-6, abs(e.y))); p = Vector((r * e.x, r * e.y, 0)); q = r / R
        z = 14.8 * (1 - math.sqrt(q * q + .045)) / (1 - math.sqrt(.045)) - 1.6 * math.sin(pi * q) * q + 1.3 * max(0, q - .72) ** 2 * 6; z -= .9 * max(0, N_(e * 1.7 + Vector((0, 9, 0)))) * math.sin(pi * min(1, q * 1.15)); z += .30 * N_(p * .35) + .13 * N_(p * 1.1) + .05 * N_(p * 3.4); return Vector((p.x, p.y, max(0., z) if t < 1 else 0.))
    for i in range(k + 1): V += [hill(2 * pi * j / n, i / k) for j in range(n)]
    o = upright(quads(V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k) for j in range(n)], m, True, 3.)); o['tris'] = 1700
    for _ in range(26): a, q = rnd(0, 6.28), rnd(.35, .98) ** .6; s = rnd(.5, 1.25); p = hill(a, q); rock((s * 1.3, s, s * .8), stuff('matrix', matrix_, 0), 20, 5, None, .75, .05, .03, melt=0, fineness=3); scatter(parts[-1], (p.x * .97, p.y * .97, p.z + s * .18), (0, 0, rnd(0, 6)))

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
def crust(seam=False): # salt that dried in the sun: smooth and a little grey in the pans, sand blown over it, hair cracks; white, blistered and coarse in the seams
    name = 'SaltSeam' if seam else 'SaltPan'
    def make():
        n = 2048; a, b, f, h = (cloud(n, q, seed=s_ + 40 * seam) for q, s_ in ((1.8, 21), (1.2, 22), (.6, 23), (.25, 24))); w = cloud(n, 1.7, seed=25); gy, gx = np.gradient(w); hair = np.clip(1 - np.abs(w - .5) / (np.hypot(gx, gy) + 1e-5) / 1.6, 0, 1) * np.clip((a - .42) * 6, 0, 1); w = cloud(n, 1.5, seed=26); gy, gx = np.gradient(w); hair = np.maximum(hair, .7 * np.clip(1 - np.abs(w - .47) / (np.hypot(gx, gy) + 1e-5) / 1.2, 0, 1) * np.clip((b - .5) * 6, 0, 1)) * (.35 if seam else 1)
        sand = np.clip((a * .8 + b * .6 - (.98 if seam else .72)) * 4., 0, 1) * (.35 + .65 * f); c = ((.76 + .13 * b + .08 * f) if seam else (.57 + .15 * b + .06 * f))[..., None] * np.array([1., .988, .96] if seam else [1., .975, .935]); c = c * (1 - .60 * sand[..., None]) + np.array([.42, .33, .225]) * (.60 * sand[..., None]); c *= (1 - .55 * hair)[..., None]; z = (b * 8 + f * 4.6 + h * 1.6 if seam else a * 5 + b * 3.4 + f * 1.3 + h * .5) - hair * 1.4; nx, ny = np.roll(z, 1, 1) - np.roll(z, -1, 1), np.roll(z, -1, 0) - np.roll(z, 1, 0); v = np.stack([nx * 1.6, ny * 1.6, np.ones_like(z)], 2); v /= np.linalg.norm(v, axis=2, keepdims=True); return surface(name, picture(save(c, name.lower() + '_c.jpg')), picture(save(v * .5 + .5, name.lower() + '_n.jpg'), data=True), None, k=.78 if seam else .66)
    return once(name, make)
def crystal(): return once('SaltCrystal', lambda: flat('SaltCrystal', (.62, .59, .57), .22))
@piece('OutcropSalt')
def f(): # one crust: a few wide pans, smaller ones round them, and between them white seams where it grew upwards and crumbled; it thins out into the ground in rags. Where the seams meet in the middle they burst and stood a few slabs on end
    from scipy.spatial import cKDTree
    r = random.Random(14); rr = np.random.default_rng(14); top, white = crust(), crust(True); R = 138; bed = lambda x, y, t: 6.4 * (1 - t ** 2.6) - 6. * t ** 9 + 1.6 * n2(x * .03, y * .03, 2) + .7 * n2(x * .11, y * .11, 5); d = disc(bed, R, brine(), 84, 22, 110.)
    P = [(-46, -40, 92), (50, -47, 88), (-34, 52, 90), (57, 38, 84)] # the wide pans; the rest fills up round them
    for size, tries in ((58, 200), (36, 260), (20, 200)):
        for _ in range(tries):
            p = (r.uniform(-165, 165), r.uniform(-165, 165))
            if all(math.hypot(p[0] - a, p[1] - b_) > (size + s) * .5 for a, b_, s in P): P.append((*p, size))
    C = np.array(P); n = 330; g = np.linspace(-150, 150, n); X, Y = np.meshgrid(g, g); F_ = lambda beta, seed, reach: (lambda c: c[np.ix_((np.arange(n) * 1024 * 300 / n / reach).astype(int) % 1024, (np.arange(n) * 1024 * 300 / n / reach).astype(int) % 1024)])(cloud(1024, beta, seed=seed)) - .5
    a, b, c, e = F_(2., 31, 300), F_(1.6, 32, 300), F_(1.2, 33, 300), cv2.GaussianBlur(F_(.7, 34, 300), (0, 0), .9) * 1.6; wx, wy = X + 13 * b + 8 * c, Y + 13 * F_(1.6, 35, 300) + 8 * F_(1.2, 36, 300)
    k = 8; D, I = cKDTree(C[:, :2]).query(np.c_[wx.ravel(), wy.ravel()], k=k); pw = D ** 2 - (C[I, 2] * .5) ** 2; o_ = np.argsort(pw, 1); i0 = np.take_along_axis(I, o_[:, :1], 1); p0 = np.take_along_axis(pw, o_[:, :1], 1); far = np.linalg.norm(C[I, :2] - C[i0, :2], axis=2); edge = np.where(far > 1e-6, (pw - p0) / (2 * np.maximum(far, 1e-6)), 1e9).min(1).reshape(n, n); size = C[i0[:, 0], 2].reshape(n, n); own_ = rr.random(len(C))[i0[:, 0]].reshape(n, n) # how far to the nearest seam
    far = np.hypot(X, Y); core = np.clip(1 - np.hypot(X - 6, Y + 4) / 62, 0, 1); grow = np.clip(.80 + 1.0 * a + .5 * core, .55, 1.25)
    base = np.array([[bed(x, y, min(1., math.hypot(x, y) / R)) for x in g] for y in g]); gone = np.clip((far + 34 * a + 26 * b + 16 * c - 111) / 24, 0, 1.4); gap = np.clip((F_(1.7, 38, 300) - .27) * 9, 0, 1) * (1 - core) * (edge > 6)
    pan = 2.6 + (own_ - .5) * 1.2 - 1.5 * np.sin(np.clip(edge / 26, 0, 1) * pi / 2) + 1.4 * c * .5 + .25 * e + 3. * core ** 1.3; pan = pan * (1 - np.clip(gone, 0, 1)) - 3.4 * gone ** 1.5 - 4.2 * gap # hollow like a dish; it runs out in rags, and here and there the sand looks through
    thin = np.clip(1 - edge / .9, 0, 1) * np.clip(c * 5 + .45, 0, 1); seam = np.exp(-(np.sqrt(edge ** 2 + .3) / (1.7 + 1.2 * grow)) ** 1.15); fade = 1 - np.clip((gone - .35) / .6, 0, 1)
    rise = pan + (7.8 * grow * seam * (1 + .9 * c + .55 * e) - 1.8 * thin) * fade - 1.35 + 2.2 * c + 1.1 * e # the seam lies on the pan and dives under it at a ragged line
    def sheet(h, keep, mat, tris, flat_):
        H = base + h; full = keep[:-1, :-1] | keep[1:, :-1] | keep[:-1, 1:] | keep[1:, 1:]; full &= (far[:-1, :-1] < 134); use = np.zeros((n, n), bool); use[:-1, :-1] |= full; use[1:, :-1] |= full; use[:-1, 1:] |= full; use[1:, 1:] |= full; idx = -np.ones((n, n), int); idx[use] = np.arange(use.sum()); jit = rr.normal(0, .16, (n, n, 2)); V = [(X[i, j] + jit[i, j, 0], Y[i, j] + jit[i, j, 1], max(H[i, j], base[i, j] + flat_)) for i, j in zip(*np.nonzero(use))]
        F = [(idx[i, j], idx[i, j + 1], idx[i + 1, j + 1], idx[i + 1, j]) for i, j in zip(*np.nonzero(full))]; o = mesh('crust', [Vector(v) for v in V], [tuple(int(q) for q in f_) for f_ in F], mat, [(V[int(q)][0] / 95, V[int(q)][1] / 95) for f_ in F for q in f_]); parts.append(o); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
        bpy.context.view_layer.objects.active = o; q = o.modifiers.new('light', 'DECIMATE'); q.ratio = tris / (2 * len(F)); bpy.ops.object.modifier_apply(modifier='light'); bpy.context.view_layer.update(); return o
    sheet(pan, pan > -1.1, top, 9000, -2.5); o = sheet(np.maximum(rise, pan - 1.2), (rise > pan - .5) & (rise > -1.), white, 21000, -3.)
    down = lambda x, y: (lambda s: s[1].z * 100 if s[0] else bed(x, y, 1.))(o.ray_cast(Vector((x, y, 200)) * .01, Vector((0, 0, -1))))
    def slab(at, s, t, rot): # a torn piece of the crust: its top white and bubbled, its broken side in coarse grains
        m, u0 = 26, r.uniform(0, 5); cut = [(r.uniform(0, 6.28), r.uniform(.55, .95)) for _ in range(6)]; L = [min([1.15] + [q_ / max(.05, cos(2 * pi * j / m - a_)) for a_, q_ in cut if cos(2 * pi * j / m - a_) > .05]) * s * (1 + .10 * n2(j * .9, u0 * 9)) for j in range(m)]; way_ = [Vector((cos(2 * pi * j / m), sin(2 * pi * j / m), 0)) for j in range(m)]
        rows = [(.45, .50), (.80, .52), (.96, .46), (1.02, .22), (.98, -.10), (.93, -.42), (.60, -.5)]; V = [Vector((0, 0, t * .5))]; V += [w_ * l * e_ + Vector((0, 0, t * z_ + .5 * n2(w_.x * l * e_ * .25 + u0, w_.y * l * e_ * .25) + .25 * n2(w_.x * l * e_ * .8, w_.y * l * e_ * .8, u0))) + w_ * (.8 * n2(j * .8, z_ * 4, u0) if e_ > .9 else 0) for e_, z_ in rows for j, (w_, l) in enumerate(zip(way_, L))]; V.append(Vector((0, 0, -t * .5)))
        F = [(0, 1 + j, 1 + (j + 1) % m) for j in range(m)] + [(1 + i * m + j, 1 + (i + 1) * m + j, 1 + (i + 1) * m + (j + 1) % m, 1 + i * m + (j + 1) % m) for i in range(len(rows) - 1) for j in range(m)] + [(len(V) - 1, 1 + (len(rows) - 1) * m + (j + 1) % m, 1 + (len(rows) - 1) * m + j) for j in range(m)]
        uv = []
        for f_ in F:
            side = all(1 + 2 * m <= v < 1 + 6 * m for v in f_); wrap = side and any((v - 1) % m == m - 1 for v in f_)
            for v in f_: j = (v - 1) % m; uv.append((((j + (m if wrap and j == 0 else 0)) * s * 6.28 / m / 95 + u0, V[v].z / 95 + u0) if side else ((V[v].x + at[0]) / 95 + u0, (V[v].y + at[1]) / 95)))
        p = mesh('slab', [Vector(at) + rot @ v for v in V], F, white, uv); parts.append(p); sharp(p, .8)
    seams = [(X[i, j], Y[i, j]) for i, j in zip(*np.nonzero((edge < 1.2) & (core > .55)))]; r.shuffle(seams); done = []
    for x, y in seams:
        if len(done) > 5: break
        q = math.hypot(x - 6, y + 4)
        if any(math.hypot(x - u, y - v) < 13 for u, v in done): continue
        s = r.uniform(7., 15.) * (1 - q / 130); a_ = math.atan2(y + 4, x - 6) + r.uniform(-.7, .7); lean = r.uniform(.30, .85); rot = Matrix.Rotation(-lean, 3, Vector((-sin(a_), cos(a_), 0))) @ Matrix.Rotation(r.uniform(0, 6.28), 3, 'Z'); slab((x, y, down(x, y) + s * .30 * sin(lean) - 1.2), s, r.uniform(2.6, 4.2), rot); done.append((x, y))
    spots = [(X[i, j], Y[i, j]) for i, j in zip(*np.nonzero((edge < 5) & (gone < .6)))]; r.shuffle(spots)
    for x, y in spots[:110]: s = min(4.2, 1.1 + r.expovariate(1.1)); rock((s * r.uniform(1, 1.4), s, s * r.uniform(.6, .9)), white, 0, 7, None, .66, .08, .05, fineness=1); p = parts[-1]; p.data.transform(Matrix.Translation(Vector((x, y, down(x, y) + s * .16)) * .01) @ Matrix.Rotation(r.uniform(0, 6.28), 4, 'Z'))
    for _ in range(60): a_, q = r.uniform(0, 6.3), r.gauss(1.0, .35); s = r.uniform(.8, 2.4); x, y = 6 + 34 * q * cos(a_), -4 + 30 * q * sin(a_); soften(box((x, y, down(x, y) + s * .25), (s, s * r.uniform(.7, 1), s * r.uniform(.6, 1)), crystal(), (r.uniform(-.5, .5), r.uniform(-.5, .5), a_), 40), .12)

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
