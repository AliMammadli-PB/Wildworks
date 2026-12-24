# The 123 s before the flight, shots P1 to P22 of design/kino/kadrlar-0.9.1.md, here as 101 to 122. Read into film.py's own names after its other shots.
exec(compile((Path(__file__).parent / 'props.py').read_text(encoding='utf-8'), 'props.py', 'exec'), globals())
exec(compile((Path(__file__).parent / 'papers.py').read_text(encoding='utf-8'), 'papers.py', 'exec'), globals())
Body.LOOK.update({k + 'Work': 'Crew' + k for k in ('Rauf', 'Nigar', 'You')})
SECONDS.update({101: 7, 102: 4, 103: 6, 104: 5, 105: 6.5, 106: 3.5, 107: 4, 108: 6, 109: 6, 110: 5, 111: 5.5, 112: 3.5, 113: 11, 114: 6, 115: 4.5, 116: 5, 117: 6.5, 118: 5, 119: 4.5, 120: 5, 121: 6, 122: 7.5, 123: 5})
KNOCK = (0., .22, .97, 2.07)   # two quick, one apart, the answer

# ---- the workshop: the bench along its north wall, the door in the south one. X east, Y north; the bench's top at .80
TOP = .80; WALL = 2.12
def workshop(bench=True, door=False):
    plaster = surf('Plaster', 'worn_plaster_wall', 2.6, (.60, .66, .62), .85, .5); floor = surf('Floor', 'concrete_floor_worn_001', 2.4, (.62, .60, .57), None, .5)
    mesh('FloorS', *box(-3.4, 3.4, -3.2, WALL, -.1, 0), floor, False); mesh('North', *box(-3.4, 3.4, WALL, WALL + .1, 0, 3.1), plaster, False); mesh('East', *box(3.4, 3.5, -3.2, WALL, 0, 3.1), plaster, False); mesh('West', *box(-3.5, -3.4, -3.2, WALL, 0, 3.1), plaster, False); mesh('Ceiling', *box(-3.4, 3.4, -3.2, WALL, 3.1, 3.2), plaster, False)
    if not bench: return
    wood = surf('BenchTop', 'wood_table_worn', 1.1, (.62, .50, .40), None, .7); leg = surf('BenchLeg', 'rusty_painted_metal', .9, (.45, .55, .52), None, .4)
    for k in range(4): rounded(mesh(f'Plank{k}', *box(-1.75, 1.75, 1.26 + k * .212, 1.26 + k * .212 + .209, TOP - .045, TOP), wood, True), .003).location.y = 0
    for x in (-1.6, 0, 1.6): mesh('Leg', *join([box(x - .03, x + .03, y - .03, y + .03, 0, TOP - .045) for y in (1.33, 2.02)] + [box(x - .025, x + .025, 1.33, 2.02, TOP - .10, TOP - .045)]), leg, False)
    board = surf('PegBoard', 'plywood', 1.2, (.50, .40, .30), .8, .3); mesh('Board', *box(-1.72, .12, WALL - .02, WALL, 1.02, 1.95), board, False)
    shelf = rounded(mesh('Shelf', *box(-1.75, .1, WALL - .27, WALL, 1.60, 1.625), wood, True), .003)
def bench_things():
    """What always lies there. Everything old, mended or half open"""
    thing('Television_01', (-1.42, 1.84, TOP), .32, .95); thing('vintage_radio_transceiver', (-.93, 1.86, TOP), 0., .85, ('vintage_radio_transceiver',)) if False else None
    thing('boombox', (-1.30, 1.98, 1.625), .05, .8); thing('portable_cassette_player', (-.72, 1.96, 1.695), .3, 1.); thing('cassette_player', (-.45, 1.97, 1.625 + .11), -.2, 1.); thing('cardboard_box_01', (-.13, 1.97, 1.63), .1, .55); thing('retro_multimeter', (-1.0, 1.93, TOP), .25, .95); thing('circuit_board', (-.62, 1.52, TOP + .012), .5, .5); thing('screwdriver', (-.80, 1.44, TOP + .014), rot=(math.pi / 2, 0, 1.1)); thing('pliers', (-.50, 1.36, TOP + .012), rot=(math.pi / 2, 0, .5))
    thing('small_oil_can_01', (-1.02, 1.62, TOP), 2.2, .75); thing('stationery_supplies', (.06, 1.93, TOP + .07), .4, 1., ('pencilcup', 'pencil_old', 'pen_blue')) if False else None; thing('bench_vice_01', (1.52, 1.45, TOP + .06), -1.6, .13) if False else None; thing('metal_toolbox', (1.55, 1.90, TOP), -.25, .8)
    for k, (n, x, z, r) in enumerate((('combination_wrench', -1.55, 1.38, 0), ('pliers', -1.38, 1.45, 0), ('screwdriver', -1.26, 1.44, 0), ('flathead_screwdriver', -1.14, 1.42, 0), ('combination_wrench', -.98, 1.38, .06), ('pliers', -.62, 1.44, .05), ('flathead_screwdriver', -.48, 1.42, 0))): thing(n, (x, WALL - .035, z), rot=(math.pi / 2, 0, 0) if 'wrench' in n else (0, 0, 0)); mesh('Peg', *tube([(x, WALL - .01, z + (.03 if 'wrench' not in n else .12)), (x, WALL - .055, z + (.03 if 'wrench' not in n else .12))], .003, 6), paint('Steel', (.42, .41, .39), .33, 1.))
def old_set(at, turn=0.):   # a wooden wireless with a lit dial: our own
    e = empty('Wireless'); e.location = at; e.rotation_quaternion = Euler((0, 0, turn)).to_quaternion(); from PIL import Image, ImageDraw
    w = surf('SetWood', 'wood_table_worn', .7, (.60, .33, .17), .3, .15, coat=.5); rounded(mesh('Box', *box(-.23, .23, -.20, 0, 0, .29), w, True, e), .022, 5); im = Image.new('RGB', (1024, 256), (236, 178, 96)); d = ImageDraw.Draw(im)
    for j, row in enumerate((('BAKI', 'TBİLİSİ', 'AŞQABAD', 'TEHRAN', 'ANKARA'), ('6', '7', '9', '12', '16', '25', '49'))): [d.text(((i + .5) * 1024 / len(row), 60 + 120 * j), s, (60, 25, 10), font(34, True), 'mm') for i, s in enumerate(row)]; d.line((20, 118 + 2 * j, 1004, 118 + 2 * j), (60, 25, 10), 3)
    q = sheet('Dial', .36, .075, picture_on('SetDial', im, .4, glow=.55), e, 2); q.location = (0, -.2015, .085); q.rotation_quaternion = Euler((math.pi / 2, 0, 0)).to_quaternion(); mesh('Hand', *box(.03, .0315, -.2032, -.2022, .05, .12), paint('KeyRed', (.50, .035, .02), .35), False, e); cl = surf('SetCloth', 'rough_linen', .12, (.55, .42, .26), .95, .6); mesh('Cloth', *box(-.195, .195, -.2012, -.19, .14, .265), cl, False, e); mesh('Bars', *join([box(-.2, .2, -.206, -.2, z, z + .006) for z in (.17, .20, .23)]), paint('Gilt', (.62, .40, .13), .28, 1.), False, e)
    for x in (-.19, .19): mesh('SetKnob', *shifted(lathe([(.017, 0), (.016, .014), (.0005, .016)], 32), (x, -.2, .030), Matrix.Rotation(math.pi / 2, 3, 'X')), paint('Bakelite', (.06, .025, .015), .25), parent=e)
    return e
def work_light(watts=55, at=(-.15, 1.50, 1.98)):   # one warm lamp over the bench, the rest dark
    dark((.03, .045, .08), .10); thing('hanging_industrial_lamp', (at[0], at[1], at[2] + 1.36), 0., 1.); lamp('SPOT', (at[0], at[1], at[2] + .045), (at[0], at[1], 0), watts * 3, .045, (1., .66, .36), 2.35); mesh('Bulb', *ball((at[0], at[1], at[2] + .115), .032), paint('BulbLit', (1., .70, .40), .3, glow=60)); FINAL and dusty((6.7, 5.2, 3.), (0, -.55, 1.55), .018)
    lamp('AREA', (2.9, -2.4, 2.3), (0, 1, 1), 26, 1.2, (.40, .58, 1.))   # the night through the door's cracks
def reels_at(m, t, speed=1.): m[1][0].rotation_quaternion = m[1][1].rotation_quaternion = Euler((0, 1.9 * t * speed, 0)).to_quaternion()
def needles(m, much): [setattr(n, 'rotation_quaternion', Euler((0, math.radians(-44 + 88 * min(1, max(0, much))), 0)).to_quaternion()) for n in m[2]]; return m[2]
def recorders(): a = tape_machine((.42, 1.97, TOP), .06, .72, .40, '5'); b = tape_machine((.96, 1.96, TOP), -.10, .97, .06, None, 1., True); return a, b
def spares():   # the other four of the five labelled reels, leaning and lying
    for k, (x, y, z, r) in enumerate(((1.30, 1.62, TOP + .0055, (math.pi / 2, 0, .4)), (1.33, 1.60, TOP + .0175, (math.pi / 2, 0, -.7)), (1.29, 1.63, TOP + .0295, (math.pi / 2, 0, 1.9)), (1.25, 2.03, TOP + .092, (-.16, .3, 0)))): e = reel(f'Spare{k}', label=str(k + 1)); e.location = (x, y, z); e.rotation_quaternion = Euler((-r[0], r[1], r[2])).to_quaternion() if k < 3 else Euler(r).to_quaternion()
def s102():
    workshop(); bench_things(); work_light(); old_set((-.22, 1.95, TOP), .10); L = camera(50, 2.); f_, bl = fan((-.80, 1.72, TOP), -.35, .78); toy = toy_plane((-.24, 1.55, 1.27)); m = recorders(); spares(); tea_glass((-.13, 1.42, TOP)); tea_glass((.15, 1.47, TOP), .7); saucer((-.40, 1.40, TOP)); r = random.Random(4)
    for k, o in enumerate(screws(17)): a, q = r.uniform(0, 6.28), .022 * math.sqrt(r.random()); o.location = (-.40 + q * math.cos(a), 1.40 + q * math.sin(a), TOP + .0072 + .0032 * (k % 3) * (q < .014)); o.rotation_quaternion = Euler((math.pi / 2 + r.uniform(-.15, .15), 0, r.uniform(0, 6.28))).to_quaternion()
    def go(t, f):
        toy.rotation_quaternion = Euler((.10 * math.sin(1.9 * t + .4), .05 * math.sin(2.3 * t), 1.9 + .75 * math.sin(1.25 * t))).to_quaternion(); bl.rotation_quaternion = Euler((29. * t, 0, 0)).to_quaternion(); [reels_at(q, t) for q in m[:1]]; w = needles(m[0], .45 + .2 * wobble(3, t, 3)); at = Vector((mix(-1.02, -.45, ease(t / 4.4)), .22, 1.22)); to = Vector((mix(-.52, -.20, ease(t / 4.4)), 1.55, 1.02)); look(at, to, 0, .12, t, 5); L.data.dof.focus_distance = (Vector((-.2, 1.45, .9)) - at).length; return [toy, bl, *m[0][1], *w]
    return go

# ---- the light table in the middle of the same room: its glass at .90, the chart's middle at x 0, y -.55
TABLE = Vector((0, -.55, .90))
def on_chart(p, z=0.): return TABLE + Vector(((p[0] - .5) * .84, (.5 - p[1]) * .60, z))   # a part of the chart, from its upper left, to the room
def folds(at_, axis, deep=.004, wide=.006): return lambda c: sum(d * math.exp(-abs(c[axis] - a) / wide) for a, d in zip(at_, (deep, -deep * .5, deep, -deep * .5)))
def light_table(chart_=True, sheets=3, lines=True, over=.0):
    """over: how much of the room's lamp is on"""
    workshop(); dark((.03, .045, .08), .06); x, y, z = TABLE; iron = surf('TableIron', 'rusty_painted_metal', .9, (.40, .47, .47), None, .4); lit = paint('OpalLit', (1., .93, .80), .4, glow=1.5)
    mesh('Opal', *box(x - .50, x + .50, y - .36, y + .36, z - .012, z - .0015), lit, False); rounded(mesh('Frame', *join([box(x - .56, x + .56, y - .42, y - .36, z - .09, z + .004), box(x - .56, x + .56, y + .36, y + .42, z - .09, z + .004), box(x - .56, x - .50, y - .36, y + .36, z - .09, z + .004), box(x + .50, x + .56, y - .36, y + .36, z - .09, z + .004)]), iron, True), .003); mesh('Under', *box(x - .55, x + .55, y - .41, y + .41, z - .12, z - .09), iron, False); mesh('Legs', *join([box(x + a - .025, x + a + .025, y + b - .025, y + b + .025, 0, z - .1) for a in (-.52, .52) for b in (-.38, .38)]), iron, False)
    if over: lamp('AREA', (x - .7, y + 1.1, 2.1), (x, y, z), over, .5, (1., .66, .38))
    out = {}
    if chart_: c = sheet('NewChart', .84, .60, picture_on('NewChart', kept('chart', new_chart), .75, through=.8), None, 60, lambda a, b: .0022 + .0016 * math.sin(9 * a + 2) * math.sin(7 * b) + .0012 * math.exp(-abs(a) / .006) + .0012 * math.exp(-abs(b) / .006)); c.location = TABLE; out['chart'] = c
    for k in range(sheets): m = picture_on(f'Clear{k}', kept(f'clear{k}', lambda k=k: clear_sheet(k)), .12, alpha=True); film_(m); s = sheet(f'Film{k}', .84, .60, m, None, 40, lambda a, b, k=k: .0035 + .0012 * k + .0006 * math.sin(6 * a + 2.2 * k)); s.location = TABLE; out[f'film{k}'] = s
    if lines: s = sheet('Pencil', .84, .60, picture_on('Pencil', kept('pencil', pencil), .5, alpha=True), None, 4); s.location = TABLE + Vector((0, 0, .0072)); s.visible_shadow = False; out['pencil'] = s
    return out
def film_(m):   # clear film: what is not drawn on it is a faint shine and nothing else
    t = m.node_tree; b = t.nodes['Principled BSDF']; g = t.nodes.new('ShaderNodeBsdfGlossy'); g.inputs[0].default_value = (1, 1, 1, 1); g.inputs[1].default_value = .06; tr = t.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.91, .93, .95, 1); a = t.nodes.new('ShaderNodeMixShader'); a.inputs[0].default_value = .035; t.links.new(tr.outputs[0], a.inputs[1]); t.links.new(g.outputs[0], a.inputs[2]); m2 = t.nodes.new('ShaderNodeMixShader'); x = next(n for n in t.nodes if n.type == 'TEX_IMAGE'); t.links.remove(b.inputs['Alpha'].links[0]); b.inputs['Alpha'].default_value = 1.; t.links.new(x.outputs[1], m2.inputs[0]); t.links.new(a.outputs[0], m2.inputs[1]); t.links.new(b.outputs[0], m2.inputs[2]); t.links.new(m2.outputs[0], t.nodes['Material Output'].inputs[0])
def beside(who, x, y, turn, lean=.35, high=.98):   # one who stands bent over the table
    b = Body(who + 'Work'); b.root.location = (x, y, high); b.root.rotation_quaternion = (Euler((0, 0, turn)).to_quaternion() @ Euler((0, lean, 0)).to_quaternion()); return b
def s109():
    got = light_table(True, 3, False, 22.); L = camera(35, 5.6); r = beside('Rauf', 0, TABLE.y - .54, math.pi / 2, .40); r.curl('L', .35, .35); r.curl('R', .35, .35); come = (1.1, 2.5, 3.9)
    def go(t, f):
        out = []; far = held = 0.; flat = ease((t + .3) / .9); base = TABLE + Vector((0, -.10 * (1 - flat), 0))
        for k in range(3):
            q = ease((t - come[k]) / .9); s = got[f'film{k}']; s.location = TABLE + Vector((.10 * (1 - q) * (1 if k % 2 else -1), -.34 * (1 - q), .16 * (1 - q) * math.sin(math.pi * min(1, q + .25)))); s.rotation_quaternion = Euler((.35 * (1 - q), 0, .12 * (1 - q) * (1 if k % 2 else -1))).to_quaternion(); out.append(s)
            w = ease((t - come[k] + .70) / .62)   # the hands go back for the next one before it comes
            if w: base = base.lerp(s.location, w); far = mix(far, 1 - q, w); held = mix(held, 1., w)
        off = ease((t - come[2] - 1.) / .7)
        for k, s in (('L', -1), ('R', 1)): tip = base + Vector((s * (.36 + .02 * wobble(4, t, .6)), -.09 + mix(.10 * flat, .08 * far, held), .012)) + Vector((s * .10, -.16, .03)) * off; out.append(r.hand(k, tip, Vector((-s * .28, .95, -.22)), Vector((s * .15, .20, 1)), .165))
        look(TABLE + Vector((.0, -.05, 1.22)), TABLE + Vector((0, -.049, 0)), 0, .10, t, 6); cam.rotation_quaternion = Euler((0, 0, 0)).to_quaternion(); L.data.dof.focus_distance = 1.22; return out
    r.pose(Stand=1); return go
def s114():
    got = light_table(True, 0, True, 12.); L = camera(85, 4.); m = picture_on('Shore', kept('sahil', shore_sheet), .92, through=.35, alpha=True); w, h = .14, .20; crease = lambda a, b: .003 + .0035 * math.exp(-abs(a) / .004) + sum(d * math.exp(-abs(b - c) / .0045) for c, d in ((h / 4, .0032), (0, -.0015), (-h / 4, .0034))) + .0022 * math.sin(30 * a + 9 * b) * abs(a / w) + .004 * max(0, abs(b) - .08) / .02 * (.5 + .5 * math.sin(40 * a))
    p = sheet('Shore', w, h, m, None, 90, crease); q = on_chart(MEET); cy = (.5 - 1500 / 2400) * h; rest = Vector((q.x - w / 2 + .0165, q.y - cy, TABLE.z + .0045)); y_ = beside('You', TABLE.x + .10, TABLE.y - .74, math.pi / 2, .36); r = beside('Rauf', TABLE.x + .66, TABLE.y + .10, math.pi, .34); y_.curl('R', .45, .5); y_.curl('L', .5, .5); r.curl('L', .28, .2); r.curl('R', .28, .2); y_.pose(Stand=1); r.pose(Stand=1)
    def go(t, f):
        d = ease(t / 1.5); a = Vector((.02, -.26, .06)) * (1 - d); p.location = rest + a; p.rotation_quaternion = Euler((.18 * (1 - d), 0, -.25 * (1 - d))).to_quaternion(); go_ = ease((t - 1.7) / .8); tip = p.location + Vector((.012, -.074, .008)) + Vector((.05, -.17, .03)) * go_; out = [p, y_.hand('R', tip, Vector((-.10, .95, -.25)), Vector((.25, .1, 1)), .165)]; near = ease((t - 2.5) / .9) * (1 - .75 * ease((t - 3.9) / .8)); tip2 = rest + Vector((.30, .075, .10)).lerp(Vector((.070, .060, .030)), near); out.append(r.hand('L' if False else 'R', tip2, Vector((-.95, -.22, -.22)), Vector((0, .1, 1)), .165))
        at = rest + Vector((.05, -.15, .90 - .08 * ease(t / 6))); to = rest + Vector((.018, .008, 0)); look(at, to, 0, .12, t, 7); L.data.dof.focus_distance = (at - to).length; return out
    return go

# ---- the hangar at dawn: its door in the east wall, the plane looks out of it
def hangar(open_=1.):
    iron = surf('HallIron', 'worn_corrugated_iron', 3., (.62, .68, .70), None, .7, metal=.3); floor = surf('HallFloor', 'hangar_concrete_floor', 4., (.70, .68, .64), .42, .35); beam = surf('HallBeam', 'rusty_painted_metal', 1.6, (.45, .38, .34), None, .4); L_, W, Hh = 15., 14., 5.2
    mesh('HallFloor', *box(-8, 8.6, -W / 2, W / 2, -.2, 0), floor, False); mesh('Apron', *box(8.6, 160, -60, 60, -.25, -.02), surf('Apron', 'asphalt_track', 6., (.55, .56, .58), None, .5), False)
    def ribbed(name, a, b, z0, z1, n):   # a wall of ribbed iron from a to b (x, y)
        a, b = Vector(a), Vector(b); d = (b - a); s = Vector((-d.y, d.x)).normalized(); v, f = [], []
        for i in range(n * 4 + 1): u = i / (n * 4); q = a + d * u + s * (.018 if i % 4 in (1, 2) else -.018); v += [(q.x, q.y, z0), (q.x, q.y, z1)]; f += [(2 * i - 2, 2 * i, 2 * i + 1, 2 * i - 1)] if i else []
        return mesh(name, v, f, iron, False)
    ribbed('Back', (-7.5, -W / 2), (-7.5, W / 2), 0, Hh + 2, 70); ribbed('SideS', (-7.5, -W / 2), (7.5, -W / 2), 0, Hh, 75); ribbed('SideN', (7.5, W / 2), (-7.5, W / 2), 0, Hh, 75); v = []; top = lambda y: Hh + 1.7 * (1 - (2 * y / W) ** 2)
    ys = np.linspace(-W / 2, W / 2, 25); v = [(x, y, top(y)) for y in ys for x in (-7.6, 7.7)]; mesh('Roof', v, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(24)], iron)
    for x in np.linspace(-7.2, 7.2, 6):
        a = [(x, y, top(y) - .12) for y in ys]; b_ = [(x, y, top(y) - .62) for y in ys]; parts = [tube(a, .045, 6), tube(b_, .045, 6)] + [tube([a[i], b_[i + 1]] if i % 2 else [b_[i], a[i + 1]], .022, 5) for i in range(24)] + [box(x - .08, x + .08, s * (W / 2 - .12) - .08, s * (W / 2 - .12) + .08, 0, Hh) for s in (-1, 1)]; mesh('Truss', *join(parts), beam, False)
    mesh('Lintel', *box(7.45, 7.7, -W / 2, W / 2, 3.9, 4.15), beam, False); ribbed('Gable', (7.6, -W / 2), (7.6, W / 2), 4.1, Hh + 1.6, 70); doors = []
    for s in (-1, 1):
        o = ribbed(f'Door{s}', (7.62, 0), (7.62, s * W / 2), .03, 4.0, 35); bars = mesh('DoorBars', *join([box(7.50, 7.60, min(0, s * W / 2), max(0, s * W / 2), z, z + .10) for z in (.06, 1.9, 3.85)] + [box(7.5, 7.6, min(y, y + s * .1), max(y, y + s * .1), .06, 3.9) for y in (0, s * W / 4, s * (W / 2 - .1))]), beam, False, o); doors.append(o)
    mesh('Rail', *box(7.55, 7.75, -W, W, 3.95, 4.05), beam, False); return doors
def dawn(sun=Vector((.94, .28, .115)), strength=5.5, sky=.55):   # the sun just over the edge of the sea, cool sky round it
    s = bpy.data.lights.new('Sun', 'SUN'); s.energy = strength; s.angle = math.radians(1.2); s.color = (1., .66, .40); o = bpy.data.objects.new('Sun', s); S.collection.objects.link(o); o.rotation_euler = (-sun).to_track_quat('-Z', 'Y').to_euler(); w = S.world; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; t = n.new('ShaderNodeTexSky'); kinds = [i.identifier for i in t.bl_rna.properties['sky_type'].enum_items]; t.sky_type = next(k for k in ('MULTIPLE_SCATTERING', 'NISHITA', 'HOSEK_WILKIE') if k in kinds)
    for k, v in (('sun_disc', False), ('sun_elevation', math.radians(5)), ('sun_rotation', math.atan2(sun.x, sun.y)), ('altitude', 20.), ('air_density', 1.2), ('aerosol_density', 2.), ('dust_density', 2.)):
        try: setattr(t, k, v)
        except AttributeError: pass
    l.new(t.outputs[0], n['Background'].inputs[0]); n['Background'].inputs[1].default_value = sky
def parked(at=(1.2, 0, 0), prop='still'):   # the plane on its three wheels, looking to +X
    e = plane(prop=prop); PARTS[e.name]; bpy.context.view_layer.update(); low = min((o.matrix_world @ Vector(c)).z for o in PARTS[e.name].values() if o.type == 'MESH' for c in o.bound_box); e.location = Vector(at) + Vector((0, 0, -low)); return e
def hall_things():
    thing('industrial_storage_cart', (-3.2, 5.4, 0), .2); thing('metal_jerrycan', (-1.7, 5.9, 0), .8); thing('metal_jerrycan', (-1.2, 6.1, 0), -.3); thing('worn_metal_rack', (-5.6, 6.5, 0), 0); thing('old_military_crate', (2.8, -5.9, 0), .1, 1.2); thing('wooden_ladder', (-2.5, -5.6, 0), .6, 1.4); thing('propane_tank', (3.6, 6.2, 0)); thing('cardboard_box_01', (-5.5, 6.45, .45), .3)
def s116():
    doors = hangar(); hall_things(); dawn(); e = parked(); L = camera(28, 4.); FINAL and dusty((16, 14, 6.4), (0, 0, 3.2), .010); wheel_ = e.location + Vector((1.05, 1.25, 0))
    def go(t, f):
        for o, s in zip(doors, (-1, 1)): o.location.y = s * mix(.55, 5.6, ease((t + .6) / 4.6))
        k = ease((t - 1.) / 3.8); at = Vector((-.9, 4.3, .42)).lerp(Vector((-1.5, 4.9, 1.75)), k); to = Vector((2.4, .9, .55)).lerp(Vector((2.6, .8, 1.75)), k); look(at, to, 0, .12, t, 8); L.data.dof.focus_distance = (at - Vector((2.2, 1.2, .5))).length; return doors
    return go
exec(compile((Path(__file__).parent / 'before.py').read_text(encoding='utf-8'), 'before.py', 'exec'), globals())
exec(compile((Path(__file__).parent / 'before2.py').read_text(encoding='utf-8'), 'before2.py', 'exec'), globals())
exec(compile((Path(__file__).parent / 'before3.py').read_text(encoding='utf-8'), 'before3.py', 'exec'), globals())
SHOTS.update({n: globals()[f's{n}'] for n in range(101, 124) if f's{n}' in globals()})
exec(compile((Path(__file__).parent / 'crash.py').read_text(encoding='utf-8'), 'crash.py', 'exec'), globals())
exec(compile((Path(__file__).parent / 'lamp.py').read_text(encoding='utf-8'), 'lamp.py', 'exec'), globals())
exec(compile((Path(__file__).parent / 'endings.py').read_text(encoding='utf-8'), 'endings.py', 'exec'), globals())
exec(compile((Path(__file__).parent / 'endings2.py').read_text(encoding='utf-8'), 'endings2.py', 'exec'), globals())
exec(compile((Path(__file__).parent / 'friends.py').read_text(encoding='utf-8'), 'friends.py', 'exec'), globals())
exec(compile((Path(__file__).parent / 'trip.py').read_text(encoding='utf-8'), 'trip.py', 'exec'), globals())
exec(compile((Path(__file__).parent / 'closeups.py').read_text(encoding='utf-8'), 'closeups.py', 'exec'), globals())
EXPOSE.update({n: 1. for n in range(101, 124)}); EXPOSE.update({109: .4, 110: .3, 111: .3, 112: .3, 114: .2, 116: .7, 120: .32, 121: .4, 122: .4})
exec(compile((Path(__file__).parent / 'dark.py').read_text(encoding='utf-8'), 'dark.py', 'exec'), globals())
