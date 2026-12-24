"""The shots in motion. python moves.py -- m09 --from 0 --to 95 --size 960x402 --samples 24 --out DIR
Each m.. builds its still from shots.py, wakes the people with act.py, and keys every frame. --save FILE.blend keeps the scene for a machine with plain Blender."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from act import *
import act, shots, person, wild, friends
FPS = 24
def V(*v): return Vector(v)
def named(*n): return [o for o in D.objects if o.name.split('.')[0] in n]
def group(name, at, parts):
    """Things that move as one: hung on an empty that stands at `at`."""
    e = D.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = at; bpy.context.view_layer.update()
    for o in parts: w = o.matrix_world.copy(); o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted(); o.matrix_basis = w
    return e
def carried(M, hands):
    """Hands that hold a thing go where the thing goes."""
    r = M.to_3x3(); return {k: (M @ V(*p), r @ V(*w), r @ V(*b), V(*e) + (M @ V(*p) - V(*p)) * .5) for k, (p, w, b, e) in hands.items()}
def wide(b, scale, room):
    """The backdrop `scale` times as large, and `room` times as much of it: past its edges the picture goes on mirrored, so the plane may bank and fall."""
    b.scale = (scale * room,) * 3; [setattr(u, 'uv', [(x - .5) * room + .5 for x in u.uv]) for u in b.data.uv_layers[0].data]
    for n in b.data.materials[0].node_tree.nodes:
        if n.type == 'TEX_IMAGE': n.extension = 'MIRROR'
def m09():
    """The engine is dead. Nigar pulls, the plane drops and shudders, the red lamp beats; a look at the dials and up again."""
    S = bpy.context.scene; mine = set(D.objects); shots.s09(); hs = [o for o in named('Shell', 'Cushion', 'Boom') if o.parent is None] + [o for o in named('Band') if o.parent is None and o.type == 'CURVE']
    n, a = Actor('nigar', extra=hs), Actor('ali'); cam = Shaken(S.camera); hub = named('Hub')[0]; mid = V(*[sum(c[i] for c in [hub.matrix_world @ Vector(b) for b in hub.bound_box]) / 8 for i in range(3)]); yoke = group('YokeTurn', mid, named('Grip', 'Horn', 'Hub', 'Badge')); Y0 = yoke.matrix_world.copy(); red = [o for o in named('Lamp') if o.data.color[1] < .1]; watt = [o.data.energy for o in red]; cold = [o for o in named('Lamp') if o not in red]; back = named('Backdrop'); b0 = [(b.location.copy(), b.rotation_euler.copy()) for b in back]; [wide(b, 1.16, 1.9) for b in back]; hits = ((.30, 1.7), (1.50, 1.2), (2.70, 2.1)); person.even(n.e, .45); side = S.camera.matrix_world.to_quaternion()
    def frame(f, t):
        j = sum(k * jolt(t, h) for h, k in hits); fall = ease((t - .3) / 3.2); fear = .5 + .5 * ease(t / 1.5); bank = 9 * nz(t, 31, .55) - 9. * fall; rattle = nz(t, 32, 9.) * (.5 + .5 * abs(j))
        # the yoke: she pulls, it shudders in her hands, she corrects the bank
        pull = .034 * bump_(t, .42, .30, .35, .5) + .050 * ease((t - 2.45) / .45); turn_ = math.radians(17 * nz(t, 11, .85) + 6 * ease((t - 2.4) / .4) + 1.6 * nz(t, 12, 5.) + 2.2 * j); M = Matrix.Translation(V(0, pull, .30 * pull + .0016 * nz(t, 13, 6.))) @ Euler((math.radians(-3 * pull / .02), turn_, 0)).to_matrix().to_4x4(); yoke.location = Y0.translation + M.translation; yoke.rotation_mode = 'XYZ'; yoke.rotation_euler = M.to_euler(); keyed(yoke, f, yoke.location, yoke.rotation_euler); W = Matrix.Translation(yoke.location) @ M.to_3x3().to_4x4() @ Y0.inverted()
        look = bump_(t, 1.05, .16, .55, .18); breath = .5 + .5 * math.sin(t * 2 * math.pi / 1.25 - .6)
        n.play(f, more=dict(spine__001=(-3.0 - 1.4 * j + 60 * pull, 0, 0), spine__002=(-3.0 - 1.6 * j + 70 * pull, 1.6 * nz(t, 41, .6) + math.degrees(turn_) * .10, .9 * j + .10 * bank), spine__003=(1.2 * breath - .8 * j, 0, 0), spine__004=(1.8 * j, 1.5 * nz(t, 42, .7), 0), spine__005=(1.6 * j - 2.5 * look, 0, 0), spine__006=(3.0 + 2.8 * j - 8 * look + 1.6 * nz(t, 43, .8) + .5 * rattle, -4 * look + 4 * nz(t, 44, .6), 2.2 * nz(t, 45, .6) - 1.7 * j - .25 * bank)), breath=breath * 1.1, hands=carried(W, n.hands), gaze=(3 * look + 1.6 * nz(t, 46, 1.6), -13 * look + 1.2 * nz(t, 47, 1.5)),
               face={'eyeBlinkLeft': max(blink(t, 1.02, 1.80, 3.25), .22 * look), 'eyeBlinkRight': max(blink(t, 1.02, 1.80, 3.25), .22 * look), 'jawOpen': .05 * breath + .16 * bump_(t, 2.35, .25, .6, .6) - .03, 'browInnerUp': .35 * ease((t - 2.2) / .5) - .2 * look, 'browDownLeft': .35 * look + .10 * nz(t, 48), 'browDownRight': .35 * look + .10 * nz(t, 49), 'mouthStretchLeft': -.45 * ease((t - 2.3) / .4), 'mouthStretchRight': -.45 * ease((t - 2.3) / .4), 'eyeWideLeft': .35 * ease((t - 2.3) / .3) * fear, 'eyeWideRight': .35 * ease((t - 2.3) / .3) * fear, 'noseSneerLeft': .15 * abs(j), 'noseSneerRight': .15 * abs(j)})
        lag = sum(k * jolt(t, h + .05, 4.2, 4.) for h, k in hits); turnto = ease((t - 1.7) / .45) * (1 - ease((t - 3.1) / .5))
        a.play(f, more=dict(spine__001=(-1.8 * lag, 0, 0), spine__002=(-1.6 * lag - 1.5 * fall, 0, 1.6 * lag), spine__003=(0, 1.5 * nz(t, 61, .6), 0), spine__005=(1.8 * lag, 3 * turnto, 0), spine__006=(2.4 * lag + 1.5 * nz(t, 62, .7), 12 * turnto + 2 * nz(t, 63, .5), 1.6 * nz(t, 64, .5))), breath=.5 + .5 * math.sin(t * 2 * math.pi / 1.05), gaze=(7 * turnto + 1.5 * nz(t, 65, 1.4), 1.5 * nz(t, 66, 1.3)), face={'eyeBlinkLeft': blink(t, .55, 1.72, 3.1), 'eyeBlinkRight': blink(t, .55, 1.72, 3.1), 'jawOpen': .06 * nz(t, 67, 1.2) + .10 * bump_(t, 2.0, .2, .3, .4), 'browInnerUp': .3 * ease((t - 1.7) / .4)})
        beat = .30 + .70 * (.5 + .5 * math.cos((t - .15) * 2 * math.pi / .92)) ** 1.6
        for o, w in zip(red, watt): o.data.energy = w * beat * 1.15; o.data.keyframe_insert('energy', frame=f)
        for (p, r), b in zip(b0, back): keyed(b, f, p + side @ V(-3.0 * nz(t, 71, .35) + 1.2 * t, 5.5 * fall + 1.0 * j, 0), (side @ Euler((0, 0, math.radians(-bank))).to_quaternion()).to_euler('XYZ', b.rotation_euler))
        cam.at(f, t, .014, .75, 3, (.75 * j + .10 * rattle, .45 * j + .08 * rattle, 1.1 * j + .22 * bank), (.004 * j, -.012 * j, -.07 * ease(t / 4)))
    return 4., frame
MOVES = {k: v for k, v in list(globals().items()) if k[0] == 'm' and k[1:3].isdigit()}
def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]; opt = lambda k, d: a[a.index('--' + k) + 1] if '--' + k in a else d
    for k in [x for x in a if x in MOVES]:
        friends._pal.clear(); friends.CAST.clear(); person._mask.clear(); wild._lib.clear(); bpy.ops.wm.read_factory_settings(use_empty=True); S = shots.S = bpy.context.scene; S.render.fps = FPS; import time; t0 = time.time(); secs, frame = MOVES[k](); N = round(secs * FPS); print('built', round(time.time() - t0), 's', flush=True)
        for i in range(-1, N + 1): frame(T0 + i, i / FPS)
        for ac in D.actions:
            for l in getattr(ac, 'layers', []):
                for st in l.strips:
                    for bag in st.channelbags:
                        for c in bag.fcurves:
                            for p in c.keyframe_points: p.interpolation = 'LINEAR'
        S.frame_start, S.frame_end = T0, T0 + N - 1; print('keyed', N, 'frames', round(time.time() - t0), 's', flush=True)
        r = S.render; r.engine = 'CYCLES'; w, h = map(int, opt('size', '960x402').split('x')); r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; c = S.cycles; c.samples = int(opt('samples', 24)); c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoising_prefilter = 'ACCURATE'; c.max_bounces = 8; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 4; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; r.image_settings.file_format = 'PNG'; r.use_motion_blur = '--sharp' not in a and '--draft' not in a; r.motion_blur_shutter = .5; r.use_persistent_data = True
        for o in D.objects:
            m = o.modifiers.get('Fine')
            if m and m.render_levels > 2: m.render_levels = 2
            if m and '--draft' in a: m.render_levels = min(1, m.render_levels)
            if '--draft' in a and o.name.startswith('fuzz'): o.hide_render = True
        if opt('save', ''): bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=opt('save', ''), compress=True); print('saved', flush=True)
        q = opt('border', ''); r.use_border = r.use_crop_to_border = bool(q); (r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y) = map(float, q.split(',')) if q else (0, 1, 0, 1); out = opt('out', '/tmp/film/mv/' + k); os.makedirs(out, exist_ok=True); L = [int(x) for x in opt('frames', '').split(',') if x] or range(int(opt('from', 0)), min(N, int(opt('to', N - 1)) + 1), int(opt('step', 1)))
        for i in L:
            p = os.path.join(out, f'{i:04d}.png')
            if os.path.exists(p) and '--again' not in a: continue
            t1 = time.time(); S.frame_set(T0 + i); r.filepath = p; bpy.ops.render.render(write_still=True); print('frame', i, round(time.time() - t1, 1), 's', flush=True)
        print('done', k, flush=True)
if __name__ == '__main__': main()
