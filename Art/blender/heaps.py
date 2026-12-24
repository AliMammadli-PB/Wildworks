"""Heaps of loose goods for the tub that rides on a belt (GX_BeltTray, container.py): the lumps of each item's own model, made light, let fall into the tub and left as they lie.
  blender -b -P Art/blender/heaps.py [-- names]      after container.py and ores.py; writes Art/genesis/found/GX_Heap<Item>.glb.
X along the tub; 0 is the tub's floor (1.6 over the tub's own origin), so a heap goes to z 1.6 at scale 1. Each has its item's surface at 512 pixels, and under 2,000 triangles, or 3,100 where its faces are broken."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from power import *
import bmesh
import numpy as np
from mathutils import noise
from island import cloud, big as big_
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
ROUGH = dict(   # what looked like cut gems or bricks: how far its faces are broken up, how wide the breaks are; its colour (a mean to go to, how far), its roughness, its metal; how many crumbs lie between
    Sulfur=(.15, .30, (.80, .67, .20), .97, .92, 0., 46), Salt=(.13, .26, (.60, .575, .545), .45, .86, 0., 46), Clay=(.07, .75, (.30, .155, .092), .30, .90, 0., 30), Titanium=(.15, .28, (.135, .083, .046), .93, .88, 0., 40))
def kneaded(o, much, wide, seed): # wet earth that was pressed and let go: no edge left, dents as wide as a hand
    while tris(o) < 700: b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.triangulate(b, faces=b.faces); bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=1, use_grid_fill=True); b.to_mesh(o.data); b.free()
    m = o.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = 11; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='s')
    size = big(o); off = Vector((seed * 7.3, seed * 3.1, 0)); N_ = [v.normal.copy() for v in o.data.vertices]
    for v, n in zip(o.data.vertices, N_): v.co += n * noise.noise(v.co * 100 / (size * wide) * 1.6 + off) * size * much * .02
    o.data.update()
def broken(o, much, wide, seed): # faces that chipped and crumbled instead of parting clean
    while tris(o) < 500: b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.triangulate(b, faces=b.faces); bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=1, use_grid_fill=True); b.to_mesh(o.data); b.free()
    size = big(o); off = Vector((seed * 7.3, seed * 3.1, 0)); N_ = [v.normal.copy() for v in o.data.vertices]
    for v, n in zip(o.data.vertices, N_):
        q = v.co * 100 / (size * wide) + off; d = .75 * noise.noise(q) - .9 * abs(noise.noise(q * 1.9 + Vector((5, 0, 0)))) + .16 * noise.noise(q * 3.7) + .18; v.co += n * d * size * much * .01
    o.data.update()
def seek(n): return n.image if n.type == 'TEX_IMAGE' else next((i for i in (seek(l.from_node) for q in n.inputs for l in q.links) if i), None)
def lines(w, seed, wide, fine=1.3): # thin winding lines, 0 to 1
    f = big_(cloud(256, fine, seed=seed), w)[:w, :w]; gy, gx = np.gradient(f); return np.clip(1 - np.abs(f - .5) / (np.hypot(gx, gy) + 1e-5) / wide, 0, 1)
def pressed(mats_): # clay: its own colour a little uneven, smooth, with a few drying cracks and faint strokes of the hand
    for m in mats_:
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); im = seek(b.inputs['Base Color'].links[0].from_node); w, h = im.size; a = np.empty(w * h * 4, 'f'); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
        crack = lines(w, 51, 1.5, 2.3) * np.clip((big_(cloud(256, 1.9, seed=52), w)[:h] - .5) * 7, 0, 1); f = big_(cloud(256, 1.4, seed=53), w)[:h]; g = cloud(w, .7, seed=54)[:h]; t = np.array(ROUGH['Clay'][2], 'f') ** (1 / 2.2)
        c = a[..., :3] * .45 + t * .55; c = c * (.86 + .22 * f + .07 * g)[..., None]; a[..., :3] = np.clip(c * (1 - .55 * crack)[..., None], 0, 1); im.pixels.foreach_set(a.ravel()); im.pack()
        nm = next((seek(l.from_node) for l in b.inputs['Normal'].links), None)
        if nm: w, h = nm.size; q = big_(cloud(256, 1.5, seed=55), w)[:h] * 6 + .10 * g - 1.1 * crack; gy, gx = np.gradient(q); a = np.ones((h, w, 4), 'f'); a[..., 0] = np.clip(.5 - gx * .5, .1, .9); a[..., 1] = np.clip(.5 - gy * .5, .1, .9); nm.pixels.foreach_set(a.ravel()); nm.pack()
        [m.node_tree.links.remove(l) for k in ('Roughness', 'Metallic') for l in list(b.inputs[k].links)]; b.inputs['Roughness'].default_value = ROUGH['Clay'][4]; b.inputs['Metallic'].default_value = 0
def steel(m, b, im): # titanium: patches and veins of dark metal in brown rock, as in the bed it is dug from
    w, h = im.size; a = np.empty(w * h * 4, 'f'); im.pixels.foreach_get(a); a = a.reshape(h, w, 4); f = big_(cloud(256, 1.15, seed=71), w)[:h] + .22 * (cloud(w, .8, seed=72)[:h] - .5); k = np.clip(np.clip((f - .57) * 16, 0, 1) + .9 * lines(w, 73, 5.) * np.clip((big_(cloud(256, 1.3, seed=74), w)[:h] - .42) * 8, 0, 1), 0, 1); g = cloud(w, .5, seed=75)[:h]
    dark = np.array([.050, .054, .062], 'f') ** (1 / 2.2) * (.8 + .4 * g)[..., None]; a[..., :3] = a[..., :3] * (1 - k[..., None]) + dark * k[..., None]; im.pixels.foreach_set(a.ravel()); im.pack()
    o = bpy.data.images.new('GX_HeapTitanium_ORM', w, h); o.colorspace_settings.name = 'Non-Color'; p = np.ones((h, w, 4), 'f'); p[..., 1] = .88 * (1 - k) + (.36 + .16 * g) * k; p[..., 2] = .85 * k; o.pixels.foreach_set(p.ravel()); o.pack()
    T = m.node_tree; t = T.nodes.new('ShaderNodeTexImage'); t.image = o; q = T.nodes.new('ShaderNodeSeparateColor'); T.links.new(t.outputs[0], q.inputs[0]); T.links.new(q.outputs[1], b.inputs['Roughness']); T.links.new(q.outputs[2], b.inputs['Metallic'])
def regrade(mats_, item): # the same pictures, matter and more broken in tone, with dust of its own kind on them
    much, wide, tone, far, rough, metal, _ = ROUGH[item]
    if item == 'Clay': return pressed(mats_)
    for m in mats_:
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); im = next(seek(l.from_node) for l in b.inputs['Base Color'].links)
        w, h = im.size; a = np.empty(w * h * 4, 'f'); im.pixels.foreach_get(a); a = a.reshape(h, w, 4); c = a[..., :3]; lum = c.mean(-1, keepdims=True); t = np.array(tone, 'f') ** (1 / 2.2); f = big_(cloud(256, 1.3, seed=len(item)), w)[:h][..., None]; g = big_(cloud(256, .5, seed=len(item) + 9), w)[:h][..., None]
        c = c * (1 - far) + t * (.55 + .45 * lum / max(1e-3, lum.mean())) * far; k_ = cloud(w, .55, seed=len(item) + 30)[:h][..., None]; spots = np.clip((cloud(w, .9, seed=len(item) + 31)[:h][..., None] - .70) * 7, 0, 1); c = c * (.62 + .40 * f + .16 * g + .36 * k_); c = c * (1 - .42 * spots) + np.array([.30, .25, .20], 'f') * (1 if item != 'Titanium' else .5) * .42 * spots; dust = np.clip((f * .6 + g * .5 - .58) * 3, 0, .55); a[..., :3] = np.clip(c * (1 - dust) + (t * 1.18) * dust, 0, 1); im.pixels.foreach_set(a.ravel()); im.pack()
        nm = next((seek(l.from_node) for l in b.inputs['Normal'].links), None)
        if nm: # grain and pits, pressed into the picture of its relief
            w, h = nm.size; a = np.empty(w * h * 4, 'f'); nm.pixels.foreach_get(a); a = a.reshape(h, w, 4); q = cloud(w, .75, seed=len(item) + 40)[:h] + .5 * cloud(w, .3, seed=len(item) + 41)[:h]; gy, gx = np.gradient(q); a[..., 0] = np.clip(a[..., 0] - gx * 1.5, .06, .94); a[..., 1] = np.clip(a[..., 1] - gy * 1.5, .06, .94); nm.pixels.foreach_set(a.ravel()); nm.pack()
        for k, v_ in (('Roughness', rough), ('Metallic', metal)): [m.node_tree.links.remove(l) for l in list(b.inputs[k].links)]; b.inputs[k].default_value = v_
        for k in ('Transmission Weight', 'Subsurface Weight', 'Coat Weight'):
            if k in b.inputs: [m.node_tree.links.remove(l) for l in list(b.inputs[k].links)]; b.inputs[k].default_value = 0
        if item == 'Titanium': steel(m, b, im)
def crumbs(L, n): # small pieces and grit on the floor of the tub and in the gaps
    for i in range(n):
        a = L[i % len(L)]; q = a.copy(); q.data = a.data.copy(); sc.collection.objects.link(q); k = rnd(1.6, 4.2) / big(q); q.data.transform(Matrix.Translation((rnd(-17, 17) * .01, rnd(-15, 15) * .01, rnd(.4, 6.5) * .01)) @ Matrix.Rotation(rnd(0, 6), 4, 'Z') @ Matrix.Rotation(rnd(0, 6), 4, 'X') @ Matrix.Diagonal((k, k, k, 1))); lighter(q, 12); within(q); parts.append(q)
def heap(item, count, size, each): # count lumps, the largest size cm across, of so many triangles
    o = bring('Salt' if item == 'Sulfur' else item)
    if item == 'Sulfur': # its own lumps carry too coarse a picture for this; those of the salt break as it does
        for m in o.data.materials:
            m.name = m.name.replace('Salt', 'Sulfur')
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image: n.image.name = n.image.name.replace('Salt', 'Sulfur').replace('salt', 'sulfur')
    L = [q for q in alone(o) if big(q) > 2]; bpy.data.objects.remove(o); L = [middle(q) for q in L]; L = L[:max(4, int(len(L) * .75))]; lumps = []; R_ = ROUGH.get(item); R_ and regrade({m for q in L for m in q.data.materials}, item)
    for i in range(count):
        a = L[i % len(L)]; q = a.copy(); q.data = a.data.copy(); sc.collection.objects.link(q); k = size * (1 - .42 * i / count) * rnd(.9, 1.1) / big(q); q.data.transform(Matrix.Diagonal((k, k, k, 1))); R_ and (kneaded if item == 'Clay' else broken)(q, R_[0], R_[1], i + 1); lighter(q, each); q.data.polygons.foreach_set('use_smooth', [True] * len(q.data.polygons)); item == 'Clay' or sharp(q, .95 if R_ else .5); lumps.append(q)
    R_ and crumbs(L, R_[6]); [bpy.data.objects.remove(q) for q in L]; fall(lumps); parts.extend(lumps)

for item, a in dict(IronOre=(28, 13.5, 70), CopperOre=(28, 13.5, 70), Stone=(25, 14.5, 78), Coal=(28, 13.5, 70), Titanium=(27, 13.5, 92), Sulfur=(24, 13.5, 104), Salt=(23, 13.5, 104), Clay=(14, 15.5, 165)).items():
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
