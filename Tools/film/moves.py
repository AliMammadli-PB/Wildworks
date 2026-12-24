"""The shots in motion. python moves.py -- m09 --from 0 --to 95 --size 960x402 --samples 24 --out DIR
Each m.. builds its still from shots.py, wakes the people with act.py, and keys every frame. --save FILE.blend keeps the scene for a machine with plain Blender."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from act import *
import act, shots, talk, thin, person, wild, friends
FPS = 24
def V(*v): return Vector(v)
def named(*n): return [o for o in D.objects if o.name.split('.')[0] in n]
def group(name, at, parts):
    """Things that move as one: hung on an empty that stands at `at`."""
    e = D.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = at; bpy.context.view_layer.update()
    for o in parts: w = o.matrix_world.copy(); o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted(); o.matrix_basis = w
    return e
def carried(M, hands, body=False):
    """Hands that hold a thing go where the thing goes; with the whole `body` the elbows go along, else half the way."""
    r = M.to_3x3(); return {k: (M @ V(*p), r @ V(*w), r @ V(*b), M @ V(*e) if body else V(*e) + (M @ V(*p) - V(*p)) * .5) for k, (p, w, b, e) in hands.items()}
def shifted(hands, **by):
    """The hands of the still, each moved by a vector: shifted(a.hands, R=(0, 0, .02))"""
    return {k: ((V(*p) + V(*by[k]), w, b, V(*e) + V(*by[k]) * .4) if k in by else (p, w, b, e)) for k, (p, w, b, e) in hands.items()}
def world(f, o, M): o.matrix_basis = M; keyed(o, f, o.location.copy(), None); o.rotation_mode = 'QUATERNION'; q = M.to_quaternion(); q.make_compatible(o.get('q') and Quaternion(o['q']) or q); o['q'] = tuple(q); o.rotation_quaternion = q; o.keyframe_insert('rotation_quaternion', frame=f)
def flows(f, material, by):
    """The pattern of a water or a smoke moves on by `by`."""
    for m in D.materials:
        if m.name.split('.')[0] == material:
            for n in m.node_tree.nodes:
                if n.type == 'MAPPING': n.inputs['Location'].default_value = by; n.inputs['Location'].keyframe_insert('default_value', frame=f)
def about(p, M): p = Matrix.Translation(p); return p @ M @ p.inverted()
def spin(x=0, y=0, z=0): return Euler([math.radians(v) for v in (x, y, z)], 'XYZ').to_matrix().to_4x4()
def both(n, v): return {n + 'Left': v, n + 'Right': v}
def breathe(t, period, k=0.): return .5 + .5 * math.sin(t * 6.283 / period + k)
def quiet(t, k, amp=1.):
    """What a living head and back do when they do nothing."""
    return dict(spine__002=(.5 * amp * nz(t, k, .35), .6 * amp * nz(t, k + 1, .3), 0), spine__004=(.8 * amp * nz(t, k + 2, .45), 1.2 * amp * nz(t, k + 3, .4), 0), spine__006=(1.3 * amp * nz(t, k + 4, .5), 2. * amp * nz(t, k + 5, .4), 1.2 * amp * nz(t, k + 6, .4)))
def plus(*ds):
    out = {}
    for d in ds:
        for k, v in d.items(): out[k] = tuple(a + b for a, b in zip(out.get(k, (0, 0, 0)), v))
    return out
def says(line, who, face, t, at):
    """The expression with the mouth of a recorded line on top, begun at second `at`."""
    m, w = talk.mouth(line, t - at, who.face); f = dict(face)
    for k in m: f[k] = f.get(k, 0.) * (1 - w) + m[k]
    return f
def m01():
    """The iron touches, smoke curls up, Ali lifts it, looks, and touches again."""
    S = bpy.context.scene; still('s01'); a = Actor('ali', .002); [ride(o, a.a, 'hand.R') for o in named('Grip', 'Collar', 'Shaft', 'Bit', 'Cable')]; cam = Shaken(S.camera)
    def frame(f, t):
        up = bump_(t, 1.7, .35, .35, .45); near = ease((t - 3.4) / .9); br = breathe(t, 3.4)
        a.play(f, more=plus(quiet(t, 1, .8), dict(spine__003=(1.2 * br, 0, 0), spine__006=(3. * up - 4. * near, 5. * up, -2. * up))), breath=br, hands=shifted(a.hands, R=(-.012 * up + .0012 * nz(t, 11, 2.2), .010 * up, .026 * up + .0010 * nz(t, 12, 2.5)), L=(.002 * nz(t, 13, .6) - .006 * up, .003 * nz(t, 14, .5), 0)), gaze=(1.2 * nz(t, 15, 1.5) + 4 * up, 1.0 * nz(t, 16, 1.3)), face={**both('eyeBlink', blink(t, 1.55, 3.15)), **both('eyeSquint', .5 * near), **both('mouthPress', .3 * near), 'jawOpen': .03 * up, **both('browDown', .25 * near)})
        flows(f, 'Smoke', (.15 * t, .1 * t, -1.1 * t)); cam.at(f, t, .008, .22, 21, move=(.02 * t / 5, 0, -.16 * t / 5))
    return 5., frame
def m02():
    """Rauf comes up from behind the engine with the spanner, sees us, grins."""
    S = bpy.context.scene; still('s02'); a = Actor('rauf', .001); [ride(o, a.a, 'hand.R') for o in named('Spanner', 'Jaw')]; cam = Shaken(S.camera)
    def frame(f, t):
        low = 1 - ease(t / 1.15); over = jolt(t, 1.05, 1.1, 2.6); d = -.27 * low + .012 * over; grin = ease((t - 1.0) / .45); nod = bump_(t, 2.5, .18, .05, .30); wag = 9 * math.sin((t - 1.4) * 9) * bump_(t, 1.45, .25, .45, .5); keyed(a.e, f, a.home.translation + V(0, -.03 * low, d)); br = breathe(t, 2.6)
        P = V(*a.hands['R'][0]); M = Matrix.Translation(V(.02 * low, 0, d * .95)) @ about(P, spin(0, wag, .3 * wag)); H = carried(M, {'R': a.hands['R']}); H['L'] = a.hands['L']
        a.play(f, more=plus(quiet(t, 101), dict(spine__001=(-7 * low, 0, 0), spine__006=(9 * low - 5 * nod, -10 * low + 3 * grin, 2 * grin - 3 * low))), breath=br, hands=H, gaze=(6 * low + 1.0 * nz(t, 105, 1.3), 5 * low), face={**{k: v * (grin - 1) * .85 for k, v in SMILE_(.85).items()}, **both('eyeBlink', blink(t, .75, 2.35)), **both('eyeSquint', -.5 * (1 - grin)), 'browInnerUp': .5 * bump_(t, 1.0, .2, .4, .5), 'jawOpen': .10 * bump_(t, 1.35, .15, .3, .3)}); cam.at(f, t, .010, .28, 31, move=(0, 0, -.05 * t / 4))
    return 4., frame
SMILE_ = lambda k: shots.SMILE(k)
def m03():
    """The hand comes up into the light, the key swings on its ring and settles."""
    S = bpy.context.scene; still('s03'); a = Actor('nigar', .003); p = shots.grasp(a.e, 'R')[0]; k = group('KeySwing', p, named('Ring', 'Bow', 'Blade', 'Tooth')); K = k.matrix_basis.copy(); cam = Shaken(S.camera); cam.c.data.dof.keyframe_insert('focus_distance', frame=T0); far = cam.c.data.dof.focus_distance
    def frame(f, t):
        low = 1 - ease(t / .9); go = V(.03 * low, .05 * low, -.20 * low) + V(nz(t, 201, .7), nz(t, 202, .6), nz(t, 203, .8)) * .004; flick = bump_(t, 2.3, .12, .02, .2); go += V(0, 0, .008 * flick); sw = 15 * math.exp(-1.0 * t) * math.sin(t * 6.283 * 1.9 + .6) + 9 * jolt(t, 2.42, 1.9, 1.2) + 1.0 * nz(t, 204, .8); br = breathe(t, 3.)
        a.play(f, more=plus(quiet(t, 205, .7), dict(spine__006=(-3 * low, 3 * ease((t - 2.2) / .8), 0))), breath=br, hands=shifted(a.hands, R=tuple(go))); world(f, k, Matrix.Translation(go) @ K @ spin(.5 * sw, sw, 14 * math.exp(-.7 * t) * math.sin(t * 5) + 6 * nz(t, 206, .5)))
        cam.at(f, t, .006, .20, 41, move=(-.015 * t / 4, 0, -.03 * t / 4)); cam.c.data.dof.focus_distance = far - .03 * t / 4; cam.c.data.dof.keyframe_insert('focus_distance', frame=f)
    return 4., frame
def m04():
    """The finger runs along the coast and stops: here."""
    S = bpy.context.scene; still('s04'); a = Actor('ali'); cam = Shaken(S.camera)
    def frame(f, t):
        g = 1 - ease((t - .25) / 2.7); tap = bump_(t, 3.15, .10, .02, .10) + bump_(t, 3.50, .10, .02, .10); go = V(-.155 * g, .075 * g + .022 * math.sin(g * 5.5) * g, .010 * tap + .002 * g); br = breathe(t, 3.6)
        a.play(f, more=plus(quiet(t, 301), dict(spine__003=(1.1 * br, 0, 0))), breath=br, hands=shifted(a.hands, R=tuple(go + V(nz(t, 305, 1.7), nz(t, 306, 1.6), 0) * .0012), L=(0, .003 * nz(t, 307, .4), 0))); cam.at(f, t, .006, .20, 51, move=(-.03 * g, 0, -.05 * t / 4.6))
    return 4.6, frame
def flight(e, others, speed, drift_, k):
    """Everything flies on together; the plane has its own small life in front of the camera."""
    S = bpy.context.scene; go = (e.matrix_world.to_3x3() @ V(0, -1, 0)); go.z = 0; go.normalize(); home = e.matrix_world.copy(); rest = [(o, o.matrix_world.translation.copy()) for o in others]; disc = named('Disc'); cam = Shaken(S.camera)
    def frame(f, t):
        on = go * speed * t; side = home.to_3x3() @ V(1, 0, 0); own = go * drift_ * (t - 2.2) + V(0, 0, .22 * nz(t, k, .5)) + side * .25 * nz(t, k + 1, .4); world(f, e, Matrix.Translation(on + own) @ home @ spin(1.1 * nz(t, k + 2, .6), 2.6 * nz(t, k + 3, .45), 1.0 * nz(t, k + 4, .4)))
        for o, p in rest: keyed(o, f, p + on)
        for o in disc: o.rotation_mode = 'XYZ'; o.rotation_euler = (math.pi / 2, t * 47, 0); o.keyframe_insert('rotation_euler', frame=f)
        base = cam.p.copy(); cam.p = base + on; cam.at(f, t, .10, .40, k + 5); cam.p = base
    return frame
def m05():
    """Dusk, out over the sea."""
    still('s05'); return 4.6, flight(next(o for o in named('Plane') if o.type == 'EMPTY'), named('Lamp'), 46., 1.1, 401)
def m06():
    """Night, over the clouds."""
    still('s06'); return 4.6, flight(next(o for o in named('Plane') if o.type == 'EMPTY'), [], 48., -.6, 421)
def m07():
    """A quiet night in the cabin: Rauf's head sinks and starts up, Ali turns from the window."""
    S = bpy.context.scene; still('s07'); hs = [o for o in named('Shell', 'Cushion', 'Boom', 'Band') if o.parent is None]; n, r_, a = Actor('nigar', extra=hs), Actor('rauf', .001), Actor('ali'); cam = Shaken(S.camera); back = named('Backdrop'); [wide(b, 1.12, 1.5) for b in back]; b0 = [b.location.copy() for b in back]; side = S.camera.matrix_world.to_quaternion()
    def frame(f, t):
        air = .35 * nz(t, 501, 1.4); br = breathe(t, 3.4); sleep = breathe(t, 4.2, 1.); sink = ease((t - .4) / 2.3) * (1 - ease((t - 2.75) / .28)); turn_ = ease((t - 2.6) / .8); glance = bump_(t, 1.1, .16, .5, .2)
        n.play(f, more=plus(quiet(t, 502), dict(spine__001=(-.6 * air, 0, 0), spine__006=(.8 * air - 3 * glance, -2 * glance, 0))), breath=br, hands=shifted(n.hands, R=(0, .004 * nz(t, 503, .6), .006 * nz(t, 504, .5)), L=(0, -.004 * nz(t, 503, .6), -.006 * nz(t, 504, .5))), gaze=(2 * glance + 1.4 * nz(t, 505, 1.1), -12 * glance + nz(t, 506, 1.2)), face={**both('eyeBlink', max(blink(t, 1.05, 1.80, 4.1), .2 * glance)), 'jawOpen': .02 * br})
        r_.play(f, more=plus(quiet(t, 511, .5), dict(spine__003=(1.8 * sleep, 0, 0), spine__004=(-3 * sink, 0, 0), spine__006=(.9 * air - 9 * sink, 2 * sink, 4 * sink))), breath=1.5 * sleep, face={'jawOpen': .10 * sleep + .05 * sink, 'browInnerUp': .3 * bump_(t, 2.78, .1, .1, .5)})
        a.play(f, more=plus(quiet(t, 521), dict(spine__004=(0, -7 * turn_, 0), spine__006=(.7 * air, -20 * turn_, 0))), breath=breathe(t, 3.7, 2.), gaze=(-12 * turn_ + 1.5 * nz(t, 525, 1.2), 0), face={**both('eyeBlink', blink(t, .9, 2.62))})
        for p, b in zip(b0, back): keyed(b, f, p + side @ V(-1.1 * t, .5 * nz(t, 531, .4), 0))
        cam.at(f, t, .010, .35, 61, (.3 * air, .2 * air, .5 * air), move=(0, 0, -.05 * t / 5))
    return 5., frame
def m08():
    """Birds out of the dark, over us and gone."""
    S = bpy.context.scene; still('s08'); cam = Shaken(S.camera); birds = []; act_ = next(x for x in D.actions if x.name.startswith('WingBeat')); lo, hi = act_.frame_range; mid = 1.35
    for i, e in enumerate(sorted([o for o in named('Goose') if o.type == 'EMPTY' and o.parent is None], key=lambda o: o.location.y)):
        arm = next(o for o in children(e) if o.type == 'ARMATURE'); ph = (.22, .60, .85, .1, .45, .3, .7, .5)[i % 8]; pace = FPS / 4.2 / (hi - lo) * 1.; d = arm.animation_data or arm.animation_data_create(); d.action = None; tr = d.nla_tracks.new(); L_ = (hi - lo) * pace; st = tr.strips.new('flap', int(round(T0 - 60)), act_); st.scale = pace * (1 + .06 * (i % 3 - 1)); st.repeat = 40
        if hasattr(st, 'action_slot') and act_.slots: st.action_slot = act_.slots[0]
        nose = e.matrix_world.to_3x3() @ V(0, -1, 0); birds.append((e, e.location.copy(), e.rotation_euler.copy(), nose, i))
    def frame(f, t):
        u = t - mid
        for e, p, r_, nose, i in birds: keyed(e, f, p + nose * 2.6 * u + V(.35 * nz(t, 601 + i, .8), -5.2 * u, .30 * nz(t, 611 + i, .9) + .55 * max(0, u) ** 1.5), V(r_.x + .10 * nz(t, 621 + i, .8), r_.y + .22 * nz(t, 631 + i, .9), r_.z + .08 * nz(t, 641 + i, .7)))
        hit = jolt(t, 1.62, 6., 6.); cam.at(f, t, .014, .55, 71, (1.6 * hit, .6 * hit, 2.2 * hit + 2.5 * ease((t - 1.2) / .6)), (0, -.02 * hit, 0))
    return 2.2, frame
def still(k): r = getattr(shots, k)(); bpy.context.view_layer.update(); return r
def wide(b, scale, room):
    """The backdrop `scale` times as large, and `room` times as much of it: past its edges the picture goes on mirrored, so the plane may bank and fall."""
    b.scale = (scale * room,) * 3; [setattr(u, 'uv', [(x - .5) * room + .5 for x in u.uv]) for u in b.data.uv_layers[0].data]
    for n in b.data.materials[0].node_tree.nodes:
        if n.type == 'TEX_IMAGE': n.extension = 'MIRROR'
def m09():
    """The engine is dead. Nigar pulls, the plane drops and shudders, the red lamp beats; a look at the dials and up again."""
    S = bpy.context.scene; mine = set(D.objects); still('s09'); hs = [o for o in named('Shell', 'Cushion', 'Boom') if o.parent is None] + [o for o in named('Band') if o.parent is None and o.type == 'CURVE']
    n, a = Actor('nigar', extra=hs), Actor('ali'); cam = Shaken(S.camera); hub = named('Hub')[0]; mid = V(*[sum(c[i] for c in [hub.matrix_world @ Vector(b) for b in hub.bound_box]) / 8 for i in range(3)]); yoke = group('YokeTurn', mid, named('Grip', 'Horn', 'Hub', 'Badge')); Y0 = yoke.matrix_world.copy(); red = [o for o in named('Lamp') if o.data.color[1] < .1]; watt = [o.data.energy for o in red]; cold = [o for o in named('Lamp') if o not in red]; back = named('Backdrop'); b0 = [(b.location.copy(), b.rotation_euler.copy()) for b in back]; [wide(b, 1.16, 1.9) for b in back]; hits = ((.30, 1.7), (1.50, 1.2), (2.70, 2.1)); person.even(n.e, .45); side = S.camera.matrix_world.to_quaternion()
    def frame(f, t):
        j = sum(k * jolt(t, h) for h, k in hits); fall = ease((t - .3) / 3.2); fear = .5 + .5 * ease(t / 1.5); bank = 9 * nz(t, 31, .55) - 9. * fall; rattle = nz(t, 32, 9.) * (.5 + .5 * abs(j))
        # the yoke: she pulls, it shudders in her hands, she corrects the bank
        pull = .034 * bump_(t, .42, .30, .35, .5) + .050 * ease((t - 2.45) / .45); turn_ = math.radians(17 * nz(t, 11, .85) + 6 * ease((t - 2.4) / .4) + 1.6 * nz(t, 12, 5.) + 2.2 * j); M = Matrix.Translation(V(0, pull, .30 * pull + .0016 * nz(t, 13, 6.))) @ Euler((math.radians(-3 * pull / .02), turn_, 0)).to_matrix().to_4x4(); yoke.location = Y0.translation + M.translation; yoke.rotation_mode = 'XYZ'; yoke.rotation_euler = M.to_euler(); keyed(yoke, f, yoke.location, yoke.rotation_euler); W = Matrix.Translation(yoke.location) @ M.to_3x3().to_4x4() @ Y0.inverted()
        look = bump_(t, 1.05, .16, .55, .18); breath = .5 + .5 * math.sin(t * 2 * math.pi / 1.25 - .6)
        n.play(f, more=dict(spine__001=(-3.0 - 1.4 * j + 60 * pull, 0, 0), spine__002=(-3.0 - 1.6 * j + 70 * pull, 1.6 * nz(t, 41, .6) + math.degrees(turn_) * .10, .9 * j + .10 * bank), spine__003=(1.2 * breath - .8 * j, 0, 0), spine__004=(1.8 * j, 1.5 * nz(t, 42, .7), 0), spine__005=(1.6 * j - 2.5 * look, 0, 0), spine__006=(3.0 + 2.8 * j - 8 * look + 1.6 * nz(t, 43, .8) + .5 * rattle, -4 * look + 4 * nz(t, 44, .6), 2.2 * nz(t, 45, .6) - 1.7 * j - .25 * bank)), breath=breath * 1.1, hands=carried(W, n.hands), gaze=(3 * look + 1.6 * nz(t, 46, 1.6), -13 * look + 1.2 * nz(t, 47, 1.5)),
               face=says('F10', n, {'eyeBlinkLeft': max(blink(t, 1.02, 1.80, 3.25), .22 * look), 'eyeBlinkRight': max(blink(t, 1.02, 1.80, 3.25), .22 * look), 'jawOpen': .05 * breath - .03, 'browInnerUp': .35 * ease((t - 2.2) / .5) - .2 * look, 'browDownLeft': .35 * look + .10 * nz(t, 48), 'browDownRight': .35 * look + .10 * nz(t, 49), 'eyeWideLeft': .35 * ease((t - 2.3) / .3) * fear, 'eyeWideRight': .35 * ease((t - 2.3) / .3) * fear, 'noseSneerLeft': .15 * abs(j), 'noseSneerRight': .15 * abs(j)}, t, 1.90))
        lag = sum(k * jolt(t, h + .05, 4.2, 4.) for h, k in hits); turnto = ease((t - 1.7) / .45) * (1 - ease((t - 3.1) / .5))
        a.play(f, more=dict(spine__001=(-1.8 * lag, 0, 0), spine__002=(-1.6 * lag - 1.5 * fall, 0, 1.6 * lag), spine__003=(0, 1.5 * nz(t, 61, .6), 0), spine__005=(1.8 * lag, 3 * turnto, 0), spine__006=(2.4 * lag + 1.5 * nz(t, 62, .7), 12 * turnto + 2 * nz(t, 63, .5), 1.6 * nz(t, 64, .5))), breath=.5 + .5 * math.sin(t * 2 * math.pi / 1.05), gaze=(7 * turnto + 1.5 * nz(t, 65, 1.4), 1.5 * nz(t, 66, 1.3)), face={'eyeBlinkLeft': blink(t, .55, 1.72, 3.1), 'eyeBlinkRight': blink(t, .55, 1.72, 3.1), 'jawOpen': .06 * nz(t, 67, 1.2) + .10 * bump_(t, 2.0, .2, .3, .4), 'browInnerUp': .3 * ease((t - 1.7) / .4)})
        beat = .30 + .70 * (.5 + .5 * math.cos((t - .15) * 2 * math.pi / .92)) ** 1.6
        for o, w in zip(red, watt): o.data.energy = w * beat * 1.15; o.data.keyframe_insert('energy', frame=f)
        for (p, r), b in zip(b0, back): keyed(b, f, p + side @ V(-3.0 * nz(t, 71, .35) + 1.2 * t, 5.5 * fall + 1.0 * j, 0), (side @ Euler((0, 0, math.radians(-bank))).to_quaternion()).to_euler('XYZ', b.rotation_euler))
        cam.at(f, t, .014, .75, 3, (.75 * j + .10 * rattle, .45 * j + .08 * rattle, 1.1 * j + .22 * bank), (.004 * j, -.012 * j, -.07 * ease(t / 4)))
    return 4., frame
def m10():
    """Rauf in the open door: a look at us, a breath, and he lets himself fall into the night."""
    S = bpy.context.scene; old = set(D.objects); still('s10'); web = [o for o in named('Strap', 'Band') if o.parent is None]; a = Actor('rauf', .001, sewn=web, flutter=.0035); cam = Shaken(S.camera); foot = a.home.translation + V(0, .05, 0); red = [o for o in named('Lamp') if o.data.color[1] < .2]; watt = [o.data.energy for o in red]
    def frame(f, t):
        nod = bump_(t, 1.75, .16, .06, .24); look = bump_(t, .45, .25, .5, .28); go = max(0., t - 2.75); lean = 9 * ease(go / .35) + 62 * min(go, 1.3) ** 2.2; br = breathe(t, 1.7) + .6 * bump_(t, 2.15, .3, .1, .4); air = .6 * nz(t, 701, 2.2)
        M = Matrix.Translation(V(0, .9 * max(0, go - .28) ** 1.6, -4.4 * max(0, go - .34) ** 2)) @ about(foot, spin(-lean, 0, 0)); world(f, a.e, M @ a.home)
        a.play(f, more=plus(quiet(t, 702), dict(spine__001=(air, 0, 0), spine__002=(2.2 * min(1, go * 2), 0, 0), spine__005=(-3 * look, 4 * look, 0), spine__006=(-9 * look - 5 * nod + 7 * min(1, go * 2.5), 14 * look + 6 * ease((t - 1.35) / .3), 0))), breath=br, hands=carried(M, a.hands, True), gaze=(8 * look + 6 * ease((t - 1.35) / .25) + 1.2 * nz(t, 705, 1.4), -10 * look), face={**both('eyeBlink', blink(t, .42, 1.30, 2.45)), 'jawOpen': .10 * bump_(t, 1.45, .1, .5, .2) - .06 * ease((t - 2.2) / .3), **both('mouthPress', .5 * ease((t - 2.2) / .3)), **both('browDown', .35 * ease((t - 2.2) / .3))})
        for o, w in zip(red, watt): o.data.energy = w * (.35 + .65 * (.5 + .5 * math.cos((t - .1) * 6.283 / .92)) ** 1.5) * 1.15; o.data.keyframe_insert('energy', frame=f)
        cam.at(f, t, .014, .6, 81, (.5 * air, .3 * air, .6 * air), (0, 0, -.10 * ease((t - 2.8) / .9)))
    return 3.9, frame
def m11():
    """The fall: Ali drops away from us, arms and legs in the wind, the clouds come up."""
    S = bpy.context.scene; still('s11'); a = Actor('ali', .016, flutter=.010); cam = Shaken(S.camera); lamps = [(o, o.location.copy()) for o in named('Lamp')]; eye = S.camera.matrix_world.to_quaternion() @ V(0, 0, -1); mid = a.home @ V(0, 0, 1.1)
    def frame(f, t):
        on = V(0, 0, -48 * t); away = eye * (-.32 + .20 * t + .10 * t * t); M = Matrix.Translation(on + away + V(.05 * nz(t, 801, .6), .05 * nz(t, 802, .7), 0)) @ about(mid, Quaternion(eye, math.radians(-9 + 7 * t + 4 * nz(t, 803, .5))).to_matrix().to_4x4() @ spin(5 * nz(t, 804, .6), 6 * nz(t, 805, .5), 0)); world(f, a.e, M @ a.home); w = lambda k, q: V(nz(t, k, q), nz(t, k + 1, q), nz(t, k + 2, q)); H = shifted(a.hands, R=tuple(w(811, 1.1) * .11 + w(814, 3.4) * .02), L=tuple(w(821, 1.0) * .11 + w(824, 3.1) * .02))
        a.play(f, more=plus(quiet(t, 831, 1.6), dict(spine__002=(3 * nz(t, 841, .9), 3 * nz(t, 842, .8), 0), spine__006=(4 * nz(t, 843, 1.1), 8 * nz(t, 844, .8), 4 * nz(t, 845, 1.)), thigh_L=(12 * nz(t, 851, .9), 0, 5 * nz(t, 852, .8)), thigh_R=(14 * nz(t, 853, .85), 0, 5 * nz(t, 854, .9)), shin_L=(14 * nz(t, 855, 1.1), 0, 0), shin_R=(16 * nz(t, 856, 1.), 0, 0))), breath=breathe(t, .95), hands=carried(M, H, True), gaze=(3 * nz(t, 861, 1.6), 3 * nz(t, 862, 1.4)), face={**both('eyeBlink', max(.12, blink(t, .8, 2.1))), 'jawOpen': .18 * nz(t, 863, 1.5), **both('eyeSquint', .3)})
        for o, p in lamps: keyed(o, f, p + on + away)
        base = cam.p.copy(); cam.p = base + on; cam.at(f, t, .05, .9, 91, (.3 * nz(t, 871, 4.), .3 * nz(t, 872, 4.), 3 * nz(t, 873, .4))); cam.p = base
    return 3.8, frame
CHUTE = ('Canopy', 'Tape', 'Line', 'VentLine', 'Link', 'Riser', 'VentShade', 'ChuteLamp')
def m12():
    """Three parachutes drift apart; the light in the blue one dies, then the one in the red."""
    S = bpy.context.scene; still('s12'); cam = Shaken(S.camera); G = []
    for who, x, y, z in (('rauf', -11.5, 34, 3.2), ('nigar', .2, 27, -1.6), ('ali', 8.2, 21, 1.9)):
        near = [o for o in named(*CHUTE) if o.parent is None and abs(sum((o.matrix_world @ Vector(b)).x for b in o.bound_box) / 8 - x if o.type != 'LIGHT' else o.location.x - x) < 5.2]; G.append((group('Swing_' + who, (x, y + .2, z + 9.4), near + [friends.CAST[who]['e']]), [o for o in near if o.type == 'LIGHT'], who))
    home = [g.matrix_basis.copy() for g, _, _ in G]
    def frame(f, t):
        u = t - 2.0
        for i, ((g, lamps, who), H) in enumerate(zip(G, home)):
            way = {'rauf': V(-.34, .5, -.20), 'nigar': V(.10, .1, -.75), 'ali': V(.36, -.2, -.42)}[who]; world(f, g, Matrix.Translation(way * u) @ H @ spin(2.2 * math.sin(t * 1.55 + i * 2.1), 3.2 * math.sin(t * 1.35 + i * 1.7), 3. * nz(t, 901 + i, .3)))
            for l in lamps: w = l.get('w') or l.data.energy; l['w'] = w; off = {'rauf': 2.1, 'nigar': 3.5, 'ali': 99}[who]; l.data.energy = w * (1 - .97 * ease((t - off) / .5)) * (1 - .6 * bump_(t, off - .45, .05, .04, .08)); l.data.keyframe_insert('energy', frame=f)
        cam.at(f, t, .05, .25, 95, move=(0, -.12 * u, 0))
    return 5., frame
def m13():
    """Under the canopy: Ali sways, looks for the others, finds only the moon."""
    S = bpy.context.scene; still('s13'); a = Actor('ali', .003, flutter=.002); free = [o for o in named(*CHUTE, 'Buckle') if o.parent is None]; g = group('Swing', (.15, .25, 9.2), free + [a.e]); H = g.matrix_basis.copy(); cam = Shaken(S.camera); chest = V(0, 0, 1.5)
    def frame(f, t):
        M = Matrix.Translation(V(.05 * nz(t, 911, .3), 0, .05 * nz(t, 912, .4))) @ about(V(.15, .25, 9.2), spin(1.3 * math.sin(t * 1.5 + .4), 1.9 * math.sin(t * 1.25), 0)); world(f, g, M @ H); left = ease((t - .8) / .55) * (1 - ease((t - 2.5) / .6)); br = breathe(t, 1.8); up = bump_(t, 3.3, .35, .8, .4)
        a.play(f, more=plus(quiet(t, 921, 1.3), dict(spine__003=(1.2 * br, 0, 0), spine__004=(2 * up, -7 * left, 0), spine__005=(3 * up, -7 * left, 0), spine__006=(5 * up - 4 * left, -22 * left, 2 * left))), breath=1.2 * br, gaze=(-16 * left + 1.4 * nz(t, 925, 1.3), 5 * up - 5 * left), face={**both('eyeBlink', blink(t, .78, 2.48, 3.9)), 'jawOpen': .08 * br + .06 * left, 'browInnerUp': .3 * up})
        p = M @ chest - chest; cam.at(f, t, .012, .35, 97, move=(p.x * .72, p.z * .72, p.y * .2))
    return 5., frame
def m14():
    """Into the tree: branches whip past the lens, and it goes dark."""
    S = bpy.context.scene; still('s14'); cam = Shaken(S.camera); web = named('Strap', 'Link', 'Knot', 'Stitch', 'Line'); g = group('Snag', (.6, 1.9, .4), web); H = g.matrix_basis.copy()
    def frame(f, t):
        u = t - .85; fall = V(-.10 * u, -.75 * u, .95 * u) * -1. ; hits = sum(k * jolt(t, h, 7., 7.) for h, k in ((.18, 1.), (.55, .8), (.95, 1.5), (1.32, 1.8))); world(f, g, Matrix.Translation(V(0, 0, .10 * u)) @ H @ spin(4 * hits, 7 * nz(t, 931, 2.) + 3 * hits, 4 * hits)); base = cam.p.copy(); cam.p = base + V(.09 * u, .80 * u, -1.08 * u); cam.at(f, t, .03, 1.2, 99, (3.2 * hits + 1.5 * nz(t, 933, 3.), 2.2 * nz(t, 934, 2.6), 9 * u + 4 * hits), (.02 * hits, .03 * hits, 0)); cam.p = base
    return 1.6, frame
def m15():
    """Grey morning: the eyes open, close, open again; the head turns to the light."""
    S = bpy.context.scene; still('s15'); a = Actor('ali', .0015); cam = Shaken(S.camera)
    def frame(f, t):
        open_ = .60 * (1 - ease((t - 1.1) / .9)) + .50 * bump_(t, 2.35, .25, .12, .5) - .16 * ease((t - 3.6) / .8); br = breathe(t, 3.3, -1.); wake = ease((t - 2.9) / 1.6); a.play(f, more=plus(quiet(t, 941, .5), dict(spine__003=(1.4 * br, 0, 0), spine__005=(1.5 * wake, 3 * wake, 0), spine__006=(3 * wake, 9 * wake, 1.5 * wake))), breath=1.4 * br, gaze=(7 * wake + 1.2 * nz(t, 945, 1.2) - 3 * bump_(t, 1.6, .3, .6, .3), -1.5 * wake), face=says('F13', a, {**both('eyeBlink', open_ + .5 * blink(t, 4.5, 6.2)), 'jawOpen': .05 * br + .05 * wake, 'browInnerUp': .25 * wake, **both('browDown', .3 * bump_(t, 1.2, .4, .8, .6))}, t, 2.6)); cam.at(f, t, .006, .18, 103, move=(0, 0, -.07 * t / 7))
    return 7., frame
def m16():
    """Far off, a light."""
    S = bpy.context.scene; still('s16'); a = Actor('ali', .006, flutter=.004); cam = Shaken(S.camera)
    def frame(f, t):
        br = breathe(t, 3.6); see = ease((t - 1.6) / 1.1); a.play(f, more=plus(quiet(t, 951, 1.2), dict(spine__001=(.6 * nz(t, 955, .3), 0, .8 * nz(t, 956, .25)), spine__006=(-7 * (1 - see), -9 * (1 - see), 0))), breath=br); flows(f, 'Sea', (.8 * t, 1.6 * t, .5 * t)); cam.at(f, t, .012, .16, 107, move=(0, .22 * ease(t / 6), -.30 * t / 6))
    return 6., frame
MOVES = {k: v for k, v in list(globals().items()) if k[0] == 'm' and k[1:3].isdigit()}
def ship(folder, k):
    """One .blend for play.py, its pictures once for all shots in folder/lib."""
    import hashlib, shutil
    lib = os.path.join(folder, 'lib'); os.makedirs(lib, exist_ok=True); out = os.path.join(folder, k + '.blend'); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    for i in D.images:
        p = bpy.path.abspath(i.filepath)
        if i.packed_file or i.source != 'FILE' or not os.path.exists(p): i.packed_file or i.source != 'FILE' or print('no file for', i.name, flush=True); continue
        q = hashlib.md5(open(p, 'rb').read()).hexdigest()[:12] + os.path.splitext(p)[1].lower(); os.path.exists(os.path.join(lib, q)) or shutil.copy(p, os.path.join(lib, q)); i.filepath = '//lib/' + q
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
def main():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]; opt = lambda k, d: a[a.index('--' + k) + 1] if '--' + k in a else d
    for k in [x for x in a if x in MOVES]:
        friends._pal.clear(); friends.CAST.clear(); person._mask.clear(); wild._lib.clear(); bpy.ops.wm.read_factory_settings(use_empty=True); S = shots.S = bpy.context.scene; S.render.fps = FPS; import time; t0 = time.time(); secs, frame = MOVES[k](); [thin.thin(o, 16) for o in D.objects if o.type == 'CURVES' and len(o.data.points) > 20 * len(o.data.curves) > 4e5]; N = round(secs * FPS); print('built', round(time.time() - t0), 's', flush=True)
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
        if opt('save', ''): ship(opt('save', ''), k); print('saved', k, flush=True); continue
        q = opt('border', ''); r.use_border = r.use_crop_to_border = bool(q); (r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y) = map(float, q.split(',')) if q else (0, 1, 0, 1); out = opt('out', '/tmp/film/mv/' + k); os.makedirs(out, exist_ok=True); L = [int(x) for x in opt('frames', '').split(',') if x] or range(int(opt('from', 0)), min(N, int(opt('to', N - 1)) + 1), int(opt('step', 1)))
        for i in L:
            p = os.path.join(out, f'{i:04d}.png')
            if os.path.exists(p) and '--again' not in a: continue
            t1 = time.time(); S.frame_set(T0 + i); r.filepath = p; bpy.ops.render.render(write_still=True); print('frame', i, round(time.time() - t1, 1), 's', flush=True)
        print('done', k, flush=True)
if __name__ == '__main__': main()
