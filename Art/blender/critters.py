"""The small cold-blooded ones, seen from near: a common frog at rest, a rock agama at rest and at a run.
  blender -b -P Art/blender/critters.py [-- names]      writes Art/genesis/found/GX_<Name>.glb, as found.py does. Centimetres, front to +X.
Each skin is carved fine out of a field of distances, with its lids, warts and folds, and baked onto a light body (goods.py); the eyes stay bodies of their own, for they shine.
These take the place of life.py's Frog, Lizard and LizardRun. The red of the lizard's 'Flap' is 0 from the hips forward and 1 at the tail's tip. All drawn here; no picture from outside."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from goods import *
import goods
import numpy as N
from scipy.interpolate import PchipInterpolator
pieces.clear()
clip = lambda q: N.clip(q, 0, 1)
soft = lambda q: clip(q) ** 2 * (3 - 2 * clip(q))
def join(p, q, k): e = clip(.5 + .5 * (q - p) / k); return q + (p - q) * e - k * e * (1 - e) # two bodies grown together, the seam k wide
def limb(Q, a, b, r, R): a, b = N.array(a, 'f'), N.array(b, 'f'); t = clip(((Q - a) @ (b - a)) / ((b - a) @ (b - a))); return N.linalg.norm(Q - a - t[..., None] * (b - a), axis=-1) - (r + (R - r) * t)
from scipy.ndimage import gaussian_filter
def lids(D, Q, c, r, out, up, low): # the skin that closes round an eye, open in an almond. up, low: how far over and under its middle the edges stand
    c, o = N.array(c, 'f'), N.array(out, 'f'); o /= N.linalg.norm(o); q = Q - c; e = N.linalg.norm(q, axis=-1); front = q @ o; s = N.cross((0, 0, 1), o).astype('f'); s /= N.linalg.norm(s); u = N.cross(o, s).astype('f'); wide = N.sqrt(clip(1 - ((q @ s) / (r * 1.04)) ** 2)); z = q @ u
    D = join(D, e - r * 1.24, .16); rim = N.minimum(N.abs(z - up * wide), N.abs(z + low * wide)); D = D - r * .10 * N.exp(-(rim / (r * .20)) ** 2) * (front > 0) * (e < r * 1.5) # the edges are a little thicker
    cut = N.maximum(N.maximum(z - up * wide, -z - low * wide), N.maximum(e - r * 1.7, r * .1 - front)); got = -join(-N.maximum(D, -(e - r * .99)), cut, r * .10); near = clip((r * 1.9 - e) / (r * .3)) # its edge is round, not a knife's
    return got + (gaussian_filter(got, .9) - got) * near
def carved(D, lo, h, m, tris): # the body where the field is nothing
    from skimage.measure import marching_cubes
    V, F, _, _ = marching_cubes(D, 0., spacing=(h,) * 3); V = V + lo; e = V[F]
    if N.einsum('ij,ij->i', N.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), e.mean(1) - V.mean(0)).sum() < 0: F = F[:, ::-1]
    me = bpy.data.meshes.new('skin'); me.from_pydata((V * .01).tolist(), [], F.tolist()); me.materials.append(m); me.uv_layers.new(name='UVMap'); me.polygons.foreach_set('use_smooth', [True] * len(F)); o = bpy.data.objects.new('skin', me); sc.collection.objects.link(o); parts.append(o)
    b = bmesh.new(); b.from_mesh(me); seen, best = set(), [] # crumbs that hang free of the body go
    for v in b.verts:
        if v in seen: continue
        seen.add(v); line, isle = [v], [v]
        while line:
            for l in line.pop().link_edges:
                for w in l.verts:
                    if w not in seen: seen.add(w); line.append(w); isle.append(w)
        if len(isle) > len(best): best = isle
    keep = set(best); bmesh.ops.delete(b, geom=[w for w in b.verts if w not in keep], context='VERTS'); b.to_mesh(me); b.free(); o['tris'] = tris; me.update()
    v = N.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); n = N.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', n); return o, v.reshape(-1, 3) * 100, n.reshape(-1, 3)
class Paint: # colours laid on the points of the fine body, linear
    def __init__(s, v, c): s.c = N.tile(N.array(c, float), (len(v), 1))
    def put(s, k, to): k = clip(k)[:, None]; s.c = s.c * (1 - k) + N.array(to) * k
def field(v, size, seed): # slow noise on points, about -1..1
    o = Vector((seed * 7.1, seed * 3.3, seed * 1.7)); return N.array([noise.noise(Vector(p) / size + o) for p in v])
def tone(g): n = g.new('Attribute', attribute_name='tone'); return n.outputs['Vector']
def eyeball(name, c, r, colour, k, seg=(18, 12)): return lump(lambda d: Vector(c) + d * r, once(name, lambda: flat(name, colour, k)), seg)
def finish(name, size, eyes, slot=None): # bake the skin, then the eyes lie down beside it
    goods.bake(name, size, reach=.10, margin=.002); parts[0].data.materials[0].name = 'GX_' + (slot or name); eyes()

# ---- a common frog, eight centimetres long
def frogskin(g):
    c = tone(g); wart, belly, wet_ = g.attr('kind'); a, b, f = g.fog(1.3, 6, .62), g.fog(.35, 6, .66, off=5.), g.fog(.09, 4, .7); grain = g.cells(.085, warp=.4); net = g.cells(.16, 'DISTANCE_TO_EDGE', .5)
    c = g.mix(g.mul(g.ramp(b, .45, .70), .40), c, g.hue(c, 1.05, .55)); c = g.mix(g.mul(g.ramp(a, .50, .72), .30), c, (.150, .105, .040)); c = g.mix(g.mul(g.ramp(f, .52, .72), .30), c, g.hue(c, .9, 1.6)); c = g.mix(g.mul(wart, .45), c, g.mix(f, (.19, .125, .050), (.10, .062, .026))); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(.35), .25, .9)), .55), c, (.022, .015, .008))
    r = g.mix(g.ramp(g.fog(.8, 6, .7, off=11.), .50, .68), g.ramp(b, .3, .7, .74, .60), .46); r = g.mix(g.mul(belly, .6), r, .46); rough_ = g.sub(1, g.mul(belly, .55)); return c, r, 0., g.mul(rough_, g.add(g.mul(g.sub(1, g.ramp(grain, .1, .55)), .009), g.add(g.mul(g.ramp(net, 0., .10), .002), g.mul(f, .005))))
@piece('Frog')
def f():
    h = .05; lo = N.array([-4.2, -4.4, -.25], 'f'); X, Y, Z = N.meshgrid(*[N.arange(a, b, h, 'f') for a, b in zip(lo, (4.4, 4.4, 4.4))], indexing='ij'); Q = N.stack([X, N.abs(Y), Z], -1); a = N.abs(Y)
    def egg(c, r, tilt=0.): q = Q - N.array(c, 'f'); x, z = q[..., 0] * cos(tilt) + q[..., 2] * sin(tilt), -q[..., 0] * sin(tilt) + q[..., 2] * cos(tilt); q = N.stack([x, q[..., 1], z], -1) / N.array(r, 'f'); return (N.linalg.norm(q, axis=-1) - 1) * min(r)
    D = egg((-.5, 0, 1.75), (2.75, 1.6, 1.15), .30); D = join(D, egg((-.75, 0, 2.45), (1.45, .85, .72), .1), .7); D = join(D, egg((1.75, 0, 2.50), (1.95, 1.42, .74), .13), .6); D = join(D, egg((2.0, 0, 2.15), (1.74, 1.33, .52), .05), .4)
    D = join(D, egg((-1.55, .42, 2.62), (.55, .20, .24), .55), .35) # the hump where the hips stand up
    leg = join(limb(Q, (-2.3, .8, 1.35), (.35, 2.35, 1.35), .80, .52), limb(Q, (.35, 2.4, 1.15), (-2.35, 1.95, .55), .47, .27), .12); D = join(D, leg, .20); D = join(D, limb(Q, (-2.35, 1.95, .4), (-.5, 2.75, .2), .26, .17), .16)
    toes = [((.55, 2.6, .02), .085), ((.95, 3.05, .02), .08), ((1.0, 3.5, .02), .08), ((.4, 3.85, .02), .075), ((-.3, 3.7, .02), .07)]; root = N.array((-.55, 2.8, .14))
    for e, w in toes: m_ = (root + N.array(e)) / 2 + N.array((0, 0, .07)); D = join(D, limb(Q, root, m_, .13, w), .10); D = join(D, limb(Q, m_, e, w, w * .72), .04); D = join(D, N.linalg.norm(Q - m_.astype('f'), axis=-1) - w * 1.18, .04)
    for (p, _), (q, _) in zip(toes, toes[1:]): # the web between them, thin and drawn in at its edge
        A, B, C = root[:2], N.array(p[:2]), N.array(q[:2]); M = N.array([B - A, C - A]).T; uv = N.stack([X - A[0], a - A[1]], -1) @ N.linalg.inv(M).T.astype('f'); s = uv.sum(-1); far = .72 - .9 * uv[..., 0].clip(0) * uv[..., 1].clip(0); in_ = N.minimum(N.minimum(uv[..., 0], uv[..., 1]), far - s) * .8; D = join(D, N.maximum(N.abs(Z - .055) - .035, -in_), .05)
    D = join(D, limb(Q, (1.2, 1.1, 1.7), (.95, 2.05, .95), .50, .33), .35); D = join(D, limb(Q, (.95, 2.05, .95), (2.05, 1.95, .25), .33, .19), .12)
    for e in ((2.95, 1.55, .03), (3.0, 2.05, .03), (2.75, 2.5, .03), (2.2, 2.75, .03)): r_ = N.array((2.1, 1.97, .18)); m_ = (r_ + N.array(e)) / 2 + N.array((0, 0, .06)); D = join(D, limb(Q, r_, m_, .12, .075), .08); D = join(D, limb(Q, m_, e, .075, .055), .03); D = join(D, N.linalg.norm(Q - N.array(e, 'f') - N.array((0, 0, .02), 'f'), axis=-1) - .078, .03)
    lip = Z - 2.28 + .10 * (X - 1.9) - .05 * N.cos(X * 1.6); D += .070 * N.exp(-(lip / .03) ** 2) * clip((X - .95) / .35) * (Z > 1.8); D -= .015 * N.exp(-((lip - .10) / .06) ** 2) * clip((X - 1.0) / .4) # the mouth's long line, the lip over it
    fold = N.exp(-((a - .98 - .10 * N.sin(X)) / .11) ** 2) * (Z > 2.0) * clip((1.2 - X) / .4) * clip((X + 2.9) / .6); D -= .085 * fold; D += .07 * N.exp(-(N.hypot(X - 3.38, a - .40) / .07) ** 2) * (Z > 2.3)
    ear = N.hypot(X - .92, Z - 2.62); D += (.045 * N.exp(-((ear - .25) / .045) ** 2) - .012 * N.exp(-(ear / .16) ** 2)) * (a > .8)
    EYE, r = (1.92, 1.02, 2.98), .37; D = lids(D, Q, EYE, r, (.25, .88, .22), .185, .27)
    rng = N.random.default_rng(7); W = [] # warts: single on the back and the thighs, smaller towards the flanks, fine ones on the head
    for _ in range(2200):
        p = N.array([rng.uniform(-3.1, 3.1), rng.uniform(-2.7, 2.7), 0.]); i, j = int((p[0] - lo[0]) / h), int((p[1] - lo[1]) / h); col = D[i, j]; k = N.nonzero(col < 0)[0]
        if not len(k): continue
        p[2] = lo[2] + k[-1] * h; s = rng.choice([.045, .06, .08, .105], p=[.42, .32, .18, .08]) * (1 if abs(p[1]) < 1.3 else .8)
        if p[0] > 1.3: s = rng.choice([.034, .044, .055]) # fine ones on the head
        if p[2] < 1.1 or math.hypot(p[0] - EYE[0], abs(p[1]) - EYE[1]) < .62 or any(math.dist(p, q) < (s + t) * 1.9 for q, t in W): continue
        W.append((p, s)); I = tuple(slice(max(0, int((c - l) / h) - 5), int((c - l) / h) + 6) for c, l in zip(p, lo)); q = N.stack([X[I], Y[I], Z[I]], -1) - p.astype('f'); D[I] = join(D[I], N.linalg.norm(q, axis=-1) - s, .06)
        if len(W) > 300: break
    m = stuff('frogskin', frogskin, 0); o, v, nrm = carved(D, lo, h, m, 7400); x, y, z = v[:, 0], N.abs(v[:, 1]), v[:, 2]; nz = nrm[:, 2]; n1, n2_, n3 = field(v, .9, 1), field(v, .35, 2), field(v, .16, 3); P = Paint(v, (.094, .062, .025)); P.put(.45 + n1 * 1.4, (.060, .046, .019))
    pale = clip((-nz - .05 + .3 * n2_) * 2.0) * (1 - .7 * clip((y - 1.0) * 1.6) * clip((z - .3) * 2)); P.put(pale * (.75 + .25 * n2_), (.30, .255, .145)); P.put(clip((2.22 - z + .1 * n2_) * 4) * clip((x - .95 + .5 * n2_) * 2.5) * clip((1.45 - y + .5 * n2_) * 2.5) * clip((z - 1.0) * 2.5) * .85, (.33, .285, .165)); P.put(pale * clip((n2_ - .15) * 4) * .6, (.10, .080, .045)) # throat and belly, mottled
    for _ in range(34): p = N.array([rng.uniform(-3., 1.3), rng.uniform(0, 1.5), rng.uniform(2.2, 3.2)]); P.put((rng.uniform(.20, .44) + .16 * n2_ + .08 * n3 - N.linalg.norm(N.stack([x, y, z], 1) - p, axis=1)) * 14 * (nz > -.1), (.020, .014, .007))
    for a_, b_ in ((-1.75, 1.2), (-1.1, 1.6), (-.45, 2.0), (.1, 2.35)): P.put((.12 + .07 * n2_ - N.abs((x - a_) - .35 * (y - b_))) * 13 * (nz > -.2) * (y > 1.05) * (x < .7) * (z > .3) * .85, (.022, .015, .007)) # bands across thigh and shin
    for a_ in (1.1, 1.45, 1.8): P.put((.07 + .04 * n2_ - N.abs(x - a_)) * 14 * (y > 1.85) * (z < 1.1) * (nz > -.2) * .7, (.024, .017, .008))
    mask = clip((.30 + .10 * n2_ - N.abs(z - 2.60 - .10 * (1.0 - x)) - .16 * clip(.4 - x)) * 9) * clip((x + .05) * 4) * clip((1.75 - x) * 5) * (y > .80); P.put(mask * .94, (.017, .010, .005)); P.put(clip((.05 - N.abs(z - 2.62 + .05 * (x - 2.6))) * 18) * (x > 2.2) * (y > .35) * .7, (.022, .014, .007)) # the dark patch behind the eye, the stripe from it to the nostril
    P.put(clip((N.exp(-(((z - 2.28 + .10 * (x - 1.9) - .05 * N.cos(x * 1.6)) - .10) / .07) ** 2) - .3) * 2) * (x > .9) * (y > .3) * .55, (.27, .215, .105)); P.put((N.exp(-((y - .98 - .10 * N.sin(x)) / .10) ** 2) - .35) * 1.6 * (z > 2.0) * (x < 1.0) * (x > -2.7) * .6, (.165, .115, .045))
    from scipy.spatial import cKDTree
    d, i = cKDTree([p for p, _ in W]).query(v); s = N.array([t for _, t in W])[i]; wart = clip((s * 1.45 - d) / .03); tag(o, 'tone', P.c); tag(o, 'kind', N.stack([wart, clip(pale), wart * 0], 1))
    def eyes():
        for s in (1, -1):
            c = Vector((EYE[0], s * EYE[1], EYE[2])); eyeball('FrogEye', c, r, (.118, .068, .017), .10, (22, 14)); w = Vector((.25, s * .88, .16)).normalized(); long = Vector((0, 0, 1)).cross(w).normalized(); up = w.cross(long)
            V = [c + w * r * 1.012] + [c + (w + (long * cos(t) * .56 + up * sin(t) * .26) * k).normalized() * r * (1.012 if k < 1 else .995) for k in (.5, .92, 1.) for t in [2 * pi * j / 20 for j in range(20)]]; F = [(0, 1 + j, 1 + (j + 1) % 20) for j in range(20)] + [(1 + i * 20 + j, 21 + i * 20 + j, 21 + i * 20 + (j + 1) % 20, 1 + i * 20 + (j + 1) % 20) for i in (0, 1) for j in range(20)]
            if (V[2] - V[1]).cross(V[0] - V[1]).dot(w) < 0: F = [q[::-1] for q in F]
            parts.append(mesh('pupil', V, F, once('FrogPupil', lambda: flat('FrogPupil', (.004, .004, .004), .08)))); parts[-1].data.polygons.foreach_set('use_smooth', [True] * len(F))
    finish('Frog', 1024, eyes)

# ---- a rock agama of the dry hills, 32 cm with its tail. At rest it props its chest up in the sun; at a run it is bent like an S
def agama(g): # small keeled grains in slanting rows on back, flanks and tail, the rows laid along the body itself ('lie'); plates only on head and belly
    c = tone(g); head, belly, _ = g.attr('kind'); u, w, on = g.attr('lie'); a, b, f = g.fog(1.6, 6, .62), g.fog(.4, 6, .66, off=5.), g.fog(.10, 4, .7)
    def rows(size, feature, out=0): # a net set on its corner, a little uneven
        n = g.new('TexVoronoi', voronoi_dimensions='2D', feature=feature); v = g.new('CombineXYZ'); k = .7071 / size; q = g.mul(g.sub(g.fog(.5, 3, off=3.), .5), 1.1); g.put(v.inputs[0], g.add(g.add(g.mul(u, k * .86), g.mul(w, k)), q)); g.put(v.inputs[1], g.add(g.sub(g.mul(u, k * .86), g.mul(w, k)), q)); g.put(n.inputs['Vector'], v.outputs[0]); n.inputs['Scale'].default_value = 1; n.inputs['Randomness'].default_value = .38; return n.outputs[out]
    lay = g.ramp(on, .35, .65); fine = g.grey(g.mix(lay, g.ramp(g.cells(.10, 'DISTANCE_TO_EDGE', .25), 0., .30), g.ramp(rows(.088, 'DISTANCE_TO_EDGE'), 0., .34))); under = g.grey(g.ramp(rows(.15, 'DISTANCE_TO_EDGE'), 0., .22)); big = g.ramp(g.cells(.23, 'DISTANCE_TO_EDGE', .30), 0., .20)
    each = g.new('SeparateColor'); g.put(each.inputs[0], g.mix(lay, g.cells(.10, warp=.25, out=1), rows(.088, 'F1', 1))); flat_ = g.mul(g.ramp(belly, .35, .7), g.sub(1, head)); dome = g.grey(g.mix(flat_, g.mix(g.ramp(head, .3, .8), fine, big), under)); seam = g.sub(1, g.ramp(dome, .05, .5))
    c = g.mix(g.mul(g.sub(each.outputs[0], .5), .55), c, g.hue(c, 1., 1.6)); c = g.mix(g.mul(g.ramp(each.outputs[1], .72, .92), .38), c, g.hue(c, 1., .5)); c = g.mix(g.mul(seam, g.sub(.42, g.mul(head, .10))), c, g.hue(c, .9, .40))
    c = g.mix(g.mul(g.ramp(a, .52, .72), .22), c, (.205, .150, .085)); c = g.mix(g.mul(g.sub(1, g.ramp(g.hollow(.4), .25, .9)), .55), c, (.026, .018, .011)); r = g.mix(seam, g.ramp(b, .3, .7, .54, .70), .86); return c, r, 0., g.add(g.mul(dome, g.add(.0075, g.mul(head, .0065))), g.mul(f, .003))
def lizard(run, name):
    h = .06; lo = N.array([-23.6, -6.5, -.3], 'f'); X, Y, Z = N.meshgrid(*[N.arange(a, b, h, 'f') for a, b in zip(lo, (10.3, 6.5, 5.3))], indexing='ij'); Q = N.stack([X, Y, Z], -1)
    bend = (lambda x: 1.0 * N.sin((x + 1.) * .40) * (1 + 1.1 * soft((-x - 4) / 12)) * (1 - .55 * soft((x - 3) / 5))) if run else (lambda x: 2.4 * soft((-x - 5) / 15) ** 1.3 + .5 * soft((x - 4) / 5))
    lift = (lambda x: 1.75 + .35 * soft((x - 3) / 5) - .55 * soft((-x - 8) / 14)) if run else (lambda x: 1.2 + 1.5 * soft((x + 3.5) / 8) + 1.05 * soft((x - 4) / 4) - .95 * soft((-x - 4) / 7))
    x_ = [-23.4, -14, -7, -5, -4, -1, 2, 4, 5.3, 6.1, 7.0, 7.9, 8.7, 9.3, 9.7, 9.9]; f = lambda *a: PchipInterpolator(x_, a, extrapolate=True)
    wide = f(.13, .42, .82, 1.1, 1.5, 2.15, 1.95, 1.5, 1.12, 1.42, 1.46, 1.16, .90, .70, .45, .12); tall = f(.13, .40, .74, .92, 1.05, 1.18, 1.12, 1.0, .78, .80, .79, .74, .64, .52, .34, .10); x1 = N.clip(X[:, 0, 0], x_[0], x_[-1]); col = lambda q: q.astype('f')[:, None, None]
    w, t = (N.maximum(col(g(x1)), .08) for g in (wide, tall)); xs = X[:, 0, 0].astype(float); ys, zs = Y - col(bend(xs)), Z - col(lift(xs)); a = N.abs(ys); p_ = 2 + .5 * col(soft((x1 - 5.4) / 1.4)) # the skull is a little boxy
    D = (((a / w) ** p_ + (N.abs(zs) / t) ** p_) ** (1 / p_) - 1) * N.minimum(w, t); D = N.maximum(D, N.maximum(X - 9.9, -23.4 - X)); del p_
    def leg(at, side, knee, foot, toes, r): # knee and foot from the place on the body, sideways positive to the outside
        nonlocal D
        o = N.array([at, bend(at) + side * wide(at) * .62, lift(at) - .15]); k, e = (N.array([at + q[0], bend(at) + side * q[1], q[2]]) for q in (knee, foot)); box_ = N.array([o, k, e]); I = tuple(slice(max(0, int((mn - 2.8 - l) / h)), max(1, int((mx + 2.8 - l) / h))) for mn, mx, l in zip(box_.min(0), box_.max(0), lo)); q_ = Q[I]; d = D[I]
        d = join(d, limb(q_, o, k, r, r * .66), .35); d = join(d, N.linalg.norm(q_ - (o * .55 + k * .45).astype('f'), axis=-1) - r * .92, .25); d = join(d, limb(q_, k, e, r * .62, r * .38), .10); d = join(d, N.linalg.norm(q_ - (k * .7 + e * .3).astype('f'), axis=-1) - r * .62, .2)
        for q in toes: g = e + N.array([q[0], side * q[1], 0]); g[2] = .02 if e[2] < .4 else e[2] - .2; m = (e + g) / 2 + N.array([0, 0, .17]); u = (g - m) / N.linalg.norm(g - m); d = join(d, limb(q_, e, m, .13, .085), .08); d = join(d, limb(q_, m, g, .085, .055), .03); d = join(d, limb(q_, g, g + u * .22 + N.array([0, 0, .03]), .045, .012), .02)
        D[I] = d
    fore, hind = ((1.5, .35), (1.3, .9), (.9, 1.25), (.35, 1.3), (-.3, 1.0)), ((.7, .5), (1.3, .8), (1.7, 1.2), (1.6, 1.7), (.2, 1.3))
    for s in (1, -1):
        if run: go = s; leg(3.7, s, (.4 + .9 * go, 2.7, 1.9), (1.2 + 2.2 * go, 3.5 - .3 * go, .3 if go > 0 else .9), fore, .58); leg(-3.9, s, (1.3 - 1.3 * go, 3.0, 2.0), (-.2 - 3.0 * go, 3.9 + .2 * go, .3 if go < 0 else .8), hind, .80)
        else: leg(3.7, s, (-1.0, 2.7, 1.9), (.4 + .5 * s, 3.3, .22), fore, .60); leg(-3.9, s, (1.9 - .3 * s, 3.1, 1.7), (-.5 - .5 * s, 3.5, .22), hind, .82)
    D -= .050 * N.cos(2 * pi * X / .62) * soft((-X - 5.2) / 1.5) * soft((X + 23) / 6) # the tail is ringed
    front = X > 4.5; mouth = zs + .20 - .035 * (X - 8) - .05 * N.exp(-((X - 6.6) / .5) ** 2); D += .075 * N.exp(-(mouth / .035) ** 2) * (X > 6.35) * (a > .08); D -= .030 * N.exp(-((N.abs(mouth) - .11) / .06) ** 2) * (X > 6.5) # lips
    D += .10 * N.exp(-(N.hypot(X - 5.95, zs - .02) / .17) ** 2) * (a > .8) * front - .035 * N.exp(-((N.hypot(X - 5.95, zs - .02) - .26) / .06) ** 2) * (a > .8) * front; D += .06 * N.exp(-(N.sqrt((X - 9.35) ** 2 + (a - .50) ** 2 + (zs - .24) ** 2) / .075) ** 2) # ear, nostrils
    D -= .10 * N.exp(-((X - 7.55) / .60) ** 2 - ((a - .92) / .17) ** 2) * (zs > .35); D += .05 * N.exp(-((X - 8.2) / .7) ** 2 - (a / .22) ** 2) * (zs > .3); D -= .10 * N.exp(-((X - 6.4) / .45) ** 2 - ((zs + .15) / .35) ** 2) * (a > .7) # brow ridges, the hollow between them, cheeks
    EYES, r = [], .235
    for s in (1, -1): # the eye looks out and a little forward, under its ridge
        c = (7.62, float(bend(7.62)) + s * 1.05, float(lift(7.62)) + .32); EYES.append(c); I = (slice(int((6.6 - lo[0]) / h), int((8.7 - lo[0]) / h)),); D[I] = lids(D[I], Q[I], c, r, (.22, s * .95, .16), .125, .165); q = Q[I] - N.array(c, 'f'); e = N.linalg.norm(q, axis=-1); D[I] -= .085 * N.exp(-((e - r * 1.72) / .085) ** 2) * clip((q[..., 2] - r * .55) / (r * .7)) * (q[..., 1] * s > -.12) # the ridge that shades it
    m = stuff('agama', agama, 0); o, v, nrm = carved(D, lo, h, m, 9800); x = v[:, 0]; y = v[:, 1] - bend(x); z = v[:, 2] - lift(x); ay, nz = N.abs(y), nrm[:, 2]; n1, n2_, n3 = field(v, 1.3, 1), field(v, .45, 2), field(v, .2, 3); W, T = wide(N.clip(x, -23, 9.8)), tall(N.clip(x, -23, 9.8)); trunk = clip((W * 1.12 - ay) * 5) * (z > -1.4) * (z > -T * 1.3); rng, own_ = N.random.default_rng(6), N.random.default_rng(16)
    P = Paint(v, (.165, .112, .060)); P.put(.45 + n1, (.130, .092, .052)); ring = N.sin(2 * pi * x / 2.05 + .9 * n2_); P.put(trunk * (x < -5) * clip((ring - .05 + .5 * n3) * 2.2) * (.84 - .62 * clip((-x - 5) / 14)), (.044, .030, .019)); P.put((1 - trunk) * clip((N.sin((x + ay) * 3.4 + 1.2 * n2_) - .25) * 2.6) * .72, (.046, .031, .019)) # bands on the tail and the legs
    for x0 in N.arange(-3.6, 5.2, 1.25): # dark saddles over the back with pale dots in them
        wide_ = own_.uniform(.27, .43); shift = own_.uniform(-.15, .15, 2)[(y > 0).astype(int)] * clip(ay * 2); P.put(trunk * clip((wide_ + .30 * n2_ + .16 * n3 - .16 * clip(ay - .7) - N.abs(x - x0 - shift - .25 * ay)) * 5) * (z > -.3) * (.86 - .62 * clip((ay - .75 + 1.1 * n2_ + .5 * n1) / .9)), (.040, .027, .017))
        for y0 in (-1.15, -.42, .42, 1.15): P.put(clip((rng.uniform(.03, .17) + .09 * n3 + .05 * n2_ - N.hypot(x - x0 - .3 * abs(y0) + rng.normal(0, .12), y - y0 + rng.normal(0, .12))) * 11) * (z > .1) * .75, (.31, .235, .135))
    P.put(clip((.14 + .10 * n2_ - N.abs(z - .22)) * 8) * trunk * (ay > .8) * (x > -4) * (x < 5) * .5, (.33, .255, .15)); hd = clip((x - 5.6) * 1.5) * (ay < 1.7); P.put(hd * trunk * .75, (.150, .108, .064)); P.put(hd * clip((n2_ - .05) * 3.5) * (z > -.1) * .6, (.060, .042, .026))
    e = N.minimum(*[N.linalg.norm(v - N.array(c), axis=1) for c in EYES]); P.put(clip((.46 - e) * 6) * .5, (.055, .037, .022)); P.put(clip((.295 - e) * 18) * .8, (.030, .020, .013)); P.put(hd * clip((.13 + .05 * n3 - N.abs((z - .28) + .25 * (7.4 - x))) * 9) * (x < 7.5) * (ay > .75) * .8, (.030, .020, .012)) # dark about the eye, a stripe from it to the ear
    lip = N.abs(z + .20 - .035 * (x - 8) - .05 * N.exp(-((x - 6.6) / .5) ** 2)); P.put(clip((.20 - lip) * 6) * (x > 6.4) * hd * .45, (.27, .215, .135)); P.put(hd * clip((N.sin(x * 9) - .3) * 3) * (lip < .24) * (lip > .04) * .5, (.055, .038, .024)); P.put(clip((.045 - lip) * 30) * (x > 6.35) * hd * .85, (.022, .014, .010))
    belly = clip((-nz - .12 + .2 * n2_) * 2.4); P.put(belly * .85, (.37, .31, .215)); P.put(belly * hd * clip((N.sin(y * 9 + 2 * n2_) - .2) * 2) * .35, (.12, .10, .08)); tag(o, 'tone', P.c); t_ = N.arctan2(y / W, z / T); q = N.linspace(0, 1, 25); arc = t_ * sum(N.sqrt((W * N.cos(t_ * k)) ** 2 + (T * N.sin(t_ * k)) ** 2) for k in (q[1:] + q[:-1]) / 2) / 24; tag(o, 'kind', N.stack([hd, belly, x < -5], 1)); tag(o, 'lie', N.stack([x, arc, trunk], 1))
    def eyes(): # the ball, and lids of their own thickness over it: the light body is too coarse to keep them. They wear the skin that lies beside the eye
        skin = parts[0]; me = skin.data; uv = me.uv_layers[0].data; C = N.array([p.center[:] for p in me.polygons]) * 100; area = N.array([p.area for p in me.polygons])
        for c, s in zip(EYES, (1, -1)):
            eyeball('LizardEye', c, r, (.016, .009, .005), .11, (16, 12)); c = Vector(c); w = Vector((.22, s * .95, .16)).normalized(); long = Vector((0, 0, 1)).cross(w).normalized(); up = w.cross(long)
            for d, edge in ((1, .50), (-1, .74)):
                V = [c + (long * sin(f_) + (up * sin(t) * d + w * cos(t)) * cos(f_)) * r * k for t, k in ((edge + .02, .97), (edge, 1.075), (edge + .40, 1.15), (1.45, 1.19)) for f_ in [pi * (i / 14 - .5) * .98 for i in range(15)]]; F = [(i * 15 + j, i * 15 + j + 1, i * 15 + 16 + j, i * 15 + 15 + j) for i in range(3) for j in range(14)]
                if (V[16] - V[15]).cross(V[30] - V[15]).dot(w) < 0: F = [q[::-1] for q in F]
                at = c + up * r * 2.1 + w * r * .6; far = N.linalg.norm(C - N.array(at), axis=1) - N.sqrt(area) * 30; p = me.polygons[int(far.argmin())]; L = list(p.loop_indices)[:3]; M = N.array([[*[(me.vertices[me.loops[l].vertex_index].co * 100).dot(e) for e in (long, up)], 1] for l in L]); A = N.linalg.solve(M, N.array([uv[l].uv[:] for l in L])); mid = N.array([C[p.index] @ N.array(long), C[p.index] @ N.array(up)])
                o_ = mesh('lid', V, F, me.materials[0]); parts.append(o_); m_ = o_.data; m_.polygons.foreach_set('use_smooth', [True] * len(F)); [m_.uv_layers.remove(q) for q in list(m_.uv_layers)]; u_ = m_.uv_layers.new(name=me.uv_layers[0].name).data
                for l in m_.loops: i, j = divmod(l.vertex_index, 15); q = mid + N.array(((j / 14 - .5) * r * 1.1, d * (i - 1.5) * r * .22)); u_[l.index].uv = (A.T @ N.array((*q, 1))).tolist()
    finish(name, 2048, eyes, 'Lizard')
    for o in parts:
        me = o.data; [me.color_attributes.remove(c) for c in list(me.color_attributes)]; q = N.array([q.co[0] for q in me.vertices]) * 100; k = clip((-q - 4) / 19) ** 1.4; one = N.ones(len(k)); a = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', N.ones(len(k) * 4)); me.color_attributes.new('Flap', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', N.c_[k, k * 0, k * 0, one].ravel()); me.color_attributes.active_color_index = 0
@piece('Lizard')
def f(): lizard(False, 'Lizard')
@piece('LizardRun')
def f(): lizard(True, 'LizardRun')
if __name__ == '__main__': run(tuple(pieces))
