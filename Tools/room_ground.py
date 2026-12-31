"""The ground before the station's door, by itself: a low rocky spit with a ragged shore, wet, where the shell had a box whose straight black rim stood against the sea behind whoever is at the door.
  python3 Tools/room_ground.py (needs bpy; writes Art/genesis/room/GX_RoomGround.glb; the stages put it instead of GX_RoomShell_Ground1)"""
import bpy, numpy as np
from pathlib import Path
ROOM = Path(__file__).resolve().parents[1] / 'Art/genesis/room'; STEP, FLAT, DEEP = .2, -.16, -1.9; rng = np.random.default_rng(2316)
X, Y = np.meshgrid(np.arange(1.6, 16.01, STEP), np.arange(-14, 7.01, STEP), indexing='ij')   # Blender's axes: x out of the door, y to the right of it (away from the window), z up
def waves(x, y, size, n=4):   # soft noise, from -1 to 1
    out = 0
    for k in range(n): a, p, q = rng.uniform(0, 6.283, 3); w = 2 ** k / size; out = out + .55 ** k * np.sin((x * np.cos(a) + y * np.sin(a)) * w * 6.283 + p) * np.cos((y * np.cos(a) - x * np.sin(a)) * w * 5.1 + q)
    return out / 1.6
soft = lambda x: (lambda u: u * u * (3 - 2 * u))(np.clip(x, 0, 1))
path = soft((np.abs(Y) - 1.2) / 1.2) * soft((np.hypot(np.maximum(X - 3.8, 0), np.maximum(np.abs(Y) - 2.4, 0)) - .4) / 1.6)   # where one walks from the door it is even
inland = np.minimum.reduce([11.6 - X + 1.5 * waves(X, Y, 7), Y + 9.6 + 1.6 * waves(X, Y, 6), 5.6 - Y + 1.0 * waves(X, Y, 5), np.where(Y < -2.9, X - 2.9 + .5 * waves(X, Y, 3), 9)])   # metres to the shore, below 0 outside
Z = FLAT + .10 * waves(X, Y, 2.6) * path + .035 * waves(X, Y, .9) * path
for _ in range(34):   # stones, most of them along the shore
    for _ in range(200):
        i, j = rng.integers(0, X.shape[0]), rng.integers(0, X.shape[1])
        if -.6 < inland[i, j] < 2.4 and path[i, j] > .97 and X[i, j] > 5.2: break
    r, h, a = rng.uniform(.35, 1.1), rng.uniform(.18, .62), rng.uniform(0, 3.14); u, v = (X - X[i, j]) * np.cos(a) + (Y - Y[i, j]) * np.sin(a), (Y - Y[i, j]) * np.cos(a) - (X - X[i, j]) * np.sin(a); d = np.hypot(u / r, v / (r * rng.uniform(.55, .9)))+ .22 * waves(X, Y, .8); d = np.maximum(d, 0); Z = np.maximum(Z, FLAT - .1 + (h + .1) * np.clip(1.25 * (1 - d ** 2.4), 0, 1) ** .7 + .05 * waves(X, Y, .6))
Z = np.where(inland > .5, Z, Z + (DEEP - Z) * soft((.5 - inland) / 2.4))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(ROOM / 'GX_RoomShell.glb')); old = next(o for o in bpy.data.objects if o.name.startswith('GX_RoomShell_Ground')); m = old.data.materials[0]; m.name = 'Ground'
n, k = X.shape; idx = np.arange(n * k).reshape(n, k); keep = np.ones((n - 1, k - 1), bool); keep &= np.maximum.reduce([inland[:-1, :-1], inland[1:, 1:]]) > -2.3
q = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], -1)[keep]; used = np.unique(q); new = np.full(n * k, -1); new[used] = np.arange(len(used)); P = np.stack([X, Y, Z], -1).reshape(-1, 3)[used]
me = bpy.data.meshes.new('GX_RoomGround'); me.from_pydata(P.tolist(), [], new[q].tolist()); uv = me.uv_layers.new(name='UVMap'); loops = np.array([l.vertex_index for l in me.loops]); uv.data.foreach_set('uv', (P[loops][:, :2] / 3).ravel()); me.materials.append(m); me.shade_smooth(); o = bpy.data.objects.new('GX_RoomGround', me); bpy.context.scene.collection.objects.link(o)
for t in m.node_tree.nodes:   # wet: it takes the light of the sky
    if t.type == 'BSDF_PRINCIPLED' and t.inputs['Roughness'].links: l = t.inputs['Roughness'].links[0]; print('rough comes from', l.from_node.type, l.from_socket.name)
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; f = ROOM / 'GX_RoomGround.glb'; bpy.ops.export_scene.gltf(filepath=str(f), use_selection=True, export_format='GLB', export_image_format='AUTO'); print(f.stat().st_size, len(P), 'points, highest', P[:, 2].max().round(2))
