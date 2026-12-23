"""Shapes, surfaces and baking shared by the model scripts here (camp.py, factory.py). Centimetres, X forward."""
import bpy, math, os, random
from math import pi, cos, sin
from pathlib import Path
from mathutils import Vector, noise

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 8
sc.cycles.use_denoising = False
QUICK = bool(os.environ.get('WW_QUICK'))   # a look at the shapes only: a quarter of the texture size, no waiting
try:   # the graphics card where there is one
    cards = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP'):
        cards.compute_device_type = kind; cards.get_devices()
        if any(d.type == kind for d in cards.devices):
            for d in cards.devices: d.use = d.type == kind
            sc.cycles.device = 'GPU'; print('baking on', kind); break
except (KeyError, TypeError): pass
random.seed(5)
noise.seed_set(5)

# ---- materials: noise in object space, so nothing depends on the UVs that are made later
def material(name, low, high, scale=(8, 8, 8), detail=8, rough=(.7, .95), bump=.35, metal=0., contrast=(.3, .7)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes['Principled BSDF']
    at = t.nodes.new('ShaderNodeTexCoord')
    mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
    n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = .65; n.inputs['Scale'].default_value = 1
    fine = t.nodes.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 90; fine.inputs['Detail'].default_value = 4
    ramp = t.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = contrast
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*low, 1), (*high, 1)
    r = t.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value, r.inputs['To Max'].default_value = rough
    add = t.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; add.inputs[1].default_value = .25
    bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .01
    l = t.links.new
    l(at.outputs['Object'], mp.inputs['Vector']); l(mp.outputs['Vector'], n.inputs['Vector']); l(at.outputs['Object'], fine.inputs['Vector'])
    l(n.outputs['Fac'], ramp.inputs['Fac']); l(ramp.outputs['Color'], b.inputs['Base Color'])
    l(n.outputs['Fac'], r.inputs['Value']); l(r.outputs['Result'], b.inputs['Roughness'])
    l(fine.outputs['Fac'], add.inputs[0]); l(n.outputs['Fac'], add.inputs[2]); l(add.outputs['Value'], bp.inputs['Height']); l(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = metal
    return m

def bark_of(name):
    """The bark of a fir: long plates with dark cracks between them, that follow the wood wherever it points (the grain
    attribute: metres across, across and along the piece, written by log and keep)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; b = t.nodes['Principled BSDF']; new, l = t.nodes.new, t.links.new
    at = new('ShaderNodeAttribute'); at.attribute_name = 'grain'
    def noise1(scale, detail=6):
        mp = new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale; l(at.outputs['Vector'], mp.inputs['Vector'])
        n = new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = .65; l(mp.outputs['Vector'], n.inputs['Vector']); return n
    def do(op, a, c, clamp=True):
        n = new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, c)): l(v, n.inputs[i]) if not isinstance(v, (int, float)) else setattr(n.inputs[i], 'default_value', v)
        return n.outputs['Value']
    def cracks(scale, wide, bend):
        mp = new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale; l(at.outputs['Vector'], mp.inputs['Vector'])
        warp = new('ShaderNodeVectorMath'); warp.operation = 'MULTIPLY_ADD'; warp.inputs[1].default_value = (bend,) * 3; l(noise1((26, 26, 14), 4).outputs['Color'], warp.inputs[0]); l(mp.outputs['Vector'], warp.inputs[2])
        v = new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = 1; l(warp.outputs['Vector'], v.inputs['Vector'])
        k = new('ShaderNodeMapRange'); k.interpolation_type = 'SMOOTHSTEP'; k.inputs['From Max'].default_value = wide; l(v.outputs['Distance'], k.inputs['Value']); return k.outputs['Result']
    plates = do('MULTIPLY', cracks((30, 30, 8), .22, 1.1), do('ADD', do('MULTIPLY', cracks((75, 75, 26), .2, 1.4), .45), .55))
    flakes = noise1((160, 160, 45), 5).outputs['Fac']
    high = do('MULTIPLY', plates, do('ADD', do('MULTIPLY', flakes, .7), .45))
    ramp = new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position, e[0].color = .04, (.012, .008, .006, 1); e[1].position, e[1].color = .86, (.27, .20, .15, 1)
    mid = e.new(.42); mid.color = (.105, .062, .040, 1)
    l(high, ramp.inputs['Fac'])
    grey = new('ShaderNodeMix'); grey.data_type = 'RGBA'; grey.inputs[7].default_value = (.17, .18, .14, 1); l(ramp.outputs['Color'], grey.inputs[6])   # thin lichen here and there
    k = new('ShaderNodeMapRange'); k.inputs['From Min'].default_value, k.inputs['From Max'].default_value, k.inputs['To Max'].default_value = .52, .75, .55; l(noise1((9, 9, 5), 8).outputs['Fac'], k.inputs['Value'])
    l(do('MULTIPLY', k.outputs['Result'], plates), grey.inputs['Factor']); l(grey.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .92
    bp = new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.; bp.inputs['Distance'].default_value = .012; l(high, bp.inputs['Height']); l(bp.outputs['Normal'], b.inputs['Normal'])
    return m
def grain(o, off=0.):
    a = o.data.attributes.new('grain', 'FLOAT_VECTOR', 'POINT')
    for v, d in zip(o.data.vertices, a.data): d.vector = v.co + Vector((0, 0, off))
M = dict(
    bark=bark_of('bark'),
    cut=material('cut', (.36, .22, .11), (.62, .44, .25), (40, 40, 40), bump=.15),
    plank=material('plank', (.16, .09, .045), (.36, .23, .125), (4, 45, 45), bump=.4),
    char=material('char', (.006, .005, .005), (.06, .052, .048), (22, 22, 22), bump=1., contrast=(.45, .8)),
    ash=material('ash', (.055, .05, .047), (.36, .34, .32), (14, 14, 14), bump=.6),
    stone=material('stone', (.10, .095, .088), (.36, .34, .31), (9, 9, 9), bump=.7),
    iron=material('iron', (.022, .021, .021), (.13, .062, .03), (16, 16, 16), rough=(.38, .8), bump=.25, metal=.75, contrast=(.52, .82)),
    cloth=material('cloth', (.16, .035, .022), (.33, .085, .05), (60, 60, 60), rough=(.9, 1.), bump=.5),
    linen=material('linen', (.36, .31, .23), (.60, .54, .43), (70, 70, 70), rough=(.9, 1.), bump=.5),
    straw=material('straw', (.12, .115, .035), (.40, .33, .12), (12, 60, 60), rough=(.85, 1.), bump=.9),
    oil=material('oil', (.0022, .002, .0018), (.012, .009, .006), (6, 6, 6), rough=(.03, .09), bump=.04),
    rope=material('rope', (.22, .15, .075), (.46, .34, .19), (50, 50, 90), rough=(.9, 1.), bump=.7),
)
def rings(m):
    """The year rings of a sawn end, round the heart of its log."""
    t = m.node_tree; b = t.nodes['Principled BSDF']; new, l = t.nodes.new, t.links.new
    at = new('ShaderNodeAttribute'); at.attribute_name = 'grain'
    w = new('ShaderNodeTexWave'); w.wave_type = 'RINGS'; w.rings_direction = 'Z'; w.wave_profile = 'SAW'; w.inputs['Scale'].default_value = 34; w.inputs['Distortion'].default_value = 1.6; w.inputs['Detail Scale'].default_value = .6; l(at.outputs['Vector'], w.inputs['Vector'])
    k = new('ShaderNodeMix'); k.data_type = 'RGBA'; k.blend_type = 'MULTIPLY'; k.inputs['Factor'].default_value = 1.
    c = new('ShaderNodeValToRGB'); c.color_ramp.elements[0].color, c.color_ramp.elements[1].color = (1, 1, 1, 1), (.50, .36, .25, 1); c.color_ramp.elements[0].position = .45; l(w.outputs['Fac'], c.inputs['Fac'])
    old = b.inputs['Base Color'].links[0].from_socket; l(old, k.inputs[6]); l(c.outputs['Color'], k.inputs[7]); l(k.outputs[2], b.inputs['Base Color'])
rings(M['cut'])
def plain(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = strength
    return m
glow = plain('GX_LampGlow', (1., .56, .2), 6.)
fire = plain('GX_Fire', (1., .32, .06), 4.)

# ---- shapes, in centimetres
parts = []
def keep(o, mat, smooth=True):
    o.data.materials.clear(); o.data.materials.append(M[mat] if isinstance(mat, str) else mat)
    for p in o.data.polygons: p.use_smooth = smooth
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    parts.append(o)
    return o
def rough(o, amount, size):
    """Push every point in or out by noise, so no two stones and no two logs are the same."""
    off = Vector((random.uniform(-99, 99), random.uniform(-99, 99), 0))
    for v in o.data.vertices:
        v.co += v.co.normalized() * noise.noise(v.co * size + off) * amount
def stone(at, size, flat=.75, mat='stone'):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4 if size > 9 else 3 if size > 4 else 2, radius=1)
    o = bpy.context.object
    rough(o, .55, 1.1); rough(o, .12, 4.)
    o.scale = Vector((size, size * random.uniform(.75, 1.1), size * flat)) * .01
    o.rotation_euler = (random.uniform(-.25, .25), random.uniform(-.25, .25), random.uniform(0, 6.28))
    o.location = Vector(at) * .01
    return keep(o, mat)
def log(a, b, r, mat='bark', end='cut', bent=.03, taper=.9, sides=18):
    """A length of wood from a to b: knobbly, a little bent, with sawn ends."""
    a, b = Vector(a) * .01, Vector(b) * .01
    way = b - a; n = way.length; r *= .01
    bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=1, depth=1, end_fill_type='NGON')
    o = bpy.context.object
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='EDGE'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for e in o.data.edges:
        if abs(o.data.vertices[e.vertices[0]].co.z - o.data.vertices[e.vertices[1]].co.z) > .5: e.select = True
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide_edgering(number_cuts=14); bpy.ops.object.mode_set(mode='OBJECT')
    off = random.uniform(-50, 50); lean = random.uniform(0, 6.28)
    for v in o.data.vertices:
        t = v.co.z + .5
        k = r * (1 + (taper - 1) * t) * (1 + .16 * noise.noise(Vector((v.co.x * 1.6, v.co.y * 1.6, t * n / r * .35 + off))))
        s = sin(t * pi) * bent * n
        v.co = Vector((v.co.x * k + cos(lean) * s, v.co.y * k + sin(lean) * s, t * n))
    grain(o, off)
    o.data.materials.append(M[mat]); o.data.materials.append(M[end])
    for p in o.data.polygons:
        cap = len(p.vertices) > 4
        p.material_index = int(cap); p.use_smooth = not cap
    o.rotation_euler = way.to_track_quat('Z', 'Y').to_euler(); o.location = a
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    parts.append(o)
def box(at, dims, mat, bevel=.6, rot=(0, 0, 0), cuts=0, wobble=0.):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.scale = Vector(dims) * .01; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel * .01; b.segments = 3; bpy.ops.object.modifier_apply(modifier='b')
    if cuts:
        s = o.modifiers.new('s', 'SUBSURF'); s.subdivision_type = 'SIMPLE'; s.levels = cuts; bpy.ops.object.modifier_apply(modifier='s')
        off = Vector((random.uniform(-9, 9),) * 3)
        for v in o.data.vertices: v.co += Vector((0, 0, 1)) * noise.noise(v.co * 9 + off) * wobble * .01 + v.normal * noise.noise(v.co * 22 + off) * wobble * .004
    o.rotation_euler = rot; o.location = Vector(at) * .01
    return keep(o, mat)
def tube(at, r, h, mat, n=32, top=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r * .01, radius2=(r if top is None else top) * .01, depth=h * .01)
    o = bpy.context.object; o.rotation_euler = rot; o.location = Vector(at) * .01
    keep(o, mat)
    o.data.set_sharp_from_angle(angle=.6)
    return o
def ring(at, r, w, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=r * .01, minor_radius=w * .01, major_segments=36, minor_segments=8)
    o = bpy.context.object; o.rotation_euler = rot; o.location = Vector(at) * .01
    return keep(o, mat)

done = []
def finish(name, size=1024):
    """Join, unwrap, bake the procedural surfaces into one colour, normal and roughness texture."""
    if size and QUICK: size //= 4; sc.cycles.samples = 1
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    o = bpy.context.object; o.name = o.data.name = 'GX_' + name
    parts.clear()
    print(name, len(o.data.polygons), 'faces')
    if size:
        for uv in list(o.data.uv_layers): o.data.uv_layers.remove(uv)
        o.data.uv_layers.new(name='UVMap')
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004); bpy.ops.object.mode_set(mode='OBJECT')
        images = {}
        for kind, how in (('Color', 'DIFFUSE'), ('Normal', 'NORMAL'), ('Rough', 'ROUGHNESS')):
            im = images[kind] = bpy.data.images.new(f'T_{name}_{kind}', size, size)
            if kind != 'Color': im.colorspace_settings.name = 'Non-Color'
            metal = []
            for slot in o.material_slots:
                t = slot.material.node_tree
                node = t.nodes.new('ShaderNodeTexImage'); node.image = im; node.name = 'BAKE'; t.nodes.active = node
                m = t.nodes['Principled BSDF'].inputs['Metallic']; metal.append((m, m.default_value))
                if kind == 'Color': m.default_value = 0   # metal has no diffuse colour to bake
            bpy.ops.object.bake(type=how, pass_filter={'COLOR'} if how == 'DIFFUSE' else set(), margin=6)
            for m, v in metal: m.default_value = v
            for slot in o.material_slots:
                t = slot.material.node_tree
                for node in [n for n in t.nodes if n.name.startswith('BAKE')]: t.nodes.remove(node)
            im.pack()
        # one baked skin for metal and one for the rest, and whatever glows as it is
        skins = {}
        def skin(metal):
            if metal in skins: return skins[metal]
            m = bpy.data.materials.new(f'GX_{name}_{"Metal" if metal else "Skin"}'); m.use_nodes = True
            t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = .75 if metal else 0
            for kind, im in images.items():
                n = t.nodes.new('ShaderNodeTexImage'); n.image = im
                if kind == 'Normal':
                    nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(n.outputs['Color'], nm.inputs['Color']); t.links.new(nm.outputs['Normal'], b.inputs['Normal'])
                else: t.links.new(n.outputs['Color'], b.inputs['Base Color' if kind == 'Color' else 'Roughness'])
            skins[metal] = m
            return m
        new = [s.material if s.material in (glow, fire) or s.material.name.startswith('GX_') else skin(s.material.name.startswith(('iron', 'steel', 'copper', 'brass'))) for s in o.material_slots]
        order = list(dict.fromkeys(new)) # one slot per skin: every slot is a draw call in the game
        faces = [order.index(new[p.material_index]) for p in o.data.polygons]
        o.data.materials.clear()
        for m in order: o.data.materials.append(m)
        o.data.polygons.foreach_set('material_index', faces)
    o.hide_render = True
    done.append(o)


def icons(out, skip=(), aim={}, size=256):
    """A picture of each model for the interface, on nothing. aim: name -> (middle in metres, how close)."""
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.cycles.samples = 12 if QUICK else 48
    sc.view_settings.view_transform = 'Standard'
    world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.75, .85, 1, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .7
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4.5; sun.data.angle = .15; sun.rotation_euler = (.75, .15, .6); sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
    for o in done:
        name = o.name[3:]
        if name in skip: continue
        with_it = [f for f in done if f.name[3:] in SHOWN.get(name, {})]
        o.hide_render = False
        for f in with_it: f.hide_render = False; f.location = Vector(SHOWN[name][f.name[3:]]) * .01
        pts = [Vector(c) + f.location for f in [o] + with_it for c in f.bound_box]
        lo, hi = (Vector([fn(p[i] for p in pts) for i in range(3)]) for fn in (min, max))
        mid, far = (lo + hi) / 2, 3.7 * (hi - lo).length / 2
        if name in aim: mid, far = Vector(aim[name][0]), far * aim[name][1]
        way = Vector((.75, -1, .62)).normalized()
        cam.location = mid + way * far; cam.rotation_euler = way.to_track_quat('Z', 'Y').to_euler()
        sc.render.filepath = str(out / f'Icon_{name}.png'); bpy.ops.render.render(write_still=True)
        for f in [o] + with_it: f.hide_render = True; f.location = (0, 0, 0)
SHOWN = {}   # name -> {another model: where it stands in the picture}

def export(path):
    for o in bpy.data.objects: o.hide_render = False
    bpy.ops.object.select_all(action='DESELECT')
    for o in done: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_apply=True, export_yup=True)
