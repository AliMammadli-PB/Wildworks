"""The four with hooves, our own: red deer hind, stag and calf, and the buck of the mountain goat. One body of muscles and bones laid out in centimetres for the hind;
the others are the same muscles on other bones: longer or shorter, thicker or thinner (KINDS). Grown and dressed by beasts.py, eyes, ears and hair by pelt.py.
They hang on the skeleton of the CC0 deer of Cestmir Dammer (Art/oga, kelgar.org), whose clips, bone names and units the game knows; new is one bone, Jaw, under Head.
Run: python Art/blender/hoof.py [Doe Stag Fawn Goat] [clay]; writes Art/genesis/animals/<Name>.glb. Then gaits.py and moves.py. Places: forward, up, side."""
import sys, bpy
from math import sin, cos, pi, radians
from pathlib import Path
import numpy as np
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent)); import beasts as B, pelt, goat as G
from beasts import M, mix, at, soft
from pelt import noise, unit
rng = np.random.default_rng(23); LEAN = radians(20); CO, SI = cos(LEAN), sin(LEAN)   # the head looks so much down
# where the joints of the hind lie; the head's own places are given along the head: from the poll to the nose, up from that line, side
JOINTS = dict(Root=(-25, 104, 0), Spine=(-7, 113, 0), Chest=(44, 104, 0), Neck=(60, 96, 0), Head=(99, 143, 0), Tail1=(-43, 109, 0), Tail2=(-47, 100, 0), TailEnd=(-49, 91, 0),
    Shoulder=(48, 108, 6), Upper=(54, 95, 9), Fore=(47, 67, 10.6), Hand=(55.3, 42, 10), Toe=(54.4, 14, 9.8), ToeEnd=(62, 3, 9.8), Thigh=(-21, 97, 8), Shank=(-10, 72, 11.2), Foot=(-36.5, 50, 10.4), HToe=(-32, 14, 10.2), HToeEnd=(-24, 3, 10.2))
UP = dict(Spine='Root', Chest='Spine', Neck='Chest', Head='Neck', Tail1='Root', Tail2='Tail1', TailEnd='Tail2', Shoulder='Chest', Upper='Shoulder', Fore='Upper', Hand='Fore', Toe='Hand', ToeEnd='Toe', Thigh='Root', Shank='Thigh', Foot='Shank', HToe='Foot', HToeEnd='HToe')
NEXT = dict(Root='Spine', Spine='Chest', Chest='Neck', Neck='Head', Tail1='Tail2', Tail2='TailEnd', Shoulder='Upper', Upper='Fore', Fore='Hand', Hand='Toe', Toe='ToeEnd', Thigh='Shank', Shank='Foot', Foot='HToe', HToe='HToeEnd')
GAME = dict(Root='Hip', Spine='Backbone', Chest='Backbone.001', Neck='Backbone.002', Head='Head', Jaw='Jaw', Tail1='Hip', Tail2='Hip', Ear='Head_{}.001', Upper='Frontleg_{}', Fore='Frontleg_{}', Hand='Frontleg_{}.001', Toe='Frontleg_{}.002', Thigh='Backleg_{}', Shank='Backleg_{}', Foot='Backleg_{}.001', HToe='Backleg_{}.002')
# long, wide: how the bones differ from the hind's; head: its size; brow: from there on (along the head) the muzzle is so much shorter; unit: how fine the skin is; size: cm in one unit of the game; ahead: so much further forward it stands over the middle
KINDS = dict(
    Doe=dict(size=30, unit=1., long={}, wide={}, head=1., muzzle=(16, 1.), ahead=0, file='doe', fall=0),
    Stag=dict(size=33, unit=1.1, long=dict(all=1.09, Neck=1.06), wide=dict(all=1.16, Neck=1.42, Chest=1.18, leg=1.17), head=1.14, muzzle=(16, 1.), ahead=23, file='deer1', fall=0),
    Fawn=dict(size=16.5, unit=.56, long=dict(all=.46, Neck=.46, leg=.605), wide=dict(all=.45, Neck=.40, leg=.47), head=.58, muzzle=(16, .70), ahead=0, file='doe', fall=-.30),
    Goat=dict(size=27, unit=.85, long=dict(all=.86, Neck=.62, leg=.70), wide=dict(all=.98, Neck=1.02, Chest=1.0, leg=.96), head=.80, muzzle=(16, .84), ahead=0, file='doe', fall=.62))
LEGS = ('Upper', 'Fore', 'Hand', 'Toe', 'Thigh', 'Shank', 'Foot', 'HToe')

class Frame:  # one kind: takes the places of the hind to its own, and back for the head
    def __init__(s, k):
        s.__dict__.update(k); g = lambda d, b: d.get(b, d.get('leg', d.get('all', 1.)) if b in LEGS else d.get('all', 1.)); s.kl, s.kw = {b: g(s.long, b) for b in JOINTS}, {b: g(s.wide, b) for b in JOINTS}; J = {b: np.array(p, float) for b, p in JOINTS.items()}; s.D, N = J, {'Root': J['Root'].copy()}
        for b in JOINTS:
            if b != 'Root': u = UP[b]; k3 = np.array([s.kl[u], s.kl[u], s.kw[u]]); N[b] = N[u] + (J[b] - J[u]) * k3
        low = J['HToeEnd'][1] * s.kw['HToe']; lift = low - N['HToeEnd'][1]
        for b in N: N[b][1] += lift
        off = J['ToeEnd'][1] * s.kw['Toe'] - N['ToeEnd'][1]   # both pairs stand on the ground
        for b in ('Upper', 'Fore', 'Hand', 'Toe', 'ToeEnd'): N[b][1] += off
        dx = s.ahead + (J['Root'][0] - N['Root'][0]) + (0 if s.ahead else 0)
        for b in N: N[b][0] += dx
        s.N = N; s.poll = N['Head'] + np.array([-1, 7, 0]) * s.head; s.top = N['Chest'][1] + 14 * s.kw['Chest']; s.J = {b: tuple(p) for b, p in N.items()}
    def hd(s, l, u, x=0.):  # along the head: l from the poll to the nose, u up from that line
        m, k = s.muzzle; l = m + (l - m) * k if l > m else l; h = s.head; return (s.poll[0] + (l * CO + u * SI) * h, s.poll[1] + (-l * SI + u * CO) * h, x * h)
    def way(s, l, u, x): return (l * CO + u * SI, -l * SI + u * CO, x)
    def local(s, P): f, z, x = at(P); return s.loc(f, z, x)
    def loc(s, f, z, x): m, k = s.muzzle; h = s.head; a, b = (f - s.poll[0]) / h, (z - s.poll[1]) / h; l, u = a * CO - b * SI, a * SI + b * CO; return np.where(l > m, m + (l - m) / k, l), u, x / h
    def put(s, b, p):  # a place on bone b of the hind to this kind
        d = np.array(p, float) - s.D[b]; a = s.D[NEXT[b]] - s.D[b]; a[2] = 0; a /= np.linalg.norm(a); along = a * (d @ a); return tuple(s.N[b] + along * s.kl[b] + (d - along) * s.kw[b])
    def m(s, b, a, ra, c, rc, k=3., sq=(1, 1, 1)): w = s.kw[b]; return M(b, s.put(b, a), ra * w, s.put(b, c), rc * w, k * w, sq)
    def h(s, a, ra, c, rc, k=2., sq=(1, 1, 1), bone='Head'): w = s.head; return M(bone, s.hd(*a), ra * w, s.hd(*c), rc * w, k * w, sq)

def toes(m, b, f, x):  # two hooves side by side, a heel, the dew claws behind
    return [q for d in (-1.75, 1.75) for q in (m(b, (f - 3.7, 5.2, x + d * .85), 1.8, (f + 1.5, 1.15, x + d * .72), .62, .7), m(b, (f - 4.1, 2.3, x + d), 2.0, (f + 1.8, .85, x + d * .72), .62, .7), m(b, (f - 8.9, 11.6, x + d * .8), 1.15, (f - 9.5, 9.3, x + d * .85), .75, .9))]
def body(F):
    m, h = F.m, F.h; X, H = 9.8, 10.2
    return [  # ribs, breast, belly, loin, rump, withers
        m('Chest', (47, 90, 0), 20.5, (22, 92, 0), 21, 6, (1, 1, .66)), m('Chest', (56, 90, 0), 15, (64, 97, 0), 10.5, 8, (1, 1, .78)), m('Chest', (47, 108.5, 0), 8.2, (18, 106.5, 0), 7.5, 8), m('Spine', (22, 92, 0), 20.5, (-10, 95.5, 0), 17.5, 8, (1, 1, .74)), m('Spine', (20, 106, 0), 8.5, (-14, 107, 0), 8.6, 8), m('Root', (-10, 99, 0), 15, (-33, 102, 0), 12.4, 8, (1, 1, .86)),
        # neck: deep at the breast, slim behind the head; its nape and its throat
        m('Neck', (58, 96, 0), 14.5, (92, 134, 0), 7.2, 8, (1, 1, .68)), m('Neck', (46, 109, 0), 7.5, (93, 143, 0), 5.4, 7, (1, 1, .8)), m('Neck', (68, 94, 0), 8, (96, 133.5, 0), 5.2, 7, (1, 1, .8)),
        # brain case, brows and orbits, cheek bones, chewing muscles, jaw, muzzle, bridge, lips, nose
        h((3.5, -2.4, 0), 5.3, (12.5, -2.2, 0), 5.0, 3), h((10.5, -1.4, 3.8), 2.6, (16.2, -1.6, 3.8), 2.35, 2.6), h((14.5, -5.0, 3.6), 2.4, (21.5, -5.4, 2.4), 1.8, 2.5), h((7., -7.6, 3.0), 4.1, (15.5, -7.4, 2.7), 3.4, 3.), h((7.5, -10.2, 2.3), 2.7, (20, -8.6, 1.6), 2.0, 2.5),
        h((14, -3.7, 0), 5.0, (29, -3.9, 0), 3.3, 3., (1, 1, .84)), h((14, -.7, 0), 2.1, (33, -2.0, 0), 1.6, 2.5), h((24, -5.2, 1.3), 2.1, (35.0, -4.8, 1.25), 1.85, 2.), h((17, -7.7, 1.7), 2.5, (26.5, -7.0, 1.3), 2.0, 2.), h((33.4, -3.2, 0), 2.6, (35.7, -3.5, 0), 2.2, 1.4, (1, .95, 1.10)), h((34.6, -3.3, 1.45), 1.75, (36.5, -3.9, 1.25), 1.55, 1.2),
        # shoulder blade, upper arm, the triangle of muscle behind it, elbow, forearm, wrist, shin with its sinew, fetlock, pastern
        m('Shoulder', (44, 106, 8.2), 5.8, (60, 83, 10.2), 7.2, 7, (1, 1, .62)), m('Upper', (60, 82, 10), 7.2, (49, 69, 10.6), 5.4, 5, (1, 1, .72)), m('Upper', (43, 87, 9.4), 8, (46.5, 69, 10.6), 4.4, 6, (1, 1, .56)), m('Fore', (44.4, 68.6, 10.6), 1.8, (46.5, 64, 10.5), 2.4, 1.6),
        m('Fore', (49.6, 66, 10.6), 5.2, (54.8, 45, 10.1), 2.75, 3, (1, 1, .84)), m('Fore', (47, 63, 10.8), 3.4, (51, 51, 10.2), 2.1, 3, (1, 1, .9)), m('Hand', (55.6, 43.6, 10), 2.95, (55.7, 39.6, 10), 2.65, 1.6), m('Hand', (52.8, 41.2, 10), 1.4, (52.9, 38, 10), 1.2, 1.2), m('Hand', (55.4, 39, 10), 2.05, (54.8, 16, X), 1.75, 1.4, (1, 1, .94)), m('Hand', (53.4, 37, 10), 1.2, (53.0, 16, X), 1.25, 1.1),
        m('Toe', (54.4, 14.2, X), 2.45, (54., 12.4, X), 2.3, 1.4), m('Toe', (54.8, 12.4, X), 2.0, (58.4, 6.6, X), 2.1, 1.3, (1, 1, 1.1)),
        # thigh, its back, the fold to the flank, stifle, shank with the calf, heel sinew, hock, shin, fetlock, pastern
        m('Thigh', (-28, 98, 5.8), 13.5, (-16, 76, 9.6), 7.6, 7, (1, 1, .62)), m('Thigh', (-37, 95, 5.4), 9.4, (-29, 69, 9.6), 5.4, 6, (1, 1, .62)), m('Thigh', (-11, 87, 8.0), 7.5, (-10.5, 75, 10.2), 5.4, 7, (1, 1, .60)), m('Shank', (-12.4, 73, 10.8), 6.2, (-33.6, 53.4, 10.6), 3.0, 3, (1, 1, .78)), m('Shank', (-22, 73, 10), 4.4, (-38, 55, 10.4), 1.7, 3, (1, 1, .8)),
        m('Shank', (-34, 63, 10.2), 1.7, (-40.3, 53, 10.4), 1.3, 2.4), m('Foot', (-36, 50.6, 10.4), 3.15, (-35.6, 45.4, 10.4), 2.75, 1.6, (1.08, 1, .84)), m('Foot', (-40.0, 53.2, 10.4), 1.6, (-38.4, 46, 10.4), 1.45, 1.3), m('Foot', (-35.8, 45.4, 10.4), 2.25, (-32.4, 16.4, H), 1.9, 1.4, (1, 1, .92)), m('Foot', (-38.0, 45, 10.4), 1.25, (-34.2, 16.6, H), 1.3, 1.1),
        m('HToe', (-32, 14.2, H), 2.5, (-32.2, 12.4, H), 2.3, 1.4), m('HToe', (-31.6, 12.4, H), 2.0, (-28, 6.6, H), 2.1, 1.3, (1, 1, 1.1)),
        m('Tail1', (-42.5, 108, 0), 2.7, (-47, 100, 0), 2.6, 3, (1, 1, 1.15)), m('Tail2', (-47, 100, 0), 2.6, (-48.6, 93, 0), 1.5, 1., (1, 1, 1.15))] + toes(m, 'Toe', 62, X) + toes(m, 'HToe', -24.4, H)

# --- what lies where ---------------------------------------------------------------------------------------------------
def pad(F, P): l, u, x = F.local(P); return np.maximum(np.hypot(np.hypot((l - 38.5) / 2.5, (u + 3.3) / (2.1 + .25 * np.abs(x))), x / 2.4), 0)   # the bare nose: below 1
def eared(F, f, z, x): l, u, x = F.loc(f, z, x); return (u + .55 * (x - 5) > 3.5) & (l > -11) & (l < 10) & (x > 3)
def up_neck(F, f, z): a, b = F.N['Neck'], F.N['Head']; d = b - a; return ((f - a[0]) * d[0] + (z - a[1]) * d[1]) / (d[0] ** 2 + d[1] ** 2)   # 0 at the breast, 1 behind the head
def slits(F, P):  # how far from the nostrils, in cm of the hind
    l, u, x = F.local(P); a, b = np.array([39.2, -4.1, 1.35]), np.array([36.8, -2.8, 2.15]); Q = np.stack([l, u, x], 1) - a; t = np.clip(Q @ (b - a) / ((b - a) @ (b - a)), 0, 1); return np.linalg.norm(Q - t[:, None] * (b - a), axis=1)
def leafed(F, out, inn, edge):  # the ear: pale hair inside, a dim hollow, a dark rim, the back as the neck
    def look(P, c, v, u, into, on):
        on = on * soft(v, .02, .16); q = noise(P, .012 * F.head, 41); one = np.ones((len(P), 1)); back = mix(np.array(out, float) * one, edge, soft(v, .70, 1.) * .6) * (1 + .10 * q)[:, None]; a = mix(np.array(inn, float) * one * (1 + .06 * q)[:, None], (170, 142, 124), soft(1.15 - np.hypot((u - .1) / .42, (v - .28) / .28), 0, .9) * .45); a = mix(a, edge, soft(np.abs(u) + .5 * soft(v, .84, 1.), .84, .99) * .85); return mix(c, np.where(into[:, None], a, back), on)
    return look
def crown(F, f, z, x): l, u, _ = F.loc(f, z, x); return l + .5 * np.minimum(u + 9, 0)   # along the head, and less and less down the throat
def headed(F, f, z, x): return soft(crown(F, f, z, x), -6, 8)
def deer(F, c0, back, belly, neck, throat, legs, shin, inner, rump, face, cheek, muzzle, bright, spine=.5):  # the coat of a red deer from the place alone; every colour as given
    J, k, top = F.N, F.kw['Chest'], F.top; rx, rz = J['Tail1'][0], J['Tail1'][1]; g = F.kw['Foot']
    def coat(P, N):
        f, z, x = at(P); l, u, y = F.loc(f, z, x); n1, n2, n3 = noise(P, .22 * k, 11), noise(P, .06 * k, 12), noise(P * [1, .4, 1.4], .025 * k, 13); U = z / top + .03 * n1 + .02 * n2; h = headed(F, f, z, x); leg = soft(.56 - U, 0, .07) * (1 - h); c = np.tile(np.array(c0, float), (len(P), 1)) * (1 + .08 * n1 + .07 * n2 + .06 * n3)[:, None]
        c = mix(c, back, soft(U, .84, .98) * (1 - h) * .8); c = mix(c, back, np.exp(-(x / (3.2 * k)) ** 2) * soft(U, .86, .92) * spine * (1 - h)); c = mix(c, belly, soft(.655 - U + .10 * soft(-N[:, 2], .2, .8), 0, .06) * soft(np.maximum(-N[:, 2], .9 - x / (9 * k)), .05, .6) * soft(U, .50, .54)); nk = soft(f, J['Neck'][0] - 2 * k, J['Neck'][0] + 14 * k) * (1 - h)
        c = mix(c, neck, nk * .85); c = mix(c, throat, nk * soft((f - J['Neck'][0]) * .75 - (z - J['Neck'][1]) * .63 + 2 * n2, 1 * k, 9 * k) * .8)
        c = mix(c, legs, leg); c = mix(c, shin, leg * soft(-N[:, 1], .2, .8) * .7); c = mix(c, inner, soft(J['Hand'][2] + 1.5 * k - x + 2 * n2, 0, 4 * k) * soft(-N[:, 0] * np.sign(P[:, 0]), .15, .8) * soft(U, .1, .3) * soft(.62 - U, 0, .1) * .75); c = mix(c, (c0[0] * .82, c0[1] * .78, c0[2] * .74), leg * soft(.13 - U, 0, .05) * .6)
        r = np.hypot((z - rz + 5 * k) / (13 * k), x / (9.5 * k)) + .10 * n2; on = soft(rx + 9 * k - f, 0, 5 * k); c = mix(c, back, on * np.exp(-((r - 1.08) / .16) ** 2) * .5); c = mix(c, rump, on * soft(1.06 - r, 0, .16)); tail = (f < rx - 1.5 * k) & (z > rz - 20 * k) & (x < 4.5 * k); c = mix(c, (c0[0] * 1.08, c0[1] * .98, c0[2] * .84), tail * soft(-N[:, 1], -.9, -.2) * 0 + tail * soft(N[:, 1], .0, .5) * .7)
        d = np.tile(np.array(cheek, float), (len(P), 1)) * (1 + .05 * n3)[:, None]; d = mix(d, face, soft(u + .05 * l + .5 * n3, -3.2, -.6)); d = mix(d, muzzle, soft(l, 23, 30) * soft(u, -6.6, -5.)); d = mix(d, bright, soft(-6.6 + .10 * (l - 22) - u + .3 * n3, 0, 1.2) * soft(l + .8 * n2, 30, 33.5) * .95); d = mix(d, throat, soft(-8.2 - u + .5 * n3, 0, 2.5) * soft(20 - l, 0, 6) * .8); d = mix(d, bright, np.exp(-((l - 35.6) / 1.5) ** 2) * soft(np.abs(y), 1.6, 2.6) * soft(-u, 3.4, 4.6) * .7)
        d = mix(d, bright, np.exp(-(((l - 15.) / 3.6) ** 2 + ((u - .9) / .9) ** 2)) * .5); d = mix(d, bright, np.exp(-(((l - 14.8) / 3.8) ** 2 + ((u + 5.) / .9) ** 2)) * .45); d = mix(d, face, np.exp(-(((l - 19.) / 2.6) ** 2 + ((u + 3.6) / .8) ** 2)) * .6)   # pale above and below the eye, the pit before it
        c = c * (1 - h[:, None]) + d * h[:, None]; hoof = soft(6.0 * g - z + .35 * n2 * g, 0, .5 * g); c = mix(c, (40, 33, 29), hoof); dew = (z < 12.6 * g) & (z > 8.2 * g) & ((np.abs(f - J['Toe'][0] + 3.4 * g) < 2.1 * g) | (np.abs(f - J['HToe'][0] + 3.8 * g) < 2.1 * g)) & (N[:, 1] > .1); c = mix(c, (44, 36, 31), dew * .9)
        return mix(mix(c, (47, 40, 38), (1.08 - pad(F, P)) / .12), (9, 7, 7), soft(.62 - slits(F, P), 0, .22))
    return coat
def lengths(F, body=.019, neck=.028, mane=0., belly=.024, leg=.0085, face=.0062, cheek=.011, tail=.050):  # how long the hair is, metres
    J, k, top = F.N, F.kw['Chest'], F.top
    def hair(P):
        f, z, x = at(P); l, u, y = F.loc(f, z, x); U = z / top; h = headed(F, f, z, x); r = body + (belly - body) * soft(.70 - U, 0, .08); nk = soft(f, J['Neck'][0] - 4 * k, J['Neck'][0] + 10 * k); r = r + (neck * (1 - .5 * soft(up_neck(F, f, z), .35, .85)) - r) * nk
        if mane: under = soft((f - J['Neck'][0]) * .70 - (z - J['Neck'][1]) * .60, -16 * k, 6 * k); r = r + mane * soft(f, J['Neck'][0] - 12 * k, J['Neck'][0] + 14 * k) * (.30 + .70 * under)
        low = soft(.60 - U, 0, .12); r = r * (1 - low) + leg * low; r = np.where((f < J['Tail1'][0] - 1.5 * k) & (z > J['Tail1'][1] - 20 * k) & (x < 4.5 * k), tail, r); q = face + (cheek - face) * soft(17 - l, 0, 12) * (.45 + .55 * soft(-u, 1, 6)) + (neck - cheek) * .6 * soft(3 - l, 0, 8); q = q * (1 - .35 * soft(l, 24, 32)); r = r * (1 - h) + q * h; return np.where(eared(F, f, z, x), .006 * F.head, r)
    return hair
def lies(F):  # which way it lies
    J, k = F.N, F.kw['Chest']
    def flow(P, N):
        f, z, x = at(P); l, u, y = F.loc(f, z, x); s = np.sign(P[:, 0]); e = lambda t: np.clip(t, 0, 1)[:, None]; one = np.ones(len(P)); d = np.stack([s * .10, .95 * one, -.42 * one], 1); go = lambda d, v, t: d * (1 - t) + np.array(v, float) * t
        d = go(d, [0, .55, -.85], e((J['Neck'][0] - f) * 0 + (.72 - z / F.top) * 8)); d = go(d, [0, .10, -1.], e((.56 - z / F.top) * 10)); d = go(d, [0, .45, -.95], e((J['Tail1'][0] + 12 * k - f) / (8 * k))); d = go(d, [0, .62, -.80], e((f - J['Neck'][0]) / (10 * k)))
        h = headed(F, f, z, x)[:, None]; hd = np.stack([s * (.18 + .5 * soft(-u, 1, 5) * soft(20 - l, 0, 6)), CO * one, SI * one * .6 - .25 * soft(-u, 2, 6)], 1); d = d * (1 - h) + hd * h; d = np.where(eared(F, f, z, x)[:, None], np.stack([s * .5, .12 * one, one], 1), d); a = .16 * noise(P, .07, 21) + .10 * noise(P, .025, 22); d = unit(d - N * (d * N).sum(1, keepdims=True)); return d * np.cos(a)[:, None] + np.cross(N, d) * np.sin(a)[:, None]
    return flow

# --- on the old skeleton ------------------------------------------------------------------------------------------------
def rigged(name, F):
    def frame(o):
        for q in list(bpy.data.actions): bpy.data.actions.remove(q)
        bpy.ops.import_scene.gltf(filepath=f'/tmp/animals/{F.file}_plain.glb', disable_bone_shape=True); arm = next(q for q in bpy.data.objects if q.type == 'ARMATURE'); arm.data.pose_position = 'REST'; bpy.context.scene.render.fps = 24
        for q in list(bpy.data.objects):
            if q not in (o, arm): bpy.data.objects.remove(q)
        k = 100 / F.size; low = -2.84; unit_ = lambda p, s=1: Vector((p[2] * s, -p[0], p[1])) / F.size + Vector((0, 0, low)); me = o.data; V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) * k; V[:, 2] += low; me.vertices.foreach_set('co', V.ravel())
        new = {}
        for b, g in GAME.items():
            if b in ('Tail1', 'Tail2', 'Fore', 'Shank'): continue
            for t, s in (('L', 1), ('R', -1)) if '{}' in g else (('', 1),): new[g.format(t)] = unit_(F.J[b], s)
        bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); E = arm.data.edit_bones
        for e in E: e.use_connect = False
        old = {e.name: (e.head.copy(), e.tail.copy()) for e in E}
        for n, p in new.items():
            if n != 'Jaw': E[n].tail = p + old[n][1] - old[n][0]; E[n].head = p
        j = E.new('Jaw'); j.head, j.tail = new['Jaw'], unit_(F.J['JawEnd']); j.parent = E['Head']; j.align_roll(Vector((0, 0, 1))); bpy.ops.object.mode_set(mode='OBJECT')
        # the muscles' names to the bones': several may share one
        names = [g.name for g in o.vertex_groups]; W = np.zeros((len(me.vertices), len(names)), np.float32)
        for v in me.vertices:
            for g in v.groups: W[v.index, g.group] = g.weight
        out = {}
        for j_, n in enumerate(names):
            b, t = (n[:-2], n[-1]) if n[-2:] in ('_L', '_R') else (n, '')
            for g, w in ((GAME['Chest'], .5), (GAME['Upper'], .5)) if b == 'Shoulder' else ((GAME[b], 1.),): g = g.format(t); out[g] = out.get(g, 0) + W[:, j_] * w
        o.vertex_groups.clear(); names = list(out); W = np.stack([out[n] for n in names], 1); np.put_along_axis(W, np.argsort(-W, 1)[:, 4:], 0, 1); W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
        for j_, n in enumerate(names):
            g = o.vertex_groups.new(name=n); on = np.flatnonzero(W[:, j_] > .004); val = np.round(W[on, j_], 3)
            for x in np.unique(val): g.add(on[val == x].tolist(), float(x), 'REPLACE')
        m = o.modifiers.new('Armature', 'ARMATURE'); m.object = arm; o.parent = arm; return G.whole(name, arm, o, [], F.fall, False)
    return frame

def shape(name, **more):
    F = Frame(KINDS[name]); u, h, hd, way = F.unit, F.head, F.hd, F.way; F.J.update(Jaw=hd(9, -6.8), JawEnd=hd(36, -7.4), HeadEnd=hd(8, 8), Ear=hd(2.4, .2, 5.0), EarEnd=hd(0, 9, 12)); top = F.top; nx = F.N['Neck'][0]; g = F.kw['Foot']; toe, heel = F.N['Toe'][0], F.N['HToe'][0]
    dy = lambda P, N: np.zeros(len(P), int) + 3; z0, z1 = hd(14, -13)[1] - 2 * h, hd(3, 4)[1] + 8 * h
    def where(f, z, x, H):  # the slender upper neck has the fine hair of the head, and where the two meet they stand among one another
        q = crown(F, f, z, x); meet = np.abs(z - z0) < 2.2 * h; fine = (q > -3) | (up_neck(F, f, z) + .34 * (rng.random(len(f)) - .5) > .60) & (f > nx) & (z > F.N['Neck'][1]); return dict(face=fine, cheek=fine & (F.loc(f, z, x)[0] < 22), leg=(z < .52 * top), tail=(f < F.N['Tail1'][0] - 1.5 * g) & (z > F.N['Tail1'][1] - 20 * g) & (x < 4.5 * g), mane=(f > nx - 4 * g) & (H > .024 * h), seam=meet & (f > nx) & (up_neck(F, f, z) > .3))
    def stroke(P, fine):  # the head has more of the picture than the neck: near the seam its hairs are drawn as thick as those beyond it; fine: points of the picture to a metre
        return 1 + (fine / np.percentile(fine, 1) - 1) * (1 - headed(F, *at(P))) + rng.uniform(-.49, .49, len(P))
    w = dict(joints=F.J, unit=u, step=.5 * u, soft=2.6 * u, limb=.6, firm=(hd(-4, 0)[0], hd(3, 0)[0]), faces=8000, body=body(F), frame=rigged(name, F),
        cuts=[(hd(38.5, -3.9, 1.55), .50 * h, hd(36.6, -2.7, 2.1), .50 * h, .3 * h), (hd(37.0, -2.4, 2.45), .34 * h, hd(35.2, -2.3, 2.9), .24 * h, .3 * h), (hd(39.6, -5.2, 0), .16 * h, hd(38.0, -6.9, 0), .20 * h, .25 * h)],
        jaw=[(hd(19, -8.7, 1.6), 2.0 * h, hd(33.8, -7.1, 1.0), 1.55 * h), (hd(19, -8.7, 0), 2.0 * h, hd(36.3, -6.8, 0), 1.5 * h)], lip=(hd(22, -7.5)[:2], hd(37, -6.7)[:2]), teeth=[], claws=[], gum=(70, 46, 42), tuck=.05, lips=.6, lipline=dict(half=.24 * h, back=(hd(21, -7)[0], hd(26, -7)[0])), inner=hd(33, -7)[0],
        eye=dict(at=hd(14.2, -2.4, 1.), look=way(.32, .12, .94), gaze=way(.34, .02, .94), r=2.1 * h, wide=58, up=37, low=33, tilt=10, reach=1.9, sink=.74, dive=.16, cut=.95), almond=dict(wide=.07, fade=.12, duct=.85, tail=.5), lash=.16,
        ears=dict(root=hd(2.4, -1.5, 4.3), axis=way(-.12, 1, .85), face=way(.78, -.10, .60), high=19.0 * h, width=9.6 * h, wrap=(150, 58), thick=.0042 * h, n=21, m=26, form=lambda v: (1 - v ** 2.4) ** .78 * (.52 + .48 * sin(pi / 2 * min(1, v / .42)))),
        zones=[dict(f=(hd(-21, 0)[0], hd(41, 0)[0]), z=(z0, z1), step=.28 * h, faces=13000, share=2.6), dict(f=(toe - 7 * g, toe + 12 * g), z=(-1, 13 * g), step=.22 * g, faces=2600, share=1.2), dict(f=(heel - 8 * g, heel + 12 * g), z=(-1, 13 * g), step=.22 * g, faces=2600, share=1.2)],
        hair=lengths(F), flow=lies(F), bare=lambda P, f, z, x: (pad(F, P) < 1.) | (z < 5.6 * g), wet=.58, close=lambda P: pad(F, P) < 1.6, naked=lambda P: np.clip((1.02 - pad(F, P) + .04 * noise(P, .004, 31)) / .07, 0, 1), grain=.0016 * h, clear=2.0, low=7.2 * g, fine=-9.,
        inside=(222, 210, 192), outside=(124, 97, 72), earlook=leafed(F, (118, 97, 76), (226, 214, 194), (74, 58, 46)), leaf=.0045 * h, hairs=(120, .80, 1., .95), furs=pelt.Banded, iris=dict(size=1024, inner=(96, 60, 35), outer=(48, 31, 20), pupil=.28, slot=1.8, edge=.86, white=(30, 22, 18), shade=.5),
        where=where, gape=2.0 * h,
        groom=dict(size=4096, hairs=1500000, length=lambda P: np.minimum(w['hair'](P), .024 * u) * .85, deep=.024, root=.78, stray=.0009, wide=stroke),
        fur=[(8200, 'trunk', .0085 * u, .10, dict(steps=1, roll=.22, row=3, vary=.03)), (3600, 'mane', .0095 * u, .14, dict(steps=1, roll=.25, row=3, vary=.03)), (900, 'seam', .0085 * u, .12, dict(steps=1, roll=.25, row=3, vary=.03)), (260, 'tail', .012 * u, .22, dict(row=3, vary=.03)), (2600, 'leg', .0062 * u, .09, dict(steps=1, row=3, vary=.03)), (8000, 'cheek', .0046 * h, .10, dict(steps=1, row=3, vary=.03)),
             (1500, 'into', .0042 * h, .28, dict(own=.25, row=3, vary=.05, length=lambda P: (lambda v, u: h * (.005 + .034 * soft(1. - v, 0, .5) * soft(v, .04, .2) * soft(1.05 - np.abs(u) * .4 - u * .6, 0, 1.3) * soft(1.04 - np.abs(u), 0, .2)))(*w['vu'](P)), flow=lambda P, N: unit(np.stack([np.sign(P[:, 0]) * .75, -.2 * np.ones(len(P)), .75 * np.ones(len(P))], 1)))),
             (2400, 'back', .0030 * h, .14, dict(steps=1, own=.2, row=3, vary=.05, length=lambda P: h * (.0070 - .002 * soft(np.abs(w['vu'](P)[1]), .6, 1.))))])
    w.update(more); return F, w

F, DOE = shape('Doe'); DOE['coat'] = deer(F, c0=(130, 101, 75), back=(94, 72, 53), belly=(186, 168, 141), neck=(124, 101, 79), throat=(160, 140, 116), legs=(122, 97, 74), shin=(98, 79, 62), inner=(172, 153, 127), rump=(208, 188, 152), face=(104, 84, 65), cheek=(134, 112, 89), muzzle=(106, 91, 77), bright=(188, 174, 152))
ALL = dict(Doe=(F, DOE))

if __name__ == '__main__':
    todo = [a for a in sys.argv[1:] if a in KINDS] or list(ALL)
    for n in todo:
        F, w = ALL[n]
        if 'clay' in sys.argv: c = (0, -(F.N['Root'][0] + F.N['Neck'][0]) / 200, F.top / 200 * 1.4); e = Vector(B.world(F.hd(17, -3))); r = F.top / 100; B.clay(w, ((90, 2, 5. * r, c), (38, 8, 5. * r, c), (0, 2, 4.6 * r, c), (90, 3, 1.05 * F.head, e), (38, 6, 1.05 * F.head, e), (0, 2, 1.05 * F.head, e))); continue
        Path('/tmp/animals').mkdir(exist_ok=True); G.plain(f'/tmp/animals/{F.file}_plain.glb', F.file); B.make(n, w)
