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
def way(): return Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()
def own(g): # the surface follows the lump, not the heap: a point's place in the lump as it was made
    n = g.new('Attribute', attribute_name='own'); g.made['at'] = n.outputs['Vector']; q = g.new('SeparateXYZ'); g.put(q.inputs[0], n.outputs['Vector']); g.made['xyz'] = tuple(q.outputs); return g
def body(me, m, name='lump'):
    me.materials.append(m); u = me.uv_layers.new(name='UVMap'); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); parts.append(o); return o
def mark(o, off): tag(o, 'own', [tuple(v.co * 100 + off) for v in o.data.vertices]); return o
def rock(dims, m, tris=2200, cuts=9, form=None, low=.72, coarse=.05, fine=.02, dent=0., turn=None, crisp=.75, melt=0.):
    """A broken lump. form: planes (normal, distance of 1) it always has; cuts: more of them at random; dent: hollows like shells where a blow took a flake; turn: what moves its points afterwards; melt: made anew from cells of this size in cm, which rounds its corners as rain does"""
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=6, radius=1); me = bpy.data.meshes.new('lump'); b.to_mesh(me); b.free(); n = len(me.vertices); D = np.empty(n * 3); me.vertices.foreach_get('co', D); D = D.reshape(-1, 3)
    P = [(Vector(a).normalized(), k) for a, k in (form or [])] + [(way(), rnd(low, 1.)) for _ in range(cuts)]; r = np.full(n, 1.25)
    for a, k in P: q = D @ np.array(a); r = np.minimum(r, np.where(q > .05, k / np.maximum(q, .05), 9))
    for _ in range(int(dent)): c = np.array(way()); s = rnd(.32, .6); q = np.linalg.norm(D - c, axis=1) / s; r -= np.where(q < 1, .13 * s * (1 - q * q), 0)
    V = D * r[:, None] * np.array(dims) / 2; off = Vector((rnd(0, 400), rnd(0, 400), rnd(0, 400))); size = min(dims); out = []
    for d, p in zip(D, V):
        p, d = Vector(p), Vector(d); q = p / size * 2.2 + off; p += d * size * (coarse * noise.noise(q) + coarse * .5 * noise.noise(q * 2.3) + fine * noise.noise(q * 6.1)); out.append(turn(p, off) if turn else p)
    me.vertices.foreach_set('co', [c * .01 for p in out for c in p]); me.update(); o = body(me, m); melted(o, melt); me = o.data; w = bmesh.new(); w.from_mesh(me); bmesh.ops.remove_doubles(w, verts=w.verts, dist=.0004); w.to_mesh(me); have = sum(len(q.verts) - 2 for q in w.faces); w.free(); thin(o, tris / have); sharp(o, crisp); return mark(o, off)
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
    def one(s, i): e = lambda: rnd(-.16, .16); rock((s * rnd(.95, 1.1), s * rnd(.78, .92), s * rnd(.58, .74)), stuff('coal', coal, .03), int(150 + 85 * s), 5, [((1, e(), e()), .86), ((-1, e(), e()), .9), ((e(), 1, e()), .86), ((e(), -1, e()), .9), ((e() * .4, e() * .4, 1), .84), ((e() * .4, e() * .4, -1), .84)], .86, .035, .015, 4 if s > 6 else 1, ledge, .5)
    heap_(one, SIZES)

# ---- iron: bands of steel-grey haematite and red jasper, ochre on what lay open
def iron(g):
    own(g); x, y, z = g.xyz; wave = g.add(g.mul(z, .62), g.mul(g.sub(g.fog(6, 5, .55), .5), 2.1)); n = g.new('TexNoise', noise_dimensions='1D'); g.put(n.inputs['W'], wave); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 3; band = g.ramp(n.outputs[0], .43, .55)
    a, f = g.fog(3, 7, .65), g.fog(.32, 6, .72); grain = g.cells(.22, out=0); steel = g.mix(a, (.060, .058, .062), (.165, .158, .160)); red = g.mix(g.fog(1.6, 7, .7, off=5.), (.085, .020, .012), (.235, .070, .034)); c = g.mix(band, red, steel); ochre = g.ramp(g.add(g.fog(3.2, 9, .72, .7, 8.), g.mul(g.sub(1, g.ramp(g.hollow(1.5), .25, .9)), .25)), .52, .66); c = g.mix(g.mul(ochre, .85), c, g.mix(f, (.145, .042, .016), (.36, .145, .055))); e = g.mul(g.edge(.10), .5); c = g.mix(e, c, g.mix(band, (.27, .10, .06), (.27, .26, .26)))
    m = g.mul(band, g.sub(1, ochre)); return c, g.mix(m, g.ramp(f, .3, .7, .70, .92), g.ramp(g.add(f, g.mul(grain, .3)), .35, .85, .26, .56)), g.mul(m, .72), g.add(g.mul(f, .085), g.add(g.mul(a, .16), g.mul(band, .06)))
@good('IronOre')
def f():
    def one(s, i): rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.66, .84)), stuff('iron ore', iron, .04), int(150 + 85 * s), 12, None, .74, .07, .03, 3 if s > 6 else 0, None, .6)
    heap_(one, SIZES)

# ---- copper: brown rock with malachite crusts in rings, azurite in spots, brass-yellow ore where it is fresh
def copper(g):
    own(g); a, f = g.fog(3.4, 7, .65), g.fog(.36, 6, .72); c = g.mix(a, (.062, .048, .038), (.27, .215, .165)); c = g.mix(g.mul(g.ramp(g.fog(2.4, 7, .7, .5, 3.), .50, .68), .75), c, (.19, .085, .040)); c = g.mix(g.mul(g.ramp(f, .55, .75), .4), c, (.40, .36, .31))
    lie = g.add(g.fog(4.6, 7, .66, .7, 11.), g.mul(g.sub(1, g.ramp(g.hollow(1.8), .3, .95)), .20)); mal = g.ramp(lie, .525, .575); ring = g.do('SINE', g.mul(g.add(lie, g.mul(f, .012)), 230.)); green = g.mix(g.ramp(ring, -.7, .7), (.012, .105, .062), (.055, .265, .165)); green = g.mix(g.mul(g.ramp(g.fog(.7, 5), .5, .72), .6), green, (.20, .44, .33)); c = g.mix(mal, c, green); az = g.mul(g.ramp(g.fog(1.9, 5, .6, .4, 23.), .60, .635), g.ramp(lie, .47, .52)); c = g.mix(az, c, g.mix(f, (.010, .035, .16), (.035, .11, .34)))
    ore = g.mul(g.ramp(g.fog(1.5, 6, .7, 1.2, 31.), .605, .64), g.sub(1, mal), g.sub(1, az)); c = g.mix(ore, c, g.mix(g.fog(.8, 3, off=3.), (.42, .26, .075), (.36, .15, .10))); c = dusty(g, c, (.055, .042, .032), .5); e = g.mul(g.edge(.10), g.sub(1, ore), .35); c = g.mix(e, c, (.36, .33, .28))
    return c, g.mix(ore, g.mix(g.top(mal, az), g.ramp(f, .3, .7, .74, .93), g.ramp(f, .3, .7, .38, .66)), .32), g.mul(ore, .9), g.add(g.mul(f, .09), g.add(g.mul(a, .16), g.mul(mal, g.add(.06, g.mul(g.cells(.55, warp=.3), -.09)))))
@good('CopperOre')
def f():
    def one(s, i): rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.66, .84)), stuff('copper ore', copper, .04), int(150 + 85 * s), 11, None, .76, .09, .035, 3 if s > 6 else 0, None, .6)
    heap_(one, SIZES)

# ---- ilmenite: heavy, black, with a dull metal shine and pale grit between
def ilmenite(g):
    own(g); a, f = g.fog(2.8, 7, .65), g.fog(.3, 6, .72); face = g.cells(1.25, warp=.35, out=1); s = g.grey(face); c = g.mix(s, (.022, .023, .027), (.085, .088, .100)); grit = g.ramp(g.fog(1.3, 8, .74, .5, 9.), .575, .63); c = g.mix(g.mul(g.ramp(g.fog(4, 5, off=14.), .55, .7), .5), c, (.095, .060, .045)); c = g.mix(g.mul(grit, .85), c, g.mix(f, (.20, .185, .165), (.46, .44, .40))); c = dusty(g, c, (.05, .044, .04), .5); e = g.mul(g.edge(.10), .5); c = g.mix(e, c, (.20, .20, .215))
    return c, g.mix(grit, g.ramp(g.add(s, g.mul(f, .3)), .2, 1.1, .20, .55), .85), g.mix(grit, .80, 0.), g.add(g.mul(f, .035), g.add(g.mul(s, .11), g.add(g.mul(a, .10), g.mul(grit, -.03))))
@good('Titanium')
def f():
    def one(s, i): rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.68, .86)), stuff('ilmenite', ilmenite, .04), int(150 + 85 * s), 16, None, .78, .05, .025, 2 if s > 6 else 0, None, .45)
    heap_(one, SIZES)

# ---- salt: breaks into steps with square corners, milky, some of it red with clay
def salt(g):
    own(g); a, f = g.fog(4.5, 6, .6), g.fog(.3, 5, .65); veil = g.fog(1.6, 8, .7, .6, 7.); c = g.mix(veil, (.42, .40, .385), (.80, .775, .75)); pink = g.ramp(g.fog(6., 6, .66, .5, 15.), .48, .68); c = g.mix(g.mul(pink, .62), c, (.60, .33, .245)); grey_ = g.ramp(g.fog(3.2, 5, .6, off=21.), .58, .74); c = g.mix(g.mul(grey_, .55), c, (.30, .29, .29)); c = g.mix(g.sub(1, g.ramp(g.hollow(1.6), .2, .9)), c, (.44, .33, .27)); e = g.mul(g.edge(.12), .75); c = g.mix(e, c, (.88, .87, .855)); frost = g.ramp(g.fog(1.1, 6, .7, off=4.), .42, .6); return c, g.mix(e, g.mix(frost, .13, .46), .5), 0., g.add(g.mul(f, .018), g.mul(g.mul(frost, g.fog(.12, 3)), .02))
def cube(at, s, m, turn=(0, 0, 0)): k = len(parts); cut_body([((1, 0, 0), s[0]), ((-1, 0, 0), s[0]), ((0, 1, 0), s[1]), ((0, -1, 0), s[1]), ((0, 0, 1), s[2]), ((0, 0, -1), s[2])] + [((sx, sy, sz), sum(s) / math.sqrt(3) * rnd(.86, .98)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1) if random.random() < .5], m); from_ = parts[k]; from mathutils import Euler; from_.data.transform(Matrix.Translation(Vector(at) * .01) @ Euler(turn).to_matrix().to_4x4()); return from_
@good('Salt')
def f():
    m = stuff('salt', salt, .07)
    def step(p, off): # the cleavage: every point goes to the nearest of three sets of planes, unevenly spaced
        q = []
        for i in range(3): c = p[i] + 1.1 * noise.noise(p * .13 + off + Vector((i * 31, 0, 0))); s = 2.7; k = math.floor(c / s); t = c / s - k; t = min(1, max(0, (t - .5) / .22 + .5)); at = lambda n: (n + .32 * noise.noise(Vector((n * 5.3, i * 9., off.y)))) * s; q.append(at(k) * (1 - t) + at(k + 1) * t)
        return Vector(q)
    def one(s, i):
        if s < 4.5: cube((0, 0, 0), (s * rnd(.38, .5), s * rnd(.38, .5), s * rnd(.3, .45)), m)
        else: rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.68, .82)), m, int(200 + 130 * s), 4, [(a, rnd(.78, .9)) for a in ((1, .06, 0), (-1, 0, .08), (0, 1, .05), (.07, -1, 0), (0, .05, 1), (.05, 0, -1))], .86, .015, .008, 0, step, .6, .22)
    heap_(one, (14.5, 13., 12.5, 11.5, 7., 4., 3.4, 2.8, 2.4, 2.2, 1.9, 1.7))

# ---- quartz: crystals grown side by side out of their rock
def quartz(g): # milk at the root, clear at the point, veils and cracks within, fine lines across the sides
    t, r, seed = g.attr('grown'); own(g); x, y, z = g.xyz; veil = g.fog(1.3, 8, .72, 1., 3.); crack = g.mul(g.ramp(g.do('ABSOLUTE', g.sub(g.fog(1.5, 4, .6, 1.6, 9.), .5)), .014, .0), g.ramp(g.fog(2., 2, off=4.), .48, .6)); milky = g.ramp(g.add(g.mul(g.sub(1, t), .85), g.mul(g.sub(veil, .5), 1.3)), .28, .78); c = g.mix(g.fog(2.4, 5, off=8.), (.235, .245, .255), (.40, .41, .415)); c = g.mix(milky, c, g.mix(veil, (.62, .60, .57), (.84, .83, .81))); c = g.mix(g.mul(crack, .7), c, (.85, .86, .87)); c = g.mix(g.mul(g.ramp(t, .30, .0), g.ramp(g.fog(1.6, 6, .7, off=17.), .42, .62), .75), c, (.50, .27, .12)); c = dusty(g, c, (.27, .20, .14), .55, 1.6); e = g.mul(g.edge(.08), .7); c = g.mix(e, c, (.88, .88, .88))
    side = g.ramp(t, .82, .74); line = g.do('SINE', g.add(g.mul(t, r, 26.), g.mul(g.fog(1.5, 2), 9.))); return c, g.add(.07, g.add(g.mul(milky, .10), g.mul(e, .2))), 0., g.add(g.mul(line, side, .006), g.mul(g.ramp(g.fog(.9, 4), .5, .54), .008))
def matrix_(g): own(g); a, f = g.fog(3, 7, .66), g.fog(.32, 6, .72); c = g.mix(a, (.075, .058, .044), (.27, .225, .175)); c = g.mix(g.mul(g.ramp(g.fog(2, 7, .7, .5, 6.), .5, .66), .8), c, (.24, .105, .045)); w = g.ramp(g.fog(2.6, 6, .7, .6, 13.), .58, .66); c = g.mix(g.mul(w, .65), c, (.50, .47, .43)); c = dusty(g, c, (.05, .035, .025), .6); return c, g.mix(w, g.ramp(f, .3, .7, .75, .94), .42), 0., g.add(g.mul(f, .10), g.add(g.mul(a, .20), g.mul(w, .05)))
def crystal_(foot, d, long, r, m):
    a0 = rnd(0, 6.28); P = [((0, 0, -1), 0)]
    for i in range(6): a = a0 + i * pi / 3; P.append(((cos(a), sin(a), .012), r * rnd(.80, 1.12))); up = 1.0 if i % 2 else 1.28; s = math.radians(38.2); P.append(((cos(a) * cos(s), sin(a) * cos(s), sin(s)), long * sin(s) * (rnd(.985, 1.0) if i % 2 else rnd(1.0, 1.05))))
    o = cut_body(P, m); tag(o, 'grown', [(max(0, v.co.z * 100 / long), long, 0) for v in o.data.vertices]); d = Vector(d).normalized(); o.data.transform(Matrix.Translation(Vector(foot) * .01) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()); return o
@good('Quartz')
def f():
    q = stuff('quartz', quartz, .03); base = rock((27, 21, 10), stuff('matrix', matrix_, .05), 2600, 14, None, .82, .12, .04, 3, None, .7); base.data.transform(Matrix.Translation((0, 0, .043))); n = 0; stood = []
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
    own(g); a, f = g.fog(3, 7, .66), g.fog(.32, 6, .72); c = g.mix(a, (.20, .185, .165), (.42, .395, .35)); lie = g.add(g.fog(4.2, 7, .66, .6, 5.), g.mul(g.sub(1, g.ramp(g.hollow(1.8), .3, .95)), .18)); y_ = g.ramp(lie, .455, .52); knob = g.cells(.6, warp=.4); tone = g.mix(g.fog(1.4, 6, .66, off=9.), (.50, .315, .020), (.80, .62, .075)); tone = g.mix(g.mul(g.ramp(knob, .1, .5), .3), tone, (.86, .74, .26)); c = g.mix(y_, c, tone); c = g.mix(g.mul(g.ramp(g.fog(2.2, 5, off=19.), .60, .72), .5), c, (.34, .13, .035)); c = dusty(g, c, (.17, .11, .035), .5); e = g.mul(g.edge(.1), .4); c = g.mix(e, c, g.mix(y_, (.5, .48, .44), (.88, .77, .30))); return c, g.mix(y_, g.ramp(f, .3, .7, .78, .94), g.ramp(f, .3, .7, .36, .62)), 0., g.add(g.mul(f, .07), g.add(g.mul(a, .14), g.mul(y_, g.sub(.14, g.mul(knob, .16)))))
def brimstone(g): own(g); v = g.fog(.9, 7, .7, .8); c = g.mix(v, (.56, .35, .010), (.88, .70, .070)); c = dusty(g, c, (.30, .16, .01), .6, .7); e = g.mul(g.edge(.05), .6); return g.mix(e, c, (.92, .82, .35)), g.ramp(v, .3, .7, .14, .34), 0., g.mul(v, .03)
@good('Sulfur')
def f():
    m, y = stuff('sulphur', sulphur, .04), stuff('brimstone', brimstone, .02)
    def one(s, i):
        o = rock((s * rnd(.95, 1.1), s * rnd(.8, .95), s * rnd(.66, .84)), m, int(140 + 75 * s), 10, None, .76, .10, .04, 4 if s > 6 else 0, None, .65)
        if s < 7: return
        F = [(p.center.copy(), p.normal.copy()) for p in o.data.polygons if p.normal.z > -.3]; grown_ = []
        for _ in range(3): # nests of small crystals, two pyramids foot to foot with their points cut
            at = random.choice(F)[0]; near = [q for q in F if (q[0] - at).length < s * .0019]
            for c, n in random.sample(near, min(len(near), 13)):
                r = rnd(.35, .85); d = (n + way() * .7).normalized(); P = [((sx * .81, sy, .53), r) for sx in (-1, 1) for sy in (-1, 1)] + [((sx * .81, sy, -.53), r) for sx in (-1, 1) for sy in (-1, 1)] + [((0, 0, 1), r * rnd(1.1, 1.6)), ((0, 0, -1), r * 1.5)]; k = cut_body(P, y); k.data.transform(Matrix.Translation(c + d * r * .003) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()); parts.remove(k); grown_.append(k)
        bpy.ops.object.select_all(action='DESELECT'); [k.select_set(True) for k in (o, *grown_)]; bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
    heap_(one, SIZES)

# ---- sand: a shovelful let run out, steep where it slid, thin at its foot
def sand(g): # quartz grains of many tones, a damp patch, fine dust where it lay still
    a, f = g.fog(5, 6, .6), g.fog(.5, 5, .7); one = g.cells(.15, out=1); s = g.grey(one); c = g.mix(a, (.27, .185, .098), (.42, .305, .175)); c = g.mix(g.ramp(s, .62, .98, 0, .5), c, (.62, .52, .37)); c = g.mix(g.ramp(s, .36, .12, 0, .7), c, (.105, .062, .034)); damp = g.ramp(g.fog(6.5, 6, .62, .5, 5.), .55, .66); c = g.mix(g.mul(damp, .6), c, (.135, .088, .048)); c = dusty(g, c, (.16, .11, .065), .5); d = g.cells(.15); return c, g.mix(damp, .93, .72), 0., g.add(g.mul(d, -.055), g.add(g.mul(f, .10), g.mul(a, .10)))
@good('Sand')
def f():
    n, k = 88, 34; m = stuff('sand', sand, 0); V = []; off = Vector((3, 8, 1)); H = 9.6
    for i in range(k + 1):
        t = i / k; q = t ** .9
        for j in range(n):
            a = 2 * pi * j / n; e = Vector((cos(a), sin(a), 0)); R = 15.2 * (1 + .10 * noise.noise(e * 1.3 + off) + .035 * noise.noise(e * 5 + off) * t); x, y = R * q * e.x + 1.2 * (1 - q), R * q * e.y - .6 * (1 - q); u = Vector((x, y, 0))
            z = H * (math.sqrt((1 - q) ** 2 + .012) - .11) / .90; z += H * .10 * math.exp(-((q - .93) / .10) ** 2) * max(0, noise.noise(e * 3.1 + off)) * (1 - q) * 8   # tongues that slid to the foot
            z += (.75 * noise.noise(u * .17 + off) + .32 * noise.noise(u * .55 + off) + .12 * noise.noise(u * 1.6 + off)) * min(1, (1 - q) * 5); V.append((x, y, max(z, 0) - .55 * (i == k)))
    F = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(k) for j in range(n)]; w = bmesh.new(); vs = [w.verts.new(Vector(v) * .01) for v in V]; [w.faces.new([vs[i] for i in q]) for q in F]; bmesh.ops.remove_doubles(w, verts=w.verts, dist=.0004); bmesh.ops.recalc_face_normals(w, faces=w.faces); me = bpy.data.meshes.new('heap'); w.to_mesh(me); w.free(); o = body(me, m); thin(o, 3000 / 5900); mark(o, off)
    for _ in range(9): # pebbles and crumbs that rolled off it
        a = rnd(0, 6.28); r = rnd(12.5, 16.); s = rnd(.7, 1.7); q = rock((s, s * .8, s * .62), m if random.random() < .5 else stuff('matrix', matrix_, .05), 90, 6, None, .8, .08, .02); q.data.transform(Matrix.Translation((r * cos(a) * .01, r * sin(a) * .01, s * .0022)))
    seat(30., -.55)

if __name__ == '__main__': run()
