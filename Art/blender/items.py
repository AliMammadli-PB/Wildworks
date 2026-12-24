"""What is made, carried and laid down: wood, boards, metal, wire, plastic, silicon, boards of circuits; the platform and its ramp; the old observatory.
  blender -b -P Art/blender/items.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
Our own shapes; surfaces drawn here or CC0 photographs. X forward, Y left, Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from camping import *
from camping import acg_end
from found import scan
from house import board, nail
from PIL import ImageDraw
from island import rust
pieces.clear()

def metal(name, colour, rough=.42, dirt=.35): # cast or rolled metal: its colour, clouds of tarnish, small dents
    def make():
        n = 1024; a, f = cloud(n, 1.5, seed=len(name)), cloud(n, .6, seed=len(name) + 5); t = ramp(a * .6 + f * .5, .45, .85); c = np.array(colour, 'f') * (.8 + .3 * f)[..., None] * (1 - dirt * t[..., None] * np.array([.55, .7, .8])); ro = np.repeat((rough + .4 * t * dirt * 2 + .1 * f)[..., None], 3, 2)
        return surface(name, picture(save(c, name + '_c.jpg')), picture(SRC / 'rusty_metal_04/rusty_metal_04_nor_gl.jpg', data=True), picture(save(ro, name + '_r.jpg'), data=True), metal=1., bump=.35)
    return once(name, make)
copper, steel, gold = (lambda: metal('CopperCast', (.86, .55, .40))), (lambda: metal('IronCast', (.60, .60, .60), .48, .5)), (lambda: once('gilt', lambda: flat('Gilt', (.75, .55, .22), .25, 1.)))
def chipblack(): return once('chipblack', lambda: flat('Epoxy', (.016, .016, .018), .5))
def tin(): return once('tin', lambda: flat('Tin', (.62, .62, .60), .3, 1.))
def pcb(name, w, h, seed): # copper ways under green lacquer, with holes, pads and white print
    def make():
        r = random.Random(seed); K = 1024; H = int(K * h / w); im = Image.new('RGB', (K, H), (16, 62, 34)); d = ImageDraw.Draw(im); z = Image.new('L', (K, H), 110); dz = ImageDraw.Draw(z)
        for _ in range(170):
            x, y = r.randrange(0, K, 12), r.randrange(0, H, 12); q = [(x, y)]; a = r.choice(((1, 0), (0, 1), (-1, 0), (0, -1)))
            for _ in range(r.randrange(2, 5)): L = r.randrange(24, 160, 12); x, y = x + a[0] * L, y + a[1] * L; q.append((x, y)); s = r.choice((-1, 1)); e = r.randrange(12, 40, 12); dg = (a[0] + (s if a[0] == 0 else 0), a[1] + (s if a[1] == 0 else 0)); x, y = x + dg[0] * e, y + dg[1] * e; q.append((x, y)); a = a if r.random() < .6 else ((0, s) if a[1] == 0 else (s, 0))
            m = r.choice((3, 3, 4, 7)); d.line(q, fill=(34, 98, 52), width=m, joint='curve'); dz.line(q, fill=150, width=m)
            for x, y in (q[0], q[-1]): d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(178, 142, 74)); d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(14, 14, 12)); dz.ellipse((x - 8, y - 8, x + 8, y + 8), fill=170)
        f = ImageFont_('DejaVuSansMono.ttf', 20)
        for i in range(26): x, y = r.randrange(20, K - 80), r.randrange(20, H - 30); d.text((x, y), r.choice('RCUQ') + str(r.randrange(1, 99)), (206, 212, 200), f); r.random() < .5 and d.rectangle((x - 6, y + 22, x + 40, y + 44), outline=(200, 206, 196), width=2)
        d.rectangle((3, 3, K - 4, H - 4), outline=(24, 78, 42), width=5); a = np.asarray(im, 'f') / 255 * (.92 + .16 * big(cloud(256, 1.4, seed=seed), (K, H)))[..., None]; g = np.asarray(z, 'f') / 255; nx, ny = np.roll(g, 1, 1) - np.roll(g, -1, 1), np.roll(g, -1, 0) - np.roll(g, 1, 0); v = np.stack([nx * 2, ny * 2, np.ones_like(g)], 2); v /= np.linalg.norm(v, axis=2, keepdims=True)
        return surface(name, picture(save(a, name + '_c.jpg')), picture(save(v * .5 + .5, name + '_n.jpg'), data=True), None, k=.32)
    return once(name, make)
def ImageFont_(f, s): from PIL import ImageFont; return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/' + f, s)
def plate(name, w, d, z, t, seed): # a board of circuits with its picture on top
    m = pcb(name, w, d, seed); a, b = w / 2, d / 2; V = [(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z), (-a, -b, z + t), (a, -b, z + t), (a, b, z + t), (-a, b, z + t)]; q = [(0, 0), (1, 0), (1, 1), (0, 1)]
    return shape('plate', V, [(4, 5, 6, 7), (3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, [q, q] + [[(0, 0), (1, 0), (1, .01), (0, .01)]] * 4)
def chip(x, y, z, a, b, h=.9, legs=8, text=None):
    n = len(parts); soften(box((x, y, z + .25 + h / 2), (a, b, h), chipblack()), .08); turned((x - a * .38, y - b * .3, z + .24 + h), [(min(a, b) * .06, 0), (min(a, b) * .05, .02)], once('mark', lambda: flat('Mark', (.05, .05, .055), .35)), n=10)
    for i in range(legs):
        for s in (-1, 1): u = x - a * .42 + a * .84 * i / max(1, legs - 1); box((u, y + s * (b / 2 + .18), z + .42), (a / legs * .42, .42, .12), tin()); box((u, y + s * (b / 2 + .38), z + .24), (a / legs * .42, .12, .42), tin()); box((u, y + s * (b / 2 + .62), z + .07), (a / legs * .42, .5, .1), tin())
def cap(x, y, z, r, h, c=(.03, .05, .12)): turned((x, y, z), [(r * .97, 0), (r, .1), (r, .35), (r * .93, .45), (r, .6), (r, h - .15), (r * .9, h)], once(f'cap{c}', lambda: flat('Sleeve' + str(int(c[0] * 100)), c, .35)), n=18); turned((x, y, z + h - .02), [(r * .86, 0), (r * .84, .06)], tin(), n=18)
def tiny(x, y, z, turn=0., c=(.05, .045, .04)): box((x, y, z + .18), (.62, .5, .34), once(f'smd{c}', lambda: flat('Smd', c, .4)), (0, 0, turn)); [box((x + cos(turn) * s * .4, y + sin(turn) * s * .4, z + .18), (.24, .52, .36), tin(), (0, 0, turn)) for s in (-1, 1)]

@piece('Wood')
def f(): # three cut lengths
    for y, z, r, e in ((-5.7, 5.3, 5.3, 0), (5.6, 5.0, 5.0, 1.2), (.2, 14.1, 4.9, -1)): pipe(path((-15.5 + e, y, z), (-5, y + rnd(-.3, .3), z + rnd(-.2, .2)), (5, y + rnd(-.3, .3), z + rnd(-.2, .2)), (15 + e, y, z), n=4), lambda t, r=r: r * (1.02 - .06 * t), logwood(), 26, (1.1, 34), acg_end(), lumps=.07)
    a = parts[-1]; pipe([(3, -8.4, 7.5), (4.4, -11.6, 9.2)], lambda t: 1.35 - .25 * t, logwood(), 9, (.4, 20), acg_end())
@piece('Plank')
def f(): # sawn boards under a cord
    for k in range(3):
        for i in range(3): e = rnd(-1.3, 1.3); y = -6.4 + 6.4 * i; board((-17.3 + e, y, 1.2 + 2.45 * k), (17 + e, y + rnd(-.25, .25), 1.2 + 2.45 * k), 6.1, 2.2, (0, 0, 1), 'Board', .15, .06)
    for x in (-9.5, 10): c = [(x, -9.8, 0.2), (x, -9.8, 7.3), (x, -9.2, 7.75), (x, 9.2, 7.75), (x, 9.8, 7.3), (x, 9.8, .2), (x, 9.2, -.1), (x, -9.2, -.1), (x, -9.8, .2)]; pipe(c, .28, rope_(), 6, (1, 5))
    pipe(path((-9.5, 1, 7.9), (-7.4, 2.2, 8.5), (-6.2, 1, 8.2), (-7.6, -.6, 8.4), (-9.5, 1, 8), (-12, 3.4, 7.9), (-13, 5.6, 7.8), n=4), .26, rope_(), 6, (1, 5))
def bar(at, turn, m, L=26, w=9.6, h=7): # poured into an open mould: sloped sides, a sunk uneven top
    nx, ny = 22, 10; G = []; q = rnd(0, 99)
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, v = i / nx * 2 - 1, j / ny * 2 - 1; e = min(1 - abs(u), (1 - abs(v)) * w / L); k = min(1, e / .12); G.append(((L / 2 - .4) * u, (w / 2 - .4) * v, h - .55 * k ** .6 + .22 * n2(u * 4 + q, v * 2) * k + .12 * n2(u * 13, v * 6, q) - .25 * (1 - min(1, e / .035))))
    n = len(G); I = lambda i, j: i * (ny + 1) + j; F = [(I(i, j), I(i + 1, j), I(i + 1, j + 1), I(i, j + 1)) for i in range(nx) for j in range(ny)]; rim = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
    for z, k in ((h - 1.1, 1.03), (1., 1.17), (0, 1.13)): G += [(G[I(*p)][0] * (1 + (k - 1) * .45), G[I(*p)][1] * k, z) for p in rim]
    R = len(rim); F += [(n + a, n + (a + 1) % R, I(*rim[(a + 1) % R]), I(*rim[a])) for a in range(R)] + [(n + (l + 1) * R + a, n + (l + 1) * R + (a + 1) % R, n + l * R + (a + 1) % R, n + l * R + a) for l in (0, 1) for a in range(R)] + [tuple(range(n + 2 * R, n + 3 * R))[::-1]]
    k = len(parts); solid(G, F, m, 40., True); sharp(parts[-1], .9); moved(k, T(*at, turn))
def bars(m): bar((-.3, -6.1, 0), .02, m); bar((.4, 6.1, 0), -.03, m); bar((.8, .2, 7.1), .06, m)
@piece('Copper')
def f(): bars(copper())
@piece('Ingot')
def f(): bars(steel())
@piece('Cable')
def f(): # copper wire on a wooden reel, its end loose
    from house import wood
    for s in (-1, 1): m = wood('Board'); o = turned((0, 0, 7.5 + s * 6.4), [(3, -.9), (13.2, -.9), (13.4, -.7), (13.4, .7), (13.2, .9), (3, .9)], m, n=36); o.data.uv_layers[0].data.foreach_set('uv', [c for l in o.data.loops for c in (.12 + o.data.vertices[l.vertex_index].co.x * .55, .3 + o.data.vertices[l.vertex_index].co.y * .9)]); [turned((9.4 * cos(a), 9.4 * sin(a), 7.5 + s * 7.3), [(.55, -.2), (.5, .25 * 1)], iron(), n=8) for a in (0, 2.1, 4.2)]
    turned((0, 0, 1), [(3.2, 0), (3.2, 13)], once('cardboard', lambda: flat('Card', (.20, .13, .075), .95)), n=20); w = copper(); q = []
    for lay in range(4): r = 7.2 + lay * .92; k = 11; q += [(r * cos(a), r * sin(a), 2.25 + 10.4 * ((a / 2 / pi) / k if lay % 2 == 0 else 1 - (a / 2 / pi) / k)) for a in [i * 2 * pi / 26 for i in range(26 * k + 1)]]
    q = q[26 * 11 * 3:] ; pipe(q + path(q[-1], (12.4, 5, 4), (17, 10, .8), (22, 7, .5), (24, 1, .5), n=5)[1:], .47, w, 7, (.2, 30)); turned((0, 0, 2), [(9.2, 0), (9.2, 11)], w, n=36)
@piece('Plastic')
def f(): # raw plastic: a woven sack of pellets, open, some spilled
    bag = wool('PolyWeave', (198, 200, 196), [(.36, .64, (54, 92, 128))], 11); N, K = 44, 26
    def at(i, j): # the wall of the sack, from its foot to its rolled lip
        a = 2 * pi * i / N; t = j / K; e = 4.; c, s = cos(a), sin(a); sq = (abs(c) ** e + abs(s) ** e) ** (-1 / e) * .55 + .45; b = 1 + .16 * sin(pi * min(1, t * 1.15)) + .055 * n2(c * 2 + 4, s * 2, t * 5) + .03 * n2(c * 7, s * 7, t * 8); z = 21 * min(1, t / .84); r = 1.
        if t < .07: b *= .80 + .2 * (t / .07) ** .5; z = .3 + 1.2 * (t / .07) ** 2
        if t > .84: u = (t - .84) / .16; r = 1 + .10 * sin(u * pi); z = 21 + 1.5 * sin(u * pi) - 2.6 * max(0, u - .5); b *= 1 + .10 * u
        return Vector((9.8 * c * sq * b * r, 12.5 * s * sq * b * r, z + .5 * n2(c * 3, s * 3, 7) * t))
    V = [at(i, j) for j in range(K + 1) for i in range(N)]; V.append(Vector((0, 0, .3))); F = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(K) for i in range(N)]; uv = [[(q[0] / N * .9, q[1] / K * .30 + .35) for q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))] for j in range(K) for i in range(N)]; F += [((i + 1) % N, i, len(V) - 1) for i in range(N)]; uv += [[(0, 0), (.02, 0), (.01, .02)]] * N; o = shape('sack', V, F, bag, uv); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
    top = lambda x, y: 19.6 + 2.6 * max(0, 1 - (x / 10) ** 2 - (y / 13) ** 2) + .4 * n2(x / 3, y / 3); white_p = once('pellet', lambda: flat('Pellet', (.72, .74, .72), .28)); disc(lambda x, y, t: top(x, y * 1.25) - .5, 10.4, white_p, 30, 8); parts[-1].data.transform(Matrix.Diagonal((1, 1.27, 1, 1)))
    def grain(p): r = rnd(.42, .56); q = Matrix.Rotation(rnd(0, 6.3), 3, 'Z') @ Matrix.Rotation(rnd(0, 3), 3, 'X'); lump(lambda d: Vector(p) + q @ Vector((d.x * r, d.y * r, d.z * r * .72)), white_p, (6, 4))
    for i in range(420): a, r = rnd(0, 2 * pi), math.sqrt(rnd(0, 1)) * .97; x, y = 9.9 * r * cos(a), 12.6 * r * sin(a); grain((x, y, top(x, y) + rnd(-.15, .25)))
    for i in range(46): a = rnd(-.9, .9); r = 13 + abs(random.gauss(0, 4)); grain((r * cos(a), r * sin(a), .4))
def grille(w, h): # dies on a slice of silicon
    def make():
        n = 1024; y, x = np.mgrid[0:n, 0:n] / n - .5; r = np.hypot(x, y); k = 13; gx, gy = (x * k) % 1, (y * k) % 1; line = np.maximum(ramp(np.abs(gx - .5), .46, .475), ramp(np.abs(gy - .5), .46, .475)); rs = np.random.default_rng(3); t = rs.random((8, 8)); cell = t[(gx * 8).astype(int) % 8, (gy * 8).astype(int) % 8]
        c = np.array([.17, .19, .30]) * (.55 + .7 * cell[..., None]) + np.dstack([.10 * np.sin(9 * x + 5 * y) ** 2, .10 * np.sin(7 * x - 6 * y + 1) ** 2, .12 * np.cos(5 * x + 8 * y) ** 2]); c = c * (1 - line[..., None]) + np.array([.42, .44, .46]) * line[..., None]; e = ramp(r, .455, .46)[..., None]; c = c * (1 - e) + np.array([.26, .27, .31]) * e; return surface('WaferDies', picture(save(c, 'wafer_c.jpg')), None, None, k=.14, metal=.85)
    return once('wafer', make)
def wafer(at, r, turn): # a slice stood up or laid down: turn a matrix
    n = 48; V, F = [], []; at = Vector(at)
    for z in (-.05, .05): V += [Vector((r * cos(2 * pi * i / n), max(-.965 * r, r * sin(2 * pi * i / n)), z)) for i in range(n)]
    V = [at + turn @ v for v in V]; uv = [(.5 + .5 * cos(2 * pi * i / n), .5 + .5 * max(-.965, sin(2 * pi * i / n))) for i in range(n)]; F = [tuple(range(n, 2 * n)), tuple(range(n))[::-1]] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]; shape('wafer', V, F, grille(1, 1), [uv, uv[::-1]] + [[(.5, .02)] * 4] * n)
@piece('Silicon')
def f(): # a grown crystal, cut at one end, and slices of it in their rack
    m = once('boule', lambda: metal('Crystal', (.30, .31, .35), .22, .25)); turned((-13, 7.5, 4.7), [(.5, 0), (.9, 1.2), (2.2, 3.2), (4.2, 5.2), (4.65, 6.4), (4.7, 9), (4.62, 13), (4.72, 18), (4.7, 25)], m, (1, 0, 0), 40); [box((x, 7.5, .6), (2.2, 9.5, 1.2), once('chock', lambda: ph('brown_planks_03'))) for x in (-3, 8)]; [box((x, 7.5 + s * 4.2, 1.7), (2.2, 1.6, 2.2), once('chock', None), (s * -.5, 0, 0)) for x in (-3, 8) for s in (-1, 1)]
    white_c = once('cassette', lambda: flat('Cassette', (.52, .53, .50), .45)); up = Matrix.Rotation(pi / 2, 3, 'Y') @ Matrix.Rotation(pi / 2, 3, 'Z')
    for s in (-1, 1):
        box((0, -7 + s * 7.5, .7), (24, 1.2, 1.4), white_c); box((0, -7 + s * 7.7, 7.2), (24, .7, 1.6), white_c); box((0, -7 + s * 4.6, 1.0), (24, .9, 2.0), white_c)
        for i in range(13): box((-11.4 + 1.9 * i, -7 + s * 7.4, 4), (.5, 1.1, 6.6), white_c)
        box((s * 12.1, -7, 4.6), (.7, 15.6, 9.2), white_c)
    for i in (0, 1, 2, 3, 5, 6, 7, 9, 10): wafer((-10.45 + 1.9 * i, -7, 9.0), 7.1, up)
@piece('Circuit')
def f():
    plate('BoardA', 26, 18, .6, .3, 5); z = .9; [turned((x * 11.6, y * 7.6, 0), [(.7, 0), (.7, .6), (.55, .95), (.95, .96), (.9, 1.35)], tin(), n=8) for x in (-1, 1) for y in (-1, 1)]
    chip(0, 1, z, 8, 6.4, .9, 14); chip(-8, 3.6, z, 4, 3.4, .7, 7); chip(8.2, -4, z, 4.6, 3, .7, 8); chip(-6.6, -3.6, z, 3.4, 2.6, .6, 6)
    for i in range(4): cap(7.2 + 2.7 * (i % 2), 2.6 + 2.6 * (i // 2), z, 1.08, 3.)
    cap(-10.6, -4.4, z, .8, 1.8, (.35, .24, .06)); cap(-10.6, -1.9, z, .8, 1.8, (.35, .24, .06)); [tiny(rnd(-5, 6), rnd(4.8, 7.4), z, random.choice((0, pi / 2)), random.choice(((.05, .045, .04), (.30, .20, .10)))) for _ in range(12)]; [tiny(-3 + 1.4 * i, -4.6, z, pi / 2) for i in range(7)]
    soften(box((-1.4, -7.5, z + .9), (13, 2.2, 1.8), once('conn', lambda: flat('Socket', (.50, .47, .38), .5))), .1); [box((-7.1 + .95 * i, -7.5, z + 1.95), (.3, .3, 1.5), gold()) for i in range(13)]
    turned((3.8, -5.4 + 9, z), [(0.01, 0), (.01, .01)], tin(), n=3); lump(lambda d: Vector((10.6, -.6, z + .45)) + Vector((d.x * 1.5, d.y * .7, d.z * .5)), tin(), (12, 8))
@piece('NeuralChip')
def f(): # a large chip under a gold lid on its carrier, memory beside it
    plate('BoardB', 24, 24, .5, .3, 12); z = .8; cer = once('cer', lambda: flat('Ceramic', (.20, .16, .145), .55)); soften(box((0, 0, z + .5), (15, 15, 1.), cer), .1); soften(box((0, 0, z + 1.15), (10.4, 10.4, .35), gold()), .1)
    die = lambda: once('die', lambda: surface('Die', picture(save(np.kron(np.random.default_rng(8).random((32, 32)), np.ones((16, 16)))[..., None] * np.array([.25, .30, .42]) + .10, 'die_c.jpg')), None, None, k=.12, metal=.7)); a = 3.6; shape('die', [(-a, -a, z + 1.36), (a, -a, z + 1.36), (a, a, z + 1.36), (-a, a, z + 1.36)], [(0, 1, 2, 3)], die(), [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    [box((s * (4.1 + .0), -3.4 + .52 * i, z + 1.38), (.7, .1, .06), tin()) for s in (-1, 1) for i in range(14)]; [chip(s * 9.7, c * 5, z, 3, 6.4, .6, 5) for s in (-1, 1) for c in (-1, 1)]
    for i in range(15):
        for s in (-1, 1): box((-10.5 + 1.5 * i, s * 11.3, z + .03), (.8, 1.3, .08), gold())
    [tiny(-6.6 + 1.32 * i, s * 9., z, pi / 2, (.30, .20, .10) if i % 3 else (.05, .045, .04)) for i in range(11) for s in (-1, 1)]; [turned((x * 10.9, y * 9.2, 0), [(.7, 0), (.7, .5)], tin(), n=8) for x in (-1, 1) for y in (-1, 1)]
@piece('Model')
def f(): # a mind on a cartridge: a machined case with a carrying lip, a window over what it holds, a screen that shows it awake
    body = once('case', lambda: metal('CaseAlu', (.46, .48, .48), .38, .3)); soften(box((0, 0, 4), (19, 25, 7.4), body), .7); soften(box((0, 0, 7.75), (15, 20, .5), chipblack()), .12)
    [box((0, s * 12.62, z), (13, .3, .5), chipblack()) for s in (-1, 1) for z in (2.4, 3.5, 4.6, 5.7)]; [turned((x * 8.3, y * 11.2, 7.6), [(.62, 0), (.6, .25), (.3, .27)], tin(), n=6) for x in (-1, 1) for y in (-1, 1)]
    def glow():
        n = 512; im = Image.new('RGB', (n, n * 3 // 4), (2, 10, 10)); d = ImageDraw.Draw(im); r = random.Random(4); H = n * 3 // 4
        L = [[(60 + i * 98, H * (j + 1) / (k + 1)) for j in range(k)] for i, k in enumerate((5, 8, 8, 6, 3))]
        for A_, B_ in zip(L, L[1:]):
            for p in A_:
                for q in B_: v = r.random(); v > .45 and d.line([p, q], fill=(int(10 + 60 * v ** 4), int(130 * v ** 3), int(120 * v ** 3)), width=1 + (v > .85))
        for l in L:
            for x, y in l: v = r.random(); d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(int(30 + 160 * v), int(150 + 105 * v), int(140 + 90 * v)))
        a = np.asarray(im, 'f') / 255; p = picture(save(a, 'model_e.jpg')); m = surface('ModelScreen', p, None, None, k=.08); t = m.node_tree; b = t.nodes['Principled BSDF']; i = t.nodes.new('ShaderNodeTexImage'); i.image = p; t.links.new(i.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 3.; return m
    a, b = 5.6, 8.2; shape('screen', [(-a, -b, 8.03), (a, -b, 8.03), (a, b, 8.03), (-a, b, 8.03)], [(0, 1, 2, 3)], once('mscreen', glow), [[(0, 1), (0, 0), (1, 0), (1, 1)][k:] + [(0, 1), (0, 0), (1, 0), (1, 1)][:k] for k in (0,)])
    [box((9.62, -9 + 1.5 * i, 2.9), (.4, .8, 2.6), gold()) for i in range(13)]; soften(box((9.4, 0, 1.2), (1.6, 21, .7), chipblack()), .1); pipe(path((-9.4, -7, 4), (-11.8, -6.6, 4), (-12.3, 0, 4), (-11.8, 6.6, 4), (-9.4, 7, 4), n=5), .55, body, 8, (.1, 30))
@piece('Seed')
def f(): # a nursery pot with a young fir
    clay = once('clayp', lambda: acg('Clay005', (.78, .56, .44))); turned((0, 0, 0), [(5.6, 0), (5.9, .5), (7.4, 10.4), (8.4, 10.5), (8.7, 11), (8.7, 13.4), (8.4, 13.8), (7.7, 13.8), (7.2, 11)], clay, n=36); disc(lambda x, y, t: 12.7 + .5 * n2(x / 2.2, y / 2.2) - .5 * t, 7.6, once('soil', lambda: ph('brown_mud_03', (.55, .5, .46))), 28, 7, 26.); got = scan('pine_sapling_small', tris=150000); got.sort(key=lambda o: -o.dimensions.z); o = got[0]; [bpy.data.objects.remove(q) for q in got[1:]]
    middle(o, (.5, .5, 0)); k = 26 / (o.dimensions.z * 100); P = [v.co for v in o.data.vertices]; z0 = min(p.z for p in P); low = [p for p in P if p.z < z0 + o.dimensions.z * .04]; c = sum(low, Vector()) / len(low); o.data.transform(Matrix.Translation((-c.x, -c.y, 0))); put(o, (0, 0, 12.2), (0, 0, .5), k)
    box((5.6, 3, 15.4), (.25, 2.4, 8), once('tag', lambda: flat('Tag', (.62, .60, .52), .6)), (0, .12, .5))

# ---- the platform: 8 m square, its top at 0
def girders(): return rusty('Girder', (66, 88, 74), .22)
def concrete(): return once('slabs', lambda: ph('concrete_floor_02', (.92, .92, .90)))
def ibeam(a, b, h, w): # a rolled girder
    a, b = Vector(a), Vector(b); L = (b - a).length; m = (a + b) / 2; turn = (b - a).to_track_quat('X', 'Z').to_matrix(); n = len(parts); g = girders(); box((0, 0, h / 2 - .8), (L, w, 1.6), g); box((0, 0, -h / 2 + .8), (L, w, 1.6), g); box((0, 0, 0), (L, 1.4, h - 3), g); k = max(2, int(L / 130)); [box((-L / 2 + L * (i + .5) / k, s * w / 4, 0), (1.2, w / 2 - 1, h - 3.2), g) for i in range(k) for s in (-1, 1)]; moved(n, Matrix.Translation(m) @ turn.to_4x4())
@piece('Platform')
def f():
    for x in range(4): # slabs with an open joint between them, a worn steel edge round all
        for y in range(4): soften(box((-298.5 + 199 * x, -298.5 + 199 * y, -8), (197.6, 197.6, 16), concrete(), (0, 0, 0), 300.), .9)
    box((0, 0, -13.5), (790, 790, 4), once('joint', lambda: flat('Joint', (.03, .03, .03), .95))); e = girders()
    for s in (-1, 1): box((0, s * 398.4, -13), (800, 3, 27), e, (0, 0, 0), 640.); box((s * 398.4, 0, -13), (3, 794, 27), e, (0, 0, 0), 640.); [bolt(Vector((x, s * 399.9, -13)), (0, s, 0), 1.5) for x in range(-360, 361, 90)]; [bolt(Vector((s * 399.9, y, -13)), (s, 0, 0), 1.5) for y in range(-360, 361, 90)]
    [ibeam((-397, y, -33), (397, y, -33), 22, 14) for y in (-386, -135, 135, 386)]; [ibeam((x, -379, -33), (x, 379, -33), 22, 14) for x in (-386, 386)]
@piece('Ramp')
def f(): # rises from 0 to 400 along +X
    a = math.atan2(400, 800); c, s_ = cos(a), math.sin(a); L = 800 / c; n0 = len(parts)
    for i in range(4):
        for y in range(4): soften(box((-L / 2 + L * (i + .5) / 4, -298.5 + 199 * y, -8), (L / 4 - 1.4, 197.6, 16), concrete(), (0, 0, 0), 300.), .9)
    e = girders(); box((0, 0, -13.5), (L - 10, 790, 4), once('joint', lambda: flat('Joint', (.03, .03, .03), .95))); [box((0, s * 398.4, -13), (L, 3, 27), e, (0, 0, 0), 640.) for s in (-1, 1)]; [box((-L / 2 + 12 + i * (L - 24) / 17, 0, .7), (6, 770, 1.8), e) for i in range(18)]; [ibeam((-L / 2 + 4, y, -34), (L / 2 - 4, y, -34), 22, 14) for y in (-386, -135, 135, 386)]
    moved(n0, T(0, 0, 200) @ Matrix.Rotation(-a, 4, 'Y'))
def roofing(x0, x1, hy, z): # tarred felt in strips, one over the other: bleached, blistered, patched, stained where water stands
    def make():
        n = 1024; a, f, g = cloud(n, 1.7, seed=31), cloud(n, .5, seed=32), cloud(n, 1.4, (3, .6), 33); c = np.array([.225, .220, .212], 'f') * (.72 + .5 * a + .22 * f)[..., None]; w = ramp(a * .7 + g * .5, .62, .86)[..., None]; c = c * (1 - .45 * w) + np.array([.30, .27, .20], 'f') * .5 * w; l = ramp(cloud(n, 1.0, seed=34), .74, .80)[..., None]; c = c * (1 - l * .5) + np.array([.42, .43, .34], 'f') * l * .5
        return surface('RoofFelt', picture(save(c.clip(0, 1), 'rooffelt_c.jpg')), picture(SRC / 'concrete_floor_02/concrete_floor_02_nor_gl.jpg', data=True), k=.92, bump=1.2)
    m = once('rooffelt', make); r = random.Random(9); w = 78.; k = 0; y = -hy
    while y < hy - 4: # each strip lies a little over the last; blisters lift it
        y1 = min(hy, y + w); nx, ny = 26, 7; s = r.uniform(0, 99); V = [(x0 + (x1 - x0) * i / nx, y + (y1 + 9 - y) * j / ny if j < ny else min(hy, y1 + 9) + 1.4 * noise.noise(Vector((i * .7, s, 0))), z + 1.6 + (.9 if j == ny else .5 * j / ny) + max(0, 2.6 * noise.noise(Vector((i * .5, j * .6, s))) - .5) * (0 < j < ny and 0 < i < nx)) for i in range(nx + 1) for j in range(ny + 1)]; q = ny + 1; o = solid(V, [(i * q + j, (i + 1) * q + j, (i + 1) * q + j + 1, i * q + j + 1) for i in range(nx) for j in range(ny)], m, 210. + 14 * k); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); y = y1; k += 1
    box(((x0 + x1) / 2, 0, z + .6), (x1 - x0, 2 * hy, 2), m); [soften(box(((x0 + x1) / 2 if a else (x0 if b < 0 else x1), b * hy if a else 0, z + 1.8), (x1 - x0 + 4.6, 4, 5.3) if a else (4, 2 * hy + 4, 5), rusty('Grey', GREY_, .3)), .5) for a in (0, 1) for b in (-1, 1)]   # a tin edge round it
def scope(x, y, z, i, lamp, tube_, line_, dark_): # the screen of a receiver, looking to +X: a dark tube in its frame, a fine grid, the trace of what the dish hears
    [box((x + .6, y + e * 12.8, z), (2.6, 1.8, 19), dark_) for e in (-1, 1)]; [box((x + .6, y, z + e * 8.8), (2.6, 27, 1.8), dark_) for e in (-1, 1)]; box((x, y, z), (1, 24, 16), tube_)
    if i == 1: return      # this one is dead
    [box((x + .56, y + k * 4, z), (.1, .14, 16), line_) for k in range(-2, 3)]; [box((x + .56, y, z + k * 4), (.1, 24, .14), line_) for k in (-1, 0, 1)]
    r = random.Random(i + 2); pipe([(x + .75, y - 11 + 22 * k / 44, z - 1.5 + r.uniform(-.7, .7) + (8 if i == 0 else 5) * math.exp(-((k - (27 if i == 0 else 14)) / 1.6) ** 2) + 2.6 * math.exp(-((k - 9) / 1.3) ** 2)) for k in range(45)], .17, lamp, 4, (.1, 90))
@piece('Station')
def f(): # the old observatory: a concrete hut with its door and window to +X, a lattice mast on its roof's far corner, a dish that listens
    wall = once('oldwall', lambda: washed('OldLime', (190, 188, 178), .55)); con = concrete(); g = rusty('Grey', GREY_, .3); b = bare(); X, Y, H = 170, 200, 262
    soften(box((0, 0, -12), (2 * X + 90, 2 * Y + 70, 40), con), 2); [box((x, y, 8 + H / 2), s, wall) for x, y, s in ((-X + 8, 0, (16, 2 * Y, H)), (0, -Y + 8, (2 * X - 32, 16, H)), (0, Y - 8, (2 * X - 32, 16, H)))]
    dy0, dy1, wy0, wy1, wz0, wz1 = -140, -52, 20, 142, 112, 200 # the front: a door and a window
    for y0, y1, z0, z1 in ((-Y, dy0, 0, H), (dy0, dy1, 206, H), (dy1, wy0, 0, H), (wy0, wy1, 0, wz0), (wy0, wy1, wz1, H), (wy1, Y, 0, H)): box((X - 8, (y0 + y1) / 2, 8 + (z0 + z1) / 2), (16, y1 - y0, z1 - z0), wall)
    soften(box((6, 0, 8 + H + 8), (2 * X + 70, 2 * Y + 50, 16), con), 1.5); roofing(6 - X - 29, 6 + X + 29, Y + 19, 8 + H + 16); green_ = rusty('DoorGreen', (58, 88, 66), .34)
    n = len(parts); box((0, 44, 101), (4.4, 87, 200), green_); [box((2.8, 44, z), (1.4, 70, 60), green_) for z in (56, 145)]; rod((3, 78, 98), (9, 78, 98), 1.4, b, 8); rod((8, 78, 98), (8, 66, 98), 1.3, b, 8); [rod((3, 1, z), (3, 1, z + 16), 1.8, b, 8) for z in (30, 160)]; moved(n, T(X - 3, dy0, 9, .0)); [box((X - 2, y, 109), (14, 5, 206), g) for y in (dy0 + .5, dy1 - .5)]; box((X - 2, (dy0 + dy1) / 2, 213), (14, 92, 6), g)
    box((X + 28, (dy0 + dy1) / 2, 3), (50, 110, 12), con); box((X + 26, (dy0 + dy1) / 2, 236), (62, 128, 4), g, (0, .12, 0)); [rod((X + 2, y, 210), (X + 48, y, 232), 1.6, b, 6) for y in (dy0 - 10, dy1 + 10)]
    yc, zc = (wy0 + wy1) / 2, 8 + (wz0 + wz1) / 2; box((X - 11, yc, zc), (1, wy1 - wy0, wz1 - wz0), window_glass()); [box((X - 8, y, zc), (7, 5, wz1 - wz0), g) for y in (wy0 + 2, yc, wy1 - 2)]; [box((X - 8, yc, z), (6.2, wy1 - wy0, 5.4), g) for z in (8 + wz0 + 2, 8 + wz1 - 2)]; box((X + 2, yc, 8 + wz0 - 3), (24, wy1 - wy0 + 16, 5), con)
    lamp = once('deskglow', lambda: flat('StationGlow', (.30, .95, .62), .5, 0, 2.2)); tube_ = once('scopetube', lambda: flat('ScopeTube', (.010, .045, .032), .18, 0, .5)); line_ = once('scopeline', lambda: flat('ScopeLine', (.03, .14, .10), .5, 0, .5)); dark_ = black_() # what one sees through the window: racks of receivers, a table
    box((X - 60, yc, 8 + 74), (70, 150, 5), once('table', lambda: ph('brown_planks_03'))); [box((X - 60, yc + s * 70, 44), (60, 5, 72), g) for s in (-1, 1)]
    for i, y in enumerate((36, 82, 128)): soften(box((X - 70, y, 8 + 98), (40, 42, 42), g), 1); scope(X - 49.4, y - 6, 8 + 104, i, lamp, tube_, line_, dark_); [turned((X - 50, y - 14 + 10 * k, 8 + 86), [(2.6, 0), (2.2, 2.6)], dark_, (1, 0, 0), 12) for k in range(4)]; turned((X - 50, y + 12, 8 + 106), [(4.6, 0), (4, 2.4)], dark_, (1, 0, 0), 16)
    for y in (-60, 0): soften(box((-X + 50, y, 8 + 95), (56, 54, 190), g), 1.2); [box((-X + 78.6, y, 28 + 30 * k), (1, 46, 24), dark_ if k % 2 else b) for k in range(6)]
    for s in (-1, 1): # louvres and a cabinet on the sides
        n = len(parts); box((0, 0, 0), (78, 2, 56), dark_); [box((0, s * 2.6, -24 + 8 * k), (76, 7, 1.2), g, (s * .6, 0, 0)) for k in range(7)]; [box((e * 40, s * 2, 0), (4, 7, 62), g) for e in (-1, 1)]; [box((0, s * 2, e * 30), (84, 7, 4), g) for e in (-1, 1)]; moved(n, T(-40, s * (Y + 1), 200))
    soften(box((60, -Y - 13, 110), (70, 26, 100), g), 1.4); box((60, -Y - 26.6, 110), (60, 1.6, 90), g); rod((60, -Y - 13, 60), (60, -Y - 13, -10), 3, b, 8); rod((36, -Y - 10, 160), (36, -Y - 10, 270), 3, b, 8)
    # the mast
    mx, my, z0, h = -80, 60, 8 + H + 18, 1250; w = lambda z: 46 - 30 * (z - z0) / h; q = lambda k, z: Vector((mx + (1, 1, -1, -1)[k] * w(z), my + (1, -1, -1, 1)[k] * w(z), z)); N = 14; red_, wh = rusty('MastRed', (150, 46, 34), .3), rusty('White', WHITE, .30)
    for k in range(4): box(q(k, z0) + Vector((0, 0, 1)), (22, 22, 3), b)
    for i in range(N):
        a, c = z0 + h * i / N, z0 + h * (i + 1) / N; m = red_ if (i // 2) % 2 == 0 else wh
        for k in range(4): j = (k + 1) % 4; rod(q(k, a), q(k, c), 2.6, m, 6); rod(q(k, a), q(j, c), 1.2, m, 5); rod(q(j, a), q(k, c), 1.2, m, 5); rod(q(k, c), q(j, c), 1.3, m, 5)
    [rod((mx - w(z) - 0, my - 15, z), (mx - w(z), my + 15, z), 1., b, 5) for z in range(int(z0) + 30, int(z0 + h), 34)]; top = z0 + h; rod((mx, my, top - 30), (mx, my, top + 190), 2.2, g, 8); turned((mx, my, top + 190), [(4.6, 0), (4.6, 7), (3, 11), (.5, 12.6)], once('beacon', lambda: flat('Beacon', (.95, .16, .05), .2, 0, 4.)), n=16)
    [(rod((mx, my, top + e), (mx, my + s * 62, top + e), 1.2, g, 6), rod((mx, my + s * 60, top + e - 46), (mx, my + s * 60, top + e + 46), 1.3, wh, 6)) for e, s in ((40, 1), (40, -1), (120, 1), (120, -1))]
    # the dish, on the front of the mast, looking up along +X
    n = len(parts); R, K, S = 122, 9, 40; G = [(R * i / K * cos(2 * pi * j / S), R * i / K * math.sin(2 * pi * j / S), (R * i / K) ** 2 / 330) for i in range(1, K + 1) for j in range(S)]; F = [(i * S + j, (i + 1) * S + j, (i + 1) * S + (j + 1) % S, i * S + (j + 1) % S) for i in range(K - 1) for j in range(S)] + [tuple(range(S))]
    solid(G, F, wh, 250., True); solid([(x, y, z - 1.6) for x, y, z in G], [f[::-1] for f in F], g, 250., True); pipe([(R * cos(2 * pi * j / S), R * math.sin(2 * pi * j / S), R * R / 330 - .8) for j in range(S + 1)], 2.2, wh, 6, (.1, 250)); [pipe([(r * cos(t), r * math.sin(t), r * r / 330 - 4) for r in range(18, 122, 17)], 2.4, g, 5, (.1, 250)) for t in [i * pi / 4 for i in range(8)]]
    [rod((104 * cos(t), 104 * math.sin(t), 33), (5 * cos(t), 5 * math.sin(t), 112), 1.4, g, 6) for t in (.5, 2.6, 4.7)]; turned((0, 0, 104), [(5, 0), (9, 8), (9, 18), (5, 22)], g, n=18); turned((0, 0, -34), [(16, 0), (18, 8), (18, 32)], g, n=20); moved(n, T(mx + 78, my, z0 + 560) @ Matrix.Rotation(1.12, 4, 'Y'))
    zd = z0 + 560; [rod((mx + s * 0 + w(zd - 40), my + s * w(zd - 40), zd - 40), (mx + 52, my, zd - 12), 2.6, g, 6) for s in (-1, 1)]; [rod((mx + w(zd + 40), my + s * w(zd + 40), zd + 40), (mx + 52, my, zd - 12), 2.6, g, 6) for s in (-1, 1)]; pipe(path((mx + 46, my, zd - 20), (mx + 22, my + 16, zd - 140), (mx + 40, my + 40, z0 + 200), (mx + 50, my + 50, z0 + 14), (10, my + 53, z0 + 6), (80, my + 55, z0 + 6), (150, my + 58, z0 + 6), (X + 36, my + 60, z0 + 6), (X + 43, my + 62, z0 - 8), (X + 39, my + 72, z0 - 30), (X + 24, my + 90, 246), (X + 9, my + 100, 240), (X + 8.4, my + 101, 226), n=6), 1.5, dark_, 8, (.1, 90))
    # where it goes in: a tin box screwed over the hole in the wall, a gland on top of it; clips on the roof
    yb = my + 101; soften(box((X + 7, yb, 210), (15, 20, 26), g), 1.); box((X + 14.8, yb, 210), (1, 17, 23), g); turned((X + 8.4, yb, 222.5), [(3.2, 0), (3.2, 2.6), (2.4, 3), (2.4, 5.4), (1.6, 6)], dark_, n=14); [turned((X + 15.2, yb + a * 6.8, 210 + c * 9.6), [(.9, 0), (.9, .5), (.4, .8)], b, (1, 0, 0), 8) for a in (-1, 1) for c in (-1, 1)]
    [(box((x, my + 53 + (x - 10) * .033, z0 + 5.4), (3, 9, 6), g), box((x, my + 53 + (x - 10) * .033, z0 + .6), (5, 16, 1.2), g)) for x in (10, 80, 150)]
GREY_ = (122, 126, 122)

if __name__ == '__main__': run(('nothing',))
