"""The new film, one function for each shot. python shots.py -- s01 --out DIR --size 1600x670 --samples 64
Every shot sets its own place, light, people and camera. Backgrounds are photographed places (Poly Haven, CC0), things near the lens are scanned models."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from friends import *
import friends, person, chute
from craft import *
from craft import lens_
from aircraft import plane
from wild import *
import wild
HD = os.environ.get('WWHDRI', '/tmp/w/hd'); PH = os.environ.get('WWPROPS', '/tmp/w/ph/m'); S = None
def V(*v): return Vector(v)
def sky(name, u, yaw, power=1., tint=(1, 1, 1), v=0., back=1., sat=1.):
    """The photographed place: the column `u` (0..1) of the picture stands in the direction `yaw` (degrees, 90 = +y). `back`: how bright it is where one sees it."""
    w = D.worlds.new('W'); S.world = w; w.use_nodes = True; t = w.node_tree; N, L = t.nodes, t.links.new; N.clear(); q = next(os.path.join(HD, name + e) for e in ('.hdr', '.exr') if os.path.exists(os.path.join(HD, name + e))); c = N.new('ShaderNodeTexCoord'); m = N.new('ShaderNodeMapping'); m.vector_type = 'POINT'; m.inputs['Rotation'].default_value = (0, 0, (0.5 - u) * 2 * math.pi - math.radians(yaw)); tilt = N.new('ShaderNodeVectorMath'); tilt.inputs[1].default_value = (0, 0, v); e = N.new('ShaderNodeTexEnvironment'); e.image = D.images.load(q); h = N.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = sat; x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; x.inputs[7].default_value = (*tint, 1); b = N.new('ShaderNodeBackground'); lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMix'); mx.inputs[2].default_value = power; mx.inputs[3].default_value = power * back; o = N.new('ShaderNodeOutputWorld')
    L(c.outputs['Generated'], tilt.inputs[0]); L(tilt.outputs[0], m.inputs[0]); L(m.outputs[0], e.inputs[0]); L(e.outputs[0], h.inputs['Color']); L(h.outputs[0], x.inputs[6]); L(x.outputs[2], b.inputs[0]); L(lp.outputs['Is Camera Ray'], mx.inputs[0]); L(mx.outputs[0], b.inputs[1]); L(b.outputs[0], o.inputs[0])
    if name.startswith('qwantani'): night(t, x.outputs[2], power * back, lp.outputs['Is Camera Ray'], b, o)
def night(t, photo, power, seen, base, out):
    """The night sky as the camera sees it: the photographed one without its brown, deep blue, a little lighter over the horizon, faint stars."""
    N, L = t.nodes, t.links.new; bw = N.new('ShaderNodeRGBToBW'); L(photo, bw.inputs[0]); c = N.new('ShaderNodeTexCoord'); s = N.new('ShaderNodeSeparateXYZ'); L(c.outputs['Generated'], s.inputs[0])
    def M(op, a, b=0.):
        k = N.new('ShaderNodeMath'); k.operation = op
        for i, q in enumerate((a, b)): k.inputs[i].default_value = q if isinstance(q, (int, float)) else 0.; isinstance(q, (int, float)) or L(q, k.inputs[i])
        return k.outputs[0]
    def paint_(f, rgb): k = N.new('ShaderNodeVectorMath'); k.operation = 'SCALE'; k.inputs[0].default_value = rgb; L(f, k.inputs[3]); return k.outputs[0]
    def plus_(a, b): k = N.new('ShaderNodeVectorMath'); k.operation = 'ADD'; L(a, k.inputs[0]); L(b, k.inputs[1]); return k.outputs[0]
    up = M('MAXIMUM', s.outputs[2], 0.); low = M('EXPONENT', M('MULTIPLY', up, -7.)); v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 105; L(c.outputs['Generated'], v.inputs['Vector']); one = N.new('ShaderNodeSeparateColor'); L(v.outputs['Color'], one.inputs[0]); dot = M('MAXIMUM', M('SUBTRACT', 1., M('MULTIPLY', v.outputs['Distance'], 11.)), 0.); dot = M('MULTIPLY', M('MULTIPLY', dot, dot), M('POWER', one.outputs[0], 9.)); dot = M('MULTIPLY', dot, M('MINIMUM', M('MULTIPLY', up, 6.), 1.))
    sky_ = plus_(plus_(paint_(M('MULTIPLY', bw.outputs[0], power), (.50, .78, 1.25)), paint_(low, (.0060, .0115, .0230))), plus_(paint_(M('SUBTRACT', 1., low), (.0010, .0030, .0085)), paint_(dot, (.34, .40, .50)))); g = N.new('ShaderNodeBackground'); L(sky_, g.inputs[0]); k = N.new('ShaderNodeMixShader'); L(seen, k.inputs[0]); L(base.outputs[0], k.inputs[1]); L(g.outputs[0], k.inputs[2]); L(k.outputs[0], out.inputs[0])
def lamp(at, to, watt, size, rgb=(1, 1, 1), kind='AREA', spread=None):
    l = D.lights.new('Lamp', kind); l.energy = watt; l.color = rgb
    if kind == 'AREA': l.size = size; l.spread = math.radians(spread or 180)
    elif kind == 'SPOT': l.shadow_soft_size = size; l.spot_size = math.radians(spread or 60); l.spot_blend = .6
    else: l.shadow_soft_size = size
    o = D.objects.new('Lamp', l); S.collection.objects.link(o); o.location = at; o.rotation_euler = (V(*to) - V(*at)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o
def camera(at, to, lens, stop, focus=None, roll=0):
    c = D.objects.new('Cam', D.cameras.new('Cam')); S.collection.objects.link(c); S.camera = c; c.location = at; q = (V(*to) - V(*at)).to_track_quat('-Z', 'Y'); c.rotation_euler = (q.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, 'Z')).to_euler(); c.data.lens = lens; c.data.sensor_width = 36; c.data.dof.use_dof = True; c.data.dof.aperture_fstop = stop; c.data.dof.aperture_ratio = 1.33; c.data.dof.aperture_blades = 0; c.data.clip_start = .02; c.data.clip_end = 20000
    f = V(*(focus or to)); c.data.dof.focus_distance = (f - V(*at)).dot(q @ V(0, 0, -1)); return c
def prop(name, at, turn_z=0, scale=1., rx=0, ry=0):
    """A scanned thing, standing with its foot at `at`."""
    f = next(x for x in os.listdir(os.path.join(PH, name)) if x.endswith('.gltf')); old = set(D.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(PH, name, f)); new = [o for o in D.objects if o not in old]; e = D.objects.new(name, None); S.collection.objects.link(e); bpy.context.view_layer.update(); z = min((o.matrix_world @ Vector(c)).z for o in new if o.type == 'MESH' for c in o.bound_box)
    for o in new:
        if o.parent is None: o.parent = e; o.location.z -= z
    e.location = at; e.scale = [scale] * 3; e.rotation_euler = [math.radians(x) for x in (rx, ry, turn_z)]; return e
def plain(name, rgb, rough=.5, metal_=0., glow=None, coat=0.):
    m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal_; b.inputs['Coat Weight'].default_value = coat
    if glow: b.inputs['Emission Color'].default_value = (*glow[:3], 1); b.inputs['Emission Strength'].default_value = glow[3]
    return m
def rod(a, b, r0, r1, look, name='Rod', n=24):
    a, b = V(*a), V(*b); d = b - a; bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r0, radius2=r1, depth=d.length, location=(a + b) / 2, rotation=d.to_track_quat('Z', 'Y').to_euler()); o = bpy.context.object; o.name = name; o.data.materials.append(look); o.data.shade_smooth(); m = o.modifiers.new('b', 'BEVEL'); m.width = min(r0, max(r1, .0005)) * .25; m.segments = 2; return o
def smoke(at, height, width, dense, rgb=(.8, .85, .9), wave=.3):
    """A thin thread of smoke or steam: a volume that thins out as it rises."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(at[0], at[1], at[2] + height / 2)); o = bpy.context.object; o.scale = (width, width, height); o.name = 'Smoke'; m = D.materials.new('Smoke'); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; N.clear(); c = N.new('ShaderNodeTexCoord'); s = N.new('ShaderNodeSeparateXYZ'); L(c.outputs['Object'], s.inputs[0]); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2, 1.2, 2.6); L(c.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], n.inputs[0]); n.inputs['Detail'].default_value = 3
    def M(op, a, b=None):
        k = N.new('ShaderNodeMath'); k.operation = op
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): k.inputs[i].default_value = x
            else: L(x, k.inputs[i])
        return k.outputs[0]
    h = M('ADD', s.outputs[2], .5); sp = N.new('ShaderNodeSeparateColor'); L(n.outputs['Color'], sp.inputs[0]); dx = M('ADD', s.outputs[0], M('MULTIPLY', M('SUBTRACT', sp.outputs[0], .5), M('MULTIPLY', h, wave * 4))); dy = M('ADD', s.outputs[1], M('MULTIPLY', M('SUBTRACT', sp.outputs[1], .5), M('MULTIPLY', h, wave * 4))); r = M('SQRT', M('ADD', M('MULTIPLY', dx, dx), M('MULTIPLY', dy, dy))); w = M('ADD', M('MULTIPLY', h, .16), .03); body_ = M('MAXIMUM', M('SUBTRACT', 1., M('DIVIDE', r, w)), 0.); fade = M('MULTIPLY', M('SUBTRACT', 1., h), M('MINIMUM', M('MULTIPLY', h, 12.), 1.)); de = M('MULTIPLY', M('MULTIPLY', body_, fade), dense); v = N.new('ShaderNodeVolumeScatter'); v.inputs['Color'].default_value = (*rgb, 1); v.inputs['Anisotropy'].default_value = .4; L(de, v.inputs['Density']); q = N.new('ShaderNodeOutputMaterial'); L(v.outputs[0], q.inputs['Volume']); o.data.materials.append(m); return o
SMILE = lambda k: {'mouthSmileLeft': k * 2.2, 'mouthSmileRight': k * 2.0, 'cheekSquintLeft': k * .9, 'cheekSquintRight': k * .9, 'mouthDimpleLeft': k, 'mouthDimpleRight': k}
def table(z, look, x=(-.9, .9), y=(-.45, .4)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, z - .02)); o = bpy.context.object; o.scale = (x[1] - x[0], y[1] - y[0], .04); bpy.ops.object.transform_apply(scale=True); m = o.modifiers.new('b', 'BEVEL'); m.width = .004; m.segments = 3; o.data.materials.append(look); return o
def wood(name, folder, scale=1., dark=1.):
    m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; b = N['Principled BSDF']; c = N.new('ShaderNodeTexCoord'); p = N.new('ShaderNodeMapping'); p.inputs['Scale'].default_value = [1 / scale] * 3; L(c.outputs['Object'], p.inputs[0])
    for k, (inp, raw) in {'col': ('Base Color', 0), 'rough': ('Roughness', 1), 'disp': ('Normal', 1)}.items():
        q = next((os.path.join(FABRIC, folder, k + e) for e in ('.jpg', '.png') if os.path.exists(os.path.join(FABRIC, folder, k + e))), None)
        if not q: continue
        n = N.new('ShaderNodeTexImage'); n.image = D.images.load(q, check_existing=True); n.image.colorspace_settings.name = 'Non-Color' if raw else 'sRGB'; n.projection = 'BOX'; n.projection_blend = .1; L(p.outputs[0], n.inputs[0])
        if k == 'disp': u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .6; u.inputs['Distance'].default_value = .004; L(n.outputs[0], u.inputs['Height']); L(u.outputs[0], b.inputs['Normal'])
        elif k == 'col': g = N.new('ShaderNodeVectorMath'); g.operation = 'SCALE'; g.inputs[3].default_value = dark; L(n.outputs[0], g.inputs[0]); L(g.outputs[0], b.inputs[inp])
        else: L(n.outputs[0], b.inputs[inp])
    return m
# ---- the shots ----
LEAN = lambda k, head=0, look=0, tilt=0: dict(spine__001=(-k * .3, 0, 0), spine__002=(-k * .4, 0, 0), spine__003=(-k * .3, 0, 0), spine__004=(-head * .3, look * .2, 0), spine__005=(-head * .2, look * .2, 0), spine__006=(-head * .5, look * .6, tilt))   # bends forward, nods down, looks aside
def grasp(e, side):
    """Where a posed hand holds: the point between thumb and forefinger, the web of the hand, and the middle of the forefinger."""
    a = D.objects[e['bones']]; bpy.context.view_layer.update(); W = e.matrix_world; P = lambda n, t=False: W @ (a.pose.bones[f'{n}.{side}'].tail if t else a.pose.bones[f'{n}.{side}'].head); tip = (P('f_index.03', True) + P('thumb.03', True)) / 2; web = (P('f_index.01') * 1.2 + P('thumb.02') * .8) / 2; return tip, web, (P('f_index.02') + P('f_index.03')) / 2, (P('f_index.03') - P('f_index.02')).normalized()
def solder(e):
    """The iron lies in the hand like a pen."""
    tip, web, _, _ = grasp(e, 'R'); d = (tip - web).normalized(); grip = simple('Grip', (.30, .045, .02), .45); black = simple('Black', (.02, .02, .02), .5); steel = metal('Steel', (.55, .53, .50), .3); hot = simple('Hot', (.5, .4, .3), .3, 1, 0, (1, .30, .08, 1.2)); p = lambda k: tip + d * k; rod(p(-.115), p(.012), .0085, .0075, grip, 'Grip'); rod(p(.012), p(.022), .0105, .0085, black, 'Collar'); rod(p(.022), p(.070), .0040, .0036, steel, 'Shaft'); rod(p(.070), p(.088), .0028, .0008, hot, 'Bit'); q = p(-.115); cord('Cable', np.array([q + V(-.02 * t - .25 * t * t, .10 * t, -.02 * t + .10 * math.sin(t * 2.6) * (1 - t) - (q.z - .765) * t * t) for t in np.linspace(0, 1, 24)]), .0028, black); return p(.088)
def key(e, side='R'):
    """The key of the plane: flat, cut on one edge, milled along the blade, on a split ring with a faded red tag of webbing."""
    m, _, _, d = grasp(e, side); steel = keymetal(); wire = metal('RingSteel', (.60, .59, .57), .22); x = V(.9, -.4, 0).normalized(); z = V(0, 0, 1); y = z.cross(x); r = .0165; c = m - z * (r - .004)
    cord('Ring', np.array([c + (z * math.cos(t) + y * math.sin(t)) * r + x * (.00095 * (t / 6.283 - .96)) for t in np.linspace(.35, 6.283 * 1.93 + .35, 110)]), .00085, wire)
    b = c - z * (r - .0004); B = [(11.2 * math.sin(a) * (1 + .10 * abs(math.sin(2 * a))), -7.2 + 10.4 * math.cos(a)) for a in np.linspace(-2.62, 2.62, 48)]; cut = [(4.1, -18.6), (4.1, -20.6), (1.5, -22.4), (1.5, -23.2), (3.5, -24.9), (3.5, -25.7), (.5, -28.0), (.5, -28.9), (2.9, -30.8), (2.9, -31.6), (1.1, -32.9), (1.1, -33.6), (3.3, -35.4), (3.3, -36.2), (1.4, -37.4), (1.4, -38.1), (3.2, -39.4), (3.2, -40.6), (.2, -44.0), (-1.4, -44.2), (-4.1, -40.8), (-4.1, -18.6)]
    k = D.curves.new('Bow', 'CURVE'); k.dimensions = '2D'; k.fill_mode = 'BOTH'; k.extrude = .00072; k.bevel_depth = .00036; k.bevel_resolution = 3; hole = [(3.1 * math.cos(a), 0.3 + 2.4 * math.sin(a)) for a in np.linspace(0, 6.283, 33)[:-1]]
    for poly in (B[::1] + cut, hole): s = k.splines.new('POLY'); s.points.add(len(poly) - 1); s.points.foreach_set('co', [w for u, v in poly for w in (u / 1000, v / 1000, 0, 1)]); s.use_cyclic_u = True
    M = Matrix((x, z, -y)).transposed().to_4x4(); M.translation = b; o = D.objects.new('Bow', k); S.collection.objects.link(o); o.data.materials.append(steel); bpy.context.view_layer.update(); g = D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(o); o = D.objects.new('Blade', g); S.collection.objects.link(o); o.matrix_world = M @ Matrix.Rotation(math.radians(5), 4, 'Z')
    def groove(u0, v0, u1, v1, w):   # milled 0.5 mm into both faces
        for f in (-1, 1): p, q = np.array((u0, v0)) / 1000, np.array((u1, v1)) / 1000; h = (q - p) / np.linalg.norm(q - p); n = np.array((-h[1], h[0])) * w / 2000; m_ = D.meshes.new('Mill'); P = [(*(a + s * n), f * zz) for zz in (.00062, .0030) for a, s in ((p, 1), (p, -1), (q, -1), (q, 1))]; m_.from_pydata(P, [], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]); m_.validate(); import bmesh; bb = bmesh.new(); bb.from_mesh(m_); bmesh.ops.recalc_face_normals(bb, faces=bb.faces); bb.to_mesh(m_); bb.free(); i = D.objects.new('Mill', m_); S.collection.objects.link(i); i.parent = o; i.hide_render = True; i.hide_viewport = True; t = o.modifiers.new('Mill', 'BOOLEAN'); t.operation = 'DIFFERENCE'; t.solver = 'EXACT'; t.object = i
    groove(-2.2, -17.2, -2.2, -45.5, 1.5); groove(-.35, -17.2, -.35, -27.0, .7); groove(-5.6, -9.2, 5.6, -9.2, 4.6)
    # the tag: 16 mm webbing folded over the ring and sewn, hanging behind the key as we see it and turned aside
    red = cloth_look('TagRed', 'hessian_230', (.33, .030, .022), .035, 1.6, .9); y = -y; T_ = 40; path = []
    for t in np.linspace(0, 1, T_): v = -.066 * t; path.append((v, .0030 + .0060 * math.sin(3.0 * t) * t + .0008 * math.sin(9 * t), .10 * t))
    rows = []; q0 = c - z * (r * .93) + y * (r * .36); fx = (x * math.cos(.42) + z * math.sin(.42)).normalized(); fz = (z * math.cos(.42) - x * math.sin(.42)).normalized()
    for v, h, tw in path: ax = fx * math.cos(tw * 3) + y * math.sin(tw * 3); rows.append(np.array([q0 + fz * v + y * h + ax * u for u in np.linspace(-.008, .008, 13)]))
    long_ = sheet('Tag', rows, red, .0013, 1, False); short = [r_ - np.array(y) * .0016 for r_ in rows[:15]]; fold_ = sheet('Tag', short, red, .0012, 1, False); bpy.context.view_layer.update(); white = simple_thread('TagThread', (.55, .50, .44)); ny = -np.array(y)
    for i in (9, 12): q = short[i][1:-1]; stitches('TagStitch', q, np.tile(ny, (len(q), 1)), white, .0024, .0018, .00028, fold_)
    for u in (1, 11): q = np.array([r_[u] for r_ in rows[14:]]); stitches('TagStitch', q, np.tile(ny, (len(q), 1)), white, .0024, .0018, .00028, long_)
    brass = metal('TagEyelet', (.60, .42, .18), .30); q = short[6].mean(0); a = np.linspace(0, 2 * np.pi, 33)[:-1]; ax = np.array(fx); az = np.array(fz); sheet('Tag', [q + ny * h_ + (np.outer(np.cos(a), ax) + np.outer(np.sin(a), az)) * r_ for r_, h_ in ((.0044, .0002), (.0042, .0011), (.0034, .0016), (.0026, .0012), (.0022, .0000))], brass, 0, 1)
def keymetal():
    """Nickel that has been in pockets for years: bright, with fine scratches and dull patches."""
    m = metal('KeySteel', (.66, .65, .62), .27); t = m.node_tree; N, L = t.nodes, t.links.new; b = N['Principled BSDF']; c = N.new('ShaderNodeTexCoord'); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 260; n.inputs['Detail'].default_value = 5; L(c.outputs['Object'], n.inputs[0]); r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = .3, .75, .23, .33; L(n.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Roughness']); s = N.new('ShaderNodeMapping'); s.inputs['Scale'].default_value = (900, 60, 900); s.inputs['Rotation'].default_value = (0, 0, .5); L(c.outputs['Object'], s.inputs[0]); k = N.new('ShaderNodeTexNoise'); k.inputs['Scale'].default_value = 1; k.inputs['Detail'].default_value = 3; L(s.outputs[0], k.inputs[0]); u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .14; u.inputs['Distance'].default_value = .00010; L(k.outputs[0], u.inputs['Height']); L(u.outputs[0], b.inputs['Normal']); return m
def s01():
    """Ali at the bench, soldering a small radio."""
    sky('small_hangar_02', .52, 78, .55, back=.7); T = .76; table(T, wood('Bench', 'bench', 1.1, .8), (-1.1, 1.1), (-.72, .10)); steel = metal('Steel', (.5, .5, .5), .3); tip = V(.012, -.345, T + .070)
    e = friend('ali', LEAN(24, 26), {'browDownLeft': .35, 'browDownRight': .35, 'mouthPressLeft': .4, 'mouthPressRight': .4}, gaze=(0, -18), at=(0, .10, -.42), hands={'R': ((-.150, -.235, T + .105), (.62, -.60, -.42), (-.50, .05, .86), (-.60, .15, .72)), 'L': ((.175, -.215, T + .055), (-.72, -.66, -.02), (.45, -.15, .88), (.60, .15, .72))}, grip={'R': PINCH, 'L': dict(RELAX, index=(30, 30, 16), thumb=(10, 10, 14))})
    q = solder(e); prop('portable_cassette_player', (.03, -.40, T + .020), 200, 1., 90); smoke(tuple(q), .30, .10, 60); prop('vintage_radio_transceiver', (.52, -.40, T), 205, .55); prop('desk_lamp_arm_01', (.60, .075, T - .055), 215); prop('pliers', (-.34, -.42, T), 40); prop('screwdriver', (-.20, -.53, T), 75); prop('circuit_board', (.27, -.58, T), 20, .8); prop('retro_multimeter', (-.50, -.22, T), 25)
    lamp((.36, -.24, T + .50), (.02, -.30, T), 9, .10, (1, .72, .42)); lamp((-1.6, 1.5, 2.0), (0, .1, 1.1), 95, .5, (1, .80, .58)); lamp((-1.2, -1.4, 1.7), (0, 0, 1.1), 10, 1.2, (.75, .86, 1)); camera((-.50, -1.66, 1.31), (.03, -.12, 1.010), 38, 2.0, (0, -.12, 1.15))
def s02():
    """Rauf comes up from behind the open engine, grinning."""
    sky('small_hangar_02', .47, 95, .55, back=.7); engine((-.14, -.36, .80), 14)
    e = friend('rauf', LEAN(14, -8, 24, 4), {**SMILE(.85), 'eyeSquintLeft': .9, 'eyeSquintRight': .9, 'jawOpen': .06, 'browInnerUp': .3, 'browOuterUpLeft': .5}, gaze=(-16, 1), at=(.12, .16, -.42), turn_z=0, hands={'L': ((.205, -.13, 1.02), (-.40, -.80, -.25), (.10, -.25, .96), (.50, .16, .90)), 'R': ((-.275, -.13, 1.03), (.35, -.80, .42), (-.72, -.20, .60), (-.58, .20, .88))}, grip={'L': dict(index=(66, 76, 40), middle=(68, 78, 42), ring=(70, 80, 42), pinky=(72, 80, 42), thumb=(26, 26, 28)), 'R': dict(index=(66, 76, 40), middle=(68, 78, 42), ring=(70, 80, 42), pinky=(72, 80, 42), thumb=(26, 26, 28))})
    steel = metal('Spanner', (.52, .51, .49), .28); c, ax = friends.held(e, 'R'); ax = ax if ax.z > 0 else -ax; tip = c + ax * .135; rod(c - ax * .075, tip, .0095, .0085, steel, 'Spanner'); hc, ha = friends.held(e, 'L'); ha = ha if ha.x > 0 else -ha; hose = simple('Hose', (.018, .018, .019), .5); knot = [V(-.05, -.33, .93), V(.02, -.30, .99), hc - ha * .055, hc, hc + ha * .055, hc + ha * .11 + V(.01, -.05, -.05), V(.13, -.34, .90)]; h_ = np.stack([np.interp(np.linspace(0, 6, 60), range(7), [v[i] for v in knot]) for i in range(3)], 1); [h_.__setitem__(slice(1, -1), (h_[:-2] + h_[2:] + 2 * h_[1:-1]) / 4) for _ in range(14)]; cord('Hose', h_, .0125, hose); rod(h_[2], h_[5], .0155, .0155, steel, 'Clamp'); rod(h_[-6], h_[-3], .0155, .0155, steel, 'Clamp'); side = ax.cross(V(0, 0, 1)).normalized()
    for k in (-1, 1): rod(tip + side * k * .004, tip + side * k * .015 + ax * .014, .0055, .0050, steel, 'Jaw'); rod(tip + side * k * .015 + ax * .012, tip + side * k * .011 + ax * .030, .0052, .0040, steel, 'Jaw')
    a = D.objects[e['bones']]; print('ZZ tips', [round((e.matrix_world @ a.pose.bones[f'f_{n}.03.L'].tail).z, 3) for n in ('index', 'middle', 'ring', 'pinky')], 'spanner', [round(x, 3) for x in tip], flush=True)
    lamp((-1.5, -1.2, 1.9), (0, 0, 1.2), 34, .7, (1, .84, .66)); lamp((1.6, 1.4, 1.9), (.1, .1, 1.25), 90, .5, (.80, .90, 1)); lamp((-.5, -1.6, 1.0), (.1, 0, 1.3), 7, .5, (1, .86, .70)); camera((-.20, -1.95, 1.30), (.03, 0, 1.165), 44, 2.0, (.10, -.02, 1.30))
def s03():
    """Over Nigar's shoulder: the key of the plane hangs from the hand, and the plane waits behind it."""
    sky('small_hangar_02', .625, -90, .42, (1, .93, .82), back=.24); friends.palette('nigar').update(grow=.006, bend=.9, leash=.018)  # the sleeve is near the lens: no deep folds
    e = friend('nigar', {**LEAN(2, 8, 10, 0)}, {}, at=(0, 0, 0), turn_z=0, hands={'R': ((-.035, -.40, 1.435), (.80, -.50, .20), (-.25, .55, .78), (-.44, -.14, 1.14)), 'L': ((.28, .02, .93), (-.25, -.15, -.95), (.85, -.4, -.1), (.55, .35, 1.1))}, grip={'R': PINCH, 'L': RELAX})
    m = grasp(e, 'R')[0]; key(e); lamp((1.7, -1.5, 2.0), (0, -.2, 1.45), 50, .5, (1, .86, .70)); lamp((-1.6, -1.2, 2.0), (-.1, -.3, 1.45), 16, .7, (.82, .90, 1)); lamp((-.4, 1.8, 1.9), (0, 0, 1.45), 4, 1., (.80, .88, 1)); camera((.40, .60, 1.60), (m.x - .075, m.y, m.z + .012), 43, 2.4, (m.x, m.y, m.z - .045)); b = m + V(0, 0, -.060); n = V(.41, .91, 0).normalized(); v = (S.camera.location - b).normalized(); f = (n * (2 * n.dot(v)) - v); lamp(tuple(b + f * .9 + V(.05, -.02, .09)), tuple(b), .009, .13, (1, .95, .86), spread=24)   # a light the key can throw back at us as it swings
def engine(at, turn_z):
    """An open aircraft engine: a crankcase with finned cylinders, pipes, bolts. Own work."""
    cast = plain('Cast', (.16, .16, .155), .52, .85); black = plain('Paint', (.018, .019, .02), .42, .1, coat=.3); steel = metal('Bolt', (.45, .44, .42), .32); brass = metal('Copper', (.55, .27, .14), .36); e = D.objects.new('Engine', None); S.collection.objects.link(e); old = set(D.objects); rng = random.Random(4)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); o = bpy.context.object; o.scale = (.62, .24, .22); bpy.ops.object.transform_apply(scale=True); b = o.modifiers.new('b', 'BEVEL'); b.width = .03; b.segments = 4; o.data.materials.append(cast)
    for x in (-.20, 0, .20):
        for s in (-1, 1):
            for i in range(13): r = .062 if i % 1 == 0 else .05; rod((x, s * (.13 + i * .0095), .03), (x, s * (.1345 + i * .0095), .03), r, r, cast, 'Fin', 40)
            rod((x, s * .12, .03), (x, s * .262, .03), .046, .046, cast, 'Barrel', 32); rod((x, s * .258, .03), (x, s * .292, .03), .058, .050, black, 'Head', 32); rod((x + .02, s * .27, .06), (x + .02, s * .27, .115), .009, .009, steel, 'Plug', 6); cord('Lead', np.array([[x + .02 + .02 * math.sin(t * 3), s * (.27 - .20 * t), .115 + .05 * math.sin(t * 3.14)] for t in np.linspace(0, 1, 16)]), .0036, black)
            cord('Exhaust', np.array([[x - .03 + .05 * t, s * (.27 - .02 * t), .0 - .17 * t + .05 * t * t] for t in np.linspace(0, 1, 14)]), .016, brass)
    for i in range(16): t = i / 15 * .56 - .28; rod((t, -.075, .108), (t, -.075, .122), .006, .006, steel, 'Bolt', 6); rod((t, .075, .108), (t, .075, .122), .006, .006, steel, 'Bolt', 6)
    for y in (-.03, .03): cord('Line', np.array([[t * .6 - .3, y + .012 * math.sin(t * 9), .125 + .02 * math.sin(t * 6)] for t in np.linspace(0, 1, 30)]), .005, brass)
    rod((-.33, 0, 0), (-.40, 0, 0), .07, .05, cast, 'Nose', 40); rod((-.40, 0, 0), (-.47, 0, 0), .028, .028, steel, 'Shaft', 32); rod((.12, 0, .11), (.12, 0, .19), .05, .05, black, 'Filter', 40)
    for o in set(D.objects) - old: o.parent = e
    e.location = at; e.rotation_euler.z = math.radians(turn_z); return e
def moon(way, power): s = D.lights.new('Moon', 'SUN'); s.energy = power; s.angle = .009; s.color = (.68, .80, 1); o = D.objects.new('Moon', s); S.collection.objects.link(o); o.rotation_euler = (-V(*way)).to_track_quat('-Z', 'Y').to_euler(); return o
def s05():
    """Dusk: the plane leaves the coast and flies out over the sea."""
    sky('belfast_sunset_puresky', .52, 78, .42, (1, .90, .80), back=.85, sat=1.25); sea(); plane((0, 0, 60), (4, -9, 214)); lamp((-60, 160, 72), (0, 0, 61), 60000, 9, (1, .50, .24)); camera((-11.0, -15.0, 58.4), (1.4, 3, 61.9), 38, 4, (0, 0, 61))
def s06():
    """Night: the plane over a sea of cloud under the moon."""
    S.view_settings.exposure = 0.45
    sky('qwantani_moonrise_puresky', .60, 88, .03, back=.55, tint=(.7, .82, 1)); glimmer(clouds(-210, -14, 6000, 330, .34, .05, 5., .52), .028); under(-203); plane((0, 0, 0), (2, 6, 168)); s = D.lights.new('Moon', 'SUN'); s.energy = 1.6; s.angle = .009; s.color = (.68, .80, 1); o = D.objects.new('Moon', s); S.collection.objects.link(o); o.rotation_euler = (V(0, 0, 0) - V(-.12, 1, .42)).to_track_quat('-Z', 'Y').to_euler(); camera((6.5, -15.5, 3.4), (-1.8, 6, .6), 32, 5.6, (0, 0, 1)); S.cycles.sample_clamp_indirect = .6; S.cycles.sample_clamp_direct = 1.2; S.cycles.volume_step_rate = 4; S.cycles.volume_max_steps = 256; S.cycles.volume_bounces = 2
def chart():
    """The friends' map: our own coast, drawn here."""
    p = '/tmp/chart.png' if os.name != 'nt' else os.path.join(os.environ['TEMP'], 'chart.png'); n = 2048; r = np.random.default_rng(11); h = np.zeros((n, n), 'f')
    for o in range(2, 9):
        k = 2 ** o; g = r.normal(0, 1, (k + 3, k + 3)); y = np.linspace(0, k, n, endpoint=False); i = y.astype(int); f = y - i; f = f * f * (3 - 2 * f); a = g[i][:, i] * (1 - f)[None] + g[i][:, i + 1] * f[None]; b = g[i + 1][:, i] * (1 - f)[None] + g[i + 1][:, i + 1] * f[None]; h += (a * (1 - f)[:, None] + b * f[:, None]) * .56 ** o * 3
    X, Y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)); h += (X * .9 + Y * .35) * 1.1 + .1; land = h > 0; c = np.empty((n, n, 3), 'f'); c[:] = (.50, .60, .60); c[land] = (.80, .74, .56); c[h > .55] = (.70, .68, .46); c[h > 1.0] = (.66, .58, .42)
    lev = np.floor(h / .14); e = (lev != np.roll(lev, 1, 0)) | (lev != np.roll(lev, 1, 1)); c[e & land] *= .78; c[e & ~land] *= .90; s = land != np.roll(land, 2, 0); s |= land != np.roll(land, 2, 1); s |= land != np.roll(land, -2, 1); c[s] = (.16, .15, .14); c[::256] *= .72; c[:, ::256] *= .72; road = abs(h - .33 - .05 * np.sin(X * 9)) < .012; c[road & (Y > -.2)] = (.62, .20, .12); fold = np.ones((n, n), 'f')
    for k in (512, 1024, 1536): fold *= 1 - .22 * np.exp(-((np.arange(n) - k) / 5.) ** 2)[:, None]; fold *= 1 - .22 * np.exp(-((np.arange(n) - k) / 5.) ** 2)[None]
    c *= fold[..., None] * (.93 + .07 * r.random((n, n, 1))); m = D.images.new('Chart', n, n); m.pixels.foreach_set(np.dstack([np.clip(c, 0, 1) ** 1, np.ones((n, n), 'f')]).astype('f').ravel()); m.filepath_raw = p; m.file_format = 'PNG'; m.save(); return m
def paper(img, at, w, h, turn_z):
    """A sheet that was folded: it does not lie flat along its creases."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=96, y_subdivisions=96, size=1, location=at, rotation=(0, 0, math.radians(turn_z))); o = bpy.context.object; o.scale = (w, h, 1)
    for v in o.data.vertices: x, y = v.co.x * 4, v.co.y * 4; v.co.z = .0035 + .0045 * (1 - abs((x + 2) % 2 - 1)) + .0040 * (1 - abs((y + 2) % 2 - 1)) + .0016 * math.sin(x * 2.1 + y) * math.cos(y * 1.7)
    o.data.shade_smooth(); m = D.materials.new('Paper'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; i = t.nodes.new('ShaderNodeTexImage'); i.image = img; t.links.new(i.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .8; o.data.materials.append(m); return o
def s04():
    """The map on the bench: Ali's finger follows the coast and stops at an empty stretch."""
    sky('small_hangar_02', .60, 90, .5, back=.6); T = .76; table(T, wood('Bench', 'bench', 1.1, .8), (-1.3, 1.3), (-1.2, .10)); paper(chart(), (0, -.42, T), .92, .74, 6)
    friend('ali', LEAN(20, 14), {}, gaze=(0, -18), at=(-.12, .14, -.42), hands={'R': ((-.095, -.27, T + .070), (.40, -.90, -.20), (-.10, -.20, .97), (-.60, .15, .75)), 'L': ((.20, -.16, T + .045), (.05, -1, -.10), (.05, -.1, 1), (.60, .15, .80))}, grip={'R': dict(index=(6, 10, 6), middle=(82, 90, 54), ring=(86, 90, 54), pinky=(82, 84, 50), thumb=((18, 0, 18), 16, 20)), 'L': dict(index=(4, 8, 5), middle=(5, 9, 5), ring=(6, 10, 6), pinky=(8, 10, 6), thumb=((2, 0, -23), 4, 4))}, hair=False)   # curled so far that no tip goes into the table
    armudu((.36, -.50, T + .0078)); armudu((-.40, -.30, T + .0078)); prop('screwdriver', (-.36, -.70, T), 65); lamp((-1.6, .6, 2.0), (0, -.3, T), 60, .4, (1, .80, .56)); lamp((.9, -1.2, 1.7), (0, -.3, T), 9, 1.0, (.78, .87, 1)); camera((.42, -1.02, 1.02), (-.03, -.38, T + .05), 50, 2.4, (-.03, -.47, T + .03))
def armudu(at):
    """A pear-shaped glass of tea on its saucer."""
    g = D.materials.new('Glass'); g.use_nodes = True; b = g.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = 1; b.inputs['Roughness'].default_value = .02; b.inputs['IOR'].default_value = 1.45; tea = D.materials.new('Tea'); tea.use_nodes = True; b = tea.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = 1; b.inputs['Base Color'].default_value = (.62, .13, .015, 1); b.inputs['Roughness'].default_value = 0; b.inputs['IOR'].default_value = 1.34; china = simple('China', (.80, .79, .76), .18, 0, .6); gold = metal('Gilt', (.8, .55, .22), .25); a = np.linspace(0, 2 * np.pi, 64, endpoint=False); R = lambda q, up=0.: [np.c_[np.cos(a) * r + at[0], np.sin(a) * r + at[1], np.full(64, z + at[2] + up)] for r, z in q]
    out = [(.001, .010), (.019, .010), (.0225, .014), (.0250, .024), (.0245, .038), (.0205, .052), (.0200, .058), (.0235, .072), (.0280, .086), (.0290, .092)]; inn = [(.0280, .092), (.0270, .086), (.0222, .072), (.0186, .058), (.0190, .052), (.0230, .038), (.0235, .025), (.0205, .017), (.001, .016)]; loft('Armudu', R(out + inn, -.0045), g, True, False, 1); loft('Tea', R([(.001, .0168), (.0200, .0176), (.0230, .026), (.0226, .038), (.0187, .052), (.0184, .058), (.0216, .071), (.0218, .0725), (.001, .0725)], -.0045), tea, True, False, 1); loft('Saucer', R([(.001, .0048), (.034, .0048), (.048, .0062), (.0560, .0086), (.0570, .0090), (.0566, .0074), (.0535, .0032), (.0500, .0003), (.001, .0003)]), china, True, False, 1); cord('Rim', R([(.0565, .0088)])[0][list(range(64)) + [0]], .0007, gold)
BACK = os.environ.get('WWBACK', os.path.join(PH, 'back07.png'))
def s07b():
    """What one sees through the windows of the cabin: the clouds of shot 6 under the moon. Rendered once (--out, then WWBACK), hung behind shot 7."""
    S.view_settings.exposure = 0.; S.view_settings.view_transform = 'Raw'; S.view_settings.look = 'None'
    sky('qwantani_moonrise_puresky', .60, 20, .05, back=.30, tint=(.7, .82, 1)); glimmer(clouds(-330, -70, 6000, 330, .42, .05, 6., .52), .028); under(-323); moon((-.45, .8, .45), 1.4); camera((-.05, -1.30, 1.40), (.02, .25, 1.24), 25, 22, (0, 900, 0)); S.cycles.volume_step_rate = 4; S.cycles.volume_max_steps = 256; S.cycles.volume_bounces = 1
def backdrop(path, lens, dist=60., power=1.):
    """A picture on a far wall that fills the view of the camera; `lens`: the one it was taken with."""
    c = S.camera; bpy.context.view_layer.update(); w = 36 / lens * dist; i = D.images.load(path); i.colorspace_settings.name = 'Non-Color'; h = w * i.size[1] / i.size[0]; q = c.matrix_world.to_quaternion(); m = D.meshes.new('Backdrop'); m.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)]); u = m.uv_layers.new(); [setattr(u.data[k], 'uv', v) for k, v in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    k = D.materials.new('Backdrop'); k.use_nodes = True; t = k.node_tree; t.nodes.clear(); x = t.nodes.new('ShaderNodeTexImage'); x.image = i; e = t.nodes.new('ShaderNodeEmission'); e.inputs[1].default_value = power; o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(x.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], o.inputs[0]); m.materials.append(k); b = D.objects.new('Backdrop', m); S.collection.objects.link(b); b.location = c.location + q @ V(0, 0, -dist); b.rotation_euler = q.to_euler(); b.visible_diffuse = b.visible_shadow = False; return b
def s07():
    """Night in the cabin: Nigar flies, Rauf sleeps with an open mouth, Ali looks out."""
    S.view_settings.exposure = 0.95
    sky('qwantani_moonrise_puresky', .60, 20, .05, back=.30, tint=(.7, .82, 1)); cabin(); moon((-.45, .8, .45), 1.2)
    n = friend('nigar', LEAN(2, 4, 14), {'browDownLeft': .3, 'browDownRight': .3, 'mouthPressLeft': .5, 'mouthPressRight': .5}, gaze=(-7, -4), at=(.27, .06, -.30), hands={'R': ((.17, -.36, .98), (.1, -.8, .35), (-.5, .2, .8), (-.1, .1, .7)), 'L': ((.38, -.36, .98), (-.1, -.8, .35), (.5, .2, .8), (.62, .1, .7))}, grip={'R': PINCH, 'L': PINCH}); headset(n)
    person_r = friend('rauf', LEAN(3, -8, -20, 10), {'eyeBlinkLeft': 1, 'eyeBlinkRight': 1, 'jawOpen': .16}, at=(-.27, .02, -.38), hands={'L': ((-.18, -.24, .80), (-.8, -.4, -.2), (.2, -.4, .9), (.05, .1, .7)), 'R': ((-.36, -.24, .78), (.8, -.4, -.2), (-.2, -.4, .9), (-.7, .1, .7))}, grip={'L': RELAX, 'R': RELAX})
    person.dirty(person_r, .22)
    friend('ali', LEAN(4, 2, 34), {'browInnerUp': .5}, gaze=(18, -4), at=(.02, .92, -.36), hands={'L': ((.20, .62, .80), (-.6, -.6, -.2), (.2, -.4, .9), (.6, .9, .7)), 'R': ((-.16, .62, .80), (.6, -.6, -.2), (-.2, -.4, .9), (-.6, .9, .7))}, grip={'L': RELAX, 'R': RELAX})
    lamp((.24, -.62, .86), (.16, .1, 1.28), 1.3, .30, (1, .66, .34)); lamp((-.30, -.55, .92), (-.27, .1, 1.3), .12, .2, (.45, 1, .62)); lamp((2.6, .5, 2.3), (0, .3, 1.25), 46, .5, (.55, .72, 1)); lamp((-2.4, 1.6, 2.0), (0, .6, 1.3), 20, .5, (.5, .68, 1)); lamp((0, 1.0, 1.60), (0, .9, 1.2), .35, .1, (1, .5, .25)); lamp((.62, 1.45, 1.62), (.05, .92, 1.30), 9, .16, (.60, .76, 1)); lamp((-.50, 1.40, 1.55), (.0, .92, 1.28), 3.5, .16, (.60, .76, 1)); camera((-.05, -1.30, 1.40), (.02, .25, 1.24), 32, 1.8, (.24, -.05, 1.33))
    if os.path.exists(BACK): backdrop(BACK, 25, power=.055)
def s08():
    """Through the windscreen: birds, suddenly white in the landing light."""
    S.view_settings.exposure = 0.35
    sky('qwantani_moonrise_puresky', .20, 90, .03, back=1.); black = simple('Dash', (.012, .012, .013), .6); ring_ = simple('Bezel', (.02, .02, .02), .3); tick = simple('Tick', (1, .8, .5), glow=(1, .62, .30, 5)); needle = simple('Needle', (1, .3, .1), glow=(1, .35, .12, 9)); glare = [np.c_[np.linspace(-.75, .75, 30), np.full(30, y), z + .05 * np.cos(np.linspace(-1.4, 1.4, 30))] for y, z in ((.62, .70), (.62, .93), (.66, .975), (.78, .99), (1.15, .97))]; loft('Glare', glare, black, False, False, 2)
    for i, x in enumerate((-.42, -.25, -.08, .09, .26, .43)): dial((x, .605, .885 - .01 * abs(x)), .066, ring_, tick, needle, .6 + i * .9, (0, -1, .12)); dial((x + .02, .605, .735), .055, ring_, tick, needle, 3 - i * .5, (0, -1, .12))
    for s in (-1, 1): cord('Post', np.array([[s * (.86 - .42 * t), 1.15 - .95 * t, .92 + .76 * t] for t in np.linspace(0, 1, 12)]), .026, black)
    cord('Mid', np.array([[0, 1.2 - .95 * t, .97 + .72 * t] for t in np.linspace(0, 1, 12)]), .013, black); cord('Top', np.array([[x, .22, 1.69] for x in np.linspace(-.8, .8, 8)]), .03, black)
    for p, r, f, k in (((.55, 3.6, 1.62), (18, 25, 190), .22, 1.), ((-.75, 4.6, 1.95), (-10, -30, 170), .60, 1.), ((-1.7, 6.6, 1.30), (5, 15, 200), .85, 1.), ((1.9, 7.4, 2.25), (0, -20, 160), .1, 1.), ((.25, 9.0, 1.45), (8, 5, 185), .45, 1.), ((-2.9, 9.5, 2.5), (0, 10, 190), .3, 1.), ((3.3, 11, 1.5), (0, 30, 175), .7, 1.), ((-.9, 13, 2.9), (0, 0, 180), .5, 1.)): goose(p, r, f, k)
    lamp((0, .6, .55), (0, 9, 2.0), 1900, .30, (1, .90, .74), 'SPOT', 50); lamp((0, .25, 1.6), (0, .8, .9), .25, .2, (1, .3, .12)); camera((.10, -.62, 1.27), (.02, 3, 1.30), 25, 4.5, (.4, 4.2, 1.6), 5)
def refinger(e, finger, bend, sides='LR'):
    """Bends a finger anew after friend(): the keys of its closing go, else they would win."""
    a = D.objects[e['bones']]; names = [f'f_{finger}.0{j}.{k}' for k in sides for j in (1, 2, 3)]; ac = a.animation_data and a.animation_data.action
    for l in (ac.layers if ac else ()):
        for st in l.strips:
            for g in st.channelbags:
                for c in [c for c in g.fcurves if any(f'"{n}"' in c.data_path for n in names)]: g.fcurves.remove(c)
    for k in sides:
        for j, x in enumerate(bend): a.pose.bones[f'f_{finger}.0{j + 1}.{k}'].rotation_euler = (math.radians(-x), 0, 0)
def s09():
    """The engine is dead: Nigar, red light, both hands on the yoke."""
    S.view_settings.exposure = 0.25
    sky('qwantani_moonrise_puresky', .60, 20, .04, back=.52, tint=(.7, .82, 1)); cabin(); black = simple('Yoke', (.050, .048, .046), .42)
    friends.MESSY['nigar'] = .4; n = friend('nigar', LEAN(12, -4, -10, 5), {'jawOpen': .15, 'mouthStretchLeft': .8, 'mouthStretchRight': .8, 'browInnerUp': 1.2, 'browDownLeft': .6, 'browDownRight': .6, 'mouthUpperUpLeft': .15, 'mouthUpperUpRight': .15}, gaze=(-6, 3), at=(.27, .06, -.30), hands={'R': ((.155, -.40, 1.03), (.15, -.75, .60), (-.75, .1, .6), (-.12, .1, .75)), 'L': ((.385, -.40, 1.03), (-.15, -.75, .60), (.75, .1, .6), (.68, .1, .75))}, grip={'R': dict(index=(66, 76, 40), middle=(68, 78, 42), ring=(70, 80, 42), pinky=(72, 80, 42), thumb=(26, 26, 28), palm=7), 'L': dict(index=(66, 76, 40), middle=(68, 78, 42), ring=(70, 80, 42), pinky=(72, 80, 42), thumb=(26, 26, 28), palm=7)}); headset(n); ends = []; friends.MESSY.pop('nigar')
    for side in 'RL': c, ax = friends.held(n, side); ax = ax if ax.z > 0 else -ax; cord('Grip', np.array([c + ax * k for k in np.linspace(-.062, .066, 9)]), .0185, black); ends.append((c - ax * .058, ax)); bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=.0192, location=c - ax * .060); k_ = bpy.context.object; k_.name = 'Horn'; k_.data.materials.append(black); k_.data.shade_smooth()   # over the crease where the horn leaves the grip
    refinger(n, 'pinky', (40, 92, 55))   # the bar lies where the closed hand was; the little finger, too short for it, lies down on it instead of going through
    low = min(p.z for p, _ in ends) - .035; mid = V(.27, sum(p.y for p, _ in ends) / 2 - .015, low); [cord('Horn', np.array([(p * (1 - t) ** 3 + (p - a_ * .05) * 3 * t * (1 - t) ** 2 + (mid + V((p.x - mid.x) * .55, 0, 0)) * 3 * t * t * (1 - t) + mid * t ** 3) for t in np.linspace(0, 1, 24)]), .0165, black) for p, a_ in ends]; bpy.ops.mesh.primitive_cube_add(size=1, location=mid); hub = bpy.context.object; hub.name = 'Hub'; hub.scale = (.085, .040, .062); bpy.ops.object.transform_apply(scale=True); b_ = hub.modifiers.new('b', 'BEVEL'); b_.width = .012; b_.segments = 4; hub.data.materials.append(black); hub.data.shade_smooth(); rod(mid + V(0, -.018, 0), mid + V(0, -.026, 0), .017, .017, metal('Badge', (.5, .48, .44), .3), 'Badge'); cord('Column', np.array([mid + V(0, 0, -.01), mid + V(0, -.10, -.05), mid + V(0, -.30, -.12)]), .021, black)
    friend('ali', LEAN(16, -2, -16), {'jawOpen': .16, 'browInnerUp': 1.2, 'eyeSquintLeft': 0}, gaze=(-10, 2), at=(-.02, .86, -.36), hands={'L': ((.20, .36, 1.14), (.1, -.6, .7), (.3, .6, .5), (.6, .8, .9)), 'R': ((-.24, .40, 1.12), (.1, -.6, .7), (-.3, .6, .5), (-.6, .8, .9))}, grip={'L': PINCH, 'R': PINCH})
    lamp((-.10, -.75, 1.02), (.2, 0, 1.3), 5.5, .22, (1, .07, .03)); lamp((2.6, -.3, 2.2), (.2, .1, 1.3), 88, .5, (.55, .72, 1)); lamp((1.5, 1.0, 2.2), (.40, .05, 1.36), 30, .3, (.55, .72, 1)); lamp((-.5, 1.6, 1.6), (0, .6, 1.3), 2.2, .15, (1, .08, .03)); lamp((1.7, 1.5, 2.1), (-.05, .85, 1.25), 34, .35, (.55, .72, 1)); lamp((-1.9, .5, 1.9), (-.1, .75, 1.2), 12, .4, (.55, .72, 1)); camera((-.12, -1.42, 1.30), (.17, .1, 1.135), 32, 2.4, (.25, -.05, 1.33), 7)
    if os.path.exists(BACK): backdrop(BACK, 25, power=.075)
def straps(who, c, a): harness(who, c, a, cloth_look('Web', 'hessian_230', (.022, .022, .024), .05, 1.2, .2), metal('Buckle', (.5, .5, .5), .3), cloth_look('PackCloth', 'stretch_poplin', (.028, .032, .022), .2, 1., .3))
def s10():
    """Rauf in the open door, face to us, nothing but night behind."""
    S.view_settings.exposure = 0.35
    sky('qwantani_moonrise_puresky', .66, 90, .05, back=.22, tint=(.7, .82, 1)); clouds(-900, -520, 5200, 420, .45, .012, 8.); frame = simple('Frame', (.06, .06, .058), .5, .3); lining = simple('Lining', (.12, .11, .10), .7)
    for x in (-.52, .52): loft('Jamb', [np.array([[x * k, .30 + d, z] for z in np.linspace(.0, 2.1, 8)]) for k, d in ((1, .02), (1.02, -.05), (1.35, -.07), (3., -.08))], lining, False, False, 0); cord('Seal', np.array([[x, .30, z] for z in np.linspace(0, 2.02, 10)]), .016, frame)
    cord('Head', np.array([[x, .30, 2.02] for x in np.linspace(-.52, .52, 6)]), .018, frame)
    e = friend('rauf', {**LEAN(10, 2, -34, 6), 'thigh_L': (-18, 0, 0), 'shin_L': (24, 0, 0)}, {'jawOpen': .14, 'browInnerUp': .7, 'browDownLeft': .3, 'browDownRight': .3, 'mouthStretchLeft': .4, 'mouthStretchRight': .4}, gaze=(-8, -4), at=(.02, .34, 0), hands={'R': ((-.150, .100, 1.285), (.50, -.12, .86), (-.25, -.95, .05), (-.60, .50, .85)), 'L': ((.190, .100, 1.275), (-.50, -.12, .86), (.25, -.95, .05), (.62, .50, .85))}, grip={s_: dict(index=(66, 76, 40), middle=(68, 78, 42), ring=(70, 80, 42), pinky=(72, 80, 42), thumb=(26, 26, 28)) for s_ in 'RL'}, wear=straps, below=True); web = cloth_look('Riser', 'hessian_230', (.21, .185, .125), .05, 1.2, .25); cord('Sill', np.array([[x, .30, -.01] for x in np.linspace(-.6, .6, 6)]), .02, frame); loft('Floor', [np.array([[x, y, -.02] for x in np.linspace(-1.5, 1.5, 4)]) for y in (-2.2, -.6, .29)], lining, False, False, 0); moon((-.55, .9, .40), 1.3)
    for side, k in (('R', -1), ('L', 1)): c, ax = friends.held(e, side); ax = ax if ax.z > 0 else -ax; low = V(.02 + k * .10, .215, 1.12); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); over = [S.ray_cast(dg, V(.02 + k * .150, y, 1.72), V(0, 0, -1))[1] + V(0, 0, .008) for y in (.46, .40, .35, .30)]; q = over + [over[-1].lerp(c + ax * .06, .5) + V(0, -.030, 0), c + ax * .055, c, c - ax * .055, (c - ax * .06).lerp(low, .5) + V(0, -.01, 0), low]; u = np.linspace(0, len(q) - 1, 40); p = np.stack([np.interp(u, range(len(q)), [v[i] for v in q]) for i in range(3)], 1); [p.__setitem__(slice(1, -1), (p[:-2] + p[2:] + 2 * p[1:-1]) / 4) for _ in range(8)]; band(p, unit(np.c_[np.zeros(40), -np.ones(40), np.linspace(3, 0, 40) * (np.arange(40) < 18)]), .0165, web, 0)
    lamp((-1.1, -.7, 1.9), (0, .3, 1.5), 7, .20, (1, .13, .05)); lamp((.8, -1.3, 1.5), (0, .3, 1.5), 3.2, .4, (1, .74, .50)); lamp((1.8, 2.4, 2.9), (0, .3, 1.5), 150, .4, (.55, .72, 1)); camera((.10, -1.42, 1.50), (.0, .3, 1.575), 36, 2.0, (.02, .22, 1.70), -6)
def s11():
    """Ali falls away from the plane into the dark, looking up."""
    S.view_settings.exposure = 0.2
    sky('qwantani_moonrise_puresky', .60, 80, .035, back=.5); glow = sea(16000, 1., -900).data.materials[0].node_tree.nodes['Principled BSDF']; glow.inputs['Emission Color'].default_value = (.17, .42, 1, 1); glow.inputs['Emission Strength'].default_value = .020;   # the haze between: the depth is night blue, not black
    clouds(-520, -260, 3600, 300, .16, .03, 2.)
    friends.palette('ali').update(wind=(.25, -1.9, 1.1), ease=.024, grow=.06, leash=.050, legroom=.018, legleash=.026, leggrow=.022, legwind=(.15, -1.1, .7)); friends.WIND['ali'] = (.6, -2.4, 2.2); friends.MESSY['ali'] = 1.6
    e = friend('ali', {'spine__001': (8, 0, 0), 'spine__003': (8, 0, 0), 'spine__004': (8, 0, 0), 'spine__006': (10, 6, 0), 'thigh_L': (-62, 0, -4), 'thigh_R': (-30, 0, 9), 'shin_L': (82, 0, 0), 'shin_R': (52, 0, 0)}, {'jawOpen': .40, 'browInnerUp': 1.0, 'mouthStretchLeft': .7, 'mouthStretchRight': .7, 'mouthUpperUpLeft': .3, 'mouthUpperUpRight': .3}, gaze=(0, 8), at=(0, 0, 0), hands={'R': ((-.40, -.36, 1.56), (-.15, -.70, .70), (-.55, .45, .60), (-.62, .02, 1.22)), 'L': ((.47, -.30, 1.40), (.35, -.85, .30), (.55, .40, .65), (.62, .06, 1.10))}, grip={'R': dict(index=(8, 12, 8), middle=(12, 16, 9), ring=(16, 20, 10), pinky=(14, 20, 10), thumb=(-4, 2, 4)), 'L': dict(index=(10, 14, 8), middle=(14, 16, 9), ring=(18, 20, 10), pinky=(16, 20, 10), thumb=(-4, 2, 4))}, wear=straps, below=True)
    e.rotation_euler = [math.radians(v) for v in (-78, 6, 14)]; e.location = (0, -.9, -1.9); lamp((2.6, 2.6, -2.4), (-.3, .6, -1.7), 190, .22, (.50, .70, 1)); lamp((-1.6, -.9, .4), (-.2, .5, -1.6), 7, .4, (1, .16, .08)); moon((.9, .2, .30), 3.4).data.angle = .20; camera((-.02, 1.20, -.02), (-.13, .43, -1.66), 19, 2.8, (-.42, .80, -1.74), 168); S.camera.data.shift_y = .012; lamp((-1.5, 1.6, -2.6), (-.42, .82, -1.75), .8, .25, (.55, .74, 1)); lamp((-.75, 1.35, -2.45), (-.42, .85, -1.78), 16, .18, (.55, .74, 1)); lamp((.15, 1.45, -2.35), (-.42, .85, -1.78), 9, .18, (.55, .74, 1))   # from behind: black hair on a black sky
def s98(near=False):
    """The design of the parachute, close: Ali hangs under it at dusk."""
    sky('belfast_sunset_puresky', .52, 78, .55, (1, .93, .86), back=.7, sat=1.05); e = friend('ali', {'thigh_L': (-24, 0, 4), 'thigh_R': (-12, 0, -4), 'shin_L': (30, 0, 0), 'shin_R': (22, 0, 0), 'spine__006': (-10, 8, 0)}, {}, at=(0, 0, 0), hands={'R': ((-.24, -.12, 1.80), (.15, -.1, 1), (-.8, -.45, .35), (-.62, -.06, 1.36)), 'L': ((.24, -.12, 1.80), (-.15, -.1, 1), (.8, -.45, .35), (.62, -.06, 1.36))}, grip={k: dict(index=(66, 76, 40), middle=(68, 78, 42), ring=(70, 80, 42), pinky=(72, 80, 42), thumb=(26, 26, 28)) for k in 'RL'}, wear=straps, below=True)
    via = [friends.held(e, k)[0] for k in 'RL']; chute.canopy((.15, .25, 7.7), 3.3, 'olive', (0, .02, 1.47), seed=4, tilt=(2, -3), via=via); sun = moon((-.85, -.45, .40), 3.4); sun.data.color = (1, .78, .56); sun.data.angle = .03; camera((-5.2, -8.6, .3), (.25, .2, 4.75), 30, 8, (0, 0, 5)) if not near else camera((-1.35, -2.75, 1.55), (.12, .2, 3.62), 21, 5.6, (0, 0, 2.6))
def s97():
    """The same, from under the hem: seams, lines, links, risers."""
    s98(True)
def glimmer(o, much, colour=(.60, .74, 1, 1)):
    """What light goes round and round inside a cloud: no hollow in it is black."""
    t = o.data.materials[0].node_tree; v = next(n for n in t.nodes if n.type == 'PRINCIPLED_VOLUME'); k = t.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = much; t.links.new(v.inputs['Density'].links[0].from_socket, k.inputs[0]); t.links.new(k.outputs[0], v.inputs['Emission Strength']); v.inputs['Emission Color'].default_value = colour
def under(z):
    """Below the sea of cloud more cloud: where it has a hole one does not look into the dark."""
    bpy.ops.mesh.primitive_plane_add(size=9000, location=(0, 0, z)); m = D.materials.new('Under'); m.use_nodes = True; t = m.node_tree; e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (.60, .74, 1, 1); e.inputs[1].default_value = .115; t.links.new(e.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]); bpy.context.object.name = 'Under'; bpy.context.object.data.materials.append(m)
def s12():
    """Three parachutes against the moon: navy, rust and olive, already far apart."""
    S.view_settings.exposure = 0.45
    sky('qwantani_moonrise_puresky', .60, 90, .03, back=.55, tint=(.7, .82, 1)); glimmer(clouds(-520, -170, 6500, 520, .45, .02, 6., .33), .016)
    for who, x, y, z, col, glow in (('rauf', -11.5, 34, 3.2, (.10, .28, 1), (.55, .72, 1)), ('nigar', .2, 27, -1.6, (1, .34, .05), (1, .70, .42)), ('ali', 8.2, 21, 1.9, (.12, 1, .28), (.80, 1, .70))):
        s = random.Random(who).uniform(-1, 1); e = friend(who, {'thigh_L': (-24, 0, 4), 'thigh_R': (-12, 0, -4), 'shin_L': (30, 0, 0), 'shin_R': (22, 0, 0), 'spine__006': (-14, 10 * s, 0)}, {}, at=(x, y, z), turn_z=-20 + 30 * s, hands={'R': ((x - .22, y - .06, z + 1.86), (0, 0, 1), (0, -1, 0), (x - .6, y, z + 1.4)), 'L': ((x + .22, y - .06, z + 1.86), (0, 0, 1), (0, -1, 0), (x + .6, y, z + 1.4))}, grip={'R': PINCH, 'L': PINCH}, size='4K', frames=(10, 6), wear=straps, below=True); chute.canopy((x + s * .5, y + .3, z + 7.8), 3.4, {'rauf': 'blue', 'nigar': 'rust', 'ali': 'olive'}[who], (x, y + .02, z + 1.47), glow, 20, seed=len(who), tilt=({'rauf': 9, 'nigar': -3, 'ali': -8}[who], -4), via=[friends.held(e, k)[0] for k in 'RL'])
    s = D.lights.new('Moon', 'SUN'); s.energy = 1.7; s.angle = .009; s.color = (.68, .80, 1); o = D.objects.new('Moon', s); S.collection.objects.link(o); o.rotation_euler = (V(0, 0, 0) - V(.25, 1, .45)).to_track_quat('-Z', 'Y').to_euler(); camera((0, -4.5, 2.2), (0, 27, 4.6), 31, 5.6, (0, 27, 3)); fill = moon((-.80, -.55, .30), .75); fill.data.angle = .02; S.cycles.volume_step_rate = 4; S.cycles.volume_max_steps = 256
def s13():
    """Ali under the canopy, green light on the face; seen from below, so that the parachute stands over them."""
    S.view_settings.exposure = 0.6
    sky('qwantani_moonrise_puresky', .52, 90, .05, back=.25, tint=(.7, .82, 1)); clouds(-420, -160, 5200, 420, .42, .02, 4.); x, y, z = 0, 0, 0
    e = friend('ali', LEAN(0, 2, 26, 3), {'browInnerUp': 1.5, 'jawOpen': .10, 'mouthFrownLeft': 1.2, 'mouthFrownRight': 1.2}, gaze=(14, -3), at=(0, 0, 0), hands={'R': ((-.215, -.10, 1.86), (.42, -.10, .90), (-.80, -.45, .35), (-.60, -.10, 1.40)), 'L': ((.215, -.10, 1.86), (-.42, -.10, .90), (.80, -.45, .35), (.60, -.10, 1.40))}, grip={'R': dict(index=(66, 76, 40), middle=(68, 78, 42), ring=(70, 80, 42), pinky=(72, 80, 42), thumb=(26, 26, 28)), 'L': dict(index=(66, 76, 40), middle=(68, 78, 42), ring=(70, 80, 42), pinky=(72, 80, 42), thumb=(26, 26, 28))}, wear=straps)
    chute.canopy((.15, .25, 7.7), 3.3, 'olive', (0, .02, 1.47), (.80, 1, .74), 34, seed=4, tilt=(2, -3), via=[friends.held(e, k)[0] for k in 'RL'])
    sun = moon((.74, .60, .36), 11); sun.data.color = (.70, .83, 1); sun.data.angle = .03   # from where the moon stands: an edge on hair, shoulder, arms and the rim of the canopy
    person.even(e); lamp((-.55, -1.2, .75), (0, -.05, 1.62), 3.0, .80, (.62, .77, 1)); lamp((1.55, .55, 2.0), (.05, 0, 1.62), 120, .16, (.66, .81, 1)); lamp((-1.3, 1.1, 2.1), (-.05, 0, 1.66), 16, .2, (.66, .81, 1));   # the clouds below throw a little blue back; the moon's edge once more, for the face
    camera((-.30, -2.08, 1.06), (.08, 0, 1.87), 26, 4, (.01, -.07, 1.66), 3)
    steel = metal('Ring', (.5, .5, .5), .3); [buckle(np.array([k * .097, -.041, 1.462]), np.array([k * .06, 0, 1.]), np.array([0, -1., .1]), .030, .021, steel) for k in (-1, 1)]
def s14():
    """Branches in the dark: the last moment before the blow."""
    S.view_settings.exposure = .75
    sky('qwantani_moonrise_puresky', .60, 90, .05, back=.35, tint=(.7, .82, 1)); r = random.Random(2); t = kit('fir_sapling_medium', ('_b_', '_c_'))
    for x, y, z, sc, lean in ((-.9, 1.5, -4.6, 1., 8), (1.2, 2.3, -5.2, 1.05, -10), (.2, 3.8, -4.2, 1., 4), (-2.6, 3.6, -3.8, 1., 6), (2.9, 4.4, -4.0, 1., -4), (.1, 6.8, -3., 1.1, 0)): put(r.choice(t), (x, y, z), (lean, lean, r.uniform(0, 360)), sc)
    lamp((.1, -.95, .55), (.1, 2, -.6), 5.5, .10, (.80, .95, 1)); moon((.5, .7, 1.1), 3.2); web = cloth_look('Riser', 'hessian_230', (.125, .118, .088), .05, 1.2, .3); line = simple('Line', (.40, .38, .33), .75); steel = metal('Link', (.62, .62, .61), .28)
    # the strap comes from the left, goes round the near bar of the link and is sewn back on itself; six lines leave from the far bar
    bar = V(-.10, 1.05, -.42); pull = V(.75, .35, .07).normalized() + V(.50, .62, .60).normalized(); pull.normalize(); S_ = V(.2, -1, .3).cross(-pull).normalized(); N_ = (-pull).cross(S_).normalized(); far = bar + pull * .050; r_ = .0085
    if N_.y > 0: N_ = -N_
    for k in range(6):
        end = V(.9 + .16 * k, 2.4 + .1 * k, 1.5 - .1 * k); a_ = far + S_ * ((k - 2.5) * .010) * (1 if S_.z < 0 else -1); cord('Line', np.array([a_.lerp(end, t) + V(.06 * t * math.sin(k * 2 + t * 5), 0, -.16 * math.sin(3.14 * t) + .02 * t * math.sin(k + 9 * t)) for t in np.linspace(0, 1, 40)]), .0022, line); cord('Knot', np.array([a_ + pull * q for q in np.linspace(-.006, .016, 5)]), .0040, line)
    c_ = [bar + S_ * .030, far + S_ * .036, far - S_ * .036, bar - S_ * .030, bar + S_ * .030]; [cord('Link', np.array([c_[q], c_[q + 1]]), .0048, steel) for q in range(4)]
    old = lambda t: bar + V(-.75 * t, -.35 * t, -.42 * t + .07 * math.sin(t * 5)); main = []
    for t in np.linspace(1, 0, 70): w = max(0, 1 - t / .30); w = w * w * (3 - 2 * w); main.append(old(t).lerp(bar - pull * (.83 * t), w) + N_ * r_ * w)
    turn = [bar + N_ * r_ * math.cos(h) + pull * r_ * math.sin(h) for h in np.linspace(0, math.pi, 14)[1:]]; tail = [bar - pull * d - N_ * (r_ - (r_ + .0035) * min(1, d / .030)) for d in np.linspace(.004, .085, 22)]
    p = np.array(main + turn + tail); T = unit(np.gradient(p, axis=0)); n0 = np.cross(T, np.array(S_)); sgn = np.sign((n0[60] @ np.array(N_))); n1 = np.tile([.2, -1., .3], (len(p), 1)); w = np.clip((np.arange(len(p)) - 45) / 20, 0, 1)[:, None]; n = unit(n0 * sgn * w + n1 * (1 - w)); sd = unit(np.cross(n, T)); sheet('Strap', [p + sd * .0215 * k for k in (-1, -.5, 0, .5, 1)], web, .0026, 1, False)
    for d in (.036, .072): q = bar - pull * d + N_ * .0104; cord('Stitch', np.array([q - S_ * .017, q + S_ * .017]), .0011, line)
    lamp((-.75, .15, .45), tuple(bar), 8, .12, (.72, .84, 1)); lamp((.35, .35, -.1), tuple(bar), 1.2, .15, (.72, .84, 1)); lamp((-.35, 1.2, 1.1), (.55, 1.85, .45), 9, .12, (.72, .84, 1))
    # it is Ali who falls: we look out of those eyes and see the arms go up before the face
    old = set(D.objects); friend('ali', LEAN(0, 0, 0), None, at=(0, -.13, -1.70), turn_z=180, hands={'R': ((.17, .40, -.10), (-.50, .35, .80), (.15, -.95, .20), (.46, .20, -.44)), 'L': ((-.27, .36, -.24), (.45, .45, .75), (-.20, -.93, .25), (-.52, .12, -.50))}, grip={'R': dict(index=(14, 20, 12), middle=(18, 22, 12), ring=(22, 26, 14), pinky=(20, 28, 14), thumb=(0, 8, 8)), 'L': dict(index=(20, 26, 14), middle=(24, 30, 16), ring=(28, 32, 16), pinky=(26, 32, 16), thumb=(4, 10, 10))})
    for o in set(D.objects) - old: o.visible_shadow = False   # the head sits where the lens is
    bpy.context.view_layer.update(); mine = D.collections.new('NotOnTheArm'); [mine.objects.link(o) for o in set(D.objects) - old]; [setattr(k.light_linking, 'link_state', 'EXCLUDE') for k in mine.collection_objects]
    for o in old:
        if o.type == 'LIGHT' and o.data.type == 'AREA': o.light_linking.receiver_collection = mine   # the lamps among the branches would burn the hand
    arm = D.collections.new('OnlyTheArm'); [arm.objects.link(o) for o in mine.objects]; lamp((-.55, .75, .55), (.05, .45, -.10), 1.5, .16, (.70, .83, 1)); lamp((.50, .95, .35), (.05, .45, -.10), .9, .12, (.70, .83, 1))
    for o in set(D.objects) - old - set(mine.objects): o.light_linking.receiver_collection = arm
    camera((0, 0, 0), (.25, 2.4, -.75), 24, 2.4, (.2, 1.7, -.5), 18); S.camera.data.clip_start = .17
def s15():
    """Grey morning: Ali on his back in the moss, opening his eyes."""
    sky('misty_8k', .40, 60, .75, back=.9, sat=.8); r = random.Random(7); near = lambda x, y: np.exp(-((x / .55) ** 2 + ((y - .1) / 1.2) ** 2)); g, z = ground(16, 460, lambda x, y: near(x, y) * .9, 1.7, .045, .8); b = bark_look(.8); friends.MESSY['ali'] = 1.
    e = friend('ali', {'spine__004': (-10, 0, 0), 'spine__005': (-4, -16, 0), 'spine__006': (-4, -34, -6), 'thigh_L': (-16, 0, 6), 'shin_L': (30, 0, 0), 'thigh_R': (-3, 0, -5)}, {'browInnerUp': .45, 'eyeBlinkLeft': .42, 'eyeBlinkRight': .46, 'jawOpen': .05}, gaze=(-4, 4), at=(0, 0, 0), hands={'R': ((-.40, -.02, .96), (.05, -.05, -1), (-.6, -.8, 0), (-.66, .06, 1.12)), 'L': ((.40, -.04, .97), (-.05, -.10, -1), (.6, -.8, 0), (.66, .06, 1.12))}, grip={'R': RELAX, 'L': RELAX}, wear=straps, below=True)
    e.matrix_world = Matrix.Translation((.05, -1.42, .135)) @ Matrix.Rotation(math.radians(-88), 4, 'X') @ Matrix.Rotation(math.radians(0), 4, 'Z'); clear = lambda x, y: abs(x) > .42 or y > .62 or y < -1.7; cam = lambda x, y: math.hypot(x + 1.2, y + .65) > .55
    scatter(kit('fern_02'), 34, ((-3.5, 4.5), (-1.5, 5.5)), z, r, (.8, 1.5), lambda x, y: (abs(x) > .75 or y > 1.0) and cam(x, y)); scatter(kit('dry_branches_medium_01'), 22, ((-2, 3), (-1.6, 3)), z, r, (.6, 1.1), clear); scatter(kit('bark_debris_01'), 14, ((-1.5, 2), (-1.5, 2)), z, r, (.6, 1.), clear); scatter(kit('fern_02', ('_a', '_d')), 16, ((-1.0, 1.6), (.62, 1.9)), z, r, (.5, .9), lambda x, y: cam(x, y)); scatter(kit('rock_moss_set_01'), 5, ((1.0, 4), (1.2, 4)), z, r, (.22, .4), clear, .08); [put(k, (x, y, z(x, y) - .02), (0, 0, a), 1.) for k, x, y, a in ((kit('pine_roots')[0], 1.2, 1.1, 30), (kit('pine_roots')[1], 1.8, -.2, 100))]
    for x, y, q in ((1.9, 1.0, .20), (2.9, 2.6, .26), (.6, 3.4, .22), (4.4, .6, .30), (3.9, 4.6, .24), (1.7, 5.4, .28), (-.8, 5.2, .24), (5.8, 3.0, .3), (6.4, 5.8, .34)): trunk(x, y, q, 9, z, r, b)
    torn = simple('TornGreen', (.10, .30, .13), .85); rows = [np.c_[1.15 + .85 * t + .10 * np.sin(np.linspace(0, 9, 40) + t * 3), 1.55 + np.linspace(-.7, .9, 40), 1.55 - .62 * t - .22 * np.sin(np.linspace(0, 3.14, 40)) + .08 * np.sin(np.linspace(0, 14, 40) + 5 * t)] for t in np.linspace(0, 1, 16)]; loft('Torn', rows, torn, False, False, 1)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); bits = kit('bark_debris_01')
    for _ in range(46):
        x, y = r.uniform(-.30, .40), r.uniform(-.35, .22); ok, q, nn, _i, on, _m = S.ray_cast(dg, V(x, y, .75), V(0, 0, -1))
        if ok and 'cloth' in on.name and nn.z > .45 and not (abs(x - .05) < .10 and y > .10): put(r.choice(bits), q + nn * .001, (r.uniform(-25, 25), r.uniform(-25, 25), r.uniform(0, 360)), r.uniform(.05, .16))
    person.dirty(e, .75)
    haze((2, 3, 2), (18, 14, 5), .035); lamp((-2.2, -1.2, 2.6), (0, .2, .2), 26, 1.8, (.84, .92, 1)); lamp((3.5, 3.0, 3.4), (0, .2, .2), 90, .9, (1, .93, .84)); camera((-1.02, -.52, .50), (.12, .24, .20), 46, 2.0, (-.02, .22, .24)); S.cycles.volume_bounces = 1
def s16():
    """Far view: one small person on the rock; the shore, the wood, and a lighthouse in the haze."""
    sky('dalkey_view', .30, 90, .75, back=.85, sat=.75); r = random.Random(5); rock = kit('coast_rocks_05')[0]; big = put(rock, (.9, 4.6, -.95), (0, 0, 40), 1.3); bpy.context.view_layer.update(); inv = big.matrix_world.inverted(); hit = max((big.matrix_world @ big.ray_cast(inv @ V(x, y, 9), inv.to_3x3() @ V(0, 0, -1))[1] for x in np.linspace(.3, 1.6, 9) for y in np.linspace(3.8, 5.4, 9)), key=lambda q: q.z - .25 * abs(q.x - .95)); print('stands on', hit, flush=True); hx, hy, hz = hit; put(rock, (-3.6, 6.6, -1.8), (0, 0, 160), 1.5); put(rock, (4.6, 7.4, -2.0), (0, 0, 250), 1.6); sea(9000, .5, -14); friends.palette('ali').update(ease=.024, legroom=.034, grow=.022, leggrow=.030, bend=.9, legbend=.9, leash=.045)  # seen whole from behind, so the clothes need air
    friends.palette('ali').update(long=.490, waist=.532, hem=1.0, back=True, legroom=.014, leggrow=.012, legbend=.9, grow=.022, bend=.6, leash=.024)   # seen whole and from behind: the knitted band lies outside the trousers, the cloth hangs straighter
    friend('ali', {**LEAN(4, 0, 0), 'thigh_L': (-12, 0, 0), 'shin_L': (16, 0, 0), 'thigh_R': (0, 0, 2), 'spine__006': (-4, 14, 3)}, {}, at=(hx, hy, hz + .012), turn_z=192, hands={'R': ((hx + .262, hy - .01, hz + .930), (.0, .10, -1), (.95, -.2, 0), (hx + .42, hy + .22, hz + 1.2)), 'L': ((hx - .268, hy - .04, hz + .938), (.0, .10, -1), (-.95, -.2, 0), (hx - .42, hy + .22, hz + 1.2))}, grip={'R': RELAX, 'L': RELAX}, below=True)
    hill(r); lighthouse((62, 400, -9), 40); camera((-1.7, -3.2, hz + 1.75), (.2, 12, hz + 1.55), 30, 5.6, (hx, hy, hz + 1)); haze((0, 330, 20), (1400, 640, 90), .0030, (.80, .85, .90))
def hill(r):
    """The wooded headland the lighthouse stands behind."""
    rows = []; n = 90; xs = np.linspace(-60, 420, n)
    for t in np.linspace(0, 1, 26): y = 330 + 170 * t; h = (26 * np.sin(np.clip((xs - 60) / 300, 0, 1) * 1.57) + 5 * np.sin(xs * .05) + 3 * np.sin(xs * .13 + t * 5)) * np.sin(min(1, t * 1.5) * 1.57) * np.clip((xs - 30) / 60, 0, 1) - 19 + 9 * t * np.clip((xs - 10) / 60, 0, 1); rows.append(np.c_[xs, np.full(n, y) + 10 * np.sin(xs * .04), h])
    loft('Hill', rows, simple('HillSoil', (.05, .055, .04), .95), False, False, 0); from mathutils.bvhtree import BVHTree; V_ = np.concatenate(rows); T = BVHTree.FromPolygons([tuple(v) for v in V_], [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(25) for j in range(n - 1)]); t = kit('fir_sapling_medium', ('_b_', '_c_'))
    for _ in range(1500):
        x, y = r.uniform(95, 415), r.uniform(333, 495); h = T.ray_cast(V(x, y, 200), V(0, 0, -1))[0]
        if h and h.z > -9 and math.hypot(x - 62, y - 400) > 26: put(r.choice(t), (x, y, h.z - .4), (0, 0, r.uniform(0, 360)), r.uniform(1.2, 2.1))
SHOTS = {k: v for k, v in list(globals().items()) if k[0] == 's' and k[1:3].isdigit()}
def main():
    global S
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]; opt = lambda k, d: a[a.index('--' + k) + 1] if '--' + k in a else d
    for k in [x for x in a if x in SHOTS]:
        friends._pal.clear(); person._mask.clear(); wild._lib.clear(); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = 24; SHOTS[k](); r = S.render; r.engine = 'CYCLES'; w, h = map(int, opt('size', '1600x670').split('x')); r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; c = S.cycles; c.samples = int(opt('samples', 64)); c.use_adaptive_sampling = True; c.adaptive_threshold = .015; c.use_denoising = True; c.denoising_prefilter = 'ACCURATE'; c.max_bounces = 10; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 4; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = opt('depth', '8'); r.filepath = os.path.join(opt('out', '/tmp/film/shots'), k + opt('tag', '') + '.png'); r.use_persistent_data = False; q = opt('border', ''); r.use_border = r.use_crop_to_border = bool(q); (r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y) = map(float, q.split(',')) if q else (0, 1, 0, 1); bpy.ops.render.render(write_still=True); print('done', k, flush=True)
if __name__ == '__main__': main()
