"""The feet of the firs: roots that leave the trunk as low ridges, wind out over the ground and go under, deep enough to hold on a slope. Three kinds, each made
for a trunk 30 cm in radius that stands on z = 0; the game scales one to every tree (AWWResourceNode::Root). Kinds 3 to 5 are for the
old giants, a metre and more in radius, whose scanned foot swells by itself: scaled up to them, the skirt of the first three stood nearly
two metres high like a sawn stump and hid the axe's cuts. Theirs is low, everything outside the trunk ends below half a radius. They wear the
tree's own bark: the picture has one clean panel of it (Tools/fir_bark.py), and the mapping stays inside that.
  blender -b -P Art/blender/roots.py            writes Art/genesis/roots/Roots.glb
  ... -- look.png                               and a picture of the first three
Then Tools/roots_import.py."""
import bpy, math, random, sys
from pathlib import Path
from mathutils import Vector, noise
R, SIDES, RINGS = 30., 12, 20
LEFT, RIGHT, TOP, BOTTOM = .07, .285, .625, .965   # the part of the bark's picture both kinds of trunk have
TALL = 87.                                          # cm of bark from its top to its bottom, so 1 of its height
out = Path(__file__).resolve().parents[1] / 'genesis/roots'
bpy.ops.wm.read_factory_settings(use_empty=True)
bark = bpy.data.materials.new('Bark'); bark.use_nodes = True
bark.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.13, .085, .055, 1)

def root(rnd, verts, faces, uvs, a, length, thick, start=None, sub=False, old=False):
    """One root as a tube of rings. Near the trunk it is a ridge, higher than wide; further out it is round and sinks."""
    first, bend, sway, seed = len(verts), rnd.uniform(-.5, .5) * (1.5 if old else 1), rnd.uniform(.05, .16), rnd.uniform(0, 99)
    rings, sides, tile = (38, 18, TALL * .62) if old else (RINGS, SIDES, TALL)   # seen three times as large
    path = []
    for i in range(rings + 1):
        t = i / rings
        near = R * (.25 if old else .55)   # a giant leans off the middle of its foot: its roots begin deeper inside, where no open end shows
        r = (near + (length - near) * t) if not start else length * t
        turn = a + bend * t ** 1.6 + sway * math.sin(t * 5 + seed)
        hill = noise.noise((seed, t * 3.2, 0)) * R * .10 * min(1, t * 4) * (1 - t)
        high = thick * (1.3 * math.exp(-t * 7) + .22 * (1 - t) + .3 * noise.noise((seed, t * 5, 7)) * min(1, t * 5) - .75 * t ** 2.4) - R * (.5 if old else .85) * max(0, (t - .5) / .5) ** 1.7   # its end goes well under: on a slope the ground falls away from it. Its middle over the ground: it dips under and comes up again
        at = Vector((math.cos(turn) * r, math.sin(turn) * r, high + hill))
        if start: at = start[0] + Vector((math.cos(turn) * r, math.sin(turn) * r, 0)); at.z = start[0].z * (1 - t) ** .8 - thick * 1.6 * t ** 1.5 - R * .6 * t ** 2.2 + hill
        if old: at.z -= thick * (.18 * min(1, t * 5) + .6 * max(0, noise.noise((seed + 40, t * 6, 3)) * 2) * min(1, t * 3) * (1 - t))   # half in the soil, and under it for a stretch
        path.append((at, t))
    along, kept = 0., []
    for i, (at, t) in enumerate(path):
        ahead = (path[min(i + 1, rings)][0] - path[max(i - 1, 0)][0]).normalized()
        side = ahead.cross(Vector((0, 0, 1))).normalized(); up = side.cross(ahead)
        wide = thick * ((1 - t) ** 1.25 * .88 + .12)
        tall = wide * (1 + (0 if sub else .9 * math.exp(-t * 8)))
        if i: along += (at - path[i - 1][0]).length
        keel = 1 + (.62 if not sub else .4) * R * (1 - .55 * t) / tall   # its underside reaches down into the soil, so that no light shows under it on uneven ground
        for j in range(sides + 1):
            q = 2 * math.pi * j / sides
            rough = 1 + .34 * noise.noise((seed + at.x * .08, at.y * .08 + math.cos(q) * .9, at.z * .08 + math.sin(q) * .9)) + .2 * noise.noise((seed + along * .16, math.cos(q) * 2.4, math.sin(q) * 2.4)) + (.22 * noise.noise((seed + along * .05, math.cos(q) * 4, math.sin(q) * 4)) if old else 0)
            verts.append(at + side * math.cos(q) * wide * rough + up * math.sin(q) * tall * rough * (keel if math.sin(q) < 0 else 1))
            v = abs((along / tile + seed + 1) % 2 - 1)
            part = min(1., 2 * math.pi * wide / (70 * tile / TALL))
            uvs.append((LEFT + (RIGHT - LEFT) * (.5 + (j / sides - .5) * part), 1 - (BOTTOM - (BOTTOM - TOP) * v)))   # Blender counts v from below
        kept.append((at, wide, math.atan2(ahead.y, ahead.x)))
    row = sides + 1
    for i in range(rings):
        for j in range(sides):
            faces.append((first + i * row + j, first + i * row + j + 1, first + (i + 1) * row + j + 1, first + (i + 1) * row + j))
    return kept

def flare(rnd, verts, faces, uvs, ways):
    """The trunk itself widening towards the ground, most where a root leaves it: a skirt that comes out of the bark at the
    height of the knee, low enough to leave the axe its cut, and goes into the ground. Without it the roots look stuck on."""
    first, seed, high, around, up = len(verts), rnd.uniform(0, 99), R * 1.55, 56, 16
    for i in range(up + 1):
        z = high * (1 - i / up) ** 1.35 - 42 * (i / up) ** 6
        t = 1 - max(z, 0) / high
        for j in range(around + 1):
            q = 2 * math.pi * j / around
            lobe = max(math.exp(-((math.atan2(math.sin(q - a), math.cos(q - a)) / w) ** 2)) for a, w in ways)
            wave = noise.noise((math.cos(q) * 2.6 + seed, math.sin(q) * 2.6, z * .035)) * .06 + noise.noise((math.cos(q) * 7 + seed, math.sin(q) * 7, z * .09)) * .035
            r = R * (.84 + .19 * min(1, t * 2.2) + t ** 2.6 * (.1 + .5 * lobe) + wave * min(1, t * 3))
            verts.append(Vector((math.cos(q) * r, math.sin(q) * r, z)))
            v = abs((z / TALL + seed + 1) % 2 - 1)
            uvs.append((LEFT + (RIGHT - LEFT) * abs((j / around * 6 + 1) % 2 - 1), 1 - (BOTTOM - (BOTTOM - TOP) * v)))
    row = around + 1
    for i in range(up):
        for j in range(around): faces.append((first + i * row + j, first + (i + 1) * row + j, first + (i + 1) * row + j + 1, first + i * row + j + 1))

def skirt(rnd, verts, faces, uvs, ways):
    """The low skirt of an old giant: only earth's height, its upper edge well inside the bark, so that it has no rim to see."""
    first, seed, high, around, up, tile = len(verts), rnd.uniform(0, 99), R * .5, 120, 18, TALL * .62
    for i in range(up + 1):
        z = high * (1 - i / up) - 42 * max(0, i / up - .62) ** 2 / .144
        t = i / up
        for j in range(around + 1):
            q = 2 * math.pi * j / around
            lobe = max(math.exp(-((math.atan2(math.sin(q - a), math.cos(q - a)) / w) ** 2)) for a, w in ways)
            wave = noise.noise((math.cos(q) * 2.6 + seed, math.sin(q) * 2.6, z * .06)) * .09 + noise.noise((math.cos(q) * 9 + seed, math.sin(q) * 9, z * .12)) * .05
            r = R * (.62 + .42 * t ** 1.2 + t ** 2 * .5 * lobe + wave * t)
            verts.append(Vector((math.cos(q) * r, math.sin(q) * r, z)))
            v = abs((z / tile + seed + 1) % 2 - 1)
            uvs.append((LEFT + (RIGHT - LEFT) * abs((j / around * 10 + 1) % 2 - 1), 1 - (BOTTOM - (BOTTOM - TOP) * v)))
    row = around + 1
    for i in range(up):
        for j in range(around): faces.append((first + i * row + j, first + (i + 1) * row + j, first + (i + 1) * row + j + 1, first + i * row + j + 1))

def giant(n, rnd, verts, faces, uvs):
    many, ways = 8 + n % 3, []
    for i in range(many):
        a = 2 * math.pi * (i + rnd.uniform(-.36, .36)) / many
        thick = R * rnd.uniform(.13, .26)
        ways.append((a, .1 + thick / R * .7))
        path = root(rnd, verts, faces, uvs, a, R * rnd.uniform(3.8, 6.6), thick, old=True)
        for _ in range(rnd.choice((2, 2, 3, 4))):
            k = rnd.randint(9, 25); at, wide, way = path[k]
            root(rnd, verts, faces, uvs, way + rnd.choice((-1, 1)) * rnd.uniform(.3, .8), R * rnd.uniform(.9, 2.4), wide * rnd.uniform(.4, .8), start=(at,), sub=True, old=True)
    skirt(rnd, verts, faces, uvs, ways)

def foot(n):
    rnd = random.Random(70 + n); verts, faces, uvs = [], [], []
    if n > 2: giant(n, rnd, verts, faces, uvs)
    else: young(n, rnd, verts, faces, uvs)
    return shape(n, verts, faces, uvs)

def young(n, rnd, verts, faces, uvs):
    many, ways = 6 + n % 3, []
    for i in range(many):
        a = 2 * math.pi * (i + rnd.uniform(-.32, .32)) / many
        thick = R * rnd.uniform(.2, .36)
        ways.append((a, .16 + thick / R * .5))
        path = root(rnd, verts, faces, uvs, a, R * rnd.uniform(3.6, 7.), thick)
        for _ in range(rnd.choice((1, 1, 2, 3))):   # and it forks
            k = rnd.randint(5, 13); at, wide, way = path[k]
            root(rnd, verts, faces, uvs, way + rnd.choice((-1, 1)) * rnd.uniform(.35, .8), R * rnd.uniform(1.2, 2.8), wide * rnd.uniform(.45, .8), start=(at,), sub=True)
    flare(rnd, verts, faces, uvs, ways)

def shape(n, verts, faces, uvs):
    m = bpy.data.meshes.new(f'Roots_{n}'); m.from_pydata(verts, [], faces); m.materials.append(bark)
    layer = m.uv_layers.new(name='UVMap')
    for p in m.polygons:
        p.use_smooth = True
        for k, v in zip(p.loop_indices, p.vertices): layer.data[k].uv = uvs[v]
    # The seam of each tube is two rows of points in one place: they share their normal, so it does not show.
    m.update()
    where = {}
    for v in m.vertices: where.setdefault(tuple(round(c, 3) for c in v.co), []).append(v.index)
    normal = [v.normal.copy() for v in m.vertices]
    for l in where.values():
        s = sum((normal[i] for i in l), Vector())
        for i in l: normal[i] = s.normalized()
    m.normals_split_custom_set_from_vertices(normal)
    o = bpy.data.objects.new(f'Roots_{n}', m); bpy.context.collection.objects.link(o)
    print(f'Roots_{n}: {len(faces) * 2} triangles, {o.dimensions.x:.0f} x {o.dimensions.y:.0f} cm, highest {max(v.z for v in verts):.0f}, lowest {min(v.z for v in verts):.0f}')
    return o

feet = [foot(n) for n in range(6)]
out.mkdir(parents=True, exist_ok=True)
for o in feet: o.scale = (.01,) * 3   # glTF counts in metres
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
bpy.ops.export_scene.gltf(filepath=str(out / 'Roots.glb'), export_format='GLB', use_selection=True)

if '--' in sys.argv and len(sys.argv) > sys.argv.index('--') + 1:
    sc = bpy.context.scene
    for n, o in enumerate(feet):
        if n > 2: o.hide_render = True; continue
        o.location.x = (n - 1) * 3.4
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=.30, radius2=.25, depth=3, location=(o.location.x, 0, 1.45)); bpy.context.object.data.materials.append(bark)
        for p in bpy.context.object.data.polygons: p.use_smooth = True
    bpy.ops.mesh.primitive_plane_add(size=40); soil = bpy.data.materials.new('Soil'); soil.use_nodes = True
    soil.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.07, .09, .035, 1); bpy.context.object.data.materials.append(soil)
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sun.data.energy = 4; sun.rotation_euler = (.9, .2, .7); sc.collection.objects.link(sun)
    sc.world = bpy.data.worlds.new('W'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.5, .6, .75, 1); sc.world.node_tree.nodes['Background'].inputs[1].default_value = .5
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); cam.location = (0, -6.0, 2.2); cam.rotation_euler = (math.radians(72), 0, 0); cam.data.lens = 30; sc.collection.objects.link(cam); sc.camera = cam
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.render.resolution_x, sc.render.resolution_y = 1400, 560
    sc.render.filepath = str(Path(sys.argv[sys.argv.index('--') + 1]).resolve()); bpy.ops.render.render(write_still=True)
