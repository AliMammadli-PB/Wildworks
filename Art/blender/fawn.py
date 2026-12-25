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

def young(objs, eye, J, forward=.64):  # the finished fawn drawn younger: a short small muzzle, a round brow, large eyes and ears, thin shanks with thick knees
    soft = lambda v, a, b: ease((v - a) / (b - a)); h = np.array(eye.h, float); start = h[1] - .06; legs = [[np.array(J[f'{q}leg_L{j}'], float) for j in ('', '.001', '.002')] for q in ('Front', 'Back')]
    for o in objs:
        n = len(o.data.vertices); V = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', V); P = V.reshape(-1, 3).astype(float); side = np.where(P[:, 0] < 0, -1., 1.); P[:, 0] = np.abs(P[:, 0])
        k = soft(P[:, 1], start + .10, start - .02) * (P[:, 2] > 1.2); d = np.maximum(0, start - P[:, 1]) * (P[:, 2] > 1.2); P[:, 1] += d * (1 - forward); axis = h[2] - .22 - d * .42; g = 1 - .10 * soft(d, 0, .5); P[:, 0] *= g; P[:, 2] = axis + (P[:, 2] - axis) * g
        O = P - [0, h[1] + .10, h[2] + .27]; brow = np.exp(-(np.hypot(O[:, 0] * .8, np.hypot(O[:, 1], O[:, 2])) / .30) ** 2); P += brow[:, None] * np.array([0, -.035, .085])
        O = P - h; r = np.linalg.norm(O, axis=1); k = np.exp(-(r / .17) ** 4)[:, None]; P += O * .15 * k - np.array(eye.g, float) * .024 * k
        e = (soft(P[:, 2], h[2] + .10, h[2] + .32) * soft(P[:, 0], .20, .32) * (P[:, 1] > h[1] + .1))[:, None]; P += (P - np.array(J['Head_L.001'])) * .17 * e
        best, foot, along, which = np.full(n, 1e9), P.copy(), np.zeros(n), np.zeros(n, int)
        for i, line in enumerate(legs):
            for a, b in ((line[0], line[1]), (line[1], line[2]), (line[2], line[2] + [0, -.10, -.45])):
                t = np.clip((P - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); q = a + t[:, None] * (b - a); r = np.linalg.norm(P - q, axis=1); on = r < best; best[on] = r[on]; foot[on] = q[on]; which[on] = i
        knee = np.array([l[1][2] for l in legs])[which]; pastern = np.array([l[2][2] for l in legs])[which]; g = -.17 + .30 * np.exp(-((P[:, 2] - knee) / .20) ** 2) + .20 * np.exp(-((P[:, 2] - pastern) / .14) ** 2); g *= soft(P[:, 2], .25, -.55) * soft(P[:, 2], -2.78, -2.62); O = P - foot; O[:, 2] *= .3; P += O * g[:, None]
        P[:, 0] *= side; o.data.vertices.foreach_set('co', P.astype(np.float32).ravel()); o.data.update()

def make(look):
    old, arm, body, head, eyes, J = ready('/tmp/fawn_plain.glb', 21, LONG=LONG, DROP=2.85 * (1 - LEG) - .06, build=slight)
    eye = pelt.sockets(head, eyes, .066, (.90, -.42, .08), wide=68, up=27, low=33, tilt=8, reach=2.1, sink=.66, gaze=(.86, -.50, .04)); s, h = Skin(body), Skin(head)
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
    f.grow(s, 6400, long, (high & ~leg) * 1., fur, pelt.lie(s), width=.055, lift=.15, roll=.35, sink=.0045); f.grow(s, 1200, lambda P: np.full(len(P), .06), (high & leg) * 1., fur, pelt.lie(s), width=.04, lift=.12, steps=1, sink=.003); f.grow(h, 2200, lambda P: .032 + .03 * ease((P[:, 1] - nose - .5) / .5), ((m2[:, 1] > nose + .36) & (eye.near(m2) > 1.7)) * 1., lambda P, N: facial(P, N) * 1.13, pelt.lie(h), width=.028, lift=.09, steps=1, sink=.001)
    hair = [f.done()[0]] + pelt.balls(eye, material('FawnEyes', pelt.iris(inner=(58, 38, 24), outer=(32, 21, 14), pupil=.34, slot=1.7, edge=.84), rough=.03))
    young([body, head] + hair, eye, J)
    return whole('Fawn', arm, body, [head] + hair, FALL, look)

FALL = -.30
if __name__ == '__main__':
    look = 'look' in sys.argv; arm, o = make(look)
    if look: shot(arm, o, '/tmp/animals/Fawn.jpg', view=(1, -.25, .08), res=(720, 720), samples=14); shot(arm, o, '/tmp/animals/Fawn_run.jpg', 'Look', 40, view=(.5, -1, .1), res=(720, 720), samples=14); shot(arm, o, '/tmp/animals/Fawn_eat.jpg', 'Die', 16, view=(.9, -1, .4), res=(720, 720), samples=14)
