"""Five seconds in the look of cinema: the old man on the island hears the radio while he drinks by the fire.
Needs, side by side in one folder (WWKINO): einar/ (Einar Rig (CC-BY) Blender Foundation | studio.blender.org) and misty_8k.exr (Poly Haven, CC0).
python kino.py --out DIR [--frames 1,2 or 1-120] [--size 3840x2160] [--samples 128] [--device cpu|gpu] [--crop x0,y0,x1,y1]
To watch it work: blender.exe --python kino.py -- --live --device gpu --out DIR ..."""
import bpy, sys, os, math, random, time, argparse
from mathutils import Vector, Matrix, noise
A = argparse.ArgumentParser(); A.add_argument('--out', default='/tmp/film/kino'); A.add_argument('--frames', default='1-120'); A.add_argument('--size', default='3840x2160'); A.add_argument('--samples', type=int, default=128); A.add_argument('--device', default='cpu'); A.add_argument('--crop'); A.add_argument('--step', type=int, default=1)
A.add_argument('--live', action='store_true')   # in Blender's own window, so that one can watch each picture come
a = A.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None); HERE = os.environ.get('WWKINO', '/tmp/w/kino')
FPS, LAST = 24, 120
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'einar', 'einar_release_v1.blend'), use_scripts=False, load_ui=False)
S = bpy.context.scene; D = bpy.data; RIG = D.objects['RIG-einar']; B = RIG.pose.bones; S.render.fps = FPS; S.frame_start, S.frame_end = 1, LAST

def drop_drivers():   # those that ask for the scene need scripts allowed; we do not allow any, and we do without them
    for o in D.objects:
        if o.animation_data:
            for d in list(o.animation_data.drivers):
                if 'depsgraph' in d.driver.expression: o.driver_remove(d.data_path, d.array_index)
drop_drivers()
def link(o): S.collection.objects.link(o); return o
def look(o, at): o.rotation_euler = (Vector(at) - o.location).to_track_quat('-Z', 'Y').to_euler()

# ---- who is seen
for o in D.objects:
    if o.type in ('LIGHT', 'LIGHT_PROBE'): o.hide_render = True
GONE = ('pants', 'boot', 'tire', 'dart', 'blood', 'Blood')
for c in D.collections:
    if c.name.startswith(('einar.geometry.arm', 'pants', 'boots')): c.hide_render = True
for o in D.objects:
    if any(g in o.name for g in GONE): o.hide_render = True

# ---- the hand and the mug
def put(name, m):   # a bone in world space
    B[name].matrix = RIG.matrix_world.inverted() @ m; bpy.context.view_layer.update()
WRIST = B['IK-MSTR-Wrist.R']; REST = (RIG.matrix_world @ WRIST.matrix).copy()
def frame3(d, t):   # fingers along d, thumb along t
    d = Vector(d).normalized(); t = Vector(t); t = (t - d * t.dot(d)).normalized(); n = t.cross(d); return Matrix((d, n, t)).transposed()
R0 = frame3((-1, 0, 0), (0, -1, 0))
def hand(loc, d, t): put('IK-MSTR-Wrist.R', Matrix.Translation(loc) @ (frame3(d, t) @ R0.inverted() @ REST.to_3x3()).to_4x4())
MESHES = [o for o in D.objects if o.type in ('MESH', 'CURVES', 'CURVE') and not o.hide_viewport]
def quiet(on):   # posing is quick when nothing but the bones is worked out
    for o in MESHES: o.hide_viewport = on
    bpy.context.view_layer.update()
quiet(True); RAD, TALL = .0405, .100
W_ = RIG.matrix_world
def seg(n): b = B[n]; return W_ @ b.head, W_ @ b.tail
def gap(p, c, ax): v = p - c; return (v - ax * v.dot(ax)).length
def nearest(n, c, ax): h, t = seg(n); return min(gap(h.lerp(t, k / 6), c, ax) for k in range(1, 7))
D_, T_ = Vector((.80, -.50, .10)), Vector((-.06, -.12, 1)); WAT = Vector((-.125, -.315, 1.367)); ELBOW = (-.30, .02, 1.18)
def elbow(p):
    n = next((x for x in ('IK-POLE-UpperArm.R', 'IK-POLE-P-UpperArm.R') if x in B), None); m = (W_ @ B[n].matrix).copy(); m.translation = p; put(n, m)
hand(WAT, D_, T_); elbow((-.55, .10, .75))
N_ = frame3(D_, T_).col[1].normalized(); AX = frame3(D_, T_).col[2].normalized(); kn, wr = seg('DEF-Wrist.R')[1], seg('DEF-Wrist.R')[0]
palm = wr.lerp(kn, .80); side = 1 if (seg('Grab.R')[0] - palm).dot(N_) > 0 else -1; CEN = palm + N_ * side * (RAD + .019) + AX * .035
CURL = {}
def fan(q):   # no hand holds a mug with four fingers side by side like planks
    for f, z in (('Index', 7), ('Middle', 1), ('Ring', -4), ('Pinky', -10)): b = B[f'FK-Finger_{f}1.R']; b.rotation_mode = 'XYZ'; b.rotation_euler = (0, 0, math.radians(z * q))
    bpy.context.view_layer.update(); return (seg('DEF-Finger_Index3.R')[1] - seg('DEF-Finger_Pinky3.R')[1]).length
FAN = 1 if fan(1) > fan(-1) else -1; SPREAD = {'Index': 7 * FAN, 'Middle': FAN, 'Ring': -4 * FAN, 'Pinky': -10 * FAN}
for f in ('Index', 'Middle', 'Ring', 'Pinky'):   # every joint closes until its bone lies on the mug
    for k in (1, 2, 3):
        b = B[f'FK-Finger_{f}{k}.R']; b.rotation_mode = 'XYZ'; best = 0
        for g in range(0, 92, 3):
            b.rotation_euler = (math.radians(g), 0, math.radians(SPREAD[f]) if k == 1 else 0); bpy.context.view_layer.update()
            if nearest(f'DEF-Finger_{f}{k}.R', CEN, AX) < RAD + (.0085 if k < 3 else .0070): break
            best = g
        b.rotation_euler = (math.radians(best), 0, math.radians(SPREAD[f]) if k == 1 else 0); CURL[f, k] = best; bpy.context.view_layer.update()
def thumb(v):
    for k in (1, 2, 3): B[f'FK-Finger_Thumb{k}.R'].rotation_mode = 'XYZ'
    B['FK-Finger_Thumb1.R'].rotation_euler = [math.radians(x) for x in v[:3]]; B['FK-Finger_Thumb2.R'].rotation_euler = (math.radians(v[3]), 0, 0); B['FK-Finger_Thumb3.R'].rotation_euler = (math.radians(v[4]), 0, 0); bpy.context.view_layer.update()
def bad(v):   # the thumb lies on the near side of the mug, along it and a little up
    thumb(v); e = 0
    for n, w in (('DEF-Finger_Thumb2.R', 1), ('DEF-Finger_Thumb3.R', 2)):
        h, t = seg(n); e += w * sum(abs(gap(h.lerp(t, k / 3), CEN, AX) - RAD - .0085) + 3 * max(0, RAD + .006 - gap(h.lerp(t, k / 3), CEN, AX)) for k in (1, 2, 3))
    tip = seg('DEF-Finger_Thumb3.R')[1]; e += .5 * abs((tip - CEN).dot(AX) + .010) + .25 * (tip - CEN - D_.normalized() * .03).length; return e + .00006 * sum(abs(x) for x in v)
rnd = random.Random(3); V = [0., 0., 0., 10., 10.]; E_ = bad(V); LIM = [(-45, 45), (-40, 40), (-45, 45), (-5, 55), (-5, 55)]
for q in range(900):
    s = 22 * (1 - q / 900) + 1.5; v = [min(hi, max(lo, x + rnd.gauss(0, s) * (rnd.random() < .6))) for x, (lo, hi) in zip(V, LIM)]; e = bad(v)
    if e < E_: V, E_ = v, e
thumb(V); print('GRIP', CURL, [round(x) for x in V], round(E_, 4), flush=True)
MUG_IN_HAND = (W_ @ WRIST.matrix).inverted() @ (Matrix.Translation(CEN) @ frame3(D_, T_).to_4x4())

def lathe(name, prof, n=128):   # outline (radius, height), turned round z
    v = [(r * math.cos(6.28318 * k / n), r * math.sin(6.28318 * k / n), z) for r, z in prof for k in range(n)]; m = len(prof)
    f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(m - 1) for k in range(n)]
    me = D.meshes.new(name); me.from_pydata(v, [], f); me.shade_smooth(); return link(D.objects.new(name, me))
def material(name): m = D.materials.new(name); m.use_nodes = True; return m, m.node_tree, m.node_tree.nodes['Principled BSDF']
def node(t, kind, **kw):
    n = t.nodes.new(kind)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def mug():
    h = TALL / 2; r = RAD; w = .0011; P = [(.0, -h + .001), (r - .005, -h + .001), (r - .0032, -h), (r - .0012, -h + .0012), (r, -h + .005), (r, h - .0025), (r + .0009, h - .0012), (r + .0012, h), (r + .0004, h + .0010), (r - w, h + .0004), (r - w, h - .003), (r - w, -h + .006), (r - .006, -h + .003), (0., -h + .003)]
    o = lathe('Mug', P); m, t, p = material('Enamel'); tc = node(t, 'ShaderNodeTexCoord'); big = node(t, 'ShaderNodeTexNoise', Scale=70., Detail=8., Roughness=.62); fine = node(t, 'ShaderNodeTexNoise', Scale=420., Detail=4.); sp = node(t, 'ShaderNodeSeparateXYZ')
    for x in (big, fine): t.links.new(tc.outputs['Object'], x.inputs['Vector'])
    t.links.new(tc.outputs['Object'], sp.inputs[0])
    up = node(t, 'ShaderNodeMapRange'); up.inputs[1].default_value = h - .005; up.inputs[2].default_value = h + .0005; up.inputs[4].default_value = .30; t.links.new(sp.outputs[2], up.inputs[0])
    chip = node(t, 'ShaderNodeMath', operation='ADD'); t.links.new(big.outputs[0], chip.inputs[0]); t.links.new(up.outputs[0], chip.inputs[1]); cut = node(t, 'ShaderNodeValToRGB'); cut.color_ramp.elements[0].position = .665; cut.color_ramp.elements[1].position = .682; t.links.new(chip.outputs[0], cut.inputs[0])
    en = node(t, 'ShaderNodeValToRGB'); en.color_ramp.elements[0].color = (.030, .055, .062, 1); en.color_ramp.elements[1].color = (.055, .092, .098, 1); t.links.new(big.outputs[0], en.inputs[0]); rust = node(t, 'ShaderNodeValToRGB'); rust.color_ramp.elements[0].color = (.012, .008, .006, 1); rust.color_ramp.elements[1].color = (.10, .038, .014, 1); t.links.new(fine.outputs[0], rust.inputs[0])
    mix = node(t, 'ShaderNodeMix', data_type='RGBA'); t.links.new(cut.outputs[0], mix.inputs[0]); t.links.new(en.outputs[0], mix.inputs[6]); t.links.new(rust.outputs[0], mix.inputs[7]); t.links.new(mix.outputs[2], p.inputs['Base Color'])
    ro = node(t, 'ShaderNodeMapRange'); ro.inputs[3].default_value = .27; ro.inputs[4].default_value = .8; t.links.new(cut.outputs[0], ro.inputs[0]); t.links.new(ro.outputs[0], p.inputs['Roughness'])
    bu = node(t, 'ShaderNodeBump', Strength=.6, Distance=.0004, invert=True); t.links.new(cut.outputs[0], bu.inputs['Height']); t.links.new(bu.outputs[0], p.inputs['Normal']); o.data.materials.append(m)
    # the handle, on the far side from the palm
    cu = D.curves.new('Handle', 'CURVE'); cu.dimensions = '3D'; s = cu.splines.new('BEZIER'); s.bezier_points.add(3)
    for q, (x, z) in zip(s.bezier_points, ((r - .001, .024), (r + .024, .020), (r + .022, -.014), (r - .001, -.022))): q.co = (0, x * side, z); q.handle_left_type = q.handle_right_type = 'AUTO'
    cu.bevel_depth = .0033; cu.bevel_resolution = 6; cu.resolution_u = 24; hd = link(D.objects.new('Handle', cu)); hd.parent = o; cu.materials.append(m)
    tea = lathe('Tea', [(0., .034), (r - w - .0001, .034), (r - w, .0344)]); tea.parent = o; q, t, p = material('Tea'); p.inputs['Base Color'].default_value = (.020, .006, .002, 1); p.inputs['Roughness'].default_value = .03; tea.data.materials.append(q); return o
MUG = mug(); MUG.rotation_mode = 'QUATERNION'

# ---- what he does, second by second
def smooth(x): x = min(1., max(0., x)); return x * x * x * (x * (6 * x - 15) + 10)
def nz(t, k, f=1.): return noise.noise(Vector((t * f, k * 7.3, k * 1.7)))
def eul(n, x=0., y=0., z=0.): b = B[n]; b.rotation_mode = 'XYZ'; b.rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
HEAR = 1.35   # the radio speaks
def lid(t):   # blinks: one as the eyes leave the fire, one later, quick down, slower up
    c = 0.
    for at in (HEAR + .16, 3.9): d = t - at; c = max(c, smooth((d + .09) / .09) if d < 0 else 1 - smooth((d - .03) / .19))
    return c
def key(o, f, *paths):
    for p in paths: o.keyframe_insert(p, frame=f)
EYES = (W_ @ B['MSTR-TGT-Eyes'].matrix).copy(); FIRE = Vector((.28, -1.15, .75)); RADIO = Vector((1.05, -1.55, 1.42)); FAR = Vector((2.10, -3.0, 2.16))
def act(f):
    t = (f - 1) / FPS; h1 = smooth((t - HEAR - .10) / .75); h2 = smooth((t - 3.0) / 1.0); br = math.sin(2 * math.pi * (t + .4) / 3.4); hold = smooth((t - HEAR) / .3) * (1 - smooth((t - HEAR - 1.) / .5)); br *= 1 - .8 * hold   # he stops breathing to listen
    # head: over the mug, then up and to the side, the eyes always first
    eul('FK-Head', *(x + .55 * nz(t, k, .8) for k, x in enumerate((11 - 8 * h1 - 5 * h2, -3. + 15 * h1 - 4 * h2, -1. + 3.5 * h1 - 1.5 * h2)))); eul('FK-Neck', 5 - 2 * h1 + .5 * nz(t, 5, .6), 5 * h1 - 3 * h2, 0); b1 = smooth((t - HEAR - .30) / 1.25); b2 = smooth((t - 3.05) / 1.4); eul('FK-Chest', 3.5 - 1.7 * br - 5.5 * b1 - 2. * b2, -2. + 8. * b1 + 1.5 * b2 + 1.2 * nz(t, 8, .45), 1.6 * nz(t, 9, .4) - 1.4 * b1); eul('FK-Shoulder.R', 0, 0, 1.6 * br + 2.2 * hold)   # the shoulders follow the head, later and heavier
    e1 = smooth((t - HEAR) / .13); e2 = smooth((t - 2.75) / .15); jit = Vector([.018 * noise.noise(Vector((math.floor(t * 3.1) * 3.7, k * 9., 1))) for k in range(3)]); m = EYES.copy(); m.translation = FIRE.lerp(RADIO, e1).lerp(FAR, e2) + jit * 2; put('MSTR-TGT-Eyes', m)
    c = lid(t)
    for s in 'LR': B[f'Blink.{s}'].location = (0, -.0060 * c + (1 - c) * (-.0010 * (1 - e1) + .0008 * e1), 0); B[f'ACT-Eyebrow_Inner.{s}'].location = (0, .0035 - .0020 * h1 + .0075 * h2, 0); B[f'ACT-Eyebrow_Outer.{s}'].location = (0, .0010 + .0020 * h1 + .0015 * h2, 0)
    B['ACT-Eyebrow_Mid'].location = (0, .0045 - .0030 * h1 + .0050 * h2, 0)
    # the mug comes down from the mouth and stops halfway
    g = smooth((t - HEAR - .25) / 1.5); p = Vector((-.135, -.300, 1.468)) + Vector((-.010, -.014, -.046)) * g + Vector((nz(t, 11, 1.1), nz(t, 12, 1.1), nz(t, 13, 1.3))) * .0016 + Vector((0, -.0012, .0016)) * br
    hand(p, D_ + Vector((0, 0, -.16 * (1 - g))), T_ + Vector((.08 * (1 - g), .20 * (1 - g), 0))); MUG.matrix_world = W_ @ WRIST.matrix @ MUG_IN_HAND
    tap = smooth((t - 3.3) / .12) * (1 - smooth((t - 3.42) / .2)); eul('FK-Finger_Index1.R', CURL['Index', 1] - 7 * tap, 0, SPREAD['Index'])
    for n in ('FK-Head', 'FK-Neck', 'FK-Chest', 'FK-Shoulder.R', 'FK-Finger_Index1.R'): B[n].keyframe_insert('rotation_euler', frame=f)
    for n in ('Blink.L', 'Blink.R', 'ACT-Eyebrow_Inner.L', 'ACT-Eyebrow_Inner.R', 'ACT-Eyebrow_Outer.L', 'ACT-Eyebrow_Outer.R', 'ACT-Eyebrow_Mid', 'MSTR-TGT-Eyes'): B[n].keyframe_insert('location', frame=f)
    WRIST.rotation_mode = 'QUATERNION'; hand(p, D_ + Vector((0, 0, -.16 * (1 - g))), T_ + Vector((.08 * (1 - g), .20 * (1 - g), 0))); key(WRIST, f, 'location', 'rotation_quaternion'); key(MUG, f, 'location', 'rotation_quaternion')

# ---- the other arm: in his own film it is a machine. Here it is the mirror picture of his right one, worked out for a pose of its own every few frames
import numpy as np
ARM_STEP = 6
def warm(f):   # his left hand is held out to the fire, open; when the radio speaks it stops and closes a little. All is written for the right one, seen in the mirror
    t = (f - 1) / FPS; h1 = smooth((t - HEAR - .15) / .9); at = Vector((-.215, -.330, 1.205)) + Vector((.004 * nz(t, 91, .7), .006 * nz(t, 92, .6) + .022 * h1, .006 * nz(t, 93, .7) - .012 * h1)); d = Vector((.30, -.90, .22 + .10 * h1)).normalized(); n = Vector((.05, -.42, -.90)); hand(at, d, d.cross(n)); elbow((-.60, .16, .80))
    for k_, v in LEFTY.items(): eul(k_, *(x + (13 * h1 if i == 0 and 'Thumb' not in k_ else 0) + (1.5 * nz(t, 95 + len(k_), .9) if i == 0 else 0) for i, x in enumerate(v)))
    bpy.context.view_layer.update()
LEFTY = {**{f'FK-Finger_{n}{k}.R': (g,) for n, q in (('Index', (4, 12, 8)), ('Middle', (8, 14, 9)), ('Ring', (12, 17, 10)), ('Pinky', (15, 18, 12))) for k, g in zip((1, 2, 3), q)}, 'FK-Finger_Thumb1.R': (-6, 0, 8), 'FK-Finger_Thumb2.R': (14,), 'FK-Finger_Thumb3.R': (12,)}
def left_arm():
    src = [(D.objects['GEO-einar_jacket_main'], SEAM), (D.objects['GEO-einar_glove'], None), (D.objects['GEO-einar_fingers'], None), (D.objects['GEO-einar_jacket_tape'], None)]; Q = B['Properties_Character_Einar']; keep = {n: tuple(B[n].rotation_euler) for n in LEFTY}
    for o, cut in src:
        at = o.data.attributes.new('RestX', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.array([v.co.x for v in o.data.vertices], 'f'))
    keys = [f for f in range(1, LAST + ARM_STEP, ARM_STEP) if len(frames()) > 20 or any(abs(f - g) <= ARM_STEP for g in frames())]; made = {}
    Q['Quality'] = 3; RIG.update_tag()
    pole = next(x for x in ('IK-POLE-UpperArm.R', 'IK-POLE-P-UpperArm.R') if x in B); was = B[pole].matrix_basis.copy()
    for f in keys:
        S.frame_set(f); act_pose(f); warm(f); dg = None
        for o, _ in src: o.hide_viewport = False
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        for o, cut in src:
            e = o.evaluated_get(dg)
            if o not in made:
                me = D.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=dg); x = np.empty(len(me.vertices), 'f'); me.attributes['RestX'].data.foreach_get('value', x); co = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co)
                n = link(D.objects.new('Left_' + o.name[10:], me)); n.matrix_world = Matrix.Scale(-1, 4, Vector((1, 0, 0))) @ o.matrix_world; n.shape_key_add(name='Basis'); made[o] = n
                if cut is not None:   # the body of the coat is his own; only the sleeve is taken, from a little inside the armhole
                    g = n.vertex_groups.new(name='Sleeve'); g.add([int(i) for i in np.nonzero(x < cut)[0]], 1., 'REPLACE'); k = n.modifiers.new('Sleeve', 'MASK'); k.vertex_group = 'Sleeve'
            n = made[o]; me = e.to_mesh(preserve_all_data_layers=False, depsgraph=dg); co = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co); e.to_mesh_clear(); b = n.shape_key_add(name=f'F{f}'); b.data.foreach_set('co', co)
        for o, _ in src: o.hide_viewport = True
    for n in made.values():
        for i, f in enumerate(keys):
            b = n.data.shape_keys.key_blocks[f'F{f}']
            for q, v in ((f - ARM_STEP, 0.), (f, 1.), (f + ARM_STEP, 0.)): b.value = v; b.keyframe_insert('value', frame=q)
        for c in curves_of(n.data.shape_keys.animation_data):
            for q in c.keyframe_points: q.interpolation = 'LINEAR'
    B[pole].matrix_basis = was
    for n, v in keep.items(): B[n].rotation_euler = v
    Q['Quality'] = 0; RIG.update_tag(); S.frame_set(keys[0])
SEAM = -.150
def curves_of(ad):
    act_ = ad.action
    if hasattr(act_, 'fcurves'): return list(act_.fcurves)
    return [c for l in act_.layers for s_ in l.strips for b in s_.channelbags for c in b.fcurves]
def act_pose(f): MUG.matrix_world = W_ @ WRIST.matrix @ MUG_IN_HAND

# ---- light, air, camera
def skin():   # the skin was painted for another renderer: here the blood under it shines through too strongly
    for n in ('einar.skin', 'einar.skin.fingers'):
        t = D.materials[n].node_tree
        for p in [x for x in t.nodes if x.type == 'BSDF_PRINCIPLED' and x.inputs['Subsurface Weight'].default_value > .5]:
            p.inputs['Subsurface Scale'].default_value = .0034; p.inputs['Subsurface Radius'].default_value = (1., .34, .18); q = p.inputs['Base Color']; src = q.links[0].from_socket; co = p.inputs['Coat Weight']; sp = p.inputs['Specular IOR Level']
            for k_ in (co, sp):   # the scar shone like wet plastic
                if k_.is_linked: w_ = k_.links[0].from_socket; m_ = node(t, 'ShaderNodeMath', operation='MULTIPLY'); m_.inputs[1].default_value = .12 if k_ is co else .7; t.links.new(w_, m_.inputs[0]); t.links.new(m_.outputs[0], k_)
            h = node(t, 'ShaderNodeHueSaturation', Saturation=.74, Hue=.512, Value=1.06); t.links.new(src, h.inputs['Color']); t.links.new(h.outputs[0], q)
def world():
    w = D.worlds.new('Dusk'); S.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']; e = node(t, 'ShaderNodeTexEnvironment'); e.image = D.images.load(os.path.join(HERE, 'misty_8k.exr')); mp = node(t, 'ShaderNodeMapping'); tc = node(t, 'ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(TURN)); t.links.new(tc.outputs['Generated'], mp.inputs[0]); t.links.new(mp.outputs[0], e.inputs[0])
    hs = node(t, 'ShaderNodeHueSaturation', Saturation=.35); mul = node(t, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mul.inputs[0].default_value = 1; mul.inputs[7].default_value = (.36, .58, 1., 1); t.links.new(e.outputs[0], hs.inputs['Color']); t.links.new(hs.outputs[0], mul.inputs[6]); t.links.new(mul.outputs[2], bg.inputs[0]); bg.inputs[1].default_value = SKY
TURN, SKY = 100, .30
def lamp(kind, at, to, watts, size, rgb, name):
    l = D.lights.new(name, kind); l.energy = watts; l.color = rgb
    if kind == 'AREA': l.size = size; l.shape = 'DISK'
    else: l.shadow_soft_size = size
    o = link(D.objects.new(name, l)); o.location = at; look(o, to); return o
FACE = Vector((0, -.12, 1.62))
def lights():
    global LAMPS
    LAMPS = [lamp('AREA', (.42, -1.05, .98), FACE, 15., .34, (1., .60, .32), 'Fire'), lamp('AREA', (-.10, -.95, .80), FACE, 5., .22, (1., .54, .26), 'Fire2'), lamp('AREA', (-1.3, .85, 2.25), FACE, 42., .8, (.58, .76, 1.), 'Moon'), lamp('AREA', (-1.5, -.9, 1.9), FACE, 7., 1.6, (.55, .72, 1.), 'Sky'), lamp('AREA', (1.25, 1.0, 2.2), FACE, 22., .7, (.58, .76, 1.), 'Moon2')]
def eyes():   # the front of the eye is clear glass without a shadow; the flames are too near and would lie on it as a long smear, so it gets a small light of its own
    t = D.materials['eyes_shell'].node_tree; out = next(x for x in t.nodes if x.type == 'OUTPUT_MATERIAL' and x.is_active_output); b = t.nodes['Bump']; fr, gl, tr, mx = node(t, 'ShaderNodeFresnel', IOR=1.38), node(t, 'ShaderNodeBsdfGlossy', Roughness=.035), node(t, 'ShaderNodeBsdfTransparent'), node(t, 'ShaderNodeMixShader')
    for x in (fr, gl): t.links.new(b.outputs[0], x.inputs['Normal'])
    t.links.new(fr.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(gl.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs[0])
    t = D.materials['eyes.white'].node_tree; q = t.nodes['Principled BSDF'].inputs['Base Color']; src = q.links[0].from_socket; h = node(t, 'ShaderNodeHueSaturation', Saturation=.42, Value=.92); t.links.new(src, h.inputs['Color']); t.links.new(h.outputs[0], q)
    glass = [o for o in D.objects if 'cornea' in o.name or 'meniscus' in o.name]; no, only = D.collections.new('NoFire'), D.collections.new('Glass')
    for o in glass: no.objects.link(o); only.objects.link(o)
    for c in no.collection_objects: c.light_linking.link_state = 'EXCLUDE'
    for o in LAMPS: o.light_linking.receiver_collection = no
    global GLINT; k = GLINT = lamp('AREA', (.62, -1.55, 2.02), FACE, 9., .11, (1., .80, .58), 'Glint'); k.light_linking.receiver_collection = only
def glint():   # it stands where it shows in the upper part of the iris while he listens and looks up
    at = Vector()
    for f in (70, 110):
        S.frame_set(f); act(f); shoot(f); e = (W_ @ B['Blink.R'].matrix).translation.lerp((W_ @ B['Blink.L'].matrix).translation, .5); g = ((W_ @ B['MSTR-TGT-Eyes'].matrix).translation - e).normalized(); v = (CAM.location - e).normalized(); n = (g + Vector((-.12, 0, .10))).normalized(); at += (e + (2 * n.dot(v) * n - v) * 1.5) / 2
    GLINT.location = at; look(GLINT, FACE); GLINT.data.use_shadow = False; GLINT.data.cycles.use_multiple_importance_sampling = False; print('GLINT', [round(x, 2) for x in at], flush=True)
def flicker(f):
    t = f / FPS
    for k, o in enumerate(LAMPS[:2]): q = 1 + .20 * nz(t, 20 + k, 3.1) + .16 * nz(t, 30 + k, 7.7); o.data.energy = (15., 5.)[k] * q; o.data.keyframe_insert('energy', frame=f); o.location = Vector(((.42, -1.05, .98), (-.10, -.95, .80))[k]) + Vector((nz(t, 40 + k, 4.), nz(t, 50 + k, 4.), nz(t, 60 + k, 4.))) * .035; o.keyframe_insert('location', frame=f)
def camera():
    global CAM
    CAM = link(D.objects.new('KinoCam', D.cameras.new('KinoCam'))); S.camera = CAM; c = CAM.data; c.sensor_width = 36.; c.lens = 43.; c.dof.use_dof = True; c.dof.aperture_fstop = 1.7; c.dof.aperture_blades = 9; c.dof.aperture_rotation = .3; c.dof.aperture_ratio = 1.35; c.clip_start = .02   # the bokeh of a film lens stands upright
def shoot(f):
    t = (f - 1) / FPS; k = smooth(t / 5.6); CAM.location = Vector((.30, -1.42, 1.505)).lerp(Vector((.255, -1.28, 1.53)), k) + Vector((nz(t, 71, .55), nz(t, 72, .55), nz(t, 73, .7))) * .006; at = Vector((-.005, -.16, 1.512)) + Vector((nz(t, 74, .6), 0, nz(t, 75, .6))) * .004; look(CAM, at)
    CAM.data.dof.focus_distance = ((W_ @ B['Blink.L'].matrix).translation - CAM.location).length; key(CAM, f, 'location', 'rotation_euler'); CAM.data.dof.keyframe_insert('focus_distance', frame=f)
def sparks():   # behind him: near the lens a spark is only a blot
    m = D.materials.new('Spark'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e = node(t, 'ShaderNodeEmission', Strength=60.); e.inputs[0].default_value = (1., .30, .06, 1); t.links.new(e.outputs[0], node(t, 'ShaderNodeOutputMaterial').inputs[0]); r = random.Random(9); me = None
    for i in range(70):
        if me is None:
            import bmesh; q = bmesh.new(); bmesh.ops.create_uvsphere(q, u_segments=12, v_segments=8, radius=1.); me = D.meshes.new('Spark'); q.to_mesh(me); q.free(); me.materials.append(m)
        o = link(D.objects.new(f'Spark{i}', me)); born = r.uniform(-2.2, 4.8); life = r.uniform(1.2, 2.6); y = r.uniform(.25, 1.7); x = r.uniform(-.75, 1.05); v = r.uniform(.28, .60); size = r.uniform(.0005, .0012); q = r.uniform(0, 99)
        for f in range(1, LAST + 2, 2):
            u = (f - 1) / FPS - born; s = size * smooth(u / .15) * (1 - smooth((u - life + .5) / .5)) if 0 < u < life else 0.; o.location = (x + .10 * nz(u, q, .9), y + .07 * nz(u, q + 3, .9), 1.02 + v * u + .05 * nz(u, q + 5, 1.4)); o.scale = [max(s, 1e-6)] * 3; key(o, f, 'location', 'scale')
def steam():   # thin sheets that rise out of the mug and tear
    m = D.materials.new('Steam'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); tc = node(t, 'ShaderNodeTexCoord'); mp = node(t, 'ShaderNodeMapping'); n = node(t, 'ShaderNodeTexNoise', Scale=2.6, Detail=5., Roughness=.55, Distortion=1.4, noise_dimensions='4D'); t.links.new(tc.outputs['Generated'], mp.inputs[0]); mp.inputs['Scale'].default_value = (1.5, .7, 1.); t.links.new(mp.outputs[0], n.inputs['Vector']); info = node(t, 'ShaderNodeObjectInfo'); sp = node(t, 'ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Generated'], sp.inputs[0])
    def mth(op, x, y, cl=False):
        q = node(t, 'ShaderNodeMath', operation=op, use_clamp=cl)
        for i, v in enumerate((x, y)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: t.links.new(v, q.inputs[i])
        return q.outputs[0]
    t.links.new(mth('MULTIPLY', info.outputs['Random'], 40.), n.inputs['W'])
    for f in (1, LAST): u = (f - 1) / FPS; mp.inputs['Location'].default_value = (0, -.42 * u, 0); mp.inputs['Location'].keyframe_insert('default_value', frame=f)
    x = mth('SUBTRACT', 1., mth('POWER', mth('ABSOLUTE', mth('MULTIPLY', mth('SUBTRACT', sp.outputs[0], .5), 2.), 0.), 1.6)); y = sp.outputs[1]; body = mth('MULTIPLY', mth('MULTIPLY', x, mth('SUBTRACT', 1., y), True), mth('MULTIPLY', y, 7., True)); thick = mth('MULTIPLY', mth('MULTIPLY', mth('SUBTRACT', n.outputs[0], .46), 3.2, True), body); alpha = mth('MULTIPLY', thick, .13)
    tr = node(t, 'ShaderNodeBsdfTransparent'); d = node(t, 'ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (.9, .9, .9, 1); d2 = node(t, 'ShaderNodeBsdfTranslucent'); d2.inputs[0].default_value = (.9, .9, .9, 1); ad = node(t, 'ShaderNodeMixShader'); t.links.new(d.outputs[0], ad.inputs[1]); t.links.new(d2.outputs[0], ad.inputs[2]); mx = node(t, 'ShaderNodeMixShader'); t.links.new(alpha, mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(ad.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], node(t, 'ShaderNodeOutputMaterial').inputs[0])
    global VEILS; VEILS = []
    for k in range(4):
        me = D.meshes.new('Steam'); w, h = .042 + .008 * k, .20 + .02 * k; me.from_pydata([(-w, 0, 0), (w, 0, 0), (w, 0, h), (-w, 0, h)], [], [(0, 1, 2, 3)]); uv = None; o = link(D.objects.new(f'Steam{k}', me)); me.materials.append(m); o.visible_shadow = False; VEILS.append(o)
def drift(f):
    for k, o in enumerate(VEILS): p = MUG.matrix_world @ Vector((0, 0, .030)); o.location = p + Vector(((k - 1.5) * .008, (k - 1.5) * .010, 0)); o.rotation_euler = (.0, .10 * nz(f / FPS, 80 + k, .5), math.atan2(CAM.location.x - p.x, -(CAM.location.y - p.y)) + (k - 1.5) * .25); key(o, f, 'location', 'rotation_euler')
def near(f): return len(frames()) > 20 or any(abs(f - g) < 3 for g in frames())   # a look at a few frames poses only those
def build():
    skin(); world(); lights(); eyes(); camera(); sparks(); steam(); glint()
    for f in range(1, LAST + 2): (S.frame_set(f), act(f), flicker(f), shoot(f), drift(f)) if near(f) else None
    left_arm(); quiet(False)
def setup():
    W, H = map(int, a.size.split('x')); r = S.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100; r.use_compositing = r.use_sequencer = False; r.use_simplify = False; r.use_motion_blur = True; r.motion_blur_shutter = .5; r.use_persistent_data = False; r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '16'; r.film_transparent = False
    c = S.cycles; c.samples = a.samples; c.use_adaptive_sampling = True; c.adaptive_threshold = .012; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_prefilter = 'ACCURATE'; c.max_bounces = 10; c.transparent_max_bounces = 24; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6.; c.device = 'CPU'
    if a.device == 'gpu':
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
        for d in p.devices: d.use = d.type == 'OPTIX'
        c.device = 'GPU'
    v = S.view_settings; v.view_transform = 'AgX'; v.look = 'AgX - Medium High Contrast'; v.exposure = EXPO; v.gamma = 1.
    if a.crop: x0, y0, x1, y1 = map(float, a.crop.split(',')); r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = x0, x1, 1 - y1, 1 - y0
EXPO = 0.
def frames():
    out = []
    for p in a.frames.split(','):
        if '-' in p: x, y = map(int, p.split('-')); out += list(range(x, y + 1, a.step))
        else: out.append(int(p))
    return out
def paused():
    up = os.path.dirname(os.path.abspath(a.out)); return any(os.path.exists(os.path.join(up, n)) for n in ('PAUSE.txt', 'MEASURE.txt'))
def todo(): return [f for f in frames() if not os.path.exists(os.path.join(a.out, f'{f:04d}.png'))]
def live():   # one picture after another in the render view of the window; between two of them it looks for the pause sign
    bpy.context.preferences.view.render_display_type = 'NONE'; now = {}
    def show():
        for w in bpy.context.window_manager.windows:
            big = max(w.screen.areas, key=lambda q: q.width * q.height)
            for q in w.screen.areas:
                if q == big or q.type == 'VIEW_3D': q.type = 'IMAGE_EDITOR'
            for k in D.images:
                if k.type == 'RENDER_RESULT': big.spaces.active.image = k
    def done(*_):
        if 'f' in now:
            path = os.path.join(a.out, f"{now['f']:04d}.png")
            if os.path.exists(path + '.part.png'): os.replace(path + '.part.png', path); print(f"frame {now['f']}: {time.time() - now['t']:.1f} s", flush=True)
            now.clear()
    def stopped(*_): now.clear(); now['end'] = True
    def turn():
        if 'end' in now: return None
        if now or bpy.app.is_job_running('RENDER'): return .5
        if paused(): return 5.
        rest = todo()
        if not rest: print('ALL DONE', flush=True); return None
        now['f'], now['t'] = rest[0], time.time(); S.frame_set(rest[0]); S.render.filepath = os.path.join(a.out, f'{rest[0]:04d}.png.part.png'); show()
        with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]): bpy.ops.render.render('INVOKE_DEFAULT', write_still=True)
        show(); return 1.
    bpy.app.handlers.render_complete.append(done); bpy.app.handlers.render_cancel.append(stopped); bpy.app.timers.register(turn, first_interval=2.)
if __name__ == '__main__':
    build(); setup(); os.makedirs(a.out, exist_ok=True)
    if a.live: live()
    else:
        for f in todo():
            if paused(): print('PAUSED at', f, flush=True); os._exit(7)
            path = os.path.join(a.out, f'{f:04d}.png'); T = time.time(); S.frame_set(f); S.render.filepath = path + '.part.png'; bpy.ops.render.render(write_still=True); os.replace(path + '.part.png', path); print(f'frame {f}: {time.time() - T:.1f} s', flush=True)
