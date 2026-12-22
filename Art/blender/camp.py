"""Night camp models: blender -b -P Art/blender/camp.py   (or python3 with the bpy module)
Campfire, bed, lamp post, hand lantern, flame and oil seep. Procedural wood, stone, iron and cloth are baked into one
texture set per model. Writes Art/genesis/camp/CampKit.glb, the interface icons beside it, then Tools/camp_import.py."""
import bpy, math, random
from math import pi, cos, sin
from pathlib import Path
from mathutils import Vector, noise

out = Path(__file__).resolve().parents[1] / 'genesis/camp'
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.samples = 8
sc.cycles.use_denoising = False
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

M = dict(
    bark=material('bark', (.045, .028, .018), (.21, .135, .085), (30, 30, 5), bump=.9),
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

def lantern(z, s=1.):
    """A storm lantern standing at height z: tank, wire cage, glass with a flame in it, hood and carrying loop."""
    tube((0, 0, z + 2.6 * s), 6.6 * s, 5.2 * s, 'iron', top=6. * s); ring((0, 0, z + .5 * s), 6.5 * s, .45 * s, 'iron'); ring((0, 0, z + 5.2 * s), 6.1 * s, .4 * s, 'iron')
    tube((0, 0, z + 6.3 * s), 3.2 * s, 2.2 * s, 'iron')
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14)
    g = bpy.context.object; g.scale = Vector((4.3, 4.3, 5.6)) * s * .01; g.location = (0, 0, (z + 12.6 * s) * .01); keep(g, glow)
    for i in range(4):
        a = i * pi / 2 + pi / 4
        log((5.6 * s * cos(a), 5.6 * s * sin(a), z + 5 * s), (5.2 * s * cos(a), 5.2 * s * sin(a), z + 19.5 * s), .34 * s, 'iron', 'iron', bent=0, taper=1, sides=8)
    ring((0, 0, z + 12.5 * s), 5.5 * s, .25 * s, 'iron')
    tube((0, 0, z + 20.4 * s), 6.6 * s, 2.6 * s, 'iron', top=3.4 * s); tube((0, 0, z + 23. * s), 3. * s, 2.8 * s, 'iron', top=2.4 * s); ring((0, 0, z + 24.4 * s), 2.8 * s, .4 * s, 'iron')
    ring((0, 0, z + 27.5 * s), 3.6 * s, .32 * s, 'iron', rot=(pi / 2, 0, 0))

done = []
def finish(name, size=1024):
    """Join, unwrap, bake the procedural surfaces into one colour, normal and roughness texture."""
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
        new = [s.material if s.material in (glow, fire) else skin(s.material.name.startswith('iron')) for s in o.material_slots]
        order = list(dict.fromkeys(new)) # one slot per skin: every slot is a draw call in the game
        faces = [order.index(new[p.material_index]) for p in o.data.polygons]
        o.data.materials.clear()
        for m in order: o.data.materials.append(m)
        o.data.polygons.foreach_set('material_index', faces)
    o.hide_render = True
    done.append(o)

# ---- campfire: a ring of stones, a bed of ash, burnt logs leaning together
for i in range(11):
    a = i * 2 * pi / 11 + random.uniform(-.08, .08)
    stone((41 * cos(a), 41 * sin(a), 6), random.uniform(10.5, 13.5), .8)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4); o = bpy.context.object; rough(o, .2, 3.); o.scale = (.35, .35, .07); keep(o, 'ash')
for i in range(6):
    a = i * 2 * pi / 6 + .3
    log((29 * cos(a), 29 * sin(a), 3), (4 * cos(a + 1.9), 4 * sin(a + 1.9), 37 + 5 * sin(i * 2.1)), 3.9, 'char' if i % 2 else 'bark', 'char' if i % 2 else 'cut')
for i in range(3): log((-20 + 7 * i, -22, 5), (14 + 4 * i, 21, 6), 3.1, 'char', 'char')
for i in range(12):
    a, d = random.uniform(0, 6.28), random.uniform(8, 27)
    stone((d * cos(a), d * sin(a), 6.5), random.uniform(1.4, 3.), .8, 'char')
finish('Campfire')

# ---- bed: peeled poles lashed at the corners, slats, a mattress of dry leaves, a blanket and a rolled pillow
for x in (-98, 98):
    for y in (-46, 46): log((x, y, 0), (x, y, 47 if x > 0 else 74), 5, 'bark', 'cut', bent=.01)
for y in (-46, 46): log((-106, y, 29), (106, y, 29), 4.4, 'bark', 'cut', bent=.012)
for x in (-98, 98): log((x + 5, -56, 34), (x + 5, 56, 34), 4, 'bark', 'cut', bent=.012)
log((-99, -53, 63), (-99, 53, 63), 3.6, 'bark', 'cut', bent=.012)
for x in range(-85, 95, 17): box((x, 0, 34), (12, 90, 2.4), 'plank', .5, (0, 0, random.uniform(-.03, .03)))
for x in (-98, 98):
    for y in (-46, 46):
        for k in range(3): ring((x, y, 27 + 2.1 * k), 6.2, 1.1, 'rope', (random.uniform(-.12, .12), random.uniform(-.12, .12), 0))
box((0, 0, 41), (186, 84, 13), 'straw', 5, cuts=3, wobble=4)
box((24, 0, 49), (136, 93, 7), 'cloth', 2.8, cuts=3, wobble=4)
box((-46, 0, 52), (18, 93, 5.5), 'linen', 1.9, cuts=3, wobble=4)
for y in (-47.5, 47.5): box((24, y, 40), (134, 3, 17), 'cloth', 1.3, cuts=3, wobble=4)
bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24); o = bpy.context.object
for v in o.data.vertices: v.co = Vector([math.copysign(abs(c) ** .62, c) for c in v.co])
rough(o, .1, 2.6); o.scale = (.17, .33, .085); o.location = (-.76, 0, .545); keep(o, 'linen')
finish('Bed')

# ---- lamp post: a pole in a collar of stones, an arm with a brace, a lantern hanging from it
log((0, 0, -20), (0, 0, 252), 6.4, 'bark', 'cut', bent=.006, taper=.8)
for i in range(6): stone((12 * cos(i * 1.05), 12 * sin(i * 1.05), 3), random.uniform(6, 8), .75)
log((-9, 0, 234), (52, 0, 234), 3.6, 'bark', 'cut', bent=.01)
log((3, 0, 196), (31, 0, 231), 2.6, 'bark', 'cut', bent=.01)
for k in range(4): ring((0, 0, 230 + 2.2 * k), 6.9, 1.1, 'rope', (.1 * (-1) ** k, 0, 0))
ring((0, 0, 120), 6.6, 1., 'iron'); box((7.5, 0, 131), (5, 9, 15), 'iron', .8)
start = len(parts); lantern(195, 1.15)
for o in parts[start:]: o.location.x += .44; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.transform_apply(location=True)
finish('Lamp')

lantern(0)
finish('Lantern', 512)

# ---- flame: tongues round a tall middle one; coloured and moved by the game's own material (M_Flame)
for i in range(7):
    h, r = (46, 9) if i == 0 else (random.uniform(20, 34), random.uniform(5, 7.5))
    a, d = i * 1.05, 0 if i == 0 else 7.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=16); o = bpy.context.object
    twist = random.uniform(0, 6.28)
    for v in o.data.vertices:
        t = (v.co.z + 1) / 2; w = (1 - t) ** .8 * 1.25 if t > .3 else (t / .3) ** .5 * .94
        l = math.hypot(v.co.x, v.co.y) or 1
        v.co = Vector((v.co.x / l * w * r + sin(t * 5 + twist) * t * r * .55 + d * cos(a) * (1 - t * .55), v.co.y / l * w * r + cos(t * 4 + twist) * t * r * .55 + d * sin(a) * (1 - t * .55), t * h)) * .01
    keep(o, fire)
finish('Flame', 0)

# ---- oil seep: a low black pool with a ragged shore of stones
bpy.ops.mesh.primitive_circle_add(vertices=96, radius=1, fill_type='TRIFAN'); o = bpy.context.object
s = o.modifiers.new('s', 'SUBSURF'); s.subdivision_type = 'SIMPLE'; s.levels = 2; bpy.ops.object.modifier_apply(modifier='s')
for v in o.data.vertices:
    d = v.co.length; a = math.atan2(v.co.y, v.co.x)
    v.co *= 1 + .32 * noise.noise(Vector((cos(a) * 1.4, sin(a) * 1.4, 3)))
    v.co.z = .06 * (1 - d ** 6) + .004 * noise.noise(v.co * 5) - .03 * d ** 6
o.scale = (1.5, 1.5, 1); keep(o, 'oil')
for i in range(26):
    a = random.uniform(0, 6.28); d = 150 * (1 + .32 * noise.noise(Vector((cos(a) * 1.4, sin(a) * 1.4, 3)))) + random.uniform(-10, 14)
    stone((d * cos(a), d * sin(a), 1), random.uniform(4, 14), .55)
finish('Seep')

# ---- icons and a look at each model
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = 256
sc.cycles.samples = 48
sc.view_settings.view_transform = 'Standard'
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (.75, .85, 1, 1); world.node_tree.nodes['Background'].inputs[1].default_value = .7
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4.5; sun.data.angle = .15; sun.rotation_euler = (.75, .15, .6); sc.collection.objects.link(sun)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
for o in done:
    if o.name in ('GX_Flame', 'GX_Seep'): continue
    o.hide_render = False
    pts = [Vector(c) for c in o.bound_box]; mid = sum(pts, Vector()) / 8; size = max((p - mid).length for p in pts)
    way = Vector((.75, -1, .62)).normalized()
    if o.name == 'GX_Lamp': mid = Vector((.24, 0, 2.12))   # the lantern and its arm: a whole post is a hair at this size
    cam.location = mid + way * size * (1.6 if o.name == 'GX_Lamp' else 3.7); cam.rotation_euler = way.to_track_quat('Z', 'Y').to_euler()
    flame = next(f for f in done if f.name == 'GX_Flame')
    if o.name == 'GX_Campfire': flame.hide_render = False; flame.location.z = .08
    sc.render.filepath = str(out / f'Icon_{o.name[3:]}.png'); bpy.ops.render.render(write_still=True)
    flame.hide_render = o.hide_render = True; flame.location.z = 0

for o in bpy.data.objects: o.hide_render = False
bpy.ops.object.select_all(action='DESELECT')
for o in done: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out / 'CampKit.glb'), export_format='GLB', use_selection=True, export_apply=True, export_yup=True)
