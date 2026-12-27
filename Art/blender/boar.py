"""The wild boar, our own: a high wedge of shoulders, lower hind quarters, a long straight head with small eyes under a brow ridge, bristles pale at the tip, hairy ears.
Grown and dressed by beasts.py. Run: python Art/blender/boar.py [clay]; writes Art/genesis/animals/Boar.glb. Places: forward, up, side in centimetres."""
import sys
from math import sin, pi
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import beasts as B, pelt
from beasts import M, mix, at
from pelt import noise, unit
rng = np.random.default_rng(29); soft = B.soft
near = lambda f: f if f < 62 else 62 + (f - 62) * .88   # the face drawn in by a tenth
BOAR = dict(
    joints=dict(Root=(-46, 54, 0), Spine=(-22, 58, 0), Chest=(8, 60, 0), Neck=(36, 62, 0), Head=(54, 60, 0), HeadEnd=(95, 41, 0), Jaw=(61, 48, 0), JawEnd=(88, 37.5, 0), Ear=(53, 69, 7), EarEnd=(50, 82, 10), Tail1=(-62, 58, 0), Tail2=(-66.5, 49, 0), Tail3=(-68.5, 41, 0), TailEnd=(-69.5, 32, 0),
                Shoulder=(24, 66, 8), Upper=(35, 47, 11), Fore=(26.5, 37, 10.5), Hand=(29.5, 17.5, 10), Toe=(31, 5.5, 10), ToeEnd=(36, 2, 10), Thigh=(-46, 50, 8), Shank=(-34, 34, 10.5), Foot=(-52, 20, 9.5), HToe=(-48, 5.5, 9.5), HToeEnd=(-43, 2, 9.5)),
    body=[M('Chest', (24, 56, 0), 21.5, (-8, 54, 0), 20, 5, (1, 1, .70)), M('Chest', (27, 70, 0), 12.5, (4, 68, 0), 10, 8, (1, 1, .58)), M('Spine', (-8, 54, 0), 20, (-36, 51.8, 0), 16, 6, (1, 1, .74)), M('Root', (-34, 51.8, 0), 16.8, (-51, 50, 0), 13.2, 6, (1, 1, .82)), M('Spine', (12, 47.6, 0), 15.6, (-24, 47.4, 0), 14.8, 8, (1, 1, .84)), M('Neck', (32, 61, 0), 20.5, (52, 58.5, 0), 16.5, 6, (1, 1, .7)),
          # the head is a wedge: a third of the animal, straight from the brow to the snout, deep at the jowls
          M('Head', (55, 60, 0), 12.4, (68.5, 55.2, 0), 8.8, 4, (1, 1, .76)), M('Head', (57, 51.5, 4.2), 9, (71, 46.8, 2.8), 6., 4, (1, 1, .82)), M('Head', (69, 53, 0), 8.2, (90.5, 43.4, 0), 4.7, 3, (1, 1, .84)), M('Head', (66, 61, 0), 2.6, (91, 46.3, 0), 1.9, 2.5, (1, 1, 1.5)), M('Head', (60.5, 64.4, 5.6), 3.1, (69.5, 60.6, 5.3), 2.0, 2.), M('Head', (80.5, 43.4, 4.2), 2.1, (86, 43.6, 4.6), 1.5, 1.2), M('Head', (82.6, 43.3, 5.5), .95, (88.6, 43.2, 5.3), .75, .9), M('Head', (80, 44.6, 3.5), 2.7, (87.5, 42.2, 3.), 1.9, 1.8), M('Head', (66, 52.5, 6.2), 3.4, (74, 50.5, 5), 2.2, 3),
          B.ring('Head', (near(93.8), 41.5, 0), .46, 4.3, 3.95, 1.1, .5, .7),
          M('Shoulder', (24, 62, 8.5), 9, (35, 48, 9.8), 8.6, 6, (1, 1, .7)), M('Upper', (35, 48, 10.2), 7.8, (27.4, 38, 10.5), 5.8, 4, (1, 1, .82)), M('Upper', (24, 50, 9.6), 7, (25, 38.5, 10.4), 4, 4, (1, 1, .72)), M('Fore', (26.8, 37, 10.5), 5.2, (29., 22, 10), 3.2, 2.5, (1, 1, .85)), M('Hand', (29.2, 19.2, 10), 3.35, (29.7, 16.4, 10), 3.05, 1.5), M('Hand', (29.7, 16.4, 10), 2.75, (31, 7.6, 10), 2.75, 1.2), M('Hand', (28, 7.8, 11.8), 1.25, (26.7, 5., 12.2), .75, .6), M('Hand', (28, 7.8, 8.2), 1.25, (26.7, 5., 7.8), .75, .6),
          M('Thigh', (-45, 49, 7.2), 14.4, (-35, 36, 9.8), 7.9, 6, (1, 1, .70)), M('Thigh', (-54.5, 47.5, 6.8), 8.6, (-46.5, 33, 9.7), 4.5, 4, (1, 1, .74)), M('Shank', (-34.5, 35, 9.9), 6, (-50.5, 21.5, 9.5), 3.1, 3, (1, 1, .82)), M('Shank', (-45, 32, 9.8), 2.6, (-53.6, 22.6, 9.5), 1.6, 2.5), M('Foot', (-52, 20.4, 9.5), 3.1, (-51.2, 16.6, 9.5), 2.8, 1.5, (1.1, 1, .88)), M('Foot', (-51.2, 16.6, 9.5), 2.6, (-48.3, 7.6, 9.5), 2.6, 1.2), M('Foot', (-50.5, 8.2, 11.2), 1.25, (-51.8, 5.4, 11.6), .75, .6), M('Foot', (-50.5, 8.2, 7.8), 1.25, (-51.8, 5.4, 7.4), .75, .6),
          M('Tail1', (-60, 58, 0), 2.2, (-66.5, 49, 0), 1.3, 2), M('Tail2', (-66.5, 49, 0), 1.3, (-68.5, 41, 0), 1.1, 1), M('Tail3', (-68.5, 41, 0), 1.1, (-69.5, 34, 0), .8, 1)]
         + [q for b, f, x in (('Toe', 31, 10), ('HToe', -48.2, 9.5)) for d in (-1.45, 1.45) for q in (M(b, (f + .2, 6.4, x + d), 1.95, (f + 2.4, 2.4, x + d * 1.2), 2.05, .25), M(b, (f + 2.4, 1.6, x + d * 1.2), 1.9, (f + 5., .9, x + d * 1.02), 1.0, .25), M(b, (f - .2, 1.6, x + d * 1.2), 1.7, (f + 1.6, 1.4, x + d * 1.2), 1.9, .25))],
    cuts=[((96.2, 40.7, 1.65), .78, (92.6, 42.2, 1.5), .5, .25), ((96.4, 41.2, 1.9), .5, (94.4, 42.4, 2.3), .4, .25), ((66, 48., 9.6), .3, (91.4, 38.2, 4.), .3, .4), ((80, 47.6, 5.6), .5, (89, 44., 4.4), .5, 1.4)],
    eye=dict(at=(65.8, 58.0, 1.5), look=(.52, .16, .84), gaze=(.66, .02, .75), r=1.75, wide=60, up=33, low=27, tilt=10, reach=2.2, sink=.62), nose=(93.1, 4.6), ears=dict(root=(54.6, 67.6, 7.), axis=(-.22, 1, .50), face=(.62, .0, .78), high=14.0, width=11.5, wrap=(120, 54), thick=.005, n=21, m=24, form=lambda v: (1 - v ** 2.4) ** .72 * (1 + .22 * sin(pi * min(1, v * 1.35)))),
    zones=[dict(f=(56, 100), z=(30, 76), step=.27, faces=11000, share=2.2), dict(f=(22, 42), z=(-1, 9.4), step=.24, faces=2200, share=1.), dict(f=(-57, -38), z=(-1, 9.4), step=.24, faces=2200, share=1.)], faces=8000,
    jaw=[((62, 47.6, 4.8), 4.8, (86, 39.6, 1.6), 2.7), ((62, 47, 0), 4.4, (88, 39.4, 0), 2.9), ((80, 41.6, 3.6), 1.9, (85.4, 40.9, 4.7), 1.45)], lip=((54, 52.5), (97, 35.8)), teeth=[], tusk=[(83, 40.4, 3.4), (85.2, 41.0, 5.4), (86.8, 42.6, 6.7), (87.0, 44.9, 7.3), (85.8, 47.2, 7.3)], tusked=.74, dry=6,
    claws=[])
draw = lambda p: (near(p[0]), *p[1:])
BOAR['joints'] = {k: draw(v) for k, v in BOAR['joints'].items()}; BOAR['cuts'] = [(draw(a), ra, draw(b), rb, k) for a, ra, b, rb, k in BOAR['cuts']]; BOAR['jaw'] = [(draw(a), ra, draw(b), rb) for a, ra, b, rb in BOAR['jaw']]; BOAR['tusk'] = [draw(p) for p in BOAR['tusk']]; BOAR['lip'] = tuple(draw(p) for p in BOAR['lip'])
for q in BOAR['body']:
    if 'f' not in q: q['a'], q['b'] = draw(q['a']), draw(q['b'])
FRONT = near(93.1)   # where the bare disc of the snout begins
def snout(P): f, z, x = at(P); return FRONT + .25 * noise(P, .02, 61) - f   # below nought: the disc
def eared(f, z, x): return (z > 69.5) & (f > 45) & (x > 5.2)
def frosted(P):  # how many bristles are pale at the tip
    f, z, x = at(P); n1, n2 = noise(P, .16, 62), noise(P, .04, 63); return np.clip(.34 + .22 * n1 + .16 * n2 + .22 * soft(f, 56, 66) - .25 * soft(z, 74, 80), 0, 1) * soft(z, 28, 40) * ~eared(f, z, x)
def ticks(P, N): d = frosted(P); q = rng.random(len(P)); return np.where(q < d * .45, 2, np.where(q < d * 1.2, 1, 0))
def coat(P, N):
    f, z, x = at(P); n1, n2, n3 = noise(P, .25, 4), noise(P, .08, 5), noise(P * [1, .35, 1], .03, 6); w = 4 * n1 + 2 * n2
    c = np.tile(np.array([78, 65, 53.]), (len(P), 1)); c = mix(c, (52, 44, 38), soft(z + w, 60, 74) * (f < 60)); c = mix(c, (98, 82, 65), np.clip(.35 + .4 * n1, 0, 1) * soft(z, 36, 46) * soft(66 - z, 0, 10) * .6); c = mix(c, (34, 30, 27), soft(36 - z + w * .5, 0, 9)); c = c * (1 + .10 * n3)[:, None]
    head = soft(f, 52, 62); c = mix(c, (84, 73, 61), head); c = mix(c, (118, 104, 86), head * soft(1.4 - np.hypot((f - 73) / 9, (z - 48.5) / 3.6) + .3 * n2, 0, .8) * .55); c = mix(c, (92, 82, 70), soft(f, 64, 72) * soft(z + f * .47, 87.5, 91) * soft(4 - x, 0, 2) * .7); c = mix(c, (52, 45, 40), soft(f, 76, 88) * .6); c = mix(c, (112, 97, 80), soft(1.35 - np.hypot(f - 68.6, z - 58.) / 3.2, 0, .6) * (x > 3) * .85); c = mix(c, (30, 26, 24), soft(f, 44, 52) * soft(z, 66, 72) * .8)
    skin = np.clip(np.array([74, 58, 54]) * (1 + .22 * noise(P, .012, 8) + .12 * noise(P, .004, 9))[:, None], 0, 255); hoof = soft(5.6 - z, 0, .5); c = mix(c, (46, 40, 36), hoof); mud = soft(.9 * noise(P, .03, 68) + .5 * noise(P, .008, 69) + 1.0 * soft(np.abs(z - 4.6), 2.6, 0) + .6 * soft(1.6 - z, 0, 1.4), .35, 1.1) * soft(13 - z, 0, 7); c = mix(c, (94, 81, 65), mud * .60)   # dried mud on the edges of the hooves and up the pasterns
    return mix(c, skin, np.clip(.5 - snout(P) / .3, 0, 1))
def hair(P):
    f, z, x = at(P); r = .046 + .062 * soft(z, 68, 77) * soft(10 - x, 0, 7) * (f < 62) * (f > -40); r = r * (1 - soft(37 - z, 0, 9)) + (.012 + .010 * soft(z, 14, 32)) * soft(37 - z, 0, 9); r = np.where(f < -61.5, np.where(z < 43, .085, .016), r)
    face = soft(f, 54, 68); jowl = .012 + .052 * soft(74 - f, 0, 14) * soft(56 - z, 0, 8) + .014 * soft(70 - f, 0, 10); r = r * (1 - face) + jowl * face; r = r * (1 - soft(f, 74, 84)) + .0095 * soft(f, 74, 84); return np.where(eared(f, z, x), .014, r)
def flow(P, N):
    f, z, x = at(P); s = np.sign(P[:, 0]); n = len(P); k = lambda t: np.clip(t, 0, 1)[:, None]; d = np.stack([s * .06, np.full(n, .95), np.full(n, -.5)], 1)
    d = d * (1 - k((38 - z) / 8)) + np.array([0, .10, -1.]) * k((38 - z) / 8); crest = k((z - 70) / 6) * k((8 - x) / 4); d = d * (1 - crest) + np.stack([s * .12, np.full(n, .9), np.full(n, .42)], 1) * crest; d = np.where((f < -61.5)[:, None], np.array([0, .12, -1.]), d)
    face = k((f - 54) / 8); d = d * (1 - face) + np.stack([s * .30 * soft(x, .6, 4.) + .42 * soft(3.2 - x, 0, 2.6) * noise(P, .011, 67), np.full(n, .95), np.full(n, -.10)], 1) * face; jowl = face * k((56 - z) / 6) * k((x - 2) / 3); d = d * (1 - jowl) + np.stack([s * .55, np.full(n, .75), np.full(n, -.55)], 1) * jowl; d = np.where(eared(f, z, x)[:, None], np.stack([s * .5, np.full(n, .28), np.ones(n)], 1), d); a = .20 * noise(P, .07, 64) + .14 * noise(P, .025, 65); d = unit(d - N * (d * N).sum(1, keepdims=True)); return d * np.cos(a)[:, None] + np.cross(N, d) * np.sin(a)[:, None]
def fringe(P, N): f, z, x = at(P); s = np.sign(P[:, 0]); return unit(np.stack([s * (.75 + 0 * f), .30 + 0 * f, .75 + 0 * f], 1))
BOAR.update(unit=1., step=.5, soft=2.8, limb=.7, firm=(54, 62), coat=coat, hair=hair, flow=flow, bare=lambda P, f, z, x: (snout(P) < 0) | (z < 5.2), wet=.74, inside=(84, 70, 62), outside=(36, 31, 28), clear=2.3, low=9., gum=(58, 38, 36), lips=.8,
    almond=dict(wide=.14, fade=.12, duct=.6, tail=.4), lash=.30, close=lambda P: snout(P) < 1.5, naked=lambda P: np.clip(.5 - snout(P) / .3, 0, 1), grain=.0028, groom=dict(size=4096, hairs=1100000, length=lambda P: np.minimum(hair(P), .030) * .85, tip=lambda P: frosted(P) * (.50 - .32 * soft(at(P)[0], 58, 70)), black=(116, 100, 81), deep=.026, wide=lambda P, fine: 1.3 + .5 * noise(P, .003, 66), root=.62),
    where=lambda f, z, x, H: (lambda head: dict(face=head, cheek=head & (H > .0125) & (f < 80), leg=(z < 36) & (f > -61), tail=f < -61.5, mane=H > .066))((f > 57) & (z > 28)), hairs=(60, .50, 1.5, 1.), furs=type('Bristle', (pelt.Banded,), dict(black=(122, 106, 86))), iris=dict(size=1024, inner=(98, 61, 35), outer=(56, 34, 21), pupil=.24, edge=.72, white=(40, 28, 23), shade=.3), moves=lambda m: B.clips(m, False),
    fur=[(6400, 'trunk', .0180, .16, dict(roll=.3, row=ticks, vary=.05)), (2400, 'mane', .0170, .40, dict(row=ticks, vary=.05)), (180, 'tail', .012, .25, dict(row=0)), (1500, 'leg', .0095, .10, dict(steps=1, row=3)), (4200, 'cheek', .0105, .30, dict(row=ticks, vary=.05)), (520, 'back', .008, .22, dict(own=.3, row=0, length=lambda P: .030 + .03 * soft(at(P)[1], 74, 82), flow=fringe)), (700, 'into', .0075, .16, dict(own=.3, row=0, length=lambda P: .034 + 0 * at(P)[1], flow=fringe))])

if __name__ == '__main__':
    if 'clay' in sys.argv: B.clay(BOAR, ((90, 2, 3.8, (0, -.12, .45)), (38, 8, 3.8, (0, -.1, .45)), (0, 2, 3., (0, -.3, .5)), (90, 3, 1.35, (0, -.70, .55)), (35, 6, 1.35, (0, -.70, .55)), (0, 4, 1.4, (0, -.70, .55))))
    else: B.make('Boar', BOAR)
