"""Small things of the story of 0.9.1: the blue cup, Rauf's boot, the board with the badges, the box of the tapes, what lies on the seventh bed, the counter.
  blender -b -P Art/blender/story.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
Our own shapes under CC0 photographs; the boot and the gloves are Poly Haven's (CC0). X forward (to who looks at it), Y left, Z up, centimetres. The game lays
them in GenesisThings.cpp, GenesisOldCamp.cpp and GenesisAfter.cpp; sizes and origins stand in design/ssenari-yeni/model-olculeri.md of the project."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from places import *
from things import paper, sheet_
from PIL import ImageDraw, ImageFont, ImageFilter
pieces.clear()
BOLD = next(q for q in ('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'C:/Windows/Fonts/arialbd.ttf') if Path(q).exists())
font = lambda n: ImageFont.truetype(BOLD, n)
def lin(c): return np.asarray(c, 'f') / 255
def face(q, mat, uv=((0, 0), (1, 0), (1, 1), (0, 1))): return shape('face', q, [(0, 1, 2, 3)], mat, [list(uv)])   # one picture on four corners

# ---- the cup: blue enamel, a black rim, chipped where it has been knocked; under its foot a T and a point, scratched in with a knife
def enamel():
    def make():
        n = 1024; f, g, h = (big(cloud(512, b, (1, 1), s), n) for b, s in ((1.5, 71), (.9, 72), (.35, 73))); y = np.linspace(1, 0, n)[:, None]   # y: 0 foot .. 1 rim, as the profile runs
        a = lin((30, 62, 128)) * (.86 + .22 * f)[..., None]; fleck = ramp(h, .985, .995)[..., None]; a = a * (1 - fleck) + lin((196, 204, 212)) * fleck
        rim = np.maximum(np.exp(-((y - .985) / .02) ** 2), .8 * np.exp(-((y - .02) / .03) ** 2)); chip = ramp(g + .34 * rim, .985, 1.02)[..., None]; ring = ramp(g + .34 * rim, .94, .99)[..., None]
        a = a * (1 - ring) + lin((14, 18, 30)) * ring; a = a * (1 - chip) + lin((70, 40, 26)) * (.7 + .6 * f[..., None]) * chip; run = ramp(f, .62, .95)[..., None] * (1 - y[..., None]) * .35; a = a * (1 - run) + lin((86, 74, 60)) * run
        return surface('CupEnamel', picture(save(a, 'cup_c.jpg')), None, picture(save(np.repeat(.16 + .6 * np.maximum(chip, ring * .5) + .12 * f[..., None], 3, -1), 'cup_r.jpg'), data=True))
    return once('cupenamel', make)
def inside():
    def make():
        n = 512; f, g = big(cloud(256, 1.5, (1, 1), 81), n), big(cloud(256, .8, (1, 1), 82), n); y = np.linspace(1, 0, n)[:, None]; a = lin((206, 208, 204)) * (.88 + .14 * f)[..., None]; tea = (ramp(1 - y, .25, 1.) * (.5 + .5 * f) * .75)[..., None]; a = a * (1 - tea) + lin((112, 70, 34)) * tea; c = ramp(g, .990, .996)[..., None]; a = a * (1 - c) + lin((46, 34, 28)) * c
        return surface('CupInside', picture(save(a, 'cupin_c.jpg')), None, None, k=.24)
    return once('cupinside', make)
def lathe(prof, mat, n=40, turns=1.): # round the upright; the picture goes once round it, and once from the first point to the last
    q = [0]; [q.append(q[-1] + math.hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(prof, prof[1:])]; V = [(cos(2 * pi * i / n) * r, sin(2 * pi * i / n) * r, h) for r, h in prof for i in range(n)]; F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(prof) - 1) for i in range(n)]
    uv = [[(i / n * turns, q[k] / q[-1]), ((i + 1) / n * turns, q[k] / q[-1]), ((i + 1) / n * turns, q[k + 1] / q[-1]), (i / n * turns, q[k + 1] / q[-1])] for k in range(len(prof) - 1) for i in range(n)]; o = shape('lathe', V, F, mat, uv); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); sharp(o, .9); return o
@piece('BlueCup')
def f():
    e = enamel(); lathe([(3.55, .28), (3.75, .05), (3.95, .1), (4.12, .5), (4.18, 1.6), (4.2, 4.5), (4.22, 7.3), (4.34, 7.72), (4.42, 7.9)], e); lathe([(4.42, 7.9), (4.40, 8.02), (4.28, 8.02), (4.18, 7.86)], once('cuprim', lambda: flat('CupRim', (.012, .013, .018), .3))); lathe([(4.18, 7.86), (4.08, 7.3), (4.05, 4.), (4.02, 1.), (3.8, .55), (3.2, .42), (.02, .42)], inside())
    pipe(path((4.16, 0, 6.6), (5.4, 0, 7.0), (6.7, 0, 6.2), (6.8, 0, 4.2), (6.0, 0, 2.6), (4.9, 0, 1.75), (4.1, 0, 1.7), n=6), .42, e, 10, (.12, 60), flat_=1.); [turned((x, 0, z), [(.95, 0), (.7, .35)], e, (1, 0, 0), 12) for x, z in ((4.18, 6.65), (4.14, 1.7))]
    def foot(): # seen from below, and right way round from there
        n = 512; f = big(cloud(256, 1.3, (1, 1), 91), n); im = Image.fromarray((np.clip(lin((26, 54, 112)) * (.8 + .25 * f)[..., None], 0, 1) * 255).astype('u1')); d = ImageDraw.Draw(im); r = random.Random(3); W = (176, 178, 176)
        for q in (((150, 170), (338, 162)), ((152, 178), (330, 170)), ((244, 168), (252, 372)), ((250, 172), (246, 366)), ((372, 352), (386, 366)), ((386, 350), (372, 368)), ((376, 360), (384, 358))): d.line([(x + r.uniform(-3, 3), y + r.uniform(-3, 3)) for x, y in q], W, 7)
        for _ in range(60): x, y, a, L = r.uniform(0, n), r.uniform(0, n), r.uniform(0, 6.3), r.uniform(6, 46); d.line((x, y, x + cos(a) * L, y + sin(a) * L), (62, 88, 138), 1)
        im = im.filter(ImageFilter.GaussianBlur(.7)); keep(im, MADE / 'cupfoot_c.jpg'); return surface('CupFoot', picture(MADE / 'cupfoot_c.jpg'), None, None, k=.35)
    n = 32; shape('foot', [(cos(2 * pi * i / n) * 3.6, sin(2 * pi * i / n) * 3.6, .28) for i in range(n)], [tuple(range(n))[::-1]], once('cupfoot', foot), [[(.5 - .5 * cos(2 * pi * i / n), .5 + .5 * sin(2 * pi * i / n)) for i in range(n)][::-1]])

def flush(o): # its box after a change of the mesh; then the middle of its underside is the origin
    o.data.update(); bpy.context.view_layer.update(); middle(o, (.5, .5, 0))
# ---- the boot
@piece('Boot')
def f(): # his left one, mud to the ankle, dry above
    o = scan('rubber_boots', 'dirty_l', 6500)[0]
    for k in ('diff', 'nor_gl'): # without the word on its shaft
        im = Image.open(SRC / f'rubber_boots/textures/rubber_boots_dirty_{k}_1k.jpg').convert('RGB'); n = im.width / 1024
        for x, y in ((440, 46), (642, 396)): im.paste(im.crop([int(v * n) for v in (x, y + 36, x + 68, y + 66)]), (int(x * n), int(y * n)))
        keep(im, MADE / f'boot_{k}.jpg')
        for m in o.data.materials:
            for t in m.node_tree.nodes:
                if t.type == 'TEX_IMAGE' and k in t.image.name: t.image = picture(MADE / f'boot_{k}.jpg', data=k != 'diff')
    middle(o, (.5, .5, 0)); d = o.dimensions; turn = 0 if d.x > d.y else -pi / 2; put(o, (0, 0, 0), (0, 0, turn), .28 / max(d.x, d.y)); flush(o)
    def mud(old, fog, mix): z = fog(3.2, 6, (1, 1, .35), .36, .62); return mix(z, mix(.5, old, (.030, .028, .024)), mix(fog(9, 6), (.12, .085, .055), (.26, .205, .145))), mix(z, (.5,) * 3, (.95,) * 3)
    paint([o], mud, 'BootMud', 1024)

# ---- the board of the shift: who is inside, who is out. The reader's left is -Y here (he looks along -X)
SLOTS = [((k % 5 - 2) * 10., 19.5 - 7 * (k // 5)) for k in range(40)]   # a hook for each number, in each half; HIS is Tofiq's
HIS = 17
def plate(d, x, y, w, h, text, size, ground=(202, 152, 38), ink=(24, 20, 14)): d.rounded_rectangle((x, y, x + w, y + h), h * .14, ground); d.rounded_rectangle((x + 5, y + 5, x + w - 5, y + h - 5), h * .12, outline=ink, width=3); d.text((x + w / 2, y + h * .60), text, ink, font(size), anchor='mm'); d.ellipse((x + w / 2 - 7, y + 9, x + w / 2 + 7, y + 23), (10, 9, 8))
def tin(): # all the badges in one picture, eight rows of five; his has the last field, with his name instead of a number
    def make():
        w, h = 264, 176; im = Image.new('RGB', (w * 5, h * 9), (120, 90, 30)); d = ImageDraw.Draw(im)
        for k in range(40): plate(d, k % 5 * w, k // 5 * h, w, h, str(k + 1), 92)
        plate(d, 0, 8 * h, w, h, 'TOFİQ', 66); d.text((w / 2, 8 * h + 146), '18', (24, 20, 14), font(30), anchor='mm')
        a = np.asarray(im, 'f') / 255; H, W = a.shape[:2]; f, g = (np.asarray(Image.fromarray(cloud(512, b, (1, 1), s)).resize((W, H), Image.BICUBIC)) for b, s in ((1.4, 11), (.7, 12))); worn = ramp(g * .7 + f * .5, .86, .99)[..., None]; a = a * (.78 + .3 * f)[..., None]; a = a * (1 - worn) + lin((74, 50, 34)) * worn
        return surface('BadgeTin', picture(save(a, 'badges_c.jpg')), None, None, k=.46)
    return once('tin', make)
def badge(k, at, lean=0.): # 9 by 6, k: which field; its back on `at`
    u, v = (k % 5) / 5, 1 - (k // 5 + 1) / 9; du, dv = 1 / 5, 1 / 9; n = len(parts); m = tin(); q = [(0, -4.5, -3), (0, 4.5, -3), (0, 4.5, 3), (0, -4.5, 3)]; F_ = [Vector(p) + Vector((.35, 0, 0)) for p in q]; face(F_, m, ((u, v), (u + du, v), (u + du, v + dv), (u, v + dv)))
    shape('edge', [Vector(p) for p in q] + F_, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(3, 2, 1, 0)], bare(), [[(0, 0), (.03, 0), (.03, .002), (0, .002)]] * 4 + [[(0, 0), (.03, 0), (.03, .03), (0, .03)]]); moved(n, T(*at, 0, 0, lean))
@piece('Badge')
def f(): badge(40, (0, 0, 0))
@piece('BadgeBoard')
def f(): # two columns of forty hooks; every badge hangs outside but his, whose hook there is empty
    def make():
        W, H = 2048, 1303; p = photo('brown_planks_03', 'Diffuse', 2048); p = np.asarray(Image.fromarray((p * 255).astype('u1')).rotate(90).crop((0, 0, W, H)), 'f') / 255; f = np.asarray(Image.fromarray(cloud(1024, 1.4, (1, 1), 51)).resize((W, H), Image.BICUBIC)); lum = p.mean(-1); s = W / 110.; px = lambda y, z: ((y + 55) * s, (35 - z) * s)
        im = Image.new('RGB', (W, H), (52, 66, 58)); d = ImageDraw.Draw(im); ink = (214, 208, 186)
        for y, word in ((-27, 'İÇƏRİDƏ'), (27, 'ÇÖLDƏ')): d.text(px(y, 28.6), word, ink, font(int(6.2 * s)), anchor='mm')
        d.line((*px(0, 33), *px(0, -33)), ink, 6); d.line((*px(-53, 24.6), *px(53, 24.6)), ink, 5)
        for side in (-27, 27):
            for k, (y, z) in enumerate(SLOTS): d.text(px(side + y - 3.9, z + 2.2), str(k + 1), (164, 160, 142), font(int(1.9 * s)), anchor='mm')
        a = np.asarray(im, 'f') / 255; worn = ramp(lum * -.8 + f * 1.1, .52, .66)[..., None]; a = a * (.72 + .5 * lum + .18 * f)[..., None]; a = a * (1 - worn) + p * .8 * worn; low = ramp(1 - np.linspace(1, 0, H)[:, None] + .3 * (f - .5), .72, 1.)[..., None] * .5; a = a * (1 - low) + lin((58, 50, 40)) * low   # the water stood up to its lower edge
        return surface('ShiftBoard', picture(save(a, 'shiftboard_c.jpg')), None, None, k=.8)
    m = once('shiftboard', make); box((1.2, 0, 0), (2.4, 109, 69), wood('Beam'), tile=200); face([(2.42, -55, -35), (2.42, 55, -35), (2.42, 55, 35), (2.42, -55, 35)], m)
    for y in (-55.4, 55.4): board((1.9, y, -36.4), (1.9, y, 36.4), 3.4, 4, (1, 0, 0), 'Beam', .4, 0)
    for z in (-35.6, 35.6): board((2, -57, z), (2, 57, z), 3.4, 4.2, (1, 0, 0), 'Beam', .4, 0)
    for side in (-27, 27):
        for k, (y, z) in enumerate(SLOTS):
            pipe([(2.4, side + y, z + 2.9), (3.6, side + y, z + 2.6), (4.9, side + y, z + 2.5), (5.0, side + y, z + 3.1)], .16, steel(), 5, (.1, 30))
            if side > 0 and k != HIS: badge(k, (3.5 + rnd(-.1, .5), side + y, z + rnd(-.2, .1)), rnd(-.07, .07))

# ---- the box: green steel, nine small windows in its lid
def army(): return rusty('Army', (66, 74, 48), .16, 1024)
AGES = ('axe', 'kiln', 'copper', 'iron', 'chimney', 'bulb', 'oil', 'chip', 'core')
def drawings(): # what is behind the windows: nine pencil drawings on one sheet, three by three, as the windows lie
    def make():
        w, h = 460, 330; im = Image.new('RGB', (w * 3, h * 3), (214, 200, 164)); r = np.random.default_rng(4); ink = (46, 40, 38)
        for k, what in enumerate(AGES):
            t = Image.new('L', (w, h), 0); d = ImageDraw.Draw(t); L = lambda *q, wd=6: d.line([(w / 2 + x, h / 2 + y) for x, y in q], 230, wd, joint='curve'); O = lambda x, y, a, b, wd=6: d.ellipse((w / 2 + x - a, h / 2 + y - b, w / 2 + x + a, h / 2 + y + b), outline=230, width=wd)
            if what == 'axe': L((-90, 110), (40, -70)); L((-74, 118), (56, -60)); L((-90, 110), (-74, 118)); L((10, -110), (100, -40), (112, -86), (70, -122), (10, -110)); L((24, -50), (70, -86)); L((20, -68), (62, -98))
            if what == 'kiln': L((-100, 110), (-90, -10), (-50, -80), (50, -80), (90, -10), (100, 110), (-100, 110)); L((-34, 110), (-34, 60), (0, 34), (34, 60), (34, 110)); L((-24, -80), (-24, -124), (24, -124), (24, -80)); L((-14, 104), (-4, 74), (4, 96), (14, 70), (20, 104), wd=5)
            if what == 'copper': [L((x - 80, 60 - 58 * i), (x + 60, 60 - 58 * i), (x + 84, 20 - 58 * i), (x - 56, 20 - 58 * i), (x - 80, 60 - 58 * i)) for i, x in enumerate((-10, 14))]; [L((x - 80, 60 - 58 * i), (x - 92, 92 - 58 * i), (x + 72, 92 - 58 * i), (x + 60, 60 - 58 * i)) for i, x in enumerate((-10, 14))]; L((72, 92), (98, 44), (84, 20))
            if what == 'iron': L((-120, -40), (120, -40), (120, -10), (40, 10), (40, 60), (80, 100), (-80, 100), (-40, 60), (-40, 10), (-90, -4), (-120, -40)); L((-40, -90), (60, -90), (60, -56), (-40, -56), (-40, -90)); L((60, -74), (130, -112))
            if what == 'chimney': L((-120, 110), (-120, 20), (-60, -20), (-60, 20), (0, -20), (0, 110), (-120, 110)); L((30, 110), (40, -90), (84, -90), (94, 110), (30, 110)); L((62, -96), (50, -120), (90, -136), (70, -150), (120, -160)); [L((x, 60), (x + 26, 60), (x + 26, 86), (x, 86), (x, 60), wd=5) for x in (-104, -54)]
            if what == 'bulb': O(0, -30, 74, 78); L((-30, 40), (-30, 70), (30, 70), (30, 40)); [L((-30, y), (30, y - 6), wd=5) for y in (84, 98)]; L((-14, 112), (14, 112)); L((-18, 42), (-24, -20), (-10, -40), (0, -16), (10, -40), (24, -20), (18, 42), wd=5)
            if what == 'oil': L((0, -124), (40, -50), (66, 10), (62, 60), (34, 96), (0, 106), (-34, 96), (-62, 60), (-66, 10), (-40, -50), (0, -124)); L((-40, 20), (-38, 56), (-16, 78), wd=5)
            if what == 'chip': L((-70, -70), (70, -70), (70, 70), (-70, 70), (-70, -70)); O(-46, -46, 9, 9, 5); [(L((e * 70, y), (e * 112, y), wd=6), L((y, e * 70), (y, e * 112), wd=6)) for e in (-1, 1) for y in (-48, -16, 16, 48)]
            if what == 'core': O(0, 0, 34, 34); [L(*[(124 * cos(a) * cos(b) - 44 * sin(a) * sin(b), 124 * cos(a) * sin(b) + 44 * sin(a) * cos(b)) for a in np.linspace(0, 2 * pi, 60)], wd=5) for b in (0, pi / 3, 2 * pi / 3)]
            t = np.asarray(t.filter(ImageFilter.GaussianBlur(1.1)), 'f') / 255 * (.62 + .38 * r.random((h, w))); s_ = np.array([lin((214, 200, 164))]) * (1 - .8 * t[..., None]) + lin(ink) * .8 * t[..., None]; im.paste(Image.fromarray((s_ * 255).astype('u1')), (k % 3 * w, k // 3 * h))
        a = np.asarray(im, 'f') / 255; H, W = a.shape[:2]; f = np.asarray(Image.fromarray(cloud(512, 1.4, (1, 1), 61)).resize((W, H), Image.BICUBIC)); return surface('TapeDrawings', picture(save(a * (.76 + .3 * f)[..., None], 'tapebox_c.jpg')), None, None, k=.9)
    return once('tapedrawings', make)
WINDOWS = [(9.5 - 9.5 * (k // 3), 13. - 13 * (k % 3)) for k in range(9)]   # their middles, X and Y, as the reader counts: he stands at -X, the first is far left
def lid(z0, z1): # a plate with nine holes: strips between them
    m = army(); xs = [-17, -12.8, -6.2, -3.3, 3.3, 6.2, 12.8, 17]; ys = [-23, -17.6, -8.4, -4.6, 4.6, 8.4, 17.6, 23]
    for i in range(7):
        for j in range(7):
            if i % 2 == 1 and j % 2 == 1: continue
            a, b, c, d = xs[i], xs[i + 1], ys[j], ys[j + 1]; solid([(a, c, z1), (b, c, z1), (b, d, z1), (a, d, z1)], [(0, 1, 2, 3)], m, 60.)
    for x, y in WINDOWS: q = [(x - 3.3, y - 4.6), (x + 3.3, y - 4.6), (x + 3.3, y + 4.6), (x - 3.3, y + 4.6)]; solid([(*p, z1) for p in q] + [(*p, z0) for p in q], [(i, 4 + i, 4 + (i + 1) % 4, (i + 1) % 4) for i in range(4)], m, 60.)
@piece('TapeBox')
def f():
    m = army(); o = box((0, 0, 7.6), (32.6, 44.6, 15.2), m, tile=120.); soften(o, .8); r = [(-17, -23), (17, -23), (17, 23), (-17, 23)]; solid([(x, y, z) for z in (14.8, 20) for x, y in r], [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(3, 2, 1, 0)], m, 120.); lid(19.1, 20)
    for k, (x, y) in enumerate(WINDOWS): u, v = (k % 3) / 3, 1 - (k // 3 + 1) / 3; face([(x - 3.35, y + 4.65, 19.12), (x - 3.35, y - 4.65, 19.12), (x + 3.35, y - 4.65, 19.12), (x + 3.35, y + 4.65, 19.12)], drawings(), ((u, v), (u + 1 / 3, v), (u + 1 / 3, v + 1 / 3), (u, v + 1 / 3)))
    [box((0, s * 22.6, z), (30, .9, 1.4), m) for s in (-1, 1) for z in (4, 10.5)]; [box((s * 16.6, 0, z), (.9, 42, 1.4), m) for s in (-1, 1) for z in (4, 10.5)]
    for y in (-13, 13): box((-17.2, y, 14.6), (1., 3.6, 5.4), bare()); box((-17.9, y, 13.2), (.7, 2.6, 3.2), steel()); rod((-17.8, y - 1.9, 16.4), (-17.8, y + 1.9, 16.4), .42, steel(), 8)   # two catches in front, two hinges behind
    for y in (-14, 14): rod((17.3, y - 3, 14.9), (17.3, y + 3, 14.9), .6, bare(), 8)
    for s in (-1, 1): [box((s * 0 + x, s * 23.2, 9), (3, .8, 3.4), bare()) for x in (-6.5, 6.5)]; pipe(path((-6.5, s * 23.7, 9), (-6.2, s * 25.2, 6.4), (0, s * 25.6, 5.6), (6.2, s * 25.2, 6.4), (6.5, s * 23.7, 9), n=6), .55, rubber(), 8, (.1, 30))
    turned((-17.05, 0, 7.4), [(3.1, 0), (3.1, .25), (2.7, .4)], bare(), (-1, 0, 0), 24); [box((-17.3, y, 7.4), (.3, .45, 3.8), black_()) for y in (-1.5, -.75, 0, .75, 1.5)]   # behind this grid is what speaks
@piece('TapeShutter')
def f(): # a leaf of tin that a spring holds shut: its hinge is the edge at -X, closed it reaches to +X
    m = army(); solid([(x, y, z) for z in (-.12, .28) for x, y in ((.1, -4.9), (7.2, -4.9), (7.2, 4.9), (.1, 4.9))], [(4, 5, 6, 7), (3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, 40.); rod((0, -4.8, .1), (0, 4.8, .1), .32, steel(), 8)
    [box((3.7, s * 4.2, .4), (6.2, .5, .3), m, tile=40.) for s in (-1, 1)]; [box((x, 0, .4), (.5, 8.6, .3), m, tile=40.) for x in (1., 6.4)]; box((6.9, 0, .55), (.9, 1.8, .7), steel())

# ---- on the seventh bed
@piece('WorkGlove')
def f():
    q = scan('garden_gloves_01', tris=5200); o = max(q, key=lambda o: len(o.data.vertices)); [bpy.data.objects.remove(p) for p in q if p is not o]; bpy.context.view_layer.update(); middle(o, (.5, .5, 0)); d = o.dimensions; put(o, (0, 0, 0), (0, 0, 0 if d.x > d.y else pi / 2), .27 / max(d.x, d.y)); flush(o)
    paint([o], lambda old, fog, mix: (mix(fog(7, 6, (1, 1, 1), .35, .7), mix(1., old, (.95, .86, .70), 'MULTIPLY'), mix(1., old, (.34, .28, .22), 'MULTIPLY')), .92), 'GloveOld', 1024)
@piece('WageEnvelope')
def f(): # brown paper, never glued; nothing in it
    def make(front):
        W, H = 1024, 512; f, g = (np.asarray(Image.fromarray(cloud(512, b, (1, 1), s)).resize((W, H), Image.BICUBIC)) for b, s in ((1.5, 31 + front), (.4, 33))); a = lin((166, 128, 84)) * (.84 + .2 * f + .1 * (g - .5))[..., None]; im = Image.fromarray((np.clip(a, 0, 1) * 255).astype('u1')); d = ImageDraw.Draw(im); ink = (58, 48, 44)
        if front: d.rectangle((60, 60, 964, 452), outline=ink, width=3); d.text((92, 92), 'ƏMƏK HAQQI', ink, font(54)); [d.line((92, y, 930, y), ink, 2) for y in (250, 330, 410)]; [d.text((92, y - 34), t, ink, font(24)) for y, t in ((250, 'Soyad'), (330, 'Ay'), (410, 'Məbləğ'))]
        else: d.line((0, 512, 512, 210, 1024, 512), (120, 90, 58), 3)
        a = np.asarray(im, 'f') / 255; y, x = np.mgrid[0:H, 0:W]; e = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y)) / 50.; return surface(f'Wage{front}', picture(save(a * (1 - .3 * np.exp(-e))[..., None], f'wage{front}_c.jpg')), None, None, k=.9)
    fr, bk = make(1), make(0); bow = lambda u, v: .5 * sin(pi * u) * (.4 + .6 * v)   # its mouth stands a little open
    at = lambda s: lambda u, v: Vector(((v - .5) * 11, (.5 - u) * 22, .12 + (bow(u, v) + .1 if s else .02 + .05 * sin(3 * u))))
    sheet_(at(1), 12, 6, fr, bk, .05); sheet_(at(0), 12, 6, bk, bk, .05)
    def flap(u, v): w = .5 + (u - .5) * (1 - .72 * v); return Vector((5.5 + 4.2 * v, (.5 - w) * 22, .14 + .55 * sin(pi * v * .5) + .1 * sin(6 * u)))
    sheet_(flap, 12, 4, bk, bk, .05)

# ---- the counter of the hide: its foot on a shelf, its face to -X, where the hand is
@piece('HandCounter')
def f():
    c = once('chrome', lambda: flat('Chrome', (.55, .55, .53), .24, 1.)); n0 = len(parts); turned((0, 0, 0), [(2.2, 0), (2.7, .3), (2.8, .7), (2.8, 2.3), (2.6, 2.8), (2.0, 3.0)], c, (-1, 0, 0), 40)
    def make():
        im = Image.new('RGB', (384, 160), (12, 12, 12)); d = ImageDraw.Draw(im)
        for i, q in enumerate('200'): d.rounded_rectangle((8 + i * 126, 8, 124 + i * 126, 152), 8, (226, 222, 206)); d.text((66 + i * 126, 82), q, (16, 14, 14), font(128), anchor='mm')
        keep(im, MADE / 'counter_c.jpg'); return surface('CounterDigits', picture(MADE / 'counter_c.jpg'), None, None, k=.4)
    face([(-3.04, 1.45, -.55), (-3.04, -1.45, -.55), (-3.04, -1.45, .65), (-3.04, 1.45, .65)], once('digits', make)); [box((-3.05, 0, z), (.3, 3.3, .22), c) for z in (-.68, .78)]; [box((-3.05, s * 1.56, .05), (.3, .22, 1.6), c) for s in (-1, 1)]
    turned((-1.4, 0, 2.6), [(.55, 0), (.55, 1.0), (.95, 1.05), (1.0, 1.35), (.7, 1.6), (.05, 1.65)], c, n=20); turned((-1.4, 2.6, 0), [(.3, 0), (.3, .5), (.8, .55), (.8, 1.0), (.6, 1.1)], c, (0, 1, 0), 18); moved(n0, T(1.4, 0, 3.9, 0, .22))
    box((0, 0, .35), (4.6, 6.4, .7), wood('Beam')); [box((-.1, s * 1.9, 1.5), (1.5, .3, 2.6), iron()) for s in (-1, 1)]; [nail((s * 1.4, t * 2.6, .72), (0, 0, 1), .35) for s in (-1, 1) for t in (-1, 1)]

if __name__ == '__main__': run(tuple(pieces))
