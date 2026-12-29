"""Any scene of the story that was moved in Blender (design: otaq-oyun/insanlar/sehne-<n>; the rules such a file keeps: SEHNE-BLEND.md) to a stage the game plays (FGXRoom), beside the first one's Tools/room_acts.py.
Art/genesis/stages/<stage>/scene.json, by hand, says what cannot be read out of the film:
  {"cast": ["NigarHere", ...],                                  bodies of Art/genesis/room that are in it
   "acts": {"Come": {"from": 24, "to": 33}, "Still_Loop": {"sway": [6.5, 9.8, 6]}},   seconds of the film; sway: there and back softly, so many seconds long, a wait without a seam
   "sounds": [["door_latch", 24.3, 0.5, "leaf"]],               sound, second of the film, how loud, from which bone (a thing's name, eye, or NigarHere.ball_l)
   "lit": 20, "ev": 0, "clock": 1329, "night": true, "reach": 9, "stays": ["RadioLamp"], "own": ["radio"]}   when its lamps are read; how much brighter than the film; white: which lamp is white, if not as in the film; own: a thing whose model is taken from the film though it says gx
Out of the film come: Props.glb, a bone for every thing of THINGS and every part of one that moves by itself, and his eyes; GX_<stage>.glb, what stands still in SET and is no model of the room; stage.json (where all stands, the lamps),
acts.json and Content/Genesis/Stages/<stage>.reel. Then Tools/room_set.py writes the stage's own file, and Tools/room_import.py brings the models in.
  python3 Tools/stage_acts.py <scene.blend> <stage> <scratch folder> [tell] [set] [props] [acts]    (needs bpy; tell: only says what is in the film; no word: the other three)"""
import json, math, re, sys
import numpy as np
from pathlib import Path
FILES = Path('/mnt/project-files/design/otaq-oyun/files'); HERE = Path(__file__).resolve().parent; FILM, STAGE, TMP, *DO = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), *sys.argv[4:]
sys.path.insert(0, str(HERE)); sys.argv = ['room_acts.py', str(FILM), str(FILES), str(TMP)]
import bpy, reel
import room_acts as R
from mathutils import Matrix
from scipy.spatial import cKDTree
D, C, FPS, ROOM = bpy.data, bpy.context, R.FPS, R.OUT; OUT = R.ROOT / 'Art/genesis/stages' / STAGE; MOST = 2048
COLD = {'Clock': -2, 'RadioLamp': -1}; STAYS = ('RadioLamp', 'Fire', 'Bounce.003')   # as in room_set.py: red and green, by no temperature; what burns without the generator
word = lambda s: re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_'); base = lambda s: re.sub(r'\.\d{3}$', '', s)
def film(): bpy.ops.wm.open_mainfile(filepath=str(FILM)); C.scene.frame_set(C.scene.frame_start)
def told(): return json.loads((OUT / 'scene.json').read_text(encoding='utf-8'))
def kin(o): return [o, *o.children_recursive]
def tops(name):
    c = D.collections.get(name); mine = set(c.all_objects) if c else set(); return [o for o in c.all_objects if o.parent not in mine] if c else []
def moves(o):   # by itself
    c = R.curves(o); return any(np.ptp(v) > 1e-5 for (p, _), v in c.items() if p in ('location', 'rotation_quaternion', 'rotation_euler', 'scale', 'hide_render')) or any(not k.mute for k in o.constraints)
def limbs():   # bone: the object it goes with
    out = {}
    for t in tops('THINGS'):
        for o in kin(t):
            if o.type in ('LIGHT', 'CAMERA') or o is not t and not moves(o): continue
            n = word(o.name); assert n not in out, f'two things are called {n}'; out[n] = o
    return out
def seen(o, n):   # at which pictures it is there: itself, or, when it only holds others, any of them
    def one(x): v = R.curves(x).get(('hide_render', 0)); return np.full(n, not x.hide_render) if v is None else v < .5
    if o.type != 'EMPTY': return one(o)
    all_ = [one(x) for x in o.children_recursive if x.type in ('MESH', 'CURVE')]; return np.any(all_, 0) if all_ else np.ones(n, bool)

# ---- models
def simple(m):   # its pictures go straight into its shader: the file can hold it as it is
    ok = {'BSDF_PRINCIPLED', 'OUTPUT_MATERIAL', 'TEX_IMAGE', 'NORMAL_MAP', 'SEPARATE_COLOR', 'UVMAP'}; t = m.node_tree; out = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None); todo, all_ = [out], set()
    while todo:
        n = todo.pop()
        if n is None or n in all_: continue
        all_.add(n); todo += [l.from_node for i in n.inputs for l in i.links]
    return {n.type for n in all_} <= ok
CLEAR = ('Glass', 'KettleGlass', 'Pane', 'Drop', 'Water', 'Tea', 'Stream')   # room_import.py has materials of its own for these
def mesh(o):   # as it looks with all its modifiers, and the shapes it can take: a new object in the world's place
    keys = [k.name for k in o.data.shape_keys.key_blocks][1:] if o.type == 'MESH' and o.data.shape_keys else []
    if o.type == 'MESH' and o.data.shape_keys: o.data.shape_keys.animation_data_clear(); [setattr(o.data.shape_keys.key_blocks[k], 'value', 0) for k in keys]
    see = lambda: (o.update_tag(), C.view_layer.update(), o.evaluated_get(C.evaluated_depsgraph_get()))[2]; me = D.meshes.new_from_object(see(), preserve_all_data_layers=True, depsgraph=C.evaluated_depsgraph_get()); at = R.corners(me); shapes = {}
    for k in keys:
        b = o.data.shape_keys.key_blocks[k]; b.slider_max = max(1, b.slider_max); b.value = 1; p = R.solid(o, (see(), C.evaluated_depsgraph_get())[1]).astype(float); b.value = 0
        assert len(p) == len(at), f'{o.name}: its shape {k} changes how many points it has'
        if np.linalg.norm(p - at, axis=1).max() > 1e-5: shapes[k] = p
    n = D.objects.new(f'{o.name} game', me); C.scene.collection.objects.link(n); W = np.array(o.matrix_world); put = lambda p: (p @ W[:3, :3].T + W[:3, 3]).astype(np.float32).ravel()
    if shapes:
        n.shape_key_add(name='Basis', from_mix=False)
        for k, p in shapes.items(): n.shape_key_add(name=f'{word(o.name)}_{word(k)}', from_mix=False).data.foreach_set('co', put(p))
        n.data.shape_keys.key_blocks['Basis'].data.foreach_set('co', put(at)); me.vertices.foreach_set('co', put(at))
    else: me.transform(o.matrix_world)
    if np.linalg.det(W[:3, :3]) < 0: me.flip_normals()
    return n
def paint(n):   # every slot gets a material the file can hold; those painted by a formula become pictures
    me = n.data
    if not me.materials: me.materials.append(D.materials.get('Plain') or R.material('Plain', flat=(.5, .5, .5)))
    if not me.uv_layers:
        bpy.ops.object.select_all(action='DESELECT'); n.select_set(True); C.view_layer.objects.active = n; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.01); bpy.ops.object.mode_set(mode='OBJECT')
    if all(m is None or simple(m) or base(m.name).split('_')[-1] in CLEAR for m in me.materials): return
    side = max(n.dimensions); z = 256 if side < .12 else 512 if side < .5 else 1024 if side < 2.5 else MOST; [R.SIZE.setdefault(base(m.name), z) for m in me.materials if m]
    big = {i: tuple(i.size) for i in D.images}; made = R.bake(n)
    for k, m in enumerate(made):
        if m: m.name = f'{word(n.name.split(" game")[0])}_{base(m.name)}'; me.materials[k] = m
    for u in [u.name for u in me.uv_layers if u.name != 'Game']: me.uv_layers.remove(me.uv_layers[u])
    if 'Game' in me.uv_layers: me.uv_layers['Game'].name = 'UVMap'
def points(o): p = R.corners(o.data); W = np.array(o.matrix_world); return p @ W[:3, :3].T + W[:3, 3]
def model(name, o):   # one of the room's own models as it lies on o: its meshes, and where its zero comes to stand. The film's thing says where: its own zero may lie elsewhere, or be turned
    f = next((p for p in (ROOM / f'{name}.glb', FILES / f'{name}.glb') if p.exists() and p.stat().st_size > 1000), None)
    if not f: return None
    old = set(D.objects); bpy.ops.import_scene.gltf(filepath=str(f)); C.view_layer.update(); new = [x for x in D.objects if x not in old]; its = [x for x in new if x.type == 'MESH' and 'Icosphere' not in x.name]; M = Matrix.Translation(o.matrix_world.translation) @ o.matrix_world.to_quaternion().to_matrix().to_4x4()
    dg, back, rng = C.evaluated_depsgraph_get(), np.linalg.inv(np.array(M)), np.random.default_rng(1); far, best = 9., None; there = np.concatenate([points(x) for x in its]); tree = cKDTree(there[rng.permutation(len(there))[:60000]])
    ps = [R.solid(x, dg).astype(float) @ np.array(x.matrix_world)[:3, :3].T + np.array(x.matrix_world)[:3, 3] for x in kin(o) if x.type == 'MESH' and not x.hide_render and len(x.evaluated_get(dg).data.vertices)]; p = np.concatenate([q[rng.permutation(len(q))[:400]] for q in ps]); p = p @ back[:3, :3].T + back[:3, 3]
    for yaw in (0, 180, 90, 270):
        q = p @ R.Z3(-math.radians(yaw)).T
        for go in (np.zeros(3), there.min(0) - q.min(0), there.max(0) - q.max(0), (there.min(0) + there.max(0) - q.min(0) - q.max(0)) / 2):
            d = float(np.mean(np.minimum(tree.query(q + go)[0], .05)))
            if d < far - .0005: far, best = d, (yaw, go)
    yaw, go = best; M = M @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Translation((-go).tolist()); print('  ', o.name, 'is', name, f'within {far * 1000:.1f} mm', f'turned {yaw}, its zero {np.round(-go, 3).tolist()} away' if yaw or np.abs(go).max() > .002 else '', '' if far < .008 else 'DOES NOT LOOK LIKE IT', flush=True); out = []
    for x in its: me = x.data.copy(); me.transform(M @ x.matrix_world); n = D.objects.new(f'{name} game', me); C.scene.collection.objects.link(n); out.append(n)
    D.batch_remove(new); return (out, M) if far < .008 else None
def only(roots, *more):   # the rest of the film would only slow this down
    keep = {x for o in roots for x in kin(o)} | set(more)
    for o in list(keep):
        while o.parent: o = o.parent; keep.add(o)
    D.batch_remove([o for o in D.objects if o not in keep])
def tidy(made):   # one material and one picture of each kind, by names without a dot, no picture larger than MOST
    first = {}
    for n in made:
        for k, m in enumerate(n.data.materials):
            if not m: n.data.materials[k] = m = D.materials.get('Plain') or R.material('Plain', flat=(.5, .5, .5))
            b = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None); key = (base(m.name), tuple(sorted((base(x.image.name), *x.image.size) for x in m.node_tree.nodes if x.type == 'TEX_IMAGE' and x.image)), tuple(round(v, 3) for v in b.inputs['Base Color'].default_value) if b else ())
            n.data.materials[k] = first.setdefault(key, m)
    used = {m for n in made for m in n.data.materials}; pics = {x.image for m in used for x in m.node_tree.nodes if x.type == 'TEX_IMAGE' and x.image}; names = {}
    for kind in (used, pics):
        for x in sorted(kind, key=lambda x: x.name): x.name = f'film {x.name}'
        for x in sorted(kind, key=lambda x: x.name):
            w = re.sub(r'[^A-Za-z0-9_]+', '_', base(x.name.removeprefix('film '))); names[w] = names.get(w, 0) + 1; x.name = w if names[w] == 1 else (f'{names[w]}_{w}' if kind is used else f'{w}_{names[w]}')   # the last word of a material's name says what it is
    for i in pics:
        if max(i.size) > MOST: i.scale(*(max(1, round(s * MOST / max(i.size))) for s in i.size)); i.pack()
    return bool({m for m in used if any(l.to_socket.name == 'Alpha' for l in m.node_tree.links)})
def ship(what, f, cut, **more):
    bpy.ops.object.select_all(action='DESELECT')
    for x in what: x.hide_set(False); x.hide_viewport = x.hide_render = False; x.select_set(True)
    for i in D.images:
        if cut and i.name in {x.image.name for m in D.materials if m.node_tree for x in m.node_tree.nodes if x.type == 'TEX_IMAGE' and x.image} and i.depth in (24, 48): i.file_format = 'JPEG'
    bpy.ops.export_scene.gltf(filepath=str(TMP / f.name), export_format='GLB', use_selection=True, export_yup=True, export_animations=False, export_image_format='AUTO' if cut else 'JPEG', export_jpeg_quality=92, **more)
    f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes((TMP / f.name).read_bytes()); return f.stat().st_size
def one(parts, name):   # several objects as one
    bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in parts]; C.view_layer.objects.active = next((x for x in parts if x.data.shape_keys), parts[0])
    for x in parts:
        while len(x.data.uv_layers) > 1: x.data.uv_layers.remove(x.data.uv_layers[-1])
        if x.data.uv_layers: x.data.uv_layers[0].name = 'UVMap'
        for a in [a.name for a in x.data.color_attributes]: x.data.color_attributes.remove(x.data.color_attributes[a])
    if len(parts) > 1: bpy.ops.object.join()
    b = C.view_layer.objects.active; b.name = b.data.name = name; return b
count = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)

# ---- what stands still, and the lamps
def level(M): z = M.to_scale(); return M.col[2].xyz.normalized().z > .99995 and max(z) - min(z) < .003   # only turned about the upright; how large the film made it is already in the room's model
def stand():
    film(); S = told(); puts, own, all_ = [], {}, []; C.scene.frame_set(round(S.get('lit', C.scene.frame_end / FPS / 2) * FPS)); lamps = []
    for o in D.objects:
        if o.type != 'LIGHT' or o.hide_render or word(o.name).startswith(('komek', 'k_m_k')) or o.light_linking.receiver_collection: continue
        l, n, M = o.data, o.name.removeprefix('LGT_'), o.matrix_world; way = [round(x, 3) for x in -M.col[2].xyz]; r = dict(name=n, pos=[round(x, 4) for x in M.translation], to=None, watt=round(l.energy, 3), kelvin=l.temperature if l.use_temperature else 0, size=round(l.size if l.type == 'AREA' else l.shadow_soft_size, 3), shines=o.visible_glossy, stays=n in S.get('stays', STAYS), reach=S.get('reach', 9))
        if l.type == 'AREA': r['to'] = way
        if l.type == 'SUN': far = 150; r.update(pos=[round(p - far * w, 2) for p, w in zip(D.objects['CAM'].matrix_world.translation, way)], watt=round(4 * math.pi * far * far * l.energy), size=round(far * math.tan(l.angle / 2), 2), reach=3 * far)
        if n in COLD: r['kelvin'] = COLD[n]
        if n == 'RadioLamp': r['watt'] = max(r['watt'], .035)
        if not l.use_temperature and n not in COLD: r['colour'] = [round(c, 3) for c in l.color]
        if r['watt'] > 0: lamps.append(r)
    C.scene.frame_set(C.scene.frame_start); fixed = tops('SET'); only(fixed, D.objects['CAM'])
    for o in fixed:
        g = o.get('gx'); M = o.matrix_world
        if g and level(M):
            got = ([], M) if g == 'GX_FieldRadio' else ([], Matrix()) if g in ('GX_RoomShell', 'GX_RoomPanes') and M.translation.length < .001 else model(g, o)
            if got:
                D.batch_remove(got[0]); M = got[1]; puts.append([g, *(round(v, 4) for v in M.translation), round(math.degrees(math.atan2(M[1][0], M[0][0])), 2)])
                if g != 'GX_FieldRadio' and not (ROOM / f'{g}.glb').exists(): (ROOM / f'{g}.glb').write_bytes((FILES / f'{g}.glb').read_bytes()); print('NEW in Art/genesis/room:', g)
                continue
        own[re.sub(r'[^A-Za-z0-9]+', '', base(o.name)) + (re.findall(r'\.(\d{3})$', o.name) or [''])[0]] = o
    for n, o in own.items():
        ps = [mesh(x) for x in kin(o) if x.type in ('MESH', 'CURVE') and not x.hide_render]
        if ps: [paint(p) for p in ps]; all_.append(one(ps, f'GX_{STAGE}_{n}'))
    f = OUT / f'GX_{STAGE}.glb'
    if all_:
        if len(all_) == 1: all_[0].name = all_[0].data.name = f.stem   # the importer calls a file of one mesh by the file's name
        cut = tidy(all_); print('SET', [(o.name, count(o)) for o in all_], ship(all_, f, cut)); puts += [[o.name, 0., 0., 0., 0] for o in all_]
    elif f.exists(): f.unlink()
    lens = D.objects['CAM'].data; (TMP / 'stand.json').write_text(json.dumps(dict(puts=puts, lights=lamps, lens=round(math.degrees(2 * math.atan(lens.sensor_width / 2 / lens.lens)), 2), shown=C.scene.view_settings.exposure, white=round(C.scene.view_settings.white_balance_temperature) if C.scene.view_settings.use_white_balance else 6500)))
    print(len(puts), 'pieces,', len(lamps), 'lamps,', lamps)

# ---- what moves
def props():
    film(); S = told(); bones = limbs(); of = {o: b for b, o in bones.items()}; n = C.scene.frame_end - C.scene.frame_start + 1; made, kept = [], {}; there = {b: seen(o, n) for b, o in bones.items()}; first = {b: int(v.argmax()) for b, v in there.items()}
    vals = {o: R.curves(o.data.shape_keys) for t in tops('THINGS') for o in kin(t) if o.type == 'MESH' and o.data.shape_keys}; only(tops('THINGS'), D.objects['CAM'])
    def owner(o):
        while o not in of: o = o.parent
        return of[o]
    rest = {}
    for b, o in bones.items():
        C.scene.frame_set(C.scene.frame_start + first[b]); rest[b] = np.array(o.matrix_world); mine = [x for x in kin(o) if x.type in ('MESH', 'CURVE') and owner(x) == b]; g = o.get('gx'); parts = None
        if g and g != 'GX_FieldRadio' and b not in S.get('own', ()) and len([x for x in kin(o) if x in of]) == 1 and not any(x in vals for x in mine): parts = (model(g, o) or [None])[0]
        if parts is None: parts = [mesh(x) for x in mine]; [paint(p) for p in parts]
        for x in mine:
            for k in (x.data.shape_keys.key_blocks[1:] if x in vals else ()): kept[f'{word(x.name)}_{word(k.name)}'] = vals[x].get((f'key_blocks["{k.name}"].value', 0), np.full(n, k.value))
        for p in parts: p.vertex_groups.clear(); p.vertex_groups.new(name=b).add(range(len(p.data.vertices)), 1, 'REPLACE'); made.append(p)
        print('thing', b, g or '-', len(parts), 'meshes', sum(map(count, parts)), 'triangles, seen', f'{there[b].mean():.0%}', flush=True)
    eye = D.objects['CAM']; C.scene.frame_set(C.scene.frame_start); E = np.array(eye.matrix_world); rest['eye'] = E; rest['eyeto'], rest['eyeup'] = E.copy(), E.copy(); rest['eyeto'][:3, 3] -= E[:3, 2]; rest['eyeup'][:3, 3] += E[:3, 1]
    if not made:   # nothing but his eyes moves: the mesh still has to be something
        me = D.meshes.new('dot'); me.from_pydata([(0, 0, 0), (.0001, 0, 0), (0, .0001, 0)], [], [(0, 1, 2)]); o = D.objects.new('dot', me); C.scene.collection.objects.link(o); paint(o); o.vertex_groups.new(name='root').add(range(3), 1, 'REPLACE'); made.append(o)
    cut = tidy(made); ar = D.armatures.new('Props_Rig'); rig = D.objects.new('Props_Rig', ar); C.scene.collection.objects.link(rig); C.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); root = ar.edit_bones.new('root'); root.head, root.tail = (0, 0, 0), (0, 0, .1)
    for b, M in rest.items(): e = ar.edit_bones.new(b); e.head = M[:3, 3]; e.tail = M[:3, 3] + [0, 0, .05]; e.parent = root
    bpy.ops.object.mode_set(mode='OBJECT'); b = one(made, 'Props'); b.parent = rig; b.modifiers.new('Armature', 'ARMATURE').object = rig
    if b.data.shape_keys: [setattr(k, 'value', 0) for k in b.data.shape_keys.key_blocks]
    size = ship([rig, b], OUT / 'Props.glb', cut, export_morph=True, export_morph_normal=True, export_skins=True, export_def_bones=False); have = {k.name for k in b.data.shape_keys.key_blocks} if b.data.shape_keys else set()
    np.savez_compressed(TMP / 'props.npz', **{f'rest_{b}': M for b, M in rest.items()}, **{f'seen_{b}': v for b, v in there.items()}, **{f'shape_{k}': v for k, v in kept.items() if k in have}); print('Props', len(b.data.vertices), 'points', count(b), 'triangles', sorted(have), size, flush=True)

# ---- the acts
def ways(cast, bones):   # how every bone of the bodies has moved out of its rest, and where every thing is, at every picture
    film(); f0, f1 = C.scene.frame_start, C.scene.frame_end; n = f1 - f0 + 1; face = {b: R.faces(b) for b in cast}; there = {b: seen(next(D.objects[p] for p in (*R.WHO[b][1], *R.WHO[b][2:]) if p in D.objects), n) for b in cast}; rigs = {w: D.objects[f'{w}_Rig'] for w in {R.WHO[b][0] for b in cast}}
    stay = {**{b: o for b, o in limbs().items() if b in bones}, 'eye': D.objects['CAM']}; keep = {*rigs.values(), *stay.values()}; todo = list(keep)
    while todo:
        o = todo.pop()
        for x in (o.parent, *(getattr(k, 'target', None) for k in o.constraints)):
            if x and x not in keep: keep.add(x); todo.append(x)
    D.batch_remove([o for o in D.objects if o not in keep]); names = {w: [b.name for b in r.data.bones] for w, r in rigs.items()}; back = {w: np.linalg.inv(np.array([np.array(b.matrix_local) for b in r.data.bones])) for w, r in rigs.items()}; M = {w: np.zeros((n, len(names[w]), 4, 4)) for w in rigs}; T = {b: np.zeros((n, 4, 4)) for b in stay}
    for b in cast:   # the body it goes to was baked from another film: it has to stand the same at rest
        own, _, rest = reel.bones(ROOM / f'{b}.glb'); r = rigs[R.WHO[b][0]].data.bones; off = max(np.abs(reel.CONV @ np.array(r[x].matrix_local) @ reel.CONV.T - rest[i])[:3, 3].max() for i, x in enumerate(own) if x in r); print(b, 'rests within', round(off * 1000, 2), 'mm, seen', f'{there[b].mean():.0%}', flush=True); assert off < .002, b
    for f in range(n):
        C.scene.frame_set(f0 + f)
        for w, r in rigs.items(): M[w][f] = np.array(r.matrix_world) @ np.array([np.array(r.pose.bones[b].matrix) for b in names[w]]) @ back[w]
        for b, o in stay.items(): T[b][f] = np.array(o.matrix_world)
    return {w: (names[w], M[w]) for w in rigs}, face, there, T
def when(a):   # how long an act is, and which moment of the film each of its own is
    if 'sway' in a: p, q, long = a['sway']; return long, R.sway(p, q, long)
    return a['to'] - a['from'], lambda t: a['from'] + t
def acts():
    S = told(); cast = S['cast']; Z = np.load(TMP / 'props.npz'); rest = {k[5:]: Z[k] for k in Z if k.startswith('rest_')}; show = {k[5:]: Z[k] for k in Z if k.startswith('seen_')}; shape = {k[6:]: Z[k] for k in Z if k.startswith('shape_')}
    P, F, there, T = ways(cast, rest); E = T['eye']; T['eyeto'], T['eyeup'] = E.copy(), E.copy(); T['eyeto'][:, :3, 3] -= E[:, :3, 2]; T['eyeup'][:, :3, 3] += E[:, :3, 1]
    moved, shapes, said, worn = {b: {} for b in cast}, {b: {} for b in (*cast, 'Things')}, {}, []; moved['Things'] = {}; blink = lambda t, at: np.clip(1 - np.abs(t - at) / .085, 0, 1)
    size = lambda M: np.cbrt(np.abs(np.linalg.det(M[..., :3, :3])))
    for act, a in S['acts'].items():
        long, at = when(a); t = np.arange(round(long * FPS) + 1) / FPS; x = np.array([at(v) for v in t]) * FPS; k = np.clip(np.round(x).astype(int), 0, len(E) - 1); said[act] = dict(long=float(t[-1]), sounds=[])
        for b in cast:
            is_ = there[b][k]
            if not is_.any(): continue
            names, M = P[R.WHO[b][0]]; Q = R.between(M, x); moved[b][act] = {j: (Q[:, i], np.where(is_, 1., .001) if j == names[0] and not is_.all() else None) for i, j in enumerate(names)}
            out = {s: np.interp(x, np.arange(len(v)), v) for s, v in F[b].items()}
            if act.endswith('_Loop') and 'blinkL' in out:
                for s in ('blinkL', 'blinkR'): out[s] = np.maximum(out[s], np.maximum(blink(t, 1.7), blink(t, long - 1.1)))
            shapes[b][act] = out
        one_ = {}
        for b, R0 in rest.items():
            z = size(T[b]); W = T[b].copy(); W[:, :3, :3] /= z[:, None, None]; H = R0.copy(); H[:3, :3] /= size(R0); g = z / size(R0); s = np.interp(x, np.arange(len(g)), g) * (np.where(show[b][k], 1., .001) if b in show else 1.); one_[b] = (R.between(W[:, None], x)[:, 0] @ np.linalg.inv(H), None if np.ptp(s) < 1e-4 and abs(s[0] - 1) < 1e-4 else s)
        moved['Things'][act] = one_; shapes['Things'][act] = {s: np.interp(x, np.arange(len(v)), v) for s, v in shape.items()}
        if 'from' in a: said[act]['sounds'] = [[s, round(w - a['from'], 3), v, o] for s, w, v, o in S.get('sounds', ()) if a['from'] <= w < a['to']]
    for b in [b for b in cast if R.WHO[b][0] in {R.WHO[c][0] for c in cast if c != b} and not R.WHO[b][1][:1] == (R.WHO[b][0],)]:   # what one wears goes with the body, unless it comes or goes in the middle of an act
        body = next((c for c in cast if R.WHO[c][1][:1] == (R.WHO[b][0],)), None)
        if body and not F[b] and all((v := there[b][np.clip(np.round(np.array([when(S['acts'][a])[1](q) for q in np.arange(0, when(S['acts'][a])[0], 1 / FPS)]) * FPS).astype(int), 0, len(E) - 1)]).all() for a in moved[b]) and set(moved[b]) <= set(moved[body]) and all(x[1] is None for a in moved[b] for x in moved[body][a].values()): worn.append([b, body, sorted(moved.pop(b))])
    whole = {b: reel.tracks((OUT / 'Props.glb') if b == 'Things' else ROOM / f'{b}.glb', m, shapes[b]) for b, m in moved.items() if m}; print('reel', reel.write(R.ROOT / f'Content/Genesis/Stages/{STAGE}.reel', whole), 'bytes', {b: sorted(v[2]) for b, v in whole.items()}, 'worn', worn)
    lost = [s for s in S.get('sounds', ()) if not any('from' in a and a['from'] <= s[1] < a['to'] for a in S['acts'].values())]; print('sounds outside every act:', lost) if lost else None
    (OUT / 'acts.json').write_text(json.dumps(dict(acts=said), separators=(',', ':')), encoding='utf-8'); s = json.loads((TMP / 'stand.json').read_text()); rows = lambda l: '[\n' + ',\n'.join('  ' + json.dumps(v) for v in l) + ']'
    more = dict(ev=round(-5.9 + s['shown'] - .75 + S.get('ev', 0), 3), white=S.get('white', s['white']), lens=s['lens'], clock=S.get('clock', 0), night=S.get('night', False), worn=worn)
    (OUT / 'stage.json').write_text('{' + ',\n'.join([*(f'"{k}": {json.dumps(v)}' for k, v in more.items()), f'"puts": {rows(s["puts"])}', f'"lights": {rows(s["lights"])}']) + '}\n', encoding='utf-8'); print('acts', {a: (round(v['long'], 2), len(v['sounds'])) for a, v in said.items()})

def tell():
    film(); n = C.scene.frame_end - C.scene.frame_start + 1; print(f'{STAGE}: {n / FPS:.2f} s, shown at {C.scene.view_settings.exposure}, lens {D.objects["CAM"].data.lens}')
    for b, (who, parts, *hair) in R.WHO.items():
        if f'{who}_Rig' in D.objects and any(p in D.objects for p in parts or hair): v = seen(D.objects[next(p for p in (*parts, *hair) if p in D.objects)], n); print(' ', b, 'seen', spans(v))
    print('  not a body of the game:', sorted(o.name for o in D.objects if o.type in ('MESH', 'CURVES') and o.find_armature() and not any(o.name in (*p, *h) for _, p, *h in R.WHO.values())))
    for b, o in limbs().items(): print('  thing', b, o.get('gx'), spans(seen(o, n)), 'shapes', [k.name for x in kin(o) if x.type == 'MESH' and x.data.shape_keys for k in x.data.shape_keys.key_blocks[1:]])
    for o in tops('SET'): print('  stands', o.name, o.get('gx'), o.get('gx_yaw'), '' if level(o.matrix_world) else 'NOT LEVEL', sum(count(x) for x in kin(o) if x.type == 'MESH'), 'triangles')
    for o in D.objects:
        if o.type == 'LIGHT': v = R.curves(o.data).get(('energy', 0)); print('  lamp', o.name, o.data.type, round(o.data.energy, 3), 'hidden' if o.hide_render else '', 'moves' if moves(o) else '', '' if v is None else f'energy {v.min():.3g} to {v.max():.3g}')
    print('  collections', [c.name for c in D.collections], 'world', C.scene.world and C.scene.world.name, [i.name for i in D.images if 'SKY' in i.name.upper()])
def spans(v): d = np.flatnonzero(np.diff(np.r_[0, v.astype(int), 0])); return [(float(round(a / FPS, 2)), float(round(b / FPS, 2))) for a, b in zip(d[::2], d[1::2])]
if __name__ == '__main__':
    TMP.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    for w in DO or ('set', 'props', 'acts'): dict(tell=tell, set=stand, props=props, acts=acts)[w]()
