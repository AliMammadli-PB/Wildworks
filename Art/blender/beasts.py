"""Wolf and boar, all our own: bodies grown from muscles and bones laid out in centimetres, their own skeletons and clips, and the hair of animals.py.
Clips: Idle, Look, Walk, Run, Attack, Eat, Howl (the wolf), Hurt, Die. They face -Y like the deer; real size in metres; feet at the ground.
Run: python Art/blender/beasts.py [-- look Wolf Boar]; writes Art/genesis/animals/<Name>.glb. look: a few pictures to /tmp/animals instead."""
import sys, math
from math import sin, cos, pi, atan2, acos, hypot
import numpy as np, bpy, cv2
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion
from skimage.measure import marching_cubes
sys.path.insert(0, str(Path(__file__).parent)); import animals as A
from animals import Skin, coat, locks, material, OUT
rng = np.random.default_rng(9); FPS = 30

# A muscle: bone it belongs to, from (forward, up, side), radius, to, radius, how soft it runs into the rest, (narrower forward, up, side)
def M(bone, a, ra, b, rb, k=3., s=(1, 1, 1)): return dict(bone=bone, a=a, ra=ra, b=b, rb=rb, k=k, s=s)
WOLF = dict(
    joints=dict(Root=(-42, 64, 0), Spine=(-20, 66, 0), Chest=(8, 66, 0), Neck=(38, 68, 0), Head=(62, 87, 0), HeadEnd=(94, 86, 0), Jaw=(69, 85, 0), JawEnd=(88, 82, 0), Ear=(65, 95, 5), EarEnd=(64, 106, 7), Tail1=(-51, 66, 0), Tail2=(-60, 54, 0), Tail3=(-67, 38, 0), TailEnd=(-70, 22, 0),
                Shoulder=(28, 72, 7), Upper=(41, 54, 9.5), Fore=(30.5, 45, 9), Hand=(33, 21, 8.5), Toe=(35, 4, 8.5), ToeEnd=(43, 2.4, 8.5), Thigh=(-39, 62, 7), Shank=(-26, 43, 9.5), Foot=(-47, 25, 8.5), HToe=(-42, 4, 8.5), HToeEnd=(-34, 2.4, 8.5)),
    body=[M('Chest', (27, 58.5, 0), 17, (-4, 60.5, 0), 15, 4, (1, 1, .74)), M('Spine', (-4, 61, 0), 14.5, (-30, 63.4, 0), 11.6, 6, (1, 1, .8)), M('Root', (-30, 63.4, 0), 11.6, (-46, 64, 0), 9.6, 5, (1, 1, .84)), M('Chest', (30, 69, 0), 7.5, (0, 69.5, 0), 6, 6), M('Chest', (36, 58, 0), 12.5, (42, 65, 0), 10.5, 5, (1, 1, .8)),
          M('Neck', (38, 66, 0), 15.5, (59, 82.5, 0), 11.6, 6, (1, 1, .84)), M('Head', (65, 89.3, 0), 7.6, (74, 89.8, 0), 6., 3), M('Head', (66, 86.4, 5.2), 6.6, (74.5, 86.4, 3), 4, 3), M('Head', (75, 88.6, 0), 4.7, (90.5, 85.9, 0), 2.8, 3, (1, .92, .84)), M('Head', (91, 86.6, 0), 2.1, (93.4, 86.6, 0), 1.55, 1.2, (1, .9, 1.15)), M('Head', (74.4, 92.4, 2.7), 1.9, (78, 91.2, 1.9), 1.2, 2.),
          M('Shoulder', (31, 69, 7), 5.5, (41, 55, 8.7), 6.6, 5, (1, 1, .8)), M('Upper', (41, 55, 9), 6.2, (31.5, 46, 9), 4.8, 3.5, (1, 1, .85)), M('Fore', (30.5, 45.5, 9), 4.2, (33, 22, 8.5), 2.55, 2, (1, 1, .85)), M('Hand', (33, 21, 8.5), 2.8, (35, 7, 8.5), 2.5, 1.5), M('Toe', (35.4, 3.9, 8.5), 3., (39, 3.2, 8.5), 2.7, 1.5, (1, 1, 1.12)),
          M('Thigh', (-39, 61, 6.5), 11, (-28.5, 45, 9), 5.5, 6, (1, 1, .74)), M('Shank', (-28, 43.5, 9.2), 4.7, (-45, 26.5, 8.5), 2.5, 2.5, (1, 1, .8)), M('Shank', (-37, 41, 9), 2.6, (-48.2, 27.5, 8.5), 1.6, 3), M('Foot', (-47, 25.5, 8.5), 2.7, (-42.6, 7, 8.5), 2.35, 1.5), M('HToe', (-41.6, 3.7, 8.5), 2.8, (-38, 3.1, 8.5), 2.55, 1.5, (1, 1, 1.12)),
          M('Tail1', (-50, 65.5, 0), 4, (-60, 54, 0), 3.8, 3), M('Tail2', (-60, 54, 0), 3.8, (-67, 38, 0), 3.8, 2), M('Tail3', (-67, 38, 0), 3.8, (-70, 24, 0), 1.6, 2)]
         + [M('Toe', (38.5, 3.1, 8.5 + d), 1.75, (42.6 - abs(d) * .5, 2.1, 8.5 + d * 1.12), 1.5, .5) for d in (-3, -1, 1, 3)] + [M('HToe', (-38.5, 3., 8.5 + d), 1.65, (-34.6 - abs(d) * .5, 2.05, 8.5 + d * 1.12), 1.4, .5) for d in (-2.8, -.95, .95, 2.8)],
    ears=[((65, 93.6, 5.), 5.4, (63.8, 102.8, 6.8), 1.5, (.46, 1, .84))], sockets=[((79.4, 90.6, 4.05), 1.25, .9)], cuts=[((94.6, 86.4, 1.), .5, .3)], eye=(78.2, 90.5, 3.1), eyer=1.15, eyecol=(.24, .12, .03), nose=(92.6, 2.0),
    jaw=[((70, 84.6, 2.9), 2.7, (87, 83.5, .75), 1.5), ((70, 84.2, 0), 2.4, (88, 83.7, 0), 1.6)], lip=((62, 84.7), (93, 83.6)), teeth=[((87.6, 84.6, 1.55), (88.2, 81.9, 1.65), .42), ((86.6, 82.9, 1.35), (87.4, 85.5, 1.5), .38)] + [((74 + i * 2.6, 84.6, 2.7 - i * .2), (74.1 + i * 2.6, 83.3, 2.75 - i * .2), .36) for i in range(5)],
    claws=[((42.6 - abs(d) * .5, 2.3, 8.5 + d * 1.12), (45 - abs(d) * .5, .7, 8.5 + d * 1.15), .45) for d in (-3, -1, 1, 3)] + [((-34.4 - abs(d) * .5, 2.2, 8.5 + d * 1.12), (-32.2 - abs(d) * .5, .7, 8.5 + d * 1.15), .42) for d in (-2.8, -.95, .95, 2.8)])
BOAR = dict(
    joints=dict(Root=(-46, 54, 0), Spine=(-22, 58, 0), Chest=(8, 60, 0), Neck=(36, 62, 0), Head=(54, 60, 0), HeadEnd=(95, 41, 0), Jaw=(61, 48, 0), JawEnd=(88, 37.5, 0), Ear=(53, 69, 7), EarEnd=(50, 82, 10), Tail1=(-62, 58, 0), Tail2=(-66.5, 49, 0), Tail3=(-68.5, 41, 0), TailEnd=(-69.5, 32, 0),
                Shoulder=(24, 66, 8), Upper=(35, 47, 11), Fore=(26.5, 37, 10.5), Hand=(29.5, 17.5, 10), Toe=(31, 5.5, 10), ToeEnd=(36, 2, 10), Thigh=(-46, 50, 8), Shank=(-34, 34, 10.5), Foot=(-52, 20, 9.5), HToe=(-48, 5.5, 9.5), HToeEnd=(-43, 2, 9.5)),
    body=[M('Chest', (24, 56, 0), 21.5, (-8, 55, 0), 20, 5, (1, 1, .74)), M('Chest', (26, 69, 0), 12, (4, 68, 0), 10, 8, (1, 1, .62)), M('Spine', (-8, 55, 0), 20, (-36, 54, 0), 16.5, 6, (1, 1, .78)), M('Root', (-36, 54, 0), 16.5, (-52, 52, 0), 12, 6, (1, 1, .8)), M('Neck', (32, 60.5, 0), 20, (50, 58.5, 0), 15.5, 6, (1, 1, .72)),
          M('Head', (54, 59.5, 0), 13, (71, 51.5, 0), 8.4, 5, (1, 1, .74)), M('Head', (71, 51, 0), 7.8, (91, 42.5, 0), 4.5, 4, (1, 1, .82)), M('Head', (91.5, 42.2, 0), 4.3, (94, 41.3, 0), 4.1, 1.5, (.7, 1.08, .95)), M('Head', (61, 52, 5), 6, (70, 48, 3.8), 4.4, 4), M('Head', (66, 60.5, 4), 2.2, (72, 57, 3.3), 1.5, 2.5),
          M('Shoulder', (24, 62, 9), 9, (35, 48, 10.2), 8.6, 6, (1, 1, .74)), M('Upper', (35, 48, 10.5), 7.6, (27, 38, 10.5), 5.6, 4, (1, 1, .85)), M('Fore', (26.5, 37, 10.5), 5, (29.5, 18.5, 10), 2.9, 2.5, (1, 1, .85)), M('Hand', (29.5, 17.5, 10), 3.1, (31, 7, 10), 2.7, 1.5), M('Hand', (28, 7.6, 11.6), 1.3, (26.8, 5.4, 11.9), .8, .8), M('Hand', (28, 7.6, 8.4), 1.3, (26.8, 5.4, 8.1), .8, .8),
          M('Thigh', (-46, 49, 7.5), 13.5, (-35, 36, 10), 7.4, 6, (1, 1, .72)), M('Shank', (-34.5, 35, 10.2), 6.2, (-50.5, 21, 9.5), 3., 3, (1, 1, .82)), M('Shank', (-43, 33, 10), 3, (-53, 22, 9.5), 1.9, 3), M('Foot', (-52, 20, 9.5), 3., (-48.3, 7, 9.5), 2.6, 1.5), M('Foot', (-50.5, 8, 11), 1.3, (-51.6, 5.8, 11.3), .8, .8), M('Foot', (-50.5, 8, 8), 1.3, (-51.6, 5.8, 7.7), .8, .8),
          M('Tail1', (-60, 58, 0), 2.2, (-66.5, 49, 0), 1.3, 2), M('Tail2', (-66.5, 49, 0), 1.3, (-68.5, 41, 0), 1.1, 1), M('Tail3', (-68.5, 41, 0), 1.1, (-69.5, 34, 0), .8, 1)]
         + [M(b, (f, 6, x + d), 2., (f + 3.4, 1.9, x + d * 1.25), 1.75, .4) for b, f, x in (('Toe', 31, 10), ('HToe', -48, 9.5)) for d in (-1.55, 1.55)],
    ears=[((53, 68, 6.5), 5.2, (50.5, 82, 10), 1.2, (.5, 1, .9))], sockets=[((73.6, 57.2, 5.4), 1.1, .9)], cuts=[((97.6, 41.8, 1.7), 1.35, .35)], eye=(72.2, 56.8, 5.2), eyer=1.15, eyecol=(.05, .025, .012), nose=(93.4, 4.4),
    jaw=[((62, 48.5, 4.6), 4.8, (86, 39.8, 1.3), 2.6), ((62, 48, 0), 4.2, (87, 40, 0), 2.7)], lip=((54, 52.5), (97, 35.8)), teeth=[], tusk=[(81, 40.6, 2.6), (84, 41.4, 5), (85.8, 43.6, 6.6), (85.6, 46.6, 7.4), (83.6, 49.6, 7.5)],
    claws=[])
SIDES = ('Shoulder', 'Upper', 'Fore', 'Hand', 'Toe', 'Thigh', 'Shank', 'Foot', 'HToe', 'Ear')
CHAIN = [('Root', 'Spine', None), ('Spine', 'Chest', 'Root'), ('Chest', 'Neck', 'Spine'), ('Neck', 'Head', 'Chest'), ('Head', 'HeadEnd', 'Neck'), ('Jaw', 'JawEnd', 'Head'), ('Ear', 'EarEnd', 'Head'), ('Tail1', 'Tail2', 'Root'), ('Tail2', 'Tail3', 'Tail1'), ('Tail3', 'TailEnd', 'Tail2'),
         ('Shoulder', 'Upper', 'Chest'), ('Upper', 'Fore', 'Shoulder'), ('Fore', 'Hand', 'Upper'), ('Hand', 'Toe', 'Fore'), ('Toe', 'ToeEnd', 'Hand'), ('Thigh', 'Shank', 'Root'), ('Shank', 'Foot', 'Thigh'), ('Foot', 'HToe', 'Shank'), ('HToe', 'HToeEnd', 'Foot')]
world = lambda p: np.array([p[2], -p[0], p[1]]) / 100   # (forward, up, side) in cm to the place in metres

def cone(P, a, ra, b, rb, s=(1, 1, 1)):  # distance to a round bar that grows from ra to rb; s squeezes it about its own middle. P: (n, 3) forward, up, side
    s = np.array(s, np.float32); a, b = np.array(a, np.float32), np.array(b, np.float32); c = (a + b) / 2; P = (P - c) / s; a, b = (a - c) / s, (b - c) / s; d = b - a; t = np.clip(((P - a) @ d) / max(float(d @ d), 1e-6), 0, 1); return (np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)) * float(s.min()) ** .5
def melt(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def grown(parts, step, lo, hi, carve=()):  # a skin over muscles. carve: (centre, radius, k) hollows. Half is worked out, the other half is its mirror
    n = [int((h - l) / step) + 1 for l, h in zip(lo, hi)]; ax = [lo[i] + np.arange(n[i], dtype=np.float32) * step for i in range(3)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); D = np.full(n, 30, np.float32)
    def near(a, b, r): return tuple(slice(max(0, int((min(a[i], b[i]) - r - lo[i]) / step)), int((max(a[i], b[i]) + r - lo[i]) / step) + 2) for i in range(3))
    for q in parts:
        i = near(q['a'], q['b'], max(q['ra'], q['rb']) + q['k'] + 4); D[i] = melt(D[i], cone(G[i], q['a'], q['ra'], q['b'], q['rb'], q['s']), q['k'])
    for c, r, k in carve: i = near(c, c, r + k + 2); D[i] = -melt(-D[i], np.linalg.norm(G[i] - np.array(c, np.float32), axis=-1) - r, k)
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
def places(o): n = len(o.data.vertices); v = np.empty(n * 3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); return np.stack([-v[:, 1], v[:, 2], v[:, 0]], 1) * 100
def held(o, parts, soft):  # each point follows the bones of the muscles it lies on
    P = places(o).astype(np.float32); best = {}
    for q in parts:
        for side in ((1, 'L'), (-1, 'R')) if q['bone'] in SIDES else ((0, ''),):
            Q = P * np.array([1, 1, side[0] or 1], np.float32); b = q['bone'] + ('_' + side[1] if side[1] else ''); d = cone(Q, q['a'], q['ra'], q['b'], q['rb'], q['s']); best[b] = np.minimum(best.get(b, 1e3), d)
    names = list(best); D = np.stack([best[b] for b in names], 1); W = np.exp(-(D - D.min(1, keepdims=True)) / soft); W[W < .03] = 0; W /= W.sum(1, keepdims=True)
    order = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, order, 0, 1); W /= W.sum(1, keepdims=True)
    for j, b in enumerate(names):
        g = o.vertex_groups.new(name=b)
        for i in np.flatnonzero(W[:, j]): g.add([int(i)], float(W[i, j]), 'REPLACE')
def only(o, bone): o.vertex_groups.new(name=bone).add(list(range(len(o.data.vertices))), 1., 'REPLACE')
def spike(a, b, r, bone, side, mat, n=7):  # a claw, tooth or tusk piece, bent a little
    a, b = world(a), world(b); a[0] *= side; b[0] *= side; d = Vector(b - a); q = d.to_track_quat('Z', 'Y'); V, F = [], []
    for k, w in ((0, 1.), (.35, .92), (.7, .6)): V += [Vector(a) + q @ Vector((cos(2 * pi * i / n) * r * w / 100, sin(2 * pi * i / n) * r * w / 100, 0)) + d * k for i in range(n)]
    V.append(Vector(b)); F = [(j * n + i, j * n + (i + 1) % n, j * n + n + (i + 1) % n, j * n + n + i) for j in range(2) for i in range(n)] + [(2 * n + i, 2 * n + (i + 1) % n, 3 * n) for i in range(n)]
    me = bpy.data.meshes.new('spike'); me.from_pydata([tuple(v) for v in V], [], F); o = bpy.data.objects.new('spike', me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); me.uv_layers.new(name='UVMap'); me.polygons.foreach_set('use_smooth', [True] * len(F)); only(o, bone); return o

def tusk(line, r, bone, side, mat, n=8):  # a curved tooth, thinner and thinner
    pts = [Vector(world(p) * np.array([side, 1, 1])) for p in line]; fine = []
    for i in range(len(pts) - 1): a, b, c, d = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]; fine += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (0, .33, .67)]
    V = []; m = len(fine)
    for i, p in enumerate(fine): d = fine[min(i + 1, m - 1)] - fine[max(i - 1, 0)]; q = d.to_track_quat('Z', 'Y'); w = r * (1 - i / m) ** .6 / 100; V += [tuple(p + q @ Vector((cos(2 * pi * k / n) * w, sin(2 * pi * k / n) * w, 0))) for k in range(n)]
    V.append(tuple(pts[-1])); F = [(j * n + i, j * n + (i + 1) % n, j * n + n + (i + 1) % n, j * n + n + i) for j in range(m - 1) for i in range(n)] + [((m - 1) * n + i, (m - 1) * n + (i + 1) % n, m * n) for i in range(n)]
    me = bpy.data.meshes.new('tusk'); me.from_pydata(V, [], F); o = bpy.data.objects.new('tusk', me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); me.uv_layers.new(name='UVMap'); me.polygons.foreach_set('use_smooth', [True] * len(F)); only(o, bone); return o

# --- colours ---------------------------------------------------------------------------------------------------------
def mix(a, b, t): return a + (np.array(b, float) - a) * np.clip(t, 0, 1)[:, None]
def wolf_coat(P, N):
    f, z, x = -P[:, 1] * 100, P[:, 2] * 100, np.abs(P[:, 0]) * 100; up = N[:, 2]; w = 1.6 * np.sin(f * .19 + z * .11) + 1.2 * np.sin(f * .09 - z * .3 + 1) - .08 * f
    c = np.tile(np.array([122, 110, 95.]), (len(P), 1)); c = mix(c, (74, 66, 58), (z + w - 66) / 9 * (f < 60)); c = mix(c, (44, 40, 37), (z + w - 74) / 6 * (f < 45)); c = mix(c, (178, 164, 142), (54 - z + w * .6) / 9 * (f > -44)); c = mix(c, (150, 130, 104), (46 - z) / 10)
    c = mix(c, (172, 158, 136), (5 - x) / 3 * (z < 40)); tail = f < -51; c = mix(c, (92, 82, 70), 1. * tail); c = mix(c, (30, 28, 27), (33 - z) / 6 * tail)
    neck = np.clip((f - 40) / 10, 0, 1); low = np.clip(((f - 42) * .8 + 62 - z + 6) / 8, 0, 1); c = mix(c, (186, 173, 152), neck * low * (f < 70))
    face = f > 64; c = mix(c, (120, 103, 82), 1. * face * (z > 87)); c = mix(c, (196, 186, 168), face * np.clip((87.4 + x * .35 - z) / 2.2, 0, 1)); c = mix(c, (118, 97, 76), (f > 78) * np.clip((z - 87.3) / 1.5, 0, 1) * (x < 2.4)); c = mix(c, (70, 60, 52), face * np.clip((z - 93) / 2.5, 0, 1) * (z < 96))
    c = mix(c, (158, 142, 120), np.clip(1.1 - np.hypot(f - 76.5, z - 93.3) / 1.6, 0, 1) * (x > 1.2)); c = mix(c, (28, 23, 20), np.clip(2.1 - np.hypot(f - 78.7, (z - 90.5) * 1.3) / 1.05, 0, 1) * (x > 1.5))
    ear = z > 95.5; c = mix(c, (88, 72, 57), 1. * ear); c = mix(c, (172, 154, 132), ear * np.clip(-N[:, 1] * 2.5 - 1.1, 0, 1)); return mix(c, (18, 16, 16), np.clip((f - 91.3) / .6, 0, 1))
def boar_coat(P, N):
    f, z, x = -P[:, 1] * 100, P[:, 2] * 100, np.abs(P[:, 0]) * 100; w = 3 * np.sin(f * .27 + z * .2) + 2 * np.sin(f * .11 - z * .31 + 2)
    c = np.tile(np.array([74, 60, 47.]), (len(P), 1)); c = mix(c, (36, 30, 26), (z + w - 66) / 10 * (f < 56)); c = mix(c, (98, 82, 64), (44 - z + w) / 14 * (f > -50) * (z > 34)); c = mix(c, (24, 20, 18), (30 - z + w * .5) / 7)
    c = mix(c, (112, 95, 76), np.clip(1.4 - np.hypot((f - 66) / 9, (z - 49) / 5), 0, 1) * (f > 50)); c = mix(c, (44, 36, 31), (f - 76) / 8); c = mix(c, (24, 19, 17), np.clip(2.2 - np.hypot(f - 72.6, z - 56.8) / 1.1, 0, 1) * (x > 2)); c = mix(c, (40, 32, 28), 1. * (z > 71) * (f > 47) * (x > 4)); return mix(c, (66, 49, 45), np.clip((f - 94) / .8, 0, 1))
def wolf_hair(P):
    f, z = -P[:, 1] * 100, P[:, 2] * 100; r = .03 + .034 * np.clip(1 - np.abs(f - 49) / 19, 0, 1) * (z > 45) + .014 * np.clip((z - 66) / 8, 0, 1) * (f < 55); r = np.where(f < -51, .062, r); r = np.where((z < 40) & (f > -51), .02, r); return np.where((f > 70) | (z > 95), .009, r)
def boar_hair(P): f, z, x = -P[:, 1] * 100, P[:, 2] * 100, np.abs(P[:, 0]) * 100; r = .042 + .055 * np.clip((z - 68) / 8, 0, 1) * np.clip(1 - x / 9, 0, 1) * (f < 60); r = np.where(z < 32, .022, r); r = np.where(f < -62, np.where(z < 40, .07, .012), r); return np.where(f > 62, .022, np.where((z > 71) & (x > 5) & (f > 46), .02, r))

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
        for t in ('_L', '_R'): A['Ear' + t] = A['Head'] @ X(ears)
        q = p['Root']
        for i, b in enumerate(('Tail1', 'Tail2', 'Tail3')): q -= tail[i]; A[b] = Z(wag * (i + 1) * .6) @ X(q)
        for i, t in enumerate(('_L', '_R')):
            (ff, fz, fa), (hf, hz, ha) = (feet or REST)[i], (feet or REST)[i + 2]
            if limp is not None: turn = dict(zip(('Shoulder', 'Upper', 'Fore', 'Hand', 'Toe', 'Thigh', 'Shank', 'Foot', 'HToe'), limp[i])); [A.__setitem__(b + t, X(p['Chest' if j < 5 else 'Root'] + v)) for j, (b, v) in enumerate(turn.items())]; continue
            sh = p['Chest'] + np.clip(-ff * .006, -.25, .25); top = on('Chest', 'Shoulder'); base = top + s.turned(J['Upper'] - J['Shoulder'], sh); u, l = s.limb(('Upper', 'Fore', 'Hand', 'Toe'), base, 0, J['Toe'] + (ff, fz), fa, -1); A['Shoulder' + t], A['Upper' + t], A['Fore' + t], A['Hand' + t], A['Toe' + t] = X(sh), X(u), X(l), X(fa), X(min(0, fa) * .5 + max(0, fa) * .2)
            u, l = s.limb(('Thigh', 'Shank', 'Foot', 'HToe'), on('Root', 'Thigh'), 0, J['HToe'] + (hf, hz), ha, 1); A['Thigh' + t], A['Shank' + t], A['Foot' + t], A['HToe' + t] = X(u), X(l), X(ha), X(min(0, ha) * .5 + max(0, ha) * .2)
        for b, m in A.items():
            m = R @ m; up = s.up[b]; m0 = (R @ A[up]) if up else Matrix.Identity(3); B = s.B[b]; pb = s.arm.pose.bones[b]; k = (B.inverted() @ m0.inverted() @ m @ B).to_quaternion(); old = getattr(s, 'last', {}).get(b)
            if old and old.dot(k) < 0: k.negate()
            s.__dict__.setdefault('last', {})[b] = k.copy(); pb.rotation_quaternion = k; pb.keyframe_insert('rotation_quaternion', frame=frame)
            if not up: pb.location = B.inverted() @ Vector((0, -move[0] / 100, move[1] / 100)); pb.keyframe_insert('location', frame=frame)
    def clip(s, name, seconds, f):  # f(t from 0 to 1) gives the pose
        low = getattr(s, 'low', 0.); g = f; f = (lambda t: {**g(t), 'neck': g(t).get('neck', 0) - low, 'head': g(t).get('head', 0) + low * .8}) if name in ('Idle', 'Look', 'Walk', 'Hurt') else f; act = bpy.data.actions.new(name); act.use_fake_user = True; s.arm.animation_data_create(); s.arm.animation_data.action = act; s.last = {}; n = round(seconds * FPS)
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

def make(name, look):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS; w = WOLF if name == 'Wolf' else BOAR; wolf = name == 'Wolf'; J = w['joints']
    ears = [M('Ear', a, ra, b, rb, 1.6, s) for a, ra, b, rb, s in w['ears']]; parts = w['body'] + ears; (la, lz), (lb, lw) = w['lip']
    allp = np.array([q[e] for q in parts for e in 'ab']); lo = [allp[:, 0].min() - 20, -1.2, 0]; hi = [allp[:, 0].max() + 6, allp[:, 1].max() + 14, 26]; carve = list(w['sockets']) + list(w['cuts'])
    for a, ra, b, rb, s in w['ears']: a, b = np.array(a), np.array(b); carve += [(tuple(a + (b - a) * k + np.array([2.7 + ra * (1 - k) * .4, 0, .3])), 1.5 + 1.3 * (1 - k), .8) for k in (.3, .45, .6, .75)]   # the hollow of the ear
    V, F = grown(parts, .5, lo, hi, carve); body = solid(name, V, F, 11000); jawp = [M('Jaw', a, ra, b, rb, 1.5, (1, .8, 1)) for a, ra, b, rb in w['jaw']]; V, F = grown(jawp, .3, [J['Jaw'][0] - 10, J['JawEnd'][1] - 8, 0], [J['JawEnd'][0] + 6, J['Jaw'][1] + 8, 13]); jaw = solid(name + 'Jaw', V, F, 1100)
    held(body, parts, 2.2 if wolf else 2.8); only(jaw, 'Jaw')
    with bpy.context.temp_override(active_object=body, selected_objects=[body, jaw], selected_editable_objects=[body, jaw]): bpy.ops.object.join()
    laid(body); s = Skin(body); s.leg = s.W[:, [i for i, q in enumerate(s.names) if q[:-2] in ('Fore', 'Hand', 'Toe', 'Shank', 'Foot', 'HToe')]].sum(1); paint0 = wolf_coat if wolf else boar_coat
    line = lambda f: lz + (f - la) / (lb - la) * (lw - lz)
    def mouth(P, N): f, z = -P[:, 1] * 100, P[:, 2] * 100; return (f > J['Jaw'][0] + 2) & (np.abs(z - line(f)) < 1.5) & (np.abs(N[:, 2]) > .75) & (np.abs(P[:, 0]) * 100 < 3.4)
    def paint(P, N): c = paint0(P, N); m = mouth(P, N); c[m] = (92, 40, 38); f, z, x = -P[:, 1] * 100, P[:, 2] * 100, np.abs(P[:, 0]) * 100; k = np.clip(1 - np.abs(z - line(f)) / .8, 0, 1) * (f > J['Jaw'][0] + 6) * ~m; return mix(c, (26, 20, 19), k)
    base = np.zeros((A.SIZE, A.SIZE, 3), np.uint8); mid, nn = s.V[s.T].mean(1), s.N[s.T].mean(1); base[:] = 90 if wolf else 50; C = paint(mid, nn); Q = np.stack([s.UV[..., 0], 1 - s.UV[..., 1]], -1) * A.SIZE
    for q, c in zip(np.round(Q).astype(np.int32), C.tolist()): cv2.fillConvexPoly(base, q, c); cv2.polylines(base, [q], True, c, 5)
    naked = lambda P: (-P[:, 1] * 100 > w['nose'][0] - .8) | ((P[:, 2] * 100 < 3.8) if not wolf else np.zeros(len(P), bool))
    col, nor = coat(s, base, 330000, .024 if wolf else .03, naked, mix=.004, paint=paint); mat = material(name + 'Coat', col, nor); body.data.materials.clear(); body.data.materials.append(mat)
    hair = wolf_hair if wolf else boar_hair; pm = mid; H = hair(pm); ok = ~naked(pm) & ~mouth(pm, nn) & (pm[:, 2] > (.05 if wolf else .08)); f = -pm[:, 1] * 100; face = f > (72 if wolf else 78); far = H > (.045 if wolf else .06)
    more = [locks(s, mat, 14000 if wolf else 12000, hair, ok * ~face * (1 - .4 * s.leg[s.T].mean(1)) * (1 - .6 * far), wide=.0028, lie=.2, bend=False), locks(s, mat, 3600 if wolf else 2600, hair, ok * far * 1. + .12 * ok * ~face, wide=.0045 if wolf else .0035, lie=.3 if wolf else .75)]
    iris = material(name + 'Eyes', tuple(w['eyecol']), rough=.05); pupil = material(name + 'Pupils', (.004, .004, .004), rough=.05); bone = material(name + 'Teeth', (.62, .55, .42), rough=.35); claw = material(name + 'Claws', (.035, .03, .027), rough=.4)
    for side in (1, -1):
        for r, m, out in ((w['eyer'], iris, 0), (w['eyer'] * .62, pupil, w['eyer'] * .52)):
            e = np.array(w['eye']) + np.array([.42, .12, .9]) * out; p = world(e); p[0] *= side; bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=9, radius=r / 100, location=tuple(p)); o = bpy.context.object; o.data.transform(o.matrix_world); o.matrix_world.identity(); o.data.materials.append(m); o.data.uv_layers[0].name = 'UVMap'; o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); only(o, 'Head'); more.append(o)
        for i, (a, b, r) in enumerate(w['teeth']): more.append(spike(a, b, r, 'Jaw' if (i == 1 or not wolf) else 'Head', side, bone))
        if 'tusk' in w: more.append(tusk(w['tusk'], .95, 'Jaw', side, bone))
        for a, b, r in w['claws']: more.append(spike(a, b, r, ('Toe' if a[0] > 0 else 'HToe') + ('_L' if side > 0 else '_R'), side, claw))
    arm = rig(name, J)
    with bpy.context.temp_override(active_object=body, selected_objects=[body] + more, selected_editable_objects=[body] + more): bpy.ops.object.join()
    body.name = body.data.name = 'SK_' + name; m = body.modifiers.new('Armature', 'ARMATURE'); m.object = arm; body.parent = arm; mv = Mover(arm, J); mv.low = .26 if wolf else 0.; clips(mv, wolf); body.data.calc_loop_triangles(); print('WW', name, len(body.data.loop_triangles), 'triangles', [round(x, 2) for x in body.dimensions], [a.name for a in bpy.data.actions])
    if not look:
        arm.animation_data.action = bpy.data.actions['Idle']; sc.frame_set(0)
        bpy.ops.export_scene.gltf(filepath=str(OUT / f'{name}.glb'), export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_anim_single_armature=True)
    return arm, body

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; look = 'look' in args
    if 'moves' in args:  # small pictures of every clip
        n = args[-1]; arm, o = make(n, True)
        for c, fr in (('Look', (30, 74)), ('Walk', (0, 8, 15, 23)), ('Run', (0, 3, 6, 9)), ('Attack', (8, 13, 17)), ('Eat', (60,)), ('Hurt', (4,)), ('Die', (9, 18, 36))) + ((('Howl', (60,)),) if n == 'Wolf' else ()):
            for q in fr: A.shot(arm, o, f'/tmp/animals/m_{n}_{c}_{q:02}.png', c, q, view=(1, -.3, .1) if c != 'Look' else (.6, -1, .15), res=(380, 300), aim=(0, -.1, .5), zoom=.9, samples=10)
        sys.exit()
    for n in [a for a in args if a in ('Wolf', 'Boar')] or ('Wolf', 'Boar'):
        arm, o = make(n, look)
        if look: A.shot(arm, o, f'/tmp/animals/{n}.png'); A.shot(arm, o, f'/tmp/animals/{n}_run.png', 'Run', 5, view=(1, -.35, .12), zoom=.85)
