"""Food: venison raw and roasted, strips of meat dried with salt, a trout from the fire.
  blender -b -P Art/blender/food.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb and Icon_<Name>.png, as found.py does.
Everything is modelled fine and baked onto a light body (goods.py: o['tris']); same places and sizes as the models they replace. All shapes and surfaces are ours."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from goods import *
import bmesh
from mathutils import Euler
from mathutils.geometry import convex_hull_2d
pieces.clear()
N3 = noise.noise

# ---- flesh: muscles that lie against each other, cut by a knife
def flesh_body(muscles, m, tris, cuts=(), cell=.13, wrinkle=1., soften_=2, seed=0., face=.22):
    """muscles: (middle, half axes, turn) in cm; cuts: (point, normal) what lies on the normal's side goes. Every point knows: how deep it lies in a seam, whether the knife made it, which muscle it is of; face: how far from the knife's plane still counts as cut, cm (more where soften_ rounds the corners off)"""
    b = bmesh.new()
    for c, r, t in muscles: bmesh.ops.create_icosphere(b, subdivisions=4, radius=1, matrix=Matrix.Translation(c) @ Euler(t).to_matrix().to_4x4() @ Matrix.Diagonal((*r, 1)))
    me = bpy.data.meshes.new('flesh'); b.to_mesh(me); b.free(); me.transform(Matrix.Scale(.01, 4)); o = bpy.data.objects.new('flesh', me); sc.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    def remesh(k, n):
        q = o.modifiers.new('m', 'REMESH'); q.mode = 'VOXEL'; q.voxel_size = k * .01; bpy.ops.object.modifier_apply(modifier='m')
        if n: q = o.modifiers.new('s', 'SMOOTH'); q.factor = .5; q.iterations = n; bpy.ops.object.modifier_apply(modifier='s')
    remesh(cell * 1.6, 5)
    if cuts:
        b = bmesh.new(); b.from_mesh(o.data)
        for p, n in cuts: bmesh.ops.bisect_plane(b, geom=[*b.verts, *b.edges, *b.faces], plane_co=Vector(p) * .01, plane_no=Vector(n), clear_outer=True); e = [q for q in b.edges if q.is_boundary]; e and bmesh.ops.holes_fill(b, edges=e, sides=0)
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4]); b.to_mesh(o.data); b.free(); remesh(cell, min(soften_, 20)); size_ = o.dimensions.copy()
        if soften_ > 20: q = o.modifiers.new('s', 'SMOOTH'); q.factor = .5; q.iterations = soften_ - 20; bpy.ops.object.modifier_apply(modifier='s'); bpy.context.view_layer.update(); o.data.transform(Matrix.Diagonal((*(a / b_ for a, b_ in zip(size_, o.dimensions)), 1))) # rounder, but no smaller
    me = o.data; P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3) * 100; me.vertices[0].co; Nn = np.array([tuple(v.normal) for v in me.vertices]); D = []
    for c, r, t in muscles: q = (P - np.array(c)) @ np.array(Euler(t).to_matrix()); D.append((np.linalg.norm(q / np.array(r), axis=1) - 1) * min(r))
    D = np.sort(np.array(D), 0); seam = D[1] - D[0] if len(D) > 1 else np.full(len(P), 9.); knife = np.zeros(len(P))
    for p, n in cuts: knife = np.maximum(knife, np.clip(1 - np.abs((P - np.array(p)) @ np.array(Vector(n).normalized())) / face, 0, 1))
    off = Vector((seed * 3.7, seed * 1.3, 2)); co, tags = [], []
    for p, n, s, k in zip(P, Nn, seam, knife):
        p = Vector(p); q = p + off; d = .30 * N3(q * .22) + .13 * N3(q * .6) + .05 * N3(q * 1.7) + .035 * N3(Vector((q.x * .5, q.y * 3.2, q.z * 3.2))); d *= 1 - .45 * k; d -= .34 * math.exp(-(s / .42) ** 2) * (.6 + .8 * N3(q * .35)) * (1 - .7 * k); p += Vector(n) * d * wrinkle; co += [c * .01 for c in p]; tags.append((s, k, seed))
    me.vertices.foreach_set('co', co); me.update(); me.materials.append(m); me.uv_layers.new(name='UVMap'); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); tag(o, 'flesh', tags); parts.append(o); o['tris'] = tris; return o
def raw(g): # dark game: wet, grained along the muscle; a pearly skin over parts of it, a little fat where muscles meet
    seam, knife, seed = g.attr('flesh'); a, b, f = g.fog(4.2, 6, .62), g.fog(1.1, 7, .68, off=4.), g.fog(.3, 5, .66); fibre = g.fog(.34, 5, .6, .35, stretch=(9, 1, 1)); ends = g.cells(.26, warp=.5); bundle = g.cells(1.05, 'DISTANCE_TO_EDGE', .7)
    c = g.mix(a, (.066, .0055, .0065), (.165, .0145, .0135)); c = g.mix(g.mul(g.ramp(fibre, .42, .72), .55), c, (.250, .040, .032)); c = g.mix(g.mul(g.ramp(b, .55, .75), .45), c, (.080, .008, .011))
    face = g.mix(g.ramp(b, .3, .7), (.105, .0085, .0088), (.220, .0205, .0175)); face = g.mix(g.mul(g.ramp(ends, .22, .5), .35), face, (.160, .015, .014)); face = g.mix(g.mul(g.ramp(bundle, .05, .0), g.ramp(g.fog(2.6, 4, off=7.), .45, .62), .30), face, (.50, .20, .155)); c = g.mix(knife, c, face)
    film = g.mul(g.ramp(g.add(g.fog(5.5, 6, .6, .7, 9.), g.mul(g.sub(b, .5), .25)), .50, .66), g.sub(1, knife)); lines = g.fog(.24, 5, .6, .5, 3., (1, 7, 1.6)); c = g.mix(g.mul(film, g.ramp(lines,   .25, .75, .22, .60)), c, g.mix(b, (.17, .068, .070), (.36, .220, .205)))
    fat = g.mul(g.ramp(seam, .60, .06), g.ramp(g.add(g.fog(2.3, 5, .6, off=11.), g.mul(g.sub(f, .5), .18)), .47, .62)); c = g.mix(g.mul(fat, .88), c, g.mix(f, (.36, .205, .13), (.56, .40, .275))); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(1.6), .25, .9)), .6), c, (.028, .003, .004))
    wet = g.mul(g.ramp(g.add(g.fog(3.1, 6, .66, .5, 27.), g.mul(g.sub(f, .5), .35)), .50, .66), g.ramp(b, .35, .55, .5, 1.)); dull = g.add(g.ramp(b, .3, .7, .52, .70), g.mul(g.sub(fibre, .5), .30)); return c, g.mix(fat, g.mix(wet, dull, g.add(.24, g.mul(g.sub(fibre, .5), .22))), .58), 0., g.add(g.mul(g.mix(knife, fibre, ends), .045), g.add(g.mul(b, .06), g.add(g.mul(film, .015), g.mul(fat, f, .10))))
def shank(g): # a sawn bone: scraped, bloody near the meat, spongy inside
    x, y, z = g.xyz; f, b = g.fog(.3, 5, .66), g.fog(1.3, 6, .65); t, u, _ = g.attr('bone'); c = g.mix(b, (.44, .33, .235), (.68, .575, .45)); c = g.mix(g.mul(g.ramp(g.add(u, g.mul(g.sub(b, .5), .9)), .75, .15), .85), c, (.21, .030, .024)); core = g.ramp(t, .62, .50); hole = g.cells(.16); c = g.mix(core, c, g.mix(g.ramp(hole, .15, .5), (.10, .014, .012), (.40, .16, .115))); return c, g.mix(core, .42, .30), 0., g.add(g.mul(f, .03), g.mul(core, g.mul(hole, .10)))
@good('Meat')
def f(): # a haunch with its shin bone, and two pieces cut from the shoulder
    m = stuff('raw', raw, 0); k = len(parts)
    flesh_body([((-5.5, .5, 4.6), (7.6, 5.4, 4.3), (0, .06, .10)), ((-4.0, -3.4, 3.9), (8.2, 3.3, 3.5), (0, 0, .20)), ((-3.6, 3.9, 3.7), (7.8, 3.1, 3.2), (0, 0, -.22)), ((2.4, .7, 3.7), (6.6, 3.1, 3.0), (0, .05, -.03)), ((2.8, -1.7, 3.3), (5.8, 1.9, 2.2), (0, .04, .16)), ((7.6, .3, 3.0), (4.4, 1.45, 1.5), (0, .04, 0))], m, 3600, [((-10.6, 0, 0), (-1, .10, .12))], seed=2.)
    bone = stuff('shank', shank, .06); o = turned((9.2, .3, 2.95), [(1.0, 0), (.95, 1.6), (.98, 2.8), (1.12, 3.9), (1.16, 4.5), (1.08, 4.62), (.72, 4.60), (.62, 4.42), (.02, 4.36)], bone, (1, 0, .02), 22); tag(o, 'bone', [(math.hypot(v.co.y * 100 - .3, v.co.z * 100 - 3.0) / 1.1 if v.co.x > .1335 else 1., (v.co.x * 100 - 10.9) / 2.6, 0) for v in o.data.vertices])
    o = turned((-10.35, .6, 5.2), [(1.55, -1), (1.55, .22), (1.42, .34), (.95, .30), (.80, .14), (.02, .10)], bone, (-1, .10, .12), 24); tag(o, 'bone', [(math.hypot(v.co.y * 100 - .6, v.co.z * 100 - 5.2) / 1.5, .55, 0) for v in o.data.vertices]); moved(k, T(-1.0, 4.6, 0, .30))
    k = len(parts); flesh_body([((0, 0, 2.5), (6.2, 3.7, 2.7), (0, 0, .1)), ((.6, 2.5, 2.1), (5.2, 2.5, 2.2), (0, 0, -.2)), ((-1.2, -2.6, 2.0), (4.9, 2.1, 2.0), (0, 0, .25))], m, 1300, [((3.9, 0, 0), (1, .22, .10)), ((-4.3, 0, 0), (-1, .15, .05)), ((0, 0, 3.9), (.05, -.10, 1))], seed=5.); moved(k, T(-6.6, -6.6, 0, -.25))
    k = len(parts); flesh_body([((0, 0, 2.3), (5.2, 3.4, 2.5), (0, 0, .2)), ((1.0, -2.2, 1.9), (4.4, 2.2, 1.9), (0, 0, -.15))], m, 1100, [((3.4, 0, 0), (1, -.25, .15)), ((-3.6, 0, 0), (-1, -.3, .1)), ((0, 2.4, 0), (.1, 1, .12))], seed=8.); moved(k, T(5.6, -7.0, 0, .55))
    for o in parts: # it lies: what is under the ground is pressed flat
        for v in o.data.vertices:
            if v.co.z < .003: v.co.z = .003 - (.003 - v.co.z) * .12

def across(seed): # the fibres lie across the stick, in each piece another way
    a = seed * 2.1; w = Vector((.35 * sin(seed * 5.3), cos(a), sin(a))).normalized(); u = w.cross(Vector((1, 0, 0))).normalized(); return Matrix((w, u, w.cross(u)))
def rounded(o, much): # drawn together by the heat: each point goes part of the way to a round body of the same size
    P = np.array([tuple(v.co) for v in o.data.vertices]); c = (P.max(0) + P.min(0)) / 2; R = (P.max(0) - P.min(0)) / 2; q = P - c; k = (np.abs(q / R) ** 2.5).sum(1) ** (-1 / 2.5); P = c + q * (1 + (np.clip(k, .6, 1.5) - 1) * much)[:, None]; o.data.vertices.foreach_set('co', P.ravel()); o.data.update()
def grained(o, seed): # every piece was cut its own way across the grain: where its points lie along and across its fibres
    M_ = across(seed); tag(o, 'grain', [tuple(M_ @ (v.co * 100) + Vector((seed * 31, seed * 17, 0))) for v in o.data.vertices])
def stranded(o, seed, much): # cooked flesh shrinks between its fibres: bundles stand out along the grain
    M_ = across(seed); me = o.data; N_ = [v.normal.copy() for v in me.vertices]
    for v, n in zip(me.vertices, N_): q = M_ @ (v.co * 100) + Vector((seed * 31, seed * 17, 0)); q += Vector((0, N3(q * .5), N3(q * .5 + Vector((0, 9, 0))))) * .35; v.co += n * .01 * much * (.13 * N3(Vector((q.x * .22, q.y * 1.25, q.z * 1.25))) + .065 * N3(Vector((q.x * .34, q.y * 3., q.z * 3.))) - .05 * max(0, N3(Vector((q.x * .5, q.y * 2.1, q.z * 2.1 + 40))) - .2))
    me.update()
def rind(P, seed): # the side of a piece that carries its fat: 1 right at it
    d = Vector((.35 * sin(seed * 4.7), cos(seed * 2.9), sin(seed * 2.9))).normalized(); far = max(p.length for p in P); return [p.dot(d) / far for p in P]
def along_grain(g): n = g.new('Attribute', attribute_name='grain'); g.made['at'] = n.outputs['Vector']; g.made.pop('xyz', None); return g
def ridges(o, n=60): # how far each point stands out of the round of its neighbours: 1 on ridges and corners, below 0 in folds
    me = o.data; P = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3) * 100; E = np.empty(len(me.edges) * 2, 'i'); me.edges.foreach_get('vertices', E); i, j = E.reshape(-1, 2).T; count = np.bincount(np.r_[i, j], minlength=len(P)).astype(float); Q = P.copy()
    for _ in range(n): Q = .5 * Q + .5 * np.stack([np.bincount(np.r_[i, j], np.r_[Q[j, k], Q[i, k]], len(P)) for k in range(3)], 1) / count[:, None]
    N_ = np.array([tuple(v.normal) for v in me.vertices]); d = ((P - Q) * N_).sum(1); return np.clip((d - np.median(d)) / max(1e-6, np.percentile(d, 96) - np.median(d)), -1, 1.2)
def crisp(g): # done over embers: a brown crust, paler where the knife opened the grain, gold where fat ran, black only on ridges and corners
    along_grain(g); seam, knife, seed = g.attr('flesh'); own_ = g.attr('own'); a, b, f = g.fog(2.6, 7, .64), g.fog(.8, 7, .7, off=4.), g.fog(.24, 5, .7); fibre = g.fog(.30, 5, .62, .4, stretch=(6, 1, 1)); out = own_[0]
    c = g.mix(a, (.055, .0165, .0065), (.145, .047, .0165)); c = g.mix(g.mul(g.ramp(fibre, .45, .72), .45), c, (.185, .080, .036)); c = g.mix(g.mul(g.ramp(b, .58, .74), .40), c, (.225, .102, .042))
    line = g.fog(.52, 4, .52, .25, 17., (18, 1, 1)); c = g.mix(g.mul(g.ramp(line, .52, .66), .70), c, (.270, .128, .064)); c = g.mix(g.mul(g.ramp(line, .47, .34), .85), c, (.030, .0105, .006)); split = g.mul(g.ramp(g.fog(.60, 4, .55, .5, 27., (9, 1, 1)), .43, .34), g.ramp(g.fog(1.4, 4, off=37.), .42, .60)); open_ = g.mul(g.ramp(knife, .15, .6), g.ramp(g.add(a, g.mul(g.sub(b, .5), .6)), .42, .60)); inner = g.mix(g.ramp(line, .30, .70), (.085, .028, .012), (.265, .112, .050)); inner = g.mix(g.mul(split, .7), inner, (.046, .017, .009)); c = g.mix(g.mul(open_, .85), c, inner)
    fat = g.mul(g.ramp(seam, .62, .08), g.ramp(g.add(g.fog(1.9, 5, .62, off=11.), g.mul(g.sub(f, .5), .2)), .45, .58)); fat = g.top(fat, g.ramp(g.add(own_[2], g.mul(g.sub(b, .5), .55)), .70, .82)); c = g.mix(g.mul(fat, .82), c, g.mix(b, (.200, .088, .030), (.42, .235, .092)))
    char = g.mul(g.ramp(g.add(g.mul(out, .55), g.add(g.mul(g.sub(b, .5), .28), g.add(g.mul(g.sub(line, .5), -.35), g.mul(g.sub(a, .5), 1.05)))), .20, .46), g.sub(1, g.mul(fat, .6))); c = g.mix(g.mul(char, .92), c, g.mix(f, (.0075, .0048, .0038), (.046, .019, .0095))); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(1.1), .2, .85)), .6), c, (.022, .008, .004)); wet = g.mul(g.ramp(g.fog(1.7, 5, off=15.), .60, .72), g.ramp(b, .35, .6, .4, 1.))
    r = g.mix(wet, g.ramp(f, .3, .7, .66, .84), .32); r = g.mix(fat, r, .40); return c, g.mix(char, r, g.ramp(f, .3, .7, .58, .82)), 0., g.add(g.mul(line, .24), g.add(g.mul(b, .10), g.add(g.mul(open_, g.sub(g.mul(line, .22), g.mul(split, .16))), g.add(g.mul(fat, .05), g.mul(char, f, .10)))))
def cinder(g): # forgotten over the fire: a black crust, split open, grey where it burnt through; deep in the splits a dull red brown
    seam, knife, seed = g.attr('flesh'); own_ = g.attr('own'); a, b, f = g.fog(2.2, 7, .64), g.fog(.7, 7, .7, off=4.), g.fog(.22, 5, .7); split = g.ramp(g.cells(1.25, 'DISTANCE_TO_EDGE', .55), .085, .012); some = g.ramp(g.fog(2.6, 4, off=21.), .40, .56); split = g.mul(split, some)
    c = g.mix(f, (.0050, .0042, .0040), (.022, .017, .015)); grey = g.mul(g.ramp(g.add(g.mul(own_[0], .9), g.add(g.mul(g.sub(b, .5), .9), g.mul(g.sub(a, .5), .7))), .22, .46), g.ramp(f, .35, .65, .4, 1.)); c = g.mix(g.mul(grey, .8), c, g.mix(f, (.075, .070, .066), (.25, .235, .22))); c = g.mix(g.mul(split, .9), c, g.mix(f, (.030, .008, .004), (.095, .026, .010))); return c, g.mix(grey, g.ramp(b, .3, .7, .55, .80), .96), 0., g.add(g.mul(split, -.16), g.add(g.mul(b, .16), g.mul(f, .07)))
# GX_Roast.glb is the bake of commit e58e0e37: its pieces were judged better than what this now makes
@good('Roast')
def f(burnt=False): # venison on two peeled sticks: no two pieces alike, burnt where they stood out
    stick = stuff('stick', lambda g: (lambda a, f, x: (g.mix(g.ramp(g.add(x, g.mul(g.fog(3, 5), 6.)), 14., 20.5), g.mix(a, (.20, .125, .060), (.38, .265, .15)), (.020, .012, .008)), .78, 0., g.mul(f, .04)))(g.fog(1.2, 6, .6, stretch=(9, 1, 1)), g.fog(.35, 5, stretch=(12, 1, 1)), g.xyz[0]), .05); m = stuff('cinder', cinder, 0) if burnt else stuff('crisp', crisp, 0); n = 0
    for r_, (y, z, a, sizes) in enumerate(((-3.9, 3.1, .05, (5.6, 3.9, 5.0, 3.3, 4.6)), (3.7, 2.9, -.08, (4.2, 5.5, 3.4, 4.9, 3.7)))):
        k = len(parts); pipe(path((-19.5, .3, -.5), (-8, .15, .1), (6, -.15, -.05), (15, .15, .05), (18.6, 0, 0), n=4), lambda t: .40 if t < .93 else .40 * (1 - (t - .93) / .075), stick, 8); x = -9.6 + rnd(0, .5)
        for L in sizes:
            n += 1; room = L; h, w = rnd(2.5, 3.6), rnd(2.6, 3.7); L, h, w = (L * .70, h * .66, w * .66) if burnt else (L, h, w); e = lambda: rnd(-.45, .45); q = len(parts)
            o = flesh_body([((0, 0, 0), (L * .66, h, w), (rnd(0, 3), 0, 0)), ((rnd(-.6, .6), rnd(.7, 1.3), rnd(-.8, .8)), (L * .56, h * .66, w * .66), (rnd(0, 3), 0, e() * .5))], m, 760, [((L / 2, 0, 0), (1, e(), e())), ((-L / 2, 0, 0), (-1, e(), e())), ((0, h * rnd(.40, .72), 0), (e(), 1, e())), ((0, 0, -w * rnd(.45, .75)), (e(), e(), -1)), ((0, 0, w * rnd(.5, .85)), (e(), e(), 1)), ((0, -h * rnd(.5, .9), 0), (e(), -1, e()))][:int(rnd(4, 6.99))], cell=.10, wrinkle=1.9 if burnt else 1.3, soften_=3 if burnt else 230, seed=n * 1.9, face=.22 if burnt else .55)
            burnt or (rounded(o, .36), stranded(o, n * 1., .8)); P = [v.co * 100 for v in o.data.vertices]; far = max(p.length for p in P); tag(o, 'own', [(p.length / far - .55 + .45 * max(0, p.normalized().z), 0, 0) for p in P] if burnt else [(k_ * .62 + .16 * max(0, p.normalized().z), 0, w_) for p, k_, w_ in zip(P, ridges(o), rind(P, n * 1.))]); burnt or grained(o, n * 1.); moved(q, T(x + room / 2, rnd(-.55, .55), rnd(-.45, .45)) @ Matrix.Rotation(rnd(0, 6.28), 4, 'X') @ Matrix.Rotation(e() * .5, 4, 'Z')); x += room + rnd(-.25, .45)
        moved(k, T(0, y, z, a))
good('Burnt')(lambda f=f: f(True))

def laid(tone): # cord of three strands: the groove runs round it
    def make(g):
        u = g.new('UVMap', uv_map='UVMap'); q = g.new('SeparateXYZ'); g.put(q.inputs[0], u.outputs[0]); s = g.do('ABSOLUTE', g.do('SINE', g.mul(g.add(g.mul(q.outputs[0], 3.), g.mul(q.outputs[1], 9.)), pi))); a, f = g.fog(2.5, 6), g.fog(.16, 5); c = g.mix(a, tuple(v * .7 for v in tone), tone); c = g.mix(g.mul(g.ramp(f, .5, .75), .4), c, tuple(min(1, v * 1.5) for v in tone)); c = g.mix(g.ramp(s, .5, .0, 0, .8), c, tuple(v * .22 for v in tone)); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(.7), .2, .9)), .6), c, (.05, .03, .018)); return c, .86, 0., g.add(g.mul(s, .09), g.mul(f, .03))
    return stuff('cord', make, 0)
def jerky_(g): # hard, near black, red where light comes through its edges; it shrank in folds across the grain; salt in the folds
    t, e, fold = g.attr('strip'); a, b, f = g.fog(3.4, 6, .62, .4), g.fog(1.0, 7, .68, off=4.), g.fog(.2, 5, .66); fibre = g.fog(.26, 6, .66, .7, stretch=(7, 1, 1)); thin_ = g.add(g.ramp(e, .62, 1., 0, .55), g.mul(g.sub(a, .42), .8)); c = g.mix(thin_, (.036, .0135, .0095), (.150, .0380, .0190)); c = g.mix(g.mul(g.ramp(fold, .35, .9), .55), c, (.120, .034, .016)); c = g.mix(g.mul(g.ramp(fold, -.2, -.8), .7), c, (.016, .0065, .0050)); c = g.mix(g.mul(g.ramp(b, .50, .72), .45), c, (.21, .085, .045)); c = g.mix(g.mul(g.ramp(fibre, .50, .74), .55), c, (.175, .062, .030)); c = g.mix(g.mul(g.ramp(fibre, .46, .30), .55), c, (.010, .004, .003))
    where = g.ramp(g.fog(2.3, 6, .72, off=21.), .52, .68); salt = g.mul(g.ramp(g.cells(.15), .36, .22), where, g.ramp(fold, .5, -.3, .15, 1)); c = g.mix(g.mul(where, g.ramp(fold, .3, -.6), .22), c, (.36, .29, .26)); c = g.mix(g.mul(salt, .85), c, (.72, .69, .66)); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(1.), .2, .85)), .6), c, (.010, .004, .003))
    return c, g.mix(g.top(salt, g.mul(where, .4)), g.add(g.ramp(a, .3, .7, .74, .90), g.mul(g.sub(fibre, .5), .16)), .92), 0., g.add(g.mul(fibre, .17), g.add(g.mul(b, .12), g.add(g.mul(f, .015), g.mul(salt, .05))))
@good('DriedMeat')
def f():
    m = stuff('jerky', jerky_, 0); nu, nv = 40, 190; ROPES = (-5.6, 5.4)
    for i in range(9):
        q, w, L = rnd(0, 99), rnd(3.6, 5.6), rnd(19, 27); r_ = i // 3; row = i % 3; y0 = (-4.6, .1, 4.7)[row] + rnd(-.7, .7); z0 = 1.05 + 1.55 * r_ + (.35 if row == 1 else 0); a, V, A = rnd(-.15, .15), [], []; h = rnd(.42, .72); x0 = rnd(-1.6, 1.6)
        def mid(u, v): # torn off the muscle: no side straight, ends blunt or torn, curled as it dried; pressed together under the cords
            e = w * (.40 + .60 * max(0, sin(pi * (.02 + .96 * v))) ** .45) * (1 + .34 * n2(v * 2.6, q) + .24 * n2(v * 8, q + 5 * round(u))); x = x0 + (v - .5) * L * (1 + .05 * n2(u * 1.6, q)); y = (u - .5) * e + 1.7 * n2(v * 1.9, q + 9) + x * a; press = max(math.exp(-((x - c) / 1.5) ** 2) for c in ROPES)
            z = (.85 * n2(v * 2.8, q, u * 1.3) + (2 * u - 1) ** 2 * (.45 + 1.1 * n2(v * 2.2, q + 20))) * (1 - .8 * press) + (abs(x) / 14) ** 3 * (1.2 + 2.0 * n2(q, 3)) * (r_ + .3) / 2; k = 1 - .20 * press; return Vector((x, (y0 + y) * k, .55 + (z0 + z - .55) * (1 - .22 * press)))
        for s in (1, -1):
            for j in range(nv + 1):
                for k in range(nu + 1):
                    u, v = k / nu, j / nv; e = max(abs(2 * u - 1), abs(2 * v - 1) ** 9); p = mid(u, v); fold = sin(p.x * 2.3 + 5 * n2(p.x * .35, p.y * .35, q)) * .5 + 1.1 * n2(p.x * .9, p.y * .45, q + s); fold *= .55 + .9 * abs(n2(p.x * .2, p.y * .2, q + 3)); V.append(p + Vector((0, 0, s * (h * (1 - e ** 3) ** .55 * (1 + .45 * n2(v * 5, u * 2.5, q)) + (.15 * fold + .06 * n2(p.x * 2.2, p.y * 2.2, q)) * (1 - e ** 4))))); A.append((v, e, fold))
        n = (nu + 1) * (nv + 1); I = lambda j, k, s: s * n + j * (nu + 1) + k; F = [(I(j, k, 0), I(j + 1, k, 0), I(j + 1, k + 1, 0), I(j, k + 1, 0)) for j in range(nv) for k in range(nu)]; F += [tuple(c + n for c in q_[::-1]) for q_ in F]; o = quads(V, F, m, True, 3.); tag(o, 'strip', A); o['tris'] = 900; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); b.to_mesh(o.data); b.free()
    cord = laid((.30, .21, .118)); every = [v.co * 100 for o in parts for v in o.data.vertices]; tops = []
    for x in ROPES: # the cord lies on what it ties: round the outline of the bundle at that place
        for dx in (0, .62):
            P = [(p.y, p.z) for p in every if abs(p.x - x - dx) < .42]; H = [Vector((x + dx, *P[i])) for i in convex_hull_2d([Vector(p) for p in P])]; c = sum(H, Vector()) / len(H); R = [H[i].lerp(H[(i + 1) % len(H)], t / 6) for i in range(len(H)) for t in range(6)]; L_ = [0.]
            for p, q in zip(R, R[1:] + R[:1]): L_.append(L_[-1] + (q - p).length)
            Q = []
            for k in range(41):
                s = L_[-1] * (k % 40) / 40; i = max(i for i in range(len(R)) if L_[i] <= s + 1e-9); p = R[i].lerp(R[(i + 1) % len(R)], (s - L_[i]) / max(1e-6, L_[i + 1] - L_[i])); d = (p - c).normalized(); Q.append(p + d * .10 + Vector((.10 * sin(k * .7 + dx * 9), 0, 0)))
            Q[-1] = Q[0].copy(); pipe(Q, .27, cord, 7, (1, 3)); tops.append(max(Q, key=lambda p: p.z - abs(p.y) * .3))
    for p in (tops[1], tops[3]): # a knot, and its ends lying on the meat
        lump(lambda d: p + Vector((-.3 + d.x * .72, d.y * .55, .18 + d.z * .42)) + d * .12 * N3(d * 2.5), cord, (14, 9))
        for s in (-1, 1):
            q = [p + Vector((.1, s * .3, .2))]
            for k in range(1, 6): y = p.y + s * k * .62; x = p.x + .25 * k + .22 * sin(k * 1.4 + s); z = max((v.z for v in every if abs(v.x - x) < .35 and abs(v.y - y) < .35), default=1.); q.append(Vector((x, y, z + .26)))
            pipe(path(*q, n=3), .24, cord, 7, (1, 3))

# ---- a trout, lying on its side on the stick that went through it. Along x from the tail (-13) to the nose (16); y is its back (+) and belly (-), z its flank
BODY = [(-13.2, 1.10, .60), (-12, 1.02, .64), (-10, 1.15, .80), (-7, 1.75, 1.15), (-3, 2.65, 1.62), (1, 3.15, 1.90), (5, 3.12, 1.96), (8, 2.80, 1.82), (10.4, 2.42, 1.62), (12.4, 1.90, 1.34), (14.2, 1.36, 1.08), (15.2, 1.05, .90), (15.8, .84, .74)]
def along(x, i): # half height and half thickness there
    for a, b in zip(BODY, BODY[1:]):
        if x <= b[0]: t = max(0, (x - a[0]) / (b[0] - a[0])); t = t * t * (3 - 2 * t) * .5 + t * .5; return a[i] * (1 - t) + b[i] * t
    return BODY[-1][i]
FRESH = [False] # the trout before the fire: its fins whole, its eye round
SLITS = ((5.6, .0), (2.2, .5), (-1.3, -.3), (-4.6, .3))
def head(g, c, dark, much=1.): # the dark behind the gill cover, between the lips and round the eye
    gill, lips, ring = g.attr('head'); f = g.fog(.3, 5, .68, off=33.); return g.mix(g.mul(g.top(g.top(g.ramp(gill, .30, .75), g.ramp(lips, .30, .75)), g.mul(g.ramp(ring, .35, .9), .6)), g.ramp(f, .2, .5, .75, 1.), much), c, dark)
def roasted(g): # each point brings: how far a cut is open there, whether it is fin or wood or eye, how much fire it had
    cut, kind, fire = g.attr('trout'); x, y, z = g.xyz; a, b, f = g.fog(2.8, 7, .64), g.fog(.75, 7, .7, off=6.), g.fog(.2, 5, .68); scale_ = g.cells(.24, stretch=(1.25, 1, 1)); back = g.ramp(g.sub(y, g.mul(g.mul(x, x), .0105)), -1.2, 2.4)
    c = g.mix(back, g.mix(a, (.155, .066, .022), (.33, .175, .066)), g.mix(a, (.036, .017, .0075), (.105, .046, .016))); spots = g.mul(g.ramp(g.cells(1.15, warp=.3), .24, .16), g.ramp(back, .25, .6), .7); c = g.mix(spots, c, (.030, .015, .008)); c = g.mix(g.mul(g.ramp(b, .5, .72), .5), c, (.25, .098, .027)); c = g.mix(g.mul(g.ramp(scale_, .30, .55), .35), c, (.06, .027, .010))
    burn = g.ramp(g.add(g.mul(fire, .62), g.add(g.mul(g.sub(b, .5), .85), g.mul(g.sub(a, .5), .7))), .12, .36); c = g.mix(g.mul(burn, .95), c, g.mix(f, (.0065, .0042, .0034), (.048, .021, .010))); flake = g.fog(.34, 4, .6, .5, 5., (.5, 3, 1)); meat = g.mix(flake, (.150, .070, .028), (.37, .235, .125)); c = g.mix(g.ramp(cut, .35, .75), c, meat); c = g.mix(g.mul(g.ramp(cut, .08, .30), g.ramp(cut, .62, .40), .8), c, (.026, .012, .006))
    fin, eye, wood = g.ramp(kind, .5, .9), g.ramp(kind, 1.5, 1.9), g.ramp(kind, 2.5, 2.9); skin_ = g.mix(g.fog(.9, 6), (.062, .028, .012), (.215, .105, .040)); skin_ = g.mix(g.ramp(cut, .55, .95), skin_, (.30, .175, .080)); skin_ = g.mix(g.ramp(g.add(fire, g.mul(g.sub(b, .5), .5)), .80, 1.08), skin_, g.mix(f, (.0110, .0060, .0042), (.060, .026, .012))); c = g.mix(fin, c, skin_); c = head(g, c, (.013, .0075, .005)); ball = g.mix(g.ramp(cut, .30, .62), g.mix(f, (.085, .060, .036), (.185, .140, .090)), g.mix(f, (.215, .190, .150), (.36, .325, .265))); ball = g.mix(g.mul(g.ramp(cut, .80, .95), .45), ball, (.12, .105, .085)); ball = g.mix(g.ramp(cut, .26, .02), ball, (.016, .010, .006)); c = g.mix(eye, c, ball); w = g.mix(g.ramp(g.add(x, g.mul(g.fog(3, 5), 5.)), 24., 17.), g.mix(g.fog(1.2, 6, .6, stretch=(9, 1, 1)), (.17, .105, .052), (.34, .235, .13)), (.018, .011, .007)); c = g.mix(wood, c, w); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(.9), .2, .85)), .55), c, (.018, .008, .004))
    r = g.mix(burn, g.ramp(a, .3, .7, .20, .38), g.ramp(f, .3, .7, .42, .72)); r = g.mix(g.ramp(cut, .3, .7), r, .34); r = g.mix(fin, r, .66); r = g.mix(eye, r, .58); return c, g.mix(wood, r, .78), 0., g.mul(g.sub(1, wood), g.add(g.mul(f, .025), g.add(g.mul(b, .10), g.add(g.mul(scale_, -.035), g.mul(cut, g.sub(1, eye), flake, .14)))))
@good('FishRoast')
def f():
    m = stuff('roasted', roasted, 0); nx, n = 330, 150; EYE = .52; V, A, HEAD = [], [], []; bend = lambda x: .0105 * x * x; up = 2.0
    for i in range(nx + 1):
        x = -13.2 + 29.0 * (i / nx); H, Z = along(x, 1), along(x, 2)
        for j in range(n):
            t = 2 * pi * j / n; c_, s_ = cos(t), sin(t); y = H * math.copysign(abs(c_) ** .94, c_); z = Z * math.copysign(abs(s_) ** .86, s_); d = 0.; cut = 0.; p = Vector((x, y, z)); flank = abs(s_) ** .5; q = Vector((x, y, z * .6))
            gill = 10.2 - .30 * (y - .2) ** 2 * .75 + .25 * N3(Vector((y, 3, 0))); g_ = x - gill; ins = max(0, 1 - (y / 2.0) ** 4) * flank # the gill cover stands over the body behind it, then the cheek
            d += .27 * ins * (1 / (1 + math.exp(-g_ * 16))) * math.exp(-max(0, g_) / 1.9); d -= .30 * ins * math.exp(-((g_ + .20) / .19) ** 2); d -= .11 * math.exp(-((x - 11.9 + .16 * y * y) / .13) ** 2) * ins; dark = [ins * math.exp(-((g_ + .17) / .20) ** 2), 0., 0.]
            e = math.hypot(x - 13.35, y - .42); d += .11 * math.exp(-((e - .80) / .17) ** 2) * flank; d -= .30 * max(0, 1 - (e / .72) ** 4) * flank; d += ((.17 if FRESH[0] else .035) * max(0, 1 - (e / EYE) ** 2) ** .5 - (0 if FRESH[0] else .05) + .02 * N3(Vector((x * 4, y * 4, 2)))) * flank if e < EYE else 0; dark[2] = math.exp(-((e - EYE - .07) / .09) ** 2) * (flank > .5)
            mouth = y + .28 - .10 * (x - 13); lip = 1 / (1 + math.exp(-(x - 13.5) * 7)); d -= .32 * math.exp(-(mouth / .16) ** 2) * lip * max(flank, .35); dark[1] = math.exp(-(mouth / .14) ** 2) * lip; d += .10 * math.exp(-((x - 15.45) / .30) ** 2); d += .06 * math.exp(-((mouth + .32) / .2) ** 2) * (x > 12.9) * flank
            if s_ > 0:
                for x0, w in SLITS: # cut to the bone and drawn open by the heat
                    u = x - x0 - .42 * y - .22 * N3(Vector((x0, y * 1.1, 1))); L = max(0, 1 - ((y - .1 - w * .3) / (H * .74)) ** 2) ** .5; wide = .40 * L * (1 + .4 * N3(Vector((x0 * 3, y * 1.8, 5)))) + 1e-6; k = max(0, 1 - (u / wide) ** 2) if L > 0 else 0; cut = max(cut, k ** .5); d -= .46 * k ** .7 * L; d += .15 * L * math.exp(-((abs(u) - wide * 1.25) / .20) ** 2)
            wr = (1 - cut) * (.4 if x > 10.5 else 1.); d += wr * (.085 * N3(q * .9) + .030 * N3(Vector((x * 2.6, y * 1.1, z * 1.1))) + .05 * max(0, N3(q * 1.9 + Vector((9, 0, 0))) - .25) + .10 * N3(q * .35)); d -= wr * .09 * math.exp(-((y + .05 + .1 * N3(Vector((x * .5, 0, 0)))) / .10) ** 2) * (x < 9.6) * flank # the line along its side
            nrm = Vector((0, c_ / max(H, .2), s_ / max(Z, .2))).normalized(); p += nrm * d * min(1, H / 1.0); fire = .55 * max(0, -s_) + .30 * abs(c_) + .30 * max(0, (x - 13.5) / 2.5) + .35 * max(0, (-9 - x) / 4) + max(0, d) * 1.1; V.append((p.x, p.y + bend(x), max(p.z + up, .04 + .03 * N3(q)))); seen = e < EYE and flank > .5; A.append((1 - e / EYE if seen else cut, 2. if seen else 0., fire)); HEAD.append(dark)
    rim = V[-n:]; mid = Vector((0, sum(p[1] for p in rim) / n, sum(p[2] for p in rim) / n))
    for back, k_ in ((.02, .86), (.30, .74), (1.1, .66)): V += [(15.8 - back, mid.y + (p[1] - mid.y) * k_, mid.z + (p[2] - mid.z) * k_) for p in rim]; A += [(0., 0., .5)] * n; HEAD += [(0., min(1., back * 4), 0.)] * n # the mouth stands open round the stick
    nx += 3; F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(nx) for j in range(n)] + [tuple(range(n)), tuple(range(nx * n, nx * n + n))[::-1]]; o = quads(V, F, m, True, 3.); tag(o, 'trout', A); tag(o, 'head', HEAD); o['tris'] = 3600
    def fin(foot, ends, rays, seed, lift=0., thick=.10): # rays joined by skin that shrank and burnt back between them; its foot goes into the body
        foot, ends = path(*foot, n=max(2, rays // (len(foot) - 1))), path(*ends, n=max(2, rays // (len(ends) - 1))); K, R = 14, 6 * rays; V, A, F = [], [], []; pick = lambda P, t: P[min(len(P) - 2, int(t * (len(P) - 1)))].lerp(P[min(len(P) - 1, int(t * (len(P) - 1)) + 1)], t * (len(P) - 1) - min(len(P) - 2, int(t * (len(P) - 1))))
        for side in (1, -1):
            for i in range(R + 1):
                t = i / R; r_ = abs(sin(pi * t * rays)); a, b = pick(foot, t), pick(ends, t); long = 1 - .035 * r_ + .05 * N3(Vector((t * rays * .8, seed, 0))) if FRESH[0] else .80 + .14 * (1 - r_) + .20 * N3(Vector((t * rays * .55, seed, 0))) + .10 * N3(Vector((t * rays * 2.3, seed, 4)))
                for k in range(K + 1): s = k / K * max(.25, min(1, long)); p = a.lerp(b, s); V.append((p.x, p.y, p.z + lift * s * s + .20 * s * N3(Vector((t * 4, s * 3, seed))) + side * thick * (.35 + .65 * (1 - r_)) * (1 - .75 * s))); A.append(((1 - r_) ** 2, 1., .4 + s * .6))
        n = (R + 1) * (K + 1); I = lambda i, k: i * (K + 1) + k; F = [(I(i, k), I(i + 1, k), I(i + 1, k + 1), I(i, k + 1)) for i in range(R) for k in range(K)]; F = [f_[::-1] for f_ in F] + [tuple(c + n for c in f_) for f_ in F]; E = [I(0, k) for k in range(K + 1)] + [I(i, K) for i in range(1, R + 1)] + [I(R, k) for k in range(K - 1, -1, -1)]; F += [(b_, a_, a_ + n, b_ + n) for a_, b_ in zip(E, E[1:])]; o = quads(V, F, m, True, 1.2); tag(o, 'trout', A); o['tris'] = 260; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    def sidefin(rays=11): # behind the gill cover: out of a narrow root a fan of rays, its first ray the longest, folded back along the flank; the fire draws it together and lifts its rim
        K, R = 22, 8 * rays; V, A, live = [], [], FRESH[0]
        for side in (1, -1):
            for i in range(R + 1):
                t = i / R; r_ = abs(sin(pi * t * rays)); a = math.radians(-6 - (62 if live else 54) * t); long = (4.7 - 2.1 * t ** 1.25) * (1 if live else .88); long *= 1 - .03 * r_ + .05 * N3(Vector((t * rays * .8, 6., 0))) if live else 1 - .10 * r_ + .16 * N3(Vector((t * rays * .6, 6., 0)))
                for k in range(K + 1):
                    s = k / K; q = .12 + .88 * s; x = 8.9 - long * q * cos(a) + .25 * t; y = -.72 - .55 * t * (1 - s) + long * q * sin(a) * (1 - .12 * s); y = max(y, -along(x, 1) * .93); pleat = (1 - r_) * (.035 + .05 * s) * (1 if live else 1.7); curl = s * s * (.16 if live else .34 + .30 * N3(Vector((t * 3.1, 2., 5.))))
                    h = z(x, y) + .05 * min(1, s * 5) - .12 * max(0, 1 - s * 7) + curl + pleat; V.append((x, y + bend(x), up + h - (0 if side > 0 else .06 + .05 * (1 - s)))); A.append(((1 - r_) ** 2, 1., .35 + s * .65))
        n = (R + 1) * (K + 1); I = lambda i, k: i * (K + 1) + k; F = [(I(i, k), I(i + 1, k), I(i + 1, k + 1), I(i, k + 1)) for i in range(R) for k in range(K)]; F = F + [tuple(c + n for c in f_[::-1]) for f_ in F]; E = [I(0, k) for k in range(K + 1)] + [I(i, K) for i in range(1, R + 1)] + [I(R, k) for k in range(K - 1, -1, -1)] + [I(i, 0) for i in range(R - 1, -1, -1)]; F += [(a_, b_, b_ + n, a_ + n) for a_, b_ in zip(E, E[1:])]
        o = quads(V, F, m, True, 1.2); tag(o, 'trout', A); o['tris'] = 420; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    at = lambda x, y, z=0.: Vector((x, y + bend(x), z + up)); H = lambda x: along(x, 1)
    fin((at(-12.4, .85), at(-12.9, 0), at(-12.4, -.85)), (at(-16.6, 3.0, -.3), at(-15.4, 0, -.1), at(-16.4, -2.8, -.5)), 13, 1., -.2, .13)
    fin((at(3.0, H(3) - .5), at(.6, H(.6) - .5), at(-1.4, H(-1.4) - .5)), (at(1.4, 5.2, -.3), at(-.9, 5.0, -.5), at(-2.8, 3.8, -.4)), 9, 2., -.3); fin((at(-7.6, H(-7.6) - .35), at(-8.4, H(-8.4) - .35)), (at(-9.4, 2.5, -.2), at(-9.8, 1.8, -.2)), 3, 3.)
    fin((at(-5.8, -H(-5.8) + .4), at(-7.2, -H(-7.2) + .4), at(-8.4, -H(-8.4) + .35)), (at(-7.6, -4.2, -.6), at(-8.8, -3.4, -.6), at(-9.6, -2.3, -.3)), 7, 4., -.3); fin((at(-.2, -2.5, .5), at(-1.4, -2.35, .5)), (at(-3.3, -4.3, -.3), at(-3.6, -3.4, -.1)), 5, 5., -.4)
    z = lambda x, y: along(x, 2) * (1 - min(.95, abs(y) / along(x, 1)) ** 2.3) ** .5; sidefin()
    k = len(parts); pipe(path((36, 2., 1.2), (26, 2.2, 1.7), (15.0, 2., 1.95), (12, 1.6, 2.), n=5), lambda t: .53 + .035 * sin(t * 31) + .02 * sin(t * 77), m, 10, lumps=.0); pipe(path((-11, 1.5, 2.), (-15, 2.2, 1.9), (-18, 2.8, 1.8), (-20.5, 3.3, 1.7), n=3), lambda t: .40 * (1 - t) ** .6 + .02, m, 8); [tag(o, 'trout', [(0., 3., 0.)] * len(o.data.vertices)) for o in parts[k:]]

trout = f
def cindered(g): # the same trout burnt: skin black and split, grey along the ridges, the cuts gone brown and dry
    c, r, k, h = roasted(g); cut, kind, _ = g.attr('trout'); a, b, f = g.fog(2.6, 7, .64), g.fog(.6, 6, .68, off=6.), g.fog(.2, 5, .7); wood = g.ramp(kind, 2.5, 2.9); split = g.mul(g.ramp(g.cells(1.1, 'DISTANCE_TO_EDGE', .5), .08, .012), g.ramp(a, .42, .58)); d = g.mix(f, (.0050, .0042, .0040), (.024, .018, .015)); grey = g.mul(g.ramp(g.add(b, g.mul(g.sub(a, .5), .8)), .58, .78), g.ramp(f, .35, .65, .4, 1.)); d = g.mix(g.mul(grey, .75), d, g.mix(f, (.07, .066, .062), (.23, .215, .20)))
    d = g.mix(g.ramp(cut, .45, .85), d, g.mix(f, (.020, .010, .006), (.090, .044, .022))); d = g.mix(g.mul(split, .8), d, (.055, .020, .010)); d = head(g, d, (.003, .0026, .0024)); return g.mix(wood, d, c), g.mix(wood, g.ramp(b, .3, .7, .6, .92), r), k, g.add(h, g.mul(g.sub(1, wood), g.add(g.mul(split, -.12), g.mul(b, .10))))
SPINE = lambda x: .0105 * x * x
def warped(o, R=0., belly=1., slim=1., fins=1.):
    """The trout after its bake, still lying along X: heat bends its tail towards the belly (R: how tightly, cm), draws the body in and burns the fins short. The stick stays as it is, but no longer comes out at the tail"""
    kind = np.empty(len(o.data.vertices) * 3); o.data.attributes['trout'].data.foreach_get('vector', kind); kind = kind.reshape(-1, 3)[:, 1]; x0 = -5.5; y0 = SPINE(x0)
    for v, k in zip(o.data.vertices, kind):
        if k > 2.5: # the stick; where the tail bends away its thin end stays inside the body
            if R and v.co.x < 0: v.co = Vector((-3., SPINE(-3.), 2.)) * .01
            continue
        x, y, z = v.co * 100; u, w = y - SPINE(x), z - 2.
        if .5 < k < 1.5: # a fin: what stands out beyond the body
            lim = along(max(-12.4, min(15.8, x)), 1); out = abs(u) - lim
            if out > 0: u = math.copysign(lim + out * fins, u)
            if x < -12.4: x = -12.4 + (x + 12.4) * fins
        if u < 0: u *= 1 + (belly - 1) * math.exp(-((x - 2.) / 6.5) ** 2)
        u *= slim; w *= slim; y = SPINE(x) + u
        if R and x < x0: t = (x0 - x) / R; q = R + y - y0 - (SPINE(x) - y0) * .8; x, y = x0 - q * sin(t), y0 - R + q * cos(t)
        v.co = Vector((x, y, z if slim == 1 else 2. + w)) * .01
    o.data.update()
def f(): KNOWN.pop('roasted', None); stuff('roasted', cindered, 0); trout(); bake('FishBurnt'); warped(parts[0], 5.6, .74, .80, .34); KNOWN.pop('roasted', None)
pieces['FishBurnt'] = f

def lifted(name, k=.55): # what is black must still be seen on the dark window of the pack
    f_ = OUT / f'Icon_{name}.png'; im = bpy.data.images.load(str(f_)); a = np.empty(len(im.pixels), 'f'); im.pixels.foreach_get(a); a = a.reshape(-1, 4); a[:, :3] = a[:, :3] ** k; im.pixels.foreach_set(a.ravel()); im.filepath_raw = str(f_); im.file_format = 'PNG'; im.save()

if __name__ == '__main__':
    run()
    for o in finished: o.name in ('GX_Burnt', 'GX_FishBurnt') and lifted(o.name[3:])
