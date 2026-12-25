"""Mountain goat, a buck of the Caucasus: grown out of the CC0 doe of Cestmir Dammer (Art/oga/doe, kelgar.org). Legs and neck shorter, body and neck
broader, our own ridged horns, beard, coat and colours. Bones and clips are the doe's (Idle, Look, Eat, Run, Die), faces -Y.
Run: python Art/blender/goat.py [-- look] ; writes Art/genesis/animals/Goat.glb; look renders /tmp/animals/Goat*.jpg instead."""
import sys, bpy, bmesh, cv2
import numpy as np
from math import pi, sin, cos
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
import animals as A, pelt
from animals import ART, OUT, Skin, coat, material, picture, shot
ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
LONG = {'Backbone.002': .74, **{f'{p}leg_{s}{j}': .80 for p in ('Back', 'Front') for s in 'LR' for j in ('', '.001', '.002')}}   # how much of a bone's length is left
DROP = .57   # so much nearer the ground it stands

def plain(tmp, file='doe'):  # the doe's skin and clips, every pose worked out bone by bone, so that bones may change their length afterwards
    bpy.ops.wm.open_mainfile(filepath=str(ART / f'oga/{file}/{file}.blend'), use_scripts=False); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); old = tuple(picture(q) for q in (('doe-body', 'doe-head') if file == 'doe' else ('body', 'head')))
    for o in list(bpy.data.objects):
        if o != arm and o.parent != arm: bpy.data.objects.remove(o)
    for o in [o for o in bpy.data.objects if o != arm]:
        o.animation_data_clear(); uvs = o.data.uv_layers; stay = next((u.name for u in uvs if u.active_render), uvs[0].name)
        for q in [u.name for u in uvs if u.name != stay]: uvs.remove(uvs[q])
        o.data.materials.clear()
    clips = {'Idle.000': 'Idle', 'LookAround.000': 'Look', 'Eat.001': 'Eat', 'Run': 'Run', 'Die.000': 'Die'}
    for a in list(bpy.data.actions):
        if a.name in clips: a.name = 'tmp_' + a.name
        else: bpy.data.actions.remove(a)
    for a in bpy.data.actions: a.name = clips[a.name[4:]]
    bpy.ops.export_scene.gltf(filepath=tmp, export_format='GLB', export_animation_mode='ACTIONS', export_force_sampling=True, export_anim_single_armature=True)
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=tmp, disable_bone_shape=True); return old

def broader(b, along, side):  # a buck's build: thick neck and body, short head
    if b == 'Backbone.002': return along, side * (1.34, 1.2, 1.2)
    if b.startswith('Backbone') or b == 'Hip': return along, side * (1.24, 1.05, 1.06)
    if 'leg' in b: return along, side * 1.12
    if b.startswith('Head_'): return along * .74, side * .86
    return along, side * ((1.12, .93, 1.) if b == 'Head' else 1.)

def reshape(arm, parts, LONG=LONG, DROP=DROP, build=broader):  # new places of the joints, and the skin after them
    B = arm.data.bones; head = {b.name: np.array(b.head_local) for b in B}; new, kid = {}, {}
    for b in B:
        c = [q for q in b.children if q.name.split('.')[0] == b.name.split('.')[0]] or list(b.children); kid[b.name] = head[c[0].name] - head[b.name] if c else np.array(b.tail_local) - head[b.name]
    order = [b for b in B if not b.parent]; [order.append(c) for b in order for c in b.children]
    for b in order: p = b.parent; new[b.name] = head[b.name] - (0, 0, DROP) if not p else new[p.name] + (head[b.name] - head[p.name]) * LONG.get(p.name, 1.)
    for o in parts:
        n = len(o.data.vertices); V = np.array([v.co for v in o.data.vertices]); X = np.zeros_like(V); W = np.zeros(n); names = [g.name for g in o.vertex_groups]
        for v in o.data.vertices:
            for g in v.groups:
                b = names[g.group]
                if b not in head: continue
                d = V[v.index] - head[b]; k = LONG.get(b, 1.); a = kid[b] / np.linalg.norm(kid[b]); along = a * (d @ a) * (k if b in LONG else 1.); side = d - a * (d @ a)
                along, side = build(b, along, side)
                X[v.index] += (new[b] + along + side) * g.weight; W[v.index] += g.weight
        o.data.vertices.foreach_set('co', (X / np.maximum(W, 1e-6)[:, None]).ravel())
    bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
    for e in arm.data.edit_bones: e.use_connect = False
    at = {e.name: (e.head.copy(), e.tail.copy()) for e in arm.data.edit_bones}
    for e in arm.data.edit_bones: m = Vector(new[e.name] - head[e.name]); e.head, e.tail = at[e.name][0] + m, at[e.name][1] + m
    bpy.ops.object.mode_set(mode='OBJECT'); return new

def ready(tmp, seed, **how):  # the doe in its new shape, twice as fine: the old pictures, the armature, body, head, eyes and the joints
    old = plain(tmp); sc = bpy.context.scene; sc.render.fps = 24; arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); arm.data.pose_position = 'REST'; A.rng = np.random.default_rng(seed); parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.vertex_groups]
    print('WW parts', [(o.name, len(o.data.vertices), [round(q, 2) for q in o.dimensions]) for o in parts], arm.matrix_world.to_scale()[:])
    for o in list(bpy.data.objects):
        if o not in parts and o != arm: bpy.data.objects.remove(o)
    for o in parts:
        b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4); b.to_mesh(o.data); b.free(); o.data.uv_layers[0].name = 'UVMap'
        if o.data.has_custom_normals:
            with bpy.context.temp_override(object=o, active_object=o): bpy.ops.mesh.customdata_custom_splitnormals_clear()
    J = reshape(arm, parts, **how); by = {o.name.lower().split('.')[0]: o for o in parts}; body, head, eyes = by['body'], by['head'], by['eyes']
    for o in parts:
        m = o.modifiers.new('round', 'SUBSURF'); m.levels = 1
        with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_move_to_index(modifier='round', index=0); bpy.ops.object.modifier_apply(modifier='round')
        o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); o.data.materials.clear()
    return old, arm, body, head, eyes, J

def under(q, old, paint):  # the painted colours laid under the hairs too, out over the edges of the picture's islands, so that no seam shows
    t, w = q.spots(900000); P, N = q.at(q.V, t, w), q.at(q.N, t, w); uv = (q.UV[t] * w[..., None]).sum(1); x, y = np.clip((uv * [1, -1] + [0, 1]) * A.SIZE, 0, A.SIZE - 1).astype(int).T
    im = np.zeros((A.SIZE, A.SIZE, 3), np.uint8); im[y, x] = np.clip(paint(P, N), 0, 255); no = np.ones((A.SIZE, A.SIZE), np.uint8); no[y, x] = 0; _, lab = cv2.distanceTransformWithLabels(no, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); table = np.zeros((lab.max() + 1, 3), np.uint8); table[lab[no == 0]] = im[no == 0]
    L = cv2.resize(old.astype(np.uint8), (A.SIZE,) * 2).astype('f4').mean(2); L = L / (cv2.GaussianBlur(L, (0, 0), 40) + 12); return np.clip(table[lab] * np.where(no == 0, np.clip(.6 + .4 * L, .7, 1.2), 1.)[..., None], 0, 255)

def whole(name, arm, body, more, fall, look):  # one body on the bones, its clips, the file. fall: how much less far than the doe it sinks when it lies down
    for q in [q for q in more if not q.parent]: m = q.modifiers.new('Armature', 'ARMATURE'); m.object = arm; q.parent = arm; q.matrix_parent_inverse = body.matrix_parent_inverse.copy(); q.matrix_basis = body.matrix_basis.copy()
    sc = bpy.context.scene; allp = [body] + more
    with bpy.context.temp_override(active_object=body, selected_objects=allp, selected_editable_objects=allp): bpy.ops.object.join()
    o = body; o.name = o.data.name = 'SK_' + name; arm.data.pose_position = 'POSE'; arm.animation_data_create(); [arm.animation_data.nla_tracks.remove(t) for t in list(arm.animation_data.nla_tracks)]
    for a in bpy.data.actions: a.name = a.name.split('_')[0]
    top_ = arm.data.bones['Backbone']
    while top_.parent and top_.parent.parent: top_ = top_.parent
    if not all(b.name in [c.name for c in top_.children_recursive] for b in arm.data.bones if b.name.startswith(('Back', 'Front', 'Head'))): top_ = top_.parent
    way = top_.matrix_local.to_3x3().inverted() @ Vector((0, 0, 1)); die = bpy.data.actions['Die']; curves = [f for l in die.layers for st in l.strips for bag in st.channelbags for f in bag.fcurves if f.data_path == f'pose.bones["{top_.name}"].location']; print('WW falls by', top_.name, len(curves))
    for f in curves:  # lying down it is as thick as the doe: it falls less far
        for k in f.keyframe_points: q = way[f.array_index] * fall * float(ease(k.co[0] / 16.)); k.co[1] += q; k.handle_left[1] += q; k.handle_right[1] += q
    arm.animation_data.action = bpy.data.actions['Idle']; sc.frame_set(0); o.data.calc_loop_triangles(); print('WW', name, len(o.data.loop_triangles), 'triangles', [(a.name, a.frame_range[:]) for a in bpy.data.actions], [m.name for m in o.data.materials])
    if not look: bpy.ops.export_scene.gltf(filepath=str(OUT / f'{name}.glb'), export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_anim_single_armature=True)
    return arm, o

def make(look):
    old, arm, body, head, eyes, J = ready('/tmp/goat_plain.glb', 12); sc = bpy.context.scene
    eye = pelt.sockets(head, eyes, .058, (.92, -.36, .12), wide=64, up=34, low=30, tilt=10, reach=2.6, sink=.62, gaze=(.90, -.43, .02)); s, h = Skin(body), Skin(head)
    for q in (s, h): q.leg = q.W[:, [i for i, n in enumerate(q.names) if 'leg' in n]].sum(1)
    lo = s.V[:, 2].min(); top = s.V[np.abs(s.V[:, 1] + .6) < .5][:, 2].max(); nose = h.V[:, 1].min(); nk = J['Backbone.002']; hd = J['Head']; print('WW', dict(lo=lo, back=top, nose=nose, neck=nk, head=hd))
    U = lambda P: (P[:, 2] - lo) / (top - lo)   # 0 the ground, 1 the back
    def mix(c, k, to): k = np.clip(k, 0, 1)[:, None]; return c * (1 - k) + np.array(to, float) * k
    def fur(P, N):  # the colours of the coat, from the place alone
        u, x, y = U(P), np.abs(P[:, 0]), P[:, 1]; c = np.tile([134., 104, 74], (len(P), 1)); c = mix(c, .5 * ease((u - .72) / .25), (112, 84, 58)); c = mix(c, .8 * ease((.60 - u) / .06) * (x < .45) * ease((u - .36) / .05), (196, 176, 146))
        c = mix(c, .85 * ease((.47 - u) / .08) * ease((N[:, 1] * -1 + .75) / .5), (52, 38, 28)); c = mix(c, .7 * ease((.44 - u) / .1) * ease((N[:, 1] - .35) / .3), (178, 156, 126)); c = mix(c, .8 * ease((.62 - u) / .1) * ease((-1.45 - y) / .4) * ease((u - .3) / .1), (66, 48, 36))   # legs dark in front, chest dark
        c = mix(c, .85 * ease((.16 - x) / .10) * ease((u - .9) / .06) * (y > nk[1] - .3), (44, 32, 24)); c = mix(c, .85 * ease((y - J['Hip'][1] - .72) / .15) * ease((u - .62) / .06) * (x < .42), (206, 190, 164)); return mix(c, ease((.055 - u) / .02), (38, 30, 25))
    def facial(P, N):
        c = np.tile([124., 95, 67], (len(P), 1)); t = np.clip((P[:, 1] - nose) / 1.2, 0, 1); x = np.abs(P[:, 0]); c = mix(c, .75 * ease((.13 - x) / .1) * ease((N[:, 2] + .1) / .5) * ease((.8 - t) / .3), (62, 46, 34)); c = mix(c, .55 * ease((.26 - t) / .14), (184, 164, 136)); c = mix(c, .6 * ease((-N[:, 2] - .3) / .4), (90, 68, 50)); return c
    facial = pelt.rimmed(eye, pelt.snout(facial, nose, h.V[h.V[:, 1].argmin(), 2], wide=.12, deep=.10, dark=(58, 45, 40)))
    cb, nb = coat(s, under(s, old[0], fur), 280000, .15, lambda P: P[:, 2] < -99, paint=fur, mix=.05); ch, nh = coat(h, under(h, pelt.shrunk(old[1]), facial), 200000, .055, lambda P: (P[:, 1] < nose + .08) | (eye.near(P) < 1.2), paint=facial, mix=.02)
    mb, mh = material('GoatBody', cb, nb), material('GoatHead', ch, nh); wet = material('GoatSkin', ch, nh, rough=.45); body.data.materials.append(mb); m = head.data.materials; m[0], m[1] = mh, wet
    for p in head.data.polygons: p.material_index = 1 if p.material_index == 1 or p.center.y < nose + .07 else 0
    def long(P):  # shaggy: longest at the throat, chest, belly and on the thighs, short below the knee
        u = U(P); neck = ease((-P[:, 1] - 1.5) / .5) * ease((u - .55) / .1); return .17 + .20 * neck + .16 * ease((.66 - u) / .1) * ease((u - .38) / .08) + .06 * ease((u - .95) / .05)
    mid = s.V[s.T].mean(1); u = U(mid); on = ease((u - .22) / .12) * (1 - .35 * s.leg[s.T].mean(1)) + .12; m2 = h.V[h.T].mean(1); hw = 1. * (m2[:, 1] > nose + .75)
    leg = s.leg[s.T].mean(1) > .5; high = u > .22; shag = (long(mid) > .27) & high; f = pelt.Fur('Goat', 24, .55, .95, 1.25)
    f.grow(s, 4600, long, (high & ~leg & ~shag) * 1., fur, pelt.lie(s), width=.085, lift=.15, roll=.4, sink=.0045); f.grow(s, 2400, lambda P: long(P) * 1.2, shag * 1., fur, pelt.lie(s), width=.10, lift=.20, roll=.5, sink=.0045); f.grow(s, 1300, lambda P: long(P) * .55, (high & leg) * 1., fur, pelt.lie(s), width=.05, lift=.13, steps=1, sink=.004)
    f.grow(h, 2200, lambda P: .04 + .05 * ease((P[:, 1] - nose - .5) / .5), ((m2[:, 1] > nose + .34) & (eye.near(m2) > 1.8)) * 1., lambda P, N: facial(P, N) * 1.13, pelt.lie(h), width=.032, lift=.09, steps=1, sink=.001)
    # beard: long hair under the chin
    chin = (m2[:, 1] > nose + .20) * (m2[:, 1] < nose + .58) * (h.N[h.T].mean(1)[:, 2] < -.45) * (np.abs(m2[:, 0]) < .09); locks = np.array([[.012, nose + .30], [-.030, nose + .42], [.035, nose + .50]]); lock = lambda P: np.hypot(P[:, None, 0] - locks[:, 0], P[:, None, 1] - locks[:, 1]).argmin(1); off = lambda P: locks[lock(P)] - P[:, :2]   # three locks of different length, each running to a point
    f.grow(h, 230, lambda P: np.array([.40, .56, .44])[lock(P)] * (1 - 3.2 * np.minimum(np.hypot(*off(P).T), .16)), chin * 1. + 1e-9, lambda P, N: np.tile([74., 56, 42], (len(P), 1)) * (1 + .5 * np.minimum(np.hypot(*off(P).T), .1) / .1)[:, None], lambda P, N: np.concatenate([off(P) * 1.7 + [0, .20], np.full((len(P), 1), -.96)], 1), width=.055, lift=.02, droop=0, roll=1.2, sink=.004, own=.95, free=True)
    hair = [f.done()[0]] + pelt.balls(eye, material('GoatEyes', pelt.iris(inner=(170, 124, 58), outer=(112, 76, 30), pupil=.20, slot=2.3, edge=.80), rough=.04))
    # horns: up out of the brow, back and out, turned in a little at the ends, with rings
    V, F, UV = [], [], []; n = 12; brow = h.V[(np.abs(h.V[:, 0]) < .12) & (h.V[:, 1] > nose + .72) & (h.V[:, 1] < nose + 1.0)]; z0 = np.percentile(brow[:, 2], 98); y0 = nose + .97; R = 74
    for side in (1, -1):
        o0 = len(V); p = Vector((side * .115, y0, z0 - .10)); d = Vector((side * .22, -.12, 1)).normalized()
        for i in range(R + 1):
            t = i / R; axis = Vector((1, side * -.30 * (1 - 1.5 * t), side * .18)).normalized()
            if i: d.rotate(__import__('mathutils').Quaternion(axis, -.0235 * (1 + .45 * t))); p = p + d * (1.95 / R)
            a = d.cross(Vector((1, 0, 0))).normalized(); b = d.cross(a); r = .112 * (1 - .80 * t ** 1.25) * (1 + .085 * max(0, cos(2 * pi * i / 5)) * (1 - t) ** .5) * (1 if i < R else .25)
            for k in range(n): w = 2 * pi * k / n; V.append(p + (a * cos(w) * 1.18 + b * sin(w) * .82) * r); UV.append((k / n, t))
        for i in range(R):
            for k in range(n): q = [o0 + i * n + k, o0 + i * n + (k + 1) % n, o0 + (i + 1) * n + (k + 1) % n, o0 + (i + 1) * n + k]; F.append(q)
        F.append([o0 + R * n + k for k in range(n)])
    me = bpy.data.meshes.new('horns'); me.from_pydata(V, [], F); b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); horns = bpy.data.objects.new('horns', me); sc.collection.objects.link(horns); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); l = me.uv_layers.new(name='UVMap')
    li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li); l.data.foreach_set('uv', np.array(UV)[li].astype('f4').ravel()); r = np.random.default_rng(2); y = np.linspace(1, 0, 512)[:, None]; g = np.repeat(r.normal(0, 1, (512, 1)), 256, 1) * .5 + r.normal(0, 1, (512, 256)) * .5
    c = np.stack([lo_ + (hi - lo_) * (1 - y) for lo_, hi in ((52, 112), (42, 92), (33, 70))], -1) * (1 + .11 * g - .30 * np.maximum(0, -np.cos(2 * np.pi * y * R / 5)))[..., None]; me.materials.append(material('GoatHorns', np.clip(c, 0, 255).astype(np.uint8), rough=.62)); horns.vertex_groups.new(name='Head').add(list(range(len(V))), 1., 'REPLACE')
    return whole('Goat', arm, body, [head] + hair + [horns], .62, look)

if __name__ == '__main__':
    look = 'look' in sys.argv; arm, o = make(look)
    if look: shot(arm, o, '/tmp/animals/Goat.jpg', view=(1, -.25, .08), res=(720, 720), samples=14); shot(arm, o, '/tmp/animals/Goat_run.jpg', 'Look', 40, view=(.5, -1, .1), res=(720, 720), samples=14); shot(arm, o, '/tmp/animals/Goat_eat.jpg', 'Die', 16, view=(.9, -1, .4), res=(720, 720), samples=14)
