"""Əli, Nigar, Rauf and others as real people: Microsoft Rocketbox avatars (MIT, (c) 2020 Microsoft), photographed faces and clothes, dressed in our colours, their makers' marks taken off.
  git clone --depth 1 --filter=blob:none --no-checkout https://github.com/microsoft/Microsoft-Rocketbox <dir>      then, in it: git checkout HEAD -- Assets/Avatars/Adults/<Name> ...
  blender -b -P Art/blender/people.py -- --from <dir> [Eli Nigar Rauf Ilkin Mate]         writes Art/film/People<Name>.blend (not kept in the repository) and Art/genesis/found/GX_<Name>.glb
The body keeps the library's bones (Bip01 ...). Metres, Z up, looks along -Y as the library has it."""
import sys, math, tempfile
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
ROOT = Path(__file__).resolve().parents[2]; ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SRC = Path(ARGS[ARGS.index('--from') + 1]) if '--from' in ARGS else ROOT.parent / 'Microsoft-Rocketbox'
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def blur(m, n=2):
    for _ in range(n): m = (m + np.roll(m, 1, 0) + np.roll(m, -1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 1)) / 5
    return m
def grid(a): h, w = a.shape[:2]; return np.meshgrid(np.arange(w) / w, np.arange(h) / h)   # parts of the picture, from its upper left
def lum(a): return a @ np.array([.3, .59, .11], np.float32)
def recolour(a, m, rgb, mean, keep=1.): l = lum(a); new = np.clip((l / mean) ** keep, 0, 3)[..., None] * np.array(rgb, np.float32); m = blur(m.astype(np.float32))[..., None]; return a * (1 - m) + new.clip(0, 1) * m
def eli(a):   # the grey coat turned olive
    X, Y = grid(a); sat = a.max(-1) - a.min(-1); m = (sat < .10) & (((X > .28) & (X < .73) & (Y < .84)) | ((Y > .43) & (Y < .84) & ((X < .31) | (X > .69)))) & (lum(a) > .05); return recolour(a, m, (.27, .265, .135), .235, .95)
def nigar(a):   # the brown jacket turned orange, the scarf dark
    X, Y = grid(a); r, b = a[..., 0], a[..., 2]; m = (r > b * 1.12) & (lum(a) < .34) & (Y < .84) & ~((Y < .275) & ((X < .325) | (X > .675))) & ~((abs(X - .5) < .06) & (Y > .44) & (Y < .62) & (r > .35)); a = recolour(a, m, (.60, .235, .065), .16, .85); red = (r > .35) & (a[..., 1] < .25) & (abs(X - .5) < .06) & (Y > .45) & (Y < .64); return recolour(a, red, (.10, .10, .11), .25)
def rauf(a):   # the grey of the jacket turned blue too, the maker's mark painted over
    X, Y = grid(a); a = a.copy(); h, w = a.shape[:2]; x0, x1, y0, y1 = int(.518 * w), int(.606 * w), int(.488 * h), int(.520 * h); left = a[y0:y1, x0 - 6:x0 - 2].mean(1, keepdims=True); right = a[y0:y1, x1 + 2:x1 + 6].mean(1, keepdims=True); t = np.linspace(0, 1, x1 - x0)[None, :, None]; a[y0:y1, x0:x1] = left * (1 - t) + right * t
    sat = a.max(-1) - a.min(-1); m = (sat < .14) & (lum(a) > .30) & (X > .32) & (X < .68) & (Y < .78) & ~((abs(X - .497) < .010) & (Y > .40)); return recolour(a, m, (.040, .115, .30), .70, 1.3)
def ilkin(a):   # the light waistcoat darkened by years of salt and oil
    X, Y = grid(a); m = (lum(a) > .38) & (X > .28) & (X < .73) & (Y < .755); return recolour(a, m, (.26, .235, .19), .62, 1.25)
def hooded(a): X, Y = grid(a); return (a[..., 0] > a[..., 2] * 1.15) & (lum(a) < .32) & (((X > .31) & (X < .70)) | ((Y > .43) & (Y < .72)))
def mate(a): return recolour(a, hooded(a), (.62, .62, .62), .17, .8)   # grey, so that one tint gives it any colour
JACKET = {'Mate': lambda x, y: (.31 < x < .70 and (y < .985)) and not (x < .42 and y > .84 and x < .30) or .43 < y < .705}   # what goes into the slot Jacket, by the place in the picture
CAST = {'Eli': ('Adults/Male_Adult_07', eli), 'Nigar': ('Adults/Female_Adult_07', nigar), 'Rauf': ('Adults/Male_Adult_17', rauf), 'Ilkin': ('Adults/Male_Adult_05', ilkin), 'Mate': ('Adults/Male_Adult_20', mate)}
def pixels(p): i = bpy.data.images.load(str(p)); w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); return a.reshape(h, w, 4)[::-1]
def image(name, a, data=False): h, w = a.shape[:2]; i = bpy.data.images.new(name, w, h, alpha=a.shape[2] == 4); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; q = np.ones((h, w, 4), np.float32); q[..., :a.shape[2]] = a[::-1]; i.pixels.foreach_set(q.ravel()); i.pack(); return i
def cloth(m, kind, d, pre, dress):
    """One material from the library's pictures: colour, normals, shine. Skin lets light into it, cloth has a weave seen from near"""
    m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N, L = t.nodes.new, t.links.new; out = N('ShaderNodeOutputMaterial'); b = N('ShaderNodeBsdfPrincipled'); L(b.outputs[0], out.inputs[0]); c = pixels(d / f'{pre}_{kind}_color.tga'); im = c[..., :3]
    if kind == 'body' and dress: im = dress(im)
    x = N('ShaderNodeTexImage'); x.image = image(f'{pre}_{kind}_C', im if kind != 'opacity' else np.dstack([im, c[..., 3]])); L(x.outputs[0], b.inputs['Base Color'])
    if kind == 'opacity': L(x.outputs[1], b.inputs['Alpha']); b.inputs['Roughness'].default_value = .45; b.inputs['Specular IOR Level'].default_value = .3; return
    X, Y = grid(im); r, g, bl = im[..., 0], im[..., 1], im[..., 2]; skin = (r > .38) & (r > bl * 1.22) & (r < g * 2.1) & (g > bl * .95)
    skin &= ((Y > .80) & ((X < .27) | (X > .73)) if pre != 'f007' else (Y < .26) & ((X < .18) | (X > .82)) | (abs(X - .5) < .06) & (Y > .44) & (Y < .53)) if kind == 'body' else (Y < .72)
    skin = blur(skin.astype(np.float32), 6); q = N('ShaderNodeTexImage'); q.image = image(f'{pre}_{kind}_Skin', np.repeat(skin[..., None], 3, -1), True); s = pixels(d / f'{pre}_{kind}_specular.tga')[..., :3]; sp = lum(s); eye = ((X - (.185 if pre != 'f007' and pre != 'm022' else .19)) ** 2 < 0) if kind == 'body' else (Y > .64) & (X < .195) & (X > .10) | (np.hypot(X - (.189 if pre == 'm022' else .263), Y - (.716 if pre == 'm022' else .932)) < .061)   # wet are the mouth and the eyeball alone: the cap lies right beside them
    ro = np.clip(.88 - 1.1 * sp, .32, .95) if kind == 'body' else np.clip(.62 - .55 * sp, .30, .8); ro = ro * (1 - skin) + np.clip(.60 - .6 * sp, .36, .62) * skin; hair = blur(((lum(im) < .20) & (Y < .55)).astype(np.float32), 3) if kind == 'head' else 0; ro = ro * (1 - hair) + .80 * hair; ro = np.where(eye, .08, ro); y = N('ShaderNodeTexImage'); y.image = image(f'{pre}_{kind}_R', np.repeat(ro[..., None], 3, -1), True); L(y.outputs[0], b.inputs['Roughness'])
    n = N('ShaderNodeTexImage'); n.image = image(f'{pre}_{kind}_N', pixels(d / f'{pre}_{kind}_normal.tga')[..., :3], True); k = N('ShaderNodeNormalMap'); k.inputs[0].default_value = 1.; L(n.outputs[0], k.inputs[1]); u = N('ShaderNodeTexCoord'); v = N('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 420. if kind == 'head' else 520.; L(u.outputs['UV'], v.inputs[0]); e = N('ShaderNodeBump'); e.inputs['Strength'].default_value = .10; e.inputs['Distance'].default_value = .0006; L(v.outputs[0], e.inputs['Height']); L(k.outputs[0], e.inputs['Normal']); L(e.outputs[0], b.inputs['Normal'])
    b.inputs['Subsurface Radius'].default_value = (1., .35, .18); b.inputs['Subsurface Scale'].default_value = .006; w = N('ShaderNodeMath'); w.operation = 'MULTIPLY'; w.inputs[1].default_value = .30; L(q.outputs[0], w.inputs[0]); L(w.outputs[0], b.inputs['Subsurface Weight'])
    if kind == 'head': z = N('ShaderNodeTexImage'); z.image = image(f'{pre}_head_S', np.repeat((.42 * (1 - hair) + .04 * hair)[..., None], 3, -1), True); L(z.outputs[0], b.inputs['Specular IOR Level'])
    if kind == 'body': b.inputs['Sheen Weight'].default_value = .12; b.inputs['Sheen Roughness'].default_value = .5
def lids(arm, down=.0016):   # the library's eyes are wide open: the upper lids come down a little
    W = arm.matrix_world.to_3x3().inverted()
    for k in 'LR': b = arm.pose.bones[f'Bip01 {k}EyeBlinkTop']; b.matrix = Matrix.Translation(W @ Vector((0, 0, -down))) @ b.matrix
def person(name, round_=1):
    where, dress = CAST[name]; base = SRC / 'Assets/Avatars' / where; old = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=str(base / 'Export' / f'{base.name}.fbx')); new = [o for o in bpy.data.objects if o not in old]; body = next(o for o in new if o.type == 'MESH' and 'hipoly' in o.name); arm = next(o for o in new if o.type == 'ARMATURE')
    for o in new:
        if o not in (body, arm): bpy.data.objects.remove(o)
    pre = body.data.materials[0].name.split('_')[0]
    for m in body.data.materials: cloth(m, m.name.split('.')[0].split('_', 1)[1], base / 'Textures', pre, dress); m.name = f'GX_{name}_{m.name.split("_", 1)[1]}'
    if name in JACKET:   # a slot of its own, that one tint can colour
        k = next(i for i, m in enumerate(body.data.materials) if m.name.endswith('_body')); j = body.data.materials[k].copy(); j.name = f'GX_{name}_Jacket'; body.data.materials.append(j); u = body.data.uv_layers[0].data; n = len(body.data.materials) - 1
        for q in body.data.polygons:
            if q.material_index == k: c = sum((u[l].uv for l in q.loop_indices), Vector((0, 0))) / len(q.loop_indices); q.material_index = n if JACKET[name](c.x % 1, 1 - c.y % 1) else k
    if arm.animation_data: arm.animation_data_clear()
    body.name = name; arm.name = name + '_Bones'
    bpy.context.view_layer.update(); lids(arm)
    if round_: s = body.modifiers.new('Round', 'SUBSURF'); s.levels = 0; s.render_levels = round_; s.boundary_smooth = 'PRESERVE_CORNERS'
    return body, arm
# ---- for the game: the same people on the bones of the engine's mannequin, in its T pose, so that the libraries' clips play on them
BONES = {'pelvis': 'Pelvis', 'spine_01': 'Spine', 'spine_02': 'Spine1', 'spine_03': 'Spine2', 'neck_01': 'Neck', 'Head': 'Head'}
for k, K in (('l', 'L'), ('r', 'R')):
    BONES.update({f'clavicle_{k}': f'{K} Clavicle', f'upperarm_{k}': f'{K} UpperArm', f'lowerarm_{k}': f'{K} Forearm', f'hand_{k}': f'{K} Hand', f'thigh_{k}': f'{K} Thigh', f'calf_{k}': f'{K} Calf', f'foot_{k}': f'{K} Foot', f'ball_{k}': f'{K} Toe0'})
    for f, n in enumerate(('thumb', 'index', 'middle', 'ring', 'pinky')): BONES.update({f'{n}_0{j + 1}_{k}': f'{K} Finger{f}{j or ""}' for j in range(3)})
def between(a, b): return a.normalized().rotation_difference(b.normalized()).to_matrix()
def square(a, b): a = a.normalized(); b = (b - a * b.dot(a)).normalized(); return Matrix((a, b, a.cross(b))).transposed()
def on_mannequin(name, body, arm):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(ROOT / 'Art/third_party/quaternius/UAL2.glb')); new = [o for o in bpy.data.objects if o not in old]; rig = next(o for o in new if o.type == 'ARMATURE'); [bpy.data.objects.remove(o) for o in new if o is not rig]; bpy.context.view_layer.update(); W = arm.matrix_world
    J = {u: W @ arm.data.bones['Bip01 ' + b].head_local for u, b in BONES.items()}; T = {b.name: b.head_local.copy() for b in rig.data.bones}; up = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}; R, P, twist = {}, {}, {}
    nxt = {'pelvis': 'spine_01', 'spine_01': 'spine_02', 'spine_02': 'spine_03', 'spine_03': 'neck_01', 'neck_01': 'Head', **{f'{a}_{k}': f'{b}_{k}' for k in 'lr' for a, b in (('clavicle', 'upperarm'), ('upperarm', 'lowerarm'), ('lowerarm', 'hand'), ('thigh', 'calf'), ('calf', 'foot'), ('foot', 'ball'), *((f'{f}_0{i}', f'{f}_0{i + 1}') for f in ('thumb', 'index', 'middle', 'ring', 'pinky') for i in (1, 2)))}}
    for u in [b.name for b in rig.data.bones]:   # parents come first
        if u not in BONES: continue
        p = up[u]; P[u] = J[u] if p not in R else P[p] + R[p] @ (J[u] - J[p]); Q = R.get(p, Matrix.Identity(3))
        if u.startswith('hand'): k = u[-1]; R[u] = square(T['middle_01_' + k] - T[u], T['pinky_01_' + k] - T['index_01_' + k]) @ square(J['middle_01_' + k] - J[u], J['pinky_01_' + k] - J['index_01_' + k]).transposed()
        elif u in nxt and not u.startswith(('spine', 'pelvis', 'neck', 'foot')): v = Q @ (J[nxt[u]] - J[u]); R[u] = between(v, T[nxt[u]] - T[u]) @ Q
        else: R[u] = Q
    n = len(body.data.vertices); X = np.empty(n * 3, np.float32); body.data.vertices.foreach_get('co', X); M = np.array(body.matrix_world); X = X.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; names = {g.index: g.name for g in body.vertex_groups}; back = {'Bip01 ' + b: u for u, b in BONES.items()}; out = np.zeros_like(X); sets = []
    for k in 'lr':   # how much the hand turns about the forearm: shared out along it
        ax = (T['hand_' + k] - T['lowerarm_' + k]).normalized(); q = (R['hand_' + k] @ R['lowerarm_' + k].transposed()).to_quaternion(); twist[k] = (2 * math.atan2(Vector((q.x, q.y, q.z)).dot(ax), q.w) + math.pi) % (2 * math.pi) - math.pi
    for v in body.data.vertices:
        w = {}
        for g in v.groups: u = back.get(names[g.group], 'Head'); w[u] = w.get(u, 0) + g.weight
        t = sum(w.values()) or 1; x = Vector(X[v.index]); y = Vector()
        for u, q in w.items():
            r = R[u]
            if u.startswith('lowerarm'): k = u[-1]; a = J[u]; d = J['hand_' + k] - a; along = min(1, max(0, (x - a).dot(d) / d.length_squared)); r = Matrix.Rotation(twist[k] * along, 3, (T['hand_' + k] - T[u]).normalized()) @ r
            y += (P[u] + r @ (x - J[u])) * (q / t)
        out[v.index] = y; sets.append({u: q / t for u, q in w.items()})
    me = body.data; low = out[:, 2].min(); out[:, 2] -= low; me.vertices.foreach_set('co', out.ravel()); body.parent = None; body.matrix_world = Matrix(); body.modifiers.clear(); body.vertex_groups.clear(); me.update(); G = {}
    if 'custom_normal' in me.attributes: me.attributes.remove(me.attributes['custom_normal'])
    for i, w in enumerate(sets):
        for u, q in sorted(w.items(), key=lambda e: -e[1])[:4]: G.setdefault(u, body.vertex_groups.new(name=u) if u not in G else G[u]).add([i], q, 'REPLACE')
    bpy.context.view_layer.objects.active = rig; rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); E = rig.data.edit_bones
    for b in E: b.use_connect = False
    for u, p in P.items(): b = E[u]; d = b.tail - b.head; b.head = p - Vector((0, 0, low)); b.tail = b.head + d
    for b in E:
        if 'leaf' in b.name: d = b.tail - b.head; b.head = b.parent.head + (b.parent.tail - b.parent.head).normalized() * (T[b.name] - T[b.parent.name]).length * .85; b.tail = b.head + d
    bpy.ops.object.mode_set(mode='OBJECT'); m = body.modifiers.new('Bones', 'ARMATURE'); m.object = rig; body.parent = rig; bpy.data.objects.remove(arm); return rig
def pack(name, body):   # one glTF material for each part: colour, normals, roughness
    for m in body.data.materials:
        t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); keep = {n.image.name.rsplit('_', 1)[1][0]: n for n in t.nodes if n.type == 'TEX_IMAGE'}; k = next((n for n in t.nodes if n.type == 'NORMAL_MAP'), None)
        if k: [t.links.remove(l) for l in list(b.inputs['Normal'].links)]; t.links.new(k.outputs[0], b.inputs['Normal'])
        for s in ('Subsurface Weight', 'Specular IOR Level'): [t.links.remove(l) for l in list(b.inputs[s].links)]; b.inputs[s].default_value = 0 if 'Sub' in s else .5
        b.inputs['Sheen Weight'].default_value = 0
        for n in keep.values():   # small files: a picture without holes goes as JPEG
            if n.image.name.split('.')[0].endswith('opacity_C') or n.image.file_format == 'JPEG': continue
            i = n.image; q = Path(tempfile.gettempdir()) / f'{i.name}.jpg'; data = i.colorspace_settings.name; i.filepath_raw = str(q); i.file_format = 'JPEG'; i.save(quality=94); i.unpack(method='REMOVE') if i.packed_file else None; i.source = 'FILE'; i.filepath = str(q); i.reload(); i.colorspace_settings.name = data
if __name__ == '__main__':
    for name in [a for a in ARGS if a in CAST] or list(CAST):
        bpy.ops.wm.read_factory_settings(use_empty=True); body, arm = person(name); (ROOT / 'Art/film').mkdir(exist_ok=True); bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / f'Art/film/People{name}.blend'), compress=True)
        rig = on_mannequin(name, body, arm); pack(name, body); rig.animation_data_clear(); [bpy.data.actions.remove(a) for a in list(bpy.data.actions)] if '--clip' not in ARGS else None; bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); rig.select_set(True); d = ROOT / 'Art/genesis/people'; d.mkdir(exist_ok=True); rig.name = f'GX_{name}_Rig'; body.name = f'GX_{name}'
        bpy.ops.export_scene.gltf(filepath=str(d / f'GX_{name}.glb'), export_format='GLB', use_selection=True, export_animations=False, export_image_format='AUTO', export_yup=True); print('made', name, sum(len(p.vertices) - 2 for p in body.data.polygons), 'triangles', flush=True)
