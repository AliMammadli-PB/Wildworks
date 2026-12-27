"""The machinery for the wolf, the boar and the rabbits (wolf.py, boar.py, hare.py): bodies grown from muscles and bones laid out in centimetres, their own skeletons and clips, and the hair of animals.py.
Eyes under lids, cupped ears and fur of cards come from pelt.py.
Clips: Idle, Look, Walk, Run, Attack, Eat, Howl (the wolf), Hurt, Die. They face -Y like the deer; real size in metres; feet at the ground.
make() writes Art/genesis/animals/<Name>.glb; clay() draws the bare form in grey."""
import sys, math
from math import sin, cos, pi, atan2, acos, hypot
import numpy as np, bpy, cv2
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
from skimage.measure import marching_cubes
sys.path.insert(0, str(Path(__file__).parent)); import animals as A, pelt
from animals import Skin, coat, material, OUT
from pelt import noise, unit
rng = np.random.default_rng(9); FPS = 30

# A muscle: bone it belongs to, from (forward, up, side), radius, to, radius, how soft it runs into the rest, (narrower forward, up, side)
def M(bone, a, ra, b, rb, k=3., s=(1, 1, 1)): return dict(bone=bone, a=a, ra=ra, b=b, rb=rb, k=k, s=s)
def toes(bone, f, z, x, gap, r, out=1.1): return [q for d in (-gap * 1.5, -gap * .5, gap * .5, gap * 1.5) for q in (M(bone, (f - abs(d) * .35, z, x + d), r, (f + 3.4 - abs(d) * .5, z - 1., x + d * out), r * .94, .35), M(bone, (f + 3.4 - abs(d) * .5, z - 1., x + d * out), r * .92, (f + 5. - abs(d) * .5, z - 2.6, x + d * out * 1.02), r * .72, .4))]
def ring(bone, c, lean, high, wide, half, round_, k):  # a disc that looks forward and down by `lean`: the snout
    ax, up = np.array([cos(lean), -sin(lean), 0], np.float32), np.array([sin(lean), cos(lean), 0], np.float32); c_ = np.array(c, np.float32)
    def f(P): Q = P - c_; l, v, x = np.abs(Q @ ax) - half + round_, Q @ up, Q[..., 2]; q = (np.hypot(v / high, x / wide) - 1) * min(high, wide) + round_; return np.hypot(np.maximum(l, 0), np.maximum(q, 0)) + np.minimum(np.maximum(l, q), 0) - round_
    return dict(M(bone, c, max(high, wide), tuple(np.array(c) + .01), max(high, wide), k), f=f)
SIDES = ('Shoulder', 'Upper', 'Fore', 'Hand', 'Toe', 'Thigh', 'Shank', 'Foot', 'HToe', 'Ear')
CHAIN = [('Root', 'Spine', None), ('Spine', 'Chest', 'Root'), ('Chest', 'Neck', 'Spine'), ('Neck', 'Head', 'Chest'), ('Head', 'HeadEnd', 'Neck'), ('Jaw', 'JawEnd', 'Head'), ('Ear', 'EarEnd', 'Head'), ('Tail1', 'Tail2', 'Root'), ('Tail2', 'Tail3', 'Tail1'), ('Tail3', 'TailEnd', 'Tail2'),
         ('Shoulder', 'Upper', 'Chest'), ('Upper', 'Fore', 'Shoulder'), ('Fore', 'Hand', 'Upper'), ('Hand', 'Toe', 'Fore'), ('Toe', 'ToeEnd', 'Hand'), ('Thigh', 'Shank', 'Root'), ('Shank', 'Foot', 'Thigh'), ('Foot', 'HToe', 'Shank'), ('HToe', 'HToeEnd', 'Foot')]
world = lambda p: np.array([p[2], -p[0], p[1]]) / 100   # (forward, up, side) in cm to the place in metres

def cone(P, a, ra, b, rb, s=(1, 1, 1)):  # distance to a round bar that grows from ra to rb; s squeezes it about its own middle. P: (n, 3) forward, up, side
    s = np.array(s, np.float32); a, b = np.array(a, np.float32), np.array(b, np.float32); c = (a + b) / 2; P = (P - c) / s; a, b = (a - c) / s, (b - c) / s; d = b - a; t = np.clip(((P - a) @ d) / max(float(d @ d), 1e-6), 0, 1); return (np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)) * float(s.min()) ** .5
def melt(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def grown(parts, step, lo, hi, carve=()):  # a skin over muscles. carve: (centre, radius, k) hollows. Half is worked out, the other half is its mirror
    n = [int((h - l) / step) + 1 for l, h in zip(lo, hi)]; ax = [lo[i] + np.arange(n[i], dtype=np.float32) * step for i in range(3)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); D = np.full(n, 30, np.float32)
    def near(a, b, r): return tuple(slice(max(0, int((min(a[i], b[i]) - r - lo[i]) / step)), max(0, int((max(a[i], b[i]) + r - lo[i]) / step) + 2)) for i in range(3))
    for q in parts:
        i = near(q['a'], q['b'], max(q['ra'], q['rb']) + q['k'] + 4); D[i] = melt(D[i], q['f'](G[i]) if 'f' in q else cone(G[i], q['a'], q['ra'], q['b'], q['rb'], q['s']), q['k'])
    for a, ra, b, rb, k in carve: i = near(a, b, max(ra, rb) + k + 2); D[i] = -melt(-D[i], cone(G[i], a, ra, b, rb), k)
    D = np.maximum(D, .05 - G[..., 1])   # the soles stand flat
    D = np.concatenate([D[:, :, :0:-1], D], 2); V, F, _, _ = marching_cubes(D, 0, spacing=(step,) * 3); V += np.array([lo[0], lo[1], -hi[2] + ((hi[2] - lo[2]) / step - n[2] + 1) * step]); return V, F

def solid(name, V, F, faces):  # to a Blender mesh in metres, made lighter and smooth, with a picture layout
    W = np.stack([V[:, 2], -V[:, 0], V[:, 1]], 1) / 100; me = bpy.data.meshes.new(name); me.from_pydata(W.tolist(), [], F.tolist()); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('s', 'SMOOTH'); m.factor, m.iterations = .5, 3; bpy.ops.object.modifier_apply(modifier='s')
    if len(F) > faces: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = faces / len(F); bpy.ops.object.modifier_apply(modifier='d')
    me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); t = np.array([q.vertices for q in me.loop_triangles]); vol = np.einsum('ij,ij->i', v[t[:, 0]], np.cross(v[t[:, 1]], v[t[:, 2]])).sum()
    if vol < 0: me.flip_normals()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); return o
def laid(o):  # both sides share nothing; islands by the way they look
    for q in bpy.context.selected_objects: q.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.25, island_margin=.004); bpy.ops.object.mode_set(mode='OBJECT'); o.data.uv_layers[0].name = 'UVMap'
def tucked(o, eye, deep):  # where two pieces of the skin meet, the edge of each dives under the other: no ledge to be seen. The edge of the eye's socket stays
    me = o.data; n = len(me.polygons); use = {}
    for p in me.polygons:
        for k in p.edge_keys: use[k] = use.get(k, 0) + 1
    rim = np.unique([v for k, c in use.items() if c == 1 for v in k]).astype(int); P = np.array([me.vertices[i].co for i in rim]).reshape(-1, 3); N = np.array([me.vertices[i].normal for i in rim]).reshape(-1, 3)
    if len(rim):
        for i, p, m, far in zip(rim, P, N, eye.near(P) > 2.6): me.vertices[i].co = p - m * deep / 100 * far
def alike(objs, eye):  # where the pieces meet they are lit as one skin: near an edge the light direction is taken from all of them; gives back what to set once the edges are tucked in
    got = []
    for o in objs:
        me = o.data; n = len(me.vertices); P, N = np.empty(n * 3), np.empty(n * 3); me.vertices.foreach_get('co', P); me.vertices.foreach_get('normal', N); P, N = P.reshape(-1, 3), N.reshape(-1, 3); use = {}
        for p in me.polygons:
            for k in p.edge_keys: use[k] = use.get(k, 0) + 1
        rim = np.zeros(n, bool); rim[[v for k, c in use.items() if c == 1 for v in k]] = True; E = np.array(list(use)); ring = rim.copy(); ring[E[rim[E].any(1)].ravel()] = True; got.append((P, N, rim, ring & (eye.near(P) > 2.6)))
    A, B = np.concatenate([P[~r] for P, _, r, _ in got]), np.concatenate([N[~r] for _, N, r, _ in got]); T = pelt.cKDTree(A)
    for P, N, _, on in got:
        if on.any(): d, i = T.query(P[on], k=10); N[on] = unit((B[i] / (d[..., None] + 1e-4)).sum(1))
    return [N for _, N, _, _ in got]
def places(o): n = len(o.data.vertices); v = np.empty(n * 3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); return np.stack([-v[:, 1], v[:, 2], v[:, 0]], 1) * 100
def fold(P, W, D, names, hip, knee, side, soft):  # the skin between flank and thigh. Bound to the nearest muscle alone it would travel with the thigh and slide over the flank; here the share of the leg falls off with the angle in front of the thigh bone, more slowly than the bone ever turns, so that the skin gives way in one long soft fold
    a = np.array([b.endswith(side) and b[:-2] in ('Thigh', 'Shank', 'Foot', 'HToe') for b in names]); body = np.array([b in ('Root', 'Spine', 'Chest') for b in names]); s = 1 if side == '_L' else -1; q, v = P[:, :2] - np.array(hip[:2]), np.array(knee[:2]) - np.array(hip[:2]); k = np.hypot(*v); r = np.hypot(*q.T) / k
    turn = np.degrees(np.arctan2(v[0] * q[:, 1] - v[1] * q[:, 0], q @ v)); t0 = -55 * (1 - soft_(r, .35, 1.)) + 4; share = (1 - np.clip((turn - t0) / (125 - t0), 0, 1)) ** 1.2; high = soft_(turn, 25, 70); share = share * (1 - soft_(r, 1. - .3 * high, 1.5 + .4 * high) * soft_(turn, 8, 24)); m = soft_(turn, t0 - 12, t0 + 12) * soft_(-turn, -150, -110) * soft_(P[:, 2] * s, .05 * k, .20 * k) * soft_(-r, -2.1, -1.9)
    had = W[:, a].sum(1); want = had * (1 - m) + share * m; up = np.where(turn < -70, turn + 360, turn); want = np.where(up > 110, np.minimum(want, np.maximum((up - 125) / 165, share)), want); T = np.exp(-(D[:, body] - D[:, body].min(1, keepdims=True)) / soft); T /= T.sum(1, keepdims=True); L = np.where(had[:, None] > .02, W[:, a] / np.maximum(had[:, None], 1e-6), (np.array(names)[a] == 'Thigh' + side)[None]); rest = 1 - had
    out = W * np.where(rest > .02, (1 - want) / np.maximum(rest, 1e-6), 0)[:, None]; out[:, body] += T * np.where(rest > .02, 0, 1 - want)[:, None]; out[:, a] = L * want[:, None]; return out
def soft_(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def held(o, parts, soft, firm=None, limb=1., hind=None):  # limb: how much narrower than `soft` a leg fades into the trunk and the joints of a foot into each other. each point follows the bones of the muscles it lies on; firm: from where to where forward the skull takes over, so that the lids stay in their places when the neck turns
    P = places(o).astype(np.float32); names, W = shares(P, parts, soft, limb, hind)
    order = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, order, 0, 1); W /= W.sum(1, keepdims=True)
    if firm and 'Head' in names: k = np.clip((P[:, 0] - firm[0]) / (firm[1] - firm[0]), 0, 1); k = k * k * (3 - 2 * k); W *= 1 - k[:, None]; W[:, names.index('Head')] += k
    for j, b in enumerate(names):
        g = o.vertex_groups.new(name=b)
        for i in np.flatnonzero(W[:, j]): g.add([int(i)], float(W[i, j]), 'REPLACE')
def evened(o, forward, up, reach, radius):  # about that place each point follows the bones as the skin all round it does (cm): the skin folds there in one wide band, not in a sharp crease
    P = places(o); names = [g.name for g in o.vertex_groups]; W = np.zeros((len(P), len(names)))
    for i, v in enumerate(o.data.vertices):
        for g in v.groups: W[i, g.group] = g.weight
    k = 1 - soft_(np.hypot(P[:, 0] - forward, P[:, 1] - up) / reach, .5, 1.); on = np.flatnonzero(k > .01); tree = pelt.cKDTree(P); new = W[on].copy()
    for j, (i, q) in enumerate(zip(on, tree.query_ball_point(P[on], radius * 2))): q = np.array(q); q = q[P[q, 2] * P[i, 2] >= 0]; w = np.exp(-((P[q] - P[i]) ** 2).sum(1) / radius ** 2); new[j] += (w @ W[q] / w.sum() - new[j]) * k[i]
    order = np.argsort(-new, 1)[:, 4:]; np.put_along_axis(new, order, 0, 1); new /= new.sum(1, keepdims=True)
    for g in o.vertex_groups: g.remove(on.tolist())
    for j, i in enumerate(on):
        for c in np.flatnonzero(new[j]): o.vertex_groups[int(c)].add([int(i)], float(new[j, c]), 'REPLACE')
def shares(P, parts, soft, limb, hind):  # how much of each bone every point follows
    best = {}
    for q in parts:
        for side in ((1, 'L'), (-1, 'R')) if q['bone'] in SIDES else ((0, ''),):
            Q = P * np.array([1, 1, side[0] or 1], np.float32); b = q['bone'] + ('_' + side[1] if side[1] else ''); d = cone(Q, q['a'], q['ra'], q['b'], q['rb'], q['s']); best[b] = np.minimum(best.get(b, 1e3), d)
    names = list(best); D = np.stack([best[b] for b in names], 1); leg = np.array([b[:-2] in SIDES for b in names]); end = np.array([b[:-2] in ('Hand', 'Toe', 'Foot', 'HToe') for b in names]); own = D.argmin(1); width = np.where(end[own][:, None], soft * min(1, limb * .8), np.where((leg[None] & ~leg[own][:, None]), soft * limb, soft)); W = np.exp(-(D - D.min(1, keepdims=True)) / width); W[W < .03] = 0; W /= W.sum(1, keepdims=True)
    for side in ('_L', '_R') if hind else (): W = fold(P, W, D, names, *hind, side, soft)   # hind: the joints of hip and knee
    return names, W
def only(o, bone): o.vertex_groups.new(name=bone).add(list(range(len(o.data.vertices))), 1., 'REPLACE')
def spike(a, b, r, bone, side, mat, n=7):  # a claw, tooth or tusk piece, bent a little
    a, b = world(a), world(b); a[0] *= side; b[0] *= side; d = Vector(b - a); q = d.to_track_quat('Z', 'Y'); V, F = [], []
    for k, w in ((0, 1.), (.35, .92), (.7, .6)): V += [Vector(a) + q @ Vector((cos(2 * pi * i / n) * r * w / 100, sin(2 * pi * i / n) * r * w / 100, 0)) + d * k for i in range(n)]
    V.append(Vector(b)); F = [(j * n + i, j * n + (i + 1) % n, j * n + n + (i + 1) % n, j * n + n + i) for j in range(2) for i in range(n)] + [(2 * n + i, 2 * n + (i + 1) % n, 3 * n) for i in range(n)]
    me = bpy.data.meshes.new('spike'); me.from_pydata([tuple(v) for v in V], [], F); o = bpy.data.objects.new('spike', me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); me.uv_layers.new(name='UVMap'); me.polygons.foreach_set('use_smooth', [True] * len(F)); only(o, bone); return o

def tusk(line, r, bone, side, mat, n=8, foot=1.):  # a curved tooth, thinner and thinner; foot: how thick it is where it leaves the gum
    pts = [Vector(world(p) * np.array([side, 1, 1])) for p in line]; fine = []
    for i in range(len(pts) - 1): a, b, c, d = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]; fine += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (0, .33, .67)]
    V = []; m = len(fine)
    for i, p in enumerate(fine): d = fine[min(i + 1, m - 1)] - fine[max(i - 1, 0)]; q = d.to_track_quat('Z', 'Y'); w = r * (1 - i / m) ** .6 * (foot + (1 - foot) * min(1, i / m * 3)) / 100; V += [tuple(p + q @ Vector((cos(2 * pi * k / n) * w, sin(2 * pi * k / n) * w, 0))) for k in range(n)]
    V.append(tuple(pts[-1])); F = [(j * n + i, j * n + (i + 1) % n, j * n + n + (i + 1) % n, j * n + n + i) for j in range(m - 1) for i in range(n)] + [((m - 1) * n + i, (m - 1) * n + (i + 1) % n, m * n) for i in range(n)]
    me = bpy.data.meshes.new('tusk'); me.from_pydata(V, [], F); o = bpy.data.objects.new('tusk', me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); me.uv_layers.new(name='UVMap'); me.polygons.foreach_set('use_smooth', [True] * len(F)); only(o, bone); return o

# --- colours ---------------------------------------------------------------------------------------------------------
def mix(a, b, t): return a + (np.array(b, float) - a) * np.clip(t, 0, 1)[:, None]
def at(P): return -P[:, 1] * 100, P[:, 2] * 100, np.abs(P[:, 0]) * 100   # forward, up, side in centimetres

def soft(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def stouter(f, z, x, J, chains, more, foot, top, reach=None):  # thicker limbs: every point goes away from its bone; foot: how much wider the paw, top: where it begins (two heights); reach: how far from the bone it ends (full to the first, none from the second), so that the belly between two legs is not torn
    P = np.stack([f, z, x], 1); best, at_ = np.full(len(P), 1e9), P.copy()
    for names in chains:
        for a, b in zip(names, names[1:]):
            a, b = np.array(J[a], float), np.array(J[b], float); d = b - a; q = a + np.clip((P - a) @ d / (d @ d), 0, 1)[:, None] * d; r = np.linalg.norm(P - q, axis=1); on = r < best; best[on] = r[on]; at_[on] = q[on]
    k = 1 - soft(z, *top); paw = 1 - soft(z, 7, 12); g = 1 + (more * k * (1 - paw) + foot * paw) * (1 if reach is None else 1 - soft(best, *reach)); O = P - at_; return at_[:, 0] + O[:, 0] * g, at_[:, 1] + O[:, 1] * np.where(z > 12, g, 1 + (g - 1) * soft(z, 9, 12)), at_[:, 2] + O[:, 2] * g
# --- bones and clips ---------------------------------------------------------------------------------------------------
def rig(name, J):
    a = bpy.data.armatures.new(name + 'Rig'); o = bpy.data.objects.new('Armature', a); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT')
    for b, end, up in CHAIN:
        for s, t in ((1, '_L'), (-1, '_R')) if b in SIDES else ((1, ''),):
            e = a.edit_bones.new(b + t); m = np.array([s, 1, 1]); e.head, e.tail = Vector(world(J[b]) * m), Vector(world(J[end]) * m); e.align_roll(Vector((0, 0, 1)) if abs(e.vector.normalized().z) < .8 else Vector((0, 1, 0)))
            if up: e.parent = a.edit_bones[up + (t if up in SIDES else '')]
    bpy.ops.object.mode_set(mode='OBJECT')
    for p in o.pose.bones: p.rotation_mode = 'QUATERNION'
    return o
class Mover:  # poses in the side view: every bone's turn is a pitch (radians, nose up) and sometimes a turn sideways or a roll
    def __init__(s, arm, J): s.arm, s.J = arm, {k: np.array(v[:2], float) for k, v in J.items()}; s.B = {b.name: b.matrix_local.to_3x3() for b in arm.data.bones}; s.up = {b.name: b.parent.name if b.parent else None for b in arm.data.bones}
    @staticmethod
    def turned(v, a): return np.array([v[0] * cos(a) - v[1] * sin(a), v[0] * sin(a) + v[1] * cos(a)])
    @staticmethod
    def angle(v): return atan2(v[1], v[0])
    def limb(s, names, base, turn, target, foot, bend):  # upper and lower bone to the joint above the foot; gives the pitches
        a, b, c, d = names; J = s.J; heel = np.array(target) - s.turned(J[d] - J[c], foot); l1, l2 = np.linalg.norm(J[b] - J[a]), np.linalg.norm(J[c] - J[b]); v = heel - base; r = min(max(np.linalg.norm(v), abs(l1 - l2) + .5), (l1 + l2) * .995)
        k = acos(np.clip((l1 * l1 + r * r - l2 * l2) / (2 * l1 * r), -1, 1)) * bend; w = s.angle(v) + k; knee = base + np.array([cos(w), sin(w)]) * l1; end = base + v / max(np.linalg.norm(v), 1e-6) * r
        return w - s.angle(J[b] - J[a]), s.angle(end - knee) - s.angle(J[c] - J[b])
    def pose(s, frame, move=(0, 0), pitch=0., spine=0., chest=0., neck=0., head=0., jaw=0., yaw=0., neckyaw=0., tail=(0, 0, 0), wag=0., ears=0., roll=0., feet=None, limp=None):
        J = s.J; A = {}; X = lambda a: Matrix.Rotation(-a, 3, 'X'); Z = lambda a: Matrix.Rotation(a, 3, 'Z'); R = Matrix.Rotation(roll, 3, 'Y')   # forward is -Y: nose up is a turn about -X
        p = {'Root': pitch, 'Spine': pitch + spine, 'Chest': pitch + spine + chest}; at = {'Root': J['Root'] + np.array(move, float)}
        at['Spine'] = at['Root'] + s.turned(J['Spine'] - J['Root'], p['Root']); at['Chest'] = at['Spine'] + s.turned(J['Chest'] - J['Spine'], p['Spine']); on = lambda b, j: at[b] + s.turned(J[j] - J[b], p[b])
        for b in ('Root', 'Spine', 'Chest'): A[b] = X(p[b])
        A['Neck'] = Z(neckyaw) @ X(p['Chest'] + neck); A['Head'] = Z(neckyaw + yaw) @ X(p['Chest'] + neck + head); A['Jaw'] = A['Head'] @ X(-jaw)
        for t in ('_L', '_R'): A['Ear' + t] = A['Head'] @ X(-ears)   # above nought: pricked forward, below: laid back
        q = p['Root']
        for i, b in enumerate(('Tail1', 'Tail2', 'Tail3')): q -= tail[i]; A[b] = Z(wag * (i + 1) * .6) @ X(q)
        for i, t in enumerate(('_L', '_R')):
            (ff, fz, fa), (hf, hz, ha) = (feet or REST)[i], (feet or REST)[i + 2]
            if limp is not None: turn = dict(zip(('Shoulder', 'Upper', 'Fore', 'Hand', 'Toe', 'Thigh', 'Shank', 'Foot', 'HToe'), limp[i])); [A.__setitem__(b + t, X(p['Chest' if j < 5 else 'Root'] + v)) for j, (b, v) in enumerate(turn.items())]; continue
            sh = p['Chest'] + np.clip(-ff * getattr(s, 'swing', .006), -.25, .25); top = on('Chest', 'Shoulder'); base = top + s.turned(J['Upper'] - J['Shoulder'], sh); u, l = s.limb(('Upper', 'Fore', 'Hand', 'Toe'), base, 0, J['Toe'] + (ff, fz), fa, -1); A['Shoulder' + t], A['Upper' + t], A['Fore' + t], A['Hand' + t], A['Toe' + t] = X(sh), X(u), X(l), X(fa), X(min(0, fa) * .5 + max(0, fa) * .2)
            u, l = s.limb(('Thigh', 'Shank', 'Foot', 'HToe'), on('Root', 'Thigh'), 0, J['HToe'] + (hf, hz), ha, 1); A['Thigh' + t], A['Shank' + t], A['Foot' + t], A['HToe' + t] = X(u), X(l), X(ha), X(min(0, ha) * .5 + max(0, ha) * .2)
        for b, m in A.items():
            m = R @ m; up = s.up[b]; m0 = (R @ A[up]) if up else Matrix.Identity(3); B = s.B[b]; pb = s.arm.pose.bones[b]; k = (B.inverted() @ m0.inverted() @ m @ B).to_quaternion(); old = getattr(s, 'last', {}).get(b)
            if old and old.dot(k) < 0: k.negate()
            s.__dict__.setdefault('last', {})[b] = k.copy(); pb.rotation_quaternion = k; pb.keyframe_insert('rotation_quaternion', frame=frame)
            if not up: pb.location = B.inverted() @ Vector((0, -move[0] / 100, move[1] / 100)); pb.keyframe_insert('location', frame=frame)
    def clip(s, name, seconds, f):  # f(t from 0 to 1) gives the pose
        low = getattr(s, 'low', {}).get(name, 0.); ends = isinstance(low, tuple); low = low[0] if ends else low; g = f; lo = lambda t: low * (1 - ease(t, (0, 0), (.18, 1), (.82, 1), (1, 0)) if ends else 1); f = (lambda t: {**g(t), 'neck': g(t).get('neck', 0) - lo(t), 'head': g(t).get('head', 0) + lo(t) * .8}) if low else f; act = bpy.data.actions.new(name); act.use_fake_user = True; s.arm.animation_data_create(); s.arm.animation_data.action = act; s.last = {}; n = round(seconds * FPS)
        for i in range(n + 1): s.pose(i, **f(i / n))
REST = [(0, 0, 0)] * 4
def ease(t, *keys):  # soft line through (time, value)
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b: u = max(0, (t - a) / (b - a)); return x + (y - x) * u * u * (3 - 2 * u)
    return keys[-1][1]
def step(t, phase, duty, reach, lift, curl):  # one foot of a gait: on the ground it goes straight back, in the air it is folded and thrown ahead
    u = (t - phase) % 1
    if u < duty: k = u / duty; return reach * (.5 - k), 0., -.75 * max(0, k - .72) / .28 * .8
    k = (u - duty) / (1 - duty); e = k * k * (3 - 2 * k); return reach * (e - .5), lift * sin(pi * k) ** .9, -(.6 * (1 - k) ** 2 + curl * sin(pi * min(1, k * 1.15)))
def clips(m, w):  # w: wolf or not
    S = lambda t, k=1, p=0.: sin(2 * pi * (k * t + p)); droop = (0, 0, 0)
    m.clip('Idle', 4, lambda t: dict(move=(0, .35 * S(t)), chest=.012 * S(t), neck=.03 * S(t, 1, .2), head=-.02 * S(t), tail=(.04 * S(t, 1, .1), 0, 0), wag=.09 * S(t, 2), ears=.1 * max(0, S(t, 1, .4)) ** 6))
    m.clip('Look', 4, lambda t: dict(move=(0, .3 * S(t)), neck=ease(t, (0, 0), (.2, .16), (.8, .16), (1, 0)), head=ease(t, (0, 0), (.2, -.1), (.8, -.1), (1, 0)), yaw=ease(t, (0, 0), (.22, .5), (.42, .5), (.62, -.55), (.8, -.5), (1, 0)), neckyaw=ease(t, (0, 0), (.24, .25), (.42, .25), (.66, -.28), (.8, -.25), (1, 0)), ears=ease(t, (0, 0), (.15, .2), (.85, .2), (1, 0)), wag=.08 * S(t, 2)))
    r, l = (62, 7) if w else (46, 6)
    m.clip('Walk', 1.0, lambda t: dict(move=(0, -1. + .6 * S(t, 2)), pitch=.012 * S(t, 2, .2), neck=(-.06 if w else -.08) + .045 * S(t, 2, .1), head=.08 - .03 * S(t, 2), wag=.12 * S(t), tail=(.05, .04 * S(t, 2), 0), feet=[step(t, p, .62, r, l, .8) for p in (.25, .75, 0, .5)]))
    r, l = (82, 15) if w else (66, 11)
    m.clip('Run', .44 if w else .42, lambda t: dict(move=(0, -4 + 3.2 * S(t, 1, .62)), pitch=.10 * S(t, 1, .1), spine=.15 * S(t, 1, .32), chest=.10 * S(t, 1, .32), neck=(-.28 if w else -.1) - .13 * S(t, 1, .2), head=.22 - .05 * S(t, 1, .2), jaw=.16 if w else .04, ears=-.45, tail=(.75 if w else .5, .25 + .18 * S(t, 1, .1), .15), feet=[step(t, p, .28, r, l, 1.2) for p in (.50, .62, .0, .1)]))
    if w: m.clip('Attack', .9, lambda t: dict(move=(ease(t, (0, 0), (.28, -9), (.46, 22), (.62, 20), (1, 0)), ease(t, (0, 0), (.28, -10), (.46, 3), (.62, -2), (1, 0))), pitch=ease(t, (0, 0), (.28, -.07), (.44, .12), (.62, .02), (1, 0)), chest=ease(t, (0, 0), (.28, -.05), (.46, .06), (1, 0)), neck=ease(t, (0, 0), (.28, -.42), (.46, -.25), (.6, -.4), (1, 0)), head=ease(t, (0, 0), (.28, .3), (.44, .42), (.52, .05), (.75, .2), (1, 0)), jaw=ease(t, (0, 0), (.22, .12), (.42, .72), (.5, .0), (.7, .15), (1, 0)), yaw=.18 * sin(18 * t) * ease(t, (0, 0), (.5, 0), (.56, 1), (.78, 0), (1, 0)), ears=ease(t, (0, 0), (.15, -.7), (.8, -.6), (1, 0)), tail=(ease(t, (0, 0), (.3, .5), (.8, .4), (1, 0)), 0, 0),
                                               feet=[(ease(t, (0, 0), (.3, 0), (.45, 24), (.7, 22), (.85, 8), (1, 0)), ease(t, (0, 0), (.3, 0), (.4, 11), (.5, 0), (.72, 0), (.85, 4), (1, 0)), ease(t, (0, 0), (.3, 0), (.38, -.9), (.5, 0), (1, 0)))] * 2 + REST[:2]))
    else: m.clip('Attack', .9, lambda t: dict(move=(ease(t, (0, 0), (.3, -6), (.5, 16), (.65, 13), (1, 0)), ease(t, (0, 0), (.3, -6), (.52, 2), (1, 0))), pitch=ease(t, (0, 0), (.3, -.07), (.52, .1), (1, 0)), neck=ease(t, (0, 0), (.32, -.42), (.52, .3), (.68, .1), (1, 0)), head=ease(t, (0, 0), (.32, -.2), (.52, .42), (.7, .1), (1, 0)), yaw=ease(t, (0, 0), (.32, -.15), (.52, .3), (1, 0)), jaw=ease(t, (0, 0), (.4, .18), (.7, .1), (1, 0)), ears=ease(t, (0, 0), (.2, -.5), (.8, -.5), (1, 0)), feet=[(ease(t, (0, 0), (.32, 0), (.5, 15), (.75, 13), (1, 0)), ease(t, (0, 0), (.32, 0), (.42, 7), (.52, 0), (.78, 0), (.88, 3), (1, 0)), ease(t, (0, 0), (.32, 0), (.42, -.7), (.52, 0), (1, 0)))] * 2 + REST[:2]))
    d = (-.95, .12) if w else (-.62, .1); down = lambda t: ease(t, (0, 0), (.14, 1), (.86, 1), (1, 0)); sag = -9 if w else -5
    m.clip('Eat', 5, lambda t: dict(move=(0, sag * down(t)), pitch=(-.13 if w else -.06) * down(t), chest=-.06 * down(t), neck=d[0] * down(t) + .03 * S(t, 7) * down(t), head=d[1] * down(t) + .07 * S(t, 7, .3) * down(t), jaw=.14 * (1 + S(t, 14)) * down(t), wag=.06 * S(t, 2), yaw=.12 * S(t, 3) * down(t)))
    if w: m.clip('Howl', 4, lambda t: dict(neck=ease(t, (0, 0), (.2, .42), (.8, .42), (1, 0)), head=ease(t, (0, 0), (.22, .55), (.8, .55), (1, 0)) + .02 * S(t, 5), jaw=ease(t, (0, 0), (.2, 0), (.3, .24), (.75, .2), (.85, 0), (1, 0)), ears=ease(t, (0, 0), (.2, -.6), (.8, -.6), (1, 0)), chest=ease(t, (0, 0), (.2, .05), (.8, .05), (1, 0))))
    m.clip('Hurt', .5, lambda t: dict(move=(ease(t, (0, 0), (.25, -7), (1, 0)), ease(t, (0, 0), (.25, -6), (1, 0))), spine=ease(t, (0, 0), (.25, .1), (1, 0)), neck=ease(t, (0, 0), (.25, .2), (1, 0)), head=ease(t, (0, 0), (.25, -.25), (1, 0)), yaw=ease(t, (0, 0), (.25, .5), (1, 0)), jaw=ease(t, (0, 0), (.2, .4), (1, 0)), ears=ease(t, (0, 0), (.2, -.7), (1, 0))))
    z = m.J['Root'][1]; half = 9.5 if w else 14
    def die(t): # the legs give way, it rolls on its side and lies
        k = ease(t, (0, 0), (.62, 1)); q = ease(t, (0, 0), (.3, 1)); b = .8 * sin(pi * min(1, max(0, (t - .62) / .2)))
        def leg(i): u = .5 + .5 * i; return [-.1 * k, (.5 - .4 * u) * k + .7 * q * (1 - k), -(.55 - .3 * u) * k - .8 * q * (1 - k), -(.5 + .2 * u) * k, -.5 * k, (.25 + .15 * u) * k + .3 * q * (1 - k), -.25 * k - .4 * q * (1 - k), (.15 - .25 * u) * k + .2 * q * (1 - k), -.6 * k]
        return dict(move=(6 * k, -(z - half) * ease(t, (0, 0), (.25, .07), (.6, 1)) + b), roll=1.5 * ease(t, (0, 0), (.15, .08), (.6, 1)), neck=-.35 * k, head=.15 * k, jaw=.16 * k, tail=(.35 * k, .15 * k, 0), ears=-.3 * k, limp=[leg(0), leg(1)])
    m.clip('Die', 1.2, die)

# What each is dressed in. where: the parts of the body by place (forward, up, side in cm, length of hair); fur: (leaves, part, width, lift, more); bare: skin without hair
def make(name, w, look=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS; J, parts, u = w['joints'], w['body'], w['unit']; (la, lz), (lb, lw) = w['lip']; way = lambda v: np.array([v[2], -v[0], v[1]], float); allp = np.array([q[e] for q in parts for e in 'ab']); out, eye = [], None
    def kept(V, F, on): F = F[on]; used = np.unique(F); new = np.zeros(len(V), int); new[used] = np.arange(len(used)); return V[used], new[F]
    # the head and the feet are grown finer than the rest; the pieces lie over one another a little where they meet
    V, F = grown(parts, w['step'], [allp[:, 0].min() - 20 * u, -1.2 * u, 0], [allp[:, 0].max() + 6 * u, allp[:, 1].max() + 20 * u, 26 * u], w['cuts']); mid = V[F].mean(1); lap = .7 * u; stay = np.ones(len(F), bool); front = max(q['f'][1] for q in w['zones'])
    for q in w['zones']: (f0, f1), (z0, z1) = q['f'], q['z']; stay &= ~((mid[:, 0] > f0 + lap) & (mid[:, 0] < f1 - lap * (f1 < front)) & (mid[:, 1] < z1 - lap) & (mid[:, 1] > z0 + lap * (z0 > 0)))
    out.append((solid(name, *kept(V, F, stay), w['faces']), 1.))
    for q in w['zones']:
        V, F = grown(parts, q['step'], [q['f'][0], q['z'][0] if q['z'][0] > 0 else -1.2 * u, 0], [q['f'][1], q['z'][1], 22 * u], w['cuts'])
        if eye is None:   # the first is the head: the sockets are cut out of it, lids laid over them
            W = np.stack([V[:, 2], -V[:, 0], V[:, 1]], 1) / 100; bvh = pelt.BVHTree.FromPolygons(W.tolist(), F.tolist()); e = dict(w['eye']); eye = pelt.Eye(bvh, world(e.pop('at')), way(e.pop('look')), e.pop('r') / 100, gaze=way(e.pop('gaze')), **e); m = W[F].mean(1); m[:, 0] = np.abs(m[:, 0]); V, F = kept(V, F, ~eye.inside(m)); eye.f0, eye.z0 = -eye.h[1] * 100, eye.h[2] * 100; print('WW eye at', (eye.h * 100).round(1))
        out.append((solid(name + 'Part', V, F, q['faces']), q['share']))
    lit = alike([o for o, _ in out], eye); [tucked(o, eye, w.get('tuck', .16) * u) for o, _ in out]; [o.data.normals_split_custom_set_from_vertices(n.tolist()) for (o, _), n in zip(out, lit)]
    body = out[0][0]; [held(o, parts, w['soft'], w['firm'], w.get('limb', 1.), (w['joints']['Thigh'], w['joints']['Shank']) if w.get('fold') else None) for o, _ in out]; wet, dry = bpy.data.materials.new('wet'), bpy.data.materials.new('dry')
    V, F = grown([M('Jaw', a, ra, b, rb, 1.5 * u, (1, .8, 1)) for a, ra, b, rb in w['jaw']], .3 * u, [J['Jaw'][0] - 10 * u, J['JawEnd'][1] - 8 * u, 0], [J['JawEnd'][0] + 6 * u, J['Jaw'][1] + 8 * u, 13 * u]); jaw = solid(name + 'Jaw', V, F, 1600); only(jaw, 'Jaw'); out.append((jaw, 1.6))
    for side in (1, -1): o = eye.lids(side, dry, wet); only(o, 'Head'); out.append((o, 2.2)); e = dict(w['ears']); o = pelt.ear(world(e.pop('root')), way(e.pop('axis')), way(e.pop('face')), e.pop('high') / 100, e.pop('width') / 100, side, e.pop('form'), **{'thick': .0035 * u, **e}); only(o, 'Ear_L' if side > 0 else 'Ear_R'); out.append((o, 1.3))
    for o, share in out: o.data.attributes.new('share', 'FLOAT', 'FACE').data.foreach_set('value', [share] * len(o.data.polygons)); o.data.uv_layers or o.data.uv_layers.new(name='UVMap')
    objs = [o for o, _ in out]
    with bpy.context.temp_override(active_object=body, selected_objects=objs, selected_editable_objects=objs): bpy.ops.object.join()
    laid(body); me = body.data; share = np.empty(len(me.polygons), np.float32); me.attributes['share'].data.foreach_get('value', share); pelt.spread(body, share)
    if w.get('even'): evened(body, *w['even'])
    s = Skin(body); s.leg = s.W[:, [i for i, q in enumerate(s.names) if q[:-2] in ('Fore', 'Hand', 'Toe', 'Shank', 'Foot', 'HToe')]].sum(1); s.flow = lambda P, N, leg: (lambda d: unit(d - N * (d * N).sum(1, keepdims=True)))(w['flow'](P, N) + rng.normal(0, .12, P.shape))
    line = lambda f: lz + (f - la) / (lb - la) * (lw - lz); kind = np.empty(len(me.vertices) * 3, np.float32); me.attributes['ear'].data.foreach_get('vector', kind); kind = kind.reshape(-1, 3); sel = (kind[:, 0] > 0) & ((kind[:, 2] == 1) | (np.abs(kind[:, 1]) < .8)); leaf = pelt.cKDTree(np.concatenate([s.V[sel], s.V[s.T[sel[s.T].all(1)]].mean(1)])); eared = (np.abs(kind).max(1) > 0)[s.T].any(1)
    of_ear = (np.abs(kind).max(1) > 0)[s.T].all(1); hollow = kind[s.T, 2].mean(1) < .3; skins = hollow[of_ear]   # the hollow side of an ear is known by its skin, not by where it looks: near the edges both sides look the same way
    on_ear = np.abs(kind).max(1) > 0; near_ear, its = pelt.cKDTree(s.V[on_ear]), kind[on_ear]; ear_skin = pelt.BVHTree.FromPolygons(s.V.tolist(), s.T[on_ear[s.T].all(1)].tolist()); w['vu'] = lambda P: its[near_ear.query(P)[1]][:, :2].T   # how high in the ear (0 to 1) and from its inner edge (-1) to its outer one (1)
    ew = unit(way(w['ears']['face'])); opens = lambda P, N: N[:, 0] * np.sign(P[:, 0]) * ew[0] + N[:, 1] * ew[1] + N[:, 2] * ew[2] > .05   # does this side of the ear look the way it opens
    def mouth(P, N): f, z, x = at(P); return (f > J['Jaw'][0] + 2 * u) & (np.abs(z - line(f)) < 1.5 * u) & (np.abs(N[:, 2]) > .75) & (x < w.get('gape', 3.4))
    bare = lambda P: w['bare'](P, *at(P))
    def paint(P, N, ears=True):  # ears: the leaves that grow beside an ear do not take its colours
        c = w['coat'](P, N); m = mouth(P, N); f, z, x = at(P); c[m & (f < w.get('inner', 1e9))] = w.get('gum', (92, 40, 38)); edge = w.get('lipline', dict(half=.45 * u, back=(J['Jaw'][0] + 5 * u - .01, J['Jaw'][0] + 5 * u))); c = mix(c, (26, 20, 19), np.clip(1.1 - np.abs(z - line(f)) / edge['half'], 0, 1) * soft(f, *edge['back']) * ~(m & (f < w.get('inner', 1e9))) * w.get('lips', 1.)); c = mix(c, (24, 19, 17), eye.liner(P, **w['almond']) if 'almond' in w else np.clip((w.get('liner', 1.30) - eye.near(P)) / .28, 0, 1))
        if w.get('streak'): c = mix(c, (52, 42, 35), np.clip(1.2 - np.hypot((f - eye.f0 - 2.6) / 2.4, (z - eye.z0 + .9 + (f - eye.f0) * .18) / .55), 0, 1) * .8)
        e = (leaf.query(P)[0] < w.get('leaf', .006)) & (w['earzone'](P) if 'earzone' in w else True) & ears; into = e & opens(P, N)
        if 'earlook' in w:   # the ear's own colours: (P, colour so far, height, breadth, this side is the inner one, it is on the ear)
            d, i = near_ear.query(P); on, into = np.zeros(len(P)), opens(P, N)
            for k in np.flatnonzero((d < 3.5 * w.get('leaf', .006)) & ears).tolist(): h = ear_skin.find_nearest(P[k].tolist(), .007 * u); q = h[1] @ Vector(N[k].tolist()) if h[0] is not None else 0; on[k] = abs(q) > .5; into[k] = into[k] if h[0] is None else skins[h[2]] == (q > 0)   # the skull beside the ear keeps its own colour; the ear is so thin that the nearest skin may be the other one: then it looks the other way
            return w['earlook'](P, c, its[i, 0], its[i, 1], into, on)
        c = mix(c, w['inside'], 1. * into); back = .85 * (e & ~into); c = mix(c, w['outside'], back); return w['tip'](P, c, 1. * e) if 'tip' in w else c
    mid, nn = s.V[s.T].mean(1), s.N[s.T].mean(1); base = None if 'groom' in w else pelt.ground(s, paint, A.SIZE, lambda P: bare(P) | (eye.near(P) < 3) | (P[:, 1] < w['fine'])); 
    if 'groom' in w:   # every hair by itself in a picture of its own size, and the grain of the nose
        g = dict(w['groom']); n = g.pop('size'); base = pelt.ground(s, paint, n, lambda P: bare(P) | (eye.near(P) < 3) | (w['close'](P) if 'close' in w else False), 7); col, h, deep = pelt.groomed(s, paint, base, bare=lambda P: bare(P) | (eye.edge(P) < w.get('lash', .16)), length=g.pop('length', w['hair']), flow=w['flow'], **g)
        if 'naked' in w:   # the bare nose laid over the ends of the hairs, with its grain; naked(P): 0 to 1
            m = pelt.fine(s, lambda P, N: np.repeat(255 * w['naked'](P)[:, None], 3, 1), np.zeros((n, n, 3), np.uint8), w['close'])[..., 0].astype(np.float32) / 255; g = pelt.fine(s, lambda P, N: np.repeat(pelt.leather(P, w.get('grain', .0011))[:, None], 3, 1), np.full((n, n, 3), 110, np.uint8), w['close'])[..., 0].astype(np.float32); col = np.clip(col * (1 - m[..., None]) + base * m[..., None], 0, 255).astype(np.uint8); h = h * (1 - m) + g * m
        nor = pelt.normals(h, deep)
    else: col, nor = coat(s, base, *w['drawn'], lambda P: bare(P) | (eye.near(P) < 1.15), mix=.003 * u, paint=paint)
    mat = material(name + 'Coat', col, nor); skin = mat.copy(); skin.name = name + 'Skin'; skin.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = w['wet']; skin.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .5; old = np.empty(len(me.polygons), int); me.polygons.foreach_get('material_index', old); names = [m.name if m else '' for m in me.materials]; me.calc_loop_triangles(); poly = np.empty(len(me.loop_triangles), int); me.loop_triangles.foreach_get('polygon_index', poly)
    lids = np.array([q.startswith('wet') for q in names] or [False])[old]; wets = np.zeros(len(me.polygons), bool); wets[poly[(bare(mid) & ~(at(mid)[1] < w.get('dry', -1))) | mouth(mid, nn)]] = True;   # dry: below this height the bare parts are hooves, not wet skin
    me.materials.clear(); me.materials.append(mat); me.materials.append(skin); me.polygons.foreach_set('material_index', (lids | wets).astype(int))
    H = w['hair'](mid); f, z, x = at(mid); ok = ~bare(mid) & ~mouth(mid, nn) & (eye.near(mid) > w['clear']) & (z > w['low']); ears = eared; on = w['where'](f, z, x, H); on['face'] = on['face'] & ~ears; on['trunk'] = ~on['face'] & ~on['leg'] & ~on['tail'] & ~ears; on['mane'] = on['mane'] & on['trunk']; on['into'] = ears & (hollow & of_ear if 'earlook' in w else opens(mid, nn)) & (w['vu'](mid)[1] > w.get('rim', -9.)); on['back'] = ears & ~on['into']; on['cheek'] = on.get('cheek', on['face']) & ~ears; fur = w.get('furs', pelt.Fur)(name, *w['hairs'])
    for n, part, wide, lift, more in [(*q[:4], dict(q[4])) for q in w['fur']]:
        fits = (ok | ~bare(mid) & (eye.near(mid) > more.pop('clear', 1e9))) & on[part]   # clear: a part may come nearer to the eye than the rest
        fits.any() and fur.grow(s, n, more.pop('length', w['hair']), fits * 1., paint if part in ('into', 'back') else (lambda P, N: paint(P, N, False)), more.pop('flow', w['flow']), width=wide, lift=lift, sink=.0003 * u if part in ('into', 'back') else .0015, **more)
    more = [fur.done()[0]]; ball = material(name + 'Eyes', pelt.iris(**w['iris']), rough=.04); ball.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .5; bone = material(name + 'Teeth', (.50, .42, .29), rough=.35); claw = material(name + 'Claws', (.035, .03, .027), rough=.4)
    for side in (1, -1):
        o = eye.ball(side, ball); only(o, 'Head'); more.append(o)
        for i, (a, b, r) in enumerate(w['teeth']): more.append(spike(a, b, r, 'Jaw' if i == 1 else 'Head', side, bone))
        if 'tusk' in w: more.append(tusk(w['tusk'], w.get('tusked', .85), 'Jaw', side, bone, foot=.72))
        for a, b, r in w['claws']: more.append(spike(a, b, r, ('Toe' if a[0] > 0 else 'HToe') + ('_L' if side > 0 else '_R'), side, claw))
        for line in w.get('whiskers', []): more.append(tusk(line, w.get('whisker', .012), 'Head', side, bone, 3))
    if 'pull' in w: J = {k: tuple(float(q[0]) for q in w['pull'](*(np.array([c], float) for c in v), w['joints'])) for k, v in J.items()}
    if 'extra' in w: more += w['extra']()
    if 'frame' in w:   # on bones and clips that are there already
        with bpy.context.temp_override(active_object=body, selected_objects=[body] + more, selected_editable_objects=[body] + more): bpy.ops.object.join()
        [body.data.attributes.remove(body.data.attributes[q]) for q in ('share', 'ear', 'flat') if q in body.data.attributes]; return w['frame'](body)
    arm = rig(name, J)
    with bpy.context.temp_override(active_object=body, selected_objects=[body] + more, selected_editable_objects=[body] + more): bpy.ops.object.join()
    if 'pull' in w:
        me = body.data; NL = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', NL); P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float); f, z, x = w['pull'](*at(P), w['joints']); me.vertices.foreach_set('co', (np.stack([np.where(P[:, 0] < 0, -x, x), -f, z], 1) / 100).astype(np.float32).ravel()); me.update(); g = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('normal', g); many = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', many); me.normals_split_custom_set(pelt.facing(NL.reshape(-1, 3).astype(float), np.repeat(g.reshape(-1, 3), many, 0).astype(float)).tolist())   # the light on the hair stays as it was, and no leaf turns away from it
    body.name = body.data.name = 'SK_' + name; m = body.modifiers.new('Armature', 'ARMATURE'); m.object = arm; body.parent = arm; mv = Mover(arm, J); mv.low, mv.swing = w.get('looks', {}), w.get('swing', .006); w['moves'](mv); [body.data.attributes.remove(body.data.attributes[q]) for q in ('share', 'ear', 'flat') if q in body.data.attributes]
    if w.get('scale'):   # to the units the game knows this animal by
        k = w['scale']; arm.data.transform(Matrix.Scale(k, 4)); body.data.transform(Matrix.Scale(k, 4))
        for a in bpy.data.actions:
            for c in a.layers[0].strips[0].channelbags[0].fcurves:
                if c.data_path.endswith('location'):
                    for q in c.keyframe_points: q.co.y *= k; q.handle_left.y *= k; q.handle_right.y *= k
    body.data.calc_loop_triangles(); print('WW', name, len(body.data.loop_triangles), 'triangles', [round(x, 2) for x in body.dimensions], [a.name for a in bpy.data.actions])
    if not look:
        arm.animation_data.action = bpy.data.actions['Idle']; sc.frame_set(0)
        bpy.ops.export_scene.gltf(filepath=str(OUT / f'{name}.glb'), export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_anim_single_armature=True)
    return arm, body

def clay(w, views):  # the bare form in grey, to be laid beside a photograph; views: (round, up, how far, at what) in degrees and metres; pictures to /tmp/animals/clay_<n>.png
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; u = w['unit']; allp = np.array([q[e] for q in w['body'] for e in 'ab'])
    def plain(name, c, rough): m = bpy.data.materials.new(name); m.use_nodes = True; q = m.node_tree.nodes['Principled BSDF']; q.inputs[0].default_value = (*c, 1); q.inputs['Roughness'].default_value = rough; return m
    grey, dark = plain('g', (.35, .33, .30), .8), plain('d', (.02, .015, .01), .1); put = lambda V, F: pelt.mesh('m', np.stack([V[:, 2], -V[:, 0], V[:, 1]], 1) / 100, F, mat=grey); way = lambda v: np.array([v[2], -v[0], v[1]], float)
    put(*grown(w['body'], .55 * u, [allp[:, 0].min() - 20 * u, -1.2 * u, 0], [allp[:, 0].max() + 6 * u, allp[:, 1].max() + 20 * u, 26 * u], w['cuts'])); J = np.array([q[k] for q in w['jaw'] for k in (0, 2)]); put(*grown([M('Jaw', a, ra, b_, rb, 1.5 * u, (1, .8, 1)) for a, ra, b_, rb in w['jaw']], .3 * u, [J[:, 0].min() - 10 * u, J[:, 1].min() - 8 * u, 0], [J[:, 0].max() + 6 * u, J[:, 1].max() + 8 * u, 13 * u]))
    e = dict(w['eye']); eye = pelt.Eye(pelt.tree(bpy.data.objects['m']), world(e.pop('at')), way(e.pop('look')), e.pop('r') / 100, gaze=way(e.pop('gaze')), **e); print('WW eye', (eye.h * 100).round(1))
    for side in (1, -1): eye.lids(side, grey, dark); eye.ball(side, dark); e = dict(w['ears']); pelt.ear(world(e.pop('root')), way(e.pop('axis')), way(e.pop('face')), e.pop('high') / 100, e.pop('width') / 100, side, e.pop('form'), **{'thick': .0035 * u, **e}).data.materials.append(grey)
    s = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); S.collection.objects.link(s); s.data.energy = 3; s.data.angle = .1; s.rotation_euler = (.75, .3, .5); wd = bpy.data.worlds.new('W'); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.55, .6, .68, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .8
    r = S.render; r.engine = 'CYCLES'; S.cycles.samples = 12; S.cycles.use_denoising = True; r.resolution_x, r.resolution_y = 900, 640; S.view_settings.view_transform = 'Standard'; c = bpy.data.objects.new('C', bpy.data.cameras.new('C')); S.collection.objects.link(c); S.camera = c; c.data.lens = 85; c.data.clip_start = .01
    for k, (az, el, d, t) in enumerate(views): T = Vector(t); a, b_ = np.radians(az), np.radians(el); c.location = T + Vector((sin(a) * cos(b_), -cos(a) * cos(b_), sin(b_))) * d; c.rotation_euler = (T - c.location).to_track_quat('-Z', 'Y').to_euler(); r.filepath = f'/tmp/animals/clay_{k}.png'; bpy.ops.render.render(write_still=True)
