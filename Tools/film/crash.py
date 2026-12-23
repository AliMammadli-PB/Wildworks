# What 0.9.1 changes in the crash: other lengths, the red button, the hole in the chart, the feather on the glass, the name on the wreck, the blue cup. Read by prologue.py.
SECONDS.update({2: 5, 3: 4, 4: 8, 5: 8, 7: 3, 8: 3.5, 9: 3.5, 10: 5, 11: 3.5, 12: 4, 13: 3.5, 14: 6, 15: 3.5, 16: 2, 17: 3, 18: 4, 19: 3, 20: 2})   # 19 is 4b, 20 is 16b
STORY = ROOT / 'Art/film/cache/story'   # small things of the story, from Art/blender/story.py: the game has the same
def story_thing(name, at=(0, 0, 0), turn=0., parent=None):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(STORY / f'{name}.glb')); new = [o for o in bpy.data.objects if o not in old]; e = empty(name, parent); e.location = at; e.rotation_quaternion = Euler((0, 0, turn)).to_quaternion()
    for o in new: o.parent = o.parent or e
    return e
def thumb_on(b, k, at, way, back, grip=.15, turns=6):   # the tip of the thumb there: where the hand has to go for it
    tip = Vector(at)
    for _ in range(turns):
        b.hand(k, tip, way, back, grip); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); a = b.arm.evaluated_get(dg); m = (b.parent.matrix_world.inverted() if b.parent else Matrix()) @ a.matrix_world; now = m @ a.pose.bones['finger1-3.' + k].tail; tip += (Vector(at) - now)
    return tip
def scratched():   # QAYIT cut into the paint with something sharp
    im = Image.new('RGBA', (900, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = np.random.default_rng(4); L = {'Q': [((.5, 0), (.1, .25), (.1, .75), (.5, 1), (.9, .75), (.9, .25), (.5, 0)), ((.6, .7), (1., 1.08))], 'A': [((0, 1), (.5, 0), (1, 1)), ((.2, .65), (.8, .62))], 'Y': [((0, 0), (.5, .5), (1, 0)), ((.5, .5), (.48, 1))], 'I': [((.2, 0), (.8, 0)), ((.5, 0), (.5, 1)), ((.15, 1), (.85, 1))], 'T': [((0, 0), (1, .02)), ((.5, 0), (.52, 1))]}
    for i, c in enumerate('QAYIT'):
        for line_ in L[c]:
            for again in range(3): q = [(60 + 165 * i + 112 * x + r.normal(0, 3), 60 + 170 * y + r.normal(0, 3)) for x, y in line_]; d.line(q, (226, 220, 196, 250), int(r.uniform(5, 11)), None); d.line([(x + 4, y + 5) for x, y in q], (20, 22, 16, 130), 4)
    return im
def worn_red():
    im = rough_paper(512, 512, (168, 26, 18), .10, 21, .2).convert('RGB'); a = np.asarray(im).astype(np.float32); Y, X = np.mgrid[0:512, 0:512]; r = np.random.default_rng(2); n = np.asarray(Image.fromarray((r.random((14, 14)) * 255).astype(np.uint8)).resize((512, 512), Image.BICUBIC), np.float32) / 255; k = np.clip((1.05 - np.hypot(X - 270, Y - 240) / 190 + (n - .5) * .9) * 4, 0, 1)[..., None]; return Image.fromarray((a * (1 - k) + np.array([150, 140, 120], np.float32) * k).astype(np.uint8))
def red_button(r):
    """In place of the knob of the old frames: a round red button, its paint worn through by one thumb; QAYIT scratched below"""
    q = PARTS[r.name]; q['Receiver_Knob'].hide_render = True; ax = Matrix.Rotation(math.pi / 2, 3, 'Y'); c = Vector((.0172, .0, -.018)); mesh('ButtonRing', *shifted(lathe([(.0125, 0), (.0125, .0035), (.0108, .0045), (.0100, .0010)], 48), c, ax), paint('Steel', (.42, .41, .39), .33, 1.), parent=r); b = empty('Button', r); b.location = c; mesh('ButtonSide', *shifted(lathe([(.0096, 0), (.0096, .0048), (.0088, .0056)], 48), (0, 0, 0), ax), paint('ButtonRed', (.36, .02, .012), .38), parent=b)
    v = [(.0056 + .0004 * (1 - (k / 5) ** 2), .0088 * k / 5 * math.cos(6.28318 * i / 40), .0088 * k / 5 * math.sin(6.28318 * i / 40)) for k in range(6) for i in range(40)]; f = [(k * 40 + i, k * 40 + (i + 1) % 40, (k + 1) * 40 + (i + 1) % 40, (k + 1) * 40 + i) for k in range(5) for i in range(40)]; o = mesh('ButtonTop', v, f, picture_on('ButtonTop', kept('button', worn_red), .42), parent=b); uv = o.data.uv_layers.new().data
    for p in o.data.polygons:
        for l in p.loop_indices: w = o.data.vertices[o.data.loops[l].vertex_index].co; uv[l].uv = (.5 + w.y / .0180, .5 + w.z / .0180)
    s = sheet('Scratched', .040, .0133, picture_on('Scratched', kept('scratched', scratched), .5, alpha=True), r, 2); s.location = (.0176, 0, -.044); s.rotation_quaternion = Euler((math.pi / 2, 0, math.pi / 2)).to_quaternion(); return b, c
def s02():
    """His thumb frozen on the red button; the voice turned down; the receiver to his chest; an orange glove that comes near and goes back"""
    light(SUN_AIR); e = plane(); g = window(e, (.10, .75, 1.15), (-.32, .2, .72), 20); you = Body('YouWork', e, True); you.root.location = Vector(SEAT['You']) + Vector((.06, .02, .02)); n = Body('Nigar', e); n.root.location = SEAT['Nigar']; n.bend('spine02', (0, 0, 1), -.35); n.pose(Sit=1); L = camera(70, 2.8); r, k_, nd = receiver(e); btn, c = red_button(r); island(8); sea(); clouds(n=160); you.curl('R', .75, .35); you.curl('L', .6, .45); you.pose(Sit=1); n.curl('R', .3, .25); n.pose(Sit=1)
    turn_ = Euler((0, -.62, math.pi)).to_quaternion(); hold_ = Vector((-.30, .215, .70)); m0 = Matrix.LocRotScale(hold_, turn_, None); way, back = turn_ @ Vector((-.12, -.90, .42)), turn_ @ Vector((-.95, .20, -.10)); press = m0 @ (c + Vector((.0125, .0015, .001))); bpy.context.view_layer.update(); tip = thumb_on(you, 'R', press, way, back) - hold_; tl = Vector((.02, -.060, .085))
    def go(t, f):
        T = -142 + t; put_plane(e, T, .10 * wobble(3, t, .5), .01 * wobble(4, t)); d = shake(t, .0011); to_chest = ease((t - 2.9) / .8); loose = ease((t - 1.75) / .3); q = Euler((0, mix(-.62, -1.05, to_chest), math.pi)).to_quaternion(); r.location = hold_ + d + Vector((-.05, .01, -.20)) * to_chest; r.rotation_quaternion = q; dq = q @ turn_.inverted(); btn.location = c - Vector((.0012 * (1 - loose), 0, 0)); nd.rotation_quaternion = Euler((.35 + .12 * wobble(7, t, 3) - .55 * ease((t - 2.2) / .5), 0, 0)).to_quaternion()
        w = you.hand('R', r.location + dq @ (tip + Vector((-.012, 0, .010)) * loose), dq @ way, dq @ back, .15); near = 0.; tw = ease((t - 2.15) / .5); u = you.hand('L', r.location + dq @ (turn_ @ tl) + Vector((-.02, .22, -.34)) * (1 - near), dq @ (turn_ @ Vector((-.35, -.85, -.10 - .3 * tw))), dq @ (turn_ @ Vector((.15, .3, .9))), .15); come = ease((t - 3.2) / .55) * (1 - ease((t - 4.15) / .6)); nh = n.hand('R', Vector((.16, .12, .60)).lerp(Vector((-.265, .175, .745)), come), (-.90, .22, .05), (.05, -.2, .9), .155)
        at = e.matrix_basis @ (Vector((-.585, .235, 1.035)) + .4 * d); to = e.matrix_basis @ (hold_ + Vector((.0, -.004, -.02)) + Vector((.05, -.01, .02)) * to_chest); look(at, to, 0, .25, t, 11); L.data.dof.focus_distance = (to - at).length; g.location = Vector(g['at']) + Vector((.22 * wobble(6, t, .5), 0, .05 * wobble(5, t, .5))); return [e, r, nd, btn, w, u, nh, g]
    return go
def hole_picture():
    im = Image.new('RGBA', (512, 512), (0, 0, 0, 0)); r = np.random.default_rng(6); d = ImageDraw.Draw(im); a = np.linspace(0, 2 * math.pi, 40)[:-1]
    d.ellipse((96, 96, 416, 416), (60, 58, 60, 60)); im = im.filter(ImageFilter.GaussianBlur(22)); d = ImageDraw.Draw(im)
    for _ in range(150): p = r.normal(256, 34, 2); q = r.uniform(3, 8); d.ellipse((p[0] - q, p[1] - q, p[0] + q, p[1] + q), (40, 40, 46, 200))
    out = [(256 + (66 + r.uniform(-14, 20)) * math.cos(t), 256 + (60 + r.uniform(-14, 20)) * math.sin(t)) for t in a]; d.polygon(out, (225, 218, 198, 255)); inn = [(256 + (46 + r.uniform(-12, 12)) * math.cos(t), 256 + (42 + r.uniform(-12, 12)) * math.sin(t)) for t in a]; d.polygon(inn, (14, 11, 9, 255))
    for t in r.uniform(0, 6.28, 5): d.line([(256 + q * math.cos(t + .2 * math.sin(q / 20)), 256 + q * math.sin(t + .2 * math.sin(q / 20))) for q in range(50, 128, 8)], (30, 26, 22, 220), 5)
    return im
def s19():
    """4b. One spot of the chart, tapped through by the pencil"""
    light(SUN_AIR); e = plane(); g = window(e, (.35, -.72, 1.12), (.55, -.25, .55), 22); r = Body('Rauf', e); r.root.location = SEAT['Rauf']; r.curl('R', .62, .45); r.curl('L', .4, .3); r.pose(Sit=1); c = chart(e); p = pencil_(); p.parent = e; island(8); sea(); L = camera(85, 3.5); Q = Euler((-.10, -.42, -.10)).to_quaternion() @ Euler((0, 0, -math.pi / 2)).to_quaternion(); base = Vector((.62, -.26, .590)); spot_ = Vector((.028, -.022)); h = lambda x, y: .018 * math.sin(6.2 * x / .48 + 2 * y / .34) + .012 * abs(math.sin(9.42 * (x / .48 + .5)))
    hole = sheet('Hole', .024, .024, picture_on('Hole', kept('hole', hole_picture), .85, alpha=True), c, 8, lambda a, b: h(a + spot_.x, b + spot_.y) + .0006); hole.location = (spot_.x, spot_.y, 0); black = Vector((spot_.x, spot_.y, h(*spot_)))
    def go(t, f):
        put_plane(e, -62 + t, .05 * wobble(3, t, .5), .01 * wobble(4, t)); d = shake(t, .0014); c.location = base + d; c.rotation_quaternion = Q; tap = sum(math.exp(-((t - q) / .055) ** 2) for q in (.35, .80, 1.25)); away = ease((t - 1.55) / .55); at_ = c.location + Q @ (black + Vector((0, 0, -.004 * tap + .011 * (1 - tap)))) + (Vector((-.03, -.07, .05))) * away; out = [e, c] + writes(r, 'R', p, at_, (-.20, -.80, .56), .122, (.50, .78, -.36), (-.30, -.15, .9)); out.append(r.hand('L', c.location + Q @ Vector((-.20, -.05, .012)), (.80, -.30, -.30), (.1, .3, .9), .15))
        to = e.matrix_basis @ (c.location + Q @ black); at = e.matrix_basis @ (Vector((.36, .0, 1.01)) + .3 * d); look(at, to, 0, .3, t, 41); L.data.dof.focus_distance = (at - to).length; g.location = Vector(g['at']) + Vector((.2 * wobble(6, t, .5), 0, 0)); return out + [g]
    return go
_s07 = s07
def s07():
    """The old frames, one second longer, and a white feather that stays on the glass after the third blow"""
    step = _s07(); e = next(o for o in bpy.data.objects if o.name in PARTS and 'Plane_ScreenWhole' in PARTS[o.name]); o = PARTS[e.name]['Plane_ScreenWhole']; bpy.context.view_layer.update(); m = e.matrix_world.inverted() @ o.matrix_world; q = m.inverted(); a = Vector((1.9, .13, 1.42)); d = (Vector((.90, .13, 1.08)) - a).normalized(); ok, p, n, _ = o.ray_cast(q @ a, (q.to_3x3() @ d).normalized()); p = m @ p if ok else Vector((.95, .13, 1.08)); n = (m.to_3x3() @ n).normalized() if ok else Vector((.6, 0, .8)); n = n if n.x > 0 else -n; fe = feathers(1, 77, e)[0][0]; size = .13 / max(fe.dimensions); fe.rotation_mode = 'QUATERNION'; flat = n.to_track_quat('Z', 'Y')
    def go(t, f):
        out = step(t, f); q = ease((t - 1.42) / .10); fe.location = (p + n * .006).lerp(p + Vector((1.6, .2, .25)), 1 - q); fe.rotation_quaternion = flat @ Euler((.05 * wobble(5, t, 9), .10 * wobble(6, t, 11) * q, .7 + 3 * (1 - q))).to_quaternion(); fe.scale = [size if t > 1.38 else 1e-4] * 3; return out + [fe]
    return go
def rust_blot():   # where the paint of the last letter has gone
    r = np.random.default_rng(9); n = sum(np.asarray(Image.fromarray((r.random((k, k)) * 255).astype(np.uint8)).resize((512, 512), Image.BICUBIC), np.float32) / 255 * w for k, w in ((5, .5), (16, .3), (60, .2))); Y, X = np.mgrid[0:512, 0:512]; k = np.clip((1.0 - np.hypot((X - 256) / 205., (Y - 256) / 225.) + (n - .5) * 1.5) * 9, 0, 1); a = np.zeros((512, 512, 4), np.float32); a[..., :3] = np.array([74, 40, 25]) * (.55 + .9 * n[..., None]); a[..., 3] = 255 * k; return Image.fromarray(a.clip(0, 255).astype(np.uint8))
def beach(far=70., z=0.):   # wet sand with ripples, the sea's edge behind
    n = 180; g = np.linspace(-1, 1, n); xs = [math.copysign(abs(u) ** 1.8, u) * far for u in g]; h = lambda x, y: z + .22 * math.sin(x / 5.3 + 1.1) * math.sin(y / 4.1) + .05 * math.sin(x / 1.1 + .7 * math.sin(y / 2.)) - .012 * max(0, y - 8) + .035 * math.sin(5.2 * y + 1.3 * math.sin(x / 1.7) + .8 * x); v = [(x, y, h(x, y)) for x in xs for y in xs]; f = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(n - 1) for j in range(n - 1)]; m = paint('WetSand', (.30, .235, .165), .7); t = m.node_tree; no = t.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 1.4; no.inputs['Detail'].default_value = 10; ge = t.nodes.new('ShaderNodeNewGeometry'); ra = t.nodes.new('ShaderNodeValToRGB'); t.links.new(ge.outputs['Position'], no.inputs['Vector']); ra.color_ramp.elements[0].color = (.17, .13, .09, 1); ra.color_ramp.elements[1].color = (.40, .32, .23, 1); t.links.new(no.outputs[0], ra.inputs[0]); t.links.new(ra.outputs[0], t.nodes['Principled BSDF'].inputs['Base Color']); b = t.nodes.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .05; b.inputs['Strength'].default_value = .5; t.links.new(no.outputs[0], b.inputs['Height']); t.links.new(b.outputs[0], t.nodes['Principled BSDF'].inputs['Normal'])
    return mesh('Beach', v, f, m), h
def s09():
    """The plane glides over without a sound, small and high, a thin grey trail behind it; before us the bow of the old ship: SEVİ, and half of an L"""
    light(SUN_AIR, 4.4); b_, _ = beach(); o = mesh('Sea', [(-30000, 11, -.12), (30000, 11, -.12), (30000, 30000, -.12), (-30000, 30000, -.12)], [(0, 1, 2, 3)]); m = paint('SeaFar', (.02, .05, .06), .14); t = m.node_tree; no = t.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = .5; no.inputs['Detail'].default_value = 7; ge = t.nodes.new('ShaderNodeNewGeometry'); t.links.new(ge.outputs['Position'], no.inputs['Vector']); bu = t.nodes.new('ShaderNodeBump'); bu.inputs['Distance'].default_value = .5; bu.inputs['Strength'].default_value = .5; t.links.new(no.outputs[0], bu.inputs['Height']); t.links.new(bu.outputs[0], t.nodes['Principled BSDF'].inputs['Normal']); air(m); o.data.materials.append(m)
    bow = story_thing('WreckBow', (0, 0, .2)); bow.rotation_quaternion = Euler((math.radians(-8), math.radians(-4), 0)).to_quaternion(); st = story_thing('WreckStern', (-4.5, 1.5, -.3), -.227); br = story_thing('ShipBridge', (-4.5, 1.5, -.3), -.227); st.rotation_quaternion = br.rotation_quaternion = Euler((math.radians(13), math.radians(-2), -.227)).to_quaternion(); bpy.context.view_layer.update()
    hull = max((q for q in bow.children_recursive if q.type == 'MESH'), key=lambda q: q.dimensions.x); q = hull.matrix_world.inverted() @ bow.matrix_world; side = (q.to_3x3() @ Vector((0, 1, 0))).normalized()
    def on(x, z): ok, p, _, _ = hull.ray_cast(q @ Vector((x, -9, z)), side); return q.inverted() @ p if ok else None
    top = next(z for z in np.arange(10., 3., -.05) if on(16.4, z) and on(16.4, z).y < -.5); x0, z0 = BLOT[0], top - BLOT[1]; pts = [[on(x0 + BLOT[2] * i / 12, z0 + 1.1 * (j / 12 - .5)) for i in range(13)] for j in range(13)]; v = [tuple(p + Vector((0, -.012, 0))) for r_ in pts for p in r_]; s = mesh('Blot', v, [(j * 13 + i, j * 13 + i + 1, j * 13 + i + 14, j * 13 + i + 13) for j in range(12) for i in range(12)], picture_on('Blot', kept('blot', rust_blot), .95, alpha=True), True, bow); uv = s.data.uv_layers.new().data
    for p in s.data.polygons:
        for l in p.loop_indices: k = s.data.loops[l].vertex_index; uv[l].uv = (k % 13 / 12, k // 13 / 12)
    e = plane('Holed', prop='dead'); sm = smoke(e); L = camera(28, 8.); way = Vector((.93, .20, -.09)); a = Vector((-62, 62, 64))
    def go(t, f):
        where = lambda q: a + way * 34. * q; e.location = where(t); e.rotation_quaternion = Euler((-.10 + .05 * wobble(3, t, .5), .09, math.atan2(way.y, way.x))).to_quaternion(); out = [e]
        for k, o in enumerate(sm): q = k * .024; o.location = where(t - q) + Vector((0, 0, .1 + .5 * q)) + Vector((-1.2, -.5, 0)) * q - 2 * Vector((.97, .2, 0)); o.scale = [.38 + q * .7] * 3; out.append(o)
        at = Vector((9.5 + .5 * ease(t / 3.5), -23.5, 1.55)); look(at, Vector((8.6, 0, mix(7.9, 7.2, ease(t / 3.5)))), 0, .15, t, 18); L.data.dof.focus_distance = 22.; return out
    return go
BLOT = (15.86, 2.32, .62)   # where the L begins to fail: along the ship, below its rail; and how broad
def s20():
    """16b. For a breath he hangs under the crowns: a blue cup in the grass beside an old hearth"""
    light(SUN, 5.); x, y = 60., 116.; g = land(x, y); at0 = Vector((x, -y, g)); trees = firs((x - 40, y - 40, x + 40, y + 40), 1.1, (x, y, 9.)); island(1, (-20, -20, 200, 210), 'Near'); L = camera(125, 5.6); r = random.Random(12); H_ = lambda a, b: land(a, -b); low = lambda a, b, up=0.: Vector((a, b, H_(a, b) + up)); stones = paint('HearthStone', (.085, .08, .072), .95); parts = []
    for k in range(11): a = 6.283 * k / 11 + r.uniform(-.12, .12); p = low(at0.x + .46 * math.cos(a), at0.y + .46 * math.sin(a), .04); q = r.uniform(.08, .13); v, f_ = ball(tuple(p), q, (r.uniform(.9, 1.3), r.uniform(.8, 1.2), .72), 9); parts.append(([(u[0] + .02 * math.sin(30 * u[1] + k), u[1] + .02 * math.sin(28 * u[2] + k), u[2] + .012 * math.sin(33 * u[0])) for u in v], f_))
    mesh('Hearth', *join(parts), stones); mesh('Ash', *join([ball(tuple(low(at0.x + r.gauss(0, .12), at0.y + r.gauss(0, .12), .0)), r.uniform(.08, .16), (1, 1, .22), 8) for _ in range(9)]), paint('Ash', (.055, .052, .05), 1.)); mesh('Char', *join([tube([low(at0.x + .30 * math.cos(a), at0.y + .30 * math.sin(a), .05), low(at0.x - .12 * math.cos(a + .3), at0.y - .12 * math.sin(a + .3), .07)], [.028, .02], 7) for a in (.4, 2.2, 4.3)]), paint('Charred', (.018, .016, .015), .8))
    bl = [[], [], []]   # fresh, yellowed, dead: blades that bend over, in tufts
    tufts = [(r.uniform(0, 6.283), .60 + abs(r.gauss(0, 1.6))) for _ in range(900)]
    for a0, d0 in tufts:
        tall, kind = r.uniform(.6, 1.25), r.random()
        for _ in range(15):
            b = Vector((at0.x + d0 * math.cos(a0) + r.gauss(0, .045), at0.y + d0 * math.sin(a0) + r.gauss(0, .045), 0))
            if (b - Vector((at0.x + .74, at0.y - .10, 0))).length < .10 or (b - Vector((at0.x, at0.y, 0))).length < .50: continue
            h, a = r.uniform(.07, .22) * tall, r.uniform(0, 6.283); out = Vector((math.cos(a), math.sin(a), 0)) * r.uniform(.2, 1.) * h; u = Vector((-math.sin(a), math.cos(a), 0)) * r.uniform(.0018, .0034); z = H_(b.x, b.y) - .02; up_ = Vector((b.x, b.y, z)); mid = up_ + out * .32 + Vector((0, 0, h * .62)); tip = up_ + out + Vector((0, 0, h * r.uniform(.70, 1.)))
            bl[0 if kind < .55 else 1 if kind < .82 else 2].append(([tuple(q) for q in (up_ - u, up_ + u, mid + u * .8, mid - u * .8, tip)], [(0, 1, 2, 3), (3, 2, 4)]))
    [mesh('Grass' + n_, *join(g_), paint('GrassBlade' + n_, c_, .55, through=.35)) for n_, g_, c_ in zip(('Fresh', 'Pale', 'Dead'), bl, ((.060, .105, .028), (.130, .135, .045), (.190, .150, .080)))]; cup = story_thing('BlueCup', low(at0.x + .74, at0.y - .10, .035), 2.1); cup.rotation_quaternion = Euler((.32, .18, 2.1)).to_quaternion(); eye = at0 + Vector((6.6, -5.6, 7.4))
    br = []
    for k in range(8): fr = .20 + .05 * k; w_ = (at0 - eye).normalized(); s_ = w_.cross(Vector((0, 0, 1))).normalized(); a_ = (.15, 2.9, 3.4, -.35, .5, 2.6, 3.8, 6.0)[k]; c_ = eye.lerp(at0, fr) + (s_ * math.cos(a_) * 1.35 + w_.cross(s_) * math.sin(a_)) * (11 * fr * .25 + .40); d = Vector((r.gauss(0, 1), r.gauss(0, 1), -.2)).normalized(); br += [tube([c_ - d * .7, c_, c_ + d * .7], [.014, .009, .003], 5)] + [([c_ + d * u, c_ + d * u + Vector((r.gauss(0, .10), r.gauss(0, .10), -.05)), c_ + d * (u + .04)], [(0, 1, 2)]) for u in [r.uniform(-.65, .65) for _ in range(60)]]
    mesh('NearBoughs', *join(br), paint('Fir', (.022, .040, .018), .85))
    def go(t, f):
        sway = Vector((.25 * math.sin(2.4 * t), .18 * math.sin(2.1 * t + 1), .06 * math.sin(6 * t) * math.exp(-t))); drop = 4.9 * max(0, t - 1.72) ** 2 * 6; at = eye + sway - Vector((0, 0, drop)); to = cup.location.lerp(at0, .35) + Vector((.0, 0, .05)); look(at, to + Vector((0, 0, .6 * ease((.35 - t) / .35))), .04 * math.sin(2.4 * t), .5, t, 42, 1.6); L.data.dof.focus_distance = (at - to).length; return [cam]
    return go
SHOTS.update({n: globals()[f's{n:02d}'] for n in (2, 7, 9, 19, 20)}); EXPOSE.update({19: .5, 20: .95})
SECONDS[21] = 5; EXPOSE[21] = .35
def s21():
    """The three of them, seen from the instruments: Nigar at the yoke, Rauf beside her with the chart, Əli behind between them"""
    light(SUN_AIR); e = plane(); n, r = seated(e, 'Nigar', 'Rauf'); y = Body('You', e); y.root.location = Vector(SEAT['You']) + Vector((.06, -.16, 0)); r.root.location.z -= .035; L = camera(34, 6.3); L.data.clip_start = .80; [setattr(o, 'hide_render', True) for k, o in PARTS[e.name].items() if k.startswith('Plane_Screen')]; clouds(z=780, n=300, box_=(-9000, -2600, -900, 1500)); c = chart(e); c.location = (.60, -.30, .60); c.rotation_quaternion = Euler((.0, -.50, -math.pi / 2)).to_quaternion(); n.curl('L', .75, .5); n.curl('R', .75, .5); r.curl('L', .22, .1); r.curl('R', .22, .1); y.curl('L', .30, .15); y.curl('R', .34, .15); r.rider.mood = n.rider.mood = y.rider.mood = .12
    for at, to, w in (((.95, .62, 1.30), (.45, .28, 1.05), 3.2), ((.95, -.62, 1.30), (.45, -.28, 1.05), 5.), ((.10, -.10, 1.36), (-.55, .16, 1.0), 11.)): window(e, at, to, w)
    def go(t, f):
        T = -80. + t; put_plane(e, T, .03 * wobble(3, t, .3), .01 * wobble(4, t, .3)); d = shake(t, .003); a = ease((t - .9) / .7) * (1 - ease((t - 3.3) / .7)); b = ease((t - 1.5) / .7) * (1 - ease((t - 3.9) / .7)); g = ease((t - 2.4) / .9)
        n.bend('head', (0, 0, 1), -.62 * a); n.bend('neck01', (0, 0, 1), -.16 * a); r.bend('head', (0, 0, 1), .60 * b); r.bend('neck01', (0, 1, 0), .22 * (1 - b)); y.bend('head', (0, 0, 1), .75 * (1 - g) - .15 * g); y.bend('spine03', (0, 1, 0), .10 + .06 * g); n.pose(f, Fly=1); r.pose(f, Sit=1); y.pose(f, Sit=1)
        n.rider.tell(f, (-.30 * ease((t - .7) / .25) * (1 - ease((t - 1.7) / .3)) + .25 * ease((t - 3.2) / .25) * (1 - ease((t - 4.1) / .3)), -.05)); r.rider.tell(f, (.30 * ease((t - 1.3) / .25) * (1 - ease((t - 2.3) / .3)), -.30 * (1 - b))); y.rider.tell(f, (.18 * (1 - g), 0))
        knees = [y.hand(k, y.root.location + Vector((.34, c * .105, .125)), (.95, -c * .22, -.18), (-.1, c * .1, 1), .15) for k, c in (('L', 1), ('R', -1))]
        w = [*knees, *steer(n, Vector((0, .012 * math.sin(t * 1.4), 0))), *hold(r, c)]; m = e.matrix_basis; at = m @ (Vector((mix(1.52, 1.46, ease(t / 5)), -.13, 1.14)) + d); look(at, m @ Vector((-.30, .045, .84)), .02 * wobble(8, t, .4), .12, t, 61); L.data.dof.focus_distance = 1.0; return [e, n.root, r.root, y.root, *w]
    return go
SHOTS[21] = s21
SECONDS[22] = 4; EXPOSE[22] = .35
def s22():
    """Əli from near, under the torn cloth: fists on the risers, a look up at the tear, then down"""
    light(SUN_AIR, 4.); island(4); sea(); rivers(); firs(much=.6); L = camera(42, 5.); T0 = 45.; c = canopy('Torn'); y = Body('You'); b2 = canopy('Blue'); r = Body('Rauf'); y.rider.bare = r.rider.bare = True; y.rider.mood = r.rider.mood = .75; away = B(who_at('You', T0))
    def go(t, f):
        T = T0 + t; hang(c, y.root, 'You', T, f, 6, 11); e = c.rotation_quaternion.to_euler(); e.z = -1.42 + .10 * wobble(5, t, .4); q = e.to_quaternion(); c.rotation_quaternion = y.root.rotation_quaternion = q; p = c.location.copy(); hang(b2, r.root, 'Rauf', T, f, 5, 13); b2.location = r.root.location = p + Euler((0, 0, -1.42)).to_matrix() @ Vector((-46 - 1.5 * t, 17, 7 - .5 * t))
        up = ease((t - .5) / .6) * (1 - ease((t - 1.9) / .6)); down = ease((t - 2.1) / .7); y.bend('head', (0, 1, 0), -.42 * up + .30 * down); y.bend('neck01', (0, 1, 0), -.16 * up + .10 * down); y.rider.tell(f, (.10 * down, .28 * up - .22 * down)); w = []
        for b in (y, r): w += riser_grip(b); b.pose(f, Hang=1)
        m = Euler((0, 0, -1.42)).to_matrix(); at = p + m @ Vector((mix(1.95, 1.70, ease(t / 4)), mix(-.95, -.70, ease(t / 4)), .62)); look(at, p + m @ Vector((0, .05, .66)), 0, .35, t, 62); L.data.dof.focus_distance = (at - p).length - .1; return [c, y.root, b2, r.root, *w]
    return go
SHOTS[22] = s22
