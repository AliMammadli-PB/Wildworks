"""Life for a finished still. friend() leaves a body, clothes and hair standing in one pose; here they get bones, a face and
moving hair that Blender plays by itself: the frames can be rendered on a machine that has nothing but Blender.

The still itself is the resting shape of the clothes. A second skeleton rests in the pose of the still and follows the first one,
so the folds that the cloth solver made stay, and small movements carry them along."""
from friends import *
import friends
from mathutils import noise, Quaternion, Euler
T0 = 100          # frames before this belong to the building of the still
def nz(t, k, f=1.): return noise.noise(Vector((t * f, k * 7.3, k * 1.7)))
def ease(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)
def bump_(t, at, up, stay, down):
    """0 -> 1 -> 0: starts at `at`, takes `up` seconds, stays, goes back."""
    return ease((t - at) / up) * (1 - ease((t - at - up - stay) / down))
def jolt(t, at, f=5.5, fade=5.): return 0. if t < at else math.sin((t - at) * f * 6.283) * math.exp(-(t - at) * fade)
def blink(t, *at): return max([bump_(t, a, .07, .03, .13) for a in at] + [0.])
def children(e): return [o for c in e.children for o in [c, *children(c)]]
def ride(o, a, bone):
    """Fixed to a bone from now on, where it is."""
    w = o.matrix_world.copy(); o.parent = a; o.parent_type = 'BONE'; o.parent_bone = bone; bpy.context.view_layer.update(); o.matrix_world = w
def meshed(o):
    """A curve with thickness becomes a mesh, so that bones can bend it."""
    dg = bpy.context.evaluated_depsgraph_get(); m = D.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); n = D.objects.new(o.name, m); [c.objects.link(n) for c in o.users_collection]; n.parent = o.parent; n.matrix_parent_inverse = o.matrix_parent_inverse.copy(); n.matrix_basis = o.matrix_basis.copy(); D.objects.remove(o); return n
def points(me, n='position'): p = np.empty(len(me.vertices) * 3, 'f'); (me.vertices.foreach_get('co', p) if n == 'position' else me.attributes[n].data.foreach_get('vector', p)); return p.reshape(-1, 3)

class Actor:
    def __init__(s, who, hair_sway=.004, extra=(), sewn=(), flutter=0., free=False):
        """`extra`: things fixed to the head; `sewn`: straps that the shot added later, they bend with the clothes; `flutter`: metres the cloth beats in the wind; `free`: the straps stay on the body when the hands let go of them."""
        c = friends.CAST[who]; s.who, s.e, s.pose, s.face, s.gaze, s.hands = who, c['e'], c['pose'], c['face'] or {}, c['gaze'], c['hands'] or {}; S = bpy.context.scene; s.a, s.o = D.objects[s.e['bones']], D.objects[s.e['body']]; bpy.context.view_layer.update(); s.keys = {}; s.last = {}; s.swell = (1, 1)
        s.B = {b.name: b for b in s.a.data.bones}; s.rel = {n: (b.parent.matrix_local.inverted() @ b.matrix_local if b.parent else b.matrix_local.copy()) for n, b in s.B.items()}; s.still = {n: s.a.pose.bones[n].matrix_basis.copy() for n in s.B}
        D_ = s.e.matrix_world @ c['place'].inverted(); r_ = D_.to_3x3(); s.home = s.e.matrix_basis.copy()
        s.hands = {k: (tuple(s.e.matrix_world @ s.a.pose.bones['hand.' + k].head), r_ @ Vector(v[1]), r_ @ Vector(v[2]), D_ @ Vector(v[3])) for k, v in s.hands.items()}   # where the wrist really came to, also when the arm was too short
        s._skeleton(); s._clothes(extra, sewn, flutter, free); s._face(); s._hair(hair_sway)
    def _skeleton(s):
        a2 = s.a.copy(); a2.data = s.a.data.copy(); a2.name = s.who + '_follow'; bpy.context.scene.collection.objects.link(a2); a2.animation_data_clear()
        for n in s.B: a2.pose.bones[n].matrix_basis = s.still[n]
        bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); a2.select_set(True); bpy.context.view_layer.objects.active = a2; bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode='OBJECT')
        off = max((a2.data.bones[n].matrix_local.translation - s.a.pose.bones[n].matrix.translation).length for n in s.B); print('follow', s.who, 'off by', round(off, 5), flush=True)
        for n in s.B: k = a2.pose.bones[n].constraints.new('COPY_TRANSFORMS'); k.target = s.a; k.subtarget = n
        for a in (s.a, a2):
            for n in ('spine.004', 'shoulder.L', 'shoulder.R'): a.data.bones[n].inherit_scale = 'NONE'   # the chest may swell with breath, the head not
        a2.hide_render = True; s.a2 = a2
    def _clothes(s, extra, sewn, flutter, free=False):
        inv = s.e.matrix_world.inverted(); sewn = [meshed(o) if o.type == 'CURVE' else o for o in sewn]; bpy.context.view_layer.update()
        for o in sewn: o.data.transform(inv @ o.matrix_world); o.parent = s.e; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix()
        [ride(o, s.a, 'spine.003') for o in children(s.e) if o.name.startswith('ChutePack')]; bpy.context.view_layer.update()
        names = list(s.B); parts = [o for o in children(s.e) if o not in (s.a, s.a2, s.o) and not o.name.startswith('ChutePack')]; head = [o for o in parts if o.type != 'CURVES' and (o.matrix_basis.translation.length > 1e-5 or o.matrix_basis.to_quaternion().angle > 1e-4)] + list(extra); s.strands = [o for o in parts if o.type == 'CURVES']; cloth = [o for o in parts if o not in head and o.type in ('MESH', 'CURVE')]
        for o in head: ride(o, s.a, 'spine.006')
        M = np.array([np.array(s.a.pose.bones[b].matrix @ s.B[b].matrix_local.inverted()) for b in names]); wb = groups(s.o, names); P, Q = [skinned(points(s.o.data).astype('f8'), wb, M)], [wb]; own = [o for o in cloth if o.type == 'MESH' and len(o.vertex_groups)]
        for o in own: P.append(points(o.data).astype('f8')); Q.append(groups(o, names))
        P, Q = np.concatenate(P), np.concatenate(Q); live = Q.sum(1) > .5; P, Q = P[live], Q[live]; tree = near_tree(P)
        for o in cloth:
            if o.type == 'CURVE': o = meshed(o)
            if not len(o.vertex_groups):
                d, i = tree.query(points(o.data), k=4); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True); w = (Q[i] * w[..., None]).sum(1); arms = [k for k, n in enumerate(names) if free and o.name.startswith('Strap') and n[-2:] in ('.L', '.R') and n.startswith(('upper', 'fore', 'hand', 'palm', 'f_', 'thumb'))]; w[:, arms] = 0; w[:, names.index('spine.003')] += 1e-3; w /= w.sum(1, keepdims=True); weigh(o, {n: w[:, k] for k, n in enumerate(names) if w[:, k].max() > .004})
            m = o.modifiers.new('Follow', 'ARMATURE'); m.object = s.a2; o.modifiers.move(len(o.modifiers) - 1, 0)
            if flutter: beat(o, flutter)
    def _face(s):
        o = s.o; co = points(o.data).copy(); s.co = co; at = o.data.attributes.new('still', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', co.ravel()); o.shape_key_add(name='Basis')
        def add(n, p): k = o.shape_key_add(name=n); k.slider_min, k.slider_max = -4, 4; k.data.foreach_set('co', p.astype('f').ravel()); k.value = 0; s.keys[n] = k
        for ax, g in (('gazeX', (8, 0)), ('gazeY', (0, 8))): p = co.copy(); eyes(p, o, g); add(ax, p)
        s.add = add
    def morph(s, n):
        if n not in s.keys: p = s.co.copy(); morph(p, n, 1., 'L3'); s.add(n, p)
        return s.keys[n]
    def _hair(s, sway):
        face = np.unique([v for p in s.o.data.polygons if p.material_index == 3 for v in p.vertices]); tree = near_tree(s.co[face]); ghost = D.objects.new(s.who + '_ghost', s.o.data); g = drift(s.who, ghost); s.ghost = ghost
        for h in s.strands:
            ride(h, s.a, 'spine.006'); c = h.data; n = len(c.curves); p = np.empty(len(c.points) * 3, 'f'); c.attributes['position'].data.foreach_get('vector', p); r = p.reshape(n, -1, 3)[:, 0]; d, i = tree.query(r, k=3); w = 1 / (d + 1e-5); w /= w.sum(1, keepdims=True); i = face[i]
            for k in range(3): c.attributes.new(f'j{k}', 'INT', 'CURVE').data.foreach_set('value', i[:, k].astype('i'))
            c.attributes.new('jw', 'FLOAT_VECTOR', 'CURVE').data.foreach_set('vector', w.astype('f').ravel()); c.attributes.new('foot', 'FLOAT_VECTOR', 'CURVE').data.foreach_set('vector', r.ravel()); m = h.modifiers.new('Drift', 'NODES'); s.hairs = getattr(s, 'hairs', []) + [m]; m.node_group = g; soft = {'locks': 2.6, 'baby': 1.5, 'hair': 1.}.get(h.name.split('.')[0], 0); c.attributes.new('soft', 'FLOAT', 'CURVE').data.foreach_set('value', np.full(n, sway * soft, 'f'))
    # ---- playing ----
    def fk(s, basis, n):
        b = s.B[n]; up = s.fk(basis, b.parent.name) if b.parent else Matrix(); r = s.rel[n]
        if b.parent and b.parent.name == 'spine.003': r = r.copy(); r.translation = Vector((r.translation.x * s.swell[0], r.translation.y, r.translation.z * s.swell[1]))   # a full chest carries the shoulders out
        return up @ r @ basis.get(n, s.still[n])
    def put(s, f, n, q=None, eul=None, scale=None):
        b = s.a.pose.bones[n]
        if q is not None: b.rotation_mode = 'QUATERNION'; p = s.last.get(n); q = q.copy(); p and q.make_compatible(p); s.last[n] = q; b.rotation_quaternion = q; b.keyframe_insert('rotation_quaternion', frame=f)
        if eul is not None: b.rotation_mode = 'XYZ'; b.rotation_euler = eul; b.keyframe_insert('rotation_euler', frame=f)
        if scale is not None: b.scale = scale; b.keyframe_insert('scale', frame=f)
    def held_on(s, f, at, sides='LR', **k):
        """play() for one whose hands do not let go: where an arm is too short, the body is pulled after it."""
        s.e.location = at
        for _ in range(6):
            s.play(f, **k); v = max((s.short.get(x, Vector()) for x in sides), key=lambda v: v.length)
            if v.length < .0008: break
            s.e.location += v * 1.15
        else: print('slip', s.who, f, round(v.length, 3), flush=True)
        keyed(s.e, f, s.e.location)
    def float_hair(s, f, metres):
        """The tips of the long hair rise by so much: the plane falls away under them."""
        for m in s.hairs: n = m.node_group.nodes['Float'].outputs[0]; n.default_value = metres; n.keyframe_insert('default_value', frame=f)
    def play(s, f, more=None, breath=0., hands=None, face=None, gaze=(0, 0)):
        """One frame. `more`: degrees added to the pose of the still, by bone; `breath`: 0..1; `hands`: like friend(); `face`: added to the expression of the still; `gaze`: degrees added, right and up."""
        basis = {}; s.short = {}   # by how much, and which way, an arm is too short
        for n in ('spine.001', 'spine.002', 'spine.003', 'spine.004', 'spine.005', 'spine.006'):
            k = n.replace('.', '__'); r = np.array(s.pose.get(k, (0, 0, 0)), float) + np.array((more or {}).get(k, (0, 0, 0)), float); eul = Euler([math.radians(x) for x in r], 'XYZ'); s.put(f, n, eul=eul); m = eul.to_matrix().to_4x4(); loc = s.still[n].to_translation(); m.translation = loc; basis[n] = m
        for k, v in (more or {}).items():
            if k.startswith('spine'): continue
            n = k.replace('__', '.'); n = n[:-2] + '.' + n[-1] if n[-2:] in ('_L', '_R') else n; eul = Euler([math.radians(x + y) for x, y in zip(s.pose.get(k, (0, 0, 0)), v)], 'XYZ'); s.put(f, n, eul=eul); basis[n] = eul.to_matrix().to_4x4()
        s.swell = (1 + .013 * breath, 1 + .024 * breath); s.put(f, 'spine.003', scale=(s.swell[0], 1, s.swell[1])); inv = s.e.matrix_basis.inverted(); r3 = inv.to_3x3().normalized()
        for side, (at_, way, back, elbow) in (hands or s.hands).items():
            u, l, h = (x + side for x in ('upper_arm.', 'forearm.', 'hand.')); par = lambda n: s.fk(basis, s.B[n].parent.name) @ s.rel[n]; A = par(u).translation.copy(); T = inv @ Vector(at_); d = T - A; la, lb = s.B[u].length, s.B[l].length; n = min(d.length, (la + lb) * .995); slip = d.length - n; d.normalize(); s.short[side] = (s.e.matrix_basis.to_3x3().normalized() @ d) * slip; T = A + d * n; sd = (inv @ Vector(elbow)) - A; sd = (sd - d * sd.dot(d)).normalized(); c = (la * la + n * n - lb * lb) / (2 * la * n); E = A + d * la * c + sd * la * math.sqrt(max(0, 1 - c * c)); y1, y2 = (E - A).normalized(), (T - E).normalized(); x = y2.cross(y1).normalized()
            def turn_to(b, y, x_): x_ = (x_ - y * x_.dot(y)).normalized(); W = Matrix((x_, y, x_.cross(y))).transposed(); q = (par(b).to_3x3().normalized().inverted() @ W).to_quaternion(); s.put(f, b, q=q); basis[b] = q.to_matrix().to_4x4()
            y = (r3 @ Vector(way)).normalized(); z = r3 @ Vector(back); z = (z - y * z.dot(y)).normalized(); xh = y.cross(z); turn_to(u, y1, x); x2 = x - y2 * x.dot(y2); t = xh - y2 * xh.dot(y2); x2.normalize(); t.normalize(); half = x2 + t; turn_to(l, y2, half if half.length > .4 else x2); turn_to(h, y, xh)
        for n, v in (('gazeX', gaze[0] / 8), ('gazeY', gaze[1] / 8), *(face or {}).items()): k = s.keys.get(n) or s.morph(n); k.value = v; k.keyframe_insert('value', frame=f)

_beat = {}
def beat(o, amp):
    """Cloth in the wind: a field of small pushes that runs over the clothes, the same for a jacket and its pockets."""
    at = o.data.attributes.new('calm', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', points(o.data).ravel()); g = _beat.get(amp)
    if g is None or g.name not in D.node_groups:
        g = _beat[amp] = D.node_groups.new('Beat', 'GeometryNodeTree'); F = g.interface; F.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); F.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N, L = g.nodes, g.links.new; i, o_ = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); q = N.new('GeometryNodeInputNamedAttribute'); q.data_type = 'FLOAT_VECTOR'; q.inputs[0].default_value = 'calm'; t = N.new('GeometryNodeInputSceneTime'); w = N.new('ShaderNodeMath'); w.operation = 'MULTIPLY'; w.inputs[1].default_value = 7.; L(t.outputs['Seconds'], w.inputs[0]); n = N.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['Scale'].default_value = 7.5; n.inputs['Detail'].default_value = 1.5; L(q.outputs[0], n.inputs['Vector']); L(w.outputs[0], n.inputs['W']); c = N.new('ShaderNodeVectorMath'); c.operation = 'SUBTRACT'; c.inputs[1].default_value = (.5, .5, .5); L(n.outputs['Color'], c.inputs[0]); k = N.new('ShaderNodeVectorMath'); k.operation = 'SCALE'; k.inputs['Scale'].default_value = amp * 2; L(c.outputs[0], k.inputs[0]); p = N.new('GeometryNodeSetPosition'); L(i.outputs[0], p.inputs[0]); L(k.outputs[0], p.inputs['Offset']); L(p.outputs[0], o_.inputs[0])
    m = o.modifiers.new('Beat', 'NODES'); m.node_group = g; o.modifiers.move(len(o.modifiers) - 1, 0)
def drift(who, ghost):
    """Every hair goes with the piece of skin it grows on when the face moves, and its tip sways."""
    g = D.node_groups.new('Drift_' + who, 'GeometryNodeTree'); F = g.interface; F.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); F.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N, L = g.nodes, g.links.new
    def node(t, **k): n = N.new(t); [setattr(n, a, b) for a, b in k.items()]; return n
    def vm(op, a, b, scale=False):
        n = node('ShaderNodeVectorMath', operation=op); L(a, n.inputs[0]); L(b, n.inputs['Scale'] if scale else n.inputs[1]); return n.outputs[0]
    def named(n, t): q = node('GeometryNodeInputNamedAttribute', data_type=t); q.inputs[0].default_value = n; return q.outputs[0]
    i, o = node('NodeGroupInput'), node('NodeGroupOutput'); src = node('GeometryNodeObjectInfo'); src.inputs[0].default_value = ghost; mv = vm('SUBTRACT', node('GeometryNodeInputPosition').outputs[0], named('still', 'FLOAT_VECTOR')); sep = node('ShaderNodeSeparateXYZ'); L(named('jw', 'FLOAT_VECTOR'), sep.inputs[0]); total = None
    for k in range(3):
        q = node('GeometryNodeSampleIndex', data_type='FLOAT_VECTOR', domain='POINT'); L(src.outputs['Geometry'], q.inputs[0]); L(mv, q.inputs['Value']); L(named(f'j{k}', 'INT'), q.inputs['Index']); v = vm('SCALE', q.outputs[0], sep.outputs[k], True); total = v if total is None else vm('ADD', total, v)
    tm = node('GeometryNodeInputSceneTime'); ns = node('ShaderNodeTexNoise', noise_dimensions='4D'); ns.inputs['Scale'].default_value = 9.; ns.inputs['Detail'].default_value = 1; L(named('foot', 'FLOAT_VECTOR'), ns.inputs['Vector']); w = node('ShaderNodeMath', operation='MULTIPLY'); w.inputs[1].default_value = 1.1; L(tm.outputs['Seconds'], w.inputs[0]); L(w.outputs[0], ns.inputs['W']); half = node('ShaderNodeVectorMath', operation='SUBTRACT'); L(ns.outputs['Color'], half.inputs[0]); half.inputs[1].default_value = (.5, .5, .5)
    sp = node('GeometryNodeSplineParameter'); pw = node('ShaderNodeMath', operation='POWER'); L(sp.outputs[0], pw.inputs[0]); pw.inputs[1].default_value = 1.7; am = node('ShaderNodeMath', operation='MULTIPLY'); L(pw.outputs[0], am.inputs[0]); L(named('soft', 'FLOAT'), am.inputs[1]); a2 = node('ShaderNodeMath', operation='MULTIPLY'); L(am.outputs[0], a2.inputs[0]); a2.inputs[1].default_value = 3.; total = vm('ADD', total, vm('SCALE', half.outputs[0], a2.outputs[0], True))
    fl = node('ShaderNodeValue', name='Float'); fl.outputs[0].default_value = 0.; sl = node('GeometryNodeSplineLength'); lg = node('ShaderNodeMapRange'); L(sl.outputs[0], lg.inputs['Value']); lg.inputs['From Min'].default_value = .10; lg.inputs['From Max'].default_value = .26; m1 = node('ShaderNodeMath', operation='MULTIPLY'); L(lg.outputs[0], m1.inputs[0]); L(pw.outputs[0], m1.inputs[1]); m2 = node('ShaderNodeMath', operation='MULTIPLY'); L(m1.outputs[0], m2.inputs[0]); L(fl.outputs[0], m2.inputs[1]); up = node('ShaderNodeCombineXYZ'); L(m2.outputs[0], up.inputs[2]); total = vm('ADD', total, up.outputs[0])   # only what is long: a plait, no fringe
    st = node('GeometryNodeSetPosition'); L(i.outputs[0], st.inputs[0]); L(total, st.inputs['Offset']); L(st.outputs[0], o.inputs[0]); return g

def keyed(o, f, loc=None, rot=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_mode = 'XYZ'; o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
class Shaken:
    """A camera on a shoulder: slow drift, small tremble."""
    def __init__(s, cam): s.c = cam; s.p = cam.location.copy(); s.q = cam.rotation_euler.to_quaternion(); s.e = cam.rotation_euler.copy()
    def at(s, f, t, drift_=.006, deg=.35, seed=1, jolt_=(0, 0, 0), move=(0, 0, 0)):
        p = Vector((nz(t, seed, .5), nz(t, seed + 1, .6), nz(t, seed + 2, .55))) * drift_; r = Vector((nz(t, seed + 3, .8) + .35 * nz(t, seed + 6, 3.1), nz(t, seed + 4, .7) + .35 * nz(t, seed + 7, 2.7), nz(t, seed + 5, .6))) * deg + Vector(jolt_); q = s.q @ Euler([math.radians(x) for x in r], 'XYZ').to_quaternion(); e = q.to_euler('XYZ', s.e); s.e = e; keyed(s.c, f, s.p + s.q @ Vector(move) + p, e)
