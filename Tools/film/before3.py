# The last of the time before the flight: the hangar at dawn, the runway, the coast. Read by prologue.py.
SKIN = Vector((.15, 0, -1.255))   # from Plane.blend's own numbers to the plane's
def on_skin(e, x, z, off=.0008):   # a place on the right side of the cowl, and which way it faces there; the plane's own space
    o = PARTS[e.name]['Plane_Body']; me = o.data
    if '_bvh' not in globals() or globals()['_bvh'][0] != o.name: from mathutils.bvhtree import BVHTree; globals()['_bvh'] = (o.name, BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]))
    m = e.matrix_world.inverted() @ o.matrix_world; q = m.inverted(); a = q @ Vector((x, -3, z)); d = (q.to_3x3() @ Vector((0, 1, 0))).normalized(); p, n, _, _ = globals()['_bvh'][1].ray_cast(a, d); n = (m.to_3x3() @ n).normalized(); n = n if n.y < 0 else -n; return m @ p + n * off, n
def oil_picture():
    im = Image.new('RGBA', (900, 1000), (0, 0, 0, 0)); r = np.random.default_rng(11); a = np.zeros((1000, 900), np.float32); Y, X = np.mgrid[0:1000, 0:900]
    for k in range(16): x = r.uniform(120, 780); y = r.uniform(60, 330); l = r.uniform(120, 560) * (1 - abs(x - 450) / 700); w = r.uniform(9, 34); yy = np.clip((Y - y) / l, 0, 1); a = np.maximum(a, np.exp(-((X - x - 9 * np.sin(Y / 60. + k)) / (w * (1 - .55 * yy))) ** 2) * (Y > y) * np.clip((1.02 - (Y - y) / l) * 9, 0, 1))
    a = np.maximum(a, np.exp(-(((X - 450) / 290.) ** 2 + ((Y - 170) / 105.) ** 2) ** 2) * .92); out = np.zeros((1000, 900, 4), np.uint8); out[..., 0], out[..., 1], out[..., 2] = 24, 14, 7; out[..., 3] = (a * 236).clip(0, 255); return Image.fromarray(out)
def skin_patch(e, name, x0, x1, z0, z1, mat, off, u=(0, 1), n=10, w=(0, 1)):   # a piece of a picture lying on the metal
    v, f = [], []
    for j in range(2 * n + 1):
        for i in range(n + 1): v.append(tuple(on_skin(e, mix(x0, x1, i / n), mix(z0, z1, j / (2 * n)), off)[0]))
    f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(2 * n) for i in range(n)]; o = mesh(name, v, f, mat, True, e); uv = o.data.uv_layers.new().data
    for p in o.data.polygons:
        for l in p.loop_indices: k = o.data.loops[l].vertex_index; uv[l].uv = (mix(u[0], u[1], (k % (n + 1)) / n), mix(w[0], w[1], (k // (n + 1)) / (2 * n)))
    return o
def rag(stained=False):   # a white cloth bunched in a hand
    r = np.random.default_rng(5); v, f = ball((0, 0, 0), .062, (1.25, 1., .42), 22); v = [tuple(np.array(p) * (1 + .16 * math.sin(38 * p[0] + 22 * p[1]) * math.sin(30 * p[1] - 9 * p[0]) + .07 * math.sin(90 * p[0]))) for p in v]; m = surf('RagCloth', 'rough_linen', .16, (1.25, 1.24, 1.2), .95, .9); e = empty('Rag'); mesh('RagBall', v, f, m, parent=e)
    s = sheet('RagEnd', .15, .17, m, e, 34, lambda a, b: .010 * math.sin(46 * a + 9 * b) * (.35 + 5 * abs(b)) + .006 * math.sin(60 * b)); s.location = (.0, -.095, -.004); s.modifiers.new('T', 'SOLIDIFY').thickness = .0012; return e
def drop_(name='Drop'): return mesh(name, *ball((0, 0, 0), .0042, (.8, .55, 1.25), 14), paint('OilDrop', (.012, .006, .002), .04))
def s117():
    """A white cloth takes an oil stain off the cowl; the hand waits; no new drop"""
    hangar(); hall_things(); dawn(); e = parked(); bpy.context.view_layer.update(); L = camera(70, 3.2); lamp('AREA', e.location + Vector((3.2, -3.4, .8)), e.location + Vector((1.7, -.4, .2)), 60, 1.4, (1., .74, .50)); m = picture_on('OilStain', kept('oil', oil_picture), .12, alpha=True); x0, x1, z0, z1 = 1.52, 1.80, .06, .36; n, rows = 15, 14; col_ = []
    path = lambda q: (mix(x1 + .03, x0 - .04, q), .215 + .125 * math.sin(2 * math.pi * 4.2 * q + 1.2)); been = [path(q) for q in np.linspace(0, 1, 160)]
    for i in range(n):
        for j in range(rows): a, b_, c0, c1 = mix(x0, x1, i / n), mix(x0, x1, (i + 1) / n), mix(z0, z1, j / rows), mix(z0, z1, (j + 1) / rows); near = [q / 159 for q, (x, z) in enumerate(been) if math.hypot(x - (a + b_) / 2, (z - (c0 + c1) / 2) * .8) < .050]; o = skin_patch(e, 'Oil', a, b_, c0, c1, m, .0012, (i / n, (i + 1) / n), 1, (j / rows, (j + 1) / rows)); col_.append((o, near[0] if near else .97))
    b = beside('Rauf', e.location.x + 1.35, e.location.y - 1.18, math.pi / 2 - .1, .0, .905); b.curl('R', .28, .3); b.curl('L', .4, .4); b.pose(Stand=1); c = rag(); low = 9.
    def go(t, f):
        sweep = min(1, max(0, (t - .35) / 2.7)); x, z = path(sweep); away = ease((t - 3.15) / .7); look_ = ease((t - 5.1) / .5); p, nn = on_skin(e, x, z, .022); w = lambda q: e.location + q; press = w(p) + Vector((-.03, -.30, -.07)) * away + Vector((.05, .07, .02)) * look_; tw = .5 * math.sin(2 * math.pi * 4.2 * sweep)
        c.location = press; c.rotation_quaternion = Euler((math.pi / 2, tw * .5, 0)).to_quaternion(); out = [c]
        for o, q in col_: gone = sweep >= q; o.scale = (1e-4,) * 3 if gone else (1, 1, 1); out.append(o)
        out.append(b.hand('R', press + Vector((.02, -.024, .055)), (.15 + tw * .3, .62, .72), (.05, -.9, .5), .155)); at = e.location + Vector((2.52, -1.72, -.02)); to = e.location + Vector((1.64, -.50, .19)); look(at + Vector((-.10, .04, .02)) * ease(t / 6.5), to, 0, .12, t, 27); L.data.dof.focus_distance = (at - to).length; return out
    return go
def blue_pack(parent=None, size=.80):
    p, q = bring('Pack', parent); PARTS[p.name] = q; p.scale = [size] * 3; q['Pack_Card'].hide_render = True
    for i, m in enumerate(q['Pack_Body'].data.materials):
        if m.name.startswith('GX_PackCanvas'): b = m.node_tree.nodes['Principled BSDF']; t = m.node_tree; l = b.inputs['Base Color'].links; x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1.; x.inputs[7].default_value = (.22, .50, 1.7, 1); l and t.links.new(l[0].from_socket, x.inputs[6]); t.links.new(x.outputs[2], b.inputs['Base Color'])
    return p
def s118():
    """A blue sleeve presses a blue pack under the seat"""
    hangar(); hall_things(); dawn(); e = parked(); PARTS[e.name]['Plane_Door'].hide_render = True; bpy.context.view_layer.update(); L = camera(35, 2.8); g = e.location; lamp('AREA', g + Vector((-.5, -2.4, 1.1)), g + Vector((-.5, -.3, .1)), 55, 1., (1., .74, .50)); lamp('AREA', g + Vector((-.3, .35, 1.12)), g + Vector((-.5, -.3, 0)), 3.5, .4, (.6, .75, 1.)); p = blue_pack(); b = beside('Rauf', g.x - .30, g.y - 1.30, math.pi / 2 + .12, .42, g.z - .42); b.curl('L', .5, .5); b.curl('R', .5, .5); b.pose(Stand=1); rest = g + Vector((-.54, -.24, -.13))
    def go(t, f):
        s = ease(t / 1.5); push = ease((t - 1.9) / .45) * .5 + ease((t - 2.8) / .45) * .5; at_ = rest + Vector((.44 * (1 - push), -.42 * (1 - s), .30 * (1 - s))); p.location = at_; p.rotation_quaternion = Euler((0, 0, math.pi / 2 + .15 * (1 - push))).to_quaternion(); off = ease((t - 3.7) / .7)
        out = [p]; [out.append(b.hand(k, at_ + Vector((.22, d, .14)) + Vector((.10, -.22, .12)) * off, (-.45, .75, -.35), (.4, -.1, .9), .165)) for k, d in (('L', -.06), ('R', -.17))]
        at = g + Vector((.10, .16, 1.02)); to = g + Vector((-.36, -.34, .06)); look(at, to, 0, .15, t, 28); L.data.dof.focus_distance = (at - to).length; return out
    return go
def flight_plan():
    w, h = 1680, 2376; im = rough_paper(w, h, (236, 230, 212), .03, 14, .15).convert('RGB'); d = ImageDraw.Draw(im); ink, red = (40, 42, 54), (190, 30, 24); r = np.random.default_rng(3)
    d.text((w / 2, 130), 'UÇUŞ PLANI', ink, serif(104, True), 'mm'); d.text((w / 2, 222), 'surəti', ink, serif(54, slant=True), 'mm'); d.line((110, 270, w - 110, 270), ink, 5)
    for k, (a, b) in enumerate((('Çıxış', '06:10'), ('Uçuşda', '3 nəfər'), ('Yanacaq', '5 saat 20 dəq'), ('Dönüş nöqtəsinədək', '2 saat 05 dəq'))): y = 345 + 78 * k; d.text((130, y), a, ink, serif(50), 'lm'); d.line((640, y + 28, w - 130, y + 28), (150, 146, 136), 2); d.text((680, y), b, (44, 54, 120), serif(58, slant=True), 'lm')
    x0, y0, x1, y1 = 110, 700, w - 110, h - 330; d.rectangle((x0, y0, x1, y1), (228, 234, 232), ink, 5)
    for k in range(1, 8): d.line((x0 + k * (x1 - x0) / 8, y0, x0 + k * (x1 - x0) / 8, y1), (176, 190, 196), 2); d.line((x0, y0 + k * (y1 - y0) / 8, x1, y0 + k * (y1 - y0) / 8), (176, 190, 196), 2)
    c = coast(5); q = [(x0 + (x1 - x0) * max(0, min(1, float(x) * .9)), y0 + (y1 - y0) * max(0, min(1, float(y)))) for x, y in c]; d.polygon([(x0, y0)] + q + [(x0, y1)], (222, 210, 172)); d.line(q, (90, 76, 58), 5, 'curve')
    A_ = np.array((x0 + 230., y1 - 560.)); B_ = np.array((x1 - 170., y0 + 260.)); d.line((*A_, *B_), red, 13); ang = B_ - A_; ang /= np.linalg.norm(ang); s = np.array((-ang[1], ang[0])); m = A_ + (B_ - A_) * .70
    for k in range(1, 10): p = A_ + (B_ - A_) * k / 10; d.line((*(p - s * 14), *(p + s * 14)), red, 6)
    d.line((*(m - s * 95), *(m + s * 95)), red, 20); d.ellipse((m[0] - 58, m[1] - 58, m[0] + 58, m[1] + 58), None, red, 9); d.text((m[0] + 110, m[1] + 108), 'QAYIT', red, font(72, True), 'lm'); d.text((m[0] + 110, m[1] + 178), 'dönüş nöqtəsi', ink, serif(46, slant=True), 'lm'); d.ellipse((A_[0] - 20, A_[1] - 20, A_[0] + 20, A_[1] + 20), red); d.text((A_[0] - 20, A_[1] + 64), 'LİMAN', ink, font(50, True), 'mm')
    d.text((130, h - 235), 'Pilot:  Nigar', (44, 54, 120), serif(58, slant=True), 'lm'); d.text((130, h - 150), 'Növbətçi:', ink, serif(50), 'lm'); xs = np.linspace(420, 760, 60); d.line([(float(x), h - 160 + 34 * math.sin(x / 19) * math.exp(-(x - 420) / 260)) for x in xs], (44, 54, 120), 6, 'curve'); d.ellipse((w / 2 - 20, 26, w / 2 + 20, 66), (60, 56, 50)); return im
def plan_wall():
    hangar(); hall_things(); dawn(); wall = surf('PlanWall', 'plywood', 1.2, (.50, .40, .30), .8, .3); mesh('PlanBoard', *box(-1.2, 1.2, 6.70, 6.74, .9, 2.1), wall, False); wood = surf('ShelfWood', 'wood_table_worn', 1.1, (.50, .38, .29), None, .7); rounded(mesh('Shelf', *box(-.62, .95, 6.36, 6.70, 1.115, 1.15), wood, True), .003); lamp('SPOT', (-.7, 5.2, 2.5), (.1, 6.7, 1.35), 190, .07, (1., .68, .38), 1.1); rx, got = thing('vintage_radio_transceiver', (.50, 6.53, 1.15), .0, 1., ('vintage_radio_transceiver', 'vintage_radio_transceiver_dial'))
    for k, o in got.items(): o.hide_render = o.type == 'MESH' and any(s in k for s in ('microphone', 'morse', 'plug', 'cables', 'antenna', 'speaker'))
    mesh('OnLamp', *ball((.50 + .115, 6.53 - .121, 1.15 + .112), .004), paint('OnLit', (1., .45, .10), .3, glow=22)); mesh('Hook', *tube([(0, 6.70, 1.690), (0, 6.655, 1.690), (0, 6.650, 1.700), (0, 6.652, 1.712)], .0024, 8), paint('Steel', (.42, .41, .39), .33, 1.)); p = sheet('Plan', .21, .297, picture_on('FlightPlan', kept('plan', flight_plan), .75, through=.1), None, 30, lambda a, b: .0045 * math.sin(9 * a + 1) * (.5 - b) + .010 * max(0, -b - .05) ** 1.5 * 6); return p, rx, got
def hang_plan(p, t, still=1.): sw = .10 * math.exp(-1.3 * max(0, t - .7)) * math.cos(5.2 * max(0, t - .7)) * still; q = Euler((math.pi / 2, 0, 0)).to_quaternion() ; q = Euler((0, sw, 0)).to_quaternion() @ q; p.rotation_quaternion = q; p.location = Vector((0, 6.660, 1.700)) + Euler((0, sw, 0)).to_matrix() @ Vector((0, 0, -.1405)); return p
def s119():
    """The copy of the flight plan on its hook, a red line, the point of return; the old set beside it stays on"""
    p, rx, _ = plan_wall(); L = camera(60, 3.2); b = beside('Nigar', -.42, 6.02, math.pi / 2 - .35, .02, .905); b.curl('R', .4, .3); b.pose(Stand=1)
    def go(t, f):
        b.root.location.x = -.42 - .9 * ease((t - 1.1) / .9); hang_plan(p, t); put = 1 - ease(t / .55); p.location += Vector((-.02, -.16, .03)) * put; away = ease((t - .6) / .7); out = [p, b.root, b.hand('R', p.location + Vector((-.045, -.012, .118)) + Vector((-.34, -.30, -.22)) * away, (.55, .80, .12), (-.4, -.35, .85), .16)]; k = ease((t - .7) / 2.0); j = ease((t - 2.6) / 1.2); to = Vector((-.055, 6.66, 1.515)).lerp(Vector((.030, 6.66, 1.585)), k).lerp(Vector((.26, 6.6, 1.385)), j); d = mix(mix(.62, .50, k), 1.50, j); at = to + Vector((-.13, -d, .03)); look(at, to, 0, .12, t, 29); L.data.dof.focus_distance = (at - to).length; return out
    return go
def s123():
    """P19b, for two players: a fourth hand comes in from the right and turns the old set up"""
    p, rx, got = plan_wall(); L = camera(60, 3.2); b = grey_(beside('Mate', 1.02, 5.98, math.pi / 2 + .45, .06, .905)); b.curl('L', .55, .45); b.pose(Stand=1); dial = got['vintage_radio_transceiver_dial']; bpy.context.view_layer.update(); knob = Vector((.470, 6.385, 1.200))
    def go(t, f):
        hang_plan(p, 9); near = ease((t - .4) / 1.1); off = ease((t - 3.6) / .8); turn = ease((t - 1.7) / 1.1); tip = knob + Vector((.24, -.30, -.10)) * (1 - near) + Vector((.26, -.25, -.06)) * off; out = [b.hand('L', tip, (-.42, .88, .05), (-.55 + .9 * turn, -.25, .8), .16)]; k = ease(t / 5.); at = Vector((.16, 5.30, 1.42)); to = Vector((.40, 6.45, 1.275)); look(at + Vector((.05, .10, -.02)) * k, to, 0, .12, t, 30); L.data.dof.focus_distance = (at - to).length; return out
    return go

# ---- the runway and the coast
def s120():
    """The wheels cross a white line and leave the ground over the camera"""
    dawn(Vector((.93, .33, .15)), 6., .55); tar = surf('Tar', 'asphalt_track', 5., (.50, .52, .54), None, .8); white = paint('RoadWhite', (.62, .60, .55), .8); mesh('Runway', *box(-420, 60, -14, 14, -.2, 0), tar, False); mesh('Field', *box(-1500, 400, -600, 600, -.4, -.05), paint('DryGrass', (.17, .15, .075), 1.), False); mesh('Lines', *join([box(-3.4, -2.6, -13, 13, 0, .004)] + [box(x, x + 6, -.18, .18, 0, .004) for x in range(-300, -10, 14)] + [box(-420, 60, s * 13.2 - .15, s * 13.2 + .15, 0, .004) for s in (-1, 1)]), white, False)
    lit = paint('EdgeLit', (1., .62, .25), .3, glow=30); mesh('EdgeLamps', *join([ball((x, s * 13.8, .22), .06) for x in range(-400, 40, 30) for s in (-1, 1)]), lit); r = random.Random(3); blades = [tube([(x, y, 0), (x + .02, y + r.uniform(-.03, .03), h * .6), (x + .05, y + r.uniform(-.08, .08), h)], .0015, 3) for x, y, h in ((r.uniform(-12, 2), s * r.uniform(14.2, 19), r.uniform(.15, .5)) for s in (-1, 1) for _ in range(900))]; mesh('Blades', *join(blades), paint('DryBlade', (.30, .25, .11), .9)); hill = [(-1400 + 60 * math.sin(k * .4), -3000 + 120 * k, 26 + 13 * math.sin(k * .21) + 7 * math.sin(k * .53) + 2 * math.sin(k * 1.9)) for k in range(51)]; mesh('Hills', [(x, y, z) for x, y, z in hill] + [(x, y, -5) for x, y, z in hill], [(k, k + 1, k + 52, k + 51) for k in range(50)], paint('HillFar', (.20, .20, .24), 1.))
    e = plane(); PARTS[e.name]; bpy.context.view_layer.update(); low = min((e.matrix_world.inverted() @ o.matrix_world @ Vector(c)).z for o in PARTS[e.name].values() if o.type == 'MESH' for c in o.bound_box); n = Body('Nigar', e); n.root.location = SEAT['Nigar']; n.pose(Fly=1); camera(24); speed = 27.
    def go(t, f):
        x = -3.4 + speed * (t - 3.05); up = max(0, t - 2.92); z = 2.0 * up * up + 1.9 * up; pitch = -.13 * ease((t - 2.7) / .7); e.location = Vector((x, .10, -low + z + .012 * wobble(3, t, 9) * (up == 0))); e.rotation_quaternion = Euler((.012 * wobble(4, t, 2), pitch, 0)).to_quaternion(); near = math.exp(-((t - 3.2) / .35) ** 2); look(Vector((.6, -1.25, .13)), Vector((-20, .2, 1.05)), 0, .10 + 1.6 * near, t, 31, 1 + 5 * near); return [e, *steer(n)]
    return go
def town(z=0.):
    """A harbour town in the haze: land, a coast, low houses, a mole. Its last house stands alone on a tongue of land"""
    r = random.Random(8); xs = np.linspace(-2600, 900, 70); shore = lambda x: 240 + 90 * math.sin(x / 260.) + 40 * math.sin(x / 91.) - (170 * math.exp(-((x - 90) / 95.) ** 2)); n = 9; v = [(x, shore(x) + (2600 * (k / (n - 1)) ** 2), z + min(1, k) * (2.5 + 9 * k * (1 + .5 * math.sin(x / 170. + k)))) for x in xs for k in range(n)]; f = [(i * n + k, (i + 1) * n + k, (i + 1) * n + k + 1, i * n + k + 1) for i in range(69) for k in range(n - 1)]; ground = paint('TownLand', (.17, .15, .10), 1.); air(ground, 14000., (.62, .54, .50)); mesh('TownLand', v, f, ground); H1, H2 = [], []
    high = lambda x, y: (lambda k: z + min(1, k) * (2.5 + 9 * k * (1 + .5 * math.sin(x / 170. + k))))(8 * math.sqrt(max(0, y - shore(x)) / 2600))
    def house(x, y, a, w, l, h): c, s = math.cos(a), math.sin(a); g0 = high(x, y) + .6; t = lambda p: [(x + c * u - s * q, y + s * u + c * q, g0 + k) for u, q, k in p]; b = box(-l / 2, l / 2, -w / 2, w / 2, -4, h); H1.append((t(b[0]), b[1])); H2.append((t([(-l / 2 - .4, -w / 2 - .5, h), (l / 2 + .4, -w / 2 - .5, h), (l / 2 + .4, 0, h + w * .33), (-l / 2 - .4, 0, h + w * .33), (l / 2 + .4, w / 2 + .5, h), (-l / 2 - .4, w / 2 + .5, h)]), [(0, 1, 2, 3), (3, 2, 4, 5), (0, 3, 5), (1, 4, 2)]))
    for _ in range(760): x = 34 - abs(r.gauss(0, 520)); y = shore(x) + 14 + abs(r.gauss(0, 190)); house(x, y, r.choice((0, math.pi / 2)) + r.uniform(-.2, .2), r.uniform(7, 11), r.uniform(9, 18), r.uniform(3, 7))
    house(92, shore(92) + 24, .3, 9, 17, 4.5); walls, roofs = paint('TownWall', (.46, .42, .36), .9), paint('TownRoof', (.26, .12, .08), .9); air(walls, 14000., (.62, .54, .50)); air(roofs, 14000., (.62, .54, .50)); mesh('Houses', *join(H1), walls, False); mesh('Roofs', *join(H2), roofs, False); trees = paint('TownTree', (.035, .055, .022), 1.); air(trees, 14000., (.62, .54, .50)); B_ = []
    for _ in range(900): x = r.uniform(-900, 700); y = shore(x) + 9 + abs(r.gauss(0, 260)); q = r.uniform(1.6, 4.2); B_.append(ball((x, y, high(x, y) + q * .7), q, (1, 1, .9), 5))
    mesh('TownTrees', *join(B_), trees); t = ground.node_tree; no = t.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = .035; no.inputs['Detail'].default_value = 8; ge = t.nodes.new('ShaderNodeNewGeometry'); t.links.new(ge.outputs['Position'], no.inputs['Vector']); ra = t.nodes.new('ShaderNodeValToRGB'); ra.color_ramp.elements[0].position = .35; ra.color_ramp.elements[1].position = .68; ra.color_ramp.elements[0].color = (.055, .06, .03, 1); ra.color_ramp.elements[1].color = (.21, .165, .10, 1); t.links.new(no.outputs[0], ra.inputs[0]); t.links.new(ra.outputs[0], t.nodes['Principled BSDF'].inputs['Base Color']); stone = paint('MoleStone', (.28, .27, .25), 1.); mesh('Mole', *tube([(-760, 330, z), (-700, 60, z), (-560, -20, z)], 9., 6), stone)
def cup_lid(tea=.7):
    e = empty('CupLid'); st = paint('ThermosSteel', (.52, .52, .50), .24, 1.); mesh('Lid', *lathe([(.0005, .002), (.024, .002), (.029, .0), (.032, .003), (.0375, .050), (.0385, .052), (.0375, .0535), (.036, .051), (.0305, .006), (.0005, .005)], 64), st, parent=e); top = .006 + .044 * tea; m = paint('TeaTop', (.10, .028, .006), .03); n, l = m.node_tree.nodes, m.node_tree.links; w = n.new('ShaderNodeTexWave'); w.wave_type = 'RINGS'; w.rings_direction = 'Z'; w.inputs['Scale'].default_value = 34.; w.inputs['Distortion'].default_value = 1.2; g = n.new('ShaderNodeTexCoord'); l.new(g.outputs['Object'], w.inputs['Vector']); b = n.new('ShaderNodeBump'); b.inputs['Distance'].default_value = .0012; b.inputs['Strength'].default_value = .35; l.new(w.outputs[1], b.inputs['Height']); l.new(b.outputs[0], n['Principled BSDF'].inputs['Normal'])
    q = mesh('TeaTopM', *lathe([(.0004, 0), (.012, 0), (.024, 0), (.0306 + .0055 * tea, .0)], 64), m, parent=e); q.location.z = top; return e, w
def ripple(w, t, f): w.inputs['Phase Offset'].default_value = 34 * t; w.inputs['Phase Offset'].keyframe_insert('default_value', frame=f)
def s121():
    """The last house of the town slides away under the wing; the tea trembles on his knee; a blue sleeve reaches back with the thermos"""
    dawn(Vector((.80, -.50, .20)), 2.7, .34); sea(); town(SEA); e = plane(); you = Body('You', e, True); you.root.location = SEAT['You']; you.curl('L', .55, .4); r = Body('Rauf', e); r.root.location = SEAT['Rauf']; r.bend('spine02', (0, 0, 1), .45); r.curl('L', .75, .6); r.pose(Sit=1); L = camera(50, 2.8); lid, wv = cup_lid(); lid.parent = e; th, _ = thing('modified_thermos', size=.86, parent=e); g = window(e, (-.35, .72, 1.12), (-.30, .2, .5), 9); knee = Vector((-.235, .375, .530))
    def go(t, f):
        e.location = Vector((-119 + 42 * t, -75, SEA + 62)); e.rotation_quaternion = Euler((.05 + .015 * wobble(3, t, .6), .01 * wobble(4, t, .6), 0)).to_quaternion(); m = Matrix.LocRotScale(e.location, e.rotation_quaternion, None); d = shake(t, .0011); lid.location = knee + d + Vector((0, 0, .0006 * math.sin(90 * t))); ripple(wv, t, f)
        k = ease((t - 2.0) / 1.2); at = m @ (Vector((-.60, .10, 1.07)).lerp(Vector((-.60, .20, 1.02)), k) + .6 * d); to = m @ Vector((-.02, .92, .86)).lerp(Vector((-.165, .235, .60)), k); look(at, to, 0, .3, t, 32); L.data.dof.focus_distance = mix(60., .62, ease((t - 2.1) / .9)); s = ease((t - 3.2) / 1.0); tip = Vector((.10, -.10, .66)).lerp(Vector((-.14, .10, .665)), s); th.location = tip + Vector((-.012, .0, -.15)); th.rotation_quaternion = Euler((-.10 * s, .10, .4)).to_quaternion()
        return [e, lid, th, r.hand('L', tip + Vector((-.045, .045, .0)), (-.75, .55, .0), (.45, .35, .75), .125), you.hand('L', lid.location + Vector((.022, .058, .012)), (.92, .10, -.12), (.10, .80, .55), .125)]
    you.pose(Sit=1); return go
def route_():   # the strip of the plan she has cut out to fly by
    w, h = 1500, 900; im = rough_paper(w, h, (236, 230, 212), .03, 15, .2).convert('RGB'); d = ImageDraw.Draw(im); red = (190, 30, 24)
    for k in range(1, 10): d.line((k * w / 10, 0, k * w / 10, h), (176, 190, 196), 3)
    for k in range(1, 6): d.line((0, k * h / 6, w, k * h / 6), (176, 190, 196), 3)
    d.line((60, h - 150, w - 60, 150), red, 18); p = (60 + (w - 120) * .7, h - 150 - (h - 300) * .7); d.line((p[0] - 40, p[1] - 90, p[0] + 40, p[1] + 90), red, 24); d.text((p[0] + 60, p[1] + 110), 'QAYIT', red, font(74, True), 'lm'); d.text((80, h - 80), 'LİMAN', (40, 42, 54), font(56, True), 'lm'); return im
def s122():
    """The route line held against a gap in the cloud; a fresh drop runs over the clean place; the sky trembles in the tea"""
    dawn(Vector((.62, -.74, .26)), 3.0, .36); sea(); clouds(z=560, n=520, box_=(-200, -3000, 9000, 3000), hole=(1500, 170, 380), big=1.2); clouds(z=545, n=260, box_=(800, -1200, 6000, 1200), seed=8, hole=(1500, 170, 330), big=.8); e = plane(); n = Body('Nigar', e); n.root.location = Vector(SEAT['Nigar']) + Vector((.07, -.03, .03)); n.curl('R', .35, .3); n.pose(Fly=1); you = Body('You', e, True); you.root.location = SEAT['You']; you.curl('L', .55, .4); you.pose(Sit=1); L = camera(60, 3.2); s = sheet('Route', .125, .075, picture_on('RouteStrip', kept('route', route_), .8, through=.4), e, 16, lambda a, b: .004 * math.cos(9 * a)); lid, wv = cup_lid(); lid.parent = e; dr = drop_(); dr.parent = e; bpy.context.view_layer.update(); trail = [on_skin(e, 1.70 - .012 * k - .010 * math.sin(k * .8), .34 - .011 * k, .0022)[0] for k in range(26)]; tr = mesh('Trail', *tube(trail, [.0018 + .0006 * math.sin(k) for k in range(26)], 6), paint('OilDrop', (.012, .006, .002), .04), parent=e); tr.scale = (1, 1, 1); knee = Vector((-.235, .375, .530)); window(e, (-.35, .72, 1.12), (-.30, .2, .5), 9)
    cuts = (3.0, 5.3); bits = [mesh(f'Run{k}', *tube([trail[k], trail[k + 1]], .0017, 6), paint('OilDrop', (.012, .006, .002), .04), parent=e) for k in range(25)]; tr.hide_render = True
    def go(t, f):
        e.location = Vector((42 * t, 0, 700)); e.rotation_quaternion = Euler((.02 * wobble(3, t, .5), .012 * wobble(4, t, .5), 0)).to_quaternion(); m = Matrix.LocRotScale(e.location, e.rotation_quaternion, None); d = shake(t, .0011); lid.location = knee + d + Vector((0, 0, .0006 * math.sin(90 * t))); ripple(wv, t, f); c = Vector((.90, .185, .965)) + d; s.location = c; s.rotation_quaternion = (Euler((0, 0, -math.pi / 2)).to_quaternion() @ Euler((math.pi / 2 - .25, 0, 0)).to_quaternion()); q = max(0, min(24.99, (t - 3.2) / 1.9 * 25)) if t > 3.2 else 0; i = int(q); dr.location = trail[i].lerp(trail[i + 1], q - i); out = [e, lid, s, dr]
        for k, o in enumerate(bits): o.scale = (1, 1, 1) if k < i else (1e-4,) * 3; out.append(o)
        out += [n.hand('L', Vector((.86, .285 + .135, .60)) + .4 * d, (.75, -.25, -.1), (.2, .8, .5)), n.hand('R', c + Vector((-.008, -.050, -.022)), (.80, .30, .35), (-.2, -.8, .45), .15), you.hand('L', lid.location + Vector((.022, .058, .012)), (.92, .10, -.12), (.10, .80, .55), .125)]
        if t < cuts[0]: at, to, far = Vector((.36, .03, 1.03)) + d, Vector((.90, .145, .985)), None
        elif t < cuts[1]: at, to, far = Vector((.55, -1.30, .52)), Vector((1.62, -.50, .20)), None
        else: at, to, far = Vector((-.42, .10, .76)) + .5 * d, knee + Vector((0, 0, .035)), None
        look(m @ at, m @ to, 0, .30, t, 33); L.data.dof.focus_distance = (at - to).length; return out
    return go
def grey_(b):   # the fourth one: his sleeve takes no side, because in the game he picks its colour
    for o in PARTS_OF(b):
        for m in (o.data.materials if o.type == 'MESH' else ()):
            if m.name.startswith(('GX_ShirtRauf', 'GX_Cuff')): t = m.node_tree; p = t.nodes['Principled BSDF'].inputs['Base Color']; h = t.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value = .06; h.inputs['Value'].default_value = .32; l = p.links; l and t.links.new(l[0].from_socket, h.inputs['Color']); h.inputs['Color'].default_value = p.default_value; t.links.new(h.outputs[0], p)
    return b
Body.LOOK['MateWork'] = 'CrewRauf'
