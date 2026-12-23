"""Four small structures of the 0.9.1 story: the hide where the deer are counted, the aerial somebody has just put up, the net on the company's pipes, the table of the wages.
  python Art/blender/posts.py [-- names]      after Tools/fetch_polyhaven.py and Tools/fetch_ambientcg.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
Measures and origins of Lookout and Aerial: model-olculeri.md. RigNet and WageTable stand on the ground, their origin in the middle of their foot. Our own shapes under CC0
photographs. X forward, Y left, Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from filterhouse import *
pieces.clear()
WOOD['Mossy'] = ('weathered_brown_planks', True, P1, 200, (.74, .80, .62), .55)
post_ = lambda a, b, w=9: board(a, b, w, w, (1, 0, 0), 'Mossy', 1.1, 0)
moss = lambda: once('moss', lambda: acg('Moss002', (.62, .66, .46), .15))

def cushion(at, u, v, L, W, seed, high=5., n=26): # moss that has crept over a surface: thick in the middle, ragged at its edge. at: its middle; u, v: the ways along the surface
    u, v, at = Vector(u).normalized(), Vector(v).normalized(), Vector(at); w = u.cross(v); V, val, F = [], [], []
    for i in range(n + 1):
        for j in range(n + 1):
            a, b = i / n * 2 - 1, j / n * 2 - 1; r = math.hypot(a, b) + .42 * noise.noise(Vector((a * 1.7, b * 1.7, seed))) + .16 * noise.noise(Vector((a * 6, b * 6, seed + 9))); e = max(0., 1 - r); p = at + u * a * L / 2 + v * b * W / 2
            V.append(p + w * (high * min(1, e * 3) ** .6 * (.65 + .5 * noise.noise(p * .11) + .25 * noise.noise(p * .37)) - .35)); val.append(e)
    F = [(i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1) for i in range(n) for j in range(n)]; F = [f for f in F if sum(val[k] > 0 for k in f) >= 2]
    used = sorted({k for f in F for k in f}); at_ = {k: i for i, k in enumerate(used)}; P = [V[k] for k in used]; o = shape('moss', P, [tuple(at_[k] for k in f) for f in F], moss(), [[(V[k].dot(u) / 70, V[k].dot(v) / 70) for k in f] for f in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))

@piece('Lookout')
def f(): # boards between posts, a slit as high as the eyes, open behind; nobody has cut the moss for years
    for s in (-1, 1):
        post_((0, s * 98, -40), (0, s * 98, 214)); post_((-116, s * 98, -40), (-116, s * 98, 228))
        for i in range(8): # the sides: seven boards and one that hangs by its nail
            z = 11 + i * 22.6; x1 = -120 - rnd(0, 7); hang = i == 5 and s > 0
            board((6 + rnd(0, 4), s * 103.8, z), (x1, s * 103.8, z + rnd(-1.4, 1.4) - (26 if hang else 0)), 20.5 + rnd(-1.5, 1.2), 2.6, (0, s, 0), 'Mossy', warp=.35); [nail((x, s * 105.2, z + e), (0, s, 0), .6) for x in (0, -114) for e in (-5, 5) if not (hang and x < 0)]
    for i in range(5): z = 11.4 + i * 23.4; board((5.8 + .9 * (i % 2), -103, z + rnd(-.8, .8)), (5.8 + .9 * (i % 2), 103, z + rnd(-.8, .8)), 22.6, 2.6, (1, 0, 0), 'Mossy', warp=.3); [nail((7.6 + .9 * (i % 2), s * 98 + e, z + d), (1, 0, 0), .6) for s in (-1, 1) for e in (-2, 2) for d in (-6, 6)]
    for i in range(2): z = 182.6 + i * 21.6; board((5.8 + .9 * i, -103, z), (5.8 + .9 * i, 103, z + rnd(-.6, .6)), 21, 2.6, (1, 0, 0), 'Mossy', warp=.3); [nail((7.6 + .9 * i, s * 98 + e, z), (1, 0, 0), .6) for s in (-1, 1) for e in (-2, 2)]
    # lips of the slit, rubbed smooth by sleeves; the shelf with its two brackets
    board((3, -93, 117.4), (3, 93, 117.4), 11, 2.6, (0, 0, 1), 'Beam', .9, 0); board((-14.5, -93, 106.5), (-14.5, 93, 106.5), 26, 3, (0, 0, 1), 'Beam', .7, .1)
    for y in (-60, 60): board((-2, y, 86), (-24, y, 104), 5, 5, (0, 1, 0), 'Mossy', .5, 0); board((1.6, y, 60), (1.6, y, 105), 7, 4.2, (0, 1, 0), 'Mossy', .5, 0)
    # tallies cut in fives into the board beside the slit, and a bench that folds nothing: a log to sit on, against the side
    for g in range(9):
        for k in range(4): box((4.3, -86 + g * 9.4 + k * 1.5, 187 + (g % 2)), (.35, .32, 6.5), black_(), (rnd(-.08, .08), 0, 0))
        box((4.3, -83.8 + g * 9.4, 187 + (g % 2)), (.36, .32, 9), black_(), (.95, 0, 0))
    # the roof: low in front, two layers of boards, moss and needles on it
    a, b = Vector((34, 0, 214)), Vector((-138, 0, 236)); way = (b - a).normalized(); up_ = Vector((-way.z, 0, way.x)); up_ = up_ if up_.z > 0 else -up_; L = (b - a).length
    for s in (-1, 1): board(a + Vector((0, s * 98, 4)), b + Vector((0, s * 98, 4)), 7, 9, up_, 'Mossy', .8, 0)
    board((0, -98, 211), (0, 98, 211), 7, 8, (0, 0, 1), 'Mossy', .6, 0); board((-116, -98, 226), (-116, 98, 226), 7, 8, (0, 0, 1), 'Mossy', .6, 0)
    for i in range(10): y = -113 + i * 25; e = rnd(-5, 4); board(a + way * e + up_ * 9.6 + Vector((0, y, 0)), a + way * (L + rnd(-6, 5)) + up_ * 9.6 + Vector((0, y, 0)), 23.6, 2.4, up_, 'Mossy', warp=.3)
    for i in range(9): y = -100 + i * 25; board(a + way * rnd(-4, 5) + up_ * 12.1 + Vector((0, y, 0)), a + way * (L + rnd(-8, 4)) + up_ * 12.1 + Vector((0, y, 0)), 17, 2.2, up_, 'Mossy', warp=.3)
    for i, (t, y, l, w) in enumerate(((.20, -62, 84, 96), (.55, 30, 128, 126), (.24, 82, 66, 74), (.84, -70, 62, 90), (.62, -98, 74, 46), (.92, 74, 40, 62))): cushion(a + way * (L * t) + up_ * 13.2 + Vector((0, y, 0)), -way, (0, 1, 0), l, w, i * 3.7, 6.)
    for s, x, z, l, h in ((1, -30, 8, 80, 34), (-1, -88, 6, 66, 40)): cushion((x, s * 105.6, z), (-s, 0, 0), (0, 0, 1), l, h, x, 2.4, 18)
    cushion((8.6, -58, 6), (0, 1, 0), (0, 0, 1), 86, 34, 4.4, 2.4, 18)

@piece('Aerial')
def f(): # clean zinc and a new cable: somebody was here last week
    z_ = once('newzinc', lambda: flat('ZincNew', (.44, .46, .47), .36, .85)); alu_ = once('alu', lambda: flat('AluNew', (.62, .63, .64), .30, 1.)); new = once('casing', lambda: flat('Casing', (.36, .38, .38), .42)); wire = once('cablenew', lambda: flat('CableNew', (.012, .012, .013), .35))
    slab((-24, 24), (-24, 24), (-45, 3), once('newcrete', lambda: ph('concrete_floor_02', (1.25, 1.24, 1.2), .5)), 120.); box((0, 0, 4), (24, 24, 1.6), z_); [(rod((x, y, 3), (x, y, 10), .8, z_, 8), turned((x, y, 4.8), [(1.7, 0), (1.7, 1.4)], z_, n=6)) for x in (-9, 9) for y in (-9, 9)]
    turned((0, 0, 4), [(3, 0), (3, 552), (2.6, 552), (2.6, 556)], z_, n=20); [box((cos(a) * 6, sin(a) * 6, 11), (7, .7, 13), z_, (0, 0, a)) for a in [pi / 4 + i * pi / 2 for i in range(4)]]; turned((0, 0, 280), [(3.7, 0), (3.7, 16)], z_, n=20); [bolt((3.6, 0, h), (1, 0, 0), 1.) for h in (284, 292)]
    # the yagi, its boom across the top, thirty degrees off the front
    c, s_ = cos(pi / 6), sin(pi / 6); w, q = Vector((c, s_, 0)), Vector((-s_, c, 0)); o = Vector((0, 0, 549)); box(o + w * 14 + q * 4.6, (190, 2.2, 2.2), alu_, (0, 0, pi / 6)); box(o + q * 2.6, (10, 6, 9), z_, (0, 0, pi / 6)); [pipe([o + Vector((0, 0, h)) + (-w * cos(t) + 0 * q) * 3.4 * 1 + q * (-3.4 * sin(t) + 0) for t in [pi * i / 8 for i in range(9)]], .4, z_, 6, (.1, 30)) for h in (-3, 3)]
    for i, (d, l) in enumerate(((-78, 104), (-56, 98), (-34, 91), (-12, 90), (14, 88), (42, 87), (72, 86), (104, 84))): p = o + w * d + q * 4.6 + Vector((0, 0, 1.7)); rod(p - q * l / 2, p + q * l / 2, .55, alu_, 8); box(p, (2.8, 4.4, 1.4), black_(), (0, 0, pi / 6))
    p = o + w * -56 + q * 4.6; box(p + Vector((0, 0, -2.6)), (6, 9, 4), black_(), (0, 0, pi / 6))
    cab = path(p + Vector((0, 0, -4)), p + w * 10 + Vector((0, 0, -12)), p + w * 34 + Vector((0, 0, -9)), Vector((-3.9, 1.4, 522)), Vector((-3.9, 1.2, 500)), Vector((-3.9, 0, 300)), Vector((-4.0, .6, 160)), Vector((-4.4, 0, 122)), Vector((-7, 0, 116)), Vector((-7, 0, 112)), n=6); pipe(cab, .55, wire, 8, (.1, 30))
    [turned((0, 0, h), [(3.1, 0), (3.7, .1), (3.7, .8), (3.1, .9)], black_(), n=16) for h in (140, 200, 260, 330, 400, 460, 506)]; [box((-4.9, .3, h + .5), (.8, 1.7, 1.3), black_()) for h in (140, 200, 260, 330, 400, 460, 506)]
    # the box at breast height, its front at X 10; the card goes there, at 98
    b = box((0, 0, 95), (19, 28, 36), new); soften(b, .9); b = box((9.4, 0, 95), (1.2, 26.4, 34.4), new); soften(b, .4); rod((9.4, 13.6, 84), (9.4, 13.6, 88), .7, z_, 8); rod((9.4, 13.6, 102), (9.4, 13.6, 106), .7, z_, 8); turned((9.6, -10.6, 95), [(1.3, 0), (1.3, .5), (1, .6)], z_, (1, 0, 0), 14); box((10.3, -10.6, 95), (.1, .3, 1.5), black_()); box((0, 0, 114), (24, 32, 1.4), new)
    [turned((0, 0, h), [(3.1, 0), (4.4, 0), (4.4, 3), (3.1, 3)], z_, n=16) for h in (73.6, 115)]; turned((-7, 0, 110), [(1.6, 3), (1.6, 7), (1, 8)], black_(), n=10)
    turned((10.1, 8.6, 83), [(.7, 0), (.7, .4), (.3, .6)], once('lampgreen', lambda: flat('LampGreen', (.03, .7, .12), .3, 0., 4.)), (1, 0, 0), 12); pipe(path((4, 6, 77), (5, 7, 60), (2, 8, 30), (6, 13, 6), (12, 20, 3.6), (22, 26, 1), (30, 34, -8), n=5), .8, wire, 8, (.1, 30))

def cord(name='NetCord', c=(.10, .105, .085)): return once(name, lambda: flat(name, c, .95))
def string(a, b, r, mat, lump_=None): # a cord of three sides; many of them make a net
    a, b = Vector(a), Vector(b); w = (b - a).normalized(); u = w.orthogonal().normalized(); v = w.cross(u); return [a + (u * cos(t) + v * sin(t)) * r for t in (0, 2.09, 4.19)] + [b + (u * cos(t) + v * sin(t)) * r for t in (0, 2.09, 4.19)]
def net(at, nu, nv, r, mat, gone=.02, close=False): # knots at(i, j); cords run slantwise from knot to knot
    V, F = [], []
    for i in range(nu):
        for j in range(nv + (0 if close else 1)):
            for d in (-1, 1):
                k = j + d
                if (i + j) % 2 or not close and not 0 <= k <= nv or random.random() < gone: continue
                q = string(at(i, j), at(i + 1, k), r, mat); n = len(V); V += q; F += [(n, n + 1, n + 4, n + 3), (n + 1, n + 2, n + 5, n + 4), (n + 2, n, n + 3, n + 5)]
    o = solid(V, F, mat); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); return o
def foam(): # an old bath sponge, black with oil: pores, and brown where it has begun to dry
    def make():
        n = 512; g = np.random.default_rng(5); y, x = np.mgrid[0:n, 0:n]; h = np.ones((n, n), 'f')
        for r_, m_ in ((15, 90), (8, 420), (4, 1500)):
            for cx, cy in g.random((m_, 2)) * n:
                k = r_ * (.6 + .8 * g.random()); a, b = int(cx - k - 1), int(cy - k - 1); w = int(2 * k + 3); ix, iy = np.arange(a, a + w) % n, np.arange(b, b + w) % n; d = np.hypot(np.arange(a, a + w)[None] - cx, (np.arange(b, b + w)[:, None] - cy) * 1.2) / k
                h[np.ix_(iy, ix)] = np.minimum(h[np.ix_(iy, ix)], np.clip(d * d, .0, 1) if r_ > 4 else np.clip(d * d * .6 + .4, 0, 1))
        dry = ramp(cloud(n, 1.4, seed=8), .55, .9)[..., None]; c = (np.array([.030, .026, .022], 'f') * (1 - dry) + np.array([.045, .034, .023], 'f') * dry) ** .4545 * (.35 + .65 * h[..., None])
        nm = np.stack([(np.roll(h, 1, 1) - np.roll(h, -1, 1)) * 1.6, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 1.6, np.ones_like(h)], -1); nm /= np.linalg.norm(nm, axis=-1, keepdims=True); ro = np.repeat(.38 + .45 * dry + .2 * (1 - h[..., None]), 3, -1)
        return surface('OilSponge', picture(save(c, 'sponge_c.jpg')), picture(save(nm * .5 + .5, 'sponge_n.jpg'), data=True), picture(save(ro, 'sponge_r.jpg'), data=True))
    return once('oily', make)
def sponge(at, s, seed): # a brick of foam, pressed and bent
    from mathutils import Euler
    R = Euler((seed * 1.3, seed * 2.1, seed * .7)).to_matrix(); d = Vector((1.25, .85, .62)) * s
    def at_(q): b = Vector([math.copysign(abs(c) ** .42, c) for c in q]); b *= .86 / max(.6, b.length / 1.25); b = Vector((b.x * d.x, b.y * d.y, b.z * d.z)); return Vector(at) + R @ (b * (1 + .16 * noise.noise(q * 1.4 + Vector((seed, 0, 0)))))
    lump(at_, foam(), (12, 8), tile=3.)
def oil_(at, L, W, seed): # what has run out of it
    m = once('oilpool', lambda: flat('OilPool', (.006, .005, .005), .06)); n = 40; V = [Vector(at)] + [Vector(at) + Vector((cos(t) * L / 2, sin(t) * W / 2, 0)) * (1 + .28 * noise.noise(Vector((cos(t) * 1.5, sin(t) * 1.5, seed))) + .1 * noise.noise(Vector((cos(t) * 5, sin(t) * 5, seed)))) for t in [i * 2 * pi / n for i in range(n)]]
    solid(V, [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)], m)

@piece('RigNet')
def f(): # three pipes on trestles; where one of them leaks a fishing net is tied round it, stuffed with sponges; the rest of the net has dried over the pipes
    Y, Zp, rr = (-46, 0, 46), 66., (9., 13., 9.); pip = (lambda: rusty('PipeOld', (112, 104, 84), .62, 1024, .55))
    for y, r_ in zip(Y, rr):
        turned((-232, y, Zp + r_ - 9), [(r_, i * 464 / 10) for i in range(11)], pip(), (1, 0, 0), 24); [flange((x, y, Zp + r_ - 9), (1, 0, 0), r_ + 5.5, 1.6, 8, dark()) for x in ((-150, 118) if y else (-190, 96))]
        for x in (-232, 232): turned((x, y, Zp + r_ - 9), [(r_ - 1, 0), (r_ - 1, .15)], black_(), (1 if x > 0 else -1, 0, 0), 20)
    for x in (-176, 20, 176):
        for s in (-1, 1): box((x, s * 62, 26), (8, 1, 60), dark(), (s * -.12, 0, 0)); box((x + 3.5 * 1, s * 62, 26), (1, 7, 60), dark(), (s * -.12, 0, 0)); box((x, s * 66, -3), (18, 18, 2), dark())
        box((x, 0, Zp - 12), (9, 134, 6), dark()); rod((x + 2, -60, 6), (x + 2, 60, 46), 1.1, dark(), 6)
    # the net over them: it follows the pipes, sags between, falls to the ground on both sides
    prof = [(-128, 1.5), (-112, 1.2), (-92, 2.5), (-72, 12), (-61, 34), (-58, 58), (-54, 72), (-46, 76.2), (-37, 72), (-25, 58), (-15, 62), (-12, 77), (0, 84), (12, 77), (15, 60), (25, 54), (37, 72), (46, 76.2), (54, 72), (58, 56), (62, 30), (74, 9), (90, 2), (104, 1.4)]
    q = [Vector((0, y, z)) for y, z in prof]; d = [0.]; [d.append(d[-1] + (b - a).length) for a, b in zip(q, q[1:])]
    def across(t):
        t = min(max(t, 0), .9999) * d[-1]; i = max(k for k in range(len(q) - 1) if d[k] <= t); return q[i].lerp(q[i + 1], (t - d[i]) / (d[i + 1] - d[i]))
    def lie(i, j, nu=46, nv=74):
        u = i / nu; x = -206 + 196 * u + 16 * noise.noise(Vector((j * .09, 3, 0))); t = j / nv + .018 * noise.noise(Vector((u * 5, j * .16, 1))); p = across(t); near = min(abs(p.y - y) for y in Y); free = ramp(near, 9, 20); fold = noise.noise(Vector((u * 7 + j * .02, j * .05, 7)))
        return Vector((x + 5 * fold, p.y + 4 * fold * float(free), max(.9, p.z + float(free) * (7 * fold - 2) + .5)))
    net(lie, 46, 74, .34, cord(), .025)
    for e in (0, 46): pipe([lie(e, j) + Vector((0, 0, .5)) for j in range(0, 75)], .75, cord('NetRope', (.10, .085, .055)), 6, (.3, 12))
    for j in range(3, 74, 7): # floats along one edge, two of them gone
        if j in (24, 59): continue
        a, b = lie(46, j - 1), lie(46, j + 1); w = (b - a).normalized(); c = (a + b) / 2 + Vector((0, 0, 1.2)); turned(c - w * 4.5, [(1.2, 0), (3.2, 1), (3.7, 3), (3.7, 6), (3.2, 8), (1.2, 9)], once('float', lambda: rusty('NetFloat', (190, 88, 36), .10, 1024, .6)), w, 12)
    # the sack at the leak, by the flange at 118, tied at both ends
    x0, x1, yz = 58, 170, Vector((0, 0, Zp + 4)); fat = lambda t: 14.5 + 20 * sin(pi * min(1, max(0, t))) ** .55
    def sack(i, j, nu=26, nv=44):
        t = i / nu; a = j / nv * 2 * pi; r_ = fat(t) + 2.2 * noise.noise(Vector((t * 5, cos(a) * 1.5, sin(a) * 1.5))); low = max(0, -sin(a)); return Vector((x0 + (x1 - x0) * t, cos(a) * r_, Zp + 4 + sin(a) * r_ - low * 12 * sin(pi * t)))
    net(sack, 26, 44, .36, cord('NetOily', (.022, .020, .016)), .0, True)
    k = 0
    for x in range(int(x0) + 14, int(x1) - 8, 13):
        t = (x - x0) / (x1 - x0)
        for a in range(8):
            g = a * pi / 4 + k * .37; r_ = 13 + (fat(t) - 13) * .55; low = max(0, -sin(g)); sponge((x + rnd(-3, 3), cos(g) * r_, Zp + 4 + sin(g) * r_ - low * 9), (fat(t) - 12) * .52 + 2.4, k * 1.7); k += 1
    for x in (x0 + 2, x1 - 2): [pipe([Vector((x + e, cos(t) * 15.4, Zp + 4 + sin(t) * 15.4)) for t in [i * 2 * pi / 16 for i in range(17)]], .8, cord('NetRope', (.10, .085, .055)), 6, (.3, 12)) for e in (-1.4, 0, 1.4)]
    pipe(path((x0 + 2, -15, Zp + 4), (x0 + 1, -18, Zp - 8), (x0 - 2, -17, Zp - 24), (x0 - 1, -19, Zp - 34), n=5), .7, cord('NetRope', (.10, .085, .055)), 6, (.3, 12))
    oil_((112, 4, .7), 150, 96, 2.); oil_((160, 58, .8), 46, 34, 5.); [pipe([(x, y, Zp - 38 + e), (x, y, Zp - 50 + e)], lambda t: .9 - .6 * t, once('oilpool', lambda: None), 6, (.1, 30)) for x, y, e in ((104, 2, 0), (118, -4, 2), (131, 5, 4))]
    for i, (x, y) in enumerate(((92, -74), (108, -82), (139, 70), (70, 76), (178, -30))): sponge((x, y, 4), 6.5, i * 5.1)
    turned((92, 88, 0), [(15, 0), (17.5, 30), (18.2, 30.6), (17.6, 31), (16.9, 30), (14.6, 1.5)], rusty('BucketOld', (88, 96, 98), .5, 1024), n=24); turned((92, 88, 20), [(16, 0), (16, .1)], once('oilpool', lambda: None), n=24); [sponge((92 + e, 88 + g, 23), 6.5, e) for e, g in ((-6, 3), (5, -5), (4, 7))]; pipe([Vector((92 + cos(t) * 17.6, 88 + 5, 30 + sin(t) * 1.0 - 2 + 0 * t)) + Vector((0, 14 * sin(t), 0)) for t in [pi * i / 12 for i in range(13)]], .4, dark(), 6, (.1, 30))

def ledger(): # the list of the wages, begun with care and left at the twenty-eighth name; the names cannot be read, one can
    def make():
        n, h = 1024, 724; S = Image.new('RGB', (n * 2, h * 2), (207, 196, 162)); d = ImageDraw.Draw(S); r = random.Random(14); hand = lambda s: ImageFont.truetype(str(ROOT / 'Art/genesis/fonts/BadScript-Regular.ttf'), s); F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', s); ink, line, red = (38, 44, 82), (150, 128, 104), (150, 44, 34)
        first = 'Rəşid Kamran Elçin Vüqar Səməd Nazim Akif Zaur Məhəmməd İsa Fərid Cavad Rövşən Tahir Oqtay Emin Sabir Yusif Həsən Kamil Aqil Ramiz Natiq Fuad Vidadi Eldar Murad'.split()
        for p in (0, 1):
            x0 = 40 + p * n; W = n - 90; d.text((x0 + W / 2, 62), 'ƏMƏKHAQQI CƏDVƏLİ' if not p else 'MAY', (70, 52, 44), F(38), anchor='mm'); C = [0, .08, .52, .74, 1.]
            for i, t in enumerate(('№', 'Ad, soyad', 'Məbləğ', 'İmza')): d.text((x0 + W * (C[i] + C[i + 1]) / 2, 122), t, (70, 52, 44), F(24), anchor='mm')
            for c in C: d.line((x0 + W * c, 100, x0 + W * c, 1400), line, 3)
            for k in range(22):
                y = 146 + k * 60; d.line((x0, y, x0 + W, y), line, 3 if not k else 2); m = p * 20 + k + 1
                if k < 20: d.text((x0 + W * .04, y + 32), str(m), (90, 74, 62), F(22), anchor='mm')
                if k < 20 and m < 28:
                    t = 'Tofiq Əlizadə' if m == 14 else first[(m * 7) % 27] + ' ' + first[(m * 5 + 3) % 27][0] + '.'; d.text((x0 + W * .1 + r.uniform(-4, 6), y + 34 + r.uniform(-3, 3)), t, ink, hand(40), anchor='lm'); d.text((x0 + W * .63, y + 34), str(r.randrange(38, 74) * 10), ink, hand(38), anchor='mm')
                    if m != 14 and m < 22: q = [(x0 + W * .78 + i * 11, y + 32 + r.uniform(-15, 13)) for i in range(int(r.uniform(9, 17)))]; d.line(q, ink, 3, 'curve')
                    if m == 14: d.line((x0 + W * .55, y + 32, x0 + W * .96, y + 30), red, 5)
        a = np.asarray(S, 'f') / 255; f = big(cloud(512, 1.5, seed=12), (n * 2, h * 2)); g = np.abs(np.arange(n * 2) - n)[None, :, None] / n; a = a * (.78 + .24 * f[..., None]) * (.70 + .30 * ramp(g, 0, .06)); st = ramp(np.abs(np.hypot(np.arange(n * 2)[None] - 1610, np.arange(h * 2)[:, None] - 1130) - 118 + 8 * (f - .5)), 9, 3)[..., None]; a = a * (1 - .45 * st * np.array([.5, .8, 1.], 'f'))
        return surface('Ledger', picture(save(a, 'ledger_c.jpg')), k=.85)
    return once('ledger', make)
def leaf_(at, w, h, turn, mat, uv=((0, 0), (1, 0), (1, 1), (0, 1)), curl_=1.2, n=8): # a sheet that lies there, its edge lifted. It is read from +X
    V, F, U = [], [], []; R = Matrix.Rotation(turn, 3, 'Z')
    for i in range(n + 1):
        for j in range(n + 1): a, b = i / n, j / n; z = curl_ * (a ** 6 + (1 - b) ** 7 * a) + .12 * noise.noise(Vector((a * 3, b * 3, at[0]))); V.append(Vector(at) + R @ Vector(((.5 - b) * h, (a - .5) * w, z))); U.append((uv[0][0] + (uv[1][0] - uv[0][0]) * a, uv[0][1] + (uv[3][1] - uv[0][1]) * b))
    for i in range(n):
        for j in range(n): F.append((i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1))
    o = shape('leaf', V, F, mat, [[U[k] for k in f_] for f_ in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); o2 = shape('back', [v - Vector((0, 0, .06)) for v in V], [f_[::-1] for f_ in F], once('paperback', lambda: flat('PaperOld', (.46, .40, .27), .9)), [[(0, 0)] * 4] * len(F))

@piece('WageTable')
def f(): # boards on two trestles, read from +X. The slip of the transfer goes on it at (14, -38, 76.6), where nothing lies
    for y in (-58, 58):
        for s in (-1, 1): board((s * 30, y, -4), (s * 12, y, 71), 7, 5, (0, 1, 0), 'Beam', .6, 0)
        board((-33, y, 71.4), (33, y, 71.4), 8, 5, (0, 0, 1), 'Beam', .6, 0); board((-23, y + 3.6, 28), (23, y + 3.6, 28), 7, 2.4, (0, 1, 0), 'Beam', .4, 0)
    board((0, -55, 28), (0, 55, 28), 7, 3, (0, 0, 1), 'Beam', .4, 0)
    for x, d in widths(-39, 39, 19): board((x, -86 + rnd(-4, 4), 75.2), (x, 86 + rnd(-4, 4), 75.2), d - .4, 2.8, (0, 0, 1), warp=.1)
    top = 76.7
    # the open book, a stone on its corner, the pen where it was put down
    c = Vector((8, 20, top)); box(c + Vector((0, 0, .5)), (33, 46, .8), once('cover', lambda: flat('BookCover', (.055, .075, .07), .7)), (0, 0, .06)); box(c + Vector((0, 0, 1.4)), (31, 44.4, 1.2), once('paperback', lambda: flat('PaperOld', (.46, .40, .27), .9)), (0, 0, .06)); leaf_(c + Vector((0, 0, 2.3)), 44.4, 31, .06, ledger(), curl_=1.6)
    lump(lambda q: Vector((-2, 37, top + 5)) + Vector((q.x * 4.6, q.y * 3.8, q.z * 3.1)) * (1 + .22 * noise.noise(q * 1.3)), once('pebble', lambda: ph('concrete_floor_02', (.7, .7, .68), .4)), (18, 12)); pipe([(20, 4, top + 2.9), (14, 13, top + 3.1)], lambda t: .45 - .3 * max(0, t - .8) * 5 * .6, once('pen', lambda: flat('Pen', (.03, .05, .16), .3)), 8, (.1, 30))
    # an empty cash box, its lid open, and envelopes nobody filled
    b = Vector((-14, -50, top)); g_ = rusty('CashBox', (70, 84, 70), .34, 1024); box(b + Vector((0, 0, .4)), (22, 30, .8), g_); [box(b + Vector((s * 10.8, 0, 5)), (.5, 30, 9.4), g_) for s in (-1, 1)]; [box(b + Vector((0, s * 14.8, 5)), (21.4, .5, 9.4), g_) for s in (-1, 1)]; [box(b + Vector((e, 0, 4)), (.4, 29, 6), g_) for e in (-3,)]; box(b + Vector((-14.2, 0, 19)), (.6, 30, 20.6), g_, (0, -.32, 0))
    env = once('envelope', lambda: flat('EnvelopeBrown', (.30, .19, .09), .9)); [box((-16 + rnd(-1.5, 1.5), 66 + rnd(-1.5, 1.5), top + .25 + i * .42), (11, 22, .36), env, (0, 0, rnd(-.12, .12))) for i in range(9)]; box((16, 64, top + .3), (11, 22, .3), env, (0, 0, .7)); box((-30, 34, top + .3), (11, 22, .3), env, (0, 0, -.35))
    turned((26, 52, top), [(3.6, 0), (4, .4), (4, 8), (3.7, 8), (3.7, .8), (.1, .8)], rusty('MugTin', (150, 150, 140), .28, 1024), n=20)
    # one leg of the stool has gone; it lies there
    n = len(parts)
    for x, d in widths(-15, 15, 15): board((x, -16, 44), (x, 16, 44), d - .3, 3, (0, 0, 1), warp=.05)
    for a in range(4): t = a * pi / 2 + pi / 4; board((cos(t) * 14, sin(t) * 14, 42.6), (cos(t) * 19, sin(t) * 19, 0), 4, 4, (cos(t), sin(t), 0), 'Beam', .5, 0) if a else None
    moved(n, T(74, 34, 17.4, .5, pi / 2 - .12))

if __name__ == '__main__': run(('Aerial', 'Lookout', 'RigNet', 'WageTable'))
