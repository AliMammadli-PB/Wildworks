# Things for the film's scenes before the flight: the workshop, the light table, the hangar. Read by prologue.py into film.py's own names. Metres, Z up.
# CC0 things come from Poly Haven through fetch.py; the rest is made here.
THINGS = ROOT / 'Art/film/cache/haven'
def surf(name, tex, metres=1., tint=(1, 1, 1), rough=None, bump=.4, dark=None, mix_=0., coat=0., metal=0., world=False):
    """A photographed surface pressed on from all sides. dark, mix_: a colour laid over it and how much; coat: a wet or lacquered skin"""
    if name in mats and mats[name].name in bpy.data.materials: return mats[name]
    m = bpy.data.materials.new(name); mats[name] = m; m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; L = t.links.new; N = t.nodes.new
    c = N('ShaderNodeTexCoord'); s = N('ShaderNodeMapping'); s.inputs['Scale'].default_value = [1 / metres] * 3; g = N('ShaderNodeNewGeometry'); L(g.outputs['Position'] if world else c.outputs['Object'], s.inputs[0])
    def pic(kind, data):
        i = N('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(THINGS / tex / f'{kind}.jpg'), check_existing=True); i.projection = 'BOX'; i.projection_blend = .25; L(s.outputs[0], i.inputs[0])
        if data: i.image.colorspace_settings.name = 'Non-Color'
        return i.outputs[0]
    k = N('ShaderNodeMix'); k.data_type = 'RGBA'; k.blend_type = 'MULTIPLY'; k.inputs[0].default_value = 1.; L(pic('diff', False), k.inputs[6]); k.inputs[7].default_value = (*tint, 1); out = k.outputs[2]
    if dark: q = N('ShaderNodeMix'); q.data_type = 'RGBA'; q.inputs[0].default_value = mix_; L(out, q.inputs[6]); q.inputs[7].default_value = (*dark, 1); out = q.outputs[2]
    L(out, b.inputs['Base Color']); b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .08
    if rough is None and (THINGS / tex / 'rough.jpg').exists(): L(pic('rough', True), b.inputs['Roughness'])
    else: b.inputs['Roughness'].default_value = rough or .7
    if bump and (THINGS / tex / 'disp.jpg').exists(): u = N('ShaderNodeBump'); u.inputs['Distance'].default_value = .012 * metres; u.inputs['Strength'].default_value = bump; L(pic('disp', True), u.inputs['Height']); L(u.outputs[0], b.inputs['Normal'])
    return m
def picture_on(name, im, rough=.6, through=0., alpha=False, glow=0.):   # a sheet with a drawn picture (PIL image) laid on by its UVs
    if name in mats and mats[name].name in bpy.data.materials: return mats[name]
    m = paint(name, (1, 1, 1), rough, through=through); t = m.node_tree; a = np.asarray(im.convert('RGBA'), np.float32)[::-1] / 255; i = bpy.data.images.new(name, im.width, im.height, alpha=True); i.pixels.foreach_set(a.ravel()); i.pack(); x = t.nodes.new('ShaderNodeTexImage'); x.image = i; b = t.nodes['Principled BSDF']; t.links.new(x.outputs[0], b.inputs['Base Color'])
    if through: t.links.new(x.outputs[0], next(n for n in t.nodes if n.type == 'BSDF_TRANSLUCENT').inputs[0])
    if alpha: t.links.new(x.outputs[1], b.inputs['Alpha'])
    if glow: t.links.new(x.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = glow
    return m
def sheet(name, w, h, mat, parent=None, n=24, wave=None):   # flat, its picture upright when seen from above with +Y up; wave(x, y): how high it lies there
    v = [((i / n - .5) * w, (j / n - .5) * h, wave((i / n - .5) * w, (j / n - .5) * h) if wave else 0) for j in range(n + 1) for i in range(n + 1)]; f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]; o = mesh(name, v, f, mat, parent=parent); u = o.data.uv_layers.new().data
    for q in o.data.polygons:
        for l in q.loop_indices: c = o.data.vertices[o.data.loops[l].vertex_index].co; u[l].uv = (c.x / w + .5, c.y / h + .5)
    o.rotation_mode = 'QUATERNION'; return o
def thing(name, at=(0, 0, 0), turn=0., size=1., only=None, rot=None, parent=None):
    """A Poly Haven thing on an empty; returns the empty and its parts by name"""
    p = THINGS / name; g = sorted(p.glob('*.gltf'))[-1]; old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(g)); new = [o for o in bpy.data.objects if o not in old]; e = empty(name, parent); e.location = at; e.scale = [size] * 3; e.rotation_quaternion = Euler(rot or (0, 0, turn)).to_quaternion(); got = {}
    for o in new:
        if only and o.type == 'MESH' and not any(q in o.name for q in only): bpy.data.objects.remove(o); continue
        if o.parent is None: o.parent = e
        got[o.name.split('.')[0]] = o
    return e, got
def lathe(prof, n=48, close=False):   # (radius, height) from below to above
    v = [(r * math.cos(6.28318 * i / n), r * math.sin(6.28318 * i / n), z) for r, z in prof for i in range(n)]; f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(prof) - 1) for i in range(n)]
    if close: f += [tuple(range(n))[::-1], tuple(range((len(prof) - 1) * n, len(prof) * n))]
    return v, f
def shifted(p, at, m=None): return [tuple((m @ Vector(q) if m else Vector(q)) + Vector(at)) for q in p[0]], p[1]
def rounded(o, r=.004, seg=3): b = o.modifiers.new('Edge', 'BEVEL'); b.width = r; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = .6; o.modifiers.new('N', 'WEIGHTED_NORMAL').keep_sharp = True; return o
def block(name, w, d, h, mat, at=(0, 0, 0), r=.004, parent=None): o = mesh(name, *box(-w / 2, w / 2, -d / 2, d / 2, 0, h), mat, True, parent); o.location = at; return rounded(o, r)
def glass(name='Glass', rgb=(.98, 1., .99), rough=0., ior=1.48):
    if name in mats and mats[name].name in bpy.data.materials: return mats[name]
    m = paint(name, rgb, rough); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Transmission Weight'].default_value = 1.; b.inputs['IOR'].default_value = ior; return m
def lamp(kind, at, to, watts, size=.1, rgb=(1, .72, .42), spread=None, parent=None):
    q = bpy.data.lights.new('L', kind); q.energy = watts; q.color = rgb
    if kind == 'AREA': q.size = size if not hasattr(size, '__len__') else size[0]; (setattr(q, 'shape', 'RECTANGLE'), setattr(q, 'size_y', size[1])) if hasattr(size, '__len__') else None
    else: q.shadow_soft_size = size
    if spread and kind == 'SPOT': q.spot_size = spread; q.spot_blend = .6
    o = bpy.data.objects.new('L', q); S.collection.objects.link(o); o.parent = parent; o.location = at; o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat('-Z', 'Y').to_euler(); return o
def dark(rgb=(.02, .03, .05), much=.05): w = S.world; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (*rgb, 1); b.inputs[1].default_value = much
def dusty(size=(8, 8, 3.2), at=(0, 0, 1.6), much=.012):   # the air of a room, so that a lamp has a cone
    o = mesh('Air', *box(-size[0] / 2, size[0] / 2, -size[1] / 2, size[1] / 2, -size[2] / 2, size[2] / 2)); o.location = at; m = bpy.data.materials.new('Air'); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes['Principled BSDF']); v = t.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = much; v.inputs['Anisotropy'].default_value = .5; t.links.new(v.outputs[0], t.nodes['Material Output'].inputs['Volume']); o.data.materials.append(m); return o

def through(xs, ys):   # a smooth line through points, never swinging past them (Fritsch and Carlson)
    x, y = np.asarray(xs, float), np.asarray(ys, float); h = np.diff(x); d = np.diff(y, axis=0) / (h if y.ndim == 1 else h[:, None]); m = np.concatenate([d[:1], np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / np.where(d[:-1] + d[1:] == 0, 1, d[:-1] + d[1:]), 0), d[-1:]])
    def at(q): q = np.asarray(q, float); i = np.clip(np.searchsorted(x, q) - 1, 0, len(x) - 2); w = h[i]; t = (q - x[i]) / w; (t, w) = (t, w) if y.ndim == 1 else (t[:, None], w[:, None]); return (2 * t ** 3 - 3 * t * t + 1) * y[i] + (t ** 3 - 2 * t * t + t) * w * m[i] + (3 * t * t - 2 * t ** 3) * y[i + 1] + (t ** 3 - t * t) * w * m[i + 1]
    return at

# ---- on the bench
def tea_glass(at, tea=.8, parent=None, saucer_=True):
    """The pear-shaped glass tea is drunk from here, 9 cm high, on its saucer"""
    e = empty('Tea', parent); e.location = at; out = [(.0, .0), (.021, .0), (.0235, .002), (.0235, .006), (.021, .012), (.0255, .022), (.0285, .032), (.0275, .044), (.0235, .055), (.0215, .062), (.0225, .072), (.0265, .084), (.0285, .091)]; q = np.array(out)
    z = np.r_[np.linspace(.002, .091, 46)]; r = through(q[2:, 1], q[2:, 0])(z); prof = [(.0005, 0.), (.021, 0.)] + list(zip(r, z)); inner = [(float(a) - .0013, float(b)) for a, b in zip(r, z) if b > .0115][::-1]; o = mesh('Armudu', *lathe(prof + [(r[-1] - .0004, .0916)] + inner + [(.012, .0098), (.0005, .0092)]), glass('GlassTea'), parent=e); base = .006 if saucer_ else 0; o.location.z = base
    top = .0115 + (.086 - .0115) * tea; tz = np.linspace(.0100, top, 30); tr = np.interp(tz, z, r) - .00115; tr[0] = .012; tm = glass('TeaLiquid', (.80, .26, .035), 0., 1.34); s = mesh('TeaIn', *lathe([(.0005, .0095)] + list(zip(tr, tz)) + [(.0005, top)]), tm, parent=e); s.location.z = base
    if saucer_: saucer((0, 0, 0), e)
    return e
def saucer(at, parent=None):
    pr = [(.0005, .0025), (.024, .0025), (.030, .0035), (.042, .009), (.054, .0145), (.0565, .0165), (.0560, .0180), (.053, .0162), (.041, .0112), (.030, .0062), (.024, .0054), (.0005, .0054)]; from PIL import Image, ImageDraw
    m = paint('China', (.80, .77, .70), .16); o = mesh('Saucer', *lathe([(.022, 0), (.024, 0), (.0245, .0025)] + pr[2:], 72), m, parent=parent); o.location = at; g = mesh('Rim', *lathe([(.0535, .0166), (.0548, .0174), (.0561, .0181), (.0566, .0172)], 72), paint('Gilt', (.62, .40, .13), .28, 1.), parent=o); g.scale = (1.0015, 1.0015, 1.002); g.location.z = .0003; h = mesh('Ring', *lathe([(.0452, .0129), (.0463, .0135)], 72), paint('Cobalt', (.02, .05, .22), .2), parent=o); h.location.z = .0004; return o
def screw(long=.014):   # pan head with a cross in it, a turning thread
    v, f = lathe([(.0002, -.0006), (.0030, -.0004), (.0036, .0004), (.0033, .0014), (.0022, .0022), (.0002, .0025)], 20); n = 14; turns = int(long / .0011); a, b = [], []
    for k in range(turns * n + 1): z = -k * .0011 / n; th = 6.28318 * k / n; tip = min(1, (long + z) / .003 + .15); a += [(rr * tip * math.cos(th), rr * tip * math.sin(th), z + dz) for rr, dz in ((.00125, .00040), (.00180, 0), (.00125, -.00040))]
    for k in range(turns * n): b += [(3 * k + j, 3 * k + 3 + j, 3 * k + 4 + j, 3 * k + 1 + j) for j in (0, 1)]
    c = lathe([(.0013, 0), (.0013, -long + .002), (.0002, -long)], 12); g = box(-.0021, .0021, -.0004, .0004, .0016, .00275); g2 = box(-.0004, .0004, -.0021, .0021, .0016, .00275)
    me = join([(v, f), (a, b), c]); o = mesh('Screw', *me, paint('Steel', (.42, .41, .39), .33, 1.)); x = mesh('Slot', *join([g, g2]), paint('SlotDark', (.02, .018, .015), .7), False, o); return o
def screws(n, seed=2):   # copies of one, as a heap would hold them: [(object)]
    a = screw(); s = a.children[0]; out = [a]
    for _ in range(n - 1): b = a.copy(); c = s.copy(); [S.collection.objects.link(q) for q in (b, c)]; c.parent = b; out.append(b)
    for o in out: o.rotation_mode = 'QUATERNION'
    return out
def headphones(parent=None):
    """An old studio pair, its band along Z, the cups at y -+.075, the open end down"""
    e = empty('Phones', parent); blk = paint('Phone', (.022, .021, .02), .45); pad = paint('PhonePad', (.03, .024, .02), .75); al = paint('Alu', (.55, .54, .52), .34, 1.)
    band = [(0, .078 * math.cos(a), .02 + .088 * math.sin(a)) for a in np.linspace(0, math.pi, 32)]; v, f = tube(band, .0075, 12); mesh('Band', [(x * 2.4, y, z) for x, y, z in v], f, pad, parent=e)
    for s in (1, -1):
        turn_ = Matrix.Rotation(s * math.pi / 2, 3, 'X').inverted(); cup = lathe([(.0005, .026), (.026, .025), (.034, .021), (.038, .012), (.038, .0)], 40); o = mesh('Cup', *shifted(cup, (0, s * .072, -.018), turn_), blk, parent=e); gr = lathe([(.0005, .0268), (.019, .0262), (.021, .0252)], 40); mesh('Grille', *shifted(gr, (0, s * .072, -.018), turn_), al, parent=e)
        ring = [(.027 * math.cos(a), 0, .027 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 41)]; mesh('Pad', *shifted(tube(ring, .0105, 12, False), (0, s * .064, -.018)), pad, parent=e); mesh('Arm', *join([tube([(d, s * .080, .02), (d, s * .080, -.004)], .0017, 8) for d in (.008, -.008)]), al, parent=e)
    return e
def wire(pts, r=.0022, mat=None, parent=None, n=80):   # a cable that sags through these points
    p = np.array(pts, float)
    q = through(np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))], p)(np.linspace(0, np.linalg.norm(np.diff(p, axis=0), axis=1).sum(), n)); return mesh('Wire', *tube(q, r, 8), mat or paint('Cable', (.015, .014, .014), .5), parent=parent)
def font(size, bold=False):
    from PIL import ImageFont
    for f in ([f'/usr/share/fonts/truetype/dejavu/DejaVuSans{"-Bold" if bold else ""}.ttf', f'C:/Windows/Fonts/{"arialbd" if bold else "arial"}.ttf']):
        if Path(f).exists(): return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)
def meter_face():
    from PIL import Image, ImageDraw
    im = Image.new('RGB', (512, 320), (236, 196, 128)); d = ImageDraw.Draw(im); c = (256, 330); at = lambda a, r: (c[0] + r * math.sin(a), c[1] - r * math.cos(a)); d.arc((c[0] - 230, c[1] - 230, c[0] + 230, c[1] + 230), -90 - 48, -90 + 20, (30, 24, 18), 5); d.arc((c[0] - 230, c[1] - 230, c[0] + 230, c[1] + 230), -90 + 20, -90 + 48, (170, 24, 14), 12)
    for k, s in enumerate(('20', '10', '7', '5', '3', '1', '0', '2', '3')): a = math.radians(-46 + k * 11.4); d.line((*at(a, 226), *at(a, 252)), (30, 24, 18) if k < 6 else (170, 24, 14), 5); d.text(at(a, 274), s, (30, 24, 18) if k < 6 else (170, 24, 14), font(26, True), 'mm')
    d.text((256, 190), 'VU', (30, 24, 18), font(44, True), 'mm'); return im
def reel(name, r=.089, tape=1., label=None, parent=None):   # a clear plastic reel lying in the XZ plane, its face to -Y; tape: how full
    e = empty(name, parent); face = Matrix.Rotation(math.pi / 2, 3, 'X'); cl = glass('ReelClear', (.93, .95, .95), .05); n = 96; hub = .032
    for y in (-.0045, .0045):   # each side a plate with three windows
        v, f = [], []
        rr = np.linspace(.030, r, 9)
        for q in rr: v += [(q * math.cos(6.28318 * i / n), y, q * math.sin(6.28318 * i / n)) for i in range(n)]
        for k in range(8):
            for i in range(n):
                if 1 <= k <= 5 and (i % 32) > 5 + 2 * (5 - k) * .6 and (i % 32) < 26: continue
                f.append((k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i))
        o = mesh('Side', v, f, paint('ReelPlate', (.62, .63, .62), .3, .9), False, e); t = o.modifiers.new('T', 'SOLIDIFY'); t.thickness = .0012; t.offset = 0
    full = hub + (r - .006 - hub) * tape; mesh('Tape', *shifted(lathe([(hub, -.0033), (full, -.0033), (full + .0002, 0), (full, .0033), (hub, .0033)], 128), (0, 0, 0), face), paint('Tape', (.055, .026, .014), .22), parent=e); mesh('Hub', *shifted(lathe([(.006, -.0052), (hub, -.0052), (hub, .0052), (.006, .0052)], 64), (0, 0, 0), face), paint('HubW', (.70, .66, .56), .4), parent=e)
    if label:
        from PIL import Image, ImageDraw
        im = Image.new('RGB', (300, 120), (222, 208, 168)); d = ImageDraw.Draw(im); d.text((150, 60), label, (32, 40, 90), font(64, True), 'mm'); d.line((14, 104, 286, 104), (150, 40, 30), 4); q = sheet('Label', .034, .0136, picture_on('Label' + label, im, .8), e, 2); q.location = (0, -.0056, .021); q.rotation_quaternion = Euler((math.pi / 2, 0, 0)).to_quaternion()
    return e
def tape_machine(at, turn=0., left=1., right=.1, label=None, lit=1., rec=False):
    """A reel recorder standing upright, its face to -Y, 42 x 20 x 46 cm. Returns the empty and what moves: reels, needles, keys"""
    e = empty('Recorder'); e.location = at; e.rotation_quaternion = Euler((0, 0, turn)).to_quaternion(); W, D, Hh = .42, .19, .46; wood = surf('Walnut', 'wood_table_worn', .9, (.55, .36, .24), .42, .2, coat=.15); al = paint('DeckAlu', (.50, .49, .47), .36, 1.); blk = paint('DeckBlack', (.02, .02, .021), .42)
    rounded(mesh('Case', *box(-W / 2, W / 2, -D + .012, 0, 0, Hh), wood, True, e), .008); rounded(mesh('Deck', *box(-W / 2 + .012, W / 2 - .012, -D, -D + .02, .125, Hh - .012), al, True, e), .003); rounded(mesh('Panel', *box(-W / 2 + .012, W / 2 - .012, -D - .003, -D + .02, .012, .122), blk, True, e), .003)
    y = -D - .009; A_ = reel('ReelL', tape=left, label=label, parent=e); A_.location = (-.102, y, .335); B_ = reel('ReelR', tape=right, parent=e); B_.location = (.102, y, .335); front = Matrix.Rotation(math.pi / 2, 3, 'X')
    for x in (-.102, .102): mesh('Spindle', *shifted(lathe([(.0055, 0), (.0055, .014), (.009, .015), (.009, .021), (.0005, .022)], 24), (x, y + .008, .335), front), al, parent=e)
    rounded(mesh('Heads', *box(-.072, .072, -D - .030, -D, .150, .205), blk, True, e), .006); mesh('HeadLine', *box(-.066, .066, -D - .0312, -D - .029, .196, .1985), al, False, e); mesh('Capstan', *shifted(lathe([(.012, 0), (.012, .019), (.0005, .020)], 32), (.090, -D, .170), front), paint('PinchRubber', (.02, .018, .017), .6), parent=e); mesh('Guides', *join([shifted(lathe([(.006, 0), (.006, .016), (.0085, .0165), (.0085, .019), (.0005, .0195)], 24), (x, -D, .190), front) for x in (-.175, -.098, .112, .175)]), al, parent=e)
    lr = .032 + .051 * left; rr = .032 + .051 * right; path = [(-.102 - lr * .98, y, .335 - .2 * lr), (-.181, y, .190), (-.098, y, .1835), (-.06, y - .010, .176), (.06, y - .010, .176), (.106, y, .1835), (.181, y, .190), (.102 + rr * .98, y, .335 - .2 * rr)]; v, f = [], []
    for k, p in enumerate(path): v += [(p[0], p[1] - .0032, p[2]), (p[0], p[1] + .0032, p[2])]; f += [(2 * k - 2, 2 * k - 1, 2 * k + 1, 2 * k)] if k else []
    mesh('Run', v, f, paint('Tape', (.055, .026, .014), .22), False, e)
    need = []
    for x in (-.145, -.055):
        rounded(mesh('Bezel', *box(x - .040, x + .040, -D - .009, -D, .058, .112), al, True, e), .002); q = sheet('Meter', .070, .044, picture_on('MeterFace', meter_face(), .5, glow=.9 * lit), e, 2); q.location = (x, -D - .0095, .085); q.rotation_quaternion = Euler((math.pi / 2, 0, 0)).to_quaternion(); w = empty('Needle', e); w.location = (x, -D - .0105, .0625); mesh('NeedleLine', *box(-.0004, .0004, -.0002, .0002, 0, .037), paint('NeedleC', (.03, .01, .01), .5), False, w); need.append(w)
        g = mesh('MeterGlass', [(x - .037, -D - .013, .061), (x + .037, -D - .013, .061), (x + .037, -D - .013, .109), (x - .037, -D - .013, .109)], [(0, 1, 2, 3)], glass('Pane', (1, 1, 1), .02, 1.05), False, e)
    keys = []
    for k in range(5): o = block(f'Key{k}', .0225, .014, .028, paint('KeyCap', (.72, .69, .60), .38) if k != 4 else paint('KeyRed', (.50, .035, .02), .35), (.020 + k * .0265, -D - .006, .022), .0025, e); keys.append(o)
    for x in (.026, .074, .122): mesh('Knob', *shifted(lathe([(.0165, 0), (.0165, .004), (.0145, .005), (.0140, .018), (.0125, .020), (.0005, .0203)], 40), (x, -D - .003, .085), front), al, parent=e); mesh('KnobMark', *box(x - .0006, x + .0006, -D - .0236, -D - .0228, .087, .096), paint('KeyRed', (.50, .035, .02), .35), False, e)
    mesh('Lamp', *shifted(ball((0, 0, 0), .0045), (.168, -D - .004, .085)), paint('RecLamp' if rec else 'OnLamp', (1., .05, .02) if rec else (1., .55, .15), .3, glow=14 * lit), parent=e); return e, (A_, B_), need, keys
def fan(at, turn=0., size=1.):   # an iron desk fan, blowing along its +X
    e = empty('Fan'); e.location = at; e.scale = [size] * 3; e.rotation_quaternion = Euler((0, 0, turn)).to_quaternion(); g = paint('FanGreen', (.055, .10, .085), .38, .2); al = paint('FanChrome', (.55, .55, .54), .28, 1.); mesh('Foot', *lathe([(.085, 0), (.085, .012), (.070, .022), (.022, .034), (.015, .05), (.013, .19), (.0005, .195)], 48), g, parent=e); ax = Matrix.Rotation(math.pi / 2, 3, 'Y'); mesh('Motor', *shifted(lathe([(.0005, -.11), (.028, -.108), (.046, -.09), (.050, -.05), (.048, -.01), (.026, .0), (.0005, .001)], 40), (0, 0, .23), ax), g, parent=e)
    ring = lambda x, r, w: tube([(x, r * math.cos(a), .23 + r * math.sin(a)) for a in np.linspace(0, 6.28318, 61)], w, 6, False); bars = [ring(.055, .150, .0032), ring(.105, .125, .0016), ring(.115, .085, .0014), ring(.120, .045, .0014)]
    for k in range(24): a = 6.28318 * k / 24; bars += [tube([(x, r * math.cos(a), .23 + r * math.sin(a)) for x, r in ((-.005, .035), (.02, .11), (.055, .150), (.105, .125), (.118, .07), (.121, .022))], .0012, 5)]
    mesh('Cage', *join(bars), al, parent=e); mesh('Badge', *shifted(lathe([(.022, 0), (.021, .004), (.0005, .006)], 32), (.119, 0, .23), ax), g, parent=e); b = empty('Blades', e); b.location = (.05, 0, .23); v, f = [], []
    for k in range(4):
        a0 = k * math.pi / 2; n0 = len(v)
        for i in range(8):
            r = .02 + .115 * i / 7; w = .55 * math.sin(math.pi * (i + 1.3) / 9.2) + .22
            for j in range(5): u = (j / 4 - .5) * w * 1.7; v.append((.020 * (j / 4 - .5) * 2 * (1 - .3 * i / 7), r * math.cos(a0 + u), r * math.sin(a0 + u)))
        f += [(n0 + i * 5 + j, n0 + i * 5 + j + 1, n0 + i * 5 + j + 6, n0 + i * 5 + j + 5) for i in range(7) for j in range(4)]
    o = mesh('Blade', v, f, al, parent=b); o.modifiers.new('T', 'SOLIDIFY').thickness = .0012; mesh('Boss', *shifted(lathe([(.024, -.012), (.024, .010), (.014, .02), (.0005, .022)], 32), (0, 0, 0), ax), al, parent=b); return e, b
def toy_plane(at):
    """Their own plane once more, a wooden one of a hand's length, on a thread; the origin is where the thread is tied"""
    e, q = bring('Plane'); PARTS[e.name] = q; e.scale = [.030] * 3; h = empty('ToyAt'); h.location = at; e.parent = h; e.location = (0, 0, -.085); cream, red, tin = paint('ToyCream', (.62, .52, .36), .42), paint('ToyRed', (.42, .05, .03), .38), paint('ToyDark', (.05, .04, .035), .5)
    for n, o in q.items():
        if o.type != 'MESH': continue
        o.hide_render = any(k in n for k in ('Cracked', 'Holed'))
        for i, m in enumerate(o.data.materials): k = m.name.lower(); o.data.materials[i] = tin if any(w in k for w in ('glass', 'clear', 'rubber', 'black', 'gauge', 'seat', 'lining', 'screen')) else red if any(w in k for w in ('tail', 'fin', 'cowl', 'wing')) else cream
    mesh('Thread', *join([tube([(0, 0, 0), (0, 0, 1.2)], .0006, 5), tube([(0, 0, 0), (.035, 0, -.045)], .0005, 5), tube([(0, 0, 0), (-.05, 0, -.045)], .0005, 5)]), paint('ThreadW', (.6, .56, .46), .9), parent=h); return h
def roller_door(w=3., h=2.5, at=(0, 0, 0)):
    """An iron door of slats in the XZ plane, both sides seen. Returns a function: how far it is up (metres)"""
    pitch = .075; n = int(h / pitch) + 2; prof = [(0, 0), (.012, .006), (.019, .020), (.021, .0375), (.019, .055), (.012, .069), (0, .075)]; v, f = [], []; m = len(prof); m_ = surf('DoorIron', 'rusty_painted_metal', 1.4, (.62, .72, .74), None, .5, metal=.25)
    for k in range(n):
        for y, z in prof: v += [(-w / 2, -y, k * pitch + z), (w / 2, -y, k * pitch + z)]
    t = n * m; f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(t - 1)]; o = mesh('Shutter', v, f, m_); o.location = at; o.modifiers.new('T', 'SOLIDIFY').thickness = .002; bar = rounded(mesh('Foot', *box(-w / 2, w / 2, -.030, .012, -.012, .055), surf('BarIron', 'rusty_painted_metal', .8, (.45, .5, .5), None, .4), True, o), .003); mesh('Seal', *box(-w / 2, w / 2, -.018, .002, -.022, -.011), paint('Rubber', (.015, .015, .015), .8), False, o)
    hand_ = mesh('Handle', *tube([(-.07, -.030, .03), (-.07, -.075, .03), (.07, -.075, .03), (.07, -.030, .03)], .007, 10), paint('Steel', (.42, .41, .39), .33, 1.), parent=o); jamb = surf('JambIron', 'rusty_painted_metal', 1., (.35, .38, .38), None, .4)
    for s in (-1, 1): rounded(mesh('Rail', *box(s * w / 2 - .035, s * w / 2 + .055, -.055, .055, 0, h + .3), jamb, True), .004).location = at
    base = Vector(at); return o, lambda up: setattr(o, 'location', base + Vector((0, 0, up + .022)))
