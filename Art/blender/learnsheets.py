"""The sheets that hang on the learning board (learnboard.py): a pair of wheels, a turbine, a solar panel, a belt from the miner to a chest, a kiln, a line from the generator to a lamp, and strokes
in fives. Drawn here with a pen that trembles on old paper, without a word on them, so they need no language; all on one picture.
  python Art/blender/learnsheets.py      Python with Pillow, NumPy and SciPy; writes Art/genesis/drawings/Learn.jpg"""
from math import pi, sin, cos
from pathlib import Path
OUT = Path(__file__).resolve().parents[2] / 'Art/genesis/drawings/Learn.jpg'
SHEETS = {'gears': (25, 30), 'mill': (22, 28), 'panel': (21, 14.5), 'belt': (30, 14.5), 'kiln': (14, 22), 'wire': (20, 12.5), 'tally': (10, 7.5)}   # their size in cm
WIDE, TALL, DOT, GAP = 2048, 1024, 19, 12     # the picture in points, points to a cm, points between two
def places(): # where each lies on it, from the upper left corner: x, y, w, h in points
    at, x, y, row = {}, 8, 8, 0
    for name, (w, h) in SHEETS.items():
        w, h = round(w * DOT), round(h * DOT)
        if x + w > WIDE - 8: x, y, row = 8, y + row + GAP, 0
        at[name] = (x, y, w, h); x += w + GAP; row = max(row, h)
    return at

if __name__ == '__main__':
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    from scipy.ndimage import gaussian_filter as soft
INK, RED, BLUE = (44, 36, 30), (140, 46, 30), (46, 70, 92)

class Pen: # draws on a sheet w x h cm, a hundredth of it to the point; every line trembles a little and is gone over twice
    def __init__(s, w, h, seed):
        s.k = 34; s.w, s.h = w, h; s.r = np.random.default_rng(seed); W, H = round(w * s.k), round(h * s.k); 
        n = lambda q: (lambda a: a / a.std())(soft(s.r.standard_normal((H, W)), q)); y, x = np.mgrid[0:H, 0:W]; edge = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y)) / s.k
        a = np.array((203, 184, 146), 'f') + 7 * n(60)[..., None] + 3.2 * n(1.2)[..., None] - (30 * np.exp(-(edge + .25 * n(20)).clip(0) / .55))[..., None] * np.array((.7, 1, 1.25))
        for at, along in ((W / 2 + 6 * s.r.standard_normal(), x), (H / 2 + 6 * s.r.standard_normal(), y)): d = (along - at) / s.k; a += ((8 * np.exp(-(d / .10) ** 2) - 12 * np.exp(-((d - .16) / .12) ** 2)))[..., None] # it was folded once each way
        cx, cy, q = s.r.uniform(.2, .8) * W, s.r.uniform(.2, .8) * H, s.r.uniform(1.6, 2.6) * s.k; ring = np.hypot(x - cx, y - cy) / q; a -= (13 * np.exp(-((ring - 1) / .05) ** 2) + 4 * (ring < 1))[..., None] * np.array((.6, 1, 1.5)) # and a cup stood on it
        s.im = Image.fromarray(a.clip(0, 255).astype('uint8')); s.d = ImageDraw.Draw(s.im, 'RGBA')
    def line(s, pts, c=INK, w=.10, shut=False, times=2):
        P = [np.array(p[:2], float) for p in pts]; P = P + [P[0]] if shut else P
        for t in range(times):
            q = []; f1, f2, a1, a2 = s.r.uniform(1.1, 2.6), s.r.uniform(1.1, 2.6), s.r.uniform(0, 6), s.r.uniform(0, 6); gone = 0.
            for a, b in zip(P, P[1:]):
                L = float(np.hypot(*(b - a))); n = max(2, int(L / .3))
                for i in range(n + 1): l = gone + L * i / n; q.append(a + (b - a) * i / n + .045 * np.array((sin(l * f1 + a1) + .6 * sin(l * f2 * 2.3 + a2), sin(l * f2 + a2) + .6 * sin(l * f1 * 2.1 + a1))))
                gone += L
            s.d.line([((x + s.w / 2) * s.k, (s.h / 2 - y) * s.k) for x, y in q], fill=(*c, 205 if t == 0 else 95), width=max(1, round(1.4 * w * s.k * (1 if t == 0 else .7))), joint='curve')
    def ring(s, x, y, r, c=INK, w=.10, a0=0., a1=2 * pi, ry=None, times=2): n = max(10, int(r * 9)); s.line([(x + r * cos(a0 + (a1 - a0) * i / n), y + (ry or r) * sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)], c, w, times=times)
    def shade(s, x0, y0, x1, y1, step=.42, c=INK): # hatched, from corner to corner
        L = (x1 - x0) + (y1 - y0); t = step
        while t < L: a = (x0 + min(t, x1 - x0), y0 + max(0, t - (x1 - x0))); b = (x0 + max(0, t - (y1 - y0)), y0 + min(t, y1 - y0)); s.line([a, b], c, .055, times=1); t += step
    def size(s, a, b, off): # how long it is: a line between two ends, and strokes in place of numbers
        a, b = np.array(a, float), np.array(b, float); way = (b - a) / np.hypot(*(b - a)); m = np.array((-way[1], way[0])) * (1 if off > 0 else -1); p, q = a + m * abs(off), b + m * abs(off); s.line([p, q], RED, .06); [s.line([e - m * .35, e + m * .35], RED, .06, times=1) for e in (p, q)]
        c = (p + q) / 2 + m * .55; [s.line([c + way * i * .28 - m * .28, c + way * i * .28 + m * .28], RED, .05, times=1) for i in range(-1, 3)]
def gear(s, x, y, r, n, turn=0.):
    P = []
    for i in range(n):
        for f, q in ((-.27, r * .86), (-.17, r), (.17, r), (.27, r * .86)): a = turn + 2 * pi * (i + f) / n; P.append((x + q * cos(a), y + q * sin(a)))
    s.line(P, shut=True); s.ring(x, y, r * .22); s.ring(x, y, r * .62, w=.06, times=1); [s.line([(x + r * .22 * cos(a), y + r * .22 * sin(a)), (x + r * .62 * cos(a), y + r * .62 * sin(a))], w=.07) for a in [turn + pi / 2 * k for k in range(4)]]; s.line([(x - .5, y), (x + .5, y)], RED, .05, times=1); s.line([(x, y - .5), (x, y + .5)], RED, .05, times=1)

def gears(s): gear(s, -3.6, 4.2, 6.6, 18); gear(s, 5.6, -4.0, 4.5, 12, .18); s.size((-10.2, 11.6), (3, 11.6), .5); s.line([(-9.6, -9), (-5.2, -9), (-5.2, -12.6), (-9.6, -12.6)], shut=True); s.shade(-9.6, -12.6, -5.2, -9); s.line([(-4.4, -10.8), (-1, -10.8)], RED, .07); s.line([(-1.8, -10.2), (-1, -10.8), (-1.8, -11.4)], RED, .07)
def mill(s): # a turbine on its mast, and one blade cut through
    s.line([(-.55, -11), (-.25, 4.6)]); s.line([(.75, -11), (.45, 4.6)]); s.line([(-4.5, -11.1), (6, -11.1)]); s.shade(-4.5, -12, 6, -11.1); s.line([(-.9, 4.6), (1.9, 4.6), (1.9, 6), (-.9, 6)], shut=True); s.ring(-.9, 5.3, .7)
    for a in (1.75, 1.75 + 2 * pi / 3, 1.75 + 4 * pi / 3): u, v = (cos(a), sin(a)), (-sin(a), cos(a)); at = lambda l, d: (-.9 + u[0] * l + v[0] * d, 5.3 + u[1] * l + v[1] * d); s.line([at(.7, -.1), at(2, -.55), at(5.4, -.35), at(8, 0), at(5.4, .28), at(2, .4), at(.7, .2)], shut=True)
    s.ring(-.9, 5.3, 8.2, BLUE, .045, .4, 1.25, times=1); s.line([(-9.6, 7), (-6.6, 7.2)], BLUE, .06); s.line([(-10, 5.4), (-6.8, 5.5)], BLUE, .06); s.line([(-9.4, 3.8), (-6.9, 3.9)], BLUE, .06); s.size((3.9, -11), (3.9, 5), -1.2); s.line([(-9.5, -5), (-7.2, -4.1), (-4, -4.8), (-6.8, -5.4)], shut=True); s.shade(-8.6, -5.1, -5.6, -4.6, .3)
def panel(s): # copper leaves under the sun
    a = [(-6.5, -4.2), (3.2, -4.2), (6.2, 2.0), (-3.5, 2.0)]; s.line(a, shut=True)
    for i in range(1, 5): t = i / 5; s.line([(a[0][0] + (a[1][0] - a[0][0]) * t, a[0][1]), (a[3][0] + (a[2][0] - a[3][0]) * t, a[3][1])], w=.07)
    for i in (1, 2): t = i / 3; s.line([(a[0][0] + 3 * t, -4.2 + 6.2 * t), (a[1][0] + 3 * t, -4.2 + 6.2 * t)], w=.07)
    s.ring(-6.9, 5.0, 1.15, RED); [s.line([(-6.9 + 1.5 * cos(q), 5 + 1.5 * sin(q)), (-6.9 + 2.2 * cos(q), 5 + 2.2 * sin(q))], RED, .06, times=1) for q in [k * pi / 5 for k in range(10)]]; s.line([(-4.6, 4), (-1.4, 1.2)], RED, .06); s.line([(-2.2, 1.3), (-1.4, 1.2), (-1.5, 2.0)], RED, .06); s.line([(3.2, -4.2), (6.8, -5.9), (9.4, -5.9)], w=.09)
def belt(s): # from the miner to the chest
    s.line([(-9, -2.2), (7.6, -2.2)]); s.line([(-9, -3.6), (7.6, -3.6)]); s.ring(-9, -2.9, .7, a0=pi / 2, a1=3 * pi / 2); s.ring(7.6, -2.9, .7, a0=-pi / 2, a1=pi / 2); [s.ring(x, -2.9, .42, w=.07) for x in (-8.6, -5.4, -2.2, 1, 4.2, 7.3)]
    for x in (-6.8, -3.1, .4, 4.4): s.line([(x - .9, -2.1), (x - 1.05, -1.1), (x - .1, -.55), (x + .95, -1.0), (x + .8, -2.1)]); s.shade(x - .3, -2.0, x + .7, -1.1, .3)
    s.line([(9, -5), (13, -5), (13, -1.8), (9, -1.8)], shut=True); s.line([(9, -1.8), (9.8, -.8), (13.8, -.8), (13, -1.8)]); s.line([(13.8, -.8), (13.8, -4), (13, -5)]); s.ring(-10.8, 2.6, 2.1); s.line([(-10.8, .5), (-10.8, -4.8)]); s.line([(-12.6, -4.8), (-9.4, -4.8)]); [s.line([(x, -3.6), (x, -5.8)], w=.08) for x in (-6, 2)]
    s.line([(-5.6, 2.6), (3.2, 2.6)], RED, .08); s.line([(2.3, 3.3), (3.2, 2.6), (2.3, 1.9)], RED, .08); s.size((-9, -5.9), (7.6, -5.9), -.6)
def kiln(s): s.line([(-5, -8), (-5, -1), (-3.4, 2.4), (-1.6, 3.6), (-1.6, 8), (1.6, 8), (1.6, 3.6), (3.4, 2.4), (5, -1), (5, -8)], shut=True); s.ring(0, -5.2, 2.2, a0=0, a1=pi); s.line([(-2.2, -5.2), (-2.2, -8)]); s.line([(2.2, -5.2), (2.2, -8)]); s.shade(-2.0, -8, 2.0, -5.4, .34); [s.line([(-4.9 + (r % 2) * .8 + 2.2 * i, -2.1 + r * 1.15), (-4.9 + (r % 2) * .8 + 2.2 * i, -1 + r * 1.15)], w=.05, times=1) for r in range(3) for i in range(1, 4)]; [s.line([(-4.7 + r * .5, -1 + r * 1.15), (4.7 - r * .5, -1 + r * 1.15)], w=.05, times=1) for r in range(3)]; [s.line([(x, 8.4), (x + .5, 9.2), (x, 10)], BLUE, .07) for x in (-.8, .5)]
def wire(s): # generator, line, lamp
    s.ring(-6.4, 0, 1.9); s.line([(-7.4, -.4), (-6.8, .6), (-6, -.6), (-5.3, .4)], w=.09); s.line([(-6.4, 1.9), (-6.4, 4), (6, 4), (6, 1.5)]); s.line([(-6.4, -1.9), (-6.4, -4), (6, -4), (6, -1.5)]); s.ring(6, 0, 1.5); s.line([(5, 1), (7, -1)], w=.08); s.line([(7, 1), (5, -1)], w=.08); [s.line([(x, 4 - h), (x, 4 + h)], w=.12) for x, h in ((-1.6, 1.3), (-1.0, .7), (.2, 1.3), (.8, .7))]
    s.line([(-1.6, 4), (.8, 4)], (203, 184, 146), .16, times=1); [s.line([(6 + 2 * cos(q), 2 * sin(q)), (6 + 2.7 * cos(q), 2.7 * sin(q))], RED, .06, times=1) for q in (-.6, 0, .6, 1.2, -1.2)]
def tally(s): [[s.line([(-3.6 + g * 3.4 + i * .55, 1.6 - r * 2.3), (-3.7 + g * 3.4 + i * .55, .1 - r * 2.3)], w=.10) for i in range(4 if (r, g) != (1, 1) else 2)] + ([s.line([(-4 + g * 3.4, .3 - r * 2.3), (-1.5 + g * 3.4, 1.4 - r * 2.3)], RED, .10)] if (r, g) != (1, 1) else []) for r in range(2) for g in range(2)]
DRAW = dict(gears=gears, mill=mill, panel=panel, belt=belt, kiln=kiln, wire=wire, tally=tally)
if __name__ == '__main__':
    page = Image.new('RGB', (WIDE, TALL), (203, 184, 146))
    for i, (name, (x, y, w, h)) in enumerate(places().items()): s = Pen(*SHEETS[name], 31 + i); DRAW[name](s); page.paste(s.im.filter(ImageFilter.GaussianBlur(.5)).resize((w, h), Image.LANCZOS), (x, y))
    low = max(y + h for x, y, w, h in places().values()); page.save(OUT, quality=95); print(f'WW sheets: {len(DRAW)}, down to {low} of {TALL}')
