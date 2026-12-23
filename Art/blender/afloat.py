"""Nigar and Rauf in the boat that comes for him at the end of the story: the bodies of people.py, seated, with one clip each.
  blender -b -P Art/blender/afloat.py [-- --look]      writes Art/genesis/people/GX_NigarAfloat.glb and GX_RaufAfloat.glb; --look: stills with GX_Rowboat into /tmp/afloat
Their origin is the boat's (X to the bow, Z up, waterline at 0), so they hang on it without an offset. The clip: 0 to SAIL s under way, again and again; then they turn to
the shore on their right (the boat lies with that side to it) until TURN; from there to END ashore, again and again. The same three numbers stand in GenesisSea.cpp."""
import bpy, math, sys, tempfile
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
ROOT = Path(__file__).resolve().parents[2]; ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SAIL, TURN, END, FPS = 8., 9.6, 19.6, 15
ease = lambda x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, x))); mix = lambda a, b, t: Vector(a) * (1 - t) + Vector(b) * t
bump = lambda t, a, b, soft=.6: ease((t - a) / soft) * ease((b - t) / soft)   # up at a, down again at b

class Puppet:
    """The bones as matrices in the boat's space, metres; children follow their parents."""
    def __init__(p, rig, place, turn, size=1.):
        p.rig, p.names = rig, [b.name for b in rig.data.bones]; p.up = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}; p.rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
        p.to = Matrix.Translation(Vector(place) / 100) @ Matrix.Rotation(math.radians(turn + 90), 4, 'Z') @ Matrix.Diagonal((size, size, size, 1))   # they look along -Y
        p.kids = {n: [m for m in p.names if p.under(m, n)] for n in p.names}
    def under(p, m, n):
        while m and m != n: m = p.up[m]
        return m == n
    def reset(p): p.M = {n: p.to @ m for n, m in p.rest.items()}
    def head(p, b): return p.M[b].translation.copy()
    def turn(p, b, R):   # about the bone's own joint, in the boat's axes
        h = p.head(b); T = Matrix.Translation(h) @ R.to_4x4() @ Matrix.Translation(-h)
        for k in p.kids[b]: p.M[k] = T @ p.M[k]
    def lean(p, b, fore=0., side=0., look=0.): p.turn(b, Matrix.Rotation(math.radians(look), 3, 'Z') @ Matrix.Rotation(math.radians(fore), 3, 'Y') @ Matrix.Rotation(math.radians(side), 3, 'X'))   # look > 0: to the left
    def aim(p, b, end, at): h = p.head(b); p.turn(b, (p.head(end) - h).rotation_difference(at - h).to_matrix())
    def reach(p, a, b, c, to, side):   # a and b so that the joint c comes to a place (cm); side: where the elbow or the knee points
        to = Vector(to) / 100; h = p.head(a); l1, l2 = (p.head(b) - h).length, (p.head(c) - p.head(b)).length; d = to - h; r = min(d.length, (l1 + l2) * .995); d.normalize()
        k = (l1 * l1 - l2 * l2 + r * r) / 2 / r; s = Vector(side); s = (s - d * s.dot(d)).normalized(); p.aim(a, b, h + d * k + s * math.sqrt(max(0, l1 * l1 - k * k))); p.aim(b, c, h + d * r)
    def hand(p, k, way, palm, curl):   # fingers along way, the palm to palm, every joint closed by curl degrees
        w = f'hand_{k}'; f = lambda: (p.head(f'middle_01_{k}') - p.head(w)).normalized(); p.aim(w, f'middle_01_{k}', p.head(w) + Vector(way))
        n = f().cross(p.head(f'index_01_{k}') - p.head(f'pinky_01_{k}')).normalized() * (-1 if k == 'r' else 1); want = Vector(palm); want = (want - f() * want.dot(f())).normalized(); p.turn(w, Matrix.Rotation(math.atan2(n.cross(want).dot(f()), n.dot(want)), 3, f()))
        a = f().cross(want).normalized()
        for q in ('index', 'middle', 'ring', 'pinky'):
            for j in (1, 2, 3): p.turn(f'{q}_0{j}_{k}', Matrix.Rotation(math.radians(curl), 3, a))
        if curl > 20: p.turn(f'thumb_02_{k}', Matrix.Rotation(math.radians(curl * .6), 3, a))
    def key(p, frame):
        for n in p.names:
            b, u = p.rig.pose.bones[n], p.up[n]; L = (p.rest[u].inverted() @ p.rest[n]).inverted() @ (p.M[u].inverted() @ p.M[n]) if u else p.rest[n].inverted() @ p.M[n]
            b.rotation_mode = 'QUATERNION'; q = L.to_quaternion(); last = p.last.get(n); q = -q if last and last.dot(q) < 0 else q; p.last[n] = q; b.location, b.rotation_quaternion, b.scale = L.translation, q, L.to_scale()
            for what in ('location', 'rotation_quaternion', 'scale') if not u else ('rotation_quaternion',): b.keyframe_insert(what, frame=frame, group=n)

def breath(t): return math.sin(2 * math.pi * (t / 4 if t < TURN else TURN / 4 + (t - TURN) * 3 / (END - TURN)))   # comes round at SAIL and at END
def nigar(p, t):   # aft, her left hand on the motor's handle
    s, b = ease((t - SAIL) / (TURN - SAIL)), breath(t); u = t - TURN; glance = bump(t, 3, 5.5) * (t < SAIL); nod = bump(u, 4.2, 5.6, .5)
    p.lean('pelvis', look=-10 * s); p.lean('spine_01', 7 - .6 * b, look=-7 * s); p.lean('spine_02', 4 - .8 * b, look=-9 * s); p.lean('spine_03', 2 + 1.2 * b, look=-9 * s); p.lean('neck_01', 4, look=-12 * s - 8 * glance); p.lean('Head', -9 + 9 * nod, side=4 * s, look=-26 * s - 16 * glance)
    p.reach('thigh_l', 'calf_l', 'foot_l', (-119, -6, 17), (.5, .25, 1)); p.reach('thigh_r', 'calf_r', 'foot_r', (-114, -33, 17), (.5, -.2, 1)); [p.aim(f'foot_{k}', f'ball_{k}', p.head(f'foot_{k}') + Vector((.9, y, -.42))) for k, y in (('l', .1), ('r', -.15))]
    p.reach('upperarm_l', 'lowerarm_l', 'hand_l', (-170, 14 + 1.2 * math.sin(2 * math.pi * t / 8) * (1 - s), 69), (-.7, .7, -.7)); p.hand('l', (.12, -.8, -.45), (-.2, -.4, -1), 42)
    p.reach('upperarm_r', 'lowerarm_r', 'hand_r', (-134, -35, 58 + .4 * b), (-.5, -1, -.3)); p.hand('r', (.9, .25, -.35), (0, 0, -1), 16)
def rauf(p, t):   # on the forward bench, the bad foot up before him
    s, b = ease((t - SAIL) / (TURN - SAIL)), breath(t); u = t - TURN; look = bump(t, 1, 3.2) * (t < SAIL); wave = bump(u, .9, 4.4, .8); laugh = bump(u, 6.2, 7.6, .5)
    p.lean('pelvis', look=-16 * s); p.lean('spine_01', 9 - .6 * b, look=-10 * s); p.lean('spine_02', 6 - .8 * b, look=-12 * s); p.lean('spine_03', 3 + 1.2 * b - 3 * wave, look=-12 * s); p.lean('neck_01', 5, look=-10 * s + 10 * look); p.lean('Head', -10 - 5 * laugh, side=-5 * s, look=-20 * s + 24 * look)
    p.reach('thigh_l', 'calf_l', 'foot_l', (121, 15, 17), (.4, .4, 1)); p.aim('foot_l', 'ball_l', p.head('foot_l') + Vector((.9, .15, -.42)))
    p.reach('thigh_r', 'calf_r', 'foot_r', (152, -9, 31), (0, -.25, 1)); p.aim('foot_r', 'ball_r', p.head('foot_r') + Vector((.55, -.18, .8)))
    p.reach('upperarm_l', 'lowerarm_l', 'hand_l', mix((108, 22, 59 + .4 * b), (104, 10, 58 + .4 * b), s), (-.5, 1, -.3)); p.hand('l', (.9, -.3, -.35), (0, 0, -1), 14)
    side = Vector((math.cos(math.radians(50 * s)), -math.sin(math.radians(50 * s)), 0)); sh = p.head('upperarm_r') * 100; up = sh + side * 16 + Vector((-8, -14, 44)) + Vector((7, 4, 0)) * math.sin(2 * math.pi * 1.1 * (u - .9)) * wave
    p.reach('upperarm_r', 'lowerarm_r', 'hand_r', mix((104, -34, 57 + .4 * b), up, wave), mix((-.5, -1, -.4), (-.5, -1, -.7), wave)); p.hand('r', mix((.9, .1, -.35), (.05, -.1 + .25 * math.sin(2 * math.pi * 1.1 * (u - .9) + .6), 1), wave), mix((0, 0, -1), side, wave), 14 - 9 * wave)

def bandage(body):
    """The right shoe goes; strips of linen in its place, up over the ankle."""
    me = body.data; name = {g.index: g.name for g in body.vertex_groups}; own = np.zeros(len(me.vertices)); z = np.array([v.co.z for v in me.vertices])
    for v in me.vertices: own[v.index] = sum(g.weight for g in v.groups if name[g.group] in ('foot_r', 'ball_r', 'ball_leaf_r'))
    side = np.array([sum(g.weight for g in v.groups if name[g.group].endswith('_r')) > .5 for v in me.vertices]); inside = (own > .45) | (side & (z < .17))
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = body; body.select_set(True)
    me.vertices.foreach_set('select', [False] * len(me.vertices)); me.edges.foreach_set('select', [False] * len(me.edges)); bpy.context.tool_settings.mesh_select_mode = (False, False, True); me.polygons.foreach_set('select', [all(inside[i] for i in p.vertices) for p in me.polygons])
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
    o = next(q for q in bpy.context.selected_objects if q is not body); o.name = 'Bandage'; bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; o.select_set(True)
    for a in [a.name for a in o.data.attributes if a.name in ('custom_normal', 'sharp_edge')]: o.data.attributes.remove(o.data.attributes[a])
    for kind, kw in (('WELD', dict(merge_threshold=.0015)), ('SUBSURF', dict(levels=1, subdivision_type='SIMPLE')), ('SMOOTH', dict(factor=.5, iterations=14)), ('SUBSURF', dict(levels=1))):
        m = o.modifiers.new('m', kind); [setattr(m, k, v) for k, v in kw.items()]; bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0) if o.modifiers[0].type == 'ARMATURE' and len(o.modifiers) == 2 else None; bpy.ops.object.modifier_apply(modifier=m.name)
    me = o.data; N = np.array([v.normal for v in me.vertices]); X = np.array([v.co for v in me.vertices]); lo, hi = X.min(0), X.max(0)
    along = np.where(X[:, 2] < lo[2] + .075, (X[:, 1] - lo[1]) + .3 * X[:, 0], (hi[1] - lo[1]) + (X[:, 2] - lo[2]) + .35 * X[:, 0]); saw = (along / .034) % 1; me.vertices.foreach_set('co', (X + N * (.002 + .0035 * saw)[:, None]).astype('f').ravel())
    uv = me.uv_layers[0].data
    for l in me.loops: i = l.vertex_index; uv[l.index].uv = (along[i] * 6, (X[i, 0] + X[i, 2]) * 6)
    m = bpy.data.materials.new('GX_Rauf_bandage'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .9
    for kind, file, to in (('C', 'Diffuse', 'Base Color'), ('N', 'nor_gl', 'Normal'), ('R', 'arm', 'Roughness')):   # Tools/fetch_polyhaven.py
        i = bpy.data.images.load(str(ROOT / f'Art/polyhaven/rough_linen/rough_linen_{file}.jpg')); i.scale(512, 512); (lambda a: i.pixels.foreach_set((a * np.array((.80, .68, .52, 1), 'f')).ravel()))(np.array(i.pixels[:], 'f').reshape(-1, 4)) if kind == 'C' else None; i.name = f'GX_Rauf_bandage_{kind}'; q = Path(tempfile.gettempdir()) / f'{i.name}.jpg'; i.filepath_raw = str(q); i.file_format = 'JPEG'; i.save(); i = bpy.data.images.load(str(q)); i.name = q.stem
        n = t.nodes.new('ShaderNodeTexImage'); n.image = i
        if kind != 'C': i.colorspace_settings.name = 'Non-Color'
        if kind == 'N': k = t.nodes.new('ShaderNodeNormalMap'); t.links.new(n.outputs[0], k.inputs[1]); t.links.new(k.outputs[0], b.inputs[to])
        elif kind == 'R': k = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(n.outputs[0], k.inputs[0]); t.links.new(k.outputs[1], b.inputs[to])
        else: t.links.new(n.outputs[0], b.inputs[to])
    me.materials.clear(); me.materials.append(m); me.polygons.foreach_set('material_index', [0] * len(me.polygons)); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    bpy.context.view_layer.objects.active = body; body.select_set(True); bpy.ops.object.join()

WHO = {'Nigar': (nigar, (-160, -22, 22 + 9), .98), 'Rauf': (rauf, (78, 2, 26 + 9), 1.)}   # the hip joints are 9 cm over the bench
def make(name):
    pose, at, size = WHO[name]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = FPS; bpy.ops.import_scene.gltf(filepath=str(ROOT / f'Art/genesis/people/GX_{name}.glb'))
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); body = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('GX_')); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o not in (rig, body)]
    if name == 'Rauf': bandage(body)
    hip = (rig.data.bones['thigh_l'].head_local.z + rig.data.bones['thigh_r'].head_local.z) / 2 * 100 * size; p = Puppet(rig, (at[0], at[1], at[2] - hip), 0, size); p.last = {}
    mod = [m for m in body.modifiers if m.type == 'ARMATURE'][0]; mod.show_viewport = False
    for f in range(round(END * FPS) + 1): p.reset(); pose(p, f / FPS); p.key(f)
    mod.show_viewport = True; act = rig.animation_data.action; act.name = 'Afloat'; bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, round(END * FPS); bpy.context.scene.frame_set(0)
    rig.name, body.name = f'GX_{name}Afloat_Rig', f'GX_{name}Afloat'; bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); body.select_set(True); bpy.context.view_layer.objects.active = rig
    out = ROOT / f'Art/genesis/people/GX_{name}Afloat.glb'; bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='ACTIVE_ACTIONS', export_anim_single_armature=True, export_force_sampling=True, export_image_format='AUTO', export_yup=True)
    print('made', out.name, sum(len(q.vertices) - 2 for q in body.data.polygons), 'triangles,', round(out.stat().st_size / 1e6, 1), 'MB', flush=True)

def look(shots):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.render.resolution_x, sc.render.resolution_y = 900, 640; sc.view_settings.view_transform = 'AgX'; sc.render.fps = FPS
    for f in ('Art/genesis/found/GX_Rowboat.glb', 'Art/genesis/people/GX_NigarAfloat.glb', 'Art/genesis/people/GX_RaufAfloat.glb'): bpy.ops.import_scene.gltf(filepath=str(ROOT / f))
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith('Icosphere')]
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.7, .8, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .7
    s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); s.data.energy = 3.5; s.data.angle = .1; s.rotation_euler = (.8, .35, -.7); sc.collection.objects.link(s); c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera = c
    for k, (t, eye, at, lens) in enumerate(shots):
        sc.frame_set(round(t * FPS)); c.location = Vector(eye) / 100; c.rotation_euler = (c.location - Vector(at) / 100).to_track_quat('Z', 'Y').to_euler(); c.data.lens = lens; sc.render.filepath = f'/tmp/afloat/{k}.png'; bpy.ops.render.render(write_still=True)

if __name__ == '__main__':
    if '--keep' not in ARGS: [make(n) for n in ([a for a in ARGS if a in WHO] or WHO)]
    if '--look' in ARGS: look([(0, (330, -420, 190), (-20, 0, 60), 40), (12, (20, -560, 150), (-30, 0, 65), 40), (12.4, (150, -260, 130), (90, 0, 70), 45), (14.3, (-120, -250, 120), (-155, -15, 72), 45), (0, (60, 230, 140), (110, 0, 50), 40), (0, (-60, 210, 150), (-165, -5, 62), 45)])
