"""A scene that was moved in Blender (design: otaq-oyun/insanlar/sehne-1, scene.py, its fourth version: s1_v4) to what the game plays (FGXRoom): Art/genesis/room/NigarHere.glb and EliHere.glb, bodies of 65 bones
with their paint baked, and all the faces they can make (bodies.json); RoomProps.glb, the things they touch, each a bone at the room's zero, the tea and its falls as shapes; how all of them move in the ACTS, cut from the one long film
so that they can wait for the player: Content/Genesis/Stages/otaq.reel (Tools/reel.py); and acts.json: how long each is, what sounds when, and how the film was lit (then: Tools/room_set.py).
  python3 Tools/room_acts.py <s1.blend> <GX_RoomProps.glb> <scratch folder> [bodies [<body>]] [props] [acts]    (needs bpy; no word: all three in turn)
RaufHere, RaufCap and RaufHair come from the blend that holds him: bodies RaufHere RaufCap RaufHair; so do the doctor and Ali in the hospital's shirt (scene 29: bodies IlkinHere EliSick). The other scenes: Tools/stage_acts.py."""
import bpy, json, math, random, re, struct, sys
import numpy as np
from pathlib import Path
from mathutils import Matrix, Quaternion, Vector
from bpy_extras import anim_utils
from mathutils.kdtree import KDTree
FILM, THINGS, TMP = map(Path, sys.argv[1:4]); DO = sys.argv[4:] or ['bodies', 'props', 'acts']; ROOT = Path(__file__).resolve().parents[1]; OUT = ROOT / 'Art/genesis/room'; D = bpy.data; C = bpy.context; FPS = 30
# ---- the film's clock, in seconds (OYUNA.md beside it)
KNOCK, DOOR, HERE, SAYS, HANDS, TAP, END = 5.0, 16.35, 25.7, 27.34, 28.6, 41.64, 50.13
sway = lambda a, b, long: (lambda t: a + (b - a) * (.5 - .5 * math.cos(2 * math.pi * t / long)))   # there and back, softly: a wait without a seam
def ease(a, b, t0, long):   # goes with the film from a, and has come to rest at b when long is over
    return lambda t: a + (b - a) * (lambda u: u * u * (3 - 2 * u))(min(1., max(0., (t - t0) / long))) if t > t0 else a
# act: how long, then which moment of the film for his body and the things, for hers, and for her face
ACTS = {
    'Alone_Loop': (6., sway(2.4, 3.9, 6.), None, None),
    'Knock': (11.75, lambda t: KNOCK - .85 + t, None, None),   # his hand comes up, the two knocks at .85 and 1.17, and what he says to himself; at the end he leans to where the drop fell
    'Quiet_Loop': (5., sway(15.9, 15.2, 5.), None, None),
    'Enter': (HERE - DOOR + .75, *[lambda t: DOOR - .75 + t] * 3),
    'Here_Loop': (5., *[sway(HERE, 25.5, 5.)] * 3),
    'Ask': (4.25, *[lambda t: min(HERE + t, 28.55)] * 2, lambda t: HERE + t),   # she puts her scarf right and says it 1.64 s after this begins (story_lines.py); his hand waits to be told to give the glass
    'Ask_Loop': (5., *[sway(28.55, 28.15, 5.)] * 2, sway(29.95, 30.05, 5.)),
    'Give': (END - HANDS, lambda t: HANDS + t, lambda t: HANDS + t, lambda t: max(30.05, HANDS + t)),
    'After_Loop': (6., *[sway(END, 48.9, 6.)] * 3),
}
# body: whose bones, what is on them, then the strands of hair. EliShade: his head, which only throws a shadow, for he is the eye
WHO = {'NigarHere': ('Nigar', ('Nigar', 'NigarDirnaq', 'NigarSerf'), 'NigarTel', 'NigarYasDest'), 'EliHere': ('Eli', ('Eli', 'EliDirnaq', 'EliGloves', 'EliJacket', 'EliYaxa', 'EliSap')), 'EliShade': ('Eli', ('Eli_bas', 'EliJacket_bas'), 'EliTel'), 'EliFace': ('Eli', ('Eli_bas', 'EliJacket_bas'), 'EliTel'),   # and the same head painted, for the acts that look at him from beside
       'RaufHere': ('Rauf', ('Rauf', 'RaufDirnaq', 'RaufSac'), 'RaufTelYan'), 'RaufCap': ('Rauf', ('RaufPapaq',)), 'RaufHair': ('Rauf', (), 'RaufTelUst'), 'RaufNape': ('Rauf', (), 'RaufTelEnse'), 'RaufWet': ('Rauf', (), 'RaufTelYas'),
       'IlkinHere': ('Ilkin', ('Ilkin', 'IlkinDirnaq', 'IlkinXalat')), 'EliSick': ('Eli', ('EliXesteBeden', 'EliXesteDirnaq'))}   # with his cap on, or with the hair that is under it
HERE_ALL = ('NigarHere', 'EliHere', 'EliShade')   # who is in this film
SIZE = {'GX_Eli_Jacket': 4096, 'GX_Nigar_Qas': 64, 'GX_Rauf_Qas': 64, 'GX_Eli_Qas': 64, 'GX_Rauf_Dirnaq': 256, 'GX_Rauf_Papaq': 1024, 'GX_Eli_Sap': 64, 'GX_Eli_Dirnaq': 256, 'GX_Nigar_Dirnaq': 256, 'GX_Eli_Yaxa': 256, 'GX_Eli_YaxaIc': 1024}
STRANDS, SAG = 22000, .0015

def curves(idb):   # {path: values at every picture of the film}
    ad = idb.animation_data
    if not ad or not ad.action: return {}
    bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot); f0, f1 = C.scene.frame_start, C.scene.frame_end
    def named(p):   # a key set by a script says inputs[31]
        w = re.fullmatch(r'nodes\["(.+)"\]\.inputs\[(\d+)\]\.default_value', p); n = idb.nodes.get(w[1]) if w and hasattr(idb, 'nodes') else None
        return f'nodes["{w[1]}"].inputs["{n.inputs[int(w[2])].name}"].default_value' if n and n.type == 'BSDF_PRINCIPLED' else p
    return {(named(c.data_path), c.array_index): np.array([c.evaluate(f) for f in range(f0, f1 + 1)]) for c in bag.fcurves}
def solid(o, deps):   # its points as they are now
    m = o.evaluated_get(deps).data; p = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', p); return p.reshape(-1, 3).copy()
def corners(m): p = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', p); return p.reshape(-1, 3).astype(float)
def material(name, colour=None, orm=None, normal=None, flat=None, rough=.5, metal=0., cut=False):
    m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = rough, metal
    def pic(i, data): n = t.nodes.new('ShaderNodeTexImage'); n.image = i; i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return n
    if flat is not None: b.inputs['Base Color'].default_value = (*flat, 1)
    if colour:
        n = pic(colour, False); t.links.new(n.outputs[0], b.inputs['Base Color'])
        if cut: t.links.new(n.outputs[1], b.inputs['Alpha']); m.surface_render_method = 'DITHERED'
    if orm: s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(pic(orm, True).outputs[0], s.inputs[0]); t.links.new(s.outputs[1], b.inputs['Roughness']); t.links.new(s.outputs[2], b.inputs['Metallic'])
    if normal: s = t.nodes.new('ShaderNodeNormalMap'); t.links.new(pic(normal, True).outputs[0], s.inputs['Color']); t.links.new(s.outputs[0], b.inputs['Normal'])
    return m

def bake(o):   # the paint of each of its slots into pictures of its own; returns the new materials
    s = C.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 1; s.cycles.use_denoising = False; s.render.bake.margin = 12; s.render.bake.margin_type = 'EXTEND'; me = o.data; made = [None] * len(o.data.materials)
    if not me.uv_layers: return [material(m.name, flat=(.5, .5, .5)) for m in me.materials]
    base = me.uv_layers[0]; base.active_render = True; own = me.uv_layers.new(name='Game'); me.uv_layers.active = own; uv = np.empty(len(me.loops) * 2, np.float32); base.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    li = np.empty(len(me.loops), np.int32); mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi); tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', tot); li = np.repeat(mi, tot)
    for k, m in enumerate(me.materials):   # the hands have a corner of the body's sheet: they get a sheet of their own
        if m and m.name.endswith('_el') and (li == k).any(): u = uv[li == k]; lo, hi = u.min(0), u.max(0); uv[li == k] = .01 + (u - lo) / (hi - lo).max() * .98
    tile = np.floor(np.add.reduceat(uv, np.r_[0, np.cumsum(tot)[:-1]]) / tot[:, None] + 1e-6); uv -= np.repeat(tile, tot, 0)   # a sheet that repeats is painted only once
    own.data.foreach_set('uv', uv.ravel()); pics = {}
    for k, m in enumerate(me.materials):
        if not m or not (li == k).any(): continue
        name = m.name.split('.')[0]; m.name = f'film {name}'; z = SIZE.get(name, 2048); t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
        pics[k] = {w: D.images.new(f'{name}_{w}', z, z, alpha=w == 'C') for w in ('C', 'O', 'N')}; pics[k].update(m=m, t=t, b=b, out=out, name=name, node=t.nodes.new('ShaderNodeTexImage'), e=t.nodes.new('ShaderNodeEmission'), was=out.inputs[0].links[0].from_socket, cut=name.endswith('_opacity'))
    bpy.ops.object.select_all(action='DESELECT'); o.hide_render = o.hide_viewport = False; o.hide_set(False); o.select_set(True); C.view_layer.objects.active = o
    def feed(p, what, sock):   # what goes into an input of its shader, or the number that stands there
        i = p['b'].inputs[what]
        if i.links: p['t'].links.new(i.links[0].from_socket, sock)
        elif sock.type == 'VALUE': sock.default_value = i.default_value
        else: sock.default_value = tuple(i.default_value)
    for w in ('C', 'A', 'O', 'N'):
        if w == 'A' and not any(p['cut'] for p in pics.values()): continue
        for p in pics.values():
            t = p['t']; img = p[w] if w != 'A' else D.images.new('alpha', p['C'].size[0], p['C'].size[0]); p['A'] = img if w == 'A' else p.get('A'); img.colorspace_settings.name = 'sRGB' if w == 'C' else 'Non-Color'; p['node'].image = img; t.nodes.active = p['node']; p['node'].select = True
            for l in list(p['e'].inputs[0].links): t.links.remove(l)
            if w == 'C': feed(p, 'Base Color', p['e'].inputs[0])
            elif w == 'A': feed(p, 'Alpha', p['e'].inputs[0]) if p['b'].inputs['Alpha'].links else setattr(p['e'].inputs[0], 'default_value', (1, 1, 1, 1))
            elif w == 'O': j = t.nodes.new('ShaderNodeCombineColor'); j.inputs[0].default_value = 1; feed(p, 'Roughness', j.inputs[1]); feed(p, 'Metallic', j.inputs[2]); t.links.new(j.outputs[0], p['e'].inputs[0])
            t.links.new(p['was'] if w == 'N' else p['e'].outputs[0], p['out'].inputs[0])
        bpy.ops.object.bake(type='NORMAL' if w == 'N' else 'EMIT', use_clear=True, margin=12, margin_type='EXTEND')
    for k, m in enumerate(me.materials):
        if k not in pics: continue
        p = pics[k]
        if p['cut']:
            n = p['C'].size[0] ** 2 * 4; a, c = np.empty(n, np.float32), np.empty(n, np.float32); p['A'].pixels.foreach_get(a); p['C'].pixels.foreach_get(c); c[3::4] = a[0::4]; p['C'].pixels.foreach_set(c)
        x = np.empty(p['O'].size[0] ** 2 * 4, np.float32); p['O'].pixels.foreach_get(x); assert x[0::4].max() > .5, f'{p["name"]}: nothing was painted, are its corners on the sheet?'
        for w in 'CON': p[w].file_format = 'PNG'; p[w].filepath_raw = str(TMP / f'{p["name"]}_{w}.png'); p[w].save()
        made[k] = material(p['name'], p['C'], None if p['cut'] else p['O'], None if p['cut'] else p['N'], cut=p['cut'], rough=.6)
        for x in (p['node'], p['e']): p['t'].nodes.remove(x)
    return made

def ribbons(o, rig, name, some, wide, colours):   # its strands as thin bands; u: which strand's colour, v: along it
    bone = rig.data.bones[o.parent_bone]; at = np.array(rig.matrix_world @ bone.matrix_local @ Matrix.Translation((0, bone.length, 0)) @ o.matrix_parent_inverse @ o.matrix_basis); d = o.data; rng = np.random.default_rng(4)
    n = len(d.points); p = np.empty(n * 3, np.float32); d.attributes['position'].data.foreach_get('vector', p); r = np.empty(n, np.float32); d.attributes['radius'].data.foreach_get('value', r); m = np.zeros(len(d.curves), np.float32); d.attributes['mel'].data.foreach_get('value', m) if 'mel' in d.attributes else m.__setitem__(slice(None), rng.random(len(m)))
    first = np.array([c.first_point_index for c in d.curves]); many = np.array([c.points_length for c in d.curves]); some = min(some, len(first)); p = p.reshape(-1, 3) @ at[:3, :3].T + at[:3, 3]; mid = np.array(rig.matrix_world @ bone.matrix_local @ Vector((0, .09, .01))); vs, fs, uv, ns, base = [], [], [], [], 0
    left = np.sort(rng.permutation(len(first))[:some])
    for steps in (3, 5, 7, 9):   # as few points as keep it above the skin it lies on
        if not len(left): break
        s = np.linspace(0, 1, steps); t = np.linspace(0, 1, 16); full = p[first[left][:, None] + np.round(t[None] * (many[left][:, None] - 1)).astype(int)]; x = s * 15; i = np.minimum(x.astype(int), 14); f = (x - i)[None, :, None]; P = full[:, i] * (1 - f) + full[:, i + 1] * f
        x = t * (steps - 1); i = np.minimum(x.astype(int), steps - 2); f = (x - i)[None, :, None]; ok = np.linalg.norm(P[:, i] * (1 - f) + P[:, i + 1] * f - full, axis=2).max(1) < SAG if steps < 9 else np.ones(len(left), bool); k, P = left[ok], P[ok]; left = left[~ok]
        if not len(k): continue
        w = r[first[k][:, None] + np.round(s[None] * (many[k][:, None] - 1)).astype(int)] * wide; T = np.gradient(P, axis=1); T /= np.linalg.norm(T, axis=2, keepdims=True) + 1e-9; N = P - mid; X = np.cross(T, N); X /= np.linalg.norm(X, axis=2, keepdims=True) + 1e-9; out = N - T * (N * T).sum(2, keepdims=True); out /= np.linalg.norm(out, axis=2, keepdims=True) + 1e-9; P = P + out * .0008
        far = rng.uniform(-1.1, 1.1, len(k))[:, None, None]; X = X * np.cos(far) + np.cross(T, X) * np.sin(far)   # turned at random about its own way: seen from any side, some of them face you
        a = base + (np.arange(len(k))[:, None] * steps + np.arange(steps - 1)[None]).ravel() * 2; vs.append(np.stack([P - X * w[..., None], P + X * w[..., None]], 2).reshape(-1, 3)); fs.append(np.stack([a, a + 1, a + 3, a + 2], 1)); uv.append(np.stack([np.repeat(m[k], steps * 2), np.tile(np.repeat(s, 2), len(k))], 1)); ns.append(np.repeat(out, 2, 1).reshape(-1, 3)); base += len(vs[-1])
    v, f, q = np.concatenate(vs), np.concatenate(fs), np.concatenate(uv); me = D.meshes.new(name); me.from_pydata(v.tolist(), [], f.tolist()); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', q[f.ravel()].astype(np.float32).ravel()); me.shade_smooth(); me.normals_split_custom_set_from_vertices(np.concatenate(ns).tolist())
    me.materials.append(colours); b = D.objects.new(name, me); C.scene.collection.objects.link(b); b.vertex_groups.new(name=o.parent_bone).add(range(len(v)), 1, 'REPLACE'); print(name, some, 'strands,', len(f) * 2, 'triangles', flush=True); return b

def scalp(o, tel, rig, skin, dark=(.022, .012, .007, 1)):   # under her hair the skin takes its colour: fewer strands are enough then
    bone = rig.data.bones[tel.parent_bone]; at = np.array(rig.matrix_world @ bone.matrix_local @ Matrix.Translation((0, bone.length, 0)) @ tel.matrix_parent_inverse @ tel.matrix_basis); p = np.empty(len(tel.data.points) * 3, np.float32); tel.data.attributes['position'].data.foreach_get('vector', p); p = p.reshape(-1, 3)[::5] @ at[:3, :3].T + at[:3, 3]
    k = KDTree(len(p)); [k.insert(x, i) for i, x in enumerate(p.tolist())]; k.balance(); co = corners(o.data); near = np.array([len(k.find_range(x, .004)) if x[2] > 1.5 else 0 for x in co.tolist()]); a = o.data.attributes.new('scalp', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.clip((near - 4) / 14, 0, 1).astype(np.float32)); print('scalp', int((near > 18).sum()), 'points covered', flush=True)
    t = D.materials[skin].node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); m = t.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; f = t.nodes.new('ShaderNodeAttribute'); f.attribute_name = 'scalp'; t.links.new(f.outputs['Fac'], m.inputs[0]); t.links.new(b.inputs['Base Color'].links[0].from_socket, m.inputs[6]); m.inputs[7].default_value = dark; t.links.new(m.outputs[2], b.inputs['Base Color'])

def body(name):
    who, parts, *hair = WHO[name]; bpy.ops.wm.open_mainfile(filepath=str(FILM)); C.scene.frame_set(1200); rig = D.objects[f'{who}_Rig']; kept = {}; stay, gone = set(), set(); done = []
    for o in list(D.objects):   # the room and its lights would only slow the baking down
        if o is not rig and o.name not in (*parts, *hair, 'RaufTelUst'): D.objects.remove(o)
    for h in hair: D.objects[h].hide_render = True
    rig.data.pose_position = 'REST'
    for part in parts:
        o = D.objects[part]; sh = o.data.shape_keys; own = curves(o); keys = [k.name for k in sh.key_blocks][1:] if sh and name != 'EliShade' else []; o.animation_data_clear(); o.hide_viewport = o.hide_render = False
        if sh: sh.animation_data_clear()
        folds = {}
        for (path, _), v in own.items():
            if path.startswith('modifiers') and path.endswith('strength') and abs(v).max() > 1e-6: x = path.split('"')[1]; top = v[abs(v).argmax()]; k = next((k for k, (c, _) in folds.items() if np.allclose(c, v / top, atol=1e-3)), f'fold{len(folds)}'); folds.setdefault(k, (v / top, {}))[1][x] = top
        for m in o.modifiers:
            m.show_viewport = m.type in ('SOLIDIFY', 'DISPLACE') or name == 'EliSick' and m.type == 'MASK'   # his shoulder would stand before his eyes
            if m.type == 'DISPLACE': m.strength = 0
        for k in keys: sh.key_blocks[k].value = 0
        if part == 'Nigar': scalp(o, D.objects[hair[0]], rig, 'GX_Nigar_head')
        if part == 'Rauf' and 'RaufTelUst' in D.objects: scalp(o, D.objects['RaufTelUst'], rig, 'GX_Rauf_head', (.012, .005, .002, 1))
        if name == 'EliFace' and part == 'Eli_bas': scalp(o, D.objects['EliTel'], rig, 'GX_Mate_head', (.006, .003, .0015, 1))
        [setattr(m, 'show_render', False) for m in o.modifiers]; paint = [D.materials.get('GX_Eli_Shade') or material('GX_Eli_Shade', flat=(.05, .05, .05), rough=.8)] * len(o.data.materials) if name == 'EliShade' else bake(o); shapes = {}; see = lambda: (o.update_tag(), C.view_layer.update(), solid(o, C.evaluated_depsgraph_get()))[2]; rest = see()
        for k in keys:
            sh.key_blocks[k].slider_max = max(1, sh.key_blocks[k].slider_max); sh.key_blocks[k].value = 1; shapes[k] = see(); sh.key_blocks[k].value = 0; kept.setdefault(k, {})
        for k, (v, mods) in folds.items():
            for m, top in mods.items(): o.modifiers[m].strength = top
            shapes[f'{part}_{k}'] = see(); kept[f'{part}_{k}'] = dict(part=part, mods=mods)
            for m in mods: o.modifiers[m].strength = 0
        see(); me = D.meshes.new_from_object(o.evaluated_get(C.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=C.evaluated_depsgraph_get()); n = D.objects.new(f'{part}_game', me); C.scene.collection.objects.link(n); [n.vertex_groups.new(name=g.name) for g in o.vertex_groups]
        for k in range(len(me.materials)):
            if paint[k]: me.materials[k] = paint[k]
        if len(me.uv_layers) and 'Game' in me.uv_layers:
            for u in [u.name for u in me.uv_layers if u.name != 'Game']: me.uv_layers.remove(me.uv_layers[u])
            me.uv_layers['Game'].name = 'UVMap'
        for a in [a.name for a in me.color_attributes]: me.color_attributes.remove(me.color_attributes[a])
        if part == 'NigarSerf':   # 177 thousand triangles of wool: a quarter of them is enough at arm's length
            d = n.modifiers.new('d', 'DECIMATE'); d.ratio = .28; C.view_layer.update(); x = D.meshes.new_from_object(n.evaluated_get(C.evaluated_depsgraph_get())); n.modifiers.clear(); n.data = x
            for k in ('dart',):   # its long end goes down with her hand: what is left of the points goes as far as those round them did
                if k not in shapes or np.linalg.norm(shapes[k] - rest, axis=1).max() < 1e-5: continue
                t = KDTree(len(rest)); [t.insert(q, i) for i, q in enumerate(rest.tolist())]; t.balance(); p = corners(x); go = np.array([np.average([shapes[k][i] - rest[i] for _, i, _ in w], axis=0, weights=[1 / (d + 1e-5) for _, _, d in w]) for w in (t.find_n(q, 4) for q in p.tolist())])
                n.shape_key_add(name='Basis', from_mix=False); n.shape_key_add(name=k, from_mix=False).data.foreach_set('co', (p + go).astype(np.float32).ravel()); stay.add(k)
        elif shapes:
            n.shape_key_add(name='Basis', from_mix=False)
            for k, p in shapes.items():
                far = np.linalg.norm(p - rest, axis=1).max()
                if far < 1e-5: gone.add(k); continue
                stay.add(k)
                n.shape_key_add(name=k, from_mix=False).data.foreach_set('co', p.ravel())
        done.append(n); print(name, part, len(n.data.vertices), 'points', sorted(shapes), 'slots', [m.name if m else '-' for m in n.data.materials], flush=True)
    if name == 'EliShade': done.append(ribbons(D.objects[hair[0]], rig, 'Tel', 4000, 2.5, done[0].data.materials[0]))
    elif who in ('Rauf', 'Eli') and hair:   # one brown, lighter and darker from strand to strand and towards the ends
        c = next(i.default_value[:3] for n in D.materials[f'GX_{who}_Tel'].node_tree.nodes if n.type == 'BSDF_HAIR_PRINCIPLED' for i in n.inputs if i.name == 'Color'); D.materials[f'GX_{who}_Tel'].name = 'film Tel'; i = D.images.new(f'GX_{who}_Tel_C', 64, 64)
        g = np.array([[[*[k * (.6 + 1.3 * x / 63) * (.86 + .3 * y / 63) for k in c], 1] for x in range(64)] for y in range(64)], np.float32); g[..., :3] = np.where(g[..., :3] < .0031308, g[..., :3] * 12.92, 1.055 * np.maximum(g[..., :3], 0) ** (1 / 2.4) - .055)
        i.pixels.foreach_set(g.ravel()); i.pack(); m = material(f'GX_{who}_Tel', i, rough=.38); many = len(D.objects[hair[0]].data.curves); some = min(many, 15000); done.append(ribbons(D.objects[hair[0]], rig, 'Tel', some, .8 * many / some, m))
    elif hair:   # the colour ramp of her hair, dark to light, a little lighter towards the ends
        ramp = next(x for x in D.materials['GX_Nigar_Tel'].node_tree.nodes if x.type == 'VALTORGB').color_ramp; D.materials['GX_Nigar_Tel'].name = 'film Tel'; i = D.images.new('GX_Nigar_Tel_C', 64, 64)
        g = np.array([[[*[c * (.86 + .3 * y / 63) for c in ramp.evaluate(x / 63)[:3]], 1] for x in range(64)] for y in range(64)], np.float32); g[..., :3] = np.where(g[..., :3] < .0031308, g[..., :3] * 12.92, 1.055 * np.maximum(g[..., :3], 0) ** (1 / 2.4) - .055)
        i.pixels.foreach_set(g.ravel()); i.pack(); m = material('GX_Nigar_Tel', i, rough=.38); many = len(D.objects[hair[0]].data.curves)
        done += [ribbons(D.objects[hair[0]], rig, 'Tel', STRANDS, .8 * many / STRANDS, m), ribbons(D.objects[hair[1]], rig, 'TelWet', 9999, 2., m)]
    bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in done]; C.view_layer.objects.active = done[0]; bpy.ops.object.join(); b = C.view_layer.objects.active; b.name = b.data.name = name
    for k in b.data.shape_keys.key_blocks if b.data.shape_keys else (): k.value = 0
    b.parent = rig; b.modifiers.clear(); b.modifiers.new('Armature', 'ARMATURE').object = rig; rig.name = rig.data.name = f'{name}_Rig'; rig.animation_data_clear()
    for pb in rig.pose.bones: pb.matrix_basis = Matrix()
    rig.data.pose_position = 'POSE'; bpy.ops.object.select_all(action='DESELECT'); rig.hide_set(False); rig.hide_viewport = False; rig.select_set(True); b.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(TMP / f'{name}.glb'), export_format='GLB', use_selection=True, export_yup=True, export_animations=False, export_morph=True, export_morph_normal=True, export_skins=True, export_def_bones=False, export_image_format='JPEG', export_jpeg_quality=93)
    all_ = json.loads((OUT / 'bodies.json').read_text()) if (OUT / 'bodies.json').exists() else {}; all_[name] = {k: v for k, v in sorted(kept.items()) if k in stay}; (OUT / 'bodies.json').write_text(json.dumps(dict(sorted(all_.items())), indent=1)); (OUT / f'{name}.glb').write_bytes((TMP / f'{name}.glb').read_bytes())
    print(name, len(b.data.vertices), 'points', len(b.data.loop_triangles) or sum(p.loop_total - 2 for p in b.data.polygons), 'triangles', len(all_[name]), 'shapes', (TMP / f'{name}.glb').stat().st_size, flush=True)

# ---- the things they touch: the game's own models (files/GX_RoomProps.glb) on the ways the film gave them
Z3 = lambda a: np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
def ways(name):   # where a thing of the film is at every picture, as 4x4
    o = D.objects[name]; c = curves(o); n = C.scene.frame_end - C.scene.frame_start + 1; M = np.zeros((n, 4, 4)); M[:, 3, 3] = 1; get = lambda p, i, d: c.get((p, i), np.full(n, d))
    q = np.stack([get('rotation_quaternion', i, o.rotation_quaternion[i]) for i in range(4)], 1); assert o.rotation_mode == 'QUATERNION' and not o.parent, name
    M[:, :3, :3] = np.array([Quaternion(x).normalized().to_matrix() for x in q]); M[:, :3, 3] = np.stack([get('location', i, o.location[i]) for i in range(3)], 1); return M
def on(name):   # at which pictures it is seen
    v = curves(D.objects[name]).get(('hide_render', 0)); return np.ones(C.scene.frame_end + 1, bool) if v is None else v < .5
def keyed(P, far):   # which of the pictures P (n, points, 3) are enough, if what lies between two is the straight way from one to the other
    keep = {0, len(P) - 1}; todo = [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        t = (np.arange(a + 1, b) - a) / (b - a); off = np.linalg.norm(P[a + 1:b] - (P[a][None] * (1 - t)[:, None, None] + P[b][None] * t[:, None, None]), axis=2).max(1)
        if off.max() > far: k = a + 1 + int(off.argmax()); keep.add(k); todo += [(a, k), (k, b)]
    return sorted(keep)
def sheet(n, m, close):   # faces of n rings of m points, one after the other
    f = [(j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i) for j in range(n - 1) for i in range(m)]; return f + ([tuple(range(m))[::-1], tuple(range((n - 1) * m, n * m))] if close else [])

ROUND, WALL, TOP = 40, 22, 7
def tea():   # the drink as the film cut it out of the glass, on points that never change their number: a wall in rings up to where the liquid stands on each side, and its surface
    pro = [(0, 0), (.0225, 0), (.0245, .002), (.0268, .010), (.0282, .022), (.0270, .036), (.0232, .050), (.0222, .058), (.0238, .070), (.0268, .082), (.0284, .090)]; z0, z1 = .0068, .0893   # the inside of the glass, as scene.py turns it
    r = lambda z: np.interp(z, [b for _, b in pro[1:]], [a for a, _ in pro[1:]]) - .0016; a = np.arange(ROUND) * 2 * math.pi / ROUND; e = np.stack([np.cos(a), np.sin(a)], 1); zz = np.linspace(z0, z1, 400); rr = r(zz); n = C.scene.frame_end + 1; P = np.zeros((n, ROUND * (WALL + TOP), 3)); P[:, :, 2] = z0; seen = {}
    for o in D.objects:
        if not (o.name.startswith('tea') and o.name[3:].isdigit()): continue
        v = corners(o.data); cap = max(o.data.polygons, key=lambda f: f.area); N = np.array(cap.normal); N /= np.linalg.norm(N); d = np.mean(v[list(cap.vertices)] @ N)
        if N[2] < 0: N, d = -N, -d   # a glass that is tipped over: the liquid is still what lies under the level
        under = (rr[None] * (e @ N[:2])[:, None] + zz[None] * N[2]) <= d; top = np.array([zz[max(0, (np.argmin(u) if not u.all() else len(zz)) - 1)] for u in under]); w = np.linspace(0, 1, WALL)[:, None]; z = z0 + (top - z0)[None] * w; wall = np.stack([r(z) * e[:, 0], r(z) * e[:, 1], z], 2)
        rim = wall[-1]; mid = rim.mean(0); mid[2] = np.clip((d - mid[:2] @ N[:2]) / max(N[2], .2), z0, z1); f = np.linspace(1, .02, TOP)[:, None, None]; seen[o.name] = np.concatenate([wall.reshape(-1, 3), (mid + (rim - mid) * f).reshape(-1, 3)]); P[on(o.name)] = seen[o.name]
    full = np.array([bool(abs(p[:, 0]).max()) for p in P]); f = [*sheet(WALL, ROUND, False), *[tuple(WALL * ROUND + i for i in q) for q in sheet(TOP, ROUND, False)], tuple(range(ROUND))[::-1], tuple(range((WALL + TOP - 1) * ROUND, (WALL + TOP) * ROUND))]; print('tea', len(seen), 'states of the film, none at', int((~full).sum()), 'pictures', flush=True); return P, f
RINGS, SIDES = 22, 10
def falls(name):   # a stream of the film, one tube at a picture, as one tube of always the same points; before and after it its bone makes it too small to be seen (a tube without any width would lose its triangles on the way in)
    n = C.scene.frame_end + 1; got = {}; a = np.arange(SIDES) * 2 * math.pi / SIDES
    for o in D.objects:
        if o.name.split('.')[0] != name: continue
        k = int(np.argmax(on(o.name))); v = corners(o.data).reshape(-1, 14, 3)
        if k not in got or len(v) > len(got[k]): got[k] = v
    P = np.zeros((n, RINGS * SIDES, 3)); ks = sorted(got)
    for k in ks:
        v = got[k]; c = v.mean(1); r = np.linalg.norm(v - c[:, None], axis=2).mean(1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; t = np.linspace(0, s[-1], RINGS); c = np.stack([np.interp(t, s, c[:, i]) for i in range(3)], 1); r = np.interp(t, s, r)
        d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; x = np.cross(d, [.31, .95, .1]); x /= np.linalg.norm(x, axis=1, keepdims=True); y = np.cross(d, x); P[k] = (c[:, None] + r[:, None, None] * (x[:, None] * np.cos(a)[None, :, None] + y[:, None] * np.sin(a)[None, :, None])).reshape(-1, 3)
    print(name, len(ks), 'pictures,', ks[0], 'to', ks[-1], flush=True); return P, sheet(RINGS, SIDES, True), ks

def props():
    bpy.ops.wm.open_mainfile(filepath=str(FILM)); C.scene.frame_set(0); at = {b: ways(o) for b, o in dict(door='leaf', kettle='KETTLE', spoon='SPOON', glass='GLASS', eye='CAM').items()}; there = on(next(o.name for o in D.objects['KETTLE'].children_recursive if o.type == 'MESH'))
    T, tf = tea(); fall = {k: falls(k) for k in ('spill', 'stream')}; dg = C.evaluated_depsgraph_get(); L = json.loads((OUT / 'layout.json').read_text(encoding='utf-8'))['shots']['H01a']['items']; spoon = []
    for o in D.objects['SPOON'].children_recursive: m = D.meshes.new_from_object(o.evaluated_get(dg)); m.transform(D.objects['SPOON'].matrix_world.inverted() @ o.matrix_world); spoon.append(m)
    old = set(D.objects); bpy.ops.import_scene.gltf(filepath=str(THINGS)); C.view_layer.update(); new = {o.name.split('.')[0]: o for o in D.objects if o not in old and o.type == 'MESH'}; mats = {m.name.split('.')[0]: m for o in new.values() for m in o.data.materials if m}; made = []
    def thing(name, me, bone, M):   # M: from its own measures to where it stands while nothing has moved
        o = D.objects.new(name, me); C.scene.collection.objects.link(o); me.transform(Matrix(M.tolist())); o.vertex_groups.new(name=bone).add(range(len(me.vertices)), 1, 'REPLACE'); made.append(o); return o
    def own(name, pos, yaw=0.):   # a model of the game in its own measures
        m = new[name].data.copy(); m.transform(new[name].matrix_world); M = np.eye(4); M[:3, :3] = Z3(-math.radians(yaw)); M[:3, 3] = -M[:3, :3] @ np.array(pos); m.transform(Matrix(M.tolist())); return m
    rest = {b: M[0].copy() for b, M in at.items()}; rest['kettle'] = at['kettle'][-1].copy(); g = L['glass_eli']['pos']; table = [.76]
    thing('Door', own('Door', (2.33, -.425, .005)), 'door', rest['door']); thing('Kettle', own('Kettle', L['kettle']['pos'], L['kettle']['yaw']), 'kettle', rest['kettle']); thing('Glass', own('Glass', (g[0], g[1], .7655)), 'glass', rest['glass'])
    for k, (x, y, yaw) in enumerate(((-.34, .37, 20), (.300, .300, 190))): M = np.eye(4); M[:3, :3] = Z3(math.radians(yaw)); M[:3, 3] = x, y, .76; thing(f'Saucer{k}', own('Saucer', (*g[:2], .76)), 'root', M)
    for m in spoon: m.materials.clear(); m.materials.append(mats['Steel']); thing('Spoon', m, 'spoon', rest['spoon'])
    kept = {}
    def flows(name, P, f, bone, mat, ks, R):   # the first of its shapes is the mesh, the others come in one after the other
        me = D.meshes.new(name); me.from_pydata(P[ks[0]].tolist(), [], f); me.materials.append(mats[mat]); me.shade_smooth(); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.zeros(len(me.loops) * 2, np.float32)); o = thing(name, me, bone, R); o.shape_key_add(name='Basis', from_mix=False); t = np.arange(len(P)); put = 0
        for i, k in enumerate(ks[1:], 1):
            if np.linalg.norm(P[k] - P[ks[0]], axis=1).max() < 1e-5: continue   # as it was at first
            put += 1; o.shape_key_add(name=f'{name}{i:02d}', from_mix=False).data.foreach_set('co', (P[k] @ R[:3, :3].T + R[:3, 3]).astype(np.float32).ravel()); x, y = [k], [1.]
            if ks[i - 1] < k: x, y = [ks[i - 1], *x], [0., *y]
            if i + 1 < len(ks): x, y = [*x, ks[i + 1]], [*y, 0.]
            kept[f'{name}{i:02d}'] = np.interp(t, x, y)
        print(name, put, 'shapes of', len(me.vertices), 'points', flush=True)
    flows('tea', T, tf, 'glass', 'Tea', keyed(T, .0012), rest['glass']); seen = dict(kettle=there)
    for k, (P, f, ks) in fall.items():
        rest[k] = np.eye(4); rest[k][:3, 3] = P[ks[0]].reshape(RINGS, SIDES, 3)[0].mean(0); at[k] = np.repeat(rest[k][None], len(P), 0); seen[k] = (np.arange(len(P)) >= ks[0]) & (np.arange(len(P)) <= ks[-1]); flows(k, P, f, k, 'Stream', sorted({*ks[::2], ks[-1]}), np.eye(4))
    C.scene.frame_set(900); lit = [dict(name=o.name[4:], pos=[round(x, 4) for x in o.matrix_world.translation], to=[round(x, 3) for x in -o.matrix_world.col[2].xyz] if o.data.type == 'AREA' else None, watt=round(o.data.energy, 3), kelvin=o.data.temperature if o.data.use_temperature else None, size=round(o.data.size if o.data.type == 'AREA' else o.data.shadow_soft_size, 3), shines=o.visible_glossy)
           for o in D.objects if o.type == 'LIGHT' and not o.light_linking.receiver_collection]; (TMP / 'lights.json').write_text(json.dumps(lit)); C.scene.frame_set(0)
    eye = at['eye']; at['eyeto'] = eye.copy(); at['eyeto'][:, :3, 3] = eye[:, :3, 3] - eye[:, :3, 2]; at['eyeup'] = eye.copy(); at['eyeup'][:, :3, 3] = eye[:, :3, 3] + eye[:, :3, 1]; rest.update({b: at[b][0].copy() for b in ('eyeto', 'eyeup')})   # a metre before him and a metre over him
    ar = D.armatures.new('RoomProps_Rig'); rig = D.objects.new('RoomProps_Rig', ar); C.scene.collection.objects.link(rig); C.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); root = ar.edit_bones.new('root'); root.head, root.tail = (0, 0, 0), (0, 0, .1)
    for b, M in rest.items(): e = ar.edit_bones.new(b); e.head = M[:3, 3]; e.tail = M[:3, 3] + [0, 0, .05]; e.parent = root
    bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in made]; C.view_layer.objects.active = next(o for o in made if o.name == 'tea'); bpy.ops.object.join(); b = C.view_layer.objects.active; b.name = b.data.name = 'RoomProps'; [setattr(k, 'value', 0) for k in b.data.shape_keys.key_blocks]; b.parent = rig; b.modifiers.new('Armature', 'ARMATURE').object = rig; rig.select_set(True)
    for m in mats.values(): m.name = 'film'
    for k, m in mats.items(): m.name = k
    bpy.ops.export_scene.gltf(filepath=str(TMP / 'RoomProps.glb'), export_format='GLB', use_selection=True, export_yup=True, export_animations=False, export_morph=True, export_morph_normal=True, export_skins=True, export_def_bones=False, export_image_format='AUTO')
    (OUT / 'RoomProps.glb').write_bytes((TMP / 'RoomProps.glb').read_bytes()); np.savez_compressed(TMP / 'RoomProps.npz', **{k: v.astype(np.float32) for k, v in kept.items()}); np.savez_compressed(TMP / 'ways.npz', **{f'seen_{b}': v for b, v in seen.items()}, **{f'at_{b}': M for b, M in at.items()}, **{f'rest_{b}': M for b, M in rest.items()}); print('RoomProps', len(b.data.vertices), 'points', len(kept), 'shapes', (TMP / 'RoomProps.glb').stat().st_size, flush=True)

# ---- the acts, into the file the game plays (Tools/reel.py)
sys.path.insert(0, str(Path(__file__).resolve().parent)); import reel
def poses(cast):   # how every bone has moved out of its rest, at every picture; the shapes of every body in it
    bpy.ops.wm.open_mainfile(filepath=str(FILM)); f0, f1 = C.scene.frame_start, C.scene.frame_end; face = {n: faces(n) for n in cast}; rigs = {w: D.objects[f'{w}_Rig'] for w in {WHO[n][0] for n in cast}}
    D.batch_remove([o for o in D.objects if o not in rigs.values()]); names = {w: [b.name for b in r.data.bones] for w, r in rigs.items()}; back = {w: np.linalg.inv(np.array([np.array(b.matrix_local) for b in r.data.bones])) for w, r in rigs.items()}; M = {w: np.zeros((f1 - f0 + 1, len(names[w]), 4, 4)) for w in rigs}
    for n in cast:   # the body it goes to was baked from another film: it has to stand the same at rest
        own, _, rest = reel.bones(OUT / f'{n}.glb'); r = rigs[WHO[n][0]].data.bones; off = max(np.abs(reel.CONV @ np.array(r[b].matrix_local) @ reel.CONV.T - rest[i])[:3, 3].max() for i, b in enumerate(own) if b in r); print(n, 'rests within', round(off * 1000, 2), 'mm', flush=True); assert off < .002, n
    for f in range(f0, f1 + 1):
        C.scene.frame_set(f)
        for w, r in rigs.items(): M[w][f - f0] = np.array(r.matrix_world) @ np.array([np.array(r.pose.bones[b].matrix) for b in names[w]]) @ back[w]
    return {w: (names[w], M[w]) for w in rigs}, face
def faces(name):   # what this film does with the shapes that its body has
    out = {}; n = C.scene.frame_end - C.scene.frame_start + 1; know = json.loads((OUT / 'bodies.json').read_text())[name]
    for part in WHO[name][1]:
        o = D.objects.get(part)
        if not o: continue
        if o.data.shape_keys:
            v = curves(o.data.shape_keys)
            for k in o.data.shape_keys.key_blocks[1:]:
                if k.name in know: out[k.name] = v.get((f'key_blocks["{k.name}"].value', 0), np.full(n, k.value))
        own = curves(o)
        for k, x in know.items():
            if x.get('part') == part: got = [own[(f'modifiers["{m}"].strength', 0)] / top for m, top in x['mods'].items() if (f'modifiers["{m}"].strength', 0) in own]; out.update({k: np.mean(got, 0)} if got else {})
    return out
def between(M, x):   # the frames M (n, j, 4, 4) at a broken moment x of the film's pictures
    x = np.clip(np.asarray(x, float), 0, len(M) - 1); i = np.floor(x).astype(int); k = np.minimum(i + 1, len(M) - 1); t = (x - i)[:, None, None, None]; R = M[i] * (1 - t) + M[k] * t; u, _, v = np.linalg.svd(R[..., :3, :3]); R[..., :3, :3] = u @ v; return R   # two neighbours are close enough for that
# sound, when in the film, how loud, from where (a bone of the things, or NigarHere.<bone>)
def heard():
    D_ = DOOR; S = 'NigarHere.ball_%s'
    return [('step_wetwood', D_ - .72, .30, S % 'r'), ('step_wetwood', D_ - .18, .42, S % 'l'), ('door_latch', D_ - .06, .55, 'door'), ('door_creak', D_ + .20, .40, 'door'), ('door_creak', 19.31, .16, 'door'), ('door_shut2', 20.87, .80, 'door'), ('door_plank', 20.98, .25, 'door'),
            *[('step_wetwood', t, v, S % f) for f, t, v in (('r', 17.23, .60), ('l', 17.70, .55), ('r', 19.00, .55), ('l', 19.53, .55), ('r', 20.10, .50), ('l', 20.63, .45), ('r', 21.13, .35))], ('cloth_move', 17.75, .22, 'NigarHere.spine_03'), ('kettle_put', 21.90, .50, 'kettle'),
            ('cloth_move', 4.15, .20, 'eye'), ('cloth_move', 10.1, .18, 'eye'), ('cloth_move', 26.0, .12, 'NigarHere.hand_l'), ('cloth_move', 28.75, .16, 'eye'), ('glass_put', 29.19, .15, 'glass'), ('cloth_move', 29.60, .16, 'NigarHere.spine_03'), ('cloth_move', 30.45, .20, 'NigarHere.spine_03'), ('tea_pour', 31.30, .32, 'glass'), ('glass_put', 33.54, .45, 'glass'),
            ('kettle_lift', 34.34, .30, 'kettle'), ('tea_pour', 35.69, .75, 'glass'), ('kettle_put', 38.44, .45, 'kettle'), ('tea_stir', 40.04, .60, 'spoon'), ('glass_put', 42.59, .16, 'spoon'), ('glass_put', 43.34, .13, 'glass'), ('cloth_move', 43.70, .18, 'NigarHere.spine_03'), ('cloth_move', 44.10, .20, 'eye'), ('cloth_move', 46.55, .12, 'NigarHere.hand_l'), ('cloth_move', 47.65, .18, 'eye')]

def acts():
    P, F = poses(HERE_ALL); W = np.load(TMP / 'ways.npz'); F['RoomProps'] = dict(np.load(TMP / 'RoomProps.npz')); at = {k[3:]: W[k] for k in W if k.startswith('at_')}; home = {k: W[f'rest_{k}'] for k in at}; seen = {k[5:]: W[k] for k in W if k.startswith('seen_')}; first = int(seen['kettle'].argmax()); said = {}; moved = {n: {} for n in (*HERE_ALL, 'RoomProps')}; blink = lambda t, at_: np.clip(1 - np.abs(t - at_) / .085, 0, 1)
    for act, (long, his, hers, face) in ACTS.items():
        t = np.arange(round(long * FPS) + 1) / FPS; at_film = lambda f: np.array([f(x) for x in t]) * FPS; said[act] = dict(long=float(t[-1]), curves={}, sounds=[]); x = at_film(his)
        for name in HERE_ALL:
            who = WHO[name][0]
            y = x if who == 'Eli' else hers and at_film(hers)
            if y is None: continue
            names, M = P[who]; Q = between(M, y); moved[name][act] = {b: (Q[:, i], None) for i, b in enumerate(names)}; z = at_film(face) if face else y; out = {}
            for k, v in F[name].items(): out[k] = np.interp(z if who == 'Nigar' and not any(w in k for w in ('fold', 'qabaq')) else y, np.arange(len(v)), v)
            if who == 'Nigar' and act.endswith('_Loop'):
                for k in ('blinkL', 'blinkR'): out[k] = np.maximum(out[k], np.maximum(blink(t, 1.7), blink(t, long - 1.1)))
            said[act]['curves'][name] = out
        said[act]['curves']['RoomProps'] = {k: np.interp(x, np.arange(len(v)), v) for k, v in F['RoomProps'].items()}; T = {}
        tint = np.clip((x / FPS - 31.45) / 1.1, 0, 1); tint = tint * tint * (3 - 2 * tint)   # the cold tea in the water of the basin: no shape, the game reads it for the water's colour
        if tint.max() > 0: said[act]['curves']['RoomProps']['_water'] = tint
        for b, M in at.items():
            back = np.linalg.inv(home[b]); y = x if b != 'kettle' else np.maximum(x, first); size = np.where(seen[b][np.clip(np.round(x).astype(int), 0, len(seen[b]) - 1)], 1., .001) if b in seen else None
            Q = between(M[:, None], y)[:, 0] @ back; T[b] = (Q, size)
        moved['RoomProps'][act] = T
        if not act.endswith('_Loop'): a, b = his(0), his(long); said[act]['sounds'] = [[s, round(w - a, 3), v, o] for s, w, v, o in heard() if a <= w < b and not (act == 'Knock' and w > 15)]   # her steps outside belong to her coming in
    whole = {n: (OUT / f'{n}.glb', m, {a: said[a]['curves'].get(n, {}) for a in m}) for n, m in moved.items()}; whole['Things'] = whole.pop('RoomProps'); print('reel', reel.write(ROOT / 'Content/Genesis/Stages/otaq.reel', {n: reel.tracks(*w) for n, w in whole.items()}), 'bytes')
    for v in said.values(): v.pop('curves')
    (OUT / 'acts.json').write_text(json.dumps(dict(acts=said, lights=json.loads((TMP / 'lights.json').read_text())), separators=(',', ':')), encoding='utf-8'); print('acts', {a: (round(v['long'], 2), len(v['sounds'])) for a, v in said.items()})
if __name__ == '__main__':
    TMP.mkdir(exist_ok=True)
    if 'bodies' in DO:
        for n in HERE_ALL:
            if not {*DO} & {*WHO}: body(n)
        for n in DO:
            if n in WHO: body(n)
    if 'props' in DO: props()
    if 'acts' in DO: acts()
