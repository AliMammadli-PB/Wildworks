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
WAY = [(0., (10.6, -7.6, 1.9), (1.2, -.2, 2.5)), (3.7, (9.0, -7.7, 1.95), (1.4, -.2, 2.65)), (6.2, (4.3, -4.9, 2.0), (1.6, .1, 1.7)), (8., (1.6, -3.6, 1.95), (1.35, .1, 1.45)), (10., (-1.1, -3.6, 1.95), (-.6, -.7, 1.7)), (12.2, (-4.9, -5.3, 2.5), (-1.7, -.9, 1.8)), (14.4, (-6.6, -7.2, 4.6), (-.2, -.2, 2.8)), (18., (-4.4, -8.4, 5.0), (.2, 0., 2.7))]
def way(t, k): # an even curve through them
    i = max(0, min(len(WAY) - 2, sum(w[0] <= t for w in WAY) - 1)); a, b = WAY[i], WAY[i + 1]; h = b[0] - a[0]; u = (t - a[0]) / h; out = []
    for j in range(3):
        slope = lambda n: 0. if n in (0, len(WAY) - 1) else (WAY[n + 1][k][j] - WAY[n - 1][k][j]) / (WAY[n + 1][0] - WAY[n - 1][0])
        p, q, m, n = a[k][j], b[k][j], slope(i) * h, slope(i + 1) * h; out.append(p * (1 + 2 * u) * (1 - u) ** 2 + m * u * (1 - u) ** 2 + q * u * u * (3 - 2 * u) + n * u * u * (u - 1))
    return out

def main():
    import bpy
    from mathutils import Vector
    import shots
    glb, out, sky, back, floor, *n = sys.argv[sys.argv.index('--') + 1:]; W, H, N, first, last, *step = map(int, n); step = step[0] if step else 1; sc, cam = shots.stage(glb, sky, back, floor, W, H, N); r = sc.render; r.fps = FPS; r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .5; cam.data.lens = 28; cam.rotation_mode = 'QUATERNION'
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
        light = dict(Ready=3.4 * lamp(t, WHEN['ready'], 99, 1), Run=5. * lamp(t, WHEN['run'], WHEN['dark'], 2), Beacon=(.2 + 7. * max(0., sin(2 * pi * 1.1 * (t - WHEN['warn']))) ** 3) if WHEN['warn'] < t < WHEN['still'] else .05)
        for k, a in light.items(): glow[k]['Emission Strength'].default_value = a; glow[k]['Emission Strength'].keyframe_insert('default_value', frame=f)
        eye, to = Vector(way(t, 1)), Vector(way(t, 2)); eye += Vector((sin(t * 1.3) * .010, sin(t * 1.7 + 1) * .008, sin(t * 2.1 + 2) * .007)); look = (to - eye).to_track_quat('-Z', 'Y'); cam.location = eye; cam.rotation_quaternion = look; cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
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
