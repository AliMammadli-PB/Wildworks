"""The shots in motion. python moves.py -- m09 --from 0 --to 95 --size 960x402 --samples 24 --out DIR
Each m.. builds its still from shots.py, wakes the people with act.py, and keys every frame. --save FILE.blend keeps the scene for a machine with plain Blender."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from act import *
import act, craft, shots, talk, thin, person, wild, friends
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
def drifting(f, t, by, boil=0.):
    """The sea of cloud goes by and changes its shape."""
    for n in D.materials['Clouds'].node_tree.nodes:
        if n.type == 'MAPPING': k = n.inputs['Location']; k.default_value = [b * t * c for b, c in zip(by, n.inputs['Scale'].default_value)]
        elif n.type == 'TEX_NOISE': n['seed'] = n.get('seed', n.inputs['W'].default_value); k = n.inputs['W']; k.default_value = n['seed'] + boil * t
        else: continue
        k.keyframe_insert('default_value', frame=f)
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
def says(line, who, face, t, at, loud=1.):
    """The expression with the mouth of a recorded line on top, begun at second `at`."""
    m, w = talk.mouth(line, t - at, who.face, loud); f = dict(face)
    for k in m: f[k] = f.get(k, 0.) * (1 - w) + m[k]
    return f
def m01():
    """The iron touches, smoke curls up, Ali lifts it, looks, and touches again."""
    S = bpy.context.scene; still('s01'); a = Actor('ali', .002); [ride(o, a.a, 'hand.R') for o in named('Grip', 'Collar', 'Shaft', 'Bit', 'Cable') if not any(m.type == 'ARMATURE' for m in o.modifiers)]; cam = Shaken(S.camera)   # the jacket has a 'Collar' too
    def frame(f, t):
        up = bump_(t, 1.7, .35, .35, .45); near = ease((t - 3.4) / .9); br = breathe(t, 3.4)
        a.play(f, more=plus(quiet(t, 1, .8), dict(spine__003=(1.2 * br, 0, 0), spine__006=(3. * up - 4. * near, 5. * up, -2. * up))), breath=br, hands=shifted(a.hands, R=(-.012 * up + .0012 * nz(t, 11, 2.2), .010 * up, .026 * up + .0010 * nz(t, 12, 2.5)), L=(.002 * nz(t, 13, .6) - .006 * up, .003 * nz(t, 14, .5), 0)), gaze=(1.2 * nz(t, 15, 1.5) + 4 * up, 1.0 * nz(t, 16, 1.3)), face={**both('eyeBlink', blink(t, 1.55, 3.15)), **both('eyeSquint', .5 * near), **both('mouthPress', .3 * near), 'jawOpen': .03 * up, **both('browDown', .25 * near)})
        flows(f, 'Smoke', (.15 * t, .1 * t, -1.1 * t)); cam.at(f, t, .008, .22, 21, move=(.02 * t / 5, 0, -.16 * t / 5))
    return 5., frame
def m02():
    """Rauf comes up from behind the engine with the spanner, sees us, grins."""
    S = bpy.context.scene; still('s02'); a = Actor('rauf', .001); [ride(o, a.a, 'hand.R') for o in named('Spanner', 'Jaw')]; cam = Shaken(S.camera)
    def frame(f, t):
        low = 1 - ease(t / 1.15); over = jolt(t, 1.05, 1.1, 2.6); d = -.27 * low + .012 * over; grin = ease((t - 1.0) / .45); nod = bump_(t, 1.72, .14, .04, .22) + .5 * bump_(t, 2.12, .12, .03, .20); hail = bump_(t, 1.38, .26, .42, .40); back_ = ease((t - 2.62) / .42); work = back_ * math.sin((t - 2.9) * 6.283 * 1.5) * ease((t - 2.9) / .25); wag = 24 * hail + 6 * math.sin((t - 1.4) * 11) * hail - 20 * back_ + 9 * work; keyed(a.e, f, a.home.translation + V(0, -.03 * low, d)); br = breathe(t, 2.6)
        P = V(*a.hands['R'][0]); M = Matrix.Translation(V(.02 * low, 0, d * .95)) @ about(P, spin(0, wag, .3 * wag)); H = carried(M, {'R': a.hands['R']}); H['L'] = a.hands['L']; H = shifted(H, R=(-.01 * hail + .05 * back_ + .008 * work, -.02 * hail - .03 * back_, .075 * hail - .070 * back_ + .010 * work))
        a.play(f, more=plus(quiet(t, 101), dict(spine__001=(-7 * low, 0, 0), spine__002=(-3 * back_, -2 * back_, 0), spine__005=(-4 * nod - 5 * back_, -4 * back_, 0), spine__006=(9 * low - 9 * nod - 13 * back_, -10 * low + 3 * grin - 17 * back_, 2 * grin - 3 * low + 4 * hail))), breath=br, hands=H, gaze=(6 * low - 5 * back_ + 1.0 * nz(t, 105, 1.3), 5 * low - 7 * back_), face={**{k: v * (grin - 1) * .50 for k, v in SMILE_(.85).items()}, **both('eyeBlink', blink(t, .75, 2.66, 3.62) - .10 * grin), **both('eyeSquint', -.35), 'browInnerUp': .5 * bump_(t, 1.0, .2, .4, .5), 'jawOpen': .05 * grin + .08 * bump_(t, 1.35, .15, .3, .3), **both('mouthUpperUp', .28 * grin), **both('mouthLowerDown', .20 * grin)}); cam.at(f, t, .010, .28, 31, move=(0, 0, -.05 * t / 4))
    return 4., frame
SMILE_ = lambda k: shots.SMILE(k)
def m03():
    """The hand comes up into the light, the key swings on its ring and settles."""
    S = bpy.context.scene; still('s03'); a = Actor('nigar', .003); p = shots.grasp(a.e, 'R')[0]; k = group('KeySwing', p, named('Ring', 'Blade', 'Mill', 'Tag', 'TagStitch')); K = k.matrix_basis.copy(); cam = Shaken(S.camera); cam.c.data.dof.keyframe_insert('focus_distance', frame=T0); far = cam.c.data.dof.focus_distance
    def frame(f, t):
        low = 1 - ease(t / .9); go = V(.03 * low, .05 * low, -.20 * low) + V(nz(t, 201, .7), nz(t, 202, .6), nz(t, 203, .8)) * .004; flick = bump_(t, 2.3, .12, .02, .2); go += V(0, 0, .008 * flick); sw = 15 * math.exp(-1.0 * t) * math.sin(t * 6.283 * 1.9 + .6) + 9 * jolt(t, 2.42, 1.9, 1.2) + 1.0 * nz(t, 204, .8); br = breathe(t, 3.)
        a.play(f, more=plus(quiet(t, 205, .7), dict(spine__006=(-3 * low, 3 * ease((t - 2.2) / .8), 0))), breath=br, hands=shifted(a.hands, R=tuple(go))); world(f, k, Matrix.Translation(go) @ K @ spin(.5 * sw, sw, 14 * math.exp(-.7 * t) * math.sin(t * 5) + 6 * nz(t, 206, .5)))
        cam.at(f, t, .006, .20, 41, move=(-.015 * t / 4, 0, -.03 * t / 4)); cam.c.data.dof.focus_distance = far - .03 * t / 4; cam.c.data.dof.keyframe_insert('focus_distance', frame=f)
    return 4., frame
def m04():
    """The finger runs along the coast and stops: here."""
    S = bpy.context.scene; still('s04'); a = Actor('ali'); cam = Shaken(S.camera)
    def frame(f, t):
        g = 1 - ease((t - .25) / 2.7); tap = bump_(t, 3.15, .10, .02, .10) + bump_(t, 3.50, .10, .02, .10); go = V(-.155 * g, .075 * g + .022 * math.sin(g * 5.5) * g, .010 * tap - .0065 + .0037 * g); br = breathe(t, 3.6)   # the tip lies on the paper
        a.play(f, more=plus(quiet(t, 301), dict(spine__003=(1.1 * br, 0, 0))), breath=br, hands=shifted(a.hands, R=tuple(go + V(nz(t, 305, 1.7), nz(t, 306, 1.6), 0) * .0012), L=(0, .003 * nz(t, 307, .4), .0062))); cam.at(f, t, .006, .20, 51, move=(-.03 * g, 0, -.05 * t / 4.6))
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
    S = bpy.context.scene; still('s07'); hs = [o for o in named('Headset') if o.parent is None]; n, r_, a = Actor('nigar', extra=hs), Actor('rauf', .001), Actor('ali'); cam = Shaken(S.camera); back = named('Backdrop'); [wide(b, 1.12, 1.5) for b in back]; b0 = [b.location.copy() for b in back]; side = S.camera.matrix_world.to_quaternion()
    def frame(f, t):
        air = .35 * nz(t, 501, 1.4); br = breathe(t, 3.4); sleep = breathe(t, 4.2, 1.); sink = ease((t - .4) / 2.3) * (1 - ease((t - 2.75) / .28)); awake = ease((t - 2.80) / .16); turn_ = ease((t - 2.6) / .8); glance = bump_(t, 1.1, .16, .5, .2)
        n.play(f, more=plus(quiet(t, 502), dict(spine__001=(-.6 * air, 0, 0), spine__006=(.8 * air - 3 * glance, -2 * glance, 0))), breath=br, hands=shifted(n.hands, R=(0, .004 * nz(t, 503, .6), .006 * nz(t, 504, .5)), L=(0, -.004 * nz(t, 503, .6), -.006 * nz(t, 504, .5))), gaze=(2 * glance + 1.4 * nz(t, 505, 1.1), -12 * glance + nz(t, 506, 1.2)), face={**both('eyeBlink', max(blink(t, 1.05, 1.80, 4.1), .2 * glance)), 'jawOpen': .02 * br})
        r_.play(f, more=plus(quiet(t, 511, .5), dict(spine__003=(1.8 * sleep, 0, 0), spine__004=(-3 * sink, 0, 0), spine__006=(.9 * air - 9 * sink, 2 * sink, 4 * sink))), breath=1.5 * sleep + .8 * bump_(t, 2.86, .1, .1, .4), gaze=(-9 * bump_(t, 3.35, .25, .4, .3), 3 * awake), face={'jawOpen': (.06 * sleep + .04 * sink) * (1 - awake) - .16 * awake, 'browInnerUp': .5 * bump_(t, 2.80, .1, .35, .5), **both('eyeBlink', -1.02 * awake + awake * blink(t, 3.12, 3.95) + .55 * ease((t - 4.35) / .6))})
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
def pencil():
    """A short pencil that lay on the panel."""
    y = craft.simple('Lacquer', (.085, .058, .032), .75); w = craft.simple('Point', (.13, .09, .055), .85); g = craft.simple('Lead', (.03, .03, .03), .5); e = craft.simple('Rubber', (.09, .035, .03), .85); L = lambda n, p, r, m: cord(n, np.array([(0, 0, z) for z in p]), r, m); out = [L('Pencil', (-.030, .065), .0037, y), L('Eraser', (-.041, -.030), .0036, e)]
    for n, z0, z1, r0, r1, m in (('Cone', .065, .084, .0037, .0010, w), ('Lead', .084, .088, .0010, .0002, g)): bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=r0, radius2=r1, depth=z1 - z0, location=(0, 0, (z0 + z1) / 2)); o = bpy.context.object; o.name = n; o.data.materials.append(m); out.append(o)
    return group('PencilTurn', V(0, 0, 0), out)
def wisps(cam, n, far, power, seed=3):
    """Torn cloud between us and the far clouds: soft sheets that face the camera, seen by it alone."""
    r = np.random.default_rng(seed); m = D.materials.new('Wisp'); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; N.clear(); c = N.new('ShaderNodeTexCoord'); oi = N.new('ShaderNodeObjectInfo'); nt = N.new('ShaderNodeTexNoise'); nt.noise_dimensions = '4D'; nt.inputs['Scale'].default_value = 1.5; nt.inputs['Detail'].default_value = 6; nt.inputs['Roughness'].default_value = .55; mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 40; L(oi.outputs['Random'], mul.inputs[0]); L(mul.outputs[0], nt.inputs['W']); L(c.outputs['Object'], nt.inputs['Vector'])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(c.outputs['Object'], ln.inputs[0]); fall = N.new('ShaderNodeMapRange'); fall.interpolation_type = 'SMOOTHSTEP'; fall.inputs['From Min'].default_value = 1.; fall.inputs['From Max'].default_value = .1; L(ln.outputs['Value'], fall.inputs['Value']); th = N.new('ShaderNodeMapRange'); th.interpolation_type = 'SMOOTHSTEP'; th.inputs['From Min'].default_value = .40; th.inputs['From Max'].default_value = .72; L(nt.outputs[0], th.inputs['Value']); f = N.new('ShaderNodeMath'); f.operation = 'MULTIPLY'; L(fall.outputs[0], f.inputs[0]); L(th.outputs[0], f.inputs[1]); e = N.new('ShaderNodeEmission'); e.inputs[0].default_value = (.60, .74, 1, 1); e.inputs[1].default_value = power; q = N.new('ShaderNodeBsdfTransparent'); x = N.new('ShaderNodeMixShader'); o = N.new('ShaderNodeOutputMaterial'); L(f.outputs[0], x.inputs[0]); L(q.outputs[0], x.inputs[1]); L(e.outputs[0], x.inputs[2]); L(x.outputs[0], o.inputs[0]); out = []
    for i in range(n):
        me = D.meshes.new('Wisp'); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m); b = D.objects.new('Wisp', me); bpy.context.scene.collection.objects.link(b); b.scale = (r.uniform(2.2, 3.6), r.uniform(1.0, 1.7), 1); b.rotation_euler = cam.matrix_world.to_euler(); b.visible_diffuse = b.visible_glossy = b.visible_shadow = b.visible_transmission = False; z = far * r.uniform(.8, 1.3); out.append((b, V((i % 2 * 2 - 1) * r.uniform(.22, .50) * z, 0, -z), 18 * (i + r.uniform(0, .6)) / n))
    return out
def m09():
    """The engine is dead and the plane falls away under them: three jolts, each from another side, the last the hardest. Nigar pulls, looks at the dials, breathes in and cries out; Ali grabs the seat before him."""
    S = bpy.context.scene; still('s09'); hs = [o for o in named('Headset') if o.parent is None]
    n, a = Actor('nigar', extra=hs), Actor('ali'); cam = Shaken(S.camera); hub = named('Hub')[0]; mid = V(*[sum(c[i] for c in [hub.matrix_world @ Vector(b) for b in hub.bound_box]) / 8 for i in range(3)]); yoke = group('YokeTurn', mid, named('Grip', 'Horn', 'Hub', 'Badge')); Y0 = yoke.matrix_world.copy(); red = [o for o in named('Lamp') if o.data.color[1] < .1]; watt = [o.data.energy for o in red]; back = named('Backdrop'); b0 = [(b.location.copy(), b.rotation_euler.copy()) for b in back]; [wide(b, 1.16, 1.9) for b in back]; person.even(n.e, .45); side = S.camera.matrix_world.to_quaternion(); eye = S.camera.location.copy(); n0, a0 = n.e.location.copy(), a.e.location.copy()
    hits = ((.30, (.9, .7, 1.2)), (1.50, (.5, -2.2, .3)), (2.70, (2.7, 1.2, 2.5)))   # when; how much nose down, roll and drop
    thrown = lambda t, late, f_, fade: [sum(k[i] * jolt(t, h + late, f_, fade) for h, k in hits) for i in range(3)]
    sheet = shots.paper(shots.chart(), (0, 0, 0), .115, .15, 0); torn = wisps(S.camera, 9, 9., .026)
    for v in sheet.data.vertices: v.co.z += .030 * math.cos(3.6 * v.co.y) + .012 * math.sin(5 * v.co.x + 2 * v.co.y)
    r0 = a.hands['R']; over = ((-.262, .335, 1.352), (.05, -.97, -.12), (0, -.15, 1), (-.60, .75, 1.0)); mixed = lambda p, q, w: tuple(V(*p).lerp(V(*q), w)); GRIP = dict(index=(48, 62, 30), middle=(50, 64, 32), ring=(52, 64, 32), pinky=(54, 62, 30), thumb=(20, 18, 14)); WIDE = dict(index=(2, 8, 5), middle=(2, 8, 5), ring=(3, 9, 6), pinky=(5, 10, 6), thumb=(0, 2, 4))
    def frame(f, t):
        P, R, U = thrown(t, 0, 5.5, 5.); p, r, u = thrown(t, .10, 2.7, 3.4); q, s_, w_ = thrown(t, .17, 2.3, 3.0); fall = ease((t - .25) / 3.9); light = ease((t - .35) / .9); bank = 4 * nz(t, 31, .55) - 15. * fall; rattle = nz(t, 32, 9.) * (.45 + .35 * (abs(P) + abs(R)))
        # the yoke: she pulls, it shudders in her hands, she corrects the bank
        pull = .034 * bump_(t, .42, .30, .35, .5) + .105 * ease((t - 2.86) / .50); less = min(pull, .055); turn_ = math.radians(17 * nz(t, 11, .85) + 6 * ease((t - 2.8) / .4) + 1.6 * nz(t, 12, 5.) + 2.6 * R); M = Matrix.Translation(V(0, pull, .30 * pull + .0016 * nz(t, 13, 6.))) @ Euler((math.radians(-3 * less / .02), turn_, 0)).to_matrix().to_4x4(); yoke.location = Y0.translation + M.translation; yoke.rotation_mode = 'XYZ'; yoke.rotation_euler = M.to_euler(); keyed(yoke, f, yoke.location, yoke.rotation_euler); W = Matrix.Translation(yoke.location) @ M.to_3x3().to_4x4() @ Y0.inverted()
        look = bump_(t, 1.02, .16, .42, .16); breath = .5 + .5 * math.sin(t * 2 * math.pi / 1.25 - .6); gasp = bump_(t, 1.78, .20, .05, .10); cry = ease((t - 1.84) / .14); word = bump_(t, 2.02, .10, .10, .25) + bump_(t, 2.50, .10, .12, .22) + 1.2 * bump_(t, 3.24, .10, .30, .25); stare = cry * (1 - .8 * bump_(t, 2.90, .14, .10, .14)) * (1 - .35 * ease((t - 2.15) / .3) * (1 - ease((t - 3.08) / .12))); wide_ = .30 * ease((t - .3) / .2) * (1 - look) + .60 * stare; lids = max(blink(t, 1.00, 1.62, 2.98), .22 * look) - (.16 * ease((t - .3) / .2) * (1 - look) + .22 * stare) * (1 - blink(t, 1.00, 1.62, 2.98))
        lift = .020 * light + .010 * u + .012 * gasp; up = 13 * light + 7 * u + 8 * gasp + 4 * cry
        n.held_on(f, n0 + V(.010 * r, -.010 * p, lift), more=dict(shoulder_L=(up + 3 * r, 0, 0), shoulder_R=(up - 3 * r, 0, 0), spine__001=(-2.4 * p + 60 * less, 0, 2.0 * r), spine__002=(-2.6 * p + 70 * less, 1.6 * nz(t, 41, .6) + math.degrees(turn_) * .10, 2.6 * r + .10 * bank), spine__003=(1.2 * breath - 1.4 * p - 2.5 * gasp, 0, 1.0 * r), spine__004=(2.6 * q + 2 * word, 1.5 * nz(t, 42, .7), -1.2 * s_), spine__005=(2.6 * q - 2.5 * look + 2.0 * word, 0, -1.6 * s_), spine__006=(2.5 + 4.0 * q - 8 * look - 3.5 * gasp - 2.0 * word + 1.6 * nz(t, 43, .8) + .5 * rattle, -4 * look + 4 * nz(t, 44, .6), 2.2 * nz(t, 45, .6) - 3.6 * s_ - .22 * bank)), breath=breath * (1 - cry) + 1.3 * gasp, hands=carried(W, n.hands), gaze=(3 * look + 1.6 * nz(t, 46, 1.6), -13 * look + 1.2 * nz(t, 47, 1.5)),
               face=says('F10', n, {'eyeBlinkLeft': lids, 'eyeBlinkRight': lids, 'jawOpen': .05 * breath - .03 + .20 * gasp + .10 * cry, 'browInnerUp': .45 * cry + .2 * gasp - .2 * look, 'browDownLeft': .35 * look + .10 * nz(t, 48), 'browDownRight': .35 * look + .10 * nz(t, 49), 'browOuterUpLeft': .25 * cry, 'browOuterUpRight': .25 * cry, 'eyeWideLeft': wide_, 'eyeWideRight': wide_, 'noseSneerLeft': .15 * abs(P) + .20 * cry, 'noseSneerRight': .15 * abs(P) + .20 * cry, 'cheekSquintLeft': .15 * cry, 'cheekSquintRight': .15 * cry}, t, 1.90, 1.75))
        n.float_hair(f, .075 * light + .035 * w_)
        # Ali: thrown aside by the second jolt, the hand flies to the top of the seat before him and stays there; the third makes the eyes start open, they flee to the window and come back to Nigar when she cries
        lp, lr, lu = thrown(t, .13, 2.4, 3.2); reach_ = ease((t - 1.60) / .24); shut = ease((t - 1.84) / .10); turnto = ease((t - 1.95) / .40); rise = ease((t - 1.56) / .16); fright = ease((t - 2.74) / .10); away_ = bump_(t, 2.74, .10, .40, .18); toher = ease((t - 3.30) / .20); hold = [mixed(x, y, reach_) for x, y in zip(r0, over)]; y_ = ease((t - 1.68) / .18); hold[0] = (r0[0][0] + (over[0][0] - r0[0][0]) * rise, r0[0][1] + (over[0][1] - r0[0][1]) * y_ + .05 * rise * (1 - y_), r0[0][2] + (over[0][2] - r0[0][2]) * rise + .055 * rise * (1 - y_))   # up behind the headrest first, then over it
        a.held_on(f, a0 + V(.018 * lr, -.075 * reach_ - .014 * lp, .018 * light + .010 * lu), 'R', more=dict(shoulder_L=(12 * light + 6 * lu, 0, 0), shoulder_R=(12 * light + 6 * lu + 6 * reach_, 0, 0), spine__001=(-2.6 * lp + 5 * reach_, 0, 2.4 * lr), spine__002=(-2.6 * lp + 5 * reach_, 0, 3.4 * lr), spine__003=(0, 1.5 * nz(t, 61, .6), 1.5 * lr), spine__005=(3.0 * lp - 4 * reach_, 5 * turnto, -2.0 * lr), spine__006=(4.4 * lp - 5 * reach_ - 3 * away_ + 1.5 * nz(t, 62, .7), 15 * turnto - 9 * away_ + 7 * toher + 2 * nz(t, 63, .5), -4.0 * lr + 1.6 * nz(t, 64, .5) - .15 * bank)), breath=.5 + .5 * math.sin(t * 2 * math.pi / 1.05), hands={**a.hands, 'R': tuple(hold)}, gaze=(11 * turnto - 24 * away_ + 7 * toher + 1.5 * nz(t, 65, 1.4), -3 * away_ + 1.5 * nz(t, 66, 1.3)), face={**both('eyeBlink', blink(t, .55, 1.90, 3.30) - .22 * fright * (1 - blink(t, 3.30))), **both('eyeWide', .5 * reach_ + .6 * fright), 'jawOpen': .06 * nz(t, 67, 1.2) + .16 * bump_(t, 1.70, .1, .3, .4) + .26 * bump_(t, 2.74, .08, .30, .5) + .10 * toher, 'browInnerUp': .3 * reach_ + .75 * fright, **both('browOuterUp', .35 * away_), **both('mouthStretch', .35 * bump_(t, 2.74, .08, .35, .4)), **both('browDown', .3 * toher)})
        for k, v in friends.PINCH.items():
            for j, d in enumerate(v): d = d + (WIDE[k][j] - d) * min(1, reach_ * 1.6); d = d + (GRIP[k][j] - d) * shut; a.put(f, ('thumb' if k == 'thumb' else 'f_' + k) + f'.0{j + 1}.R', eul=(math.radians(d if k == 'thumb' else -d), 0, 0))
        # what lay loose hangs in the air
        k = max(0., t - 1.54); keyed(sheet, f, V(.525 + .012 * math.sin(3 * k), .01 - .05 * k, 1.02 + .17 * (1 - math.exp(-k * 3)) + .10 * k + .3 * max(0, t - 2.74)), (1.25 + .8 * math.sin(1.9 * k), .4 * math.sin(2.6 * k + 1), .5 + .7 * k))
        beat = .62 + .38 * (.5 + .5 * math.cos((t - .15) * 2 * math.pi / .92)) ** 1.6
        for o, w in zip(red, watt): o.data.energy = w * beat * 1.2; o.data.keyframe_insert('energy', frame=f)
        run = max(0., t - .25); roll = (side @ Euler((0, 0, math.radians(-bank))).to_quaternion())
        for (p_, r_), b in zip(b0, back): keyed(b, f, p_ + side @ V(-3.0 * nz(t, 71, .35) + 1.0 * t, 1.25 * run ** 1.5 + 1.1 * U, 0), roll.to_euler('XYZ', b.rotation_euler))
        for b, c_, y0 in torn: y = (y0 + 3.0 * t + 2.4 * run ** 1.6) % 18 - 9; keyed(b, f, eye + side @ (V(c_.x, y, c_.z)))
        cam.at(f, t, .014, .75, 3, (1.2 * P + .12 * rattle, .9 * R + .10 * rattle, 2.0 * R + .20 * bank), (.010 * R, -.024 * U, -.07 * ease(t / 4)))
    return 4., frame
def m10():
    """Rauf in the open door: a look at us, a breath, and he lets himself fall into the night."""
    S = bpy.context.scene; old = set(D.objects); still('s10'); web = [o for o in named('Strap', 'Band') if o.parent is None]; a = Actor('rauf', .001, sewn=web, flutter=.0035, free=True); cam = Shaken(S.camera); foot = a.home.translation + V(0, .05, 0); red = [o for o in named('Lamp') if o.data.color[1] < .2]; watt = [o.data.energy for o in red]; cool = [(o, o.data.energy) for o in named('Lamp') if o.data.energy > 100]; head = V(.02, .36, 1.62); rest = math.atan2(-(head - S.camera.location).z, (head - S.camera.location).y); gone = lambda k: V(-.25 * max(0, k - .4), 4.6 * max(0, k - .30) ** 1.9, -4.9 * max(0, k - .34) ** 2)
    def frame(f, t):
        nod = bump_(t, 1.75, .16, .06, .24); look = bump_(t, .45, .25, .5, .28); go = max(0., t - 2.62); lean = 9 * ease(go / .35) + 84 * min(go, 1.05) ** 1.7; loose = ease((go - .42) / .45); H = shifted(a.hands, R=(-.30 * loose, -.04 * loose, .46 * loose + .04 * loose * nz(t, 711, 2.6)), L=(.33 * loose, -.02 * loose, .38 * loose + .04 * loose * nz(t, 712, 2.4))); br = breathe(t, 1.7) + .6 * bump_(t, 2.15, .3, .1, .4); air = .6 * nz(t, 701, 2.2)
        M = Matrix.Translation(gone(go)) @ about(foot, spin(-lean, 20 * min(go, 1.2) ** 1.5, 0)); world(f, a.e, M @ a.home); p = M @ head - cam.p; tilt = .90 * math.degrees(math.atan2(-p.z, p.y) - rest)   # we lean out after him
        a.play(f, more=plus(quiet(t, 702), dict(thigh_L=(-34 * loose, 0, 8 * loose), thigh_R=(-14 * loose, 0, -8 * loose), shin_L=(30 * loose, 0, 0), shin_R=(16 * loose, 0, 0), spine__001=(air, 0, 0), spine__002=(2.2 * min(1, go * 2), 0, 0), spine__005=(-3 * look, 4 * look, 0), spine__006=(-9 * look - 5 * nod + 7 * min(1, go * 2.5), 14 * look + 6 * ease((t - 1.35) / .3), 0))), breath=br, hands=carried(M, H, True), gaze=(8 * look + 6 * ease((t - 1.35) / .25) + 1.2 * nz(t, 705, 1.4), -10 * look), face={**both('eyeBlink', blink(t, .42, 1.30, 2.45)), 'jawOpen': .10 * bump_(t, 1.45, .1, .5, .2) - .06 * ease((t - 2.2) / .3), **both('mouthPress', .5 * ease((t - 2.2) / .3)), **both('browDown', .35 * ease((t - 2.2) / .3))})
        for o, w in cool: o.data.energy = w * (1 - .86 * ease((go - .25) / .35)); o.data.keyframe_insert('energy', frame=f)   # outside there is only the moon
        for o, w in zip(red, watt): o.data.energy = w * (.35 + .65 * (.5 + .5 * math.cos((t - .1) * 6.283 / .92)) ** 1.5) * 1.15; o.data.keyframe_insert('energy', frame=f)
        cam.at(f, t, .014, .6, 81, (.5 * air - tilt, .3 * air, .6 * air + 6 * ease((t - 2.95) / .9)), (0, .10 * ease((t - 2.8) / .8), -.34 * ease((t - 2.75) / 1.)))
    return 3.9, frame
def m11():
    """The fall: Ali drops away from us, arms and legs in the wind, the clouds come up."""
    S = bpy.context.scene; still('s11'); a = Actor('ali', .016, flutter=.010, free=True); cam = Shaken(S.camera); lamps = [(o, o.location.copy()) for o in named('Lamp')]; eye = S.camera.matrix_world.to_quaternion() @ V(0, 0, -1); mid = a.home @ V(0, 0, 1.1)
    def frame(f, t):
        on = V(0, 0, -62 * t); away = eye * (-.30 + .14 * t + .045 * t * t); M = Matrix.Translation(on + away + V(.05 * nz(t, 801, .6), .05 * nz(t, 802, .7), 0)) @ about(mid, Quaternion(eye, math.radians(-9 + 1 * t + 5 * nz(t, 803, .5))).to_matrix().to_4x4() @ spin(5 * nz(t, 804, .6), 6 * nz(t, 805, .5), 0)); world(f, a.e, M @ a.home); w = lambda k, q: V(nz(t, k, q), nz(t, k + 1, q), nz(t, k + 2, q)); late = ease((t - .5) / 1.8); H = shifted(a.hands, R=tuple(w(811, 1.1) * .13 + w(814, 3.4) * .02 + V(.10, .02, .24) * late), L=tuple(w(821, 1.0) * .13 + w(824, 3.1) * .02 + V(-.04, .06, .16) * ease((t - 1.2) / 1.6)))
        a.play(f, more=plus(quiet(t, 831, 1.6), dict(spine__002=(3 * nz(t, 841, .9), 3 * nz(t, 842, .8), 0), spine__006=(4 * nz(t, 843, 1.1), 8 * nz(t, 844, .8), 4 * nz(t, 845, 1.)), thigh_L=(12 * nz(t, 851, .9), 0, 5 * nz(t, 852, .8)), thigh_R=(14 * nz(t, 853, .85) - 34 * late, 0, 5 * nz(t, 854, .9)), shin_L=(14 * nz(t, 855, 1.1) - 26 * late, 0, 0), shin_R=(16 * nz(t, 856, 1.) + 30 * late, 0, 0))), breath=breathe(t, .95), hands=carried(M, H, True), gaze=(3 * nz(t, 861, 1.6), 3 * nz(t, 862, 1.4)), face={**both('eyeBlink', max(.12, blink(t, .8, 2.1))), 'jawOpen': .18 * nz(t, 863, 1.5), **both('eyeSquint', .3)})
        for o, p in lamps: keyed(o, f, p + on + away)
        base = cam.p.copy(); cam.p = base + on; cam.at(f, t, .05, .9, 91, (.3 * nz(t, 871, 4.), .3 * nz(t, 872, 4.), 3 * nz(t, 873, .4) - 11 * t)); cam.p = base   # the clouds turn and come up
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
        cam.at(f, t, .05, .25, 95, move=(0, -.12 * u, 0)); drifting(f, t, (26., 10., -5.), .06)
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
    S = bpy.context.scene; still('s14'); a = Actor('ali', .003, flutter=.008); cam = Shaken(S.camera); web = named('Strap', 'Link', 'Knot', 'Stitch', 'Line'); g = group('Snag', (.6, 1.9, .4), web); H = g.matrix_basis.copy()
    def frame(f, t):
        u = t - .85; fall = V(-.10 * u, -.75 * u, .95 * u) * -1. ; hits = sum(k * jolt(t, h, 7., 7.) for h, k in ((.18, 1.), (.55, .8), (.95, 1.5), (1.32, 1.8))); world(f, g, Matrix.Translation(V(0, 0, .10 * u)) @ H @ spin(4 * hits, 7 * nz(t, 931, 2.) + 3 * hits, 4 * hits)); base = cam.p.copy(); cam.p = base + V(.09 * u, .80 * u, -1.08 * u); path = V(.09 * u, .80 * u, -1.08 * u); up = ease((t - .10) / .30); fend = ease((t - .90) / .25); M = Matrix.Translation(path + V(.02 * nz(t, 936, 2.4), .02 * hits, .030 * hits)); world(f, a.e, M @ a.home); G = shifted(a.hands, R=(.10 * (1 - up) - .05 * fend + .03 * hits + .02 * nz(t, 937, 3.), -.10 * (1 - up) - .06 * fend, -.42 * (1 - up) + .03 * nz(t, 938, 3.) + .05 * hits), L=(-.08 * (1 - fend) + .02 * nz(t, 939, 3.), -.08 * (1 - fend), -.30 * (1 - fend) + .06 * fend)); blow = ease((t - 1.29) / .15); grab = max(.70 * bump_(t, .50, .09, .10, .20), .95 * bump_(t, .90, .09, .16, .22), .55 * blow); grabL = max(.80 * bump_(t, 1.02, .10, .14, .20), .5 * blow); twist = 34 * bump_(t, .62, .20, .10, .26) - 26 * ease((t - 1.0) / .22) - 30 * blow; G = shifted(G, R=(.24 * blow, -.03 * blow, .15 * blow), L=(-.20 * blow, -.02 * blow, .12 * blow))
        for k, d, tip in (('R', twist, -16 * grab + 22 * blow), ('L', -.7 * twist, -12 * grabL - 20 * blow)): p_, way, back, elbow = G[k]; w_ = Vector(way).normalized(); q = Quaternion(w_, math.radians(d)); b_ = q @ Vector(back); q2 = Quaternion(w_.cross(b_).normalized(), math.radians(tip)); G[k] = (p_, tuple(q2 @ w_), tuple(q2 @ b_), elbow)   # the wrist turns once and gives way
        a.play(f, more=quiet(t, 940), hands=carried(M, G, True))
        for k, c_, late in (('R', grab, (0, .10, .22, .30)), ('L', grabL, (.30, .15, .05, 0))):   # the fingers snatch at the twigs, not all at once
            for (n_, open_, shut_), l_ in zip((('index', (14, 20, 12), (40, 48, 26)), ('middle', (18, 22, 12), (58, 66, 36)), ('ring', (22, 26, 14), (62, 68, 36)), ('pinky', (20, 28, 14), (60, 66, 36))), late):
                for j, (x0, x1) in enumerate(zip(open_, shut_)): a.put(f, f'f_{n_}.0{j + 1}.{k}', eul=(-math.radians(x0 + (x1 - x0) * c_ * (1 - l_) + 4 * nz(t, 950 + 5 * j + len(n_), 3.)), 0, 0))
            for j, (x0, x1) in enumerate(zip((0, 8, 8), (-6, 12, 10))): a.put(f, f'thumb.0{j + 1}.{k}', eul=(math.radians(x0 + (x1 - x0) * c_), 0, 0))
        cam.at(f, t, .03, 1.2, 99, (3.2 * hits + 1.5 * nz(t, 933, 3.), 2.2 * nz(t, 934, 2.6), 9 * u + 4 * hits), (.02 * hits, .03 * hits, 0)); cam.p = base
    return 1.6, frame
def m15():
    """Grey morning: the eyes open, close, open again; the head turns to the light."""
    S = bpy.context.scene; still('s15'); a = Actor('ali', .0015); cam = Shaken(S.camera)
    def frame(f, t):
        # lids: 1 shut, 0 open; they flutter, fall again, then he is awake
        lid = 1 - .50 * ease((t - .95) / .55) + .45 * ease((t - 1.62) / .25) - 1.12 * ease((t - 2.02) / .30) + .14 * ease((t - 4.0) / .6) - .10 * ease((t - 5.4) / .4); br = breathe(t, 3.3, -1.); gasp = bump_(t, 2.36, .26, .08, .20); call = ease((t - 2.45) / .15) * (1 - .55 * ease((t - 4.4) / .6)) + .5 * bump_(t, 5.85, .15, .5, .3); rise = ease((t - 2.05) / .75) * (1 - .30 * ease((t - 4.5) / .5) + .30 * ease((t - 5.35) / .5)); left = ease((t - 3.05) / .55) * (1 - 1.5 * ease((t - 4.35) / .6)); shake = rise * nz(t, 948, 3.2)
        a.play(f, more=plus(quiet(t, 941, .5), dict(spine__003=(1.4 * br - 4 * rise, 0, 0), spine__004=(-10 * rise + .5 * shake, 2 * left, 0), spine__005=(-11 * rise + .6 * shake, 5 * left, 0), spine__006=(-9 * rise + 1.0 * shake + 4 * gasp, 4 * rise + 14 * left, 3 * rise), shoulder_L=(4 * rise, 0, 0), shoulder_R=(4 * rise, 0, 0))), breath=1.4 * br + .9 * gasp, gaze=(6 * left + 1.4 * nz(t, 945, 1.4) - 3 * bump_(t, 1.6, .3, .3, .3), -4 * rise), face=says('F13', a, {**both('eyeBlink', lid - .44 + (1 - max(0, lid)) * blink(t, 3.60, 5.12, 6.80)), **both('eyeWide', .35 * call), 'jawOpen': .05 * br + .22 * gasp + .06 * call, 'browInnerUp': .60 * call + .25 * gasp, **both('browOuterUp', .25 * call), **both('browDown', .35 * bump_(t, 1.3, .4, .5, .4))}, t, 2.6, 1.8)); cam.at(f, t, .006, .18, 103, move=(0, .03 * rise, -.07 * t / 7))
    return 7., frame
def m16():
    """Far off, a light."""
    S = bpy.context.scene; still('s16'); a = Actor('ali', .006, flutter=.004); cam = Shaken(S.camera)
    D.objects['Shirt'].hide_render = D.objects['Shirt'].hide_viewport = True  # seen only from behind: its back came through the jacket under the collar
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
        r = S.render; r.engine = 'CYCLES'; w, h = map(int, opt('size', '960x402').split('x')); r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; c = S.cycles; c.samples = int(opt('samples', 24)); c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoising_prefilter = 'ACCURATE'; c.max_bounces = 8; c.transparent_max_bounces = 24; c.sample_clamp_indirect = min(4, c.sample_clamp_indirect); S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; r.image_settings.file_format = 'PNG'; r.use_motion_blur = '--sharp' not in a and '--draft' not in a; r.motion_blur_shutter = .5; r.use_persistent_data = True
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
