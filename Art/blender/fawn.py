"""The fawn of the red deer, some weeks old: grown out of the CC0 doe of Cestmir Dammer (Art/oga/doe, kelgar.org) as goat.py grows the goat. All leg and ears,
short in body, neck and muzzle; a fox-red coat with rows of white spots. Bones and clips are the doe's (Idle, Look, Eat, Run, Die), faces -Y.
Run: python Art/blender/fawn.py [-- look] ; writes Art/genesis/animals/Fawn.glb; look renders /tmp/animals/Fawn*.jpg instead."""
import sys, bpy
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import animals as A
from animals import Skin, coat, locks, material, shot
from goat import ease, ready, under, whole
LEG = 1.10
LONG = {'Backbone.002': .74, 'Backbone': .86, 'Backbone.001': .86, **{f'{p}leg_{s}{j}': LEG for p in ('Back', 'Front') for s in 'LR' for j in ('', '.001', '.002')}}

def slight(b, along, side):  # narrow in the chest and the neck, thin legs with thick joints, a round skull and large ears
    if b == 'Backbone.002': return along, side * (.86, .84, .84)
    if b.startswith('Backbone') or b == 'Hip': return along, side * (.84, 1., .82)
    if 'leg' in b: return along, side * .96
    if b.startswith('Head_'): return along * 1.32, side * 1.28
    if b == 'Head': return along * (1.12 if along[1] > 0 else .84), side * (1.16, 1.12, 1.16)
    return along, side

def make(look):
    old, arm, body, head, eyes, J = ready('/tmp/fawn_plain.glb', 21, LONG=LONG, DROP=2.85 * (1 - LEG) - .06, build=slight)
    eyes.data.materials.append(material('FawnEyes', (.010, .006, .004), rough=.03)); s, h = Skin(body), Skin(head)
    for q in (s, h): q.leg = q.W[:, [i for i, n in enumerate(q.names) if 'leg' in n]].sum(1)
    lo = s.V[:, 2].min(); top = s.V[np.abs(s.V[:, 1] + .4) < .5][:, 2].max(); nose = h.V[:, 1].min(); nk, hip = J['Backbone.002'], J['Hip']; print('WW', dict(lo=lo, back=top, nose=nose, neck=nk, hip=hip))
    U = lambda P: (P[:, 2] - lo) / (top - lo)   # 0 the ground, 1 the back
    def mix(c, k, to): k = np.clip(k, 0, 1)[:, None]; return c * (1 - k) + np.array(to, float) * k
    # the spots: a dotted line on either side of the spine, looser rows below it, none on the legs
    r = np.random.default_rng(7); uv, spots = U(s.V), []
    for side in (1, -1):
        for row, (u0, gap) in enumerate(((.965, .20), (.90, .27), (.83, .29), (.765, .30), (.70, .33))):
            for y in np.arange(nk[1] - .25, hip[1] + .75, gap):
                at = np.array([u0 + r.normal(0, .006 + .004 * row), y + r.normal(0, .05) + .13 * (row % 2)]); d = np.hypot((uv - at[0]) * (top - lo), s.V[:, 1] - at[1]) + 9 * (s.V[:, 0] * side < .05) + 9 * (s.leg > .75)
                if d.min() < .15: spots.append((*s.V[d.argmin()], r.uniform(.050, .078)))
    spots = np.array(spots); print('WW spots', len(spots))
    def dots(P):
        k = np.zeros(len(P))
        for x, y, z, a in spots: k = np.maximum(k, ease((a * 1.25 - np.hypot(np.hypot(P[:, 0] - x, (P[:, 1] - y) * .8), P[:, 2] - z)) / (a * .5)))
        return k
    def fur(P, N):  # the colours of the coat, from the place alone
        u, x, y = U(P), np.abs(P[:, 0]), P[:, 1]; c = np.tile([142., 98, 63], (len(P), 1)); c = mix(c, .55 * ease((.10 - x) / .08) * ease((u - .93) / .04), (84, 50, 30)); c = mix(c, .45 * ease((.72 - u) / .14), (176, 126, 82))
        c = mix(c, .85 * ease((-N[:, 2] - .15) / .45) * ease((u - .42) / .06), (222, 206, 182)); c = mix(c, .6 * ease((.50 - u) / .1) * ease((.35 - np.abs(N[:, 1])) / .5) * (x < .30), (204, 172, 134)); c = mix(c, .8 * ease((y - hip[1] - .55) / .14) * ease((u - .66) / .06) * (x < .34), (226, 206, 176))
        c = mix(c, .92 * dots(P) * ease((u - .60) / .05), (240, 230, 212)); return mix(c, ease((.050 - u) / .015), (34, 27, 23))
    def facial(P, N):
        c = np.tile([138., 98, 66], (len(P), 1)); t = np.clip((P[:, 1] - nose) / 1.2, 0, 1); x = np.abs(P[:, 0]); c = mix(c, .4 * ease((.12 - x) / .1) * ease((N[:, 2] + .1) / .5), (112, 70, 42)); c = mix(c, .7 * ease((-N[:, 2] - .25) / .4), (222, 204, 178)); c = mix(c, .55 * ease((.24 - t) / .1), (196, 164, 128)); return mix(c, .97 * ease((.075 - (P[:, 1] - nose)) / .03), (24, 19, 18))
    cb, nb = coat(s, under(s, old[0], fur), 300000, .10, lambda P: P[:, 2] < -99, paint=fur, mix=.04); ch, nh = coat(h, under(h, old[1], facial), 170000, .05, lambda P: P[:, 1] < nose + .07, paint=facial, mix=.02)
    mb, mh = material('FawnBody', cb, nb), material('FawnHead', ch, nh); body.data.materials.append(mb); head.data.materials.append(mh)
    mid = s.V[s.T].mean(1); u = U(mid); on = ease((u - .30) / .12) * (1 - .6 * s.leg[s.T].mean(1)) + .05; m2 = h.V[h.T].mean(1)   # a soft short coat, a little longer under the belly and at the tail
    hair = [locks(s, mb, 15000, lambda P: .10 + .05 * ease((.72 - U(P)) / .1) + .06 * ease((P[:, 1] - hip[1] - .6) / .2), on, wide=.009, lie=.14, bend=False), locks(h, mh, 1800, lambda P: np.full(len(P), .07), 1. * (m2[:, 1] > nose + .6), wide=.006, lie=.14, bend=False)]
    return whole('Fawn', arm, body, [head, eyes] + hair, FALL, look)

FALL = -.30
if __name__ == '__main__':
    look = 'look' in sys.argv; arm, o = make(look)
    if look: shot(arm, o, '/tmp/animals/Fawn.jpg', view=(1, -.25, .08), res=(720, 720), samples=14); shot(arm, o, '/tmp/animals/Fawn_run.jpg', 'Look', 40, view=(.5, -1, .1), res=(720, 720), samples=14); shot(arm, o, '/tmp/animals/Fawn_eat.jpg', 'Die', 16, view=(.9, -1, .4), res=(720, 720), samples=14)
