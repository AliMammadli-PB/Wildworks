"""Rabbit and white hare, all our own since the skills' check (creature-artist: sides of the head, haunches, feet; hair-groom: fur by regions): grown and dressed by beasts.py.
They sit on long flat hind feet with a round back, the eye stands high at the side of the head under lids, the ears are cupped leaves.
Laid out in the centimetres they have in the game and brought at the end to the units WWAnimal.cpp knows them by (.029 of a metre each).
Clips: Idle, Look (up on the haunches), Eat, Run (a bound of hind feet and fore feet), Die.
Run: python Art/blender/hare.py [-- look Rabbit Hare]; writes Art/genesis/animals/<Name>.glb."""
import sys
import numpy as np
from math import sin, pi
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import beasts as B, animals as A
from beasts import M, at, ease, mix, noise, step

def shape(ear, leg=1.):  # ear: how long; leg: the hare stands higher
    toe = lambda bone, f, z, x, gap, r, l: [M(bone, (f - abs(d) * .3, z, x + d), r, (f + l - abs(d) * .5, z * .72, x + d * 1.15), r * .8, .12) for d in (-gap * 1.5, -gap * .5, gap * .5, gap * 1.5)]
    return dict(unit=.36, step=.2, scale=100 / 2.9, soft=.9, firm=(12.6, 15.2),
        joints=dict(Root=(-11, 12.5, 0), Spine=(-5, 14.5, 0), Chest=(4, 13, 0), Neck=(10, 14.5, 0), Head=(13.2, 18.2, 0), HeadEnd=(21.5, 17.4, 0), Jaw=(15, 17, 0), JawEnd=(20, 15.7, 0), Ear=(12.6, 21, 1.4), EarEnd=(11, 21 + ear, 2.8), Tail1=(-18.8, 12.2, 0), Tail2=(-20.6, 13.6, 0), Tail3=(-21.4, 15, 0), TailEnd=(-21.8, 16.4, 0),
                    Shoulder=(8.2, 13.6, 2.4), Upper=(10.4, 9.2, 3), Fore=(7.2, 7.4, 3.1), Hand=(8.7, 2.3, 2.6), Toe=(9.3, .9, 2.6), ToeEnd=(11.4, .6, 2.6), Thigh=(-12, 11.6, 3), Shank=(-4.4, 7.2, 4.8), Foot=(-14.4, 2.1, 3.9), HToe=(-6, .9, 3.9), HToeEnd=(-2.8, .6, 3.9)),
        body=[M('Chest', (5.6, 12.2, 0), 4.9, (-2, 13., 0), 6., 1.6, (1, 1, .84)), M('Spine', (-2, 13., 0), 6., (-9, 12.4, 0), 7.1, 2, (1, 1, .86)), M('Root', (-9, 12.4, 0), 7.1, (-14.2, 10.6, 0), 5.9, 2, (1, 1, .9)), M('Chest', (6.4, 10.2, 0), 3.3, (8.8, 13.6, 0), 3.6, 3.4, (1, 1, 1.1)), M('Neck', (8.2, 13.8, 0), 4., (12.6, 17.4, 0), 3.1, 2.2, (1, 1, .88)),
              # the head: a long oval, bowed from the brow to the nose, full cheeks, the split lip
              M('Head', (13.4, 18.9, 0), 2.75, (16.6, 18.9, 0), 2.45, 1, (1, 1, .86)), M('Head', (14.2, 17.2, 1.1), 2.2, (17.4, 17., .8), 1.65, 1), M('Head', (16.4, 18.6, 0), 2.3, (19.9, 17.4, 0), 1.55, .9, (1, 1, .92)), M('Head', (16.6, 20., 0), 1.5, (19.6, 18.3, 0), 1.05, 1.4), M('Head', (19.2, 16.7, .62), .95, (20.3, 16.6, .45), .78, .3), M('Head', (20.6, 17.6, 0), .55, (21., 17.45, 0), .42, .3, (1, .85, 1.35)), M('Head', (14.2, 20.4, 1.35), .8, (17.6, 19.9, 1.25), .5, .8),
              M('Shoulder', (6.8, 13.2, 2.4), 3.3, (8.5, 9.7, 2.8), 2.45, 2.8, (1, 1, .8)), M('Upper', (8.7, 9.2, 2.9), 2.1, (7.5, 6.6, 3.05), 1.65, 2.4, (1, 1, .9)), M('Fore', (7.2, 7.3, 3.1), 1.6, (8.5, 2.6, 2.65), .98, 1., (1, 1, .9)), M('Hand', (8.6, 2.5, 2.6), .95, (9.3, 1.2, 2.6), .92, .5), M('Toe', (9.2, .95, 2.6), .95, (10.4, .8, 2.6), .85, .4, (1, .9, 1.15)),
              # the haunch is the widest place, the hind foot lies flat from the heel to the toes
              M('Thigh', (-12.2, 10.2, 3.3), 5.5, (-6.4, 8.2, 4.9), 3.3, 1.8, (1, 1, .72)), M('Shank', (-5, 7.3, 4.9), 2.25, (-13.4, 3., 4.), 1.2, 1.3, (1, 1, .86)), M('Foot', (-14.3, 1.9, 3.9), 1.3, (-7, 1.15, 3.9), 1.2, .6, (1, .86, 1.12)), M('HToe', (-6.6, 1.05, 3.9), 1.22, (-4.4, .9, 3.9), 1.05, .5, (1, .8, 1.15)),
              M('Tail1', (-18.2, 11.8, 0), 1.2, (-20.6, 13.6, 0), 1.5, .5), M('Tail2', (-20.6, 13.6, 0), 1.5, (-21.4, 15, 0), 1.4, .5), M('Tail3', (-21.4, 15, 0), 1.4, (-21.7, 15.8, 0), .95, .5)] + toe('Toe', 10.2, .85, 2.6, .52, .46, 1.1) + toe('HToe', -4.6, .9, 3.9, .62, .55, 1.5),
        cuts=[((21.6, 17.35, .42), .12, (20.8, 17.55, .62), .16, .1), ((21.3, 17., .0), .05, (20.4, 15.8, 0), .12, .12), ((14.6, 19.2, 3.), .25, (17., 18.8, 2.7), .2, .7)],
        eye=dict(at=(16., 19.05, .3), look=(.24, .12, .96), gaze=(.34, .04, .94), r=.80, wide=66, up=47, low=40, tilt=8, reach=1.9, sink=.58), ears=dict(root=(12.9, 20.4, 1.25), axis=(-.24, 1, .23), face=(.66, 0, .75), high=ear, width=3.5, wrap=(150, 62), form=lambda v: (1 - v ** 3.4) ** .6 * (.58 + .42 * sin(pi / 2 * min(1, v / .45))), bend=.004),
        zones=[dict(f=(11.4, 23), z=(12, 25), step=.1, faces=9000, share=1.8), dict(f=(5.6, 13), z=(-1, 3.2), step=.1, faces=2400, share=1.), dict(f=(-17, -1), z=(-1, 3.4), step=.11, faces=3000, share=1.)], faces=8000,
        jaw=[((15.2, 16.4, .7), .95, (19.4, 15.9, .2), .62), ((15.2, 16.2, 0), .9, (19.8, 15.9, 0), .66)], lip=((14, 16.7), (21, 16.1)), teeth=[], claws=[((11. - abs(d) * .5, .55, 2.6 + d * 1.15), (11.9 - abs(d) * .5, .18, 2.6 + d * 1.2), .13) for d in (-.78, -.26, .26, .78)] + [((-3.1 - abs(d) * .5, .6, 3.9 + d * 1.15), (-2. - abs(d) * .5, .2, 3.9 + d * 1.2), .15) for d in (-.93, -.31, .31, .93)],
        whiskers=[((19.6 - .25 * (i % 3), 16.5 + .28 * (i // 3), 1.25), (19.4 + (i % 3) * 1.3 - 2.4, 15.2 + 1.35 * (i // 3) + .3 * (i % 3), 6.4 - .5 * (i % 3)), .036) for i in range(9)] + [((16.2, 20.4, 2.2), (15., 22.6, 4.6), .028), ((16.6, 20.3, 2.1), (16.4, 22.8, 4.2), .028)],
        fine=-.17, wet=.45, clear=1.45, low=.5, lips=.55, gape=.8, leaf=.0044, liner=1.12, drawn=(700000, .010), swing=.018, hairs=(30, .62, .8, 1.15),
        bare=lambda P, f, z, x: (np.hypot(np.hypot((f - 21.) / .5, (z - 17.45) / .42), x / .72) < 1) | ((np.abs(x) < .10) & (f > 20.) & (z < 17.2) & (z > 16.1)), where=lambda f, z, x, H: dict(face=(f > 13.4) & (z > 14), leg=((f > 5) & (z < 7.4)) | ((f < 5) & (z < 3.4)), tail=scut(f, z, x), mane=(f > 7) & (z < 16)),
        iris=dict(inner=(82, 52, 31), outer=(48, 29, 17), pupil=.46, edge=.80), moves=hops,
        fur=[(4600, 'trunk', .0105, .16, dict(roll=.35)), (1300, 'mane', .010, .15, dict(roll=.4)), (420, 'tail', .011, .45, {}), (1500, 'leg', .0065, .14, dict(steps=1)), (2600, 'face', .0050, .15, dict(steps=1)), (620, 'back', .0050, .10, dict(steps=1, own=.8)), (260, 'into', .0045, .15, dict(steps=1, own=.8))])

def scut(f, z, x): return (np.hypot(np.hypot((f + 20.9) / 2.2, (z - 14.4) / 2.5), x / 1.9) < 1) & (z + f * .55 > 1.7)   # the little tail
def length(P):
    f, z, x = at(P); r = np.full(len(P), .018); r = np.where(scut(f, z, x), .020, r); leg = np.maximum(np.clip((7.6 - z) / 2, 0, 1) * (f > 5), np.clip((4 - z) / 1.2, 0, 1) * (f < 5)); r = r * (1 - leg) + .007 * leg; r = r * (1 - .5 * np.clip((11.5 - z) / 3, 0, 1) * (f > 5)); face = np.clip((f - 12.8) / 2, 0, 1) * (z > 14); r = r * (1 - face) + np.clip(.011 - (f - 15) * .0011, .0035, .011) * face; return np.where(z > 21.8, .0045, r)
def flow(P, N):
    f, z, x = at(P); s = np.sign(P[:, 0]); n = len(P); k = lambda t: np.clip(t, 0, 1)[:, None]; d = np.stack([s * .12, np.full(n, .95), np.full(n, -.38)], 1)
    leg = np.maximum(k((8 - z) / 2) * (f > 5)[:, None], k((4.4 - z) / 1.4) * (f < 5)[:, None]); d = d * (1 - leg) + np.array([0, .25, -1.]) * leg; foot = ((z < 2.6) & (f < 5) & (f > -14))[:, None]; d = np.where(foot, np.array([0, -1., -.1]), d); breast = k((f - 7.5) / 2) * k((16 - z) / 2); d = d * (1 - breast) + np.array([0, .3, -1.]) * breast; tail = scut(f, z, x)[:, None]; d = np.where(tail, np.array([0, .55, .75]), d)
    top = k((f - 12.6) / 2) * k((z - 17.4) / 1.2); d = d * (1 - top) + np.stack([s * .15, np.full(n, .95), np.full(n, .22)], 1) * top; return np.where((z > 21.6)[:, None], np.stack([s * .23, np.full(n, .24), np.ones(n)], 1), d)
def summer(P, N):  # grey-brown with dark ticks, rust at the nape, pale rings about the eyes, white below
    f, z, x = at(P); n1, n2, n3 = noise(P, .07, 1), noise(P, .02, 2), noise(P * [1, .4, 1], .0055, 3); w = .5 * n1 + .3 * n2
    c = np.tile(np.array([138, 116, 90.]), (len(P), 1)); c = mix(c, (98, 79, 60), (z + w - 13.6) / 3 * (f < 13)); c = mix(c, (66, 54, 43), np.clip(n3 * .6 - .12, 0, .26) * (z > 8)); c = mix(c, (158, 132, 100), np.clip(-n3 * 1.1 - .3, 0, .45)); c = mix(c, (146, 104, 68), np.clip(1.5 - np.hypot(f - 9.6, z - 17.6) / 2.2, 0, 1) * .65); c = mix(c, (150, 127, 100), np.clip((f - 6.5) / 3, 0, 1) * np.clip((15.5 - z) / 3, 0, 1) * .75)
    c = mix(c, (150, 122, 90), np.clip((8 - z) / 3, 0, 1) * .8); belly = np.clip((8.2 - z + w) / 1.6, 0, 1) * np.clip((z - 5.6) / 1.2, 0, 1) * np.clip((4.4 - x) / 1.4, 0, 1) * np.clip((9 - f) / 2, 0, 1); c = mix(c, (222, 212, 196), belly); c = mix(c, (190, 168, 138), np.clip((2.4 - x) / .6, 0, 1) * (z < 7) * (f > 5)); c = mix(c, (176, 150, 116), np.clip((2.2 - z) / 1, 0, 1))
    face = np.clip((f - 13) / 1.2, 0, 1) * (z > 14); c = mix(c, (134, 113, 89), face); c = mix(c, (108, 90, 70), face * np.clip((z - 19.4 + w) / 1, 0, 1) * .7); c = mix(c, (212, 200, 182), face * np.clip((16.7 - z + .4 * n2) / 1.1, 0, 1)); c = mix(c, (196, 180, 154), np.clip(1.5 - np.hypot(f - 16.3, (z - 19.2) * 1.05) / 1.35, 0, 1) * (x > 1.6) * .85); c = mix(c, (190, 172, 146), np.clip((f - 19.3) / .7, 0, 1) * np.clip((17.6 - z) / .6, 0, 1))
    tail = scut(f, z, x); c = mix(c, (232, 226, 214), 1. * tail); c = mix(c, (74, 60, 48), 1. * tail * (N[:, 1] < -.1)); return nose(P, c)
def nose(P, c): f, z, x = at(P); c = mix(c, (134, 92, 82), (1.12 - np.hypot(np.hypot((f - 21.) / .5, (z - 17.45) / .42), x / .72)) / .12); return mix(c, (88, 58, 52), np.clip((.12 - x) / .05, 0, 1) * (f > 20.) * (z < 17.1) * (z > 16.1))
def winter(P, N):  # white with a breath of grey and cream, the ears tipped black
    f, z, x = at(P); n1, n2, n3 = noise(P, .08, 4), noise(P, .02, 5), noise(P * [1, .4, 1], .01, 6); c = np.tile(np.array([228, 224, 216.]), (len(P), 1)); c = mix(c, (198, 188, 172), np.clip(.25 + .3 * n1 + .1 * n3, 0, .5) * np.clip((z - 9) / 5, 0, 1)); c = mix(c, (176, 160, 138), np.clip((f - 13) / 1.5, 0, 1) * np.clip((z - 18.6 + .4 * n2) / 1.2, 0, 1) * .55); c = mix(c, (214, 200, 178), np.clip((2.4 - z) / 1.5, 0, 1) * .6); return nose(P, c)

def hops(m):
    S = lambda t, k=1, p=0.: sin(2 * pi * (k * t + p)); half = 4.7; z = m.J['Root'][1]; H = (0, 0, 0)
    m.clip('Idle', 4, lambda t: dict(move=(0, .07 * S(t, 7)), chest=.012 * S(t, 7, .1), neck=.03 * S(t, 1, .2), head=-.03 * S(t, 1, .15), jaw=.03 * max(0, S(t, 14)) * (S(t, 1) > 0), yaw=.10 * S(t, 1, .4), ears=-.10 + .25 * max(0, S(t, 1, .35)) ** 10))
    def look(t):  # up on the haunches with the fore paws hanging, turns its head, comes down
        k = ease(t, (0, 0), (.14, 1), (.86, 1), (1, 0)); turn = ease(t, (0, 0), (.2, .0), (.32, .6), (.48, .6), (.64, -.65), (.8, -.6), (.88, 0), (1, 0)); hang = (-6.2 * k, 11.2 * k, -1.05 * k); return dict(move=(-1.2 * k, .6 * k + .05 * S(t, 9)), pitch=.72 * k, chest=.12 * k, neck=.05 * k, head=-.80 * k, yaw=turn, neckyaw=.35 * turn, jaw=.03 * max(0, S(t, 14)), ears=.12 * k + .08 * S(t, 3) * k, feet=[hang, hang, H, H])
    m.clip('Look', 4, look)
    d = lambda t: ease(t, (0, 0), (.12, 1), (.88, 1), (1, 0)); m.clip('Eat', 4, lambda t: dict(move=(0, -.6 * d(t)), pitch=-.05 * d(t), neck=-.62 * d(t) + .03 * S(t, 5) * d(t), head=.10 * d(t), jaw=.12 * max(0, S(t, 20)) * d(t), ears=-.2 * d(t)))
    def run(t):
        on = lambda p, duty, reach, lift, curl, ahead: (lambda q: (q[0] + ahead, q[1], q[2]))(step(t, p, duty, reach, lift, curl)); return dict(move=(1.2 * S(t, 1, .1), 3. + 2.2 * S(t, 1, -.12)), pitch=.16 * S(t, 1, .06), spine=-.06 + .30 * S(t, 1, -.13), chest=.16 * S(t, 1, -.13), neck=-.10 - .18 * S(t, 1, -.02), head=.12 - .10 * S(t, 1, -.1), ears=-.75 + .12 * S(t, 1, .3), tail=(-.3, -.2, 0), feet=[on(.50, .17, 20, 5.5, 1.1, -1.), on(.58, .17, 20, 5.5, 1.1, 0.), on(.0, .23, 27, 2.2, .1, 4.), on(.03, .23, 27, 2.2, .1, 3.5)])
    m.clip('Run', .4, run)
    def die(t):
        k = ease(t, (0, 0), (.62, 1)); q = ease(t, (0, 0), (.3, 1)); leg = lambda i: (lambda u: [-.1 * k, .4 * u * k + .4 * q * (1 - k), -.35 * u * k, -.4 * k, -.4 * k, -.35 * u * k, .45 * k, .5 * u * k, -.3 * k])(.6 + .4 * i); return dict(move=(1.5 * k, -(z - half) * ease(t, (0, 0), (.25, .1), (.6, 1)) + .4 * sin(pi * min(1, max(0, (t - .62) / .2)))), roll=1.5 * ease(t, (0, 0), (.12, .1), (.6, 1)), spine=.18 * k, neck=-.1 * k, head=.25 * k, jaw=.10 * k, ears=-.5 * k, limp=[leg(0), leg(1)])
    m.clip('Die', .9, die)

def tip(P, c, ear): return mix(c, (22, 19, 18), np.clip((at(P)[1] - 28.1) / .6, 0, 1) * ear)   # black on both sides of both ears
RABBIT = shape(8.6); RABBIT.update(coat=summer, hair=length, flow=flow, inside=(178, 148, 130), outside=(122, 102, 80))
HARE = shape(11.2); HARE.update(coat=winter, hair=lambda P: length(P) * 1.15, flow=flow, inside=(222, 200, 186), outside=(206, 194, 178), tip=tip)
if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for n in [a for a in args if a in ('Rabbit', 'Hare')] or ('Rabbit', 'Hare'):
        arm, o = B.make(n, dict(Rabbit=RABBIT, Hare=HARE)[n], 'look' in args)
        if 'look' in args: A.shot(arm, o, f'/tmp/animals/{n}.png'); A.shot(arm, o, f'/tmp/animals/{n}_run.png', 'Run', 5, view=(1, -.35, .12))
