"""Any scene of the story that was moved in Blender (design: otaq-oyun/insanlar/sehne-<n>; the rules such a file keeps: SEHNE-BLEND.md) to a stage the game plays (FGXRoom), beside the first one's Tools/room_acts.py.
Art/genesis/stages/<stage>/scene.json, by hand, says what cannot be read out of the film:
  {"cast": ["NigarHere", ...],                                  bodies of Art/genesis/room that are in it
   "acts": {"Come": {"from": 24, "to": 33}, "Still_Loop": {"sway": [6.5, 9.8, 6]}},   seconds of the film; sway: there and back softly, so many seconds long, a wait without a seam
   "sounds": [["door_latch", 24.3, 0.5, "leaf"]],               sound, second of the film, how loud, from which bone (a thing's name, eye, or NigarHere.ball_l)
   "steps": ["step_wetwood", {"Eli": 1, "Nigar": 0.8}],         the floor's sound, and how loud each of them walks: when a foot comes down is read out of the film
   "lit": 20, "ev": 0, "clock": 1329, "night": true, "reach": 9, "stays": ["RadioLamp"], "own": ["radio"]}   when its lamps are read; how much brighter than the film; white: which lamp is white, if not as in the film; own: a thing whose model is taken from the film though it says gx;
   "set": "s22" (or "/otaq", the first scene's room): where it is played was brought in with that stage already, all but the pieces of "without", and only what is new here ("new": ["TAPE"]) comes from this film; "apart": what stands still here and moves in a later film: a piece of its own (GX_<stage>_Apart), so that one can leave it out; "hug": {"WRITING": "WALL"}: a thin thing that has to lie close to another; "names": {"frost": "Frost"}: what a material of the film is to be called, so that room_import.py knows it (Frost, Line, Glass, Pane, ...); "eye": where the far things are painted from, if not from the middle of his way
Out of the film come: Props.glb, a bone for every thing of THINGS and every part of one that moves by itself, and his eyes; GX_<stage>.glb, what stands still in SET and is no model of the room; stage.json (where all stands, the lamps),
acts.json and Content/Genesis/Stages/<stage>.reel. What is farther than 40 m, and the sky, become one picture all round (GX_<stage>_Far); what is painted by a formula is baked, many things on one sheet. A lamp or a glowing thing that changes in the film changes in the acts (the shapes _lamp<n>, _glow_<material>
of the things), and one that turns has two bones of theirs (lamp<n>, lampto<n>). Then Tools/room_set.py writes the stage's own file, and Tools/room_import.py brings the models in.
  python3 Tools/stage_acts.py <scene.blend> <stage> <scratch folder> [tell] [set] [props] [acts]    (needs bpy; tell: only says what is in the film; no word: the other three)"""
import json, math, re, sys, time
import numpy as np
from pathlib import Path
FILES = Path('/mnt/project-files/design/otaq-oyun/files'); HERE = Path(__file__).resolve().parent; FILM, STAGE, TMP, *DO = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), *sys.argv[4:]
sys.path.insert(0, str(HERE)); sys.argv = ['room_acts.py', str(FILM), str(FILES), str(TMP)]
import bpy, glb_slim, reel
import room_acts as R
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
D, C, FPS, ROOM = bpy.data, bpy.context, R.FPS, R.OUT; OUT = R.ROOT / 'Art/genesis/stages' / STAGE; MOST = 2048
COLD = {'Clock': -2, 'RadioLamp': -1}; STAYS = ('RadioLamp', 'Fire', 'Bounce.003')   # as in room_set.py: red and green, by no temperature; what burns without the generator
word = lambda s: re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_'); base = lambda s: re.sub(r'\.\d{3}$', '', s)
T0 = time.time(); clock = lambda: f'{time.time() - T0:.0f} s'
def film():
    bpy.ops.wm.open_mainfile(filepath=str(FILM))
    for o in D.objects:   # what is hidden from the view too does not follow the one it hangs on: hide_render alone says when it is there
        for b in (b for l in (o.animation_data.action.layers if o.animation_data and o.animation_data.action else ()) for t in l.strips for b in t.channelbags): [b.fcurves.remove(f) for f in list(b.fcurves) if f.data_path == 'hide_viewport']
        o.hide_viewport = False
    C.scene.frame_set(C.scene.frame_start)
    for old, new in (told().get('names', {}) if (OUT / 'scene.json').exists() else {}).items():
        if (m := D.materials.get(old)): m.name = new
def brightest():   # what shines and changes goes into the file as bright as it gets
    for m in D.materials:
        for (path, _), v in (R.curves(m.node_tree).items() if m.node_tree else ()):
            if path.endswith('inputs["Emission Strength"].default_value'): n = m.node_tree.nodes[path.split('"')[1]]; m.node_tree.animation_data_clear(); n.inputs['Emission Strength'].default_value = float(v.max())
        n = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.node_tree else None
        if n and not n.inputs['Emission Color'].links and not n.inputs['Emission Strength'].links and n.inputs['Emission Strength'].default_value * max(n.inputs['Emission Color'].default_value[:3]) > .3 and not simple(m):   # a lamp, the digits of a clock: painted on a sheet they would shine no more, so the little that is painted on them goes
            for i in n.inputs:
                for l in list(i.links): m.node_tree.links.remove(l)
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
CLEAR = ('Glass', 'KettleGlass', 'Pane', 'Drop', 'Water', 'Tea', 'Stream', 'Frost', 'Line', 'Steam', 'Veil', 'Beam', 'Layer', 'Swell')   # room_import.py has materials of its own for these
def leafed(m):   # a written page: its picture goes straight into its colour, and only a grain of noise lies over it. Without the grain it keeps its own picture, and one can read it
    for b in (n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED') if m and m.node_tree else ():
        c, n = b.inputs['Base Color'], b.inputs['Normal']
        if not (c.is_linked and c.links[0].from_node.type == 'TEX_IMAGE' and n.is_linked and n.links[0].from_node.type == 'BUMP'): continue
        todo, all_ = [n.links[0].from_node], set()
        while todo: x = todo.pop(); all_.add(x); todo += [l.from_node for i in x.inputs for l in i.links if l.from_node not in all_]
        if {x.type for x in all_} <= {'BUMP', 'TEX_NOISE', 'TEX_COORD', 'MAPPING', 'UVMAP'}: m.node_tree.links.remove(n.links[0])
def kind(m):   # simple: goes as it is; clear, bulb: by a name that room_import.py knows; sheet: has to be painted onto one
    leafed(m)
    if m is None or simple(m): return 'simple'
    if base(m.name).split('_')[-1] in CLEAR: return 'clear'
    out = next(n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); top = out.inputs[0].links[0].from_node if out.inputs[0].links else None; types = {n.type for n in m.node_tree.nodes}
    if top and top.type == 'EMISSION' and not top.inputs[0].links: return 'bulb'
    if types & {'BSDF_TRANSPARENT', 'BSDF_REFRACTION', 'BSDF_GLASS'}: return 'clear'
    if any(n.type == 'BSDF_PRINCIPLED' and n.inputs['Alpha'].links for n in m.node_tree.nodes): return 'cut'   # worn paint on a wall: only where it is
    return 'sheet'
def renamed(m):   # the clear ones and the bulbs, as the file can say them
    k = kind(m); n = base(m.name)
    if k == 'clear' and n.split('_')[-1] not in CLEAR: f = D.materials.get(f'{n}_Pane') or R.material(f'{n}_Pane', flat=(.9, .95, .95), rough=.05); return f
    if n.split('_')[-1] == 'Line' and not simple(m):   # a line that beats on a screen: the game draws it, and needs only its colour and how bright it is
        e = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Emission Color'].default_value[:]; bright = max((v.max() for (p, _), v in R.curves(m.node_tree).items() if 'BRIGHT' in p), default=9.); m.name = 'was'; f = R.material(n, flat=(0, 0, 0)); x = f.node_tree.nodes['Principled BSDF']; x.inputs['Emission Color'].default_value = e; x.inputs['Emission Strength'].default_value = bright
        for o in D.objects:
            for q in getattr(o, 'material_slots', ()): q.material = f if q.material == m else q.material
        return f
    if k == 'bulb':
        if (f := D.materials.get(f'{n}_Bulb')): return f
        e = next(x for x in m.node_tree.nodes if x.type == 'EMISSION'); f = R.material(f'{n}_Bulb', flat=(0, 0, 0)); x = f.node_tree.nodes['Principled BSDF']; x.inputs['Emission Color'].default_value = e.inputs[0].default_value; x.inputs['Emission Strength'].default_value = e.inputs[1].default_value; return f
    return m
area = lambda n: sum(p.area for p in n.data.polygons)
def inner(n, way):   # of what is wider than a room's wall is high, only the side that he can ever see
    me = n.data; P = R.corners(me)
    if not len(P) or (P.max(0) - P.min(0)).max() < 2.5 or me.shape_keys: return
    c, d = np.empty(len(me.polygons) * 3, np.float32), np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('center', c); me.polygons.foreach_get('normal', d); c, d = c.reshape(-1, 3), d.reshape(-1, 3); see = np.zeros(len(c), bool)
    for e in way: see |= ((e - c) * d).sum(1) > -.05
    if see.all(): return
    import bmesh; b = bmesh.new(); b.from_mesh(me); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[i] for i in np.flatnonzero(~see)], context='FACES'); b.to_mesh(me); b.free()
def sheets(ps, name, fine=420, room=52.):   # what is painted by a formula: joined, laid out flat together, and painted onto as few sheets as hold it, `fine` dots to the metre; the big ones alone. The rest comes back as it was
    todo, done = [], []
    for n in ps:
        me = n.data
        for k, m in enumerate(me.materials):
            if m and kind(m) in ('clear', 'bulb'): me.materials[k] = renamed(m)
        kinds = {kind(m) for m in me.materials} if len(me.materials) else {'simple'}
        if kinds == {'cut'}:
            for m in me.materials: m.name = f'{base(m.name)}_opacity'; R.SIZE[m.name] = 2048   # by this name it is painted with its holes
            paint(n); done.append(n); continue
        if 'sheet' not in kinds or me.shape_keys: paint(n) if me.shape_keys else (me.materials.append(D.materials.get('Plain') or R.material('Plain', flat=(.5, .5, .5))) if not len(me.materials) else None); done.append(n); continue
        if len(kinds) > 1:   # apart by what they are
            old = set(D.objects); bpy.ops.object.select_all(action='DESELECT'); n.select_set(True); C.view_layer.objects.active = n; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
            for x in [n, *(o for o in D.objects if o not in old)]: (todo if kind(x.data.materials[x.data.polygons[0].material_index] if len(x.data.polygons) else None) == 'sheet' else done).append(x)
        else: todo.append(n)
    todo = [(area(n), i, n) for i, n in enumerate(todo) if len(n.data.polygons)]; todo.sort(key=lambda x: -x[0]); groups = []
    for a, _, n in todo:
        g = next((g for g in groups if g[0] + a <= room), None)
        if g: g[0] += a; g[1].append(n)
        else: groups.append([a, [n]])
    for i, g in enumerate(groups):
        for n in g[1]:
            for u in [u.name for u in n.data.uv_layers if not u.active_render]: n.data.uv_layers.remove(n.data.uv_layers[u])
            if n.data.uv_layers: n.data.uv_layers[0].name = 'Film'
        whole = sum(area(n) for n in g[1]); bpy.ops.object.select_all(action='DESELECT'); [n.select_set(True) for n in g[1]]; o = C.view_layer.objects.active = g[1][0]
        if len(g[1]) > 1: bpy.ops.object.join()
        need = math.sqrt(whole / .55) * fine; z = next((z for z in (512, 1024, 2048) if need <= z * 1.25), 4096); o.name = f'{name}{i}'; sheet(o, z); done.append(o); print('   sheet', o.name, len(g[1]), 'things', round(whole, 1), 'square metres on', z, 'dots,', round(z * math.sqrt(.55 / whole)), 'to the metre', clock(), flush=True)
    return done
def sheet(o, z):   # all its slots onto one: colour, what shines and how (the green and the blue of it), and its bumps
    me = o.data; S = C.scene; S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = 1; S.cycles.use_denoising = False; S.render.threads_mode = 'AUTO'
    if 'Film' not in me.uv_layers: me.uv_layers.new(name='Film')
    me.uv_layers['Film'].active_render = True; me.uv_layers.active = me.uv_layers.new(name='Game'); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); C.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=3. / z, area_weight=0., correct_aspect=True); bpy.ops.object.mode_set(mode='OBJECT')
    pics = {w: D.images.new(f'{o.name}_{w}', z if w != 'O' else z // 2, z if w != 'O' else z // 2) for w in 'CON'}; put = []
    for m in {m for m in me.materials if m}:
        t = m.node_tree; out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None); put.append(dict(t=t, out=out, b=b, was=out.inputs[0].links[0].from_socket, node=t.nodes.new('ShaderNodeTexImage'), e=t.nodes.new('ShaderNodeEmission')))
        for n in list(t.nodes):   # where it was on the thing by itself, as the film had it
            if n.type == 'TEX_COORD':
                for w, at in (('Object', 'film_obj'), ('Generated', 'film_gen')):
                    if n.outputs[w].links and at in me.attributes: q = t.nodes.new('ShaderNodeAttribute'); q.attribute_name = at; [t.links.new(q.outputs['Vector'], l.to_socket) for l in list(n.outputs[w].links)]
            elif n.type == 'UVMAP': n.uv_map = 'Film'
        for n in [n for n in t.nodes if n.type == 'TEX_IMAGE' and n.projection == 'BOX' and n.inputs[0].links and 'film_box' in me.attributes]:   # laid on from six sides: which side it is a face looks to was told by the thing's own axes, and those are gone where it stood turned
            new = lambda k, **a: (q := t.nodes.new(f'ShaderNode{k}'), [setattr(q, *kv) for kv in a.items()])[0]; link = t.links.new
            def calc(op, a, b): q = new('Math', operation=op); [link(v, i) if hasattr(v, 'links') else setattr(i, 'default_value', v) for v, i in zip((a, b), q.inputs)]; return q.outputs[0]
            p, s = new('SeparateXYZ'), new('SeparateXYZ'); link(n.inputs[0].links[0].from_socket, p.inputs[0]); link(new('Attribute', attribute_name='film_box').outputs['Vector'], s.inputs[0]); x, y, zz = p.outputs; ax, ay, az = s.outputs
            u = calc('SUBTRACT', calc('ADD', calc('MULTIPLY', calc('SUBTRACT', ax, az), calc('SUBTRACT', y, .5)), .5), calc('MULTIPLY', ay, calc('SUBTRACT', x, .5))); v = calc('ADD', zz, calc('MULTIPLY', calc('ABSOLUTE', az, 0.), calc('SUBTRACT', x, zz)))
            f, c, mix = new('TexImage', image=n.image, interpolation=n.interpolation, extension=n.extension), new('CombineXYZ'), new('Mix', data_type='RGBA'); link(u, c.inputs[0]); link(v, c.inputs[1]); link(c.outputs[0], f.inputs[0]); goes = [l.to_socket for l in n.outputs['Color'].links]
            link(new('Attribute', attribute_name='film_turned').outputs['Fac'], mix.inputs[0]); link(n.outputs['Color'], mix.inputs[6]); link(f.outputs['Color'], mix.inputs[7]); [link(mix.outputs[2], g) for g in goes]
    def feed(p, what, sock):
        i = p['b'].inputs[what] if p['b'] else None
        if i is None: sock.default_value = .5 if sock.type == 'VALUE' else (.5, .5, .5, 1)
        elif i.links: p['t'].links.new(i.links[0].from_socket, sock)
        elif sock.type == 'VALUE': sock.default_value = i.default_value
        else: sock.default_value = tuple(i.default_value)
    for w in 'CON':
        img = pics[w]; img.colorspace_settings.name = 'sRGB' if w == 'C' else 'Non-Color'
        for p in put:
            t = p['t']; p['node'].image = img; t.nodes.active = p['node']; p['node'].select = True; [t.links.remove(l) for l in list(p['e'].inputs[0].links)]
            if w == 'C': feed(p, 'Base Color', p['e'].inputs[0])
            elif w == 'O': j = t.nodes.new('ShaderNodeCombineColor'); j.inputs[0].default_value = 1; feed(p, 'Roughness', j.inputs[1]); feed(p, 'Metallic', j.inputs[2]); t.links.new(j.outputs[0], p['e'].inputs[0])
            t.links.new(p['was'] if w == 'N' else p['e'].outputs[0], p['out'].inputs[0])
        S.cycles.samples = 8 if w == 'N' else 4   # a weave finer than the sheet's dots, looked at once for each dot, comes out as broad ribs that nobody made
        bpy.ops.object.bake(type='NORMAL' if w == 'N' else 'EMIT', use_clear=True, margin=max(4, z // 512), margin_type='EXTEND'); img.pack()
    m = R.material(o.name, pics['C'], pics['O'], pics['N'], rough=.6); me.materials.clear(); me.materials.append(m); me.polygons.foreach_set('material_index', np.zeros(len(me.polygons), np.int32)); me.uv_layers.remove(me.uv_layers['Film']); me.uv_layers['Game'].name = 'UVMap'
READY = {}   # what has no shapes, looked at all together: after every new object Blender would work out the whole film again
def ahead(os): d = C.evaluated_depsgraph_get(); READY.update({o: D.meshes.new_from_object(o.evaluated_get(d), preserve_all_data_layers=True, depsgraph=d) for o in os if not (o.type == 'MESH' and o.data.shape_keys)}); return os
def mesh(o):   # as it looks with all its modifiers, and the shapes it can take: a new object in the world's place
    keys = [k.name for k in o.data.shape_keys.key_blocks][1:] if o.type == 'MESH' and o.data.shape_keys else []
    if o.type == 'MESH' and o.data.shape_keys: o.data.shape_keys.animation_data_clear(); [setattr(o.data.shape_keys.key_blocks[k], 'value', 0) for k in keys]
    see = lambda: (o.update_tag(), C.view_layer.update(), o.evaluated_get(C.evaluated_depsgraph_get()))[2]; me = READY.pop(o, None) or D.meshes.new_from_object(see(), preserve_all_data_layers=True, depsgraph=C.evaluated_depsgraph_get()); at = R.corners(me); shapes = {}
    for k in keys:
        b = o.data.shape_keys.key_blocks[k]; b.slider_max = max(1, b.slider_max); b.value = 1; p = R.solid(o, (see(), C.evaluated_depsgraph_get())[1]).astype(float); b.value = 0
        assert len(p) == len(at), f'{o.name}: its shape {k} changes how many points it has'
        if np.linalg.norm(p - at, axis=1).max() > 1e-5: shapes[k] = p
    me.attributes.new('film_obj', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', at.astype(np.float32).ravel()); lo, hi = (at.min(0), at.max(0)) if len(at) else (np.zeros(3), np.ones(3)); me.attributes.new('film_gen', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', ((at - lo) / np.maximum(hi - lo, 1e-6)).astype(np.float32).ravel())
    N = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('normal', N); N = N.reshape(-1, 3); side = np.zeros_like(N); most = np.abs(N).argmax(1); side[np.arange(len(N)), most] = np.sign(N[np.arange(len(N)), most]); turn = np.array(o.matrix_world.to_quaternion().to_matrix())
    me.attributes.new('film_box', 'FLOAT_VECTOR', 'FACE').data.foreach_set('vector', side.ravel()); me.attributes.new('film_turned', 'FLOAT', 'FACE').data.foreach_set('value', np.full(len(N), float(np.abs(turn - np.eye(3)).max() > .02), np.float32))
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
        if max(i.size) > (4096 if '_Sheet' in i.name else MOST) and '_Far' not in i.name: i.scale(*(max(1, round(s * MOST / max(i.size))) for s in i.size)); i.pack()
    return bool({m for m in used if any(l.to_socket.name == 'Alpha' for l in m.node_tree.links)})
def ship(what, f, cut, **more):
    bpy.ops.object.select_all(action='DESELECT')
    for x in what: x.hide_set(False); x.hide_viewport = x.hide_render = False; x.select_set(True)
    for i in D.images:
        if cut and i.name in {x.image.name for m in D.materials if m.node_tree for x in m.node_tree.nodes if x.type == 'TEX_IMAGE' and x.image} and i.depth in (24, 48): i.file_format = 'JPEG'
    bpy.ops.export_scene.gltf(filepath=str(TMP / f.name), export_format='GLB', use_selection=True, export_yup=True, export_animations=False, export_image_format='AUTO' if cut else 'JPEG', export_jpeg_quality=92, **more)
    f.parent.mkdir(parents=True, exist_ok=True); glb_slim.slim(TMP / f.name); f.write_bytes((TMP / f.name).read_bytes()); return f.stat().st_size
def one(parts, name):   # several objects as one
    bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in parts]; C.view_layer.objects.active = next((x for x in parts if x.data.shape_keys), parts[0])
    for x in parts:
        while len(x.data.uv_layers) > 1: x.data.uv_layers.remove(x.data.uv_layers[-1])
        if x.data.uv_layers: x.data.uv_layers[0].name = 'UVMap'
        for a in [a.name for a in x.data.color_attributes]: x.data.color_attributes.remove(x.data.color_attributes[a])
        for a in ('film_obj', 'film_gen', 'film_box', 'film_turned'):
            if a in x.data.attributes: x.data.attributes.remove(x.data.attributes[a])
    if len(parts) > 1: bpy.ops.object.join()
    b = C.view_layer.objects.active; b.name = b.data.name = name; return b
count = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)

# ---- what stands still, and the lamps
def level(M): z = M.to_scale(); return M.col[2].xyz.normalized().z > .99995 and max(z) - min(z) < .003   # only turned about the upright; how large the film made it is already in the room's model
def burning():   # the film's lamps, always in this order: the object, whom alone it lights, how bright it is at every picture, and whether it turns
    n = C.scene.frame_end - C.scene.frame_start + 1; out = []
    for o in sorted((o for o in D.objects if o.type == 'LIGHT'), key=lambda o: o.name):
        c = o.light_linking.receiver_collection; whom = next((w for w in ('Rauf', 'Nigar', 'Eli', 'Ilkin') if c and any(x.name.startswith(w) for x in c.all_objects)), ''); v = np.maximum(R.curves(o.data).get(('energy', 0), np.full(n, o.data.energy)), 0) * seen(o, n)
        if v.max() > 0 and not (c and not whom): out.append((o, whom, v, any(moves(x) for x in up(o))))
    return out
def up(o):
    while o: yield o; o = o.parent
def lamps(S):
    out = []; at = round(S.get('lit', C.scene.frame_end / FPS / 2) * FPS) - C.scene.frame_start
    for o, whom, v, turns in burning():
        l, n, M = o.data, o.name.removeprefix('LGT_'), o.matrix_world; way = [round(x, 3) for x in -M.col[2].xyz]; still = np.ptp(v) < .02 * v.max(); r = dict(name=n, pos=[round(x, 4) for x in M.translation], to=None, watt=round(float(v.max()), 3), kelvin=l.temperature if l.use_temperature else 0, size=round(l.size if l.type == 'AREA' else l.shadow_soft_size, 3), shines=o.visible_glossy, stays=n in S.get('stays', STAYS), reach=S.get('reach', 9), changes=not still)
        if l.type in ('AREA', 'SPOT'): r['to'] = way
        if l.type == 'SPOT': r.update(cone=round(math.degrees(l.spot_size), 2), soft=round(l.spot_blend, 2), reach=max(r['reach'], 60))
        if l.type == 'SUN': far = 150; r.update(pos=[round(p - far * w, 2) for p, w in zip(D.objects['CAM'].matrix_world.translation, way)], watt=round(4 * math.pi * far * far * float(v.max())), size=round(far * math.tan(l.angle / 2), 2), reach=3 * far)
        if n in COLD: r['kelvin'] = COLD[n]
        if n == 'RadioLamp': r['watt'] = max(r['watt'], .035)
        if not l.use_temperature and n not in COLD: c = max(*l.color, 1e-6); r['colour'] = [round(x / c, 3) for x in l.color]; r['watt'] = round(r['watt'] * c, 3)
        if whom: r['whom'] = whom
        if turns: r['turns'] = True
        out.append(r)
    return out
def box(o): p = np.array([o.matrix_world @ Vector(c) for x in kin(o) if x.type in ('MESH', 'CURVE') for c in x.bound_box]); return (p.min(0), p.max(0)) if len(p) else (np.zeros(3), np.zeros(3))
def away(o, eye):   # far: from 40 m on, or wider than 60; parked: what others were copied from, under the floor
    lo, hi = box(o); d = np.linalg.norm(np.maximum(np.maximum(lo - eye, eye - hi), 0)); return 'far' if d > 40 or (hi - lo).max() > 60 else 'parked' if hi[2] < -3 and (hi - lo).max() < 4 else ''
def horizon(far, eye):   # the sky and what is far away, once all round from his eyes: a ball of 150 m that shines by itself
    import cv2; w = C.scene.world; keep = {x for o in far for x in kin(o)}
    if not far and not (w and w.node_tree and any(n.type == 'TEX_ENVIRONMENT' for n in w.node_tree.nodes)): return None
    # what is near is only out of the lens, not gone: hide_render may be keyed and comes back with the next frame, and the walls must keep their lamps off the sea
    smoke = lambda o: o.type in ('MESH', 'CURVE') and any(m and m.node_tree and any(n.type == 'OUTPUT_MATERIAL' and n.inputs['Volume'].is_linked for n in m.node_tree.nodes) for m in o.data.materials)
    was = {o: (o.hide_render, o.visible_camera) for o in D.objects}; [setattr(o, 'visible_camera', False) for o in was if o not in keep and o.type != 'LIGHT']; [setattr(o, 'hide_render', True) for o in was if smoke(o)]
    s = C.scene; c = D.cameras.new('round'); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; c.clip_end = 9000; o = D.objects.new('round', c); s.collection.objects.link(o); s.camera = o; o.location = eye.tolist(); o.rotation_euler = (math.pi / 2, 0, 0); y = s.cycles; s.render.engine = 'CYCLES'; y.device = 'CPU'; y.use_denoising = True; y.max_bounces = 4; y.use_adaptive_sampling = True; y.adaptive_threshold = .03
    s.view_settings.view_transform = 'Raw'; s.view_settings.look = 'None'; s.view_settings.exposure = 0; s.view_settings.use_white_balance = False; s.render.use_compositing = False; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '16'; s.render.resolution_percentage = 100; s.render.use_motion_blur = False
    def shoot(name, wide, spp, part=None):
        s.render.resolution_x, s.render.resolution_y = wide, wide // 2; y.samples = spp; s.render.use_border = s.render.use_crop_to_border = bool(part)
        if part: s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = 0, 1, *part
        s.render.filepath = str(TMP / f'{name}.exr'); bpy.ops.render.render(write_still=True); i = D.images.load(s.render.filepath); p = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(p); p = np.clip(np.nan_to_num(p, nan=0, posinf=1e3), 0, 1e3); return p.reshape(i.size[1], i.size[0], 4)[::-1, :, 2::-1]
    W = 4096; all_ = cv2.resize(shoot('round', 1024, 16), (W, W // 2), interpolation=cv2.INTER_LINEAR); lo, hi = .5 - 15 / 180, .5 + 18 / 180; near = shoot('sharp', W, 12, (lo, hi)); y0 = round((1 - hi) * W / 2); h = near.shape[0]; k = np.minimum(1, np.minimum(np.arange(h), np.arange(h)[::-1]) / 60)[:, None, None].astype(np.float32); all_[y0:y0 + h] = near * k + all_[y0:y0 + h] * (1 - k)
    top = max(1e-5, float(np.percentile(all_, 99.97))); all_ = np.clip(all_ / top, 0, 1); srgb = np.where(all_ < .0031308, all_ * 12.92, 1.055 * all_ ** (1 / 2.4) - .055); srgb += (np.random.default_rng(4).random(srgb.shape, np.float32) - .5) / 255; cv2.imwrite(str(TMP / 'far.png'), np.round(np.clip(srgb, 0, 1) * 255).astype(np.uint8)); print('   far away:', [x.name for x in far], 'brightest', round(top, 4), clock(), flush=True)
    q = D.materials.new('Night'); q.use_nodes = True; t = q.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0, 0, 0, 1); i = t.nodes.new('ShaderNodeTexImage'); i.image = D.images.load(str(TMP / 'far.png')); i.image.name = f'GX_{STAGE}_Far'; t.links.new(i.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = top
    nu, nv = 96, 48; v, f, uv = [], [], []
    for j in range(nv + 1):
        for k in range(nu + 1): a, e = math.pi / 2 - (k / nu - .5) * 2 * math.pi, (j / nv - .5) * math.pi; v.append((eye[0] + 150 * math.cos(e) * math.cos(a), eye[1] + 150 * math.cos(e) * math.sin(a), eye[2] + 150 * math.sin(e)))
    for j in range(nv):
        for k in range(nu): f.append((j * (nu + 1) + k, (j + 1) * (nu + 1) + k, (j + 1) * (nu + 1) + k + 1, j * (nu + 1) + k + 1)); uv += [(k / nu, j / nv), (k / nu, (j + 1) / nv), ((k + 1) / nu, (j + 1) / nv), ((k + 1) / nu, j / nv)]
    me = D.meshes.new(f'GX_{STAGE}_Far'); me.from_pydata(v, [], f); me.materials.append(q); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', np.array(uv, np.float32).ravel()); p = me.polygons[nu * nv // 2]
    if p.normal.dot(Vector(eye.tolist()) - p.center) < 0: me.flip_normals()
    me.shade_smooth(); n = D.objects.new(me.name, me); C.scene.collection.objects.link(n); D.objects.remove(o); [(setattr(o, 'hide_render', h), setattr(o, 'visible_camera', c)) for o, (h, c) in was.items()]; s.camera = None; return n
def path():   # where his eyes go; by themselves, for with all the people in it every picture takes its time
    film(); eye = D.objects['CAM']; only([], eye, *(k.target for k in eye.constraints if getattr(k, 'target', None))); out = []
    for f in range(C.scene.frame_start, C.scene.frame_end + 1, 15): C.scene.frame_set(f); out.append(np.array(eye.matrix_world.translation))
    return np.array(out)
def hug(what, wall, off=.001):   # writing lies on its wall: a few millimetres before it, it would throw a shadow like a sheet of tin
    o, w = D.objects[what], D.objects[wall]; m = w.matrix_world; t = BVHTree.FromPolygons([m @ v.co for v in w.data.vertices], [p.vertices[:] for p in w.data.polygons]); back = o.matrix_world.inverted()
    for v in o.data.vertices:
        p = o.matrix_world @ v.co; q, n, _, _ = t.find_nearest(p); v.co = back @ (q + (n if n.dot(p - q) > 0 else -n) * off)
def stand():
    S = told(); way = path(); film(); [hug(a, b) for a, b in S.get('hug', {}).items()]; puts, own = [], []; C.scene.frame_set(round(S.get('lit', C.scene.frame_end / FPS / 2) * FPS)); lit = lamps(S); looks = dict(shown=C.scene.view_settings.exposure, white=round(C.scene.view_settings.white_balance_temperature) if C.scene.view_settings.use_white_balance else 6500)
    at = C.scene.frame_current; eye = np.array(S.get('eye') or np.median(way, 0)); fixed = tops('SET'); of = S.get('set'); f = OUT / f'GX_{STAGE}.glb'; lens = D.objects['CAM'].data; looks['lens'] = round(math.degrees(2 * math.atan(lens.sensor_width / 2 / lens.lens)), 2)
    if of: there = json.loads(((OUT.parent / of / 'stage.json') if of[0] != '/' else R.ROOT / f'Content/Genesis/Stages{of}.json').read_text(encoding='utf-8'))['puts']; puts += [r for r in there if r[0].split('/')[-1] not in S.get('without', ())] + S.get('puts', []); fixed = [x for o in fixed for x in kin(o) if x.name in S.get('new', ())]
    goes = {x for t in tops('THINGS') for x in kin(t)}   # some films keep what moves in both lists
    far = [] if of else [o for o in fixed if away(o, eye) == 'far']; near = [o for o in fixed if o not in far and not away(o, eye)]; ball = None
    if not of:   # 'far': the second of the film whose sea and sky he sees through the open door
        if 'far' in S: C.scene.frame_set(round(S['far'] * FPS))
        ball = horizon(far, way[min(len(way) - 1, round(S['far'] * FPS / 15))] if 'far' in S else eye)
    brightest(); only([*near, *far], D.objects['CAM'], *([ball] if ball else [])); C.scene.frame_set(at)
    for o in near:
        g = o.get('gx'); M = o.matrix_world
        if g and level(M):
            got = ([], M) if g == 'GX_FieldRadio' else ([], Matrix()) if g in ('GX_RoomShell', 'GX_RoomPanes') and M.translation.length < .001 else model(g, o)
            if got:
                D.batch_remove(got[0]); M = got[1]; puts.append([g, *(round(v, 4) for v in M.translation), round(math.degrees(math.atan2(M[1][0], M[0][0])), 2)])
                if g != 'GX_FieldRadio' and not (ROOM / f'{g}.glb').exists(): (ROOM / f'{g}.glb').write_bytes((FILES / f'{g}.glb').read_bytes()); print('NEW in Art/genesis/room:', g)
                continue
        own.append(o)
    names = {y.name for n in S.get('apart', ()) for y in kin(D.objects[n])}; took = [x for x in dict.fromkeys(x for o in own for x in kin(o)) if x.type in ('MESH', 'CURVE', 'FONT') and not x.hide_render and x not in goes]; ahead(took); print('   meshes', len(took), clock(), flush=True); ps, by = [mesh(x) for x in took if x.name not in names], [mesh(x) for x in took if x.name in names]; [inner(p, way) for p in ps]; fine = S.get('fine', 420)
    ps = sheets([p for p in ps if len(p.data.polygons)], f'GX_{STAGE}_Sheet', fine); by = sheets(by, f'GX_{STAGE}_Apart', fine) if by else []; every = [one(by, f'GX_{STAGE}_Apart')] if by else []
    alone = lambda n: len(n.data.materials) and all(kind(m) == 'clear' or base(m.name).endswith('_Bulb') for m in n.data.materials if m); big = [p for p in ps if '_Sheet' in p.name]; clear = [p for p in ps if p not in big and alone(p)]; rest_ = [p for p in ps if p not in big and p not in clear]
    every += [one([p], p.name) for p in big] + [one(some, name) for name, some in ((f'GX_{STAGE}_Clear', clear), (f'GX_{STAGE}_Rest', rest_)) if some] + ([ball] if ball else [])
    every = [x for x in every if x]
    if every:
        if len(every) == 1: every[0].name = every[0].data.name = f.stem   # the importer calls a file of one mesh by the file's name
        cut = tidy(every); print('SET', [(o.name, count(o)) for o in every], ship(every, f, cut)); puts += [[o.name, 0., 0., 0., 0] for o in every]
    elif f.exists(): f.unlink()
    (TMP / 'stand.json').write_text(json.dumps(dict(puts=puts, lights=lit, **looks))); print(len(puts), 'pieces,', len(lit), 'lamps,', lit)

# ---- what moves
def props():
    film(); S = told(); bones = limbs(); of = {o: b for b, o in bones.items()}; n = C.scene.frame_end - C.scene.frame_start + 1; made, kept, raw = [], {}, []; turning = {i: (o, whom) for i, (o, whom, v, t) in enumerate(burning()) if t}; there = {b: seen(o, n) for b, o in bones.items()}; first = {b: int(v.argmax()) for b, v in there.items()}
    vals = {o: R.curves(o.data.shape_keys) for t in tops('THINGS') for o in kin(t) if o.type == 'MESH' and o.data.shape_keys}; only([*tops('THINGS'), *(o for o, _ in turning.values())], D.objects['CAM'])
    def owner(o):
        while o not in of: o = o.parent
        return of[o]
    rest = {}; brightest()
    for b, o in bones.items():
        C.scene.frame_set(C.scene.frame_start + first[b]); rest[b] = np.array(o.matrix_world); mine = [x for x in kin(o) if x.type in ('MESH', 'CURVE') and owner(x) == b]; g = o.get('gx'); parts = None
        if g and g != 'GX_FieldRadio' and b not in S.get('own', ()) and len([x for x in kin(o) if x in of]) == 1 and not any(x in vals for x in mine): parts = (model(g, o) or [None])[0]
        if parts is None: parts = [p for p in map(mesh, mine) if len(p.data.polygons)]; raw += parts
        for x in mine:
            for k in (x.data.shape_keys.key_blocks[1:] if x in vals else ()): kept[f'{word(x.name)}_{word(k.name)}'] = vals[x].get((f'key_blocks["{k.name}"].value', 0), np.full(n, k.value))
        for p in parts: p.vertex_groups.clear(); p.vertex_groups.new(name=b).add(range(len(p.data.vertices)), 1, 'REPLACE'); (made.append(p) if p not in raw else None)
        print('thing', b, g or '-', len(parts), 'meshes', sum(map(count, parts)), 'triangles, seen', f'{there[b].mean():.0%}', flush=True)
    eye = D.objects['CAM']; C.scene.frame_set(C.scene.frame_start); E = np.array(eye.matrix_world); rest['eye'] = E; rest['eyeto'], rest['eyeup'] = E.copy(), E.copy(); rest['eyeto'][:3, 3] -= E[:3, 2]; rest['eyeup'][:3, 3] += E[:3, 1]
    for i, (o, _) in turning.items(): rest[f'lamp{i}'] = np.array(o.matrix_world); rest[f'lampto{i}'] = rest[f'lamp{i}'].copy(); rest[f'lampto{i}'][:3, 3] -= rest[f'lamp{i}'][:3, 2] / np.linalg.norm(rest[f'lamp{i}'][:3, 2])
    made += sheets(raw, f'GX_{STAGE}_Things', S.get('things', 2400))   # these he holds before his eyes: what is written on them has to be read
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
    stay = {**{b: o for b, o in limbs().items() if b in bones}, 'eye': D.objects['CAM']}; lit = burning(); lamp_ = {f'_lamp{i}': v / v.max() for i, (o, whom, v, t) in enumerate(lit) if np.ptp(v) >= .02 * v.max()}; stay.update({f'lamp{i}': o for i, (o, _, _, t) in enumerate(lit) if t}); lamp_.update(glows()); keep = {*rigs.values(), *stay.values()}; todo = list(keep)
    while todo:
        o = todo.pop()
        for x in (o.parent, *(getattr(k, 'target', None) for k in o.constraints)):
            if x and x not in keep: keep.add(x); todo.append(x)
    D.batch_remove([o for o in D.objects if o not in keep]); BALL.update({(w, s): np.array(r.data.bones[f'ball_{s}'].matrix_local)[:3, 3] for w, r in rigs.items() for s in 'lr' if f'ball_{s}' in r.data.bones}); names = {w: [b.name for b in r.data.bones] for w, r in rigs.items()}; back = {w: np.linalg.inv(np.array([np.array(b.matrix_local) for b in r.data.bones])) for w, r in rigs.items()}; M = {w: np.zeros((n, len(names[w]), 4, 4)) for w in rigs}; T = {b: np.zeros((n, 4, 4)) for b in stay}
    for b in cast:   # the body it goes to was baked from another film: it has to stand the same at rest
        own, _, rest = reel.bones(ROOM / f'{b}.glb'); r = rigs[R.WHO[b][0]].data.bones; off = max(np.abs(reel.CONV @ np.array(r[x].matrix_local) @ reel.CONV.T - rest[i])[:3, 3].max() for i, x in enumerate(own) if x in r); print(b, 'rests within', round(off * 1000, 2), 'mm, seen', f'{there[b].mean():.0%}', flush=True); assert off < .002, b
    for f in range(n):
        C.scene.frame_set(f0 + f)
        for w, r in rigs.items(): M[w][f] = np.array(r.matrix_world) @ np.array([np.array(r.pose.bones[b].matrix) for b in names[w]]) @ back[w]
        for b, o in stay.items(): T[b][f] = np.array(o.matrix_world)
    for b in [b for b in T if b.startswith('lamp')]: z = T[b][:, :3, 2] / np.linalg.norm(T[b][:, :3, 2], axis=1, keepdims=True); T[b.replace('lamp', 'lampto')] = T[b].copy(); T[b.replace('lamp', 'lampto')][:, :3, 3] -= z
    return {w: (names[w], M[w]) for w in rigs}, face, there, T, lamp_
BALL = {}   # where the balls of their feet are at rest
def treads(P, there, cast, S):   # her step, his step: a foot has gone somewhere and stands again. "steps": the sound of the floor and how loud each of them walks
    sound, loud = S.get('steps', ('step_wetwood', {})); out = []
    for w, (names, M) in P.items():
        b = next((b for b in cast if R.WHO[b][0] == w and R.WHO[b][1][:1] != () and not b.endswith(('Hair', 'Cap', 'Shade', 'Face'))), None)
        for s in 'lr':
            if b is None or (w, s) not in BALL: continue
            Q = M[:, names.index(f'ball_{s}')]; at = Q[:, :3, :3] @ BALL[w, s] + Q[:, :3, 3]; v = np.convolve(np.r_[0, np.linalg.norm(np.diff(at[:, :2], axis=0), axis=1)] * FPS, np.ones(3) / 3, 'same')
            for d in np.split(np.flatnonzero(v > .3), np.flatnonzero(np.diff(np.flatnonzero(v > .3)) > 1) + 1):
                if len(d) and d[-1] < len(v) - 2 and there[b][d[-1]] and (far := np.linalg.norm(at[d[-1]] - at[d[0]])) > .1: out.append([sound, round(d[-1] / FPS, 3), round((.24 + .3 * min(1, far / .8)) * loud.get(w, 1), 2), f'{b}.ball_{s}'])
    return sorted(out, key=lambda x: x[1])
def glows():   # what shines by itself and changes: how bright, of its brightest
    out = {}
    for m in D.materials:
        for (path, _), v in (R.curves(m.node_tree).items() if m.node_tree and m.users else ()):
            if (path.endswith('inputs["Emission Strength"].default_value') or 'BRIGHT' in path) and v.max() > 0: out[f'_glow_{base(m.name)}'] = np.maximum(v, 0) / v.max()
    return out
def when(a):   # how long an act is, and which moment of the film each of its own is
    if 'sway' in a: p, q, long = a['sway']; return long, R.sway(p, q, long)
    return a['to'] - a['from'], lambda t: a['from'] + t
def acts():
    S = told(); cast = S['cast']; Z = np.load(TMP / 'props.npz'); rest = {k[5:]: Z[k] for k in Z if k.startswith('rest_')}; show = {k[5:]: Z[k] for k in Z if k.startswith('seen_')}; shape = {k[6:]: Z[k] for k in Z if k.startswith('shape_')}
    P, F, there, T, lamp_ = ways(cast, rest); heard = [*S.get('sounds', ()), *treads(P, there, cast, S)]; shape.update(lamp_); E = T['eye']; cam = D.objects['CAM'].data; far_ = R.curves(cam).get(('lens', 0))
    if far_ is not None and np.ptp(far_) > .05: shape['_lens'] = np.degrees(2 * np.arctan(cam.sensor_width / 2 / far_))   # how wide he looks
    if (bright_ := R.curves(C.scene).get(('view_settings.exposure', 0))) is not None and np.ptp(bright_) > .02: shape['_ev'] = -5.9 + bright_ - .75 + S.get('ev', 0)   # and how much light his eyes let in
    T['eyeto'], T['eyeup'] = E.copy(), E.copy(); T['eyeto'][:, :3, 3] -= E[:, :3, 2]; T['eyeup'][:, :3, 3] += E[:, :3, 1]
    moved, shapes, said, worn = {b: {} for b in cast}, {b: {} for b in (*cast, 'Things')}, {}, []; moved['Things'] = {}; blink = lambda t, at: np.clip(1 - np.abs(t - at) / .085, 0, 1)
    size = lambda M: np.cbrt(np.abs(np.linalg.det(M[..., :3, :3])))
    for act, a in S['acts'].items():
        long, at = when(a); t = np.arange(round(long * FPS) + 1) / FPS; x = np.array([at(v) for v in t]) * FPS; k = np.clip(np.round(x).astype(int), 0, len(E) - 1); said[act] = dict(long=float(t[-1]), sounds=[])
        for b in cast:
            is_ = there[b][k]
            if not is_.any() or b == 'EliFace' and not a.get('out'): continue
            names, M = P[R.WHO[b][0]]; Q = R.between(M, x); moved[b][act] = {j: (Q[:, i], np.where(is_, 1., .001) if j == names[0] and not is_.all() else None) for i, j in enumerate(names)}
            out = {s: np.interp(x, np.arange(len(v)), v) for s, v in F[b].items()}
            if act.endswith('_Loop') and 'blinkL' in out:
                for s in ('blinkL', 'blinkR'): out[s] = np.maximum(out[s], np.maximum(blink(t, 1.7), blink(t, long - 1.1)))
            shapes[b][act] = out
        one_ = {}
        for b, R0 in rest.items():
            z = size(T[b]); W = T[b].copy(); W[:, :3, :3] /= z[:, None, None]; H = R0.copy(); H[:3, :3] /= size(R0); g = z / size(R0); s = np.interp(x, np.arange(len(g)), g) * (np.where(show[b][k], 1., .001) if b in show else 1.); one_[b] = (R.between(W[:, None], x)[:, 0] @ np.linalg.inv(H), None if np.ptp(s) < 1e-4 and abs(s[0] - 1) < 1e-4 else s)
        moved['Things'][act] = one_; shapes['Things'][act] = {s: np.interp(x, np.arange(len(v)), v) for s, v in shape.items()}
        if 'from' in a: said[act]['sounds'] = [[s, round(w - a['from'], 3), v, o] for s, w, v, o in heard if a['from'] <= w < a['to']]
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
