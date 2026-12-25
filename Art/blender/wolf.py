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
    joints=dict(Root=(-34, 66, 0), Spine=(-16, 67, 0), Chest=(6, 66.5, 0), Neck=(28, 67, 0), Head=(50, 84, 0), HeadEnd=(79, 80, 0), Jaw=(57, 80.4, 0), JawEnd=(74, 76, 0), Ear=(54, 92, 5), EarEnd=(53, 102.5, 7.4), Tail1=(-44.5, 66, 0), Tail2=(-50, 54, 0), Tail3=(-52.5, 39, 0), TailEnd=(-53, 21, 0),
                Shoulder=(24, 72, 6), Upper=(36.5, 54, 9), Fore=(25, 43.5, 8.8), Hand=(27.5, 19.5, X), Toe=(29.5, 4.2, X), ToeEnd=(37.5, 2.4, X), Thigh=(-32.5, 62, 6.8), Shank=(-19.5, 43, 9.3), Foot=(-42.5, 25, H), HToe=(-38.5, 4.2, H), HToeEnd=(-30.5, 2.4, H)),
    body=[  # ribs, breast, loin, pelvis, withers, neck
        M('Chest', (20, 57.5, 0), 16.5, (0, 58.5, 0), 15, 4, (1, 1, .66)), M('Chest', (27.5, 57.5, 0), 11.5, (32, 65, 0), 10.5, 6, (1, 1, .8)), M('Spine', (0, 60, 0), 14, (-20, 63.5, 0), 10.8, 6, (1, 1, .74)), M('Root', (-20, 63.5, 0), 10.8, (-36, 64.3, 0), 10, 5, (1, 1, .84)), M('Chest', (24, 69.5, 0), 7.2, (2, 68.4, 0), 6, 6),
        M('Neck', (28, 65, 0), 15., (47.5, 80.5, 0), 11.6, 6, (1, 1, .9)), M('Neck', (35, 62, 0), 8.5, (46, 73.5, 0), 8.5, 6),
        # brain case, temples, brows, cheek bones, chewing muscles, the thick throat, the muzzle with its bridge and pads, the nose
        M('Head', (53.5, 86.4, 0), 6.6, (60.5, 86., 0), 5.4, 3), M('Head', (54, 85.4, 4.2), 4.9, (61, 85.4, 3.3), 3.4, 3), M('Head', (60.4, 88.2, 3.), 2.2, (64.2, 87.1, 2.6), 1.5, 2.6), M('Head', (55.5, 82.4, 5.2), 3.8, (62.5, 82.6, 3.7), 2.1, 3), M('Head', (54.5, 79.2, 4.2), 4.4, (62, 78.8, 2.6), 2.6, 3), M('Head', (50, 79.6, 4.4), 6, (45, 74, 4.6), 6.5, 5),
        M('Head', (64.5, 81.4, 0), 4.6, (74.4, 79.6, 0), 3.6, 3, (1, .94, .84)), M('Head', (64.5, 84.7, 0), 1.9, (75.5, 82.2, 0), 1.6, 2.), M('Head', (71.6, 78.3, 1.7), 2.1, (76.6, 78.5, 1.15), 1.9, 1.4), M('Head', (60., 77.8, 2.9), 2.2, (72, 78.2, 1.7), 2.0, 2.), M('Head', (58, 77.4, 3.7), 2.1, (66.5, 77.7, 2.8), 1.7, 1.5), M('Head', (76.6, 81.2, 0), 1.85, (78., 81., 0), 1.55, .7, (1, .95, 1.22)),
        # shoulder blade, upper arm, the triangle of muscle behind it, elbow, forearm, wrist, pastern, paw
        M('Shoulder', (24, 70, 6.4), 5.5, (35, 56, 8), 6.8, 6, (1, 1, .72)), M('Upper', (35, 55.5, 8.2), 6.3, (27, 45.5, 8.6), 5.2, 5, (1, 1, .8)), M('Upper', (23.5, 60, 7.4), 7.2, (24.5, 46, 8.7), 4.2, 5, (1, 1, .72)), M('Fore', (21.6, 45.6, 8.7), 1.7, (24, 42, 8.7), 2.4, 1.5),
        M('Fore', (25.4, 44, 8.6), 4.4, (27.7, 20, X), 2.6, 2.5, (1, 1, .88)), M('Fore', (25, 42, 8.7), 3.9, (26.2, 33, 8.5), 2.7, 4, (1, 1, .84)), M('Hand', (28., 20.8, X), 2.75, (28.2, 18.4, X), 2.65, 1.6), M('Hand', (25.1, 17.6, X), 1.15, (25.8, 16.2, X), .9, 1), M('Hand', (28.1, 18, X), 2.6, (29.7, 7.6, X), 2.6, 1.2, (1, 1, 1.05)), M('Toe', (30.2, 4.8, X), 3.2, (33, 4.2, X), 2.8, 1.2, (1, 1, 1.25)), M('Toe', (29, 1.9, X), 2., (32, 1.6, X), 2., .8),
        # thigh, its back, the fold to the flank, shank with the calf, hock, the long foot, paw
        M('Thigh', (-34, 61, 5.4), 12, (-23, 46, 8.2), 6.6, 6, (1, 1, .66)), M('Thigh', (-40, 57, 5.4), 8.2, (-33, 43, 8.2), 4.6, 5, (1, 1, .66)), M('Thigh', (-21.5, 56, 5.8), 6, (-19.5, 46.5, 7.8), 4.6, 5, (1, 1, .6)), M('Shank', (-21, 43.5, 8.5), 5.3, (-38.5, 27.5, H), 2.8, 2.5, (1, 1, .8)), M('Shank', (-31, 40, 8.4), 3.4, (-43, 27, H), 1.7, 2.5),
        M('Foot', (-42.3, 25.6, H), 2.95, (-42, 22.5, H), 2.55, 1.2, (1.1, 1, .85)), M('Foot', (-44.7, 27.6, H), 1.5, (-43.4, 23, H), 1.4, 1), M('Foot', (-42, 23, H), 2.5, (-39.2, 8, H), 2.5, 1.2, (1, 1, .95)), M('HToe', (-38.4, 4.6, H), 2.95, (-35.6, 4., H), 2.6, 1.2, (1, 1, 1.2)), M('HToe', (-39.6, 1.8, H), 1.9, (-37, 1.5, H), 1.9, .8),
        M('Tail1', (-43, 66, 0), 3.8, (-50, 54, 0), 3.7, 3), M('Tail2', (-50, 54, 0), 3.7, (-52.5, 39, 0), 3.6, .3), M('Tail3', (-52.5, 39, 0), 3.6, (-53, 24, 0), 1.5, .3)] + toes('Toe', 34.4, 4.1, X, 2.2, 1.75) + toes('HToe', -34.3, 3.9, H, 2., 1.6),
    cuts=[((79.6, 81.1, .85), .38, (77.8, 80.9, .95), .3, .15), ((79.1, 80.6, 1.35), .28, (78., 80.1, 2.3), .15, .15), ((79.6, 80., 0), .14, (78.4, 77., 0), .22, .15)],
    eye=dict(at=(60.5, 84.7, 1.3), look=(.84, .10, .53), gaze=(.91, .04, .42), r=1.45, wide=60, up=22, low=19, tilt=20, reach=2.1, sink=.76),
    ears=dict(root=(54., 88.9, 5.9), axis=(-.06, 1, .30), face=(.86, .06, .50), high=9.8, width=8.2, wrap=(112, 56), thick=.0045, form=lambda v: (1 - v ** 2.7) ** .60 * (1 - .10 * v), n=21, m=24))


# --- colours, as on the photographs: straw-pale hair with black tips on the back, a grey mask over white cheeks, tawny legs, ears and muzzle -----------------------------
soft = B.soft; BLACK = (40, 36, 33)
def pad(P): f, z, x = at(P); q = np.hypot(np.hypot((f - 78.4) / 2.2, (z - 81.2) / 1.75), x / (2.2 + .30 * (z - 81.2))); t = ((79.1 - f) / 1.1).clip(0, 1); return np.where(np.hypot(np.hypot(f - 79.1 + 1.1 * t, z - 80.6 + .5 * t), x - 1.35 - .95 * t + (x > 2.05)) < .38, np.minimum(q, .9), q)   # the nose: below 1
def saddle(P):  # how black the hair tips are: the back, a band behind the shoulder, one before it, the root and the end of the tail
    f, z, x = at(P); n1, n2, n3 = noise(P, .20, 1), noise(P, .06, 2), noise(P * [1, .4, 1.4], .028, 3); h = z + 2.6 * n1 + 1.6 * n2; back = soft(h, 63, 74) * (f < 30) * (f > -47)
    band = np.exp(-((f - 12.5 - (z - 70) * .25) / 4) ** 2) * soft(h, 55, 64) * .95 + np.exp(-((f - 35 - (z - 70) * .5) / 4.5) ** 2) * soft(h, 55, 66) * .12; pale = np.exp(-((f - 20.5 - (z - 70) * .3) / 3.6) ** 2) * soft(z, 60, 68); nape = soft(h, 78, 86) * (f > 28) * (f < 56) * .75; tail = (f < -46.6) * np.maximum(soft(34 - z + 3 * n2, 0, 7), .75 * soft(-(f + 50) * .5 + (z - 45) * .05 + n2, 0, 2.5))
    return np.clip((np.maximum(np.maximum(back, band), nape) * (1 - .7 * pale)) * (1 + .5 * n3) + .10 * n3, 0, 1) * (f > -46.6) + tail
def coat(P, N):
    f, z, x = at(P); n1, n2, n3 = noise(P, .22, 11), noise(P, .07, 12), noise(P * [1, .4, 1.4], .03, 13); w = 2.6 * n1 + 1.6 * n2; tail = f < -46.6
    c = np.tile(np.array([176, 157, 122.]), (len(P), 1)); c = mix(c, (158, 147, 126), soft(z + w, 60, 72)); c = mix(c, (188, 169, 135), soft(56 - z + w, 0, 14) * soft(f, -30, -14) * .7); c = mix(c, (174, 140, 96), soft(1 - np.hypot((f - 31) / 13, (z - 52) / 11) + .2 * n1, 0, .7) * .7)   # tawny over the upper arm
    c = mix(c, (176, 143, 100), soft(1 - np.hypot((f + 38) / 13, (z - 52) / 17) + .2 * n1, 0, .7) * .7); c = mix(c, (186, 150, 104), soft(46 - z, 0, 8) * ~tail); c = mix(c, (204, 182, 146), soft(H + 1. - x, 0, 4.5) * (z < 46) * ~tail * .6); c = mix(c, (196, 168, 126), soft(16 - z, 0, 8) * ~tail * .6)
    c = mix(c, (126, 98, 68), .55 * np.exp(-((z - 27) / 9) ** 2) * (f > 0) * soft(f - 26.5, 0, 2.5) * (x > 6))   # the dark stripe down the front of the forearm
    c = mix(c, (170, 146, 110), 1. * tail); neck = soft(f, 30, 44) * (f < 60); c = mix(c, (190, 176, 146), neck * .8); c = mix(c, (190, 176, 148), soft((f - 40) * .7 + 66 - z + w, 0, 12) * neck * .8)
    head = soft(f, 47, 56); mask = 83.6 + .16 * (f - 66).clip(-20, 0) - .30 * (f - 66).clip(0) - .9 * (x - 5.2).clip(0) * (f < 63) + .5 * n2 + .5 * n3   # above this line the grey mask, below it white cheeks and lips
    n4 = noise(P * [1, .5, 1.], .011, 14); c = mix(c, np.array([112, 102, 87.]) , head * soft(z, mask - .5, mask + 1.1)); c = c * (1 + .13 * n4 * head)[:, None]; c = mix(c, (84, 77, 67), head * soft(z + 1.2 * n2, 88.2, 91.5) * .75); c = mix(c, (204, 195, 177), soft(f, 53, 60) * soft(mask - z, -.1, 1.5)); c = mix(c, (170, 154, 130), soft(n2 + .5 * n4, .0, .9) * soft(f, 50, 56) * soft(66 - f, 0, 4) * soft(mask - z, 0, 1.5) * .5); c = mix(c, (128, 116, 98), soft(1 - np.hypot((f - 53) / 5.5, (z - 79) / 7) + .25 * n1 + .2 * n2, 0, .5) * soft(x, 6.4, 8.6) * .8)   # the grey outer cheek
    c = mix(c, (106, 86, 66), soft(f, 64.5, 69) * soft(z, mask, mask + .7) * .85); c = mix(c, (142, 102, 68), soft(1.2 - np.hypot((f - 67.2) / 3., (z - 84.) / 1.4), 0, 1.) * .62); c = mix(c, (74, 62, 54), soft(f, 72.5, 77) * soft(z, 80.8, 82.4) * .75)   # the bridge, rust before the eyes, dark towards the nose
    c = mix(c, (178, 156, 122), soft(1.25 - np.hypot((f - 63.9) / 2.0, (z - 87.9) / 1.0), 0, .8) * soft(x, 1.6, 2.6) * .85); c = mix(c, (182, 164, 134), soft(1.2 - np.hypot((f - 64.4) / 2.6, (z - 83.) / 1.0), 0, .7) * soft(x, 3, 4) * .8)   # pale spots over and under the eye
    c = mix(c, (66, 58, 50), np.exp(-(x / .45) ** 2) * soft(z, 88, 90.) * (f > 52) * .5); dots = np.exp(-((((f - 70) % 1.5) - .75) / .22) ** 2 - (((z - 77.4 + (f - 70) * .1) % 1.0 - .5) / .16) ** 2) * soft(f, 69, 71) * soft(77 - f, 0, 1) * (z > 77) * (z < 80.4); c = mix(c, (96, 84, 74), dots * .55)   # the furrow, the roots of the whiskers
    c = mix(c, BLACK, .30 * saddle(P) * (1 - soft(f, 56, 60))); return mix(c, (20, 18, 18), (1.06 - pad(P)) / .1)
def under(P): return np.where(at(P)[2] * 0 + pad(P) < 1.1, .004, np.minimum(hair(P), .030)) * .8   # the hairs painted on the skin
def hair(P):  # how long, in metres
    f, z, x = at(P); r = .046 + .010 * soft(z, 66, 74); r = r + .036 * np.exp(-((f - 40) / 13) ** 2) * soft(z, 48, 58); r = r + .016 * soft(56 - z, 0, 10) * (f < 24) * (f > -26); r = r + .020 * soft(-f - 37, 0, 5) * (z > 36); r = np.where(f < -46.6, .078, r)
    leg = np.maximum(soft(48 - z, 0, 16), np.maximum(soft(60 - z, 0, 16) * soft(-f, 14, 22), soft(56 - z, 0, 14) * soft(x, 7.5, 10) * soft(f, 16, 22) * soft(40 - f, 0, 4))) * (f > -46.6); r = r * (1 - leg) + (.011 + .012 * soft(z, 16, 34)) * leg; head = soft(f, 47, 55); top = .0115 + .030 * soft(62 - f, 0, 11); side = .009 + .060 * soft(64 - f - .25 * (z - 80).clip(0), 0, 11); low = .012 + .040 * soft(65 - f, 0, 12); h = top + (side - top) * soft(87.5 - z, 0, 3.5) * soft(x, 2.5, 5); h = np.where(z < 77, np.maximum(h, low * soft(77 - z, 0, 1.5)), h); r = r * (1 - head) + h * head
    r = r * (1 - soft(f, 62, 67)) + .0065 * soft(f, 62, 67); return np.where((z > 93.4 - .55 * x) & (z > 89.6) & (f > 48), .008, r)
def flow(P, N):  # which way it lies
    f, z, x = at(P); s = np.sign(P[:, 0]); k = lambda t: np.clip(t, 0, 1)[:, None]; d = np.stack([s * .10, np.full(len(P), .95), np.full(len(P), -.40)], 1); go = lambda d, v, t: d * (1 - t) + np.array(v, float) * t
    d = go(d, [0, .55, -.85], k((56 - z) / 8) * k((x - 6) / 2)); d = go(d, [0, .14, -1.], k((46 - z) / 8)); d = go(d, [0, .55, -.9], k((-f - 34) / 8)); d = go(d, [0, .28, -1.], k((f - 34) / 9) * k((76 - z) / 9)); d = np.where((f < -46.6)[:, None], np.stack([s * .12, np.full(len(P), .10), np.full(len(P), -1.)], 1), d)
    cheek = k((f - 47) / 5) * k((87 - z) / 4) * k((x - 2.5) / 2); d = d * (1 - cheek) + np.stack([s * .42, np.full(len(P), .95), np.full(len(P), -.40)], 1) * cheek; top = k((f - 50) / 5) * k((z - 85.5) / 2.5); d = d * (1 - top) + np.stack([s * .22, np.full(len(P), .95), np.full(len(P), .22)], 1) * top; muzzle = k((f - 64) / 3); d = d * (1 - muzzle) + np.stack([s * .15, np.full(len(P), .95), np.full(len(P), -.18)], 1) * muzzle
    d = np.where(((z > 93.4 - .55 * x) & (z > 89.6) & (f > 48))[:, None], np.stack([s * .25, np.full(len(P), .10), np.ones(len(P))], 1), d); a = .22 * noise(P, .07, 21) + .16 * noise(P, .025, 22); d = unit(d - N * (d * N).sum(1, keepdims=True)); return d * np.cos(a)[:, None] + np.cross(N, d) * np.sin(a)[:, None]

class Agouti(pelt.Fur):
    """Fur whose hairs are banded as a wolf's: pale below, black at the tip. Rows: 0 plain, 1 half of the hairs black tipped, 2 nearly all, 3 short plain fur for face, ears and legs"""
    TONES, ROWS, W, H = 16, 4, 128, 512
    def picture(s, tones):
        import cv2
        k = 2; W, H_ = s.W * k, s.H * k; big = np.zeros((s.ROWS * s.H, s.TONES * s.W, 4), np.uint8)
        for c, tone in enumerate(tones):
            for r in range(s.ROWS):
                col = np.zeros((H_, W, 3), np.uint8); col[:] = np.clip(tone * .8, 0, 255); alpha = np.zeros((H_, W), np.uint8); locks = np.sort(rng.uniform(.12, .88, (5, 5, 5, 8)[r])) * W; tall = rng.uniform(.62, 1., len(locks)); n = 16; hairs = (46, 46, 44, 60)[r]
                for i in range(hairs * 2):
                    first = i < hairs; x0 = np.clip(rng.normal(.5, .24), .05, .95) * W; j = np.argmin(np.abs(locks - x0) + rng.uniform(0, .10, len(locks)) * W); g = locks[j]; high = tall[j] * (rng.uniform(.70, .98) if not first else rng.uniform(.45, .85)); x1 = np.clip(x0 + (g - x0) * rng.uniform(.45, .95) + rng.normal(0, .02) * W, .03 * W, .97 * W); bow = rng.normal(0, .03) * W; v0 = rng.uniform(0, .12) if i % 3 else 0
                    shade = rng.normal(.80 if first else 1.04, .13); black = not first and rng.random() < (.06, .50, .85, .05)[r]; start = rng.uniform(.42, .66); wide = rng.uniform(*((2.6, 4.2) if first else (1.6, 3.0))) * k / 2 * s.wide; old = None
                    for q in range(n + 1):
                        v = v0 + (1 - v0) * q / n; p = (x0 + (x1 - x0) * v ** 1.3 + bow * sin(pi * v), H_ - 1 - v * high * (H_ - 12))
                        if old:
                            light = s.dark + (1.05 - s.dark) * min(1, v / .35); z = tone * shade * light; t = float(soft(np.array(v), start, start + .16)) if black else 0.; z = z * (1 - t) + np.array(BLACK) * rng.uniform(.8, 1.15) * t if black else z * (1 + (.0 if r == 3 else .16) * max(0, v - .5)); z = tuple(float(e) for e in np.clip(z, 0, 255)); a, b = (tuple(int(round(e * 16)) for e in y) for y in (old, p)); w = max(1, int(round(wide * (1 - v ** 2 * .85) * min(1, .4 + v * 5)))); cv2.line(col, a, b, z, w, cv2.LINE_AA, 4); cv2.line(alpha, a, b, 255, w, cv2.LINE_AA, 4)
                        old = p
                alpha[:, :6] = alpha[:, -6:] = 0; big[r * s.H:(r + 1) * s.H, c * s.W:(c + 1) * s.W] = np.dstack([cv2.resize(col, (s.W, s.H), interpolation=cv2.INTER_AREA), cv2.resize(alpha, (s.W, s.H), interpolation=cv2.INTER_AREA)])
        return big
def tips(P, N): d = saddle(P); q = rng.random(len(P)); return np.where(q < d * 1.15 - .15, 2, np.where(q < d * 1.6 + .10, 1, 0))   # which row a leaf takes
def eared(f, z, x): return (z > 93.4 - .55 * x) & (z > 89.6) & (f > 48)
def crown(P): f, z, x = at(P); return ~eared(f, z, x) * soft(f, 50, 55) * soft(z, 84.6, 86.6) * soft(68 - f, 0, 4)   # the grizzled top of the head
def grizzle(P, N): return np.where(rng.random(len(P)) < crown(P) * .55, 1, 3)
def across(P): f, z, x = at(P); v = ((z - 88.9) / 9.6).clip(0, 1); return .003 + .0088 * soft(98.5 - z, 0, 5) * soft(z, 90., 91.5) * (5.9 + .3 * (z - 88.9) + 3.6 * (1 - v ** 2.7) ** .6 - x).clip(.5, 4.2) * soft(x - 5.9 - .3 * (z - 88.9) + 3.6 * (1 - v ** 2.7) ** .6, .5, 1.5)   # no longer than to the outer rim
def inward(P, N): f, z, x = at(P); s = np.sign(P[:, 0]); return unit(np.stack([s * (.75 + 0 * f), .25 + 0 * f, .55 + .5 * soft(z, 92, 98)], 1))   # the long hairs in the ear run out from its inner edge
def N_in(P): f, z, x = at(P); return soft(1.3 - np.hypot((x - 6.6) / 1.5, (z - 91.8) / 2.6), 0, .7) * (f > 53.2)   # the dark hollow of the ear
def rims(P, c, e): f, z, x = at(P); c = mix(c, (74, 60, 52), e * (N_in(P)) * .8); return mix(c, (72, 54, 42), e * soft(z, 95.5, 99.) * .85)
WOLF.update(unit=1., step=.5, soft=2.2, firm=(51, 57), faces=9000, coat=coat, hair=hair, flow=flow, tip=rims, furs=Agouti, bare=lambda P, f, z, x: (pad(P) < 1.) | (z < 1.), nose=(78.4, 2.25), fine=-.50, groom=dict(size=4096, hairs=1500000, length=under, tip=lambda P: np.maximum(saddle(P) * .7, crown(P) * .4)), almond=dict(wide=.10, fade=.14, duct=.55, tail=1.5), lips=.85, wet=.52, inside=(198, 182, 160), outside=(146, 108, 70), leaf=.0045, clear=2.4, low=8., looks={},
    zones=[dict(f=(48, 84), z=(66, 98), step=.24, faces=13000, share=2.4), dict(f=(22, 41), z=(-1, 9), step=.24, faces=2400, share=1.), dict(f=(-46, -29), z=(-1, 9), step=.24, faces=2200, share=1.)],
    jaw=[((58, 76.6, 2.3), 2.5, (72.3, 75.6, .9), 1.75), ((58, 76.6, 0), 2.6, (74.4, 75.8, 0), 1.9)], lip=((54, 76.2), (77.4, 76.7)), teeth=[((73.8, 77.6, 1.5), (74.3, 75.6, 1.55), .4), ((73., 75.8, 1.3), (73.6, 78., 1.4), .36)] + [((60.5 + i * 2.6, 77.6, 3.2 - i * .24), (60.6 + i * 2.6, 76.7, 3.2 - i * .24), .32) for i in range(5)],
    claws=[((38.4 - abs(d) * 1.1 / 2.1, 2.1, X + d * 1.1), (40.4 - abs(d) * 1.1 / 2.1, .6, X + d * 1.13), .45) for d in (-3.22, -1.07, 1.07, 3.22)] + [((-30.5 - abs(d) * 1.1 / 1.95, 2., H + d * 1.1), (-28.6 - abs(d) * 1.1 / 1.95, .6, H + d * 1.13), .42) for d in (-2.92, -.97, .97, 2.92)],
    where=lambda f, z, x, L: (lambda head: dict(face=head, cheek=head & (L > .0108) & (f < 66), leg=(z < 40) & (f > -46.6), tail=f < -46.6, mane=L > .060))((f > 53) & (z > 70)), hairs=(120, .62, 1., 1.), iris=dict(size=1024, inner=(182, 138, 72), outer=(122, 84, 42), pupil=.185, edge=.68, white=(46, 33, 25), shade=.62), gum=(46, 28, 27), close=lambda P: pad(P) < 1.6, naked=lambda P: np.clip((1.02 - pad(P) + .05 * noise(P, .004, 31)) / .07, 0, 1), moves=lambda m: B.clips(m, True),
    fur=[(6200, 'trunk', .0165, .15, dict(roll=.25, row=tips)), (4300, 'mane', .017, .22, dict(roll=.3, row=tips)), (1200, 'tail', .019, .20, dict(row=tips)), (2300, 'leg', .009, .10, dict(steps=1, row=3)), (4600, 'cheek', .0085, .17, dict(roll=.25, row=grizzle)), (520, 'into', .0055, .10, dict(own=.3, row=3, length=across, flow=inward))])

if __name__ == '__main__' and 'clay' in sys.argv:   # the bare form in grey, to be laid over a photograph: side, quarter, front, head
    import bpy
    from mathutils import Vector, Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; w = WOLF; grey = bpy.data.materials.new('g'); grey.use_nodes = True; grey.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.35, .33, .30, 1); grey.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .8; dark = bpy.data.materials.new('d'); dark.use_nodes = True; dark.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.02, .015, .01, 1); dark.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .1
    def put(V, F): o = pelt.mesh('m', np.stack([V[:, 2], -V[:, 0], V[:, 1]], 1) / 100, F, mat=grey); return o
    V, F = B.grown(w['body'], .55, [-62, -1.2, 0], [84, 100, 24], w['cuts']); put(V, F); V, F = B.grown([M('Jaw', a, ra, b, rb, 1.5, (1, .8, 1)) for a, ra, b, rb in w['jaw']], .3, [48, 66, 0], [80, 88, 13]); put(V, F)
    way = lambda v: np.array([v[2], -v[0], v[1]], float); bvh = pelt.tree(bpy.data.objects['m']); e = dict(w['eye']); eye = pelt.Eye(bvh, B.world(e.pop('at')), way(e.pop('look')), e.pop('r') / 100, gaze=way(e.pop('gaze')), **e); print('WW eye', (eye.h * 100).round(1))
    for side in (1, -1):
        eye.lids(side, grey, dark); eye.ball(side, dark); e = dict(w['ears']); o = pelt.ear(B.world(e.pop('root')), way(e.pop('axis')), way(e.pop('face')), e.pop('high') / 100, e.pop('width') / 100, side, e.pop('form'), **e); o.data.materials.append(grey)
    s = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); S.collection.objects.link(s); s.data.energy = 3; s.data.angle = .1; s.rotation_euler = (.75, .3, .5); wd = bpy.data.worlds.new('W'); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.55, .6, .68, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = .8
    r = S.render; r.engine = 'CYCLES'; S.cycles.samples = 12; S.cycles.use_denoising = True; r.resolution_x, r.resolution_y = 900, 640; S.view_settings.view_transform = 'Standard'; c = bpy.data.objects.new('C', bpy.data.cameras.new('C')); S.collection.objects.link(c); S.camera = c; c.data.lens = 85
    for k, (az, el, d, t) in enumerate(((90, 2, 3.4, (0, -.12, .5)), (38, 8, 3.4, (0, -.1, .5)), (0, 2, 2.6, (0, -.3, .62)), (90, 3, 1.0, (0, -.62, .86)), (35, 6, 1.0, (0, -.62, .86)), (0, 4, 1.05, (0, -.62, .86)))):
        T = Vector(t); a, b = np.radians(az), np.radians(el); c.location = T + Vector((sin(a) * np.cos(b), -np.cos(a) * np.cos(b), sin(b))) * d; c.rotation_euler = (T - c.location).to_track_quat('-Z', 'Y').to_euler(); r.filepath = f'/tmp/animals/clay_{k}.png'; bpy.ops.render.render(write_still=True)
elif __name__ == '__main__': B.make('Wolf', WOLF, 'look' in sys.argv)
