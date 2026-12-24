import math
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
def micro(tree):
    """What makes skin read as skin close up: light that stays near the surface, pores, uneven colour, a broken shine."""
    N, L = tree.nodes, tree.links.new; b = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None)
    if not b or N.get('Pores'): return
    b.inputs['Subsurface Scale'].default_value = .0036; b.inputs['Subsurface Radius'].default_value = (1., .38, .20); b.inputs['Subsurface Anisotropy'].default_value = .3
    uv = N.new('ShaderNodeTexCoord'); v = N.new('ShaderNodeTexVoronoi'); v.name = 'Pores'; v.inputs['Scale'].default_value = 330; v.inputs['Randomness'].default_value = 1; f = N.new('ShaderNodeTexNoise'); f.inputs['Scale'].default_value = 170; f.inputs['Detail'].default_value = 6; f.inputs['Roughness'].default_value = .7; big = N.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = 16; big.inputs['Detail'].default_value = 7; big.inputs['Roughness'].default_value = .66
    for t in (v, f, big): L(uv.outputs['UV'], t.inputs['Vector'])
    m = N.new('ShaderNodeMath'); m.operation = 'MULTIPLY_ADD'; L(v.outputs['Distance'], m.inputs[0]); m.inputs[1].default_value = .55; L(f.outputs[0], m.inputs[2]); u = N.new('ShaderNodeBump'); u.name = 'PoreBump'; u.inputs['Strength'].default_value = .8; u.inputs['Distance'].default_value = .00080; L(m.outputs[0], u.inputs['Height'])
    for i, make in (('Normal', None), ('Base Color', 1), ('Roughness', 2)):
        k = b.inputs[i]; was = k.links[0].from_socket if k.is_linked else None
        if make is None:
            if was: L(was, u.inputs['Normal'])
            L(u.outputs[0], k)
        elif was:
            r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value = .32, .70; L((big if make == 1 else f).outputs[0], r.inputs[0]); r.inputs[3].default_value, r.inputs[4].default_value = (1.15, .80) if make == 1 else (.68, 1.34); r.name = 'Uneven' if make == 1 else 'Shine'
            if make == 1:   # freckles and small marks: a few cells of a pattern, each with its own strength
                fv = N.new('ShaderNodeTexVoronoi'); fv.inputs['Scale'].default_value = 62; L(uv.outputs['UV'], fv.inputs['Vector']); sep = N.new('ShaderNodeSeparateColor'); L(fv.outputs['Color'], sep.inputs[0]); size = N.new('ShaderNodeMapRange'); size.inputs[1].default_value, size.inputs[2].default_value, size.inputs[3].default_value, size.inputs[4].default_value = .62, 1., 0., .20; L(sep.outputs[0], size.inputs[0]); near = N.new('ShaderNodeMath'); near.operation = 'SUBTRACT'; L(size.outputs[0], near.inputs[0]); L(fv.outputs['Distance'], near.inputs[1]); soft = N.new('ShaderNodeMapRange'); soft.name = 'Freckles'; soft.inputs[1].default_value, soft.inputs[2].default_value, soft.inputs[3].default_value, soft.inputs[4].default_value = 0., .10, 0., .55; L(near.outputs[0], soft.inputs[0]); fx = N.new('ShaderNodeMix'); fx.data_type = 'RGBA'; fx.blend_type = 'MULTIPLY'; L(soft.outputs[0], fx.inputs[0]); L(was, fx.inputs[6]); fx.inputs[7].default_value = (.62, .40, .30, 1); was = fx.outputs[2]
            if make == 1: d_ = N.new('ShaderNodeValue'); d_.name = 'Dirt'; d_.outputs[0].default_value = 0; dn = N.new('ShaderNodeTexNoise'); dn.inputs['Scale'].default_value = 9; dn.inputs['Detail'].default_value = 9; dn.inputs['Roughness'].default_value = .72; L(uv.outputs['UV'], dn.inputs['Vector']); dr = N.new('ShaderNodeMapRange'); dr.inputs[1].default_value, dr.inputs[2].default_value = .50, .68; L(dn.outputs[0], dr.inputs[0]); dm = N.new('ShaderNodeMath'); dm.operation = 'MULTIPLY'; L(dr.outputs[0], dm.inputs[0]); L(d_.outputs[0], dm.inputs[1]); dx = N.new('ShaderNodeMix'); dx.data_type = 'RGBA'; L(dm.outputs[0], dx.inputs[0]); L(was, dx.inputs[6]); dx.inputs[7].default_value = (.085, .055, .035, 1); was = dx.outputs[2]; q = N.new('ShaderNodeCombineXYZ'); h = N.new('ShaderNodeMath'); h.operation = 'POWER'; h.inputs[1].default_value = 1.9; L(r.outputs[0], h.inputs[0]); L(r.outputs[0], q.inputs[0]); L(h.outputs[0], q.inputs[1]); L(h.outputs[0], q.inputs[2]); x = N.new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY'; L(was, x.inputs[0]); L(q.outputs[0], x.inputs[1]); L(x.outputs[0], k)
            else: x = N.new('ShaderNodeMath'); x.operation = 'MULTIPLY'; L(was, x.inputs[0]); L(r.outputs[0], x.inputs[1]); L(x.outputs[0], k)
def fuzz(sk, rng, count=26000):
    """The fine pale down that every face has; it catches the light at the edge of a cheek."""
    r, n, u = sow(sk, lambda uv, p: (p[:, 1] < .075) * (p[:, 2] < 1.775) * 1., count, rng); return strands('fuzz', grow(sk, r, n, .0016 + .0016 * rng.random(len(r)), lambda p: np.c_[np.sign(p[:, 0]) * .5, .3 + 0 * p[:, 0], 0 * p[:, 0] - .8], 5, .75, .45, .1, rng, .1), .000009, hair_look('Fuzz', .10, .3, .4))
def dirty(e, much):
    for m in D.objects[e['body']].data.materials:
        for n in m.node_tree.nodes:
            if n.type == 'GROUP' and n.node_tree.nodes.get('Dirt'): n.node_tree.nodes['Dirt'].outputs[0].default_value = much
def even(e, keep=.25):
    """Even skin for a face that is small in the picture: there, colour marks read as dirt. Pores stay, lightly."""
    for m in D.objects[e['body']].data.materials:
        for n in m.node_tree.nodes:
            t = n.node_tree.nodes if n.type == 'GROUP' else None
            if t and t.get('Uneven'):
                t['Uneven'].inputs[3].default_value, t['Uneven'].inputs[4].default_value = 1 + .15 * keep, 1 - .20 * keep; t['PoreBump'].inputs['Distance'].default_value = .00035
                if t.get('Freckles'): t['Freckles'].inputs[4].default_value = 0
def body(name, shape, skin, size='4K'):
    with D.libraries.load(os.path.join(SRC, 'char.blend')) as (a, b): b.objects = ['cm_reom']; b.materials = [m for m in a.materials if m in SLOTS]
    o = b.objects[0]; mats = {m.name.split('.')[0]: m for m in b.materials}; me = o.data; o.name = me.name = name; bpy.context.scene.collection.objects.link(o); at = np.empty(len(me.polygons), 'i'); me.polygons.foreach_get('material_index', at); me.materials.clear(); seen = set()   # clear() forgets which face has which
    for s in SLOTS: m = mats[s]; m.name = f'{name}_{s}'; me.materials.append(m); textures(m.node_tree, size, seen)
    me.polygons.foreach_set('material_index', at)
    for m in mats.values():
        for n in m.node_tree.nodes:
            if n.type == 'GROUP':
                for k, v in {'Yellowness': .34, 'Redness': .34, 'Global Bump Strength': 3.4, 'Lip Strength': .42, **skin}.items():
                    if k in n.inputs: n.inputs[k].default_value = v
                if m.name.split('_', 1)[1] in ('Face', 'Torso', 'Arms', 'Legs'): micro(n.node_tree)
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
    def f(uv, p): line = front - temple * np.clip((abs(p[:, 0]) - .035) / .02, 0, 1) + .004 * np.sin(p[:, 0] * 190) + (side - front) * np.clip((p[:, 1] - .012) / .035, 0, 1) ** 1.5; return np.maximum(m(uv), np.clip((p[:, 2] - line + .004) / .020, 0, 1) ** 1.3 * (p[:, 1] < .06))   # a hairline thins out, it is no edge
    return f
def grow(skin, root, nrm, length, comb, steps, stiff, lift, down, rng, curl=0., clump=(0, 0), clear=.0015):
    """Every strand walks from its root along `comb(p)`, bends down by its weight and never goes under the skin."""
    tree = near_tree(skin[0]); L = length[:, None] / (steps - 1); P = [root.copy()]; d = unit(nrm * lift + comb(root) * (1 - lift) + rng.normal(0, .08, root.shape)); ph = rng.random((len(root), 1)) * 6.28
    for s in range(1, steps):
        q = P[-1] + d * L; g = np.array([0, 0, -1.]); d = unit(d * stiff + comb(q) * (1 - stiff) + g * down * s / steps); side = unit(np.cross(d, nrm)); d = unit(d + side * curl * np.sin(ph + s * 1.7))
        _, i = tree.query(q); over = np.einsum('ij,ij->i', q - skin[0][i], skin[1][i]); q = q + skin[1][i] * np.maximum(clear * min(1, s / 2) - over, 0)[:, None]; P.append(q)
    P = np.stack(P, 1)
    if clump[0]:
        c = rng.choice(len(root), max(1, len(root) // clump[0]), replace=False); _, i = near_tree(root[c]).query(root); t = np.linspace(0, 1, steps)[None, :, None] ** 1.4; k = clump[1] * (.6 + .4 * rng.random((len(root), 1, 1))) * (clump[2][:, None, None] if len(clump) > 2 else 1)   # the third: how much each root joins in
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
        shut = len(up) < 8
        if shut:   # a closed eye: both rows of lashes lie on the one line
            up = [(x, y(x, z), z) for x in np.linspace(c[0] - .0145, c[0] + .0145, 40) for z in [c[2] - .0042 + .0016 * ((x - c[0]) / .0155) ** 2]]; lo = up
        out.append((c, np.array(up), np.array(lo), shut))
    return out
def lashes(o, skin, look, long, rng):
    out = []
    for c, up, lo, shut in lids(o, skin):
        for rim, size, lift, n in ((up, long, 1., 150), (lo, long * .5, -.7, 90)):
            f = np.sort(rng.random(n)) * (len(rim) - 1); k = np.minimum(f.astype(int), len(rim) - 2); w = (f - k)[:, None]; r = rim[k] * (1 - w) + rim[k + 1] * w + rng.normal(0, .00018, (n, 3)); side = (r[:, :1] - c[0]) / .0155
            d = unit(np.c_[side * .55 + rng.normal(0, .10, (n, 1)), -np.ones(n), np.full(n, -.22 * lift)]); lift = -.45 if shut else lift; L = size * (.7 + .35 * rng.random((n, 1))) * (.72 + .28 * side * np.sign(c[0])); out.append(np.stack([r + d * L * a * (1 - .25 * a) + np.array([0, 0, 1.]) * lift * L * a * a * .7 for a in np.linspace(0, 1, 7)], 1))
    return strands(o.name + '_lashes', np.concatenate(out), .000042, look, .1)

# ---- bones: the plain skeleton under the skin ----
def words(z): return [x.decode() for x in bytes(z['names']).split(b'\0')]
def rig(o, co):
    z = np.load(os.path.join(SRC, 'joints', 'rigify.npz')); J, k = {}, 0
    for n, c in zip(words(z), z['cnt'].tolist()): w = z['weights'][k:k + c]; J[n[6:]] = Vector((co[z['idx'][k:k + c]] * w[:, None]).sum(0) / w.sum()); k += c
    T = [('spine', None), ('spine.001', 'spine'), ('spine.002', 'spine.001'), ('spine.003', 'spine.002'), ('spine.004', 'spine.003'), ('spine.005', 'spine.004'), ('spine.006', 'spine.005')]
    for s in ('.L', '.R'):
        T += [('shoulder' + s, 'spine.003'), ('upper_arm' + s, 'shoulder' + s), ('forearm' + s, 'upper_arm' + s), ('hand' + s, 'forearm' + s), ('thigh' + s, 'spine'), ('shin' + s, 'thigh' + s), ('foot' + s, 'shin' + s), ('toe' + s, 'foot' + s)]
        for i, f in enumerate(('f_index', 'f_middle', 'f_ring', 'f_pinky')): T += [(f'palm.0{i + 1}{s}', 'hand' + s)] + [(f'{f}.0{j}{s}', f'palm.0{i + 1}{s}' if j == 1 else f'{f}.0{j - 1}{s}') for j in (1, 2, 3)]
        T += [(f'thumb.0{j}{s}', 'hand' + s if j == 1 else f'thumb.0{j - 1}{s}') for j in (1, 2, 3)]
    a = D.objects.new(o.name + '_bones', D.armatures.new(o.name)); bpy.context.scene.collection.objects.link(a); bpy.context.view_layer.objects.active = a; bpy.ops.object.mode_set(mode='EDIT'); E = a.data.edit_bones
    for n, p in T:
        b = E.new(n); b.parent = E[p] if p else None; b.head = J.get(n + '_head') or E[p].tail; b.tail = J[n + '_tail']
    for s in ('.L', '.R'):
        h = E['hand' + s]; across = (E['f_index.01' + s].head - E['f_pinky.01' + s].head).normalized(); back = (h.tail - h.head).cross(across).normalized() * (1 if s == '.R' else -1)
        a['back' + s] = list(back)
        for b in E:
            if b.name.endswith(s) and (b.name[:2] == 'f_' or b.name[:4] in ('palm', 'hand')): b.align_roll(back)   # turning about x closes the finger
            if b.name.endswith(s) and b.name.startswith('thumb'): b.align_roll(((b.tail - b.head).cross(across)).cross(b.tail - b.head) * -1)
        for n in ('upper_arm', 'forearm', 'thigh', 'shin'): E[n + s].align_roll(Vector((0, 1, 0)))
    for n in ('', '.001', '.002', '.003', '.004', '.005', '.006'): E['spine' + n].align_roll(Vector((0, 1, 0)))
    bpy.ops.object.mode_set(mode='OBJECT'); z = np.load(os.path.join(SRC, 'weights', 'rigify.npz')); k = 0; have = {t[0] for t in T}; W = {}
    for n, c in zip(words(z), z['cnt'].tolist()):
        i, w = z['idx'][k:k + c], z['weights'][k:k + c]; k += c; b = n[4:]
        if n == 'corrective_smooth_inv': continue
        if b not in have:
            c_ = b[:-4] if b.endswith('.001') else b; b = c_ if c_ in have else 'spine.003' if 'breast' in b else 'spine' if 'pelvis' in b else 'spine.006'
        W.setdefault(b, np.zeros(len(co)))[i] += w
    weigh(o, W); m = o.modifiers.new('Bones', 'ARMATURE'); m.object = a; o.modifiers.move(len(o.modifiers) - 1, 0); return a, W
def weigh(o, W):
    for n, w in W.items():
        g = o.vertex_groups.new(name=n)
        for i in np.where(w > .001)[0]: g.add([int(i)], float(w[i]), 'REPLACE')
def turn(a, frame=None, **R):
    """Turn bones in their own axes, in degrees: x bends, y twists, z goes sideways. `upper_arm_L` is upper_arm.L"""
    for n, r in R.items():
        n = n.replace('__', '.'); n = n[:-2] + '.' + n[-1] if n[-2:] in ('_L', '_R') else n; b = a.pose.bones[n]; b.rotation_mode = 'XYZ'; b.rotation_euler = [math.radians(x) for x in r]
        if frame is not None: b.keyframe_insert('rotation_euler', frame=frame)
# ---- clothes: a loose shell of the body, laid on by a cloth simulation ----
def graph(faces, n):
    from scipy.sparse import coo_matrix
    e = np.array([(f[i], f[(i + 1) % len(f)]) for f in faces for i in range(len(f))]); A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr(); A.data[:] = 1; return A
def garment(name, o, co, W, parts, cut, ease=.012, loose=20, level=2, planes=(), mend=None):
    """`parts`: which skins it covers; `cut(p, W)`: True where there is cloth. Gives the mesh in the resting pose with the body's weights."""
    import bmesh
    me = o.data; hold = [p for p in me.polygons if p.material_index in parts]; keep = cut(co, W); f = [tuple(p.vertices) for p in hold if all(keep[v] for v in p.vertices)]; used = np.unique([v for t in f for v in t]); at = -np.ones(len(co), int); at[used] = np.arange(len(used)); f = [[int(at[v]) for v in t] for t in f]
    n = np.empty(len(co) * 3, 'f'); me.vertices.foreach_get('normal', n); n = n.reshape(-1, 3)[used]; p0 = co[used].astype('f8'); A = graph(f, len(used)); deg = np.asarray(A.sum(1)).ravel(); p = p0 + n * ease
    for _ in range(loose): p = p * .4 + (A @ p) / deg[:, None] * .6; short = np.maximum(ease - np.einsum('ij,ij->i', p - p0, n), 0); p = p + n * short[:, None]
    if mend:   # the body's faces under a seam can carry another look: close the small holes that leaves, `mend(middle of the hole)`
        tie = {}; [tie.__setitem__((t[i], t[(i + 1) % len(t)]), 1) for t in f for i in range(len(t))]; go = {j: i for i, j in tie if (j, i) not in tie}
        while go:
            i, j = go.popitem(); loop = [i, j]
            while loop[-1] in go: loop.append(go.pop(loop[-1]))
            loop = loop[:-1] if loop[0] == loop[-1] else loop; mid = p[loop].mean(0)
            if 3 <= len(loop) and mend(mid):
                k = len(p); p = np.r_[p, [mid]]; W = {q: np.r_[v, v[used[loop]].mean()] for q, v in W.items()}; used = np.r_[used, len(next(iter(W.values()))) - 1]; f += [[loop[q], loop[(q + 1) % len(loop)], k] for q in range(len(loop))]; print('mended', name, len(loop), mid.round(3), flush=True)
    m = D.meshes.new(name); m.from_pydata(p.tolist(), [], f); g = D.objects.new(name, m); bpy.context.scene.collection.objects.link(g); w = {k: v[used] for k, v in W.items() if v[used].max() > .001}; weigh(g, w); s = g.modifiers.new('s', 'SUBSURF'); s.levels = level
    q = D.meshes.new_from_object(g.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get()); g.modifiers.clear(); g.data = q; b = bmesh.new(); b.from_mesh(q)
    for at_, no, box in planes:   # the scissors: what lies on the side of `no` falls off, only where `box` says so
        v = [x for x in b.verts if box(x.co)]; s_ = set(v); geo = v + [e for e in b.edges if all(x in s_ for x in e.verts)] + [k for k in b.faces if all(x in s_ for x in k.verts)]; bmesh.ops.bisect_plane(b, geom=geo, plane_co=at_, plane_no=no, clear_outer=True)
    bmesh.ops.dissolve_degenerate(b, dist=.0008, edges=b.edges); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.0008); b.to_mesh(q); b.free(); q.shade_smooth(); r = q.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); c = np.empty(len(q.vertices) * 3, 'f'); q.vertices.foreach_get('co', c); r.data.foreach_set('vector', c); return g
def weights(o, W, bones): w = np.stack([W.get(b, np.zeros(len(o))) for b in bones], 1); return w / np.maximum(w.sum(1, keepdims=True), 1e-9)
def matrices(a, bones, f): bpy.context.scene.frame_set(f); return np.array([np.array(a.pose.bones[b].matrix @ a.data.bones[b].matrix_local.inverted()) for b in bones])
def skinned(p, w, M): q = np.c_[p, np.ones(len(p))]; return np.einsum('vb,bij,vj->vi', w, M[:, :3], q)
def groups(g, bones):
    w = np.zeros((len(g.data.vertices), len(bones))); at = {g.vertex_groups[b].index: i for i, b in enumerate(bones) if b in g.vertex_groups}
    for v in g.data.vertices:
        for e in v.groups:
            if e.group in at: w[v.index, at[e.group]] = e.weight
    return w / np.maximum(w.sum(1, keepdims=True), 1e-9)
def facets(co, faces):
    t = np.array([(f[0], f[i], f[i + 1]) for f in faces for i in range(1, len(f) - 1)]); return t
def normals(p, t): n = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); out = np.stack([np.bincount(t.ravel(), np.repeat(n[:, i], 3), len(p)) for i in range(3)], 1); return unit(out)
def drape(g, body_, co, W, a, hold, frames=30, settle=14, grow_=.05, bend=.25, clear=.006, sweeps=36, weight=9.81, thick=.004, solid=None, leash=.032, wind=None):
    """Cloth by position: the shell is carried by the bones, then its threads pull back to their length, it hangs, it never enters the body and never enters itself. `wind`: a push in place of the weight, in gusts across the cloth."""
    from scipy.sparse import csr_matrix, coo_matrix
    bones = [b.name for b in a.data.bones]; n = len(g.data.vertices); c = np.empty(n * 3, 'f'); g.data.vertices.foreach_get('co', c); c = c.reshape(-1, 3).astype('f8'); F = [tuple(p.vertices) for p in g.data.polygons]; w = groups(g, bones); wb = weights(co, W, bones); skip = [i for i, m in enumerate(body_.data.materials) if m.name.rsplit('_', 1)[-1] in ('Iris', 'Pupil', 'Cornea', 'Mouth', 'Tongue', 'Gums', 'Teeth')]
    T = facets(co, [tuple(p.vertices) for p in body_.data.polygons if p.material_index not in skip]); on = np.unique(T); h = np.clip(hold(c), 0, 1)
    E = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))]); E = np.unique(np.sort(E, 1), axis=0); X = np.array([d for f in F if len(f) == 4 for d in ((f[0], f[2]), (f[1], f[3]))]); A = graph(F, n); two = (A @ A).tocoo(); B = np.c_[two.row, two.col]; B = B[(two.row < two.col) & (two.data == 1)]   # two threads away in a straight line
    C = np.r_[E, X, B]; L = np.linalg.norm(c[C[:, 0]] - c[C[:, 1]], axis=1) * (1 + grow_); k = np.r_[np.ones(len(E)), np.full(len(X), .35), np.full(len(B), bend)]; m = len(C); G = csr_matrix((np.r_[np.ones(m), -np.ones(m)], (np.r_[np.arange(m), np.arange(m)], np.r_[C[:, 0], C[:, 1]])), shape=(m, n)); Gt = G.T.tocsr(); deg = np.maximum(np.asarray(abs(G).T @ k).ravel(), 1e-6)[:, None]; free = (1 - h)[:, None]; first = matrices(a, bones, 1); x = skinned(c, w, first); old = x.copy(); prev = x.copy(); near = None; tri = facets(c, F)
    for f in range(1, frames + settle + 1):
        M = matrices(a, bones, min(f, frames)); goal = skinned(c, w, M); b = skinned(co, wb, M); nb = normals(b, T); tree = near_tree(b[on]); v = (x - old) * .90; old = x.copy(); x = x + v * .5 + (goal - prev) * (.85 if f <= frames else 0) + (np.array([[0, 0, -weight]]) if wind is None else np.array([wind]) * weight * (1 + .9 * np.sin(x[:, :1] * 46 + x[:, 2:] * 31 + f * .9))) / 24 / 24 * .10; prev = goal
        if solid: x = solid(x)
        for s in range(sweeps):
            d = G @ x; l = np.linalg.norm(d, axis=1); e = (l - L) / np.maximum(l, 1e-9); e = np.where((np.arange(m) >= len(E) + len(X)) & (e > 0), 0, e); x = x - (Gt @ (d * (e * k)[:, None])) / deg * 1.25 * free; x = x + (goal - x) * h[:, None]; far = x - goal; l = np.linalg.norm(far, axis=1); x = goal + far * np.minimum(1, leash / np.maximum(l, 1e-9))[:, None]
            if s % 4 == 3 or s == sweeps - 1:
                dist, i = tree.query(x, k=3); i = on[i]; q = 1 / (dist + 1e-4); q /= q.sum(1, keepdims=True); nn = unit((nb[i] * q[..., None]).sum(1)); at = (b[i] * q[..., None]).sum(1); over = np.einsum('ij,ij->i', x - at, nn); push = np.where(dist[:, 0] < .06, np.maximum(clear - over, 0), 0); x = x + nn * push[:, None]
            if s % 12 == 5 and f > frames * .5:
                P = near_tree(x).query_pairs(thick, output_type='ndarray')
                if len(P): r = c[P[:, 0]] - c[P[:, 1]]; P = P[np.einsum('ij,ij->i', r, r) > (thick * 3) ** 2]
                if len(P): r = x[P[:, 0]] - x[P[:, 1]]; l = np.linalg.norm(r, axis=1); r = r / np.maximum(l, 1e-6)[:, None] * ((thick - l) * .5)[:, None]; cnt = np.maximum(np.bincount(P.ravel(), minlength=n), 1)[:, None]; x = x + np.stack([np.bincount(P[:, 0], r[:, j], n) - np.bincount(P[:, 1], r[:, j], n) for j in range(3)], 1) / cnt * free
    g.data.vertices.foreach_set('co', x.astype('f').ravel()); g.data.update(); return x

# ---- tailoring: everything that is sewn on the shell is found again on the draped cloth by where it was in the resting pose ----
FABRIC = os.environ.get('WWFABRIC', '/tmp/w/fabric')
class Cloth:
    def __init__(self, g, a):
        self.g, self.a = g, a; me = g.data; n = len(me.vertices); r = np.empty(n * 3, 'f'); me.attributes['rest'].data.foreach_get('vector', r); self.rest = r.reshape(-1, 3).astype('f8'); p = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', p); self.p = p.reshape(-1, 3).astype('f8'); self.F = [tuple(f.vertices) for f in me.polygons]; self.t = facets(self.p, self.F); self.n = normals(self.p, self.t); self.nr = normals(self.rest, self.t); self.tree = near_tree(self.rest)
    def at(self, q, k=4):
        """Where the point `q` of the resting garment is now, its normal and the way `along` it."""
        d, i = self.tree.query(q, k=k); w = 1 / (d + 1e-5); w /= w.sum(-1, keepdims=True); off = q - (self.rest[i] * w[..., None]).sum(-2); return (self.p[i] * w[..., None]).sum(-2) + off, unit((self.n[i] * w[..., None]).sum(-2))
    def front(self, x, z, s=-1): """The front (or the back) of the resting garment at x, z."""; k = self.nr[:, 1] * s > .2; from scipy.spatial import cKDTree; i = cKDTree(self.rest[k][:, [0, 2]]).query(np.c_[x, z])[1]; return np.c_[x, self.rest[k][i][:, 1], z]
    def patch(self, name, inside, out, look, thick=.0014, level=1, puff=0.):
        """A second layer on the cloth where `inside(rest, normal)`: a pocket, a hem, a flap."""
        k = inside(self.rest, self.nr); f = [t for t in self.F if all(k[v] for v in t)]; u = np.unique([v for t in f for v in t]); at = -np.ones(len(k), int); at[u] = np.arange(len(u)); m = D.meshes.new(name); m.from_pydata((self.p[u] + self.n[u] * out).tolist(), [], [[int(at[v]) for v in t] for t in f]); m.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', self.rest[u].astype('f').ravel()); m.attributes.new('restn', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', self.nr[u].astype('f').ravel()); m.shade_smooth(); return finish(name, m, look, thick, level)
def finish(name, m, look, thick=.0014, level=1):
    o = D.objects.new(name, m); bpy.context.scene.collection.objects.link(o); m.materials.append(look)
    if thick: s = o.modifiers.new('Thick', 'SOLIDIFY'); s.thickness = thick; s.offset = 1
    s = o.modifiers.new('Fine', 'SUBSURF'); s.levels = level; s.render_levels = level; return o
def rims(g):
    """The open edges of the cloth, each as one ring of points in order."""
    from collections import Counter, defaultdict
    c = Counter(tuple(sorted((f[i], f[(i + 1) % len(f)]))) for f in [tuple(p.vertices) for p in g.data.polygons] for i in range(len(f))); N = defaultdict(list)
    for (a, b), k in c.items():
        if k == 1: N[a].append(b); N[b].append(a)
    out, seen = [], set()
    for s in N:
        if s in seen: continue
        r, q = [s], N[s][0]; seen.add(s)
        while q not in seen: seen.add(q); r.append(q); q = next((x for x in N[q] if x not in seen), s)
        out.append(r)
    return [r for r in out if len(r) > 12]
def ring(p, n):
    """`n` evenly spaced, slightly smoothed points round a closed ring."""
    q = np.r_[p, p[:1]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, l[-1], n, endpoint=False); r = np.stack([np.interp(t, l, q[:, i]) for i in range(3)], 1)
    for _ in range(4): r = r * .5 + (np.roll(r, 1, 0) + np.roll(r, -1, 0)) * .25
    return r
def sheet(name, rows, look, thick=.0016, level=1, closed=True):
    """A surface through rings of points: a collar, a cuff, a hood."""
    k, n = len(rows), len(rows[0]); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n if closed else n - 1)]; m = D.meshes.new(name); m.from_pydata(np.concatenate(rows).tolist(), [], f); u = m.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); R = np.array(rows); run = np.cumsum(np.linalg.norm(np.diff(R.mean(0), axis=0, prepend=R.mean(0)[-1:]), axis=1)); up = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1))]
    u.data.foreach_set('vector', np.stack([np.tile(run, k), np.zeros(k * n), np.repeat(up, n)], 1).astype('f').ravel()); m.attributes.new('restn', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.tile([0, -1., 0], (k * n, 1)).astype('f').ravel()); m.shade_smooth(); return finish(name, m, look, thick, level)
def cloth_look(name, fabric, rgb, scale=.25, bump=1., worn=.25, rough=.0, sheen=.25, turn=False, keep=.0, seams=False, creased=1.):
    """A woven or knitted material: the weave from Poly Haven (CC0), our own colour, wear and dirt on top."""
    m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; L = t.links.new; b = N['Principled BSDF']
    def nd(k, **v):
        n = N.new('ShaderNode' + k)
        for a, x in v.items(): setattr(n, a, x)
        return n
    r = nd('Attribute', attribute_name='rest'); rn = nd('Attribute', attribute_name='restn'); sc = nd('VectorMath', operation='SCALE'); sc.inputs[3].default_value = 1 / scale; L(r.outputs['Vector'], sc.inputs[0]); sep = nd('SeparateXYZ'); L(sc.outputs[0], sep.inputs[0]); sn = nd('SeparateXYZ'); L(rn.outputs['Vector'], sn.inputs[0]); ab = [nd('Math', operation='ABSOLUTE') for _ in range(3)]
    for i in range(3): L(sn.outputs[i], ab[i].inputs[0])
    gt = nd('Math', operation='GREATER_THAN'); L(ab[0].outputs[0], gt.inputs[0]); L(ab[1].outputs[0], gt.inputs[1]); mx = nd('Mix', data_type='FLOAT'); L(gt.outputs[0], mx.inputs[0]); L(sep.outputs[0], mx.inputs[2]); L(sep.outputs[1], mx.inputs[3]); uv = nd('CombineXYZ'); L(mx.outputs[0], uv.inputs[1 if turn else 0]); L(sep.outputs[2], uv.inputs[0 if turn else 1])
    def pic(k, raw=True):
        q = next((os.path.join(FABRIC, fabric, k + e) for e in ('.jpg', '.png') if os.path.exists(os.path.join(FABRIC, fabric, k + e))), None)
        if not q: return None
        n = nd('TexImage', image=D.images.load(q, check_existing=True)); n.image.colorspace_settings.name = 'Non-Color' if raw else 'sRGB'; L(uv.outputs[0], n.inputs[0]); return n
    col, hi, ro = pic('col', False), pic('disp'), pic('rough'); bw = nd('RGBToBW'); L(col.outputs[0], bw.inputs[0]); px = np.empty(col.image.size[0] * col.image.size[1] * 4, 'f'); col.image.pixels.foreach_get(px); mean = float(px.reshape(-1, 4)[::97, :3].mean()); lin = mean ** 2.2
    big = nd('TexNoise'); big.inputs['Scale'].default_value = 7; big.inputs['Detail'].default_value = 8; big.inputs['Roughness'].default_value = .62; L(r.outputs['Vector'], big.inputs['Vector']); mr = nd('MapRange'); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = .35, .7, 1 - worn, 1 + worn * .8; L(big.outputs[0], mr.inputs[0])
    d = nd('Math', operation='DIVIDE'); L(bw.outputs[0], d.inputs[0]); d.inputs[1].default_value = max(lin, .01); e = nd('Math', operation='MULTIPLY'); L(d.outputs[0], e.inputs[0]); L(mr.outputs[0], e.inputs[1]); c = nd('VectorMath', operation='SCALE'); c.inputs[0].default_value = rgb; L(e.outputs[0], c.inputs[3]); L(c.outputs[0], b.inputs['Base Color'])
    # creases that the cloth solver is too coarse for, seams with their pucker, and the pale rubbed edge along them
    cr = nd('TexNoise'); cr.inputs['Scale'].default_value = 38; cr.inputs['Detail'].default_value = 5; cr.inputs['Distortion'].default_value = 1.6; L(r.outputs['Vector'], cr.inputs['Vector']); s0 = nd('SeparateXYZ'); L(r.outputs['Vector'], s0.inputs[0])
    def op(k, a, b_=None, c_=None):
        n = nd('Math', operation=k)
        for i, x in enumerate((a, b_, c_)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L(x, n.inputs[i])
        return n.outputs[0]
    def line(v, at, w): return op('EXPONENT', op('MULTIPLY', op('POWER', op('DIVIDE', op('SUBTRACT', v, at), w), 2.), -1.))
    ax = op('ABSOLUTE', s0.outputs[0]); inside = op('LESS_THAN', ax, .168); trunk_ = op('GREATER_THAN', s0.outputs[2], 1.02); wob = op('MULTIPLY_ADD', op('SUBTRACT', s0.outputs[2], 1.42), .22, .168)
    lines = [op('MULTIPLY', line(ax, wob, .0016), op('GREATER_THAN', s0.outputs[2], 1.27)), op('MULTIPLY', line(s0.outputs[2], 1.425, .0014), inside)] if seams else []
    seam = lines[0] if lines else None
    for x in lines[1:]: seam = op('MAXIMUM', seam, x)
    if seam is not None:
        near = op('MAXIMUM', op('MULTIPLY', line(ax, wob, .010), op('GREATER_THAN', s0.outputs[2], 1.27)), op('MULTIPLY', line(s0.outputs[2], 1.425, .010), inside)); st = op('GREATER_THAN', op('SINE', op('MULTIPLY', op('ADD', s0.outputs[2], s0.outputs[0]), 2 * math.pi / .0042)), -.2)
        tone = op('MULTIPLY', op('SUBTRACT', 1., op('MULTIPLY', seam, .62)), op('ADD', 1., op('MULTIPLY', near, .16))); L(op('MULTIPLY', e.outputs[0], tone), c.inputs[3])
    fold = nd('Bump'); fold.inputs['Strength'].default_value = .55; fold.inputs['Distance'].default_value = .0042 * creased; h_ = cr.outputs[0]
    if seam is not None: h_ = op('SUBTRACT', op('ADD', h_, op('MULTIPLY', op('MULTIPLY', near, cr.outputs[0]), .9)), op('MULTIPLY', seam, .55))
    L(h_, fold.inputs['Height']); L(fold.outputs[0], b.inputs['Normal'])
    if hi: bu = nd('Bump'); bu.inputs['Strength'].default_value = min(1, .75 * bump); bu.inputs['Distance'].default_value = .0014 * bump; L(hi.outputs[0], bu.inputs['Height']); L(fold.outputs[0], bu.inputs['Normal']); L(bu.outputs[0], b.inputs['Normal'])
    if ro: a_ = nd('Math', operation='ADD', use_clamp=True); a_.inputs[1].default_value = rough; L(ro.outputs[0], a_.inputs[0]); L(a_.outputs[0], b.inputs['Roughness'])
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = .45; b.inputs['Specular IOR Level'].default_value = .25; return m
def placket(z, look, wide=.0175):
    """Two welts of the garment's own cloth along both sides of a zip, so that it is sewn in and not laid on."""
    p, n, up, side = z
    for s in (-1, 1): sheet('Placket', [p + side * s * w + n * h for w, h in ((.0052, -.0008), (.0050, .0016), (.0072, .0027), (wide * .7, .0024), (wide, .0004), (wide + .002, -.0030))], look, .0010, 1, False)
def slider(z, look, i=-6):
    """The slider of the zip near its end, with the tab that hangs from it."""
    p, n, up, side = (q[i] for q in z); R = Matrix((side, up, n)).transposed().to_4x4()
    for name, at, size in (('Slider', p + n * .0022, (.0085, .0120, .0036)), ('Tab', p + n * .0048 - up * .0165, (.0052, .0200, .0012))): bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = name; o.data.transform(Matrix.Translation(Vector(at)) @ R @ Matrix.Diagonal((*size, 1))); o.data.materials.append(look); b = o.modifiers.new('b', 'BEVEL'); b.width = .0006; b.segments = 2
def metal(name, rgb=(.42, .38, .30), rough=.38): m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = rough; return m
def zipper(c, z0, z1, x, tape, teeth, pitch=.0032):
    """Two rows of teeth on two bands of tape, down the front of the draped cloth, and a slider with its tab."""
    z = np.arange(z0, z1, pitch); q = c.front(np.full(len(z), x), z); p, n = c.at(q)
    for _ in range(6): p[1:-1] = (p[:-2] + p[2:]) * .25 + p[1:-1] * .5; n[1:-1] = (n[:-2] + n[2:]) * .25 + n[1:-1] * .5; n = unit(n)
    up = unit(np.gradient(p, axis=0)); side = unit(np.cross(n, up)); from mathutils.bvhtree import BVHTree; skin_ = BVHTree.FromPolygons(c.p.tolist(), c.F); hits = [skin_.ray_cast(Vector(o + m_ * .055), Vector(-m_), .055)[3] for o, m_ in zip(p, n)]; lift = np.array([0. if h is None else .055 - h for h in hits]); w_ = 5; pad = np.pad(lift, w_, 'edge'); lift = np.max([pad[i:len(pad) - 2 * w_ + i] for i in range(2 * w_ + 1)], 0); [lift.__setitem__(slice(1, -1), (lift[:-2] + lift[2:]) * .25 + lift[1:-1] * .5) for _ in range(8)]  # the band rides over each crease instead of diving under it
    p = p + n * (.0032 + lift)[:, None]; v, f = [], []; box = np.array([(a, b, c_) for a in (-1, 1) for b in (-1, 1) for c_ in (-1, 1)]); quad = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for i in range(len(p)):
        s = 1 if i % 2 else -1; o = p[i] + side[i] * .0013 * s; k = len(v); v += [o + side[i] * a * .0021 + up[i] * b * .00095 + n[i] * c_ * .0011 for a, b, c_ in box]; f += [[k + j for j in t] for t in quad]
    m = D.meshes.new('Zip'); m.from_pydata([tuple(x_) for x_ in v], [], f); o = finish('Zip', m, teeth, 0, 0); o.modifiers.clear(); b = o.modifiers.new('b', 'BEVEL'); b.width = .0004; b.segments = 2
    rows = [p + side * w - n * .0016 for w in (-.0085, -.0055, -.0025, 0, .0025, .0055, .0085)]; t = sheet('ZipTape', rows, tape, .0008, 1, False); return o, t, (p, n, up, side)
