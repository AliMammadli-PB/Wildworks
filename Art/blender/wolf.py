"""The wolf, our own, measured on photographs of real grey wolves: as long from breast to rump as 1.1 times its height, chest half of that height, legs that begin in
heavy shoulders and thighs, a broad skull with a step down to a blunt muzzle, short round-tipped ears, a hanging tail. Grown and dressed by beasts.py.
Run: python Art/blender/wolf.py [-- look]; writes Art/genesis/animals/Wolf.glb. Places: forward, up, side in centimetres."""
import sys
from math import sin, pi
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import beasts as B, pelt
from beasts import M, mix, at
from pelt import noise, unit
rng = np.random.default_rng(17)
X, H = 8.2, 8.2   # how far the fore and the hind feet stand from the middle
def toes(bone, f, z, x, gap, r): return [q for d in (-1.5, -.5, .5, 1.5) for q in (M(bone, (f - abs(d) * .9, z, x + d * gap), r, (f + 2.3 - abs(d) * 1.1, z - .7, x + d * gap * 1.08), r * .97, .35), M(bone, (f + 2.3 - abs(d) * 1.1, z - .7, x + d * gap * 1.08), r * .95, (f + 3.7 - abs(d) * 1.1, z - 2.3, x + d * gap * 1.1), r * .74, .4))]   # tight and arched
WOLF = dict(
    joints=dict(Root=(-34, 66, 0), Spine=(-16, 67, 0), Chest=(6, 66.5, 0), Neck=(28, 67, 0), Head=(50, 84, 0), HeadEnd=(79, 80, 0), Jaw=(57, 80.4, 0), JawEnd=(74, 76, 0), Ear=(53.6, 90.6, 6.), EarEnd=(52.6, 97.6, 9.6), Tail1=(-44.5, 66, 0), Tail2=(-50, 54, 0), Tail3=(-52.5, 39, 0), TailEnd=(-53, 21, 0),
                Shoulder=(24, 72, 6), Upper=(36.5, 54, 9), Fore=(25, 43.5, 8.8), Hand=(27.5, 19.5, X), Toe=(29.5, 4.2, X), ToeEnd=(37.5, 2.4, X), Thigh=(-32.5, 62, 6.8), Shank=(-19.5, 43, 9.3), Foot=(-42.5, 25, H), HToe=(-38.5, 4.2, H), HToeEnd=(-30.5, 2.4, H)),
    body=[  # ribs, breast, loin, pelvis, withers, neck
        M('Chest', (20, 57.5, 0), 16.5, (0, 58.5, 0), 15, 4, (1, 1, .66)), M('Chest', (27.5, 57.5, 0), 11.5, (32, 65, 0), 10.5, 6, (1, 1, .8)), M('Spine', (0, 60, 0), 14, (-20, 63.5, 0), 10.8, 6, (1, 1, .74)), M('Root', (-20, 63.5, 0), 10.8, (-36, 64.3, 0), 10, 5, (1, 1, .84)), M('Chest', (24, 69.5, 0), 7.2, (2, 68.4, 0), 6, 6),
        M('Neck', (28, 65, 0), 15., (47.5, 80.5, 0), 11.6, 6, (1, 1, .9)), M('Neck', (35, 62, 0), 8.5, (46, 73.5, 0), 8.5, 6),
        # brain case, temples, brows, cheek bones, chewing muscles, the thick throat, the muzzle with its bridge and pads, the nose
        M('Head', (53.5, 86.4, 0), 6.6, (60.5, 86., 0), 5.4, 3), M('Head', (54, 85.4, 4.2), 4.9, (61, 85.4, 3.3), 3.4, 3), M('Head', (60., 88.4, 3.1), 2.2, (63.6, 87.5, 2.7), 1.5, 2.6), M('Head', (55.5, 82.4, 5.2), 3.8, (62.2, 82.7, 3.5), 1.9, 3), M('Head', (54.2, 79.4, 4.3), 4.3, (61, 79.2, 2.5), 2.4, 3), M('Head', (50.5, 79.8, 5.4), 6.1, (45, 74, 5.2), 6.7, 5),
        M('Head', (64.5, 81.8, 0), 4.2, (74.4, 80., 0), 3.3, 3, (1, .96, .86)), M('Head', (64.5, 84.7, 0), 1.9, (75.5, 82.2, 0), 1.6, 2.), M('Head', (71.6, 78.3, 1.7), 2.1, (76.6, 78.5, 1.15), 1.9, 1.4), M('Head', (72, 78.7, 0), 1.9, (76.7, 78.8, 0), 1.75, 1.6), M('Head', (60., 78., 2.7), 2.0, (72, 78.4, 1.7), 1.9, 2.), M('Head', (57.5, 77.2, 3.6), 2.0, (66.5, 77.8, 2.7), 1.5, 1.5), M('Head', (76.6, 81.2, 0), 1.85, (78., 81., 0), 1.55, .7, (1, .95, 1.22)),
        # shoulder blade, upper arm, the triangle of muscle behind it, elbow, forearm, wrist, pastern, paw
        M('Shoulder', (24, 70, 6.4), 5.5, (35, 56, 8), 6.8, 6, (1, 1, .72)), M('Upper', (35, 55.5, 8.2), 6.3, (27, 45.5, 8.6), 5.2, 5, (1, 1, .8)), M('Upper', (23.5, 60, 7.4), 7.2, (24.5, 46, 8.7), 4.2, 5, (1, 1, .72)), M('Fore', (21.6, 45.6, 8.7), 1.7, (24, 42, 8.7), 2.4, 1.5),
        M('Fore', (25.4, 44, 8.6), 4.4, (27.7, 20, X), 2.6, 2.5, (1, 1, .88)), M('Fore', (25, 42, 8.7), 3.9, (26.2, 33, 8.5), 2.7, 4, (1, 1, .84)), M('Hand', (28., 20.8, X), 2.75, (28.2, 18.4, X), 2.65, 1.6), M('Hand', (25.1, 17.6, X), 1.15, (25.8, 16.2, X), .9, 1), M('Hand', (28.1, 18, X), 2.6, (29.7, 7.6, X), 2.6, 1.2, (1, 1, 1.05)), M('Toe', (30., 4.4, X), 2.8, (32.8, 3.7, X), 2.4, 1.2, (1, 1, 1.2)), M('Toe', (29, 1.9, X), 2., (32, 1.6, X), 2., .8),
        # thigh, its back, the fold to the flank, shank with the calf, hock, the long foot, paw
        M('Thigh', (-34, 61, 5.4), 12, (-23, 46, 8.2), 6.6, 6, (1, 1, .66)), M('Thigh', (-40, 57, 5.4), 8.2, (-33, 43, 8.2), 4.6, 5, (1, 1, .66)), M('Thigh', (-21.5, 56, 5.8), 6, (-19.5, 46.5, 7.8), 4.6, 5, (1, 1, .6)), M('Shank', (-21, 43.5, 8.5), 5.3, (-38.5, 27.5, H), 2.8, 2.5, (1, 1, .8)), M('Shank', (-31, 40, 8.4), 3.4, (-43, 27, H), 1.7, 2.5),
        M('Foot', (-42.3, 25.6, H), 2.95, (-42, 22.5, H), 2.55, 1.2, (1.1, 1, .85)), M('Foot', (-44.7, 27.6, H), 1.5, (-43.4, 23, H), 1.4, 1), M('Foot', (-42, 23, H), 2.5, (-39.2, 8, H), 2.5, 1.2, (1, 1, .95)), M('HToe', (-38.4, 4.2, H), 2.6, (-35.8, 3.5, H), 2.2, 1.2, (1, 1, 1.15)), M('HToe', (-39.6, 1.8, H), 1.9, (-37, 1.5, H), 1.9, .8),
        M('Tail1', (-43, 66, 0), 3.8, (-50, 54, 0), 3.7, 3), M('Tail2', (-50, 54, 0), 3.7, (-52.5, 39, 0), 3.6, .3), M('Tail3', (-52.5, 39, 0), 3.6, (-53, 24, 0), 1.5, .3)] + toes('Toe', 33.8, 3.6, X, 1.8, 1.45) + toes('HToe', -34.9, 3.4, H, 1.65, 1.32),
    cuts=[((79.6, 81.1, .85), .38, (77.8, 80.9, .95), .3, .15), ((79.1, 80.6, 1.35), .28, (78., 80.1, 2.3), .15, .15), ((79.6, 80., 0), .14, (78.4, 77., 0), .22, .15)],
    eye=dict(at=(60.5, 84.7, 1.3), look=(.84, .10, .53), gaze=(.80, .05, .60), r=1.45, wide=60, up=25, low=19, tilt=15, reach=2.1, sink=.76),
    ears=dict(root=(53.4, 88.5, 6.4), axis=(-.10, 1, .42), face=(.86, .06, .50), high=8.2, width=8.4, wrap=(112, 58), thick=.0045, form=lambda v: (1 - v ** 2.1) ** .72 * (1 - .10 * v), n=21, m=26))


# --- colours, as on the photographs: straw-pale hair with black tips on the back, a grey mask over white cheeks, tawny legs, ears and muzzle -----------------------------
soft = B.soft; BLACK = (40, 36, 33)
def pad(P): f, z, x = at(P); q = np.hypot(np.hypot((f - 78.4) / 2.2, (z - 81.2) / 1.75), x / (2.2 + .30 * (z - 81.2))); t = ((79.1 - f) / 1.1).clip(0, 1); return np.where(np.hypot(np.hypot(f - 79.1 + 1.1 * t, z - 80.6 + .5 * t), x - 1.35 - .95 * t + 9 * (x > 1.75)) < .38, np.minimum(q, .9), q)   # the nose: below 1
def saddle(P):  # how black the hair tips are: the back, a band behind the shoulder, one before it, the root and the end of the tail
    f, z, x = at(P); n1, n2, n3 = noise(P, .20, 1), noise(P, .06, 2), noise(P * [1, .4, 1.4], .028, 3); h = z + 2.6 * n1 + 1.6 * n2; back = soft(h, 63, 74) * (f < 30) * (f > -47)
    band = np.exp(-((f - 12.5 - (z - 70) * .25) / 4) ** 2) * soft(h, 55, 64) * .95 + np.exp(-((f - 35 - (z - 70) * .5) / 4.5) ** 2) * soft(h, 55, 66) * .12; pale = np.exp(-((f - 20.5 - (z - 70) * .3) / 3.6) ** 2) * soft(z, 60, 68); nape = soft(h, 78, 86) * (f > 28) * (f < 56) * .75; tail = (f < -46.6) * np.maximum(soft(34 - z + 3 * n2, 0, 7), .75 * soft(-(f + 50) * .5 + (z - 45) * .05 + n2, 0, 2.5))
    return np.clip((np.maximum(np.maximum(back, band), nape) * (1 - .7 * pale)) * (1 + .5 * n3) + .10 * n3, 0, 1) * (f > -46.6) + tail
def clefts(P):  # the lines between the toes
    f, z, x = at(P); g = lambda x0, w: np.exp(-(np.minimum(np.abs(x - x0), np.abs(np.abs(x - x0) - w)) / .20) ** 2); return (g(X, 1.92) * soft(f, 33.2, 35) + g(H, 1.76) * soft(f, -35.6, -33.8) * (f < 0)) * soft(6.2 - z, 0, 1.6)
def coat(P, N):
    f, z, x = at(P); n1, n2, n3 = noise(P, .22, 11), noise(P, .07, 12), noise(P * [1, .4, 1.4], .03, 13); w = 2.6 * n1 + 1.6 * n2; tail = f < -46.6
    c = np.tile(np.array([176, 157, 122.]), (len(P), 1)); c = mix(c, (158, 147, 126), soft(z + w, 60, 72)); c = mix(c, (188, 169, 135), soft(56 - z + w, 0, 14) * soft(f, -30, -14) * .7); c = mix(c, (174, 140, 96), soft(1 - np.hypot((f - 31) / 13, (z - 52) / 11) + .2 * n1, 0, .7) * .7)   # tawny over the upper arm
    c = mix(c, (176, 143, 100), soft(1 - np.hypot((f + 38) / 13, (z - 52) / 17) + .2 * n1, 0, .7) * .7); c = mix(c, (186, 150, 104), soft(46 - z, 0, 8) * ~tail); c = mix(c, (204, 182, 146), soft(H + 1. - x, 0, 4.5) * (z < 46) * ~tail * .6); c = mix(c, (196, 168, 126), soft(16 - z, 0, 8) * ~tail * .6)
    c = mix(c, (126, 98, 68), .55 * np.exp(-((z - 27) / 9) ** 2) * (f > 0) * soft(f - 26.5, 0, 2.5) * (x > 6))   # the dark stripe down the front of the forearm
    c = mix(c, (170, 146, 110), 1. * tail); neck = soft(f, 30, 44) * (f < 60); c = mix(c, (190, 176, 146), neck * .8); c = mix(c, (190, 176, 148), soft((f - 40) * .7 + 66 - z + w, 0, 12) * neck * .8)
    head = soft(f, 47, 56); mask = 83.6 + .16 * (f - 66).clip(-20, 0) - .30 * (f - 66).clip(0) - .9 * (x - 5.2).clip(0) * (f < 63) + .5 * n2 + .5 * n3   # above this line the grey mask, below it white cheeks and lips
    n4 = noise(P * [1, .5, 1.], .011, 14); c = mix(c, np.array([112, 102, 87.]) , head * soft(z, mask - .5, mask + 1.1)); c = c * (1 + .13 * n4 * head)[:, None]; c = mix(c, (84, 77, 67), head * soft(z + 1.2 * n2, 88.2, 91.5) * .75); c = mix(c, (160, 144, 118), soft(f, 53, 60) * soft(mask - z, -.6, 1.2)); band = np.maximum(soft(81.6 - z - .22 * (70 - f).clip(-4) + .5 * n4, 0, 2.6), soft(1.3 - np.hypot((f - 60) / 6.5, (z - 80.6) / 2.6) + .3 * n2, 0, .7)); c = mix(c, (208, 199, 181), soft(f, 52, 59) * band); c = mix(c, (170, 154, 130), soft(n2 + .5 * n4, .0, .9) * soft(f, 50, 56) * soft(66 - f, 0, 4) * soft(mask - z, 0, 1.5) * .5); c = mix(c, (128, 116, 98), soft(1 - np.hypot((f - 53) / 5.5, (z - 79) / 7) + .25 * n1 + .2 * n2, 0, .5) * soft(x, 6.4, 8.6) * .8)   # the grey outer cheek
    c = mix(c, (106, 86, 66), soft(f, 64.5, 69) * soft(z, mask, mask + .7) * .85); c = mix(c, (142, 102, 68), soft(1.2 - np.hypot((f - 67.2) / 3., (z - 84.) / 1.4), 0, 1.) * .62); c = mix(c, (74, 62, 54), soft(f, 72.5, 77) * soft(z, 80.8, 82.4) * .75)   # the bridge, rust before the eyes, dark towards the nose
    c = mix(c, (178, 156, 122), soft(1.25 - np.hypot((f - 63.9) / 2.0, (z - 87.9) / 1.0), 0, .8) * soft(x, 1.6, 2.6) * .85); c = mix(c, (182, 164, 134), soft(1.2 - np.hypot((f - 64.4) / 2.6, (z - 83.) / 1.0), 0, .7) * soft(x, 3, 4) * .8)   # pale spots over and under the eye
    c = mix(c, (66, 58, 50), np.exp(-(x / .45) ** 2) * soft(z, 88, 90.) * (f > 52) * .5); dots = np.exp(-((((f - 70) % 1.5) - .75) / .22) ** 2 - (((z - 77.4 + (f - 70) * .1) % 1.0 - .5) / .16) ** 2) * soft(f, 69, 71) * soft(77 - f, 0, 1) * (z > 77) * (z < 80.4); c = mix(c, (96, 84, 74), dots * .55)   # the furrow, the roots of the whiskers
    c = mix(c, (70, 52, 38), clefts(P) * .85)
    c = mix(c, BLACK, .30 * saddle(P) * (1 - soft(f, 56, 60))); return mix(c, (20, 18, 18), (1.06 - pad(P)) / .1)
def under(P): return np.where(at(P)[2] * 0 + pad(P) < 1.1, .004, np.minimum(hair(P), .030)) * .8   # the hairs painted on the skin
def hair(P):  # how long, in metres
    f, z, x = at(P); r = .046 + .010 * soft(z, 66, 74); r = r + .036 * np.exp(-((f - 40) / 13) ** 2) * soft(z, 48, 58); r = r + .016 * soft(56 - z, 0, 10) * (f < 24) * (f > -26); r = r + .020 * soft(-f - 37, 0, 5) * (z > 36); r = np.where(f < -46.6, .078, r)
    leg = np.maximum(soft(48 - z, 0, 16), np.maximum(soft(60 - z, 0, 16) * soft(-f, 14, 22), soft(56 - z, 0, 14) * soft(x, 7.5, 10) * soft(f, 16, 22) * soft(40 - f, 0, 4))) * (f > -46.6); r = r * (1 - leg) + (.0070 + .004 * soft(z, 5, 13) + .012 * soft(z, 16, 34)) * leg; head = soft(f, 47, 55); top = .0115 + .030 * soft(62 - f, 0, 11); side = .009 + .082 * soft(64 - f - .25 * (z - 80).clip(0), 0, 11); low = .012 + .040 * soft(65 - f, 0, 12); h = top + (side - top) * soft(87.5 - z, 0, 3.5) * soft(x, 2.5, 5); h = np.where(z < 77, np.maximum(h, low * soft(77 - z, 0, 1.5)), h); r = r * (1 - head) + h * head
    r = r * (1 - soft(f, 62, 67)) + .0065 * soft(f, 62, 67); return np.where((z > 93.4 - .55 * x) & (z > 89.6) & (f > 48), .008, r)
def flow(P, N):  # which way it lies
    f, z, x = at(P); s = np.sign(P[:, 0]); k = lambda t: np.clip(t, 0, 1)[:, None]; d = np.stack([s * .10, np.full(len(P), .95), np.full(len(P), -.40)], 1); go = lambda d, v, t: d * (1 - t) + np.array(v, float) * t
    d = go(d, [0, .55, -.85], k((56 - z) / 8) * k((x - 6) / 2)); d = go(d, [0, .14, -1.], k((46 - z) / 8)); d = go(d, [0, .55, -.9], k((-f - 34) / 8)); d = go(d, [0, .28, -1.], k((f - 34) / 9) * k((76 - z) / 9)); d = np.where((f < -46.6)[:, None], np.stack([s * .12, np.full(len(P), .10), np.full(len(P), -1.)], 1), d)
    cheek = k((f - 42) / 8) * k((87 - z) / 4) * k((x - 2.5) / 2) * k((z - 68) / 6); d = d * (1 - cheek) + np.stack([s * 1.35, np.full(len(P), .60), np.full(len(P), -.30)], 1) * cheek; top = k((f - 50) / 5) * k((z - 85.5) / 2.5); d = d * (1 - top) + np.stack([s * .22, np.full(len(P), .95), np.full(len(P), .22)], 1) * top; muzzle = k((f - 64) / 3); d = d * (1 - muzzle) + np.stack([s * .15, np.full(len(P), .95), np.full(len(P), -.18)], 1) * muzzle
    d = np.where(((z > 93.4 - .55 * x) & (z > 89.6) & (f > 48))[:, None], np.stack([s * .25, np.full(len(P), .10), np.ones(len(P))], 1), d); a = .22 * noise(P, .07, 21) + .16 * noise(P, .025, 22); d = unit(d - N * (d * N).sum(1, keepdims=True)); return d * np.cos(a)[:, None] + np.cross(N, d) * np.sin(a)[:, None]

def tips(P, N): d = saddle(P); q = rng.random(len(P)); return np.where(q < d * 1.15 - .15, 2, np.where(q < d * 1.6 + .10, 1, 0))   # which row a leaf takes
def eared(f, z, x): return (z > 93.4 - .55 * x) & (z > 89.6) & (f > 48)
def ear(P): f, z, x = at(P); v = ((z - 88.5) / 8.2).clip(0, 1); mid = 6.4 + .42 * (z - 88.5); half = 3.8 * (1 - v ** 2.1) ** .72; return v, (x - mid) / np.maximum(half, .4)   # how high in the ear (0 to 1), and from its inner edge (-1) to its outer one (1)
def crown(P): f, z, x = at(P); return ~eared(f, z, x) * soft(f, 50, 55) * soft(z, 84.6, 86.6) * soft(68 - f, 0, 4)   # the grizzled top of the head
def grizzle(P, N): return np.where(rng.random(len(P)) < crown(P) * .55, 1, 3)
def across(P): v, u = ear(P); return .003 + .034 * soft(.92 - v, 0, .5) * soft(v, .10, .22) * soft(.95 - u, 0, 1.3) * soft(u, -.95, -.62)   # no longer than to the outer rim
def inward(P, N): f, z, x = at(P); s = np.sign(P[:, 0]); return unit(np.stack([s * (.75 + 0 * f), .25 + 0 * f, .55 + .5 * soft(z, 92, 98)], 1))   # the long hairs in the ear run out from its inner edge
def N_in(P): v, u = ear(P); return soft(1.2 - np.hypot((u - .05) / .42, (v - .30) / .26), 0, .7) * (at(P)[0] > 52.6)   # the dark hollow of the ear
def rims(P, c, e): f, z, x = at(P); c = mix(c, (128, 104, 92), e * (N_in(P)) * .5); v, u = ear(P); return mix(c, (150, 120, 92), e * soft(v, .90, 1.) * .5)
WOLF.update(unit=1., step=.5, soft=2.2, firm=(51, 57), faces=9000, coat=coat, hair=hair, flow=flow, tip=rims, furs=pelt.Banded, bare=lambda P, f, z, x: (pad(P) < 1.) | (z < 1.), nose=(78.4, 2.25), fine=-.50, groom=dict(size=4096, hairs=1500000, length=under, tip=lambda P: np.maximum(saddle(P) * .7, crown(P) * .24) * ~eared(*at(P))), almond=dict(wide=.10, fade=.14, duct=.55, tail=1.5), lips=.85, lipline=dict(half=.24, back=(66, 70.5)), inner=73.5, wet=.52, inside=(238, 231, 218), outside=(150, 106, 66), leaf=.0045, clear=2.4, low=1.3, looks={},
    zones=[dict(f=(48, 84), z=(66, 98), step=.24, faces=13000, share=2.4), dict(f=(22, 41), z=(-1, 9), step=.24, faces=2400, share=1.), dict(f=(-46, -29), z=(-1, 9), step=.24, faces=2200, share=1.)],
    jaw=[((58, 76.7, 2.2), 2.4, (71., 76.1, .8), 1.45), ((58, 76.7, 0), 2.5, (73.0, 76.2, 0), 1.45)], lip=((54, 76.2), (77.4, 76.7)), teeth=[((73.6, 78.4, 1.4), (73.9, 76.7, 1.4), .38), ((71.4, 76., 1.), (71.9, 77.9, 1.1), .34)] + [((60.5 + i * 2.6, 78.2, 2.9 - i * .24), (60.6 + i * 2.6, 77.2, 2.9 - i * .24), .32) for i in range(1, 4)],
    claws=[((37.6 - abs(d) * 1.1 / 1.8, 1.9, X + d * 1.1), (39.0 - abs(d) * 1.1 / 1.8, .8, X + d * 1.12), .36) for d in (-2.7, -.9, .9, 2.7)] + [((-31.3 - abs(d) * 1.1 / 1.65, 1.75, H + d * 1.1), (-30.0 - abs(d) * 1.1 / 1.65, .75, H + d * 1.12), .34) for d in (-2.5, -.83, .83, 2.5)],
    where=lambda f, z, x, L: (lambda head: dict(face=head, cheek=head & (L > .0108) & (f < 66), leg=(z < 40) & (f > -46.6), paw=(z < 9) & (f > -46.6), tail=f < -46.6, mane=L > .060))((f > 53) & (z > 70)), hairs=(120, .62, 1., 1.), iris=dict(size=1024, inner=(182, 138, 72), outer=(122, 84, 42), pupil=.185, edge=.68, white=(46, 33, 25), shade=.62), gum=(46, 28, 27), close=lambda P: pad(P) < 1.6, naked=lambda P: np.clip((1.02 - pad(P) + .05 * noise(P, .004, 31)) / .07, 0, 1), moves=lambda m: B.clips(m, True),
    fur=[(6600, 'trunk', .0150, .15, dict(roll=.25, row=tips, vary=.045)), (5200, 'mane', .0145, .22, dict(roll=.3, row=tips, vary=.045)), (1200, 'tail', .019, .20, dict(row=tips)), (3000, 'leg', .0075, .10, dict(steps=1, row=3)), (1500, 'paw', .0048, .09, dict(steps=1, row=3, vary=.04)), (4600, 'cheek', .0080, .42, dict(roll=.25, row=grizzle, vary=.04)), (1300, 'into', .0050, .13, dict(own=.3, row=3, vary=.04, length=across, flow=inward))])

if __name__ == '__main__':
    if 'clay' in sys.argv: B.clay(WOLF, ((90, 2, 3.4, (0, -.12, .5)), (38, 8, 3.4, (0, -.1, .5)), (0, 2, 2.6, (0, -.3, .62)), (90, 3, 1.0, (0, -.62, .86)), (35, 6, 1.0, (0, -.62, .86)), (0, 4, 1.05, (0, -.62, .86))))
    else: B.make('Wolf', WOLF, 'look' in sys.argv)
