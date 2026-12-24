# The friends themselves on the bones of the film's figures: a figure goes on being posed and led by the hands, its body is not drawn, and what its bones do is carried over to theirs. Read by film.py.
RIDER = dict(Nigar='Nigar', Rauf='Rauf', You='Eli', NigarWork='Nigar', RaufWork='Rauf', YouWork='Eli', IlkinWork='Ilkin')
NOW, WORK, WORKS = 0, ('NigarWork', 'RaufWork', 'YouWork', 'IlkinWork'), (101, 104, 109)   # on the ground, where more than their hands is seen: without harness and headset; the near hands of the other shots are crew.py's, made for that
SHOULDER = int(os.environ.get("WWSH", 120)); PLAIN = .85
def _bare(d, b): d = d.normalized(); b = (b - d * b.dot(d)).normalized(); return Matrix((d, b, d.cross(b))).transposed()
class Rider:
    ONE = {'Pelvis': 'root', 'Spine': 'spine04', 'Spine1': 'spine03', 'Spine2': 'spine01', 'Neck': 'neck01', 'Head': 'head'}
    def __init__(s, fig):
        s.fig = fig; name = RIDER[fig.who]; _, q = bring('Rider' + name, fig.root, (-.014, 0, -.889)); s.arm = q['Rider_Bones_' + name]; s.mesh = [o for o in q.values() if o.type == 'MESH']; [o.__setattr__('hide_render', True) for o in s.mesh if o.name.startswith('Rig_') and fig.who in WORK]; s.headset = next((o for o in s.mesh if o.name.startswith('Headset')), None); D = {b.name: b.head_local.copy() for b in fig.arm.data.bones}; P = {b.name[6:]: b.head_local.copy() for b in s.arm.data.bones}; s.map = dict(s.ONE); A_ = {k: Matrix.Identity(3) for k in s.ONE}; s.D, s.P = D, P
        for k in 'LR':
            two = {f'{k} Clavicle': (f'clavicle.{k}', f'upperarm01.{k}', f'{k} UpperArm'), f'{k} UpperArm': (f'upperarm02.{k}', f'lowerarm01.{k}', f'{k} Forearm'), f'{k} Forearm': (f'lowerarm02.{k}', f'wrist.{k}', f'{k} Hand'), f'{k} Thigh': (f'upperleg02.{k}', f'lowerleg01.{k}', f'{k} Calf'), f'{k} Calf': (f'lowerleg02.{k}', f'foot.{k}', f'{k} Foot')}; first = {'clavicle': 'clavicle.', 'upperarm02': 'upperarm01.', 'lowerarm02': 'lowerarm01.', 'upperleg02': 'upperleg01.', 'lowerleg02': 'lowerleg01.'}
            for u, (d, e, v) in two.items(): s.map[u] = d; a = D[first[d.split('.')[0]] + k]; A_[u] = (P[v] - P[u]).normalized().rotation_difference((D[e] - a).normalized()).to_matrix()
            s.map[f'{k} Foot'] = f'foot.{k}'; A_[f'{k} Foot'] = Matrix.Identity(3); w = f'wrist.{k}'; s.map[f'{k} Hand'] = w; H = A_[f'{k} Hand'] = _bare(D[f'finger3-1.{k}'] - D[w], D[f'finger2-1.{k}'] - D[f'finger5-1.{k}']) @ _bare(P[f'{k} Finger2'] - P[f'{k} Hand'], P[f'{k} Finger1'] - P[f'{k} Finger4']).transposed()
            for f in range(5):
                way = H
                for j in range(3):
                    u = f'{k} Finger{f}{j or ""}'; d = f'finger{f + 1}-{j + 1}.{k}'; s.map[u] = d
                    if j < 2: way = (H @ (P[f'{k} Finger{f}{j + 1}'] - P[u])).normalized().rotation_difference((D[f'finger{f + 1}-{j + 2}.{k}'] - D[d]).normalized()).to_matrix() @ H
                    A_[u] = way
        s.A = A_; s.order = [b.name[6:] for b in s.arm.data.bones]; s.up = {b.name[6:]: b.parent.name[6:] if b.parent else None for b in s.arm.data.bones}; s.rest = {b.name[6:]: b.matrix_local.copy() for b in s.arm.data.bones}; s.hip = (P['L Thigh'] + P['R Thigh']) / 2; s.look = (0., 0.); s.mood, s.bare = 0., fig.who in WORK; s.seed = {'Nigar': 3, 'Rauf': 8, 'Eli': 14, 'Ilkin': 21}[name]; s.eyes = {}; s.grasp = {}; s.around = {}
        for k in 'LR': S0, E0, W0 = (P[f'{k} {n}'] for n in ('UpperArm', 'Forearm', 'Hand')); s.A[f'{k} hinge'] = (E0 - S0).cross(W0 - E0).normalized()
        
        for b in s.arm.pose.bones: b.rotation_mode = 'QUATERNION'
        for o in s.mesh:   # keeping the volume blows up a shoulder whose arm hangs down: there the plain way of bending is mixed in, elsewhere volume is kept
            m = next((m for m in o.modifiers if m.type == 'ARMATURE'), None)
            if not m or not m.use_deform_preserve_volume or not o.name.startswith('Rider'): continue
            co = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); near = np.minimum(*(np.linalg.norm(co - np.array(P[f'{k} UpperArm'], 'f'), axis=1) for k in 'LR')); w_ = PLAIN * np.clip((.24 - near) / .10, 0, 1); g = o.vertex_groups.new(name='PlainBend')
            for q in np.unique(np.round(w_ * 20)): q and g.add([int(i) for i in np.nonzero(np.round(w_ * 20) == q)[0]], float(q) / 20, 'REPLACE')
            n = o.modifiers.new('Plain', 'ARMATURE'); n.object = m.object; n.use_deform_preserve_volume = False; n.use_multi_modifier = True; n.vertex_group = 'PlainBend'; o.modifiers.move(len(o.modifiers) - 1, list(o.modifiers).index(m) + 1)
            w_ = np.clip((.27 - near) / .11, 0, 1); g = o.vertex_groups.new(name='EaseShoulder')
            for q in np.unique(np.round(w_ * 10)): q and g.add([int(i) for i in np.nonzero(np.round(w_ * 10) == q)[0]], float(q) / 10, 'REPLACE')
            c = o.modifiers.new('EaseShoulder', 'CORRECTIVE_SMOOTH'); c.factor = .5; c.iterations = SHOULDER; c.smooth_type = 'LENGTH_WEIGHTED'; c.rest_source = 'ORCO'; c.vertex_group = 'EaseShoulder'; o.modifiers.move(len(o.modifiers) - 1, list(o.modifiers).index(m) + 2)   # the cap of a shoulder keeps the shape it has at rest
    def headless(s):   # seen through his own eyes
        import bmesh
        s.bare = True
        for o in s.mesh:
            if o.name.startswith('Headset'): continue
            up_ = s.P['Neck'].z + (.0 if o.name.startswith('Rider') else .2); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z > up_ and abs(v.co.y) < .11], context='VERTS'); b.to_mesh(o.data); b.free()
    def tell(s, f, look=None, mood=None): s.eyes[f] = (look or s.look, s.mood if mood is None else mood)   # where the eyes go at a frame
    def settle(s, f, dg):
        a = s.fig.arm.evaluated_get(dg); B = a.pose.bones; R = {}; at = {}; dr = lambda n: (B[n].matrix.to_3x3().normalized() @ s.fig.rest[n].transposed()); hipd = (B['upperleg01.L'].head + B['upperleg01.R'].head) / 2
        for u, d in s.map.items(): R[u] = dr(d) @ s.A[u]
        for k in 'LR':   # half of the hand's turn about the forearm is the forearm's own
            ax = (R[f'{k} Forearm'] @ (s.P[f'{k} Hand'] - s.P[f'{k} Forearm'])).normalized(); q = (R[f'{k} Hand'] @ R[f'{k} Forearm'].transposed()).to_quaternion(); tw = (2 * math.atan2(Vector((q.x, q.y, q.z)).dot(ax), q.w) + math.pi) % (2 * math.pi) - math.pi; R[f'{k} Forearm'] = Matrix.Rotation(tw * .5, 3, ax) @ R[f'{k} Forearm']
        for k in 'LR':   # an arm put up takes its shoulder with it
            d = B[f'lowerarm01.{k}'].head - B[f'upperarm01.{k}'].head; up_ = R['Spine2'] @ Vector((0, 0, 1)); h = d.normalized().dot(up_); lift = .42 * ease((h + .15) / .95); R[f'{k} Clavicle'] = Matrix.Rotation(lift * (1 if k == 'L' else -1), 3, R['Spine2'] @ Vector((1, 0, 0))) @ R[f'{k} Clavicle']
        M_ = {}
        for u in s.order:
            p = s.up[u]
            if p is None: at[u] = hipd + R[u] @ (s.P[u] - s.hip)
            else: at[u] = at[p] + R[p] @ (s.P[u] - s.P[p])
            if u not in R: R[u] = R[p] if p else Matrix.Identity(3)
            if u.endswith('UpperArm') and u[0] in s.fig.to:   # the hand goes where the figure's hand is, whatever the length of the arm
                k = u[0]; w = B[f'wrist.{k}'].head.copy(); w = w + R[f'{k} Hand'] @ Vector(); S0 = at[u]; el = B[f'lowerarm01.{k}'].head; l1, l2 = (s.P[f'{k} Forearm'] - s.P[u]).length, (s.P[f'{k} Hand'] - s.P[f'{k} Forearm']).length; v = w - S0; d = max(abs(l1 - l2) + .002, min(l1 + l2 - .002, v.length)); v.normalize(); ca = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d); side = el - S0; side = (side - v * side.dot(v)).normalized(); E = S0 + v * (l1 * ca) + side * (l1 * math.sqrt(max(0, 1 - ca * ca)))
                n_ = (E - S0).cross(S0 + v * d - E); n_ = n_.normalized() if n_.length > 1e-5 else side.cross(v); hinge = s.A[f'{k} hinge']; g = f'{k} Forearm'; h0 = s.P[f'{k} Hand'] - s.P[g]   # an elbow bends one way only: the sleeve must not be wrung there
                R[u] = _bare(E - S0, n_) @ _bare(s.P[g] - s.P[u], hinge).transposed(); R[g] = _bare(S0 + v * d - E, n_) @ _bare(h0, hinge).transposed(); ax = (S0 + v * d - E).normalized(); q = (R[f'{k} Hand'] @ R[g].transposed()).to_quaternion(); tw = (2 * math.atan2(Vector((q.x, q.y, q.z)).dot(ax), q.w) + math.pi) % (2 * math.pi) - math.pi; R[g] = Matrix.Rotation(tw * .5, 3, ax) @ R[g]
        for k, pen in s.grasp.items(): s.hold(k, a.matrix_world.inverted() @ pen.evaluated_get(dg).matrix_world, R, at)
        for k, at_f in s.around.items():
            if f in at_f: s.clasp(k, a.matrix_world.inverted() @ (s.fig.parent.evaluated_get(dg).matrix_world if s.fig.parent else Matrix()), at_f[f], R, at)
        s.look, s.mood = s.eyes.get(f, (s.look, s.mood)); self_ = s.face(f, R, at)
        for u in s.order:
            m = (R[u] @ s.rest[u].to_3x3()).to_4x4(); m.translation = at[u]; M_[u] = m; p = s.up[u]; b = s.arm.pose.bones['Bip01 ' + u]; basis = s.rest[u].inverted() @ (s.rest[p] @ M_[p].inverted() if p else Matrix()) @ m; q = basis.to_quaternion()
            if b.rotation_quaternion.dot(q) < 0: q.negate()
            if u in self_: basis.translation = basis.translation + s.rest[u].to_3x3().inverted() @ Vector(self_[u])
            b.rotation_quaternion = q; b.keyframe_insert('rotation_quaternion', frame=f)
            if p is None or u in self_: b.location = basis.translation; b.keyframe_insert('location', frame=f)
def _hold(s, k, M, R, at):
    """Thumb, first and middle finger close on a pen (M: its point at the origin, its body along Z), each with its pad on the pen's side"""
    t, ax = M.translation, (M.to_3x3() @ Vector((0, 0, 1))).normalized(); off = lambda p: ((p - t) - ax * (p - t).dot(ax)).normalized(); d0 = off(at[f'{k} Finger01']); two = [Matrix.Rotation(q, 3, ax) @ d0 for q in (1.9, -1.9)]; two.sort(key=lambda d: d.dot(off(at[f'{k} Finger1']) - off(at[f'{k} Finger2'])))
    for n, d, along in ((0, d0, .036), (1, two[1], .031), (2, two[0], .023)):
        U = [f'{k} Finger{n}{j}' for j in ('', '1', '2')]; pad = s.P[U[2]] + (s.P[U[2]] - s.P[U[1]]).normalized() * .017; to = t + ax * along + d * .0105
        for _ in range(60):
            for j in (0, 1, 2):
                tip = at[U[2]] + R[U[2]] @ (pad - s.P[U[2]]); q = Matrix.Identity(3) if (to - tip).length < 4e-4 else Quaternion().slerp((tip - at[U[j]]).rotation_difference(to - at[U[j]]), (.6, .45, .25)[j]).to_matrix()
                for i in range(j, 3):
                    R[U[i]] = q @ R[U[i]]
                    if i > j: at[U[i]] = at[U[i - 1]] + R[U[i - 1]] @ (s.P[U[i]] - s.P[U[i - 1]])
Rider.hold = _hold
def _clasp(s, k, M, how, R, at):
    """The hand closes round a cylinder (a cup, a flask, a lid): every joint of a finger bends until the next one lies on it, the thumb goes round the other way"""
    C, ax, r, much, foot, own = how; C = M @ Vector(C); ax = (M.to_3x3() @ Vector(ax)).normalized(); off = lambda p: (p - C) - ax * (p - C).dot(ax); dr = R[f'{k} Hand'] @ s.A[f'{k} Hand'].transposed(); W = {u: dr @ s.A[u] for u in s.P if u.startswith(f'{k} Finger') and u in s.A}; pos = dict(at); near = off(at[f'{k} Finger2']); hinge = ax if off(at[f'{k} Finger2'] - at[f'{k} Hand'] + C).cross(-near).dot(ax) > 0 else -ax
    for n in (1, 2, 3, 4):
        U = [f'{k} Finger{n}{j}' for j in ('', '1', '2')]; end = s.P[U[2]] + (s.P[U[2]] - s.P[U[1]]).normalized() * .020
        under = foot is not None and (pos[U[0]] - C).dot(ax) < foot; rad = .012 if under else own.get(n, r)   # a finger lower than the cup's foot folds in under it
        for j in range(3):
            nxt = s.P[U[j + 1]] if j < 2 else end; arm_ = W[U[j]] @ (nxt - s.P[U[j]]); pick = 0.
            for a in np.linspace(-.5, ((.95, 1.05, .45) if under else (1.45, 1.7, 1.2))[j], 90):
                pick = a
                if off(pos[U[j]] + Matrix.Rotation(a, 3, hinge) @ arm_).length <= rad + (.0125, .0115, .0095)[j]: break
            q = Matrix.Rotation(pick, 3, hinge)
            for i in range(j, 3): W[U[i]] = q @ W[U[i]]
            if j < 2: pos[U[j + 1]] = pos[U[j]] + W[U[j]] @ (nxt - s.P[U[j]])
    U = [f'{k} Finger0{j}' for j in ('', '1', '2')]; end = s.P[U[2]] + (s.P[U[2]] - s.P[U[1]]).normalized() * .020; low = .45; far = {u: W[u].copy() for u in U}
    for j in range(3):   # the thumb: from well away, joint by joint, until it lies on the other side
        nxt = s.P[U[j + 1]] if j < 2 else end; arm_ = W[U[j]] @ (nxt - s.P[U[j]]); arm_ = Matrix.Rotation(low if j == 0 else 0., 3, off(pos[U[0]]).normalized().cross(ax) * (1 if hinge.dot(ax) > 0 else -1)) @ arm_; pick = 0.
        for a in np.linspace(.9, -1.5, 120):
            pick = a
            if off(pos[U[j]] + Matrix.Rotation(a, 3, hinge) @ arm_).length <= r + (.027, .019, .012)[j]: break
        q = Matrix.Rotation(pick, 3, hinge) @ Matrix.Rotation(low if j == 0 else 0., 3, off(pos[U[0]]).normalized().cross(ax) * (1 if hinge.dot(ax) > 0 else -1))
        for i in range(j, 3): W[U[i]] = q @ W[U[i]]
        if j < 2: pos[U[j + 1]] = pos[U[j]] + W[U[j]] @ (nxt - s.P[U[j]])
    if foot is not None:   # a small cup is held by the fingertips: the thumb's pad comes to it from the other side
        W.update(far); to = C + ax * .012 + Matrix.Rotation(-1.05, 3, hinge) @ off(at[f'{k} Finger2']).normalized() * (r + .017); [pos.__setitem__(U[j + 1], pos[U[j]] + W[U[j]] @ (s.P[U[j + 1]] - s.P[U[j]])) for j in (0, 1)]
        for _ in range(60):
            for j in (0, 1, 2):
                tip = pos[U[2]] + W[U[2]] @ (end - s.P[U[2]]); q = Quaternion().slerp((tip - pos[U[j]]).rotation_difference(to - pos[U[j]]), (.30, .16, .22)[j]).to_matrix()
                for i in range(j, 3):
                    W[U[i]] = q @ W[U[i]]
                    if i > j: pos[U[i]] = pos[U[i - 1]] + W[U[i - 1]] @ (s.P[U[i]] - s.P[U[i - 1]])
    for n in range(5):
        for j in ('', '1', '2'):
            u = f'{k} Finger{n}{j}'; R[u] = R[u].to_quaternion().slerp(W[u].to_quaternion(), much).to_matrix(); p = s.up[u]
            if j: at[u] = at[p] + R[p] @ (s.P[u] - s.P[p])
Rider.clasp = _clasp
def clasped(b, k, f, C, axis, r, way, much=1., foot=None, own={}, off=.024):
    """A hand round something round: the middle of it at C, its length along axis (the thumb's side), its radius r; the fingers set out along `way`. Returns what has to be keyed."""
    up = Vector(axis).normalized(); w = Vector(way); w = (w - up * w.dot(up)).normalized(); n = w.cross(up) if k == 'R' else up.cross(w); wrist = Vector(C) + n * (r + off) - w * .062
    if b.rider: b.rider.around.setdefault(k, {})[f] = (Vector(C), up, r, much, foot, own)
    return b.hand(k, wrist + w * .12, w, n, .12)
def _face(s, f, R, at):
    """Eyes that go ahead of the head, lids that blink, a face that is not a mask. mood: 0 calm, 1 afraid"""
    t = f / FPS; r = random.Random(s.seed); k = 0.; b = r.uniform(.3, 1.6)
    while b < t + 1:   # one blink every two to four seconds
        k = max(k, 1 - min(1, abs(t - b) / .085)); b += r.uniform(1.6, 3.8) * (1 - .35 * s.mood)
    if getattr(s, 'shut', False): k = 1.   # asleep
    hold_ = int(t / .75 + s.seed); j = random.Random(hold_ * 7 + s.seed); yaw, pitch = s.look[0] + j.uniform(-.045, .045), s.look[1] + j.uniform(-.03, .02); H = R['Head']
    for e in ('LEye', 'REye'): R[e] = H @ Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(-pitch, 3, 'Y')
    m = s.mood; down = mix(.0034, .0006, m) + (.0100 - mix(.0034, .0006, m)) * ease(k) - .0022 * min(0, pitch) / -.3 * -1; out = {}
    for q in 'LR':
        c = 1 if q == 'L' else -1; out[f'{q}EyeBlinkTop'] = (0, 0, -down); out[f'{q}EyeBlinkBottom'] = (0, 0, mix(.0010, .0014, m)); out[f'{q}InnerEyebrow'] = (0, -c * .0016 * m, .0042 * m - .0008 * (1 - m)); out[f'{q}OuterEyebrow'] = (0, 0, .0010 * m); out[f'{q}MouthCorner'] = (-.0010 * m, c * .0022 * m, -.0022 * m); out[f'{q}Caninus'] = (0, c * .0005 * m, .0012 * m)
    g = getattr(s, 'glad', 0.)   # a smile with the mouth shut: its corners out and up, the lower lids with them
    if g:
        for q, c in (('L', 1), ('R', -1)): x_, y_, z_ = out[f'{q}MouthCorner']; out[f'{q}MouthCorner'] = (x_ - .0022 * g, y_ + c * .0042 * g, z_ + .0046 * g); x_, y_, z_ = out[f'{q}EyeBlinkBottom']; out[f'{q}EyeBlinkBottom'] = (x_, y_, z_ + .0012 * g)
    if m: R['MJaw'] = H @ Matrix.Rotation(.085 * m, 3, 'Y'); [R.__setitem__(u, R['MJaw']) for u in ('MBottomLip', 'LMouthBottom', 'RMouthBottom', 'MTongue') if u in s.P]
    return out
Rider.face = _face
def riser_grip(b, much=1.25):   # both fists round the front risers, as on the ropes of a swing: the palms look at each other, the first finger is uppermost
    out = []; b.curl('L', much, .75); b.curl('R', much, .75); [b.bend(f'finger1-1.{k_}', b.side[k_][0], (.55) * c_) for k_, c_ in (('L', 1), ('R', -2.4))]
    for k, c in (('L', 1), ('R', -1)): d = Vector((.90, -c * .12, .42)).normalized(); back = Vector((0, c, .10)); back = (back - d * back.dot(d)).normalized(); q = b.root.matrix_basis; p = Vector((.052, c * .188, .90)) + back * .030 + d * (.15 - .086); m = q.to_3x3().normalized(); out.append(b.hand(k, q @ p, m @ d, m @ back, .15))
    return out
def settle_riders(frames):
    who = [b.rider for b in BODIES if getattr(b, 'rider', None)]
    if not who: return
    for b in who: b.headset and b.bare and setattr(b.headset, 'hide_render', True)
    hid = [(m, m.show_viewport) for o in S.objects for m in o.modifiers if o.type == 'MESH']; [setattr(m, 'show_viewport', False) for m, _ in hid]
    for f in frames:
        S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); [r.settle(f, dg) for r in who]
    [setattr(m, 'show_viewport', v) for m, v in hid]
