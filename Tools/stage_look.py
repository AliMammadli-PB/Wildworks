"""What the game will show of a stage, before the game has it: puts the exported models, the lamps and the reel together again (Content/Genesis/Stages/<stage>.json and .reel, Art/genesis/room, Art/genesis/stages) and
takes pictures through his eyes with Blender. What is wrong here is wrong in the export; the light is only near to the game's.
  python3 Tools/stage_look.py <stage> <folder for the pictures> <act>:<second>[:<right>[:<up>]] [...] [w=640] [s=16] [lens=<degrees>] [skin=0]    [round=<body>,<degrees>,<metres off>,<metres up>: seen from there] [torch=<watts>]    (needs bpy; right, up: degrees the mouse has turned his eyes)"""
import json, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, str(Path(__file__).resolve().parent)); import reel
stage, out, *more = sys.argv[1:]; ROOT = Path(__file__).resolve().parents[1]; ROOM = ROOT / 'Art/genesis/room'; OWN = ROOT / 'Art/genesis/stages' / stage; J = json.loads((ROOT / f'Content/Genesis/Stages/{stage}.json').read_text(encoding='utf-8')); A = reel.read(ROOT / f'Content/Genesis/Stages/{stage}.reel')
opt = lambda k, d: int(next((m[len(k) + 1:] for m in more if m.startswith(k + '=')), d)); shots = [m.split(':') for m in more if ':' in m]; D, C = bpy.data, bpy.context; bpy.ops.wm.read_factory_settings(use_empty=True); S = C.scene; Path(out).mkdir(parents=True, exist_ok=True)
def bring(f): old = set(D.objects); bpy.ops.import_scene.gltf(filepath=str(f)); C.view_layer.update(); return [o for o in D.objects if o not in old and 'Icosphere' not in o.name]
models, lost = {}, []
def piece(n):   # a mesh of the room's set by its name
    if n not in models:
        f = next((f for f in (ROOM / f'{n}.glb', OWN / f'{n}.glb', ROOM.parent / 'found' / f"{n.split('/')[-1].split('.')[0]}.glb") if f.exists()), None) or next((f for f in [*sorted(ROOM.glob('GX_*.glb')), *sorted(OWN.parent.glob('*/GX_*.glb'))] if n.startswith(f.stem)), None)
        new = bring(f) if f else []; ms = [o for o in new if o.type == 'MESH']
        for o in ms: models[n if len(ms) == 1 or n.startswith('/') else o.name] = o; o['at'] = [v for r in o.matrix_world for v in r]
        for o in new: o.hide_render = True
    return models.get(n)
if opt('night', 0): J['puts'] += [['GX_RoomNight', 0, 0, 0, 0]]   # the sea and the sky, as the game puts them there
if opt('ground', 0): J['puts'] = [['GX_RoomGround', *q[1:]] if q[0] == 'GX_RoomShell_Ground1' else q for q in J['puts']]
for n, x, y, z, yaw in J['puts']:
    m = piece(n)
    if not m: lost.append(n); continue
    o = D.objects.new(n, m.data); S.collection.objects.link(o); a = m['at']; o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix([a[i:i + 4] for i in range(0, 16, 4)])
print('no model here for', sorted(set(lost)))
lamps = []
for i, (x, y, z, watt, k, size, a, b, c, reach, stays, shines, *new) in enumerate(J['lamps']):
    cone, soft, whom, *tint = (*new, 0, 0, '', 1, 1, 1)[:6] if new else (0, 0, '', 1, 1, 1); way = a or b or c
    l = D.lights.new(f'L{i}', 'SPOT' if cone else 'AREA' if way else 'POINT'); l.energy = watt; o = D.objects.new(f'L{i}', l); S.collection.objects.link(o); o.location = x, y, z; o.visible_glossy = bool(shines); lamps.append((o, whom, watt))
    if way: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((a, b, c)).to_track_quat('-Z', 'Y')
    if l.type == 'AREA': l.size = size
    else: l.shadow_soft_size = size
    if cone: l.spot_size, l.spot_blend = math.radians(cone), soft
    if k > 0: l.use_temperature = True; l.temperature = k
    else: l.color = (1, .05, .02) if k < -1 else (.12, 1, .25) if k < 0 else tint
def rows(T, Q, Z):   # (bones) in centimetres of Unreal to matrices in Blender's space
    x, y, z, w = Q.T; R_ = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)
    M = np.tile(np.eye(4), (len(T), 1, 1)); M[:, :3, :3] = R_ * Z[:, None, None]; M[:, :3, 3] = T / 100; return reel.SWAP @ M @ reel.SWAP
class Body:
    def __init__(s, name, of, acts):
        f = OWN / 'Props.glb' if name == 'Things' and (OWN / 'Props.glb').exists() else ROOM / ('RoomProps.glb' if name == 'Things' else f'{name}.glb'); s.name, s.acts, s.of = name, acts, A[of]; _, s.up, rest = reel.bones(f); s.rest = np.array([reel.CONV.T @ m @ reel.CONV for m in rest]); new = bring(f); s.rig = next(o for o in new if o.type == 'ARMATURE'); s.mesh = [o for o in new if o.type == 'MESH']; s.all = s.mesh; s.now = None
        if name.endswith('Shade'):
            for o in s.mesh: o.visible_camera = False
    def pose(s, act, sec, round_=0.):   # round_: how far his body has turned with his eyes (GenesisRoom.cpp)
        names, _, acts = s.of; here = act in acts and (not s.acts or act in s.acts); [setattr(o, 'hide_render', not here) for o in s.mesh]; s.now = None
        if not here: return
        T, Q, Z, shapes = acts[act]
        if round_ and f'{act}_Side' in acts: T2, Q2, Z2, _ = acts[f'{act}_Side']; T, Z, Q = T * (1 - round_) + T2 * round_, Z * (1 - round_) + Z2 * round_, Q * (1 - round_) + Q2 * round_ * np.where((Q * Q2).sum(-1, keepdims=True) < 0, -1, 1)
        x = min(max(sec * 30, 0), len(T) - 1); i, j = int(x), min(int(x) + 1, len(T) - 1); t = x - i; q = Q[i] * (1 - t) + Q[j] * t * np.where((Q[i] * Q[j]).sum(-1, keepdims=True) < 0, -1, 1); q /= np.linalg.norm(q, axis=1, keepdims=True); L = rows(T[i] * (1 - t) + T[j] * t, q, Z[i] * (1 - t) + Z[j] * t); G = np.zeros((len(names), 4, 4))
        for b, u in enumerate(s.up): G[b] = reel.CONV.T @ L[b] @ reel.CONV if u < 0 else G[u] @ (reel.CONV.T @ L[b] @ reel.CONV)
        s.now = dict(zip(names, G)); bones = s.rig.data.bones; R0 = {n: np.array(bones[n].matrix_local) for n in names}; P = {n: G[b] @ np.linalg.inv(s.rest[b]) @ R0[n] for b, n in enumerate(names)}
        for n in names: u = bones[n].parent; pb = s.rig.pose.bones[n]; l0, l1 = (np.linalg.inv(R0[u.name]) @ R0[n], np.linalg.inv(P[u.name]) @ P[n]) if u else (R0[n], P[n]); pb.matrix_basis = Matrix((np.linalg.inv(l0) @ l1).tolist())
        for o in s.mesh:
            for k in o.data.shape_keys.key_blocks[1:] if o.data.shape_keys else (): v = shapes.get(k.name); k.slider_min, k.slider_max = -5, 5; k.value = float(v[i] * (1 - t) + v[j] * t) if v is not None else 0
            K = o.data.shape_keys.key_blocks if o.data.shape_keys else {}
            if 'lookD' in K and 'blinkL' in K:   # WWLid in Source/Wildworks/GenesisRoom.cpp
                for k in ('blinkL', 'blinkR'): down = min(max(K['lookD'].value, 0), 1); low = .75 * math.tanh(1.25 * down / .75); K[k].value = low + (1 + .2 * down - low) * K[k].value - 1.25 * down
bodies = [Body(n, n, None) for n in A] + [Body(n, of, acts) for n, of, *rest in J.get('worn', []) for acts in [rest[0] if rest else None]] + [Body('NigarHair', 'NigarHere', None) for _ in [0] if 'NigarHere' in A and 'NigarHair' not in A]   # a reel that Tools/drape.py has not seen yet
for o in (o for b in bodies if b.name == 'NigarHair' for o in b.mesh): o.data.attributes.remove(o.data.attributes['custom_normal'])   # there they are the way of each hair
for o in (o for b in bodies for o in b.mesh):   # as LIKE in Tools/room_import.py
    for g in o.material_slots:
        if g.material and g.material.name.split('.')[0] == 'GX_Nigar_buynuz': g.material = next(q.material for q in o.material_slots if q.material.name.split('.')[0] == 'GX_Nigar_goz')
for o, whom, _ in lamps:   # one that lights nobody else
    if whom: c = D.collections.new(whom); [c.objects.link(m) for b in bodies if b.name.startswith(whom) for m in b.mesh]; o.light_linking.receiver_collection = c
if opt('skin', 1):   # skin as the game has it (Tools/skin_maps.py, M_RoomSkin): light goes into it, lips and eyes are wet, and it has pores
    for b in bodies:
        for o in b.mesh:
            for g in o.material_slots:
                f = ROOM / f'skin/{b.name}_{g.material.name.split(".")[0]}.png' if g.material else None
                if not f or not f.exists(): continue
                t = g.material.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); new = lambda k, **kw: [n := t.nodes.new(f'ShaderNode{k}'), [setattr(n, a, v) for a, v in kw.items()]][0]
                i, q = new('TexImage', image=D.images.load(str(f))), new('SeparateColor'); i.image.colorspace_settings.name = 'Non-Color'; t.links.new(i.outputs[0], q.inputs[0])
                for k, n in ((0, 'Subsurface Weight'), (1, 'Roughness'), (2, 'Specular IOR Level')): t.links.new(q.outputs[k], p.inputs[n])
                p.inputs['Subsurface Radius'].default_value = 1, .30, .18; p.inputs['Subsurface Scale'].default_value = .0018; p.subsurface_method = 'BURLEY'
                if f.with_name(f'{f.stem}_N.png').exists() or f.stem.endswith('_goz') or not p.inputs['Normal'].links: continue
                old = p.inputs['Normal'].links[0].from_node.inputs['Color'].links[0]; uv, by, d, x = new('UVMap'), new('VectorMath', operation='SCALE'), new('TexImage', image=D.images.load(str(ROOM / 'skin/GX_Pores.png'), check_existing=True)), new('MixRGB', blend_type='LINEAR_LIGHT'); d.image.colorspace_settings.name = 'Non-Color'
                by.inputs['Scale'].default_value = 17; x.inputs[0].default_value = .22; t.links.new(uv.outputs[0], by.inputs[0]); t.links.new(by.outputs[0], d.inputs[0]); t.links.new(old.from_socket, x.inputs[1]); t.links.new(d.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], old.to_socket)
for m in D.materials:   # who has them painted wears those (Tools/face_in.py)
    for n in m.node_tree.nodes if m.node_tree else ():
        if n.type == 'TEX_IMAGE' and n.image and n.image.name[-2:] in ('_C', '_N') and (f := next(iter(ROOM.glob(f'skin/*_{n.image.name}.png')), None)): c = n.image.colorspace_settings.name; n.image = D.images.load(str(f), check_existing=True); n.image.colorspace_settings.name = c
for m in D.materials:   # glass, as the game will have it: nearly nothing to see
    if m.name.split('.')[0].split('_')[-1] in ('Pane', 'Glass', 'KettleGlass', 'Frost', 'yas') and m.node_tree:
        t = m.node_tree; t.nodes.clear(); o, a, b, c, f = (t.nodes.new(f'ShaderNode{k}') for k in ('OutputMaterial', 'MixShader', 'BsdfTransparent', 'BsdfGlossy', 'Fresnel')); c.inputs['Roughness'].default_value = .03; t.links.new(f.outputs[0], a.inputs[0]); t.links.new(b.outputs[0], a.inputs[1]); t.links.new(c.outputs[0], a.inputs[2]); t.links.new(a.outputs[0], o.inputs[0])
for m in D.materials:   # steam: only light in the air
    if m.name.split('.')[0].endswith(('_Steam', '_Beam', '_Veil', '_Layer')) and m.node_tree:
        t = m.node_tree; o, p, a, e = t.nodes['Material Output'], next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), t.nodes.new('ShaderNodeAddShader'), t.nodes.new('ShaderNodeBsdfTransparent'); p.inputs['Alpha'].default_value = 1; l = o.inputs[0].links[0].from_socket; t.links.new(l, a.inputs[0]); t.links.new(e.outputs[0], a.inputs[1]); t.links.new(a.outputs[0], o.inputs[0]); p.inputs['Specular IOR Level'].default_value = 0
for m in D.materials:   # the lighthouse's beam: thin at its edges, weaker the farther (BEAM in room_import.py)
    if m.name.split('.')[0].endswith('_Beam') and m.node_tree:
        t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); f, u, x, c = (t.nodes.new(f'ShaderNode{k}') for k in ('LayerWeight', 'UVMap', 'SeparateXYZ', 'CombineColor')); f.inputs[0].default_value = .5; t.links.new(u.outputs[0], x.inputs[0])
        def do(op, a, b): n = t.nodes.new('ShaderNodeMath'); n.operation = op; [t.links.new(v, n.inputs[i]) if hasattr(v, 'links') else setattr(n.inputs[i], 'default_value', v) for i, v in enumerate((a, b))]; return n.outputs[0]
        y = do('MULTIPLY', do('MULTIPLY', do('POWER', do('SUBTRACT', 1., f.outputs[1]), .45), do('POWER', do('SUBTRACT', 1., x.outputs[1]), 1.5)), .85); e = p.inputs['Emission Color'].default_value[:]
        for i in range(3): t.links.new(do('MULTIPLY', y, e[i]), c.inputs[i])
        t.links.new(c.outputs[0], p.inputs['Emission Color'])
glow = {}   # what shines by itself, at its brightest
for m in D.materials:
    n = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None
    if n: glow.setdefault(m.name.split('.')[0], []).append((n.inputs['Emission Strength'], n.inputs['Emission Strength'].default_value))
def shine(act, sec):   # the lamps and what shines, as the things' shapes say
    acts = A['Things'][2] if 'Things' in A else {}; _, _, _, v = acts.get(act, (0, 0, 0, {})); at = lambda x: float(np.interp(sec * 30, np.arange(len(x)), x)); now = next(b.now for b in bodies if b.name == 'Things')
    for i, (o, _, watt) in enumerate(lamps):
        o.data.energy = watt * (at(v[f'_lamp{i}']) if f'_lamp{i}' in v else 1)
        if f'lamp{i}' in now: p, q = now[f'lamp{i}'][:3, 3], now[f'lampto{i}'][:3, 3]; o.location = p; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(q - p).to_track_quat('-Z', 'Y')
    for k, x in v.items():
        if k.startswith('_glow_'):
            for s, full in (y for n, ys in glow.items() if n.endswith(k[6:]) or k == '_glow_bulb' and n.endswith('Bulb') or k == '_glow_led' and (n.endswith('Dots') or n[-3:-1] in ('D0', 'D1', 'D2', 'D3')) for y in ys): s.default_value = full * at(x)
    S.view_settings.exposure = (at(v['_ev']) if '_ev' in v else J['ev']) + 5.9 + .75   # his eyes open in the dark
cam = D.cameras.new('eye'); eye = D.objects.new('eye', cam); S.collection.objects.link(eye); S.camera = eye; cam.sensor_width = 36; cam.lens = 18 / math.tan(math.radians(J['lens'] / 2)); cam.clip_start = .02; eye.rotation_mode = 'QUATERNION'
r = S.render; r.engine = 'CYCLES'; S.cycles.samples, S.cycles.use_denoising = opt('s', 16), True; r.resolution_x, r.resolution_y = opt('w', 640), opt('w', 640) * 9 // 16; r.image_settings.file_format = 'JPEG'; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.view_settings.exposure = J['ev'] + 5.9 + .75; S.view_settings.use_white_balance = True; S.view_settings.white_balance_temperature = J['white']; r.use_persistent_data = True
for act, sec, *turn in shots:
    right, high = (*map(float, turn), 0., 0.)[:2]
    round_ = min(1., max(0., (right - 10) / 40)) if act in J.get('free', ()) else 0.; round_ *= round_ * (3 - 2 * round_); [b.pose(act, float(sec), round_) for b in bodies]; shine(act, float(sec)); x = (A['Things'][2].get(act, (0, 0, 0, {}))[3] if 'Things' in A else {}).get('_lens'); cam.lens = 18 / math.tan(math.radians(float(x[min(round(float(sec) * 30), len(x) - 1)]) if x is not None else J['lens']) / 2);
    for b in bodies:   # seen from beside he has a face, and that throws its own shadow
        if b.name.endswith('Shade') and act in J.get('outside', ()): [setattr(o, 'hide_render', True) for o in b.mesh]
    T = next(b.now for b in bodies if b.name == 'Things'); e, to, up = (T[k][:3, 3] for k in ('eye', 'eyeto', 'eyeup')); z = Vector(e - to).normalized(); x = Vector(up - e).cross(z).normalized(); eye.rotation_quaternion = Matrix((x, z.cross(x), z)).transposed().to_quaternion(); eye.location = e
    if turn: w = to - e; yaw, pitch = math.atan2(w[1], w[0]) - math.radians(right), math.asin(w[2] / np.linalg.norm(w)) + math.radians(high); eye.rotation_quaternion = Vector((math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch))).to_track_quat('-Z', 'Y')
    for whom, turned, off, high, *at in [m[6:].split(',') for m in more if m.startswith('round=')]:   # not through his eyes: round one of the bodies, whose breast it looks at, or the bone named last
        m = next(b.now for b in bodies if b.name == whom)[at[0] if at else 'spine_02'][:3, 3]; w = math.radians(float(turned)); eye.location = (m[0] + math.cos(w) * float(off), m[1] + math.sin(w) * float(off), m[2] + float(high)); eye.rotation_quaternion = (Vector(m) - eye.location).to_track_quat('-Z', 'Y')
    if opt('lens', 0): cam.lens = 18 / math.tan(math.radians(opt('lens', 0) / 2))
    if opt('torch', 0):   # a lamp at the eye, to look at a body in the dark
        t = D.objects.get('torch') or D.objects.new('torch', D.lights.new('torch', 'POINT')); t.data.energy = opt('torch', 0); t.data.shadow_soft_size = .1; t.location = eye.location + Vector((0, 0, .25)); t.name in S.collection.objects or S.collection.objects.link(t)
    r.filepath = str(Path(out).resolve() / f"{stage}_{'_'.join([act, sec, *turn])}.jpg"); bpy.ops.render.render(write_still=True); print(r.filepath, [b.name for b in bodies if b.now], flush=True)
