"""What the lower trunk of a fir in a thick wood wears: dead twigs, broken off or forked, hung with beard lichen.
  python Art/blender/trunks.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_TrunkTwigs1..3.glb
Origin: the middle of the trunk on the ground, Z up. The twigs begin well inside the wood, since no trunk stands quite straight, and are meant for a trunk of 12 to 18 cm in radius; for a thicker one the game scales X and Y. They stand between 45 and 260 cm. Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from things import *
pieces.clear()
def bark(): return once('deadtwig', lambda: ph('bark_brown_02', (1.02, .98, .92), .7, k=.92))
def beard(): return once('beard', lambda: flat('BeardLichen', (.235, .25, .145), .95))
def beard2(): return once('beard2', lambda: flat('BeardLichenOld', (.15, .165, .095), .95))
def wisp(q, foot, long, n): # strands from one place, each a narrow ribbon that turns, thinner to its tip
    v, f = [], []
    for _ in range(n):
        l = long * q.uniform(.45, 1.15); p = foot + Vector((q.gauss(0, .5), q.gauss(0, .5), 0)); a = q.uniform(0, pi); drift = Vector((q.gauss(0, .20), q.gauss(0, .20), 0)); w = q.uniform(.12, .22); m = len(v); k = 3
        for i in range(k + 1): t = i / k; s = Vector((cos(a + t * 1.4), sin(a + t * 1.4), 0)) * w * (1 - .8 * t); c = p + drift * l * t * (1.6 - t) + Vector((q.gauss(0, .14) * t * 2, q.gauss(0, .14) * t * 2, -l * t)); v += [c - s, c + s]
        f += [(m + 2 * i, m + 2 * i + 1, m + 2 * i + 3, m + 2 * i + 2) for i in range(k)]
    parts.append(mesh('wisp', v, f, beard() if q.random() < .7 else beard2(), [(.5, .5)] * (4 * len(f))))
def twig(q, foot, way, long, r, depth, lichen):
    n = 7; up = Vector((0, 0, 1)); side = way.cross(up).normalized(); p, pts = foot.copy(), [foot.copy()]; d = way.copy(); bow = q.uniform(-.05, .05)
    for i in range(n): t = i / n; d = (d + up * (-.075 + .16 * t) + side * (bow + q.gauss(0, .07)) + up * q.gauss(0, .04)).normalized(); p = p + d * long / n; pts.append(p.copy())
    snapped = q.random() < (.45 if depth else .3); pipe(pts, lambda t: r * (1 - (.45 if snapped else .82) * t), bark(), 7 if not depth else 5 if depth == 1 else 4, (.4, 14.), lumps=.22)
    if depth < 2:
        for i in range(1, n + 1):
            for s in (-1, 1):
                if q.random() > (.62 if not depth else .4) * (1 if i > 1 else .4): continue
                e = (pts[i] - pts[i - 1]).normalized(); w = (e * q.uniform(.5, 1.) + side * s * q.uniform(.6, 1.) + up * q.uniform(-.2, .12)).normalized(); twig(q, pts[i] - e * .2, w, long * q.uniform(.18, .46) * (1.15 - .5 * i / n), r * q.uniform(.34, .5), depth + 1, lichen)
    for i in range(1, n + 1):
        if q.random() < lichen * (.8 if depth else 1): wisp(q, pts[i] + Vector((0, 0, -.1)), q.uniform(3.5, 11) * (.7 if depth == 2 else 1), q.randint(2, 5))
def dress(seed, n, lichen, longest):
    q = random.Random(seed); a = q.uniform(0, 6); z = 45.
    for i in range(n):
        a += 2.4 + q.gauss(0, .35); z = 45 + 215 * ((i + q.random() * .8) / n) ** .9; l = longest * q.uniform(.25, 1.) * (.55 + .45 * z / 260)
        d = Vector((cos(a), sin(a), q.uniform(-.12, .22))).normalized(); foot = Vector((cos(a) * 2, sin(a) * 2, z)); twig(q, foot, d, l + 16, q.uniform(.55, 1.05) * (.7 + l / 110), 0, lichen)
@piece('TrunkTwigs1')
def f(): dress(3, 13, .26, 78)
@piece('TrunkTwigs2')
def f(): dress(8, 9, .16, 95)
@piece('TrunkTwigs3')
def f(): dress(21, 16, .36, 52)
if __name__ == '__main__': run(('TrunkTwigs',))
