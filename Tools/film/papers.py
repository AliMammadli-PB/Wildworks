# Every paper of the scenes before the flight, drawn: the new chart, three clear sheets, the old chart, the sheet of SAHİL 4, the flight plan. Our own coast; no real place, no real maker.
from PIL import Image, ImageDraw, ImageFilter, ImageFont
def serif(size, bold=False, slant=False):
    for f in (f'/usr/share/fonts/truetype/dejavu/DejaVuSerif{"-Bold" if bold else ""}.ttf', f'/usr/share/fonts/truetype/liberation/LiberationSerif-{"BoldItalic" if bold and slant else "Bold" if bold else "Italic" if slant else "Regular"}.ttf', f'C:/Windows/Fonts/times{"bi" if bold and slant else "bd" if bold else "i" if slant else ""}.ttf'):
        if Path(f).exists() and (not slant or 'DejaVu' not in f): return ImageFont.truetype(f, size)
    return font(size, bold)
W_, H_ = 5040, 3600                       # the chart, .84 x .60 m: six dots to the millimetre
HARBOUR, SALT, CAPE, MEET = (.150, .335), (.300, .860), (.215, .115), (.700, .480)   # parts of the sheet, from its upper left
def coast(seed=3):   # the land lies along the left side and turns along the foot; points from above to below
    r = np.random.default_rng(seed); key_ = np.array([(.16, -.02), (.19, .06), (.235, .105), (.205, .16), (.13, .22), (.105, .30), (.150, .325), (.158, .36), (.12, .40), (.135, .50), (.19, .60), (.205, .70), (.245, .79), (.30, .845), (.37, .87), (.46, .905), (.56, .925), (.68, .965), (.80, 1.02)]); s = np.linspace(0, len(key_) - 1, 900); p = np.stack([np.interp(s, range(len(key_)), key_[:, k]) for k in (0, 1)], -1)
    for a, n in ((.012, 40), (.005, 130), (.002, 400)): q = r.normal(0, a, (n, 2)); p += np.stack([np.interp(np.linspace(0, n - 1, 900), range(n), q[:, k]) for k in (0, 1)], -1)
    return p
def rough_paper(w, h, tone, spots=.05, seed=1, dirt=0.):
    r = np.random.default_rng(seed); a = np.empty((h, w, 3), np.float32); a[:] = tone
    for c, much in ((8, .5), (40, .3), (200, .2)): q = np.asarray(Image.fromarray((r.random((max(2, c * h // w), c)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32)[..., None] / 255 - .5; a *= 1 + q * much * spots * 4; a -= q.clip(0) * dirt * np.array([20, 40, 60], np.float32)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))
def soundings(d, land_, ink, size, n, seed, keep=None):
    r = np.random.default_rng(seed); o = Image.new('L', (1000, 1000)); ImageDraw.Draw(o).polygon([(float(x) * 1000, float(y) * 1000) for x, y in land_], 255); o = np.asarray(o) > 0
    for x, y in r.random((n, 2)) * .94 + .03:
        if o[int(y * 1000), int(x * 1000)] or keep and keep(x, y): continue
        far = min(np.hypot(*(land_[:900] - (x, y)).T)); d.text((x * W_, y * H_), str(max(2, int(far * 210 * r.uniform(.8, 1.2)))), ink, serif(size, slant=True), 'mm')
def new_chart(sheets=False, hole=True):
    """The blank place in it is where the island lies"""
    im = rough_paper(W_, H_, (226, 235, 238), .03); d = ImageDraw.Draw(im); c = coast(); land_ = np.vstack([c, [(-.02, 1.02), (-.02, -.02)]]); P = lambda q: [(float(x) * W_, float(y) * H_) for x, y in q]
    for k, tone in ((420, (206, 224, 233)), (230, (187, 213, 227)), (110, (166, 200, 220))): d.line(P(c), tone, k, 'curve')   # shallow water is bluer
    d.polygon(P(land_), (233, 221, 184)); d.line(P(c), (60, 52, 44), 7, 'curve')
    for k in range(1, 12): d.line((k * W_ / 12, 0, k * W_ / 12, H_), (120, 140, 156), 2)
    for k in range(1, 9): d.line((0, k * H_ / 9, W_, k * H_ / 9), (120, 140, 156), 2)
    blank = lambda x, y: (abs(x - MEET[0]) < .125 and abs(y - MEET[1]) < .17); soundings(d, land_, (52, 74, 104), 30, 900, 5, blank if hole else lambda x, y: False)
    x, y = MEET[0] * W_, MEET[1] * H_; hole and (d.rectangle((x - .115 * W_, y - .155 * H_, x + .115 * W_, y + .155 * H_), (247, 249, 248), (150, 60, 110), 5), d.text((x - .110 * W_, y + .1435 * H_), 'Mədən sahəsi. Mülki sxemdən çıxarılıb.', (150, 60, 110), serif(38, slant=True), 'lm'))
    r = np.random.default_rng(8)
    for _ in range(9): cx, cy = r.uniform(-.05, .12), r.uniform(.0, 1.); [d.ellipse(((cx - q * .02) * W_, (cy - q * .016) * H_, (cx + q * .02) * W_, (cy + q * .016) * H_), None, (196, 168, 120), 3) for q in (1, 2, 3)]
    for (px, py), name, dx in ((HARBOUR, 'LİMAN', -250), (SALT, 'Duz anbarı', -300), (CAPE, 'Şimal burnu', -330)): q = 17; d.ellipse((px * W_ - q, py * H_ - q, px * W_ + q, py * H_ + q), (250, 250, 245), (60, 40, 40), 7); d.text((px * W_ + dx, py * H_), name, (60, 40, 40), serif(58, True), 'mm')
    rx, ry = .90 * W_, .80 * H_   # the rose
    for rad, w in ((330, 5), (300, 2), (200, 2)): d.ellipse((rx - rad, ry - rad, rx + rad, ry + rad), None, (150, 60, 110), w)
    for k in range(72): a = k * math.pi / 36; d.line((rx + (300 if k % 6 else 270) * math.sin(a), ry - (300 if k % 6 else 270) * math.cos(a), rx + 330 * math.sin(a), ry - 330 * math.cos(a)), (150, 60, 110), 3)
    d.polygon([(rx, ry - 260), (rx - 34, ry), (rx + 34, ry)], (150, 60, 110)); d.polygon([(rx, ry + 260), (rx - 34, ry), (rx + 34, ry)], None, (150, 60, 110)); d.text((rx, ry - 375), 'Şm', (150, 60, 110), serif(60, True), 'mm')
    d.rectangle((24, 24, W_ - 24, H_ - 24), None, (40, 44, 52), 10); d.rectangle((60, 60, W_ - 60, H_ - 60), None, (40, 44, 52), 4); d.rectangle((.70 * W_, 110, .965 * W_, 440), (238, 242, 242), (40, 44, 52), 5); d.text((.8325 * W_, 205), 'ŞƏRQ SAHİLİ', (40, 44, 52), serif(110, True), 'mm'); d.text((.8325 * W_, 310), 'Dərinliklər metrlə', (40, 44, 52), serif(56), 'mm'); d.text((.8325 * W_, 385), '1 : 250 000', (40, 44, 52), serif(56), 'mm'); return im
def line_from(k):   # his three bearings pass each other by a little and leave a triangle
    a = np.array((HARBOUR, SALT, CAPE)[k]) * (W_, H_); m = np.array(MEET) * (W_, H_) + np.array([(0, -42), (52, 34), (-50, 30)][k]); v = (m - a) / np.linalg.norm(m - a); return a + v * 34, m + v * 170
def clear_sheet(k):
    """Harbour, salt store, aerial: a plan of the place in ink on film, and the line that runs out from it. As large as the chart, so that they fall on each other"""
    im = Image.new('RGBA', (W_, H_), (0, 0, 0, 0)); d = ImageDraw.Draw(im); ink = ((20, 62, 120, 255), (132, 40, 30, 255), (22, 92, 58, 255))[k]; p = np.array((HARBOUR, SALT, CAPE)[k]) * (W_, H_); q = lambda *a: [tuple(p + np.array(b)) for b in a]
    for r_ in (60, 74): d.ellipse((p[0] - r_, p[1] - r_, p[0] + r_, p[1] + r_), None, ink, 7)
    if k == 0: d.line(q((-150, -150), (70, -170), (120, -90)), ink, 12, 'curve'); d.line(q((-170, 160), (60, 180), (130, 110)), ink, 12, 'curve'); [d.rectangle((*q((-190 + 62 * i, -260))[0], *q((-150 + 62 * i, -205))[0]), None, ink, 6) for i in range(4)]
    if k == 1: [d.polygon(q((-230 + i * 130, -200), (-170 + i * 130, -285), (-110 + i * 130, -200)), None, ink, 7) for i in range(3)]; d.rectangle((*q((-240, -200))[0], *q((160, -120))[0]), None, ink, 7)
    if k == 2: d.line(q((0, -110), (-55, -330)), ink, 7); d.line(q((0, -110), (55, -330)), ink, 7); [d.line(q((-14 * i - 4, -150 - 60 * i), (14 * i + 4, -150 - 60 * i)), ink, 5) for i in range(4)]; [d.arc((p[0] - 90 - 40 * i, p[1] - 420 - 40 * i, p[0] + 90 + 40 * i, p[1] - 240 + 40 * i), -50, 50, ink, 7) for i in range(3)]
    name = ('LİMAN', 'DUZ ANBARI', 'KÖHNƏ ANTENA')[k]; at_ = p + np.array([(330, -230), (-20, -370), (640, -190)][k]); d.text(tuple(at_), name, ink, font(84, True), 'mm'); d.text(tuple(at_ + (0, 74)), ('1-ci gecə', '3-cü gecə', '6-cı gecə')[k], ink, serif(60, slant=True), 'mm')
    for x, y in ((40, 40), (W_ - 40, 40), (40, H_ - 40), (W_ - 40, H_ - 40)): d.line((x - 30, y, x + 30, y), ink, 4); d.line((x, y - 30, x, y + 30), ink, 4)
    return im
def pencil(upto=(1, 1, 1), size=(W_, H_)):   # the three lines; upto: how far each is drawn
    im = Image.new('RGBA', (W_, H_), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = np.random.default_rng(4)
    for k in range(3):
        if upto[k] <= 0: continue
        a, b = line_from(k); n = 420
        for i in range(int(n * upto[k])): p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; g = int(r.uniform(150, 235)); d.line((*p, *q), (46, 44, 48, g), 8)
    return im
def old_chart():
    w, h = 3000, 2100; im = rough_paper(w, h, (214, 186, 126), .07, 5, .6); d = ImageDraw.Draw(im); ink = (78, 52, 30); r = np.random.default_rng(12); c = np.array([w * .5, h * .5])
    for k in range(5): d.line((k * w / 4, 0, k * w / 4, h), (176, 144, 90), 3); d.line((0, k * h / 4, w, k * h / 4), (176, 144, 90), 3)
    for i, (x, y, s) in enumerate(((-330, -90, 42), (-215, -190, 52), (-70, -240, 60), (90, -215, 48), (220, -120, 56), (290, 30, 44), (250, 170, 38))):   # seven teeth of rock in a bow
        a = np.linspace(0, 6.28, 14)[:-1]; q = [(c[0] + x * 1.5 + s * math.cos(t) * r.uniform(.6, 1.2), c[1] + y * 1.5 + s * 1.2 * math.sin(t) * r.uniform(.6, 1.2)) for t in a]; d.polygon(q, (188, 152, 92), ink, 6); [d.line((c[0] + x * 1.5 + s * 1.7 * math.cos(t), c[1] + y * 1.5 + s * 1.9 * math.sin(t), c[0] + x * 1.5 + s * 2.1 * math.cos(t), c[1] + y * 1.5 + s * 2.3 * math.sin(t)), ink, 3) for t in np.linspace(0, 6.28, 24)]
    d.text((c[0] - 40, c[1] + 330), 'YEDDİ  DİŞ', ink, serif(190, True), 'mm'); d.text((c[0] - 40, c[1] + 490), 'dalğada görünmür', ink, serif(74, slant=True), 'mm')
    for x, y in r.random((150, 2)): (abs(x - .5) < .3 and abs(y - .5) < .33) or d.text((x * w, y * h), str(int(r.uniform(6, 60))), ink, serif(44, slant=True), 'mm')
    d.rectangle((50, 50, w - 50, h - 50), None, ink, 8); d.rectangle((78, 78, w - 78, h - 78), None, ink, 3); return im
def shore_sheet():
    """Əli's paper, 14 x 20 cm, soft from years of folding. Its right edge is torn through a circle drawn in pencil: half of it is left"""
    w, h = 1680, 2400; im = rough_paper(w, h, (222, 211, 186), .08, 9, .7).convert('RGBA'); d = ImageDraw.Draw(im); ink = (52, 50, 62); r = np.random.default_rng(6)
    d.text((130, 330), 'NÖVBƏ  VƏRƏQİ', ink, serif(78, True), 'lm'); d.line((130, 410, 1440, 410), ink, 5)
    for k in range(11):
        y = 540 + 128 * k; d.line((130, y + 40, 1440, y + 40), (150, 142, 130), 3); x = 150
        while x < r.uniform(700, 1350): s = r.uniform(26, 60); q = [(x + s * u, y + 18 * math.sin(7 * u + r.uniform(-.8, .8)) * r.uniform(.4, 1)) for u in np.linspace(0, 1, 9)]; d.line(q, (66, 70, 110, int(r.uniform(60, 150))), 5, 'curve'); x += s + r.uniform(8, 34)   # writing worn away past reading
    st = Image.new('RGBA', (760, 330), (0, 0, 0, 0)); e = ImageDraw.Draw(st); red = (150, 34, 40, 225); e.rounded_rectangle((12, 12, 748, 318), 30, None, red, 16); e.rounded_rectangle((38, 38, 722, 292), 18, None, red, 5); e.text((380, 165), 'SAHİL 4', red, font(150, True), 'mm'); a = np.asarray(st).copy(); a[..., 3] = a[..., 3] * np.clip(np.asarray(Image.fromarray((r.random((60, 130)) * 255).astype(np.uint8)).resize((760, 330), Image.BICUBIC), np.float32) / 255 * 1.5 + .25, 0, 1); st = Image.fromarray(a).rotate(5, expand=True, resample=Image.BICUBIC); im.alpha_composite(st, (110, 40)) if False else im.alpha_composite(st, (840, 30))
    cy = 1500; d.ellipse((w - 30 - 300, cy - 300, w - 30 + 300, cy + 300), None, (60, 58, 66, 235), 11); d.ellipse((w - 30 - 293, cy - 304, w - 30 + 306, cy + 296), None, (60, 58, 66, 120), 6)
    a = np.asarray(im).astype(np.float32); X, Y = np.meshgrid(np.arange(w), np.arange(h))
    for at_, ax in ((h / 4, Y), (h / 2, Y), (3 * h / 4, Y), (w / 2, X)): q = np.exp(-np.abs(ax - at_ - 5 * np.sin((X + Y) / 170.)) / 9.)[..., None]; a[..., :3] = a[..., :3] * (1 - .30 * q) + np.array([240, 232, 214]) * .22 * q   # where it was folded
    edge = w - 40 + 24 * np.interp(Y[:, 0], np.linspace(0, h, 60), r.normal(0, 1, 60)) * .6 + 5 * np.interp(Y[:, 0], np.linspace(0, h, 420), r.normal(0, 1, 420)); a[..., 3] = np.where(X < edge[:, None], 255, 0); a[..., :3] = np.where((X > edge[:, None] - 16)[..., None], np.array([240, 234, 220]), a[..., :3])
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))
def kept(name, make):   # drawn once for one Blender
    p = ROOT / f'Art/film/cache/papers/{name}.png'
    if not p.exists(): p.parent.mkdir(parents=True, exist_ok=True); make().save(p)
    return Image.open(p)
