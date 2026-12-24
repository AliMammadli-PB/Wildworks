"""Renders a shot that moves.py saved, with nothing but Blender: blender -b shot.blend --python play.py -- --out DIR [--device gpu] [--size 1920x804] [--samples 64] [--frames 0-95] [--step 1]
Frames that are there already are left alone. A PAUSE.txt or MEASURE.txt beside the folder DIR stops it after the frame it is at (exit code 7)."""
import bpy, os, sys, time
a = sys.argv[sys.argv.index('--') + 1:]; opt = lambda k, d: a[a.index('--' + k) + 1] if '--' + k in a else d
'--blend' in a and bpy.ops.wm.open_mainfile(filepath=os.path.abspath(opt('blend', '')))   # where bpy is a module and no file is open yet
S = bpy.context.scene; r, c = S.render, S.cycles; out = os.path.abspath(opt('out', '')); os.makedirs(out, exist_ok=True); up = os.path.dirname(out); N = S.frame_end - S.frame_start + 1
r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = map(int, opt('size', '1920x804').split('x')); r.resolution_percentage = 100; c.samples = int(opt('samples', 64)); c.device = 'CPU'; c.denoiser = 'OPENIMAGEDENOISE'; r.image_settings.color_depth = '16'; r.use_persistent_data = '--keep' in a
if opt('device', 'cpu') == 'gpu':
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    c.device = 'GPU'
LIGHTER = {'m07': .35, 'm08': .35, 'm10': .25, 'm11': .3, 'm13': .2, 'm14': .35}   # stops: night shots that were hard to read on a screen in daylight
S.view_settings.exposure += LIGHTER.get(os.path.basename(bpy.data.filepath).split('.')[0], 0.)
GLOW = {'m02': (.40, .34, .28), 'm09': (1, .13, .06), 'm07': (.12, .08, .06), 'm10': (.10, .10, .11), 'm11': (.14, .145, .16), 'm13': (.14, .145, .16), 'm15': (.42, .42, .42)}   # what a face throws back into its open mouth: without it that is a black hole
DIM = {'Teeth': (.22, .21, .18), 'Gums': (.055, .016, .015), 'Tongue': (.075, .020, .018), 'Mouth': (.016, .0035, .003)}
def mouths(k):
    for m in bpy.data.materials:
        part = m.name.split('.')[0].rsplit('_', 1)[-1]
        if part not in DIM or k not in GLOW or not m.users: continue
        t = m.node_tree; N, L = t.nodes, t.links.new; o = next(n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output); was = o.inputs[0].links[0].from_socket; e = N.new('ShaderNodeEmission'); w = N.new('ShaderNodeLayerWeight'); f = N.new('ShaderNodeMath'); f.operation = 'SUBTRACT'; f.inputs[0].default_value = 1.15; add = N.new('ShaderNodeAddShader'); g = GLOW[k]; top = max(DIM[part]) * max(g); e.inputs[0].default_value = (*[a * b / top for a, b in zip(DIM[part], g)], 1); g_ = N.new('ShaderNodeMath'); g_.operation = 'MULTIPLY'; g_.inputs[1].default_value = top
        L(w.outputs['Facing'], f.inputs[1]); L(f.outputs[0], g_.inputs[0]); L(g_.outputs[0], e.inputs[1]); L(was, add.inputs[0]); L(e.outputs[0], add.inputs[1]); L(add.outputs[0], o.inputs[0])
mouths(os.path.basename(bpy.data.filepath).split('.')[0])
q = opt('border', ''); r.use_border = r.use_crop_to_border = bool(q)   # x0,x1,y0,y1 from below left, to look at a part
if q: r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = map(float, q.split(','))
want = []
for q in opt('frames', f'0-{N - 1}').split(','):
    if '-' in q: x, y = map(int, q.split('-')); want += list(range(x, min(y, N - 1) + 1, int(opt('step', 1))))
    else: want.append(int(q))
for i in want:
    f = os.path.join(out, f'{i:04d}.png')
    if os.path.exists(f): continue
    if any(os.path.exists(os.path.join(up, n)) for n in ('PAUSE.txt', 'MEASURE.txt')): print('PAUSED before', i, flush=True); sys.stdout.flush(); os._exit(7)
    t = time.time(); S.frame_set(S.frame_start + i); r.filepath = f[:-4] + '.part.png'; bpy.ops.render.render(write_still=True); os.replace(f[:-4] + '.part.png', f); print('frame', i, round(time.time() - t, 1), 's', flush=True)
print('ALL DONE', len(want), flush=True)
