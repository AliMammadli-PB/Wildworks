# The friends themselves on the bones of the film's figures: a figure goes on being posed and led by the hands, its body is not drawn, and what its bones do is carried over to theirs. Read by film.py.
RIDER = dict(Nigar='Nigar', Rauf='Rauf', You='Eli')
def _bare(d, b): d = d.normalized(); b = (b - d * b.dot(d)).normalized(); return Matrix((d, b, d.cross(b))).transposed()
class Rider:
    ONE = {'Pelvis': 'root', 'Spine': 'spine04', 'Spine1': 'spine03', 'Spine2': 'spine01', 'Neck': 'neck01', 'Head': 'head'}
    def __init__(s, fig):
        s.fig = fig; name = RIDER[fig.who]; _, q = bring('Rider' + name, fig.root, (-.014, 0, -.889)); s.arm = q['Rider_Bones_' + name]; s.mesh = [o for o in q.values() if o.type == 'MESH']; D = {b.name: b.head_local.copy() for b in fig.arm.data.bones}; P = {b.name[6:]: b.head_local.copy() for b in s.arm.data.bones}; s.map = dict(s.ONE); A_ = {k: Matrix.Identity(3) for k in s.ONE}; s.D, s.P = D, P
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
        s.A = A_; s.order = [b.name[6:] for b in s.arm.data.bones]; s.up = {b.name[6:]: b.parent.name[6:] if b.parent else None for b in s.arm.data.bones}; s.rest = {b.name[6:]: b.matrix_local.copy() for b in s.arm.data.bones}; s.hip = (P['L Thigh'] + P['R Thigh']) / 2; s.look = (0., 0.)
        for b in s.arm.pose.bones: b.rotation_mode = 'QUATERNION'
    def settle(s, f, dg):
        a = s.fig.arm.evaluated_get(dg); B = a.pose.bones; R = {}; at = {}; dr = lambda n: (B[n].matrix.to_3x3().normalized() @ s.fig.rest[n].transposed()); hipd = (B['upperleg01.L'].head + B['upperleg01.R'].head) / 2
        for u, d in s.map.items(): R[u] = dr(d) @ s.A[u]
        for k in 'LR':   # half of the hand's turn about the forearm is the forearm's own
            ax = (R[f'{k} Forearm'] @ (s.P[f'{k} Hand'] - s.P[f'{k} Forearm'])).normalized(); q = (R[f'{k} Hand'] @ R[f'{k} Forearm'].transposed()).to_quaternion(); tw = (2 * math.atan2(Vector((q.x, q.y, q.z)).dot(ax), q.w) + math.pi) % (2 * math.pi) - math.pi; R[f'{k} Forearm'] = Matrix.Rotation(tw * .5, 3, ax) @ R[f'{k} Forearm']
        M_ = {}
        for u in s.order:
            p = s.up[u]
            if p is None: at[u] = hipd + R[u] @ (s.P[u] - s.hip)
            else: at[u] = at[p] + R[p] @ (s.P[u] - s.P[p])
            if u not in R: R[u] = R[p] if p else Matrix.Identity(3)
            if u.endswith('UpperArm') and u[0] in s.fig.to:   # the hand goes where the figure's hand is, whatever the length of the arm
                k = u[0]; w = B[f'wrist.{k}'].head.copy(); w = w + R[f'{k} Hand'] @ Vector(); S0 = at[u]; el = B[f'lowerarm01.{k}'].head; l1, l2 = (s.P[f'{k} Forearm'] - s.P[u]).length, (s.P[f'{k} Hand'] - s.P[f'{k} Forearm']).length; v = w - S0; d = max(abs(l1 - l2) + .002, min(l1 + l2 - .002, v.length)); v.normalize(); ca = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d); side = el - S0; side = (side - v * side.dot(v)).normalized(); E = S0 + v * (l1 * ca) + side * (l1 * math.sqrt(max(0, 1 - ca * ca)))
                R[u] = (R[u] @ (s.P[f'{k} Forearm'] - s.P[u])).normalized().rotation_difference((E - S0).normalized()).to_matrix() @ R[u]; g = f'{k} Forearm'; R[g] = (R[g] @ (s.P[f'{k} Hand'] - s.P[g])).normalized().rotation_difference((S0 + v * d - E).normalized()).to_matrix() @ R[g]
        for u in s.order:
            m = (R[u] @ s.rest[u].to_3x3()).to_4x4(); m.translation = at[u]; M_[u] = m; p = s.up[u]; b = s.arm.pose.bones['Bip01 ' + u]; basis = s.rest[u].inverted() @ (s.rest[p] @ M_[p].inverted() if p else Matrix()) @ m; q = basis.to_quaternion()
            if b.rotation_quaternion.dot(q) < 0: q.negate()
            if 'EyeBlinkTop' in u: basis.translation = basis.translation + s.rest[u].to_3x3().inverted() @ Vector((0, 0, -.0016))
            b.rotation_quaternion = q; b.keyframe_insert('rotation_quaternion', frame=f)
            if p is None or 'EyeBlinkTop' in u: b.location = basis.translation; b.keyframe_insert('location', frame=f)
def settle_riders(frames):
    who = [b.rider for b in BODIES if getattr(b, 'rider', None)]
    if not who: return
    hid = [(m, m.show_viewport) for o in S.objects for m in o.modifiers if o.type == 'MESH']; [setattr(m, 'show_viewport', False) for m, _ in hid]
    for f in frames:
        S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); [r.settle(f, dg) for r in who]
    [setattr(m, 'show_viewport', v) for m, v in hid]
