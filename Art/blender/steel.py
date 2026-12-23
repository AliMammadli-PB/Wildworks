"""Painted and bare steel, plastic and rubber that have been at work, baked with all that lies on them (worn edges, dirt in corners, runs under
bolts, dust on top) into ONE set of pictures for a whole model: one surface is one draw call in the game. Centimetres, X forward, Z up.
A model is built of `one` (made once, unwrapped, baked) and its copies, which show the same piece of picture. After Tools/fetch_polyhaven.py."""
import bpy, bmesh, math, os, random
import numpy as np
from math import pi, sin, cos
from pathlib import Path
from mathutils import Vector, Matrix, Euler
ROOT = Path(__file__).resolve().parents[2]; SRC = ROOT / 'Art/polyhaven'; QUICK = bool(os.environ.get('WW_QUICK'))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = False
try:
    cards = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP'):
        cards.compute_device_type = kind; cards.get_devices()
        if any(d.type == kind for d in cards.devices): sc.cycles.device = 'GPU'; [setattr(d, 'use', d.type == kind) for d in cards.devices]; break
except (KeyError, TypeError): pass

# ---- what things are made of. paint, what is under it, how worn, how dirty, roughness, metal
KIND = dict(
    paint=dict(c=(.135, .160, .172), worn=.85, dirt=.85, r=(.38, .62)), blue=dict(c=(.030, .085, .140), worn=.8, dirt=.55, r=(.36, .6)), green=dict(c=(.050, .105, .075), worn=.8, dirt=.6, r=(.38, .62)),
    yellow=dict(c=(.52, .27, .018), worn=.8, dirt=.6, r=(.38, .62)), red=dict(c=(.30, .028, .016), worn=.8, dirt=.55, r=(.36, .6)), white=dict(c=(.50, .49, .45), worn=.3, dirt=.6, r=(.35, .6)), dark=dict(c=(.030, .033, .036), worn=.4, dirt=.5, r=(.42, .68)),
    zinc=dict(c=(.42, .435, .44), worn=0, dirt=.5, r=(.32, .52), metal=.92, spangle=.5), steel=dict(c=(.50, .49, .47), worn=0, dirt=.35, r=(.20, .38), metal=.95), cast=dict(c=(.105, .10, .095), worn=.15, dirt=.6, r=(.5, .75), metal=.6),
    black=dict(c=(.018, .018, .019), worn=0, dirt=.45, r=(.45, .65)), strip=dict(c=(.30, .33, .27), worn=0, dirt=.7, r=(.35, .5)), rubber=dict(c=(.020, .020, .020), worn=0, dirt=.6, r=(.7, .88)), ink=dict(c=(.012, .012, .013), worn=.2, dirt=.3, r=(.4, .6)), sign2=dict(c=(.60, .20, .015), worn=.45, dirt=.4, r=(.3, .5)), sign=dict(c=(.62, .36, .012), worn=.3, dirt=.45, r=(.35, .5)), alu=dict(c=(.56, .565, .57), worn=0, dirt=.4, r=(.30, .46), metal=.95), brick=dict(c=(.24, .13, .085), worn=0, dirt=.9, r=(.85, .95)), concrete=dict(c=(.30, .29, .27), worn=0, dirt=.8, r=(.82, .95)),
    hot=dict(c=(.17, .125, .10), worn=.35, dirt=.8, r=(.55, .8), metal=.5), coal=dict(c=(.022, .022, .024), worn=0, dirt=.2, r=(.35, .8)), hazard=dict(c=(.56, .31, .015), worn=.8, dirt=.7, r=(.38, .62), stripe=9.), copper=dict(c=(.55, .25, .13), worn=0, dirt=.4, r=(.25, .45), metal=.95),
    bark=dict(c=(.115, .080, .058), worn=0, dirt=.9, r=(.85, .98)), wood=dict(c=(.42, .27, .14), worn=0, dirt=.45, r=(.6, .85)), leaf=dict(c=(.030, .072, .022), worn=0, dirt=.3, r=(.6, .85)))
made = {}
def stuff(name, period=None):
    """period: centimetres along X after which the stains come round again, for what is laid end to end"""
    key = name, period
    if key in made: return made[key]
    k = dict(worn=0, dirt=.5, r=(.4, .6), metal=0., spangle=0., stripe=0.); k.update(KIND[name]); m = made[key] = bpy.data.materials.new('S_' + name); m.use_nodes = True
    t = m.node_tree; new, l = t.nodes.new, t.links.new; t.nodes.clear()
    def do(op, *a, clamp=False):
        n = new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate(a): l(v, n.inputs[i]) if not isinstance(v, (int, float)) else setattr(n.inputs[i], 'default_value', v)
        return n.outputs[0]
    def step(v, a, b, lo=0., hi=1.): n = new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; l(v, n.inputs[0]); [setattr(n.inputs[i + 1], 'default_value', q) for i, q in enumerate((a, b, lo, hi))]; return n.outputs[0]
    def mix(f, a, b):
        n = new('ShaderNodeMix'); n.data_type = 'RGBA'; l(f, n.inputs[0]) if not isinstance(f, (int, float)) else setattr(n.inputs[0], 'default_value', f)
        for i, v in ((6, a), (7, b)): setattr(n.inputs[i], 'default_value', (*v, 1)) if isinstance(v, tuple) else l(v, n.inputs[i])
        return n.outputs[2]
    at = new('ShaderNodeTexCoord').outputs['Object']; s = new('ShaderNodeSeparateXYZ'); l(at, s.inputs[0]); x, y, z = s.outputs
    if period: P = period * .01; a = do('MULTIPLY', x, 2 * pi / P); x0, w0 = do('MULTIPLY', do('COSINE', a), P / 2 / pi), do('MULTIPLY', do('SINE', a), P / 2 / pi)
    else: x0, w0 = x, 0.
    def fog(size, detail=5, squash=(1, 1, 1), off=0., rough=.6): # clouds of about this many centimetres
        n = new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; f = 100 / size; c = new('ShaderNodeCombineXYZ')
        for i, (v, q) in enumerate(zip((x0, y, z), squash)): l(do('MULTIPLY', v, f * q), c.inputs[i])
        l(c.outputs[0], n.inputs['Vector']); l(do('MULTIPLY_ADD', w0, f * squash[0], off), n.inputs['W']) if period else setattr(n.inputs['W'], 'default_value', off); return n.outputs['Fac']
    bev = new('ShaderNodeBevel'); bev.samples = 4 if QUICK else 8; bev.inputs['Radius'].default_value = .0022; geo = new('ShaderNodeNewGeometry')
    wide = new('ShaderNodeBevel'); wide.samples = 4 if QUICK else 8; wide.inputs['Radius'].default_value = .0045
    def off_flat(b): d = new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; l(b.outputs[0], d.inputs[0]); l(geo.outputs['True Normal'], d.inputs[1]); return do('SUBTRACT', 1., d.outputs['Value'])
    ao = new('ShaderNodeAmbientOcclusion'); ao.samples = 6 if QUICK else 12; ao.inputs['Distance'].default_value = .06; near = do('SUBTRACT', 1., ao.outputs['AO'])
    far = new('ShaderNodeAmbientOcclusion'); far.samples = 6 if QUICK else 12; far.inputs['Distance'].default_value = .30
    n3 = new('ShaderNodeSeparateXYZ'); l(geo.outputs['True Normal'], n3.inputs[0]); up = step(n3.outputs[2], .55, .95); side = step(do('ABSOLUTE', n3.outputs[2]), .6, .2)
    fine, mid, big = fog(.45, 3), fog(3.2, 6), fog(24, 5, off=3.)
    convex = do('MULTIPLY', step(off_flat(wide), .004, .10), step(near, .55, .25))
    # paint, a little faded and uneven; or bare metal
    c0 = tuple(k['c']); base = mix(step(big, .32, .68), tuple(v * .84 for v in c0), tuple(min(1, v * 1.13) for v in c0)); base = mix(do('MULTIPLY', step(mid, .4, .75), .22), base, tuple(v * .6 + .02 for v in c0))
    if k['stripe']: base = mix(do('GREATER_THAN', do('FRACT', do('DIVIDE', do('ADD', do('ADD', x, y), z), k['stripe'] * .02)), .5), base, (.022, .022, .023))
    metal, rough = k['metal'], step(do('ADD', do('MULTIPLY', mid, .6), do('MULTIPLY', fine, .4)), .35, .65, *k['r']); high = do('MULTIPLY', fine, .10)
    if k['spangle']: # the frost flowers of hot zinc
        v = new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 1; v.voronoi_dimensions = '4D'; c = new('ShaderNodeCombineXYZ'); [l(do('MULTIPLY', q, 100 / 1.5), c.inputs[i]) for i, q in enumerate((x0, y, z))]; l(c.outputs[0], v.inputs['Vector']); period and l(do('MULTIPLY', w0, 100 / 1.5), v.inputs['W'])
        g = new('ShaderNodeSeparateColor'); l(v.outputs['Color'], g.inputs[0]); base = mix(do('MULTIPLY', g.outputs[0], .22), base, (.24, .25, .26)); rough = do('MULTIPLY_ADD', g.outputs[1], .12, rough)
    if k['worn']: # rubbed edges, small chips; grey primer round the bare steel, rust in the older ones
        w = k['worn']; edge = do('MULTIPLY', convex, step(do('ADD', do('MULTIPLY', fog(1.1, 5, off=7.), .6), do('MULTIPLY', fog(9, 4, off=9.), .4)), .60 - .22 * w, .66 - .22 * w)); spots = do('MULTIPLY', step(fog(1.6, 6, off=17.), .70 - .05 * w, .712 - .05 * w), step(fog(18, 4, off=21.), .48, .62)); bare = do('MAXIMUM', edge, spots, clamp=True)
        halo = do('MAXIMUM', do('MULTIPLY', convex, step(fog(3.5, 6, off=31.), .5, .72)), step(fog(1.6, 6, off=17.), .665 - .05 * w, .712 - .05 * w)); halo = do('MULTIPLY', halo, step(fog(18, 4, off=21.), .46, .60)); old = step(fog(7, 5, off=41.), .42, .60)
        base = mix(do('MULTIPLY', halo, .55), base, (.16, .085, .045)); base = mix(bare, base, mix(old, (.30, .29, .275), (.115, .050, .024)))
        shine = do('MULTIPLY', bare, do('SUBTRACT', 1., old)); metal = do('MULTIPLY_ADD', shine, .9, metal, clamp=True); rough = do('ADD', do('MULTIPLY', rough, do('SUBTRACT', 1., bare)), do('MULTIPLY', bare, do('MULTIPLY_ADD', old, .42, .36))); high = do('SUBTRACT', high, do('MULTIPLY', bare, .5))
    else:
        halo = do('MULTIPLY', step(fog(6, 6, off=11.), .56, .74), step(near, .05, .5)); base = mix(do('MULTIPLY', halo, .6 if k['metal'] else 0.), base, (.13, .065, .035)); metal = do('MULTIPLY', metal, do('SUBTRACT', 1., do('MULTIPLY', halo, .8)))
    # grease and soot where nothing wipes, runs of water on what stands, dust on what lies
    d = k['dirt']; corner = do('MULTIPLY', step(near, .18, .75), step(fog(4, 5, off=51.), .25, .62)); shade = step(far.outputs['AO'], .75, .25)
    runs = do('MULTIPLY', do('MULTIPLY', step(fog(2.2, 4, (1, 1, .06), 61.), .50, .72), step(fog(20, 4, off=71.), .42, .66)), side); soot = do('MULTIPLY', do('ADD', do('ADD', do('MULTIPLY', corner, .85), do('MULTIPLY', runs, .45)), do('MULTIPLY', shade, .30)), d, clamp=True)
    base = mix(soot, base, (.030, .026, .021)); dust = do('MULTIPLY', do('ADD', do('MULTIPLY', up, step(fog(5, 6, off=81.), .30, .75, .15, .85)), do('MULTIPLY', step(fog(13, 6, off=91.), .52, .78), .30)), d, clamp=True)
    base = mix(do('MULTIPLY', dust, .75), base, (.205, .175, .135)); cover = do('MAXIMUM', soot, dust); metal = do('MULTIPLY', metal, do('SUBTRACT', 1., do('MULTIPLY', cover, .9)), clamp=True); rough = do('ADD', do('MULTIPLY', rough, do('SUBTRACT', 1., cover)), do('MULTIPLY', cover, .84), clamp=True)
    bp = new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .0007; l(do('ADD', high, do('MULTIPLY', mid, .25)), bp.inputs['Height']); l(bev.outputs[0], bp.inputs['Normal'])
    b = new('ShaderNodeBsdfPrincipled'); l(base, b.inputs['Base Color']); l(rough, b.inputs['Roughness']); l(metal, b.inputs['Metallic']) if not isinstance(metal, float) else None; l(bp.outputs[0], b.inputs['Normal']); o = new('ShaderNodeOutputMaterial'); l(b.outputs[0], o.inputs[0]); e = new('ShaderNodeEmission'); e.name = 'E'
    orm = new('ShaderNodeCombineColor'); l(far.outputs['AO'], orm.inputs[0]); l(rough, orm.inputs[1]); l(metal, orm.inputs[2]) if not isinstance(metal, float) else setattr(orm.inputs[2], 'default_value', metal)
    m['go'] = 1; WIRE[m.name] = (base, orm.outputs[0], b.outputs[0], e, o); return m
WIRE = {}

# ---- shapes: centimetres; each returns its object. bend: cuts along X, for what the game bends
parts = []
def mesh(V, F, mat, flat=.6):
    me = bpy.data.meshes.new('p'); me.from_pydata([Vector(v) * .01 for v in V], [], F); me.materials.append(mat); b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces)
    for f in b.faces: f.smooth = True
    for e in b.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(4) < flat
    b.to_mesh(me); b.free(); o = bpy.data.objects.new('p', me); sc.collection.objects.link(o); parts.append(o); return o
def beam(prof, a, b, mat, cuts=1, flat=.6): # a profile [(y, z)] drawn along X from a to b
    n = len(prof); V = [(a + (b - a) * i / cuts, y, z) for i in range(cuts + 1) for y, z in prof]; F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(cuts) for j in range(n)]
    return mesh(V, F + [tuple(range(n)), tuple(range(cuts * n, cuts * n + n))], mat, flat)
def turn(o, rot=(0, 0, 0), at=(0, 0, 0)): o.data.transform(Matrix.Translation(Vector(at) * .01) @ Euler(rot).to_matrix().to_4x4()); return o
def box(at, size, mat, rot=(0, 0, 0)): w, d, h = (s / 2 for s in size); return turn(beam([(-d, -h), (d, -h), (d, h), (-d, h)], -w, w, mat), rot, at)
AX = dict(x=(0, 0, 0), y=(0, 0, pi / 2), z=(0, -pi / 2, 0))
def lathe(at, prof, mat, axis='x', n=16, flat=.6): # prof: (radius, how far along)
    V, F = [], []
    for r, h in prof: V += [(h, r * cos(2 * pi * (j + .5) / n), r * sin(2 * pi * (j + .5) / n)) for j in range(n)]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)] + [tuple(range(n)), tuple(range(len(V) - n, len(V)))]
    return turn(mesh(V, F, mat, flat), AX[axis], at)
def plate(outline, a, b, mat, axis='y'): # a flat outline [(x, z)] from y a to b
    o = beam(outline, a, b, mat); o.data.transform(Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))); o.data.flip_normals(); return o
def soft(o, w=.5, n=1): # its corners taken off
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.bevel(b, geom=[e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .8], offset=w * .01, segments=n, affect='EDGES', profile=.5, clamp_overlap=True)
    for f in b.faces: f.smooth = True
    for e in b.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(4) < .9
    b.to_mesh(o.data); b.free(); return o
def set_down(n0, at, yaw=0.): # what was made since n0, at the origin and looking along +X, put in its place
    m = Matrix.Translation(Vector(at) * .01) @ Matrix.Rotation(yaw, 4, 'Z'); [o.data.transform(m) for o in parts[n0:]]
def strut(a, b, prof, mat, up=(0, 0, 1)): # a profile [(side, up)] from a to b, whichever way that goes
    a, b = Vector(a), Vector(b); w = (b - a).normalized(); u = Vector(up); s = u.cross(w); s = s.normalized() if s.length > .05 else Vector((0, 1, 0)); u = w.cross(s); o = beam(prof, 0, (b - a).length, mat)
    m = Matrix((w, s, u)).transposed().to_4x4(); m.translation = a * .01; o.data.transform(m); return o
def sq(w, h=None): h = h or w; return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
def angle(w, t=.7): return [(0, 0), (w, 0), (w, t), (t, t), (t, w), (0, w)]
def channel(w, h, t=.8): return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, -h / 2 + t), (-w / 2 + t, -h / 2 + t), (-w / 2 + t, h / 2 - t), (w / 2, h / 2 - t), (w / 2, h / 2), (-w / 2, h / 2)]
def hbeam(w, h, t=.9): a, c = w / 2, h / 2; return [(-a, -c), (a, -c), (a, -c + t), (t / 2, -c + t), (t / 2, c - t), (a, c - t), (a, c), (-a, c), (-a, c - t), (-t / 2, c - t), (-t / 2, -c + t), (-a, -c + t)]
def bolt(at, axis, mat, r=1.1, s=1): return lathe(at, [(r * 1.6, 0), (r * 1.6, .25 * s), (r, .25 * s), (r, 1.1 * s)], mat, axis, 6, .4)
def tube(pts, r, mat, n=8): # a bent rod or cable
    p = [Vector(q) for q in pts]; V, F, u = [], [], None
    for i, q in enumerate(p):
        w = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized(); u = w.orthogonal().normalized() if u is None else (u - w * u.dot(w)).normalized(); v = w.cross(u); V += [q + (u * cos(2 * pi * j / n) + v * sin(2 * pi * j / n)) * r for j in range(n)]
    F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(p) - 1) for j in range(n)] + [tuple(range(n)), tuple(range(len(V) - n, len(V)))]; return mesh(V, F, mat, .9)
def arc(a, b, c, n=5): a, b, c = map(Vector, (a, b, c)); return [a * (1 - t) ** 2 + b * 2 * t * (1 - t) + c * t * t for t in [i / n for i in range(n + 1)]]

# ---- from parts to models
def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; len(objs) > 1 and bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = name; return o
def unwrap(objs, margin=.003): # all of them on one sheet
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: [o.data.uv_layers.remove(u) for u in list(o.data.uv_layers)]; o.data.uv_layers.new(name='UVMap'); o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.0, island_margin=margin, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin=margin, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
def copy(o, m): # a copy moved by a matrix, or mirrored
    c = o.copy(); c.data = o.data.copy(); c.data.transform(m); m.determinant() < 0 and c.data.flip_normals(); sc.collection.objects.link(c); return c
def bake(objs, name, size, out): # their stuffs onto one sheet; what else stands in the scene throws its shade
    if QUICK: size //= 4
    out = Path(out); out.mkdir(parents=True, exist_ok=True); used = {s.material for o in objs for s in o.material_slots}; ims = {}
    for kind in ('Color', 'ORM', 'Normal'):
        im = ims[kind] = bpy.data.images.new(f'{name}_{kind}', size, size)
        if kind != 'Color': im.colorspace_settings.name = 'Non-Color'
        for m in used:
            t = m.node_tree; base, orm, b, e, o = WIRE[m.name]; n = t.nodes.get('BAKE') or t.nodes.new('ShaderNodeTexImage'); n.name = 'BAKE'; n.image = im; t.nodes.active = n
            if kind == 'Normal': t.links.new(b, o.inputs[0])
            else: t.links.new(base if kind == 'Color' else orm, e.inputs[0]); t.links.new(e.outputs[0], o.inputs[0])
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; sc.cycles.samples = 1 if QUICK else 2
        for i, o in enumerate(objs): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='NORMAL' if kind == 'Normal' else 'EMIT', margin=8, use_clear=i == 0)
        im.filepath_raw = str(out / f'{name}_{kind}.jpg'); im.file_format = 'JPEG'; sc.render.image_settings.quality = 93; im.save(quality=93)
    return sheet(name, out)
def sheet(name, out): # the surface a model wears when it is done
    m = bpy.data.materials.new('GX_' + name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; l = t.links.new
    def tex(kind): n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(Path(out) / f'{name}_{kind}.jpg')); n.image.colorspace_settings.name = 'sRGB' if kind == 'Color' else 'Non-Color'; return n.outputs[0]
    l(tex('Color'), b.inputs['Base Color']); s = t.nodes.new('ShaderNodeSeparateColor'); l(tex('ORM'), s.inputs[0]); l(s.outputs[1], b.inputs['Roughness']); l(s.outputs[2], b.inputs['Metallic']); n = t.nodes.new('ShaderNodeNormalMap'); l(tex('Normal'), n.inputs['Color']); l(n.outputs[0], b.inputs['Normal']); return m
def wear(o, m): o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons)); return o
def light(name, color, strength): # what glows by itself
    if name in made: return made[name]
    m = made[name] = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = strength; return m
def buried(o): # faces that lie inside another body are never seen: away with them, and with their place in the picture
    from mathutils.bvhtree import BVHTree
    b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table(); t = BVHTree.FromBMesh(b); rng = random.Random(3); ways = [Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized() for _ in range(9)]; gone = []
    def inside(p, n):
        for w in ways:
            w = w if w.dot(n) > 0 else -w; at, m, _, _ = t.ray_cast(p + n * 2e-4, w)
            if at is None or m.dot(w) < 0: return False
        return True
    for f in b.faces:
        c = f.calc_center_median()
        if all(inside(p, f.normal) for p in [c] + [c + (v.co - c) * k for v in f.verts for k in (.93, .5, .75)]): gone.append(f)
    n = len(gone); bmesh.ops.delete(b, geom=gone, context='FACES'); b.to_mesh(o.data); b.free(); return n
def one(name, out, size=2048): # all parts since the last model, as one with one skin; what glows keeps its own
    rng = random.Random(7)
    for p in parts: # two faces in one plane bake each other black: every part grows by its own hair's breadth, at most half a millimetre
        lo, hi = (Vector([f(v.co[i] for v in p.data.vertices) for i in range(3)]) for f in (min, max)); c = (lo + hi) / 2; g = rng.uniform(.00005, .0005); k = [1 + 2 * g / max(h - l, .01) for l, h in zip(lo, hi)]; p.data.transform(Matrix.Translation(c) @ Matrix.Diagonal((*k, 1)) @ Matrix.Translation(-c))
    glow = [p for p in parts if p.data.materials[0].name.startswith('GX_')]; dull = [p for p in parts if p not in glow]; parts.clear(); o = join(dull, 'GX_' + name); n = buried(o); unwrap([o], .0018); m = bake([o], name, size, out)
    for g in glow: g.data.uv_layers.new(name='UVMap')
    wear(o, m); o = join([o] + glow, 'GX_' + name); print(f'{name}: {n} faces were buried'); tell(o); o.hide_render = True; o.hide_set(True); return o
def tell(o):
    b = [Vector(c) * 100 for c in o.bound_box]; lo, hi = ([f(p[i] for p in b) for i in range(3)] for f in (min, max)); o.data.calc_loop_triangles(); print(f'WW {o.name[3:]}: {len(o.data.loop_triangles)} triangles, {" x ".join(f"{hi[i] - lo[i]:.0f}" for i in range(3))} cm, z {lo[2]:.1f} to {hi[2]:.1f}, {len(o.material_slots)} surfaces', flush=True)
def send(objs, path):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_image_format='JPEG', export_jpeg_quality=93)
