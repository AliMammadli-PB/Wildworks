"""Small life of the island: grouse, gull and duck on the wing, a duck on the water, a trout and the same one roasted on a stick, a frog, a lizard.
  blender -b -P Art/blender/life.py [-- names]      writes Art/genesis/found/GX_<Name>.glb, as found.py does. Centimetres, front to +X.
Every feather and scale is drawn by this script; no picture from outside. The red of the point colours (linear, 'Flap') says how far a point swings:
on birds 0 on the body and 0..1 from shoulder to wing tip, on the trout 0 at the nose and 1 at the tail, on the lizard 0 from the hips forward and 1 at the tail's tip."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from found import *
import found, cv2
import numpy as N
from scipy.interpolate import PchipInterpolator
pieces.clear()
S = 1024; K = 2   # the picture's side, and how much larger it is drawn
SWATCH = ('beak', 'beak2', 'leg', 'eye', 'comb', 'bone')

# ---- the picture: body on the left, coverts top right, single feathers below them, plain colours in the last column
class Sheet:
    def __init__(s, seed): s.img = N.zeros((S * K, S * K, 3), N.uint8); s.high = N.full((S * K, S * K), 90, N.uint8); s.r = N.random.default_rng(seed); s.sheen = .8
    def plumes(s, box, colour, size, soft=.5):
        """Small feathers over a box (x0, y0, x1, y1), the front ones over those behind. colour(u, v) -> feather, its edge; size(v): width and length in dots. v: 0 behind, 1 in front"""
        x0, y0, x1, y1 = (q * K for q in box); im, hi = s.img[y0:y1, x0:x1], s.high[y0:y1, x0:x1]; h, w = im.shape[:2]; y = 0.; odd = 0
        im[:] = colour(.5, 0.)[0]
        while y < h + 30:
            v = min(1, y / h); fw, fl = (q * K for q in size(v)); n = max(3, round(w / fw)); odd ^= 1
            for i in N.argsort(s.r.random(n + 2)):
                u = (i + odd * .5 + s.r.normal(0, .12)) / n; c, edge = (N.array(q, float) for q in colour(min(max(u, 0), .9999), min(1, max(0, v + s.r.normal(0, .006))))); edge = c + (edge - c) * soft; t = s.r.normal(1, .06); px, py = u * w, h - y + s.r.normal(0, fl * .08); a = s.r.normal(0, 5); g = fw * .72
                P = lambda k, dy: cv2.ellipse2Poly((int(px), int(py + dy)), (int(g * k), int(fl * k)), int(a), 0, 360, 24)
                cv2.fillPoly(im, [P(1., 0)], N.clip(edge * t, 0, 255).tolist(), cv2.LINE_AA); cv2.fillPoly(im, [P(.84, -fl * .12)], N.clip(c * t, 0, 255).tolist(), cv2.LINE_AA); cv2.fillPoly(im, [P(.5, -fl * .35)], N.clip(c * t * .93, 0, 255).tolist(), cv2.LINE_AA)
                cv2.fillPoly(hi, [P(1., 0)], 84, cv2.LINE_AA); cv2.fillPoly(hi, [P(.9, -fl * .08)], 104, cv2.LINE_AA); cv2.fillPoly(hi, [P(.6, -fl * .3)], 118, cv2.LINE_AA)
                if fl > 9 * K: b = (int(px), int(py + fl * .8)); cv2.line(im, (int(px), int(py - fl)), b, (c * t * .8).tolist(), 1, cv2.LINE_AA)
            y += fl * .62
        s.barbs(im, 5, 9)
    def barbs(s, im, amount, run): # fine threads along the feathers
        h, w = im.shape[:2]; n = cv2.GaussianBlur(s.r.normal(0, 1, (h, w)).astype('f4'), (0, 0), sigmaX=.8, sigmaY=run); im[:] = N.clip(im + (n / n.std() * amount)[..., None], 0, 255).astype(N.uint8)
    def quill(s, cell, colour): # one long feather, foot at the top. colour(across -1..1, along 0..1) -> rgb arrays
        x0, y0, x1, y1 = (q * K for q in cell); h, w = y1 - y0, x1 - x0; Y, X = N.mgrid[0:h, 0:w]; a, b = X / w * 2 - 1, Y / h; im = N.stack([N.broadcast_to(q, a.shape) for q in colour(a, b)], -1).astype('f4')
        d = b * h * .5 + N.abs(a) * w * .9; n = N.interp(d % 512, N.arange(512), cv2.GaussianBlur(s.r.normal(0, 1, (1, 512)).astype('f4'), (0, 0), .9)[0]); im *= (1 + .07 * n)[..., None]; im *= (1 - .22 * N.clip(N.abs(a) - .7, 0, 1) / .3)[..., None]
        shaft = N.exp(-(a * w / 2 / (1.6 * K)) ** 2) * (1 - .5 * b); im = im * (1 - .55 * shaft[..., None]) + N.array([200, 186, 160]) * .38 * shaft[..., None]; s.img[y0:y1, x0:x1] = N.clip(im, 0, 255); s.high[y0:y1, x0:x1] = N.clip(100 + 60 * shaft + 9 * n - 30 * a * a, 0, 255)
    def plain(s, colours):
        for i, n in enumerate(SWATCH):
            y = (512 + i * 64) * K; a = s.img[y:y + 64 * K, 960 * K:]; a[:] = N.clip(N.array(colours.get(n, (20, 14, 10))) + s.r.normal(0, 4, a.shape), 0, 255)
    def iris(s, colour, pupil=.17): # the eye from its middle outwards: pupil, iris, a dark rim
        y0 = (512 + SWATCH.index('eye') * 64 + 16) * K; y = (N.arange(64 * K) + (y0 - 16 * K) - y0) / (32 * K); c = N.array([(9, 8, 8) if q < pupil else colour if q < .40 else (16, 13, 11) for q in y]); s.img[y0 - 16 * K:y0 + 48 * K, 960 * K:] = c[:, None]
    def surface(s, name, k=.8, bump=.03, wet=None):
        im = cv2.resize(s.img, (S, S), interpolation=cv2.INTER_AREA); H = cv2.resize(cv2.GaussianBlur(s.high.astype('f4'), (0, 0), K * .6), (S, S), interpolation=cv2.INTER_AREA); gx, gy = cv2.Sobel(H, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(H, cv2.CV_32F, 0, 1) / 8
        if bump > .05: k_ = N.ones((S, S), 'f4'); k_[:, :BODY[2]] = N.interp(N.arange(S) / S, [0, .28, .48], [.16, .30, 1])[:, None]; gx, gy = gx * k_, gy * k_ # on a bird's head they are as fine as hair
        n = N.dstack([-gx * bump, gy * bump, N.ones_like(gx)]); n /= N.linalg.norm(n, axis=2, keepdims=True); got = []
        for a, what in ((im, 'Color'), (((n * .5 + .5) * 255).astype(N.uint8), 'Normal')):
            i = bpy.data.images.new(f'T_{name}_{what}', S, S)
            if what == 'Normal': i.colorspace_settings.name = 'Non-Color'
            i.pixels.foreach_set(N.dstack([a[::-1] / 255., N.ones((S, S))]).astype('f4').ravel()); i.pack(); got.append(i)
        if bump <= .05: return surface(name, got[0], got[1], k=k)
        g = N.full((S, S), k, 'f4'); g[:int(S * .33), :BODY[2]] = s.sheen # the birds' beaks and eyes shine by themselves
        for i, n in enumerate(SWATCH): g[512 + i * 64:576 + i * 64, 960:] = dict(eye=.04, beak=.38, beak2=.35, leg=.55).get(n, k)
        i = bpy.data.images.new(f'T_{name}_Rough', S, S); i.colorspace_settings.name = 'Non-Color'; i.pixels.foreach_set(N.dstack([N.ones((S, S)), g[::-1], N.zeros((S, S)), N.ones((S, S))]).astype('f4').ravel()); i.pack(); return surface(name, got[0], got[1], i)
at = lambda box: lambda a, b: ((box[0] + (box[2] - box[0]) * a) / S, 1 - (box[1] + (box[3] - box[1]) * b) / S)
BODY, TOP, UNDER = (0, 0, 512, 1024), (512, 0, 1024, 256), (512, 256, 1024, 512); CELL = lambda i: (512 + 64 * i, 512, 576 + 64 * i, 1024)
def dot(name): i = SWATCH.index(name); return lambda a, b: ((976 + 32 * a) / S, 1 - (512 + 64 * i + 16 + 32 * b) / S)

# ---- the mesh: gathered in lists, one mesh in the end
class Shape:
    def __init__(s): s.v, s.f, s.uv, s.k = [], [], [], []
    def grid(s, P, UV, flap=None, close=False): # P[i][j]: rows of points; UV the same, one more column if closed
        o = len(s.v); n, m = len(P), len(P[0]); s.v += [tuple(q) for r in P for q in r]; s.k += [0.] * (n * m) if flap is None else [flap(q) for r in P for q in r]
        for i in range(n - 1):
            for j in range(m if close else m - 1):
                l = (j + 1) % m; s.f.append((o + i * m + j, o + i * m + l, o + (i + 1) * m + l, o + (i + 1) * m + j)); s.uv += [UV[i][j], UV[i][j + 1], UV[i + 1][j + 1], UV[i + 1][j]]
    def loft(s, stations, sides, rings, box, start=0., stop=1., head=0): # stations: x, z, half width, how far up, how far down; from behind to the front. head: so many of the rings go to the last third, neck and head
        q = N.array(stations, float); d = N.r_[0, N.cumsum(N.hypot(N.diff(q[:, 0]), N.diff(q[:, 1])))]; d /= d[-1]; F = PchipInterpolator(d, q); T = N.r_[N.linspace(0, .64, rings - head, endpoint=False), N.linspace(.64, 1, head)] if head else N.linspace(0, 1, rings); C = F(T); W = F(T, 1)[:, :2]; W /= N.linalg.norm(W, axis=1, keepdims=True) + 1e-9
        P, UV = [], []
        for c, w, t in zip(C, W, T):
            r = []
            for j in range(sides): a = 2 * pi * j / sides; y, z = sin(a) * c[2], -cos(a); z *= c[3] if z > 0 else c[4]; r.append((c[0] - w[1] * z, y, c[1] + w[0] * z))
            P.append(r); UV.append([at(box)(j / sides, 1 - t) for j in range(sides + 1)])
        s.grid(P, UV, close=True); s.line = lambda t: F(t)
    def feather(s, foot, end, wide, top, under, up=(0, 0, 1), flap=None, bow=0., blunt=.45, n=5): # a blade seen from both sides, its middle standing a little higher than its sides, its end round
        foot, end, up = Vector(foot), Vector(end), Vector(up); way = end - foot; side = way.cross(up).normalized(); up = side.cross(way).normalized(); T = [0, .30, .62, .86, .96, 1][:n + 1]; w = [.55, .95, 1., .86, .5 + .3 * blunt, blunt * .55]
        for z, cell, flip in ((.04, top, 1), (-.04, under, -1)):
            E = (-1, 0, 1) if flip > 0 else (-1, 1); P = [[foot + way * t + up * (z - bow * t * t * way.length + (.075 * wide * k * (1 - abs(e)) if flip > 0 else 0)) + side * flip * e * wide / 2 * k for e in E] for t, k in zip(T, w)]; s.grid(P, [[at(CELL(cell))(.5 + .48 * e * k, .01 + .98 * t) for e in E] for t, k in zip(T, w)], flap)
    def ball(s, c, r, name, n=7, m=4, look=None): # an eye and the like; look: where its middle points, else to the side
        q = Vector((0, 1, 0)).rotation_difference(Vector(look)) if look else Vector((0, 1, 0)).rotation_difference(Vector((0, 1, 0))); P = [[Vector(c) + q @ Vector((sin(b) * cos(a) * r[0], cos(b) * r[1], sin(b) * sin(a) * r[2])) for a in [2 * pi * j / n for j in range(n)]] for b in [.02 + (pi - .04) * i / m for i in range(m + 1)]]; s.grid(P, [[dot(name)(j / n, i / m) for j in range(n + 1)] for i in range(m + 1)], close=True)
    def rod(s, a, b, r, R, name, n=5, flat_=1.): # a leg, a toe
        a, b = Vector(a), Vector(b); w = (b - a).normalized(); u = w.orthogonal().normalized(); u = Vector((0, 1, 0)) if abs(w.y) < .5 else u; v = w.cross(u).normalized(); u = v.cross(w)
        s.grid([[p + (u * cos(k) + v * sin(k) * flat_) * q for k in [2 * pi * j / n for j in range(n)]] for p, q in ((a, r), (b, R))], [[dot(name)(j / n, i) for j in range(n + 1)] for i in (0, 1)], close=True)
    def mirror(s, i, j): # what was added since, on the other side too (i: points, j: faces, before)
        c = sum(len(f) for f in s.f[:j]); o = len(s.v); s.v += [(x, -y, z) for x, y, z in s.v[i:]]; s.k += s.k[i:]; q = s.uv[c:]; F = s.f[j:]; k = 0
        for f in F: s.f.append(tuple(o + p - i for p in f[::-1])); s.uv += q[k:k + len(f)][::-1]; k += len(f)
    def now(s): return len(s.v), len(s.f)
    def done(s, mat, name):
        o = mesh(name, s.v, s.f, mat, s.uv); me = o.data; me.validate(); c = me.color_attributes.new('Flap', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', [q for k in s.k for q in (k, 0., 0., 1.)]); me.color_attributes.active_color = c; parts.append(o); return o

def wing(s, semi, root, chord, x0, z0, wrist=.46, forward=.16, tipx=-.55, sec=8, prim=9, arch=.0, thick=.1, plain=0, hand=lambda k: 0, even=1.):
    """One open wing on the left (Y over 0) and its mirror. plain: so many feathers next to the body carry no mirror; hand(k): the picture of the hand's feather k, 0 the inner one; even: how far the ends of the arm's feathers stray; semi: half the span; x0, z0: the front edge at the shoulder"""
    i, j = s.now(); flap = lambda q: float(N.clip((q[1] - root) / (semi - root), 0, 1)); y = lambda t: root * .55 + (semi - root * .55) * t
    lead = PchipInterpolator([0, wrist, .8, 1], [x0, x0 + forward * chord, x0 - .02 * chord, x0 + tipx * chord * .8]); deep = PchipInterpolator([0, wrist, .9], [.62 * chord, .5 * chord, .16 * chord]); z = lambda t: z0 + arch * semi * sin(pi * min(1, t * 1.1)) * .5
    T = [k / 14 * .9 for k in range(15)]; q_ = N.array([(1., .10), (.55, .75), (.14, .8), (0, 0), (.2, -.35), (1., -.12)]); fine_ = PchipInterpolator([0, 1, 2, 3, 4, 5], q_)([0, .5, 1, 1.5, 2, 2.35, 2.7, 3, 3.5, 4, 5]); prof = [tuple(q) for q in fine_]; P, UV = [], []; over, below = N.interp([0, .5, 1, 1.5, 2, 2.35, 2.7, 3], [0, 1, 2, 3], [.98, .55, .14, .01]), N.interp([3, 3.5, 4, 5], [3, 4, 5], [.01, .2, .98])
    for t in T:
        d, th = float(deep(t)), thick * chord * (1 - .7 * t); P.append([(float(lead(t)) - a * d, y(t), z(t) + b * th) for a, b in prof])
    s.grid([r[:8] for r in P], [[at(TOP)(.01 + .98 * t / .9, a) for a in over] for t in T], flap); s.grid([r[7:] for r in P], [[at(UNDER)(.01 + .98 * t / .9, a) for a in below] for t in T], flap)
    te = x0 - chord
    for k in range(sec): t = .03 + (wrist + .02) * k / (sec - 1); foot = (float(lead(t)) - .4 * float(deep(t)), y(t), z(t) + .012 * chord); s.feather(foot, (te + .03 * even * chord * sin(k * 2.1), y(t) + .04 * chord, z(t) - .02 * chord), (y(wrist) - y(0)) / sec * 2.1, 0 if k < plain else 1, 3, flap=flap, bow=.03, blunt=.6)
    A, B, C = (N.array(q) for q in ((te, y(wrist + .04)), (te * .82 + .18 * lead(1), y(.88)), (float(lead(1)), semi)))
    for k in range(prim):
        t = k / (prim - 1); e = A * (1 - t) ** 2 + 2 * B * t * (1 - t) + C * t * t; u = wrist + .02 + (.86 - wrist) * t; foot = (float(lead(u)) - .45 * float(deep(u)) * (1 - .5 * t), y(u), z(u) + .01 * chord - .0025 * chord * k)
        s.feather(foot, (e[0], e[1], z(1) - .004 * chord * k), chord * (.27 - .1 * t), hand(k), 2, flap=flap, bow=.02, blunt=.42)
    s.mirror(i, j)
def tail(s, x, z, long, n, wide, spread, up=0., arc=0.):
    for k in range(n):
        a = (k - (n - 1) / 2) / ((n - 1) / 2); s.feather((x, a * wide * .5, z + .05 * abs(a)), (x - long * cos(a * spread) + arc * abs(a), a * wide * .5 + long * sin(a * spread), z + up * long - .12 * abs(a)), wide * 1.15, 4, 5, bow=.02, blunt=.7)
mixc = lambda a, b, t: tuple(x + (y - x) * t for x, y in zip(a, b))
def bars(c, d, f, sharp=.35): # a feather crossed by bands
    def g(a, b): k = N.clip((N.sin((b * f + .1 * N.abs(a)) * 2 * pi) + sharp) * 3, 0, 1); return [p + (q - p) * k for p, q in zip(c, d)]
    return g
def tip(c, d, t, soft=.03):
    def g(a, b): k = N.clip((b - t + .06 * a) / soft, 0, 1); return [p + (q - p) * k for p, q in zip(c, d)]
    return g

@piece('Grouse')
def f(): # a willow grouse between winter and summer: brown barred back and neck, white wings and belly
    s = Sheet(3); r = s.r; brown, dark, white = (126, 78, 44), (44, 28, 18), (228, 222, 210)
    def body(u, v):
        back = abs(u - .5) * 2   # 0 on the back, 1 under the belly
        if v > .62 or back < .5 + .12 * r.normal(): c = mixc(brown, (150, 96, 52), r.random()) if r.random() < .75 else (196, 160, 112); return (white, (150, 118, 84)) if r.random() < .10 + .3 * (v < .55) * back else (c, dark)
        return white, (196, 186, 170)
    s.plumes(BODY, body, lambda v: (30 - 15 * v, 24 - 13 * v)); c = lambda u, v: (white, (186, 176, 160)) if u > .16 or r.random() < .5 else (brown, dark); s.plumes(TOP, lambda u, v: c(u, v), lambda v: (22, 34 - 16 * v)); s.plumes(UNDER, lambda u, v: ((214, 210, 202), (176, 170, 160)), lambda v: (22, 34 - 16 * v))
    s.quill(CELL(0), tip((222, 218, 208), (214, 208, 196), .8)); s.quill(CELL(1), lambda a, b: (224, 219, 208)); s.quill(CELL(2), lambda a, b: (196, 193, 186)); s.quill(CELL(3), lambda a, b: (200, 197, 190)); s.quill(CELL(4), tip((34, 27, 23), (206, 198, 184), .93)); s.quill(CELL(5), tip((40, 33, 29), (200, 192, 178), .93))
    s.plain(dict(beak=(30, 26, 24), leg=(214, 208, 196), comb=(168, 26, 16))); s.iris((58, 31, 16), .24); g = Shape()
    g.loft([(-13, .6, .6, .5, .6), (-11, .5, 2.6, 1.6, 1.9), (-6, .2, 4.8, 3.5, 4.1), (0, 0, 5.6, 4.3, 5.1), (5, .3, 5., 4., 4.6), (8.6, 1.3, 3.2, 2.9, 3.2), (11.4, 2.2, 2.35, 2.2, 2.3), (13.8, 2.8, 2.3, 2.2, 2.), (15.8, 2.7, 1.7, 1.6, 1.4), (17.2, 2.2, .6, .7, .6)], 28, 38, BODY)
    wing(g, 31, 4, 14, 6.2, 2.6, forward=.12, tipx=-.62, sec=7, prim=8, arch=.05); tail(g, -9.5, .5, 9.5, 8, 5.2, .42)
    i, j = g.now(); g.ball((14.6, 1.84, 3.4), (.46, .34, .46), 'eye', 14, 9, (.24, .93, .26)); g.ball((14.5, 1.5, 4.25), (.85, .22, .26), 'comb', 6, 3); g.rod((-3, 1.7, -4.), (-9.5, 1.5, -2.6), .85, .4, 'leg'); g.rod((-9.3, 1.5, -2.7), (-12, 1.6, -2.2), .5, .12, 'leg'); g.mirror(i, j)
    g.rod((16.6, 0, 2.35), (18.8, 0, 1.5), .75, .12, 'beak', 6); g.done(s.surface('Grouse', bump=.075), 'Grouse')
@piece('Gull')
def f(): # a herring gull: white, the mantle grey, black fingers with white ends
    s = Sheet(4); white, grey_ = (236, 236, 232), (150, 160, 168)
    s.plumes(BODY, lambda u, v: (grey_, (176, 184, 190)) if abs(u - .5) < .15 and .3 < v < .6 else (white, (214, 216, 216)), lambda v: (30 - 16 * v, 24 - 14 * v)); s.plumes(TOP, lambda u, v: (grey_, (170, 179, 186)), lambda v: (20, 36 - 20 * v)); s.plumes(UNDER, lambda u, v: ((226, 228, 228), (204, 208, 210)), lambda v: (20, 36 - 20 * v))
    def finger(c, k, black, end, spot=False): return lambda a, b: [N.where((b > end + .02 * a * a) | (spot & (b > .74) & (b < .84 - .03 * a * a) & (N.abs(a) < .9)), e, q + (d - q) * N.clip((b - black - .10 * a) / .02, 0, 1)) for q, d, e in zip(c, k, (236, 235, 230))]
    grey, black = (146, 155, 163), (25, 24, 25)
    s.quill(CELL(0), finger(grey, black, .56, .965)); s.quill(CELL(6), finger(grey, black, .34, .972, True)); s.quill(CELL(1), tip((150, 160, 168), (236, 236, 232), .86)); s.quill(CELL(2), finger((206, 210, 212), (74, 73, 74), .62, .97)); s.quill(CELL(3), lambda a, b: (222, 225, 226)); s.quill(CELL(4), lambda a, b: (238, 238, 234)); s.quill(CELL(5), lambda a, b: (226, 228, 228))
    s.plain(dict(beak=(222, 172, 52), beak2=(196, 48, 26), leg=(206, 150, 140), eye=(26, 22, 16))); s.iris((206, 176, 88), .21); g = Shape()
    g.loft([(-20, .8, .7, .6, .7), (-16, .6, 3., 1.8, 2.4), (-8, .1, 5.4, 3.8, 5.), (0, 0, 6.3, 4.8, 6.1), (8, .4, 5.7, 4.6, 5.4), (13.5, 1.3, 3.9, 3.5, 3.9), (18, 2., 3., 2.9, 3.), (21.6, 2.4, 2.9, 2.8, 2.6), (24.6, 2.1, 2.1, 1.9, 1.8), (26.4, 1.7, .9, 1., .9)], 28, 38, BODY)
    wing(g, 65, 4.6, 16.5, 8.5, 3.4, wrist=.44, forward=.34, tipx=-.95, sec=9, prim=8, arch=.045, thick=.12, hand=lambda k: 6 if k > 5 else 0 if k > 1 else 1); tail(g, -14.5, .7, 14, 7, 6., .3)
    i, j = g.now(); g.ball((23, 2.28, 3.1), (.47, .34, .47), 'eye', 14, 9, (.26, .92, .28)); g.rod((-8, 1.8, -4.4), (-20, 1.6, -2.2), .5, .4, 'leg', 4); g.rod((-20, 1.6, -2.2), (-25, 1.9, -1.8), .6, 1.3, 'leg', 4, .25); g.mirror(i, j)
    X = N.array([25.4, 26.4, 27.5, 28.6, 29.5, 30.3, 31., 31.5, 31.75]); hi, lo = PchipInterpolator([25.4, 28, 29.8, 31, 31.75], [2.72, 2.55, 2.38, 1.75, .62])(X), PchipInterpolator([25.4, 28, 29.6, 30.6, 31.75], [.92, .72, .42, .62, .5])(X); W = PchipInterpolator([25.4, 28, 30.4, 31.75], [.92, .66, .48, .06])(X) # its beak: hooked over at the tip, an angle under it, where the red spot is
    g.grid([[(x, w * sin(a_), (h + l) / 2 - (h - l) / 2 * cos(a_)) for a_ in [2 * pi * j / 12 for j in range(12)]] for x, h, l, w in zip(X, hi, lo, W)], [[dot('beak')(j / 12, i / 8) for j in range(13)] for i in range(9)], close=True); [g.ball((29.5, k * .43, .86), (.50, .10, .30), 'beak2', 10, 4) for k in (1, -1)]; g.done(s.surface('Gull', bump=.075), 'Gull')

GREEN = (22, 62, 42)
def drake(s, swim=False): # the picture of a mallard drake
    r = s.r; silver, brown = (158, 154, 146), (112, 92, 74)
    ring, c = (.672, .50) if not swim else (.648, .49) # where the white ring runs, where the breast ends
    def body(u, v):
        back = abs(u - .5) * 2; v += r.normal(0, .008) * (v < c + .05)
        if head: return mixc(GREEN, (28, 78, 74), r.random() * .8), (14, 40, 30)
        if v > c - .04 * back: return (88, 46, 30), (64, 32, 22)
        if v < .10 and not swim or v < .07: return (222, 218, 208), (190, 184, 174)
        if v < .21: return (24, 26, 26), (14, 16, 16)
        return (mixc(brown, (90, 76, 62), r.random()), (142, 126, 108)) if back < .42 else (silver, (128, 124, 116))
    x0, y0, x1, y1 = (q * K for q in BODY); lay = []
    for head in (True, False): s.plumes(BODY, body, lambda v: (26 - 15 * v, 20 - 12 * v)); lay.append((s.img[y0:y1, x0:x1].astype('f4'), s.high[y0:y1, x0:x1].astype('f4')))
    h, w = y1 - y0, x1 - x0; V_, U_ = 1 - N.mgrid[0:h, 0:w][0] / h, N.mgrid[0:h, 0:w][1] / w; fray = cv2.GaussianBlur(r.normal(0, 1, (h, w)).astype('f4'), (0, 0), sigmaX=2.2, sigmaY=7); fray = fray / fray.std() * .0016 + .0016 * N.sin(U_ * 2 * pi * 3 + 1); back = N.clip((N.abs(U_ - .5) - .035) / .02, 0, 1) # thin and even all round, open at the nape alone
    up = N.clip((V_ + fray - ring) / .0014 + .5, 0, 1); in_ = N.clip((.0085 * back + .0005 - N.abs(V_ + fray - ring)) / .0014 + .5, 0, 1) * (back > 0); white = N.dstack([N.full((h, w), q, 'f4') for q in (226, 223, 214)]) * (1 + fray[..., None] * 14)
    im, hi = (b_ + (a_ - b_) * (up[..., None] if a_.ndim == 3 else up) for a_, b_ in zip(*lay)); s.img[y0:y1, x0:x1] = N.clip(im + (white - im) * in_[..., None], 0, 255); s.high[y0:y1, x0:x1] = N.clip(hi, 0, 255)
    s.plumes(TOP, lambda u, v: (mixc((122, 112, 102), (106, 96, 88), r.random()), (148, 138, 126)), lambda v: (20, 34 - 18 * v)); s.plumes(UNDER, lambda u, v: ((214, 212, 206), (188, 184, 176)), lambda v: (20, 34 - 18 * v))
    def mirror_(a, b): # the feathers' ends make the band: a thin white line, a black one, violet blue with a sheen that turns to blue-green on one side, black, white
        w = b + .012 * a * a; k = N.clip(.5 + .42 * a + .25 * N.sin(b * 60), 0, 1); o = [p + (q - p) * k for p, q in zip((33, 26, 62), (22, 36, 68))]
        for lo, hi, c in ((0, .715, (112, 103, 93)), (.715, .745, (214, 211, 204)), (.745, .785, (17, 16, 17)), (.90, .945, (17, 16, 17)), (.945, 2, (230, 228, 222))): o = [N.where((w >= lo) & (w < hi), e, q) for e, q in zip(c, o)]
        return o
    s.quill(CELL(0), tip((112, 102, 92), (84, 74, 66), .6, .3)); s.quill(CELL(1), mirror_); s.quill(CELL(2), lambda a, b: (176, 172, 166)); s.quill(CELL(3), lambda a, b: (196, 193, 187)); s.quill(CELL(4), tip((204, 198, 188), (226, 222, 214), .5, .3)); s.quill(CELL(5), lambda a, b: (208, 204, 196))
    s.plain(dict(beak=(186, 164, 58), beak2=(38, 34, 28), leg=(206, 96, 34))); s.iris((52, 27, 13), .24); s.sheen = .52
@piece('Duck')
def f(): # a mallard drake in flight, neck stretched
    s = Sheet(5); drake(s); g = Shape()
    g.loft([(-21, 1., .8, .6, .8), (-17, .8, 3.2, 2., 2.6), (-9, .2, 6., 4.2, 5.4), (0, 0, 6.9, 5., 6.3), (7, .4, 5.9, 4.6, 5.4), (12, 1.3, 3.7, 3.2, 3.6), (16, 2., 2.6, 2.4, 2.5), (20, 2.6, 2.7, 2.6, 2.5), (23.6, 2.8, 2.6, 2.7, 2.4), (25.6, 2.4, 1.85, 1.75, 1.55), (27., 2., 1.32, 1.08, .95), (27.5, 1.85, .5, .4, .4)], 28, 44, BODY, head=22)
    wing(g, 46, 5, 15, 8, 3.2, wrist=.47, forward=.2, tipx=-.7, sec=11, prim=8, arch=.04, thick=.12, plain=3, even=.3); tail(g, -16.5, 1., 10, 7, 6., .4)
    i, j = g.now(); g.ball((23.6, 2.34, 3.5), (.44, .36, .44), 'eye', 14, 9, (.22, .94, .26)); g.rod((-9, 2.4, -4.6), (-17, 2., -3), .55, .4, 'leg', 4); g.rod((-17, 2, -3), (-22, 2.4, -2.4), .6, 1.7, 'leg', 4, .2); g.mirror(i, j)
    bill(g, 26.5, 2.05, 5.3); g.done(s.surface('Duck', bump=.075), 'Duck')
def bill(g, x, z, long): # high at the face, then hollow along its top and flat, wider towards its round end; a nail at the tip, a nostril near the face
    T = N.array([0, .10, .22, .36, .52, .68, .82, .92, .975, 1.]); W = PchipInterpolator([0, .2, .5, .8, .93, 1], [1.22, 1.12, 1.08, 1.30, 1.05, .25])(T); H = PchipInterpolator([0, .2, .45, .75, 1], [1.28, .92, .56, .36, .10])(T); D = PchipInterpolator([0, .3, .8, 1], [.62, .46, .30, .08])(T); n = 14
    P = [[(x + long * t, w * cos(a), z - 1.05 * t + .25 * t ** 3 + (h * sin(a) if sin(a) > 0 else d * sin(a))) for a in [2 * pi * j / n for j in range(n)]] for t, w, h, d in zip(T, W, H, D)]; g.grid(P, [[dot('beak')(j / n, t) for j in range(n + 1)] for t in T], close=True)
    g.ball((x + long * .965, 0, z - .74), (.34, .34, .15), 'beak2', 8, 3); [g.ball((x + long * .27, k * .62, z + .33), (.30, .08, .09), 'beak2', 6, 3) for k in (1, -1)]
@piece('DuckSwim')
def f(): # the drake on the water: the water's face is at zero
    s = Sheet(6); drake(s, True); g = Shape()
    g.loft([(-24, 6.4, .7, .5, .6), (-20, 5.2, 3.4, 1.9, 2.8), (-13, 3.4, 6.6, 4.6, 5.8), (-4, 2.4, 8., 6.2, 7.2), (6, 2.6, 7.6, 5.9, 6.9), (12, 4.2, 5.6, 5., 5.4), (14.2, 8.6, 3.4, 3.4, 3.3), (14.4, 13., 2.25, 2.1, 2.2), (15.2, 16.4, 2.35, 2.3, 2.3), (17.4, 18.9, 2.75, 2.5, 2.8), (20.2, 18.75, 2.45, 2.35, 2.1), (22., 18.1, 1.75, 1.6, 1.5), (23.2, 17.7, 1.3, 1.05, .95), (23.7, 17.55, .5, .4, .4)], 30, 66, BODY, head=40)
    i, j = g.now(); P, UV = [], []   # a folded wing, laid to the side
    for t in N.linspace(0, 1, 9):
        A_ = (-1, -.55, 0, .5, 1, 1.25); x = 9 - 29 * t; h = 4.9 * sin(pi * min(1, .12 + t * .9)) ** .7 + .3; z = 6. + .9 * t + 1.6 * t * t; y = 7.1 * (1 - .8 * t ** 3.2) + .9 * sin(pi * t) + .3; P.append([(x, y * (1 - .55 * a * a if a > 0 else 1 - .12 * a * a) - .5 * abs(a), z + h * a * (.72 if a > 0 else .9) if a <= 1 else z + h * .72 - 2.2) for a in A_]); UV.append([at(TOP)(.02 + .96 * t, .03 + .94 * (1.25 - a) / 2.25) for a in A_])
    g.grid([r[::-1] for r in P], [r[::-1] for r in UV]); g.ball((18.6, 2.45, 19.5), (.44, .36, .44), 'eye', 14, 9, (.24, .93, .26))
    for k in range(3): g.feather((-9 - k, 5.9 - .7 * k, 8.4 + .7 * k), (-25.5 + 1.2 * k, 1.2 + .5 * k, 10.2 + .7 * k), 3., 0, 2, up=(-.1, .75, .6), bow=.02)
    g.mirror(i, j)
    tail(g, -19, 6.4, 9, 7, 5.4, .42, up=.16); P = [(-20 - 3 * sin(a) * 1.2, 0, 8.2 + 2.2 * (1 - cos(a))) for a in (0, .7, 1.4, 2.2, 3.1)]; [g.rod(a, b, .45, .4, 'beak2', 4) for a, b in zip(P, P[1:])]
    bill(g, 22.7, 17.75, 5.); g.done(s.surface('DuckSwim', bump=.075), 'DuckSwim')

# ---- the trout
def troutskin(s, roast):
    B = tuple(q * K for q in BODY); h, w = B[3], B[2]; r = s.r; Y, X = N.mgrid[0:h, 0:w].astype('f4'); v = 1 - Y / h; back = N.abs(X / w - .5) * 2   # v: 1 at the nose
    n1 = cv2.resize(cv2.GaussianBlur(r.normal(0, 1, (h // 8, w // 8)).astype('f4'), (0, 0), 6), (w, h), interpolation=cv2.INTER_CUBIC); n1 /= n1.std(); n2 = cv2.resize(cv2.GaussianBlur(r.normal(0, 1, (h // 2, w // 2)).astype('f4'), (0, 0), 2.5), (w, h)); n2 /= n2.std()
    stops = [0, .3, .52, .72, .86, 1]; cols = [(58, 54, 32), (88, 78, 42), (146, 118, 62), (188, 156, 92), (216, 202, 172), (224, 216, 198)]; b = N.clip(back + .035 * n1, 0, 1); im = N.stack([N.interp(b, stops, [c[k] for c in cols]) for k in range(3)], -1)
    cell = 7 * K; q = cell / 2; row = N.floor(Y / q); xx = (X + (row % 2) * q) % cell - q; yy = Y % q; e = N.hypot(xx / q, (q - yy) / cell * 1.1); sc_ = N.clip(e, 0, 1) * (v < .80); im *= (1.08 - .17 * sc_)[..., None]
    for i in range(210): # spots, dark above, some red on the flank, each in a pale ring
        a, t = r.uniform(.06, .66), r.uniform(.06, .97); red_ = .40 < a < .62 and r.random() < .5 and t < .78; x = int((.5 + a / 2 * r.choice((-1, 1))) * w); y = int((1 - t) * h); z = int(r.uniform(4.5, 8.5) * K * (.65 if t > .8 else 1)); halo, core = N.zeros((h, w), 'f4'), None
        y0, y1, x0, x1 = max(0, y - 3 * z), min(h, y + 3 * z), max(0, x - 3 * z), min(w, x + 3 * z); d = N.hypot((X[y0:y1, x0:x1] - x), (Y[y0:y1, x0:x1] - y) * .85) / z + .10 * n2[y0:y1, x0:x1]; p = im[y0:y1, x0:x1]; k = N.clip((1.75 - d) * 2.5, 0, 1)[..., None] * (.45 if a > .3 else .15); p[:] = p * (1 - k) + N.array([206, 184, 128]) * k; k = N.clip((1 - d) * 4, 0, 1)[..., None] * .93; p[:] = p * (1 - k) + N.array((158, 44, 20) if red_ else (30, 24, 18)) * k
    g = N.exp(-((v - (.80 - .19 * (back - .55) ** 2)) / .006) ** 2) * (back > .28); im *= (1 - .6 * g)[..., None]; im *= (1 - .35 * N.exp(-((back - .47) / .008) ** 2) * (v < .76))[..., None]
    mouth = N.exp(-((back - (.60 + .25 * (1 - v) / .1 * .3)) / .02) ** 2) * (v > .90); im *= (1 - .7 * mouth)[..., None]; im += (n2 * 3)[..., None]; H = 100 + 40 * (1 - sc_) - 70 * g - 60 * mouth
    if roast: # skin gone gold and brown, blistered, burnt along the back and on the ridges, cut across in three places
        L = im @ N.array([.3, .5, .2]); L = (L - 90) / 110; t = N.clip(.5 + .28 * L + .13 * n1 + .05 * n2, 0, 1); im = N.stack([N.interp(t, [0, .35, .65, 1], c) for c in ((38, 112, 176, 214), (20, 62, 112, 160), (12, 28, 52, 92))], -1); burn = N.clip((n1 * .5 + n2 * .22 + .9 * N.clip(.32 - back, 0, 1) / .32 + 1.2 * (v < .08) + .8 * (v > .95) - .75) * 1.6, 0, .92); im = im * (1 - burn[..., None]) + N.array([24, 15, 10]) * burn[..., None]
        for t in (.36, .48, .60): d = (v - t - .10 * (back - .5) + .003 * n2) / .0055; k = N.clip(1.5 - N.abs(d), 0, 1) * (N.abs(back - .46) < .23); im = im * (1 - k[..., None]) + N.array([196, 150, 104]) * k[..., None]; rim = N.exp(-((N.abs(d) - 1.9) / .5) ** 2) * (N.abs(back - .46) < .25); im *= (1 - .65 * rim)[..., None]; H -= 60 * k
        H += 16 * n2 + 10 * n1
    s.img[:h, :w] = N.clip(im, 0, 255); s.high[:h, :w] = N.clip(H, 0, 255)
    fin = lambda c, d, spots=False: lambda a, b: [N.clip((p + (q - p) * b) * (1 + .22 * N.sin(a * 46 + b * 3)), 0, 255) for p, q in zip(c, d)]
    for i, (c, d) in enumerate((((108, 88, 48), (92, 70, 40)), ((150, 112, 62), (170, 104, 58)), ((116, 90, 50), (76, 58, 36)))): s.quill(CELL(i), fin(*((c, d) if not roast else ((96, 52, 22), (26, 16, 10)))))
    s.plain(dict(eye=(14, 12, 10) if not roast else (206, 196, 176), beak=(196, 160, 70) if not roast else (120, 76, 36), bone=(182, 146, 98)))
FISH = [(-13.2, .15, .28, 1.25, 1.25), (-11.4, .1, .5, 1.2, 1.15), (-8, 0, 1.0, 1.75, 1.8), (-3, 0, 1.65, 2.75, 2.95), (2.5, 0, 1.95, 3.1, 3.4), (7, 0, 1.85, 2.75, 3.), (10.5, 0, 1.6, 2.2, 2.3), (13, -.1, 1.25, 1.65, 1.65), (14.8, -.25, .92, 1.08, 1.12), (15.7, -.32, .62, .68, .72), (16.05, -.36, .2, .22, .24)]
def fish(g, bend=None):
    g.loft(FISH, 18, 30, BODY); long = lambda q: float(N.clip((16 - q[0]) / 32, 0, 1))
    def fin(feet, ends, cell, y=lambda x: 0., k=2): # rays between a line of feet and a line of ends, seen from both sides
        n = len(feet)
        for side in (.03, -.03):
            P = [[Vector(a).lerp(Vector(b), i / k) + Vector((0, side, 0)) for i in range(k + 1)] for a, b in zip(feet, ends)]; UV = [[at(CELL(cell))(.04 + .92 * j / (n - 1), .02 + .96 * i / k) for i in range(k + 1)] for j in range(n)]
            g.grid(P if side < 0 else P[::-1], UV if side < 0 else UV[::-1])
    fin([(-12.6, 0, z) for z in (1.35, .7, .15, -.4, -1.05)], [(-16.2, 0, 3.6), (-15.9, 0, 1.9), (-15.5, 0, .15), (-15.9, 0, -1.6), (-16.1, 0, -3.3)], 2)
    fin([(x, 0, z) for x, z in ((3.4, 2.9), (2., 2.9), (.6, 2.8), (-.9, 2.6))], [(2.2, 0, 5.4), (.6, 0, 5.2), (-1.1, 0, 4.4), (-2.3, 0, 3.5)], 0); fin([(-7.4, 0, 1.6), (-8.2, 0, 1.45)], [(-8.8, 0, 2.7), (-9.4, 0, 2.2)], 1)
    fin([(x, 0, z) for x, z in ((-6, -2.), (-7.1, -1.8), (-8.4, -1.5))], [(-7.8, 0, -4.1), (-8.7, 0, -3.4), (-9.4, 0, -2.4)], 1); i, j = g.now()
    fin([(8.2, 1.35, -2.1), (7.9, 1.45, -1.7), (7.6, 1.55, -1.3)], [(5.2, 3.2, -3.5), (4.6, 3.3, -2.7), (4.7, 3., -1.9)], 1); fin([(-.6, .8, -2.95), (-1.2, .9, -2.85), (-1.8, .9, -2.7)], [(-2.9, 1.9, -4.3), (-3.5, 1.9, -3.8), (-3.7, 1.6, -3.2)], 1)
    g.ball((13., .98, .62), (.72, .28, .72), 'beak', 10, 4); g.ball((13.03, 1.12, .62), (.44, .21, .44), 'eye', 8, 4); g.mirror(i, j); g.k = [long(q) for q in g.v]
@piece('Fish')
def f(): s = Sheet(7); troutskin(s, False); g = Shape(); fish(g); g.done(s.surface('Fish', k=.32, bump=.02), 'Fish')
@piece('FishRoast')
def f(): # on its side, a peeled stick through it from the mouth to the tail
    s = Sheet(8); troutskin(s, True); g = Shape(); fish(g); w = lambda q: Vector((q[0], q[2] + .035 * q[0] ** 2 * .3, 2. + (q[1] if q[1] > 0 else q[1] * .96) + .25 * sin(q[0] * .5)))
    g.v = [tuple(w(q) * (1 if True else 1)) for q in g.v]; g.f = [f_[::-1] for f_ in g.f]; g.uv = [q for i in range(0, len(g.uv), 4) for q in g.uv[i:i + 4][::-1]]; g.k = [0.] * len(g.v); 
    s.quill(CELL(6), lambda a, b: (104, 74, 48)); s.barbs(s.img[512 * K:, 896 * K:960 * K], 14, 7)
    def stick(q, w, cell): # w: thickness along it
        n = 8; P = [[Vector(c) + Vector((0, cos(a), sin(a))) * k for a in [2 * pi * j / n for j in range(n)]] for c, k in zip(q, w)]; g.grid(P, [[cell(j / n, i / (len(q) - 1)) for j in range(n + 1)] for i in range(len(q))], close=True); return P[0]
    e = stick(path((36, 2., 1.2), (26, 2.2, 1.7), (15.4, 2., 1.9), (12, 1.4, 2.), n=4), [.5, .56, .55, .6, .54, .55, .52, .56, .53, .5, .5, .5, .5], at(CELL(6))); g.grid([[Vector((36.05, 2, 1.2))] * 8, e], [[dot('bone')(.5, .5)] * 9] * 2, close=True); stick([(-11, 1.5, 2.), (-15, 2.3, 1.9), (-18, 2.9, 1.8), (-20.5, 3.4, 1.7)], [.4, .36, .24, .03], dot('bone'))
    g.k = [0.] * len(g.v); g.done(s.surface('FishRoast', k=.42, bump=.045), 'FishRoast')

# ---- the fish trap: a long basket of willow withies, as they were made ten thousand years ago
@piece('FishTrap')
def f(): # mouth to +X, held in shallow water by two stakes; the origin on the bottom
    bark = [ph('bark_willow_02', g) if (SRC / 'bark_willow_02').exists() else ph('bark_brown_02', g) for g in ((.95, .72, .5), (.72, .56, .40))]; cut = flat('CutWood', (.46, .33, .19)); mid = 26.; n = 28
    wide = PchipInterpolator([-84, -74, -66, -40, 0, 50, 72, 78], [6.5, 3.4, 4.4, 11.5, 19, 24.4, 24.6, 24]); neck = PchipInterpolator([22, 34, 52, 70, 78], [5.6, 7., 12.5, 20.5, 23.6])
    P = lambda x, a, r: (x, r * 1.08 * cos(a), mid + r * sin(a) + (r - 24) * .16)
    def ribs(prof, xs, m, thick, sharp=False):
        for i in range(m):
            a = 2 * pi * i / m; e = rnd(-3, 3); pipe([P(x + (e * k / (len(xs) - 1) if k > len(xs) - 3 else 0), a + rnd(-.012, .012), float(prof(x))) for k, x in enumerate(xs)], lambda t, w=rnd(.42, .62) * thick: w * (1 - (.75 if sharp else .3) * t ** 3), random.choice(bark), 5, (.3, 16), cut if not sharp else None)
    def weave(prof, x, m, k=.34): # two withies twined round the ribs, one passes in front where the other goes behind
        for s in (1, -1):
            j0 = random.randrange(m); q = []
            for i in range(2 * m + 5): j = i / 2 + j0; a = 2 * pi * j / m; q.append(P(x + s * .30 * sin(pi * j) + .012 * i, a, float(prof(x)) + s * .78 * cos(pi * j)))
            pipe(q, k * rnd(.85, 1.15), random.choice(bark), 4, (.3, 14), cut)
    ribs(wide, [78, 66, 50, 34, 18, 0, -18, -34, -48, -60, -70, -78, -84], n, 1.); ribs(neck, [78, 70, 60, 50, 42, 34, 22], 20, .85, True)
    for x in (72, 60, 47, 34, 21, 8, -5, -18, -31, -44, -56): [weave(wide, x + d * .72, n) for d in ((-1, 0, 1) if x in (72, 8, -44) else (-.5, .5))]
    for x in (66, 52, 38): [weave(neck, x + d * .7, 20, .3) for d in (-.5, .5)]
    for s in (0, 1, 2): pipe([P(78 + 1.15 * cos(a * 9 + s * 2.09), a, 23.9 + 1.15 * sin(a * 9 + s * 2.09)) for a in [2 * pi * i / 96 for i in range(99)]], .78, bark[s % 2], 6, (.4, 16), cut)   # the rim, three withies laid together
    for x in (-73, -74.4, -75.6): pipe([P(x, a, 4.1) for a in [2 * pi * i / 14 for i in range(15)]], .5, bark[1], 5, (.3, 10))
    pole = ph('bark_brown_02', (.85, .72, .55))
    for y, x, l in ((31, 56, .07), (-31, 46, -.05)):
        q = path((x - 2, y * 1.02, -30), (x, y, 10), (x + 1, y * (1 + l * .3), 45), (x + 3, y * (1 + l), 74), n=4); pipe(q, lambda t: 2.3 * min(1, .15 + t * 5) * (1 - .22 * t), pole, 9, (.5, 24), cut, lumps=.14); w = 1 if y > 0 else -1
        for z in (24, 25.3, 26.6): pipe([(x + .4 + 3.0 * sin(a), y - w * 1.2 + 4.0 * cos(a), z + .5 * sin(a)) for a in [2 * pi * i / 14 for i in range(15)]], .5, bark[0], 5, (.3, 10))

# ---- the frog
@piece('Frog')
def f(): # a common frog at rest, eight centimetres long
    from skimage.measure import marching_cubes
    h = .07; lo = N.array([-4.2, -4.4, -.25]); X, Y, Z = N.meshgrid(*[N.arange(a, b, h) for a, b in zip(lo, (4.4, 4.4, 4.4))], indexing='ij'); Q = N.stack([X, N.abs(Y), Z], -1)
    def egg(c, r, tilt=0.): q = Q - c; x, z = q[..., 0] * cos(tilt) + q[..., 2] * sin(tilt), -q[..., 0] * sin(tilt) + q[..., 2] * cos(tilt); q = N.stack([x, q[..., 1], z], -1) / r; return (N.linalg.norm(q, axis=-1) - 1) * min(r)
    def limb(a, b, r, R): a, b = N.array(a, float), N.array(b, float); t = N.clip(((Q - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); return N.linalg.norm(Q - a - t[..., None] * (b - a), axis=-1) - (r + (R - r) * t)
    def join(a, b, k): e = N.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * e - k * e * (1 - e)
    D = egg((-.5, 0, 1.75), (2.75, 1.6, 1.2), .30); D = join(D, egg((-.7, 0, 2.55), (1.5, .8, .75), .1), .8); D = join(D, egg((1.9, 0, 2.55), (1.95, 1.42, .82), .10), .7); D = join(D, egg((1.75, .95, 3.2), (.62, .5, .5)), .25)
    leg = join(limb((-2.3, .8, 1.35), (.35, 2.35, 1.35), .78, .6), limb((.35, 2.4, 1.15), (-2.35, 1.95, .55), .5, .32), .18); D = join(D, leg, .28); D = join(D, limb((-2.35, 1.95, .4), (-.5, 2.75, .2), .3, .2), .2)
    for e, w in (((.55, 2.6, .02), .11), ((.95, 3.05, .02), .1), ((1.0, 3.5, .02), .1), ((.4, 3.85, .02), .09), ((-.3, 3.7, .02), .09)): D = join(D, limb((-.55, 2.8, .14), e, .17, w), .16)
    D = join(D, limb((1.2, 1.1, 1.7), (.95, 2.05, .95), .52, .36), .4); D = join(D, limb((.95, 2.05, .95), (2.05, 1.95, .25), .34, .22), .15)
    for e in ((2.95, 1.55, .03), (3.0, 2.05, .03), (2.75, 2.5, .03), (2.2, 2.75, .03)): D = join(D, limb((2.1, 1.97, .18), e, .16, .09), .12)
    a = N.abs(Y); D += .10 * N.exp(-((Z - 2.42 + .10 * (X - 1.9)) / .05) ** 2) * (X > 1.5) * (a > .1) * (Z > 1.9)   # the mouth's long line
    D -= .09 * N.exp(-((a - .95 - .10 * N.sin(X)) / .16) ** 2) * (Z > 2.2) * N.clip((1.2 - X) / .4, 0, 1) * N.clip((X + 2.9) / .6, 0, 1); D += .06 * N.exp(-(N.hypot(X - 3.55, a - .38) / .09) ** 2)
    V, F, _, _ = marching_cubes(D, 0., spacing=(h,) * 3); V = V + lo; e = V[F]
    if N.einsum('ij,ij->i', N.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), e.mean(1) - V.mean(0)).sum() < 0: F = F[:, ::-1]
    m = bpy.data.materials.new('raw'); m.use_nodes = True; o = mesh('frog', V.tolist(), F.tolist(), m); thin(o, 6500 / len(F)); me = o.data; v = N.array([q.co for q in me.vertices]) * 100; nz = N.array([q.normal[2] for q in me.vertices]); x, y, z = v[:, 0], N.abs(v[:, 1]), v[:, 2]
    c = N.tile([.085, .056, .022], (len(v), 1)); put_ = lambda k, to: c.__setitem__(slice(None), c * (1 - k[:, None]) + N.array(to) * k[:, None]); g = lambda q: N.clip(q, 0, 1)
    put_(g((-nz - .1) * 2.2) * .9, (.36, .31, .18)); put_(g((2.35 - z) * 3) * (x > 1.8) * (y < 1.5) * (z > 1.) * .8, (.30, .25, .14)); rng = N.random.default_rng(4)
    for _ in range(26): p = N.array([rng.uniform(-2.8, 1.4), rng.uniform(0, 1.6), rng.uniform(2., 3.4)]); put_(g((rng.uniform(.18, .36) - N.linalg.norm(N.stack([x, y, z], 1) - p, axis=1)) * 9) * .8, (.030, .020, .010))
    for a_, b_ in ((-1.6, 1.25), (-.85, 1.75), (-.1, 2.2)): put_(g((.17 - N.abs((x - a_) - .35 * (y - b_))) * 9) * (nz > .1) * (y > 1.05) * (x < .7) * .8, (.032, .020, .010))   # bands across the thigh
    put_(g((.36 - N.abs(z - 2.86 + .18 * (1.6 - x))) * 7) * g((x + .1) * 4) * g((1.6 - x) * 4) * (y > .85) * .92, (.022, .013, .007)); put_(g((.09 - N.abs(z - 2.62)) * 14) * (x > 1.9) * (y > .5) * .6, (.03, .02, .01)); at_ = me.color_attributes.new('raw', 'FLOAT_COLOR', 'POINT'); at_.data.foreach_set('color', N.c_[c, N.ones(len(c))].ravel())
    t = m.node_tree; q = t.nodes.new('ShaderNodeAttribute'); q.attribute_name = 'raw'; t.links.new(q.outputs['Color'], t.nodes['Principled BSDF'].inputs['Base Color']); parts.append(o)
    skin = paint([o], lambda old, fog, mix: (mix(fog(520, 5, lo=.60, hi=.72), mix(fog(160, 6), mix(.55, old, (.55, .55, .55), 'MULTIPLY'), old), (.15, .10, .045)), .42), 'Frog', 1024, own=False, normal=picture(SRC / 'clay_plaster/clay_plaster_nor_gl.jpg', data=True)); skin.data.color_attributes.remove(skin.data.color_attributes['raw'])
    gold, black = flat('FrogEye', (.23, .125, .022), .06), flat('FrogPupil', (.004, .004, .004), .04)
    for s in (1, -1): c_ = Vector((1.85, s * 1.17, 3.24)); lump(lambda d: c_ + d * .37, gold, (14, 10)); lump(lambda d: c_ + Vector((.05, s * .125, .02)) + Vector((d.x * .23, d.y * .27, d.z * .15)), black, (12, 8))

# ---- the lizard
def scales(): # the relief of a lizard's skin: small scales that meet in a net, each a little domed; it repeats
    p = SRC / 'made/lizard_scales_nor.png'
    if p.exists(): return p
    n, k = 1024, 150; r = N.random.default_rng(3); c = (N.stack(N.meshgrid(N.arange(k), N.arange(k)), -1) + .5 + r.uniform(-.24, .24, (k, k, 2))); c[1::2, :, 0] += .5; c = (c.reshape(-1, 2) % k) / k * n
    from scipy.spatial import cKDTree
    q = N.stack(N.meshgrid(N.arange(n), N.arange(n)), -1).reshape(-1, 2) + .5; d, _ = cKDTree(c, boxsize=n).query(q, 2); H = (N.clip((d[:, 1] - d[:, 0]) / 3.2, 0, 1) ** .8).reshape(n, n).astype('f4'); w = N.pad(H, 4, mode='wrap'); gx, gy = (cv2.Sobel(w, cv2.CV_32F, *q)[4:-4, 4:-4] for q in ((1, 0), (0, 1)))
    v = N.dstack([gy * .16, -gx * .16, N.ones_like(gx)])[..., [1, 0, 2]] * 1.; v /= N.linalg.norm(v, axis=2, keepdims=True); p.parent.mkdir(exist_ok=True); cv2.imwrite(str(p), ((v * .5 + .5) * 255).astype(N.uint8)[..., ::-1]); return p
def lizard(run): # a rock agama of the dry hills, 32 cm with its tail. At rest it props its chest up in the sun; at a run it is bent like an S
    from skimage.measure import marching_cubes
    h = .085; lo = N.array([-23.6, -6.4, -.3]); X, Y, Z = N.meshgrid(*[N.arange(a, b, h) for a, b in zip(lo, (10.6, 6.4, 5.4))], indexing='ij'); Q = N.stack([X, Y, Z], -1); soft = lambda q: N.clip(q, 0, 1) ** 2 * (3 - 2 * N.clip(q, 0, 1))
    bend = (lambda x: 1.0 * N.sin((x + 1.) * .40) * (1 + 1.1 * soft((-x - 4) / 12)) * (1 - .55 * soft((x - 3) / 5))) if run else (lambda x: 2.4 * soft((-x - 5) / 15) ** 1.3 + .5 * soft((x - 4) / 5))
    lift = (lambda x: 1.75 + .35 * soft((x - 3) / 5) - .55 * soft((-x - 8) / 14)) if run else (lambda x: 1.2 + 1.5 * soft((x + 3.5) / 8) + 1.05 * soft((x - 4) / 4) - .95 * soft((-x - 4) / 7))
    x_ = [-23.4, -14, -7, -5, -4, -1, 2, 4, 5.3, 6.3, 7.2, 8.4, 9.3, 9.9]; f = lambda *a: PchipInterpolator(x_, a, extrapolate=True)
    wide = f(.13, .42, .82, 1.1, 1.5, 2.15, 1.95, 1.5, 1.08, 1.38, 1.52, 1.05, .62, .16); tall = f(.13, .40, .74, .92, 1.05, 1.18, 1.12, 1.0, .80, .92, .98, .74, .46, .12); w, t = (N.maximum(g(N.clip(X, x_[0], x_[-1])), .08) for g in (wide, tall)); ys, zs = Y - bend(X), Z - lift(X)
    D = (N.sqrt((ys / w) ** 2 + (zs / t) ** 2) - 1) * N.minimum(w, t); D = N.maximum(D, N.maximum(X - 9.9, -23.4 - X)); a = N.abs(ys)
    def limb(p, q, r, R): p, q = N.array(p, float), N.array(q, float); k = N.clip(((Q - p) @ (q - p)) / ((q - p) @ (q - p)), 0, 1); return N.linalg.norm(Q - p - k[..., None] * (q - p), axis=-1) - (r + (R - r) * k)
    def join(p, q, k): e = N.clip(.5 + .5 * (q - p) / k, 0, 1); return q + (p - q) * e - k * e * (1 - e)
    def leg(at, side, knee, foot, toes, r): # knee and foot from the place on the body, sideways positive to the outside
        nonlocal D
        o = N.array([at, bend(at) + side * wide(at) * .62, lift(at) - .15]); k, e = (N.array([at + q[0], bend(at) + side * q[1], q[2]]) for q in (knee, foot)); D = join(D, limb(o, k, r, r * .72), .35); D = join(D, limb(k, e, r * .70, r * .44), .12)
        for q in toes: g = e + N.array([q[0], side * q[1], 0]); g[2] = .02 if e[2] < .4 else e[2] - .2; m = (e + g) / 2 + N.array([0, 0, .16]); D = join(D, limb(e, m, .16, .12), .1); D = join(D, limb(m, g, .12, .05), .05)
    fore, hind = ((1.5, .35), (1.3, .9), (.9, 1.25), (.35, 1.3), (-.3, 1.0)), ((.7, .5), (1.3, .8), (1.7, 1.2), (1.6, 1.7), (.2, 1.3))
    for s in (1, -1):
        if run: go = s; leg(3.7, s, (.4 + .9 * go, 2.7, 1.9), (1.2 + 2.2 * go, 3.5 - .3 * go, .3 if go > 0 else .9), fore, .58); leg(-3.9, s, (1.3 - 1.3 * go, 3.0, 2.0), (-.2 - 3.0 * go, 3.9 + .2 * go, .3 if go < 0 else .8), hind, .80)
        else: leg(3.7, s, (-1.0, 2.7, 1.9), (.4 + .5 * s, 3.3, .22), fore, .60); leg(-3.9, s, (1.9 - .3 * s, 3.1, 1.7), (-.5 - .5 * s, 3.5, .22), hind, .82)
    D -= .055 * N.cos(2 * pi * X / .62) * soft((-X - 5.2) / 1.5) * soft((X + 23) / 6)   # the tail is ringed
    D += .09 * N.exp(-((zs + .18 - .05 * (X - 8)) / .055) ** 2) * (X > 6.6) * (a > .1); D -= .16 * N.exp(-((X - 7.75) / .42) ** 2 - ((a - .72) / .24) ** 2) * (zs > .3)   # mouth, brow
    V, F, _, _ = marching_cubes(D, 0., spacing=(h,) * 3); V = V + lo; e = V[F]
    if N.einsum('ij,ij->i', N.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), e.mean(1) - V.mean(0)).sum() < 0: F = F[:, ::-1]
    m = bpy.data.materials.new('raw'); m.use_nodes = True; o = mesh('lizard', V.tolist(), F.tolist(), m); thin(o, 9000 / len(F)); me = o.data; v = N.array([q.co for q in me.vertices]) * 100; nz = N.array([q.normal[2] for q in me.vertices]); x = v[:, 0]; y = v[:, 1] - bend(x); z = v[:, 2] - lift(x); g = lambda q: N.clip(q, 0, 1)
    c = N.tile([.165, .110, .058], (len(v), 1)); put_ = lambda k, to: c.__setitem__(slice(None), c * (1 - k[:, None]) + N.array(to) * k[:, None]); trunk = g((wide(N.clip(x, -23, 9.8)) * 1.12 - N.abs(y)) * 5) * (z > -1.4); rng = N.random.default_rng(6)
    put_(trunk * (x < -5) * g((N.sin(2 * pi * x / 2.05) - .15) * 3) * .9, (.040, .027, .017)); put_((1 - trunk) * g((N.sin((x + N.abs(y)) * 3.6) - .3) * 3) * .7, (.048, .033, .020))   # bands on the tail and the legs
    for i, x0 in enumerate(N.arange(-3.6, 5.2, 1.25)): # dark saddles over the back with pale dots in them
        put_(trunk * g((.42 - N.abs(x - x0 - .25 * N.abs(y))) * 5) * (z > .1) * .92, (.034, .022, .014))
        for y0 in (-1.1, -.4, .4, 1.1): put_(g((.20 - N.hypot(x - x0 - .3 * abs(y0) + rng.normal(0, .06), y - y0 + rng.normal(0, .06))) * 9) * (z > .1) * .9, (.46, .37, .23))
    put_(g((x - 5.6) * 1.5) * trunk * .5, (.185, .150, .105)); put_(g((-nz - .15) * 2.4) * .85, (.36, .30, .21)); put_(g((.09 - N.abs(z + .18 - .05 * (x - 8))) * 14) * (x > 6.7) * .6, (.045, .032, .022))
    q = me.color_attributes.new('raw', 'FLOAT_COLOR', 'POINT'); q.data.foreach_set('color', N.c_[c, N.ones(len(c))].ravel()); t_ = m.node_tree; n = t_.nodes.new('ShaderNodeAttribute'); n.attribute_name = 'raw'; t_.links.new(n.outputs['Color'], t_.nodes['Principled BSDF'].inputs['Base Color']); parts.append(o)
    skin = paint([o], lambda old, fog, mix: (mix(fog(420, 5, lo=.62, hi=.74), mix(fog(90, 6), mix(.35, old, (.6, .6, .6), 'MULTIPLY'), old), (.20, .15, .09)), .68), 'Lizard', 1024, own=False, normal=picture(scales(), data=True)); skin.data.color_attributes.remove(skin.data.color_attributes['raw'])
    eye = flat('LizardEye', (.020, .012, .006), .05); [lump(lambda d, s=s: Vector((7.75, float(bend(7.75)) + s * 1.10, float(lift(7.75)) + .36)) + d * .27, eye, (12, 8)) for s in (1, -1)]
    for o in parts: me = o.data; x = N.array([q.co[0] for q in me.vertices]) * 100; k = g((-x - 4) / 19) ** 1.4; me.color_attributes.new('Flap', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', N.c_[k, k * 0, k * 0, k * 0 + 1].ravel())
@piece('Lizard')
def f(): lizard(False)
@piece('LizardRun')
def f(): lizard(True)
if __name__ == '__main__': run(('Grouse', 'Gull', 'Duck', 'Frog', 'Lizard'))
