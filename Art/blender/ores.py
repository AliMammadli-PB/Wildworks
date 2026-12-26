"""What is dug: coal that broke along its beds, banded iron ore, copper ore under malachite, a cluster of quartz, rock salt, sulphur, ilmenite, a heap of sand.
  blender -b -P Art/blender/ores.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb and Icon_<Name>.png, as found.py does.
Each lump is a body cut by planes, as its kind breaks; the heap is let fall and lie as it will. One baked surface each (goods.py). All shapes and surfaces are ours."""
import sys, itertools
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from goods import *
import goods, bmesh
import numpy as np
pieces.clear()

# ---- shapes
def Euler_(*a): from mathutils import Euler; return Euler(a).to_matrix().to_4x4()
def way(): return Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
def own(g): # the surface follows the lump, not the heap: a point's place in the lump as it was made
    n = g.new('Attribute', attribute_name='own'); g.made['at'] = n.outputs['Vector']; q = g.new('SeparateXYZ'); g.put(q.inputs[0], n.outputs['Vector']); g.made['xyz'] = tuple(q.outputs); return g
def body(me, m, name='lump'):
    me.materials.append(m); u = me.uv_layers.new(name='UVMap'); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); parts.append(o); return o
def mark(o, off): tag(o, 'own', [tuple(v.co * 100 + off) for v in o.data.vertices]); return o
def rock(dims, m, tris=2200, cuts=9, form=None, low=.72, coarse=.05, fine=.02, dent=0., turn=None, crisp=.75, melt=0., notch=0, coat=None, grit=1., fineness=None):
    """A broken lump. form: planes (normal, distance of 1) it always has; cuts: more of them at random; dent: hollows like shells where a blow took a flake; turn: what moves its points afterwards; melt: made anew from cells of this size in cm, which rounds its corners as rain does; notch: square corners broken out. It stays fine: goods.bake makes the light one"""
    grit *= .3 if melt else 1.; b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=fineness or (7 if max(dims) > 5 else 5), radius=1); me = bpy.data.meshes.new('lump'); b.to_mesh(me); b.free(); n = len(me.vertices); D = np.empty(n * 3); me.vertices.foreach_get('co', D); D = D.reshape(-1, 3)
    P = [(Vector(a).normalized(), k) for a, k in (form or [])] + [(way(), rnd(low, 1.)) for _ in range(cuts)]; r = np.full(n, 1.25)
    for a, k in P: q = D @ np.array(a); r = np.minimum(r, np.where(q > .05, k / np.maximum(q, .05), 9))
    for _ in range(int(dent)): c = np.array(way()); s = rnd(.32, .6); q = np.linalg.norm(D - c, axis=1) / s; r -= np.where(q < 1, .13 * s * (1 - q * q), 0)
    for _ in range(int(notch)): # a corner or an edge that broke away along the cleavage, square
        s = np.array([random.choice((-1, 1)) for _ in range(3)]); k = [rnd(.25, .72) for _ in range(3)]; free = random.randrange(5); q = D * s; far = np.zeros(n) - 9
        for i in range(3):
            if i != free: far = np.maximum(far, np.where(q[:, i] > .02, k[i] / np.maximum(q[:, i], .02), 9))
        r = np.minimum(r, far)
    V = D * r[:, None] * np.array(dims) / 2; off = Vector((rnd(0, 400), rnd(0, 400), rnd(0, 400))); size = min(dims); out = []
    for d, p in zip(D, V):
        p, d = Vector(p), Vector(d); q = p / size * 2.2 + off; p += d * size * (coarse * noise.noise(q) + coarse * .5 * noise.noise(q * 2.3) + fine * noise.noise(q * 6.1)) + d * (.030 * noise.noise(p * 1.1 + off) - .085 * abs(noise.noise(p * .62 + off)) - .050 * abs(noise.noise(p * 1.9 + off)) + .018 * noise.noise(p * 5.5 + off)) * grit; out.append(turn(p, off) if turn else p)
    me.vertices.foreach_set('co', [c * .01 for p in out for c in p]); me.update(); o = body(me, m); melted(o, melt); o['tris'] = tris; me = o.data; mark(o, off)
    if coat: # something grew on it: coat(point, how far it stands out) says how thick and how sure
        n_ = [v.normal.copy() for v in me.vertices]; got = [coat(v.co * 100 + off, (v.co * 100).length / (size / 2)) for v in me.vertices]; me.vertices.foreach_set('co', [c for v, q, g_ in zip(me.vertices, n_, got) for c in v.co + q * g_[0] * .01]); tag(o, 'coat', [(g_[1], g_[2], 0) for g_ in got]); me.update()
    return o
def melted(o, size):
    if not size: return
    bpy.context.view_layer.objects.active = o; q = o.modifiers.new('m', 'REMESH'); q.mode = 'VOXEL'; q.voxel_size = size * .01; bpy.ops.object.modifier_apply(modifier='m'); q = o.modifiers.new('s', 'SMOOTH'); q.factor = .5; q.iterations = 2; bpy.ops.object.modifier_apply(modifier='s'); me = o.data; me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.uv_layers or me.uv_layers.new(name='UVMap')
def cut_body(planes, m, off=None, shift=None): # the body that lies behind all these planes: (normal, distance)
    A = np.array([tuple(Vector(a).normalized()) for a, _ in planes]); K = np.array([k for _, k in planes]); pts = []
    for i in itertools.combinations(range(len(K)), 3):
        M_ = A[list(i)]
        if abs(np.linalg.det(M_)) < 1e-4: continue
        p = np.linalg.solve(M_, K[list(i)])
        if (A @ p <= K + 1e-5).all() and not any(np.abs(p - q).max() < 1e-3 for q in pts): pts.append(p)
    b = bmesh.new(); v = [b.verts.new(tuple(p * .01)) for p in pts]; bmesh.ops.convex_hull(b, input=v); bmesh.ops.dissolve_limit(b, angle_limit=.02, verts=b.verts, edges=b.edges); bmesh.ops.triangulate(b, faces=b.faces); bmesh.ops.recalc_face_normals(b, faces=b.faces); me = bpy.data.meshes.new('cut'); b.to_mesh(me); b.free(); o = body(me, m, 'cut'); sharp(o, .12); return mark(o, off or Vector((rnd(0, 400), rnd(0, 400), rnd(0, 400))))
def settle(room=14.5, drop=1.): # the lumps fall into an unseen tub and come to rest; twenty times their size, for the reckoning likes metres
    S = 20.; big = sorted(parts, key=lambda o: -max(o.dimensions)); r = room * .01 * S; n = 32; V = [(r * k * cos(2 * pi * i / n), r * k * sin(2 * pi * i / n), z) for z, k in ((-.4, 1), (14, 1.15)) for i in range(n)]; me = bpy.data.meshes.new('tub'); me.from_pydata(V, [], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]); tub = bpy.data.objects.new('tub', me); sc.collection.objects.link(tub)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -.5)); ground = bpy.context.object; ground.scale = (40, 40, 1); bpy.ops.object.select_all(action='DESELECT'); z = 0.
    if not sc.rigidbody_world: bpy.ops.rigidbody.world_add()
    def solid_(o, kind, shape_): bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.rigidbody.object_add(type=kind); q = o.rigid_body; q.collision_shape = shape_; q.friction = .9; q.restitution = 0; q.linear_damping = .25; q.angular_damping = .5; q.use_margin = True; q.collision_margin = .004; o.select_set(False)
    solid_(ground, 'PASSIVE', 'BOX'); solid_(tub, 'PASSIVE', 'MESH')
    for i, o in enumerate(big):
        c = sum((Vector(q) for q in o.bound_box), Vector()) / 8; o.data.transform(Matrix.Translation(-c)); o.data.transform(Matrix.Diagonal((S,) * 3).to_4x4()); h = max((v.co.length for v in o.data.vertices)); a = i * 2.4; far = max(0, r - h) * (.9 if i else .5); z += h * (.5 if i % 3 else 1.1); o.location = (cos(a) * far, sin(a) * far, z * drop); o.rotation_euler = (rnd(-.5, .5), rnd(-.5, .5), rnd(0, 6.28)); solid_(o, 'ACTIVE', 'CONVEX_HULL'); z += h * .3
    w = sc.rigidbody_world; w.point_cache.frame_start, w.point_cache.frame_end = 1, 260; w.substeps_per_frame = 12; sc.frame_start, sc.frame_end = 1, 260
    for k in range(1, 261): sc.frame_set(k)
    d = bpy.context.evaluated_depsgraph_get(); got = {o: o.evaluated_get(d).matrix_world.copy() for o in big}
    for o in [*big, ground, tub]: bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.rigidbody.object_remove(); o.select_set(False)
    for o in big: o.matrix_world = Matrix(); o.data.transform(Matrix.Diagonal((1 / S,) * 3).to_4x4() @ got[o])
    [bpy.data.objects.remove(o) for o in (ground, tub)]; sc.frame_set(1)
def seat(width=28., foot=-.6): # as wide as the model it replaces, in the middle, a little in the ground
    P = np.array([tuple(v.co) for o in parts for v in o.data.vertices]) * 100; lo, hi = P.min(0), P.max(0); k = width / max(hi[:2] - lo[:2]); c = (lo + hi) / 2; [o.data.transform(Matrix.Diagonal((k, k, k, 1)) @ Matrix.Translation((-c[0] * .01, -c[1] * .01, -lo[2] * .01 + foot * .01 / k))) for o in parts]
def heap_(make, sizes, room=15.5): [make(s, i) for i, s in enumerate(sizes)]; settle(room); seat()
def dusty(g, c, tone, much=.6, far=1.2): return g.mix(g.mul(g.sub(1, g.ramp(g.hollow(far), .2, .85)), much), c, tone)
SIZES = (14.5, 13., 12.5, 11.5, 8., 5.5, 4., 3., 2.4)

# ---- coal
def coal(g): # thin beds, some like black glass, some dull; breaks in shells across them
    own(g); x, y, z = g.xyz; wave = g.add(z, g.mul(g.sub(g.fog(7, 3), .5), 1.1)); n = g.new('TexNoise', noise_dimensions='1D'); g.put(n.inputs['W'], g.mul(wave, 1.55)); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 5; n.inputs['Roughness'].default_value = .75; bed = n.outputs[0]; glass = g.mul(g.ramp(bed, .46, .56), g.ramp(g.fog(2.8, 6, .66, .6, 17.), .36, .56))
    a, f = g.fog(2.6, 7, .65), g.fog(.35, 6, .7); shell = g.cells(1.7, warp=.7, stretch=(1, 1, .7)); shell2 = g.cells(.62, warp=.5); c = g.mix(glass, g.mix(f, (.012, .0115, .011), (.034, .032, .030)), g.mix(a, (.0055, .0055, .006), (.017, .017, .019))); film = g.mul(g.ramp(g.fog(3.4, 7, .7, .5, 4.), .60, .72), .5); c = g.mix(film, c, (.075, .050, .030)); c = dusty(g, c, (.040, .036, .033), .5); e = g.mul(g.edge(.09), .5); c = g.mix(e, c, (.07, .069, .068))
    return c, g.mix(film, g.mix(glass, g.ramp(f, .25, .75, .42, .72), g.ramp(f, .3, .75, .16, .34)), .8), 0., g.add(g.mix(glass, g.mul(f, .07), g.add(g.mul(shell, shell, .20), g.mul(shell2, shell2, .035))), g.mul(glass, .02))
@good('Coal')
def f():
    def ledge(p, off): # every bed breaks a little further in or out than the next
        k = math.floor(p.z / 1.15 + .35 * noise.noise(p * .16 + off)); s = lambda a: .55 * noise.noise(Vector((k * 3.7, a, off.x))); return Vector((p.x * (1 + s(1.) * .16) + s(4.) * .5, p.y * (1 + s(9.) * .16) + s(14.) * .5, p.z))
    def one(s, i): e = lambda: rnd(-.16, .16); rock((s * rnd(.95, 1.1), s * rnd(.78, .92), s * rnd(.58, .74)), stuff('coal', coal, 0), int(150 + 85 * s), 5, [((1, e(), e()), .86), ((-1, e(), e()), .9), ((e(), 1, e()), .86), ((e(), -1, e()), .9), ((e() * .4, e() * .4, 1), .84), ((e() * .4, e() * .4, -1), .84)], .86, .035, .015, 4 if s > 6 else 1, ledge, .5)
    heap_(one, SIZES)

# ---- iron: bands of steel-grey haematite and red jasper, ochre on what lay open
def iron(g): # laid down as mud, a few millimetres to a year of plenty: beds of dark iron oxide and of dull red jasper, each with finer ones inside, straight and parallel as far as the lump goes; broken across, dusty with its own rust
    own(g); x, y, z = g.xyz; a, b, f = g.fog(3, 7, .65), g.fog(1.1, 7, .72, .4, 17.), g.fog(.28, 6, .74)
    bed = g.add(z, g.add(g.mul(g.sub(g.fog(9., 3, .5), .5), 2.6), g.mul(g.sub(g.fog(.55, 5, .7, off=5.), .5), .13)))
    def beds(scale, off, detail): n = g.new('TexNoise', noise_dimensions='1D'); g.put(n.inputs['W'], g.add(g.mul(bed, scale), off)); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = .72; return n.outputs[0]
    thick, thin_ = beds(.95, 3.1, 5.), beds(6.5, 40., 3.); jasper = g.ramp(g.add(thick, g.mul(g.sub(thin_, .5), .22)), .535, .575); lines = g.ramp(thin_, .40, .60)
    steel = g.mix(g.add(g.mul(a, .6), g.mul(lines, .4)), (.026, .025, .026), (.078, .073, .073)); red = g.mix(lines, (.060, .024, .018), (.150, .054, .034)); red = g.mix(g.ramp(a, .55, .75, 0, .5), red, (.165, .088, .062)); c = g.mix(jasper, steel, red); c = g.mix(g.ramp(f, .52, .72, 0, .30), c, (.16, .135, .12))
    dust = g.mul(g.ramp(g.add(b, g.add(g.mul(g.sub(a, .5), .8), g.mul(g.sub(1, g.ramp(g.hollow(1.2), .3, .9)), .22))), .50, .68), g.ramp(f, .25, .60, .45, 1.)); c = g.mix(g.mul(dust, .82), c, g.mix(f, (.085, .040, .026), (.205, .105, .066))) # its own rust as powder, thickest where it is sheltered
    glint = g.mul(g.ramp(g.grey(g.cells(.16, warp=.4, out=1)), .70, .76), g.sub(1, jasper), g.sub(1, dust)); e = g.mul(g.edge(.07), g.ramp(b, .40, .55), .45); c = g.mix(e, c, (.175, .150, .138))
    chip = g.ramp(g.cells(.62, 'DISTANCE_TO_EDGE', .9), 0., .16); step = g.add(g.mul(jasper, .060), g.mul(lines, .022)); return c, g.mix(dust, g.mix(glint, g.mix(jasper, g.ramp(f, .3, .7, .46, .66), g.ramp(f, .3, .7, .62, .80)), .26), .90), 0., g.add(step, g.add(g.mul(f, .075), g.add(g.mul(b, .11), g.mul(chip, .045))))
@good('IronOre')
def f():
    def one(s, i): rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.66, .84)), stuff('iron ore', iron, 0), int(150 + 85 * s), 12, [((0, 0, 1), .62), ((0, .1, -1), .66)], .68, .035, .022, 11 if s > 6 else 4, None, .5, grit=.85, notch=6 if s > 6 else 2)
    heap_(one, SIZES)

# ---- copper: brown rock with malachite crusts in rings, azurite in spots, brass-yellow ore where it is fresh
def copper(g):
    own(g); a, f = g.fog(3.4, 7, .65), g.fog(.36, 6, .72); c = g.mix(a, (.062, .048, .038), (.27, .215, .165)); c = g.mix(g.mul(g.ramp(g.fog(2.4, 7, .7, .5, 3.), .50, .68), .75), c, (.19, .085, .040)); c = g.mix(g.mul(g.ramp(f, .55, .75), .4), c, (.40, .36, .31))
    lie, knob, _ = g.attr('coat'); rag = g.add(lie, g.add(g.mul(g.sub(g.fog(1.7, 8, .72, .6, 11.), .5), 1.15), g.mul(g.sub(g.fog(.30, 6, .72, off=5.), .5), .55))); vein = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.fog(3.0, 6, .60, .9, 41.), .5)), .016, .003), g.ramp(g.fog(2.6, 5, off=17.), .44, .60)); thin_ = g.ramp(rag, .30, .72); mal = g.top(g.mul(thin_, g.ramp(g.add(thin_, g.mul(g.sub(f, .5), .9)), .10, .75)), g.mul(vein, .85)); near = g.mul(g.ramp(rag, .12, .42), g.sub(1, mal)); c = g.mix(g.mul(near, .75), c, g.mix(f, (.070, .036, .018), (.20, .115, .055))) # rusty and stained where the crust thins out
    green = g.mix(g.fog(1.3, 7, .7, off=3.), (.022, .072, .046), (.060, .125, .078)); green = g.mix(g.ramp(knob, .35, 1., 0, .6), green, (.125, .225, .160)); green = g.mix(g.mul(g.ramp(f, .55, .78), .5), green, (.27, .39, .30)); green = g.mix(g.mul(g.ramp(knob, .25, .0), .7), green, (.006, .036, .024)); c = g.mix(g.mul(mal, .93), c, green); az = g.mul(g.ramp(g.add(g.fog(1.5, 6, .7, .4, 23.), g.mul(near, .06)), .60, .68), g.ramp(rag, .20, .40)); c = g.mix(g.mul(az, .9), c, g.mix(f, (.007, .020, .080), (.022, .062, .20)))
    ore = g.mul(g.ramp(g.fog(1.1, 7, .74, 1.2, 31.), .615, .66), g.sub(1, mal), g.sub(1, az)); c = g.mix(ore, c, g.mix(g.fog(.8, 3, off=3.), (.33, .205, .062), (.24, .10, .07))); c = dusty(g, c, (.030, .022, .017), .24); e = g.mul(g.edge(.10), g.sub(1, ore), .30); c = g.mix(e, c, (.30, .28, .23))
    return c, g.mix(ore, g.mix(g.top(mal, az), g.ramp(f, .3, .7, .74, .93), g.ramp(f, .3, .7, .42, .70)), .34), g.ramp(ore, .4, .6), g.add(g.mul(f, .07), g.add(g.mul(a, .10), g.mul(mal, f, .06)))
def malachite(p, far): # a thin skin of it, little grapes where it lies thickest, first in the hollows
    n = noise.noise; v = .5 + 1.15 * n(p * .17) + .45 * n(p * .42) + .22 * n(p * 1.1) + (1.02 - far) * .9 - .16; m = min(1, max(0, (v - .42) / .75)); m *= m * (3 - 2 * m); d = noise.voronoi(p * 1.55 + Vector((n(p * .8), n(p * .8 + Vector((7, 0, 0))), 0)) * .4)[0][0]; k = max(0, 1 - (d / .62) ** 2); return (.02 + .085 * k ** .7) * m, v, k * m
@good('CopperOre')
def f():
    def one(s, i): rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.66, .84)), stuff('copper ore', copper, 0), int(150 + 85 * s), 15, None, .70, .035, .012, 5 if s > 6 else 0, coat=malachite)
    heap_(one, SIZES)

# ---- ilmenite: heavy, black, with a dull metal shine and pale grit between
def ilmenite(g):
    own(g); a, f = g.fog(2.8, 7, .65), g.fog(.3, 6, .72); face = g.cells(.42, warp=.5, out=1); s = g.mix(.65, g.grey(face), g.fog(.9, 7, .7, 1.2, 6.)); s = g.grey(s); lit = g.mul(g.ramp(g.grey(g.cells(.30, warp=.3, out=1)), .66, .72), g.ramp(g.fog(1.7, 5, .7, off=31.), .50, .60)); chip = g.ramp(g.cells(.75, 'DISTANCE_TO_EDGE', .9), .0, .16); c = g.mix(s, (.021, .021, .024), (.060, .060, .066)); grit = g.ramp(g.fog(1.3, 8, .74, .5, 9.), .575, .63); c = g.mix(g.mul(g.ramp(g.fog(4, 5, off=14.), .55, .7), .5), c, (.095, .060, .045)); c = g.mix(g.mul(grit, .85), c, g.mix(f, (.20, .185, .165), (.46, .44, .40))); c = dusty(g, c, (.05, .044, .04), .20); e = g.mul(g.edge(.10), .5); c = g.mix(e, c, (.20, .20, .215))
    return c, g.mix(lit, g.mix(grit, g.ramp(g.add(s, g.mul(f, .3)), .3, 1.0, .54, .74), .85), .24), 0., g.add(g.mul(f, .07), g.add(g.mul(s, .10), g.add(g.mul(chip, .05), g.mul(grit, -.02))))
@good('Titanium')
def f():
    def one(s, i): rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.68, .86)), stuff('ilmenite', ilmenite, 0), int(150 + 85 * s), 11, None, .70, .035, .022, 14 if s > 6 else 5, None, .45, grit=.9, notch=7 if s > 6 else 3)
    heap_(one, SIZES)

# ---- salt: breaks into steps with square corners, milky, some of it red with clay
def salt(g): # light goes into it: thin places and edges are bright, the thick of it is grey and deep; planes of cleavage shine inside
    own(g); x, y, z = g.xyz; a, b, f = g.fog(4.5, 6, .6), g.fog(1.2, 7, .7, .6, 7.), g.fog(.22, 5, .66); deep = g.hollow(3.2, True); deep = g.ramp(g.add(deep, g.mul(g.sub(b, .5), .45)), .18, .80); c = g.mix(deep, (.70, .655, .60), g.mix(a, (.21, .205, .21), (.42, .395, .375))); warm = g.ramp(g.fog(6., 6, .66, .5, 15.), .50, .70); c = g.mix(g.mul(warm, .55), c, (.48, .235, .15))
    for i, q in enumerate((x, y, z)): n = g.new('TexNoise', noise_dimensions='1D'); g.put(n.inputs['W'], g.add(g.mul(q, 1.9), 31. * i)); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 3; plane = g.mul(g.ramp(n.outputs[0], .600, .625), g.ramp(g.fog(2.4, 4, off=30. + 9 * i), .47, .60)); c = g.mix(g.mul(plane, .24), c, (.84, .82, .80))
    frost = g.ramp(g.fog(1.6, 7, .72, off=4.), .50, .66); c = g.mix(g.mul(frost, .35), c, (.72, .70, .68)); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(1.4), .2, .85)), .7), c, (.23, .155, .115)); e = g.mul(g.edge(.09), .5); c = g.mix(e, c, (.88, .86, .84)); return c, g.add(g.mix(frost, g.ramp(b, .3, .7, .07, .17), .48), g.mul(e, .2)), 0., g.add(g.mul(f, .010), g.add(g.mul(b, .035), g.mul(g.mul(frost, g.fog(.11, 3)), .03)))
@good('Salt')
def f():
    m = stuff('salt', salt, 0)
    def one(s, i):
        e = lambda: rnd(-.05, .05); rock((s * rnd(.95, 1.15), s * rnd(.68, .92), s * rnd(.50, .74)), m, int(180 + 105 * s), 2 if s > 4 else 1, [((1, e(), e()), rnd(.84, .95)), ((-1, e(), e()), rnd(.84, .95)), ((e(), 1, e()), rnd(.84, .95)), ((e(), -1, e()), rnd(.84, .95)), ((e(), e(), 1), rnd(.84, .95)), ((e(), e(), -1), rnd(.84, .95))], .98, .03, .012, 1 if s > 6 else 0, None, .6, .11 if s > 5 else 0, 7 if s > 6 else 2)
    heap_(one, (14.5, 13., 12., 10.5, 7.5, 5.5, 4., 3.2, 2.6, 2.2, 1.8, 1.4))

# ---- quartz: crystals grown side by side out of their rock
def quartz(g): # milk at the root, clear at the point, veils and cracks within, fine lines across the sides
    t, r, seed = g.attr('grown'); own(g); x, y, z = g.xyz; veil = g.fog(1.3, 8, .72, 1., 3.); crack = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.fog(1.5, 4, .6, 1.6, 9.), .5)), .014, .0), g.ramp(g.fog(2., 2, off=4.), .48, .6)); milky = g.ramp(g.add(g.mul(g.sub(1, t), .85), g.mul(g.sub(veil, .5), 1.3)), .28, .78); c = g.mix(g.fog(2.4, 5, off=8.), (.27, .29, .305), (.44, .46, .475)); c = g.mix(milky, c, g.mix(veil, (.62, .60, .57), (.84, .83, .81))); c = g.mix(g.mul(crack, .85), c, (.85, .86, .87)); c = g.mix(g.mul(g.ramp(t, .30, .0), g.ramp(g.fog(1.6, 6, .7, off=17.), .42, .62), .75), c, (.50, .27, .12)); c = dusty(g, c, (.27, .20, .14), .22, 1.6); e = g.mul(g.edge(.08), .7); c = g.mix(e, c, (.88, .88, .88))
    GLASS['S_quartz'] = g.do('MINIMUM', 1., g.add(g.mul(milky, .24), g.add(g.mul(crack, .25), g.add(g.mul(e, .20), g.ramp(t, .55, 1., .84, .74))))); side = g.ramp(t, .82, .74); line = g.do('SINE', g.add(g.mul(t, r, 26.), g.mul(g.fog(1.5, 2), 9.))); return c, g.add(.10, g.add(g.mul(milky, .10), g.mul(e, .2))), 0., g.add(g.mul(line, side, .0022), g.mul(g.ramp(g.fog(.9, 4), .5, .54), .008))
def matrix_(g): own(g); a, f = g.fog(3, 7, .66), g.fog(.32, 6, .72); c = g.mix(a, (.075, .058, .044), (.27, .225, .175)); c = g.mix(g.mul(g.ramp(g.fog(2, 7, .7, .5, 6.), .5, .66), .8), c, (.24, .105, .045)); w = g.ramp(g.fog(2.6, 6, .7, .6, 13.), .58, .66); c = g.mix(g.mul(w, .65), c, (.50, .47, .43)); c = dusty(g, c, (.05, .035, .025), .24); return c, g.mix(w, g.ramp(f, .3, .7, .75, .94), .42), 0., g.add(g.mul(f, .10), g.add(g.mul(a, .20), g.mul(w, .05)))
def crystal_(foot, d, long, r, m):
    a0 = rnd(0, 6.28); P = [((0, 0, -1), 0)]
    for i in range(6): a = a0 + i * pi / 3; P.append(((cos(a), sin(a), .012), r * rnd(.80, 1.12))); up = 1.0 if i % 2 else 1.28; s = math.radians(38.2); P.append(((cos(a) * cos(s), sin(a) * cos(s), sin(s)), long * sin(s) * (rnd(.985, 1.0) if i % 2 else rnd(1.0, 1.05))))
    o = cut_body(P, m); tag(o, 'grown', [(max(0, v.co.z * 100 / long), long, 0) for v in o.data.vertices]); d = Vector(d).normalized(); o.data.transform(Matrix.Translation(Vector(foot) * .01) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()); return o
@good('Quartz')
def f():
    q = stuff('quartz', quartz, 0)
    base = rock((27, 21, 10), stuff('matrix', matrix_, 0), 2600, 14, None, .82, .12, .04, 3, None, .7); base.data.transform(Matrix.Translation((0, 0, .043))); n = 0; stood = []
    from mathutils.bvhtree import BVHTree; tree = BVHTree.FromObject(base, bpy.context.evaluated_depsgraph_get())
    def grow(x, y, long, r, lean=.030):
        hit = tree.ray_cast(Vector((x, y, 50)) * .01, Vector((0, 0, -1)))[0]
        if not hit: return
        d = Vector((x * lean + rnd(-.16, .16), y * lean * 1.25 + rnd(-.16, .16), 1)); crystal_(hit * 100 - d.normalized() * 1.4, d, long + 1.4, r, q)
    for x, y, l, r in ((-1.5, 1, 14.5, 2.15), (3.4, 2.4, 11.5, 1.8), (-5.2, -1.4, 10.2, 1.7), (1.8, -3.6, 9., 1.55), (-2.8, 5.0, 9., 1.5), (7.4, -1.2, 7.8, 1.45)): grow(x, y, l, r); stood.append((x, y, r))
    while n < 74:
        a, k = rnd(0, 6.28), math.sqrt(random.random()); x, y, r = 11.8 * k * cos(a), 8.8 * k * sin(a), rnd(.32, 1.) if n < 30 else rnd(.28, .55)
        if any(math.hypot(x - u, y - v) < (r + w) * .8 for u, v, w in stood): r *= .6
        grow(x, y, (rnd(3.2, 6.4) * (1.15 - .55 * k)) * (r / .9) ** .5, r, .055); stood.append((x, y, r)); n += 1
    seat(28.)

# ---- sulphur: yellow crusts and crystals in grey rock full of holes
def sulphur(g):
    own(g); a, f = g.fog(3, 7, .66), g.fog(.32, 6, .72); c = g.mix(a, (.20, .185, .165), (.42, .395, .35)); lie = g.add(g.fog(4.2, 7, .66, .6, 5.), g.mul(g.sub(1, g.ramp(g.hollow(1.8), .3, .95)), .18)); y_ = g.ramp(lie, .43, .50); pore = g.mul(g.ramp(g.cells(.17, warp=.8), .34, .16), g.ramp(g.fog(1.5, 6, .7, off=23.), .44, .58)); crumb = g.cells(.11, warp=.6); break_ = g.ramp(g.cells(1.1, 'DISTANCE_TO_EDGE', .9), 0., .09); tone = g.mix(g.fog(1.4, 7, .70, off=9.), (.58, .46, .085), (.80, .70, .23)); tone = g.mix(g.mul(g.ramp(g.fog(.8, 7, .74, off=41.), .52, .70), .55), tone, (.79, .76, .50)); tone = g.mix(g.mul(pore, .75), tone, (.36, .235, .020)); c = g.mix(y_, c, tone); c = g.mix(g.mul(g.ramp(g.fog(2.2, 5, off=19.), .60, .72), .5), c, (.34, .13, .035)); c = dusty(g, c, (.17, .11, .035), .20); e = g.mul(g.edge(.1), .4); c = g.mix(e, c, g.mix(y_, (.5, .48, .44), (.88, .77, .30))); return c, g.mix(y_, g.ramp(f, .3, .7, .78, .94), g.ramp(f, .3, .7, .36, .62)), 0., g.add(g.mul(f, .07), g.add(g.mul(a, .14), g.mul(y_, g.add(.07, g.add(g.mul(pore, -.075), g.add(g.mul(crumb, -.035), g.mul(break_, .035)))))))
def brimstone(g): # clear as resin: light yellow where it is thin, amber where it is thick, with veils inside
    own(g); v = g.fog(.7, 7, .7, .8); deep = g.sub(1, g.ramp(g.hollow(.9, True), .10, .75)); veil = g.ramp(v, .50, .66); c = g.mix(deep, (.87, .72, .09), (.75, .47, .026)); c = g.mix(g.mul(veil, .55), c, (.88, .80, .30)); e = g.mul(g.edge(.035), .5); c = g.mix(e, c, (.93, .88, .48)); GLASS['S_brimstone'] = g.do('MINIMUM', 1., g.add(.84, g.add(g.mul(veil, .14), g.mul(e, .16)))); return c, g.ramp(v, .3, .7, .13, .25), 0., g.mul(v, .010)
@good('Sulfur')
def f():
    m, y = stuff('sulphur', sulphur, 0), stuff('brimstone', brimstone, .02)
    for s in SIZES: rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.66, .84)), m, int(140 + 75 * s), 14, None, .66, .055, .030, 9 if s > 6 else 2, None, .65, grit=1., notch=4 if s > 6 else 0)
    settle(15.5); big = sorted(parts, key=lambda o: -max(o.dimensions))[:5]
    for o in big: # nests of small crystals, two pyramids foot to foot with their points cut
        F = [(p.center.copy(), p.normal.copy()) for p in o.data.polygons if p.normal.z > -.1]
        for _ in range(3):
            at = random.choice(F)[0]; near = [q for q in F if (q[0] - at).length < .019]
            for c, n in random.sample(near, min(len(near), 14)):
                r = rnd(.55, 1.) if random.random() < .25 else rnd(.20, .48); d = (n + way() * .7).normalized(); P = [((sx * .81, sy, h), r) for sx in (-1, 1) for sy in (-1, 1) for h in (.53, -.53)] + [((sx * .81, sy, h), r * 1.18) for sx in (-1, 1) for sy in (-1, 1) for h in (1.25, -1.25)] + [((0, 0, 1), r * rnd(1.45, 1.9)), ((0, 0, -1), r * 1.5)]; k = cut_body(P, y); k.data.transform(Matrix.Translation(c + d * r * .003) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    seat()

# ---- sand: a shovelful let run out, steep where it slid, thin at its foot
def sand(g): # quartz grains of many tones, a damp patch, fine dust where it lay still
    a, f = g.fog(5, 6, .6), g.fog(.5, 5, .7); one = g.cells(.15, out=1); s = g.grey(one); c = g.mix(a, (.27, .185, .098), (.42, .305, .175)); c = g.mix(g.ramp(s, .62, .98, 0, .5), c, (.62, .52, .37)); c = g.mix(g.ramp(s, .36, .12, 0, .7), c, (.105, .062, .034)); damp = g.ramp(g.fog(6.5, 6, .62, .5, 5.), .55, .66); c = g.mix(g.mul(damp, .6), c, (.135, .088, .048)); c = dusty(g, c, (.16, .11, .065), .20); d = g.cells(.15); return c, g.mix(damp, .93, .72), 0., g.add(g.mul(d, -.055), g.add(g.mul(f, .10), g.mul(a, .10)))
@good('Sand')
def f():
    n, k = 420, 170; m = stuff('sand', sand, 0); V = []; off = Vector((3, 8, 1)); N_ = noise.noise
    for i in range(k + 1):
        t = i / k; q = t ** .85
        for j in range(n):
            a = 2 * pi * j / n; e = Vector((cos(a), sin(a), 0)); R = 13.6 * (1 + .20 * N_(e * 1.1 + off) + .11 * N_(e * 3.4 + off) * t + .06 * N_(e * 9 + off) * t ** 3 + .035 * N_(e * 26 + off) * t ** 4); x, y = R * q * e.x * 1.06, R * q * e.y * .94; u = Vector((x, y, 0)); hill = lambda cx, cy, h, r_: h * (1 - math.sqrt(((x - cx) ** 2 + (y - cy) ** 2) / r_ ** 2 + .010))
            z = max(hill(-1.6, .9, 9.6, 14.6), hill(4.4, -2.6, 6.2, 9.8), 0) ; z = z + .35 * math.exp(-abs(hill(-1.6, .9, 9.6, 14.6) - hill(4.4, -2.6, 6.2, 9.8)) / .5) # two shovelfuls
            bite = max(0, 1 - math.hypot(x + 7.4, y + 6.2) / 4.6); z -= 1.9 * bite ** .7 * min(1, z / 2); run = N_(Vector((cos(a) * 5.5, sin(a) * 5.5, 2))) * max(0, 1 - abs(q - .62) / .38); z += .42 * run; z += (.50 * N_(u * .2 + off) + .30 * N_(u * .6 + off) + .13 * N_(u * 1.7 + off) + .07 * N_(u * 4.5 + off)) * min(1, (1 - q) * 6); foot = min(1, (1 - q) * 9); V.append((x, y, max(z, .10) * foot ** .6 + .05 * abs(N_(u * 5 + off)) * foot - .35 * (i == k)))
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k) for j in range(n)] + [tuple(k * n + j for j in range(n))[::-1]]; w = bmesh.new(); vs = [w.verts.new(Vector(v) * .01) for v in V]; [w.faces.new([vs[i] for i in q]) for q in F]; bmesh.ops.remove_doubles(w, verts=w.verts, dist=1e-6); bmesh.ops.recalc_face_normals(w, faces=w.faces); me = bpy.data.meshes.new('heap'); w.to_mesh(me); w.free(); o = body(me, m); mark(o, off); o['tris'] = 3400
    rim = [V[(k - 1) * n + j] for j in range(n)]; w = bmesh.new() # grains and small clods that ran on
    for _ in range(230):
        p = Vector(random.choice(rim)); d = Vector((p.x, p.y, 0)).normalized(); s = rnd(.06, .17) if random.random() < .8 else rnd(.2, .42); p += d * (random.expovariate(1.1) - .3); bmesh.ops.create_icosphere(w, subdivisions=1, radius=1, matrix=Matrix.Translation(Vector((p.x, p.y, s * .35)) * .01) @ Euler_(rnd(0, 3), rnd(0, 3), 0) @ Matrix.Diagonal((s * .01, s * rnd(.006, .01), s * .0075, 1)))
    me = bpy.data.meshes.new('grains'); w.to_mesh(me); w.free(); o = body(me, m); thin(o, .45); mark(o, off)
    for _ in range(6): # pebbles
        a = rnd(0, 6.28); r = rnd(11, 14.5); s = rnd(.7, 1.6); q = rock((s, s * .8, s * .62), stuff('matrix', matrix_, 0), 90, 6, None, .8, .08, .02); q.data.transform(Matrix.Translation((r * cos(a) * .01, r * sin(a) * .01, s * .0022)))
    seat(30., -.55)

if __name__ == '__main__': run()
