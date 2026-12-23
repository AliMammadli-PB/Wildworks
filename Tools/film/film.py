"""The opening film of the game, "Three ways", in Blender: every shot of design/kino/ssenari.md, laid out on the real island from one reckoning of the flight,
the jumps and the wind, so that what is seen from one shot to the next agrees. Until a finished model exists a plain stand-in takes its place.
  blender -b --factory-startup -P Tools/film/film.py -- --shot 14 --out <folder> [--mode grey|final] [--size 960x540] [--samples 16] [--frames 1,40,96 | --step 2] [--short] [--save x.blend]
  (or  python3 Tools/film/film.py --shot ...  where the bpy module is installed)
Frames are single files, <folder>/s14/0001.png; one that is there already is left alone, so that a render can stop and go on.
In Blender X is east and Y is NORTH (the island's Y, turned), metres. A place on the island is given as in island.json: x east, y south."""
import argparse, json, math, random, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
ap = argparse.ArgumentParser()
for a, d in (('--shot', '14'), ('--out', '/tmp/film'), ('--mode', 'grey'), ('--size', '960x540'), ('--frames', ''), ('--save', ''), ('--device', 'auto')): ap.add_argument(a, default=d)
ap.add_argument('--samples', type=int, default=0); ap.add_argument('--step', type=int, default=1); ap.add_argument('--short', action='store_true')
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
FINAL, FPS = A.mode == 'final', 24
SECONDS = {1: 4, 2: 4, 3: 5, 4: 6, 5: 4, 6: 2.5, 7: 2, 8: 3.5, 9: 3.5, 10: 5, 11: 4, 12: 4.5, 13: 4, 14: 7, 15: 4, 16: 2, 17: 4, 18: 6}

# ---------------------------------------------------------------- the reckoning: T is seconds from the moment the birds strike
I = ROOT / 'Art/island/out'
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
def air(m, far=11000., rgb=(.52, .62, .74), much=.95):   # the air between: what is far takes on the colour of the sky
    n, l = m.node_tree.nodes, m.node_tree.links; out = n['Material Output']; was = out.inputs[0].links[0].from_socket
    c = n.new('ShaderNodeCameraData'); d = n.new('ShaderNodeMath'); d.operation = 'DIVIDE'; d.inputs[1].default_value = -far; l.new(c.outputs['View Distance'], d.inputs[0])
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
def firs(box_=None, much=1., near=None):
    """Trees as plain cones, thick where the island's wood is thick. near: (x, y, r) a place whose trees are listed and made finer."""
    r = np.random.default_rng(11); x0, y0, x1, y1 = box_ or (-2000, -2000, 2000, 2000); n = int((x1 - x0) * (y1 - y0) / 31 * much); x, y = r.uniform(x0, x1, n), r.uniform(y0, y1, n); maps = np.fromfile(I / 'maps.bin', np.uint8).reshape(4, 1008, 1008)
    b = maps[0][(y / 4 + 504).astype(int), (x / 4 + 504).astype(int)]; want = np.array([0, 0, .30, .46, .07, .11, .02, 0, .02, .02])[b]; clump = .55 + .45 * np.sin(x / 37 + 1.7 * np.sin(y / 53)) * np.sin(y / 41 + 1.3 * np.sin(x / 61)); z = H[np.clip(y + 2016, 0, 4032).astype(int), np.clip(x + 2016, 0, 4032).astype(int)]
    ok = (r.random(n) < want * clump * 1.5) & (z > SEA + 1.5) & (maps[3][(y / 4 + 504).astype(int), (x / 4 + 504).astype(int)] == 0) & (np.hypot(x - 60, y - 120) > 14) & (np.hypot(x - 92, y - 98) > 2.4)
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

# ---------------------------------------------------------------- who and what. Stand-ins; a finished model of the same name in Art/film/ is used instead.
ORANGE, BLUE, OLIVE = (.62, .19, .03), (.05, .16, .42), (.15, .16, .065)
def finished(name):
    f = ROOT / f'Art/film/{name}.glb'
    if not f.exists() or f.stat().st_size < 2000: return None
    was = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(f)); new = [o for o in bpy.data.objects if o not in was]; e = empty(name)
    for o in new:
        if o.parent is None: o.parent = e
    return e
def plane(glass='whole', door=True, prop='turning'):
    """Nose to +X, left wing to +Y, the origin under the wing at the cabin's floor. Cabin: x -1.3 to 1.1, y -.62 to .62, z 0 to 1.25; the door is on the right, behind the front seats."""
    e = finished('Plane') or empty('Plane'); e['prop'] = None
    if e.children: return e
    white, red, dark, metal = paint('Skin', (.62, .60, .54), .45), paint('Stripe', (.33, .06, .04), .5), paint('Inside', (.17, .16, .14), .85), paint('Metal', (.35, .35, .36), .35, 1.)
    rings = [(-6.2, .10, .16, .95), (-4.5, .24, .34, .78), (-2.6, .46, .58, .60), (-1.45, .62, .68, .55)]   # x, half width, half height, middle z: the tail
    def hull(rs, n=16): v = [(x, w * math.copysign(abs(math.cos(a)) ** .6, math.cos(a)), z + h * math.copysign(abs(math.sin(a)) ** .6, math.sin(a))) for x, w, h, z in rs for a in (2 * math.pi * i / n for i in range(n))]; return v, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rs) - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple(range((len(rs) - 1) * n, len(rs) * n))]
    mesh('Tail', *hull(rings), white, parent=e); mesh('Cowl', *hull([(1.45, .60, .42, .30), (2.3, .52, .40, .32), (2.75, .34, .32, .34)]), white, parent=e)
    mesh('Fin', *join([([(-6.3, 0, 1.), (-5.1, 0, 1.05), (-6.0, 0, 2.5), (-6.5, 0, 2.5)], [(0, 1, 2, 3)]), box(-6.3, -5.5, -1.7, 1.7, .98, 1.04)]), red, False, e)
    mesh('Wing', *join([box(-.75, .85, -5.5, 5.5, 1.30, 1.46), tube([(.1, 1.0 * s, .02) if k == 0 else (.1, 2.6 * s, 1.32) for s in (1,) for k in (0, 1)], .04), tube([(.1, -1.0, .02), (.1, -2.6, 1.32)], .04)]), white, False, e)
    # the cabin is a cage, so that there is something to look out of
    bars = [box(-1.45, 1.45, -.62, .62, -.07, 0.), box(-1.45, .9, -.62, .62, 1.24, 1.30), box(-1.45, 1.45, .59, .64, 0, .52), box(.55, 1.45, -.64, -.59, 0, .52), box(-1.45, -.85, -.64, -.59, 0, .52), box(-1.47, -1.40, -.62, .62, 0, 1.25),
            box(1.02, 1.45, -.60, .60, 0, .60), box(-.55, .30, -.96, -.66, -.50, -.46), tube([(-.45, -.62, -.05), (-.45, -.80, -.48)], .02, 6), tube([(.2, -.62, -.05), (.2, -.80, -.48)], .02, 6), *[tube([(x, s * .61, .5), (x - (.42 if x > .8 else 0), s * .58, 1.27)], .028, 6) for x in (1.32, .5, -.55, -1.4) for s in (-1, 1) if (x, s) != (-.55, -1)], tube([(1.4, 0, .58), (.92, 0, 1.27)], .016, 6)]
    mesh('Cabin', *join(bars), dark, False, e)
    if not door: pass
    else: mesh('Door', *join([box(-.85, .5, -.65, -.61, .0, .52), box(-.85, .5, -.65, -.61, 1.16, 1.24), box(-.85, -.78, -.65, -.61, .5, 1.2), box(.43, .5, -.65, -.61, .5, 1.2)]), white, False, e)
    mesh('Seats', *join([box(*q) for x in (.05,) for s in (-1, 1) for q in ((x - .22, x + .24, s * .33 - .21, s * .33 + .21, .22, .32), (x - .30, x - .20, s * .33 - .20, s * .33 + .20, .3, .82))] + [box(-1.32, -.9, -.55, .55, .20, .30), box(-1.40, -1.30, -.55, .55, .28, .80)]), paint('Seat', (.10, .075, .05), .8), False, e)
    mesh('Gear', *join([tube([(.35, s * .55, 0), (.35, s * 1.15, -.62)], .035) for s in (-1, 1)] + [ball((.35, s * 1.2, -.72), .22, (1, .35, 1), 8) for s in (-1, 1)] + [ball((2.1, 0, -.72), .19, (1, .35, 1), 8), tube([(2.1, 0, 0), (2.1, 0, -.6)], .03)]), paint('Tyre', (.02, .02, .02), .8), parent=e)
    p = empty('Prop', e); p.location = (2.85, 0, .34); mesh('Blades', *join([ball((.02, 0, 0), .15, (1.3, 1, 1), 8)] + ([box(-.02, .02, -.09, .09, -1.0, 1.0)] if prop == 'dead' else [])), metal, parent=p)
    if prop == 'turning': n = 28; mesh('Disc', [(0, 0, 0)] + [(0, math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)], [(0, i + 1, (i + 1) % n + 1) for i in range(n)], paint('Disc', (.12, .12, .12), .5, alpha=.22), parent=p)
    if glass != 'none':
        m = paint('Glass_' + glass, (.75, .82, .85) if glass == 'whole' else (.85, .88, .9), .05 if glass == 'whole' else .8, alpha=.07 if glass == 'whole' else .62); q = [(1.33, .57, .60), (1.33, -.57, .60), (.90, -.55, 1.25), (.90, .55, 1.25)]
        if glass == 'holed': k = [(1.17, .25, .84), (1.17, -.12, .84), (1.06, -.10, 1.02), (1.06, .22, 1.02)]; mesh('Screen', q + k, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, False, e)
        else: mesh('Screen', q, [(0, 1, 2, 3)], m, False, e)
    return e
def figure(jacket, pose='sit', name='Figure'):
    """Helmet, goggles, gloves, boots; the origin at the hips, looking to +X."""
    e = finished(f'Figure_{name}_{pose}') or empty(name)
    if e.children: return e
    j, d, h, g = paint('Jacket' + name, jacket, .75), paint('Trousers', (.05, .05, .055), .9), paint('Helmet', (.42, .40, .35), .35), paint('Goggles', (.015, .015, .02), .12)
    mesh('Body', *join([tube([(0, 0, -.05), (0, 0, .25), (.01, 0, .46), (0, 0, .55)], [.155, .175, .19, .08], 14), tube([(0, .19, .45), (0, -.19, .45)], .075, 10)]), j, parent=e); mesh('Head', *join([ball((.02, 0, .72), .135, (1.05, .92, 1.1)), tube([(0, 0, .52), (.01, 0, .64)], .06)]), h, parent=e); mesh('Eyes', *ball((.10, 0, .72), .075, (.75, 1.25, .62)), g, parent=e)
    P_ = dict(sit=([((0, .20, .45), (.17, .25, .22), (.42, .17, .30)), ((0, -.20, .45), (.17, -.25, .22), (.42, -.17, .30))], [((0, .09, -.02), (.42, .11, .02), (.50, .11, -.40)), ((0, -.09, -.02), (.42, -.11, .02), (.50, -.11, -.40))]),
              door=([((0, .20, .45), (.05, .46, .50), (.02, .62, .74)), ((0, -.20, .45), (.08, -.44, .30), (.16, -.60, .22))], [((0, .09, -.02), (.05, .12, -.42), (-.05, .13, -.82)), ((0, -.09, -.02), (.16, -.12, -.38), (.02, -.13, -.80))]),
              hang=([((0, .20, .45), (.02, .27, .70), (.05, .19, .95)), ((0, -.20, .45), (.02, -.27, .70), (.05, -.19, .95))], [((0, .09, -.02), (.10, .12, -.42), (-.02, .13, -.84)), ((0, -.09, -.02), (.06, -.12, -.43), (-.10, -.13, -.82))]),
              point=([((0, .20, .45), (.17, .25, .22), (.42, .17, .30)), ((0, -.20, .45), (-.12, -.42, .42), (-.44, -.50, .46))], [((0, .09, -.02), (.42, .11, .02), (.50, .11, -.40)), ((0, -.09, -.02), (.42, -.11, .02), (.50, -.11, -.40))]))[pose]
    mesh('Arms', *join([tube(a, [.065, .055, .045], 10) for a in P_[0]]), j, parent=e); mesh('Hands', *join([ball(a[-1], .052, (1.3, .9, .8), 8) for a in P_[0]]), g, parent=e)
    mesh('Legs', *join([tube(a, [.085, .07, .055], 10) for a in P_[1]]), d, parent=e); mesh('Boots', *join([ball((a[-1][0] + .06, a[-1][1], a[-1][2] - .03), .085, (1.6, .75, .75), 8) for a in P_[1]]), g, parent=e)
    if pose in ('door', 'hang'): mesh('Pack', *box(-.30, -.15, -.16, .16, .05, .48), paint('Pack', OLIVE, .9), False, e)
    return e
def canopy(cloth, torn=(), name='Canopy', grow=0.):
    """A round canopy of 24 gores, 7.3 m, its harness at the origin and 6.6 m of line above it. torn: the gores that are open; grow: how far the last of them is."""
    e = finished(name) or empty(name)
    if e.children: return e
    n, R, up = 24, 3.65, 6.0; prof = [(.09, 2.10), (.30, 2.02), (.55, 1.78), (.78, 1.36), (.93, .82), (1.0, .28), (.965, 0.)]; v, f = [], []
    sub_ = 4   # points across one gore, so that it bellies out between its lines
    for r, z in prof:
        for i in range(n * sub_): a = 2 * math.pi * i / (n * sub_); b = 1 + .035 * math.sin(math.pi * (i % sub_) / sub_) * r; v.append((R * r * b * math.cos(a), R * r * b * math.sin(a), up + z * (1 + .02 * math.sin(math.pi * (i % sub_) / sub_))))
    N = n * sub_
    for k in range(len(prof) - 1):
        for i in range(N):
            gore = i // sub_
            if gore in torn and (gore != torn[-1] or k >= (len(prof) - 1) * (1 - grow) or not grow): continue
            f.append((k * N + i, k * N + (i + 1) % N, (k + 1) * N + (i + 1) % N, (k + 1) * N + i))
    mesh(name + 'Cloth', v, f, paint('Cloth' + name, cloth, .85, through=.5), parent=e)
    rnd = random.Random(5); rag = []   # strips of the torn cloth
    for q in torn:
        for w in range(3): a = 2 * math.pi * (q + .25 + .25 * w) / n; rag.append(([(R * .98 * math.cos(a), R * .98 * math.sin(a), up + .2), (R * 1.0 * math.cos(a + .035), R * math.sin(a + .035), up + .2), (R * .98 * math.cos(a + .02), R * .98 * math.sin(a + .02), up + 1.1 + rnd.random())], [(0, 1, 2)]))
    if rag: mesh(name + 'Rags', *join(rag), paint('Cloth' + name, cloth), False, e)
    lines = []
    for i in range(n):
        a = 2 * math.pi * i / n; foot = (.02, .19 if math.sin(a) > 0 else -.19, 1.0); rim = (R * .965 * math.cos(a), R * .965 * math.sin(a), up)
        if i == (torn[0] if torn else -1): lines.append(tube([rim, (rim[0] * 1.15, rim[1] * 1.15, up - .9), (rim[0] * .95, rim[1] * 1.3, up - 1.9), (rim[0] * 1.2, rim[1] * 1.25, up - 2.8)], .007, 4)); continue   # one that broke
        lines.append(tube([foot, rim], .007, 4))
    lines += [tube([(0, s * .17, .30), (.02, s * .19, 1.0)], .022, 5) for s in (-1, 1)]
    mesh(name + 'Lines', *join(lines), paint('Line', (.50, .48, .40), .9), parent=e)
    return e
def goose(k=0):
    """Wings of two parts that beat; the origin in the breast, flying to +X."""
    e = empty(f'Goose{k}'); g = paint('Goose', (.36, .31, .26), .8); mesh('GBody', *join([tube([(-.42, 0, .02), (-.25, 0, 0), (.05, 0, 0), (.24, 0, .03), (.42, 0, .05), (.66, 0, .07), (.76, 0, .07)], [.02, .09, .125, .10, .045, .04, .05], 10), ([(-.42, .07, .02), (-.42, -.07, .02), (-.60, 0, .02)], [(0, 1, 2)])]), g, parent=e)
    for s in (-1, 1):
        a = empty(f'GIn{s}', e); a.location = (.05, s * .09, .05); b = empty(f'GOut{s}', a); b.location = (0, s * .36, 0)
        mesh('GW1', [(.13, 0, 0), (-.17, 0, 0), (-.20, s * .37, 0), (.12, s * .37, 0)], [(0, 1, 2, 3)], g, False, a); mesh('GW2', [(.12, 0, 0), (-.20, 0, 0), (-.24, s * .34, 0), (-.13, s * .48, 0), (.03, s * .36, 0)], [(0, 1, 2, 3, 4)], paint('GooseTip', (.10, .085, .075), .8), False, b)
    e.rotation_mode = 'QUATERNION'; return e
def flap(g, t, phase):
    w = math.sin(2 * math.pi * 4.2 * t + phase); 
    for s in (-1, 1): a = next(c for c in g.children if c.name.startswith(f'GIn{s}')); a.rotation_mode = 'XYZ'; a.rotation_euler = (s * (.12 + .62 * w), 0, 0); b = next(c for c in a.children if c.name.startswith(f'GOut{s}')); b.rotation_mode = 'XYZ'; b.rotation_euler = (s * (.05 + .45 * math.sin(2 * math.pi * 4.2 * t + phase - .9)), 0, 0); yield a; yield b
def receiver(parent=None):
    e = finished('Receiver') or empty('Receiver', parent)
    if e.children: return e
    mesh('Case', *box(-.017, .017, -.032, .032, -.06, .06), paint('Case', (.09, .10, .075), .55), False, e); mesh('Face', *box(.0171, .0175, -.022, .022, .012, .048), paint('Face', (.55, .48, .28), .5, glow=.35), False, e); mesh('Aerial', *tube([(-.008, .024, .06), (-.008, .028, .30)], .0022, 6), paint('Metal', (.35, .35, .36), .35, 1.), parent=e)
    k = empty('Knob', e); k.location = (.017, 0, -.022); mesh('KnobM', *join([tube([(0, 0, 0), (.011, 0, 0)], .0125, 16), box(.0105, .0125, -.0015, .0015, 0, .012)]), paint('KnobP', (.03, .03, .03), .4), parent=k); n = empty('Needle', e); n.location = (.0178, 0, .014); mesh('NeedleM', *box(0, .0006, -.0007, .0007, 0, .028), paint('NeedleP', (.45, .04, .02), .5), False, n)
    return e
def glove(parent, side=1, name='Hand'):   # a fist or an open hand, fingers to +X, thumb to the side
    m = paint('Glove', (.085, .055, .035), .8); parts = [ball((0, 0, 0), .048, (1.05, .95, .5), 10)] + [tube([(.035, y, 0), (.075, y * 1.06, -.006), (.105, y * 1.08, -.022)], [.0115, .0105, .009], 8) for y in (-.032, -.011, .011, .032)] + [tube([(-.005, side * .042, 0), (.03, side * .066, -.006), (.058, side * .062, -.012)], [.013, .012, .010], 8), tube([(-.03, 0, 0), (-.10, 0, .004)], [.036, .044], 12)]
    return mesh(name, *join(parts), m, parent=parent)
def reach(h, tip, shoulder, back=Vector((0, 0, 1)), palm=.10):   # put a hand so that its fingertips are at tip, its arm coming from shoulder, the back of the hand towards `back`
    x = (Vector(tip) - Vector(shoulder)).normalized(); y = Vector(back).cross(x).normalized(); z = x.cross(y); h.rotation_quaternion = Matrix((x, y, z)).transposed().to_quaternion(); h.location = Vector(tip) - x * palm + z * .02
def sleeve(parent, rgb, length=.42, name='Sleeve'): return mesh(name, *tube([(-.09, 0, .004), (-.2, 0, .01), (-.09 - length, 0, .03)], [.052, .062, .075], 14), paint('Cloth_' + name, rgb, .85), parent=parent)
def arms(parent, reach=.55):   # the player's own: two gloves and sleeves before the eye
    out = []
    for s in (1, -1): h = empty(f'Arm{s}', parent); glove(h, -s, f'Hand{s}'); sleeve(h, OLIVE, .5, f'Sl{s}'); h.location = (reach, s * .24, -.26); out.append(h)
    return out
def boots(parent):
    d, g = paint('Trousers', (.05, .05, .055), .9), paint('BootP', (.045, .032, .024), .6); out = []
    for s in (1, -1): b = empty(f'Boot{s}', parent); mesh('Shin', *tube([(0, 0, 0), (.02, 0, .22), (.03, 0, .42), (-.12, 0, .62), (-.30, 0, .80)], [.058, .075, .075, .09, .10], 12), d, parent=b); mesh('BootM', *join([ball((.07, 0, -.06), .10, (1.55, .62, .62), 10), tube([(0, 0, -.06), (0, 0, .13)], [.062, .07], 12)]), g, parent=b); out.append(b)
    return out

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
def hang(e, fig, n, T, sway=6., seed=9):   # a jumper under a canopy: swings, the cloth breathes
    p = B(who_at(n, T)); w = Euler((math.radians(sway) * wobble(seed, T, .7), math.radians(sway) * wobble(seed + 1, T, .7), .4 + .25 * wobble(seed + 2, T, .15))).to_quaternion(); k = ring_of(OPEN[n], T)
    e.location = p; e.rotation_quaternion = w; b = 1 + .02 * wobble(seed + 3, T, 1.6); e.scale = (k * b, k * b, .75 + .25 * k)
    if fig: fig.location = p; fig.rotation_quaternion = w


# ---------------------------------------------------------------- the shots. Each builds its scene and returns a function that sets everything for a time t in it.
def s02():
    light(SUN_AIR); e = plane(); L = camera(85, 2.); knee = mesh('Knee', *tube([(-.45, -.05, .30), (-.05, -.05, .34), (.02, -.05, .28), (.05, -.05, -.05)], [.085, .078, .072, .06], 14), paint('Trousers', (.05, .05, .055), .9), parent=e)
    r = receiver(e); r.parent = e; h = empty('HandE', e); glove(h, 1); sleeve(h, OLIVE); k = next(c for c in r.children if c.name.startswith('Knob')); n = next(c for c in r.children if c.name.startswith('Needle')); knee.location = (-.62, 0, .10); island(8); sea(); clouds(n=160)
    def go(t):
        T = -142 + t; put_plane(e, T, .03 * wobble(3, t), .01 * wobble(4, t)); d = shake(t, .0012); r.location = Vector((-.62, -.05, .535)) + d; r.rotation_quaternion = Euler((0, -.95, math.pi + .15)).to_quaternion(); turn = ease((t - 1.3) / .35) * .55; k.rotation_quaternion = Euler((turn, 0, 0)).to_quaternion()
        n.rotation_quaternion = Euler((.25 + .12 * wobble(7, t, 3) + .3 * ease((t - 1.4) / .5), 0, 0)).to_quaternion(); knob = r.location + r.rotation_quaternion @ Vector((.030, 0, -.022)); reach(h, knob, knob + Vector((-.22, -.40, .16)), Vector((-.5 + turn * .5, .25, .8)), .112)
        at = e.matrix_basis @ Vector((-1.12 + .05 * ease(t / 4), .24, .93)); to = e.matrix_basis @ Vector((-.61, -.06, .54)); look(at, to, .05, .25, t, 11); L.data.dof.focus_distance = (to - at).length; return [e, r, k, n, h]
    return go
def s03():
    light(SUN_AIR); e = plane(); camera(35); clouds(z=800, n=520, box_=(-9000, -2600, -5100, 800), big=1.3); clouds(z=770, n=300, box_=(-9000, -2600, -5400, 800), seed=8, big=1.7); island(8); sea(); p = next(c for c in e.children if c.name.startswith('Prop'))
    def go(t):
        T = -138 + t; put_plane(e, T, .05 * wobble(3, t, .6), .012 * wobble(4, t, .6)); e.location.z += .5 * wobble(5, t, .5); at = e.location + e.rotation_quaternion @ Vector((4.5 - 4 * ease(t / 5), 25, 3.2 + .3 * wobble(6, t, .5))); look(at, e.location + e.rotation_quaternion @ Vector((-.6 - .8 * t / 5, 0, .4)), 0, .5, t, 12); return [e]
    return go
def seated(e, front=True, point=False):
    out = []
    if front:
        a = figure(ORANGE, 'point' if point else 'sit', 'Nigar'); a.parent = e; a.location = (.05, .33, .36); b = figure(BLUE, 'sit', 'Rauf'); b.parent = e; b.location = (.05, -.33, .36); out += [a, b]
    return out
def s04():
    light(SUN_AIR); e = plane(); n, r = seated(e); camera(28); island(4); sea(); rivers(); firs(much=.6); clouds(z=745, n=240, box_=(-8200, -2700, -5830, -300)); clouds(z=760, n=120, box_=(-5600, -3200, -2600, -2300), seed=9, big=1.4); clouds(z=760, n=90, box_=(-5600, 600, -2600, 1700), seed=10, big=1.4); chart = mesh('Chart', [(.38, -.58, .66), (.38, -.10, .66), (.62, -.10, .84), (.62, -.58, .84)], [(0, 1, 2, 3)], paint('Chart', (.60, .55, .42), .9), False, e)
    def go(t):
        T = -134 + t; put_plane(e, T, .03 * wobble(3, t, .5), .078 + .010 * wobble(4, t, .6)); d = shake(t, .004); at = e.matrix_basis @ (Vector((-1.18, .02, 1.02)) + d); to = e.matrix_basis @ Vector((3., -.02 - .05 * ease(t / 6), .86)); look(at, to, 0, .5, t, 13)
        tilt = ease((t - 4.1) / .5) * .35; n.rotation_quaternion = Euler((tilt * .3, .02 * wobble(8, t), -.05 - tilt)).to_quaternion(); r.rotation_quaternion = Euler((0, .10 + .02 * wobble(9, t), .05 + .25 * ease((t - 1.5) / .8) * (1 - ease((t - 3.6) / .6)))).to_quaternion(); return [e, n, r]
    return go
def s05():
    light(SUN_AIR); e = plane(); camera(60, 2.8); mesh('PackBig', *join([box(-.19, .19, -.15, .15, 0, .17), box(-.20, .20, -.02, .02, .165, .178)]), paint('Pack', OLIVE, .9), parent=e).location = (-.55, -.08, 0); seam = mesh('Seam', *box(-.12, .12, -.004, .004, 0, .004), paint('Thread', (.62, .58, .46), .9), False, e); seam.location = (-.55, .07, .172)
    card = empty('Card', e); mesh('CardM', *box(-.055, .055, -.038, .038, 0, .0012), paint('Paper', (.62, .52, .34), .9), False, card); mesh('Ink', *join([box(-.045, .02, .030 - .0078 * k, .0325 - .0078 * k, .0013, .0015) for k in range(9)]), paint('InkP', (.09, .05, .025), .9), False, card); h = empty('HandR', e); glove(h, 1); sleeve(h, BLUE); island(8); sea()
    def go(t):
        put_plane(e, -20 + t, .06 * wobble(3, t, .5), 0); d = shake(t, .002); up = ease(t / .9) * (1 - ease((t - 1.9) / .5)); card.location = Vector((-.52, -.10, .185 + .085 * up)) + d; card.rotation_quaternion = Euler((-.75 * up, .1, 1.45 + .1 * wobble(5, t))).to_quaternion(); pull = ease((t - 2.2) / .9)
        h.location = Vector((mix(-.44, -.50, pull), mix(-.145, .035, pull), mix(.262, .205, pull))) + d; h.rotation_quaternion = Euler((-.3, .5, mix(2.2, 2.7, pull))).to_quaternion(); at = e.matrix_basis @ Vector((-1.02, .10, .72)); to = e.matrix_basis @ Vector((-.53, -.06 + .06 * pull, .20)); look(at, to, 0, .45, t, 14); cam.data.dof.focus_distance = (e.matrix_basis @ card.location - at).length; return [e, card, h]
    return go
def flock(n=30, seed=3, spread=(16, 9, 5)):
    r = random.Random(seed); return [(goose(k), Vector((r.gauss(0, spread[0]), r.gauss(0, spread[1]), r.gauss(0, spread[2]))), r.uniform(0, 6.28), r.uniform(-.2, .2)) for k in range(n)]
def fly(fl, t, mid, way, out):
    for g, off, ph, yaw in fl: g.location = mid + off + Vector((0, 0, .06 * math.sin(26 * t + ph))); g.rotation_quaternion = Euler((0, -.08, way + yaw)).to_quaternion(); out.append(g); out += list(flap(g, t, ph))
def s06():
    light(SUN_AIR); e = plane(); n, r = seated(e); camera(35); clouds(z=850, n=260, box_=(-1900, -500, 200, 1200)); island(8); sea(); fl = flock(30, spread=(13, 8, 4.5))
    def go(t):
        T = -2.62 + t; bank = -.5 * ease((t - 1.7) / .8); put_plane(e, T, bank, 0); d = shake(t, .004); rot = e.matrix_basis; look(rot @ (Vector((-.62, .0, 1.0)) + d), rot @ Vector((3, .02, .95)), 0, .6, t, 15); n.rotation_quaternion = Euler((0, 0, 0)).to_quaternion(); out = [e, n, r]
        rise = -26 * (1 - ease(t / 1.9)); mid = B(STRIKE) + Vector((9 * math.cos(HEAD), 9 * math.sin(HEAD), .5 + rise)) + (2.62 - t) * Vector((-6 * math.cos(HEAD) - 5, 9, 0)); fly(fl, t, mid, HEAD + math.pi * .8, out); return out
    return go
def feathers(n, seed=6): m = paint('Feather', (.72, .68, .62), .9); r = random.Random(seed); return [(mesh(f'Fe{k}', [(-.07, 0, 0), (0, .014, .004), (.08, 0, .008), (0, -.014, .004)], [(0, 1, 2, 3)], m, False), Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .8))), [r.uniform(-9, 9) for _ in range(3)], r.uniform(.0, .5)) for k in range(n)]
def s07():
    light(SUN_AIR); e = plane('whole'); holed = paint('Glass_holed', (.85, .88, .9), .8, alpha=.62); screen = next(c for c in e.children if c.name.startswith('Screen')); camera(24); seated(e); clouds(z=780, n=260, box_=(-3400, -900, -600, 1500)); sea(); fl = flock(24, spread=(9, 4.2, 2.6)); fe = feathers(200); hit = .92
    def go(t):
        T = t - hit; put_plane(e, T, -.35 + .25 * ease((t - hit) / .6), .02 + .1 * ease((t - hit) / .7)); nose = B(plane_at(0)) + Vector((2.9 * math.cos(HEAD), 2.9 * math.sin(HEAD), .5)); f = Vector((math.cos(HEAD), math.sin(HEAD), 0)); s = Vector((-f.y, f.x, 0)); out = [e]
        now = e.location + f * 2.9 + Vector((0, 0, .4)); far = 6 + 30 * (hit - t) if t < hit else 6 - 2.2 * (t - hit); at = now + f * far + s * 2.6 + Vector((0, 0, -.7)); big = 1.5 + 6 * math.exp(-3 * max(0, t - hit)) * (t > hit); look(at, now + Vector((0, 0, .25)), 0, big, t, 16, 5.); screen.data.materials[0] = holed if t > hit + .08 else mats['Glass_whole']
        fly(fl, t, nose + f * 3 - s * 1.6 + (t - hit) * (-f * 9 + s * 4), HEAD + math.pi * .85, out)
        for o, v, w, late in fe: q = max(0, t - hit - late * .3); o.location = nose + v * .25 + (v * 5 * (1 - math.exp(-2.2 * q)) + f * (SPEED * q - 38 * (1 - math.exp(-1.1 * q)) * .8)); o.rotation_mode = 'XYZ'; o.rotation_euler = [a * q * 2 for a in w]; o.scale = [0. if t < hit + late * .3 else 1.] * 3; out.append(o)
        return out
    return go
def s08():
    light(SUN_AIR); e = plane('holed', prop='dead'); n, r = seated(e, point=True); camera(24); island(4); sea(); rivers(); firs(much=.5); fe = feathers(46, 9); chart = mesh('Chart', [(-.24, -.17, 0), (.24, -.17, .02), (.24, .17, -.02), (-.24, .17, .03)], [(0, 1, 2, 3)], paint('Chart', (.60, .55, .42), .9), False, e); p = next(c for c in e.children if c.name.startswith('Prop'))
    def go(t):
        T = 1.4 + t; calm = math.exp(-1.1 * t); put_plane(e, T, -.22 * calm + .06 * wobble(3, t, .8), .10 * calm + .05); d = shake(t, .035 * calm + .004); m = e.matrix_basis; look(m @ (Vector((-1.10, .06, .98)) + d), m @ Vector((3, .0 - .5 * ease((t - 2.1) / .7), .80)), 0, .7 + 5 * calm, t, 17, 1 + 3 * calm)
        p.rotation_quaternion = Euler((6 * (1 - math.exp(-1.6 * t)) - .15, 0, 0)).to_quaternion(); chart.location = (.45 - .95 * ease(t / 2.4) + .1 * wobble(5, t, 2), -.1 + .3 * wobble(6, t, 1.3), .92 + .14 * wobble(7, t, 1.6)); chart.rotation_mode = 'QUATERNION'; chart.rotation_quaternion = Euler((1.7 * wobble(8, t, 1.2), 2 * t, 1.6 * wobble(9, t, 1.1))).to_quaternion(); out = [e, p, chart, n, r]
        n.rotation_quaternion = Euler((0, 0, -.35 * ease((t - 1.9) / .5))).to_quaternion()
        for k, (o, v, w, late) in enumerate(fe): o.parent = e; q = (t * .9 + late * 5) % 2.2; o.location = (1.05 - 2.2 * q / 2.2, .45 * wobble(k, q, 1.2), .95 + .32 * wobble(k + 99, q, 1.4)); o.rotation_mode = 'XYZ'; o.rotation_euler = [a * q for a in w]; out.append(o)
        return out
    return go
def smoke(e, n=130):
    m = paint('Smoke', (.42, .42, .43), 1., alpha=.10); return [mesh(f'Sm{k}', *ball((0, 0, 0), 1, n=7), m) for k in range(n)]
def s09():
    light(SUN_AIR); e = plane('holed', prop='dead'); seated(e); camera(50); island(4); sea(); rivers(); firs(much=.5); wreck(); sm = smoke(e); T0 = 5.2; spot = B(plane_at(T0 + 1.9)) + Vector((14, 26, -34))
    def go(t):
        T = T0 + t; put_plane(e, T, .10 + .05 * wobble(3, t, .5), .07); to = e.location.copy(); lag = B(plane_at(T - .12)); look(spot, lag + Vector((0, 0, .5)), .06 * wobble(5, t, .3), .35, t, 18); out = [e]
        for k, o in enumerate(sm): q = k * .024; o.location = B(plane_at(T - q)) + Vector((0, 0, .55 + .5 * q)) + Vector((WIND[0], -WIND[1], 0)) * q * .5 - 2 * Vector((math.cos(HEAD), math.sin(HEAD), 0)); o.scale = [.38 + q * .7] * 3; out.append(o)
        return out
    return go
def wreck():
    x, y, z = [a / 100 for a in next(p['pos'] for p in isle['places'] if p['kind'] == 'Wreck')]; e = empty('Sevil'); m = paint('Rust', (.16, .07, .035), .9, haze=True)
    mesh('Hull', *join([([(-19, -3, 0), (-19, 3, 0), (14, 3.4, 0), (20, 0, 2), (14, -3.4, 0), (-19, -4.2, 6), (-19, 4.2, 6), (14, 4.6, 6.6), (21.5, 0, 8.2), (14, -4.6, 6.6)], [(0, 1, 6, 5), (1, 2, 7, 6), (2, 3, 8, 7), (3, 4, 9, 8), (4, 0, 5, 9), (5, 6, 7, 8, 9)]), box(-15, -7, -2.8, 2.8, 6, 11.5), tube([(6, 0, 6), (6, 0, 14)], .16)]), m, False, e); e.location = (x, -y, z - 1.2); e.rotation_quaternion = Euler((.13, -.07, math.radians(-48))).to_quaternion(); return e
def s10():
    light(SUN_AIR); e = plane('holed', door=False, prop='dead'); n = figure(ORANGE, 'sit', 'Nigar'); n.parent = e; n.location = (.05, .33, .36); r = figure(BLUE, 'door', 'Rauf'); camera(20); island(4); sea(); rivers(); firs(much=.6); c = canopy(BLUE, name='Blue'); T0 = 7.86 - 3.25; step = 3.25
    def go(t):
        T = T0 + t; put_plane(e, T, -.05 + .04 * wobble(3, t, .6), .05); m = e.matrix_basis; d = shake(t, .006); lean = ease((t - step) / .9); at = m @ (Vector((-.62, .50 - 1.32 * lean, .90 + .04 * lean)) + d); out = [e, n, r, c]
        if t < step: crouch = ease((t - step + .5) / .5); r.location = m @ Vector((-.42, -.78 - .08 * crouch, .40 - .12 * crouch)); r.rotation_quaternion = e.rotation_quaternion @ Euler((0, 0, -math.pi / 2 + mix(0, 2.2, ease((t - .5) / .5)) * (1 - ease((t - 2.6) / .4)))).to_quaternion()
        else: q = t - step; r.location = B(who_at('Rauf', 7.86 + q)) + m.to_3x3() @ Vector((-.42, -.86 - 1.6 * q, .28)); late = max(0, q - .75); r.location -= Vector((WAY[0], -WAY[1], 0)) * 30 * (late - .5 * (1 - math.exp(-late / .5))); r.rotation_quaternion = e.rotation_quaternion @ Euler((1.4 * q, .7 * q, -math.pi / 2 + q)).to_quaternion()
        show = max(0, t - step - .75); c.location = r.location; c.scale = [.001] * 3 if show == 0 else [ring_of(0, show * 1.6)] * 3; c.rotation_quaternion = Euler((.5 * math.exp(-show), -.6 * math.exp(-show), 0)).to_quaternion()
        aim = m @ Vector((-.46, -3, .82)); far = r.location + Vector((0, 0, 2 * (show > 0))); look(at, aim.lerp(far, ease((t - step) / .5)), 0, .8, t, 19); return out
    return go
def s11():
    light(SUN_AIR); e = plane('holed', door=False, prop='dead'); island(4); island(2, (-500, 300, 100, 900), 'Near'); sea(); rivers(); firs(much=.9); camera(18); a = arms(e); b = boots(e); leave = 2.9
    def go(t):
        T = 22.46 - leave + t; put_plane(e, T, .04 * wobble(3, t, .6), .05); m = e.matrix_basis; d = shake(t, .005); out = [e, *a, *b]; q = max(0, t - leave); breath = .02 * math.sin(2 * math.pi * t / 2.6); eye = Vector((-.55, .16 - .60 * ease((t - .5) / 1.3), .88 + breath)) + d
        reach(a[0], (-.08, -.66, .70), eye + Vector((.24, .16, -.36)), (-.6, .2, .7)); reach(a[1], (-.90, -.66, .70), eye + Vector((-.24, .16, -.36)), (.6, .2, .7))
        for k, o in enumerate(b): o.location = (-.40 - .24 * k, -.80, -.37); o.rotation_quaternion = Euler((.12, 0, -math.pi / 2)).to_quaternion()
        at = m @ eye
        if q: at = m @ eye + (B(who_at('You', 22.46 + q)) - B(plane_at(22.46 + q))) + m.to_3x3() @ Vector((-.4 * q, -2.4 * q, 0)); drop = m.inverted() @ at - eye; [setattr(o, 'location', Vector(o.location) + drop * (.9 if o in b else ease(q / .3))) for o in a + b]
        down = m @ (eye + Vector((.05, -1.0, mix(-.42, -1.45, ease((t - .6) / 1.1)) + .35 * ease((t - 1.9) / .9)))) if not q else (m @ (eye + Vector((.05, -1.0, -1.1)))).lerp(m @ Vector((0, 0, .5)), ease(q / .55)); look(at, down, .15 * q, .9, t, 20); return out
    return go
def tumbling(e, T): r = random.Random(2); return Euler((2.1 * T + .6 * wobble(31, T, .5), 1.1 * T, .7 * T)).to_quaternion()
def body_eye(q, at):   # the camera at a body's eyes: the body looks to +X, its feet to -Z
    cam.location = at; cam.rotation_quaternion = q @ Euler((math.radians(90), 0, math.radians(-90))).to_quaternion()
def s12():
    light(SUN_AIR); island(4); island(2, (-450, 250, 150, 850), 'Near', None); sea(); rivers(); firs(much=.9); camera(20); you = empty('You'); a = arms(you); b = boots(you); rag = mesh('Streamer', *tube([(-.2 - .35 * k, .05 * math.sin(k), .5 + .55 * k) for k in range(9)], [.05, .10, .16, .13, .2, .16, .22, .17, .08], 8), paint('ClothOlive', OLIVE, .9, through=.4), parent=you); T0 = 26.3
    def go(t):
        T = T0 + t; p = B(who_at('You', T)); turn = mix(0, 1.5 * 2 * math.pi, ease(t / 4.6) * .55 + .45 * t / 4.6); q = Euler((.35 * wobble(5, t, .6), .75 + turn, HEAD + .5 * t)).to_quaternion(); you.location = p; you.rotation_quaternion = q; d = shake(t, .012); out = [you, *a, *b, rag]; body_eye(q @ Euler((0, .32, 0)).to_quaternion() @ Euler([math.radians(1.6) * wobble(50 + k, t, 3.5) for k in range(3)]).to_quaternion(), p + q @ (Vector((.12, 0, .72)) + d))
        one, two = ease((t - 1.3) / .35), ease((t - 2.9) / .3); jerk = .05 * (ease((t - 1.8) / .1) - ease((t - 2.05) / .25)) + .07 * (ease((t - 3.4) / .1) - ease((t - 3.7) / .3)); a[1].location = Vector((.60, -.42, .30)).lerp(Vector((.47 + jerk, -.09, .44 - jerk)), one); a[1].rotation_quaternion = Euler((0, .5 - .3 * one, .2 + .9 * one)).to_quaternion(); a[0].location = Vector((.55, .46, .34)).lerp(Vector((.48 + jerk, .07, .41 - jerk)), two); a[0].rotation_quaternion = Euler((0, .5, -.3 - .8 * two)).to_quaternion()
        for k, o in enumerate(b): o.location = (.35 + .1 * wobble(60 + k, t, .8), .16 - .32 * k, -.72); o.rotation_quaternion = Euler((0, -.9, 0)).to_quaternion()
        rag.scale = [ease((t - 3.5) / .3)] * 3; rag.rotation_mode = 'QUATERNION'; rag.rotation_quaternion = Euler((.3 * wobble(70, t, 2), .3 * wobble(71, t, 2) - .5, 0)).to_quaternion(); return out
    return go
def s13():
    light(SUN_AIR); camera(18); island(8); sea(); c = canopy(OLIVE, (5, 6, 17), 'OliveTorn', .3); c2 = None; you = empty('You'); a = arms(you); T0 = OPEN['You'] - .35
    def go(t):
        T = T0 + t; hang(c, None, 'You', T, 9 * math.exp(-.3 * t) + 3); p = c.location; q = Euler((0, 0, 1.2 + .15 * wobble(5, t, .3))).to_quaternion(); you.location = p; you.rotation_quaternion = c.rotation_quaternion; jolt = 9 * math.exp(-3.5 * max(0, t - .5)) * (t > .35); at = p + c.rotation_quaternion @ Vector((.10, 0, .74)); to = p + c.rotation_quaternion @ Vector((.75, .25 * wobble(8, t, .4), 7.2)); look(at, to, .6, 1. + jolt, t, 22, 1 + jolt * .4)
        for k, o in enumerate(a): s = 1 - 2 * k; o.location = Vector((.10, s * .22, 1.22)).lerp(Vector((.45, s * .30, .5)), 1 - ease((t - .7) / .5)); o.rotation_quaternion = Euler((0, -1.45, s * .15)).to_quaternion()
        return [c, you, *a]
    return go
def s14():
    light(SUN_AIR, 4.); island(3); sea(); rivers(); firs(much=1.); camera(30); T0 = 41.2; C = {n: canopy(k, w, n + 'C') for n, k, w in (('You', OLIVE, (16, 17)), ('Rauf', BLUE, ()), ('Nigar', ORANGE, ()))}; F_ = {n: figure(k, 'hang', n) for n, k in (('You', OLIVE), ('Rauf', BLUE), ('Nigar', ORANGE))}; e = plane('holed', door=False, prop='dead')
    r = random.Random(7); sh = [(r.uniform(-900, 900), r.uniform(-900, 700)) for _ in range(9)]
    # The three are strung out along one line, half a kilometre from each other: no lens holds them all, and a canopy at that distance is a dot. So the other two are
    # set where they are seen, nearer than reckoned: Rauf 210 m off, high on the left; Nigar and the plane 190 to 260 m off on the right. They move the way they do.
    you0 = B(who_at('You', T0)); base = you0 + Vector((-10, -36, 5))
    seen = lambda az, up, far: base + Vector((math.sin(math.radians(az)) * far, math.cos(math.radians(az)) * far, far * math.tan(math.radians(up))))
    def go(t):
        T = T0 + t; out = []
        for n in C: hang(C[n], F_[n], n, T, 5, 9 + len(n)); out += [C[n], F_[n]]
        C['Rauf'].location = F_['Rauf'].location = seen(-14, 5, 210) + Vector((-4.5 * t, 9 * t, -5. * t)); C['Nigar'].location = F_['Nigar'].location = seen(46, 1.5, 190) + Vector((3 * t, 5 * t, -6. * t))
        e.location = seen(38, 5, 170) + Vector((20 * t, 9 * t, -5.5 * t)); e.rotation_quaternion = Euler((-.30 - .04 * t, .12, .42 - .06 * t)).to_quaternion(); out.append(e)
        at = base + (B(who_at('You', T)) - you0) * .8 + Vector((.6 * t, 0, 0)); az = math.radians(mix(4, 33, ease(t / 7))); look(at, at + Vector((math.sin(az), math.cos(az), -.07)) * 100, 0, .25, t, 23); return out
    return go
LAND_ = np.array([92., 98.])
def s15():
    light(SUN); island(4, skip=(-160, -160, 344, 344)); island(1, (-160, -160, 344, 344), 'Near'); sea(); rivers(); firs((-300, -250, 500, 450), 1.); stream(); camp(); camera(20); you = empty('You'); b = boots(you); T0 = DOWN['You'] - 6.1
    def go(t):
        T = T0 + t; p = B(who_at('You', T)); q = Euler((.05 * wobble(5, t, .7), .06 * wobble(6, t, .7), 1.3)).to_quaternion(); you.location = p; you.rotation_quaternion = q; knees = ease((t - 2.8) / .8)
        for k, o in enumerate(b): s = 1 - 2 * k; o.location = (.16 + .16 * knees + .02 * wobble(9 + k, t), s * mix(.17, .075, knees), -.86 + .10 * knees); o.rotation_quaternion = Euler((0, -.25 - .35 * knees, 0)).to_quaternion()
        at = p + q @ Vector((.13, 0, .70)); look(at, p + q @ Vector((.62 - .1 * knees, 0, -1.3)), 0, 1.1, t, 24); return [you, *b]
    return go
def camp():
    x, y = 60., 120.; z = land(x, y); m = paint('Plank', (.12, .085, .055), .9)
    mesh('Hut', *join([box(x - 2.4, x + 2.4, -y - 1.8, -y + 1.8, z, z + 2.1), ([(x - 2.8, -y - 2.2, z + 2.), (x + 2.8, -y - 2.2, z + 2.), (x + 2.8, -y, z + 3.5), (x - 2.8, -y, z + 3.5), (x + 2.8, -y + 2.2, z + 2.), (x - 2.8, -y + 2.2, z + 2.)], [(0, 1, 2, 3), (3, 2, 4, 5)])]), m, False)
def stream():   # the vale's own brook, roughly: its real line comes with Art/island/vale.xz
    w = [(143, 148.5), (126, 140.5), (112, 137), (102, 136.2), (89, 132.3), (76, 130.8), (60, 135), (43, 138.5), (22, 141.5), (0, 139), (-30, 133.5), (-65, 140.5), (-100, 143.5), (-140, 146.5), (-180, 142.5), (-220, 147), (-275, 143)]; v, f = [], []
    for k, (x, y) in enumerate(w): v += [(x, -y - 1.3, land(x, y) + .12), (x, -y + 1.3, land(x, y) + .12)]; f += [(2 * k - 2, 2 * k - 1, 2 * k + 1, 2 * k)] if k else []
    mesh('Brook', v, f, paint('Water', (.03, .05, .05), .08))
def wood(r=26):
    island(1, (-20, -20, 200, 210), 'Near'); trees = firs((LAND_[0] - 60, LAND_[1] - 60, LAND_[0] + 60, LAND_[1] + 60), 1.25, (*LAND_, r)); m = paint('Fern', (.05, .085, .025), .8); rnd = random.Random(8); parts = []
    for _ in range(420):
        x, y = LAND_[0] + rnd.gauss(0, 9), LAND_[1] + rnd.gauss(0, 9); z = land(x, y); s = rnd.uniform(.25, .6)
        if math.hypot(x - LAND_[0] + .4, y - LAND_[1] - .4) < 2.1: continue   # nothing right before the lens in 17 and 18
        for k in range(6): a = 6.283 * k / 6 + rnd.random(); parts.append(([(x, -y, z), (x + s * .6 * math.cos(a - .15), -y + s * .6 * math.sin(a - .15), z + s * .55), (x + s * 1.1 * math.cos(a), -y + s * 1.1 * math.sin(a), z + s * .35), (x + s * .6 * math.cos(a + .15), -y + s * .6 * math.sin(a + .15), z + s * .55)], [(0, 1, 2, 3)]))
    mesh('Ferns', *join(parts), m); return trees
def s16():
    light(SUN, 5.); trees = wood(); camera(20); you = empty('You'); b = boots(you); T1 = DOWN['You']; rnd = random.Random(3); br = []; g = land(*LAND_)
    for k in range(60): z = g + rnd.uniform(2.5, 17); a = rnd.uniform(0, 6.28); c = Vector((LAND_[0] + .9 * math.cos(a), -LAND_[1] + .9 * math.sin(a), z)); d = Vector((math.cos(a + 1.6 + rnd.gauss(0, .5)), math.sin(a + 1.6 + rnd.gauss(0, .5)), -.15)); br += [tube([c - d * 1.6, c, c + d * 1.4], [.03, .018, .006], 5)] + [([c + d * u, c + d * u + Vector((rnd.gauss(0, .22), rnd.gauss(0, .22), -.12)), c + d * (u + .09)], [(0, 1, 2)]) for u in [rnd.uniform(-1.4, 1.4) for _ in range(34)]]
    mesh('Branches', *join(br), paint('Fir', (.022, .040, .018), .85))
    def go(t):
        fall = 17 - 9.5 * t if t < 1.15 else 6.1 + .35 * math.exp(-5 * (t - 1.15)) * math.sin(14 * (t - 1.15)) if t < 1.55 else 6.1 - 4.9 * (t - 1.55) ** 2 * 1.6; p = Vector((LAND_[0], -LAND_[1], g + fall)); you.location = p; q = Euler((.2 * wobble(5, t, 1.5), .15 * wobble(6, t, 1.5), 1.3 + .5 * t)).to_quaternion(); you.rotation_quaternion = q
        for k, o in enumerate(b): s = 1 - 2 * k; o.location = (.30, s * .09, -.76); o.rotation_quaternion = Euler((0, -.6, 0)).to_quaternion()
        look(p + q @ Vector((.13, 0, .7)), p + q @ Vector((1.4, .2 * wobble(8, t, 1), -.55)), 0, 5, t, 25, 2.2); return [you, *b]
    return go
def s17():
    light(SUN, 5.); wood(); camera(35, 2.); g = land(*LAND_); f = Vector((LAND_[0], -LAND_[1], g)); b = boots(empty('You')); r = receiver(); c = canopy(OLIVE, (5, 6), 'OliveHung'); at = f + Vector((-1.5, -1.0, 0)); at.z = land(at.x, -at.y) + .10; rest = f + Vector((-.62, -.50, 0)); rest.z = land(rest.x, -rest.y) + .035
    def go(t):
        hit = .85; q = max(0, t - hit)
        for k, o in enumerate(b): s = 1 - 2 * k; drop = max(0, 4.9 * (hit - t) * 1.5) if t < hit else 0; o.location = f + Vector((.05 + .1 * k, s * .12, .12 + drop)); o.rotation_quaternion = Euler((0, .15 + .75 * ease(q / .3), .6)).to_quaternion()
        u = max(0, t - hit - .15); d = ease(u / .8); r.location = (f + Vector((-.25, -.28, .75))).lerp(rest, d) + Vector((0, 0, .16 * math.sin(math.pi * min(1, u / .8)) - .55 * d * (1 - d))); r.rotation_quaternion = Euler((1.45 * d + 6.283 * ease((u - .55) / .8), .15, .7)).to_quaternion(); c.location = f + Vector((1.6, 2.2, 1.2 - .5 * ease((t - 1.2) / 2.4))); c.rotation_quaternion = Euler((.5, .25 + .03 * wobble(4, t, .5), 0)).to_quaternion()
        look(at, f + Vector((.0, .05, .30)), 0, .1 + 1.6 * math.exp(-6 * q) * (t > hit), t, 26, 2); cam.data.dof.focus_distance = (r.location - at).length if t > hit + .4 else 1.9; return [*b, r, c]
    return go
def s18():
    light(SUN, 5.); wood(); L = camera(bpy.data.cameras.new('x').sensor_width / 2 / math.tan(math.radians(45))); g = land(*LAND_); f = Vector((LAND_[0], -LAND_[1], g)); c = canopy(OLIVE, (5, 6), 'OliveHung'); c.location = f + Vector((.6, .8, 3.4)); c.rotation_quaternion = Euler((.35, .22, .4)).to_quaternion(); far = canopy(ORANGE, (), 'NigarC'); r = receiver(); h = empty('HandE'); glove(h, 1); sleeve(h, OLIVE); eye = f + Vector((0, 0, .22)); r.location = f + Vector((.05, -.50, .05)); r.location.z = land(r.location.x, -r.location.y) + .045; r.rotation_quaternion = (eye + Vector((0, 0, .5)) - r.location).to_track_quat('X', 'Y') @ Euler((1.9, 0, 0)).to_quaternion()
    lids = [mesh(f'Lid{k}', [(-1, 0, 0), (1, 0, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)], paint('Lid', (.002, .001, .001), 1.), False) for k in (0, 1)]
    def go(t):
        up = Vector((.10, .16, 1)).normalized(); side = r.location + Vector((.0, 0, .05)) - eye; turn = ease((t - 3.7) / 1.1); to = eye + up.lerp(side.normalized(), turn) * 3; look(eye, to, .3 * (1 - turn), .5, t, 27); shut = max(1 - ease((t - .25) / .5), ease((t - 1.0) / .22) * (1 - ease((t - 1.32) / .45)), .0)
        for k, o in enumerate(lids): o.parent = cam; o.location = (0, 0, -.05); o.scale = (.2, .2, 1); o.location.y = (.0 + (1 - shut) * .075) if k else (-.2 - (1 - shut) * .075)
        far.location = eye + Vector((-60 + 24 * t, 120, 420)); far.scale = [1.6] * 3 if t < 3.2 else [.001] * 3; go_ = ease((t - 4.3) / 1.); reach(h, (r.location + Vector((-.30, .10, -.12))).lerp(r.location + Vector((-.02, .01, .05)), go_), eye + Vector((-.45, -.05, -.12)), (0, .35, 1)); return [far, h, *lids]
    return go
SHOTS = {n: globals().get(f's{n:02d}') for n in range(2, 19)}


# ---------------------------------------------------------------- render
def settings():
    r = S.render; w, h = map(int, A.size.split('x')); r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = w, h, 100, FPS; r.image_settings.file_format = 'PNG'; r.engine = 'CYCLES'; c = S.cycles; c.samples = A.samples or (128 if FINAL else 8); c.use_adaptive_sampling = True; c.adaptive_threshold = .03 if FINAL else .1
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 8 if FINAL else 3; c.transparent_max_bounces = 16; r.use_persistent_data = True; r.use_motion_blur = FINAL; r.motion_blur_shutter = .5; S.view_settings.view_transform = 'AgX'; S.view_settings.exposure = 0.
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
    clear(); mats.clear(); go = SHOTS[n](); settings(); count = round(SECONDS[n] * FPS); S.frame_start, S.frame_end = 1, count; asked = [int(f) for f in A.frames.split(',')] if A.frames else list(range(1, count + 1, A.step)); keyed = set()
    for f in sorted({q for a in asked for q in (a - 1, a, a + 1)}):   # its neighbours too, for the blur
        for o in go((f - 1) / FPS) + [cam]: key(o, f, 'location', 'rotation_euler' if o.rotation_mode == 'XYZ' else 'rotation_quaternion', 'scale')
        if cam.data.dof.use_dof: cam.data.dof.keyframe_insert('focus_distance', frame=f)
    if A.save: bpy.ops.wm.save_as_mainfile(filepath=A.save)
    out = Path(A.out) / f's{n:02d}'; out.mkdir(parents=True, exist_ok=True); import time
    for f in asked:
        p = out / f'{f:04d}.png'
        if p.exists(): continue
        t = time.time(); S.frame_set(f); go((f - 1) / FPS) if n == 7 else None; S.render.filepath = str(p); bpy.ops.render.render(write_still=True); print(f'shot {n} frame {f} of {count}: {time.time() - t:.1f} s', flush=True)


if __name__ == '__main__':
    for n in ([k for k in SHOTS] if A.shot == 'all' else [int(k) for k in A.shot.split(',')]): shoot(n)
