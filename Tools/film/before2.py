# The rest of the time before the flight: over the light table, the phone, the jacket, the hangar, the runway, the last of the land. Read by prologue.py.
def strip(name, a, b, w, mat, h=0.):   # a flat line whose origin is where it begins, along its X
    a, b = Vector(a), Vector(b); d = b - a; o = mesh(name, *box(0, d.length, -w / 2, w / 2, 0, .0002), mat, False); o.location = a + Vector((0, 0, h)); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = d.to_track_quat('X', 'Z'); return o
def pencil_(rgb=(.42, .06, .035)):   # its point is the origin, it stands along +Z
    e = empty('PencilP'); w = paint('PencilWood', (.62, .42, .24), .7); mesh('Lead', *lathe([(.0001, 0), (.0011, .004)], 12), paint('Graphite', (.05, .05, .055), .35), parent=e); mesh('Cone', *lathe([(.0011, .004), (.0036, .020)], 6), w, False, e); mesh('Shaft', *lathe([(.0037, .020), (.0037, .158), (.0002, .158)], 6), paint('PencilRed', rgb, .3), False, e); mesh('Cap', *lathe([(.0039, .150), (.0040, .162), (.0030, .168), (.0002, .169)], 16), paint('Gilt', (.62, .40, .13), .28, 1.), parent=e); return e
def writes(b, k, pen, at, lean=(.28, -.42, .86), grip=.125, way=(-.45, .80, -.40), back=(.35, .1, .9)):   # a hand that holds a pencil whose point is at `at`
    if b.rider and 200 <= NOW % 1000 < 300: b.rider.grasp[k] = pen; at = Vector(at); near = NEAR_PEN
    else: near = Vector()
    up = Vector(lean).normalized(); pen.location = at; pen.rotation_quaternion = up.to_track_quat('Z', 'Y'); return [pen, b.hand(k, Vector(at) + up * .034 + Vector((.004, .0, .004)) + near, way, back, grip)]
NEAR_PEN = Vector((.010, .030, .012))   # the hand itself a little nearer, so that three fingers can close on the pen
def s110():
    """From each of the three places a pencil line runs out to sea; between them a small triangle stays"""
    got = light_table(True, 3, False, 14.); L = camera(60, 4.); ink = paint('GraphiteLine', (.045, .045, .05), .55); lines = []
    for k in range(3): a, b = line_from(k); a, b = on_chart(a / (W_, H_), .0085), on_chart(b / (W_, H_), .0085); lines.append((a, b, strip(f'Line{k}', a, b, .0015, ink)))
    r = beside('Rauf', .05, TABLE.y - .54, math.pi / 2, .40); r.curl('R', .62, .45); r.curl('L', .3, .3); r.pose(Stand=1); p = pencil_(); begin = (.25, 1.65, 3.05); took = 1.05
    def go(t, f):
        out = []; k = max(0, sum(t >= b - .18 for b in begin) - 1); q = [min(1, max(0, (t - b) / took)) for b in begin]; q = [u * u * (3 - 2 * u) for u in q]
        for u, (a, b, o) in zip(q, lines): o.scale = (max(u, 1e-4), 1, 1); out.append(o)
        a, b, _ = lines[k]; now = a.lerp(b, q[k]); nxt = begin[k + 1] if k < 2 else 9; go_ = ease((t - begin[k] - took - .03) / max(.05, nxt - .18 - begin[k] - took)) if k < 2 and t > begin[k] + took else 0
        if go_: now = now.lerp(lines[k + 1][0], go_) + Vector((0, 0, .045 * math.sin(math.pi * go_)))
        away = ease((t - 4.25) / .6); now = now + Vector((.10, -.16, .05)) * away; out += writes(r, 'R', p, now); out.append(r.hand('L', TABLE + Vector((-.33, -.20, .012)), (.25, .93, -.22), (-.15, .2, 1), .165))
        m = on_chart(MEET); see = Vector((mix(now.x, m.x, .35), mix(now.y, m.y, .35), 0)).lerp(m, away); see = Vector((mix(-.10, .14, ease(t / 4.2)), mix(-.50, m.y, ease(t / 4.2)), 0)).lerp(see, .45); d = mix(.80, .50, ease((t - 2.8) / 2.)); L.data.dof.focus_distance = d
        look(Vector((see.x, see.y + .16 * d, TABLE.z + d)), Vector((see.x, see.y, TABLE.z)), 0, 0, t, 21); cam.rotation_quaternion = Euler((-math.atan(.16), 0, 0)).to_quaternion(); return out
    return go
def lay_old():   # the old chart that comes under the new one; the new one lets it through where nothing is printed on it
    got = light_table(True, 0, True, 12.); m = got['chart'].data.materials[0]; m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .66; got['chart'].visible_shadow = False
    old = sheet('OldChart', .50, .35, picture_on('OldChart', kept('old', old_chart), .8, through=.6), None, 40, lambda a, b: .0012 * math.sin(11 * a) * math.sin(8 * b) + .0008); return got, old, on_chart(MEET, -.0008)
def s111():
    """YEDDİ DİŞ comes through under the water"""
    got, old, rest = lay_old(); L = camera(70, 4.); r = beside('Rauf', .72, TABLE.y - .02, math.pi, .30); r.curl('R', .3, .25); r.curl('L', .3, .25); r.pose(Stand=1); got['chart'].location = TABLE + Vector((0, 0, .0016)); got['pencil'].location.z += .002
    def go(t, f):
        s = ease((t - .25) / 2.3); old.location = rest + Vector((.44 * (1 - s), .015 * (1 - s), .012 * math.sin(math.pi * s) * (1 - s))); old.rotation_quaternion = Euler((0, 0, -.07 * (1 - s))).to_quaternion(); g = old.location; let = ease((t - 2.8) / .8); out = [old]
        out.append(r.hand('L', g + Vector((.235, -.10, .010)) + Vector((.16, -.02, .05)) * let, (-.95, .10, -.20), (.0, -.1, 1), .165)); out.append(r.hand('R', g + Vector((.235, .11, .010)) + Vector((.16, .02, .05)) * let, (-.95, -.10, -.20), (.0, .1, 1), .165))
        d = mix(.74, .56, ease(t / 5.6)); c = rest + Vector((mix(.05, 0, ease(t / 3)), -.012, 0)); look(Vector((c.x, c.y - .10 * d, TABLE.z + d)), c, 0, .10, t, 22); L.data.dof.focus_distance = d; return out
    return go
def s112():
    """Small print in the margin: a mining area, taken out of the civil chart"""
    got, old, rest = lay_old(); old.location = rest; got['chart'].location = TABLE + Vector((0, 0, .0016)); got['pencil'].location.z += .002; L = camera(100, 5.6); a = on_chart((MEET[0] - .110, MEET[1] + .1435), .004)
    def go(t, f):
        x = mix(.030, .115, t / 3.5); to = a + Vector((x, .004, 0)); at = to + Vector((.02, -.20, .24)); look(at, to, 0, .06, t, 23); L.data.dof.focus_distance = (at - to).length; return [cam]
    return go

# ---- the phone and the note
def phone(at, turn=0.):   # a plain phone on its back; its loudspeaker is on
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (720, 1480), (9, 14, 18)); d = ImageDraw.Draw(im); d.ellipse((260, 250, 460, 450), (46, 62, 70)); d.ellipse((322, 292, 398, 368), (120, 140, 148)); d.pieslice((292, 372, 428, 520), 180, 360, (120, 140, 148)); d.text((360, 540), 'ZƏNG', (210, 222, 226), font(74, True), 'mm'); d.text((360, 640), '00:41', (130, 220, 150), font(60), 'mm')
    for k, s in enumerate(('SƏSSİZ', 'RƏQƏM', 'DİNAMİK')): x = 140 + 220 * k; on = k == 2; d.ellipse((x - 70, 860, x + 70, 1000), (225, 232, 234) if on else (38, 50, 57)); d.text((x, 1045), s, (200, 210, 214), font(30), 'mm')
    d.polygon([(330, 915), (350, 915), (375, 892), (375, 968), (350, 945), (330, 945)], (120, 130, 135)) if False else None; d.polygon([(552, 915), (572, 915), (597, 890), (597, 970), (572, 945), (552, 945)], (20, 30, 36)); [d.arc((590 - 14 * i, 930 - 22 * i, 604 + 14 * i, 930 + 22 * i), -60, 60, (20, 30, 36), 6) for i in (1, 2)]; d.ellipse((280, 1200, 440, 1360), (190, 36, 30))
    e = empty('PhoneAt'); e.location = at; e.rotation_quaternion = Euler((0, 0, turn)).to_quaternion(); rounded(mesh('PhoneBody', *box(-.036, .036, -.074, .074, 0, .0088), paint('PhoneCase', (.03, .032, .035), .35), True, e), .0035); q = sheet('Screen', .066, .1357, picture_on('PhoneScreen', im, .08, glow=1.6), e, 2); q.location.z = .0090; mesh('Slot', *box(-.008, .008, .0695, .0705, .0088, .0092), paint('SlotDark', (.02, .018, .015), .7), False, e); return e
def notes(at, turn=0.):
    from PIL import Image, ImageDraw
    im = rough_paper(900, 1260, (232, 224, 200), .03, 4).convert('RGB'); d = ImageDraw.Draw(im)
    for k in range(1, 26): d.line((0, 48 * k, 900, 48 * k), (170, 190, 204), 2)
    for k in range(1, 19): d.line((48 * k, 0, 48 * k, 1260), (170, 190, 204), 2)
    d.line((110, 0, 110, 1260), (190, 90, 84), 3); hand_ = lambda s, x, y, c=(60, 62, 92): d.text((x, y), s, c, serif(54, slant=True)); hand_('Liman, növbə', 140, 150); hand_('gecə 7', 140, 246); d.line((130, 280, 330, 276), (60, 62, 92), 4)
    e = empty('PadAt'); e.location = at; e.rotation_quaternion = Euler((0, 0, turn)).to_quaternion(); mesh('Pad', *box(-.075, .075, -.105, .105, 0, .009), paint('PadEdge', (.70, .67, .58), .85), False, e); q = sheet('Page', .150, .210, picture_on('Page', im, .8), e, 30, lambda a, b: .0004 + .010 * max(0, (a - .02) / .055) ** 2.5 * max(0, (-b - .02) / .085) ** 1.5); q.location.z = .0092; ring = join([tube([(x, .100 + .0055 * math.cos(a), .006 + .0062 * math.sin(a)) for a in np.linspace(0, 6.28, 14)], .0007, 5, False) for x in np.linspace(-.068, .068, 20)]); mesh('Rings', *ring, paint('Steel', (.42, .41, .39), .33, 1.), parent=e); return e
def s113():
    """A small voice from the phone; Nigar writes 47 B and draws a line under it"""
    workshop(); work_light(60, (.10, 1.50, 1.98)); L = camera(50, 2.8); ph = phone((-.115, 1.50, TOP), .22); pad = notes((.085, 1.43, TOP), -.10); tea_glass((-.28, 1.68, TOP), .3); thing('retro_multimeter', (.34, 1.85, TOP), -.3, .95); pen = pencil_((.05, .09, .22)); n = beside('Nigar', .44, .80, math.pi / 2 + .30, .16); n.curl('R', .62, .45); n.curl('L', .3, .3); n.pose(Stand=1)
    curve_ = lambda c, rx, ry, a0, a1, m=12: [(c[0] + rx * math.cos(a), c[1] + ry * math.sin(a)) for a in np.linspace(a0, a1, m)]; s = [[(.010, .044), (.002, .022), (.024, .022)], [(.018, .034), (.017, .004)], [(.036, .043), (.055, .044), (.046, .024), (.041, .003)], [(.040, .023), (.055, .025)], [(.084, .044), (.083, .003)], [(.084, .044)] + curve_((.088, .034), .014, .0095, 1.4, -1.4) + [(.085, .0245)] + curve_((.089, .0135), .017, .0108, 1.4, -1.5) + [(.083, .003)], [(-.002, -.010), (.112, -.006)]]
    when = [(5.2, 5.65), (5.8, 6.0), (6.25, 6.75), (6.9, 7.1), (7.5, 7.75), (7.95, 8.9), (9.4, 10.0)]; put = lambda p: Vector((pad.location.x, pad.location.y, 0)) + Euler((0, 0, -.10)).to_matrix() @ Vector((p[0] * .92 - .056, p[1] * .92 - .035, 0)) + Vector((0, 0, TOP + .0100)); m = paint('Blue', (.035, .05, .16), .4); bits = []; path = [(0., put((-.01, .05)) + Vector((.03, -.045, .03))), (4.7, put((-.01, .05)) + Vector((.03, -.045, .03)))]
    for line_, (t0, t1) in zip(s, when):
        q = [Vector(put(p)) for p in line_]; cut = [0.]; [cut.append(cut[-1] + (b - a).length) for a, b in zip(q, q[1:])]; path.append((t0 - .10, q[0] + Vector((0, 0, .008)))); w = .0016 if len(bits) < 999 else .002
        for a, b, u, v in zip(q, q[1:], cut, cut[1:]): t_a, t_b = (mix(t0, t1, x / cut[-1]) for x in (u, v)); bits.append((strip('Ink', a, b + (b - a).normalized() * .0006, w, m), t_a, t_b)); path.append((t_a, a)); path.append((t_b, b))
        path.append((t1 + .06, q[-1] + Vector((0, 0, .008))))
    path.append((10.6, put((.13, -.02)) + Vector((.05, -.03, .03)))); T = [p[0] for p in path]; P = [[p[1][k] for p in path] for k in range(3)]
    def go(t, f):
        now = Vector([float(np.interp(t, T, P[k])) for k in range(3)]); out = writes(n, 'R', pen, now, (.40, -.40, .82), .122, (-.42, .82, -.38), (.45, .1, .88)); out.append(n.hand('L', (pad.location.x - .085, pad.location.y - .035, TOP + .016), (.45, .86, -.22), (-.2, .1, 1), .165))
        for o, a, b in bits: o.scale = (max(1e-4, min(1, (t - a) / max(.01, b - a))), 1, 1) if t > a else (1e-4, 1e-4, 1e-4); out.append(o)
        k = ease((t - 4.) / 3.); at = Vector((-.34, 1.08, 1.30)).lerp(Vector((-.25, 1.13, 1.20)), k); to = Vector((-.02, 1.47, TOP)).lerp(Vector((.035, 1.445, TOP)), k); look(at, to, 0, .12, t, 24); L.data.dof.focus_distance = (at - to).length; return out
    return go
def tinted(m, rgb, sat=0.):   # the same cloth in another colour: its picture made grey, then dyed
    t = m.node_tree; N, l = t.nodes, t.links; c = next(n for n in N if n.type == 'BSDF_PRINCIPLED').inputs['Base Color']
    if not c.links or 'Dyed' in N: return
    h = N.new('ShaderNodeHueSaturation'); h.name = 'Dyed'; h.inputs['Saturation'].default_value = sat; l.new(c.links[0].from_socket, h.inputs['Color']); x = N.new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY'; l.new(h.outputs[0], x.inputs[0]); x.inputs[1].default_value = rgb; l.new(x.outputs[0], c)
def jacket_(at):
    """The green coat he flies in, hung by its collar: the cloth itself, taken from him by its colour"""
    b = Body('You'); BODIES.remove(b)
    for k, s in (('L', 1), ('R', -1)): b.bend('upperarm01.' + k, (1, 0, 0), s * -.04)
    b.pose(1, Stand=1); b.rider = Rider(b); S.frame_set(1); bpy.context.view_layer.update(); b.rider.settle(1, bpy.context.evaluated_depsgraph_get()); S.frame_set(1); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); src = next(o for o in b.rider.mesh if o.name.startswith('Rider')); ev = src.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev, depsgraph=dg); q = ev.matrix_world.inverted() and b.rider.arm.matrix_world @ b.rider.arm.pose.bones['Bip01 Neck'].head
    body_ = next(k for k, m in enumerate(me.materials) if m.name.endswith('_body')); im = next(n for n in me.materials[body_].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image.name.rsplit('_', 1)[1] == 'C').image; w, h = im.size; a = np.empty(w * h * 4, 'f'); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[..., :3]; uv = np.empty(len(me.loops) * 2, 'f'); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) % 1; c = a[(uv[:, 1] * (h - 1)).astype(int), (uv[:, 0] * (w - 1)).astype(int)]; green = (c[:, 1] > c[:, 0] * .98) & (c[:, 1] > c[:, 2] * 1.12)
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); M4 = ev.matrix_world
    def coat(p): z = (M4 @ p.calc_center_median()).z; return p.material_index == body_ and np.mean([green[l.index] for l in p.loops]) > .5 and z > q.z - .82
    keep = {p.index for p in bm.faces if coat(p)}
    near = {p.index: {n.index for v in p.verts for n in v.link_faces if n.material_index == body_ and n != p} for p in bm.faces if p.material_index == body_}; keep = {k for k in keep if len(near[k] & keep) >= 5}
    for _ in range(7): keep |= {n for k in keep for n in near[k]}
    for _ in range(7): keep = {k for k in keep if near[k] <= keep}   # grown and shrunk again: no holes in the creases
    bmesh.ops.delete(bm, geom=[p for p in bm.faces if p.index not in keep], context='FACES'); part_ = []; seen = set()
    for v in bm.verts:
        if v in seen: continue
        st, g = [v], []; seen.add(v)
        while st:
            u = st.pop(); g.append(u)
            for e in u.link_edges:
                o_ = e.other_vert(u)
                if o_ not in seen: seen.add(o_); st.append(o_)
        part_.append(g)
    part_.sort(key=len); bmesh.ops.delete(bm, geom=[v for g in part_[:-1] if len(g) < 400 for v in g], context='VERTS'); bm.to_mesh(me); bm.free(); me.transform(M4); o = bpy.data.objects.new('HungJacket', me); S.collection.objects.link(o)
    for x in [b.root, *b.root.children_recursive]: x.hide_render = True
    c = Vector((q.x, q.y, 0)); q = Vector((q.x, q.y, max(v.co.z for v in me.vertices) - .02))
    for v in me.vertices: h = q.z - v.co.z; d = v.co - c; v.co = (d.y * (.86 + .10 * h) + .012 * math.sin(9 * h + 14 * d.y) * h, -(d.x * .55) - .035 * h * math.cos(3 * d.y) + .010 * math.sin(16 * d.y + 3 * h) * min(1, 2 * h), -h - .08 * abs(d.y))
    o.modifiers.new('Thick', 'SOLIDIFY').thickness = -.0016; o.rotation_mode = 'QUATERNION'; o.location = at; return o
def PARTS_OF(b): return [o for o in bpy.data.objects if o.parent in (b.root, b.arm) or o == b.arm or (o.parent and o.parent.parent in (b.root, b.arm))]
def s115():
    """A hand takes the olive jacket off its nail; the nail is left"""
    workshop(False); L = camera(35, 2.8); dark((.03, .045, .08), .10); lamp('SPOT', (-1.0, .2, 2.5), (.05, WALL, 1.45), 105, .06, (1., .73, .47), 1.2); wood = surf('Rail', 'wood_table_worn', 1.1, (.45, .36, .29), None, .7); rounded(mesh('Board', *box(-.9, .9, WALL - .022, WALL, 1.66, 1.76), wood, True), .003); steel = paint('NailIron', (.20, .18, .165), .45, .9); front = Matrix.Rotation(math.pi / 2, 3, 'X')
    for x in (-.55, 0, .55): mesh('Nail', *shifted(lathe([(.0022, 0), (.0022, .052), (.0050, .053), (.0052, .0548), (.0002, .0556)], 14), (x, WALL - .022, 1.712), front @ Matrix.Rotation(-.12, 3, 'X')), steel)
    thing('knitted_cap', (0, 0, 0)) if False else None; j = jacket_((0, WALL - .085, 1.70)); c = chart_roll('Spare', .5, .02); c.location = (-.55, WALL - .05, 1.42); c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = Euler((0, math.pi / 2 - .06, 0)).to_quaternion(); y_ = beside('You', .80, 1.42, math.pi / 2 + .9, .02, .90); y_.curl('R', .5, .4); y_.curl('L', .5, .4); y_.pose(Stand=1); [tinted(m, (.62, .30, .26)) for m in bpy.data.materials if m.name.startswith('GX_ShirtYou')]; [tinted(m, (.80, .84, .90), .62) for m in bpy.data.materials if m.name.startswith('GX_SkinYou')]; nail = Vector((0, WALL - .085, 1.70))
    def go(t, f):
        near = ease((t - .2) / 1.0); up = ease((t - 1.45) / .35); off = ease((t - 1.75) / 1.1); g = nail + Vector((0, -.02 * up, .045 * up)) + Vector((.80, -.50, -.30)) * off; j.location = g; j.rotation_quaternion = Euler((.10 * math.sin(5 * t) * off, .20 * off, -.9 * off)).to_quaternion(); tip = nail + Vector((.34, -.40, -.35)).lerp(Vector((.0, -.045, -.012)), near) if t < 1.45 else g + Vector((0, -.045, -.012)); look(Vector((-.22 + .06 * ease((t - 2.4) / 2.), .92, 1.50 + .06 * ease((t - 2.4) / 2.))), Vector((mix(-.10, -.02, off), WALL, mix(1.44, 1.62, ease((t - 2.2) / 1.8)))), 0, .12, t, 25); L.data.dof.focus_distance = 1.4
        return [j, y_.hand('L', tip, (-.55, .72, .22), (-.3, -.3, .9), .150)]
    return go
