"""The two pictures of the kiln's own window, its mouth towards us: Icon_KilnCold and Icon_KilnLit (Source/Wildworks/GenesisKiln.cpp).
Made from the finished model: blender -b -P Art/blender/kiln_icons.py, or python with bpy. Tools/found_import.py brings them in."""
import pathlib
import bpy
from mathutils import Vector
FOUND = pathlib.Path(__file__).resolve().parents[1] / 'genesis/found'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(FOUND / 'GX_Kiln.glb'))
sc = bpy.context.scene
o = bpy.data.objects['GX_Kiln']
sc.render.engine = 'CYCLES'; sc.cycles.samples = 160; sc.cycles.use_denoising = True
sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = 512
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .85, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
def light(name, kind, at, power, tint=(1, 1, 1), size=.05):
    x = bpy.data.objects.new(name, bpy.data.lights.new(name, kind)); x.data.energy = power; x.data.color = tint; x.location = at
    if kind == 'POINT': x.data.shadow_soft_size = size
    sc.collection.objects.link(x); return x
sun = light('sun', 'SUN', (0, 0, 3), 2.6); sun.data.angle = .15
sun.rotation_euler = Vector((.35, -.75, 1)).to_track_quat('Z', 'Y').to_euler()
way = Vector((1, -.24, .1)).normalized()   # the mouth is on +X
box = [Vector(c) for c in o.bound_box]
mid = sum(box, Vector()) / 8
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
cam.location = mid + way * 4.1; cam.rotation_euler = way.to_track_quat('Z', 'Y').to_euler()
fire = next(m for m in o.data.materials if m.name == 'GX_Fire').node_tree.nodes['Principled BSDF']
fire.inputs['Emission Color'].default_value = (1, .27, .04, 1)
for plug in ('Emission Color', 'Base Color'):
    for l in list(fire.inputs[plug].links): fire.id_data.links.remove(l)
fire.inputs['Base Color'].default_value = (.01, .008, .007, 1)   # out, it is only coal
deep = [light('deep', 'POINT', (.2, 0, .16), 0, (1, .36, .08), .08), light('mouth', 'POINT', (.44, 0, .2), 0, (1, .4, .1), .06), light('front', 'POINT', (.95, 0, .16), 0, (1, .42, .12), .12)]
for name, glow, powers in (('KilnCold', 0, (0, 0, 0)), ('KilnLit', 6, (16, 9, 5))):
    fire.inputs['Emission Strength'].default_value = glow
    for x, p in zip(deep, powers): x.data.energy = p
    sc.render.filepath = str(FOUND / f'Icon_{name}.png'); bpy.ops.render.render(write_still=True)
