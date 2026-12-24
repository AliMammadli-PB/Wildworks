"""The small high-winged plane, whole and in service, its cabin, the parachutes. Own work, no real maker's name."""
from friends import *
def pic(): return bpy.context.scene
def simple(name, rgb, rough=.5, metal_=0., coat=0., glow=None, trans=0.):
    m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal_; b.inputs['Coat Weight'].default_value = coat; b.inputs['Transmission Weight'].default_value = trans
    if glow: b.inputs['Emission Color'].default_value = (*glow[:3], 1); b.inputs['Emission Strength'].default_value = glow[3]
    return m
def paint(name, base, band, line):
    """White lacquer with a coloured band along the hull, faint panel seams, rivets, soot and dirt."""
    m = D.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; b = N['Principled BSDF']; c = N.new('ShaderNodeTexCoord'); s = N.new('ShaderNodeSeparateXYZ'); L(c.outputs['Object'], s.inputs[0])
    def M(op, a, b_=None, clamp=False):
        k = N.new('ShaderNodeMath'); k.operation = op; k.use_clamp = clamp
        for i, x in enumerate((a, b_)):
            if x is None: continue
            if isinstance(x, (int, float)): k.inputs[i].default_value = x
            else: L(x, k.inputs[i])
        return k.outputs[0]
    def mix(f, a, b_): k = N.new('ShaderNodeMix'); k.data_type = 'RGBA'; L(f, k.inputs[0]); [L(x, k.inputs[i]) if not isinstance(x, tuple) else setattr(k.inputs[i], 'default_value', (*x, 1)) for i, x in ((6, a), (7, b_))]; return k.outputs[2]
    zc = M('ADD', s.outputs[2], M('MULTIPLY', s.outputs[1], -.035)) if line is not None else None; col = base
    if line is not None:
        f = M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', zc, line)), .085); col = mix(f, base, band); f2 = M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', zc, line - .125)), .016); col = mix(f2, col, band)
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.; n.inputs['Detail'].default_value = 9; n.inputs['Roughness'].default_value = .7; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.2, .5, 2.2); L(c.outputs['Object'], mp.inputs[0]); L(mp.outputs[0], n.inputs[0]); d = M('MULTIPLY', M('SUBTRACT', n.outputs[0], .5), 1.6, True); col = mix(d, col, (.17, .15, .12)); L(col, b.inputs['Base Color'])
    seams = None
    for ax, step in ((1, .62), (2, .38)): p = M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('DIVIDE', s.outputs[ax], step)), .5)); k = M('LESS_THAN', p, .006 / step * .5); seams = k if seams is None else M('MAXIMUM', seams, k)
    u = N.new('ShaderNodeBump'); u.invert = True; u.inputs['Strength'].default_value = .5; u.inputs['Distance'].default_value = .003; L(seams, u.inputs['Height']); L(u.outputs[0], b.inputs['Normal']); r = N.new('ShaderNodeMapRange'); r.inputs[3].default_value, r.inputs[4].default_value = .22, .55; L(n.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Roughness']); b.inputs['Coat Weight'].default_value = .4; return m
def loft(name, rows, look, closed=True, caps=True, level=1):
    n = len(rows[0]); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n if closed else n - 1)]
    if caps: f += [tuple(reversed(range(n))), tuple(range((len(rows) - 1) * n, len(rows) * n))]
    m = D.meshes.new(name); m.from_pydata(np.concatenate(rows).tolist(), [], f); m.shade_smooth(); o = D.objects.new(name, m); pic().collection.objects.link(o); m.materials.append(look)
    if level: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = level
    return o
def foil(c, t): x = (1 - np.cos(np.linspace(0, 2 * np.pi, 41)[:-1])) / 2; y = 5 * t * (.2969 * np.sqrt(x) - .126 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4); s = np.where(np.arange(40) < 20, 1, -1); return np.c_[x * c, y * s * c + .02 * c * np.sin(x * 3.14)]
HULL = [(-2.62, .30, .30, 1.02), (-2.55, .40, .37, 1.02), (-2.35, .48, .43, 1.02), (-1.75, .53, .47, 1.03), (-1.30, .55, .52, 1.07), (-1.05, .56, .60, 1.13), (-.60, .57, .74, 1.24), (-.25, .57, .78, 1.27), (.60, .57, .78, 1.27), (1.10, .55, .72, 1.25), (1.70, .46, .56, 1.21), (2.6, .32, .38, 1.21), (3.6, .19, .25, 1.24), (4.6, .09, .15, 1.28), (4.95, .05, .10, 1.29)]   # y, half width, half height, middle
def ring_at(y, w, h, z, n=48): a = np.linspace(0, 2 * np.pi, n, endpoint=False); p = 2.7; c, s = np.cos(a), np.sin(a); return np.c_[np.sign(c) * abs(c) ** (2 / p) * w, np.full(n, y), z + np.sign(s) * abs(s) ** (2 / p) * h]
def plane(at=(0, 0, 0), turn=(0, 0, 0), spin=True, lights=True, crew=True):
    """The whole plane, its nose to -y."""
    old = set(D.objects); white = paint('PlanePaint', (.72, .71, .67), (.03, .13, .36), 1.12); wingp = paint('WingPaint', (.72, .71, .67), (.03, .13, .36), None); red = simple('Trim', (.03, .13, .36), .35, 0, .4); dark = simple('Dark', (.012, .012, .013), .55); alu = metal('Alu', (.62, .62, .61), .32); rubber = simple('Tyre', (.015, .015, .016), .8); glass = D.materials.new('Pane'); glass.use_nodes = True; g = glass.node_tree.nodes['Principled BSDF']; g.inputs['Base Color'].default_value = (.03, .035, .04, 1); g.inputs['Roughness'].default_value = .04; g.inputs['Alpha'].default_value = .55; g.inputs['Coat Weight'].default_value = 1
    hull = loft('Hull', [ring_at(*r) for r in HULL], white, level=2)
    for s in (-1, 1):   # wing, strut, wheel, tail plane
        rows = []
        for t in np.linspace(0, 1, 13): c = 1.62 - .48 * max(0, t - .45) / .55; tip = math.sqrt(max(0, 1 - max(0, (t - .94) / .061) ** 2)); f = foil(c * (.35 + .65 * tip), .135 * (.25 + .75 * tip)); rows.append(np.c_[np.full(40, s * (.0 + 5.4 * t)), f[:, 0] - .62 + (1 - tip) * .4, f[:, 1] + 2.02 + 5.4 * t * .026])
        loft('Wing', rows, wingp); tail = [np.c_[np.full(40, s * 1.75 * t), foil(.95 - .32 * t, .09)[:, 0] + 3.95 + .18 * t, foil(.95 - .32 * t, .09)[:, 1] + 1.36] for t in np.linspace(0, 1, 5)]; loft('Tail', tail, wingp)
        a, b_ = np.array([s * .52, -.25, .62]), np.array([s * 2.75, -.12, 2.03]); d = b_ - a; loft('Strut', [np.c_[np.full(40, 0), foil(.13, .28) - [.06, 0]] @ np.eye(3) + a + d * t for t in np.linspace(0, 1, 6)], white); cord('Leg', np.array([[s * (.40 + .72 * t), .12, .62 - .42 * t ** 1.4] for t in np.linspace(0, 1, 10)]), .032, white)
        for x, r, y, z in ((s * 1.16, .22, .12, .22),): wheel(x, y, z, r, rubber, alu)
        fair = [np.c_[(foil(.68, .30)[:, 1] * k + s * 1.16)[:, None] * [1], foil(.68, .3)[:, 0:1] * .98 - .18, np.full((40, 1), h)] for k, h in ((.6, .42), (1, .36), (1.05, .28), (1, .20))]; loft('Spat', fair, white)
        lens_(np.array([s * 5.375, -.28, 2.165]), .035, (.02, 1, .15, 60) if s < 0 else (1, .03, .015, 60), lights)
    fin = [np.c_[foil(1.25 - .55 * t, .09)[:, 1:2], foil(1.25 - .55 * t, .09)[:, 0:1] + 3.62 + .72 * t, np.full((40, 1), 1.38 + 1.32 * t)] for t in np.linspace(0, 1, 6)]; loft('Fin', fin, red); wheel(0, -2.05, .20, .19, rubber, alu); cord('NoseLeg', np.array([[0, -2.05, .2], [0, -2.0, .75]]), .034, alu)
    # glass: strips laid over the hull
    def pane(y0, y1, a0, a1, name='Pane', out=.006, n=18):
        rows = []
        for y in np.linspace(y0, y1, n): i = np.clip(np.searchsorted([r[0] for r in HULL], y) - 1, 0, len(HULL) - 2); u = (y - HULL[i][0]) / (HULL[i + 1][0] - HULL[i][0]); u = u * u * (3 - 2 * u); w, h, z = [HULL[i][k] + (HULL[i + 1][k] - HULL[i][k]) * u for k in (1, 2, 3)]; a = np.radians(np.linspace(a0, a1, 24)); p = 2.7; c, s = np.cos(a), np.sin(a); rows.append(np.c_[np.sign(c) * abs(c) ** (2 / p) * (w + out), np.full(24, y), z + np.sign(s) * abs(s) ** (2 / p) * (h + out)])
        return loft(name, rows, glass, False, False)
    pane(-1.28, -.64, 24, 156, 'Windscreen', .010); [pane(y0, y1, a0, a1) for y0, y1 in ((-.55, .12), (.20, .82), (.92, 1.42)) for a0, a1 in ((12, 52), (128, 168))]
    sp = [np.c_[np.cos(np.linspace(0, 6.283, 33)[:-1]) * r, np.full(32, y), np.sin(np.linspace(0, 6.283, 33)[:-1]) * r + 1.04] for y, r in ((-2.60, .17), (-2.72, .16), (-2.84, .12), (-2.93, .06), (-2.96, .01))]; loft('Spinner', sp, red)
    for s in (-1, 1): bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(s * .24, -2.56, 1.10)); o = bpy.context.object; o.scale = (.10, .045, .065); o.data.materials.append(dark); o.data.shade_smooth()
    if spin:
        bpy.ops.mesh.primitive_circle_add(vertices=96, radius=.98, fill_type='TRIFAN', location=(0, -2.72, 1.04), rotation=(math.pi / 2, 0, 0)); o = bpy.context.object; o.name = 'Disc'; m = D.materials.new('Disc'); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; N.clear(); c = N.new('ShaderNodeTexCoord'); v = N.new('ShaderNodeTexGradient'); v.gradient_type = 'RADIAL'; L(c.outputs['Object'], v.inputs[0]); w = N.new('ShaderNodeMath'); w.operation = 'PINGPONG'; w.inputs[1].default_value = .25; L(v.outputs[0], w.inputs[0]); r = N.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = .0, .25, .28, .04; L(w.outputs[0], r.inputs[0]); a_, b_, x, q = N.new('ShaderNodeBsdfTransparent'), N.new('ShaderNodeBsdfDiffuse'), N.new('ShaderNodeMixShader'), N.new('ShaderNodeOutputMaterial'); b_.inputs[0].default_value = (.05, .05, .05, 1); L(r.outputs[0], x.inputs[0]); L(a_.outputs[0], x.inputs[1]); L(b_.outputs[0], x.inputs[2]); L(x.outputs[0], q.inputs[0]); o.data.materials.append(m)
    else:
        for k in (0, 1): loft('Blade', [(np.c_[foil(.17 * math.sin(.45 + 2.3 * t), .12) - [.07, 0], np.full(40, 0)] @ np.array(Matrix.Rotation(1.1 - .7 * t, 3, 'Z')).T + [0, 0, .08 + .92 * t]) @ np.array(Matrix.Rotation(k * math.pi + .5, 3, 'Y')).T + [0, -2.74, 1.04] for t in np.linspace(0, 1, 9)], dark)
    lens_(np.array([0, 4.9, 2.695]), .03, (1, .05, .02, 90), lights); lens_(np.array([0, -2.60, .86]), .05, (1, .93, .8, 250 if lights else 0), lights)
    if crew:
        for x, y in ((-.24, -.35), (.24, -.35), (-.2, .55)): bpy.ops.mesh.primitive_uv_sphere_add(radius=.115, location=(x, y, 1.62)); o = bpy.context.object; o.scale = (.9, 1, 1.2); o.data.materials.append(dark); bpy.ops.mesh.primitive_uv_sphere_add(radius=.24, location=(x, y + .03, 1.25)); bpy.context.object.data.materials.append(dark)
    e = D.objects.new('Plane', None); pic().collection.objects.link(e)
    for o in set(D.objects) - old - {e}:
        if o.parent is None: o.parent = e
    e.location = at; e.rotation_euler = [math.radians(v) for v in turn]; return e
def wheel(x, y, z, r, rubber, alu): bpy.ops.mesh.primitive_torus_add(major_radius=r * .70, minor_radius=r * .30, major_segments=48, minor_segments=16, location=(x, y, z), rotation=(0, math.pi / 2, 0)); bpy.context.object.data.materials.append(rubber); bpy.context.object.data.shade_smooth(); bpy.ops.mesh.primitive_cylinder_add(radius=r * .45, depth=r * .4, vertices=40, location=(x, y, z), rotation=(0, math.pi / 2, 0)); bpy.context.object.data.materials.append(alu)
def lens_(p, r, glow, on): bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=p); bpy.context.object.data.materials.append(simple('Lamp', glow[:3], .2, glow=(*glow[:3], glow[3] if on else 0))); bpy.context.object.data.shade_smooth()
def clouds(z0, z1, size, cell, cover=.5, dense=.02, seed=0.):
    """A sea of cloud: a volume between two heights."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, (z0 + z1 + .45 * (z1 - z0)) / 2)); o = bpy.context.object; o.scale = (size, size, 1.45 * (z1 - z0)); o.name = 'Clouds'; m = D.materials.new('Clouds'); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; N.clear(); g = N.new('ShaderNodeNewGeometry'); s = N.new('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], s.inputs[0])
    def M(op, a, b=None):
        k = N.new('ShaderNodeMath'); k.operation = op
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): k.inputs[i].default_value = x
            else: L(x, k.inputs[i])
        return k.outputs[0]
    def noise(scale, detail, flat=1.): n = N.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['W'].default_value = seed; n.inputs['Scale'].default_value = 1 / scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = .58; v = N.new('ShaderNodeMapping'); v.inputs['Scale'].default_value = (1, 1, flat); L(g.outputs['Position'], v.inputs[0]); L(v.outputs[0], n.inputs[0]); return n.outputs[0]
    h = M('DIVIDE', M('SUBTRACT', s.outputs[2], z0), z1 - z0); big = noise(cell, 2, .6); fine = noise(cell * .22, 6); top = M('ADD', M('MULTIPLY', M('SUBTRACT', big, .5), 3.0), cover); d = M('ADD', M('SUBTRACT', top, h), M('MULTIPLY', M('SUBTRACT', fine, .5), .75)); d = M('MULTIPLY', M('MINIMUM', M('MAXIMUM', M('MULTIPLY', d, 6.), 0.), 1.), dense); v = N.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value = (.95, .96, 1, 1); v.inputs['Anisotropy'].default_value = .35; L(d, v.inputs['Density']); q = N.new('ShaderNodeOutputMaterial'); L(v.outputs[0], q.inputs['Volume']); o.data.materials.append(m); return o
def sea(size=30000, wave=1., z=0.):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z)); o = bpy.context.object; m = D.materials.new('Sea'); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (.004, .012, .018, 1); b.inputs['Roughness'].default_value = .09; b.inputs['IOR'].default_value = 1.33; g = N.new('ShaderNodeNewGeometry'); last = None
    for sc, d, st in ((.012, 3, 9.), (.07, 4, 1.8), (.5, 5, .28)): n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = d; v = N.new('ShaderNodeMapping'); v.inputs['Scale'].default_value = (.45, 1, 1); L(g.outputs['Position'], v.inputs[0]); L(v.outputs[0], n.inputs[0]); u = N.new('ShaderNodeBump'); u.inputs['Distance'].default_value = st * wave; u.inputs['Strength'].default_value = .6; L(n.outputs[0], u.inputs['Height']); L(last.outputs[0], u.inputs['Normal']) if last else None; last = u
    L(last.outputs[0], b.inputs['Normal']); o.data.materials.append(m); return o
def harness(who, c, a, look, steel, pack):
    """Parachute straps that lie on the clothes, with a chest strap, buckles, and the pack on the back."""
    B = a.data.bones; neck = np.array(B['spine.004'].head_local); low = c.rest[:, 2].min() + .05 if who != 'nigar' else .92; out = []
    for s in (-1, 1):
        x = s * .088; path = [(x * (1.25 - .25 * t), -.4, low + (neck[2] - .055 - low) * t) for t in np.linspace(0, 1, 26)] + [(x, y, neck[2] + .10) for y in np.linspace(neck[1] - .055, neck[1] + .045, 9)] + [(x, .6, neck[2] - .05 - (neck[2] - .10 - low) * t) for t in np.linspace(0, 1, 16)]; Q = []
        for i, (px, py, pz) in enumerate(path): k = (c.nr[:, 1] < -.15) if i < 26 else (c.nr[:, 2] > .3) if i < 35 else (c.nr[:, 1] > .15); r = c.rest[k]; d = (r[:, 0] - px) ** 2 + ((r[:, 2] - pz) ** 2 if i < 26 or i >= 35 else (r[:, 1] - py) ** 2); Q.append(r[np.argmin(d)])
        p, n = c.at(np.array(Q)); band(p, n, .021, look, .010); q = 13; buckle(p[q] + n[q] * .013, p[q + 1] - p[q - 1], n[q], .030, .024, steel)
    q = c.front(np.linspace(-.095, .095, 16), np.full(16, neck[2] - .185)); p, n = c.at(q); band(p, n, .014, look, .014); buckle(p[8] + n[8] * .018, p[9] - p[7], n[8], .022, .026, steel)
    b = a.pose.bones['spine.003']; M = b.matrix @ b.bone.matrix_local.inverted(); back = c.rest[(c.nr[:, 1] > .3) & (abs(c.rest[:, 0]) < .1) & (abs(c.rest[:, 2] - neck[2] + .22) < .08)][:, 1].max(); bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.name = 'ChutePack'; o.scale = (.30, .13, .40); bpy.ops.object.transform_apply(scale=True); m = o.modifiers.new('b', 'BEVEL'); m.width = .045; m.segments = 5; o.data.materials.append(pack); o.data.shade_smooth(); o.matrix_world = M @ Matrix.Translation((0, back + .045, neck[2] - .20)); return out
def band(p, n, w, look, out=.008):
    for _ in range(5): p = np.r_[p[:1], (p[:-2] + p[2:]) * .25 + p[1:-1] * .5, p[-1:]]; n = unit(np.r_[n[:1], (n[:-2] + n[2:]) * .25 + n[1:-1] * .5, n[-1:]])
    up = unit(np.gradient(p, axis=0)); side = unit(np.cross(n, up)); return sheet('Strap', [p + side * w * k + n * out for k in (-1, -.5, 0, .5, 1)], look, .0024, 1, False)
def buckle(p, up, n, w, h, steel): up = unit(up); n = unit(n - up * (n @ up)); s = np.cross(n, up); q = [p + s * a * w + up * b * h for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]; [cord('Buckle', np.array([q[i], q[i + 1]]), .0030, steel) for i in range(4)]; cord('Buckle', np.array([p - s * w, p + s * w]), .0026, steel)
def headset(e, c=(.03, .03, .032)):
    """Ear cups, band and microphone, on the head of a posed friend."""
    a = D.objects[e['bones']]; b = a.pose.bones['spine.006']; M = e.matrix_world @ b.matrix @ b.bone.matrix_local.inverted(); bl = simple('Shell', c, .35, 0, .3); soft = simple('Cushion', (.02, .02, .02), .7); al = metal('Band', (.4, .4, .4), .3); new = []
    for s in (-1, 1):
        for r, d, x, m in ((.036, .030, .102, bl), (.040, .016, .086, soft)): bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, vertices=40, location=(s * x, .070, 1.700), rotation=(0, math.pi / 2, 0)); o = bpy.context.object; o.scale.x = 1.25; o.data.materials.append(m); o.data.shade_smooth(); k = o.modifiers.new('b', 'BEVEL'); k.width = .007; k.segments = 4; new.append(o)
    t = np.linspace(0, np.pi, 40); new.append(cord('Band', np.c_[np.cos(t) * .112, np.full(40, .070), 1.735 + np.sin(t) * .118], .0055, bl)); q = np.array([[.115, .055, 1.685], [.112, .0, 1.655], [.085, -.045, 1.640], [.045, -.062, 1.640]]); u = np.linspace(0, 1, 20); new.append(cord('Boom', np.stack([np.interp(u, np.linspace(0, 1, 4), q[:, i]) for i in range(3)], 1), .0022, al)); bpy.ops.mesh.primitive_uv_sphere_add(radius=.010, location=(.040, -.062, 1.640)); o = bpy.context.object; o.scale.x = 1.5; o.data.materials.append(soft); new.append(o)
    for o in new: o.matrix_world = M @ o.matrix_world
def dial(p, r, look, tick, needle, ang, face):
    """One round instrument that looks to `face`."""
    F = Vector(face).to_track_quat('Z', 'Y').to_matrix().to_4x4(); F.translation = p; old = set(D.objects); bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=r * .09, major_segments=48, minor_segments=10); bpy.context.object.data.materials.append(look); bpy.ops.mesh.primitive_circle_add(vertices=48, radius=r, fill_type='NGON', location=(0, 0, -.004)); bpy.context.object.data.materials.append(simple('DialFace', (.006, .006, .007), .4))
    for i in range(12): t = i / 12 * 5.2 - 1.0; cord('Tick', np.array([[math.cos(t) * r * .74, math.sin(t) * r * .74, 0], [math.cos(t) * r * .90, math.sin(t) * r * .90, 0]]), r * (.022 if i % 3 else .034), tick)
    cord('Needle', np.array([[0, 0, .002], [math.cos(ang) * r * .72, math.sin(ang) * r * .72, .002]]), r * .028, needle)
    for o in set(D.objects) - old: o.matrix_world = F @ o.matrix_world
def cabin(front=True, door=False, glow=1.):
    """The inside of the plane round the seats: ribs, lining, windows, seat backs. Heads are near z 1.3, the nose is to -y."""
    lining = simple('Lining', (.10, .095, .085), .75); rib = simple('Rib', (.045, .045, .043), .5, .3); seat = cloth_look('Seat', 'hessian_230', (.045, .038, .032), .12, 1.5, .4)
    for s in (-1, 1):
        if not (door and s < 0): loft('Side', [np.array([[s * .60, y, z] for y in np.linspace(-1.0, 1.9, 8)]) for z in (.2, .6, 1.02)], lining, False, False, 0)
        for y in (-.62, .22, .95, 1.6): loft('Pillar', [np.array([[s * (.61 - .16 * t ** 2), y + dy, 1.0 + .62 * t] for dy in (-.035, .035)]) + [0, -.28 * t if y < -.5 else 0, 0] for t in np.linspace(0, 1, 7)], rib, False, False, 1)
        cord('Sill', np.array([[s * .60, y, 1.03] for y in np.linspace(-1., 1.9, 10)]), .018, rib)
    loft('Roof', [np.array([[x, y, 1.62 + .06 * (1 - (x / .5) ** 2)] for y in np.linspace(-.85, 1.9, 9)]) for x in np.linspace(-.5, .5, 9)], lining, False, False, 1); loft('Back', [np.array([[x, 1.9, z] for x in np.linspace(-.6, .6, 6)]) for z in (.2, 1., 1.7)], lining, False, False, 0)
    for x, y in ((-.27, .22), (.27, .22), (0, 1.12)):
        for w, h, d, z in ((.44, .62, .10, .82), (.25, .17, .08, 1.245)): bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y + .02, z)); o = bpy.context.object; o.scale = (w, d, h); bpy.ops.object.transform_apply(scale=True); k = o.modifiers.new('b', 'BEVEL'); k.width = .04; k.segments = 5; o.data.materials.append(seat); r = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); r.data.foreach_set('vector', [c for v in o.data.vertices for c in v.co]); o.data.shade_smooth()
def goose(at, turn, frame, scale=1.):
    old = set(D.objects); bpy.ops.import_scene.gltf(filepath=GOOSE); new = [o for o in D.objects if o not in old]; arm = next(o for o in new if o.type == 'ARMATURE'); act = next(x for x in D.actions if x.name.startswith('WingBeat')); d = arm.animation_data_create()
    for t in list(d.nla_tracks): d.nla_tracks.remove(t)
    d.action = act; lo, hi = act.frame_range; S = pic(); S.frame_set(int(lo + (hi - lo) * frame)); bpy.context.view_layer.update(); pose = {b.name: b.matrix_basis.copy() for b in arm.pose.bones}; d.action = None
    for b in arm.pose.bones: b.matrix_basis = pose[b.name]
    e = D.objects.new('Goose', None); S.collection.objects.link(e)
    for o in new:
        if o.parent is None: o.parent = e
        if o.name.startswith('Icosphere'): o.hide_render = True
    e.location = at; e.rotation_euler = [math.radians(v) for v in turn]; e.scale = [scale] * 3; return e
GOOSE = os.environ.get('WWGOOSE', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../Art/film/Goose.glb'))
def canopy(top, r, rgb, hang, lamp_rgb, watt, look='Canopy', gores=24):
    """An open parachute: bellied gores with a scalloped hem, lit through, and its lines down to the two risers at `hang`."""
    top, hang = np.array(top, float), np.array(hang, float); m = D.materials.new(look); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; N.clear(); a, b, x, q = N.new('ShaderNodeBsdfDiffuse'), N.new('ShaderNodeBsdfTranslucent'), N.new('ShaderNodeMixShader'), N.new('ShaderNodeOutputMaterial'); a.inputs[0].default_value = b.inputs[0].default_value = (*rgb, 1); x.inputs[0].default_value = .55; w = N.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 5; u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .5; u.inputs['Distance'].default_value = .06; L(w.outputs[0], u.inputs['Height']); L(u.outputs[0], a.inputs['Normal']); L(u.outputs[0], b.inputs['Normal']); L(a.outputs[0], x.inputs[1]); L(b.outputs[0], x.inputs[2]); L(x.outputs[0], q.inputs[0]); n = gores * 8; ang = np.linspace(0, 2 * np.pi, n, endpoint=False); g = abs(np.sin(ang * gores / 2)); rows = []
    for s in np.linspace(.07, 1, 22): f = s * 1.72; R = r * np.sin(min(f, 1.5708)) * (1 - .09 * max(0, f - 1.35) / .37); z = r * .62 * (np.cos(f) - 1); belly = 1 + .055 * g * s; rows.append(np.c_[np.cos(ang) * R * belly, np.sin(ang) * R * belly, np.full(n, z) + g * .035 * r * s ** 6])
    o = loft(look, [k + top for k in rows], m, True, False, 1); line = simple('Lines', (.5, .5, .48), .6); hem = rows[-1] + top
    for i in range(gores): p = hem[(i * 8) % n]; e = hang + np.array([.11 * (1 if math.cos(ang[(i * 8) % n]) > 0 else -1), 0, .42]); cord('Line', np.stack([p + (e - p) * k - np.array([0, 0, .02 * r * math.sin(k * 3.14)]) for k in np.linspace(0, 1, 8)]), .0045, line)
    if watt: l = D.lights.new('ChuteLamp', 'POINT'); l.energy = watt; l.color = lamp_rgb; l.shadow_soft_size = .05; k = D.objects.new('ChuteLamp', l); pic().collection.objects.link(k); k.location = top - [0, 0, .62 * r + .5]   # the lamp hangs under the cloth: it lights the canopy, not the one below
    return o
