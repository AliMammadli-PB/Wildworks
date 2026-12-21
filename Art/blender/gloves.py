"""First-person gloves for the Genesis rig, from the glove model the user licensed (Art/user/gloves/sm_custom_gloves_lod0.glb,
"Custom Gloves for MetaHuman" by VoxelForge-3D; see docs/ASSET_LICENSES.md).
blender -b --disable-autoexec --python Art/blender/gloves.py -- [preview.png]
Writes Art/genesis/Hands.gltf: GX_Open and GX_Grip from the glove, GX_Forearm from the earlier hands (Art/user/hands/ref). Then run Tools/hands_import.py and glove_import.py.
The model has no skeleton, so the fist is made by bending: the glove is laid over the old hand (same frame: centimetres,
fingers along +X, index towards +Z, tool shaft along Z at the origin), then folded at three lines across the fingers."""
import bpy, bmesh, sys, math
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector, kdtree
root = Path(__file__).resolve().parents[1]
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root / 'user/hands/ref/Hands.gltf'))  # the earlier hands: the frame to match, and the forearm
old = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
def points(o): return np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]) * 100  # the file is in metres
ref = points(old['GX_Open'])
bpy.ops.import_scene.gltf(filepath=str(root / 'user/gloves/sm_custom_gloves_lod0.glb'))
pair = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name not in old)
both = points(pair)

def tree_of(p):
    t = kdtree.KDTree(len(p))
    for i, v in enumerate(p): t.insert(v, i)
    t.balance(); return t
ref_tree = tree_of(ref)
def fit(p, rounds=25):
    """Rigid fit of points p onto the old open hand (iterated closest points). Returns (R, t, mean distance)."""
    R, t = np.eye(3), np.zeros(3)
    sample = p[::7]
    for _ in range(rounds):
        q = sample @ R.T + t
        near = np.array([ref_tree.find(v)[0][:] for v in q])
        cq, cn = q.mean(0), near.mean(0)
        u, _, vt = np.linalg.svd((q - cq).T @ (near - cn))
        D = np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))])
        dR = vt.T @ D @ u.T
        R, t = dR @ R, dR @ (t - cq) + cn
    q = sample @ R.T + t
    return R, t, float(np.mean([ref_tree.find(v)[2] for v in q]))
best = None
for side in (1, -1):
    p = both[both[:, 0] * side > 0]
    c = p.mean(0); _, _, axes = np.linalg.svd(p - c, full_matrices=False)
    for sx in (1, -1):
        for sz in (1, -1):
            X, Z = axes[0] * sx, axes[1] * sz
            start = np.array([X, np.cross(Z, X), Z])          # rows: the hand frame's axes
            q = (p - c) @ start.T
            q += ref.mean(0) - q.mean(0)
            R, t, err = fit(q)
            print('GLOVE try side %+d x %+d z %+d: mean distance %.2f cm' % (side, sx, sz, err))
            if not best or err < best[0]: best = (err, side, q @ R.T + t)
err, side, hand = best
keep = np.where(both[:, 0] * side > 0)[0]
print('GLOVE chosen side %+d, %.2f cm from the old hand; bounds' % (side, err), hand.min(0).round(1), hand.max(0).round(1), 'old', ref.min(0).round(1), ref.max(0).round(1))

# The fit above only finds which glove of the pair it is and roughly where it lies. The exact place is set by rule:
# back of the hand level along X, knuckles at x = 1.5, palm skin 1.6 cm from the tool shaft, fingers centred like the old hand's.
edges = [(e.vertices[0], e.vertices[1]) for e in pair.data.edges]
index = {int(k): i for i, k in enumerate(keep)}
near = [[] for _ in keep]
for a, b in edges:
    if a in index and b in index: near[index[a]].append(index[b]); near[index[b]].append(index[a])
def along_skin(start, reach):
    """Distance over the surface from one vertex (cm), up to reach."""
    import heapq
    d = np.full(len(hand), np.inf); d[start] = 0; heap = [(0.0, start)]
    while heap:
        c, i = heapq.heappop(heap)
        if c > d[i] or c > reach: continue
        for j in near[i]:
            n = c + float(np.linalg.norm(hand[i] - hand[j]))
            if n < d[j]: d[j] = n; heapq.heappush(heap, (n, j))
    return d
lo = hand[:, 0].min(); length = np.ptp(hand[:, 0])
prox = hand[hand[:, 0] < lo + .5 * length]
slope = np.polyfit(prox[:, 0], prox[:, 1], 1)[0]
a = -math.atan(slope); c, s_ = math.cos(a), math.sin(a)
hand = np.stack([hand[:, 0] * c - hand[:, 1] * s_, hand[:, 0] * s_ + hand[:, 1] * c, hand[:, 2]], 1)
# The relaxed thumb hangs under the palm on the index side: its tip is the lowest point (towards the palm, -Y) behind the knuckles.
far = hand[:, 0].max()
zone = np.where((hand[:, 0] > far - 14) & (hand[:, 0] < far - 6.5) & (hand[:, 2] > np.median(hand[:, 2])))[0]
thumb_tip = int(zone[np.argmin(hand[zone, 1])])
from_tip = along_skin(thumb_tip, 12)
thumb = 1 - np.clip((from_tip - 6) / 1.5, 0, 1)   # 1 on the thumb, 0 off it
thumb = thumb * thumb * (3 - 2 * thumb)
body = thumb < .5
tip = hand[body, 0].max()
palm = body & (hand[:, 0] > tip - 13) & (hand[:, 0] < tip - 10)
# Measured on the fist (the 'gap round the shaft' line below): with the back of the hand at y = 5.6 the palm skin is
# about 1.7 cm from the middle of the tool shaft.
hand += (10.3 - tip, 5.6 - np.percentile(hand[palm, 1], 96), -1.4 - (hand[body, 2].max() + hand[body, 2].min()) / 2)
print('GLOVE placed: bounds', hand.min(0).round(1), hand.max(0).round(1), 'thumb tip', hand[thumb_tip].round(1), 'thumb verts', int((thumb > .5).sum()))

def build(name, pts):
    """A mesh of the chosen glove with its vertices moved to pts (hand frame, cm)."""
    me = pair.data.copy()
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    for v in bm.verts:
        if v.index in index: v.co = Vector(pts[index[v.index]])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in index], context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for attr in [x for x in me.attributes if 'normal' in x.name.lower() or 'sharp' in x.name.lower()]: me.attributes.remove(attr)
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

def smooth(x, a, b): return np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
def fold(p, where, at, degrees, y, soft=1.2):
    """Bend everything past the line x = at (measured on the open glove, `where`) towards the palm, about an axis along Z."""
    w = smooth(where, at - soft, at + soft)[:, None]
    a = math.radians(degrees); c, s = math.cos(a), math.sin(a)
    q = p - (at, y, 0)
    turned = np.stack([q[:, 0] * c + q[:, 1] * s, -q[:, 0] * s + q[:, 1] * c, q[:, 2]], 1) + (at, y, 0)
    return p * (1 - w) + turned * w

PALM = -1  # which way along Y the palm faces on the old hand; set from the preview
THUMB_ROOT, THUMB_END = 0, 0  # degrees about Z: the whole thumb, then its end half
def grip(p):
    x0 = p[:, 0].copy()
    tip = p[:, 0].max()
    k1, k2, k3 = tip - 9.5, tip - 5.6, tip - 2.6   # knuckles, middle joints, last joints
    yk = np.median(p[(x0 > k1 - 1) & (x0 < k1 + 1), 1])
    out = fold(p, x0, k3, 50 * -PALM, yk)
    out = fold(out, x0, k2, 85 * -PALM, yk)
    out = fold(out, x0, k1, 66 * -PALM, yk)
    out = p * thumb[:, None] + out * (1 - thumb[:, None])   # the thumb is not folded with the fingers
    # The thumb goes round the other side of the shaft: down from its root, then its end half turns in under the shaft.
    def turn(q, weight, pivot, degrees):
        a = math.radians(degrees); c, s = math.cos(a), math.sin(a)
        r = q - pivot
        moved = np.stack([r[:, 0] * c - r[:, 1] * s, r[:, 0] * s + r[:, 1] * c, r[:, 2]], 1) + pivot
        return q * (1 - weight[:, None]) + moved * weight[:, None]
    root = p[(thumb > .2) & (thumb < .8)].mean(0)
    middle = p[(from_tip > 2.8) & (from_tip < 3.6)].mean(0)
    out = turn(out, smooth(-from_tip, -3.8, -2.6), middle, THUMB_END)
    return turn(out, thumb, root, THUMB_ROOT)
fist = grip(hand)
# How the fist sits round the tool shaft (the Z axis): the nearest glove skin in each direction, for the two middle fingers.
slab = fist[(fist[:, 2] > -4.5) & (fist[:, 2] < 0) & (thumb < .5)]
ang = np.degrees(np.arctan2(slab[:, 1], slab[:, 0])); rad = np.hypot(slab[:, 0], slab[:, 1])
print('GLOVE gap round the shaft, cm by direction:', ' '.join('%d:%.1f' % (a, rad[(ang >= a - 15) & (ang < a + 15)].min() if ((ang >= a - 15) & (ang < a + 15)).any() else -1) for a in range(-180, 180, 30)))
made = [build('GX_Open', hand), build('GX_Grip', fist)]
refs = [old['GX_Open'], old['GX_Grip']]
forearm = old['GX_Forearm']

if args:  # preview: new open and fist (grey) beside the old ones (red), from -Y, +Y, +Z and -X... all in cm
    for o in refs + [forearm]: o.data.transform(Matrix.Scale(100, 4) @ o.matrix_world); o.matrix_world = Matrix()
    red = bpy.data.materials.new('old'); red.diffuse_color = (.8, .2, .15, 1)
    for i, (n, r) in enumerate(zip(made, refs)):
        n.location.x = i * 34; r.location = (i * 34, 0, -26); r.data.materials.clear(); r.data.materials.append(red)
        bpy.ops.mesh.primitive_cylinder_add(radius=1.7, depth=30, location=(i * 34, 0, 0)); bpy.context.object.data.materials.append(red)
    forearm.hide_render = True
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'MATERIAL'; sc.display.shading.show_cavity = True
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 78
    sc.render.resolution_x, sc.render.resolution_y = 1300, 900
    for tag, loc, rot in (('negY', (17, -200, -13), (math.pi / 2, 0, 0)), ('posY', (17, 200, -13), (math.pi / 2, 0, math.pi)), ('top', (17, 0, 200), (0, 0, 0)), ('tips', (200, 0, -13), (math.pi / 2, 0, math.pi / 2))):
        cam.location, cam.rotation_euler = loc, rot
        sc.render.filepath = args[0].replace('.png', f'_{tag}.png'); bpy.ops.render.render(write_still=True)
    sys.exit(0)  # a preview run writes no model

for o in refs: bpy.data.objects.remove(o)
for o, name in zip(made, ('GX_Open', 'GX_Grip')): o.name = o.data.name = name
skin = bpy.data.materials.new('GX_skin')   # the game puts its own leather material on the hands (Tools/glove_import.py)
for o in made:
    o.data.materials.clear(); o.data.materials.append(skin)
    o.data.transform(Matrix.Scale(.01, 4))  # glTF is in metres
for o in list(bpy.data.objects):
    if o not in made and o is not forearm: bpy.data.objects.remove(o)
for o in made + [forearm]: print('GLOVE out', o.name, len(o.data.polygons))
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(root / 'genesis/Hands.gltf'), export_format='GLTF_SEPARATE', export_apply=True)
