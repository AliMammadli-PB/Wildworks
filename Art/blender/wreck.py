"""The film's plane after nineteen years in the dry pan, for the game: belly down, wheels gone from under it, one wing torn off, propeller curled back.
    python Art/blender/wreck.py [-- PlaneHull ...]     (after film.py -- Plane)
PlaneHull, PlaneWing, PlaneTail, PlaneDoor, PlaneProp share one origin (on the ground under the cabin, nose to +X): put them at one place.
PlaneTorn (the left wing) and PlaneWheel lie apart, each with its own origin on the ground. PlaneAll (not for the game) shows them together."""
import json, math, sys
from pathlib import Path
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector, noise
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / 'Art/genesis/found'; only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
with bpy.data.libraries.load(str(ROOT / 'Art/film/Plane.blend')) as (a, b): b.objects = [n for n in a.objects if n.startswith('Plane_')]
P = {o.name[6:]: o for o in b.objects}
for o in P.values(): sc.collection.objects.link(o); o.hide_render = False
bpy.context.view_layer.update()
for o in P.values(): o.data.transform(o.matrix_world); o.matrix_world = Matrix()     # all in the plane's own metres
REST = Matrix.Translation((.05, 0, -1.02)) @ Matrix.Translation((0, 0, 1)) @ Matrix.Rotation(.055, 4, 'Y') @ Matrix.Rotation(-.075, 4, 'X') @ Matrix.Translation((0, 0, -1))
f3 = lambda p, k, s=0.: noise.noise(Vector(p) * k + Vector((s, s * 2, -s)))
def edit(o, fn):
    bm = bmesh.new(); bm.from_mesh(o.data); fn(bm); bm.to_mesh(o.data); bm.free(); o.data.update()
def drop(o, bad): edit(o, lambda bm: bmesh.ops.delete(bm, geom=[f for f in bm.faces if bad(f, o.data.materials[f.material_index].name.split('.')[0])], context='FACES'))
def slices(o, axis, places):
    def fn(bm):
        for x in places: c, n = [0, 0, 0], [0, 0, 0]; c[axis], n[axis] = x, 1; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=c, plane_no=n)
    edit(o, fn)
def move(o, fn):
    for v in o.data.vertices: v.co = fn(v.co.copy())
def copy(o): n = o.copy(); n.data = o.data.copy(); sc.collection.objects.link(n); return n
def join(name, objs):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.object; o.name = o.data.name = 'GX_' + name; return o
def fewer(o, k): bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; m = o.modifiers.new('d', 'DECIMATE'); m.ratio = k; bpy.ops.object.modifier_apply(modifier='d')
def flat(name, c, k, metal=0.):
    m = bpy.data.materials.get('GX_' + name) or bpy.data.materials.new('GX_' + name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = k; b.inputs['Metallic'].default_value = metal; return m
def plate(V, F, mat): me = bpy.data.meshes.new('p'); me.from_pydata([Vector(v) for v in V], [], F); me.materials.append(mat); me.uv_layers.new(name='UVMap'); o = bpy.data.objects.new('p', me); sc.collection.objects.link(o); return o
def tube(q, r, mat, n=8):
    V, F = [], []
    for i, p in enumerate(q): d = (Vector(q[min(i + 1, len(q) - 1)]) - Vector(q[max(i - 1, 0)])).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); V += [Vector(p) + (u * math.cos(a) + w * math.sin(a)) * r for a in [k * 2 * math.pi / n for k in range(n)]]
    F = [(i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j) for i in range(len(q) - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range(len(V) - n, len(V)))]; return plate(V, F, mat)

# ---- nineteen summers: paint bleached and chalky, dust in blotches, rust running from it; pictures at 2048 for the game
def grain(n, beta, seed): r = np.random.default_rng(seed); f = np.fft.rfft2(r.normal(size=(n, n))); k = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.rfftfreq(n)[None]) * n; k[0, 0] = 1; a = np.fft.irfft2(f / k ** beta, (n, n)); a -= a.min(); return (a / a.max()).astype('f')
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for t in [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]:
        im = t.image; w, h = im.size
        if max(w, h) > 2048: im.scale(w * 2048 // max(w, h), h * 2048 // max(w, h))
        if im.colorspace_settings.name != 'sRGB' or not m.name.startswith(('GX_PlaneSkin', 'GX_WingSkin', 'GX_TailSkin', 'GX_Fittings', 'GX_Seat', 'GX_Lining', 'GX_Spinner')) or im.get('old'): continue
        w, h = im.size; a = np.empty(w * h * 4, 'f'); im.pixels.foreach_get(a); a = a.reshape(h, w, 4); g1, g2 = (np.tile(grain(1024, b_, s), (2, 2))[:h, :w, None] for b_, s in ((1.5, 3), (1.0, 7))); c = a[..., :3]; grey = c.mean(-1, keepdims=True); c = c * .72 + grey * .10 + np.array((.115, .105, .085), 'f')
        d = np.clip((g1 * .65 + g2 * .5 - .52) / .16, 0, 1) * .62; c = c * (1 - d) + np.array((.50, .40, .28), 'f') * (.75 + .5 * g2) * d; r = np.clip((g2 - .60) / .07, 0, 1) * np.clip((g1 - .42) / .1, 0, 1) * .75; c = c * (1 - r) + np.array((.27, .125, .055), 'f') * r; a[..., :3] = np.clip(c, 0, 1); im.pixels.foreach_set(a.ravel()); im.update(); im.pack(); im['old'] = 1
    b = m.node_tree.nodes.get('Principled BSDF')
    if b and m.name.startswith('GX_Clear'):    # dusty glass
        b.inputs['Roughness'].default_value = .45
        if not b.inputs['Alpha'].links: b.inputs['Alpha'].default_value = .38; b.inputs['Base Color'].default_value = (.55, .48, .38, 1)
alu, bent = flat('AluOld', (.34, .33, .31), .62, .8), flat('Primer', (.23, .25, .13), .75)

# ---- the hull: no wheels, belly pressed flat and buckled on the ground
hull = P['Body']; drop(hull, lambda f, m: m in ('GX_GearLeg', 'GX_Rubber', 'GX_Hub') or (m == 'GX_Alu' and (f.calc_center_median().z < .97 or f.calc_center_median().x < -4.9)))
def press(p):
    side = math.exp(-((p.y - .52) / .4) ** 2 - ((p.x - 1.55) / .5) ** 2); p.y -= side * .13 * max(0, 1 - abs(p.z - 1.5) / .55)          # a blow on the left of the engine
    for x, y, z, r, d in ((-2.6, .35, 1.75, .45, .10), (-3.4, -.25, 1.9, .5, .09), (1.7, -.5, 1.45, .35, .08), (-1.95, -.55, 1.6, .4, .07)): q = Vector((x, y, z)); k = math.exp(-((p - q).length / r) ** 2); p.y -= math.copysign(k * d, y)
    return p
def ground(p, lift=0.):
    q = REST @ p; h = -.06 + .05 * f3((q.x, q.y, 0), 1.3)
    if q.z < h + .16: k = h + .16 - q.z; q.z = h + .16 - .16 * (1 - math.exp(-k / .16)) + min(k, .1) * .30 * f3(q, 6); q.y *= 1 + min(k, .3) * .28
    return q
move(hull, lambda p: ground(press(p))); fewer(hull, .60)
glass, screen = P['Windows'], P['ScreenHoled']; drop(glass, lambda f, m: f.calc_center_median().y > 0 and f.calc_center_median().x < -1.2); [move(o, lambda p: ground(press(p))) for o in (glass, screen)]     # one pane fell out
# ---- the left wing: a stub stays, the rest lies apart. Ragged where it tore
left, right = P['WingLeft'], P['WingRight']; slices(left, 1, [i * .045 for i in range(1, 60)] + [2.7 + i * .2 for i in range(1, 14)]); slices(left, 0, [-1.1 + i * .07 for i in range(1, 23)]); tear = lambda p: 1.02 + .22 * f3((p.x, 0, 1), 3.1) + .11 * f3((p.x, p.z * 3, 4), 11)
stub = copy(left); strut = lambda f: f.calc_center_median().z < 2.45
drop(stub, lambda f, m: f.calc_center_median().y > tear(f.calc_center_median()) or (strut(f) and f.calc_center_median().y > .9)); drop(left, lambda f, m: f.calc_center_median().y < tear(f.calc_center_median()) + .04 or (strut(f) and f.calc_center_median().y < 1.2))
def curl(s): # the skin bends where it was pulled apart
    def fn(p):
        k = max(0, 1 - abs(p.y - 1.05) / .42) ** 2 if p.z > 2.45 else 0; return p + Vector((.05 * f3(p, 5), s * .03 * f3(p, 9), .17 * f3((p.x, p.y, 0), 3.5, 2) + .06 * f3(p, 9))) * k
    return fn
move(stub, curl(1)); move(left, curl(-1))
def spars(y0, y1, end): # what the skin was riveted to
    z = lambda y: 2.70 + .018 * y; return [plate([(x - .012, y0, z(y0) - .06), (x - .012, y0, z(y0) + .07), (x - .012, y1, z(y1) + .05), (x - .012, y1 + .03, z(y1) - .05), (x + .012, y0, z(y0) - .06), (x + .012, y0, z(y0) + .07), (x + .012, y1, z(y1) + .05), (x + .012, y1 + .03, z(y1) - .05)], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], bent) for x in (.28, -.40)]
wx = [min(v.co.x for v in right.data.vertices if v.co.z > 2.6), max(v.co.x for v in right.data.vertices if v.co.z > 2.6)]; print('WW wing', wx, [min(v.co.z for v in right.data.vertices if abs(v.co.y) < .7 and v.co.z > 2.5), max(v.co.z for v in right.data.vertices)])
def inner(o): # the skin has a back: bare metal, green with primer
    m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .006; m.offset = -1; o.data.materials.append(bent); m.material_offset = 20; m.material_offset_rim = 20; bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='s')
inner(stub); inner(left); cable = [tube([(x, .7, 2.70), (x + .03, 1.2, 2.66), (x - .05 + .1 * i, 1.38, 2.42 - .1 * i), (x + .02, 1.42, 2.15 - .2 * i)], .006, alu, 6) for i, x in enumerate((-.1, .02, .1))]
stubs = [stub] + spars(.2, 1.12, 1) + cable; [move(o, lambda p: ground(p)) for o in stubs]
def sag(p): k = max(0, -p.y - .6); p.z -= .012 * k * k + .03 * k * max(0, k - 2.6); p.x -= .012 * k * k; return p   # the other hangs, its strut bowed
slices(right, 1, [-.6 - .25 * i for i in range(1, 20)]); move(right, lambda p: REST @ sag(p)); lo = min(v.co.z for v in right.data.vertices); print('WW tip', lo)
# ---- tail, door hanging open, propeller curled back by the ground
tail = P['Tail']; slices(tail, 1, [i * .15 for i in range(-11, 12)]); slices(tail, 2, [2.1 + i * .12 for i in range(1, 11)]); slices(tail, 0, [-5.7 + i * .12 for i in range(1, 16)])
def knock(p):
    if p.y > .5 and p.z < 2.4: p.z -= .55 * (p.y - .5) ** 1.5; p.x -= .1 * (p.y - .5)
    if p.z > 2.75: k = p.z - 2.75; p.y -= .5 * k * k + .06 * f3(p, 4)
    return REST @ p
move(tail, knock); door = P['Door']; hinge = Vector((-.18, -.60, 1.77)); D = Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(74), 4, 'Z') @ Matrix.Rotation(-.10, 4, 'X') @ Matrix.Rotation(.07, 4, 'Y') @ Matrix.Translation(-hinge); move(door, lambda p: REST @ D @ (p + Vector((0, .05 * f3(p, 2.2), 0))))
prop = P['Propeller']; slices(prop, 2, [1.6 + s * (.2 + .05 * i) for i in range(17) for s in (1, -1)]); hub = Vector((2.58, 0, 1.60))
def bend(p):
    q = p - hub; r = abs(q.z)
    if r > .24: s = math.copysign(1, q.z); R = .50 if s < 0 else 1.15; t = (r - .24) / R; q = Vector((q.x * math.cos(t) - R * (1 - math.cos(t)), q.y, s * (.24 + R * math.sin(t) + q.x * math.sin(t) * .6)))
    return REST @ (hub + Matrix.Rotation(math.radians(52), 4, 'X') @ q)
move(prop, bend); print('WW prop', min(v.co.z for v in prop.data.vertices))
# ---- what lies apart
torn = [left] + spars(1.0, 1.75, 0); T = Matrix.Rotation(math.radians(9), 4, 'X') @ Matrix.Rotation(math.radians(5), 4, 'Y') @ Matrix.Translation((0, -3.2, -2.75))
drop(left, lambda f, m: f.calc_center_median().z < 2.2)     # most of its strut broke away
def lie(p): q = T @ p; h = .02 * f3(q, 1.5); q.z = max(q.z + .30, h - .05 + .1 * (q.z + .30)); return q
[move(o, lie) for o in torn]
with bpy.data.libraries.load(str(ROOT / 'Art/film/Plane.blend')) as (a, b): b.objects = ['Plane_Body']
gear = b.objects[0]; sc.collection.objects.link(gear); gear.hide_render = False
drop(gear, lambda f, m: not (m in ('GX_GearLeg', 'GX_Rubber', 'GX_Hub', 'GX_Alu') and f.calc_center_median().y > .4 and f.calc_center_median().z < 1.06 and .3 < f.calc_center_median().x < 1.2)); W = Matrix.Translation((0, 0, .085)) @ Matrix.Rotation(math.radians(-96), 4, 'X') @ Matrix.Translation((-.78, -1.21, -.30)); move(gear, lambda p: W @ p); low = min(v.co.z for v in gear.data.vertices); move(gear, lambda p: p - Vector((0, 0, low + .05)))
SETS = {'PlaneHull': [hull, glass, screen] + stubs, 'PlaneWing': [right], 'PlaneTail': [tail], 'PlaneDoor': [door], 'PlaneProp': [prop], 'PlaneTorn': torn, 'PlaneWheel': [gear]}
NOTE = {'PlaneTorn': 'the torn left wing, apart: about 7 m to the left and behind, turned freely', 'PlaneWheel': 'lies apart, anywhere behind the hull'}
info = json.load(open(OUT / 'models.json')); done = []
for name, objs in SETS.items():
    o = join(name, objs); used = {p.material_index for p in o.data.polygons}; ms = list(o.data.materials); keep = list(dict.fromkeys(ms[i] for i in used)); ix = [keep.index(ms[p.material_index]) for p in o.data.polygons]; o.data.materials.clear(); [o.data.materials.append(m) for m in keep]; o.data.polygons.foreach_set('material_index', ix); o.data.validate(); o.data.set_sharp_from_angle(angle=math.radians(38)); done.append(o)
    n = sum(len(p.vertices) - 2 for p in o.data.polygons); b = [tuple(round(f(c[i] for c in o.bound_box), 2) for f in (min, max)) for i in range(3)]; print('WW', name, n, b, len(keep), flush=True)
    if only and name not in only: continue
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.export_scene.gltf(filepath=str(OUT / f'GX_{name}.glb'), export_format='GLB', use_selection=True, export_yup=True, export_image_format='AUTO' if any('Clear' in m.name for m in keep) else 'JPEG', export_jpeg_quality=88, export_animations=False)
    info[name] = {'place': 'dry pan, (910,660)', 'bump': 'mesh' if name in ('PlaneHull', 'PlaneTorn') else 'block', 'axe': False, 'note': NOTE.get(name, 'one origin for PlaneHull, PlaneWing, PlaneTail, PlaneDoor and PlaneProp: put all at the same place'), 'triangles': n}
(OUT / 'models.json').write_text('{\n' + ',\n'.join(f' {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in info.items()) + '\n}\n')
[bpy.data.objects.remove(P[k]) for k in ('ScreenWhole', 'ScreenCracked')]; done[5].matrix_world = Matrix.Translation((-3.2, 6.8, 0)) @ Matrix.Rotation(.7, 4, 'Z'); done[6].matrix_world = Matrix.Translation((-6.5, 1.2, 0)) @ Matrix.Rotation(2., 4, 'Z')
bpy.ops.wm.save_as_mainfile(filepath='/tmp/w/PlaneAll.blend' if Path('/tmp/w').exists() else str(ROOT / 'Art/polyhaven/made/PlaneAll.blend'), compress=False)
