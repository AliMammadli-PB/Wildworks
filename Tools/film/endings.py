# The four endings, C24 to C27 of design/kino/kadrlar-0.9.1.md, here as 241 to 274. Read by prologue.py after lamp.py.
SECONDS.update({241: 6, 242: 5, 243: 9, 244: 6, 254: 7, 245: 7, 252: 7, 255: 6})
def script(size): return ImageFont.truetype(str(ROOT / 'Tools/film/fonts/Caveat.ttf'), size)   # SIL OFL
def written(name, im, lines, size=1.):
    """Words in ink that come one after another. lines: (text, x, y, height in dots, ink, seconds from, to). Returns the picture to lay on, and where the pen is at a time"""
    W, H = im.size; ink = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ink); when = np.zeros((H, W), np.float32); legs = []; end = max(q[6] for q in lines)
    for text, x, y, h, rgb, a, b in lines:
        f = script(h); d.text((x, y), text, (*rgb, 235), f); box_ = d.textbbox((x, y), text, f); lo, hi = max(0, box_[1] - 6), min(H, box_[3] + 6); xs = np.arange(W, dtype=np.float32); t = a + (b - a) * np.clip((xs - box_[0]) / (box_[2] - box_[0]), 0, 1); band = np.repeat(t[None], hi - lo, 0); when[lo:hi] = np.where(np.asarray(ink)[lo:hi, :, 3] > 0, np.maximum(band, when[lo:hi]), when[lo:hi]); legs.append((a, b, box_[0], box_[2], y + h * .78, h))
    def pen(t):   # in dots of the picture, and how far off the paper
        k = max(0, sum(t >= q[0] - .35 for q in legs) - 1); a, b, x0, x1, base, h = legs[k]; u = min(1, max(0, (t - a) / (b - a))); up = 0. if a <= t <= b else min(1., (a - t if t < a else t - b) / .25); return mix(x0, x1, u), base - h * (.16 + .15 * math.sin(t * 21) + .06 * math.sin(t * 34 + 1)) * (u not in (0, 1)) , up
    m = picture_on(name, im, .8); N, l = m.node_tree.nodes, m.node_tree.links; base = N['Principled BSDF'].inputs['Base Color']; was = base.links[0].from_socket
    def tex(tag, a, data): i = bpy.data.images.new(name + tag, W, H, alpha=True, float_buffer=data, is_data=data); i.pixels.foreach_set(a[::-1].astype(np.float32).ravel()); i.pack(); x = N.new('ShaderNodeTexImage'); x.image = i; return x
    c = tex('Ink', np.asarray(ink, np.float32) / 255, False); w = tex('When', np.dstack([when / end] * 3 + [np.ones_like(when)]), True); w.interpolation = 'Closest'; lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; l.new(w.outputs[0], lt.inputs[0]); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; l.new(lt.outputs[0], mu.inputs[0]); l.new(c.outputs[1], mu.inputs[1]); x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; s = [q for q in x.inputs if q.type == 'RGBA']; l.new(mu.outputs[0], x.inputs[0]); l.new(was, s[0]); l.new(c.outputs[0], s[1]); l.new(next(q for q in x.outputs if q.type == 'RGBA'), base)
    return m, pen, lambda t, f: keyed(lt.inputs[1], t / end, f)
def pen_(rgb=(.03, .045, .09)):   # a plain ball pen; its point is the origin
    e = empty('PenP'); mesh('PenTip', *lathe([(.0002, 0), (.0005, .0006), (.0011, .004), (.0022, .011)], 20), paint('Steel', (.42, .41, .39), .33, 1.), parent=e); mesh('PenBody', *lathe([(.0022, .011), (.0040, .017), (.0044, .040), (.0042, .118), (.0036, .121), (.0002, .121)], 32), paint('PenBlue', rgb, .22), parent=e); mesh('PenClip', *box(-.0012, .0012, .0042, .0062, .080, .119), paint('Steel', (.42, .41, .39), .33, 1.), False, e); mesh('PenKnob', *lathe([(.0022, .121), (.0022, .131), (.0002, .132)], 20), paint('Steel', (.42, .41, .39), .33, 1.), parent=e); return e
def ruled(w, h, step, seed, margin=None):   # a page of a log book
    im = rough_paper(w, h, (228, 219, 194), .03, seed).convert('RGB'); d = ImageDraw.Draw(im)
    for y in range(2 * step, h - step // 2, step): d.line((0, y, w, y), (160, 178, 190), 2)
    if margin: d.line((margin, 0, margin, h), (186, 96, 88), 3)
    return im
def s245():
    """After the credits: three glasses, tea in all three; the screws have a small box; an orange sleeve turns the radio down"""
    workshop(); bench_things(); work_light(120, (.02, 1.45, 1.98)); L = camera(42, 3.2); [tea_glass(at, .8) for at in ((-.34, 1.40, TOP), (-.12, 1.33, TOP), (.09, 1.42, TOP))]; r = random.Random(4); w = surf('BoxWood', 'plywood', .4, (.62, .46, .30), .7, .3); X, Y = -.52, 1.52
    [rounded(mesh('ScrewBox', *box(*q), w, True), .0012) for q in ((X - .045, X + .045, Y - .035, Y + .035, TOP, TOP + .004), (X - .045, X + .045, Y - .035, Y - .031, TOP, TOP + .026), (X - .045, X + .045, Y + .031, Y + .035, TOP, TOP + .026), (X - .045, X - .041, Y - .035, Y + .035, TOP, TOP + .026), (X + .041, X + .045, Y - .035, Y + .035, TOP, TOP + .026))]
    for k, o in enumerate(screws(34, 5)): o.location = (X + r.uniform(-.034, .034), Y + r.uniform(-.024, .024), TOP + .007 + .0045 * (k // 12)); o.rotation_quaternion = Euler((math.pi / 2 + r.uniform(-.3, .3), 0, r.uniform(0, 6.28))).to_quaternion()
    s = old_set((.44, 1.78, TOP), -.22); n = beside('Nigar', .62, .82, math.pi / 2 + .12, .22); n.curl('R', .5, .4); n.pose(Stand=1); at0 = s.matrix_basis; knob = at0 @ Vector((.19, -.222, .034)); top = at0 @ Vector((-.02, -.10, .292))
    def go(t, f):
        come = ease((t - 2.2) / .8); tap = math.exp(-((t - 3.35) / .06) ** 2); on = ease((t - 3.8) / .7); off = ease((t - 5.7) / .9); tip = Vector((.62, 1.18, .98)).lerp(top + Vector((0, -.02, .030 - .030 * tap)), come).lerp(knob, on).lerp(Vector((.70, 1.10, .95)), off); n.curl('R', mix(.75, .45, on), .45); n.pose(f, Stand=1)
        out = [n.hand('R', tip, Vector((-.25, .85, -.40)).lerp(Vector((-.30, .95, .05)), on), Vector((.1, .25, 1)), .150)]; at = Vector((-.62, .52, 1.26)).lerp(Vector((-.56, .60, 1.22)), ease(t / 7)); to = Vector((-.14, 1.50, .88)).lerp(Vector((.12, 1.60, .98)), ease((t - 1.8) / 2.2)); look(at, to, 0, .11, t, 61); L.data.dof.focus_distance = mix((at - Vector((-.12, 1.33, .85))).length, (at - knob).length, ease((t - 2.) / 1.2)); return out
    return go
def s252():
    """A white empty field; a pen writes Əli, so that it can be read"""
    dark((.02, .028, .045), .25); desk = surf('DeskIron', 'rusty_painted_metal', .8, (.24, .33, .33), .5, .3); mesh('DeskTop', *box(-1, 1, -.8, .8, -.03, 0), desk, False); im = Image.new('RGB', (2400, 1500), (206, 210, 204)); d = ImageDraw.Draw(im); g = (52, 62, 66)
    d.rectangle((0, 0, 2400, 190), (46, 66, 70)); d.text((90, 95), 'NÖVBƏNİ TƏHVİL ALDI', (220, 226, 220), font(84, True), 'lm'); d.text((2310, 95), 'GECƏ', (220, 226, 220), font(84), 'rm'); d.text((130, 330), 'AD', g, font(70, True), 'lm'); d.rounded_rectangle((120, 400, 2280, 1120), 26, (244, 246, 240), (96, 112, 114), 6); d.text((130, 1290), 'SƏBƏB', g, font(60, True), 'lm'); d.line((420, 1318, 2280, 1318), (130, 142, 142), 5)
    m, pen, shown = written('NameField', im, [('Əli', 640, 330, 760, (22, 32, 92), 1.5, 4.3)]); N = m.node_tree.nodes['Principled BSDF']; m.node_tree.links.new(N.inputs['Base Color'].links[0].from_socket, N.inputs['Emission Color']); N.inputs['Emission Strength'].default_value = .55; N.inputs['Roughness'].default_value = .18; W, H = .16, .10
    s = sheet('NameFieldM', W, H, m, None, 2); s.location.z = .0152; rounded(mesh('Tablet', *box(-W / 2 - .012, W / 2 + .012, -H / 2 - .012, H / 2 + .012, 0, .015), paint('TabletCase', (.035, .038, .040), .5), True), .004); p = pen_((.05, .055, .06)); L = camera(66, 5.); lamp('AREA', (-.7, .5, .9), (0, 0, 0), 9, .35, (1., .80, .58)); y_ = Body('You'); y_.root.location = (.20, -.62, -.20); y_.root.rotation_quaternion = Euler((0, 0, math.pi / 2 + .2)).to_quaternion(); y_.curl('R', .62, .45); y_.pose(Stand=1)
    def go(t, f):
        shown(t, f); x, y, up = pen(t); q = Vector(((x / 2400 - .5) * W, (.5 - y / 1500) * H, .0156)); far = ease((1.15 - t) / .9) + ease((t - 4.6) / .8); q += Vector((.05, -.06, .03)) * far + Vector((0, 0, .006)) * min(1, up); out = writes(y_, 'R', p, q, (.38, -.42, .82), .122, (-.42, .82, -.38), (.45, .1, .88))
        at = Vector((-.10, -.24, .36)).lerp(Vector((-.08, -.23, .335)), ease(t / 7)); to = Vector((.010, -.012, .015)); look(at, to, 0, .06, t, 62); L.data.dof.focus_distance = (at - to).length; return out
    return go
def s255():
    """After the credits: a new log book. One line stands there; the pen adds a small one below"""
    dark((.02, .026, .04), .22); mesh('TableL', *box(-1, 1, -.8, .8, -.03, 0), surf('LogTable', 'wood_table_worn', .9, (.52, .40, .30), None, .6), False); W, H = .21, .148; im = ruled(2520, 1776, 148, 8, 250); d = ImageDraw.Draw(im); d.text((1260, 92), 'NÖVBƏ JURNALI', (92, 88, 80), font(58, True), 'mm'); ink = (26, 34, 88)
    ImageDraw.Draw(im).text((300, 318), 'Altı nəfərlə əlaqə bərpa edildi.', ink, script(190)); m, pen, shown = written('LogPage', im, [('Növbəni tək adama verməyin.', 330, 640, 128, ink, 1.1, 4.5)]); mesh('BookUnder', *box(-W / 2 - .003, W / 2 + .003, -H / 2 - .003, H / 2 + .003, 0, .003), paint('BookCover', (.05, .09, .085), .55), True); mesh('BookPages', *box(-W / 2, W / 2, -H / 2, H / 2, .003, .0118), paint('PageEdge', (.68, .64, .54), .85), False); curve = lambda a, b: .0004 + .0030 * math.exp(-((b - H / 2) / .018) ** 2); s = sheet('LogPageM', W, H, m, None, 40, curve); s.location.z = .0120
    p = pen_(); L = camera(58, 4.5); lamp('AREA', (-.55, .55, .55), (0, 0, 0), 5.5, .22, (1., .74, .46)); r = beside('Nigar', .22, -.66, math.pi / 2 + .15, .2); r.root.location.z = -.18; r.curl('R', .62, .45); r.pose(Stand=1)
    def go(t, f):
        shown(t, f); x, y, up = pen(t); q = Vector(((x / 2520 - .5) * W, (.5 - y / 1776) * H, .0128)); far = ease((.8 - t) / .7) + ease((t - 4.7) / .7); q += Vector((.06, -.07, .03)) * far + Vector((0, 0, .005)) * min(1, up); out = writes(r, 'R', p, q, (.38, -.42, .82), .122, (-.42, .82, -.38), (.45, .1, .88))
        at = Vector((-.05, -.25, .30)).lerp(Vector((-.03, -.245, .285)), ease(t / 6)); to = Vector((.012, -.004, .012)); look(at, to, 0, .06, t, 63); L.data.dof.focus_distance = (at - to).length; return out
    return go
def boat(who=('You',), mine=True):
    """The steel motor boat on the night sea; its bow to +X, the bench at the stern. A little light from the instruments"""
    night(1.); old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(ROOT / 'Art/genesis/found/GX_MotorBoat.glb')); e = empty('BoatAt'); [setattr(o, 'parent', o.parent or e) for o in bpy.data.objects if o not in old and o != e]; night_sea(-.12, .5)
    out = {}
    for w in who: b = out[w] = Body(w, e, mine and w == 'You'); b.root.location = (-2.02, .34 if w == 'You' else -.34, .47); b.pose(Sit=1)
    lamp('AREA', (.40, .05, .78), (-1.9, .1, .6), 1.6, .22, (1., .74, .44), parent=e); lamp('AREA', (-3.6, 2.6, 3.2), (-1.8, 0, .5), 10., 1.6, (.40, .56, 1.), parent=e); return e, out
def rides(e, t):   # the sea under it, the motor in it
    e.location = Vector((0, 0, .035 * wobble(71, t, .55) + .0006 * math.sin(95 * t))); e.rotation_quaternion = Euler((.022 * wobble(72, t, .6), .020 * wobble(73, t, .5), 0)).to_quaternion(); return Matrix.LocRotScale(e.location, e.rotation_quaternion, None)
def shore_far(way, far=1500., lit=()):
    """The island from the sea at night: a black ridge, and on it small lights. way: the side it lies on. Returns the lights"""
    r = np.random.default_rng(12); n = 260; x = np.linspace(-1, 1, n); h = sum(r.uniform(.4, 1) * a * np.sin(x * f_ + r.uniform(0, 6)) for f_, a in ((3, 26), (7, 13), (17, 6), (41, 2.6), (97, 1.3))); h = np.maximum(3, (h + 62) * np.clip((1 - x ** 2) * 2.4, 0, 1)); d = Vector(way).normalized(); sd = Vector((-d.y, d.x, 0)); q = lambda u, z, k=0.: tuple(d * (far + k) + sd * u * far * .62 + Vector((0, 0, z)))
    mesh('RidgeFar', [q(a, -1) for a in x] + [q(a, b) for a, b in zip(x, h)], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], paint('RidgeBlack', (.006, .009, .013), 1.), False); out = []
    for u, z, size, rgb, much in lit: m = paint(f'Far{len(out)}', rgb, .5, glow=much); m.name = f'Far{len(out)}'; o = mesh('FarLight', *ball((0, 0, 0), size, (1, 1, 1), 8), m); o.location = q(u, z, -30); out.append(o)
    return out
def works_lights(seed=3):   # what is seen of the factory: rows of panes under a few higher lamps
    r = random.Random(seed); out = []
    for row in range(4):
        for k in range(9): out.append((-.11 + .026 * k + r.uniform(-.004, .004) + .012 * (row % 2), 7 + 9. * row, 1.0, (1., .70 + r.uniform(-.05, .05), .38), 11))
    return out + [(-.10 + .062 * k, 58 + r.uniform(-3, 9), 1.5, (1., .55, .30), 30) for k in range(4)]
def wake(e): r = np.random.default_rng(3); n = 90; foam = paint('Foam', (.50, .54, .58), .9, alpha=.5); parts = []; [parts.append(([(-3.3 - 26 * (i / n) ** 1.4, sd * (.25 + 2.4 * (i / n)) + w_ * (.10 + .22 * r.random()) * (1 - i / n), -.10) for i in range(n) for w_ in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)])) for sd in (-1, 1)]; return mesh('Wake', *join(parts), foam, False)
def s241():
    """In the boat, by the light of the instruments: he opens his hand, the marks of the nails have gone white"""
    e, b = boat(); y_ = b['You']; L = camera(62, 2.8); P = Vector((-1.62, .30, .80))
    def go(t, f):
        m = rides(e, t); k = ease((t - 1.0) / 1.5); y_.curl('L', mix(1.15, .16, k), mix(.8, .2, k)); y_.pose(f, Sit=1); out = [e, y_.hand('L', P + Vector((.075 * k, 0, .0)), (.93, -.16, .12), (.10, .05, -1.), .165)]; at = m @ Vector((-1.96, .30, 1.20)); to = m @ (P + Vector((.0, 0, 0)) + Vector((.045 * k, 0, 0))); look(at, to, 0, .30, t, 71); L.data.dof.focus_distance = (at - to).length; return out
    return go
def s242(clean=False):
    """Over the stern the lights of the factory grow small; one light under the fourth chimney goes out"""
    e, b = boat(()); wake(e); panes = [(.150 + .0075 * k, 21., 1.3, (1., .80, .52), 20) for k in range(8)] if clean else []; far = shore_far((-1, .05, 0), 1500., works_lights() + panes); L = camera(35, 4.)
    def go(t, f):
        m = rides(e, t); out = [e]; hid = [(o, t < 1.2 + .28 * k) for k, o in enumerate(far[-8:])] if clean else [(far[-1], t > 2.6)]; [setattr(o, 'scale', (1e-4,) * 3 if h else (1, 1, 1)) for o, h in hid]; out += [o for o, _ in hid]; at = m @ Vector((-.95, .20, 1.24)); look(at, m @ Vector((-6., .28, 1.10)), 0, .25, t, 72); L.data.dof.focus_distance = 60.; return out
    return go
def s243():
    """The receiver on his knee; the hand puts it away and picks it up again"""
    e, b = boat(); y_ = b['You']; L = camera(50, 2.8); r, knob, needle = receiver(e); y_.curl('R', .55, .45); y_.pose(Sit=1); knee = Vector((-1.60, .20, .72)); bench = Vector((-1.74, -.06, .50)); lay = Euler((0, -1.35, 0)).to_quaternion()
    def go(t, f):
        m = rides(e, t); k = ease((t - 2.4) / 1.3) * (1 - ease((t - 5.9) / 1.4)); c = knee.lerp(bench, k) + Vector((0, 0, .10 * math.sin(math.pi * k))); r.location = c; r.rotation_quaternion = lay; let = ease((t - 3.9) / .5) * (1 - ease((t - 5.2) / .5)); out = [e, r, y_.hand('R', c + Vector((.03, -.03, .045)) + Vector((-.02, .10, .10)) * let, (.80, -.45, -.25), (.25, .1, 1.), .150)]
        at = m @ Vector((-1.98, .36, 1.22)); to = m @ knee.lerp(bench, k * .85); look(at, to, 0, .30, t, 73); L.data.dof.focus_distance = (at - m @ c).length; return out
    return go
def s244():
    """A blue sleeve holds out the full lid; it leaves the picture and comes back empty"""
    e, b = boat(('You', 'Rauf')); y_, r = b['You'], b['Rauf']; L = camera(70, 2.8); lid, wv = cup_lid(.8); lid.parent = e; tea = next(o for o in bpy.data.objects if o.name.startswith('TeaTopM')); [(q.curl(k, .30, .25), q.pose(Sit=1)) for q, k in ((y_, 'R'), (r, 'L'))]; mid = Vector((-1.62, .02, .74))
    def go(t, f):
        m = rides(e, t); give = ease(t / 1.1); up = ease((t - 2.1) / .9); back = ease((t - 4.1) / .9); own = t >= 1.8; c = Vector((-1.55, -.22, .70)).lerp(mid, give).lerp(Vector((-1.80, .30, 1.30)), up * (1 - back)); lid.location = c; tea.scale = (1, 1, 1) if t < 3.4 else (1e-4,) * 3; ripple(wv, t, f)
        out = [e, lid, tea, clasped(r, 'L', f, (c if not own else mid) + Vector((0, 0, .013)) + Vector((-.06, -.20, -.08)) * ease((t - 1.8) / .7), (0, .10, 1), .037, (.45, .85, 0), 1 - .75 * ease((t - 1.75) / .35), -.016, off=.054), clasped(y_, 'R', f, c + Vector((0, 0, .013)) + Vector((-.10, .20, .03)) * (1 - ease((t - .7) / .9)), (0, -.10, 1), .037, (-.10, -1, 0), .25 + .75 * ease((t - 1.35) / .35), -.016, off=.054)]
        at = m @ Vector((-1.10, .42, 1.06)); to = m @ (mid + Vector((-.02, 0, .02))); look(at, to, 0, .25, t, 74); L.data.dof.focus_distance = (at - to).length; return out
    return go
def s254():
    """From the leaving boat the far lights go out row by row, until only the lighthouse is left; one white band turns over the sea"""
    e, b = boat(()); wake(e); far = shore_far((-1, .05, 0), 1500., works_lights()); L = camera(35, 4.); T_ = Vector((-1430, 330, 62)); mesh('TowerFar', *shifted(lathe([(3.4, -62), (2.4, 0), (2.9, .5), (2.9, 3.), (.1, 5)], 20), T_), paint('RidgeBlack', (.006, .009, .013), 1.), False); lamp_ = mesh('TowerLamp', *ball(tuple(T_ + Vector((0, 0, 1.6))), 2.4, (1, 1, 1), 10), paint('TowerLit', (1., .86, .62), .5, glow=60), False); bm, m_ = beam(1700., .8, 60., .55, 900.); bm.location = T_ + Vector((0, 0, 1.6))
    def go(t, f):
        m = rides(e, t); out = [e, bm]; a = -.9 + .62 * t
        for k, o in enumerate(far): row = 4 if k >= 36 else 3 - k // 9; o.scale = (1e-4,) * 3 if t > (.7 + .75 * row + .05 * (k % 9)) else (1, 1, 1); out.append(o)
        d = Vector((math.cos(a), math.sin(a), -.030)).normalized(); bm.rotation_quaternion = d.to_track_quat('Z', 'Y'); keyed(m_, .55, f); turn = mix(.02, -.16, ease((t - 1.5) / 4.5)); at = m @ Vector((-.95, .20, 1.24)); look(at, at + Vector((-math.cos(turn), -math.sin(turn), -.025)) * 10, 0, .25, t, 75); L.data.dof.focus_distance = 60.; return out
    return go
for q in (241, 242, 243, 244, 245, 252, 254, 255): SHOTS[q] = globals()[f's{q}']; EXPOSE[q] = {241: 3.9, 242: .5, 243: 4., 244: 3.4, 245: .8, 254: .6}.get(q, .3)
SHOTS[1242] = lambda: s242(True); SECONDS[1242] = 5; EXPOSE[1242] = .5   # the same for who kept the air clean: a row of roof panes opens
