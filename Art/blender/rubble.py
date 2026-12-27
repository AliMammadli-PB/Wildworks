"""The rocks a pickaxe can break, cut into the pieces they break into. The outcrop itself (Art/genesis/found/GX_Outcrop<Item>.glb) stays as it is: put
together again the pieces are that same rock, with its own skin outside and a fresh break inside.
  python Art/blender/rubble.py [names]      needs bpy, numpy, scipy, Pillow. Writes
    Art/genesis/rubble/GX_Rubble<Item>.glb   one mesh per piece, GX_Rubble<Item>_00.., all in the rock's own space; its own skins in the slots they had, and in the last slot the break
    Art/genesis/rubble/T_Break<Item>_*.jpg   the break: colour, normal (OpenGL), and occlusion, roughness, metal in one. They tile.
    Source/Wildworks/WWRubble.inl            which piece lies against which, and which stand on the ground (WWResourceNode.cpp: Break)
Tools/rubble_import.py brings them into the game."""
import json, sys
import bpy, bmesh
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]
import os
SRC, OUT = Path(os.environ.get('WW_FOUND', ROOT / 'Art/genesis/found')), ROOT / 'Art/genesis/rubble'
TILE = .8   # metres of the unscaled rock one picture of the break covers
#          pieces, how far the faces wander (m) in broad waves and in small ones | host, second tone, ore, how much ore, metal, rough of host and ore
KINDS = dict(
    CopperOre=dict(n=17, wave=.075, chip=.016, host=(.235, .205, .170), tone=(.130, .112, .098), ore=(.66, .33, .115), much=.26, vein=(.040, .235, .150), veins=.80, metal=.85, rough=(.86, .38), made='blocks'),
    IronOre=dict(n=17, wave=.065, chip=.015, host=(.155, .058, .036), tone=(.075, .036, .030), ore=(.150, .145, .155), much=.24, vein=(.125, .120, .130), veins=.75, metal=.80, rough=(.88, .36), made='blocks'),
    Stone=dict(n=14, wave=.055, chip=.014, host=(.200, .192, .178), tone=(.120, .115, .108), ore=(.36, .35, .32), much=.12, vein=(.30, .29, .265), veins=.3, metal=0., rough=(.88, .75)),   # and what any other boulder breaks into
    Clay=dict(n=26, wave=.13, chip=.004, host=(.235, .088, .043), tone=(.165, .058, .030), ore=(.29, .125, .066), much=.10, vein=(.14, .050, .027), veins=.25, metal=0., rough=(.52, .60), soft=True, made='bed'),
    Sand=dict(n=24, wave=.13, chip=.003, host=(.35, .245, .135), tone=(.27, .185, .100), ore=(.42, .31, .18), much=.12, vein=(.23, .155, .085), veins=.3, metal=0., rough=(.95, .95), soft=True),
    Salt=dict(n=24, wave=.05, chip=.012, host=(.80, .78, .75), tone=(.62, .56, .52), ore=(.92, .91, .90), much=.30, vein=(.70, .52, .45), veins=.35, metal=0., rough=(.55, .18), made='bed'),
    Sulfur=dict(n=20, wave=.06, chip=.014, host=(.215, .195, .165), tone=(.140, .125, .105), ore=(.80, .60, .05), much=.34, vein=(.72, .50, .035), veins=.75, metal=0., rough=(.88, .55)))

# ---- the break as pictures that tile
def noise(n, beta, seed, low=1):   # clouds that go on at the edge of the picture
    r = np.random.default_rng(seed); f = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)); f[f < low] = 1e9
    a = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * f ** -beta).real; return (a - a.mean()) / a.std()
def cells(n, count, seed, warp):   # facets: how far from the edge of its own a point lies, and a number and a lean for each
    r = np.random.default_rng(seed); p = r.random((count, 2)); t = cKDTree(p, boxsize=1.); y, x = np.mgrid[:n, :n] / n
    q = np.stack([(x + warp[0]) % 1, (y + warp[1]) % 1], -1).reshape(-1, 2) % 1; d, i = t.query(q, k=2, workers=-1)
    to = (q - p[i[:, 0]] + .5) % 1 - .5; lean = r.normal(size=(count, 2)); h = (to * lean[i[:, 0]]).sum(1) * count ** .5
    return (d[:, 1] - d[:, 0]).reshape(n, n) * count ** .5, r.random(count)[i[:, 0]].reshape(n, n), h.reshape(n, n)
def smooth(x, a, b): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def pictures(name, o, n=1024):
    s = 40 + 11 * list(KINDS).index(name); soft = o.get('soft'); mix = lambda a, b, t: a * (1 - t[..., None]) + b * t[..., None]; rgb = lambda c: np.array(c)
    broad, mid, fine, dust = noise(n, 1.9, s), noise(n, 1.35, s + 1, 3), noise(n, .8, s + 2, 14), noise(n, .15, s + 3, 40)
    warp = (.018 * mid, .018 * noise(n, 1.35, s + 4, 3)); e1, k1, h1 = cells(n, 46, s + 5, warp); e2, k2, h2 = cells(n, 420, s + 6, warp)
    if soft: high = .55 * broad + .35 * mid + .10 * fine + .03 * dust
    else: high = .50 * h1 + .34 * h2 + .40 * broad + .28 * mid + .16 * fine - .35 * (1 - smooth(e2, 0, .16)) * smooth(mid, -.3, 1.2)
    col = mix(rgb(o['host']), rgb(o['tone']), smooth(.6 * broad + .6 * mid + (k2 - .5) * (.3 if soft else 1.1), -.5, 1.3))
    # the ore: veins that run on through the rock and swell, and grains strewn beside them
    line = np.abs(noise(n, 1.75, s + 7, 1) + .12 * mid); swell = smooth(noise(n, 1.7, s + 8, 2), -.6, 1.3)
    vein = (1 - smooth(line, .02 + .13 * swell, .07 + .22 * swell)) * o['veins'] * smooth(fine + 1.6, 0, 1.6)
    near = np.exp(-line * 2.2); grain = smooth(noise(n, .95, s + 9, 9) + .9 * near - .5 * (k2 < .4), 2.05 - 2.6 * o['much'], 2.35 - 2.6 * o['much'])
    col = mix(col, rgb(o['vein']) * (1 + .22 * fine)[..., None], np.clip(vein, 0, 1)); col = mix(col, rgb(o['ore']), grain)
    col = np.clip(col * (1 + .10 * dust + .09 * fine + .10 * (k2 - .5) * (0 if soft else 1))[..., None], .004, .95)
    k = 7. if soft else 11.; gx, gy = ((np.roll(high, -1, a) - np.roll(high, 1, a)) * k for a in (1, 0)); nrm = np.stack([-gx, gy, np.ones_like(gx)], -1); nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    ao = np.clip(1 + .22 * np.minimum(high - .4 * broad, 0), .55, 1); rough = np.clip(o['rough'][0] * (1 - grain) + o['rough'][1] * grain + .05 * fine, .08, 1); metal = np.clip(grain * o['metal'], 0, 1)
    save = lambda a, k: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(OUT / f'T_Break{name}_{k}.jpg', quality=92)
    save(np.where(col < .0031308, col * 12.92, 1.055 * col ** (1 / 2.4) - .055), 'Color'); save(nrm * .5 + .5, 'Normal'); save(np.stack([ao, rough, metal], -1), 'ORM')

# ---- the cutting
def fog(seed):   # a slow, even wander of space: neighbours are cut by the same crooked face and fit without a gap
    r = np.random.default_rng(seed); K, A, P = [], [], []
    for size, amp in ((.95, 1.), (.48, .5), (.24, .27)):
        for _ in range(7): v = r.normal(size=3); K.append(v / np.linalg.norm(v) * 2 * np.pi / size); A.append(r.normal(size=3) * amp / 3.2); P.append(r.uniform(0, 6.28))
    K, A, P = np.array(K), np.array(A), np.array(P); return lambda q: np.sin(q @ K.T + P) @ A
def fine(seed):
    r = np.random.default_rng(seed); K, A, P = [], [], []
    for size, amp in ((.14, 1.), (.085, .7), (.05, .45)):
        for _ in range(8): v = r.normal(size=3); K.append(v / np.linalg.norm(v) * 2 * np.pi / size); A.append(r.normal(size=3) * amp / 3.2); P.append(r.uniform(0, 6.28))
    K, A, P = np.array(K), np.array(A), np.array(P); return lambda q: np.abs(np.sin(q @ K.T + P)) @ A

def solid(name, how):   # an outcrop put together from blocks, or from sheets on the ground, is no closed body: one is cast round it, and each of its faces takes the skin that lies nearest
    ob = next(o for o in bpy.data.objects if o.type == 'MESH'); ob.parent = None; bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    b = bmesh.new(); b.from_mesh(ob.data); bmesh.ops.triangulate(b, faces=b.faces); uv = b.loops.layers.uv[0]; F = [(tuple(l.vert.co.copy() for l in f.loops), tuple(l[uv].uv.copy() for l in f.loops), f.material_index) for f in b.faces if f.calc_area() > 1e-9]
    skin = BVHTree.FromPolygons([v for t, _, _ in F for v in t], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(F))]); lo, hi = (Vector([q(v.co[k] for v in b.verts) for k in range(3)]) for q in (min, max)); c = bmesh.new()
    if how == 'bed':   # seen from above, and down into the ground
        s, floor = .03, max(lo.z, -.27) - .12; nx, ny = (int((hi[k] - lo[k]) / s) for k in (0, 1)); H = [[skin.ray_cast(Vector((lo.x + (i + .5) * s, lo.y + (j + .5) * s, hi.z + 1)), Vector((0, 0, -1)))[0] for j in range(ny)] for i in range(nx)]; at = {}
        def corner(i, j, up):   # the mean of the cells that meet there
            if (i, j, up) not in at: near = [H[a][d].z for a in (i - 1, i) for d in (j - 1, j) if 0 <= a < nx and 0 <= d < ny and H[a][d]]; at[i, j, up] = c.verts.new((lo.x + i * s, lo.y + j * s, sum(near) / len(near) if up else floor))
            return at[i, j, up]
        there = lambda i, j: 0 <= i < nx and 0 <= j < ny and H[i][j] is not None
        for i in range(nx):
            for j in range(ny):
                if not there(i, j): continue
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; c.faces.new([corner(*p, True) for p in q]); c.faces.new([corner(*p, False) for p in q[::-1]])
                for (p, r), (di, dj) in zip(zip(q, q[1:] + q[:1]), ((0, -1), (1, 0), (0, 1), (-1, 0))):
                    if not there(i + di, j + dj): c.faces.new([corner(*p, False), corner(*r, False), corner(*r, True), corner(*p, True)])
    else:   # each block closed again where it stood in another
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-5); rims, seen = [], set()
        for v in b.verts:   # the rim it was cut off at is crooked and touches itself: a face from its middle to each edge closes it whatever its shape
            if v in seen or not v.is_boundary: continue
            rim, todo = set(), [v]; seen.add(v)
            while todo:
                a = todo.pop()
                for e in a.link_edges:
                    if e.is_boundary: rim.add(e); w = e.other_vert(a); w in seen or (seen.add(w), todo.append(w))
            rims.append(rim)
        for rim in rims:
            P = {v for e in rim for v in e.verts}; mid = b.verts.new(sum((v.co for v in P), Vector()) / len(P))
            for e in rim: q, r = e.link_loops[0].vert, e.link_loops[0].link_loop_next.vert; b.faces.new((r, q, mid))
        bmesh.ops.recalc_face_normals(b, faces=b.faces); me = bpy.data.meshes.new('b'); b.to_mesh(me); c.from_mesh(me)
    b.free(); me = bpy.data.meshes.new('solid'); c.to_mesh(me); c.free(); new = bpy.data.objects.new('solid', me); bpy.context.collection.objects.link(new); bpy.context.view_layer.objects.active = new
    m = new.modifiers.new('r', 'REMESH'); m.mode, m.voxel_size = 'VOXEL', .018; bpy.ops.object.modifier_apply(modifier='r'); m = new.modifiers.new('d', 'DECIMATE'); m.ratio = min(1., FACES / max(1, sum(len(f.vertices) - 2 for f in new.data.polygons))); bpy.ops.object.modifier_apply(modifier='d')
    b = bmesh.new(); b.from_mesh(new.data); bmesh.ops.triangulate(b, faces=b.faces); parts, seen = [], set()
    for v in b.verts:   # crumbs of the casting
        if v in seen: continue
        part, todo = [], [v]; seen.add(v)
        while todo:
            a = todo.pop(); part.append(a)
            for w in (e.other_vert(a) for e in a.link_edges):
                if w not in seen: seen.add(w); todo.append(w)
        parts.append(part)
    bmesh.ops.delete(b, geom=[v for p in parts if len(p) < 12 for v in p], context='VERTS'); uv = b.loops.layers.uv.new('UVMap'); fresh = len(ob.data.materials)
    for f in b.faces:
        p, n, i, d = skin.find_nearest(f.calc_center_median())
        if i is None or d > .035: f.material_index = fresh; continue
        t, u, f.material_index = F[i]; x, y = t[1] - t[0], t[2] - t[0]; xx, xy, yy = x.dot(x), x.dot(y), y.dot(y); k = max(1e-12, xx * yy - xy * xy)
        for l in f.loops: q = l.vert.co - t[0]; qx, qy = q.dot(x), q.dot(y); r, w = (yy * qx - xy * qy) / k, (xx * qy - xy * qx) / k; l[uv].uv = u[0] + (u[1] - u[0]) * r + (u[2] - u[0]) * w
    mats = list(ob.data.materials); bpy.data.objects.remove(ob); b.to_mesh(new.data); b.free(); [new.data.materials.append(m) for m in mats]; return new, fresh
FACES = 9000
def rock(name):   # the outcrop, closed, in metres, Z up
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(SRC / f'GX_Outcrop{name}.glb'))
    if KINDS[name].get('made'):
        ob, fresh = solid(name, KINDS[name]['made']); kept = [f.material_index for f in ob.data.polygons]; ob.data.materials.clear(); [ob.data.materials.append(bpy.data.materials.new(f'Skin{i}')) for i in range(fresh)]; ob.data.materials.append(bpy.data.materials.new('Break')); ob.data.polygons.foreach_set('material_index', kept); return ob, []
    ob = next(o for o in bpy.data.objects if o.type == 'MESH'); ob.parent = None; bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); b = bmesh.new(); b.from_mesh(ob.data)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-5); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-5)
    fresh = len(ob.data.materials); own = set(b.faces); low = min(v.co.z for v in b.verts); rim = [e for e in b.edges if len(e.link_faces) == 1]
    if name in ('Clay', 'Sand', 'Salt') and rim:   # a bank is a skin over the ground: it goes down into it and gets a floor
        out = bmesh.ops.extrude_edge_only(b, edges=rim)['geom']
        for v in out:
            if isinstance(v, bmesh.types.BMVert): v.co.z = low - .12
    rim = [e for e in b.edges if len(e.link_faces) == 1]
    if rim: bmesh.ops.holes_fill(b, edges=rim, sides=0)
    
    for f in b.faces:
        if f not in own: f.material_index = fresh   # what was never seen of it
    bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3]); bmesh.ops.recalc_face_normals(b, faces=b.faces)
    # small loose things that are no closed body (crystals, crumbs) cannot be cut: each goes whole with the piece it sits on
    seen, drop, extra = set(), [], []
    for v in b.verts:
        if v in seen: continue
        part, todo = [], [v]; seen.add(v)
        while todo:
            a = todo.pop(); part.append(a)
            for e in a.link_edges:
                w = e.other_vert(a)
                if w not in seen: seen.add(w); todo.append(w)
        if len(part) < 8 or any(len(e.link_faces) != 2 for a in part for e in a.link_edges): drop += part; extra.append(part)
    uv = b.loops.layers.uv[0]; loose = [([v.co[:] for v in part], [(f.material_index, [(at[l.vert], l[uv].uv[:]) for l in f.loops]) for f in {f for v in part for f in v.link_faces}]) for part in extra for at in [{v: i for i, v in enumerate(part)}]]; bmesh.ops.delete(b, geom=drop, context='VERTS'); b.to_mesh(ob.data); b.free()
    kept = [f.material_index for f in ob.data.polygons]; ob.data.materials.clear(); [ob.data.materials.append(bpy.data.materials.new(f'Skin{i}')) for i in range(fresh)]; ob.data.materials.append(bpy.data.materials.new('Break')); ob.data.polygons.foreach_set('material_index', kept)   # clearing them sets every face to the first
    return ob, loose

def seeds(ob, n, seed):
    r = np.random.default_rng(seed); dg = bpy.context.evaluated_depsgraph_get(); tree = BVHTree.FromObject(ob, dg); V = np.array([v.co for v in ob.data.vertices]); lo, hi = V.min(0), V.max(0); pts = []
    while len(pts) < 5000:
        p = Vector(r.uniform(lo, hi)); hits, at = 0, p.copy()
        while hits < 60:
            h = tree.ray_cast(at, Vector((.13, .21, .97)).normalized())
            if h[0] is None: break
            hits += 1; at = h[0] + Vector((.13, .21, .97)).normalized() * 1e-4
        if hits % 2: pts.append(p[:])
    pts = np.array(pts); depth = np.array([(tree.find_nearest(Vector(p))[3]) for p in pts]); own = pts[r.choice(len(pts), n, replace=False)]
    for _ in range(7):   # evened out, but not to equal sizes: those at the skin are smaller than the heart
        i = cKDTree(own).query(pts)[1]; w = 1 / (.12 + depth); own = np.array([np.average(pts[i == k], axis=0, weights=w[i == k]) if (i == k).any() else own[k] for k in range(n)])
    own += r.normal(0, .10, own.shape) * (hi - lo).min() * .28; return own, lo, hi

def cell(k, P, lo, hi, warp, chip, o):
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1.)
    for v in b.verts: v.co = Vector([(lo[a] - .7) if v.co[a] < 0 else (hi[a] + .7) for a in range(3)])
    for j in np.argsort(((P - P[k]) ** 2).sum(1))[1:]:   # the half of space nearer to its own middle than to each other one
        d = P[j] - P[k]; r = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=1e-5, plane_co=(P[j] + P[k]) / 2, plane_no=d, clear_outer=True)
        rim = [e for e in b.edges if len(e.link_faces) == 1]
        if rim: bmesh.ops.contextual_create(b, geom=rim)
    bmesh.ops.triangulate(b, faces=b.faces)
    side = .15 if o.get('soft') else .115
    for _ in range(9):
        long = [e for e in b.edges if e.calc_length() > side and all(lo[a] - .25 < (e.verts[0].co[a] + e.verts[1].co[a]) / 2 < hi[a] + .25 for a in range(3))]
        if not long: break
        bmesh.ops.subdivide_edges(b, edges=long, cuts=1); bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3])
    b.verts.ensure_lookup_table(); X = np.array([v.co for v in b.verts]); X = X + o['wave'] * warp(X) + o['chip'] * chip(X)
    for v, x in zip(b.verts, X): v.co = x
    bmesh.ops.recalc_face_normals(b, faces=b.faces); me = bpy.data.meshes.new(f'cut{k}'); b.to_mesh(me); b.free(); return me

def cut(name):
    o = KINDS[name]; s = 700 + 13 * list(KINDS).index(name); ob, loose = rock(name); fresh = len(ob.data.materials) - 1; full = volume(ob.data); P, lo, hi = seeds(ob, o['n'], s); warp, chip = fog(s + 1), fine(s + 2); made = []
    for k in range(o['n']):
        c = bpy.data.objects.new(f'c{k}', cell(k, P, lo, hi, warp, chip, o)); [c.data.materials.append(m) for m in ob.data.materials]; c.data.uv_layers.new(name=ob.data.uv_layers[0].name)
        c.data.polygons.foreach_set('material_index', np.full(len(c.data.polygons), fresh, 'i')); bpy.context.collection.objects.link(c)
        p = ob.copy(); p.data = ob.data.copy(); bpy.context.collection.objects.link(p); m = p.modifiers.new('x', 'BOOLEAN'); m.operation, m.object, m.solver = 'INTERSECT', c, 'MANIFOLD'
        bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(p.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(p); bpy.data.objects.remove(c)
        if len(me.polygons) > 20 and volume(me) > full * .004: me.validate(); made.append(me)
    bpy.data.objects.remove(ob); made.sort(key=lambda m: -np.mean([v.co.z for v in m.vertices])); got = sum(volume(m) for m in made)
    skins = [BVHTree.FromPolygons([v.co for v in m.vertices], [f.vertices[:] for f in m.polygons]) for m in made]
    for verts, faces in loose:
        mid = Vector(np.mean(verts, axis=0)); me = made[min(range(len(made)), key=lambda i: skins[i].find_nearest(mid)[3])]; b = bmesh.new(); b.from_mesh(me); uv = b.loops.layers.uv[0]; vs = [b.verts.new(v) for v in verts]
        for skin, f in faces:
            if b.faces.get([vs[i] for i, _ in f]): continue   # the same one twice, back to back
            g = b.faces.new([vs[i] for i, _ in f]); g.material_index = skin
            for l, (_, c) in zip(g.loops, f): l[uv].uv = c
        b.to_mesh(me); b.free()
    tris = 0; edges = []; out = []
    for k, me in enumerate(made):
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.triangulate(b, faces=b.faces); uv = b.loops.layers.uv[0]
        for f in b.faces:   # the break is laid on from the three sides, each face from the one it looks to
            f.smooth = True
            if f.material_index != fresh: continue
            a = max(range(3), key=lambda i: abs(f.normal[i]))
            for l in f.loops: c = l.vert.co; l[uv].uv = ((c.y, c.z), (c.x, c.z), (c.x, c.y))[a][0] / TILE + .37 * a, ((c.y, c.z), (c.x, c.z), (c.x, c.y))[a][1] / TILE + .21 * k
        for e in b.edges:   # sharp where skin and break meet, and at the real edges of the break
            if len(e.link_faces) == 2: f, g = e.link_faces; e.smooth = f.material_index == g.material_index and e.calc_face_angle(0) < (.9 if o.get('soft') else .55)
        b.to_mesh(me); tris += len(b.faces); edges.append((np.array([f.calc_center_median() for f in b.faces if f.material_index == fresh]).reshape(-1, 3), np.array([f.calc_area() for f in b.faces if f.material_index == fresh]))); b.free()
        me.name = f'GX_Rubble{name}_{k:02d}'; q = bpy.data.objects.new(me.name, me); bpy.context.collection.objects.link(q); out.append(q)
    lost(name, out)
    # who lies against whom: where the breaks of two pieces run together
    n = len(out); touch = np.zeros((n, n), int); trees = [cKDTree(e[0]) if len(e[0]) else None for e in edges]
    for i in range(n):
        for j in range(n):
            if i != j and trees[i] and trees[j]: d, _ = trees[j].query(edges[i][0], distance_upper_bound=.06); touch[i, j] = edges[i][1][np.isfinite(d)].sum() > .012
    touch = touch | touch.T; foot = [min(v.co.z for v in q.data.vertices) < lo[2] + .16 for q in out]
    print(f'WW {name}: {n} pieces, {len(loose)} loose things, {tris} triangles, {100 * got / full:.1f} % of the rock, neighbours {touch.sum() / n:.1f}, on the ground {sum(foot)}, volumes {[round(volume(q.data) * 1000) for q in out]} l', flush=True)
    bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in out]
    bpy.ops.export_scene.gltf(filepath=str(OUT / f'GX_Rubble{name}.glb'), use_selection=True, export_format='GLB', export_yup=True, export_materials='EXPORT', export_apply=False)
    return dict(n=n, skins=fresh, soft=bool(o.get('soft')), foot=sum(1 << k for k in range(n) if foot[k]), touch=[int(sum(1 << j for j in range(n) if touch[i, j])) for i in range(n)])
def inside(t, p):
    w, n = Vector((.13, .21, .97)).normalized(), 0
    while n < 60:
        q = t.ray_cast(p, w)[0]
        if q is None: break
        n += 1; p = q + w * 1e-5
    return n % 2
def lost(name, out):   # every part of the rock must be in the pieces: how much of its skin is neither at a piece's skin nor within a piece, block by block
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(SRC / f'GX_Outcrop{name}.glb')); new = [o for o in bpy.data.objects if o not in old]; o = next(o for o in new if o.type == 'MESH'); b = bmesh.new(); b.from_mesh(o.data); b.transform(o.matrix_world); bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-5); [bpy.data.objects.remove(q) for q in new]
    trees = [BVHTree.FromPolygons([v.co for v in q.data.vertices], [f.vertices[:] for f in q.data.polygons]) for q in out]; seen, told = set(), []
    for f in b.faces:
        if f in seen: continue
        part, todo = [], [f]; seen.add(f)
        while todo:
            a = todo.pop(); part.append(a)
            for e in a.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); todo.append(g)
        area = sum(q.calc_area() for q in part); gone = sum(q.calc_area() for q in part if min((h[3] for h in (t.find_nearest(q.calc_center_median()) for t in trees) if h[0] is not None), default=9) > .03 and not any(inside(t, q.calc_center_median()) for t in trees)); told.append((len(part), round(100 * gone / max(area, 1e-9))))
    b.free(); print(f'WW {name}: skin without a piece, % by block: {[g for _, g in sorted(told, reverse=True)[:20]]}', flush=True); bad = [t for t in told if t[0] > 60 and t[1] > 25]; assert KINDS[name].get('made') != 'blocks' or not bad, f'{name}: blocks lost in the cutting {bad}'
def volume(me): b = bmesh.new(); b.from_mesh(me); v = b.calc_volume(); b.free(); return v

if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True); book = OUT / 'rubble.json'; told = json.loads(book.read_text()) if book.is_file() else {}
    for name in [a for a in sys.argv[1:] if a in KINDS] or KINDS: pictures(name, KINDS[name]); told[name] = cut(name)
    book.write_text(json.dumps(told, indent=1) + '\n', encoding='utf-8')
    rows = ''.join(f'\t{{ TEXT("GX_Outcrop{k}"), TEXT("{k}"), {str(t["soft"]).lower()}, 0x{t["foot"]:08x}, {{ {", ".join(f"0x{x:08x}" for x in t["touch"])} }} }},\n' for k, t in told.items())
    (ROOT / 'Source/Wildworks/WWRubble.inl').write_text('// Written by Art/blender/rubble.py: do not edit. The rock, its pieces, whether it is soft, the pieces that stand on the ground, and for each piece the ones it lies against.\n' + rows, encoding='utf-8')
