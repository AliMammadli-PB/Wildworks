"""The large generator starts, runs and stops: eighteen seconds round it. Every part that moves here is a model of its own in the game (bigworks.APART), every light a mesh of its own.
  blender -b --factory-startup -P Art/blender/gen_film.py -- Film_FuelGenBig.glb FOLDER_FOR_FRAMES SKY.hdr BACKDROP.hdr CONCRETE_FOLDER WIDTH HEIGHT SAMPLES FIRST LAST [STEP]
Frames that are there already are left alone, so it can be stopped and taken up again. The sound is Tools/generator_audio.py; both keep the times of WHEN."""
import sys, random
from math import pi, sin, exp
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
FPS, LONG = 30, 18.
WHEN = dict(ready=1., run=1.7, warn=1.9, crank=2.5, fire=3.55, full=5.6, off=14.2, still=16.4, dark=16.9)   # seconds
def ease(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
def speed(t): # of the engine: 0 at rest, 1 at its working speed. the starter turns it in jerks, then it fires and runs up
    w = WHEN
    if t < w['crank'] or t > w['still']: return 0.
    if t < w['fire']: return .13 * ease((t - w['crank']) / .25) * (1 + .35 * sin(2 * pi * 5.2 * (t - w['crank'])))
    if t < w['off']: return .13 + .87 * ease((t - w['fire']) / (w['full'] - w['fire'])) + .05 * exp(-((t - w['full']) / .3) ** 2)
    return max(0., 1 - (t - w['off']) / (w['still'] - w['off'])) ** 1.5
def lamp(t, on, off, seed): # a tube that starts: two flashes, then it stays
    if t < on or t > off: return .0
    d = t - on; return 1. if d > .34 else (.8 if d < .05 or .13 < d < .2 else .08)
# the camera: time, eye, what it looks at (metres)
WAY = [(0., (13.0, -9.6, 1.9), (.9, -.2, 2.35)), (3.7, (11.0, -9.6, 1.95), (1.2, -.2, 2.55)), (6.2, (5.2, -5.9, 2.0), (1.7, .1, 1.75)), (8., (1.9, -4.3, 1.95), (1.4, .1, 1.5)), (10., (-1.2, -4.3, 1.95), (-.6, -.7, 1.75)), (12.2, (-5.6, -6.4, 2.2), (-1.7, -.9, 1.8)), (14.4, (-8.0, -9.0, 2.7), (-.3, -.2, 2.35)), (18., (-5.6, -10.6, 2.9), (.1, 0., 2.4))]
def way(t, k): # an even curve through them
    i = max(0, min(len(WAY) - 2, sum(w[0] <= t for w in WAY) - 1)); a, b = WAY[i], WAY[i + 1]; h = b[0] - a[0]; u = (t - a[0]) / h; out = []
    for j in range(3):
        slope = lambda n: 0. if n in (0, len(WAY) - 1) else (WAY[n + 1][k][j] - WAY[n - 1][k][j]) / (WAY[n + 1][0] - WAY[n - 1][0])
        p, q, m, n = a[k][j], b[k][j], slope(i) * h, slope(i + 1) * h; out.append(p * (1 + 2 * u) * (1 - u) ** 2 + m * u * (1 - u) ** 2 + q * u * u * (3 - 2 * u) + n * u * u * (u - 1))
    return out

CARD, BAY = (6., 9., 7.), 30   # how bright the two cards are, and each tube over the engine (watts)
def main():
    import bpy
    from mathutils import Vector
    import shots
    glb, out, sky, back, floor, *n = sys.argv[sys.argv.index('--') + 1:]; W, H, N, first, last, *step = map(int, n); step = step[0] if step else 1; sc, cam = shots.stage(glb, sky, back, floor, W, H, N); r = sc.render; r.fps = FPS; r.use_persistent_data = True; sc.cycles.max_bounces = 10; r.use_motion_blur = True; r.motion_blur_shutter = .5; cam.data.lens = 35; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.; sc.view_settings.exposure = .1; cam.rotation_mode = 'QUATERNION'
    # black metal shows only what it mirrors. Two wide soft cards stand where its long side and its end throw the camera's look: bright above, fading to nothing below, so that a gradient runs over the bowed sheets. A cool rim from behind draws the roof line and the rails. None of them lights the ground, which would mirror it as a white pool
    metal = bpy.data.collections.new('COL_Lit'); [metal.objects.link(o) for o in bpy.data.objects if o.type == 'MESH' and o.name != 'Plane']; from mathutils import Matrix
    def only(o): o.light_linking.receiver_collection = metal; o.visible_camera = False
    def lamp_(name, at, to, size, watt, tint):
        d = bpy.data.lights.new(name, 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y = size; d.energy = watt; d.color = tint; o = bpy.data.objects.new(name, d); sc.collection.objects.link(o); o.location = at; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y'); only(o); return o
    lamp_('LGT_Rim_Back', (-3., 9.5, 8.5), (0, 0, 3.4), (12, 2.2), 1300, (.80, .90, 1.)); lamp_('LGT_Rim_Tank', (-11., 1., 5.), (-3., -1., 1.6), (3, 2), 500, (.80, .90, 1.))
    def card_(name, a, b, z0, z1, power, tint): # a glowing wall from a to b on the ground plan
        me = bpy.data.meshes.new(name); me.from_pydata([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); only(o); o.visible_shadow = False
        m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; l = t.links.new; t.nodes.clear(); x = t.nodes.new('ShaderNodeSeparateXYZ'); l(t.nodes.new('ShaderNodeUVMap').outputs[0], x.inputs[0]); k = None
        for i, stops in ((0, ((0., 0), (.30, .55), (.52, 1.), (.72, .45), (1., 0))), (1, ((0., 0), (.45, .35), (.8, 1.), (1., .1)))):
            c = t.nodes.new('ShaderNodeValToRGB'); c.color_ramp.interpolation = 'B_SPLINE'; e = c.color_ramp.elements; e[0].position = 0; e[1].position = 1; [e.new(p) for p, _ in stops[1:-1]]; [setattr(q, 'color', (v, v, v, 1)) for q, (_, v) in zip(e, stops)]; l(x.outputs[i], c.inputs[0])
            if k: q = t.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; l(k, q.inputs[0]); l(c.outputs[0], q.inputs[1]); k = q.outputs[0]
            else: k = c.outputs[0]
        q = t.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; l(k, q.inputs[0]); q.inputs[1].default_value = power; e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*tint, 1); l(q.outputs[0], e.inputs[1]); u = t.nodes.new('ShaderNodeOutputMaterial'); l(e.outputs[0], u.inputs[0]); me.materials.append(m)
    card_('LGT_Card_Side', (-24., -13.), (9., -16.), 0., 11., CARD[0], (1., .96, .91)); card_('LGT_Card_End', (15., -1.), (10., 17.), 0., 11., CARD[1], (.88, .94, 1.)); card_('LGT_Card_Return', (2., -19.), (28., -11.), 0., 11., CARD[2], (1., .96, .91))   # the last one for the way back, from the tank's end
    bay = [lamp_(f'LGT_Bay_{i}', (1.46, y, 2.74), (1.46, y + (.25 if y < 0 else 0), 0), (2., .16), 0, (.96, .98, 1.)) for i, y in enumerate((-.44, .22, .84))]   # what its three tubes give: the engine stands in light
    O = bpy.data.objects; glow = {}
    for k in ('Ready', 'Run', 'Beacon'): # each group of lights has a switch of its own
        for i, m in enumerate(O[k].data.materials):
            if m and 'Glow' in m.name: O[k].data = O[k].data.copy(); c = m.copy(); c.name = 'Glow_' + k; O[k].data.materials[i] = c; glow[k] = c.node_tree.nodes['Principled BSDF'].inputs; c.node_tree.links.remove(glow[k]['Base Color'].links[0]); glow[k]['Base Color'].default_value = (.03, .03, .03, 1)   # dark glass when it is off
    turn = {k: 0. for k in ('Wheel', 'Fan')}; frames = range(-1, int(LONG * FPS) + 2); [setattr(O[k], 'rotation_mode', 'XYZ') for k in ('Wheel', 'FanA', 'FanB', 'Flap')]; rnd = random.Random(3); flap = 0.
    # smoke: soft cards that always look into the camera. The game has one outlet for it
    def soot(): # a soft ragged blot, a little of everything behind it shows
        m = bpy.data.materials.new('smoke'); m.use_nodes = True; t = m.node_tree; l = t.links.new; t.nodes.clear(); at = t.nodes.new('ShaderNodeTexCoord').outputs['Object']; ln = t.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; l(at, ln.inputs[0]); no = t.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 2.2; no.inputs['Detail'].default_value = 5; no.noise_dimensions = '4D'; info = t.nodes.new('ShaderNodeObjectInfo'); l(at, no.inputs['Vector']); l(info.outputs['Random'], no.inputs['W'])
        def do(op, a, b): q = t.nodes.new('ShaderNodeMath'); q.operation = op; q.use_clamp = op == 'MULTIPLY'; [l(v, q.inputs[i]) if not isinstance(v, (int, float)) else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate((a, b))]; return q.outputs[0]
        far = t.nodes.new('ShaderNodeMapRange'); far.interpolation_type = 'SMOOTHSTEP'; l(ln.outputs['Value'], far.inputs[0]); [setattr(far.inputs[i], 'default_value', v) for i, v in ((1, 1.), (2, .1), (3, 0.), (4, 1.))]; al = t.nodes.new('ShaderNodeSeparateColor'); l(info.outputs['Color'], al.inputs[0]); a = do('MULTIPLY', do('MULTIPLY', far.outputs[0], do('SUBTRACT', do('MULTIPLY', no.outputs[0], 1.6), .35)), al.outputs[0]); d, tr, mx, o = (t.nodes.new('ShaderNode' + k) for k in ('BsdfDiffuse', 'BsdfTransparent', 'MixShader', 'OutputMaterial')); d.inputs[0].default_value = (.11, .11, .12, 1); l(a, mx.inputs[0]); l(tr.outputs[0], mx.inputs[1]); l(d.outputs[0], mx.inputs[2]); l(mx.outputs[0], o.inputs[0]); return m
    cards = []; bpy.ops.mesh.primitive_plane_add(size=2); card = bpy.context.object; card.data.materials.append(soot()); card.visible_shadow = card.visible_glossy = False
    for i in range(34): c = card.copy(); sc.collection.objects.link(c); c.rotation_mode = 'QUATERNION'; cards.append(c)
    bpy.data.objects.remove(card); sc.cycles.transparent_max_bounces = 40; life, born = 2.6, [WHEN['fire'] + .05 + i / 13 for i in range(int((WHEN['off'] + .7 - WHEN['fire']) * 13))]; drift = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(.8, 1.2), rnd.uniform(0, 6.28)) for _ in born]
    from mathutils import Quaternion
    for f in frames:
        t = f / FPS; v = speed(t); turn['Wheel'] += v * 6.1 * 2 * pi / FPS; turn['Fan'] += ease((t - 4.3) / 2.) * (1 - ease((t - 15.2) / 2.8)) * 2.3 * 2 * pi / FPS
        O['Wheel'].rotation_euler.x = turn['Wheel']; O['FanA'].rotation_euler.z = turn['Fan']; O['FanB'].rotation_euler.z = turn['Fan'] + .4
        want = 0. if t < WHEN['fire'] else min(1., v * 1.15) * (.92 + .05 * sin(2 * pi * 7.3 * t) + .035 * sin(2 * pi * 11.9 * t + 1)); flap += (want - flap) * .55; O['Flap'].rotation_euler.y = 1.02 * flap
        [O[k].keyframe_insert('rotation_euler', frame=f) for k in ('Wheel', 'FanA', 'FanB', 'Flap')]
        light = dict(Ready=3.4 * lamp(t, WHEN['ready'], 99, 1), Run=3.4 * lamp(t, WHEN['run'], WHEN['dark'], 2), Beacon=(.2 + 7. * max(0., sin(2 * pi * 1.1 * (t - WHEN['warn']))) ** 3) if WHEN['warn'] < t < WHEN['still'] else .05)
        for k, a in light.items(): glow[k]['Emission Strength'].default_value = a; glow[k]['Emission Strength'].keyframe_insert('default_value', frame=f)
        for o in bay: o.data.energy = BAY * lamp(t, WHEN['run'], WHEN['dark'], 2); o.data.keyframe_insert('energy', frame=f)
        eye, to = Vector(way(t, 1)), Vector(way(t, 2)); eye += Vector((sin(t * 1.3) * .010, sin(t * 1.7 + 1) * .008, sin(t * 2.1 + 2) * .007)); look = (to - eye).to_track_quat('-Z', 'Y'); cam.location = eye; cam.data.dof.focus_distance = max(2.2, (to - eye).length - .8); cam.data.dof.keyframe_insert('focus_distance', frame=f); cam.rotation_quaternion = look; cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
        for j, c in enumerate(cards):
            c.color = (0, 0, 0, 1); c.location = (2.96, .58, 4.4); c.scale = (.02,) * 3; mine = [i for i in range(j, len(born), len(cards)) if 0 <= t - born[i] < life]
            for i in mine:
                a = (t - born[i]) / life; dx, dy, up, roll = drift[i]; puff = 1 + 2.2 * exp(-(born[i] - WHEN['fire']) / .7); c.location = (2.92 - 1.5 * a * a - .35 * a + dx * .20 * a, .58 + .5 * a * a + dy * .20 * a, 4.62 + 2.5 * up * a ** .75); s = .11 + .75 * a ** .8; c.scale = (s,) * 3; c.color = (min(.9, .6 * puff) * min(1, a * 14) * (1 - a) ** 1.3, 0, 0, 1); c.rotation_quaternion = look @ Quaternion((0, 0, 1), roll + a * .8)
            [c.keyframe_insert(k, frame=f) for k in ('location', 'scale', 'color', 'rotation_quaternion')]
    if hasattr(sc.render, 'motion_blur_position'): sc.render.motion_blur_position = 'CENTER'
    Path(out).mkdir(parents=True, exist_ok=True)
    for f in range(first, last + 1, step):
        p = Path(out) / f'{f:04d}.jpg'
        if p.exists(): continue
        sc.frame_set(f); r.filepath = str(p); bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
if __name__ == '__main__': main()
