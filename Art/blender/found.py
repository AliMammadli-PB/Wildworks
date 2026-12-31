"""Models put together from scans and photographed surfaces (Poly Haven, ambientCG: CC0), in place of the plainest of the factory kit.
  python3 Tools/fetch_polyhaven.py && python3 Tools/fetch_ambientcg.py
  blender -b -P Art/blender/found.py [-- names]
Writes Art/genesis/found/GX_<Name>.glb, one each. Centimetres, Z up, standing on the ground at the origin; roots, sticks and rocks go a little below it. The front of a thing looks along +X."""
import bpy, bmesh, math, random, sys
import numpy as np
from math import pi, sin, cos
from pathlib import Path
from mathutils import Vector, Matrix, noise

ROOT = Path(__file__).resolve().parents[2]
SRC, OUT = ROOT / 'Art/polyhaven', ROOT / 'Art/genesis/found'
OUT.mkdir(parents=True, exist_ok=True)
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.use_denoising = False
parts, pieces, mats = [], {}, {}

# ---- surfaces
def picture(path, gain=None, grey=0., alpha=None, data=False):
    """A photograph, made warmer, darker or greyer if asked; alpha: another picture that says what is there."""
    im = bpy.data.images.load(str(path), check_existing=gain is None and not grey and alpha is None)
    if data: im.colorspace_settings.name = 'Non-Color'
    if gain is None and not grey and alpha is None: return im
    a = np.empty(len(im.pixels), 'f'); im.pixels.foreach_get(a); a = a.reshape(-1, 4)
    if grey: a[:, :3] += (a[:, :3].mean(1, keepdims=True) - a[:, :3]) * grey
    if gain is not None: a[:, :3] = np.clip(a[:, :3] * gain, 0, 1)
    if alpha:
        m = bpy.data.images.load(str(alpha)); b = np.empty(len(m.pixels), 'f'); m.pixels.foreach_get(b); a[:, 3] = b[0::4]
    new = bpy.data.images.new(f'T_{Path(path).stem}_{len(bpy.data.images)}', *im.size, alpha=bool(alpha))
    new.pixels.foreach_set(a.ravel())
    new.pack(); return new
def surface(name, color, normal=None, rough=None, k=.8, metal=0., bump=1., alpha=False):
    """k: roughness where there is no picture of it. rough: a picture, and the channel of it."""
    m = bpy.data.materials.new('GX_' + name); m.use_nodes = True
    t = m.node_tree; b = t.nodes['Principled BSDF']; l = t.links.new
    def tex(im): n = t.nodes.new('ShaderNodeTexImage'); n.image = im; return n
    c = tex(color); l(c.outputs['Color'], b.inputs['Base Color'])
    if alpha:
        cut = t.nodes.new('ShaderNodeMath'); cut.operation = 'GREATER_THAN'; cut.inputs[1].default_value = .5; l(c.outputs['Alpha'], cut.inputs[0]); l(cut.outputs[0], b.inputs['Alpha']); m.use_backface_culling = False
    if normal:
        n = t.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value = bump; l(tex(normal).outputs['Color'], n.inputs['Color']); l(n.outputs['Normal'], b.inputs['Normal'])
    if rough:
        s = t.nodes.new('ShaderNodeSeparateColor'); l(tex(rough).outputs['Color'], s.inputs['Color']); l(s.outputs['Green'], b.inputs['Roughness'])
    else: b.inputs['Roughness'].default_value = k
    b.inputs['Metallic'].default_value = metal
    return m
def ph(name, gain=None, grey=0., **kw): # a Poly Haven surface
    if name not in mats or gain or kw:
        d = SRC / name; m = surface(name, picture(d / f'{name}_Diffuse.jpg', gain, grey), picture(d / f'{name}_nor_gl.jpg', data=True), picture(d / f'{name}_arm.jpg', data=True), **kw)
        if gain or kw: return m
        mats[name] = m
    return mats[name]
def acg(name, gain=None, grey=0., alpha=False, **kw): # an ambientCG surface
    f = lambda k: SRC / name / f'{name}_1K-JPG_{k}.jpg'
    return surface(name, picture(f('Color'), gain, grey, f('Opacity') if alpha else None), picture(f('NormalGL'), data=True), None if 'k' in kw else picture(f('Roughness'), data=True), alpha=alpha, **kw)
def flat(name, color, k=.8, metal=0., glow=0.):
    m = bpy.data.materials.new('GX_' + name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = k; b.inputs['Metallic'].default_value = metal
    if glow: b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = glow
    return m

# ---- shapes
def solid_look(m): # some scans mark their brass or plastic as something light goes through (Lantern_01, plastic_crate_02), and the game took them at their word
    for b in [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'] if m.node_tree else []:
        b.inputs['Transmission Weight'].default_value = 0.
        for l in list(b.inputs['Alpha'].links):
            if l.from_node.type == 'TEX_IMAGE' and l.from_node.image and l.from_node.image.depth in (8, 24): m.node_tree.links.remove(l); b.inputs['Alpha'].default_value = 1.
def scan(name, pick=None, tris=None, skip=()):
    """The parts of a scanned model, each with the pivot it came with; pick: only those whose name holds this."""
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(next((SRC / name).glob('*.gltf'))))
    got = []
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type != 'MESH' or o.name.startswith('Icosphere') or (pick and pick not in o.name) or any(s in o.name for s in skip): bpy.data.objects.remove(o); continue
        w = o.matrix_world.copy(); o.parent = None; o.data.transform(w); o.matrix_world = Matrix()
        bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)   # the file splits points at the seams; joined again, thinning opens no cracks
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.object.mode_set(mode='OBJECT')
        if o.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
        got.append(o); [solid_look(m) for m in o.data.materials if m and 'glass' not in m.name.lower()]
    if tris:
        have = sum(len(p.vertices) - 2 for o in got for p in o.data.polygons)
        for o in got: thin(o, tris / have)
    return got
def thin(o, ratio):
    if ratio >= 1: return o
    bpy.context.view_layer.objects.active = o
    d = o.modifiers.new('d', 'DECIMATE'); d.ratio = ratio; d.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d'); return o
def middle(o, at=(.5, .5, .5)): # moves the mesh so that this point of its box is the origin
    v = [Vector(c) for c in o.bound_box]; lo, hi = (Vector([f(p[i] for p in v) for i in range(3)]) for f in (min, max))
    o.data.transform(Matrix.Translation(-Vector([lo[i] + (hi[i] - lo[i]) * at[i] for i in range(3)]))); return o
def put(o, at=(0, 0, 0), rot=(0, 0, 0), size=1.):
    s = Vector(size) if isinstance(size, (tuple, list)) else Vector((size,) * 3)
    from mathutils import Euler
    o.data.transform(Matrix.Translation(Vector(at) * .01) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal(s).to_4x4())
    if o not in parts: parts.append(o)
    return o
def twin(o): n = o.copy(); n.data = o.data.copy(); sc.collection.objects.link(n); return n
def mesh(name, verts, faces, mat, uvs=None, smooth=True):
    """verts in centimetres; uvs: one for each corner of each face, in order"""
    me = bpy.data.meshes.new(name); me.from_pydata([Vector(v) * .01 for v in verts], [], faces); me.materials.append(mat)
    if uvs: u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', [c for p in uvs for c in p])
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(faces))
    me.validate(); me.update(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def pipe(points, radius, mat, sides=8, tile=(1., 10.), ends=None, lumps=0., flat_=1.):
    """A round length along points; radius: a number or a function of 0..1. tile: turns of the picture round it, and centimetres of length to one picture."""
    p = [Vector(q) for q in points]; n = len(p); r = radius if callable(radius) else lambda t: radius
    v, f, uv, along, up = [], [], [], 0., None; off = Vector((random.uniform(-50, 50),) * 3); at = []
    for i, q in enumerate(p):
        way = (p[min(i + 1, n - 1)] - p[max(i - 1, 0)]).normalized()
        if up is None: up = way.orthogonal().normalized()
        up = (up - way * up.dot(way)).normalized(); side = way.cross(up)
        if i: along += (q - p[i - 1]).length
        at.append(along)
        for j in range(sides):
            a = j * 2 * pi / sides; k = r(i / (n - 1)); d = up * cos(a) + side * sin(a)
            if lumps: k *= 1 + lumps * noise.noise(d * 1.3 + q / max(k, .01) * .22 + off)
            w = q + d * k
            if flat_ != 1: w.z = q.z + (w.z - q.z) * flat_
            v.append(w)
    for i in range(n - 1):
        for j in range(sides):
            m = (j + 1) % sides; f.append((i * sides + j, i * sides + m, (i + 1) * sides + m, (i + 1) * sides + j))
            a, b, c, d = j / sides * tile[0], (j + 1) / sides * tile[0], at[i] / tile[1], at[i + 1] / tile[1]; uv += [(a, c), (b, c), (b, d), (a, d)]
    o = mesh('pipe', v, f, mat, uv)
    parts.append(o)
    for e, (i, flip) in enumerate(((0, True), (n - 1, False))):
        if ends is None and r(e) < .05: continue
        idx = [i * sides + j for j in range(sides)]; idx = idx[::-1] if flip else idx
        parts.append(mesh('end', [v[k] for k in idx], [tuple(range(sides))], ends or mat, [(.5 + .43 * cos(2 * pi * j / sides), .5 + .43 * sin(2 * pi * j / sides)) for j in range(sides)], False))
    return o
def path(*q, n=8): # a smooth way through these points
    q = [Vector(p) for p in q]; q = [q[0] * 2 - q[1]] + q + [q[-1] * 2 - q[-2]]; out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for k in range(n): t = k / n; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [q[-2]]
def lump(shape, mat=None, seg=(36, 24), tile=2.):
    """A closed body: shape(direction) -> where its skin is, in centimetres. Pictures lie on it from its poles."""
    (n, m), v, f, uv = seg, [], [], []
    for i in range(m + 1):
        for j in range(n): a, b = j * 2 * pi / n, pi * i / m; v.append(shape(Vector((sin(b) * cos(a), sin(b) * sin(a), cos(b)))))
    for i in range(m):
        for j in range(n):
            k = (j + 1) % n; f.append((i * n + j, (i + 1) * n + j, (i + 1) * n + k, i * n + k)); uv += [(j / n * tile, 1 - i / m * tile / 2), (j / n * tile, 1 - (i + 1) / m * tile / 2), ((j + 1) / n * tile, 1 - (i + 1) / m * tile / 2), ((j + 1) / n * tile, 1 - i / m * tile / 2)]
    o = mesh('lump', v, f, mat or flat('x', (1, 1, 1)), uv); parts.append(o); return o
def paint(objs, recipe, name, size=1024, own=True, normal=None, big=1.):
    """New colours for these, from a recipe of nodes, baked to the unwrap they have (own) or to a new one; the scan's normals stay.
    recipe(old colour socket, noise, mix) -> colour, roughness; big: how much larger than in the hand the thing is"""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.object
    for q in objs[1:]:
        if q in parts: parts.remove(q)
    if not own:
        for u in list(o.data.uv_layers): o.data.uv_layers.remove(u)
        o.data.uv_layers.new(name='UVMap'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004); bpy.ops.object.mode_set(mode='OBJECT')
    made = {kind: bpy.data.images.new(f'T_{name}_{kind}', size, size) for kind in ('Color', 'Rough')}; made['Rough'].colorspace_settings.name = 'Non-Color'
    keep = None
    for kind, im in made.items():
        for m in {s.material for s in o.material_slots}:
            m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; new, l = t.nodes.new, t.links.new
            if keep is None and b.inputs['Normal'].links: keep = b.inputs['Normal'].links[0].from_node.inputs['Color'].links[0].from_node.image
            old = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
            at = new('ShaderNodeNewGeometry').outputs['Position']
            def fog(scale, detail=6, stretch=(1, 1, 1), lo=.3, hi=.7, warp=0.):
                mp = new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; l(at, mp.inputs['Vector']); n = new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale / big; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = .62; n.inputs['Distortion'].default_value = warp; l(mp.outputs[0], n.inputs['Vector'])
                r = new('ShaderNodeMapRange'); r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = lo, hi; l(n.outputs['Fac'], r.inputs['Value']); return r.outputs['Result']
            def mix(f, a, c, how='MIX'):
                n = new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = how
                for s, q in ((0, f), (6, a), (7, c)):
                    if isinstance(q, (int, float)): n.inputs[s].default_value = q
                    elif isinstance(q, tuple): n.inputs[s].default_value = (*q, 1)
                    else: l(q, n.inputs[s])
                return n.outputs[2]
            c, r = recipe(old, fog, mix)
            e = new('ShaderNodeEmission'); out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
            q = c if kind == 'Color' else r
            if isinstance(q, (int, float)): e.inputs['Color'].default_value = (q, q, q, 1)
            else: l(q, e.inputs['Color'])
            l(e.outputs[0], out.inputs['Surface']); to = new('ShaderNodeTexImage'); to.image = im; t.nodes.active = to
        for q in bpy.data.objects: q.select_set(False)
        o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type='EMIT', margin=8); im.pack()
        for m in {s.material for s in o.material_slots}: l = m.node_tree.links.new; l(m.node_tree.nodes['Principled BSDF'].outputs[0], next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
    m = surface(name, made['Color'], normal or keep, made['Rough']); o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
    if o not in parts: parts.append(o)
    return o
def piece(name):
    def add(f): pieces[name] = f; return f
    return add
def rnd(a, b): return random.uniform(a, b)

# ---- leaves and what is made of plants
CUTS = [(30, 15, 120, 230), (190, 65, 262, 188), (342, 45, 428, 232), (35, 278, 118, 464), (200, 275, 287, 478), (365, 283, 440, 470)]   # where each leaf lies in the picture, in five hundredths
def green():
    if 'leaf' not in mats: mats['leaf'] = acg('LeafSet001', (.95, 1., .8), alpha=True)
    return mats['leaf']
def leaf(foot, way, up, long, curl=.25, fold=.18, which=None):
    """One leaf from its foot along way, its face to up; it bends back and is folded a little along the middle."""
    x0, y0, x1, y1 = (c / 500 for c in CUTS[random.randrange(6) if which is None else which]); wide = long * (x1 - x0) / (y1 - y0)
    way, up = Vector(way).normalized(), Vector(up); side = way.cross(up).normalized(); up = side.cross(way); v, f, uv = [], [], []
    for i in range(6):
        t = i / 5; a = curl * t * 2.2
        q = Vector(foot) + (way * cos(a * .5) + up * -sin(a * .5) * 1.) * long * t
        for j in range(3): s = j - 1; v.append(q + side * s * wide / 2 + up * abs(s) * wide * fold)
    for i in range(5):
        for j in range(2):
            a = i * 3 + j; f.append((a, a + 1, a + 4, a + 3)); u = lambda p, q: (x0 + (x1 - x0) * p / 2, 1 - y1 + (y1 - y0) * q / 5); uv += [u(j, i), u(j + 1, i), u(j + 1, i + 1), u(j, i + 1)]
    o = mesh('leaf', v, f, green(), uv); parts.append(o); return o
@piece('Leaf')
def f(): # a handful of fresh leaves, one over the other
    for i in range(11):
        a = i * 2.4 + rnd(-.3, .3); r = 1.6 + .25 * i; d = Vector((cos(a), sin(a), rnd(.02, .3))); leaf(Vector((cos(a + 2), sin(a + 2), 0)) * r * .5 + Vector((0, 0, .4 + .32 * i)), d, (rnd(-.25, .25), rnd(-.25, .25), 1), rnd(9, 12.5), rnd(.15, .5))
@piece('Fiber')
def f(): # long strands of bast, tied in the middle
    dry, tie = acg('ThatchedRoof001A', (1.75, 1.5, .85)), acg('ThatchedRoof001A', (1., .72, .4))
    for i in range(64):
        a, r = rnd(0, 6.28), 1.75 * math.sqrt(random.random()); y, z = r * cos(a), 1.9 + r * sin(a); e = [rnd(1.3, 2.5) for _ in 'ab']; L = [rnd(10, 14.5) for _ in 'ab']; q = [(-L[0], y * e[0] + rnd(-1, 1), max(.15, (z - 1.9) * e[0] + 1.5 + rnd(-.6, .4))), (-L[0] * .5, y * 1.35, max(.2, z * 1.05)), (0, y * .8, 1.9 + (z - 1.9) * .8), (L[1] * .5, y * 1.35, max(.2, z * 1.05)), (L[1], y * e[1] + rnd(-1, 1), max(.15, (z - 1.9) * e[1] + 1.5 + rnd(-.6, .4)))]
        pipe(path(*q, n=2), lambda t, k=rnd(.16, .3): k * (1 - .75 * abs(2 * t - 1) ** 3), dry, 4, (.3, 14), flat_=.8)
    for x in (-.75, 0, .75): pipe([(x + .12 * sin(a), 1.62 * cos(a), 1.9 + 1.62 * sin(a)) for a in [k * 2 * pi / 14 for k in range(15)]], .42, tie, 6, (.4, 6))
    pipe(path((.3, 1.3, 3.), (1.6, 1.9, 3.9), (3.2, 2.9, 2.6), (4.4, 3.9, .4), n=3), .3, tie, 5, (.4, 6))
@piece('Rope')
def f(): # a coil of laid rope, tied in two places
    m = acg('Rope001', (1.15, 1., .72)); q = []
    for i in range(7 * 30 + 1):
        a = i * 2 * pi / 30; turn = a / (2 * pi); lay = int(turn) % 7; r = 9.4 + (.95 if lay % 2 else -.75) + .3 * sin(a * 3 + lay); q.append((r * cos(a), r * sin(a) * .93, 1.1 + turn * 1.02 + .25 * sin(a * 2 + lay * 1.7)))
    pipe(q, .98, m, 8, (.7, 5))
    for a in (.5, 3.5):
        c = Vector((cos(a) * 9.4, sin(a) * 8.8, 4.6)); d = Vector((cos(a), sin(a), 0))
        for s in (-1.1, 0, 1.1): e = Vector((-sin(a), cos(a), 0)) * s; pipe([c + e + d * 2.6 * cos(b) + Vector((0, 0, 5. * sin(b))) for b in [k * 2 * pi / 16 for k in range(17)]], .55, m, 6, (.4, 5))
@piece('Berry')
def f(): # sprigs of a low bush with fruit
    twig, blue = ph('bark_brown_02', (.8, .62, .45)), flat('Berry', (.035, .045, .16), .32)
    for i in range(5):
        a = i * 2 * pi / 5 + rnd(-.3, .3); r, h = rnd(11, 15), rnd(8, 15); q = path((0, 0, .4), (r * .4 * cos(a), r * .4 * sin(a), h * .55), (r * cos(a), r * sin(a), h), n=5); pipe(q, lambda t: .38 - .22 * t, twig, 5, (.3, 9))
        for k in range(3, 11):
            p = q[k]; b = a + (1 if k % 2 else -1) * rnd(.6, 1.3); leaf(p, (cos(b), sin(b), rnd(.1, .6)), (0, 0, 1), rnd(4.5, 6.5), rnd(.1, .5))
        for k in range(8):
            p = q[4 + k % 6]; b = rnd(0, 6.28); c = p + Vector((1.5 * cos(b), 1.5 * sin(b), rnd(-1.6, -.4))); s = rnd(.7, .92); lump(lambda d, c=c, s=s: c + d * s * (1 - .22 * max(0, d.z - .8) / .2), blue, (10, 7))
@piece('Branch')
def f(): # three dry branches off the floor of the wood
    got = scan('dry_branches_medium_01', tris=2600)
    for o, y, z, w, s in zip(got, (0, 3.2, -3.), (1.6, 1., 1.), (.06, -.1, .16), (.2, .24, .3)): middle(o, (.5, .5, .5)); put(o, (rnd(-1, 1), y, z + .6), (0, 0, pi / 2 + w), s)
# ---- stones, clay and ores, as they lie on a belt
def heap(kind='namaqualand_rocks_01', tris=2400, size=.62):
    got = scan(kind, tris=tris); at = ((-6.8, -5, 0), (7, -4.6, 0), (.4, 7.2, 0), (0, -.4, 6.2))
    for o, p in zip(got, at): middle(o, (.5, .5, 0)); m = max(o.dimensions) * 100; put(o, (p[0], p[1], p[2] - .4), (rnd(-.12, .12), rnd(-.12, .12), rnd(0, 6.28)), size * 21 / m * (1.05 if p[2] else 1.12))
    return got
@piece('Stone')
def f(): paint(heap(), pale, 'Stone')
def pale(old, fog, mix): return mix(.62, old, mix(fog(12, 6), (.15, .148, .14), (.27, .265, .25))), .86
def iron(old, fog, mix): # brown haematite with bands of dark, half bright ore
    base = mix(.8, mix(1., old, (1.5, 1.3, 1.2), 'MULTIPLY'), mix(fog(14, 8), (.09, .026, .014), (.25, .085, .035))); vein = fog(7, 5, (1, 1, 3.2), .52, .60, 1.2); return mix(vein, base, mix(fog(60, 4), (.045, .04, .045), (.17, .15, .16))), mix(vein, (.88,) * 3, (.38,) * 3)
def copper(old, fog, mix): # brown-grey rock; verdigris crusts and thin veins of malachite where water ran in its cracks, rust round them, a few threads of the metal
    t = mix(0., (0,) * 3, (0,) * 3).node.id_data; new, l = t.nodes.new, t.links.new
    def sums(how, *q):
        n = new('ShaderNodeMath'); n.operation = how
        for i, v in enumerate(q):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: l(v, n.inputs[i])
        return n.outputs[0]
    line = lambda scale, wide, stretch=(1, 1, 1): sums('SMOOTH_MIN', 1., sums('MAXIMUM', 0., sums('SUBTRACT', 1., sums('DIVIDE', sums('ABSOLUTE', sums('SUBTRACT', fog(scale, 5, stretch, .3, .7, .9), .5)), wide))), .1) # where the noise passes its middle: a thread
    grey = mix(1., old, (0,) * 3, 'SATURATION'); rock = mix(.78, old, mix(1., grey, (.78, .68, .58), 'MULTIPLY')); where = fog(2.6, 5, (1, 1, 1.5), .44, .58); fine = fog(38, 8, (1, 1, 1), .44, .56); rust = mix(1., grey, (1.25, .62, .34), 'MULTIPLY'); rock = mix(sums('MULTIPLY', fog(4.2, 6, (1, 1, 1.4), .54, .72), .6), rock, rust)
    crust = sums('MULTIPLY', where, sums('MULTIPLY', fine, fog(9, 6, (1, 1, 1), .40, .56))); vein = sums('MULTIPLY', line(7, .035, (1, 1, 2.2)), fog(5, 3, (1, 1, 1), .42, .6)); green = mix(.45, mix(1., grey, mix(fog(24, 6), (.30, 1.0, .70), (.70, 1.55, 1.2)), 'MULTIPLY'), mix(fog(30, 6), (.045, .15, .105), (.14, .31, .235))); m = sums('MINIMUM', 1., sums('ADD', sums('MULTIPLY', crust, .85), sums('MULTIPLY', vein, .9)))
    c = mix(m, rock, green); g = sums('MULTIPLY', line(5, .012, (1.5, 1, 1)), fog(7, 3, (1, 1, 1), .56, .62)); return mix(g, c, (.34, .15, .07)), mix(g, mix(m, (.86,) * 3, (.72,) * 3), (.42,) * 3)
def coal(old, fog, mix): # black, in beds, with bright faces
    v = fog(9, 5, (1, 1, 5), .4, .62); return mix(v, (.022, .021, .021), mix(.5, (.05, .048, .047), mix(1., old, (.1,) * 3, 'MULTIPLY'))), mix(v, (.24,) * 3, (.72,) * 3)
for name, how in dict(IronOre=iron, CopperOre=copper, Coal=coal).items(): pieces[name] = lambda name=name, how=how: paint(heap(), how, name)
def wet(old, fog, mix): # red clay, damp in places
    c = mix(fog(5, 6), (.19, .075, .036), (.31, .135, .068)); d = fog(4.5, 5, (1, 1, 1), .47, .62); c = mix(fog(8, 4, (.5, .5, 5), .56, .7), c, (.27, .20, .14)); return mix(d, c, (.115, .043, .022)), mix(d, (.88,) * 3, (.62,) * 3)
def spit(at, dims, turn, rough=.5):
    """A clod as a spade cuts it: flat sides, one smooth face with the drag of the blade, corners gone soft."""
    off = Vector((rnd(-9, 9),) * 3); w = Vector(dims) / 2; e = .45
    def shape(d):
        p = Vector([math.copysign(abs(c) ** e, c) for c in d]); m = max(abs(c) for c in p); p = Vector([c / m * .5 + c * .5 for c in p])
        q = Vector((p.x * w.x, p.y * w.y, p.z * w.z)); q += d * noise.noise(d * 1.5 + off) * rough * 3.4 * (dims[2] / 8) + d * noise.noise(d * 4.5 + off) * rough * 1.1 * (dims[2] / 8)
        if d.z > .5: q.z += .16 * rough * sin(q.y * 4.2 + noise.noise(q * .3 + off))
        return q
    o = lump(shape, None, (44, 30)); put(o, Vector(at), turn); return o
@piece('Clay')
def f(): paint([spit((-6.4, -4.5, 4), (12.5, 10, 8), (.06, .03, .2)), spit((6.8, -3.4, 3.8), (11.5, 11, 7.6), (-.05, .04, -.5)), spit((.2, 7.4, 3.7), (13.5, 9.5, 7.4), (.05, -.06, 1.8)), spit((.2, -.4, 11), (12, 10, 7.4), (.16, -.1, .7))], wet, 'Clay', own=False, normal=picture(SRC / 'clay_plaster/clay_plaster_nor_gl.jpg', data=True))
# the same, standing out of the ground
def crag(kind, how, name, size, turn=0., tris=9000):
    got = scan(kind, tris=tris); [put(middle(o, (.5, .5, .06)), (0, 0, 0), (0, 0, turn), size) for o in got]
    if how: paint(got, how, 'Outcrop' + name, 2048, big=4.5)
@piece('OutcropStone')
def f(): crag('boulder_01', None, 'Stone', (1.15, 1.05, 1.45))
# OutcropIronOre: Art/blender/mended.py
# OutcropCopperOre: Art/blender/mended.py
@piece('OutcropCoal')
def f(): crag('boulder_01', coal, 'Coal', (1.2, 1.2, 1.15), 2.)
def dug(how, name, normal, clods=1., off=(3, 7, 1), high=74): # a low bank that has been dug: a slumped mound with a cut face and clods at its foot
    off = Vector(off)
    def bank(d):
        a = math.atan2(d.y, d.x); r = 105 + 16 * noise.noise(Vector((cos(a), sin(a), 0)) * 1.6 + off); z = max(d.z, -.12); p = Vector((d.x * r, d.y * r * .85, z * high * (1 - .15 * abs(d.x)))); p += d * (7 * noise.noise(d * 3.2 + off) + 2.2 * noise.noise(d * 9 + off))
        if p.x > 34: k = p.x - 34; p.x = 34 + k * .22 + 1.6 * sin(p.y * .45 + 2 * noise.noise(p * .05)) * min(1, k / 9) + max(0, 26 - p.z) * .35   # the face the spade left, with the marks of its blade
        return p
    o = lump(bank, None, (110, 60)); more = [spit((74 + rnd(-8, 20), y, 7), (rnd(22, 30), rnd(17, 24), rnd(13, 17)), (rnd(-.2, .2), rnd(-.2, .2), rnd(0, 3)), 1.) for y in (-52, -14, 26, 58)] if clods else []
    return paint([o] + more, how, name, 2048, own=False, normal=picture(SRC / normal, data=True), big=4.5)
# OutcropClay: Art/blender/mended.py

# ---- the foot of a tree: roots that leave the trunk, fork and go into the ground. For a trunk of 13 cm radius: scale by the tree's own
def roots(n, seed):
    random.seed(seed)
    if 'fir' not in mats: d = SRC / 'fir_tree_01/textures'; f = lambda k: next(d.glob(f'fir_tree_01_bark_{k}_*.jpg')); mats['fir'] = surface('RootBark', picture(f('diff'), (1.25, 1.15, 1.05)), picture(f('nor_gl'), data=True), picture(f('arm'), data=True), bump=1.4)
    def root(q, a, r, long, depth=0):
        """From q outwards along a: over the ground like a back, under it at its end."""
        pts, k = [], 9; p, h = Vector(q), a
        for i in range(k + 1):
            t = i / k; pts.append(p.copy()); h += rnd(-.32, .32) * (.4 + t); s = long / k; p = p + Vector((cos(h), sin(h), 0)) * s
            p.z = (q[2] - r * .1) * max(0, 1 - t * (2.6 if depth == 0 else 1.6)) ** 2 + (r * .30 * sin(t * 9 + a * 3) + r * .05) * (1 - t) - 5.5 * t ** 2.4
        way = path(*pts, n=2); o = pipe(way, lambda t: r * (1 - t) ** .8 + .5, mats['fir'], 9 if depth == 0 else 6, (1. if depth == 0 else .5, 34), lumps=.32, flat_=1.25 if depth == 0 else 1.)
        if depth < 2:
            for i in (range(3, 8, 2) if depth == 0 else (4,)):
                if random.random() < .8: root(pts[i] - Vector((0, 0, r * .15)), a + rnd(.45, .95) * random.choice((-1, 1)), r * (1 - i / 10) * rnd(.42, .62), long * rnd(.35, .55), depth + 1)
    turn = rnd(0, 6.28)
    for i in range(n): a = turn + i * 2 * pi / n + rnd(-.28, .28); r = rnd(4.6, 7.4); root((cos(a) * 7.5, sin(a) * 7.5, rnd(17, 27)), a, r, rnd(75, 135) * (.7 + r / 20))
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = bpy.context.object; parts[:] = [o]; thin(o, 2600 / sum(len(p.vertices) - 2 for p in o.data.polygons))   # there are thousands of trees
for i, n in enumerate((6, 7, 5)): pieces[f'Roots{i + 1}'] = lambda i=i, n=n: roots(n, 31 + i * 7)

# ---- tools and what stands in the camp
def one(name, tris=None, **kw): # a scan as one body
    got = scan(name, tris=tris, **kw); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in got]; bpy.context.view_layer.objects.active = got[0]
    if len(got) > 1: bpy.ops.object.join()
    return bpy.context.object
@piece('Hammer')
def f(): put(middle(one('cross_pein_hammer'), (.5, .5, 0)), (0, 0, 0), (0, 0, pi / 2), 1.45)
@piece('Chest')
def f():
    o = middle(one('wooden_crate_02'), (.5, .5, 0)); put(o, (0, 0, 0), (0, 0, pi / 2), .85)
    # the scan wears somebody's letters on both long sides: clean wood of the same boards is laid over them, along the grain
    im = next(n.image for n in o.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'diff' in n.image.name.lower()); n = im.size[0]; a = np.empty(n * n * 4, 'f'); im.pixels.foreach_get(a); a = a.reshape(n, n, 4)[::-1].copy(); k = n / 2048
    for x0, x1, y0, y1, by in ((40, 304, 1462, 1734, 284), (484, 766, 1484, 1750, -252)):
        x0, x1, y0, y1, by, soft = (int(q * k) for q in (x0, x1, y0, y1, by, 26)); x, y = np.arange(x0, x1), np.arange(y0, y1)[:, None]; m = np.clip(np.minimum(np.minimum(x - x0, x1 - 1 - x), np.minimum(y - y0, y1 - 1 - y)) / soft, 0, 1)[..., None]; m = m * m * (3 - 2 * m)
        a[y0:y1, x0:x1, :3] = a[y0:y1, x0:x1, :3] * (1 - m) + a[y0 + by:y1 + by, x0:x1, :3] * m
    im.pixels.foreach_set(a[::-1].ravel()); im.pack()
@piece('Concrete')
def f():
    o = middle(one('cement_bag'), (.5, .5, 0)); put(o, (0, -.5, 0), (0, 0, pi / 2 + .05), .42); n = twin(o); put(n, (0, 0, 0), (0, 0, -.16)); put(n, (1, 1.2, 6.9))
@piece('Water')
def f():
    k = .5; o = middle(one('wooden_bucket_01'), (.5, .5, 0)); put(o, (0, 0, 0), (0, 0, 0), k); n = 24; r = 15 * k * .98
    parts.append(mesh('water', [(r * cos(i * 2 * pi / n), r * sin(i * 2 * pi / n), 28.5 * k) for i in range(n)], [tuple(range(n))], flat('WaterSkin', (.02, .055, .06), .04), [(.5 + .5 * cos(i * 2 * pi / n), .5 + .5 * sin(i * 2 * pi / n)) for i in range(n)]))
@piece('Oil')
def f(): put(middle(one('barrel_03'), (.5, .5, 0)), (0, 0, 0), (0, 0, 0), .29)
@piece('Fuel')
def f(): put(middle(one('metal_jerrycan_green', 3000), (.5, .5, 0)), (0, 0, 0), (0, 0, pi / 2), .54)
@piece('Biomass')
def f(): put(middle(one('compost_bag_02', 2600), (.5, .5, 0)), (0, 0, 0), (0, 0, 0), .5)
@piece('Computer')
def f(): put(middle(one('classic_laptop', 5000), (.5, .5, 0)), (0, 0, 0), (0, 0, pi / 2), .42)
# ---- meat
def joint(cooked):
    """A leg: thick at one end, a bone out of the other."""
    off = Vector((2, 5, 9))
    def shape(d):
        t = (d.x + 1) / 2; w = 7.6 * (1 - .62 * t ** 1.5); p = Vector((d.x * 14.5, d.y * w * 1.05, d.z * w * .86)); return p + d * (1.3 * noise.noise(d * 2 + off) + .5 * noise.noise(d * 6 + off)) + Vector((0, 0, 1.2 * t))
    o = lump(shape, None, (64, 44)); bone = pipe(path((8, 0, 1.4), (16, 0, 2.2), (21.5, 0, 2.6), n=4), lambda t: 1.35 + .1 * sin(t * 6), flat('Bone', (.42, .34, .23), .55), 12, lumps=.2)
    [lump(lambda d, s=s: Vector((21.6, s * .95, 2.7)) + Vector((d.x * 1.5, d.y * 1.35, d.z * 1.5)) * (1 + .25 * noise.noise(d * 2 + off)), bone.data.materials[0], (14, 10)) for s in (-1, 1)]
    return o
def lift(z): [o.data.transform(Matrix.Translation((0, 0, z * .01))) for o in parts]
@piece('Meat')
def f():
    def raw(old, fog, mix):
        red = mix(fog(16, 6, (.35, 1, 1)), (.13, .012, .010), (.33, .035, .026)); thread = fog(24, 5, (.18, 1, 1), .58, .66, .6); fat = fog(5, 6, (.6, 1, 1), .55, .63, 1.); return mix(fat, mix(thread, red, (.45, .20, .16)), (.62, .47, .36)), mix(fat, (.26,) * 3, (.45,) * 3)
    paint([joint(False)], raw, 'Meat', 1024, own=False, normal=picture(SRC / 'clay_plaster/clay_plaster_nor_gl.jpg', data=True)); lift(6.3)
@piece('Roast')
def f():
    def done(old, fog, mix):
        c = mix(fog(9, 7), (.16, .052, .016), (.36, .15, .045)); burnt = fog(7, 8, (.5, 1, 1), .52, .68, .8); return mix(burnt, c, (.028, .013, .008)), mix(burnt, (.26,) * 3, (.7,) * 3)
    paint([joint(True)], done, 'Roast', 1024, own=False, normal=picture(SRC / 'bark_brown_02/bark_brown_02_nor_gl.jpg', data=True)); lift(6.3)
# ---- the kiln and the trap
def rocks(tris):
    if 'rocks' not in mats: mats['rocks'] = scan('namaqualand_rocks_01', tris=tris * 4); [middle(o) for o in mats['rocks']]; d = SRC / 'namaqualand_rocks_01/textures'; g = surface('Fieldstone', picture(next(d.glob('*diff*')), (.92, .95, .95), .72), picture(next(d.glob('*nor_gl*')), data=True), picture(next(d.glob('*arm*')), data=True)); [(o.data.materials.clear(), o.data.materials.append(g)) for o in mats['rocks']]; [setattr(o, 'hide_render', True) for o in mats['rocks']]
    return mats['rocks']
def fieldstone(at, size, turn=0., flat_=.8):
    o = twin(random.choice(rocks(300))); m = max(o.dimensions) * 100; put(o, (0, 0, 0), (rnd(-.3, .3), rnd(-.3, .3), rnd(-.4, .4)), [size / m] * 3); d = o.dimensions * 100; return put(o, at, (0, 0, turn), (1, 1, flat_))
def dark(m, k=.3): # the same surface under soot: its picture stays, a factor darkens it
    n = f'{m.name}_Soot{round(k * 100)}'
    if n not in mats:
        c = m.copy(); c.name = n; t = c.node_tree; b = t.nodes['Principled BSDF']; l = b.inputs['Base Color'].links; tint = (k * 1.04, k, k * .95, 1)
        if l: q = t.nodes.new('ShaderNodeMix'); q.data_type, q.blend_type = 'RGBA', 'MULTIPLY'; q.inputs[0].default_value = 1; t.links.new(l[0].from_socket, q.inputs[6]); q.inputs[7].default_value = tint; t.links.new(q.outputs[2], b.inputs['Base Color'])
        else: b.inputs['Base Color'].default_value = (*[v * k for v in b.inputs['Base Color'].default_value[:3]], 1)
        mats[n] = c
    return mats[n]
def sooted(o, where, steps=(.62, .36, .18), whole=False): # the further where(place in cm, normal) is over 0, the blacker, in steps with ragged edges; whole: the body in one tone
    me = o.data; new = {}; n = len(me.polygons)
    if not n: return
    mid = sum((f.center * 100 for f in me.polygons), Vector()) / n; one_ = where(mid, Vector((1, 0, 0))) + rnd(-.12, .12) if whole else 0
    for f in me.polygons:
        p = f.center * 100; v = one_ if whole else where(p, f.normal) + .35 * noise.noise(p / 9) + .15 * noise.noise(p / 3); k = sum(v > t for t in (0, .28, .56))
        if k:
            i = f.material_index
            if (i, k) not in new: me.materials.append(dark(me.materials[i], steps[k - 1])); new[i, k] = len(me.materials) - 1
            f.material_index = new[i, k]
FIRED = (.66, .69, .70)      # an old pipe is browner than a new pot
def fired(gain=(1., 1., 1.)): # clay burnt in an open fire: smoothed round with a wet hand, clouded where flame and smoke touched it, grit and hair cracks. 60 cm to a picture, its lines across it
    from scipy.ndimage import gaussian_filter as soft; from PIL import Image; import os; made = SRC / 'made'; made.mkdir(exist_ok=True)
    paths = [made / f'fired_{k}.jpg' for k in ('c', 'n', 'arm')]
    if not all(p.exists() for p in paths):
        r = np.random.default_rng(11); n = 1024; cloud = lambda s: (lambda q: (q - q.mean()) / q.std())(soft(r.standard_normal((n, n)).astype('f'), s, mode='wrap'))
        hand = cloud((3., 60.)) * .6 + cloud((9., 140.)) * .4; pores = np.clip(cloud(1.6) - 2.3, 0, 1); grit = np.clip(cloud(2.2) - 2.5, 0, 1); fine = cloud(1.0); hair = np.clip(1 - np.abs(cloud(34) + .25 * cloud(7)) / .018, 0, 1) * np.clip(cloud(60) - .7, 0, 1)
        smoke_, heat = np.clip(.45 * cloud((70, 95)) - .15, 0, 1), np.clip(.5 + .3 * cloud(48), 0, 1)
        c = np.array([.50, .245, .145], 'f') * (1 - heat[..., None]) + np.array([.62, .37, .235], 'f') * heat[..., None]; c = c * (1 + .06 * hand + .035 * fine)[..., None]; c = c * (1 - .62 * smoke_[..., None]) + np.array([.02, .02, .022], 'f') * smoke_[..., None]; c = c * (1 - .55 * pores - .6 * hair)[..., None] + np.array([.30, .27, .23], 'f') * grit[..., None] * .7
        H = soft(.9 * hand + .22 * fine + 1.2 * grit - 1.8 * pores - 2.4 * hair, .6, mode='wrap'); gy, gx = (np.roll(H, -1, k) - np.roll(H, 1, k) for k in (0, 1)); N = np.dstack([-gx * .8, gy * .8, np.ones_like(H)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
        for q, p in zip((c, N * .5 + .5, np.dstack([1 - .5 * pores, np.clip(.80 + .06 * smoke_ - .05 * heat + .04 * fine, .5, .97), pores * 0])), paths): t = p.with_name(f'{os.getpid()}_{p.name}'); Image.fromarray((np.clip(q, 0, 1) * 255).astype('uint8')).save(t, quality=93); os.replace(t, p)
    return surface('FiredClay', picture(paths[0], gain), picture(paths[1], data=True), picture(paths[2], data=True))
@piece('Kiln')
def f(): # fieldstones laid in clay round a fire: a mouth with a lintel in front, a clay chimney on top
    clay = acg('Clay005', (.62, .50, .40)); char = flat('Soot', (.012, .010, .009), .95); wide = lambda z: 60 * math.sqrt(max(0, 1 - (max(0, z - 30) / 95) ** 2))
    prof = lambda z: wide(z) - 7
    for z, k in ((8, 14), (23, 14), (38, 14), (53, 13), (67, 12), (80, 11), (92, 10), (103, 8)):
        for i in range(k):
            a = i * 2 * pi / k + z * .11; r = wide(z) - 7
            if z < 46 and abs((a + pi) % (2 * pi) - pi) < .42: continue
            fieldstone((r * cos(a), r * sin(a), z), rnd(30, 36) * (1 if z < 75 else .82), a + pi / 2, .8)
    core = lump(lambda d: d * 1. + Vector((d.x * 55, d.y * 55, max(-.02, d.z) * 114)) + d * 2.5 * noise.noise(d * 5), clay, (40, 24), 6)
    bpy.context.view_layer.objects.active = core   # the mouth is cut out of the core
    bpy.ops.mesh.primitive_cube_add(size=1); q = bpy.context.object; q.data.materials.append(char); q.scale = (.7, .44, .8); q.location = (.45, 0, .0); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    b = core.modifiers.new('b', 'BOOLEAN'); b.object = q; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; bpy.context.view_layer.objects.active = core; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(q)
    inner = lump(lambda d: Vector((d.x * 40 - 4, d.y * 21, max(0, d.z) * 39 + .6)), char, (24, 14)); inner.data.flip_normals()
    for s in (-1, 1): [fieldstone((56 - .06 * z, s * 27, z), 24, pi / 2, .8) for z in (8, 24)]
    lintel = twin(rocks(300)[1]); m = max(lintel.dimensions) * 100; put(lintel, (0, 0, 0), (0, 0, 0), 78 / m); d = lintel.dimensions; put(lintel, (52, 0, 45), (0, 0, 0 if d.y > d.x else pi / 2), (1, 1, .8))
    pipe([(0, 0, z) for z in range(100, 152, 5)], lambda t: 16.6 - 4.4 * t + 1.0 * (t > .93), fired(FIRED), 28, (2., 60), char, lumps=.05)
    wood, end = ph('bark_brown_02'), acg('TreeEnd001', (.8, .7, .6)); [pipe(path((28, -13 + 9 * i, 5 + i % 2 * 5), (76 + rnd(-6, 6), -15 + 10 * i, 4 + i % 2 * 3), n=4), 3.6, wood, 9, (.35, 40), end, lumps=.25) for i in range(4)]
    ember = flat('GX_Fire'[3:], (1., .22, .03), 1., 0., 14.); [lump(lambda d, c=Vector((rnd(8, 34), rnd(-15, 15), rnd(2.5, 5))), s=rnd(2.6, 4.6): c + Vector((d.x * s * 1.3, d.y * s, d.z * s * .7)), ember if i % 2 else char, (8, 6)) for i in range(16)]
    def smoke(p, n): return max(1.4 - math.hypot((p.x - 58) / 26, p.y / 34, max(0, p.z - 42) / 48, max(0, 30 - p.z) / 30), (p.z - 122) / 34) if p.x > 0 or p.z > 118 else -1
    bpy.context.view_layer.update()
    for o in parts:
        o.data.transform(o.matrix_world); o.matrix_world.identity()
        if o.name.startswith('pipe') and max(v.co.z for v in o.data.vertices) > 1.4: m = o.modifiers.new('s', 'SUBSURF'); m.subdivision_type = 'SIMPLE'; m.levels = 2; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='s')
        'Fire' in o.data.materials[0].name or sooted(o, smoke, whole=len(o.data.polygons) < 700 and max(v.co.z for v in o.data.vertices) < 1.2)
@piece('Trap')
def f(): # a deadfall: a slab on a notched stick, a fence of sticks that leads in, bait under the slab
    slab = twin(rocks(700)[1]); m = max(slab.dimensions) * 100; put(slab, (0, 0, 0), (0, 0, 0), 92 / m); put(slab, (-8, 0, 26), (0, -.52, 0), (1, 1, .62)); wood = ph('bark_brown_02'); end = acg('TreeEnd001', (.8, .7, .6)); cord = acg('Rope001', (1.15, 1., .72))
    pipe(path((36, 0, -3), (34, 1, 24), (31, 0, 53), n=4), 2.3, wood, 9, (.3, 30), end, lumps=.25); pipe(path((33.5, 0, 33), (20, .5, 27), (6, 0, 20), n=4), 1.4, wood, 8, (.2, 30), end, lumps=.2); pipe(path((9, 0, 23), (11, 1, 12), (13, 1, 0), n=4), 1.1, wood, 8, (.2, 30), end, lumps=.2)
    for z in (31.5, 33, 34.5): pipe([(33.6 + 2.9 * cos(k * pi / 6), 2.9 * sin(k * pi / 6), z) for k in range(13)], .7, cord, 6, (.4, 6))
    for i in range(11):
        a = .8 + i * (2 * pi - 1.6) / 10; x, y = 52 * cos(a), 47 * sin(a); pipe(path((x, y, -6), (x * 1.02, y * 1.02, 12), (x * 1.08 + rnd(-2, 2), y * 1.08 + rnd(-2, 2), rnd(24, 38)), n=3), lambda t, k=rnd(1.3, 1.9): k * (1 - .35 * t), wood, 7, (.25, 30), end, lumps=.3)
    pipe(path(*[(53.5 * cos(a) + (1.8 if i % 2 else -1.8) * cos(a), 48.5 * sin(a) + (1.8 if i % 2 else -1.8) * sin(a), 15 + .8 * (i % 3)) for i, a in enumerate([.8 + i * (2 * pi - 1.6) / 20 for i in range(21)])], n=3), .8, cord, 6, (.4, 6))
    blue = flat('Berry', (.035, .045, .16), .32); [lump(lambda d, c=Vector((14 + rnd(-6, 6), rnd(-7, 7), 1)): c + d * 1.1, blue, (8, 6)) for _ in range(9)]

finished = []
MEND = ('BigHouse', 'BigHouseCellar', 'Station', 'Container', 'IceShed', 'IceCabin', 'LakeHouse', 'PlayerHouse', 'PlayerHouseDoor')   # these are looked through for faults before they are written
def mend(o): # faces without area go; where two bodies share a plane and look the same way the game flickers between them, so the smaller one steps back a little over a millimetre
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.dissolve_degenerate(b, dist=2e-6, edges=b.edges[:]); b.to_mesh(o.data); b.free(); me = o.data; moved_ = 0
    for _ in range(8):
        me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) * 100.; I = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', I); I = I.reshape(-1, 3)
        E = np.empty(len(me.edges) * 2, int); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2); from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        body = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (len(V), len(V))))[1]; T = V[I]; c = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); area = np.linalg.norm(c, axis=1) / 2; N = c / np.maximum(area * 2, 1e-9)[:, None]; D = (N * T[:, 0]).sum(1); whole = np.bincount(body[I[:, 0]], area, body.max() + 1); planes, clash = {}, {}
        for i in np.where(area > 2)[0]:
            for q in {round(D[i] * 10), round(D[i] * 10 + .5) + .5}: planes.setdefault((*(round(float(x) * 40) for x in N[i]), q), []).append(i)
        for v in planes.values():
            if len(v) < 2 or len(set(body[I[v, 0]])) < 2: continue
            v = np.array(v); t = T[v]; ax = int(np.argmax(np.abs(N[v[0]]))); k = [x for x in range(3) if x != ax]; r = t[:, :, k]; e, f = r[:, 1] - r[:, 0], r[:, 2] - r[:, 0]; d = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]; d = np.where(np.abs(d) < 1e-6, 1e9, d)
            for a, i in enumerate(v):
                for w in ((.34, .33, .33), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7), (.9, .05, .05), (.05, .9, .05), (.05, .05, .9)):
                    p = np.dot(w, r[a]) - r[:, 0]; x, y = (p[:, 0] * f[:, 1] - p[:, 1] * f[:, 0]) / d, (e[:, 0] * p[:, 1] - e[:, 1] * p[:, 0]) / d
                    for h in v[(x > .01) & (y > .01) & (x + y < .99) & (np.abs(D[v] - D[i]) < .06) & (body[I[v, 0]] != body[I[i, 0]])]: s = min((body[I[g, 0]] for g in (i, h)), key=lambda g: (whole[g], g)); clash[s, tuple(np.round(N[i], 2))] = (N[i], D[i])
        if not clash: break
        for (s, _), (n, d) in clash.items(): at = np.where(body == s)[0]; at = at[np.abs(V[at] @ n - d) < .08]; V[at] -= n * .13; moved_ += 1
        me.vertices.foreach_set('co', (V / 100.).astype('f').ravel()); me.update()
    print(f'WW mended {o.name}: {moved_} faces stepped back', flush=True)
def finish(name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    o = bpy.context.object; parts.clear(); o.name = o.data.name = 'GX_' + name
    for u in o.data.uv_layers[1:]: o.data.uv_layers.remove(u)
    if name in MEND: mend(o)
    used = [s.material for s in o.material_slots]; order = list(dict.fromkeys(used)); idx = [order.index(used[p.material_index]) for p in o.data.polygons]
    o.data.materials.clear(); [o.data.materials.append(m) for m in order]; o.data.polygons.foreach_set('material_index', idx)
    b = [Vector(c) * 100 for c in o.bound_box]; lo, hi = ([f(p[i] for p in b) for i in range(3)] for f in (min, max))
    tone = o.data.color_attributes.get('Tone')
    if tone: [setattr(c, 'color', (1, 1, 1, 1)) for c in tone.data if not c.color[3]]; o.data.color_attributes.active_color = tone      # what has no tone of its own (nails, stone) is white
    print(f'WW {name}: {sum(len(p.vertices) - 2 for p in o.data.polygons)} triangles, {" x ".join(f"{hi[i] - lo[i]:.0f}" for i in range(3))} cm, foot {lo[2]:.1f}, {len(order)} surfaces', flush=True)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(OUT / f'GX_{name}.glb'), export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_image_format='AUTO' if any('LeafSet' in m.name for m in order) else 'JPEG', export_jpeg_quality=90, **({'export_vertex_color': 'ACTIVE'} if 'Flap' in o.data.color_attributes or tone else {}))
    o.hide_render = True; o.hide_set(True); finished.append(o)
def run(plain=('Outcrop', 'Roots')):
    """Makes the pieces asked for. plain: those that need no picture for the interface"""
    for name, make in pieces.items():
        if only and name not in only: continue
        random.seed(sum(map(ord, name))); noise.seed_set(5); make(); finish(name)

    # ---- a picture of each thing for the interface, on nothing, seen as the others are (kit.icons)
    sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = 256; sc.cycles.samples = 64; sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .85, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .9
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4.5; sun.data.angle = .15; sun.rotation_euler = (.75, .15, .6); sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
    for o in bpy.data.objects:
        if o.type == 'MESH': o.hide_render = True
    for o in finished:
        if o.name[3:].startswith(plain): continue
        o.hide_render = False; b = [Vector(c) for c in o.bound_box]; lo, hi = (Vector([f(p[i] for p in b) for i in range(3)]) for f in (min, max)); way = Vector((-.75 if o.name in ('GX_RoofSlope', 'GX_Stairs') else .75, -1, .62)).normalized()   # these rise away from the usual side
        cam.data.clip_start = .01; cam.location = (lo + hi) / 2 + way * 3.7 * (hi - lo).length / 2; cam.rotation_euler = way.to_track_quat('Z', 'Y').to_euler()
        sc.render.filepath = str(OUT / f'Icon_{o.name[3:]}.png'); bpy.ops.render.render(write_still=True); o.hide_render = True
if __name__ == '__main__': run()
