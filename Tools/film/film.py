"""The opening film of the game, "Three ways", in Blender: every shot of design/kino/ssenari.md, laid out on the real island from one reckoning of the flight,
the jumps and the wind, so that what is seen from one shot to the next agrees. Until a finished model exists a plain stand-in takes its place.
  blender -b --factory-startup -P Tools/film/film.py -- --shot 14 --out <folder> [--mode grey|final] [--size 960x540] [--samples 16] [--frames 1,40,96 | --step 2] [--short] [--save x.blend]
  (or  python3 Tools/film/film.py --shot ...  where the bpy module is installed)
Frames are single files, <folder>/s14/0001.png; one that is there already is left alone, so that a render can stop and go on.
In Blender X is east and Y is NORTH (the island's Y, turned), metres. A place on the island is given as in island.json: x east, y south."""
import os, argparse, json, math, random, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / 'Art/film/cache/py'))   # Blender's own Python has no Pillow: python -m pip install --target Art/film/cache/py pillow
ap = argparse.ArgumentParser()
for a, d in (('--shot', '14'), ('--out', '/tmp/film'), ('--mode', 'grey'), ('--size', '960x540'), ('--frames', ''), ('--save', ''), ('--device', 'auto')): ap.add_argument(a, default=d)
ap.add_argument('--samples', type=int, default=0); ap.add_argument('--step', type=int, default=1); ap.add_argument('--still', action='store_true', help='one picture to be looked at: nothing smeared'); ap.add_argument('--lift', type=float, default=0., help='stops brighter'); ap.add_argument('--check', action='store_true'); ap.add_argument('--fit', action='store_true'); ap.add_argument('--light', action='store_true')
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]); A.check = A.check or A.fit
import json; STAND = json.loads((Path(__file__).parent / 'stand.json').read_text()) if (Path(__file__).parent / 'stand.json').exists() else {}
FINAL, FPS = A.mode == 'final', 24
SECONDS = {1: 4, 2: 4, 3: 5, 4: 6, 5: 4, 6: 2.5, 7: 2, 8: 3.5, 9: 3.5, 10: 5.5, 11: 4, 12: 4.5, 13: 4, 14: 7, 15: 4, 16: 2, 17: 4, 18: 6}

# ---------------------------------------------------------------- the reckoning: T is seconds from the moment the birds strike
I = Path(os.environ.get('WWLAND') or ROOT / 'Art/island/out')   # another island's heights for a shot, if named
H = (np.fromfile(I / 'height.r16', '<u2').reshape(4033, 4033).astype(np.float32) - 32768) / 128
isle = json.loads((I / 'island.json').read_text(encoding='utf-8')); SEA = -14.
def land(x, y):   # x east, y south
    u, v = np.clip(x + 2016, 0, 4031.99), np.clip(y + 2016, 0, 4031.99); i, j = int(u), int(v); a, b = u - i, v - j
    return float((H[j, i] * (1 - a) + H[j, i + 1] * a) * (1 - b) + (H[j + 1, i] * (1 - a) + H[j + 1, i + 1] * a) * b)
STRIKE, WAY, SPEED, WIND = np.array([-1269., 280., 900.]), np.array([.937, .350]), 42., np.array([4.9, -11.])
FALLS = [(0, 900), (7.9, 850), (22.5, 787), (36.9, 715), (62, 420), (75, 47)]   # the plane's height
def plane_at(T): return np.array([*(STRIKE[:2] + WAY * SPEED * T), np.interp(T, *zip(*FALLS)) if T > 0 else 900.])
def jump(T0, opens, sink):
    p = plane_at(T0); v = np.array([*(WAY * SPEED), 0.]); t, out, opened, dt = 0., [], None, 1 / 48
    while p[2] > max(land(p[0], p[1]), SEA) and t < 200:
        out.append((T0 + t, *p, opened if opened is not None else -1.))
        if opened is None and p[2] <= opens: opened = T0 + t
        if opened is None: air = v - np.array([*WIND, 0]); s = np.linalg.norm(air); f = -9.81 * air * s / 2500; f[2] -= 9.81; v = v + f * dt
        else: v = v + (np.array([*WIND, -sink]) - v) * min(1, dt / .8)
        p = p + v * dt; t += dt
    return np.array(out), opened
JUMPS = dict(Rauf=jump(7.86, 780, 6.2), You=jump(22.46, 415, 8.), Nigar=jump(36.86, 650, 6.))
OPEN = {k: v[1] for k, v in JUMPS.items()}; DOWN = {k: v[0][-1][0] for k, v in JUMPS.items()}
def who_at(n, T):
    tr = JUMPS[n][0]; k = np.clip(T, tr[0, 0], tr[-1, 0]); return np.array([np.interp(k, tr[:, 0], tr[:, i]) for i in (1, 2, 3)])
B = lambda p: Vector((float(p[0]), -float(p[1]), float(p[2])))   # island to Blender
HEAD = math.atan2(-WAY[1], WAY[0])                               # the way the plane flies, as a turn about Z
SUN = Vector((.87, -.25, .43)).normalized()                      # 08:00 in the game, from shot 15 on
SUN_AIR = Vector((.80, -.08, .34)).normalized()                  # in the air: low, ahead and a little to the right of the nose

# ---------------------------------------------------------------- small tools
S = None
def clear():
    global S
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.world = bpy.data.worlds.new('World')
def col(rgb): return (*rgb, 1.)
mats = {}
def paint(name, rgb, rough=.7, metal=0., glow=0., alpha=1., through=0., haze=False, both=True):
    if name in mats and mats[name].name in bpy.data.materials: return mats[name]
    m = bpy.data.materials.new(name); mats[name] = m; m.use_nodes = True; m.use_backface_culling = not both; n = m.node_tree.nodes; p = n['Principled BSDF']
    p.inputs['Base Color'].default_value = col(rgb); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal; p.inputs['Alpha'].default_value = alpha
    if glow: p.inputs['Emission Color'].default_value = col(rgb); p.inputs['Emission Strength'].default_value = glow
    if through:   # thin cloth: the sun comes through it
        t = n.new('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value = col([min(1, c * 1.5) for c in rgb]); x = n.new('ShaderNodeMixShader'); x.inputs[0].default_value = through
        l = m.node_tree.links; l.new(p.outputs[0], x.inputs[1]); l.new(t.outputs[0], x.inputs[2]); l.new(x.outputs[0], n['Material Output'].inputs[0])
    if haze: air(m)
    return m
FAR = 11000.
def air(m, far=None, rgb=(.52, .62, .74), much=.95):   # the air between: what is far takes on the colour of the sky
    n, l = m.node_tree.nodes, m.node_tree.links; out = n['Material Output']; was = out.inputs[0].links[0].from_socket
    c = n.new('ShaderNodeCameraData'); d = n.new('ShaderNodeMath'); d.operation = 'DIVIDE'; d.inputs[1].default_value = -(far or FAR); l.new(c.outputs['View Distance'], d.inputs[0])
    e = n.new('ShaderNodeMath'); e.operation = 'EXPONENT'; l.new(d.outputs[0], e.inputs[0]); q = n.new('ShaderNodeMath'); q.operation = 'SUBTRACT'; q.inputs[0].default_value = 1; l.new(e.outputs[0], q.inputs[1])
    k = n.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = much; l.new(q.outputs[0], k.inputs[0])
    g = n.new('ShaderNodeEmission'); g.inputs[0].default_value = col(rgb); g.inputs[1].default_value = 1.; x = n.new('ShaderNodeMixShader'); l.new(k.outputs[0], x.inputs[0]); l.new(was, x.inputs[1]); l.new(g.outputs[0], x.inputs[2]); l.new(x.outputs[0], out.inputs[0])
def mesh(name, v, f, mat=None, smooth=True, parent=None):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, p)) for p in v], [], f); m.update()
    o = bpy.data.objects.new(name, m); S.collection.objects.link(o)
    if mat: m.materials.append(mat)
    if smooth: m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    if parent: o.parent = parent
    return o
def empty(name, parent=None): o = bpy.data.objects.new(name, None); S.collection.objects.link(o); o.parent = parent; o.rotation_mode = 'QUATERNION'; return o
def tube(path, r, sides=10, cap=True):   # a tube along points, one radius to each
    v, f = [], []; path = [Vector(p) for p in path]; r = r if hasattr(r, '__len__') else [r] * len(path)
    for k, p in enumerate(path):
        d = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized(); a = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); b = d.cross(a)
        v += [p + (a * math.cos(2 * math.pi * i / sides) + b * math.sin(2 * math.pi * i / sides)) * r[k] for i in range(sides)]
    for k in range(len(path) - 1): f += [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i) for i in range(sides)]
    if cap: f += [tuple(range(sides))[::-1], tuple(range((len(path) - 1) * sides, len(path) * sides))]
    return v, f
def box(x0, x1, y0, y1, z0, z1): return [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)], [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
def join(parts):
    v, f = [], []
    for a, b in parts: n = len(v); v += a; f += [tuple(i + n for i in q) for q in b]
    return v, f
def ball(c, r, squash=(1, 1, 1), n=12):
    v, f = [], []
    for j in range(n + 1):
        t = math.pi * j / n
        v += [(c[0] + r * squash[0] * math.sin(t) * math.cos(2 * math.pi * i / (2 * n)), c[1] + r * squash[1] * math.sin(t) * math.sin(2 * math.pi * i / (2 * n)), c[2] + r * squash[2] * math.cos(t)) for i in range(2 * n)]
    for j in range(n): f += [(j * 2 * n + i, (j + 1) * 2 * n + i, (j + 1) * 2 * n + (i + 1) % (2 * n), j * 2 * n + (i + 1) % (2 * n)) for i in range(2 * n)]
    return v, f
def wobble(seed, t, speed=1.):   # a hand that holds a camera: slow and quick, never even; about -1 to 1
    r = random.Random(seed); return sum(a * math.sin(6.2832 * f * speed * t + r.uniform(0, 6.28)) for f, a in ((.31, .5), (.73, .28), (1.37, .15), (2.9, .07)))
ease = lambda t: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, t)))
mix = lambda a, b, t: a + (b - a) * t

# ---------------------------------------------------------------- the world
KINDS = np.array([[.05, .10, .13], [.46, .38, .27], [.045, .062, .025], [.034, .050, .021], [.075, .080, .036], [.10, .125, .045], [.13, .115, .068], [.30, .19, .11], [.19, .18, .165], [.80, .83, .88]], np.float32)
def island(step=4, box_=None, name='Island', skip=None):
    """The land as a mesh of `step` metres, all of it or a square (x0, y0, x1, y1), coloured by its kind; skip: a square left open for a finer piece."""
    x0, y0, x1, y1 = box_ or (-2016, -2016, 2016, 2016); xs, ys = np.arange(x0, x1 + 1, step), np.arange(y0, y1 + 1, step); z = H[np.ix_(np.clip(ys + 2016, 0, 4032), np.clip(xs + 2016, 0, 4032))]
    nx, ny = len(xs), len(ys); X, Y = np.meshgrid(xs, ys); v = np.stack([X, -Y, z], -1).reshape(-1, 3).astype(np.float32)
    q = np.arange(nx * ny).reshape(ny, nx); f = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4)
    keep = z[:-1, :-1].ravel() > SEA - 25
    if skip: keep &= ~((X[:-1, :-1] >= skip[0]) & (X[:-1, :-1] < skip[2]) & (Y[:-1, :-1] >= skip[1]) & (Y[:-1, :-1] < skip[3])).ravel()
    f = f[keep]; m = bpy.data.meshes.new(name); m.vertices.add(len(v)); m.vertices.foreach_set('co', v.ravel()); m.loops.add(4 * len(f)); m.loops.foreach_set('vertex_index', f.ravel().astype(np.int32))
    m.polygons.add(len(f)); m.polygons.foreach_set('loop_start', np.arange(0, 4 * len(f), 4, dtype=np.int32)); m.update(calc_edges=True); m.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    maps = np.fromfile(I / 'maps.bin', np.uint8).reshape(4, 1008, 1008); r = np.random.default_rng(3); jit = lambda a: np.clip((a / 4 + 504 + r.normal(0, 1.1, a.shape)).astype(int), 0, 1007)
    j, i = jit(Y), jit(X); c = KINDS[maps[0][j, i]] * (.82 + .36 * r.random(X.shape))[..., None]; s = np.clip(maps[1][np.clip(Y // 4 + 504, 0, 1007), np.clip(X // 4 + 504, 0, 1007)] / 255., 0, 1)[..., None]; c = c * (1 - s) + KINDS[9] * s
    gy, gx = np.gradient(H, 1.); steep = np.clip((np.hypot(gx, gy)[np.ix_(np.clip(ys + 2016, 0, 4032), np.clip(xs + 2016, 0, 4032))] - .7) / .35, 0, 1)[..., None]; c = c * (1 - steep) + np.array([.15, .14, .13]) * steep
    wetn = (z < SEA + 1.2)[..., None]; c = np.where(wetn, np.array([.17, .14, .10]), c)
    a = m.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([c, np.ones_like(c[..., :1])], -1).astype(np.float32).ravel())
    mat = bpy.data.materials.new(name); mat.use_nodes = True; n, l = mat.node_tree.nodes, mat.node_tree.links; q = n.new('ShaderNodeVertexColor'); q.layer_name = 'Col'; l.new(q.outputs[0], n['Principled BSDF'].inputs['Base Color']); n['Principled BSDF'].inputs['Roughness'].default_value = .9; air(mat)
    o = bpy.data.objects.new(name, m); m.materials.append(mat); S.collection.objects.link(o); return o
def sea():
    o = mesh('Sea', [(-30000, -30000, SEA), (30000, -30000, SEA), (30000, 30000, SEA), (-30000, 30000, SEA)], [(0, 1, 2, 3)]); m = paint('Sea', (.012, .035, .045), .12); o.data.materials.append(m)
    n, l = m.node_tree.nodes, m.node_tree.links; t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = .06; t.inputs['Detail'].default_value = 6; g = n.new('ShaderNodeNewGeometry'); l.new(g.outputs['Position'], t.inputs['Vector']); b = n.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .5; b.inputs['Distance'].default_value = 3.; l.new(t.outputs[0], b.inputs['Height']); l.new(b.outputs[0], n['Principled BSDF'].inputs['Normal']); air(m)
    for k, w in enumerate(isle['lakes']):
        v, f = [], []
        for i, j in w['cells']: x, y = 4 * i - 2016, 4 * j - 2016; z = w['pos'][2] / 100; f.append(tuple(range(len(v), len(v) + 4))); v += [(x, -y, z), (x, -y - 4, z), (x + 4, -y - 4, z), (x + 4, -y, z)]
        mesh(f'Lake{k}', v, f, m)
def rivers():
    v, f = [], []
    for r in isle['rivers']:
        p = r['rows'][::2]
        for k, q in enumerate(p):
            a, b = p[max(0, k - 1)], p[min(len(p) - 1, k + 1)]; d = Vector((b['x'] - a['x'], a['y'] - b['y'], 0)).normalized(); s = Vector((-d.y, d.x, 0)) * (q['half'] / 100 + .4); c = Vector((q['x'] / 100, -q['y'] / 100, q['z'] / 100 + .06)); v += [c - s, c + s]
            if k: n = len(v); f.append((n - 4, n - 3, n - 1, n - 2))
    mesh('Rivers', v, f, paint('River', (.05, .08, .08), .1, haze=True))
CLEAR = 2.4   # metres without a tree round the place where he comes down
def firs(box_=None, much=1., near=None):
    """Trees as plain cones, thick where the island's wood is thick. near: (x, y, r) a place whose trees are listed and made finer."""
    r = np.random.default_rng(11); x0, y0, x1, y1 = box_ or (-2000, -2000, 2000, 2000); n = int((x1 - x0) * (y1 - y0) / 31 * much); x, y = r.uniform(x0, x1, n), r.uniform(y0, y1, n); maps = np.fromfile(I / 'maps.bin', np.uint8).reshape(4, 1008, 1008)
    b = maps[0][(y / 4 + 504).astype(int), (x / 4 + 504).astype(int)]; want = np.array([0, 0, .30, .46, .07, .11, .02, 0, .02, .02])[b]; clump = .55 + .45 * np.sin(x / 37 + 1.7 * np.sin(y / 53)) * np.sin(y / 41 + 1.3 * np.sin(x / 61)); z = H[np.clip(y + 2016, 0, 4032).astype(int), np.clip(x + 2016, 0, 4032).astype(int)]
    ok = (r.random(n) < want * clump * 1.5) & (z > SEA + 1.5) & (maps[3][(y / 4 + 504).astype(int), (x / 4 + 504).astype(int)] == 0) & (np.hypot(x - 60, y - 120) > 14) & (np.hypot(x - 92, y - 98) > CLEAR)
    x, y, z = x[ok], y[ok], z[ok]; h = r.uniform(9, 21, len(x)) * np.where(b[ok] >= 8, .55, 1); v, f = [], []; sides = 6
    ang = np.arange(sides) * 2 * np.pi / sides; V = []
    for lo, hi, rad in ((.10, .62, .20), (.38, .86, .145), (.66, 1., .09)):
        ring = np.stack([x[:, None] + np.cos(ang) * (h * rad)[:, None], -y[:, None] + np.sin(ang) * (h * rad)[:, None], np.repeat((z + h * lo)[:, None], sides, 1)], -1); tip = np.stack([x, -y, z + h * hi], -1)[:, None]; V.append(np.concatenate([ring, tip], 1))
    V = np.concatenate(V, 1); per = 3 * (sides + 1); F = np.array([(t * (sides + 1) + i, t * (sides + 1) + (i + 1) % sides, t * (sides + 1) + sides) for t in range(3) for i in range(sides)])
    vv = V.reshape(-1, 3).astype(np.float32); ff = (F[None] + (np.arange(len(x)) * per)[:, None, None]).reshape(-1, 3); m = bpy.data.meshes.new('Firs'); m.vertices.add(len(vv)); m.vertices.foreach_set('co', vv.ravel()); m.loops.add(3 * len(ff)); m.loops.foreach_set('vertex_index', ff.ravel().astype(np.int32)); m.polygons.add(len(ff)); m.polygons.foreach_set('loop_start', np.arange(0, 3 * len(ff), 3, dtype=np.int32)); m.update(calc_edges=True)
    o = bpy.data.objects.new('Firs', m); m.materials.append(paint('Fir', (.022, .040, .018), .85, haze=True)); S.collection.objects.link(o)
    if near:
        k = np.hypot(x - near[0], y - near[1]) < near[2]; parts = [tube([(a, -b_, c - .3), (a, -b_, c + e * .9)], [e * .017, .03], 8) for a, b_, c, e in zip(x[k], y[k], z[k], h[k])]
        if parts: mesh('Trunks', *join(parts), paint('Bark', (.075, .052, .038), .9))
        return [(a, b_, c, e) for a, b_, c, e in zip(x[k], y[k], z[k], h[k])]
def clouds(z=790., box_=(-4600, -900, -1500, 1700), n=300, seed=4, hole=None, big=1.):
    """A floor of cloud: heaps of white balls in grey blocks. The finished shots replace it with real volume."""
    r = random.Random(seed); parts = []; m = paint('Cloud', (.86, .88, .92), 1., haze=True)
    for _ in range(n):
        x, y = r.uniform(box_[0], box_[2]), r.uniform(box_[1], box_[3])
        if hole and math.hypot(x - hole[0], y - hole[1]) < hole[2]: continue
        s = r.uniform(45, 130) * big
        for _ in range(4): parts.append(ball((x + r.gauss(0, s * .8), -y + r.gauss(0, s * .8), z + r.gauss(0, 14)), s * r.uniform(.5, 1), (1.25, 1.25, .30), 7))
    return mesh('Clouds', *join(parts), m)
def light(sun=SUN, strength=4.2, sky=.55):
    s = bpy.data.lights.new('Sun', 'SUN'); s.energy = strength; s.angle = math.radians(.54); s.color = (1., .90, .76); o = bpy.data.objects.new('Sun', s); S.collection.objects.link(o); o.rotation_euler = (-sun).to_track_quat('-Z', 'Y').to_euler()
    w = S.world; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; bg = n['Background']; t = n.new('ShaderNodeTexSky')
    kinds = [i.identifier for i in t.bl_rna.properties['sky_type'].enum_items]; t.sky_type = next(k for k in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING', 'HOSEK_WILKIE') if k in kinds)
    for k, v in (('sun_disc', False), ('sun_elevation', math.asin(sun.z)), ('sun_rotation', math.atan2(sun.x, sun.y)), ('altitude', 300.), ('air_density', 1.), ('aerosol_density', 1.2), ('dust_density', 1.2)):
        try: setattr(t, k, v)
        except AttributeError: pass
    l.new(t.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = sky * (.35 if FINAL else .35)

# ---------------------------------------------------------------- who and what: the models of Art/blender/film.py, taken from Art/film/<name>.blend
ORANGE, BLUE, OLIVE = (.62, .19, .03), (.05, .16, .42), (.15, .16, .065)
def bring(name, parent=None, at=(0, 0, 0)):
    """The model under an empty at `at` from it; returns the empty and the parts by their names"""
    with bpy.data.libraries.load(str(ROOT / f'Art/film/{name}.blend')) as (have, want): names = tuple(have.objects); want.objects = list(names)
    e = empty(name, parent); h = empty(name + 'At', e); h.location = at; got = dict(zip(names, want.objects))
    for o in got.values():
        S.collection.objects.link(o)
        if o.parent is None: o.parent = h
    return e, got
def carried(o, cloth_='GX_PackCanvas'):
    """A canvas bag that has been packed and carried: soft between its seams, rubbed pale and dirty in patches, its weave to be seen"""
    d = o.modifiers.new('Fine', 'SUBSURF'); d.subdivision_type = 'SIMPLE'; d.levels = d.render_levels = 3
    for k, (size, deep) in enumerate(((.16, .016), (.055, .007))): x = bpy.data.textures.new(f'Sag{k}', 'CLOUDS'); x.noise_scale = size; x.noise_depth = 1; q = o.modifiers.new(f'Sag{k}', 'DISPLACE'); q.texture = x; q.strength = deep; q.mid_level = .58; q.texture_coords = 'LOCAL'
    for m in o.data.materials:
        if not m.name.startswith(cloth_) or 'Worn' in m.node_tree.nodes: continue
        N, l = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); c = b.inputs['Base Color']; at = N.new('ShaderNodeTexCoord'); n = N.new('ShaderNodeTexNoise'); n.name = 'Worn'; n.inputs['Scale'].default_value = 11.; n.inputs['Detail'].default_value = 9; n.inputs['Roughness'].default_value = .66; l.new(at.outputs['Object'], n.inputs[0]); r = N.new('ShaderNodeMapRange'); [setattr(r.inputs[k], 'default_value', v) for k, v in ((1, .33), (2, .70), (3, .50), (4, 1.45))]; l.new(n.outputs[0], r.inputs[0]); x = N.new('ShaderNodeVectorMath'); x.operation = 'SCALE'; x.inputs[0].default_value = c.default_value[:3]
        if c.links: l.new(c.links[0].from_socket, x.inputs[0])
        l.new(r.outputs[0], x.inputs['Scale']); l.new(x.outputs[0], c); a = N.new('ShaderNodeMath'); a.operation = 'ADD'
        for k, way in enumerate('XYZ'[:2]): w = N.new('ShaderNodeTexWave'); w.bands_direction = way; w.inputs['Scale'].default_value = 150.; w.inputs['Distortion'].default_value = 1.4; l.new(at.outputs['Object'], w.inputs[0]); l.new(w.outputs[1], a.inputs[k])
        u = N.new('ShaderNodeBump'); u.inputs['Distance'].default_value = .0007; u.inputs['Strength'].default_value = .6; l.new(a.outputs[0], u.inputs['Height']); i = b.inputs['Normal']
        if i.links: l.new(i.links[0].from_socket, u.inputs['Normal'])
        l.new(u.outputs[0], i); [l.remove(k) for k in list(b.inputs['Roughness'].links)]; b.inputs['Roughness'].default_value = .92
def plane(glass='Whole', door=True, prop='turning'):
    """Nose to +X, left wing to +Y; the origin 17 cm over the cabin's floor. The door is on the right, x -1.04 to -.03; seats at x .37 and -.57, y -.285 and .285, their tops at z .26; the step at (-.40, -.80, -.41)."""
    e, q = bring('Plane', at=(.15, 0, -1.255)); e['q'] = 0; PARTS[e.name] = q; show_glass(e, glass); q['Plane_Door'].hide_render = not door
    if prop == 'turning':   # no shutter sees the blades: the disc they make
        p = q['Plane_Propeller']; clear_ = paint('Unseen', (0, 0, 0), alpha=0.); p.data.materials[[m.name.split('.')[0] for m in p.data.materials].index('GX_Blade')] = clear_; n = 48; v = [(0, r * math.cos(6.2832 * i / n), r * math.sin(6.2832 * i / n)) for r in (.15, .88, .99) for i in range(n)]
        mesh('Disc', v, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in (0,) for i in range(n)], paint('Disc', (.03, .03, .03), .6, alpha=.13), parent=e).location = (2.75, 0, .345); mesh('DiscTip', v, [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)], paint('DiscTip', (.55, .38, .05), .6, alpha=.16), parent=e).location = (2.75, 0, .345)
    return e
PARTS = {}
def show_glass(e, which, f=None):
    for g in ('Whole', 'Cracked', 'Holed'):
        o = PARTS[e.name]['Plane_Screen' + g]; o.hide_render = g != which
        if f is not None: o.keyframe_insert('hide_render', frame=f)
def craze(e, holed, hit=None):
    """Safety glass gone white: a net of cracks, closest and milky round the blow. hit: the frame it comes in"""
    q = PARTS[e.name]; a, b = q['Plane_ScreenCracked'], q['Plane_ScreenHoled']; there = {tuple(round(c, 3) for c in p.center) for p in b.data.polygons}; gone = [p.center for p in a.data.polygons if tuple(round(c, 3) for c in p.center) not in there]; mid = sum(gone, Vector()) / max(1, len(gone))
    src = b if holed else a; o = src.copy(); o.data = src.data.copy(); o.name = 'Plane_Craze'; S.collection.objects.link(o); o.hide_render = False; o.data.materials.clear(); o.modifiers.new('Off', 'DISPLACE').strength = -.004 if holed else .004; m = paint('Craze', (.90, .93, .95), .55, through=.45); o.data.materials.append(m)
    t = m.node_tree; N, L = t.nodes.new, t.links.new; co = N('ShaderNodeTexCoord'); r = N('ShaderNodeVectorMath'); r.operation = 'DISTANCE'; r.inputs[1].default_value = mid; L(co.outputs['Object'], r.inputs[0]); total = None
    def mth(op, x, y=None, clamp=False):
        n = N('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for k, w in enumerate((x, y)):
            if w is None: continue
            if isinstance(w, (int, float)): n.inputs[k].default_value = w
            else: L(w, n.inputs[k])
        return n.outputs[0]
    for scale, thin, reach in ((9., .045, .75), (26., .08, .42), (70., .13, .20)):   # long cracks, shorter ones between them, crumbs at the blow
        v = N('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = scale; v.inputs['Randomness'].default_value = 1.; L(co.outputs['Object'], v.inputs['Vector']); line = mth('MULTIPLY', mth('SUBTRACT', 1., mth('DIVIDE', v.outputs[0], thin), True), mth('SUBTRACT', 1.15, mth('DIVIDE', r.outputs['Value'], reach), True)); total = line if total is None else mth('MAXIMUM', total, line)
    milk = mth('MULTIPLY', mth('SUBTRACT', 1., mth('DIVIDE', r.outputs['Value'], .46), True), .62 if not holed else .40); a_ = mth('ADD', total, milk, True)
    clear_ = N('ShaderNodeBsdfTransparent'); x = N('ShaderNodeMixShader'); out = t.nodes['Material Output']; was = out.inputs[0].links[0].from_socket; L(a_, x.inputs[0]); L(clear_.outputs[0], x.inputs[1]); L(was, x.inputs[2]); L(x.outputs[0], out.inputs[0])
    if hit is not None:
        for f, h in ((1, True), (hit, False)): o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
    return o
def mist(T, first, last, n=26, dim=.19, bright=.78):
    """The inside of a cloud the plane flies through: thin veils across its way, first to last metres ahead of where it is at T. The last one opens the view."""
    m = bpy.data.materials.new('Mist'); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes['Principled BSDF']); N, L = t.nodes.new, t.links.new; g, z, c = N('ShaderNodeNewGeometry'), N('ShaderNodeTexNoise'), N('ShaderNodeCameraData'); z.inputs['Scale'].default_value = 1 / 38.; z.inputs['Detail'].default_value = 5.; L(g.outputs['Position'], z.inputs['Vector'])
    a = N('ShaderNodeMapRange'); a.inputs['From Min'].default_value, a.inputs['From Max'].default_value, a.inputs['To Min'].default_value, a.inputs['To Max'].default_value = .34, .66, dim * .35, dim * 1.75; L(z.outputs[0], a.inputs['Value']); d = N('ShaderNodeMapRange'); d.inputs['From Min'].default_value, d.inputs['From Max'].default_value = 1.5, 22.; L(c.outputs['View Distance'], d.inputs['Value'])
    k = N('ShaderNodeMath'); k.operation = 'MULTIPLY'; L(a.outputs[0], k.inputs[0]); L(d.outputs[0], k.inputs[1]); x, clear_, e = N('ShaderNodeMixShader'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeEmission'); e.inputs[0].default_value = (.86, .91, 1., 1); e.inputs[1].default_value = bright; L(k.outputs[0], x.inputs[0]); L(clear_.outputs[0], x.inputs[1]); L(e.outputs[0], x.inputs[2]); L(x.outputs[0], t.nodes['Material Output'].inputs[0])
    w = Vector((math.cos(HEAD), math.sin(HEAD), 0)); s = Vector((-w.y, w.x, 0)); u = Vector((0, 0, 1)); p = B(plane_at(T)); v, f = [], []
    for i in range(n): q = p + w * (first + (last - first) * i / (n - 1)); v += [q - s * 500 - u * 260, q + s * 500 - u * 260, q + s * 500 + u * 260, q - s * 500 + u * 260]; f.append(tuple(range(4 * i, 4 * i + 4)))
    o = mesh('Mist', v, f, m); o.visible_shadow = False; return o
def thicker(e, much): q = PARTS[e.name]['Canopy_Lines'].modifiers.new('Thick', 'DISPLACE'); q.strength = much; q.mid_level = 0.   # a line of 4 mm is lost at thirty metres
BODIES = []
soil = land   # the ground a thing lies on: the finished wood has a floor of its own
exec(compile((Path(__file__).parent / 'riders.py').read_text(encoding='utf-8'), 'riders.py', 'exec'), globals())
class Body:
    """A figure. root: its hips, looking to +X. Hands follow what hand() says, in the space of `parent` (or the world)."""
    LOOK = dict(Nigar='FigureOrange', Rauf='FigureBlue', You='FigureOlive')
    def __init__(s, who, parent=None, mine=False):   # mine: seen through its own eyes, so its head is taken off
        late = 200 <= NOW % 1000 < 300; who += 'Work' if late and who + 'Work' in s.LOOK else ''   # at the lighthouse and in the endings: their own clothes, no harness
        BODIES.append(s); s.who = who; s.root, q = bring(s.LOOK[who], parent, (-.014, 0, -.889)); s.arm = q['Figure_Bones']; s.parent = parent; s.poses, s.to, s.extra = {}, {}, {}; B_ = s.arm.pose.bones
        for t in list(s.arm.animation_data.nla_tracks): s.arm.animation_data.nla_tracks.remove(t)
        for a in [a for a in bpy.data.actions if a.name.startswith('Pose_') and a.name.count('.') == bpy.data.actions[-1].name.count('.') or a.name.startswith('Pose_')]:
            n = a.name.split('.')[0][5:]
            if n in s.poses: continue
            s.arm.animation_data.action = a
            if s.arm.animation_data.action_slot is None: s.arm.animation_data.action_slot = a.slots[0]
            S.frame_set(1); s.poses[n] = {b.name: b.rotation_quaternion.copy() for b in B_}
        s.arm.animation_data_clear(); s.rest = {b.name: b.matrix_local.to_3x3() for b in s.arm.data.bones}; at = {b.name: b.head_local.copy() for b in s.arm.data.bones}; s.side = {}
        for k, sign in (('L', -1), ('R', 1)):
            w = at['wrist.' + k]; d = (at['finger3-1.' + k] - w).normalized(); a = (at['finger2-1.' + k] - at['finger5-1.' + k]); back = (d.cross(a) * sign).normalized(); back = (back - d * back.dot(d)).normalized(); s.side[k] = (d, back)
        skin = next(o for o in q.values() if o.type == 'MESH'); d = skin.data; soft = {v for p in d.polygons if d.materials[p.material_index].name.startswith(('GX_PackCanvas', 'GX_Webbing')) for v in p.vertices if d.vertices[v].co.x < -.115 and d.vertices[v].co.z > .8}
        coat = [d.vertices[v] for v in {v for p in d.polygons if d.materials[p.material_index].name.startswith('GX_Jacket') for v in p.vertices} if d.vertices[v].co.x < -.05 and abs(d.vertices[v].co.y) < .12]
        rows = []   # the pack hung stiff from one bone and stood off a bent back: it goes with the coat behind it now, height by height
        for k in range(12):
            z = .92 + .04 * k; near = [v for v in coat if abs(v.co.z - z) < .05]; row = {}
            for v in near:
                for g in v.groups: row[g.group] = row.get(g.group, 0) + g.weight / len(near)
            rows.append(row)
        for v in soft:
            d.vertices[v].co.x += .06   # and lies against him: it was made six centimetres off his back
            k = min(10.999, max(0, (d.vertices[v].co.z - .92) / .04)); i = int(k); row = {g: rows[i].get(g, 0) * (1 - k + i) + rows[i + 1].get(g, 0) * (k - i) for g in {*rows[i], *rows[i + 1]}}
            for g in list(d.vertices[v].groups): skin.vertex_groups[g.group].remove([v])
            for g, w in row.items(): skin.vertex_groups[g].add([v], w, 'REPLACE')
        s.pose(Sit=1)
        if mine:
            import bmesh
            o = next(o for o in q.values() if o.type == 'MESH'); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[v for v in b.verts if v.co.z > 1.475 and abs(v.co.y) < .17], context='VERTS'); b.to_mesh(o.data); b.free()
        s.rider = None
        if (not mine or late or NOW < 100 and who == 'You') and (late and who in RIDER or who in RIDER and (NOW < 100 or NOW == 122) or NOW in WORKS and who in WORK or NOW > 300) and (ROOT / f'Art/film/Rider{RIDER[who]}.blend').exists():
            for o in q.values():
                if o.type == 'MESH': o.hide_render = o.hide_viewport = True
            s.rider = Rider(s); mine and s.rider.headless()
    def pose(s, f=None, **mix_):
        for b in s.arm.pose.bones:
            q = Quaternion((0, 0, 0, 0)); first = None
            for n, w in mix_.items(): p = s.poses[n][b.name]; first = first or p; q += p * (w if p.dot(first) >= 0 else -w)
            b.rotation_quaternion = q.normalized() @ s.extra.get(b.name, Quaternion())
            if f: b.keyframe_insert('rotation_quaternion', frame=f)
    def bend(s, bone, axis, turn): M_ = s.rest[bone]; s.extra[bone] = (M_.inverted() @ Matrix.Rotation(turn, 3, Vector(axis)) @ M_).to_quaternion()   # call pose() after it
    def curl(s, k, much, thumb=.3):   # fingers towards the palm, radians a joint
        d, back = s.side[k]; ax = d.cross(-back)
        for n in (2, 3, 4, 5):
            for j in (1, 2, 3): s.bend(f'finger{n}-{j}.{k}', ax, much * (1. if j > 1 else .7))
        for j in (2, 3): s.bend(f'finger1-{j}.{k}', ax, thumb)
    def hand(s, k, tip, way, back, grip=.15):
        """The fingertips at tip, the hand pointing along way, its back towards back. Returns what has to be keyed."""
        if k not in s.to:
            w = s.to[k] = empty('Wrist' + k, s.parent); c = s.arm.pose.bones['lowerarm02.' + k].constraints.new('IK'); c.target = w; c.chain_count = 4; c.iterations = 60; r = s.arm.pose.bones['wrist.' + k].constraints.new('COPY_ROTATION'); r.target = w
        d0, b0 = s.side[k]; d = Vector(way).normalized(); b = Vector(back); b = (b - d * b.dot(d)).normalized(); R0, R1 = (Matrix((d_, b_.cross(d_), b_)).transposed() for d_, b_ in ((d0, b0), (d, b)))
        w = s.to[k]; w.rotation_quaternion = (R1 @ R0.transposed() @ s.rest['wrist.' + k]).to_quaternion(); w.location = Vector(tip) - d * grip; return w
    def eye(s): return s.root.matrix_basis @ Vector((.165, 0, .69))
def canopy(name):
    """Hangs its man from the origin (his hips): the harness at his shoulders, the cloth 6 to 8 m up."""
    e, q = bring('Canopy' + name, at=(-.02, 0, .45)); PARTS[e.name] = q; return e
def opened(e, k, f):   # 0 a streamer, 1 full
    q = PARTS[e.name]; key_ = q['Canopy_Cloth'].data.shape_keys.key_blocks['Closed']; key_.value = min(1, max(0, 1 - k)); key_.keyframe_insert('value', frame=f); s = mix(.12, 1, min(1.1, k)); q['Canopy_Lines'].scale = (s, s, 1); q['Canopy_Lines'].keyframe_insert('scale', frame=f)
def geese(n, spread, seed=3):
    """n geese that beat their wings each in its own time: [(root, place in the flock, a number of its own, yaw)]"""
    e, q = bring('Goose'); arm, m = q['Goose_Bones'], q['Goose']; act = next(a for a in bpy.data.actions if a.name.startswith('WingBeat')); r = random.Random(seed); out = []
    for k in range(n):
        g = empty(f'Goose{k}'); a, b = arm.copy(), m.copy(); a.animation_data_clear(); [S.collection.objects.link(o) for o in (a, b)]; a.parent = g; b.parent = a; b.modifiers[0].object = a; t = a.animation_data_create().nla_tracks.new(); s = t.strips.new('Beat', 1, act); s.scale = r.uniform(.92, 1.15); s.repeat = 60; s.frame_start = -r.uniform(8, 16)
        out.append((g, Vector([r.gauss(0, k_) for k_ in spread]), r.uniform(0, 6.28), r.uniform(-.2, .2)))
    arm.hide_render = m.hide_render = True; return out
def feathers(n, seed=6, parent=None):
    """[(object, a direction, turning speeds, how late)]"""
    e, q = bring('Feathers'); kinds = list(q.values()); r = random.Random(seed); out = []
    for k in range(n): o = bpy.data.objects.new(f'Fe{k}', r.choice(kinds).data); S.collection.objects.link(o); o.parent = parent; out.append((o, Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .8))), [r.uniform(-9, 9) for _ in range(3)], r.uniform(0, .5)))
    for o in kinds: o.hide_render = True
    return out
def receiver(parent=None): e, q = bring('Receiver', parent, (0, 0, -.06)); PARTS[e.name] = q; return e, q['Receiver_Knob'], q['Receiver_Needle']
def chart(parent, ring=False):
    """A sheet of sea chart, .48 x .34 m: water, depths, no land (Tools/notes_art.py); ring: with what Rauf has drawn on it when he had seen the island"""
    n = 13; v, f = [], []
    for j in range(n):
        for i in range(n): x, y = i / (n - 1) - .5, j / (n - 1) - .5; v.append((x * .48, y * .34, .018 * math.sin(6.2 * x + 2 * y) + .012 * abs(math.sin(9.42 * (x + .5)))))
    f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(n - 1) for i in range(n - 1)]; m = paint('Chart', (1, 1, 1), .9, through=.25); t = m.node_tree; tex = t.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(str(ROOT / 'Art/film' / ('chart_ring.jpg' if ring else 'chart_plain.jpg'))); t.links.new(tex.outputs[0], t.nodes['Principled BSDF'].inputs['Base Color'])
    o = mesh('Chart', v, f, m, parent=parent); uv = o.data.uv_layers.new().data
    for poly in o.data.polygons:
        for l in poly.loop_indices: c = o.data.vertices[o.data.loops[l].vertex_index].co; uv[l].uv = (c.x / .48 + .5, c.y / .34 + .5)
    o.rotation_mode = 'QUATERNION'; return o
def wreck():
    x, y, z = [a / 100 for a in next(p['pos'] for p in isle['places'] if p['kind'] == 'Wreck')]; e = empty('Sevil'); m = paint('Rust', (.16, .07, .035), .9, haze=True)
    mesh('Hull', *join([([(-19, -3, 0), (-19, 3, 0), (14, 3.4, 0), (20, 0, 2), (14, -3.4, 0), (-19, -4.2, 6), (-19, 4.2, 6), (14, 4.6, 6.6), (21.5, 0, 8.2), (14, -4.6, 6.6)], [(0, 1, 6, 5), (1, 2, 7, 6), (2, 3, 8, 7), (3, 4, 9, 8), (4, 0, 5, 9), (5, 6, 7, 8, 9)]), box(-15, -7, -2.8, 2.8, 6, 11.5), tube([(6, 0, 6), (6, 0, 14)], .16)]), m, False, e); e.location = (x, -y, z - 1.2); e.rotation_quaternion = Euler((.13, -.07, math.radians(-48))).to_quaternion(); return e

# ---------------------------------------------------------------- keys
cam = None
def camera(lens, f=0., near=.03, far=60000.):
    global cam
    c = bpy.data.cameras.new('Cam'); c.lens = lens; c.clip_start, c.clip_end = near, far; cam = bpy.data.objects.new('Cam', c); S.collection.objects.link(cam); S.camera = cam; cam.rotation_mode = 'QUATERNION'
    if f: c.dof.use_dof = True; c.dof.aperture_fstop = f
    return cam
def look(at, to, roll=0., shake=0., t=0., seed=1, quick=1.):   # place the camera; shake in degrees
    q = (to - at).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), roll)
    q = q @ Euler([math.radians(shake) * wobble(seed + k, t, quick) for k in range(3)]).to_quaternion(); cam.location = at; cam.rotation_quaternion = q
def key(o, f, *what):
    for w in what or ('location', 'rotation_quaternion'): o.keyframe_insert(w, frame=f)
def put_plane(e, T, bank=0., pitch=0.): e.location = B(plane_at(T)); e.rotation_quaternion = Euler((bank, pitch, HEAD)).to_quaternion()
def shake(t, much, seed=40): return Vector([much * wobble(seed + k, t, 6.) for k in range(3)])
def ring_of(T_open, T):   # how a canopy bursts open: 0 a streamer, 1 full
    q = (T - T_open) / .9; return .06 if q < 0 else min(1.12 - .12 * ease((q - 1) / 1.2), .06 + 1.06 * ease(q)) if q < 2.2 else 1.
def hang(e, fig, n, T, f, sway=6., seed=9):   # a jumper under a canopy: swings, the cloth breathes
    p = B(who_at(n, T)); w = Euler((math.radians(sway) * wobble(seed, T, .7), math.radians(sway) * wobble(seed + 1, T, .7), .4 + .25 * wobble(seed + 2, T, .15))).to_quaternion(); k = ring_of(OPEN[n], T)
    e.location = p; e.rotation_quaternion = w; b = 1 + .02 * wobble(seed + 3, T, 1.6); e.scale = (b, b, 1); opened(e, k, f)
    if fig: fig.location = p; fig.rotation_quaternion = w


# ---------------------------------------------------------------- the shots. Each builds its scene and returns a function that sets everything for a time t in it (frame f) and gives back what has moved.
EXPOSE = {2: 1.1, 4: .1, 5: .5, 6: .6, 8: .9, 10: .7, 11: .3, 15: .6, 16: 1., 17: .8, 18: .5}   # stops: the cabin is darker than the sky
SEAT = {'Nigar': (.35, .285, .37), 'Rauf': (.28, -.285, .37), 'You': (-.66, .285, .37)}
def window(e, at, to, watts):   # what comes in through a side window: the wing keeps the sun itself out
    q = bpy.data.lights.new('Window', 'AREA'); q.shape = 'RECTANGLE'; q.size, q.size_y = .55, .32; q.energy = watts; q.color = (1., .93, .82); o = bpy.data.objects.new('Window', q); S.collection.objects.link(o); o.parent = e; o.rotation_mode = 'QUATERNION'; o['at'] = at; o.location = at; o.rotation_quaternion = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y'); return o
def seated(e, *who):
    out = []
    for w in who: b = Body(w, e, w == 'You'); b.root.location = SEAT[w]; out.append(b)
    return out
def steer(n, d=Vector()):   # both hands on the yoke
    return [n.hand('L', Vector((.86, .285 + .135, .60)) + d, (.75, -.25, -.1), (.2, .8, .5)), n.hand('R', Vector((.86, .285 - .135, .60)) + d, (.75, .25, -.1), (.2, -.8, .5))]
def hold(r, sheet, spread=.17):   # both hands under the edges of the chart
    m = sheet.matrix_basis; fat = .012 if getattr(r, 'rider', None) else 0.; return [r.hand(k, m @ Vector((s * spread, -.10 + fat, -.01 - fat)), m.to_3x3() @ Vector((-s * .45, .8, .15)), m.to_3x3() @ Vector((s * .6, 0, -1))) for k, s in (('L', -1), ('R', 1))]
def s02():
    light(SUN_AIR); e = plane(); g = window(e, (.15, .72, 1.12), (-.30, .2, .6), 16); you, = seated(e, 'You'); L = camera(70, 2.8); r, k, n = receiver(e); island(8); sea(); clouds(n=160)
    def go(t, f):
        T = -142 + t; put_plane(e, T, .10 * wobble(3, t, .5), .01 * wobble(4, t)); d = shake(t, .0011); r.location = Vector((-.30, .205, .585)) + d; r.rotation_quaternion = Euler((0, -.75, math.pi)).to_quaternion(); turn = ease((t - 1.5) / .3) * .5; k.rotation_quaternion = Euler((turn, 0, 0)).to_quaternion()
        n.rotation_quaternion = Euler((.35 + .10 * wobble(7, t, 3) - .35 * ease((t - 1.6) / .5), 0, 0)).to_quaternion(); rot = r.matrix_basis if False else Matrix.LocRotScale(r.location, r.rotation_quaternion, None); knob = rot @ Vector((.032, .023, -.020)); left = rot @ Vector((.0, -.045, -.01))
        w = you.hand('R', knob, (.62, .50, -.35), (-.25 + turn * .5, -.35, 1), .165); u = you.hand('L', left + Vector((.05, -.01, .0)), (.75, -.55, .05), (-.2, .75, .45), .13); at = e.matrix_basis @ Vector((-.56 + .05 * ease(t / 4), .26, 1.03)); to = e.matrix_basis @ (r.location + Vector((.0, -.01, -.005))); look(at, to, .05, .25, t, 11); L.data.dof.focus_distance = (to - at).length; g.location = Vector(g['at']) + Vector((.22 * wobble(6, t, .5), 0, .05 * wobble(5, t, .5))); return [e, r, k, n, w, u, g]
    you.curl('R', .45, .35); you.curl('L', .55, .4); you.pose(Sit=1); return go
def s03():
    light(SUN_AIR); e = plane(); n, r = seated(e, 'Nigar', 'Rauf'); n.pose(Fly=1); camera(35); clouds(z=800, n=520, box_=(-9000, -2600, -5100, 800), big=1.3); clouds(z=770, n=300, box_=(-9000, -2600, -5400, 800), seed=8, big=1.7); island(8); sea()
    def go(t, f):
        T = -138 + t; put_plane(e, T, .05 * wobble(3, t, .6), .012 * wobble(4, t, .6)); e.location.z += .5 * wobble(5, t, .5); at = e.location + e.rotation_quaternion @ Vector((4.5 - 4 * ease(t / 5), 15, 2.4 + .3 * wobble(6, t, .5))); look(at, e.location + e.rotation_quaternion @ Vector((-.8 - .6 * t / 5, 0, .5)), 0, .5, t, 12); return [e, *steer(n)]
    return go
def s04():
    light(SUN_AIR); e = plane(); n, r = seated(e, 'Nigar', 'Rauf'); camera(26); c = chart(e); T1 = -33.; mist(T1, 14, 66); island(4); sea(); rivers(); firs(much=.6); clouds(z=640, n=34, box_=(-2500, -1500, -1500, 1500))
    def go(t, f):
        T = T1 + t; put_plane(e, T, .03 * wobble(3, t, .5), .165 - .02 * ease(t / 7) + .010 * wobble(4, t, .6)); e.rotation_quaternion = Euler((0, 0, .16)).to_quaternion() @ e.rotation_quaternion; d = shake(t, .004); at = e.matrix_basis @ (Vector((-.24, .0, 1.19)) + d); to = e.matrix_basis @ Vector((3., -.0 - .04 * ease(t / 6), .62)); look(at, to, 0, .5, t, 13)
        tilt = ease((t - 4.1) / .5); turn = ease((t - 1.0) / .8) * (1 - ease((t - 4.0) / .6)); c.location = Vector((.55, -.25, .60)) + .4 * d; c.rotation_quaternion = Euler((-.15, -.85, -.10)).to_quaternion() @ Euler((0, 0, -math.pi / 2)).to_quaternion()
        n.bend('head', (.4, 0, 1), -.45 * tilt + .06 * wobble(8, t)); n.bend('neck01', (0, 1, 0), .10 * tilt); n.pose(f, Fly=1); r.bend('head', (0, .5, 1), .75 * turn + .06 * wobble(9, t)); r.pose(f, Sit=1); return [e, c, *steer(n, .3 * d), *hold(r, c)]
    return go
def s05():
    light(SUN_AIR); e = plane(); g = window(e, (-.35, .72, 1.12), (-.58, -.3, .5), 34); r = Body('Rauf', e); r.root.location = (-.11, -.12, .46); r.root.rotation_quaternion = Euler((0, .35, 2.75)).to_quaternion(); r.curl('L', .35, .3); r.curl('R', .5, .45); r.pose(Sit=1); L = camera(50, 2.8); p, q = bring('Pack', e); PARTS[p.name] = q; carried(q['Pack_Body']); card, stitch = q['Pack_Card'], q['Pack_Stitches']; card.rotation_mode = 'QUATERNION'; island(8); sea()
    thread = mesh('Pulled', *tube([(0, .05 * math.sin(k * 1.1) * (k / 9), .16 * k / 9) for k in range(10)], .0011, 6), paint('Thread', (.62, .58, .46), .9), parent=e)
    def go(t, f):
        put_plane(e, -128 + t, .16 * wobble(3, t, .45), 0); d = shake(t, .002); up = ease(t / .8) * (1 - ease((t - 2.0) / .5)); p.location = Vector((-.60, -.33, .29)) + d; p.rotation_quaternion = Euler((0, 0, .10)).to_quaternion(); card.rotation_quaternion = Euler((-.95 * up, 0, 0)).to_quaternion() @ Euler((0, 0, math.pi)).to_quaternion(); card.location = Vector((-.06, -.03, .262 + .040 * up)) + Euler((-.95 * up, 0, 0)).to_matrix() @ Vector((.148, -.018, 0)); m = Matrix.LocRotScale(p.location, p.rotation_quaternion, None); c = Euler((-.95 * up, 0, 0)).to_matrix()
        edge = m @ (Vector((-.06, -.03, .262 + .040 * up)) + c @ Vector((.150, -.03, .012))); tail = m @ Vector((.02, .245, .085)); pull = ease((t - 2.5) / 1.0); hold_ = ease((t - 2.0) / .5); tip = edge.lerp(tail + Vector((.10, .07, .10)) * pull, hold_); w = r.hand('L', tip, Vector((-.75, -.25, -.45)).lerp(Vector((-.7, -.1, -.7)), hold_), (.1, .75, .65), .145)
        stitch.scale = (1 - .55 * pull, 1, 1); a = tail + Vector((-.05 * pull, 0, 0)); v = tip - a; thread.location = a; thread.rotation_mode = 'QUATERNION'; thread.rotation_quaternion = v.to_track_quat('Z', 'Y'); thread.scale = (1 - pull * .7, 1 - pull * .7, max(.001, hold_) * max(.05, v.length / .16))
        at = e.matrix_basis @ Vector((-.42, .30, .92)); to = e.matrix_basis @ (Vector((-.55, -.34 + .16 * hold_, .56 - .10 * hold_)) + d); look(at, to, 0, .45, t, 14); L.data.dof.focus_distance = (e.matrix_basis @ tip - at).length; g.location = Vector(g['at']) + Vector((.25 * wobble(6, t, .5), 0, .05 * wobble(5, t, .5))); return [e, p, card, stitch, thread, w, g]
    return go
def fly(fl, mid, way, t, out):
    for g, off, ph, yaw in fl: g.location = mid + off + Vector((0, 0, .06 * math.sin(26 * t + ph))); g.rotation_quaternion = Euler((0, -.08, way + yaw)).to_quaternion(); out.append(g)
def s06():
    light(SUN_AIR); e = plane(); n, r = seated(e, 'Nigar', 'Rauf'); camera(28); clouds(z=850, n=260, box_=(-1900, -500, 200, 1200)); island(8); sea(); fl = geese(30, (6.5, 4.5, 2.4))
    def go(t, f):
        T = -2.36 + t; bank = -.5 * ease((t - 1.7) / .8); put_plane(e, T, bank, 0); d = shake(t, .004); rot = e.matrix_basis; look(rot @ (Vector((-.28, .0, 1.06)) + d), rot @ Vector((3, .02, 1.02)), 0, .6, t, 15); out = [e, *steer(n, Vector((0, 0, -.05)) * ease((t - 1.6) / .4))]; n.bend('head', (0, 0, 1), -.12 * ease((t - 1.4) / .3)); n.pose(f, Fly=1); r.bend('head', (0, 0, 1), .15 * ease((t - 1.2) / .3)); r.pose(f, Sit=1)
        rise = -13 * (1 - ease(t / 1.5)); mid = B(STRIKE) + Vector((9 * math.cos(HEAD), 9 * math.sin(HEAD), .5 + rise)) + (2.36 - t) * Vector((-6 * math.cos(HEAD) - 5, 9, 0)); fly(fl, mid, HEAD + math.pi * .8, t, out); return out
    return go
def s07():
    light(SUN_AIR); e = plane(); n, r = seated(e, 'Nigar', 'Rauf'); n.pose(Fly=1); r.pose(Sit=1); camera(24); clouds(z=780, n=260, box_=(-3400, -900, -600, 1500)); sea(); fl = geese(30, (6, 5., 3.)); fe = feathers(200); hit = .92; craze(e, False, 24)
    def go(t, f):
        T = t - hit; put_plane(e, T, -.35 + .25 * ease((t - hit) / .6), .02 + .1 * ease((t - hit) / .7)); nose = B(plane_at(0)) + Vector((2.9 * math.cos(HEAD), 2.9 * math.sin(HEAD), .5)); w = Vector((math.cos(HEAD), math.sin(HEAD), 0)); s = Vector((-w.y, w.x, 0)); out = [e, *steer(n)]
        now = e.location + w * 2.9 + Vector((0, 0, .4)); far = 7.5 + 54 * (hit - t) if t < hit else 7.5 - 3.4 * (t - hit); at = now + w * far + s * 2.6 + Vector((0, 0, -.7)); big = 1.5 + 6 * math.exp(-3 * max(0, t - hit)) * (t > hit); look(at, now + Vector((0, 0, .25)), 0, big, t, 16, 5.); show_glass(e, 'Cracked' if t > hit + .08 else 'Whole', f); fly(fl, nose + w * 1.5 + s * .8 + (t - hit) * (-w * 2 + s * 3), HEAD + math.pi * .85, t, out)
        for o, v, turn, late in fe: q = max(0, t - hit - late * .3); o.location = nose + v * .25 + (v * 5 * (1 - math.exp(-2.2 * q)) + w * (SPEED * q - 38 * (1 - math.exp(-1.1 * q)) * .8)); o.rotation_euler = [a * q * 2 for a in turn]; o.scale = [0. if t < hit + late * .3 else 1.] * 3; out.append(o)
        return out
    return go
def s08():
    light(SUN_AIR); e = plane('Holed', prop='dead'); n, r = seated(e, 'Nigar', 'Rauf'); camera(24); island(4); sea(); rivers(); firs(much=.5); fe = feathers(46, 9, e); c = chart(e, True); craze(e, True); n.rider.mood = r.rider.mood = .7; p = PARTS[e.name]['Plane_Propeller']; p.rotation_mode = 'QUATERNION'
    def go(t, f):
        T = 1.4 + t; calm = math.exp(-1.1 * t); put_plane(e, T - 62, -.22 * calm + .06 * wobble(3, t, .8), .10 * calm + .07); e.rotation_quaternion = Euler((0, 0, .40)).to_quaternion() @ e.rotation_quaternion; d = shake(t, .035 * calm + .004); m = e.matrix_basis; look(m @ (Vector((-.55, .06, 1.03)) + d), m @ Vector((3, .0 - .9 * ease((t - 2.1) / .7), .92)), 0, .7 + 5 * calm, t, 17, 1 + 3 * calm)
        p.rotation_quaternion = Euler((6 * (1 - math.exp(-1.6 * t)) - .15, 0, 0)).to_quaternion(); c.location = (.62 - .95 * ease(t / 2.4) + .1 * wobble(5, t, 2), -.1 + .25 * wobble(6, t, 1.3), .98 + .12 * wobble(7, t, 1.6)); c.scale = [.8] * 3; c.rotation_quaternion = Euler((1.7 * wobble(8, t, 1.2), 2 * t, 1.6 * wobble(9, t, 1.1))).to_quaternion(); go_ = ease((t - 1.9) / .45); both = steer(n, .4 * d)
        n.bend('head', (0, 0, 1), -.75 * go_); n.bend('spine02', (0, 0, 1), -.25 * go_); n.pose(f, Fly=1); r.bend('head', (0, 0, 1), .5 * ease((t - 1.0) / .3) - .9 * ease((t - 2.4) / .4)); r.pose(f, Sit=1)
        if go_: tip = Vector((.86, .15, .60)).lerp(Vector((-.22, -.06, .86)), go_); both[1] = n.hand('R', tip, Vector((.75, .25, -.1)).lerp(Vector((-.85, -.5, .05)), go_), (.1, -.5, .85))
        for k, (o, v, turn, late) in enumerate(fe): q = (t * .9 + late * 5) % 2.2; o.scale = [0. if k % 2 and q > .9 else min(1, .15 / max(o.dimensions.x / max(o.scale.x, 1e-6), .01)) if o.scale.x else .6] * 3; o.location = (1.05 - 1.15 * q / 2.2, .45 * wobble(k, q, 1.2), .95 + .30 * wobble(k + 99, q, 1.4)); o.rotation_euler = [a * q for a in turn]
        return [e, p, c, *both, *[q[0] for q in fe]]
    n.curl('R', .25, .2); return go
def smoke(e, n=130):
    m = paint('Smoke', (.42, .42, .43), 1., alpha=.10); return [mesh(f'Sm{k}', *ball((0, 0, 0), 1, n=7), m) for k in range(n)]
def s09():
    light(SUN_AIR); e = plane('Holed', prop='dead'); n, r = seated(e, 'Nigar', 'Rauf'); n.pose(Fly=1); r.pose(Sit=1); camera(50); island(4); sea(); rivers(); firs(much=.5); wreck(); sm = smoke(e); T0 = 5.2; spot = B(plane_at(T0 + 1.9)) + Vector((14, 26, -34))
    def go(t, f):
        T = T0 + t; put_plane(e, T, .10 + .05 * wobble(3, t, .5), .07); lag = B(plane_at(T - .12)); look(spot, lag + Vector((0, 0, .5)), .06 * wobble(5, t, .3), .35, t, 18); out = [e, *steer(n)]
        for k, o in enumerate(sm): q = k * .024; o.location = B(plane_at(T - q)) + Vector((0, 0, .1 + .5 * q)) + Vector((WIND[0], -WIND[1], 0)) * q * .5 - 2 * Vector((math.cos(HEAD), math.sin(HEAD), 0)); o.scale = [.38 + q * .7] * 3; out.append(o)
        return out
    return go
def s10(jumps='Rauf'):
    light(SUN_AIR); e = plane('Holed', door=False, prop='dead'); n, = seated(e, 'Nigar'); r = Body(jumps); n.rider.mood = r.rider.mood = .6; r.rider.bare = True; camera(20); island(4); sea(); rivers(); firs(much=.6); c = canopy('Blue'); thicker(c, .010); step = 3.25; LATER = 45.; ON = np.array([*(WAY * SPEED * LATER), 0.])   # set further along, as high as he jumped: the whole island under him and behind him
    T0 = 7.86 - step; r.curl('L', 1.1, .8); r.curl('R', .2, .2)
    def go(t, f):
        T = T0 + t; put_plane(e, T, -.05 + .04 * wobble(3, t, .6), .05); e.location += B(ON); m = e.matrix_basis.copy(); d = shake(t, .006); lean = ease((t - step) / .9); at = m @ (Vector((-.62, .46 - 1.22 * lean, 1.02 - .06 * lean)) + d); turn = ease((t - .4) / .5) * (1 - ease((t - 2.6) / .4)); crouch = ease((t - step + .5) / .5)
        if t < step: r.root.location = m @ Vector((-.42, -.86 - .05 * crouch, .40 - .10 * crouch)); r.root.rotation_quaternion = e.rotation_quaternion @ Euler((0, .08 + .15 * crouch, mix(-.25, .45, turn) - .9 * crouch)).to_quaternion()
        else: q = t - step; r.root.location = B(who_at('Rauf', 7.86 + q) + ON) + m.to_3x3() @ Vector((-.42, -.91 - 1.6 * q, .30 - 2.6 * q * q)); late = max(0, q - 1.1); r.root.location -= Vector((WAY[0], -WAY[1], 0)) * 36 * (late - .5 * (1 - math.exp(-late / .5))); r.root.rotation_quaternion = e.rotation_quaternion @ Euler((1.4 * q, .23 + .7 * q, -1.15 + q)).to_quaternion()
        r.bend('head', (0, 0, 1), .55 * turn); r.pose(f, Door=1 - .5 * crouch, Sit=.35 * crouch, Hang=.4 * crouch); w = []
        if t < step: M3 = m.to_3x3(); w = [r.hand('L', m @ Vector((-.12, -.50, .99)), M3 @ Vector((.45, .8, .25)), M3 @ Vector((.5, -.4, .8)), .11), r.hand('R', r.root.location + r.root.rotation_quaternion @ Vector((.215, .13, .36)), r.root.rotation_quaternion @ Vector((.05, .95, -.15)), r.root.rotation_quaternion @ Vector((1, 0, .15)), .12)]   # the other hand lies on the handle
        else: w = [r.hand('L', r.root.location + r.root.rotation_quaternion @ Vector((.45, .62, .35)), r.root.rotation_quaternion @ Vector((.4, 1, 0)), r.root.rotation_quaternion @ Vector((0, 0, 1)))]
        show = max(0, t - step - 1.15); c.location = r.root.location; c.scale = [.001 if show == 0 else 1.] * 3; opened(c, ring_of(0, show * 1.4) if show else 0, f); gone = 1 - math.exp(-show / .8); c.rotation_quaternion = (Vector((-WAY[0], WAY[1], 0)) * 1.3 * (1 - gone) + Vector((0, 0, .3 + .7 * gone))).to_track_quat('Z', 'Y'); r.root.rotation_quaternion = r.root.rotation_quaternion.slerp(c.rotation_quaternion, ease(show / .5)); n.bend('head', (0, 0, 1), -.9 * (1 - ease((t - 2.2) / .5))); n.pose(f, Fly=1)
        aim = m @ Vector((-.42, -3, .95)); far = r.root.location + c.rotation_quaternion @ Vector((0, 0, 3.2 * ease(show / .5))); look(at, aim.lerp(far, ease((t - step + .1) / .6)), 0, .8, t, 19); return [e, r.root, c, *w, *steer(n)]
    return go
def fall_apart(b, q, much=1.):   # arms thrown up and out by the wind, in the body's own space
    R, o = b.root.rotation_quaternion, b.root.location; out = []
    for k, s in (('L', 1), ('R', -1)): out.append(b.hand(k, o + R @ Vector((.42, s * (.55 + .05 * wobble(80 + s, q, 1.3)), .52 + .06 * wobble(90 + s, q, 1.1))), R @ Vector((.55, s * .6, .35)), R @ Vector((-.3, 0, 1)), .17))
    return out
def s11():
    light(SUN_AIR); e = plane('Holed', door=False, prop='dead'); n, = seated(e, 'Nigar'); n.pose(Fly=1); island(4); island(2, (-500, 300, 100, 900), 'Near'); sea(); rivers(); firs(much=.9); camera(17); you = Body('You', None, True); leave = 2.9; you.curl('L', .55, .4); you.curl('R', .55, .4)
    def go(t, f):
        T = 22.46 - leave + t; put_plane(e, T, .04 * wobble(3, t, .6), .05); m = e.matrix_basis.copy(); M3 = m.to_3x3(); d = shake(t, .005); q = max(0, t - leave); breath = .012 * math.sin(2 * math.pi * t / 2.6); out_ = ease((t - .6) / 1.2)
        sit = Vector((-.53, -.05 - .27 * out_, .16 + .10 * out_ + breath)); yaw = -math.pi / 2; pos = m @ sit; rot = e.rotation_quaternion @ Euler((0, .10 + .05 * out_, yaw)).to_quaternion()
        if q: pos = pos + M3 @ Vector((-4. * q * q, -3. * q, -1.6 * q - 3. * q * q)); rot = e.rotation_quaternion @ Euler((.3 * q, .15 - .9 * q, yaw + .2 * q)).to_quaternion()
        you.root.location, you.root.rotation_quaternion = pos, rot; you.pose(f, Sit=1 - .35 * out_, Stand=.35 * out_)
        if not q: w = [you.hand('L', m @ Vector((-.15, -.60, .43)), M3 @ Vector((.45, -.85, .1)), M3 @ Vector((-.75, -.55, .3)), .13), you.hand('R', m @ Vector((-.91, -.60, .43)), M3 @ Vector((-.45, -.85, .1)), M3 @ Vector((.75, -.55, .3)), .13)]
        else: w = fall_apart(you, t)
        at = pos + rot @ Vector((mix(.0, .165, out_), 0, .69)) + d; down = at + M3 @ Vector((.02, -1.0, mix(-.50, -2.7, ease((t - .6) / 1.1)) + .9 * ease((t - 2.1) / .8)))
        if q: down = down.lerp(m @ Vector((0, 0, .5)), ease((q - .5) / .4)); at = at + (down - at).normalized() * .30 * ease(q / .4)   # the land first, then back at the plane; clear of the chest
        look(at, down, .15 * q, .9, t, 20); return [e, you.root, *w, *steer(n)]
    return go
def body_eye(q, at):   # the camera at a body's eyes: the body looks to +X, its feet to -Z
    cam.location = at; cam.rotation_quaternion = q @ Euler((math.radians(90), 0, math.radians(-90))).to_quaternion()
def s12():
    light(SUN_AIR); island(4); island(2, (-450, 250, 150, 850), 'Near'); sea(); rivers(); firs(much=.9); camera(18); you = Body('You', None, True); you.curl('L', .5, .4); you.curl('R', .5, .4); T0 = 26.3; c = canopy('Torn')
    def go(t, f):
        T = T0 + t; p = B(who_at('You', T)); turn = 1.5 * 2 * math.pi * (ease(t / 4.6) * .55 + .45 * t / 4.6); q = Euler((.35 * wobble(5, t, .6), .75 + turn, HEAD + .5 * t)).to_quaternion(); you.root.location = p; you.root.rotation_quaternion = q; you.pose(f, Hang=.7, Sit=.3); d = shake(t, .012); body_eye(q @ Euler((0, mix(.42, 1.05, ease((t - 1.1) / .4) * (1 - ease((t - 3.5) / .3))), 0)).to_quaternion() @ Euler([math.radians(1.6) * wobble(50 + k, t, 3.5) for k in range(3)]).to_quaternion(), p + q @ (Vector((.165, 0, .69)) + d))
        free = fall_apart(you, t); grip = Vector((.24, .10, .27)); jerk = Vector((.05, -.02, .03)) * (ease((t - 1.8) / .1) - ease((t - 2.05) / .25)) + Vector((.08, -.02, .05)) * (ease((t - 3.4) / .1) - ease((t - 3.7) / .3))
        for k, s, on in (('R', -1, ease((t - 1.3) / .35)), ('L', 1, ease((t - 2.9) / .3))):
            w = you.to[k]; l0, r0 = w.location.copy(), w.rotation_quaternion.copy(); you.hand(k, p + q @ (grip + jerk + Vector((0, s * .02, .03 * s))), q @ Vector((.25, -s * 1., -.25)), q @ Vector((1, 0, .25)), .13); w.location = l0.lerp(w.location, on); w.rotation_quaternion = r0.slerp(w.rotation_quaternion, on)
        out = ease((t - 3.5) / .5); c.location = p + q @ Vector((-.25, 0, 0)); c.rotation_quaternion = q @ Euler((.2 * wobble(70, t, 2), -.7 + .3 * wobble(71, t, 2), 0)).to_quaternion(); c.scale = [max(.001, out)] * 3; opened(c, .10, f); return [you.root, *free, c]
    return go
def s13():
    light(SUN_AIR); camera(18); island(8); sea(); c = canopy('Torn'); you = Body('You', None, True); you.curl('L', .7, .6); you.curl('R', .7, .6); T0 = OPEN['You'] - .35
    def go(t, f):
        T = T0 + t; hang(c, None, 'You', T, f, 9 * math.exp(-.3 * t) + 3); p, q = c.location, c.rotation_quaternion; you.root.location = p; you.root.rotation_quaternion = q; you.pose(f, Hang=1); up = ease((t - .7) / .5); jolt = 9 * math.exp(-3.5 * max(0, t - .5)) * (t > .35); at = p + q @ Vector((.10, 0, .80)); to = p + q @ Vector((.75, .25 * wobble(8, t, .4), 7.2)); look(at, to, .6, 1. + jolt, t, 22, 1 + jolt * .4)
        w = [you.hand(k, p + q @ Vector((.45, s * .30, .5)).lerp(Vector((.12, s * .20, 1.0)), up), q @ Vector((.1, -s * .15, 1)), q @ Vector((.5, s, 0)), .10) for k, s in (('L', 1), ('R', -1))]; return [c, you.root, *w]
    return go
def s14():
    light(SUN_AIR, 4.); island(3); sea(); rivers(); firs(much=1.); camera(20.5); T0 = 41.2; C = {n: canopy(k) for n, k in (('You', 'Torn'), ('Rauf', 'Blue'), ('Nigar', 'Orange'))}; F_ = {n: Body(n) for n in C}; [b.pose(Hang=1) for b in F_.values()]; thicker(C['Rauf'], .012); thicker(C['Nigar'], .012); thicker(C['You'], .004); e = plane('Holed', door=False, prop='dead')
    # The three are strung out along one line, half a kilometre from each other: no lens holds them all, and a canopy at that distance is a dot. So the other two are
    # set where they are seen, nearer than reckoned: Rauf 68 m off, high on the left; Nigar and the plane 100 to 170 m off on the right. They move the way they do.
    you0 = B(who_at('You', T0)); base = you0 + Vector((-5, -19, -1.1)); seen = lambda az, up, far: base + Vector((math.sin(math.radians(az)) * far, math.cos(math.radians(az)) * far, far * math.tan(math.radians(up))))
    def go(t, f):
        T = T0 + t; out = []
        for n in C: hang(C[n], F_[n].root, n, T, f, 5, 9 + len(n)); out += [C[n], F_[n].root]
        r = C['You'].rotation_quaternion.to_euler(); r.z = -.65 + .12 * wobble(5, t, .4); C['You'].rotation_quaternion = F_['You'].root.rotation_quaternion = r.to_quaternion()   # its tear towards us
        with_ = (B(who_at('You', T)) - you0) * .93; d_ = ease(t / 6.5) * .8 + .2 * t / 6.5; C['Rauf'].location = F_['Rauf'].root.location = seen(6 - 19 * d_, 9 - 4 * d_, 46 + 30 * d_) + with_; C['Nigar'].location = F_['Nigar'].root.location = seen(25 + 20 * d_, 7 - 4 * d_, 48 + 40 * d_) + with_   # close together at first, then the wind takes them apart
        e.location = seen(33, 6, 150) + Vector((16 * t, 32 * t, -8.5 * t)); e.rotation_quaternion = Euler((-.30 - .04 * t, .12, .42 - .06 * t)).to_quaternion(); out.append(e)
        for b in F_.values(): b.rider.bare, b.rider.mood = True, .8; out += riser_grip(b); b.pose(f, Hang=1)
        at = base + (B(who_at('You', T)) - you0) * .93 + Vector((.6 * t, 0, 0)); az = math.radians(mix(11, 18, ease(t / 7))); look(at, at + Vector((math.sin(az), math.cos(az), mix(.09, -.02, ease(t / 7)))) * 100, 0, .25, t, 23); return out
    return go
LAND_ = np.array([92., 98.])
def s15():
    light(SUN); island(4, skip=(-160, -160, 344, 344)); island(1, (-160, -160, 344, 344), 'Near'); sea(); rivers(); descent(); stream(); camp(); camera(20); you = Body('You', None, True); T0 = DOWN['You'] - 6.1
    def go(t, f):
        T = T0 + t; p = B(who_at('You', T)); q = Euler((.05 * wobble(5, t, .7), .06 * wobble(6, t, .7), 1.3)).to_quaternion(); you.root.location = p; you.root.rotation_quaternion = q; knees = ease((t - 2.8) / .8)
        for k, s in (('L', 1), ('R', -1)): you.bend('upperleg01.' + k, (1, 0, 0), -s * .13 * knees); you.bend('upperleg02.' + k, (0, 1, 0), .16 + .05 * wobble(9 + s, t)); you.bend('lowerleg01.' + k, (0, 1, 0), -.6 * (1 - .5 * knees) + .07 * wobble(12 + s, t, .8))   # the boots swing out in front, or the eyes see two stumps
        you.pose(f, Hang=1 - .3 * knees, Sit=.3 * knees); at = p + q @ Vector((.27, 0, .66)); look(at, p + q @ Vector((.60 - .1 * knees, 0, -1.3)), 0, 1.1, t, 24); return [you.root]
    return go
def descent(): firs((-300, -250, 500, 450), 1.)
def camp():
    x, y = 60., 120.; z = land(x, y); m = paint('Plank', (.12, .085, .055), .9)
    mesh('Hut', *join([box(x - 2.4, x + 2.4, -y - 1.8, -y + 1.8, z, z + 2.1), ([(x - 2.8, -y - 2.2, z + 2.), (x + 2.8, -y - 2.2, z + 2.), (x + 2.8, -y, z + 3.5), (x - 2.8, -y, z + 3.5), (x + 2.8, -y + 2.2, z + 2.), (x - 2.8, -y + 2.2, z + 2.)], [(0, 1, 2, 3), (3, 2, 4, 5)])]), m, False)
def stream():   # the vale's own brook
    import lzma
    w = np.array(json.loads(lzma.decompress((ROOT / 'Art/island/vale.xz').read_bytes()).split(b'\n', 1)[0])['path']) / 100; d = np.gradient(w[:, :2], axis=0); d /= np.hypot(*d.T)[:, None]; v, f = [], []
    for k, (x, y, z, half) in enumerate(w): n = np.array([-d[k, 1], d[k, 0]]) * (half + .15); v += [(x - n[0], -y + n[1], z), (x + n[0], -y - n[1], z)]; f += [(2 * k - 2, 2 * k - 1, 2 * k + 1, 2 * k)] if k else []
    mesh('Brook', v, f, paint('Water', (.03, .05, .05), .08))
def wood(r=26):
    island(1, (-20, -20, 200, 210), 'Near'); trees = firs((LAND_[0] - 60, LAND_[1] - 60, LAND_[0] + 60, LAND_[1] + 60), 1.25, (*LAND_, r)); m = paint('Fern', (.05, .085, .025), .8); rnd = random.Random(8); parts = []
    for _ in range(420):
        x, y = LAND_[0] + rnd.gauss(0, 9), LAND_[1] + rnd.gauss(0, 9); z = land(x, y); s = rnd.uniform(.25, .6)
        if math.hypot(x - LAND_[0] + .4, y - LAND_[1]) < 2.1: continue   # nothing right before the lens in 17 and 18
        for k in range(6): a = 6.283 * k / 6 + rnd.random(); parts.append(([(x, -y, z), (x + s * .6 * math.cos(a - .15), -y + s * .6 * math.sin(a - .15), z + s * .55), (x + s * 1.1 * math.cos(a), -y + s * 1.1 * math.sin(a), z + s * .35), (x + s * .6 * math.cos(a + .15), -y + s * .6 * math.sin(a + .15), z + s * .55)], [(0, 1, 2, 3)]))
    mesh('Ferns', *join(parts), m); return trees
def hung(x, y, turn=0.):   # the torn canopy over the ends of the branches; x, y from the place of landing, Blender's way
    e, q = bring('CanopyHung'); p = Vector((LAND_[0] + x, -LAND_[1] + y, 0)); p.z = land(p.x, -p.y); e.location = p; e.rotation_quaternion = Euler((0, 0, turn)).to_quaternion(); return e
def s16():
    light(SUN, 5.); wood(); camera(20); you = Body('You', None, True); rnd = random.Random(3); br = []; g = land(*LAND_)
    for k in range(60): z = g + rnd.uniform(2.5, 17); a = rnd.uniform(0, 6.28); c = Vector((LAND_[0] + .9 * math.cos(a), -LAND_[1] + .9 * math.sin(a), z)); d = Vector((math.cos(a + 1.6 + rnd.gauss(0, .5)), math.sin(a + 1.6 + rnd.gauss(0, .5)), -.15)); br += [tube([c - d * 1.6, c, c + d * 1.4], [.03, .018, .006], 5)] + [([c + d * u, c + d * u + Vector((rnd.gauss(0, .22), rnd.gauss(0, .22), -.12)), c + d * (u + .09)], [(0, 1, 2)]) for u in [rnd.uniform(-1.4, 1.4) for _ in range(34)]]
    boughs(rnd, g) if FINAL else mesh('Branches', *join(br), paint('Fir', (.022, .040, .018), .85))
    def go(t, f):
        fall = 17 - 9.5 * t if t < 1.15 else 6.1 + .35 * math.exp(-5 * (t - 1.15)) * math.sin(14 * (t - 1.15)) if t < 1.55 else 6.1 - 4.9 * (t - 1.55) ** 2 * 1.6; p = Vector((LAND_[0], -LAND_[1], g + fall)); q = Euler((.2 * wobble(5, t, 1.5), .15 * wobble(6, t, 1.5), 1.3 + .5 * t)).to_quaternion(); you.root.location = p; you.root.rotation_quaternion = q; you.pose(f, Hang=.6, Sit=.4)
        w = [you.hand(k, p + q @ Vector((.42 + .05 * wobble(8 + s, t, 2), s * .14, .74)), q @ Vector((.2, -s * .7, .8)), q @ Vector((1, s * .4, .1)), .15) for k, s in (('L', 1), ('R', -1))]; look(p + q @ Vector((.165, 0, .69)), p + q @ Vector((1.4, .2 * wobble(8, t, 1), -.55)), 0, 5, t, 25, 2.2); return [you.root, *w]
    return go
def s17():
    light(SUN, 5.); wood(); camera(35, 2.); g = soil(*LAND_); F_ = Vector((LAND_[0], -LAND_[1], g)); you = Body('You'); you.rider.bare, you.rider.mood = True, .8; r, _, _ = receiver(); hung(2.8, .3, 1.); at = F_ + Vector((-1.50, .55, 0)); at.z = soil(at.x, -at.y) + .12; rest = F_ + Vector((-.62, .12, 0)); rest.z = soil(rest.x, -rest.y) + .030
    def go(t, f):
        hit = .85; q = max(0, t - hit); k = ease(q / .35); you.root.location = F_ + Vector((.10 - .10 * k, 0, .93 + (max(0, 4.9 * (hit - t) * 1.5) if t < hit else 0) - .13 * k)); you.root.rotation_quaternion = Euler((0, .15 + .45 * k, .6)).to_quaternion(); you.pose(f, Hang=1 - k, Sit=k * .55, Stand=k * .45); R = you.root.rotation_quaternion
        w = [you.hand(h, you.root.location + R @ Vector((.45, s * .32, .45)).lerp(Vector((.50, s * .22, .06)), k), R @ Vector((.7, 0, -.7)), R @ Vector((.6, 0, .8)), .15) for h, s in (('L', 1), ('R', -1))]
        u = max(0, t - hit - .15); d = ease(u / .8); r.location = (F_ + Vector((-.22, .24, .75))).lerp(rest, d) + Vector((0, 0, .16 * math.sin(math.pi * min(1, u / .8)) - .55 * d * (1 - d))); r.rotation_quaternion = Euler((0, -1.5 * d, .7)).to_quaternion() @ Euler((0, 0, 6.283 * ease((u - .55) / .8))).to_quaternion()
        look(at, F_ + Vector((.0, -.04, .30)), 0, .1 + 1.6 * math.exp(-6 * q) * (t > hit), t, 26, 2); cam.data.dof.focus_distance = (r.location - at).length if t > hit + .4 else 1.9; return [you.root, r, *w]
    return go
def s18():
    light(SUN, 5.); wood(); L = camera(18); g = soil(*LAND_); F_ = Vector((LAND_[0], -LAND_[1], g)); hung(-.35, .55, .4); you = Body('You', None, True); you.root.location = F_ + Vector((0, .62, .16)); lie = Euler((0, 0, math.pi / 2)).to_quaternion() @ Euler((0, -math.pi / 2 + .12, 0)).to_quaternion(); you.root.rotation_quaternion = lie; you.curl('R', .3, .3)
    r, _, _ = receiver(); eye = you.root.location + lie @ Vector((.165, 0, .69)); r.location = F_ + Vector((.46, -.16, 0)); r.location.z = soil(r.location.x, -r.location.y) + .035; r.rotation_quaternion = Euler((0, -1.35, .5)).to_quaternion()
    lids = [mesh(f'Lid{k}', [(-1, 0, 0), (1, 0, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], paint('Lid', (.002, .001, .001), 1.), False, cam) for k in (0, 1)]
    def go(t, f):
        up = Vector((-.05, .10, 1)).normalized(); side = r.location + Vector((0, 0, .04)) - eye; turn = ease((t - 3.7) / 1.1); air_ = math.sin(2 * math.pi * t / 3.1); look(eye + Vector((.004 * air_, 0, .011 * air_)), eye + (up + Vector((.012 * air_, .02 * air_, 0))).lerp(side.normalized(), turn) * 3, 0, .5, t, 27); shut = max(1 - ease((t - .25) / .5), ease((t - 1.0) / .22) * (1 - ease((t - 1.32) / .45)), .0)
        for k, o in enumerate(lids): o.scale = (.2, .2, 1); o.location = (0, .0 + (1 - shut) * .075, -.05) if k else (0, -.2 - (1 - shut) * .075, -.05)
        reach_ = ease((t - 4.3) / 1.); tip = (r.location + Vector((-.02, .34, .02))).lerp(r.location + Vector((0, .03, .035)), reach_); w = you.hand('R', tip, (.35, -.85, -.12), (-.1, -.1, 1), .15); you.pose(f, Stand=1); return [w, *lids]
    return go
SHOTS = {n: globals()[f's{n:02d}'] for n in range(2, 19)}
exec(compile((Path(__file__).parent / 'prologue.py').read_text(encoding='utf-8'), 'prologue.py', 'exec'), globals())   # 101 to 122: before the flight


# ---------------------------------------------------------------- render
if FINAL: exec(compile((Path(__file__).parent / 'world.py').read_text(encoding='utf-8'), 'world.py', 'exec'), globals())
def settings(n):
    r = S.render; w, h = map(int, A.size.split('x')); r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = w, h, 100, FPS; r.image_settings.file_format = 'PNG'; r.engine = 'CYCLES'; c = S.cycles; c.samples = A.samples or (128 if FINAL else 8); c.use_adaptive_sampling = True; c.adaptive_threshold = .03 if FINAL else .1
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 12 if n > 100 else 8 if FINAL else 3; c.transmission_bounces = 12; c.transparent_max_bounces = 48; r.use_persistent_data = True; r.use_motion_blur = FINAL; r.motion_blur_shutter = .5; S.view_settings.view_transform = 'AgX'; S.view_settings.exposure = EXPOSE.get(n, 0.)
    try:
        p = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA'):
            if A.device == 'cpu': break
            try: p.compute_device_type = kind
            except TypeError: continue
            p.get_devices(); use = [d for d in p.devices if d.type == kind]
            if use:
                for d in p.devices: d.use = d.type == kind
                c.device = 'GPU'; print('renders on', use[0].name, flush=True); break
    except Exception as e: print('on the processor:', e, flush=True)
def shoot(n):
    global FAR
    globals()['DARK'] = n > 500; globals()['CLEAR'] = 26. if n == 299 else 2.4; globals()['NOW'] = 10 if n == 788 else n - 500 if n > 500 else n; FAR = {4: 30000.}.get(NOW, 11000.); clear(); mats.clear(); PARTS.clear(); BODIES.clear(); go = SHOTS[n](); settings(n); S.view_settings.exposure += A.lift; S.render.use_motion_blur = S.render.use_motion_blur and not A.still; count = round(SECONDS[n] * FPS); S.frame_start, S.frame_end = 1, count; asked = [int(f) for f in A.frames.split(',')] if A.frames else list(range(1, count + 1, A.step)); keyed = set()
    for f in sorted({q for a in asked for q in (a - 1, a, a + 1)}):   # its neighbours too, for the blur
        for o in go((f - 1) / FPS, f) + [cam]: key(o, f, 'location', 'rotation_euler' if o.rotation_mode == 'XYZ' else 'rotation_quaternion', 'scale')
        if cam.data.dof.use_dof: cam.data.dof.keyframe_insert('focus_distance', frame=f)
    stood = {b.who: empty('Stand') for b in BODIES if NOW > 100 and b.parent is None}   # each stands a little nearer than it was put, so that its arms reach: stand.json, found by --fit
    for b in BODIES:
        if b.who in stood: stood[b.who].location = STAND.get(f'{n} {b.who}', (0, 0, 0)); b.root.parent = stood[b.who]
    if A.fit:
        for turn in range(14):
            worst = {}
            for f in asked:
                S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
                for b in BODIES:
                    a = b.arm.evaluated_get(dg)
                    for k, w in b.to.items(): d = w.evaluated_get(dg).matrix_world.translation - (a.matrix_world @ a.pose.bones['wrist.' + k].head); worst.setdefault(b.who, []).append(d.copy())
            for who, ds in worst.items():
                if who in stood: ds = sorted(ds, key=lambda d: -d.length)[:3]; m = sum(ds, Vector()) / len(ds); stood[who].location += Vector((m.x, m.y, m.z * .35)) * .7
        STAND.update({f'{n} {w}': [round(v, 3) for v in e.location] for w, e in stood.items()}); (Path(__file__).parent / 'stand.json').write_text(json.dumps(STAND, indent=1) + '\n')
    if A.check:   # does every hand get to where it was sent?
        for f in asked:
            S.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            for b in BODIES:
                a = b.arm.evaluated_get(dg)
                for k, w in b.to.items(): miss = ((a.matrix_world @ a.pose.bones['wrist.' + k].head) - w.evaluated_get(dg).matrix_world.translation).length; miss > .02 and print(f'shot {n} frame {f}: the {k} hand of {b.who} is {miss * 100:.0f} cm short', flush=True)
        return
    settle_riders(sorted({q for a in asked for q in (a - 1, a, a + 1)}))
    if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
    out = Path(A.out) / f's{n:02d}'; out.mkdir(parents=True, exist_ok=True); import time
    for f in asked:
        p = out / f'{f:04d}.png'
        if p.exists(): continue
        if os.environ.get('WWSTOP') and Path(os.environ['WWSTOP']).exists(): print('told to stop', flush=True); sys.exit(0)   # night.py: somebody needs the card
        t = time.time(); S.frame_set(f); half = p.with_name('_' + p.name); S.render.filepath = str(half); bpy.ops.render.render(write_still=True); half.replace(p); print(f'shot {n} frame {f} of {count}: {time.time() - t:.1f} s', flush=True)


if __name__ == '__main__':
    for n in ([k for k in SHOTS] if A.shot == 'all' else [int(k) for k in A.shot.split(',')]): shoot(n)
