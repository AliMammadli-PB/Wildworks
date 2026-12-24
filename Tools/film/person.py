"""The friends, made from Reom (CC-BY: ComplexAce, Hope; CharMorph) : one body, their own shapes, skin and hair. Read by the shots of the new film."""
import bpy, os, math, random
import numpy as np
from mathutils import Vector, Matrix
SRC = os.environ.get('WWREOM', '/tmp/w/cm/d/characters/reom'); D = bpy.data
SLOTS = ('Sclera_Cornea', 'Iris', 'Pupil', 'Face', 'Torso', 'Arms', 'Legs', 'Mouth', 'Tongue', 'Gums', 'Teeth')
def morph(co, name, v, level='L2'):
    p = os.path.join(SRC, 'morphs', level, name)
    if os.path.exists(p + '.npy'): co += v * np.load(p + '.npy')
    else: z = np.load(p + '.npz'); co[z['idx']] += v * z['delta']
def textures(tree, size, seen):
    if tree.as_pointer() in seen: return
    seen.add(tree.as_pointer())
    for n in tree.nodes:
        if n.type == 'GROUP' and n.node_tree: textures(n.node_tree, size, seen)
        if n.type == 'TEX_IMAGE' and n.name.startswith('tex_'):
            f = n.name[4:]; q = next((os.path.join(SRC, 'textures', d, f + e) for d in (size, '') for e in ('.png', '.jpg') if os.path.exists(os.path.join(SRC, 'textures', d, f + e))), None)
            if not q: q = next((os.path.join(SRC, '..', '..', 'textures', f + e) for e in ('.png', '.jpg') if os.path.exists(os.path.join(SRC, '..', '..', 'textures', f + e))), None)
            if not q: print('no picture for', n.name, 'in', tree.name); continue
            n.image = D.images.load(q, check_existing=True); n.image.colorspace_settings.name = 'sRGB' if 'BaseColor' in f else 'Non-Color'
            if f.endswith('Face_BaseColor'): calm(n.image)
def calm(i):
    """The pictures of the face carry a pure red inside the lids: make it the pink of a real lid."""
    if i.get('calm'): return
    a = np.empty(i.size[0] * i.size[1] * 4, 'f'); i.pixels.foreach_get(a); a = a.reshape(-1, 4); k = np.clip((a[:, 0] - a[:, 1] - .30) / .14, 0, 1)[:, None] * (a[:, :1] > .55); a[:, :3] = a[:, :3] * (1 - k) + np.array([.80, .56, .50], 'f') * k; i.pixels.foreach_set(a.ravel()); i.pack(); i['calm'] = 1
def body(name, shape, skin, size='4K'):
    with D.libraries.load(os.path.join(SRC, 'char.blend')) as (a, b): b.objects = ['cm_reom']; b.materials = [m for m in a.materials if m in SLOTS]
    o = b.objects[0]; mats = {m.name.split('.')[0]: m for m in b.materials}; me = o.data; o.name = me.name = name; bpy.context.scene.collection.objects.link(o); at = np.empty(len(me.polygons), 'i'); me.polygons.foreach_get('material_index', at); me.materials.clear(); seen = set()   # clear() forgets which face has which
    for s in SLOTS: m = mats[s]; m.name = f'{name}_{s}'; me.materials.append(m); textures(m.node_tree, size, seen)
    me.polygons.foreach_set('material_index', at)
    for m in mats.values():
        for n in m.node_tree.nodes:
            if n.type == 'GROUP':
                for k, v in {'Yellowness': .12, 'Redness': .22, 'Global Bump Strength': 2.2, **skin}.items():
                    if k in n.inputs: n.inputs[k].default_value = v
    co = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    if os.path.exists(os.path.join(SRC, 'morphs', 'L1', 'Default.npy')): co = np.load(os.path.join(SRC, 'morphs', 'L1', 'Default.npy')).copy()
    for k, v in shape.items(): morph(co, k, v)
    me.vertices.foreach_set('co', co.ravel()); me.shade_smooth(); me.update(); o['co'] = 1; s = o.modifiers.new('Fine', 'SUBSURF'); s.levels = 1; s.render_levels = 3; return o, co

# ---- hair: real strands, grown on the skin that the pictures of the scalp and the beard mark out ----
def near_tree(p):
    from scipy.spatial import cKDTree
    return cKDTree(p)
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def skin_mesh(o, level=2):
    """The face as it is drawn: points, normals, triangles and their place on the pictures."""
    m = o.modifiers['Fine']; keep = m.levels; m.levels = level; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); n = len(me.vertices)
    p = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', p); nn = np.empty(n * 3, 'f'); me.vertices.foreach_get('normal', nn); t = np.empty(len(me.loop_triangles) * 3, 'i'); me.loop_triangles.foreach_get('vertices', t); l = np.empty(len(t), 'i'); me.loop_triangles.foreach_get('loops', l)
    mi = np.empty(len(me.loop_triangles), 'i'); me.loop_triangles.foreach_get('material_index', mi); uv = np.empty(len(me.loops) * 2, 'f'); me.uv_layers[0].data.foreach_get('uv', uv); k = mi == 3
    e.to_mesh_clear(); m.levels = keep; return p.reshape(-1, 3), nn.reshape(-1, 3), t.reshape(-1, 3)[k], uv.reshape(-1, 2)[l].reshape(-1, 3, 2)[k]
_mask = {}
def mask(channel):
    if 'px' not in _mask: i = D.images.load(os.path.join(SRC, 'textures', 'Head_ScalpBeardShadowMask.png'), check_existing=True); i.colorspace_settings.name = 'Non-Color'; a = np.empty(i.size[0] * i.size[1] * 4, 'f'); i.pixels.foreach_get(a); _mask['px'] = a.reshape(i.size[1], i.size[0], 4)
    a = _mask['px'][..., {'scalp': 1, 'beard': 2}[channel]]; return lambda uv: a[np.clip((uv[:, 1] * a.shape[0]).astype(int), 0, a.shape[0] - 1), np.clip((uv[:, 0] * a.shape[1]).astype(int), 0, a.shape[1] - 1)]
def sow(skin, channel, count, rng):
    p, n, t, uv = skin; m = mask(channel) if isinstance(channel, str) else channel; a = np.linalg.norm(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]), axis=1); c = np.cumsum(a); got = []; have = 0
    while have < count:
        k = np.searchsorted(c, rng.random(count) * c[-1]); k = np.minimum(k, len(t) - 1); r = rng.random((count, 2)); f = r.sum(1) > 1; r[f] = 1 - r[f]; w = np.c_[1 - r.sum(1), r]
        u = np.einsum('ij,ijk->ik', w, uv[k]); pt = np.einsum('ij,ijk->ik', w, p[t[k]]); v = m(u) if isinstance(channel, str) else m(u, pt); ok = v > rng.random(count) * .8 + .12; got.append((np.einsum('ij,ijk->ik', w, p[t[k]])[ok], unit(np.einsum('ij,ijk->ik', w, n[t[k]]))[ok], u[ok])); have += ok.sum()
    return [np.concatenate(x)[:count] for x in zip(*got)]
def scalp(front, temple=.006, side=1.722):
    """The picture's scalp, with the hairline brought down over the forehead to the height `front`."""
    m = mask('scalp')
    def f(uv, p): line = front - temple * np.clip((abs(p[:, 0]) - .035) / .02, 0, 1) + .004 * np.sin(p[:, 0] * 190) + (side - front) * np.clip((p[:, 1] - .012) / .035, 0, 1) ** 1.5; return np.maximum(m(uv), np.clip((p[:, 2] - line) / .008, 0, 1) * (p[:, 1] < .06))
    return f
def grow(skin, root, nrm, length, comb, steps, stiff, lift, down, rng, curl=0., clump=(0, 0), clear=.0015):
    """Every strand walks from its root along `comb(p)`, bends down by its weight and never goes under the skin."""
    tree = near_tree(skin[0]); L = length[:, None] / (steps - 1); P = [root.copy()]; d = unit(nrm * lift + comb(root) * (1 - lift) + rng.normal(0, .08, root.shape)); ph = rng.random((len(root), 1)) * 6.28
    for s in range(1, steps):
        q = P[-1] + d * L; g = np.array([0, 0, -1.]); d = unit(d * stiff + comb(q) * (1 - stiff) + g * down * s / steps); side = unit(np.cross(d, nrm)); d = unit(d + side * curl * np.sin(ph + s * 1.7))
        _, i = tree.query(q); over = np.einsum('ij,ij->i', q - skin[0][i], skin[1][i]); q = q + skin[1][i] * np.maximum(clear * min(1, s / 2) - over, 0)[:, None]; P.append(q)
    P = np.stack(P, 1)
    if clump[0]:
        c = rng.choice(len(root), max(1, len(root) // clump[0]), replace=False); _, i = near_tree(root[c]).query(root); t = np.linspace(0, 1, steps)[None, :, None] ** 1.4; k = (clump[1] * (.6 + .4 * rng.random((len(root), 1, 1))))
        P = P + (P[c][i] + (root - root[c][i])[:, None] * .35 - P) * t * k
    return P
def hair_look(name, melanin, red=.3, rough=.28, grey=0.):
    m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); h = t.nodes.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'MELANIN'
    for k, v in (('Melanin', melanin), ('Melanin Redness', red), ('Roughness', rough), ('Radial Roughness', .35), ('Random Color', .25), ('Random Roughness', .2)): h.inputs[k].default_value = v
    t.links.new(h.outputs[0], o.inputs[0]); return m
def strands(name, P, radius, look, tip=.25):
    n, s = P.shape[:2]; c = D.hair_curves.new(name); c.add_curves([s] * n); c.attributes['position'].data.foreach_set('vector', P.astype('f').ravel()); r = c.attributes.get('radius') or c.attributes.new('radius', 'FLOAT', 'POINT')
    w = np.linspace(0, 1, s)[None] ** 2.2; r.data.foreach_set('value', np.broadcast_to(radius * (1 - w * (1 - tip)), (n, s)).astype('f').ravel()); c.materials.append(look); o = D.objects.new(name, c); bpy.context.scene.collection.objects.link(o); return o
def brows(o, skin, look, rng, count=420, thick=.0045, arch=.006, length=.009, height=.0165, wide=(.011, .051)):
    """Two brows along an arch over the eyes; the inner hairs stand up, the outer ones lie along it."""
    p, n = skin[0], skin[1]; front = p[:, 1] < .06; tree = near_tree(p[front][:, [0, 2]]); out = []
    for s in (-1, 1):
        t = rng.random(count) ** .9; x = wide[0] + (wide[1] - wide[0]) * t; body_ = np.minimum(1, t * 6 + .45) * np.minimum(1, (1 - t) * 1.6 + .12); z = 1.7100 + height + arch * np.sin(np.minimum(t / .68, 1) * 1.57) - .0065 * np.maximum(t - .66, 0) / .34 + thick * body_ * rng.normal(0, .42, count)
        at = lambda q: p[front][tree.query(q)[1]]; r = np.c_[s * x, at(np.c_[s * x, z])[:, 1], z]; lie = np.clip(t * 2.2 + .12, 0, 1)[:, None] + rng.normal(0, .12, (count, 1)); d = unit(np.c_[s * lie, 0 * lie, 1.05 - lie * .95 + rng.normal(0, .1, (count, 1))]); L = length * (.65 + .5 * rng.random((count, 1))) * (1 - .35 * t[:, None]); P = []
        for a in np.linspace(0, 1, 5): q = r + d * L * a - np.array([0, 0, 1.]) * L * .28 * a * a; q[:, 1] = at(q[:, [0, 2]])[:, 1] - .0004 - .0011 * np.sin(a * 2.6); P.append(q)
        P = np.stack(P, 1); P[:, 1:-1, 1] = (P[:, :-2, 1] + P[:, 1:-1, 1] + P[:, 2:, 1]) / 3; out.append(P)
    return strands(o.name + '_brows', np.concatenate(out), .000042, look)
def lids(o, skin):
    """The rims of the lids as they stand now: where a look from the front stops meeting skin and falls on the eye."""
    from mathutils.bvhtree import BVHTree
    b = BVHTree.FromPolygons([tuple(v) for v in skin[0]], [tuple(int(i) for i in t) for t in skin[2]]); me = o.data; out = []
    def y(x, z): h = b.ray_cast(Vector((x, -.3, z)), Vector((0, 1, 0)))[0]; return h.y if h else 9.
    p = np.array([v.co for v in me.vertices]) if not me.shape_keys else skin[0]; i = np.unique([v for q in me.polygons if q.material_index == 1 for v in q.vertices]); e = np.array([o.data.vertices[k].co for k in i])
    for s in (-1, 1):
        c = e[e[:, 0] * s > 0].mean(0); up, lo = [], []
        for x in np.linspace(c[0] - .0155, c[0] + .0155, 40):
            zs = [c[2] + k * .0004 for k in range(-28, 29)]; ys = [y(x, z) for z in zs]; hole = [k for k, v in enumerate(ys) if v > c[1] + .004]
            if len(hole) < 2: continue
            for k, l in ((max(hole) + 1, up), (min(hole) - 1, lo)):
                if 0 <= k < len(zs): l.append((x, ys[k], zs[k]))
        out.append((c, np.array(up), np.array(lo)))
    return out
def lashes(o, skin, look, long, rng):
    out = []
    for c, up, lo in lids(o, skin):
        for rim, size, lift, n in ((up, long, 1., 150), (lo, long * .5, -.7, 90)):
            f = np.sort(rng.random(n)) * (len(rim) - 1); k = np.minimum(f.astype(int), len(rim) - 2); w = (f - k)[:, None]; r = rim[k] * (1 - w) + rim[k + 1] * w + rng.normal(0, .00018, (n, 3)); side = (r[:, :1] - c[0]) / .0155
            d = unit(np.c_[side * .55 + rng.normal(0, .10, (n, 1)), -np.ones(n), np.full(n, -.22 * lift)]); L = size * (.7 + .35 * rng.random((n, 1))) * (.72 + .28 * side * np.sign(c[0])); out.append(np.stack([r + d * L * a * (1 - .25 * a) + np.array([0, 0, 1.]) * lift * L * a * a * .7 for a in np.linspace(0, 1, 7)], 1))
    return strands(o.name + '_lashes', np.concatenate(out), .000042, look, .1)
