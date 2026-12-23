"""The three friends as they fly and jump: the library's people (Art/blender/people.py) in a harness with a pack on the back and a headset. The harness is laid on each body and goes with its bones.
  python Art/blender/riders.py [-- Eli Nigar Rauf]      writes Art/film/Rider<Name>.blend. They look to +X, feet at 0, metres; film.py hangs them on its figures' bones."""
import sys
import cv2
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import film
from film import *
from film import laid, band, slide, clasp, dee, spot as place_on, webbing, steel, eyelet, tree, on, cloth, plastic, metal, once_, part, rbox, pipe, lump, path
from mathutils.kdtree import KDTree
SIZE = .95   # the plane was built round smaller people
def load(name):
    with bpy.data.libraries.load(str(FILM / f'People{name}.blend')) as (have, want): want.objects = list(have.objects)
    body, arm = bpy.data.objects[name], bpy.data.objects[name + '_Bones']; [sc.collection.objects.link(o) for o in (body, arm)]
    for b in arm.pose.bones: b.matrix_basis = Matrix()
    bpy.context.view_layer.update(); turn = Matrix.Scale(SIZE, 4) @ Matrix.Rotation(pi / 2, 4, 'Z'); B, A_ = turn @ body.matrix_world, turn @ arm.matrix_world; body.parent = None; body.matrix_world = Matrix(); arm.matrix_world = Matrix(); body.data.transform(B); arm.data.transform(A_); arm.location = arm.rotation_euler = (0, 0, 0); arm.scale = body.scale = (1, 1, 1); body.location = body.rotation_euler = (0, 0, 0); arm.rotation_mode = 'XYZ'; bpy.context.view_layer.update()
    skin_deep(body); worn(body, arm, name); body.parent = arm; return body, arm
def waves(P, step, seed, n=7):   # a soft unevenness in space, about -1 to 1; step: how far from one fold to the next, metres
    g = np.random.default_rng(seed); d = g.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; return (np.sin(P @ (d * g.uniform(.7, 1.4, (n, 1))).T * 2 * pi / step + g.uniform(0, 6.28, n)) * g.uniform(.5, 1, n)).sum(1) / n ** .5
fold = lambda a: (.5 + .5 * np.sin(a)) ** 1.8 - .38   # a sharp crest, a wide valley
def worn(body, arm, name):
    """Cloth that has been worn: the sleeves lie in folds where the elbow bends, are drawn from shoulder to elbow and stand in rings over the cuff; so do trousers at the knee and coats under the arm"""
    bpy.context.view_layer.objects.active = body; bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); arm_ = [m for m in body.modifiers if m.type == 'ARMATURE']; [body.modifiers.remove(m) for m in list(body.modifiers)]; m = body.modifiers.new('Fine', 'SUBSURF'); m.levels = 2; bpy.ops.object.modifier_apply(modifier='Fine'); me = body.data; n = len(me.vertices); P = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype('f8'); Nn = np.empty(n * 3, 'f'); me.vertices.foreach_get('normal', Nn); Nn = Nn.reshape(-1, 3); G = {g.index: g.name[6:] for g in body.vertex_groups if g.name.startswith('Bip01 ')}; W = {}
    for v in me.vertices:
        for g in v.groups:
            if g.group in G and g.weight > .004: W.setdefault(G[g.group], np.zeros(n))[v.index] = g.weight
    J = {b.name[6:]: np.array(b.head_local) for b in arm.data.bones}; w = lambda *k: sum((W.get(q, 0) for q in k), np.zeros(n)); mats_ = np.empty(len(me.polygons), 'i'); me.polygons.foreach_get('material_index', mats_); cl = np.zeros(n); body_mat = [i for i, m in enumerate(me.materials) if m.name.endswith('_body')]
    for f in me.polygons:
        if f.material_index in body_mat: cl[list(f.vertices)] = 1
    i = next(q for m in me.materials if m.name.endswith('_body') for q in m.node_tree.nodes if q.type == 'TEX_IMAGE' and q.image.name.rsplit('_', 1)[1] == 'Skin').image; a = np.empty(i.size[0] * i.size[1] * 4, 'f'); i.pixels.foreach_get(a); a = a.reshape(i.size[1], i.size[0], 4)[..., 0]; uv = np.empty(len(me.loops) * 2, 'f'); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) % 1; vi = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', vi); sk = a[(uv[:, 1] * (a.shape[0] - 1)).astype(int), (uv[:, 0] * (a.shape[1] - 1)).astype(int)]; skin = np.zeros(n); np.maximum.at(skin, vi, sk); cl *= np.clip(1 - skin * 2.5, 0, 1); D = np.zeros(n)
    for k in 'LR':
        for up_, lo, end, amp, at_ in (('UpperArm', 'Forearm', 'Hand', 1., 1), ('Thigh', 'Calf', 'Foot', .75, 0)):
            A, E, Z = (J[f'{k} {q}'] for q in (up_, lo, end)); wu, wl = w(f'{k} {up_}'), w(f'{k} {lo}'); inn = np.clip((wu + wl) * 1.25 - .15, 0, 1) * cl; du, dl = (E - A), (Z - E); lu, ll = np.linalg.norm(du), np.linalg.norm(dl); du, dl = du / lu, dl / ll; q = P - E; x = np.where(q @ du < 0, q @ du, q @ dl); away = (dl - du); away = away if np.linalg.norm(away) > .02 else (np.array([1., 0, 0]) if at_ else np.array([-1., 0, 0])); b = away - du * (away @ du); b /= np.linalg.norm(b); c = np.cross(du, b); th = np.arctan2(q @ c, q @ b); wob = .9 * waves(P, .09, 3 + ord(k) + at_)
            near = np.exp(-(x / (.075 if at_ else .10)) ** 2); inside = .35 + .65 * (.5 + .5 * np.cos(th)); D += inn * amp * .0135 * near * inside * fold(2 * pi * x / .030 + 1.6 * np.cos(th) + wob)   # pressed together inside the bend
            D += inn * amp * .0115 * (1 - .6 * near) * fold(2 * pi * x / .085 + th + 1.3 * wob) * (.6 + .4 * waves(P, .16, 11 + at_))   # drawn round the limb
            u = np.clip((x - ll * (.70 if at_ else .78)) / (ll * .12), 0, 1) * np.clip((ll * .985 - x) / (ll * .05), 0, 1); D += inn * amp * .0062 * u * fold(2 * pi * x / .021 + .7 * np.sin(th + 1) + wob)   # rings over the cuff
    t = np.clip(w('Spine', 'Spine1', 'Spine2', 'Pelvis', 'L Clavicle', 'R Clavicle') * 1.2 - .1, 0, 1) * cl; sh = J['L UpperArm']; ay = np.abs(P[:, 1]); pit = np.hypot(ay - sh[1] * .92, P[:, 2] - sh[2] + .10); D += t * (.0075 * np.exp(-(pit / .13) ** 2) * fold(2 * pi * np.hypot(ay - sh[1] - .02, P[:, 2] - sh[2]) / .034 + .8 * waves(P, .10, 21)) + .0055 * fold(2 * pi * (P[:, 2] + .35 * ay) / .10 + 1.8 * waves(P, .17, 22)) * (.5 + .5 * waves(P, .2, 23)))
    P += Nn * D[:, None]; me.vertices.foreach_set('co', P.astype('f').ravel()); me.update(); m = body.modifiers.new('Bones', 'ARMATURE'); m.object = arm; m.use_deform_preserve_volume = True; print('worn', name, n, 'folds to', round(float(np.abs(D).max()) * 1000, 1), 'mm', flush=True)
def used(m):   # canvas that has been carried: rubbed pale on its edges, dark where hands and rain have been, a weave one can see
    t = m.node_tree; N, l = t.nodes, t.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); c = b.inputs['Base Color']; was = c.links[0].from_socket if c.links else None
    if 'Used' in N or not was: return
    g = N.new('ShaderNodeTexCoord'); no = N.new('ShaderNodeTexNoise'); no.name = 'Used'; no.inputs['Scale'].default_value = 9.; no.inputs['Detail'].default_value = 8; no.inputs['Roughness'].default_value = .62; l.new(g.outputs['Object'], no.inputs['Vector']); e = N.new('ShaderNodeNewGeometry'); r1 = N.new('ShaderNodeMapRange'); [setattr(r1.inputs[k], 'default_value', v) for k, v in ((1, .30), (2, .72), (3, .62), (4, 1.18))]; l.new(no.outputs[0], r1.inputs[0]); r2 = N.new('ShaderNodeMapRange'); [setattr(r2.inputs[k], 'default_value', v) for k, v in ((1, .47), (2, .56), (3, .72), (4, 1.45))]; l.new(e.outputs['Pointiness'], r2.inputs[0])
    q = N.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; l.new(r1.outputs[0], q.inputs[0]); l.new(r2.outputs[0], q.inputs[1]); x = N.new('ShaderNodeVectorMath'); x.operation = 'SCALE'; l.new(was, x.inputs[0]); l.new(q.outputs[0], x.inputs['Scale']); l.new(x.outputs[0], c); ro = b.inputs['Roughness']; [l.remove(k) for k in list(ro.links)]; ro.default_value = .93; b.inputs['Specular IOR Level'].default_value = .18; w = N.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 190.; w.inputs['Distortion'].default_value = 1.5; w2 = N.new('ShaderNodeTexWave'); w2.bands_direction = 'Z'; w2.inputs['Scale'].default_value = 190.; w2.inputs['Distortion'].default_value = 1.5; w.bands_direction = 'Y'; [l.new(g.outputs['Object'], k.inputs['Vector']) for k in (w, w2)]; a = N.new('ShaderNodeMath'); a.operation = 'ADD'; l.new(w.outputs[1], a.inputs[0]); l.new(w2.outputs[1], a.inputs[1]); u = N.new('ShaderNodeBump'); u.inputs['Distance'].default_value = .0006; u.inputs['Strength'].default_value = .55; l.new(a.outputs[0], u.inputs['Height']); nn = b.inputs['Normal']; nn.links and l.new(nn.links[0].from_socket, u.inputs['Normal']); l.new(u.outputs[0], nn)
def slack(objs, seed=5):
    """A packed bag is not a case: its canvas sags between the straps, is pushed out by what is in it and lies in small folds along the seams"""
    import bmesh
    for k, o in enumerate(objs):
        bm = bmesh.new(); bm.from_mesh(o.data)
        for _ in range(5):
            e = [e for e in bm.edges if e.calc_length() > .022]
            if not e: break
            bmesh.ops.subdivide_edges(bm, edges=e, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.normal_update(); P = np.array([v.co for v in bm.verts]); C = (P.max(0) + P.min(0)) / 2; H = (P.max(0) - P.min(0)) / 2; q = (P - C) / H; mid = np.clip(1 - np.abs(q[:, 1]) ** 4, 0, 1) * np.clip(1 - np.abs(q[:, 2]) ** 4, 0, 1); big_ = H[0] > .03
        d = (.0100 if big_ else .0035) * waves(P, .17, seed) + (.0060 if big_ else .0030) * fold(waves(P, .075, seed + 1) * 2.6 + P[:, 2] * 2 * pi / .06) + .0012 * waves(P, .03, seed + 2)
        for v, x in zip(bm.verts, d): v.co = v.co + v.normal * float(x)
        if big_:
            for v, z in zip(bm.verts, q[:, 2]): v.co.x -= .010 * max(0, .35 - abs(float(z) + .45)) / .35 * (1 if v.normal.x < -.5 else 0)
        bm.to_mesh(o.data); bm.free(); o.data.update()
def skin_deep(body):
    """The library's pictures were made for a game: the white of the eye shines, skin is one even colour, sleeves have a shine the coat has not"""
    for m in body.data.materials:
        t = m.node_tree; T_ = {n.image.name.rsplit('_', 1)[1]: n for n in t.nodes if n.type == 'TEX_IMAGE'}; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); head = m.name.endswith('_head')
        if 'Skin' not in T_: b.inputs['Roughness'].default_value = .9; b.inputs['Specular IOR Level'].default_value = .06; continue   # loose hair
        got = {}
        for k in ('C', 'Skin', 'R', 'S'):
            if k in T_: i = T_[k].image; w, h = i.size; a = np.empty(w * h * 4, 'f'); i.pixels.foreach_get(a); got[k] = a.reshape(h, w, 4)[::-1].copy()
        h, w = got['C'].shape[:2]; Y, X = np.mgrid[0:h, 0:w].astype('f') / h; c = got['C'][..., :3]; sk = got['Skin'][..., 0]; big_ = lambda n, q, s: np.clip(big(cloud(1024, q, seed=s), h), 0, 1); mott, fleck = big_(0, 1.1, 5), big_(0, .55, 6)
        if head:
            hair = np.clip(((Y < .13) | ((c @ np.array([.3, .59, .11], 'f') < .20) & (Y < .55))).astype('f'), 0, 1); hair = cv2.GaussianBlur(hair, (0, 0), 5); got['R'][..., :3] = got['R'][..., :3] * (1 - hair[..., None]) + .86 * hair[..., None]; got['S'][..., :3] *= (1 - .9 * hair)[..., None]; sk = got['Skin'][..., 0] = got['Skin'][..., 1] = got['Skin'][..., 2] = sk * (1 - hair)
            eye = (Y > .80) & (X > .19) & (X < .36); r_ = np.hypot(X - .263, Y - .932); white = eye & (r_ > .017); c[white] = c[white] * np.array([.60, .56, .54], 'f') * np.clip(1.15 - (r_[white] / .07) ** 2 * .7, .25, 1)[:, None]; c[eye & ~white] *= .80
        c[..., :3] *= 1 - sk[..., None] * ((1 - np.array([.90, .82, .76], 'f')) if 'Nigar' in m.name else (1 - np.array([.92, .86, .80], 'f')) if 'Eli' in m.name else .04)
        red = ((mott - .5) * .16)[..., None] * np.array([.55, -.35, -.40], 'f'); c *= 1 + (red + ((fleck - .5) * .14)[..., None]) * sk[..., None]
        got['R'][..., :3] = np.where(sk[..., None] > .4, np.clip(got['R'][..., :3] + ((fleck - .5) * .30)[..., None], .34, .78), got['R'][..., :3] if head else np.maximum(got['R'][..., :3], .84)); got['C'][..., :3] = np.clip(c, 0, 1)
        for k, a in got.items(): i = T_[k].image; i.pixels.foreach_set(a[::-1].ravel()); i.update(); i.pack()
        b.inputs['Sheen Weight'].default_value = 0.
        for n in t.nodes:
            if n.type == 'BUMP': n.inputs['Strength'].default_value = .38 if head else .22; n.inputs['Distance'].default_value = .0007
            if n.type == 'MATH' and n.operation == 'MULTIPLY' and abs(n.inputs[1].default_value - .30) < 1e-4: n.inputs[1].default_value = .14
def rider(name):
    body, arm = load(name); T = tree([body]); J = {b.name[6:]: b.head_local.copy() for b in arm.data.bones}; hip, sh, neck = J['L Thigh'], J['L UpperArm'], J['Neck']; web, sew = webbing(), webbing(sewn=True); chest = J['Spine2'].z; W = sh.y; k_ = lambda z: hip.z + z * (sh.z - hip.z); lift = .0062
    front = lambda y, z: (lambda h: (h[0].x if h[0] else .12, y, z))(T.ray_cast(Vector((.6, y, z)), Vector((-1, 0, 0)))); back = lambda y, z: (lambda h: (h[0].x if h[0] else -.12, y, z))(T.ray_cast(Vector((-.6, y, z)), Vector((1, 0, 0)))); top = lambda x, y: (lambda h: (x, y, h[0].z if h[0] else sh.z))(T.ray_cast(Vector((x, y, sh.z + .35)), Vector((0, 0, -1))))
    for s in (1, -1):
        P = laid(T, [back(s * .05, k_(.45)), back(s * .085, k_(.80)), top(-.055, s * .098), top(.0, s * .100), front(s * .098, k_(.90))], 4.2, lift, 10); n = 20; zs = [k_(.86 - .78 * i / n) for i in range(n + 1)]; ys = [s * (.098 + .014 * i / n) for i in range(n + 1)]   # down the front: over whatever stands out most, and never round the arm
        xs = [sorted(front(y + e, z)[0] for e in (-.016, -.008, 0, .008, .016))[3] + lift for y, z in zip(ys, zs)]; F_ = [Vector((x, y, z)) * 100 for x, y, z in zip(xs, ys, zs)]; Z_ = laid(T, [front(s * .125, k_(.05)), (.03, s * (hip.y + .085), k_(.04)), back(s * .15, k_(.02))], 4.2, lift, 10); pts = [p for p, _ in P] + F_ + [p for p, _ in Z_]
        for _ in range(5): pts = [pts[0]] + [(pts[i - 1] + 2 * pts[i] + pts[i + 1]) / 4 for i in range(1, len(pts) - 1)] + [pts[-1]]
        ms = [m for _, m in P] + [Vector((1, 0, 0))] * len(F_) + [m for _, m in Z_]
        for _ in range(4): ms = [(ms[max(0, i - 1)] + ms[i] * 2 + ms[min(len(ms) - 1, i + 1)]).normalized() for i in range(len(ms))]
        P = list(zip(pts, ms)); band(P, 4.2, web); slide(P, .55, 4.2); dee(place_on(P, .34), 5.2, 4., .34, .45)
        for a, b in ((.28, .33), (.68, .74)): band([(p + m * .30, m) for p, m in P[int(len(P) * a):int(len(P) * b) + 1]], 4.2, sew, .30)
        Q = laid(T, [back(s * .13, k_(.02)), back(s * .15, hip.z - .10), (-.02, s * .06, hip.z - .16), (.07, s * .055, hip.z - .10), front(s * .11, hip.z - .035), (.03, s * .20, hip.z + .02)], 4.2, lift, 10); band(Q, 4.2, web); slide(Q, .72, 4.2)
    ys = [.125 - .25 * i / 24 for i in range(25)]; xs = [max(front(y, k_(z))[0] for z in (.63, .66, .69)) for y in ys]; xs = [max(xs[max(0, i - 3):i + 4]) for i in range(25)]   # drawn tight from one shoulder strap to the other: over the open coat, not into it
    for _ in range(4): xs = [xs[0]] + [(xs[i - 1] + 2 * xs[i] + xs[i + 1]) / 4 for i in range(1, 24)] + [xs[-1]]
    P = [(M((x + .011, y, k_(.66))), Vector((1, (xs[max(0, i - 1)] - xs[min(24, i + 1)]) / -.021 * -1, 0)).normalized()) for i, (x, y) in enumerate(zip(xs, ys))]; k = len(P) // 2; band(P[:k - 1], 4.2, web); band(P[k + 5:], 4.2, web); clasp(place_on(P, (k - 1) / (len(P) - 1)), 4.2); [band([(p + m * .30, m) for p, m in q_], 4.2, sew, .30) for q_ in (P[1:4], P[-4:-1])]
    c = Vector(front(.13, k_(.50))) * 100; pipe(path(*[c + Vector(q) for q in ((1.2, 1, 3.2), (2.6, 2.4, .6), (2.6, 2., -3.6), (1.6, .6, -4.6), (1., .2, -.6), (1.2, 1, 3.2))], n=4), .5, plastic('Red', (.42, .04, .025), .45), 8, (.1, 20)); H_ = laid(T, [top(-.04, .13), front(.14, k_(.86)), front(.135, k_(.56))], 1.2, .012); pipe([p for p, _ in H_], .5, once_('hose', lambda: flat('Hose', (.23, .22, .20), .42, 1.)), 10, (.1, 3))
    n0 = len(parts); bx = min(back(y, k_(z))[0] for y in (-.08, 0, .08) for z in (.3, .5, .7, .85)) * 100; cz = k_(.52) * 100; can = cloth('PackCanvas', {'Nigar': (.50, .44, .32), 'Rauf': (.36, .40, .42)}.get(name, (.52, .47, .28)), .1); used(can); rbox((bx - 6.2, 0, cz), (12.5, 32, 41), 3.2, can, tile=26, puff=.0); xx = bx - 12.6; pw = webbing('WebbingPack')
    [band([(Vector((x, s * 7, cz + z)), n_) for x, z, n_ in ((bx - 5, -20.6, (-.2, 0, -1)), (xx + 2.2, -20.4, (-.6, 0, -1)), (xx - .1, -18, (-1, 0, -.4)), (xx - .35, -10, (-1, 0, 0)), (xx - .35, 10, (-1, 0, 0)), (xx - .1, 18, (-1, 0, .4)), (xx + 2.2, 20.4, (-.6, 0, 1)), (bx - 5, 20.6, (-.2, 0, 1)))], 4.2, pw) for s in (1, -1)]
    panel = lambda y, z, w_, h_, d=.9: rbox((xx - d / 2 + .1, y, cz + z), (d, w_, h_), .42, can, tile=26); panel(-8.1, 0, 15.6, 36); panel(8.1, 0, 15.6, 36); panel(0, 14.2, 30, 9.5, 1.5); panel(0, -14.2, 30, 9.5, 1.5)
    for z in (-9.2, 9.2): band([(Vector((bx - 3, -16.3, cz + z)), (0, -1, 0)), (Vector((xx + 1.5, -16.5, cz + z)), (-.4, -1, 0)), (Vector((xx - 1.2, -14.6, cz + z)), (-1, -.5, 0)), (Vector((xx - 1.6, 0, cz + z)), (-1, 0, 0)), (Vector((xx - 1.2, 14.6, cz + z)), (-1, .5, 0)), (Vector((xx + 1.5, 16.5, cz + z)), (-.4, 1, 0)), (Vector((bx - 3, 16.3, cz + z)), (0, 1, 0))], 2.8, pw, .25); [film.ringed((Vector((xx - 1.6, s * 5.5, cz + z)), Vector((0, 0, 1)), Vector((0, 1, 0)), Vector((-1, 0, 0))), 4.2, 3.4, .28, rise=.4) for s in (1, -1)]
    for y in (-16.2, 16.2): pipe([(xx + 5.5, y, cz - 17), (xx + 5.2, y * 1.015, cz), (xx + 5.5, y, cz + 17)], .28, pw, 6, (.1, 6))
    xx -= 1.5
    [pipe([(xx, y0, cz + z0), (xx - .25, (y0 + y1) / 2, cz + (z0 + z1) / 2), (xx, y1, cz + z1)], .22, pw, 6, (.1, 6)) for y0, z0, y1, z1 in ((-13, -17, 0, 0), (13, -17, 0, 0), (-13, 17, 0, 0), (13, 17, 0, 0))]; [eyelet((xx - .35, 0, cz + z), (-1, 0, 0)) for z in (-6, 0, 6)]; pipe([(xx - .8, 0, cz - 9), (xx - .8, 0, cz + 9)], .16, steel(), 6, (.1, 10)); slack([o for o in parts[n0:] if o.data.materials and o.data.materials[0] == can]); packed = set(parts[n0:]); [o.data.attributes.new('pack', 'INT', 'POINT') for o in packed]; [o.data.attributes['pack'].data.foreach_set('value', [1] * len(o.data.vertices)) for o in packed]
    body_parts = list(parts); g = part('Rig_' + name, sharp=60)
    # the headset: over the hair, a cup on each ear, the microphone before the mouth
    e = (J['LEye'] + J['REye']) / 2; ear = e + Vector((-.088, 0, -.012)) * 1.; side = lambda s, z, x: (lambda h: h[0].y if h[0] else s * .08)(T.ray_cast(Vector((x, s * .3, z)), Vector((0, -s, 0)))); blk, pad = plastic(), cloth('EarPad', (.16, .15, .14), .5, 'brown_leather'); half = {}
    for s in (1, -1): y = side(s, ear.z, ear.x); half[s] = y; c = Vector((ear.x, y + s * .006, ear.z)); lump(lambda d: M(c) + Vector((d.x * 3.3, d.y * 1.5, d.z * 4.1)), pad, (24, 14)); lump(lambda d: M(c + Vector((0, s * .016, 0))) + Vector((d.x * 2.9, d.y * 1.5, d.z * 3.7)), blk, (24, 14))
    crown = T.ray_cast(Vector((ear.x, 0, e.z + .4)), Vector((0, 0, -1)))[0].z + .008; r_ = [Vector((ear.x, (half[1] + .010) * cos(a) if cos(a) > 0 else (-half[-1] + .010) * cos(a), ear.z + .02 + (crown - ear.z - .02) * sin(a) ** .8)) for a in [k * pi / 24 for k in range(25)]]; band([(p * 100, (p - Vector((ear.x, 0, ear.z + .02)))) for p in r_], 2.6, blk, .35); band([(p * 100 - Vector((0, 0, .35)), (p - Vector((ear.x, 0, ear.z + .02)))) for p in r_[7:18]], 3.2, pad, .5)
    lip = T.ray_cast(Vector((.5, .012, e.z - .068)), Vector((-1, 0, 0)))[0]; pipe(path(M((ear.x + .01, half[1] + .022, ear.z - .025)), M((ear.x + .06, half[1] + .012, e.z - .058)), M((lip.x + .004, .038, e.z - .074)), M((lip.x + .020, .018, e.z - .073)), n=6), .17, blk, 6, (.1, 10)); lump(lambda d: M((lip.x + .021, .012, e.z - .072)) + Vector((d.x * .7, d.y * 1.2, d.z * .8)), pad, (12, 8)); hs = part('Headset_' + name, sharp=60)
    mw = body.data.vertices; kd = KDTree(len(mw)); [kd.insert(v.co, v.index) for v in mw]; kd.balance(); names = {q.index: q.name for q in body.vertex_groups}; grp = {}
    att = lambda k: [q.value for q in g.data.attributes[k].data]; pk = att('pack')
    for v in g.data.vertices:
        w = {}
        if pk[v.index]: t = min(1, max(0, (v.co.z - k_(.25)) / (k_(.8) - k_(.25)))); w = {'Bip01 Spine1': 1 - t, 'Bip01 Spine2': t}
        else:
            for co, i, d in kd.find_n(v.co, 12):
                for q in mw[i].groups: w[names[q.group]] = w.get(names[q.group], 0) + q.weight / (d + .01) ** 2
        t = sum(w.values()) or 1; [(grp.get(n) or grp.setdefault(n, g.vertex_groups.new(name=n))).add([v.index], q / t, 'REPLACE') for n, q in w.items() if q / t > .01]
    hs.vertex_groups.new(name='Bip01 Head').add(list(range(len(hs.data.vertices))), 1, 'REPLACE')
    for o in (g, hs): o.parent = arm; m = o.modifiers.new('Bones', 'ARMATURE'); m.object = arm
    body.name = 'Rider_' + name; arm.name = 'Rider_Bones_' + name
    for o in list(bpy.data.objects):
        if o not in (body, arm, g, hs): bpy.data.objects.remove(o)
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    for _ in range(3): bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(FILM / f'Rider{name}.blend'), compress=True); print('rider', name, [round(v, 2) for v in body.dimensions], len(g.data.polygons), flush=True)
if __name__ == '__main__':
    for n in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ('Eli', 'Nigar', 'Rauf')):
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        parts.clear(); film.made.clear(); film.mats.clear(); random.seed(4); rider(n)
