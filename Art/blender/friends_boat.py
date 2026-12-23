"""Rauf and Nigar in the rowing boat at the end of the story: the boat of friends.py, in it the people of the film (Rider<Name>.blend, Microsoft Rocketbox, MIT) in their own clothes, sitting still.
  python Art/blender/friends_boat.py [--look out.png [--from x,y,z] [--day]]      after Art/blender/friends.py; writes Art/genesis/found/GX_Friends.glb. X forward, Z up, waterline at 0, metres."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve(); mine_ = sys.argv[1:]; FILM_ = HERE.parents[2] / 'Tools/film/film.py'
sys.argv = [str(FILM_), '--mode', 'grey', '--device', 'cpu', '--size', '960x540', '--samples', '16']; G = {'__name__': 'film', '__file__': str(FILM_)}; exec(compile(FILM_.read_text(encoding='utf-8'), str(FILM_), 'exec'), G)
import bpy, bmesh, math
from mathutils import Euler, Matrix, Vector
BOAT = HERE.parents[1] / 'genesis/found/GX_Friends.glb'; WORN = ('GX_Jacket', 'GX_Trousers', 'GX_Scarf', 'GX_Black', 'GX_Skin', 'GX_Eye', 'GX_Iris', 'GX_Hair', 'GX_Cap', 'GX_GloveHide', 'GX_bark', 'GX_Friend', 'GX_Splint')
def boat():
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(BOAT)); o = next(q for q in bpy.data.objects if q not in old and q.type == 'MESH'); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix(); b = bmesh.new(); b.from_mesh(o.data)
    bmesh.ops.delete(b, geom=[f for f in b.faces if o.data.materials[f.material_index].name.startswith(WORN)], context='FACES'); b.to_mesh(o.data); b.free(); names = [m.name for m in o.data.materials]
    for k in reversed([k for k, n in enumerate(names) if n.startswith(WORN)]): m = o.data.materials[k]; o.data.materials.pop(index=k); bpy.data.materials.remove(m)
    return o
FLOOR = .07   # the bottom boards
def bone(b, u): return b.rider.arm.pose.bones['Bip01 ' + u]
def turned(b, u, R):   # a bone turned from its rest, about its own joint; R in the boat's directions
    a = b.rider.arm; bpy.context.view_layer.update(); q = bone(b, u); at = q.head.copy(); m = (a.matrix_world.to_3x3().normalized().transposed() @ R @ b.rider.rest[u].to_3x3()).to_4x4(); m.translation = at; q.matrix = m; q.keyframe_insert('rotation_quaternion', frame=1); bpy.context.view_layer.update()
def leg(b, k, ankle, knee, toes, out=0.):   # the ankle comes to a place in the boat, the knee points towards knee; toes: degrees up
    P, a = b.rider.P, b.rider.arm; T, C, F = (P[f'{k} {n}'] for n in ('Thigh', 'Calf', 'Foot')); l1, l2 = (C - T).length, (F - C).length; bpy.context.view_layer.update(); h = a.matrix_world @ bone(b, f'{k} Thigh').head; v = Vector(ankle) - h; d = min(v.length, l1 + l2 - .003); v.normalize(); ca = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    side = Vector(knee); side = (side - v * side.dot(v)).normalized(); E = h + v * l1 * ca + side * l1 * math.sqrt(max(0, 1 - ca * ca)); n = side.cross(v).normalized(); B = lambda d_, b_: G['_bare'](d_, b_); Y = Vector((0, 1, 0))
    turned(b, f'{k} Thigh', B(E - h, n) @ B(C - T, Y).transposed()); turned(b, f'{k} Calf', B(h + v * d - E, n) @ B(F - C, Y).transposed()); turned(b, f'{k} Foot', Matrix.Rotation(math.radians(out), 3, 'Z') @ Matrix.Rotation(-math.radians(toes), 3, 'Y'))
def people():
    G['NOW'] = 290; B = G['Body']
    r = B('Rauf'); r.root.location = (-1.56, -.30, .32); r.root.rotation_quaternion = Euler((0, .10, .12)).to_quaternion(); r.bend('spine03', (0, 0, 1), -.10); r.bend('head', (0, 1, 0), -.10); r.curl('L', .8, .5); r.curl('R', .30, .25); r.pose(1, Sit=1)
    n = B('Nigar'); n.root.location = (.84, .0, .34); n.root.rotation_quaternion = Euler((0, .14, 0)).to_quaternion(); n.bend('spine01', (0, 1, 0), .05); n.bend('head', (0, 1, 0), -.34); n.curl('L', .75, .5); n.curl('R', .35, .3); n.pose(1, Sit=1); return r, n
HANDS = {('Rauf', 'L'): ((-1.64, .10, .635), (-.35, .85, -.38), (-.1, .35, .92), .125, 0), ('Rauf', 'R'): ((-1.17, -.36, .40), (.95, .05, -.22), (.20, -.10, .97), .15, 1),
         ('Nigar', 'L'): ((1.15, .60, .615), (.55, .80, -.22), (-.05, .25, .97), .115, 0), ('Nigar', 'R'): ((1.20, -.13, .56), (.88, .10, .12), (-.12, -.10, .98), .15, 1)}   # fingertips, their way, the back of the hand, its length; 1: it lies on his own leg
def seated(who):
    from mathutils.bvhtree import BVHTree
    S = G['S']; at = {k: Vector(v[0]) for k, v in HANDS.items()}; soles = {}
    for turn in range(4):
        for b in who:
            for k in 'LR': _, way, back, grip, _ = HANDS[b.who[:-4], k]; b.hand(k, at[b.who[:-4], k], way, back, grip)
        S.frame_set(1); bpy.context.view_layer.update(); G['settle_riders']([1]); S.frame_set(1); r, n = who; h = {b.who: b.rider.P['L Foot'].z - soles.setdefault(b.who, min(v.co.z for o in b.rider.mesh for v in o.data.vertices)) for b in who}
        leg(r, 'L', (-1.03, -.03, FLOOR + h[r.who]), (.1, .12, 1), 0, 6); leg(r, 'R', (-.83, -.21, FLOOR + .075), (0, 0, 1), 72, -8)
        leg(n, 'L', (1.34, .13, FLOOR + h[n.who]), (.1, .10, 1), 0, 6); leg(n, 'R', (1.27, -.13, FLOOR + h[n.who]), (.1, -.05, 1), 0, -5); S.frame_set(1); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        for b in who:   # a hand that lies on a leg goes down until it touches
            o = next(o for o in b.rider.mesh if o.name.startswith('Rider')); names = {g.index: g.name for g in o.vertex_groups}; e = o.evaluated_get(dg); me = e.to_mesh(); W = e.matrix_world; co = [W @ v.co for v in me.vertices]; of = [names[max(v.groups, key=lambda g: g.weight).group] if v.groups else '' for v in o.data.vertices]
            legs = BVHTree.FromPolygons(co, [p.vertices for p in me.polygons if any(w in of[p.vertices[0]] for w in ('Thigh', 'Calf'))])
            for k in 'LR':
                if not HANDS[b.who[:-4], k][4]: continue
                over = sorted(c.z - t[0].z for c, w in zip(co, of) if f'{k} Hand' in w or f'{k} Finger' in w for t in [legs.ray_cast(Vector((c.x, c.y, 2)), Vector((0, 0, -1)))] if t[0]); print('hand', b.who, k, 'over the leg', len(over), over and round(over[len(over) // 50], 3))
                if over: at[b.who[:-4], k].z -= over[len(over) // 50] + .003
            e.to_mesh_clear()
def splint(b, body):   # the bad leg: two straight sticks bound to it with strips of cloth
    T = G['bpy'].data; a = b.rider.arm; e = lambda n: a.matrix_world @ a.pose.bones['Bip01 R ' + n].head; hip, knee, foot = e('Thigh'), e('Calf'), e('Foot'); d = (foot - hip).normalized(); side = d.cross(Vector((0, 0, 1))).normalized(); top = side.cross(d); wood, strip_ = G['paint']('GX_SplintWood', (.20, .135, .085), .85), G['paint']('GX_SplintCloth', (.20, .175, .135), .95); out = []; on = lambda u: hip.lerp(knee, u / .5) if u < .5 else knee.lerp(foot, (u - .5) / .5)
    from mathutils.bvhtree import BVHTree
    B = BVHTree.FromPolygons([v.co for v in body.data.vertices], [p.vertices for p in body.data.polygons]); skin = lambda c, w, off: (lambda h: (h[0] if h[0] else c + w * .06) + w * off)(B.ray_cast(c + w * .16, -w, .16))
    for s_ in (1, -1): out.append(G['mesh']('GX_SplintStick', *G['tube']([skin(on(u), side * s_, .012) + top * .004 * math.sin(9 * u) for u in (.30, .45, .60, .75, .92)], [.013, .0125, .0135, .012, .0125], 12), wood))
    for u in (.43, .53, .65, .76, .87):
        rows = []
        for j, (k, lift) in enumerate(((-.026, .001), (-.022, .006), (-.008, .0075), (.008, .0065), (.022, .006), (.026, .001))):   # a torn strip, wound flat, a little askew
            for i in range(32): q = 2 * math.pi * i / 32; w = side * math.cos(q) + top * math.sin(q); rows.append(skin(on(u), w, lift + .021 * abs(math.cos(q)) ** 6) + d * (k * (1 + .12 * math.sin(3 * q + 9 * u)) + .010 * math.sin(q + 7 * u)))
        out.append(G['mesh']('GX_SplintBand', rows, [(j * 32 + i, j * 32 + (i + 1) % 32, (j + 1) * 32 + (i + 1) % 32, (j + 1) * 32 + i) for j in range(5) for i in range(32)], strip_))
    return out
def main():
    G['clear'](); G['S'].frame_start, G['S'].frame_end = 1, 2; bt = boat(); who = people(); S = G['S']; seated(who); dg = bpy.context.evaluated_depsgraph_get(); made = [bt]
    for b in who:
        src = [o for o in b.rider.mesh if not o.hide_render and not o.name.startswith('Headset')]
        for o in src: e = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(e, depsgraph=dg); me.transform(e.matrix_world); q = bpy.data.objects.new(o.name + '_Still', me); S.collection.objects.link(q); made.append(q); print('person', o.name, len(me.polygons), sum(len(p.vertices) - 2 for p in me.polygons), [m.name for m in me.materials])
        for o in [b.root, *b.root.children_recursive]: o.hide_render = o.hide_viewport = True
    made += splint(who[0], made[1])
    if '--look' in mine_:
        S_ = lambda k, d: mine_[mine_.index(k) + 1] if k in mine_ else d; at = Vector([float(v) for v in S_('--from', '4.2,-2.6,1.5').split(',')]); to = Vector([float(v) for v in S_('--to', '0,0,.6').split(',')]); G['settings'](241); S.view_settings.exposure = 0
        if '--day' in mine_: G['light'](Vector((.5, -.6, .5)).normalized(), 3.2)
        else: G['night'](1.4); G['lamp']('POINT', (1.9, 0, 1.2), (0, 0, 0), 60, .05, (1., .72, .42)); G['lamp']('AREA', (-3, 4, 5), (0, 0, 0), 300, 2., (.42, .58, 1.))
        G['night_sea'](-.0, .3); L = G['camera'](float(S_('--lens', '50')), 0.); G['look'](at, to); S.render.filepath = str(Path(S_('--look', '')).resolve()); S.render.image_settings.file_format = 'JPEG'; bpy.ops.render.render(write_still=True); return
    out = bpy.data.objects.new('GX_Friends', bt.data); S.collection.objects.link(out); small = [thin(o) if o.name.startswith('Rider') else o for o in made[1:]]; name = bt.data.uv_layers.active.name
    for o in small:   # one name for all their UVs, or joining loses them
        u = o.data.uv_layers; keep = u.active.name if u.active else None; [u.remove(u[k]) for k in [q.name for q in u if q.name != keep]]; (u[0] if len(u) else u.new()).name = name
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in (bt, *small)]; bpy.data.objects.remove(out); bt.name = 'GX_Friends'; bpy.context.view_layer.objects.active = bt; bpy.ops.object.join(); bt.data.name = 'GX_Friends'; bpy.ops.object.material_slot_remove_unused(); print('triangles', sum(len(p.vertices) - 2 for p in bt.data.polygons), [round(v, 2) for v in bt.dimensions], [m.name for m in bt.data.materials])
    to = Path(mine_[mine_.index('--out') + 1]) if '--out' in mine_ else BOAT; bpy.ops.export_scene.gltf(filepath=str(to), export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_image_format='JPEG', export_jpeg_quality=90, export_animations=False, export_tangents=False); masked(to); print('wrote', to, to.stat().st_size // 1024, 'KB')
def masked(p):   # hair is cut out, not see-through
    import json, struct
    d = p.read_bytes(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); [m.update(alphaMode='MASK', alphaCutoff=.45, doubleSided=True) for m in j['materials'] if 'opacity' in m['name']]; t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); rest = d[20 + n:]; p.write_bytes(d[:8] + struct.pack('<I', 20 + len(t) + len(rest)) + struct.pack('<I', len(t)) + d[16:20] + t + rest)
def thin(o, budget=30000):   # what the eye can tell apart from two metres; plain materials, for the game
    bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); m = o.modifiers.new('Less', 'DECIMATE'); m.ratio = min(1., budget / sum(len(p.vertices) - 2 for p in o.data.polygons)); bpy.ops.object.modifier_apply(modifier='Less')
    for k, was in enumerate(o.data.materials):
        pic = {q.image.name.split('.')[0].rsplit('_', 1)[1]: q.image for q in was.node_tree.nodes if q.type == 'TEX_IMAGE'}; new = bpy.data.materials.new(was.name.split('.')[0].replace('GX_', 'GX_Friend')); new.use_nodes = True; N, l = new.node_tree.nodes, new.node_tree.links; b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .75; b.inputs['Metallic'].default_value = 0.
        def tex(i, data): t = N.new('ShaderNodeTexImage'); t.image = i; i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return t
        c = tex(pic['C'], False); l.new(c.outputs[0], b.inputs['Base Color'])
        if 'opacity' in was.name: l.new(c.outputs[1], b.inputs['Alpha']); new.blend_method = 'CLIP'
        if 'R' in pic: x = N.new('ShaderNodeSeparateColor'); l.new(tex(pic['R'], True).outputs[0], x.inputs[0]); l.new(x.outputs[1], b.inputs['Roughness'])
        if 'N' in pic: n = N.new('ShaderNodeNormalMap'); l.new(tex(pic['N'], True).outputs[0], n.inputs['Color']); l.new(n.outputs[0], b.inputs['Normal'])
        o.data.materials[k] = new
    return o
if __name__ == '__main__': main()
