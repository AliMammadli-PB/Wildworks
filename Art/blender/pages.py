"""A screen of its own for every machine. glow.py draws the one picture of all that glows, 1024 x 1024, and the bakes lay their screens on it; this makes the picture twice as tall, with a page for each
machine in the lower half, and lays the finished models on it. No bake: only the second material's coordinates and the picture in the file change. A model that has been through is left alone.
  python pages.py FOLDER ...            every GX_*.glb and Belts.glb in these folders; writes GlowRest.png (all readings at nought) into the first
  python pages.py --look OUT.png [rest] the picture alone
The large models of 02 to 16 get their page; whatever else has a screen keeps the old one. New machine: a drawing in PAGE and a line in OWN."""
import io, json, struct, sys
import numpy as np
from math import pi, cos, sin
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, str(Path(__file__).resolve().parent))
import glow
H = 2 * glow.N; C, D, A, R, INK, HEAD = (96, 196, 176), (26, 64, 62), (222, 150, 48), (214, 62, 40), (3, 9, 11), (12, 34, 36)

class Page: # drawn at three times its size, numbers and pictures only: they fit every language
    def __init__(s, live): s.k = 3; s.live = live; s.im = Image.new('RGB', (1152, 768), INK); s.d = ImageDraw.Draw(s.im); s.box(0, 0, 384, 27, HEAD); [s.box(10 + i * 26, 9, 28 + i * 26, 18, (C, D, D, A)[i]) for i in range(4)]
    def q(s, *v): return tuple(round(x * s.k) for x in v)
    def box(s, x0, y0, x1, y1, c): x1 > x0 and y1 > y0 and s.d.rectangle(s.q(x0, y0, x1, y1), fill=c)
    def rim(s, x0, y0, x1, y1, c=D, w=2): s.d.rectangle(s.q(x0, y0, x1, y1), outline=c, width=w * s.k)
    def line(s, pts, c, w=2.4): s.d.line([s.q(*p) for p in pts], fill=c, width=round(w * s.k), joint='curve')
    def dot(s, x, y, r, c): s.d.ellipse(s.q(x - r, y - r, x + r, y + r), fill=c)
    def ring(s, x, y, r, a, b, c, w=8): s.d.arc(s.q(x - r, y - r, x + r, y + r), a, b, fill=c, width=w * s.k)
    def text(s, x, y, t, size, c=C): s.d.text(s.q(x, y), t if s.live else ''.join('0' if q in '0123456789' else q for q in t), font=glow.font(size * s.k), fill=c)
    def grid(s, x, y, w, h, n=6, m=4): [s.line([(x, y + h * i / m), (x + w, y + h * i / m)], D, 1) for i in range(m + 1)]; [s.line([(x + w * i / n, y), (x + w * i / n, y + h)], D, 1) for i in range(n + 1)]
    def curve(s, x, y, w, h, f, c, w_=2.6): s.line([(x + w * i / 80, y + h * (1 - (f(i / 80) if s.live else 0))) for i in range(81)], c, w_)
    def level(s, x, y, w, h, v, c=C): v *= s.live; s.rim(x, y, x + w, y + h); s.box(x + 4, y + 4 + (h - 8) * (1 - v), x + w - 4, y + h - 4, c)
    def dial(s, x, y, r, v, c=C): s.ring(x, y, r, 150, 390, D); s.live and s.ring(x, y, r, 150, 150 + 240 * v, c); a = (150 + 240 * v * s.live) * pi / 180; s.line([(x, y), (x + r * .7 * cos(a), y + r * .7 * sin(a))], c, 3); s.dot(x, y, 4, c)
    def done(s, w, h): im = s.im.resize((w, h), Image.LANCZOS); a = np.asarray(im, 'f') / 255; b = np.asarray(im.filter(ImageFilter.GaussianBlur(5 * w / 384)), 'f') / 255; return np.maximum(a, b * .5) * .62
wave = lambda t, a, b, s: .5 + a * np.sin(t * 11 + s) + b * np.sin(t * 27 + s * 2)
def steam(p): p.dial(92, 118, 62, .72); p.text(44, 160, '42.0', 26); p.text(106, 168, 'bar', 16); p.level(180, 46, 40, 150, .58); p.dial(300, 118, 56, .86, A); p.text(250, 160, '3000', 26, A); p.text(320, 168, 'kW', 16, A); p.grid(16, 208, 352, 36, 8, 2); p.curve(16, 208, 352, 36, lambda t: wave(t, .15, .08, 1), C)
def plasma(p):
    [p.ring(110, 138, r, 0, 360, D, 2) for r in (92, 62, 32)]; f = [(110 + (74 + 7 * sin(a * 5) * p.live) * cos(a), 138 + (74 + 7 * sin(a * 5) * p.live) * sin(a)) for a in [2 * pi * i / 90 for i in range(91)]]; p.line(f, (196, 90, 214) if p.live else D, 7); [p.box(110 + 98 * cos(a) - 5, 138 + 98 * sin(a) - 5, 110 + 98 * cos(a) + 5, 138 + 98 * sin(a) + 5, C) for a in [2 * pi * i / 12 for i in range(12)]]; p.text(232, 44, '148', 44, A); p.text(330, 62, 'M', 24, A); p.text(232, 100, '5.3', 36); p.text(312, 110, 'T', 24); p.grid(232, 160, 136, 80, 4, 4); p.curve(232, 160, 136, 80, lambda t: min(1, t * 3) * .8 + .03 * np.sin(t * 60), A)
def gas(p): p.level(20, 46, 92, 190, .66); [p.dot(66 + 22 * sin(i * 2.1), 214 - 17 * i, 4 + i % 3, INK) for i in range(6) if p.live]; p.line([(112, 70), (160, 70), (160, 120), (200, 120)], C, 5); p.rim(200, 96, 262, 144, C, 3); p.line([(262, 120), (306, 120)], C, 5); p.dial(334, 120, 32, .7, A); p.text(136, 170, '38.5', 34); p.text(216, 180, '°C', 20); p.text(276, 170, '62', 34, A); p.text(322, 180, '%', 20, A); [p.box(136 + i * 24, 220, 154 + i * 24, 236, C if i < 7 * p.live else D) for i in range(10)]
def force(p): p.grid(20, 44, 220, 190); p.curve(20, 44, 220, 190, lambda t: .06 + .10 * t / .55 if t < .55 else min(.92, .16 + (t - .55) * 3.2) if t < .84 else max(.05, .92 - (t - .84) * 6), A, 3.4); p.line([(20, 66), (240, 66)], R, 1.4); p.text(258, 44, '1200', 40, A); p.text(258, 92, 'kN', 22, A); p.text(258, 134, '0560', 36); p.text(258, 176, 'mm', 22); p.box(258, 212, 368, 234, D); p.box(258, 212, 258 + 78 * p.live, 234, C)
def heat(p): p.grid(20, 44, 226, 190); p.curve(20, 44, 226, 190, lambda t: .86 * (1 - np.exp(-t * 4.2)) + .012 * np.sin(t * 50), A, 3.4); p.curve(20, 44, 226, 190, lambda t: min(.86, t * 2.4), C, 2); p.text(258, 40, '1480', 42, A); p.text(258, 90, '°C', 22, A); [p.level(262 + 38 * i, 128, 28, 106, v, k) for i, (v, k) in enumerate(((.82, A), (.74, A), (.9, R)))]
def depth(p):
    y = 44
    for h, c in ((26, (70, 58, 40)), (40, (52, 50, 46)), (54, (84, 62, 44)), (36, (40, 48, 52)), (36, (104, 66, 38))): p.box(20, y, 130, y + h, c if p.live else D); y += h
    p.box(68, 34, 82, 44 + 150 * p.live, C); p.d.polygon([p.q(62, 44 + 150 * p.live), p.q(88, 44 + 150 * p.live), p.q(75, 58 + 150 * p.live)], fill=A); p.text(156, 40, '128.4', 44, A); p.text(320, 54, 'm', 24, A); p.dial(204, 156, 44, .64); p.dial(320, 156, 44, .45, A); p.text(178, 206, '096', 26); p.text(294, 206, '4.2', 26, A)
def atoms(p):
    n = 0
    for j in range(8):
        for i in range(10): x, y = 26 + 23 * i + (j % 2) * 11.5, 54 + 24 * j; ok = n < 52 * p.live; i < 9 and p.line([(x, y), (x + 23, y)], C if n < 51 * p.live else D, 1.4); j < 7 and p.line([(x, y), (x + (11.5 if j % 2 == 0 else -11.5), y + 24)], C if ok and n < 42 else D, 1.4); p.dot(x, y, 6.4 if ok else 3.4, (A if (i * 3 + j) % 7 == 0 else C) if ok else D); n += 1
    p.live and p.ring(26 + 23 * 1 + 11.5, 54 + 24 * 5, 13, 0, 360, R, 3); p.text(286, 44, '065', 42); p.text(300, 94, '%', 28); [p.box(290, 226 - 17 * i, 360, 238 - 17 * i, C if i < 5 * p.live else D) for i in range(7)]
def load(p):
    g = np.random.default_rng(15).uniform(.1, 1, (8, 12))
    for j in range(8):
        for i in range(12): v = g[j, i] * p.live; p.box(20 + 19 * i, 46 + 23.6 * j, 36 + 19 * i, 66 + 23.6 * j, R if v > .95 else A if v > .8 else C if v > .45 else (48, 112, 102) if v > .2 else D)
    p.text(268, 42, '87', 48, A); p.text(334, 56, '%', 28, A); p.text(268, 108, '24.6', 32); p.grid(268, 164, 100, 72, 4, 3); p.curve(268, 164, 100, 72, lambda t: .15 + .7 * (1 - np.exp(-t * 3)) + .03 * np.sin(t * 40), C)
def towers(p):
    for x, w, h, n in ((26, 54, 186, 6), (128, 42, 136, 4)): p.rim(x, 236 - h, x + w, 236, C, 3); [p.box(x + 5, 236 - h + 6 + (h - 10) * i / n, x + w - 4, 236 - h + 2 + (h - 10) * (i + 1) / n, ((60, 130, 118), C, (150, 170, 90), A, (222, 110, 40), R)[i + (6 - n)] if p.live else D) for i in range(n)]
    p.line([(53, 50), (53, 40), (149, 40), (149, 100)], C, 4); [(p.text(200, 44 + 48 * i, t, 34, c), p.box(306, 54 + 48 * i, 366, 74 + 48 * i, D), p.box(306, 54 + 48 * i, 306 + 60 * v * p.live, 74 + 48 * i, c)) for i, (t, v, c) in enumerate((('112', .3, C), ('186', .5, C), ('274', .75, A), ('352', .92, R)))]
def stroke(p): p.grid(20, 44, 210, 190); p.live and p.line([(20 + 210 * (.5 + .42 * cos(a) + .04 * sin(a * 3)), 44 + 190 * (.5 - .34 * sin(a) - .10 * cos(a))) for a in [2 * pi * i / 60 for i in range(61)]], A, 3.4); p.text(250, 44, '12.0', 38, A); p.text(250, 100, '640', 38); p.text(250, 156, '38', 38); p.box(250, 214, 366, 232, D); p.box(250, 214, 250 + 90 * p.live, 232, C)
def flow(p): p.line([(20, 138), (120, 138)], C, 9); p.ring(160, 138, 38, 0, 360, C, 5); [p.line([(160, 138), (160 + 30 * cos(a), 138 + 30 * sin(a))], A if p.live else D, 6) for a in (.3, 2.4, 4.5)]; p.line([(200, 138), (300, 138), (300, 60), (364, 60)], C, 9); p.text(20, 44, '18.6', 40, A); p.text(210, 160, '6.4', 40); p.grid(20, 196, 344, 44, 8, 2); p.curve(20, 196, 344, 44, lambda t: wave(t, .1, .06, 4), C)
def tank(p): p.level(30, 44, 120, 192, .73); [p.line([(154, 44 + 192 * i / 8), (164 + 8 * (i % 2 == 0), 44 + 192 * i / 8)], C, 2) for i in range(9)]; p.text(196, 50, '073', 60, A); p.text(320, 76, '%', 34, A); p.text(196, 140, '58.4', 38); p.text(306, 148, 'm³', 26); [p.box(196 + i * 28, 208, 218 + i * 28, 232, C if i < 4 * p.live else D) for i in range(6)]
def wind(p): p.ring(104, 140, 86, 0, 360, D, 3); [p.d.polygon([p.q(104 + 6 * cos(a + 1.5), 140 + 6 * sin(a + 1.5)), p.q(104 + 80 * cos(a), 140 + 80 * sin(a)), p.q(104 + 24 * cos(a - .35), 140 + 24 * sin(a - .35))], fill=C if p.live else D) for a in (-1.4, .69, 2.79)]; p.dot(104, 140, 9, A); p.text(222, 44, '09.8', 44, A); p.text(222, 104, '014', 38); p.grid(222, 164, 146, 72, 5, 3); p.curve(222, 164, 146, 72, lambda t: wave(t, .22, .1, 2), C)
def grove(p): [(p.line([(x, 200), (x, 200 - 34 * k)], C if on * p.live else D, 5), p.dot(x, 200 - 58 * k, 24 * k, C if on * p.live else D)) for x, k, on in ((44, .7, 1), (102, 1.2, 1), (172, .95, 1), (232, .5, 0))]; p.line([(16, 201), (260, 201)], A, 3); p.text(280, 44, '12', 52, A); p.text(280, 120, '071', 36); p.text(350, 124, '%', 24); [p.box(20 + i * 24, 216, 38 + i * 24, 234, A if i < 6 * p.live else D) for i in range(10)]
def radar(p): [p.ring(124, 140, r, 0, 360, D, 2) for r in (96, 64, 32)]; [p.line([(124 - 96 * a, 140 - 96 * b), (124 + 96 * a, 140 + 96 * b)], D, 1.4) for a, b in ((1, 0), (0, 1))]; p.live and (p.d.pieslice(p.q(28, 44, 220, 236), -60, -14, fill=(18, 74, 66)), p.line([(124, 140), (124 + 95 * cos(-.244), 140 + 95 * sin(-.244))], C, 3), [p.dot(124 + r * cos(a), 140 + r * sin(a), 6, c) for r, a, c in ((78, -.7, A), (46, 2.2, C), (84, 3.6, C))]); p.text(244, 44, '02', 48, A); p.text(244, 112, '860', 36); p.text(328, 122, 'm', 24); [p.box(244 + i * 25, 208, 263 + i * 25, 230, C if i < 4 * p.live else D) for i in range(5)]
def boost(p): [(p.dial(x, 116, 66, v, c), p.text(x - 34, 168, t, 34, c)) for x, v, t, c in ((86, .3, '2.4', C), (298, .82, '9.6', A))]; p.line([(168, 108), (216, 108)], A if p.live else D, 7); p.live and p.d.polygon([p.q(208, 92), p.q(208, 124), p.q(228, 108)], fill=A); p.grid(20, 214, 344, 32, 8, 2); p.curve(20, 214, 344, 32, lambda t: wave(t, .12, .06, 3), C)
def ways(p): p.line([(24, 140), (118, 140)], C, 9); p.box(118, 112, 174, 168, D); p.rim(118, 112, 174, 168, C, 4); [(p.line([a, b], c if p.live else D, 9), p.d.polygon([p.q(*k) for k in t], fill=c if p.live else D)) for a, b, t, c in (((174, 140), (222, 140), ((220, 122), (220, 158), (246, 140)), A), ((146, 112), (146, 74), ((128, 76), (164, 76), (146, 50)), C), ((146, 168), (146, 206), ((128, 204), (164, 204), (146, 230)), C))]; [(p.text(258, 54 + 62 * i, t, 42, c), p.text(332, 76 + 62 * i, '/min', 16, c)) for i, (t, c) in enumerate((('048', C), ('120', A), ('047', C)))]
def join(p): p.line([(24, 140), (118, 140)], C, 9); p.box(118, 112, 174, 168, D); p.rim(118, 112, 174, 168, C, 4); [(p.line([a, b], c if p.live else D, 9), p.d.polygon([p.q(*k) for k in t], fill=c if p.live else D)) for a, b, t, c in (((174, 140), (222, 140), ((220, 122), (220, 158), (246, 140)), A), ((146, 50), (146, 84), ((128, 82), (164, 82), (146, 110)), C), ((146, 230), (146, 196), ((128, 198), (164, 198), (146, 170)), C))]; [(p.text(258, 54 + 62 * i, t, 42, c), p.text(332, 76 + 62 * i, '/min', 16, c)) for i, (t, c) in enumerate((('048', C), ('120', A), ('047', C)))]
def scan(p): f = [(60, 92), (128, 66), (196, 92), (196, 184), (128, 212), (60, 184)]; [p.line([a, b], D, 4) for a, b in zip(f, f[1:] + f[:1])]; p.live and [p.line([a, b], C, 5) for a, b in ((f[5], f[0]), (f[0], f[1]), (f[1], f[2]), (f[0], (128, 118)), ((128, 118), f[2]))]; p.box(24, 134, 232, 141, R if p.live else D); [(p.d.polygon([p.q(256, 66 + 58 * k), p.q(256, 102 + 58 * k), p.q(284, 84 + 58 * k)], fill=c if p.live else D), p.box(296, 72 + 58 * k, 296 + 68 * v, 96 + 58 * k, c if p.live else D)) for k, (v, c) in enumerate(((.4, C), (1., A), (.7, (150, 170, 90))))]
def flame(p): # a fire: the smallest generator
    for k, c in ((1., A), (.55, (240, 196, 96))): f = [(0, -128), (16, -100), (22, -78), (34, -92), (50, -56), (54, -28), (40, -6), (16, 0), (-16, 0), (-40, -6), (-54, -30), (-48, -62), (-34, -84), (-30, -62), (-16, -90)]; p.d.polygon([p.q(96 + x * k, 212 + y * k) for x, y in f], fill=c if p.live else D)
    [p.line([(40 + 8 * i, 236 - 10 * i), (152 - 8 * i, 226 + 10 * i)], C, 8) for i in (0, 1)]; p.text(196, 44, '30', 52, A); p.text(268, 72, 'kW', 24, A); p.text(196, 116, '480', 34); p.text(268, 126, '°C', 22); p.grid(196, 176, 172, 62, 5, 3); p.curve(196, 176, 172, 62, lambda t: wave(t, .16, .10, 5), A)
def cells(p): # what is stored, cell by cell
    for j in range(3):
        for i in range(4): x, y = 20 + 54 * i, 50 + 64 * j; v = (.92, .9, .88, .9, .86, .9, .84, .9, .8, .3, .82, .86)[j * 4 + i]; p.box(x + 14, y - 5, x + 30, y, C); p.level(x, y, 44, 52, v, A if v < .5 else C)
    p.text(250, 44, '84', 52, A); p.text(320, 70, '%', 28, A); p.text(250, 124, '512', 34); p.text(322, 136, 'V', 22); p.text(250, 176, '+24', 34); p.text(322, 188, 'kW', 22); p.box(250, 222, 366, 236, D); p.box(250, 222, 250 + 97 * p.live, 236, C)
PAGE = dict(flame=flame, cells=cells, steam=steam, plasma=plasma, gas=gas, force=force, heat=heat, depth=depth, atoms=atoms, load=load, towers=towers, stroke=stroke, flow=flow, tank=tank, wind=wind, grove=grove, radar=radar, boost=boost, ways=ways, join=join, scan=scan)
BIG = ('steam', 'plasma', 'gas', 'force', 'heat', 'depth', 'atoms', 'load'); CELL = {n: (384 * (i % 2), 1024 + 256 * (i // 2), 384, 256) for i, n in enumerate(BIG)} | {'flame': glow.CELL['GX_Panel0'], 'cells': glow.CELL['GX_Panel2']} | {n: (768, 1024 + 93 * i, 256, 93) for i, n in enumerate([n for n in PAGE if n not in (*BIG, 'flame', 'cells')])}
OWN = dict(FuelGenReady='flame', BatterySBig='cells', CoalGenBig='steam', CoalGenReady='steam', FusionBig='plasma', FusionReady='plasma', BioGenBig='gas', BioGenReady='gas', PressNew='force', SmelterBig='heat', MinerBig='depth', SynthBig='atoms', SynthReady='atoms', ServerBig='load', ServerReady='load', RefineryBig='towers', RefineryReady='towers',
           OilRigBig='stroke', OilRigReady='stroke', PumpBig='flow', PumpReady='flow', BoosterBig='boost', BoosterReady='boost', TankBig='tank', TankReady='tank', WindmillBig='wind', WindReady='wind', ForesterBig='grove', WoodReady='grove', DronePortBig='radar', PortReady='radar', **{k + e: 'join' if 'M' in k else 'scan' if 'rt' in k else 'ways' for k, e in (('Splitter', 'Big'), ('Merger', 'Big'), ('Sorter', 'Big'), ('Split', 'Ready'), ('Merge', 'Ready'), ('Sort', 'Ready'))})
SCREENS = [glow.CELL[f'GX_Panel{i}'] for i in range(3)]   # the fourth, the plan of a line, is the assembler's own
def atlas(live=1.):
    a = np.zeros((H, glow.N, 3), 'uint8')
    import tempfile; t = Path(tempfile.mkdtemp()) / 'half.png'; glow.draw(t, live); a[:glow.N] = np.asarray(Image.open(t).convert('RGB')); t.unlink()
    for n, (x, y, w, h) in CELL.items(): p = Page(live); PAGE[n](p); a[y:y + h, x:x + w] = (np.clip(p.done(w, h), 0, 1) * 255).round().astype('uint8')
    return Image.fromarray(a)
def rested(): # as it stands without power. Its alpha says what stays dimly lit even then: the ring round the number of a machine (M_Glow). Not nought elsewhere, or the engine paints over what lies there
    p = atlas(0.); a = Image.new('L', p.size, 8); x, y, w, h = [int(v * glow.N / 1024) for v in glow.CELL['GX_Halo']]; a.paste(255, (x, y, x + w, y + h)); p.putalpha(a); return p
def turn(f, jpg): # one model onto the tall picture; False if it has nothing that glows or has been through
    b = f.read_bytes()
    if b[:4] != b'glTF': raise SystemExit(f'{f} is no model (git lfs pull?)')
    n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); data = b[20 + n + 8:]; M = {i for i, m in enumerate(j.get('materials', [])) if m['name'].split('.')[0] == 'GX_Glow'}
    if not M or j['asset'].get('extras', {}).get('glow') == 2: return False
    views = [bytearray(data[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]) for v in j['bufferViews']]; prims = [p for m in j['meshes'] for p in m['primitives']]; mine = {p['attributes']['TEXCOORD_0'] for p in prims if p.get('material') in M}
    assert not mine & {k for p in prims if p.get('material') not in M for k in p['attributes'].values()}, f'{f}: coordinates shared with another material'
    page = CELL.get(OWN.get(f.stem[3:])); screens = 0
    for k in mine:
        a = j['accessors'][k]; v = j['bufferViews'][a['bufferView']]; assert a['componentType'] == 5126 and v.get('byteStride', 8) == 8 and not a.get('sparse'); o = a.get('byteOffset', 0); uv = np.frombuffer(views[a['bufferView']], '<f4', a['count'] * 2, o).reshape(-1, 2).copy() * glow.N
        if page:
            for x, y, w, h in SCREENS: q = (uv[:, 0] >= x) & (uv[:, 0] <= x + w) & (uv[:, 1] >= y) & (uv[:, 1] <= y + h); screens += int(q.sum()); uv[q] = (uv[q] - (x, y)) / (w, h) * page[2:] + page[:2]
        uv /= (glow.N, H); views[a['bufferView']][o:o + a['count'] * 8] = uv.astype('<f4').tobytes()
        if 'min' in a: a['min'], a['max'] = uv.min(0).tolist(), uv.max(0).tolist()
    for m in M: # the picture, if the file carries one
        j['materials'][m].setdefault('pbrMetallicRoughness', {})['roughnessFactor'] = .26   # a screen that does not catch half the sky
        t = j['materials'][m].get('emissiveTexture') or j['materials'][m].get('pbrMetallicRoughness', {}).get('baseColorTexture')
        if t: im = j['images'][j['textures'][t['index']]['source']]; im['mimeType'] = 'image/jpeg'; views[im['bufferView']] = bytearray(jpg)
    out = bytearray()
    for v, d in zip(j['bufferViews'], views): out += b'\0' * (-len(out) % 4); v['byteOffset'] = len(out); v['byteLength'] = len(d); out += d
    out += b'\0' * (-len(out) % 4); j['buffers'][0]['byteLength'] = len(out); j['asset'].setdefault('extras', {})['glow'] = 2; s = json.dumps(j, separators=(',', ':')).encode(); s += b' ' * (-len(s) % 4)
    f.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(s) + len(out)) + struct.pack('<I4s', len(s), b'JSON') + s + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out)); print('PAGE', f.stem, OWN.get(f.stem[3:], '-'), screens); return True
if __name__ == '__main__':
    if sys.argv[1] == '--look': atlas(0. if sys.argv[3:] else 1.).save(sys.argv[2])
    else:
        q = io.BytesIO(); atlas().save(q, 'JPEG', quality=92, subsampling=0); n = sum(turn(f, q.getvalue()) for d in sys.argv[1:] for f in sorted([*Path(d).glob('GX_*.glb'), *Path(d).glob('Belts.glb')])); rested().save(Path(sys.argv[1]) / 'GlowRest.png'); print(n, 'models')
