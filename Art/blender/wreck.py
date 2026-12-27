"""The film's plane after nineteen years in the dry pan, for the game: belly down, wheels gone from under it, one wing torn off, the other broken outside its strut, propeller curled back.
    python Art/blender/wreck.py [-- PlaneHull ...]     (after film.py -- Plane; then panes.py if PlaneHullPanes was among them)
PlaneHull, PlaneHullPanes (its glass, apart so that the hull can be Nanite; panes.py paints it afterwards), PlaneWing, PlaneTail, PlaneDoor, PlaneProp share one origin (on the ground under the cabin, nose to +X): put them at one place.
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
# the other still hangs on its strut and is broken just outside it: the tip lies on the ground, the skin above the break is torn open over spars and ribs
FY, FA = -3.12, math.radians(60); LE, CH = .52, 1.62; up = lambda y: 2.60 + .018 * abs(y)
half = lambda t: .5 * (.2969 * math.sqrt(t) - .126 * t - .3516 * t * t + .2843 * t ** 3 - .1036 * t ** 4) / .1 * .26 * CH; mid = lambda t: .08 * t * (1 - t) * CH    # the section of film.py's wing
line = lambda x: FY + .10 * f3((x, 2, 0), 2.2) + .035 * f3((x, 5, 0), 9)      # the break wanders over the depth of the wing
def fold(p):
    if p.z < 2.42: return p
    d = line(p.x) - p.y; near = max(0, 1 - abs(d) / .55) ** 2; low_ = max(0, min(1, (2.66 - p.z) / .08))
    p = p + Vector((.03 * f3(p, 4), 0, (.10 * f3((p.x, p.y, 1), 5) - .05 * low_) * near + .030 * f3((p.x, p.y, 3), 1.6)))     # the skin buckles before it breaks
    if d <= 0: return p
    a = FA * min(1, d / .07); q = Vector((0, p.y - line(p.x), p.z - 2.60)); q = Matrix.Rotation(a, 3, 'X') @ q; return Vector((p.x - .10 * d, line(p.x) + q.y, 2.60 + q.z))
slices(right, 1, [-.6 - .16 * i for i in range(13)] + [-2.7 - .04 * i for i in range(23)] + [-3.66 - .16 * i for i in range(11)]); slices(right, 0, [LE - .07 * i for i in range(1, 23)])
def open_(c): # where the skin is gone from the top
    if c.z < up(c.y) + mid(min(1, max(0, (LE - c.x) / CH))) + .012: return False
    e = .05 * f3(c, 9, 4); d = c.y - line(c.x); t = (LE - c.x) / CH
    return -.13 + e * 1.6 < d < .20 + e * 2 + .10 * f3((c.x, 0, 0), 5) or (-2.32 + e < c.y < -1.62 + e and .30 + e < t < .66 + e) or (-4.42 + e < c.y < -3.72 + e and .26 + e < t < .70 + e)
drop(right, lambda f, m: open_(f.calc_center_median()))
def rib(y): # a pressed sheet with a flange; two of them flank the break
    n = 13; T_ = [.03 + .92 * i / (n - 1) for i in range(n)]; z = lambda t, s: up(y) + mid(t) + s * (half(t) - .032); V = [(LE - CH * t, y + e, z(t, s)) for e in (0, .012) for t in T_ for s in (1, -1)]; k = 2 * n
    return plate(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)] + [(k + 2 * i, k + 2 * i + 2, k + 2 * i + 3, k + 2 * i + 1) for i in range(n - 1)] + [(2 * i, 2 * i + 2, k + 2 * i + 2, k + 2 * i) for i in range(n - 1)] + [(2 * i + 1, k + 2 * i + 1, k + 2 * i + 3, 2 * i + 3) for i in range(n - 1)], bent)
def spar(t): # a channel along the wing, whole on the inside and snapped at the break
    x = LE - CH * t; out = []
    for ys in ([-1.4 - .1 * i for i in range(17)] + [FY + .03], [FY - .05 - .1 * i for i in range(13)]):
        V = [(x + e, y, up(y) + mid(t) + s * (half(t) - .030)) for y in ys for e, s in ((-.016, -1), (-.016, 1), (.016, 1), (.016, -1))]; m = len(ys); out.append(plate(V, [(4 * i + a, 4 * i + 4 + a, 4 * i + 4 + (a + 1) % 4, 4 * i + (a + 1) % 4) for i in range(m - 1) for a in range(4)] + [(0, 1, 2, 3), (4 * m - 1, 4 * m - 2, 4 * m - 3, 4 * m - 4)], bent))
    return out
bent = flat('PrimerOld', (.125, .13, .075), .85); cloth = right; bones = [rib(y) for y in (-1.55, -1.98, -2.40, -2.90, -3.40, -3.68, -4.07, -4.40)] + spar(.27) + spar(.68) + [tube([(x, -2.5, 2.70), (x, -2.95, 2.71), (x + .04, FY, 2.74), (x + .02, FY - .18, 2.78 - .03 * i)], .006, alu, 6) for i, x in enumerate((-.05, .03))]
inner(cloth); [move(o, lambda p: REST @ fold(p)) for o in [right] + bones]
print('WW tip', min(v.co.z for v in right.data.vertices if v.co.y < -4))
# ---- tail, door hanging open, propeller curled back by the ground
tail = P['Tail']; slices(tail, 1, [i * .15 for i in range(-11, 12)]); slices(tail, 2, [2.1 + i * .12 for i in range(1, 11)]); slices(tail, 0, [-5.7 + i * .12 for i in range(1, 16)])
def knock(p):
    if p.y > .5 and p.z < 2.4: p.z -= .55 * (p.y - .5) ** 1.5; p.x -= .1 * (p.y - .5)
    if p.z > 2.75: k = p.z - 2.75; p.y -= .5 * k * k + .06 * f3(p, 4)
    return REST @ p
def folded(o): # the door's narrow edge wore the lining drawn out into stripes: now the paint goes on round the edge as it lies beside it
    from mathutils.kdtree import KDTree
    me = o.data; uv = me.uv_layers.active.data; names = [m.name.split('.')[0] for m in me.materials]; k = names.index('GX_PlaneSkin'); at = lambda l: me.vertices[me.loops[l].vertex_index].co
    skin = [p for p in me.polygons if p.material_index == k]; n = sum((p.normal * p.area for p in skin), Vector()).normalized(); up = (Vector((0, 0, 1)) - n * n.z).normalized(); side = up.cross(n); bad = [p for p in me.polygons if names[p.material_index] == 'GX_Lining' and abs(p.normal.dot(n)) < .5]
    L = [l for p in skin if p.normal.dot(n) > .6 for l in p.loop_indices]; A = np.linalg.lstsq(np.array([(at(l).dot(side), at(l).dot(up), 1) for l in L]), np.array([uv[l].uv[:] for l in L]), rcond=None)[0]; tree = KDTree(len(L)); [tree.insert(at(l), i) for i, l in enumerate(L)]; tree.balance()
    for p in bad:
        m = np.array((p.normal.dot(side), p.normal.dot(up))); w = -m / np.hypot(*m)
        for l in p.loop_indices: q, i, d = tree.find(at(l)); uv[l].uv = Vector((np.array(uv[L[i]].uv[:]) + A[:2].T @ (w * max(0., (q - at(l)).dot(n)))).tolist())
        p.material_index = k
    print('edge', len(bad), flush=True)
def dusty(o): # its pane: clear, with the dust of the pan along its frame, dried rain, and the scratches of the sand; there are two sheets of it, so each holds half
    from scipy.ndimage import distance_transform_edt as far, gaussian_filter as soft
    from PIL import Image, ImageDraw
    me = o.data; uv = me.uv_layers.active.data; k = [m.name.split('.')[0] for m in me.materials].index('GX_Clear'); F = [p for p in me.polygons if p.material_index == k]; n = sum((p.normal * (1 if p.normal.dot(F[0].normal) > 0 else -1) * p.area for p in F), Vector()).normalized(); up = (Vector((0, 0, 1)) - n * n.z).normalized(); side = up.cross(n); at = lambda v: ((q := me.vertices[v].co).dot(side), q.dot(up))
    P = np.array([at(v) for p in F for v in p.vertices]); lo, hi = P.min(0) - .01, P.max(0) + .01; L = float(max(hi - lo)); S = 1024
    for p in F:
        for l, v in zip(p.loop_indices, p.vertices): uv[l].uv = [(c - a) / L for c, a in zip(at(v), lo)]
    im = Image.new('L', (S, S)); d = ImageDraw.Draw(im); [d.polygon([tuple(uv[l].uv * S) for l in p.loop_indices], fill=255, outline=255) for p in F]; pane = np.asarray(im) > 0; cm = L * 100 / S; r = far(pane) * cm; y, x = np.mgrid[:S, :S].astype('f') # row 0 is the foot, as Blender keeps its pictures
    a, b, c = grain(S, 1.4, 21), grain(S, .9, 22), grain(S, 1.1, 23); low = pane.any(1).argmax(); height = (y - low) * cm; run = soft(grain(S, .5, 24), (46, 1.1)); run = (run - run.min()) / (run.max() - run.min()); step = lambda v, e0, e1: (lambda t: t * t * (3 - 2 * t))(np.clip((v - e0) / (e1 - e0), 0, 1))
    rim = np.exp(-np.maximum(r - .25, 0) / (.55 + 2.6 * step(a, .3, .75))); foot = np.exp(-np.maximum(height, 0) / (2.5 + 7 * step(a, .3, .7))); film = .055 + .11 * step(a * .7 + b * .3, .42, .66); streak = step(run, .56, .78) * step(b, .3, .6) * (.35 + .65 * step(height, 34, 4)); spots = step(b, .66, .74) * .22
    dirt = np.clip(film + .50 * rim * (.55 + .45 * b) + .34 * foot * (.5 + .5 * c) + .15 * streak + spots * step(a, .4, .6), 0, .72); rng = np.random.default_rng(8); q = Image.new('L', (S * 2, S * 2)); d = ImageDraw.Draw(q)
    for i in range(150): # most follow the wiping hand, some go anywhere
        u, v = rng.uniform(0, S * 2, 2); w = rng.normal(.35, .22) if i % 4 else rng.uniform(0, 3.1); l = rng.gamma(2., 45); e = rng.normal(0, .25); d.line([(u + l * f * math.cos(w + e * f), v + l * f * math.sin(w + e * f)) for f in np.linspace(0, 1, 9)], fill=int(rng.uniform(50, 215)), width=1 + (i % 11 == 0))
    line = np.asarray(q.resize((S, S), Image.LANCZOS), 'f') / 255; alpha = np.clip(dirt + line * .30, 0, .8); seal = step(r + .10 * (a - .5), 1.55, 1.40); bulge = np.sqrt(np.clip(1 - ((r - .75) / .85) ** 2, 0, 1)); w = np.clip(line * 1.3, 0, 1)[..., None]; col = np.array((.300, .245, .170), 'f') * (.72 + .55 * c[..., None]); col = col * (1 - w) + np.array((.62, .62, .60), 'f') * w; col = col * (1 - seal[..., None]) + ((.011 + .016 * bulge * (.6 + .8 * b) + .050 * step(c, .56, .74) * (1 - bulge * .5))[..., None] * np.array((1.06, 1., .90), 'f')) * seal[..., None]; alpha = np.maximum(alpha, seal); srgb = np.where(col < .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-6) ** (1 / 2.4) - .055)
    m = me.materials[k].copy(); me.materials[k] = m; m.name = 'GX_Clear'; t = m.node_tree; B = t.nodes['Principled BSDF']
    def image(name, px, data=False):
        i = bpy.data.images.new(name, S, S, alpha=not data)
        if data: i.colorspace_settings.name = 'Non-Color'
        i.pixels.foreach_set(px.astype('f').ravel()); i.update(); i.pack(); e = t.nodes.new('ShaderNodeTexImage'); e.image = i; return e
    e = image('DoorClear_c', np.dstack([srgb, alpha])); t.links.new(e.outputs[0], B.inputs['Base Color']); t.links.new(e.outputs[1], B.inputs['Alpha']); one = np.ones((S, S), 'f'); g = image('DoorClear_r', np.dstack([one, np.clip(.10 + 1.25 * np.clip(dirt - .06, 0, 1) + line * .3, 0, .9) * (1 - seal) + (.58 + .25 * c) * seal, one * 0, one]), True); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(g.outputs[0], s.inputs[0]); t.links.new(s.outputs[1], B.inputs['Roughness']); t.links.new(s.outputs[2], B.inputs['Metallic']); return m
move(tail, knock); door = P['Door']; hinge = Vector((-.18, -.60, 1.77)); D = Matrix.Translation(hinge) @ Matrix.Rotation(math.radians(74), 4, 'Z') @ Matrix.Rotation(-.10, 4, 'X') @ Matrix.Rotation(.07, 4, 'Y') @ Matrix.Translation(-hinge); move(door, lambda p: REST @ D @ (p + Vector((0, .05 * f3(p, 2.2), 0)))); folded(door); clear_ = dusty(door)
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
SETS = {'PlaneHull': [hull] + stubs, 'PlaneHullPanes': [glass, screen], 'PlaneWing': [right] + bones, 'PlaneTail': [tail], 'PlaneDoor': [door], 'PlaneProp': [prop], 'PlaneTorn': torn, 'PlaneWheel': [gear]}
NOTE = {'PlaneTorn': 'the torn left wing, apart: about 7 m to the left and behind, turned freely', 'PlaneWheel': 'lies apart, anywhere behind the hull'}
info = json.load(open(OUT / 'models.json')); done = []
for name, objs in SETS.items():
    o = join(name, objs); used = {p.material_index for p in o.data.polygons}; ms = list(o.data.materials); keep = list(dict.fromkeys(ms[i] for i in used)); ix = [keep.index(ms[p.material_index]) for p in o.data.polygons]; o.data.materials.clear(); [o.data.materials.append(m) for m in keep]; o.data.polygons.foreach_set('material_index', ix); o.data.validate(); o.data.set_sharp_from_angle(angle=math.radians(38)); done.append(o)
    n = sum(len(p.vertices) - 2 for p in o.data.polygons); b = [tuple(round(f(c[i] for c in o.bound_box), 2) for f in (min, max)) for i in range(3)]; print('WW', name, n, b, len(keep), flush=True)
    if only and name not in only: continue
    if name == 'PlaneDoor': other = bpy.data.materials.get('GX_Clear'); other is not clear_ and other and setattr(other, 'name', 'GX_ClearOther'); clear_.name = 'GX_Clear'   # the importer knows glass by this name
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.export_scene.gltf(filepath=str(OUT / f'GX_{name}.glb'), export_format='GLB', use_selection=True, export_yup=True, export_image_format='AUTO' if any('Clear' in m.name for m in keep) else 'JPEG', export_jpeg_quality=88, export_animations=False)
    info[name] = {'place': 'dry pan, (910,660)', 'bump': 'mesh' if name in ('PlaneHull', 'PlaneHullPanes', 'PlaneTorn', 'PlaneWing') else 'block', 'axe': False, 'note': NOTE.get(name, 'one origin for PlaneHull, PlaneHullPanes, PlaneWing, PlaneTail, PlaneDoor and PlaneProp: put all at the same place'), 'triangles': n}
(OUT / 'models.json').write_text('{\n' + ',\n'.join(f' {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in info.items()) + '\n}\n')
[bpy.data.objects.remove(P[k]) for k in ('ScreenWhole', 'ScreenCracked')]; done[6].matrix_world = Matrix.Translation((-3.2, 6.8, 0)) @ Matrix.Rotation(.7, 4, 'Z'); done[7].matrix_world = Matrix.Translation((-6.5, 1.2, 0)) @ Matrix.Rotation(2., 4, 'Z')
bpy.ops.wm.save_as_mainfile(filepath='/tmp/w/PlaneAll.blend' if Path('/tmp/w').exists() else str(ROOT / 'Art/polyhaven/made/PlaneAll.blend'), compress=False)
