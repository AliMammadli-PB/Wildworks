"""Rabbit and white hare, all our own since the skills' check (creature-artist: sides of the head, haunches, feet; hair-groom: fur by regions): grown and dressed by beasts.py.
They sit on long flat hind feet with a round back, the eye stands high at the side of the head under lids, the ears are cupped leaves.
Laid out in the centimetres they have in the game and brought at the end to the units WWAnimal.cpp knows them by (.029 of a metre each).
Clips: Idle, Look (up on the haunches), Eat, Run (a bound of hind feet and fore feet), Die.
Run: python Art/blender/hare.py [Rabbit] [Hare] [clay]; clay: only the grey form, to /tmp/animals. Writes Art/genesis/animals/<Name>.glb."""
import sys
import numpy as np
from math import sin, pi
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import beasts as B, animals as A
from beasts import M, at, ease, mix, noise, step
import pelt
rng = np.random.default_rng(23)

near = lambda f: f if f > 3 else 3 + (f - 3) * .88   # the hind part drawn up under the body, as a rabbit sits
def shape(ear):  # ear: how long
    toe = lambda bone, f, z, x, gap, r, l: [M(bone, (f - abs(d) * .3, z, x + d), r, (f + l - abs(d) * .5, z * .72, x + d * 1.12), r * .8, .16) for d in (-gap * 1.5, -gap * .5, gap * .5, gap * 1.5)]
    w = dict(unit=.36, step=.2, scale=100 / 2.9, soft=1.1, limb=.45, even=(-2, 13, 9, 3.), firm=(12.0, 14.6),
        joints=dict(Root=(-11, 12.5, 0), Spine=(-5, 14.5, 0), Chest=(4, 13, 0), Neck=(9.4, 14.8, 0), Head=(12.6, 18.2, 0), HeadEnd=(20.8, 17.2, 0), Jaw=(14.4, 16.6, 0), JawEnd=(19.2, 15.3, 0), Ear=(12.4, 20.8, 1.4), EarEnd=(11, 20.8 + ear, 2.8), Tail1=(-18.2, 9.6, 0), Tail2=(-19.4, 10.8, 0), Tail3=(-19.5, 12., 0), TailEnd=(-19.2, 13.2, 0),
                    Shoulder=(7.6, 13.6, 2.6), Upper=(9.8, 9.2, 3.2), Fore=(6.8, 7.2, 3.2), Hand=(8.7, 2.3, 2.6), Toe=(9.3, .9, 2.6), ToeEnd=(11.4, .6, 2.6), Thigh=(-12, 11.2, 3.2), Shank=(-4., 6.6, 5.2), Foot=(-14.4, 2.1, 4.2), HToe=(-6, .9, 4.2), HToeEnd=(-2.8, .6, 4.2)),
        body=[  # one even arch from the nape to the rump, highest over the hips; a deep soft breast
              M('Chest', (5.2, 12.2, 0), 5.9, (-2, 12.7, 0), 6.5, 2.4, (1, 1, .78)), M('Spine', (-2, 12.7, 0), 6.5, (-8.4, 13.3, 0), 7.6, 2.4, (1, 1, .80)), M('Root', (-8.4, 13.3, 0), 7.7, (-14.4, 10.0, 0), 6.5, 2.4, (1, 1, .98)), M('Chest', (6., 10.6, 0), 4.2, (8.6, 13.8, 0), 4.3, 3.4, (1, 1, 1.)), M('Chest', (8.4, 15.6, 0), 3.4, (-1, 16.2, 0), 4.5, 3, (1, 1, .9)), M('Neck', (6.8, 14.2, 0), 5., (12., 17.6, 0), 3.8, 2.6, (1, 1, .90)),
              # the head: short and deep, bowed from the brow down to a blunt nose, full cheeks, the split lip
              M('Head', (13.1, 18.5, 0), 2.75, (15.9, 18.5, 0), 2.45, 1, (1, 1, .80)), M('Head', (13.7, 16.7, 1.5), 2.6, (16.7, 16.4, 1.2), 2.0, 1.2), M('Head', (15.9, 18.3, 0), 2.6, (18.9, 17.0, 0), 1.85, 1.2, (1, 1, .86)), M('Head', (16., 19.8, 0), 1.7, (18.7, 18.0, 0), 1.25, 1.4), M('Head', (18.4, 16.2, .68), 1.0, (19.6, 16.2, .5), .88, .4), M('Head', (19.7, 17.1, 0), .72, (20.2, 16.95, 0), .55, .4, (1, .85, 1.3)), M('Head', (13.9, 19.7, 1.35), .75, (16.8, 19.6, 1.3), .5, 1.), M('Head', (20.15, 17.12, .30), .30, (19.75, 17.36, .82), .26, .22),
              M('Shoulder', (5.0, 14.2, 3.0), 3.5, (8.4, 9.6, 3.6), 3.0, 1.3, (1, 1, .86)), M('Shoulder', (3.6, 11.4, 3.4), 2.7, (6.6, 7.4, 3.4), 2.0, 1.3, (1, 1, .84)), M('Upper', (8.2, 9.2, 3.1), 2.4, (7.2, 6.6, 3.1), 1.85, 2.4, (1, 1, .9)), M('Fore', (7., 7.2, 3.15), 1.75, (8.5, 2.6, 2.65), 1.0, 1.2, (1, 1, .9)), M('Hand', (8.6, 2.5, 2.6), .98, (9.3, 1.2, 2.6), .95, .5), M('Toe', (9.2, .95, 2.6), .95, (10.4, .8, 2.6), .85, .4, (1, .9, 1.15)),
              # the haunch is the widest place, big and round down to the foot; the hind foot lies flat from the heel to the toes
              M('Thigh', (-12.2, 10.2, 4.1), 6.0, (-5.8, 7.8, 5.5), 4.2, 1.1, (1, 1, .78)), M('Thigh', (-13, 6.8, 4.2), 3.8, (-6.4, 5.4, 5.0), 3., 2, (1, 1, .8)), M('Shank', (-5, 6., 5.1), 2.3, (-13.4, 3.2, 4.3), 1.9, 1.3, (1, 1, .86)), M('Foot', (-14.3, 1.9, 4.2), 1.45, (-7, 1.15, 4.2), 1.3, .6, (1, .86, 1.12)), M('HToe', (-6.6, 1.05, 4.2), 1.3, (-4.4, .9, 4.2), 1.1, .5, (1, .8, 1.15)),
              M('Tail1', (-17.8, 9.4, 0), 1.2, (-19.3, 10.8, 0), 1.5, .5), M('Tail2', (-19.3, 10.8, 0), 1.5, (-19.4, 12., 0), 1.4, .5), M('Tail3', (-19.4, 12., 0), 1.4, (-19.1, 12.8, 0), .95, .5)] + toe('Toe', 10.2, .85, 2.6, .52, .46, 1.1) + toe('HToe', -4.6, .9, 4.2, .62, .56, 1.5),
        cuts=[((20.7, 16.75, .30), .10, (20.0, 17.2, .74), .15, .1), ((20.6, 16.6, .0), .05, (19.7, 15.2, 0), .12, .12)],
        eye=dict(at=(15.2, 18.9, .3), look=(.26, .10, .96), gaze=(.34, .02, .94), r=.70, wide=57, up=53, low=49, tilt=8, reach=2.0, sink=.66, cut=.9), ears=dict(root=(12.5, 20.2, 1.35), axis=(-.20, 1, .20), face=(.62, 0, .78), high=ear, width=3.7, wrap=(160, 66), thick=.0021, n=19, m=24, foot=.18, form=lambda v: (1 - v ** 3.6) ** .5 * (.50 + .50 * sin(pi / 2 * min(1, v / .55))), bend=.004),
        zones=[dict(f=(11., 23), z=(12, 25), step=.1, faces=9000, share=2.2), dict(f=(5.6, 13), z=(-1, 3.2), step=.1, faces=2400, share=1.), dict(f=(-17, -.4), z=(-1, 3.4), step=.11, faces=3000, share=1.)], faces=8000,
        jaw=[((14.6, 15.0, .7), 1.1, (18.2, 15.1, .2), .72), ((14.6, 14.9, 0), 1.0, (18.55, 15.2, 0), .72)], lip=((13.4, 14.2), (20.2, 15.55)), teeth=[], claws=[((11. - abs(d) * .5, .55, 2.6 + d * 1.12), (11.8 - abs(d) * .5, .18, 2.6 + d * 1.18), .11) for d in (-.78, -.26, .26, .78)] + [((-3.1 - abs(d) * .5, .6, 4.2 + d * 1.12), (-2.1 - abs(d) * .5, .2, 4.2 + d * 1.18), .13) for d in (-.93, -.31, .31, .93)],
        whiskers=[[(18.9 - .3 * (i % 4), 16.3 + .27 * (i // 4), 1.45), (18.7 + (i % 4) * .5 - .9, 16.3 + .55 * (i // 4), 3.4), (18.2 + (i % 4) * 1.2 - 2.6, 15.6 + .75 * (i // 4) - .25 * (i % 2), 5.4 - .3 * (i % 3)), (17.4 + (i % 4) * 1.6 - 3.8, 14.0 + 1.0 * (i // 4), 6.8 - .4 * (i % 3))] for i in range(12)] + [[(15.8, 20.3, 2.1), (15.4, 21.4, 3.), (14.6, 22.2, 4.2)], [(16.3, 20.2, 2.), (16.2, 21.4, 2.8), (15.8, 22.4, 3.8)]],
        almond=dict(wide=.05, fade=.09, duct=.3, tail=0), gum=(70, 44, 40), lash=.34, whisker=.007, lipline=dict(half=.12, back=(near(18.6), near(19.7))), wet=.55, clear=1.9, low=.5, lips=.5, gape=.5, leaf=.0030, swing=.018, hairs=(120, .82, 1., .9), furs=type('Coney', (pelt.Banded,), dict(black=(98, 81, 62))),
        groom=dict(size=2048, hairs=700000, length=lambda P: np.minimum(length(P), .011) * .9, tip=lambda P: ticked(P) * .45, black=(74, 60, 46), deep=.018, stray=.0005), close=lambda P: slit(P) < 2.4, naked=lambda P: np.clip((1.25 - slit(P)) / .7, 0, 1),
        bare=lambda P, f, z, x: slit(P) < .9, where=lambda f, z, x, H: (lambda head: dict(face=head, cheek=head & (H > .0062) & (f < 17.4), leg=((f > 4.6) & (z < 7.4)) | ((f < 4.6) & (z < 3.2)), tail=scut(f, z, x), mane=(f > 6.4) & (z < 16)))((f > 12.2) & (z > 14.4 + .5 * (f - 13))),
        iris=dict(size=512, inner=(112, 70, 43), outer=(66, 40, 25), pupil=.42, edge=.88, white=(36, 24, 18), shade=.35), moves=hops,
        fur=[(9000, 'trunk', .0056, .12, dict(steps=1, roll=.25, row=ticks, vary=.03)), (3600, 'mane', .0054, .13, dict(steps=1, roll=.3, row=ticks, vary=.03)), (560, 'tail', .0070, .30, dict(row=3, vary=.03)), (1900, 'leg', .0040, .10, dict(steps=1, row=3, vary=.03)), (4200, 'cheek', .0040, .13, dict(steps=1, row=3, vary=.03)), (900, 'into', .0016, .07, dict(steps=1, own=.4, row=3, flow=rimward, length=lambda P: (lambda v, u: .0022 + .0052 * B.soft(np.abs(u), .45, .9) * B.soft(1 - v, 0, .3))(*w['vu'](P))))])
    draw = lambda p: (near(p[0]), *p[1:]); w['joints'] = {k: draw(v) for k, v in w['joints'].items()}; w['claws'] = [(draw(a), draw(b), r) for a, b, r in w['claws']]
    for q in w['body']: q['a'], q['b'] = draw(q['a']), draw(q['b'])
    return w
def slit(P): f, z, x = at(P); t = ((x - .26) / .40).clip(0, 1); return np.where(f > 18.9, np.minimum(np.hypot(x - .26 - .40 * t, z - 16.74 - .30 * t - .10 * np.sin(np.pi * t)) / (.075 + .05 * t), np.minimum(np.hypot(x / .032, np.maximum(0, np.abs(z - 15.95) - .42) / .1), np.where(x < .30, np.abs(z - 16.40 - x * 1.15) / .05, 9))), 9)   # the slits of the nostrils and the split under them: below 1
def ticked(P): f, z, x = at(P); n1, n2 = noise(P, .05, 41), noise(P, .014, 42); back = np.clip((z + .8 * n1 - 11) / 6, 0, 1) * (f < 13); return np.clip(.10 + .55 * back + .35 * np.clip((f - 12.6) / 1.5, 0, 1) * np.clip((z - 18.6) / 1.2, 0, 1) + .12 * n2, 0, 1) * (z > 5)   # how many hairs have dark tips
def ticks(P, N): d = ticked(P); q = rng.random(len(P)); return np.where(q < d * .22, 2, np.where(q < d * .9, 1, 0))
def rimward(P, N): f, z, x = at(P); s = np.sign(P[:, 0]); return B.unit(np.stack([s * .35 + 0 * f, .1 + 0 * f, 1. + 0 * f], 1))
def scut(f, z, x): return (np.hypot(np.hypot((f + 16.7) / 2., (z - 11.2) / 2.4), x / 1.9) < 1) & (f < -15.2)   # the little tail
def length(P):
    f, z, x = at(P); k = lambda t: np.clip(t, 0, 1); r = np.full(len(P), .017); r = np.where(scut(f, z, x), .015, r); leg = np.maximum(k((8. - z) / 4) * (f > 4.6), k((3.8 - z) / 1.6) * (f < 4.6)); r = r * (1 - leg) + .006 * leg
    face = k((f - 10.6) / 3.4) * k((z - 12.8) / 2.4); head = .0056 + .0100 * k((16.8 - f) / 4) * k((19.6 - z) / 2) + .004 * k((15.4 - f) / 3); r = r * (1 - face) + head * face; r = r * (1 - k((f - 15.5) / 2) * .45); return np.where(z > 21.9, .0036, r)
def flow(P, N):
    f, z, x = at(P); s = np.sign(P[:, 0]); n = len(P); k = lambda t: np.clip(t, 0, 1)[:, None]; d = np.stack([s * .12, np.full(n, .95), np.full(n, -.38)], 1)
    leg = np.maximum(k((8 - z) / 2) * (f > 4.6)[:, None], k((4. - z) / 1.4) * (f < 4.6)[:, None]); d = d * (1 - leg) + np.array([0, .25, -1.]) * leg; foot = ((z < 2.4) & (f < 4.6) & (f > -11.6))[:, None]; d = np.where(foot, np.array([0, -1., -.1]), d); breast = k((f - 6.5) / 2) * k((16 - z) / 2); d = d * (1 - breast) + np.array([0, .3, -1.]) * breast; tail = scut(f, z, x)[:, None]; d = np.where(tail, np.array([0, .22, .95]), d)
    top = k((f - 12.2) / 2) * k((z - 17.2) / 1.2); d = d * (1 - top) + np.stack([s * .15, np.full(n, .95), np.full(n, .22)], 1) * top; d = np.where((z > 21.6)[:, None], np.stack([s * .23, np.full(n, .24), np.ones(n)], 1), d); a = .20 * noise(P, .03, 51) + .14 * noise(P, .010, 52); d = B.unit(d - N * (d * N).sum(1, keepdims=True)); return d * np.cos(a)[:, None] + np.cross(N, d) * np.sin(a)[:, None]
def summer(P, N):  # sandy, greyer over the back, with fine dark ticks; a soft rust at the nape, pale rings about the eyes, white below
    f, z, x = at(P); k = lambda t: np.clip(t, 0, 1); n1, n2, n3 = noise(P, .05, 1), noise(P, .016, 2), noise(P * [1, .4, 1], .0055, 3); w = .7 * n1 + .35 * n2
    c = np.tile(np.array([176, 151, 117.]), (len(P), 1)); c = mix(c, (138, 117, 88), k((z + w - 7.5) / 9) * (f < 12.5) * .9); c = mix(c, (118, 98, 74), k((z + w - 16.2) / 2.5) * (f < 11) * .5); c = c * (1 + .08 * n3 + .05 * n2)[:, None]; c = mix(c, (176, 130, 86), B.soft(2.3 - np.hypot(np.hypot(f - 9.8, z - 18.8) / 2.0, x / 2.), 0, 2.1) * .30)
    c = mix(c, (150, 122, 86), k((f - 5.5) / 3) * k((15.5 - z) / 3) * k((z - 6) / 3) * .55); c = mix(c, (182, 152, 112), k((7.5 - z) / 3) * .7); belly = k((7.4 - z + w) / 2) * k((z - 2.6) / 1.2) * k((4.2 - x) / 1.6) * k((6 - f) / 2); c = mix(c, (226, 217, 202), belly); c = mix(c, (204, 186, 158), k((2.5 - x) / .8) * (z < 7) * (f > 4.6) * .8); c = mix(c, (190, 166, 132), k((2.2 - z) / 1) * .6)
    face = k((f - 12.4) / 1.4) * k((z - 13.8) / 1); c = mix(c, (170, 143, 110), face); c = mix(c, (150, 126, 97), face * k((z - 18.8 + w) / 1.4) * .7); c = mix(c, (208, 194, 168), face * k((15.9 - z + .3 * n2) / 1.1)); ring = np.hypot(f - 15.7, z - 18.95); c = mix(c, (212, 195, 168), k((1.62 - ring + .16 * n3 + .12 * n2) / .55) * k(x - 1.2) * .75); c = mix(c, (184, 160, 124), k((f - 18.) / 1.2) * .5); c = c * (1 + .10 * n3 * face)[:, None]
    tail = 1. * scut(f, z, x); c = mix(c, (234, 229, 218), tail); c = mix(c, (92, 76, 58), tail * k(-N[:, 1] * 3)); return nose(P, c)
def nose(P, c): return mix(c, (70, 48, 42), np.clip((1.15 - slit(P)) / .4, 0, 1))
def winter(P, N):  # white with the faintest cream
    f, z, x = at(P); k = lambda t: np.clip(t, 0, 1); n1, n2 = noise(P, .06, 4), noise(P, .018, 5); c = np.tile(np.array([238, 234, 226.]), (len(P), 1)); c = mix(c, (231, 224, 210), k(.30 + .30 * n1 + .10 * n2) * k((z - 6) / 6)); c = mix(c, (222, 211, 193), k((f - 13) / 2) * k((z - 18.2 + .4 * n2) / 1.6) * .55); c = mix(c, (216, 204, 184), k((2.4 - z) / 1.5) * .5); return nose(P, c)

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

def leaf(out, rim, skin, tip, start):  # the ear: bare pink skin in the hollow with a little down on it, fur along the rim, the back as the coat; start: from which height the tip is dark
    def look(P, c, v, u, into, on):
        q = noise(P, .0045, 71); one = np.ones((len(P), 1)); k = lambda t: np.clip(t, 0, 1); back = np.array(out, float) * one * (1 + .08 * q)[:, None]; a = np.array(rim, float) * one * (1 + .05 * q)[:, None]; a = mix(a, skin, B.soft(.88 - np.abs(u) + .10 * q, 0, .34) * B.soft(1.0 - v, .02, .22) * .88); t = B.soft(v + .02 * q, start, start + .07); return mix(c, mix(np.where(into[:, None], a, back), tip, t), on * B.soft(v, .0, .12))
    return look
RABBIT = shape(7.8); RABBIT.update(coat=summer, hair=length, flow=flow, inside=(170, 142, 116), outside=(152, 128, 98), earlook=leaf((152, 128, 98), (190, 165, 134), (190, 142, 126), (104, 85, 67), .90))
HARE = shape(9.4); HARE.update(coat=winter, hair=lambda P: length(P) * 1.1, flow=flow, inside=(226, 208, 194), outside=(224, 217, 206), earlook=leaf((234, 229, 219), (238, 233, 224), (216, 176, 164), (26, 23, 21), .80), hairs=(120, .97, 1., .9), furs=type('Snow', (pelt.Banded,), dict(black=(216, 209, 198))), whisker=.006)   # black on both sides of both ears
HARE['groom'] = dict(HARE['groom'], tip=None, root=.95, deep=.009); HARE['fur'] = [(*q[:4], {**q[4], 'row': 3 if q[1] in ('leg', 'cheek', 'into') else 0}) for q in HARE['fur']]
if __name__ == '__main__':
    if 'clay' in sys.argv: B.clay(RABBIT, ((90, 2, 1.15, (0, 0, .13)), (38, 10, 1.15, (0, 0, .13)), (150, 20, 1.15, (0, 0, .12)), (90, 3, .42, (0, -.155, .19)), (35, 6, .42, (0, -.155, .19)), (0, 4, .5, (0, -.15, .18)))); sys.exit()
    for n in [a for a in sys.argv if a in ('Rabbit', 'Hare')] or ('Rabbit', 'Hare'): B.make(n, dict(Rabbit=RABBIT, Hare=HARE)[n], 'look' in sys.argv)
