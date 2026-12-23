# The four endings, C24 to C27 of design/kino/kadrlar-0.9.1.md, here as 241 to 274. Read by prologue.py after lamp.py.
SECONDS.update({245: 7, 252: 7, 255: 6})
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
for q in (245, 252, 255): SHOTS[q] = globals()[f's{q}']; EXPOSE[q] = {245: .8}.get(q, .3)
