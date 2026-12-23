"""Pictures for the build menu of what is laid from piece to piece: a stretch of belt and a stretch of pipe on their legs, from the very models
the game lays (machines/Machines.glb, found/GX_Pipe*.glb). The rest of the menu has its pictures from found.py and the machines' own script.
  python Art/blender/line_icons.py      writes Art/genesis/found/Icon_Belt.png and Icon_Pipe.png"""
import bpy
from pathlib import Path
from mathutils import Matrix, Vector
ART = Path(__file__).resolve().parents[1] / 'genesis'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
for f in ['machines/Machines.glb'] + [f'found/GX_{n}.glb' for n in ('PipeSeg', 'PipeLeg')]: bpy.ops.import_scene.gltf(filepath=str(ART / f))
piece = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
for o in piece.values(): o.hide_render = True

def put(name, x, z, tall=1.):
    o = piece['GX_' + name].copy(); sc.collection.objects.link(o); o.parent = None; o.hide_render = False
    o.matrix_world = Matrix.Translation((x, 0, z)) @ Matrix.Diagonal((1, 1, tall, 1)) @ piece['GX_' + name].matrix_world.to_3x3().to_4x4(); return o

sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = 256; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; sky = w.node_tree.nodes['Background'].inputs; sky[0].default_value = (.75, .85, 1, 1); sky[1].default_value = .9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4.5; sun.data.angle = .15; sun.rotation_euler = (.75, .15, .6); sc.collection.objects.link(sun)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70; cam.data.clip_start = .01
for name, count, high, under in (('Belt', 3, .62, .10), ('Pipe', 2, .50, 0.)):
    line = [put(name + 'Seg', i - (count - 1) / 2, high) for i in range(count)] + [put(name + 'Leg', s * (count / 2 - .3), high - under, high - under) for s in (-1, 1)]
    bpy.context.view_layer.update(); b = [o.matrix_world @ Vector(c) for o in line for c in o.bound_box]; lo, hi = (Vector([f(p[i] for p in b) for i in range(3)]) for f in (min, max)); way = Vector((.75, -1, .62)).normalized()
    cam.location = (lo + hi) / 2 + way * 4.3 * (hi - lo).length / 2; cam.rotation_euler = way.to_track_quat('Z', 'Y').to_euler(); sc.render.filepath = str(ART / f'found/Icon_{name}.png'); bpy.ops.render.render(write_still=True)
    for o in line: bpy.data.objects.remove(o)
