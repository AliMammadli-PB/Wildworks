"""The small high-winged plane, whole and in service, its cabin, the parachutes. Own work, no real maker's name."""
from friends import *
def pic(): return bpy.context.scene
def simple(name, rgb, rough=.5, metal_=0., coat=0., glow=None, trans=0.):
    m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal_; b.inputs['Coat Weight'].default_value = coat; b.inputs['Transmission Weight'].default_value = trans
    if glow: b.inputs['Emission Color'].default_value = (*glow[:3], 1); b.inputs['Emission Strength'].default_value = glow[3]
    return m
def loft(name, rows, look, closed=True, caps=True, level=1):
    n = len(rows[0]); f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n if closed else n - 1)]
    if caps: f += [tuple(reversed(range(n))), tuple(range((len(rows) - 1) * n, len(rows) * n))]
    m = D.meshes.new(name); m.from_pydata(np.concatenate(rows).tolist(), [], f); m.shade_smooth(); o = D.objects.new(name, m); pic().collection.objects.link(o); m.materials.append(look)
    if level: s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = level
    return o
def foil(c, t): x = (1 - np.cos(np.linspace(0, 2 * np.pi, 41)[:-1])) / 2; y = 5 * t * (.2969 * np.sqrt(x) - .126 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4); s = np.where(np.arange(40) < 20, 1, -1); return np.c_[x * c, y * s * c + .02 * c * np.sin(x * 3.14)]
def disc():
    """The turning propeller."""
    o = whirl(((.03, .055), (.25, .060), (.60, .036), (.98, .008))); o.location = (0, -2.72, 1.04); o.rotation_euler = (math.pi / 2, 0, 0); m = D.materials.new('Disc'); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; N.clear(); c = N.new('ShaderNodeTexCoord');
    def ramp(x_, a0, a1, b0, b1): k = N.new('ShaderNodeMapRange'); k.interpolation_type = 'SMOOTHSTEP'; k.inputs[1].default_value, k.inputs[2].default_value, k.inputs[3].default_value, k.inputs[4].default_value = a0, a1, b0, b1; L(x_, k.inputs[0]); return k.outputs[0]
    def M(op, a, b=0.):
        k = N.new('ShaderNodeMath'); k.operation = op
        for i_, x_ in enumerate((a, b)): L(x_, k.inputs[i_]) if not isinstance(x_, (int, float)) else setattr(k.inputs[i_], 'default_value', x_)
        return k.outputs[0]
    far = N.new('ShaderNodeVectorMath'); far.operation = 'LENGTH'; L(c.outputs['Object'], far.inputs[0]); s = N.new('ShaderNodeSeparateXYZ'); L(c.outputs['Object'], s.inputs[0]); wide = M('DIVIDE', M('ABSOLUTE', s.outputs[1]), M('ADD', M('MULTIPLY', far.outputs['Value'], .10), .055))
    r = N.new('ShaderNodeMath'); r.operation = 'MULTIPLY'; L(M('ADD', ramp(wide, .15, 1.6, .15, 0.), .030), r.inputs[0]); L(ramp(far.outputs['Value'], .80, .985, 1., .0), r.inputs[1])   # two thin straight blades, soft at their edges, in a disc one hardly sees
    a_, b_, x, q = N.new('ShaderNodeBsdfTransparent'), N.new('ShaderNodeBsdfDiffuse'), N.new('ShaderNodeMixShader'), N.new('ShaderNodeOutputMaterial'); b_.inputs[0].default_value = (.02, .02, .02, 1); L(r.outputs[0], x.inputs[0]); L(a_.outputs[0], x.inputs[1]); L(b_.outputs[0], x.inputs[2]); L(x.outputs[0], q.inputs[0]); o.data.materials.append(m); return o
def wheel(x, y, z, r, rubber, alu): bpy.ops.mesh.primitive_torus_add(major_radius=r * .70, minor_radius=r * .30, major_segments=48, minor_segments=16, location=(x, y, z), rotation=(0, math.pi / 2, 0)); bpy.context.object.data.materials.append(rubber); bpy.context.object.data.shade_smooth(); bpy.ops.mesh.primitive_cylinder_add(radius=r * .45, depth=r * .4, vertices=40, location=(x, y, z), rotation=(0, math.pi / 2, 0)); bpy.context.object.data.materials.append(alu)
def lens_(p, r, glow, on): bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=p); bpy.context.object.data.materials.append(simple('Lamp', glow[:3], .2, glow=(*glow[:3], glow[3] if on else 0))); bpy.context.object.data.shade_smooth()
def whirl(rings, n=96):
    """What the turning blades leave in the air: (radius, half depth) from the hub to the tip, so that it does not vanish when seen from the side."""
    v = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), side * h) for side in (1, -1) for r, h in rings for i in range(n)]; k = len(rings); f = []
    for side in (0, 1):
        for j in range(k - 1):
            for i in range(n): a, b = (side * k + j) * n + i, (side * k + j) * n + (i + 1) % n; q = (a, a + n, b + n, b); f.append(q if side == 0 else q[::-1])
    m = D.meshes.new('Disc'); m.from_pydata(v, [], f); o = D.objects.new('Disc', m); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; m.shade_smooth(); return o
def clouds(z0, z1, size, cell, cover=.5, dense=.02, seed=0., heads=0.):
    """A sea of cloud: a volume between two heights. `heads`: how strongly small round heads swell out of the heaps, as in a cauliflower."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, (z0 + z1 + .45 * (z1 - z0)) / 2)); o = bpy.context.object; o.scale = (size, size, 1.45 * (z1 - z0)); o.name = 'Clouds'; m = D.materials.new('Clouds'); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links.new; N.clear(); g = N.new('ShaderNodeNewGeometry'); s = N.new('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], s.inputs[0])
    def M(op, a, b=None):
        k = N.new('ShaderNodeMath'); k.operation = op
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): k.inputs[i].default_value = x
            else: L(x, k.inputs[i])
        return k.outputs[0]
    def noise(scale, detail, flat=1.): n = N.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['W'].default_value = seed; n.inputs['Scale'].default_value = 1 / scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = .58; v = N.new('ShaderNodeMapping'); v.inputs['Scale'].default_value = (1, 1, flat); L(g.outputs['Position'], v.inputs[0]); L(v.outputs[0], n.inputs[0]); return n.outputs[0]
    h = M('DIVIDE', M('SUBTRACT', s.outputs[2], z0), z1 - z0); big = noise(cell, 2, .6); fine = noise(cell * .22, 3 if heads else 6); top = M('ADD', M('MULTIPLY', M('SUBTRACT', big, .5), 3.0), cover); d = M('ADD', M('SUBTRACT', top, h), M('MULTIPLY', M('SUBTRACT', fine, .5), .75))
    if heads:
        w = N.new('ShaderNodeTexVoronoi'); w.voronoi_dimensions = '3D'; w.inputs['Scale'].default_value = 1 / (cell * .17); w.inputs['Detail'].default_value = 1.; w.inputs['Roughness'].default_value = .45; w.inputs['Lacunarity'].default_value = 2.7; bend = N.new('ShaderNodeVectorMath'); bend.operation = 'ADD'; k = N.new('ShaderNodeCombineXYZ'); p = M('MULTIPLY', fine, cell * .16); [L(p, k.inputs[i]) for i in range(3)]; go = N.new('ShaderNodeMapping'); L(g.outputs['Position'], go.inputs[0]); L(go.outputs[0], bend.inputs[0]); L(k.outputs[0], bend.inputs[1]); L(bend.outputs[0], w.inputs['Vector']); d = M('ADD', d, M('MULTIPLY', M('SUBTRACT', .74, w.outputs['Distance']), heads))
        # soft at the rim, so that no hard crumbs come loose; the bottom third is filled, so that no hole goes through
        q = N.new('ShaderNodeMapRange'); q.interpolation_type = 'SMOOTHSTEP'; q.inputs[1].default_value, q.inputs[2].default_value = .06, .38; L(d, q.inputs[0]); d = M('MULTIPLY', M('MAXIMUM', q.outputs[0], M('MINIMUM', M('MAXIMUM', M('MULTIPLY', M('SUBTRACT', .37, h), 1.6), 0.), 1.)), dense)
    else: d = M('MULTIPLY', M('MINIMUM', M('MAXIMUM', M('MULTIPLY', d, 6.), 0.), 1.), dense)
    v = N.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value = (.95, .96, 1, 1); v.inputs['Anisotropy'].default_value = .35; L(d, v.inputs['Density']); q = N.new('ShaderNodeOutputMaterial'); L(v.outputs[0], q.inputs['Volume']); o.data.materials.append(m); return o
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
    t = np.linspace(0, np.pi, 40); new.append(cord('Band', np.c_[np.cos(t) * .112, np.full(40, .070), 1.735 + np.sin(t) * .118], .0055, bl)); q = np.array([[.115, .055, 1.685], [.110, .0, 1.648], [.088, -.036, 1.622], [.060, -.052, 1.612]]); u = np.linspace(0, 1, 20); new.append(cord('Boom', np.stack([np.interp(u, np.linspace(0, 1, 4), q[:, i]) for i in range(3)], 1), .0022, al)); bpy.ops.mesh.primitive_uv_sphere_add(radius=.010, location=(.056, -.053, 1.611)); o = bpy.context.object; o.scale.x = 1.5; o.data.materials.append(soft); new.append(o)
    for o in new: o.matrix_world = M @ o.matrix_world; o.name = 'Headset'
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
