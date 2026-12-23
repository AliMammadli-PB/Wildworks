"""Firewood as people leave it: the logs one carries (Wood), a row stacked between stakes, a heap thrown down beside its chopping block, long poles, and rounds not split yet.
  python Art/blender/firewood.py [-- names]      after Tools/fetch_polyhaven.py and Tools/fetch_ambientcg.py (TreeEnd001); writes Art/genesis/found/GX_<Name>.glb
Every log is cut from a round trunk by one, two or three clefts; they are let fall by Blender's rigid bodies, so that each lies on what is under it. Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from things import *
import numpy as N, cv2
from scipy import ndimage as nd
pieces.clear()
LEN, FACE = 46., 34.    # centimetres of a log's length, and of a split face's, to one picture

def cloud(n, k, seed): # a noise that closes on itself; k: (down, across), how coarse
    q = N.random.default_rng(seed).normal(size=(n, n)); f = N.hypot(N.fft.fftfreq(n)[:, None] * n / k[0], N.fft.fftfreq(n)[None] * n / k[1]); q = N.fft.ifft2(N.fft.fft2(q) * N.exp(-f ** 2)).real; return (q / q.std()).astype('f')
def normals(h, k): gx, gy = (N.gradient(h, axis=a) * k for a in (1, 0)); nz = 1 / N.sqrt(gx ** 2 + gy ** 2 + 1); return N.stack([-gx * nz, gy * nz, nz], -1) * .5 + .5
def sawn(): # the end of a log: the photograph of a real one, gone grey, with its rings and the cracks of drying
    n = 1024; a = cv2.imread(str(SRC / 'TreeEnd001/TreeEnd001_1K-JPG_Color.jpg'))[..., ::-1].astype('f') / 255; y, x = N.mgrid[:n, :n].astype('f'); x, y = (x + .5) / n * 2 - 1, (y + .5) / n * 2 - 1
    t = N.arctan2(y, x); r = N.hypot(x, y); there = cv2.imread(str(SRC / 'TreeEnd001/TreeEnd001_1K-JPG_Opacity.jpg'), 0) > 128; edge = N.array([N.hypot(*(N.argwhere(there)[::97] / 512 - 1).T)[N.abs(N.angle(N.exp(1j * (N.arctan2(*(N.argwhere(there)[::97] / 512 - 1).T) - q)))) < .06].max() for q in N.linspace(-pi, pi, 73)])
    rim = N.interp(t, N.linspace(-pi, pi, 73), nd.gaussian_filter1d(edge, 1, mode='wrap')) * .985; g = nd.map_coordinates; a = N.stack([g(a[..., k], [(y * rim + 1) * n / 2, (x * rim + 1) * n / 2], order=1, mode='nearest') for k in range(3)], -1)
    w = r + .018 * cloud(n, (5, 5), 3) + .03 * N.sin(t * 2 + 1); ring = N.sin((w * 1.08) ** .85 * 2 * pi * 21); late = N.clip(ring * 1.4 - .3, 0, 1) * (.6 + .4 * cloud(n, (9, 9), 4))
    crack = N.zeros_like(r); rg = N.random.default_rng(8)
    for q, f, wide in [(rg.uniform(-pi, pi), rg.uniform(.35, .95), rg.uniform(.006, .016)) for _ in range(11)] + [(.7, 1.02, .03)]: d = N.abs(N.angle(N.exp(1j * (t - q - .05 * cloud(n, (7, 7), 5) * r)))) * r; crack = N.maximum(crack, N.clip(1.3 - d / (wide * N.clip((r - .02) * 1.6, 0, 1) * N.clip((f - r) * 5, 0, 1) + 1e-4), 0, 1))
    heart = N.clip(1 - w / .42, 0, 1) ** .6; c = a * N.array((.80, .74, .66), 'f') * (1 - .17 * heart[..., None]) * (1 - .26 * late[..., None]); grey = c.mean(-1, keepdims=True) * N.array((1.0, .95, .86), 'f'); s = N.clip(.42 + .22 * cloud(n, (4, 4), 6), .1, .8)[..., None]; c = c * (1 - s) + grey * .86 * s
    c *= (1 - .82 * crack)[..., None]; bark = N.clip((r - .945 - .008 * cloud(n, (14, 14), 7)) / .02, 0, 1)[..., None]; c = c * (1 - bark) + N.array((.15, .105, .075), 'f') * (1 + .25 * cloud(n, (60, 60), 9)[..., None]) * bark; h = -.9 * crack + .06 * late + .05 * cloud(n, (240, 24), 10)
    return N.clip(c, 0, 1), normals(nd.gaussian_filter(h, .8), 5)
def split(): # wood torn along its grain: long fibres, steps where it did not follow, a knot's shadow
    n = 1024; fibre = cloud(n, (5, 300), 21); band = cloud(n, (1.6, 26), 22); step = N.round(cloud(n, (2.2, 9), 23) * 1.6) / 1.6; tone = cloud(n, (3, 3), 24); g = .60 + .045 * fibre + .03 * band + .025 * tone
    c = g[..., None] * N.array((1.06, .83, .60), 'f'); old = N.clip(.45 + .12 * cloud(n, (3, 5), 25), .2, .7)[..., None]; c = c * (1 - old) + c.mean(-1, keepdims=True) * N.array((.92, .87, .79), 'f') * .84 * old; line = N.clip(-fibre - 1.5, 0, 1)[..., None]; c *= 1 - .45 * line
    return N.clip(c, 0, 1), normals(nd.gaussian_filter(step * .8 + .16 * fibre + .3 * band, .7), 3.2)
def made_(name, f, k): return once(name, lambda: (lambda q: surface(name, picture(save(q[0], name.lower() + '_c.jpg')), picture(save(q[1], name.lower() + '_n.jpg'), data=True), None, k=k))(f()))
_mesh = mesh
def mesh(name, v, f, mat, faces_uv, smooth=True): return _mesh(name, v, f, mat, [c for g in faces_uv for c in g], smooth)   # here a list for each face
def rind(): return once('rind', lambda: ph('bark_brown_02', (1.02, .92, .84), .35, k=.9))

def log(long, r, clefts=0, seed=0, bend=0., stubs=0, axe=False, part=0., taper=.06):
    """One log about its own middle, along X. clefts: 0 a round, 1 a half, 2 a quarter, 3 an eighth; axe: hewn ends in place of sawn ones"""
    q = random.Random(seed); wide = 2 * pi / (1, 2, 4, 7)[clefts]; na, nx = max(8, int(34 * wide / 2 / pi) + 3), max(8, int(long / 3.2)); off = Vector((seed * 3.7, 9, 2)); a0 = pi / 2 - wide / 2; body_ = []; turn = q.random()
    heart = Vector((0, q.uniform(-.08, .08) * r, q.uniform(-.05, .12) * r)); knots = [(q.uniform(-.4, .4) * long, q.uniform(0, 2 * pi)) for _ in range(1 + int(long / 40))]
    lean = [q.uniform(-.07, .07) for _ in range(4)]
    def way(t): x = (t - .5) * long; return Vector((x, bend * sin(t * pi) * 1. + .4 * noise.noise(Vector((x / 25, seed, 1))), bend * .5 * sin(t * pi * 1.4 + 1)))
    def rad(a, x):
        d = Vector((cos(a), sin(a), 0)); k = 1 + .10 * noise.noise(d * 1.1 + off + Vector((0, 0, x / 60))) + .035 * noise.noise(d * 3.4 + off + Vector((0, 0, x / 9))) + .03 * noise.noise(d * 9 + Vector((0, 0, x / 7))) - taper * x / long
        for kx, ka in knots: k += .16 * math.exp(-((x - kx) / 3.2) ** 2 - (((a - ka + pi) % (2 * pi) - pi) / .34) ** 2)
        return r * k
    def x_end(t, y, z): # sawn a little askew
        s = 0 if t < .5 else 2; e = ramp1(abs(t - .5) * 2, .9, 1); return e * (lean[s] * y + lean[s + 1] * z)
    ring, A = [], [a0 + wide * j / na for j in range(na + 1)]
    v = []; uv = []
    for i in range(nx + 1):
        t = i / nx; c = way(t)
        for a in A: k = rad(a, c.x); y, z = cos(a) * k, sin(a) * k; v.append((c.x + x_end(t, y, z), c.y + y, c.z + z))
    w = na + 1; f = [(i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j) for i in range(nx) for j in range(na)]; turns = max(1, round(2 * pi * r / 42)); u_ = lambda i, j: (turn + (A[j] - a0) / (2 * pi) * turns, (i / nx * long) / LEN + turn * 3)
    parts.append(mesh('rind', v, f, rind(), [[(u_(i, j)), (u_(i, j + 1)), (u_(i + 1, j + 1)), (u_(i + 1, j))] for i in range(nx) for j in range(na)])); body_.append(parts[-1])
    # what the wedge opened: from the bark in to the heart, on both sides
    nk = 7; H = lambda i: way(i / nx) + heart * (1 if clefts > 1 else .6) + Vector((x_end(i / nx, heart.y, heart.z), .5 * noise.noise(Vector((i * .35, seed, 5))), .7 * noise.noise(Vector((i * .3, seed, 8)))))
    if clefts:
        for side in (0, 1):
            vv, ff, uu = [], [], []; s0 = q.random()
            for i in range(nx + 1):
                e = Vector(v[i * w + (0 if side == 0 else na)]); m = H(i); d = e - m; nr = Vector((0, -d.z, d.y)).normalized() * (1 if side else -1)
                for k in range(nk + 1): s = k / nk; wob = sin(s * pi) ** .7 * (1.1 * noise.noise(Vector((i * long / nx / 30, s * 3.2, seed + side * 9))) + .5 * noise.noise(Vector((i * long / nx / 40, s * 9, seed + side * 5)))) * min(1, r / 7); vv.append(m + d * s + nr * wob)
            m = nk + 1
            for i in range(nx):
                for k in range(nk): g = [(i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)]; g = g if side == 0 else g[::-1]; ff.append([a * m + b for a, b in g]); uu.append([(b / nk * r / FACE + s0 * 2, a / nx * long / FACE + s0) for a, b in g])
            parts.append(mesh('cleft', vv, ff, made_('SplitWood', split, .82), uu)); body_.append(parts[-1])
    for e, i in ((0, 0), (1, nx)):
        edge_ = [Vector(v[i * w + j]) for j in range(na + 1)]; m = H(i) if clefts else way(i / nx) + Vector((0, 0, 0)); c = way(i / nx); vv = [m]; at = [((m - c).y / r, (m - c).z / r)]; ff, uu = [], []; rings = 4 if not axe else 6
        for k in range(1, rings + 1):
            for j, p in enumerate(edge_):
                s = k / rings; o = m + (p - m) * s; o.x += (0 if k == rings else .22 * noise.noise(Vector((o.y / 2, o.z / 2, seed + e))) + ((1 - s) * r * (.75 + .5 * noise.noise(Vector((A[j] * 1.7, seed, e)))) if axe else 0)) * (1 if e or not axe else 1) * (1 if e else -1); vv.append(o); ro = rad(A[j], c.x) / r; ph_ = ((o - c).y / r / ro * s ** 0, (o - c).z / r / ro); at.append(ph_)
        P = lambda k, j: 1 + (k - 1) * (na + 1) + j
        for j in range(na):
            g = [0, P(1, j), P(1, j + 1)]; ff.append(g if e else g[::-1])
            for k in range(1, rings): g = [P(k, j), P(k + 1, j), P(k + 1, j + 1), P(k, j + 1)]; ff.append(g if e else g[::-1])
        cr, sr = cos(seed * 1.7 + e * 2), sin(seed * 1.7 + e * 2); U = lambda p: (.5 + .497 * (p[0] * cr - p[1] * sr), .5 + .497 * (p[0] * sr + p[1] * cr)); uu = [[U(at[x]) for x in g] for g in ff]
        parts.append(mesh('cut', vv, ff, made_('SawnEnd', sawn, .86), uu, smooth=axe)); body_.append(parts[-1])
    for _ in range(stubs): # what is left of a branch
        t = q.uniform(.15, .85); a = q.uniform(a0 + .4, a0 + wide - .4); c = way(t); d = Vector((q.uniform(.2, .8), cos(a), sin(a))).normalized(); l = q.uniform(1.4, 2.4) * r; n0 = len(parts); pipe([c + d * r * .5, c + d * (r * .5 + l * .6), c + d * (r * .5 + l) + Vector((0, 0, .4))], lambda s: r * (.26 - .08 * s), rind(), 8, (1, 30), made_('SplitWood', split, .82)); body_ += parts[n0:]
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in body_]; bpy.context.view_layer.objects.active = body_[0]; bpy.ops.object.join(); o = bpy.context.object
    for b in body_: parts[:] = [p for p in parts if p is not b]
    parts.append(o); bpy.ops.object.origin_set(type='ORIGIN_CENTER_OF_VOLUME', center='MEDIAN'); return o
def ramp1(x, a, b): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def fall(moving, still=(), frames=170, walls=(), far=115): # lets them drop and leaves them where they come to rest
    if not sc.rigidbody_world: bpy.ops.rigidbody.world_add()
    w = sc.rigidbody_world; w.substeps_per_frame = 20; w.solver_iterations = 30; w.point_cache.frame_start = 1; w.point_cache.frame_end = frames; sc.frame_end = frames; extra = []
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -.5)); g = bpy.context.object; g.scale = (12, 12, 1); extra.append(g)
    for at, dims in walls: bpy.ops.mesh.primitive_cube_add(size=1, location=[c / 100 for c in at]); g = bpy.context.object; g.scale = [d / 100 for d in dims]; extra.append(g)
    for o in extra + list(still) + list(moving):
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.rigidbody.object_add(type='ACTIVE' if o in moving else 'PASSIVE'); b = o.rigid_body; b.collision_shape = 'BOX' if o in extra else 'CONVEX_HULL'; b.friction = .9; b.restitution = 0; b.use_margin = True; b.collision_margin = .0005; b.linear_damping = .25; b.angular_damping = .45
        if o in moving: b.mass = 5
    for i in range(1, frames + 1): sc.frame_set(i)
    dg = bpy.context.evaluated_depsgraph_get(); end = {o: o.evaluated_get(dg).matrix_world.copy() for o in moving}
    for o in extra + list(still) + list(moving): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.rigidbody.object_remove()
    for o in extra: bpy.data.objects.remove(o)
    sc.frame_set(1)
    for o, m in end.items(): o.matrix_world = m
    for o in [o for o, m in end.items() if m.translation.z < 0 or m.translation.xy.length > far / 100]: parts[:] = [p for p in parts if p is not o]; moving.remove(o); bpy.data.objects.remove(o)   # rolled away
    bpy.context.view_layer.update()
def at(o, x, y, z, turn=(0, 0, 0)): o.location = (x / 100, y / 100, z / 100); o.rotation_euler = turn; bpy.context.view_layer.update(); return o
def settle(down): # baked, and a little into the ground
    for o in parts: bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); o.data.transform(Matrix.Translation((0, 0, -down / 100)))
def bits(n, reach, seed): # chips and flakes of bark on the ground round it
    q = random.Random(seed)
    for i in range(n):
        a, d = q.uniform(0, 2 * pi), reach * math.sqrt(q.uniform(.1, 1)); l, w, t = q.uniform(2, 6.5), q.uniform(1, 2.6), q.uniform(.25, .7); s = q.uniform(0, 2 * pi); c = Vector((cos(a) * d, sin(a) * d, .35)); X, Y = Vector((cos(s), sin(s), q.uniform(-.12, .12))), Vector((-sin(s), cos(s), q.uniform(-.2, .2)))
        o = [c + X * l * (u - .5) + Y * w * (b - .5) * (1 - .5 * u * q.uniform(.4, 1)) for u, b in ((0, 0), (1, 0), (1, 1), (0, 1))]; v = [p + Vector((0, 0, t)) for p in o] + [p - Vector((0, 0, .8)) for p in o]; f = [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]; u0 = q.random()
        parts.append(mesh('chip', v, f, made_('SplitWood', split, .82) if q.random() < .72 else rind(), [[(u0, u0), (u0, u0 + l / FACE), (u0 + w / FACE, u0 + l / FACE), (u0 + w / FACE, u0)]] * 5, False))

@piece('Wood')
def f(): # what one carries: a round and two splits
    a = [log(30, 5.4, 0, 3), log(31, 7.2, 1, 5), log(29, 8.0, 2, 8)]; at(a[0], 0, -6.2, 6.2); at(a[1], 1, 6.5, 6.5, (pi, 0, .05)); at(a[2], -1, .5, 17, (.6, 0, -.08)); fall(a, walls=[((0, -15, 10), (60, 4, 20)), ((0, 16, 10), (60, 4, 20))]); settle(.4)
@piece('WoodPile1')
def f(): # a row between four stakes, two poles under it
    q = random.Random(4); under = [at(log(150, 4.2, 0, 60 + i, 1.5), 0, s * 13, 4.4, (0, 0, .02 * s)) for i, s in enumerate((-1, 1))]; stakes = [at(log(112 + 6 * i, 3.0, 0, 70 + i, 1., taper=.2), sx * 74, sy * 10 + i, 34, (.03 * sy, -pi / 2 + sx * .05, 0)) for i, (sx, sy) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1)))]; done = []
    side = [((s * 72, 0, 60), (9, 60, 160)) for s in (-1, 1)] + [((0, s * 28, 60), (160, 4, 200)) for s in (-1, 1)]
    for row in range(5):
        new = []; x = -61 + q.uniform(0, 5)
        while x < 62:
            k = q.choice((0, 1, 2, 2, 2, 3, 3)); r = q.uniform(5.5, 7) if not k else q.uniform(8, 11) if k < 3 else q.uniform(11, 13.5); o = log(q.uniform(39, 46), r, k, q.randint(100, 9999)); new.append(at(o, x + r * .5, q.uniform(-2.5, 2.5), 17 + row * 13 + q.uniform(0, 4), (q.uniform(0, 6.28), 0, pi / 2 + q.uniform(-.05, .05)) if 0 else (q.choice((0, pi, .8, 2.2, 4)), 0, pi / 2 + q.uniform(-.05, .05)))); x += r * (1.75 if k < 2 else 1.25)
        fall(new, under + stakes + done, 70, side); done += new
    settle(2.2); bits(26, 78, 9)
@piece('WoodPile2')
def f(): # thrown down beside the block it was split on
    q = random.Random(11); block = at(log(38, 21, 0, 31, 0, 0, taper=.1), -48, 0, 19, (0, -pi / 2, 0)); block.rotation_euler = (0, -pi / 2, .4); bpy.context.view_layer.update(); done = []
    for turn in range(4):
        new = [at(log(q.uniform(36, 43), q.uniform(9, 13), q.choice((1, 2, 2, 3, 3)), q.randint(100, 9999)), 26 + q.gauss(0, 24 - 4 * turn), q.gauss(0, 24 - 4 * turn), 24 + 13 * i + turn * 9, (q.uniform(0, 6), q.uniform(-.5, .5), q.uniform(0, 3.1))) for i in range(7 - turn)]; fall(new, [block] + done, 90); done += new
    lone = at(log(40, 11.5, 2, 77), -48, 2, 47, (2.4, .1, 1.1)); fall([lone], [block] + done, 90); settle(1.6); bits(70, 95, 12)
@piece('WoodPile3')
def f(): # long poles, trimmed with an axe, not cut to length yet
    q = random.Random(17); done = []
    for row, k in enumerate((4, 3, 2)):
        new = [at(log(q.uniform(170, 235), q.uniform(6, 8.8), 0, 200 + row * 9 + i, q.uniform(-4, 4), 3, True, taper=.3), q.uniform(-14, 14), (i - (k - 1) / 2) * 23, 12 + row * 22, (0, 0, q.uniform(-.07, .07) + pi * q.randint(0, 1))) for i in range(k)]; fall(new, done, 80, [((x, s * 52, 10), (8, 5, 60)) for x in (-60, 60) for s in (-1, 1)]); done += new
    settle(2.6); bits(22, 70, 19)
@piece('WoodPile4')
def f(): # rounds off the saw, one on its edge, one half split
    q = random.Random(23); r = [16, 18.5, 14, 17, 15]; pl = [(-22, -12, 0), (15, -16, 0), (-6, 20, 0), (0, 0, 46), (49, 8, 1)]; o = []
    for i, (x, y, z) in enumerate(pl): l = q.uniform(25, 31); o.append(at(log(l, r[i], 0, 300 + i, 0, 0), x, y, z + l / 2 + 1 if z != 1 else r[i] + 2, (0, -pi / 2 + q.uniform(-.03, .03), q.uniform(0, 6)) if z != 1 else (.2, 0, 1.0)))
    fall(o[:3] + o[4:], (), 60); fall([o[3]], o[:3] + o[4:], 90); h = [at(log(27, 15, 1, 330 + i), (-52, 24)[i], (-44, -56)[i], 17, (pi * i, 0, .4 + i)) for i in range(2)]; fall(h, o, 90); settle(2.); bits(38, 74, 29)
if __name__ == '__main__': run(('WoodPile',))
