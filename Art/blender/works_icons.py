"""Pictures of the new belts and machines for the building menu: Art/genesis/works/Icon_<Name>.png, as kit.icons makes them.
  blender -b -P Art/blender/works_icons.py [-- names]       after belts.py, works.py, plant.py and yard.py"""
import bpy, os, sys
from pathlib import Path
from mathutils import Matrix, Vector
ROOT = Path(__file__).resolve().parents[2]; W = ROOT / 'Art/genesis/works'; only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
# the menu shows the big ones (bigdrill.py, bigworks.py)
SHOWN = dict(Windmill={'Rotor': (62, 0, 742)}, Miner={'MinerHead': (-20, 0, -40), 'MinerAuger': (-20, 0, -40), 'MinerWheel': (101, 57, 96)}, OilRig={'Beam': (0, 0, 252)}, Forester={'Grab': (-46, -34, 197)}, Press={'PressRam': (0, 0, 162)}, Burner={'BurnerWheel': (-36, -78, 74), 'BurnerRun': (0, 0, 0)}); PARTS = {'Column', 'BurnerWheel', 'BurnerRun', 'PressRam', 'Rotor', 'Drill', 'MinerHead', 'MinerAuger', 'MinerWheel', 'Beam', 'Grab', 'Blades', 'LiftSeg'}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = True; sc.cycles.samples = 32; sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = 256; sc.view_settings.view_transform = 'Standard'; sc.world = bpy.data.worlds.new('w'); sc.world.use_nodes = True; b = sc.world.node_tree.nodes['Background'].inputs; b[0].default_value = (.75, .85, 1, 1); b[1].default_value = .7
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4.5; sun.data.angle = .15; sun.rotation_euler = (.75, .15, .6); sc.collection.objects.link(sun)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
def load(path, at=(0, 0, 0), keep=None): # at in centimetres
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(path)); out = []
    for o in [o for o in bpy.data.objects if o not in old]:
        if o.type != 'MESH' or (keep and o.name.split('.')[0] not in keep): bpy.data.objects.remove(o); continue
        o.location += Vector(at) * .01; out.append(o)
        for c in o.data.color_attributes: c.data.foreach_set('color', [1.] * 4 * len(c.data))   # the red in it is the number of the grain (skin.py), no colour
    return out
def shoot(name, objs):
    for o in objs: # what was cut out of another model brings no picture: it wears the one of that model
        for s in o.material_slots:
            first = bpy.data.materials.get(s.material.name.split('.')[0]) if s.material else None
            if first and first is not s.material and not any(n.type == 'TEX_IMAGE' for n in s.material.node_tree.nodes): s.material = first
    bpy.context.view_layer.update(); pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]; lo, hi = (Vector([f(p[i] for p in pts) for i in range(3)]) for f in (min, max)); way = Vector((.75, -1, .62)).normalized()
    cam.location = (lo + hi) / 2 + way * (4.6 if name == 'Belt' else 3.9) * (hi - lo).length / 2; cam.rotation_euler = way.to_track_quat('Z', 'Y').to_euler(); sc.render.filepath = str(W / f'Icon_{name}.png'); bpy.ops.render.render(write_still=True); [bpy.data.objects.remove(o) for o in objs]
FILM = Path(os.environ.get('WW_FILM', '/nowhere')); WHOLE = dict(Press='PressNew', Bio='BioGenBig')   # where the baking left each large machine whole, with all that moves in its place
for f in sorted(W.glob('GX_*.glb')):
    name = f.stem[3:]; film = FILM / f"Film_{WHOLE.get(name, name + 'Big')}.glb"
    if name in PARTS or name.endswith('Big') or (only and name not in only): continue
    if film.exists() and film.stat().st_size > 1000: shoot(name, load(film)); continue
    if name == 'Drone' and (W / 'GX_DroneBig.glb').exists(): shoot(name, load(W / 'GX_DroneBig.glb') + [o for x in (-84, 84) for y in (-84, 84) for o in load(W / 'GX_BladesBig.glb', (x, y, 54))]); continue
    shoot(name, load(W / f'GX_{name}Big.glb' if (W / f'GX_{name}Big.glb').exists() else f) + [o for k, at in SHOWN.get(name, {}).items() for o in load(W / f'GX_{k}.glb', at)])
if (not only or 'BatteryH' in only) and (FILM / 'Film_BatteryHBig.glb').exists(): # it looks along +X, so it is turned to show its face; its lamps have their picture only in the whole one
    it = load(FILM / 'Film_BatteryHBig.glb')
    for o in it: o.matrix_world = Matrix.Rotation(-1.5708, 4, 'Z') @ o.matrix_world
    shoot('BatteryH', it)
if not only or 'Belt' in only: # two metres of it on their legs
    B = ROOT / 'Art/genesis/belts/Belts.glb'; shoot('Belt', load(B, (-50, 0, 62), ('GX_BeltSeg',)) + load(B, (50, 0, 62), ('GX_BeltSeg',)) + load(B, (-55, 0, 48), ('GX_BeltLegS',)) + load(B, (55, 0, 48), ('GX_BeltLegS',)))
