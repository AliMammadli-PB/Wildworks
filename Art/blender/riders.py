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
    skin_deep(body); body.parent = arm; return body, arm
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
    body, arm = load(name); T = tree([body]); J = {b.name[6:]: b.head_local.copy() for b in arm.data.bones}; hip, sh, neck = J['L Thigh'], J['L UpperArm'], J['Neck']; web, sew = webbing(), webbing(sewn=True); chest = J['Spine2'].z; W = sh.y; k_ = lambda z: hip.z + z * (sh.z - hip.z); lift = .007
    front = lambda y, z: (lambda h: (h[0].x if h[0] else .12, y, z))(T.ray_cast(Vector((.6, y, z)), Vector((-1, 0, 0)))); back = lambda y, z: (lambda h: (h[0].x if h[0] else -.12, y, z))(T.ray_cast(Vector((-.6, y, z)), Vector((1, 0, 0)))); top = lambda x, y: (lambda h: (x, y, h[0].z if h[0] else sh.z))(T.ray_cast(Vector((x, y, sh.z + .35)), Vector((0, 0, -1))))
    for s in (1, -1):
        P = laid(T, [back(s * .05, k_(.45)), back(s * .085, k_(.80)), top(-.055, s * .098), top(.0, s * .105), front(s * .106, k_(.90))], 4.2, lift, 10); n = 20; zs = [k_(.86 - .78 * i / n) for i in range(n + 1)]; ys = [s * (.107 + .016 * i / n) for i in range(n + 1)]   # down the front: over whatever stands out most, and never round the arm
        xs = [max(front(y + e, z)[0] for e in (-.018, 0, .018)) + lift for y, z in zip(ys, zs)]; xs = [max(xs[max(0, i - 1):i + 2]) for i in range(n + 1)]; F_ = [Vector((x, y, z)) * 100 for x, y, z in zip(xs, ys, zs)]; Z_ = laid(T, [front(s * .125, k_(.05)), (.03, s * (hip.y + .085), k_(.04)), back(s * .15, k_(.02))], 4.2, lift, 10); pts = [p for p, _ in P] + F_ + [p for p, _ in Z_]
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
    n0 = len(parts); bx = min(back(y, k_(z))[0] for y in (-.08, 0, .08) for z in (.3, .5, .7, .85)) * 100; cz = k_(.52) * 100; can = cloth('PackCanvas', {'Nigar': (.50, .44, .32), 'Rauf': (.36, .40, .42)}.get(name, (.52, .47, .28)), .1); rbox((bx - 6.2, 0, cz), (12.5, 32, 41), 3.2, can, tile=26, puff=.0); xx = bx - 12.6; pw = webbing('WebbingPack')
    [band([(Vector((x, s * 7, cz + z)), n_) for x, z, n_ in ((bx - 5, -20.6, (-.2, 0, -1)), (xx + 2.2, -20.4, (-.6, 0, -1)), (xx - .1, -18, (-1, 0, -.4)), (xx - .35, -10, (-1, 0, 0)), (xx - .35, 10, (-1, 0, 0)), (xx - .1, 18, (-1, 0, .4)), (xx + 2.2, 20.4, (-.6, 0, 1)), (bx - 5, 20.6, (-.2, 0, 1)))], 4.2, pw) for s in (1, -1)]
    panel = lambda y, z, w_, h_, d=.9: rbox((xx - d / 2 + .1, y, cz + z), (d, w_, h_), .42, can, tile=26); panel(-8.1, 0, 15.6, 36); panel(8.1, 0, 15.6, 36); panel(0, 14.2, 30, 9.5, 1.5); panel(0, -14.2, 30, 9.5, 1.5)
    for z in (-9.2, 9.2): band([(Vector((bx - 3, -16.3, cz + z)), (0, -1, 0)), (Vector((xx + 1.5, -16.5, cz + z)), (-.4, -1, 0)), (Vector((xx - 1.2, -14.6, cz + z)), (-1, -.5, 0)), (Vector((xx - 1.6, 0, cz + z)), (-1, 0, 0)), (Vector((xx - 1.2, 14.6, cz + z)), (-1, .5, 0)), (Vector((xx + 1.5, 16.5, cz + z)), (-.4, 1, 0)), (Vector((bx - 3, 16.3, cz + z)), (0, 1, 0))], 2.8, pw, .25); [film.ringed((Vector((xx - 1.6, s * 5.5, cz + z)), Vector((0, 0, 1)), Vector((0, 1, 0)), Vector((-1, 0, 0))), 4.2, 3.4, .28, rise=.4) for s in (1, -1)]
    for y in (-16.2, 16.2): pipe([(xx + 5.5, y, cz - 17), (xx + 5.2, y * 1.015, cz), (xx + 5.5, y, cz + 17)], .28, pw, 6, (.1, 6))
    xx -= 1.5
    [pipe([(xx, y0, cz + z0), (xx - .25, (y0 + y1) / 2, cz + (z0 + z1) / 2), (xx, y1, cz + z1)], .22, pw, 6, (.1, 6)) for y0, z0, y1, z1 in ((-13, -17, 0, 0), (13, -17, 0, 0), (-13, 17, 0, 0), (13, 17, 0, 0))]; [eyelet((xx - .35, 0, cz + z), (-1, 0, 0)) for z in (-6, 0, 6)]; pipe([(xx - .8, 0, cz - 9), (xx - .8, 0, cz + 9)], .16, steel(), 6, (.1, 10)); packed = set(parts[n0:]); [o.data.attributes.new('pack', 'INT', 'POINT') for o in packed]; [o.data.attributes['pack'].data.foreach_set('value', [1] * len(o.data.vertices)) for o in packed]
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
