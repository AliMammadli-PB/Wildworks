"""The fawn of the red deer, some weeks old: grown out of the CC0 doe of Cestmir Dammer (Art/oga/doe, kelgar.org) as goat.py grows the goat. All leg and ears,
short in body, neck and muzzle; a fox-red coat with rows of white spots. Bones and clips are the doe's (Idle, Look, Eat, Run, Die), faces -Y.
Run: python Art/blender/fawn.py [-- look] ; writes Art/genesis/animals/Fawn.glb; look renders /tmp/animals/Fawn*.jpg instead."""
import sys, bpy
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import animals as A, pelt
from animals import Skin, coat, material, shot
from goat import ease, ready, under, whole
LEG = 1.10
LONG = {'Backbone.002': .74, 'Backbone': .86, 'Backbone.001': .86, **{f'{p}leg_{s}{j}': LEG for p in ('Back', 'Front') for s in 'LR' for j in ('', '.001', '.002')}}

def slight(b, along, side):  # narrow in the chest and the neck, thin legs with thick joints, a round skull and large ears
    if b == 'Backbone.002': return along, side * (.86, .84, .84)
    if b.startswith('Backbone') or b == 'Hip': return along, side * (.84, 1., .82)
    if 'leg' in b: return along, side * .96
    if b.startswith('Head_'): return along * 1.16, side * 1.12
    if b == 'Head': return along * (1.12 if along[1] > 0 else .76), side * (1.18, 1.12, 1.18)
    return along, side

def make(look):
    old, arm, body, head, eyes, J = ready('/tmp/fawn_plain.glb', 21, LONG=LONG, DROP=2.85 * (1 - LEG) - .06, build=slight)
    eye = pelt.sockets(head, eyes, .066, (.90, -.42, .08), wide=66, up=42, low=36, tilt=8, reach=2.1, sink=.58, gaze=(.86, -.50, .04)); s, h = Skin(body), Skin(head)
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
        u, x, y = U(P), np.abs(P[:, 0]), P[:, 1]; c = np.tile([134., 99, 70], (len(P), 1)); c = mix(c, .55 * ease((.10 - x) / .08) * ease((u - .93) / .04), (82, 54, 36)); c = mix(c, .45 * ease((.72 - u) / .14), (166, 128, 92))
        c = mix(c, .85 * ease((-N[:, 2] - .15) / .45) * ease((u - .42) / .06), (222, 206, 182)); c = mix(c, .6 * ease((.50 - u) / .1) * ease((.35 - np.abs(N[:, 1])) / .5) * (x < .30), (204, 172, 134)); c = mix(c, .8 * ease((y - hip[1] - .55) / .14) * ease((u - .66) / .06) * (x < .34), (226, 206, 176))
        c = mix(c, .92 * dots(P) * ease((u - .60) / .05), (240, 230, 212)); return mix(c, ease((.050 - u) / .015), (34, 27, 23))
    def facial(P, N):
        c = np.tile([130., 98, 71], (len(P), 1)); t = np.clip((P[:, 1] - nose) / 1.2, 0, 1); x = np.abs(P[:, 0]); c = mix(c, .4 * ease((.12 - x) / .1) * ease((N[:, 2] + .1) / .5), (106, 74, 50)); c = mix(c, .7 * ease((-N[:, 2] - .25) / .4), (222, 204, 178)); return mix(c, .55 * ease((.24 - t) / .1), (190, 164, 134))
    facial = pelt.rimmed(eye, pelt.snout(facial, nose, h.V[h.V[:, 1].argmin(), 2], wide=.12, deep=.15))
    cb, nb = coat(s, under(s, old[0], fur), 300000, .10, lambda P: P[:, 2] < -99, paint=fur, mix=.04); ch, nh = coat(h, under(h, pelt.shrunk(old[1]), facial), 200000, .045, lambda P: (P[:, 1] < nose + .10) | (eye.near(P) < 1.2), paint=facial, mix=.02)
    mb, mh = material('FawnBody', cb, nb), material('FawnHead', ch, nh); wet = material('FawnSkin', ch, nh, rough=.4); body.data.materials.append(mb); m = head.data.materials; m[0], m[1] = mh, wet
    for p in head.data.polygons: p.material_index = 1 if p.material_index == 1 or p.center.y < nose + .10 else 0
    mid = s.V[s.T].mean(1); u = U(mid); on = ease((u - .30) / .12) * (1 - .6 * s.leg[s.T].mean(1)) + .05; m2 = h.V[h.T].mean(1)   # a soft short coat, a little longer under the belly and at the tail
    leg = s.leg[s.T].mean(1) > .5; high = u > .24; long = lambda P: .085 + .04 * ease((.72 - U(P)) / .1) + .06 * ease((P[:, 1] - hip[1] - .6) / .2) * (U(P) > .5); f = pelt.Fur('Fawn', 30, .76, .9, .95)
    f.grow(s, 6400, long, (high & ~leg) * 1., fur, pelt.lie(s), width=.055, lift=.15, roll=.35, sink=.0045); f.grow(s, 1200, lambda P: np.full(len(P), .06), (high & leg) * 1., fur, pelt.lie(s), width=.04, lift=.12, steps=1, sink=.003); f.grow(h, 2200, lambda P: .032 + .03 * ease((P[:, 1] - nose - .5) / .5), ((m2[:, 1] > nose + .36) & (eye.near(m2) > 1.7)) * 1., facial, pelt.lie(h), width=.028, lift=.09, steps=1, sink=.001)
    hair = [f.done()[0]] + pelt.balls(eye, material('FawnEyes', pelt.iris(inner=(58, 38, 24), outer=(32, 21, 14), pupil=.34, slot=1.7, edge=.84), rough=.03))
    return whole('Fawn', arm, body, [head] + hair, FALL, look)

FALL = -.30
if __name__ == '__main__':
    look = 'look' in sys.argv; arm, o = make(look)
    if look: shot(arm, o, '/tmp/animals/Fawn.jpg', view=(1, -.25, .08), res=(720, 720), samples=14); shot(arm, o, '/tmp/animals/Fawn_run.jpg', 'Look', 40, view=(.5, -1, .1), res=(720, 720), samples=14); shot(arm, o, '/tmp/animals/Fawn_eat.jpg', 'Die', 16, view=(.9, -1, .4), res=(720, 720), samples=14)
