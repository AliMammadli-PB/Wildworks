"""Rock, coast, wood floor and fen of the island, from scans and photographs (Poly Haven: CC0) and our own shapes.
  python3 Tools/fetch_polyhaven.py && python3 Tools/fetch_ambientcg.py
  blender -b -P Art/blender/nature.py [-- names]
Writes Art/genesis/found/GX_<Name>.glb, as found.py does. The open side of a cliff looks along +X; its foot is a little under the origin."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from found import *
pieces.clear()

# ---- rock
def facing(o): # turns it so that it looks along +X
    f = np.empty(len(o.data.polygons) * 3, 'f'); a = np.empty(len(o.data.polygons), 'f'); o.data.polygons.foreach_get('normal', f); o.data.polygons.foreach_get('area', a); d = (f.reshape(-1, 3) * a[:, None]).sum(0); o.data.transform(Matrix.Rotation(-math.atan2(d[1], d[0]), 4, 'Z')); return o
def dug_in(o, reach, deep): # a scan of stones brings the sheet of ground they lay on; its edge stood out of any slope like a wall. Bent down: over the last `reach` metres it goes `deep` metres under its own foot
    from scipy.spatial import cKDTree
    n = len(o.data.vertices); V = np.empty(n * 3, 'f'); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); seen = {}
    for p in o.data.polygons:
        for k in p.edge_keys: seen[k] = seen.get(k, 0) + 1
    rim = np.array(sorted({v for k, c in seen.items() if c == 1 for v in k})); d, near = cKDTree(V[rim, :2]).query(V[:, :2], k=6); z = V[rim, 2][near].mean(1); t = np.clip(1 - d.min(1) / reach, 0, 1)
    V[:, 2] -= t * t * (3 - 2 * t) * np.maximum(z - V[:, 2].min(), 0) + t ** 1.6 * deep; o.data.vertices.foreach_set('co', V.ravel()); o.data.update(); return o
def fbm(P, size, octaves=4): # slow noise of -1..1 over points, in metres
    out, a, w = np.zeros(len(P)), 1., 0.
    for k in range(octaves):
        n = np.array([noise.noise(Vector(q)) for q in (P * 2 ** k / size + 17.3 * k).tolist()]); out += a * n * 1.6; w += a; a *= .5
    return np.clip(out / w, -1, 1)
@piece('ShoreRock1')
def f():
    # The sheet the stones lie on was bent down within 2.6 m: a smooth steep cloth hung round the stones, its picture running straight down it. Now it goes down over 5 m,
    # breaks into blocks on its way, and wears a real rock face there (Poly Haven rock_face_03), laid on from the sides, in the scan's own colours
    from scipy.spatial import cKDTree
    o = one('coast_rocks_03', 60000); me = o.data; n = len(me.vertices); z0 = min(v.co.z for v in me.vertices); old = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', old); old = old.reshape(-1, 3).copy()
    seen = {}
    for p in me.polygons:
        for k in p.edge_keys: seen[k] = seen.get(k, 0) + 1
    rim = np.array(sorted({v for k, c in seen.items() if c == 1 for v in k})); q, near = cKDTree(old[rim, :2]).query(old[:, :2], k=24); d = q[:, 0]
    d = d + .9 * fbm(old * (1, 1, 0), 3.4, 3) * np.clip(d / 1.5, 0, 1) * np.clip((6 - d) / 2, 0, 1)   # where it begins to fall wanders in and out by a metre
    t = np.clip(1 - d / 5., 0, 1); V = old.copy(); low = V[:, 2].min(); V[:, 2] -= t * t * (3 - 2 * t) * np.maximum(old[rim, 2][near].mean(1) - low, 0) + t ** 1.5 * 1.7
    flank = np.clip(t * 3.2, 0, 1) * np.clip(d / .5, 0, 1)   # broken rock, none at the very rim: it lies in the ground
    near = cKDTree(old[:, :2]).query(old[:, :2], k=160)[1]; stone = np.clip((old[:, 2] - np.percentile(old[near, 2], 25, axis=1) - .10) / .14, 0, 1); stone = stone[near[:, :24]].max(1)   # the stones that lie on it are moved whole, or they would be pulled out into leaves (each following its own top was tried: they stood on streaked columns)
    out = V[:, :2] - (V.min(0) + V.max(0))[:2] / 2; out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-6; r = np.random.default_rng(5)
    def blocks(size): # the face breaks into blocks: each stands out or back as one, and leans its own way
        lo, hi = V.min(0) - size, V.max(0) + size; k = int(np.prod((hi - lo) / size) * 1.6); P = r.uniform(lo, hi, (k, 3)); e = (1, 1, 1.7); own = cKDTree(P * e).query((V + .16 * size * fbm(V, size, 2)[:, None]) * e)[1]
        return r.uniform(-1, 1, k)[own] + ((V - P[own]) / size * r.uniform(-1.1, 1.1, (k, 3))[own]).sum(1)
    push = flank * (.32 * fbm(V, 5., 2) + (1 - stone) * (.17 * blocks(1.5) + .07 * blocks(.6))); V[:, :2] += out * push[:, None]; V[:, 2] += flank * (1 - stone) * .05 * blocks(.9)
    me.vertices.foreach_set('co', V.ravel()); me.update()
    wear = me.attributes.new('flank', 'FLOAT', 'POINT'); wear.data.foreach_set('value', (np.clip(t * 2.6 - .12, 0, 1) * (1 - .85 * stone)).astype('f'))
    put(o, (0, 0, -z0 * 100 - 6)); c = [sum(Vector(b)[i] for b in o.bound_box) / 8 for i in (0, 1)]; put(o, (-c[0] * 100, -c[1] * 100, 0))
    # one large pale stone hung down the bend of the bank like a tongue, the only one that caught the eye. It is out: what lies round it is drawn together over the place, broken as the rock beside it, and wears that rock
    from scipy.sparse import coo_matrix, diags
    from scipy.sparse.linalg import spsolve
    me.vertices.foreach_get('co', (co := np.empty(n * 3, 'f'))); co = co.reshape(-1, 3); far = np.linalg.norm((co - (2.95, .86, 1.05)) / (.95, .92, 1.1), axis=1); gone = far < 1.2; e = np.array([k for k in me.edge_keys])
    A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); L = (diags(np.asarray(A.sum(1)).ravel()) - A).tocsr()[gone]; laid = spsolve((L[:, gone]).tocsc(), -(L[:, ~gone] @ co[~gone])); V = co.copy(); V[gone] = laid; one_ = np.clip((1.2 - far) * 3, 0, 1)
    co = V - (one_ * .12)[:, None] * np.array((.80, .30, .42)); me.vertices.foreach_set('co', co.astype('f').ravel()); me.update()
    me.attributes.new('moss', 'FLOAT', 'POINT').data.foreach_set('value', (one_ * .8).astype('f')); had = np.empty(n, 'f'); me.attributes['flank'].data.foreach_get('value', had); me.attributes['flank'].data.foreach_set('value', np.maximum(had, one_).astype('f'))
    faced(o, 'ShoreRock1', 'rock_face_03', 3.4)
    # and over the bare place lie stones of the same scan, from two and a half metres along the bank, in their own colours
    import bmesh
    me.vertices.foreach_get('co', (at := np.empty(n * 3, 'f'))); at = at.reshape(-1, 3)
    def frame(c, r_):
        q = at[np.linalg.norm((at - c) / r_, axis=1) < 1]; m_ = q.mean(0); w = np.linalg.svd(q - m_, full_matrices=False)[2][2]; w = w * np.sign(w @ (.8, .3, .42)); a = np.cross((0, 0, 1.), w); a /= np.linalg.norm(a); return m_, np.stack([a, np.cross(w, a), w])
    here, there = np.array((2.95, .86, 1.05)), np.array((2.6, 3.3, 1.05)); (m1, R1), (m2, R2) = frame(here, 1.5), frame(there, 1.5); L_ = (at - m2) @ R2.T; reach = np.linalg.norm(L_[:, :2] / (1.25, 1.35), axis=1) + .14 * fbm(at, .5, 2); keep_ = (reach < 1) & (np.abs(L_[:, 2]) < 1)
    b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[v for v in b.verts if not keep_[v.index]], context='VERTS'); b.verts.ensure_lookup_table(); new_ = bpy.data.meshes.new('laid'); new_num = len(b.verts)
    for v in b.verts: l = R2 @ (np.array(v.co) - m2); e_ = np.linalg.norm(l[:2] / (1.25, 1.35)); l[2] += .10 - 1.0 * max(e_ - .66, 0) / .34; l[0] *= -1.12; l[1] = l[1] * .94 + .10; v.co = m1 + R1.T @ l   # its rim goes into the bank; seen as in a mirror, or one would find the same stones twice
    bmesh.ops.reverse_faces(b, faces=b.faces[:])
    b.to_mesh(new_); b.free(); new_.materials.append(me.materials[0]); more = bpy.data.objects.new('laid', new_); sc.collection.objects.link(more); more.matrix_world = o.matrix_world.copy()
    bpy.ops.object.select_all(action='DESELECT'); more.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join(); print('stones laid over the place:', new_num, 'points')
def faced(o, name, kind, wide, size=4096):
    """Bakes a photographed rock onto the part of a scan its attribute 'flank' names, to the unwrap the scan has: colour, normals, (occlusion, roughness, metal).
    kind: the rock, wide: metres of one picture of it. The colour stays the scan's at large: only what is finer than half a metre comes from the photograph"""
    m = o.data.materials[0]; t = m.node_tree; new, l = t.nodes.new, t.links.new; pics = {k: next(n for n in t.nodes if n.type == 'TEX_IMAGE' and n.image and k in (n.image.name + n.image.filepath).lower().replace('\\', '/').rsplit('/', 1)[-1]).image for k in ('_diff', '_nor', '_arm')}
    def small(im, k): # a picture blurred by making it small; read smoothly it gives the slow colour
        c = im.copy(); c.scale(k, k); c.pack(); return c
    def math_(op, a, b, clamp=False):
        n = new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, q in enumerate((a, b)): (setattr(n.inputs[i], 'default_value', q) if isinstance(q, (int, float)) else l(q, n.inputs[i]))
        return n.outputs[0]
    def vec(op, a, b):
        n = new('ShaderNodeVectorMath'); n.operation = op
        for i, q in enumerate((a, b)): (setattr(n.inputs[i], 'default_value', q) if isinstance(q, tuple) else l(q, n.inputs[i]))
        return n.outputs[0]
    def mix(f, a, b): n = new('ShaderNodeMix'); n.data_type = 'RGBA'; l(f, n.inputs[0]); l(a, n.inputs[6]); l(b, n.inputs[7]); return n.outputs[2]
    place = new('ShaderNodeMapping'); l(new('ShaderNodeNewGeometry').outputs['Position'], place.inputs['Vector']); place.inputs['Scale'].default_value = (1 / wide,) * 3
    def box(im): n = new('ShaderNodeTexImage'); n.image = im; n.projection = 'BOX'; n.projection_blend = .35; l(place.outputs[0], n.inputs['Vector']); return n.outputs['Color']
    def own(im): n = new('ShaderNodeTexImage'); n.image = im; n.interpolation = 'Cubic'; return n.outputs['Color']
    d = SRC / kind; load = lambda k, data: picture(d / f'{kind}_{k}.jpg', data=data); colour, arm = load('Diffuse', False), load('arm', True)
    a = np.empty(len(colour.pixels), 'f'); colour.pixels.foreach_get(a); lin = a.reshape(-1, 4)[:, :3]; lin = np.where(lin < .04045, lin / 12.92, ((lin + .055) / 1.055) ** 2.4); mean = float(lin.mean())
    at = new('ShaderNodeAttribute'); at.attribute_name = 'flank'; grey = new('ShaderNodeRGBToBW'); l(box(colour), grey.inputs[0]); rel = math_('DIVIDE', grey.outputs[0], mean)
    w = math_('ADD', at.outputs['Fac'], math_('MULTIPLY', math_('MULTIPLY', math_('SUBTRACT', rel, 1.), .5), math_('MULTIPLY', math_('MULTIPLY', at.outputs['Fac'], math_('SUBTRACT', 1., at.outputs['Fac'])), 4.)), True)   # its edge follows the stone's own pits
    slow = own(small(pics['_diff'], 128)); hue = new('ShaderNodeVectorMath'); hue.operation = 'SCALE'; l(slow, hue.inputs[0]); l(math_('POWER', rel, 1.15), hue.inputs['Scale'])
    col = mix(w, own(pics['_diff']), hue.outputs[0]); green = new('ShaderNodeAttribute'); green.attribute_name = 'moss'; dim = new('ShaderNodeMix'); dim.data_type = 'RGBA'; dim.blend_type = 'MULTIPLY'; l(green.outputs['Fac'], dim.inputs[0]); l(col, dim.inputs[6]); dim.inputs[7].default_value = (.42, .40, .27, 1); col = dim.outputs[2]; rough = mix(w, own(pics['_arm']), box(arm))
    nm = new('ShaderNodeNormalMap'); l(own(pics['_nor']), nm.inputs['Color']); fine = new('ShaderNodeRGBToBW'); l(box(small(colour, 768)), fine.inputs[0]); high = fine.outputs[0]; bump = new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .9; bump.inputs['Distance'].default_value = .16; l(high, bump.inputs['Height'])
    nn = new('ShaderNodeMix'); nn.data_type = 'VECTOR'; l(w, nn.inputs[0]); l(nm.outputs[0], nn.inputs[4]); l(bump.outputs[0], nn.inputs[5])
    out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); shine = new('ShaderNodeEmission'); body = new('ShaderNodeBsdfDiffuse'); l(nn.outputs[1], body.inputs['Normal'])
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; sc.cycles.samples = 1; made = {}
    for k, q in (('Color', col), ('Normal', None), ('Arm', rough)):
        im = made[k] = bpy.data.images.new(f'T_{name}_{k}', size, size)
        if k != 'Color': im.colorspace_settings.name = 'Non-Color'
        to = new('ShaderNodeTexImage'); to.image = im; t.nodes.active = to
        if q: l(q, shine.inputs['Color']); l(shine.outputs[0], out.inputs['Surface']); bpy.ops.object.bake(type='EMIT', margin=8)
        else: l(body.outputs[0], out.inputs['Surface']); bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', margin=8)
        im.pack()
    s = surface(name, made['Color'], made['Normal'], made['Arm']); o.data.materials.clear(); o.data.materials.append(s); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
def rock(kind, tris, pick=None, size=1., cliff=False, sink=.03, rim=None):
    o = one(kind, tris, pick=pick); cliff and facing(o)
    if rim: # its height is counted from where the ground was
        z0 = min(v.co.z for v in o.data.vertices); dug_in(o, *rim); put(o, (0, 0, -z0 * 100 - 6)); c = [sum(Vector(b)[i] for b in o.bound_box) / 8 for i in (0, 1)]; put(o, (-c[0] * 100, -c[1] * 100, 0)); put(o, size=size); return
    put(middle(o, (.5, .5, sink)), (0, 0, 0), (0, 0, 0), size)
for name, a in dict(SeaCliff1=('coastal_cliff_01', 90000), SeaCliff2=('coastal_cliff_02', 90000), SeaCliff3=('coastal_cliff_04', 120000), RockCliff=('namaqualand_cliff_02', 60000)).items(): pieces[name] = lambda a=a: rock(*a, cliff=True)
for name, a in dict(ShoreRock2=('coast_rocks_05', 24000, None, 1., False, .03, (.55, .5)), Rubble1=('coast_land_rocks_02', 40000, None, 1., False, .03, (1.1, .75)), Rubble2=('coast_land_rocks_03', 40000, None, 1., False, .03, (1.1, .75)), Rubble3=('sand_rocks_small_01', 24000, None, 1., False, .03, (.6, .4)), RootGround1=('pine_roots', 12000, 'pine_roots_a'), RootGround2=('pine_roots', 12000, 'pine_roots_b'), ).items(): pieces[name] = lambda a=a: rock(*a)
for c in 'abcd': pieces['BarkBit' + c.upper()] = lambda c=c: rock('bark_debris_01', 700, 'bark_debris_01_' + c)

# ---- the fen
def straw(name, low, high, n=512): # blades side by side: pale at the foot, streaked along
    k = name + 'pic'
    if k not in mats:
        r = np.random.default_rng(len(name)); s = np.repeat(np.convolve(r.random(n), np.ones(5) / 5, 'same')[None], n, 0); t = np.linspace(1, 0, n)[:, None]; g = r.random((n // 8, n // 8)).repeat(8, 0).repeat(8, 1) * .12
        c = (np.array(low) * (1 - t[..., None]) + np.array(high) * t[..., None]) * (.72 + .5 * s + g)[..., None]; a = np.ones((n, n, 4), 'f'); a[..., :3] = np.clip(c, 0, 1); im = bpy.data.images.new('T_' + name, n, n); im.pixels.foreach_set(a[::-1].ravel()); im.pack(); mats[k] = surface(name, im, k=.75)
    return mats[k]
def blade(foot, way, long, wide, bend, mat, seg=4): # a ribbon that bows over; two sided by its folded back
    foot = Vector(foot); way = Vector((*Vector(way)[:2], 0)).normalized(); side = Vector((-way.y, way.x, 0)); V, F, uv = [], [], []; u0 = random.random() * .9
    p, a = foot, rnd(.02, .16)
    for i in range(seg + 1):
        t = i / seg; w = wide * (1 - t ** 2.2) * .5 + .05; V += [p - side * w, p + side * w]; a += bend / seg * (.3 + 1.4 * t); p = p + (Vector((0, 0, 1)) * cos(a) + way * sin(a)) * long / seg
    for i in range(seg): F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)); uv += [(u0, i / seg), (u0 + .06, i / seg), (u0 + .06, (i + 1) / seg), (u0, (i + 1) / seg)]
    mat.use_backface_culling = False; o = mesh('blade', V, F, mat, uv); parts.append(o)
def reeds(n, h, heads, spread=42, low=(.52, .46, .26), high=(.36, .44, .17)):
    green_, brown = straw('Reed', low, high), once_('head', lambda: flat('ReedHead', (.10, .045, .018), .95))
    for _ in range(n): a, q = rnd(0, 6.28), spread * math.sqrt(random.random()); b = a + rnd(-1.2, 1.2); blade((q * cos(a), q * sin(a), -4), (cos(b), sin(b), 0), h * rnd(.55, 1.05), rnd(1.6, 2.8), rnd(.15, 1.3), green_)
    for _ in range(heads):
        a, q = rnd(0, 6.28), spread * .8 * math.sqrt(random.random()); x, y = q * cos(a), q * sin(a); l = rnd(-9, 9), rnd(-9, 9); H = h * rnd(.95, 1.2); way = path((x, y, -4), (x + l[0] * .3, y + l[1] * .3, H * .5), (x + l[0], y + l[1], H), n=2); pipe(way, lambda t: .55 - .25 * t, green_, 4, (.05, 200)); e = Vector((x + l[0], y + l[1], H)); d = (way[-1] - way[-2]).normalized(); pipe([e - d * 21, e - d * 20, e - d * 5, e - d * 4], lambda t: .5 if t in (0, 1) else 1.45, brown, 7, (.3, 20))
def once_(k, make):
    if k not in mats: mats[k] = make()
    return mats[k]
pieces['Reeds1'] = lambda: reeds(70, 185, 9); pieces['Reeds2'] = lambda: reeds(46, 150, 5, 30); pieces['Reeds3'] = lambda: reeds(90, 210, 14, 60)
@piece('Tussock')
def f(): # a hummock of bog grass
    m = straw('Sedge', (.40, .33, .17), (.44, .42, .17)); mud = ph('brown_mud_03', (.6, .55, .45)); lump(lambda d: Vector((d.x * 21, d.y * 20, max(-.2, d.z) * 17)) + d * 2.5 * noise.noise(d * 3), mud, (14, 8), 1)
    for _ in range(150): a, q = rnd(0, 6.28), 19 * math.sqrt(random.random()); blade((q * cos(a), q * sin(a), 15 - q * q * .035), (cos(a + rnd(-.5, .5)), sin(a + rnd(-.5, .5)), 0), rnd(32, 62), rnd(.7, 1.3), .5 + q * .09 + rnd(-.2, .3), m, 3)
def dead(seed, tall, r, lean): # a tree that died standing: bark gone, the top snapped, stubs of branches
    random.seed(seed); grey = once_('grey', lambda: ph('bark_brown_02', (1.15, 1.12, 1.1), .75)); wood = once_('split', lambda: ph('weathered_planks', (1.2, 1.12, 1.), .3)); way = path((0, 0, -30), (rnd(-6, 6), rnd(-6, 6), tall * .3), (lean * .4 + rnd(-10, 10), rnd(-14, 14), tall * .65), (lean, rnd(-20, 20), tall), n=6); n = len(way)
    R = lambda t: r * (1.0 - .55 * t) * (1 + 1.1 * max(0, .13 - t) / .13 * .8); pipe(way, R, grey, 14, (2., 90), wood, lumps=.22); top = way[-1]
    for i in range(9): a = i * .7 + rnd(-.2, .2); q = R(1) * .72; pipe([top + Vector((cos(a) * q, sin(a) * q, -8)), top + Vector((cos(a) * q * 1.05, sin(a) * q * 1.05, rnd(8, 48)))], lambda t: R(1) * .34 * (1 - t) + .2, wood, 4, (.2, 60))   # splinters
    for i in range(int(tall / 42)):
        t = rnd(.28, .96); p = way[int(t * (n - 1))]; a = i * 2.4 + rnd(-.5, .5); L = rnd(25, 150) * (1.15 - t * .7); d = Vector((cos(a), sin(a), 0)); b = path(p, p + d * L * .5 + Vector((0, 0, rnd(-6, 12))), p + d * L + Vector((rnd(-10, 10), rnd(-10, 10), rnd(-30, 14))), n=3); br = R(t) * rnd(.18, .34); pipe(b, lambda s, br=br: br * (1 - .75 * s), grey, 6, (.6, 60), lumps=.25)
        if L > 85: q = b[3]; c = a + rnd(.5, .9) * random.choice((-1, 1)); pipe([q, q + Vector((cos(c), sin(c), rnd(-.3, .2))) * L * .35], lambda s, br=br: br * .5 * (1 - .8 * s), grey, 5, (.4, 60), lumps=.2)
    for i in range(5): a = i * 1.26 + rnd(-.3, .3); pipe(path((cos(a) * r * .8, sin(a) * r * .8, 26), (cos(a) * r * 2.1, sin(a) * r * 2.1, 6), (cos(a) * r * 4, sin(a) * r * 4, -14), n=3), lambda t: r * .42 * (1 - .8 * t), grey, 7, (.8, 70), lumps=.3)
for i, a in enumerate(((5, 640, 17, 60), (9, 430, 21, -40), (13, 820, 15, 110))): pieces[f'DeadTree{i + 1}'] = lambda a=a: dead(*a)

# ---- the floor of the wood: clumps that share one picture. Leaves are cut out along their outline, so nothing has to be masked
SHEET = ['fern_02', 'shrub_sorrel_01', 'moss_01', 'LeafSet001', 'bark_debris_01', 'dry_branches_medium_01', 'bark_brown_02', 'weed_plant_02']   # four across, two down, a thousand dots each
def sheet_file(name, kind): # kind: diff nor_gl arm alpha
    if name == 'LeafSet001': return SRC / name / ('LeafSet001_1K-JPG_' + dict(diff='Color', nor_gl='NormalGL', arm='Roughness', alpha='Opacity')[kind] + '.jpg')
    if name == 'bark_brown_02': return SRC / name / f"bark_brown_02_{'Diffuse' if kind == 'diff' else kind}.jpg"
    return next((SRC / name / 'textures').glob(f'*_{kind}_1k.*'))
def floor():
    from PIL import Image
    def make():
        got = {}
        for kind in ('diff', 'nor_gl', 'arm'):
            S = Image.new('RGB', (4096, 2048))
            for i, n in enumerate(SHEET):
                im = Image.open(sheet_file(n, kind)).convert('RGB').resize((1024, 1024), Image.LANCZOS)
                gain = dict(LeafSet001=(.86, .60, .36), fern_02=(1.05, 1.0, .85), bark_brown_02=(1.05, .9, .78)).get(n) if kind == 'diff' else None
                if gain: im = Image.merge('RGB', [c.point(lambda v, g=g: min(255, int(v * g))) for c, g in zip(im.split(), gain)])
                S.paste(im, (i % 4 * 1024, i // 4 * 1024))
            p = SRC / 'made'; p.mkdir(exist_ok=True); got[kind] = p / f'undergrowth_{kind}.jpg'; S.save(got[kind], quality=93, subsampling=0)
        m = surface('Undergrowth', picture(got['diff']), picture(got['nor_gl'], data=True), picture(got['arm'], data=True)); m.use_backface_culling = False; return m
    return once_('floor', make)
def on_sheet(name, u, v): i = SHEET.index(name); return ((i % 4 + u) / 4, 1 - (i // 4 + 1 - v) / 2)
def cuts(name, most, fine=2.2): # the outlines in a picture of leaves, each as (points, triangles), 0..1 in the picture; fine: dots an outline may be off
    import cv2
    from mathutils.geometry import delaunay_2d_cdt
    if (name, most) not in mats:
        a = cv2.imread(str(sheet_file(name, 'alpha')), 0); a = cv2.resize(a, (1024, 1024)); a = cv2.morphologyEx((a > 110).astype('u1'), cv2.MORPH_OPEN, np.ones((3, 3), 'u1')); out = []
        for c in cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
            x, y, w, h = cv2.boundingRect(c)
            if cv2.contourArea(c) < 900 or max(w, h) < 60 or cv2.contourArea(c) > 160000: continue
            q = cv2.approxPolyDP(c, fine, True)[:, 0]; pts = [Vector((float(p[0]), float(p[1]))) for p in q]; n = len(pts); ys = np.arange(y + 12, y + h - 8, max(14, h / 9)); mid = []
            for yy in ys: # some points inside, so that a long leaf can bend
                row = np.flatnonzero(a[int(yy), x:x + w]); row.size and mid.append(Vector((float(x + row.mean()), float(yy))))
            V, _, F, *_ = delaunay_2d_cdt(pts + mid, [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-4); V = [(v.x / 1024, 1 - v.y / 1024) for v in V]; out.append((V, [tuple(f) for f in F]))
        mats[name, most] = sorted(out, key=lambda o: -max(p[1] for p in o[0]))[:most] if most else out
    return mats[name, most]
def lay_cut(name, cut, foot, way, up, long, curl=0., cup=0., flip=False, middle_=False): # a cut-out from its foot along way
    V, F = cut; xs, ys = [p[0] for p in V], [p[1] for p in V]; y0, y1 = min(ys), max(ys); low = [p[0] for p in V if p[1] < y0 + (y1 - y0) * .12]; cx = sum(xs) / len(xs) if middle_ else sum(low) / len(low); k = long / max(y1 - y0, .01)
    way, up = Vector(way).normalized(), Vector(up); side = way.cross(up).normalized(); up = side.cross(way); P = []
    if middle_: k = long / max(max(xs) - min(xs), y1 - y0)
    for x, y in V:
        t = (y - ((y0 + y1) / 2 if middle_ else y0)) * k; s = (x - cx) * k * (-1 if flip else 1); a = curl * t / long; u = t / long
        P.append(Vector(foot) + way * (t * cos(a * .6)) - up * (t * sin(a * .6)) + side * s - up * abs(s) ** 1.5 * cup)
    parts.append(mesh('cut', P, F, floor(), [on_sheet(name, *V[i]) for f in F for i in f]))
def onto(objs, name): # a scan that uses a picture of the sheet
    for o in objs:
        for u in o.data.uv_layers[0].data: u.uv = on_sheet(name, u.uv[0] % 1, u.uv[1] % 1)
        o.data.materials.clear(); o.data.materials.append(floor()); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
        if o not in parts: parts.append(o)
def patch(r): a, q = rnd(0, 6.28), r * math.sqrt(random.random()); return q * cos(a), q * sin(a)
def litter(n, r):
    for _ in range(n):
        x, y = patch(r); a = rnd(0, 6.28); L = cuts('LeafSet001', 0, 5); lay_cut('LeafSet001', random.choice(L), (x, y, rnd(.6, 2.2)), (cos(a), sin(a), rnd(-.15, .3)), (rnd(-.4, .4), rnd(-.4, .4), 1), rnd(4.5, 7.5), rnd(-.9, 1.4), rnd(-.05, .12), middle_=True)
def twig(r, tris=180):
    got = scan('dry_branches_medium_01', random.choice('abc').join(('dry_branches_medium_01_', '')), tris=tris)
    for o in got: middle(o); d = o.dimensions; k = rnd(28, 48) / (max(d) * 100); x, y = patch(r); put(o, (x, y, min(d) * 50 * k + .4), (0 if d.z < max(d) else pi / 2, 0, rnd(0, 6.28)), k)
    onto(got, 'dry_branches_medium_01')
def barkbit(r, size=1., tris=260):
    got = scan('bark_debris_01', 'bark_debris_01_' + random.choice('abcd'), tris=tris)
    for o in got: x, y = patch(r); put(middle(o, (.5, .5, .15)), (x, y, 0), (rnd(-.1, .1), rnd(-.1, .1), rnd(0, 6.28)), size * rnd(.55, .85))
    onto(got, 'bark_debris_01')
def cone(x, y): # a fir cone on its side
    a = rnd(0, 6.28); d, L, z = Vector((cos(a), sin(a), rnd(-.1, .1))).normalized(), rnd(7, 11), 1.7; u = d.orthogonal().normalized(); w = d.cross(u); V, F, uv = [], [], []; j = rnd(0, .7)
    for i in range(58):
        t = i / 58; b = i * 2.399; R = 1.75 * sin(pi * min(1, .16 + .80 * t)) ** .7; o = u * cos(b) + w * sin(b); s = d.cross(o); c = Vector((x, y, z)) + d * (t - .5) * L; h = .95 * (.6 + .6 * sin(pi * t)); q = [c + o * R * .55 - s * h * .5, c + o * R * .55 + s * h * .5, c + o * R * 1.12 + d * 1.05 + s * h * .45, c + o * R * 1.2 + d * 1.5, c + o * R * 1.12 + d * 1.05 - s * h * .45]
        n = len(V); V += q; F.append((n, n + 1, n + 2, n + 3, n + 4)); e = j + (i % 6) * .04; uv += [on_sheet('bark_brown_02', e + p, .1 + r) for p, r in ((0, 0), (.05, 0), (.05, .06), (.025, .09), (0, .06))]
    parts.append(mesh('cone', V, F, floor(), uv, False))
def fern_(n):
    ox, oy = rnd(-4, 4), rnd(-4, 4); F = [c for c in cuts('fern_02', 0, 1.7) if max(p[1] for p in c[0]) - min(p[1] for p in c[0]) > .35]
    for i in range(n): a = i * 2.399 + rnd(-.3, .3); t = i / n; lift = 1.7 - 1.0 * t; r = 1 + 3 * t; lay_cut('fern_02', random.choice(F), (ox + r * cos(a), oy + r * sin(a), 1), (cos(a), sin(a), lift), (-cos(a) * .6, -sin(a) * .6, 1), rnd(38, 56) * (.8 + .3 * t), rnd(.75, 1.2), .02, random.random() < .5)
    litter(14, 34); twig(24); twig(26)
def moss_(n):
    M = [c for c in cuts('moss_01', 0, 8.) if max(p[1] for p in c[0]) - min(p[1] for p in c[0]) < .32]; hum = [(*patch(16), rnd(8, 14), rnd(3, 7)) for _ in range(3)]
    for _ in range(n):
        x, y = (lambda h: (h[0] + patch(h[2])[0], h[1] + patch(h[2])[1]))(random.choice(hum)); z = max(0, max(h[3] * (1 - ((x - h[0]) ** 2 + (y - h[1]) ** 2) / h[2] ** 2 / 1.6) for h in hum)); a = rnd(0, 6.28); lay_cut('moss_01', random.choice(M), (x, y, z - 1.8), (cos(a) * .7, sin(a) * .7, 1), (cos(a + 1.5), sin(a + 1.5), 0), rnd(3.6, 6.2), rnd(0, .7))
    barkbit(22, 1.1, 400); barkbit(26, 1., 300); litter(7, 28)
def twigs_(n): [twig(24, 260) for _ in range(n)]; [cone(*patch(27)) for _ in range(6)]; [barkbit(27, .6, 160) for _ in range(3)]; litter(12, 32)
def sorrel_(n):
    S = cuts('shrub_sorrel_01', 0, 2.5); wide = lambda c, k: max(p[k] for p in c[0]) - min(p[k] for p in c[0]); right = lambda c: sum(p[0] for p in c[0]) / len(c[0]) > .5 > sum(p[1] for p in c[0]) / len(c[0])
    whole = [c for c in S if wide(c, 0) > .3 and wide(c, 1) > .3]; bloom, trefoil = [c for c in whole if right(c)], [c for c in whole if not right(c)]
    for i in range(n):
        x, y = patch(24); h = rnd(4, 12); a = rnd(0, 6.28); q = (x + 3 * cos(a), y + 3 * sin(a), h); o = pipe([(x, y, -1), (x + cos(a), y + sin(a), h * .55), q], .13, floor(), 3, (.02, 60)); [setattr(u, 'uv', on_sheet('shrub_sorrel_01', .3, .08)) for p in parts[-3:] if p.data.uv_layers for u in p.data.uv_layers[0].data]
        w = bloom if bloom and i % 9 == 4 else trefoil; lay_cut('shrub_sorrel_01', random.choice(w), q, (cos(a), sin(a), .05), (rnd(-.35, .35), rnd(-.35, .35), 1), rnd(5, 8.5), rnd(-.3, .3), .035, middle_=True)
    litter(13, 32); twig(26)
for i in range(3):
    for name, make in (('FernClump', lambda i=i: fern_((13, 9, 17)[i])), ('MossClump', lambda i=i: moss_((150, 110, 190)[i])), ('TwigClump', lambda i=i: twigs_((5, 4, 7)[i])), ('SorrelClump', lambda i=i: sorrel_((38, 26, 52)[i]))): pieces[name + str(i + 1)] = make

# ---- small things: grass for the meadow, stones, what lies on the shore and in the dry land
def among(kind, picks, tris, spot, size, foot=0., tilt=.12):
    """One piece of a scan, set down at spot (cm); all pieces of a scan share one material"""
    for o in scan(kind, random.choice(picks), tris=tris)[:1]: m = once_(kind, lambda: o.data.materials[0]); o.data.materials.clear(); o.data.materials.append(m); put(middle(o, (.5, .5, foot)), (*spot, 0), (rnd(-tilt, tilt), rnd(-tilt, tilt), rnd(0, 6.28)), size)
def tuft(n, h, r, heads, dry): # meadow grass: thin blades that fan out and bow, last year's among them, a few stalks in seed
    fresh, old = straw('MeadowBlade', (.36, .38, .17), (.20, .33, .085)), straw('MeadowOld', (.42, .36, .22), (.62, .54, .34)); hub = [patch(r * .6) for _ in range(3)]
    for i in range(n): x, y = random.choice(hub); a, q = rnd(0, 6.28), r * .45 * math.sqrt(random.random()); b = a + rnd(-.8, .8); o = i < n * dry; blade((x + q * cos(a), y + q * sin(a), -2), (cos(b), sin(b), 0), h * rnd(.4, 1.) * (.7 if o else 1), rnd(.35, .75), rnd(.5, 2.1) + (.7 if o else 0), old if o else fresh, 4)
    for _ in range(heads):
        x, y = random.choice(hub); a = rnd(0, 6.28); H = h * rnd(1.05, 1.5); l = rnd(3, 11); way = path((x, y, -2), (x + l * .3 * cos(a), y + l * .3 * sin(a), H * .55), (x + l * cos(a), y + l * sin(a), H), n=3); pipe(way, lambda t: .12 - .05 * t, old, 3, (.02, 90)); e, d = way[-1], (way[-1] - way[-2]).normalized()
        for k in range(16): c = k * 2.4; u = d.orthogonal().normalized(); w = d.cross(u); o = u * cos(c) + w * sin(c); f = e - d * (k * .62); L = 1.5 + .9 * sin(pi * k / 16); s_ = d.cross(o) * .22; m_ = f + o * .35 + d * .5; parts.append(mesh('seed', [f, m_ + s_, f + o * .55 + d * L, m_ - s_], [(0, 1, 2, 3)], old, [(.3, .4), (.32, .5), (.3, .6), (.28, .5)]))
for i, a in enumerate(((70, 34, 9, 5, .2), (95, 26, 14, 3, .3), (55, 44, 8, 8, .25), (110, 18, 17, 0, .35), (120, 38, 16, 9, .3))): pieces[f'MeadowTuft{i + 1}'] = lambda a=a: tuft(*a)
def stones(n, r, big): # a few that rolled together: the largest first, the others against it
    laid = []
    for i in range(n):
        k = big * (1 if not i else rnd(.28, .7)); R = k * 5.2
        for _ in range(60):
            x, y = patch(r) if i else (0, 0)
            if all(math.hypot(x - a, y - b) > (R + c) * .85 for a, b, c in laid): break
        laid.append((x, y, R)); among('namaqualand_stones_01', tuple(f'stones_01_{c}' for c in 'abcde'), int(760 if not i else 420), (x, y), k, .30, .25)
for i, a in enumerate(((6, 26, 2.2), (8, 34, 1.7), (5, 40, 3.2), (9, 22, 1.2))): pieces[f'StoneGroup{i + 1}'] = lambda a=a: stones(*a)
def lies(kind, tris, pick=None): o = one(kind, tris, pick=pick); put(o, rot=(pi / 2, 0, 0)); o.data.update(); bpy.context.view_layer.update(); middle(o, (.5, .5, .12))
pieces['Shell'] = lambda: rock('lambis_shell', 1100, sink=.12)
for i, c in enumerate('ab'): pieces[f'DryLeaf{i + 1}'] = lambda c=c: lies('dry_quiver_leaf', 2400, 'leaf_' + c)
pieces['DryBranch'] = lambda: lies('dead_quiver_branch_02', 3000)
def tussock(seed, n, h, r, dead_):
    random.seed(seed); m, old = straw('Sedge', (.40, .33, .17), (.44, .42, .17)), straw('SedgeOld', (.36, .29, .17), (.58, .50, .33)); mud = ph('brown_mud_03', (.6, .55, .45)); lump(lambda d: Vector((d.x * r, d.y * r * .9, max(-.2, d.z) * h)) + d * 2.5 * noise.noise(d * 3), mud, (14, 8), 1)
    for i in range(n): a, q = rnd(0, 6.28), r * .9 * math.sqrt(random.random()); hang = i < n * dead_; blade((q * cos(a), q * sin(a), h * .88 - q * q * .035), (cos(a + rnd(-.5, .5)), sin(a + rnd(-.5, .5)), 0), rnd(26, 46) if hang else rnd(32, 66), rnd(.7, 1.3), (1.5 if hang else .4) + q * .09 + rnd(-.2, .4), old if hang else m, 3)
pieces['Tussock2'] = lambda: tussock(4, 130, 12, 16, .35); pieces['Tussock3'] = lambda: tussock(8, 210, 23, 25, .5)
def broken(n, h, heads, spread, share): # a stand the wind has been in: some stalks snapped, their ends down
    reeds(n, h, heads, spread); g = straw('ReedOld', (.42, .35, .22), (.60, .52, .34))
    for _ in range(int(n * share)):
        x, y = patch(spread); a = rnd(0, 6.28); H = h * rnd(.25, .5); d = Vector((cos(a), sin(a), 0)); k = Vector((x, y, H)) + d * rnd(3, 10); pipe([Vector((x, y, -4)), k], .5, g, 4, (.05, 200)); pipe([k, k + d * h * rnd(.3, .45) + Vector((0, 0, -H * rnd(.6, .98)))], lambda t: .5 - .3 * t, g, 4, (.05, 200))
pieces['Reeds4'] = lambda: broken(55, 170, 6, 44, .45); pieces['Reeds5'] = lambda: broken(38, 130, 3, 34, .8)

if __name__ == '__main__': run(tuple(pieces))
