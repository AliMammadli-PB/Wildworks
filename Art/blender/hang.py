"""What hangs on a trunk and can be taken from there: bast, a broken bough, a green twig, a twig with berries.
  python Art/blender/hang.py [-- names]      after Tools/fetch_ambientcg.py; writes Art/genesis/found/GX_Hang<Name>.glb.
The origin touches the bark, +X goes away from the trunk, Z is up. Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from species import *
pieces.clear()
OUTW = N.array((1., 0, 0))
def bow(L, rise, sag, n=12, side=0.): t = N.linspace(0, 1, n); return N.stack([L * t * (1 - .12 * t), side * N.sin(t * 3) + side * t, L * (rise * t - sag * t ** 2)], 1)
def twigs(f, r, m, P, R, n, long, up_=.1): # side twigs; gives their ends and ways
    ends = []; t = N.linspace(.28, .97, n); I = N.arange(len(P)) / (len(P) - 1); T = unit(N.gradient(P, axis=0))
    for k, s in enumerate(t):
        at = N.array([N.interp(s, I, P[:, a]) for a in range(3)]); d = unit(N.array([N.interp(s, I, T[:, a]) for a in range(3)])); w = unit(N.cross(d, UP)) * (1 if k % 2 else -1); L = long * r.uniform(.6, 1.1) * (1.15 - .5 * s); q = N.linspace(0, 1, 6)[:, None]; Q = at + (d * .75 + w * .8 + UP * up_ + r.normal(0, .12, 3)) * L * q - UP * L * .28 * q ** 2; tube(f, m, Q, float(N.interp(s, I, R)) * (.62 - .42 * q[:, 0]), 5, 40.); ends.append((Q, unit(Q[-1] - Q[-3])))
    return ends
@piece('HangFiber')
def _(): # bast that has come loose and hangs in strips, twisted, frayed at its ends
    r = N.random.default_rng(2); f = Net(); m = bark('Bark014', (1.35, 1.2, 1.0), .2); m.use_backface_culling = False
    for k in range(17):
        L = r.uniform(38, 74); n = 14; s = N.linspace(0, 1, n); w = r.uniform(.7, 2.2) * (1 - .75 * s ** 2.5); y = r.uniform(-5.5, 5.5); a0 = r.uniform(-.4, .4); tw = a0 + r.normal(0, 1.5) * s ** 1.5; x = 1.2 + r.uniform(2, 9) * N.sin(s * r.uniform(1.4, 3.)) * s ** .6; P = N.stack([x, y + r.normal(0, 4) * s + 1.3 * N.sin(s * 7 + k), 4 + r.uniform(-3, 6) - L * s], 1); S = N.stack([N.sin(tw), N.cos(tw), 0 * s], 1); V = N.stack([P - S * w[:, None], P + S * w[:, None]], 1).reshape(-1, 3); i = N.arange(n - 1) * 2; T = N.concatenate([N.stack([i, i + 1, i + 3], 1), N.stack([i, i + 3, i + 2], 1)]); nn = N.repeat(N.cross(S, N.array((0, 0, -1.))) + OUTW * .4, 2, 0); f.add(m, V, T, N.stack([N.tile((0., .12), n) + k * .07, N.repeat(s * L / 90, 2)], 1), nn)
        e = 5; blades(f, r, STRAW, N.repeat(P[-2:-1], e, 0), N.c_[r.normal(0, .35, (e, 2)), -N.ones(e)], r.uniform(6, 15, e), .35, P[0], .2, two=True)
    f.done()
@piece('HangBranch')
def _(): # a dead bough, snapped where it leaves the trunk, held by its last fibres
    r = N.random.default_rng(5); f = Net(); m = bark('Bark015', (1.0, .95, .88), .4); P = bow(84, -.12, .52, 16, 5.) + N.array((-3, 0, 0)); R = 2.5 * (1 - N.linspace(0, 1, 16)) ** .75 + .35; tube(f, m, P, R, 9, 45., lambda P_, th: 1 + .10 * N.sin(th * 3 + P_[:, 0][:, None] / 6)); E = twigs(f, r, m, P, R, 9, 34)
    for Q, d in E: twigs(f, r, m, Q, N.linspace(.7, .3, len(Q)), 4, 13)
    n = 22; a = r.uniform(0, 2 * pi, n); blades(f, r, STRAW, N.stack([r.uniform(-2, 1, n), 2. * N.cos(a), 2. * N.sin(a)], 1), N.c_[N.where(r.random(n) < .5, 1., -.4), r.normal(0, .5, (n, 2))], r.uniform(3, 9, n), .8, P[0], .2); f.done()
def green(seed, tones, kind, L, per, size, how): # a living twig: its leaves, and what is left for berries
    r = N.random.default_rng(seed); f = Net(); m = bark('Bark003', (.8, .72, .6)); P = bow(L, .32, .62, 12, 3.); R = .85 * (1 - N.linspace(0, 1, 12)) ** .7 + .2; tube(f, m, P, R, 6, 40.); E = twigs(f, r, m, P, R, 7, 24, .25) + [(P[6:], unit(P[-1] - P[-3]))]; mid = P.mean(0) - UP * 12
    for Q, d in E:
        t = (N.arange(per) + .8) / per; s = N.linspace(0, 1, len(Q)); at = N.stack([N.interp(t, s, Q[:, a]) for a in range(3)], 1); w = unit(N.cross(d, UP)); g = N.where(N.arange(per) % 2, 1., -1.)
        if how == 'pin': # rowan: a feather of small leaves at each knot
            for k in range(0, per, 2): e = unit(d * .5 + w * g[k // 2] * .8 + r.normal(0, .15, 3)); c = 11; j = N.arange(c); u = (j // 2 + 1) / 6; sd = unit(N.cross(e, UP)); q = at[k] + e * (size * 3.1 * u)[:, None] - UP * (size * 1.1 * u ** 2)[:, None]; leaves(f, r, (kind, tones), q, e * .6 + sd * N.where(j == c - 1, 0, N.where(j % 2, 1., -1.))[:, None] - UP * .2, N.tile(UP, (c, 1)) + r.normal(0, .15, (c, 3)), size * r.uniform(.85, 1.1, c), mid, corners=8)
        else: leaves(f, r, (kind, tones), at, d * .7 + w * g[:, None] - UP * .35 + r.normal(0, .2, (per, 3)), UP + r.normal(0, .25, (per, 3)), size * r.uniform(.75, 1.15, per), mid, corners=10)
    return r, f, m, E
@piece('HangLeaf')
def _(): green(7, FRESH, 'LeafSet014', 58, 9, 8.5, 'leaf')[1].done()
@piece('HangBerry')
def _(): # rowan
    r, f, m, E = green(9, GREEN, 'LeafSet011', 58, 4, 5.4, 'pin'); red = once('berry', lambda: flat('RowanBerry', (.50, .045, .012), .28))
    for Q, d in E[2:7:2] + E[-1:]:
        c = Q[-1] - UP * 5; n = 24; a, z = N.arange(n) * 2.4, r.uniform(-1, 1, n); p = c + N.stack([N.cos(a) * 4.2 * N.sqrt(1 - z * z * .8), N.sin(a) * 4.2 * N.sqrt(1 - z * z * .8), z * 2.4], 1) + r.normal(0, .35, (n, 3)); blades(f, r, BROWN, N.tile(Q[-1], (n, 1)), p - Q[-1], N.linalg.norm(p - Q[-1], axis=1), .25, c, .2)
        th = N.arange(6) * pi / 3; O = N.concatenate([[UP], *[N.stack([N.cos(th + q) * cos(h), N.sin(th + q) * cos(h), 0 * th + sin(h)], 1) for q, h in ((0, .5), (.5, -.5))], [-UP]]); T = [(0, 1 + k, 1 + (k + 1) % 6) for k in range(6)] + [x for k in range(6) for x in ((1 + k, 7 + k, 1 + (k + 1) % 6), (7 + k, 7 + (k + 1) % 6, 1 + (k + 1) % 6))] + [(13, 7 + (k + 1) % 6, 7 + k) for k in range(6)]; f.add(red, p[:, None] + O[None] * r.uniform(.6, .8, n)[:, None, None], T, N.zeros((n, 14, 2)), N.broadcast_to(O, (n, 14, 3)))
    f.done()

if __name__ == '__main__': run(('Hang',))
