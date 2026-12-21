"""Real first-person hands for the Genesis rig, from the rigged arms the user downloaded (Art/user/hands/zip/src/Hands.fbx).
blender -b --disable-autoexec --python Art/blender/hands.py -- [preview.png]
Writes Art/genesis/Hands.gltf with GX_Open, GX_Grip (right hand; the game mirrors it) and GX_Forearm.
Hand frame = the old glove's: centimetres, fingers along +X, index towards +Z, palm facing -Y, tool shaft along Z at the origin."""
import bpy, bmesh, sys, math
from pathlib import Path
from mathutils import Matrix, Vector
root = Path(__file__).resolve().parents[1]
src, out = root / 'user/hands/zip/src', root / 'genesis'
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(src / 'Hands.fbx'))
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
body = next(o for o in bpy.data.objects if o.type == 'MESH')
arm.animation_data_clear()  # the file opens in a pistol pose; start from rest
for pb in arm.pose.bones: pb.matrix_basis = Matrix()
bpy.context.view_layer.update()
# The right arm's bones (its names end in an extra 1; the model faces -X).
FOREARM, WRIST = 'Bone.0011', 'Bone.0021'
FINGERS = {'pinky': ('Bone.0031', 'Bone.0041', 'Bone.0051'), 'ring': ('Bone.0061', 'Bone.0071', 'Bone.0081'),
           'middle': ('Bone.0091', 'Bone.0101', 'Bone.0111'), 'index': ('Bone.0121', 'Bone.0131', 'Bone.0141')}
THUMB = ('Bone.0151', 'Bone.0161', 'Bone.0171')
HAND = {'Bone.182', WRIST, *THUMB, *(b for f in FINGERS.values() for b in f)}
LOWER = {FOREARM, 'Bone.0181'}
W = arm.matrix_world
head = lambda n: W @ arm.data.bones[n].head_local
wrist, elbow = head(WRIST), head(FOREARM)
X = (head(FINGERS['middle'][0]) - wrist).normalized()
Z = head(FINGERS['index'][0]) - head(FINGERS['pinky'][0]); Z = (Z - X * Z.dot(X)).normalized()
Y = Z.cross(X)
unit = 100 * W.to_scale().x if (head(FINGERS['middle'][2]) - wrist).length < 1 else 1  # metres in the file
hand_frame = Matrix.Translation((-8, 3.5, 0)) @ Matrix.Scale(unit, 4) @ Matrix((X, Y, Z)).to_4x4() @ Matrix.Translation(-wrist)
fz = (wrist - elbow).normalized(); fx = fz.orthogonal().normalized()
# 29 cm from elbow to wrist: the game stretches the part along Z to reach the hand.
arm_frame = Matrix.Diagonal((unit, unit, 29 / (wrist - elbow).length, 1)) @ Matrix((fx, fz.cross(fx), fz)).to_4x4() @ Matrix.Translation(-elbow)

skin = bpy.data.materials.new('GX_skin'); skin.use_nodes = True
nt = skin.node_tree; bsdf = nt.nodes['Principled BSDF']
def image(file, data=False):
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(src / file))
    if data: n.image.colorspace_settings.name = 'Non-Color'
    return n.outputs['Color']
nt.links.new(image('Color.png'), bsdf.inputs['Base Color'])
nt.links.new(image('Roughness.png', True), bsdf.inputs['Roughness'])
bump = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(image('Normal.png', True), bump.inputs['Color']); nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

def turn(bone, rotation):
    """Rotate a pose bone about its own head, in world space."""
    pb = arm.pose.bones[bone]; bpy.context.view_layer.update()
    m = W @ pb.matrix; at = Matrix.Translation(m.translation)
    pb.matrix = W.inverted() @ at @ rotation.to_4x4() @ at.inverted() @ m
def aim(bone, x, y, z):
    """Point a pose bone along a direction given in the hand frame."""
    pb = arm.pose.bones[bone]; bpy.context.view_layer.update()
    now = ((W @ pb.matrix).to_3x3() @ Vector((0, 1, 0))).normalized()
    turn(bone, now.rotation_difference((X * x + Y * y + Z * z).normalized()).to_matrix())
POSES = {  # degrees of curl for the three finger joints; then where the three thumb bones point
    'Open': ((14, 20, 12), None),
    'Grip': ((64, 88, 55), ((.6, -.6, .35), (.55, -.65, -.45), (.3, -.45, -.85))),
}
def bake(name, keep_vertex, frame):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(body.evaluated_get(dg), depsgraph=dg)
    me.transform(body.matrix_world)
    names = {g.index: g.name for g in body.vertex_groups}
    keep = [keep_vertex({names[g.group]: g.weight for g in v.groups}) for v in me.vertices]
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context='VERTS')
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)  # the right arm is a mirrored copy: its faces come out inside out
    bm.to_mesh(me); bm.free()
    me.transform(frame)
    # Outward is decided by measurement, not by guess: a negative signed volume means the faces look inwards
    # (the game then lights the inside and the skin shows black patches).
    bm = bmesh.new(); bm.from_mesh(me)
    vol = bm.calc_volume(signed=True)
    if vol < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    print('WW hand', name, 'signed volume', round(vol, 1), 'open edges', sum(e.is_boundary for e in bm.edges))
    bm.to_mesh(me); bm.free()
    me.materials.clear(); me.materials.append(skin)
    # The source file's stored per-corner normals no longer match: where faces were turned round they point into
    # the arm, and the game lights those patches from behind (black skin). Drop them; smooth normals are recomputed.
    for attr in [x for x in me.attributes if 'normal' in x.name.lower() or 'sharp' in x.name.lower()]:
        print('WW hand', name, 'dropped', attr.name); me.attributes.remove(attr)
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new('GX_' + name, me)
    bpy.context.scene.collection.objects.link(o)
    return o
share = lambda w, bones: sum(v for k, v in w.items() if k in bones) / (sum(w.values()) or 1)
made = []
for name, (curl, thumb) in POSES.items():
    for pb in arm.pose.bones: pb.matrix_basis = Matrix()
    for chain in FINGERS.values():
        for bone, deg in zip(chain, curl): turn(bone, Matrix.Rotation(-math.radians(deg), 3, Z))  # towards the palm
    for bone, to in zip(THUMB, thumb or ()): aim(bone, *to)
    bpy.context.view_layer.update()
    made.append(bake(name, lambda w: share(w, HAND) > .5, hand_frame))
for pb in arm.pose.bones: pb.matrix_basis = Matrix()
bpy.context.view_layer.update()
made.append(bake('Forearm', lambda w: share(w, LOWER | {'Bone.182', WRIST}) > .5 and share(w, HAND - {'Bone.182', WRIST}) < .05, arm_frame))
for o in list(bpy.data.objects):
    if o not in made: bpy.data.objects.remove(o)
for o in made: print('HAND', o.name, len(o.data.polygons), [round(v, 1) for v in o.bound_box[0]], [round(v, 1) for v in o.bound_box[6]])

if args:  # preview: the three parts side by side, seen from the palm side, from above and from the back
    for i, o in enumerate(made): o.location.x = i * 30
    sc = bpy.context.scene
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sun.data.energy = 4; sun.rotation_euler = (.6, .3, 0); sc.collection.objects.link(sun)
    cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = 95
    sc.world = bpy.data.worlds.new('W'); sc.world.use_nodes = True; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.5, .5, .5, 1)
    sc.render.resolution_x, sc.render.resolution_y = 1500, 700
    for tag, loc, rot in (('palm', (30, -200, 8), (math.pi / 2, 0, 0)), ('top', (30, 8, 200), (0, 0, 0)), ('back', (30, 200, 8), (math.pi / 2, 0, math.pi))):
        cam.location, cam.rotation_euler = loc, rot
        sc.render.filepath = args[0].replace('.png', f'_{tag}.png'); bpy.ops.render.render(write_still=True)
    for i, o in enumerate(made): o.location.x = 0
for o in made: o.data.transform(Matrix.Scale(.01, 4))  # glTF is in metres
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(out / 'Hands.gltf'), export_format='GLTF_SEPARATE', export_apply=True)
