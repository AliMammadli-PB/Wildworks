"""Wolf and boar, all our own: bodies grown from muscles and bones laid out in centimetres, their own skeletons and clips, and the hair of animals.py.
Eyes under lids, cupped ears and fur of cards come from pelt.py.
Clips: Idle, Look, Walk, Run, Attack, Eat, Howl (the wolf), Hurt, Die. They face -Y like the deer; real size in metres; feet at the ground.
Run: python Art/blender/beasts.py [-- look Wolf Boar]; writes Art/genesis/animals/<Name>.glb. look: a few pictures to /tmp/animals instead."""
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
WOLF = dict(
    joints=dict(Root=(-42, 64, 0), Spine=(-20, 66, 0), Chest=(8, 66, 0), Neck=(38, 68, 0), Head=(62, 87, 0), HeadEnd=(94, 86, 0), Jaw=(69, 85, 0), JawEnd=(88, 82, 0), Ear=(65, 95, 5), EarEnd=(64, 106, 7), Tail1=(-51, 66, 0), Tail2=(-60, 54, 0), Tail3=(-67, 38, 0), TailEnd=(-70, 22, 0),
                Shoulder=(28, 72, 7), Upper=(41, 54, 9.5), Fore=(30.5, 45, 9), Hand=(33, 21, 8.5), Toe=(35, 4, 8.5), ToeEnd=(43, 2.4, 8.5), Thigh=(-39, 62, 7), Shank=(-26, 43, 9.5), Foot=(-47, 25, 8.5), HToe=(-42, 4, 8.5), HToeEnd=(-34, 2.4, 8.5)),
    body=[M('Chest', (27, 59, 0), 17, (-2, 60.5, 0), 14.8, 4, (1, 1, .66)), M('Chest', (40, 57, 0), 11, (44, 65, 0), 9.5, 5, (1, 1, .76)), M('Spine', (-2, 61, 0), 14, (-28, 64.2, 0), 10.8, 6, (1, 1, .7)), M('Root', (-28, 64.2, 0), 10.8, (-46, 64.5, 0), 9.4, 5, (1, 1, .8)), M('Chest', (30, 69.5, 0), 7.5, (2, 69.4, 0), 6, 6),
          M('Neck', (36, 66.5, 0), 17., (58, 82., 0), 14.2, 6, (1, 1, .92)),
          # the head: brain case, cheek bones, chewing muscles, brows, the muzzle with its pads, the nose
          M('Head', (65, 90.2, 0), 7.6, (73, 90.8, 0), 6.9, 3), M('Head', (68.6, 87.6, 5.8), 4.9, (76.8, 87.3, 3.4), 2.5, 3), M('Head', (65, 84.4, 5.4), 5.4, (74, 84.2, 3.3), 3.2, 3), M('Head', (75, 93.9, 3.), 2., (79.274, 92.4, 2.3), 1.1, 2.2), M('Head', (62.5, 85.5, 6.4), 6.2, (56, 80, 6.4), 6.6, 5), M('Head', (77, 88.5, 0), 5.1, (88.2, 86.2, 0), 3.2, 3, (1, .96, .98)), M('Head', (85.735, 85.7, 1.7), 2.1, (90.194, 85.3, 1.2), 1.7, 1.4), M('Head', (78.91, 91.8, 0), 1.5, (89.83, 88.3, 0), 1.2, 2.),
          M('Head', (91.286, 87.5, 0), 1.8, (92.469, 87.2, 0), 1.45, .7, (1, .95, 1.22)),
          # shoulder blade, upper arm with the muscle behind it, forearm, wrist, pastern, paw
          M('Shoulder', (29, 70, 6.6), 5, (40, 56, 8.6), 6.2, 4, (1, 1, .72)), M('Upper', (40, 56, 8.8), 6, (31.5, 46.5, 8.8), 4.7, 3, (1, 1, .8)), M('Upper', (29, 59, 7.8), 5.6, (29.8, 47, 8.8), 3.3, 4, (1, 1, .7)), M('Fore', (30.8, 45.5, 8.8), 4., (32.6, 30, 8.6), 2.75, 2, (1, 1, .82)), M('Fore', (32.6, 30, 8.6), 2.75, (33.1, 23, 8.5), 2.45, 1.5, (1, 1, .9)),
          M('Hand', (33.2, 22, 8.5), 2.85, (33.5, 19.6, 8.5), 2.6, 1.2), M('Hand', (31., 18.8, 8.5), 1., (31.4, 17.8, 8.5), .8, 1), M('Hand', (33.6, 19, 8.5), 2.5, (35, 8, 8.5), 2.55, 1.2, (1, 1, 1.06)), M('Toe', (35.6, 4.7, 8.5), 3., (38.4, 4., 8.5), 2.6, 1.2, (1, 1, 1.2)), M('Toe', (34.4, 1.9, 8.5), 1.9, (37, 1.6, 8.5), 1.9, .8),
          M('Thigh', (-40, 61, 5.6), 10.6, (-28.5, 45.5, 8.4), 5.3, 6, (1, 1, .66)), M('Thigh', (-46, 58, 5.5), 6.6, (-38, 42, 8.6), 3.2, 4, (1, 1, .66)), M('Shank', (-28, 44, 8.7), 4.5, (-44.5, 27, 8.5), 2.45, 2.5, (1, 1, .8)), M('Shank', (-38, 40, 8.7), 2.2, (-48.6, 27.6, 8.5), 1.3, 2), M('Foot', (-46.8, 26, 8.5), 2.6, (-46.4, 22.5, 8.5), 2.35, 1.2, (1.1, 1, .85)), M('Foot', (-48.8, 28, 8.5), 1.4, (-47.6, 23, 8.5), 1.3, 1),
          M('Foot', (-46.4, 23, 8.5), 2.3, (-42.6, 8, 8.5), 2.35, 1.2, (1, 1, .95)), M('HToe', (-42, 4.5, 8.5), 2.8, (-39, 3.8, 8.5), 2.45, 1.2, (1, 1, 1.16)), M('HToe', (-43.2, 1.8, 8.5), 1.8, (-40.8, 1.5, 8.5), 1.8, .8), M('Tail1', (-50, 66, 0), 3.6, (-60, 54, 0), 4.4, 3), M('Tail2', (-60, 54, 0), 4.4, (-67, 38, 0), 4.4, 2), M('Tail3', (-67, 38, 0), 4.4, (-70, 24, 0), 1.5, 2)] + toes('Toe', 38.4, 4.1, 8.5, 2.05, 1.55) + toes('HToe', -38.6, 3.9, 8.5, 1.9, 1.45),
    cuts=[((93.834, 87.3, .85), .42, (92.196, 87.1, 1.0), .3, .15), ((93.379, 86.9, 1.35), .3, (92.56, 86.6, 2.2), .14, .15), ((94.016, 86.2, 0), .16, (92.196, 84.2, 0), .2, .12), ((74, 84.5, 5.6), .22, (90.376, 84.2, 2.6), .2, .25), ((79.82, 93.6, 0), .5, (72, 98.4, 0), .3, 1.2)],
    eye=dict(at=(75.6, 90.9, 1.5), look=(.80, .07, .58), gaze=(.86, .03, .51), r=1.2, wide=64, up=14, low=17, tilt=30, reach=2.3, sink=.72), nose=(90.2, 1.7), ears=dict(root=(66.2, 93.2, 5.7), axis=(-.10, 1, .36), face=(.80, .05, .58), high=11., width=8.8, wrap=(120, 52), form=lambda v: (1 - v ** 2.6) ** .7 * (.66 + .34 * min(1, v / .3)) * (1 + .14 * sin(pi * min(1, v * 1.6)))),
    zones=[dict(f=(60, 99), z=(72, 104), step=.24, faces=11000, share=1.9), dict(f=(27, 48), z=(-1, 9), step=.24, faces=2600, share=1.), dict(f=(-50, -30), z=(-1, 9), step=.24, faces=2400, share=1.)], faces=8000,
    jaw=[((70, 84.6, 2.9), 2.7, (86.19, 83.5, .85), 1.6), ((70, 84.2, 0), 2.4, (87.646, 83.6, 0), 1.75)], lip=((62, 84.7), (91.65, 83.9)), teeth=[((86.736, 84.6, 1.55), (87.282, 81.9, 1.65), .42), ((85.826, 82.9, 1.35), (86.554, 85.5, 1.5), .38)] + [((74 + i * 2.6, 84.6, 2.7 - i * .2), (74.1 + i * 2.6, 83.3, 2.75 - i * .2), .36) for i in range(5)],
    claws=[((43. - abs(d) * .5, 2.1, 8.5 + d * 1.12), (45.4 - abs(d) * .5, .6, 8.5 + d * 1.15), .45) for d in (-3.07, -1.02, 1.02, 3.07)] + [((-34. - abs(d) * .5, 2., 8.5 + d * 1.12), (-31.8 - abs(d) * .5, .6, 8.5 + d * 1.15), .42) for d in (-2.85, -.95, .95, 2.85)])
BOAR = dict(
    joints=dict(Root=(-46, 54, 0), Spine=(-22, 58, 0), Chest=(8, 60, 0), Neck=(36, 62, 0), Head=(54, 60, 0), HeadEnd=(95, 41, 0), Jaw=(61, 48, 0), JawEnd=(88, 37.5, 0), Ear=(53, 69, 7), EarEnd=(50, 82, 10), Tail1=(-62, 58, 0), Tail2=(-66.5, 49, 0), Tail3=(-68.5, 41, 0), TailEnd=(-69.5, 32, 0),
                Shoulder=(24, 66, 8), Upper=(35, 47, 11), Fore=(26.5, 37, 10.5), Hand=(29.5, 17.5, 10), Toe=(31, 5.5, 10), ToeEnd=(36, 2, 10), Thigh=(-46, 50, 8), Shank=(-34, 34, 10.5), Foot=(-52, 20, 9.5), HToe=(-48, 5.5, 9.5), HToeEnd=(-43, 2, 9.5)),
    body=[M('Chest', (24, 56, 0), 21.5, (-8, 55, 0), 19.5, 5, (1, 1, .68)), M('Chest', (27, 70, 0), 12.5, (4, 68, 0), 10, 8, (1, 1, .58)), M('Spine', (-8, 55, 0), 19.5, (-36, 53.5, 0), 16, 6, (1, 1, .72)), M('Root', (-36, 53.5, 0), 16, (-52, 51.5, 0), 11.5, 6, (1, 1, .76)), M('Neck', (32, 61, 0), 20.5, (52, 58.5, 0), 16.5, 6, (1, 1, .7)),
          # the head is a wedge: a third of the animal, straight from the brow to the snout, deep at the jowls
          M('Head', (55, 60, 0), 12.4, (68.5, 55.2, 0), 8.8, 4, (1, 1, .76)), M('Head', (57, 51.5, 4.2), 9, (71, 46.8, 2.8), 6., 4, (1, 1, .82)), M('Head', (69, 53, 0), 8.2, (90.5, 43.4, 0), 4.7, 3, (1, 1, .84)), M('Head', (66, 61, 0), 2.6, (91, 46.3, 0), 1.9, 2.5, (1, 1, 1.5)), M('Head', (65, 61.4, 4.4), 2.3, (72.4, 58., 4.), 1.4, 2.), M('Head', (80, 44.6, 3.5), 2.7, (87.5, 42.2, 3.), 1.9, 1.8), M('Head', (66, 52.5, 6.2), 3.4, (74, 50.5, 5), 2.2, 3),
          ring('Head', (93.8, 41.5, 0), .46, 4.3, 3.95, 1.1, .5, .7),
          M('Shoulder', (24, 62, 8.5), 9, (35, 48, 9.8), 8.6, 6, (1, 1, .7)), M('Upper', (35, 48, 10.2), 7.8, (27.4, 38, 10.5), 5.8, 4, (1, 1, .82)), M('Upper', (24, 50, 9.6), 7, (25, 38.5, 10.4), 4, 4, (1, 1, .72)), M('Fore', (26.8, 37, 10.5), 5.2, (29., 22, 10), 3.2, 2.5, (1, 1, .85)), M('Hand', (29.2, 19.2, 10), 3.35, (29.7, 16.4, 10), 3.05, 1.5), M('Hand', (29.7, 16.4, 10), 2.75, (31, 7.6, 10), 2.75, 1.2), M('Hand', (28, 7.8, 11.8), 1.25, (26.7, 5., 12.2), .75, .6), M('Hand', (28, 7.8, 8.2), 1.25, (26.7, 5., 7.8), .75, .6),
          M('Thigh', (-46, 49, 7), 13.2, (-35, 36, 9.6), 7.4, 6, (1, 1, .68)), M('Thigh', (-54, 47, 6.6), 7.4, (-46, 33, 9.6), 3.8, 4, (1, 1, .7)), M('Shank', (-34.5, 35, 9.9), 6, (-50.5, 21.5, 9.5), 3.1, 3, (1, 1, .82)), M('Shank', (-45, 32, 9.8), 2.6, (-53.6, 22.6, 9.5), 1.6, 2.5), M('Foot', (-52, 20.4, 9.5), 3.1, (-51.2, 16.6, 9.5), 2.8, 1.5, (1.1, 1, .88)), M('Foot', (-51.2, 16.6, 9.5), 2.6, (-48.3, 7.6, 9.5), 2.6, 1.2), M('Foot', (-50.5, 8.2, 11.2), 1.25, (-51.8, 5.4, 11.6), .75, .6), M('Foot', (-50.5, 8.2, 7.8), 1.25, (-51.8, 5.4, 7.4), .75, .6),
          M('Tail1', (-60, 58, 0), 2.2, (-66.5, 49, 0), 1.3, 2), M('Tail2', (-66.5, 49, 0), 1.3, (-68.5, 41, 0), 1.1, 1), M('Tail3', (-68.5, 41, 0), 1.1, (-69.5, 34, 0), .8, 1)]
         + [q for b, f, x in (('Toe', 31, 10), ('HToe', -48.2, 9.5)) for d in (-1.45, 1.45) for q in (M(b, (f + .2, 6.4, x + d), 1.95, (f + 2.4, 2.4, x + d * 1.2), 2.05, .25), M(b, (f + 2.4, 1.6, x + d * 1.2), 1.9, (f + 5., .9, x + d * 1.02), 1.0, .25), M(b, (f - .2, 1.6, x + d * 1.2), 1.7, (f + 1.6, 1.4, x + d * 1.2), 1.9, .25))],
    cuts=[((96.2, 40.7, 1.65), .78, (92.6, 42.2, 1.5), .5, .25), ((96.4, 41.2, 1.9), .5, (94.4, 42.4, 2.3), .4, .25), ((66, 48., 9.6), .3, (91.4, 38.2, 4.), .3, .4), ((80, 47.6, 5.6), .5, (89, 44., 4.4), .5, 1.4)],
    eye=dict(at=(68.5, 57., 1.5), look=(.45, .16, .88), gaze=(.60, .02, .80), r=1.2, wide=60, up=32, low=28, tilt=8, reach=2.5, sink=.62), nose=(93.1, 4.6), ears=dict(root=(54.6, 67.6, 7.), axis=(-.22, 1, .50), face=(.62, .0, .78), high=14.5, width=11, wrap=(118, 50), form=lambda v: (1 - v ** 2.4) ** .72 * (1 + .22 * sin(pi * min(1, v * 1.35)))),
    zones=[dict(f=(56, 100), z=(30, 76), step=.27, faces=11000, share=1.7), dict(f=(22, 42), z=(-1, 9.4), step=.24, faces=2200, share=1.), dict(f=(-57, -38), z=(-1, 9.4), step=.24, faces=2200, share=1.)], faces=8000,
    jaw=[((62, 47.6, 4.8), 4.8, (86, 39.6, 1.6), 2.7), ((62, 47, 0), 4.4, (88, 39.4, 0), 2.9)], lip=((54, 52.5), (97, 35.8)), teeth=[], tusk=[(81, 40.6, 3.2), (83.6, 41.2, 5.2), (85.4, 42.9, 6.2), (85.6, 45.2, 6.6), (84.4, 47.4, 6.5)],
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
def places(o): n = len(o.data.vertices); v = np.empty(n * 3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); return np.stack([-v[:, 1], v[:, 2], v[:, 0]], 1) * 100
def held(o, parts, soft, firm=None):  # each point follows the bones of the muscles it lies on; firm: from where to where forward the skull takes over, so that the lids stay in their places when the neck turns
    P = places(o).astype(np.float32); best = {}
    for q in parts:
        for side in ((1, 'L'), (-1, 'R')) if q['bone'] in SIDES else ((0, ''),):
            Q = P * np.array([1, 1, side[0] or 1], np.float32); b = q['bone'] + ('_' + side[1] if side[1] else ''); d = cone(Q, q['a'], q['ra'], q['b'], q['rb'], q['s']); best[b] = np.minimum(best.get(b, 1e3), d)
    names = list(best); D = np.stack([best[b] for b in names], 1); W = np.exp(-(D - D.min(1, keepdims=True)) / soft); W[W < .03] = 0; W /= W.sum(1, keepdims=True)
    order = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, order, 0, 1); W /= W.sum(1, keepdims=True)
    if firm and 'Head' in best: k = np.clip((P[:, 0] - firm[0]) / (firm[1] - firm[0]), 0, 1); k = k * k * (3 - 2 * k); W *= 1 - k[:, None]; W[:, names.index('Head')] += k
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
def pad(P): f, z, x = at(P); return np.hypot(np.hypot((f - 91.9) / 2.2, (z - 87.35) / 1.75), x / 2.1)   # the wolf's nose: below 1
def at(P): return -P[:, 1] * 100, P[:, 2] * 100, np.abs(P[:, 0]) * 100   # forward, up, side in centimetres
def wolf_coat(P, N):
    f, z, x = at(P); up = N[:, 2]; n1, n2, n3 = noise(P, .22, 1), noise(P, .07, 2), noise(P * [1, .35, 1], .035, 3); w = 3.2 * n1 + 1.8 * n2 - .08 * f; tail = f < -51.5
    c = np.tile(np.array([139, 122, 100.]), (len(P), 1)); c = mix(c, (92, 80, 68), (z + w - 63) / 9 * (f < 62)); c = mix(c, (60, 53, 47), ((z + w - 70) / 7 + .12 * n3) * (f < 58)); c = mix(c, (196, 172, 138), (57 - z + w * .7) / 11 * (f > -40)); c = mix(c, (158, 130, 98), np.clip((58 - z + w) / 10, 0, 1) * (x > 5.5) * .6)
    c = mix(c, (146, 129, 106), (45 - z) / 12); c = mix(c, (172, 158, 134), (7.2 - x) / 2.5 * (z < 44)); c = mix(c, (112, 98, 82), .6 * np.clip(1 - np.abs(z - 27) / 17, 0, 1) * (x > 8.6) + .10 * n3 * (z < 44))
    c = mix(c, (118, 101, 82), 1. * tail); c = mix(c, (172, 138, 98), .7 * tail * np.clip((-(f + 60) * .6 - (z - 50) * .3) / 5 * -1, 0, 1)); c = mix(c, (34, 30, 28), (35 - z + 3 * n2) / 7 * tail)
    neck = np.clip((f - 42) / 10, 0, 1) * (f < 72); low = np.clip(((f - 44) * .8 + 64 - z + 4 * n1) / 9, 0, 1); c = mix(c, (150, 133, 110), neck * .7); c = mix(c, (178, 163, 138), neck * low); c = mix(c, (70, 61, 53), np.clip(n3 * .9 - .15, 0, .5) * (f > 40) * (f < 68))
    face = f > 65; c = mix(c, (124, 109, 91), 1. * face * (z > 85)); c = mix(c, (92, 80, 68), face * np.clip((z - 91.5 + 1.5 * n2) / 3, 0, 1) * .75); c = mix(c, (206, 196, 176), face * np.clip((86.8 + x * .42 + .5 * n2 - z) / 1.8, 0, 1)); c = mix(c, (150, 134, 112), np.clip((71.5 - f + 1.5 * n2) / 5, 0, 1) * (f > 58) * (z < 90) * np.clip((x - 2) / 3, 0, 1) * .8); c = mix(c, (112, 93, 74), (f > 76) * np.clip((z - 87.9) / 1.4, 0, 1) * np.clip((3.1 - x) / .8, 0, 1)); c = mix(c, (96, 76, 58), (f > 86) * np.clip((z - 88) / 1.2, 0, 1) * .6)
    c = mix(c, (196, 176, 146), np.clip(1.25 - np.hypot(f - 76.4, (z - 93.6) * 1.2) / 1.7, 0, 1) * (x > 1.6)); c = mix(c, (204, 188, 160), np.clip(1.2 - np.hypot(f - 74.5, z - 87.2) / 3., 0, 1) * (x > 3)); return mix(c, (18, 16, 16), (1.06 - pad(P)) / .1)
def boar_coat(P, N):
    f, z, x = at(P); n1, n2, n3 = noise(P, .25, 4), noise(P, .08, 5), noise(P * [1, .35, 1], .03, 6); w = 4 * n1 + 2 * n2
    c = np.tile(np.array([86, 68, 51.]), (len(P), 1)); c = mix(c, (50, 41, 34), (z + w - 63) / 11 * (f < 58)); c = mix(c, (116, 94, 71), np.clip((n3 * .5 + n1 * .8) * .7, 0, .55) * (z > 34)); c = mix(c, (108, 88, 66), (46 - z + w) / 12 * (f > -50) * (z > 33) * .7); c = mix(c, (30, 25, 22), (33 - z + w * .5) / 8)
    c = mix(c, (128, 108, 84), np.clip(1.5 - np.hypot((f - 69) / 9, (z - 47) / 5), 0, 1) * (f > 54) * .8); c = mix(c, (112, 98, 82), (f > 66) * np.clip((z + f * .47 - 88.5) / 2, 0, 1) * np.clip((3.6 - x) / 1.5, 0, 1) * .55); c = mix(c, (46, 38, 33), (f - 80) / 9); c = mix(c, (122, 98, 72), np.clip(1.3 - np.hypot(f - 71, z - 54.5) / 3, 0, 1) * (x > 3) * .6); return mix(c, np.clip(np.array([56, 44, 40]) * (1 + .22 * noise(P, .012, 8) + .14 * noise(P, .004, 9))[:, None], 0, 255), np.clip((f - 92.8) / .4, 0, 1))
def wolf_hair(P):  # how long, in metres
    f, z, x = at(P); r = .046 + .046 * np.clip(1.25 - np.abs(f - 53) / 16, 0, 1) * (z > 50) + .018 * np.clip((z - 68) / 8, 0, 1) * (f < 58) * (f > -10); r = np.where(f < -51.5, .078, r); r = np.where((z < 47) & (f > -51.5), .015 + .024 * np.clip((z - 26) / 20, 0, 1), r); face = np.clip((f - 66) / 5, 0, 1); r = r * (1 - face) + np.clip(.030 - (f - 68) * .0016, .006, .03) * face; return np.where(z > 96.6, .013, r)
def boar_hair(P): f, z, x = at(P); r = .052 + .062 * np.clip((z - 70) / 8, 0, 1) * np.clip(1 - x / 8, 0, 1) * (f < 60) * (f > -40); r = np.where(z < 34, .012 + .014 * np.clip((z - 14) / 18, 0, 1), r); r = np.where(f < -61.5, np.where(z < 43, .085, .014), r); face = np.clip((f - 58) / 9, 0, 1); return np.where(z > 70.5 + (f < 48) * 99, .034, r * (1 - face) + np.clip(.04 - (f - 64) * .0014, .008, .04) * face)
def wolf_flow(P, N):  # which way the hair lies
    f, z, x = at(P); s = np.sign(P[:, 0]); d = np.stack([s * .10, np.full(len(P), .95), np.full(len(P), -.42)], 1); k = lambda t: np.clip(t, 0, 1)[:, None]
    d = d * (1 - k((46 - z) / 8)) + np.array([0, .10, -1.]) * k((46 - z) / 8); front = k((f - 46) / 8) * k((80 - z) / 8); d = d * (1 - front) + np.array([0, .15, -1.]) * front; tail = (f < -52)[:, None]; d = np.where(tail, np.array([0, .42, -.9]), d)
    cheek = k((f - 60) / 6) * k((92 - z) / 5) * k((x - 2.5) / 2); d = d * (1 - cheek) + np.stack([s * .5, np.full(len(P), .9), np.full(len(P), -.45)], 1) * cheek; top = k((f - 64) / 6) * k((z - 90) / 3); d = d * (1 - top) + np.stack([s * .18, np.full(len(P), .95), np.full(len(P), .28)], 1) * top; return np.where((z > 97.2)[:, None], np.stack([s * .3, np.full(len(P), .12), np.ones(len(P))], 1), d)
def boar_flow(P, N):
    f, z, x = at(P); s = np.sign(P[:, 0]); d = np.stack([s * .06, np.full(len(P), .95), np.full(len(P), -.5)], 1); k = lambda t: np.clip(t, 0, 1)[:, None]
    d = d * (1 - k((38 - z) / 8)) + np.array([0, .10, -1.]) * k((38 - z) / 8); crest = k((z - 70) / 6) * k((8 - x) / 4); d = d * (1 - crest) + np.stack([s * .12, np.full(len(P), .9), np.full(len(P), .42)], 1) * crest; d = np.where((f < -61.5)[:, None], np.array([0, .12, -1.]), d); d = np.where((f > 60)[:, None], np.stack([s * .25, np.full(len(P), .95), np.full(len(P), -.05)], 1), d); return np.where(((z > 71) & (f > 46) & (x > 5))[:, None], np.stack([s * .5, np.full(len(P), .28), np.ones(len(P))], 1), d)

def soft(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def stouter(f, z, x, J, chains, more, foot, top):  # thicker limbs: every point goes away from its bone; foot: how much wider the paw, top: where it begins (two heights)
    P = np.stack([f, z, x], 1); best, at_ = np.full(len(P), 1e9), P.copy()
    for names in chains:
        for a, b in zip(names, names[1:]):
            a, b = np.array(J[a], float), np.array(J[b], float); d = b - a; q = a + np.clip((P - a) @ d / (d @ d), 0, 1)[:, None] * d; r = np.linalg.norm(P - q, axis=1); on = r < best; best[on] = r[on]; at_[on] = q[on]
    k = 1 - soft(z, *top); paw = 1 - soft(z, 7, 12); g = 1 + more * k * (1 - paw) + foot * paw; O = P - at_; return at_[:, 0] + O[:, 0] * g, at_[:, 1] + O[:, 1] * np.where(z > 12, g, 1 + (g - 1) * soft(z, 9, 12)), at_[:, 2] + O[:, 2] * g
def wolf_pull(f, z, x, J):  # a wolf and no jackal: a large broad head, a deep blunt muzzle, strong legs on large paws
    f, z, x = stouter(f, z, x, J, (('Upper', 'Fore', 'Hand', 'Toe', 'ToeEnd'), ('Thigh', 'Shank', 'Foot', 'HToe', 'HToeEnd')), .17, .20, (40, 52))
    m = soft(f, 76.5, 83); axis = 86.6 - (np.maximum(f, 77) - 77) * .06; z = z + (z - axis) * .24 * m + .42 * m * (1 - soft(z, 83.2, 84.2)); x = x * (1 + .30 * m); f = np.where(f > 79, 79 + (f - 79) * .90, f); cheek = soft(f, 54, 64) * (1 - soft(f, 71, 80)) * soft(z, 70, 78); x = x * (1 + .13 * cheek)
    k = .15 * soft(f, 50, 64) * soft(z, 64, 76); return 60 + (f - 60) * (1 + k), 84 + (z - 84) * (1 + k), x * (1 + k)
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
WOLF.update(unit=1., step=.5, soft=2.2, firm=(64, 72), coat=wolf_coat, hair=wolf_hair, flow=wolf_flow, bare=lambda P, f, z, x: (pad(P) < 1.) | (z < 1.), fine=.12 - .902, drawn=(700000, .016), wet=.38, streak=True, inside=(206, 188, 160), outside=(108, 84, 64), clear=1.8, low=9., pull=wolf_pull, looks=dict(Idle=.34, Look=.26, Walk=.36, Hurt=.34, Attack=(.34,), Eat=(.34,), Howl=(.34,)),
    where=lambda f, z, x, H: dict(face=f > 66, leg=(z < 47) & (f > -51.5), tail=f < -52, mane=H > .058), hairs=(34, .66, .74, 1.), iris=dict(inner=(190, 142, 66), outer=(122, 80, 32), pupil=.27, edge=.90), moves=lambda m: clips(m, True),
    fur=[(4200, 'trunk', .032, .15, dict(roll=.35)), (2300, 'mane', .034, .34, dict(roll=.45)), (900, 'tail', .032, .34, {}), (1500, 'leg', .018, .16, dict(steps=1)), (2600, 'face', .012, .16, dict(steps=1)), (520, 'back', .012, .10, dict(steps=1, own=.8)), (300, 'into', .012, .22, dict(steps=1, own=.8))])
BOAR.update(unit=1., step=.5, soft=2.8, firm=(57, 66), coat=boar_coat, hair=boar_hair, flow=boar_flow, bare=lambda P, f, z, x: (f > 93.1) | (z < 5.2), fine=.12 - .931, drawn=(700000, .022), wet=.52, inside=(74, 60, 52), outside=(40, 32, 28), clear=2.3, low=9.,
    where=lambda f, z, x, H: dict(face=f > 60, leg=(z < 36) & (f > -61), tail=f < -61.5, mane=H > .075), hairs=(20, .5, 1.25, 1.35), iris=dict(inner=(74, 46, 26), outer=(40, 24, 14), pupil=.36), moves=lambda m: clips(m, False),
    fur=[(4400, 'trunk', .028, .17, dict(roll=.4)), (1300, 'mane', .026, .42, {}), (160, 'tail', .014, .30, {}), (1100, 'leg', .016, .14, dict(steps=1)), (2400, 'face', .012, .20, dict(steps=1)), (700, 'back', .014, .25, dict(steps=1, own=.8)), (300, 'into', .012, .3, dict(steps=1, own=.8))])

def make(name, w, look):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS; J, parts, u = w['joints'], w['body'], w['unit']; (la, lz), (lb, lw) = w['lip']; way = lambda v: np.array([v[2], -v[0], v[1]], float); allp = np.array([q[e] for q in parts for e in 'ab']); out, eye = [], None
    def kept(V, F, on): F = F[on]; used = np.unique(F); new = np.zeros(len(V), int); new[used] = np.arange(len(used)); return V[used], new[F]
    # the head and the feet are grown finer than the rest; the pieces lie over one another a little where they meet
    V, F = grown(parts, w['step'], [allp[:, 0].min() - 20 * u, -1.2 * u, 0], [allp[:, 0].max() + 6 * u, allp[:, 1].max() + 14 * u, 26 * u], w['cuts']); mid = V[F].mean(1); lap = .7 * u; stay = np.ones(len(F), bool); front = max(q['f'][1] for q in w['zones'])
    for q in w['zones']: (f0, f1), (z0, z1) = q['f'], q['z']; stay &= ~((mid[:, 0] > f0 + lap) & (mid[:, 0] < f1 - lap * (f1 < front)) & (mid[:, 1] < z1 - lap) & (mid[:, 1] > z0 + lap * (z0 > 0)))
    out.append((solid(name, *kept(V, F, stay), w['faces']), 1.))
    for q in w['zones']:
        V, F = grown(parts, q['step'], [q['f'][0], q['z'][0] if q['z'][0] > 0 else -1.2 * u, 0], [q['f'][1], q['z'][1], 22 * u], w['cuts'])
        if eye is None:   # the first is the head: the sockets are cut out of it, lids laid over them
            W = np.stack([V[:, 2], -V[:, 0], V[:, 1]], 1) / 100; bvh = pelt.BVHTree.FromPolygons(W.tolist(), F.tolist()); e = dict(w['eye']); eye = pelt.Eye(bvh, world(e.pop('at')), way(e.pop('look')), e.pop('r') / 100, gaze=way(e.pop('gaze')), **e); m = W[F].mean(1); m[:, 0] = np.abs(m[:, 0]); V, F = kept(V, F, ~eye.inside(m)); eye.f0, eye.z0 = -eye.h[1] * 100, eye.h[2] * 100; print('WW eye at', (eye.h * 100).round(1))
        out.append((solid(name + 'Part', V, F, q['faces']), q['share']))
    body = out[0][0]; [held(o, parts, w['soft'], w['firm']) for o, _ in out]; wet, dry = bpy.data.materials.new('wet'), bpy.data.materials.new('dry')
    V, F = grown([M('Jaw', a, ra, b, rb, 1.5 * u, (1, .8, 1)) for a, ra, b, rb in w['jaw']], .3 * u, [J['Jaw'][0] - 10 * u, J['JawEnd'][1] - 8 * u, 0], [J['JawEnd'][0] + 6 * u, J['Jaw'][1] + 8 * u, 13 * u]); jaw = solid(name + 'Jaw', V, F, 1600); only(jaw, 'Jaw'); out.append((jaw, 1.6))
    for side in (1, -1): o = eye.lids(side, dry, wet); only(o, 'Head'); out.append((o, 2.2)); e = dict(w['ears']); o = pelt.ear(world(e.pop('root')), way(e.pop('axis')), way(e.pop('face')), e.pop('high') / 100, e.pop('width') / 100, side, e.pop('form'), thick=.0035 * u, **e); only(o, 'Ear_L' if side > 0 else 'Ear_R'); out.append((o, 1.3))
    for o, share in out: o.data.attributes.new('share', 'FLOAT', 'FACE').data.foreach_set('value', [share] * len(o.data.polygons)); o.data.uv_layers or o.data.uv_layers.new(name='UVMap')
    objs = [o for o, _ in out]
    with bpy.context.temp_override(active_object=body, selected_objects=objs, selected_editable_objects=objs): bpy.ops.object.join()
    laid(body); me = body.data; share = np.empty(len(me.polygons), np.float32); me.attributes['share'].data.foreach_get('value', share); pelt.spread(body, share)
    s = Skin(body); s.leg = s.W[:, [i for i, q in enumerate(s.names) if q[:-2] in ('Fore', 'Hand', 'Toe', 'Shank', 'Foot', 'HToe')]].sum(1); s.flow = lambda P, N, leg: (lambda d: unit(d - N * (d * N).sum(1, keepdims=True)))(w['flow'](P, N) + rng.normal(0, .12, P.shape))
    line = lambda f: lz + (f - la) / (lb - la) * (lw - lz); kind = np.empty(len(me.vertices) * 3, np.float32); me.attributes['ear'].data.foreach_get('vector', kind); kind = kind.reshape(-1, 3); sel = (kind[:, 0] > 0) & ((kind[:, 2] == 1) | (np.abs(kind[:, 1]) < .8)); leaf = pelt.cKDTree(np.concatenate([s.V[sel], s.V[s.T[sel[s.T].all(1)]].mean(1)])); eared = (np.abs(kind).max(1) > 0)[s.T].any(1)
    ew = unit(way(w['ears']['face'])); opens = lambda P, N: N[:, 0] * np.sign(P[:, 0]) * ew[0] + N[:, 1] * ew[1] + N[:, 2] * ew[2] > .05   # does this side of the ear look the way it opens
    def mouth(P, N): f, z, x = at(P); return (f > J['Jaw'][0] + 2 * u) & (np.abs(z - line(f)) < 1.5 * u) & (np.abs(N[:, 2]) > .75) & (x < w.get('gape', 3.4))
    bare = lambda P: w['bare'](P, *at(P))
    def paint(P, N):
        c = w['coat'](P, N); m = mouth(P, N); c[m] = (92, 40, 38); f, z, x = at(P); c = mix(c, (26, 20, 19), np.clip(1.1 - np.abs(z - line(f)) / (.45 * u), 0, 1) * (f > J['Jaw'][0] + 5 * u) * ~m * w.get('lips', 1.)); c = mix(c, (24, 19, 17), np.clip((w.get('liner', 1.30) - eye.near(P)) / .28, 0, 1))
        if w.get('streak'): c = mix(c, (52, 42, 35), np.clip(1.2 - np.hypot((f - eye.f0 - 2.6) / 2.4, (z - eye.z0 + .9 + (f - eye.f0) * .18) / .55), 0, 1) * .8)
        e = leaf.query(P)[0] < w.get('leaf', .006); into = e & opens(P, N); c = mix(c, w['inside'], 1. * into); back = .85 * (e & ~into); c = mix(c, w['outside'], back); return w['tip'](P, c, 1. * e) if 'tip' in w else c
    mid, nn = s.V[s.T].mean(1), s.N[s.T].mean(1); base = pelt.ground(s, paint, A.SIZE, lambda P: bare(P) | (eye.near(P) < 3) | (P[:, 1] < w['fine'])); col, nor = coat(s, base, *w['drawn'], lambda P: bare(P) | (eye.near(P) < 1.15), mix=.003 * u, paint=paint)
    mat, skin = material(name + 'Coat', col, nor), material(name + 'Skin', col, nor, rough=w['wet']); skin.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .5; old = np.empty(len(me.polygons), int); me.polygons.foreach_get('material_index', old); names = [m.name if m else '' for m in me.materials]; me.calc_loop_triangles(); poly = np.empty(len(me.loop_triangles), int); me.loop_triangles.foreach_get('polygon_index', poly)
    lids = np.array([q.startswith('wet') for q in names] or [False])[old]; wets = np.zeros(len(me.polygons), bool); wets[poly[bare(mid) | mouth(mid, nn)]] = True; me.materials.clear(); me.materials.append(mat); me.materials.append(skin); me.polygons.foreach_set('material_index', (lids | wets).astype(int))
    H = w['hair'](mid); f, z, x = at(mid); ok = ~bare(mid) & ~mouth(mid, nn) & (eye.near(mid) > w['clear']) & (z > w['low']); ears = eared; on = w['where'](f, z, x, H); on['face'] = on['face'] & ~ears; on['trunk'] = ~on['face'] & ~on['leg'] & ~on['tail'] & ~ears; on['mane'] = on['mane'] & on['trunk']; on['into'] = ears & opens(mid, nn); on['back'] = ears & ~on['into']; fur = pelt.Fur(name, *w['hairs'])
    for n, part, wide, lift, more in w['fur']: (ok & on[part]).any() and fur.grow(s, n, w['hair'], (ok & on[part]) * 1., paint, w['flow'], width=wide, lift=lift, sink=.0003 * u if part in ('into', 'back') else .0015, **more)
    more = [fur.done()[0]]; ball = material(name + 'Eyes', pelt.iris(**w['iris']), rough=.04); ball.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .5; bone = material(name + 'Teeth', (.50, .42, .29), rough=.35); claw = material(name + 'Claws', (.035, .03, .027), rough=.4)
    for side in (1, -1):
        o = eye.ball(side, ball); only(o, 'Head'); more.append(o)
        for i, (a, b, r) in enumerate(w['teeth']): more.append(spike(a, b, r, 'Jaw' if i == 1 else 'Head', side, bone))
        if 'tusk' in w: more.append(tusk(w['tusk'], .85, 'Jaw', side, bone))
        for a, b, r in w['claws']: more.append(spike(a, b, r, ('Toe' if a[0] > 0 else 'HToe') + ('_L' if side > 0 else '_R'), side, claw))
        for i, (a, b, r) in enumerate(w.get('whiskers', [])): more.append(spike(a, b, r, 'Head', side, (claw, bone)[i % 2], 3))
    if 'pull' in w: J = {k: tuple(float(q[0]) for q in w['pull'](*(np.array([c], float) for c in v), w['joints'])) for k, v in J.items()}
    arm = rig(name, J)
    with bpy.context.temp_override(active_object=body, selected_objects=[body] + more, selected_editable_objects=[body] + more): bpy.ops.object.join()
    if 'pull' in w:
        me = body.data; P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3).astype(float); f, z, x = w['pull'](*at(P), w['joints']); me.vertices.foreach_set('co', (np.stack([np.where(P[:, 0] < 0, -x, x), -f, z], 1) / 100).astype(np.float32).ravel()); me.update()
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

if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n in [a for a in args if a in ('Wolf', 'Boar')] or ('Wolf', 'Boar'):
        arm, o = make(n, dict(Wolf=WOLF, Boar=BOAR)[n], 'look' in args)
        if 'look' in args: A.shot(arm, o, f'/tmp/animals/{n}.png'); A.shot(arm, o, f'/tmp/animals/{n}_run.png', 'Run', 5, view=(1, -.35, .12), zoom=.85)
