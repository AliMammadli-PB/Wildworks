"""The room's shell in pieces: Lumen keeps the light of a thing on six sides of it, so a room in one piece is dark to it. Every wall, the floor and the ceiling become a mesh of their own, and so does what stands before them.
  python3 Tools/room_split.py <GX_RoomShell.glb> (needs bpy; writes Art/genesis/room/GX_RoomShell.glb)"""
import bpy, sys
from pathlib import Path
OUT = Path(__file__).resolve().parents[1] / 'Art/genesis/room/GX_RoomShell.glb'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[1]); C = bpy.context
def only(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); C.view_layer.objects.active = o
o = next(o for o in C.scene.objects if o.type == 'MESH'); only(o); m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.mesh.separate(type='MATERIAL'); parts = []
OUTSIDE = 'Ground', 'Outer', 'Porch'
inner = [v.co for x in C.scene.objects if x.type == 'MESH' and x.data.materials[0].name not in OUTSIDE for v in x.data.vertices]; lo, hi = [min(c[k] for c in inner) for k in range(3)], [max(c[k] for c in inner) for k in range(3)]; print('room', [round(x, 2) for x in lo], [round(x, 2) for x in hi])
def side(c): return min(range(6), key=lambda k: abs(c[k % 3] - (hi if k > 2 else lo)[k % 3]))
for x in [x for x in C.scene.objects if x.type == 'MESH']:
    big = x.data.materials[0].name not in OUTSIDE and sum(d > 2 for d in x.dimensions) > 1
    if not big: parts.append(x); continue
    left = x
    for k in range(6):
        if left is None: break
        only(left); mine = [p.index for p in left.data.polygons if side(p.center) == k]
        if not mine: continue
        if len(mine) == len(left.data.polygons): parts.append(left); left = None; break
        for p in left.data.polygons: p.select = False
        for v in left.data.vertices: v.select = False
        for e in left.data.edges: e.select = False
        for i in mine: left.data.polygons[i].select = True
        was = set(C.scene.objects); C.tool_settings.mesh_select_mode = (False, False, True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT'); parts += [n for n in C.scene.objects if n not in was]
seen = {}
for x in sorted(parts, key=lambda x: (x.data.materials[0].name, tuple(round(c, 2) for c in x.bound_box[0]))):
    n = x.data.materials[0].name.split('.')[0]; seen[n] = seen.get(n, 0) + 1; x.name = x.data.name = f'GX_RoomShell_{n}{seen[n]}'; print(x.name, [round(d, 2) for d in x.dimensions], len(x.data.polygons))
bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in parts]
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format='GLB', use_selection=True, export_yup=True, export_image_format='AUTO', export_tangents=False); print(len(parts), 'pieces', OUT.stat().st_size)
