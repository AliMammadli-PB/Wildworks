"""Heaps of loose goods for the tub that rides on a belt (GX_BeltTray, container.py): the lumps of each item's own model, made light, let fall into the tub and left as they lie.
  blender -b -P Art/blender/heaps.py [-- names]      after container.py and ores.py; writes Art/genesis/found/GX_Heap<Item>.glb.
X along the tub; 0 is the tub's floor (1.6 over the tub's own origin), so a heap goes to z 1.6 at scale 1. Each has its item's surface at 512 pixels, and under 2,000 triangles."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from power import *
import bmesh
pieces.clear()
FLOOR, S = 1.6, 20.   # S: the reckoning of the fall likes metres
def inner(z): t = min(1, max(0, z / 12.8)); return 17.8 + 2.2 * t, 15.8 + 2.2 * t   # half of the room inside at height z over the floor

def bring(item): # the item's model in centimetres' scale of the scene, its pictures made small
    old, pics = set(bpy.data.objects), set(bpy.data.images); bpy.ops.import_scene.gltf(filepath=str(OUT / f'GX_{item}.glb')); new = [o for o in bpy.data.objects if o not in old]
    for im in set(bpy.data.images) - pics:
        if im.size[0]: im.scale(512, 512); im.pack()
    o = next(o for o in new if o.type == 'MESH'); m = o.matrix_world.copy(); o.parent = None; o.data.transform(m); o.matrix_world = Matrix(); [bpy.data.objects.remove(q) for q in new if q is not o]
    for s in o.material_slots: s.material.name = s.material.name.split('.')[0].replace('GX_', 'GX_Heap')
    return o
def alone(o): # each lump by itself, the largest first
    seen, out = {}, []; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); b.verts.index_update(); group = [-1] * len(b.verts); n = 0
    for v in b.verts:
        if group[v.index] >= 0: continue
        stack = [v]; group[v.index] = n
        while stack:
            for e in stack.pop().link_edges:
                for w in e.verts:
                    if group[w.index] < 0: group[w.index] = n; stack.append(w)
        n += 1
    for k in range(n):
        c = b.copy(); c.verts.ensure_lookup_table(); bmesh.ops.delete(c, geom=[v for v in c.verts if group[v.index] != k], context='VERTS'); me = bpy.data.meshes.new('lump'); c.to_mesh(me); c.free(); [me.materials.append(m) for m in o.data.materials]; q = bpy.data.objects.new('lump', me); sc.collection.objects.link(q); out.append(q)
    b.free(); return sorted(out, key=lambda q: -big(q))
def big(o): V = [v.co for v in o.data.vertices]; return max(max(v[i] for v in V) - min(v[i] for v in V) for i in range(3)) * 100
def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
def lighter(o, n):
    if tris(o) <= n: return o
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = n / tris(o); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d'); return o
def middle(o): V = [v.co for v in o.data.vertices]; c = sum(V, Vector()) / len(V); o.data.transform(Matrix.Translation(-c)); return o
def within(o): # nothing comes through the walls, whose corners are cut
    for v in o.data.vertices:
        x, y, z = v.co * 100; X, Y = inner(z); x, y, z = min(X, max(-X, x)), min(Y, max(-Y, y)), max(.05, z); over = abs(x) + abs(y) - (X + Y - 2.8)
        if over > 0: x -= math.copysign(over / 2, x); y -= math.copysign(over / 2, y)
        v.co = (x * .01, y * .01, z * .01)
def fall(lumps): # one after another into the tub
    me = bpy.data.meshes.new('tub'); X, Y = 17.8, 15.8; k = S * .01; T = [(sx * (X + e), sy * (Y + e), z) for z, e in ((0, 0), (12.8, 2.2), (60, 2.2)) for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]; me.from_pydata([[c * k for c in v] for v in T], [], [(0, 3, 2, 1)] + [(r * 4 + i, r * 4 + (i + 1) % 4, r * 4 + 4 + (i + 1) % 4, r * 4 + 4 + i) for r in (0, 1) for i in range(4)]); tub = bpy.data.objects.new('tub', me); sc.collection.objects.link(tub)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -.5)); ground = bpy.context.object; ground.scale = (40, 40, 1)
    if not sc.rigidbody_world: bpy.ops.rigidbody.world_add()
    def body(o, kind, shape_): bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.rigidbody.object_add(type=kind); q = o.rigid_body; q.collision_shape = shape_; q.friction = .8; q.restitution = 0; q.linear_damping = .2; q.angular_damping = .4; q.use_margin = True; q.collision_margin = .004
    body(ground, 'PASSIVE', 'BOX'); body(tub, 'PASSIVE', 'MESH')
    for i, o in enumerate(lumps):
        o.data.transform(Matrix.Diagonal((S,) * 3).to_4x4()); a = i * 2.4; far = .55 if i % 3 else .15; o.location = (cos(a) * far * X * k, sin(a) * far * Y * k, (6 + i * 4.2) * k); o.rotation_euler = (rnd(0, 6), rnd(0, 6), rnd(0, 6)); body(o, 'ACTIVE', 'CONVEX_HULL')
    N = 420; w = sc.rigidbody_world; w.point_cache.frame_start, w.point_cache.frame_end = 1, N; w.substeps_per_frame = 12; sc.frame_start, sc.frame_end = 1, N
    for t in range(1, N + 1): sc.frame_set(t)
    d = bpy.context.evaluated_depsgraph_get(); got = {o: o.evaluated_get(d).matrix_world.copy() for o in lumps}
    for o in [*lumps, ground, tub]: bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.rigidbody.object_remove()
    for o in lumps: o.matrix_world = Matrix(); o.data.transform(Matrix.Diagonal((1 / S,) * 3).to_4x4() @ got[o])
    [bpy.data.objects.remove(o) for o in (ground, tub)]; sc.frame_set(1); [within(o) for o in lumps]; out = [o for o in lumps if max(v.co.z for v in o.data.vertices) > .27 or max(abs(v.co.x) for v in o.data.vertices) > .24]
    if out: print('WW fell out or stands high:', len(out))
def heap(item, count, size, each): # count lumps, the largest size cm across, of so many triangles
    o = bring(item); L = [q for q in alone(o) if big(q) > 2]; bpy.data.objects.remove(o); L = [middle(q) for q in L]; L = L[:max(4, int(len(L) * .75))]; lumps = []
    for i in range(count):
        a = L[i % len(L)]; q = a.copy(); q.data = a.data.copy(); sc.collection.objects.link(q); k = size * (1 - .42 * i / count) * rnd(.9, 1.1) / big(q); q.data.transform(Matrix.Diagonal((k, k, k, 1))); lighter(q, each); q.data.polygons.foreach_set('use_smooth', [True] * len(q.data.polygons)); sharp(q, .5); lumps.append(q)
    [bpy.data.objects.remove(q) for q in L]; fall(lumps); parts.extend(lumps)

for item, a in dict(IronOre=(21, 13.5, 92), CopperOre=(21, 13.5, 92), Stone=(19, 14.5, 100), Coal=(21, 13.5, 92), Titanium=(21, 13.5, 92), Sulfur=(21, 13.5, 92), Salt=(21, 13.5, 92), Clay=(15, 15.5, 130)).items():
    pieces['Heap' + item] = lambda item=item, a=a: heap(item, *a)
@piece('HeapQuartz')
def f(): # the crystals stand on their rock, so whole clusters stand here: the rock made light, only the larger crystals
    o = bring('Quartz'); L = alone(o); bpy.data.objects.remove(o); rock, C = L[0], [q for q in L[1:] if tris(q) > 8]; vol = lambda q: math.prod(q.dimensions); C.sort(key=vol, reverse=True); keep_ = C[:6]; [bpy.data.objects.remove(q) for q in L[1:] if q not in keep_]; lighter(rock, 80); plain = rock.copy(); plain.data = rock.data.copy(); sc.collection.objects.link(plain); lighter(plain, 44); middle(plain); sharp(rock, .5); sharp(plain, .5); bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in [rock] + keep_]; bpy.context.view_layer.objects.active = rock; bpy.ops.object.join(); middle(rock); k0 = 1 / big(rock); print('WW cluster', tris(rock), 'rock', tris(plain))
    for i, (x, y, z, k, a) in enumerate(((-8.5, 7, 6.5, 19, .4), (8.5, 7.5, 6.5, 17.5, 2.1), (-7.5, -7.5, 6, 17, 3.9), (9, -7, 6.5, 18.5, 5.2), (0, 0, 9, 17, 1.2))): # set by hand, for the crystals must look up
        q = rock.copy(); q.data = rock.data.copy(); sc.collection.objects.link(q); q.data.transform(Matrix.Translation((x * .01, y * .01, z * .01)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(rnd(.05, .3), 4, 'X') @ Matrix.Diagonal((k * k0,) * 3 + (1,))); within(q); parts.append(q)
    k1 = 1 / big(plain)
    for x, y, z, k in ((0, 12, 3, 9), (0, -12, 3, 10), (-14, 0, 3, 9), (14, 0, 3, 9), (15, 12, 3, 7), (-15, -12, 3, 7)): q = plain.copy(); q.data = plain.data.copy(); sc.collection.objects.link(q); q.data.transform(Matrix.Translation((x * .01, y * .01, z * .01)) @ Matrix.Rotation(rnd(0, 6), 4, 'Z') @ Matrix.Rotation(rnd(0, 6), 4, 'X') @ Matrix.Diagonal((k * k1,) * 3 + (1,))); within(q); parts.append(q)
    [bpy.data.objects.remove(q) for q in (rock, plain)]
@piece('HeapSand')
def f(): # one mound, wide enough to lean on all four walls
    o = bring('Sand'); L = alone(o); bpy.data.objects.remove(o); m = L[0]; pebbles = L[1:]; V = [v.co for v in m.data.vertices]; lo, hi = ([g(v[i] for v in V) * 100 for i in range(3)] for g in (min, max)); mid = [(a + b) / 2 for a, b in zip(lo, hi)]; kx, ky, kz = 47 / (hi[0] - lo[0]), 43 / (hi[1] - lo[1]), 12.5 / (hi[2] - lo[2])
    for o in [m] + pebbles[:14]:
        c = sum((v.co for v in o.data.vertices), Vector()) / len(o.data.vertices) * 100 if o is not m else None
        for v in o.data.vertices:
            p = v.co * 100; q = c or p; x, y, z = (q.x - mid[0]) * kx, (q.y - mid[1]) * ky, 4.5 + (q.z - lo[2]) * kz
            if c: x, y, z = x + p.x - c.x, y + p.y - c.y, z + p.z - c.z - .3
            X, Y = inner(z); v.co = (min(X, max(-X, x)) * .01, min(Y, max(-Y, y)) * .01, z * .01)
    [bpy.data.objects.remove(q) for q in pebbles[14:]]; lighter(m, 1500); m.data.polygons.foreach_set('use_smooth', [True] * len(m.data.polygons)); [lighter(q, 24) for q in pebbles[:14]]; parts.extend([m] + pebbles[:14])

if __name__ == '__main__': run(('Heap',))
