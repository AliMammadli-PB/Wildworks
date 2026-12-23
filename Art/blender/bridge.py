"""The bridge of the Sevil, on top of the house of WreckStern (island.py), and the way up to it from the sand.
  python Art/blender/bridge.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
ShipBridge and ShipGangway have the origin and the lean of WreckStern: spawned with its very transform they fit it. BridgeDoor has its origin at the foot of its hinge and
BridgeChair in the middle under its legs, both upright; where they stand on the ship is printed at the end in Unreal's terms (relative to WreckStern) and written down in
model-olculeri.md. The door opens inwards, towards the stern; the chair leans under its handle. Our own shapes under CC0 photographs; chair, radio, lamp and binoculars are
Poly Haven's (CC0). X forward, Y left (the land), Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from posts import *
from island import section, deckz, rest, white, yard, deck_, glass, bare, TILE
pieces.clear()

D = deckz(-14) * 100; Z2 = D + 251; Z = Z2 + 241; H = 225.          # main deck by the house, boat deck, floor of the bridge, its height
X0, X1, W = -1460., -1130., 225.                                     # the bridge: back, front, half its width
TOP = Z + 5.5                                                        # what one walks on outside it
DOOR = (-1431., -1359.); SIDE = ((-1328., -1252.), (-1223., -1147.)); FRONT = (-176, -88, 0, 88, 176)
cream, dado_, lino, desk, brass = (lambda: rusty('CreamIn', (196, 188, 160), .09, 1024)), (lambda: rusty('GreenIn', (84, 104, 90), .13, 1024)), (lambda: rusty('LinoIn', (66, 74, 62), .30, 1024, .6)), (lambda: rusty('Console', (98, 108, 98), .16, 1024)), (lambda: once('brass', verdigris))
clear = lambda: once('pane', window_glass)
seal = lambda: once('dark', lambda: flat('Hollow', (.008, .008, .009), .9))
def verdigris(): # brass nobody has rubbed for thirty years: brown, nearly black in the hollows, green where salt water ran, a dull gleam where hands went
    n = 512; r_ = photo('rusty_metal_04', 'Diffuse', n).mean(-1, keepdims=True); r_ = (r_ - r_.min()) / (r_.max() - r_.min()); a = cloud(n, 1.5, seed=4)[..., None]; g_ = ramp(cloud(n, 1.3, (2.2, .6), 9)[..., None] * .75 + r_ * .35, .56, .74); w_ = ramp(a + .3 * r_, .95, 1.15)
    c = np.array([.44, .33, .20], 'f') * (.55 + .8 * r_) * (.7 + .5 * a); c = c * (1 - g_ * .8) + np.array([.27, .40, .34], 'f') * (.6 + .6 * r_) * g_ * .8; c = c * (1 - w_ * .6) + np.array([.52, .39, .20], 'f') * w_ * .6; s = np.concatenate([np.zeros_like(a), (.62 + .32 * g_ - .20 * w_), .75 * (1 - g_)], -1)
    return surface('BrassOld', picture(save(c.clip(0, 1), 'brassold_c.jpg')), picture(save(photo('rusty_metal_04', 'nor_gl', n), 'brassold_n.jpg'), data=True), picture(save(s.clip(0, 1), 'brassold_r.jpg'), data=True), metal=.35, bump=.6)
def oldface(): # a dial gone yellow, damp under the glass, rust running from its rim
    def make():
        n = 256; y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j].astype('f'); q = np.hypot(x, y); a = cloud(n, 1.5, seed=21); b_ = cloud(n, 1.2, (3., .5), 5); st = ramp(a * .7 + q * .45, .62, .92)[..., None]; ru = ramp(q * .75 + b_ * .5, .93, 1.15)[..., None]; c = np.array([.60, .54, .40], 'f') * (.8 + .3 * a[..., None]); c = c * (1 - st * .6) + np.array([.33, .25, .15], 'f') * st * .6; c = c * (1 - ru) + np.array([.25, .12, .06], 'f') * ru
        return surface('DialOld', picture(save(c, 'dialold_c.jpg')), k=.6)
    return once('dialold', make)
def dialface(r): disc_(r, oldface()); parts[-1].data.transform(T3(3.12, 0, 0))   # under the strokes and the needle of a gauge
def carry(n, M): [o.data.transform(M) for o in parts[n:]]
def frame3(at, x, y): # a place whose own X and Y look these ways
    x, y = Vector(x).normalized(), Vector(y).normalized(); z = x.cross(y); return Matrix.Translation(Vector(at) * .01) @ Matrix((x, y, z)).transposed().to_4x4()

def chequer(x, y, z, mat, t=7.): slab(x, y, (z - t, z), mat, 250.)
def steps(foot, way, rise, n, run, wide, mat, rail_=True): # a ship's stair: foot: its middle, at the height one starts from; the last step is the deck it leads to
    f, w = Vector(foot), Vector(way).normalized(); s = Vector((-w.y, w.x, 0)); k = rise / n; turn = math.atan2(w.y, w.x); L = (n - 1) * run
    for i in range(1, n): p = f + w * (run * (i - .5)); box(p + Vector((0, 0, k * i - 1.5)), (run + 3, wide - 3, 3), mat, (0, 0, turn)); box(p + w * (-run / 2 - 1) + Vector((0, 0, k * i - .1)), (3, wide - 4, .8), bare(), (0, 0, turn))
    a, b = f + w * -4 + Vector((0, 0, 2)), f + w * (L + 6) + Vector((0, 0, rise - 6))
    for e in (-1, 1):
        o = s * (e * wide / 2); q = [a + o, b + o]; V = [p + s * (e * d) + Vector((0, 0, h)) for p in q for d, h in ((-1, -9), (1, -9), (1, 13), (-1, 13))]; solid(V, QUADS_ if e > 0 else [g[::-1] for g in QUADS_], white())
        if rail_:
            up_ = Vector((0, 0, 92)); r = [f + w * (L * t) + o * 1.03 + Vector((0, 0, rise * t)) for t in (.04, .5, .97)]; [rod(p, p + up_, 1.9, white(), 6) for p in r]; pipe([p + up_ for p in r], 2.3, white(), 8, (.1, TILE)); pipe([p + up_ * .52 for p in r], 1.6, white(), 6, (.1, TILE))
QUADS_ = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]

def shards(M, w, h, n, seed): # what is left of a pane in its frame. M: its middle, X out of the wall
    r = random.Random(seed); g, V, F = clear(), [], []
    rim = lambda t: (lambda q: (q[0] * w / 2, q[1] * h / 2))(((-1 + 2 * t, -1) if t < 1 else (1, -1 + 2 * (t - 1)) if t < 2 else (1 - 2 * (t - 2), 1) if t < 3 else (-1, 1 - 2 * (t - 3))))
    k = 0
    for i in range(n):
        a = 4 * (i + r.uniform(0, .5)) / n; b = a + 4 / n * r.uniform(.6, 1.3); b = min(b, math.floor(a) + 1); d = r.uniform(5, 15); c = rim((a + b) / 2 + r.uniform(-.05, .05)); l = math.hypot(*c); c = (c[0] * (1 - d / l), c[1] * (1 - d / l)); V += [(0, *rim(a)), (0, *rim(b)), (0, *c)]; F.append((k, k + 1, k + 2)); k += 3
    m = len(parts); shape('shards', V, F, g, [[(V[i][1] / 80 + .5, V[i][2] / 80 + .5) for i in f] for f in F]); carry(m, M)
def light(M, w, h, broken=0): # a window: its frame outside and in, its rubber, its glass
    m = len(parts); ww = white()
    for x, t, mat in ((1.4, 3.2, ww), (-7.4, 1.6, cream())): [box((x, s * (w / 2 + 1.5), 0), (t, 5, h + 8), mat) for s in (-1, 1)]; [box((x, 0, s * (h / 2 + 1.5)), (t, w - 2, 5), mat) for s in (-1, 1)]
    for s in (-1, 1): box((-3, s * (w / 2 - .6), 0), (6, 1.4, h), seal()); box((-3, 0, s * (h / 2 - .6)), (6, w - 2, 1.4), seal())
    if not broken: a, b = w / 2 - 1, h / 2 - 1; shape('pane', [(-3, -a, -b), (-3, a, -b), (-3, a, b), (-3, -a, b)], [(0, 1, 2, 3)], clear(), [[(0, 0), (1, 0), (1, 1), (0, 1)]])
    carry(m, M)
    if broken: shards(M @ Matrix.Translation((-.03, 0, 0)), w - 2, h - 2, 13, broken)
def doorway(s): # the frame, in the wall at s * W
    a, b = DOOR; ww = white()
    for x in (a - 2, b + 2): slab((x - 3, x + 3), sorted((s * (W - 8), s * (W + 2))), (Z + 1, Z + 188), ww, 250)
    slab((a - 5, b + 5), sorted((s * (W - 8), s * (W + 2))), (Z + 183, Z + 189), ww, 250); slab((a - 1, b + 1), sorted((s * (W - .4), s * (W + 1.6))), (Z + 177, Z + 184), ww, 250); slab((a - 5, b + 5), sorted((s * (W - 7), s * (W + 1))), (Z, Z + 7), ww, 250)
def ring_of(at, u, v, r, t, mat, n=32): at, u, v = Vector(at), Vector(u), Vector(v); return pipe([at + u * cos(a) * r + v * sin(a) * r for a in [2 * pi * i / n for i in range(n + 1)]], t, mat, 8, (.1, TILE), flat_=1.)
def leaf_door(): # hinge at the origin, the leaf along +X, its outer side to +Y
    m = yard(); a, b, z0, z1 = 1., 70.5, 1.5, 176.4; c, r = (36, 139), 15.
    ring_ = [(c[0] + r * cos(t), c[1] + r * sin(t)) for t in [pi / 4 + i * pi / 8 for i in range(16)]]; per = [(b, z1), ((a + b) / 2, z1), (a, z1), (a, c[1]), (a, z0), ((a + b) / 2, z0), (b, z0), (b, c[1])]; per = [p for i in range(8) for p in (per[i], ((per[i][0] + per[(i + 1) % 8][0]) / 2, (per[i][1] + per[(i + 1) % 8][1]) / 2))]
    V = [(x, y, z) for y in (-2.2, 2.2) for ring in (per, ring_) for x, z in ring]; n = 16; F = []
    for i in range(n): j = (i + 1) % n; F += [(i, j, n + j, n + i)[::-1], (2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i), (i, j, 2 * n + j, 2 * n + i), (n + i, n + j, 3 * n + j, 3 * n + i)[::-1]]
    solid(V, F, m)
    for y in (-1, 1):
        ring_of((c[0], y * 2.6, c[1]), (1, 0, 0), (0, 0, 1), r + 1.6, 1.9, brass()); [bolt((c[0] + cos(t) * (r + 2), y * 3.4, c[1] + sin(t) * (r + 2)), (0, y, 0), .7) for t in [i * pi / 4 for i in range(8)]]
        [box((36, y * 2.6, z), (60, 1.2, 5), m) for z in (12, 60, 112, 168)]; box((64, y * 2.8, 86), (7, 1.2, 20), brass()); rod((64, 0, 87), (64, y * 6.6, 87), 1.1, brass(), 10); pipe([(65, y * 6.6, 87), (58, y * 7, 87), (50, y * 6.6, 86.4)], 1.15, brass(), 10, (.1, 30))
    n = len(parts); disc_(r + .4, clear()); carry(n, frame3((c[0], 0, c[1]), (0, 1, 0), (-1, 0, 0)))
    for z in (20, 88, 156): rod((0, 0, z - 6), (0, 0, z + 6), 1.8, bare(), 10); box((8, -2.6, z), (15, .8, 5), bare())

def ink(n, w, h, draw, seed, tone=(206, 196, 164), name='Chart', k=.85): # paper that has been damp
    S = Image.new('RGB', (w, h), tone); draw(S, ImageDraw.Draw(S)); f = big(cloud(512, 1.5, seed=seed), (w, h)); return surface(name, picture(save(np.asarray(S, 'f') / 255 * (.80 + .22 * f[..., None]), name + '_c.jpg')), k=k)
hand_ = lambda s: ImageFont.truetype(str(ROOT / 'Art/genesis/fonts/BadScript-Regular.ttf'), s)
book_ = lambda s, b='': ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSerif{b}.ttf', s)
def chart(): # the company's sheet: soundings, depth lines, and a square left white, in which the captain has drawn the island himself
    def draw(S, d):
        w, h = S.size; r = random.Random(4); f = big(cloud(256, 2.1, seed=31), (w, h)); y, x = np.mgrid[0:h, 0:w]; cx, cy = 1210, 700; far = np.hypot(x - cx, y - cy) / 900; deep = far * .8 + f * .75; coast = ramp(np.hypot(x - 130, (y - 1330) * .8) / 1000 + f * .35, .52, .53)
        a = np.asarray(S, 'f').copy(); a = a * (1 - .07 * (deep < .9)[..., None] * np.array([1.6, .6, .1])) ; a = a * coast[..., None] + np.array([196, 172, 116]) * (1 - coast[..., None])
        for lv in (.55, .72, .9, 1.05, 1.2, 1.36): e = np.abs(deep - lv) < .0022; a[e] = (92, 110, 132)
        e = np.abs(coast - .5) < .3; a[e] = (60, 48, 36); S.paste(Image.fromarray(a.clip(0, 255).astype('u1')))
        for i in range(1, 8): d.line((60 + i * 241, 60, 60 + i * 241, h - 60), (150, 140, 120), 1); d.line((60, 60 + i * 162, w - 60, 60 + i * 162), (150, 140, 120), 1) if i < 8 else None
        for _ in range(330):
            u, v = r.uniform(90, w - 90), r.uniform(90, h - 90)
            if coast[int(v), int(u)] > .9: d.text((u, v), str(max(2, int(deep[int(v), int(u)] ** 3 * 46 + r.uniform(-2, 2)))), (72, 72, 76), book_(17), anchor='mm')
        for q in (26, 40, 52): d.rectangle((q, q, w - q, h - q), outline=(60, 52, 44), width=2)
        for i in range(0, w - 104, 40): d.rectangle((52 + i, 40, 72 + i, 52), fill=(60, 52, 44)); d.rectangle((52 + i, h - 52, 72 + i, h - 40), fill=(60, 52, 44))
        c = (1690, 1080); [d.ellipse((c[0] - q, c[1] - q, c[0] + q, c[1] + q), outline=(140, 70, 96), width=2) for q in (130, 122, 84)]; [d.line((c[0] + cos(t) * 122, c[1] + sin(t) * 122, c[0] + cos(t) * (104 if i % 3 == 0 else 113), c[1] + sin(t) * (104 if i % 3 == 0 else 113)), (140, 70, 96), 2) for i, t in enumerate([k * pi / 36 for k in range(72)])]; d.polygon([(c[0], c[1] - 118), (c[0] + 14, c[1]), (c[0], c[1] + 118), (c[0] - 14, c[1])], outline=(140, 70, 96)); d.text((c[0], c[1] - 146), 'N', (140, 70, 96), book_(30, '-Bold'), anchor='mm')
        d.text((1640, 150), 'DƏNİZ XƏRİTƏSİ', (60, 52, 44), book_(42, '-Bold'), anchor='mm'); d.text((1640, 204), 'Vərəq 17  •  Dərinliklər metrlə  •  1 : 50 000', (60, 52, 44), book_(22), anchor='mm')
        s = 250; d.rectangle((cx - s, cy - s, cx + s, cy + s), fill=(226, 220, 198), outline=(60, 52, 44), width=3); d.text((cx, cy + s - 24), 'MƏLUMAT YOXDUR', (110, 100, 88), book_(20), anchor='mm')
        pen, red, q = (58, 58, 62), (178, 28, 24), []   # his pencil: the shore gone over twice; then the red one
        for o in range(2): q = [(cx - 20 + cos(t) * (168 + 40 * noise.noise(Vector((cos(t) * 1.5, sin(t) * 1.5, 3)))) + r.uniform(-3, 3), cy - 40 + sin(t) * (118 + 60 * noise.noise(Vector((cos(t) * 1.6, sin(t) * 1.6, 9)))) + r.uniform(-3, 3)) for t in [k * pi / 40 + o * .2 for k in range(82)]]; d.line(q, pen, 4, 'curve')
        [d.line((cx - 60 + i * 13, cy - 80 + abs(i - 3) * 7, cx - 66 + i * 13, cy - 66 + abs(i - 3) * 7), pen, 3) for i in range(8)]; p = [(cx - 95 + i * 7, cy + 118 + r.uniform(-13, 11)) for i in range(26)]; d.line(p, pen, 4, 'curve'); d.line((cx - 100, cy + 142, cx + 92, cy + 136), pen, 3)
        t = Vector((cx + 108, cy + 24)); [d.ellipse((t.x - q_, t.y - q_ * .86, t.x + q_, t.y + q_ * .9), outline=red, width=6) for q_ in (30, 33)]; d.line((t.x + 32, t.y - 12, 1500, 500), red, 5); d.text((1510, 462), '«SAHİL 4»', red, hand_(94), anchor='lm', stroke_width=2, stroke_fill=red); d.line((1520, 522, 1925, 512), red, 6)
        d.line([(300, 330), (610, 420), (900, 560), (cx - 210, cy - 20)], pen, 3); [d.line((x_ - 9, y_ - 9, x_ + 9, y_ + 9), pen, 3) or d.line((x_ - 9, y_ + 9, x_ + 9, y_ - 9), pen, 3) or d.text((x_ + 14, y_ - 26), n_, pen, hand_(30), anchor='lm') for x_, y_, n_ in ((300, 330, '21:10'), (610, 420, '23:40'), (900, 560, '02:15'))]
    return once('chart', lambda: ink(0, 2048, 1417, draw, 21))
def log_(): # the captain's hand: short entries, each under its night; the last page breaks off
    def draw(S, d):
        r = random.Random(3); n = S.size[0] // 2
        for p in (0, 1):
            x = 80 + p * n; [d.line((x - 40, 150 + i * 46, x + n - 110, 150 + i * 46), (150, 160, 168), 2) for i in range(24)]; d.line((x + 74, 60, x + 74, 1260), (178, 96, 90), 2); y = 150
            for k, (t, l) in enumerate((('birinci gecə', 5), ('ikinci gecə', 4), ('üçüncü gecə', 6)) if not p else (('dördüncü gecə', 4), ('beşinci gecə', 5))):
                d.text((x + 92, y - 4), t, (40, 44, 78), hand_(44), anchor='ls'); y += 46
                for i in range(l):
                    u = x + 92; end = x + n - 130 - r.uniform(0, 60) if i < l - 1 else x + 92 + r.uniform(200, 380)
                    while u < end: m = r.randrange(3, 9); q = [(u + j * 9, y - 9 + r.uniform(-12, 8) - (13 if r.random() < .12 else 0)) for j in range(m * 2)]; d.line(q, (40, 44, 78), 3, 'curve'); u += m * 18 + 16
                    y += 46
                y += 46
        g = np.abs(np.arange(S.size[0]) - n)[None, :, None] / n; a = np.asarray(S, 'f') * (.68 + .32 * ramp(g, 0, .07)); S.paste(Image.fromarray(a.astype('u1')))
    return once('log', lambda: ink(0, 1800, 1300, draw, 8, (212, 204, 178), 'ShipLog'))
def dial(): # of the engine telegraph
    def draw(S, d):
        n = S.size[0]; c = n / 2; names = ('DAYAN', 'YAVAŞ', 'YARIM', 'TAM', '', 'TAM', 'YARIM', 'YAVAŞ')
        d.ellipse((6, 6, n - 6, n - 6), fill=(158, 142, 104), outline=(40, 34, 26), width=6); d.ellipse((c - 90, c - 90, c + 90, c + 90), fill=(60, 48, 30))
        for i, t in enumerate(names):
            a = -pi / 2 + i * pi / 4; b = a + pi / 8; d.line((c + cos(b) * 122, c + sin(b) * 122, c + cos(b) * (c - 8), c + sin(b) * (c - 8)), (40, 34, 26), 4); T_ = Image.new('RGBA', (190, 50)); ImageDraw.Draw(T_).text((95, 25), t, (150, 30, 22) if i > 4 else (24, 24, 24), book_(27, '-Bold'), anchor='mm'); T_ = T_.rotate(-math.degrees(a) - 90 + (180 if sin(a) > .1 else 0), expand=True, resample=Image.BICUBIC); S.paste(T_, (int(c + cos(a) * 190 - T_.size[0] / 2), int(c + sin(a) * 190 - T_.size[1] / 2)), T_)
    return once('dial', lambda: ink(0, 512, 512, draw, 5, (60, 50, 34), 'TelegraphDial', .6))
def disc_(r, mat, n=32): shape('disc', [(0, cos(2 * pi * i / n) * r, sin(2 * pi * i / n) * r) for i in range(n)], [tuple(range(n))], mat, [[(.5 + .5 * cos(2 * pi * i / n), .5 + .5 * sin(2 * pi * i / n)) for i in range(n)]])   # looks along +X

@piece('ShipBridge')
def f():
    w, ci, gi = white(), cream(), dado_(); hz = (Z + 101, Z + 183); sz = (Z + 105, Z + 179); zz = (Z, Z + H); mid = Z + 84
    # walls: a plate outside, a lining inside, green to the sill
    fh = [(y - 38, y + 38, *hz) for y in FRONT]; round_wall(1, (X1 - 3, X1), -W, W, fh, zz, w); round_wall(1, (X1 - 6, X1 - 3), -W + 6, W - 6, fh, (mid, Z + H), ci); round_wall(1, (X1 - 6, X1 - 3), -W + 6, W - 6, [], (Z, mid), gi)
    slab((X0, X0 + 3), (-W, W), zz, w, 250); slab((X0 + 3, X0 + 6), (-W + 6, W - 6), (mid, Z + H), ci, 250); slab((X0 + 3, X0 + 6), (-W + 6, W - 6), (Z, mid), gi, 250)
    for s in (-1, 1):
        sh = [(*DOOR, Z + 6, Z + 184)] + [(*q, *sz) for q in SIDE]; round_wall(0, sorted((s * (W - 3), s * W)), X0 + 3, X1 - 3, sh, zz, w); round_wall(0, sorted((s * (W - 6), s * (W - 3))), X0 + 6, X1 - 6, sh, (mid, Z + H), ci); round_wall(0, sorted((s * (W - 6), s * (W - 3))), X0 + 6, X1 - 6, [(*DOOR, Z + 6, Z + 184)], (Z, mid), gi); doorway(s)
        for i, (a, b) in enumerate(SIDE): light(frame3(((a + b) / 2, s * W, sum(sz) / 2), (0, s, 0), (-s, 0, 0)), b - a, sz[1] - sz[0], 5 if s > 0 and i == 0 else 0)
    for y in FRONT: light(frame3((X1, y, sum(hz) / 2), (1, 0, 0), (0, 1, 0)), 76, 82, {176: 9, -88: 12}.get(y, 0))
    slab((X0, X1), (-W, W), (Z - 2, Z + 1), lino(), 250); slab((X0 + 4, X1 - 4), (-W + 4, W - 4), (Z + H - 3, Z + H), ci, 250); slab((X0 - 23, X1 + 34), (-W - 30, W + 30), (Z + H, Z + H + 7), w, 250)
    [slab((X0 + 6, X1 - 6), (y - 3, y + 3), (Z + H - 14, Z + H - 3), ci, 250) for y in (-150, -50, 50, 150)]
    n = len(parts); ring_of((1.4, 0, 0), (0, 1, 0), (0, 0, 1), 17.6, 1.3, brass()); box((1.4, 0, -9), (1, 2, 17), brass()); turned((0, 0, 0), [(3, 0), (3, 4), (2, 5)], brass(), (1, 0, 0), 16); carry(n, T3(X1 - 3, 0, sum(hz) / 2 + 6))   # the pane that spins the spray off
    for y in (-176, 88): rod((X1 + 3, y, hz[1] + 6), (X1 + 4, y + 26, hz[0] + 26), .7, bare(), 6); box((X1 + 3, y + 26, hz[0] + 26), (1.4, 1.4, 34), bare(), (.3, 0, 0))
    # the door of the lee side has not moved for years
    n = len(parts); leaf_door(); carry(n, frame3((DOOR[0], -W + 3, Z + 6), (1, 0, 0), (0, 1, 0)) @ Matrix.Diagonal((1, -1, 1, 1))); [o.data.flip_normals() for o in parts[n:]]
    # wings and landing: the way from the stair to the door on the side of the land, a short wing on the other
    d = deck_(); chequer((X0, -1350), (W, 418), TOP, d); chequer((-1350, X1), (W, 326), TOP, d); chequer((-1252, X1), (-376, -W), TOP, d)
    fence([(X0 + 3, 272, TOP), (X0 + 3, 414, TOP), (-1354, 414, TOP)], w, gone=0); fence([(-1349, 322, TOP), (X1 - 3, 322, TOP), (X1 - 3, W + 4, TOP)], w, gone=0); fence([(X1 - 3, -W - 2, TOP), (X1 - 3, -372, TOP), (-1249, -372, TOP), (-1249, -W - 50, TOP)], w, gone=.05)
    for x in (X0 + 6, -1357): rod((x, 412, Z2), (x, 412, TOP - 6), 4, w, 10)
    for x in (-1290, -1150): rod((x, 250, TOP - 90), (x, 318, TOP - 7), 3, w, 8)
    for x in (-1240, -1140): rod((x, -250, TOP - 90), (x, -368, TOP - 7), 3, w, 8)
    # the boat deck, wider on this side; both stairs
    e = Z2 + .4; chequer((-1482, -972), (330, 420), e, d); chequer((-1068, -972), (190, 330), e, d); fence([(-1480, 328, e), (-1480, 416, e), (-975, 416, e), (-975, 194, e)], w, gone=0); fence([(-1070, 186, e), (-1070, -326, e)], w, gone=.1)
    for x in (-1470, -1330, -1190, -1050, -980): rod((x, 408, D - 14), (x, 408, e - 6), 4.4, w, 10)
    for x in (-1400, -1260, -1120): box((x, 372, e - 12), (6, 92, 11), w)
    low = deckz(-10.2) * 100 + 4; steps((-1018, -50, low), (0, 1, 0), e - low, 11, 24, 84, d); steps((-1110, 372, e), (-1, 0, 0), TOP - e, 11, 24, 84, d)
    # an orange knot on the rail where the second boat hung, and its rope, still new
    org = once('orange', lambda: flat('ClothOrange', (.62, .17, .03), .85)); k = Vector((-1592, 328, Z2 + 101)); lump(lambda q: k + Vector((q.x * 4.6, q.y * 4.4, q.z * 4.8)) * (1 + .3 * noise.noise(q * 2)), org, (18, 12))
    for s, l in ((-1, 25), (1, 19)): q = [k + Vector((s * (2 + 6 * t), 3 + 2 * sin(t * 5), -l * t)) for t in [i / 6 for i in range(7)]]; V = [p + Vector((a * (2 + 3 * i / 6), .5 * a * sin(i), 0)) for i, p in enumerate(q) for a in (-1, 1)]; F = [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(6)]; solid(V, F, org); solid([v - Vector((0, .15, 0)) for v in V], [g[::-1] for g in F], org)
    rope = once('rope', lambda: acg('Rope001', (1.1, 1.05, .95))); q = [(-1590, 444, Z2 + 204), (-1588, 446, Z2 + 120), (-1593, 443, Z2 + 40), (-1586, 440, Z2 - 40), (-1590, 441, Z2 - 92)]; pipe(path(*q, n=6), 1.7, rope, 10, (.5, 12)); [pipe([(-1590, 441, Z2 - 91), (-1590 + 5 * cos(a), 441 + 5 * sin(a), Z2 - 105)], .5, rope, 5, (.2, 10)) for a in (0, 2, 4)]
    # on the roof: rail, mast with its rake and light, a searchlight, stays
    z4 = Z + H + 7; [fence([(X0 - 14, s * 246, z4), (X1 + 24, s * 246, z4)], w, 90, gone=.2) for s in (-1, 1)]; m1 = (X0 + X1) / 2; y_, b = yard(), bare(); rod((m1, 0, z4), (m1 - 20, 0, z4 + 420), 8, y_, 14); rod((m1 - 14, -110, z4 + 290), (m1 - 14, 110, z4 + 290), 4, y_, 8); box((m1 + 20, 0, z4 + 205), (16, 150, 14), w, (0, 0, .5)); rod((m1 + 20, 0, z4 + 150), (m1 + 20, 0, z4 + 200), 5, w, 8); box((m1 + 6, 0, z4 + 150), (34, 10, 6), w)
    [rod((m1 - 18, 0, z4 + 400), (m1 + a, q, z4 + 2), .8, b, 4) for a, q in ((-150, 180), (-150, -180), (130, 200))]; turned((m1 + 90, 70, z4), [(9, 0), (7, 3), (6, 50)], w, n=14); turned((m1 + 72, 70, z4 + 68), [(8, 0), (21, 14), (22, 34), (20, 36)], w, (1, 0, 0), 24); n = len(parts); disc_(19, glass()); carry(n, T3(m1 + 108.4, 70, z4 + 68))
    for y in (-90, 130): turned((m1 + 40, y, z4), [(13, 0), (13, 22), (19, 23), (19, 27), (4, 34)], w, n=18)
    inside(); swatches()
    rest(-.15, 150, .05)
def T3(x, y, z): return Matrix.Translation((x * .01, y * .01, z * .01))
def inside():
    F = Z + 1; g, br, b = desk(), brass(), black_(); wd = 'Beam'
    # the console under the windows
    xb = X1 - 7; P = [(xb, 0), (xb, 98), (xb - 26, 98), (xb - 54, 86), (xb - 54, 10), (xb - 46, 10), (xb - 46, 0)]
    for y0, y1 in ((-212, -72), (-71, 71), (72, 212)):
        V = [(x, y, F + z) for y in (y0, y1) for x, z in P]; k = 7; solid(V, [tuple(range(k)), tuple(range(k, 2 * k))[::-1]] + [(i, k + i, k + (i + 1) % k, (i + 1) % k) for i in range(k)], g)
        for i in range(2 if y1 - y0 < 141 else 2): y = y0 + (y1 - y0) * (i + .5) / 2; box((xb - 54.4, y, F + 48), (1.2, (y1 - y0) / 2 - 8, 62), g); rod((xb - 57, y + 24, F + 50), (xb - 57, y + 24, F + 62), .8, b, 8)
    t = Vector((-12, 0, 28)).normalized(); at = lambda y, u=0: (xb - 40 + u * t.z * 1., y, F + 92 - u * t.x * 1.)   # on the slope
    face = lambda y, u=0: frame3(at(y, u), t, (0, -1, 0))
    for y, r_, tn in ((-196, 7, 2.2), (-176, 7, 1.1), (-156, 7, 2.8), (52, 6, .4), (34, 6, 1.9), (92, 7, 2.6), (194, 7, 2.), (176, 7, .9)): n = len(parts); gauge_(0, 0, 0, r_, tn, seal()); dialface(r_ - .7); carry(n, face(y))
    lampc = [once(f'lamp{i}', lambda c=c: flat(f'LampCap{i}', c, .3)) for i, c in enumerate(((.35, .02, .01), (.02, .22, .06), (.42, .24, .02)))]
    for i in range(9): n = len(parts); turned((0, 0, 0), [(1.5, 0), (1.5, .8), (1.1, 1.6), (.3, 2)], lampc[(i * 5 + i // 3) % 3], (1, 0, 0), 12); turned((0, 0, -6), [(1.7, 0), (1.7, .6)], b, (1, 0, 0), 12); rod((.4, 0, -6), (2.8, 0, -6 + (1.4 if i % 3 else -1.4)), .35, br, 6); carry(n, face(-132 + i * 6.5, 3))
    for i, y in enumerate((-162, -48, 60, 184)): n = len(parts); box((.2, 0, 0), (.4, 24, 4.4), br); carry(n, face(y, -11))
    # the compass in its rings between two iron balls, a voice pipe, a cup, his glasses, cigarettes nobody finished
    p = Vector((xb - 13, 0, F + 98)); turned(p, [(15, 0), (15, 2), (12, 4), (11.4, 6), (11.4, 9)], br, n=28); [rod(p + Vector((0, s * 15.5, 0)), p + Vector((0, s * 15.5, 17)), 1.3, br, 10) for s in (-1, 1)]; ring_of(p + Vector((0, 0, 16)), (1, 0, 0), (0, 1, 0), 14.4, 1., br); [rod(p + Vector((0, s * 11, 16)), p + Vector((0, s * 15.5, 16)), .8, br, 8) for s in (-1, 1)]
    turned(p + Vector((0, 0, 8)), [(4, 0), (8.5, 2), (11, 6), (11.4, 10), (10.6, 10.4), (10.4, 9)], br, n=28); n = len(parts); disc_(10.4, rose()); carry(n, frame3(p + Vector((0, 0, 17.2)), (0, 0, 1), (sin(.7), cos(.7), 0))); rod(p + Vector((0, 0, 17)), p + Vector((0, 0, 18.4)), .5, br, 8)   # an open bowl in its gimbals, the card in plain sight
    [turned(p + Vector((0, s * 24, 0)), [(4.6, 0), (4.6, 1.5), (2, 3), (2, 7)], b, n=16) and lump(lambda q, s=s: p + Vector((0, s * 24, 10)) + q * 5.4, rusty('LeverRed', (150, 28, 18), .30, 1024, .5) if s > 0 else green_(), (18, 12)) for s in (-1, 1)]
    pipe(elbow((xb - 8, 150, F + 60), (xb - 8, 150, F + 128), (xb - 26, 150, F + 128), 8), 2.4, br, 14, (.1, 60)); turned((xb - 26, 150, F + 128), [(2.6, 0), (3.2, 2), (5.6, 6), (5.2, 6.2)], br, (-1, 0, 0), 20); turned((xb - 13, 112, F + 98), [(3.9, 0), (4.1, .3), (4.1, 8.4), (3.8, 8.4), (3.8, .8), (.1, .8)], rusty('MugTin', (150, 150, 140), .28, 1024), n=20)
    put(middle(one('vintage_binocular', 5000), (.5, .5, 0)), (xb - 13, -110, F + 98), (0, 0, 1.2), 1.)
    # the wheel
    c = Vector((xb - 92, 0, F)); solid([c + Vector((x * a, y * a2, z)) for z, a, a2 in ((0, 19, 17), (96, 13, 13)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], QUADS, g); h = c + Vector((-24, 0, 92)); turned(c + Vector((-10, 0, 92)), [(9, 0), (9, 5), (5, 7), (5, 12), (8, 13), (8, 17), (3, 19)], br, (-1, 0, 0), 20); ww = wood(wd)
    pipe([h + Vector((0, cos(a) * 32, sin(a) * 32)) for a in [i * pi / 24 for i in range(49)]], 2.5, ww, 12, (.2, 100), flat_=1.); pipe([h + Vector((-2.4, cos(a) * 32, sin(a) * 32)) for a in [i * pi / 24 for i in range(49)]], .7, br, 6, (.1, 60))
    for i in range(8): a = i * pi / 4 + .21; u = Vector((0, cos(a), sin(a))); rod(h + u * 7, h + u * 31, 1.5, ww, 10); turned(h + u * 33, [(1.3, 0), (1.9, 4), (2.1, 8), (1.5, 12), (.6, 13)], ww, u, 12)
    slab((c.x - 78, c.x - 26), (-42, 42), (F, F + 4), once('grating', lambda: wood(wd)), 200)
    # the engine telegraph: left at "stop"
    q = Vector((xb - 82, -84, F)); turned(q, [(15, 0), (15, 2), (8, 6), (6, 14), (5.4, 84), (8, 90)], br, n=24); turned(q + Vector((8, 0, 106)), [(16, 0), (19, 1), (19, 15), (16, 16)], br, (-1, 0, 0), 32); n = len(parts); disc_(16.4, dial()); box((.6, 0, 2.6), (.5, 1.2, 9), b); box((.7, 0, 6), (.5, 2.6, 2.6), b, (pi / 4, 0, 0)); carry(n, frame3(q + Vector((-8.2, 0, 106)), (-1, 0, 0), (0, -1, 0))); [rod(q + Vector((0, s * 20, 106)), q + Vector((0, s * 21, 133)), 1.1, br, 8) or turned(q + Vector((0, s * 21, 131)), [(1.6, 0), (2.4, 2), (2.2, 6), (.8, 7)], ww, n=12) for s in (-1, 1)]
    # the radar: a grey stand and a rubber hood
    q = Vector((xb - 84, 112, F)); solid([q + Vector(v) for v in ((-24, -24, 0), (24, -24, 0), (24, 24, 0), (-24, 24, 0), (-24, -24, 88), (24, -24, 106), (24, 24, 106), (-24, 24, 88))], QUADS, g); up_ = Vector((-18, 0, 48)).normalized(); o = q + Vector((0, 0, 97)); turned(o, [(18, 0), (18, 2), (16.4, 2.6), (16.4, 1)], g, up_, 28); n = len(parts); [turned((0, 0, 0), [(.9, 0), (.6, .9)], b, (1, 0, 0), 8) and parts[-1].data.transform(T3(2, cos(a) * 17, sin(a) * 17)) for a in [i * pi / 4 for i in range(8)]]; carry(n, frame3(o, up_, (0, -1, 0)))
    n = len(parts); R_ = 32; prof = ((2, 15.2, 15.2, 2.), (7, 14.6, 14.4, 2.4), (12, 14.8, 12.8, 3.), (15, 15.4, 12.2, 3.4)); q_ = lambda i, h_, a, b_, e: (h_ + (1.8 * abs(cos(2 * pi * i / R_)) - (2.4 if sin(2 * pi * i / R_) < -.7 else 0) if h_ > 12 else 0) + .5 * noise.noise(Vector((i * .7, h_, 0))), math.copysign(abs(cos(2 * pi * i / R_)) ** (2 / e), cos(2 * pi * i / R_)) * a, math.copysign(abs(sin(2 * pi * i / R_)) ** (2 / e), sin(2 * pi * i / R_)) * b_)
    V = [q_(i, *p_) for p_ in prof for i in range(R_)] + [tuple(c_ * (1 if k_ == 0 else .93) for k_, c_ in enumerate(q_(i, *p_))) for p_ in prof[::-1] for i in range(R_)]; m_ = 8; solid(V, [(k_ * R_ + i, k_ * R_ + (i + 1) % R_, (k_ + 1) * R_ + (i + 1) % R_, (k_ + 1) * R_ + i) for k_ in range(m_ - 1) for i in range(R_)], once('hoodrubber', lambda: ph('rough_linen', (.17, .165, .155), .9))); parts[-1].data.polygons.foreach_set('use_smooth', [True] * len(parts[-1].data.polygons)); carry(n, frame3(o, up_, (0, -1, 0)))   # a low visor of cracked rubber, cut for a face
    n = len(parts); disc_(15, once('tube', lambda: flat('RadarTube', (.012, .02, .014), .12))); carry(n, frame3(o + up_ * 3.4, up_, (0, -1, 0))); [turned(q + Vector((-20, y, 89.5)), [(2, 0), (1.8, 2.6)], b, up_, 14) for y in (-15, -5, 5, 15)]
    # the chart table along the back wall
    x0, x1, y0, y1, h = X0 + 6.5, X0 + 84, -212, 62, 92; [board((x, y0, F + h - 1.8), (x, y1, F + h - 1.8), d - .3, 3.6, (0, 0, 1), wd, .5, .1) for x, d in widths(x0, x1, 19)]; slab((x0, x1 - 6), (y0 + 3, y1 - 3), (F + 8, F + h - 3.8), g, 250); slab((x0, x1 - 12), (y0 + 6, y1 - 6), (F, F + 8), b, 250); rod((x1 + 1.5, y0, F + h + 1.6), (x1 + 1.5, y1, F + h + 1.6), 1.2, br, 8); [rod((x1 + 1.5, y, F + h - 4), (x1 + 1.5, y, F + h + 1.6), .8, br, 6) for y in (-200, -110, -20, 50)]
    for col in range(2):
        for r in range(6): y = y0 + 3 + 67 + col * 134; z = F + 15 + r * 12.2; pull = 9 if (col, r) == (1, 4) else 0; box((x1 - 5.4 + pull, y, z), (1.6, 128, 10.8), g); [box((x1 - 4 + pull, y + e, z + 1), (1.6, 11, 3.6), br) for e in (-38, 38)]; (slab((x1 - 20, x1 - 6 + pull), (y - 60, y + 60), (z - 4, z + 3), once('paperback', lambda: flat('PaperOld', (.46, .40, .27), .9)), 250) if pull else None)
    top = F + h; leaf_((x0 + 40, -82, top + .7), 104, 72, .03, chart(), curl_=1.4, n=12); box((x0 + 40, -82, top + .25), (72, 104, .3), once('paperback', None), (0, 0, .03))
    pipe([(x0 + 30, -42, top + 1.6), (x0 + 24, -26, top + 1.6)], .42, once('redpencil', lambda: flat('RedPencil', (.45, .03, .02), .4)), 6, (.1, 30)); [turned((x0 + a, y, top + .8), [(3.6, 0), (3.6, 2.2), (2.6, 2.6)], br, n=20) for a, y in ((9, -126), (69, -122))]; pipe([(x0 + 52, -118, top + 1.2), (x0 + 60, -106, top + 13), (x0 + 66, -92, top + 1.2)], .35, br, 6, (.1, 30))
    c = Vector((x0 + 46, 18, top)); box(c + Vector((0, 0, .5)), (33, 46, .9), once('cover', lambda: flat('BookCover', (.055, .075, .07), .7)), (0, 0, -.05)); box(c + Vector((0, 0, 1.6)), (31, 44.4, 1.5), once('paperback', None), (0, 0, -.05)); leaf_(c + Vector((0, 0, 2.6)), 44.4, 31, -.05, log_(), curl_=1.5); pipe([c + Vector((14, -2, 3.3)), c + Vector((4, 10, 3.4))], .45, once('pen', lambda: flat('Pen', (.03, .05, .16), .3)), 8, (.1, 30))
    put(one('vintage_radio_transceiver', 15000, skip=('antenna',)), (x0 + 22, -176, top), (0, 0, pi / 2), 1.5)
    # over it a shelf of rolled charts and pilots, a clock that stopped, a lamp, a fire bell
    board((X0 + 20, -206, F + 158), (X0 + 20, -20, F + 158), 26, 2.6, (0, 0, 1), wd, .5, .1); board((X0 + 32, -206, F + 162), (X0 + 32, -20, F + 162), 5, 1.6, (1, 0, 0), wd, .3, 0); [box((X0 + 14, y, F + 150), (15, 2, 14), g) for y in (-190, -113, -36)]
    pap = once('paperback', None); [pipe([(X0 + 13 + (i % 3) * 7.4 + (3.7 if i > 2 else 0), -200, F + 163 + (i // 3) * 6.2), (X0 + 13 + (i % 3) * 7.4 + (3.7 if i > 2 else 0), -118 + rnd(-9, 6), F + 163 + (i // 3) * 6.2)], 3.4, pap, 12, (.2, 100)) for i in range(5)]
    y = -104
    for i in range(12): t_ = rnd(3, 6.4); hh = rnd(20, 27); lean = .22 if i == 11 else 0; box((X0 + 19, y + t_ / 2 + lean * 12, F + 159.4 + hh / 2), (17, t_ - .3, hh), once(f'spine{i % 4}', lambda i=i: flat(f'Spine{i % 4}', ((.05, .08, .13), (.16, .04, .03), (.06, .09, .06), (.14, .11, .07))[i % 4], .75)), (lean, 0, 0)); y += t_
    n = len(parts); turned((0, 0, 0), [(13, 0), (14, 1), (14, 5), (12.4, 6.4), (12, 5)], br, (1, 0, 0), 32); (disc_(12.6, oldface()), parts[-1].data.transform(T3(5.3, 0, 0))); [box((5.5, sin(a) * 10, cos(a) * 10), (.2, .5, 2 if i % 3 else 3), b, (-a, 0, 0)) for i, a in enumerate([k * pi / 6 for k in range(12)])]; [box((5.7, sin(a) * l / 2, cos(a) * l / 2), (.2, .8, l), b, (-a, 0, 0)) for a, l in ((2.35, 6), (.55, 9))]; carry(n, T3(X0 + 6, 28, F + 178))
    o = put(one('industrial_wall_lamp', 3000), (X0 + 6, -4, F + 190), (0, 0, pi / 2), .62); [setattr(m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', 0) or [m.node_tree.links.remove(l) for l in list(m.node_tree.links) if l.to_socket.name.startswith('Emission')] for m in o.data.materials]   # nobody feeds it any more
    for y in (-100, 100): turned((-1290, y, F + H - 4), [(13, 0), (13, 2.6), (10, 4), (10, 5)], g, (0, 0, -1), 24); lump(lambda q: Vector((-1290, y, F + H - 8)) + Vector((q.x * 9, q.y * 9, min(0, q.z) * 9)), once('milk', lambda: flat('LampMilk', (.44, .42, .36), .35)), (20, 12)); [pipe([(-1290 + cos(a) * 10.4 * sin(t), y + sin(a) * 10.4 * sin(t), F + H - 8 - 11 * cos(t)) for t in [i * pi / 10 for i in range(-5, 6)]], .3, bare(), 5, (.1, 30)) for a in (0, pi / 3, 2 * pi / 3)]
    for y, r in ((-206, 2.4), (-200, 1.5), (206, 2.)): rod((X0 + 8, y, F + H - 8), (X1 - 8, y, F + H - 8), r, ci_(), 10)
    pipe(elbow((-1240, 206, F + H - 8), (-1240, 206, F + H - 20), (-1240, 206, F + 186), 3), .9, b, 8, (.1, 60))
    # what fell: glass under the panes, papers, a line of dried sand by the sill
    r = random.Random(6); V, Fc = [], []
    for i in range(52): sx, sy = ((r.uniform(-1330, -1250), W - 10 - abs(r.gauss(0, 26))) if i < 34 else (X1 - 64 - abs(r.gauss(0, 14)), 176 + r.uniform(-36, 36))); a = r.uniform(0, 6.3); s_ = r.uniform(1.2, 6.5); k = len(V); V += [(sx + cos(a + q) * s_ * e, sy + sin(a + q) * s_ * e, F + .25) for q, e in ((0, 1), (2.2, .8), (3.9, .9))]; Fc.append((k, k + 1, k + 2))
    shape('glassfloor', V, Fc, clear(), [[(0, 0), (.4, 0), (.2, .4)]] * len(Fc)); note = once('note', lambda: ink(0, 512, 724, lambda S, d: [d.line((60, 80 + i * 34, 452 - random.Random(i).randrange(0, 150), 80 + i * 34), (96, 92, 92), 5) for i in range(17)], 17, (200, 190, 160), 'LooseSheet'))
    for x, y, a in ((-1352, 34, .6), (-1318, 74, 2.1), (-1376, 96, -.8), (-1300, -40, 1.2), (-1262, -150, .2)): leaf_((x, y, F + .3), 21, 29.7, a, note, curl_=2.2)
def ci_(): return cream()
def rose(): # a compass card
    def draw(S, d):
        S = S.size[0]; c = S / 2; d.ellipse((4, 4, S - 4, S - 4), outline=(40, 34, 28), width=5); F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', S // 9)
        for i in range(72): a = i * pi / 36; r0 = S * (.40 if i % 6 == 0 else .44); d.line((c + sin(a) * r0, c - cos(a) * r0, c + sin(a) * S * .48, c - cos(a) * S * .48), (40, 34, 28), 4 if i % 6 == 0 else 2)
        for i in range(8): a = i * pi / 4; l = S * (.27 if i % 2 == 0 else .18); e = S * .035; d.polygon([(c + sin(a) * l, c - cos(a) * l), (c + cos(a) * e, c + sin(a) * e), (c - cos(a) * e, c - sin(a) * e)], (120, 34, 24) if i == 0 else (40, 34, 28))
        [d.text((c + sin(a) * S * .335, c - cos(a) * S * .335), t, (40, 34, 28), F, anchor='mm') for t, a in (('N', 0), ('E', pi / 2), ('S', pi), ('W', -pi / 2))]
    return once('rose', lambda: ink(0, 512, 512, draw, 23, (176, 160, 122), 'CompassCard'))
def swatches(): # the small plain colours share one picture: a dozen fewer surfaces to draw
    names = ('RedPencil', 'Pen', 'Spine', 'LampCap', 'ClockFace', 'BookCover', 'PaperOld', 'LampMilk', 'Hollow', 'ClothOrange'); mine = [o for o in parts if len(o.data.materials) == 1 and any(n in o.data.materials[0].name for n in names)]; all_ = list(dict.fromkeys(o.data.materials[0] for o in mine)); a = np.zeros((128, 128, 3), 'f')
    for i, m in enumerate(all_): c = np.array(m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3]); a[i // 8 * 16:i // 8 * 16 + 16, i % 8 * 16:i % 8 * 16 + 16] = np.where(c < .0031, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    pal = surface('BridgeBits', picture(save(a, 'bridgebits_c.jpg', 97)), k=.7)
    for o in mine: i = all_.index(o.data.materials[0]); u = o.data.uv_layers.active.data; u.foreach_set('uv', [(i % 8 + .5) / 8, 1 - (i // 8 + .5) / 8] * len(u)); o.data.materials[0] = pal

@piece('ShipGangway')
def f(): # let down over the side on the land: a landing at the top of the bulwark, steps inside, a long flight that ends in the sand wherever that lies
    w, d = white(), deck_(); t = 550.; chequer((-957, -863), (434, 534), t, d, 5); [box((x, 484, t - 9), (6, 96, 8), w) for x in (-940, -880)]
    for x in (-940, -880): rod((x, 446, t - 78), (x, 526, t - 10), 3, w, 8)
    fence([(-954, 440, t), (-954, 530, t), (-866, 530, t)], w, gone=0)
    low = deckz(-9.1) * 100 + 4; k = (t - low) / 4
    for i in range(1, 4): box((-910, 434 - 24 * (4 - i) + 12, low + k * i - 1.5), (86, 27, 3), d); box((-910, 434 - 24 * (4 - i) - 1, low + k * i - .1), (84, 3, .8), bare())
    for s in (-1, 1): solid([(-910 + s * 44 + e, y, z) for e in (-1, 1) for y, z in ((356, low - 6), (380, low - 6), (438, t - 24), (438, t - 1), (418, t - 1))], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(i, 5 + i, 5 + (i + 1) % 5, (i + 1) % 5) for i in range(5)], w); rod((-910 + s * 45, 372, low + 6), (-910 + s * 45, 372, low + 100), 1.9, w, 6); pipe([(-910 + s * 45, 372, low + 100), (-910 + s * 45, 436, t + 92)], 2.3, w, 8, (.1, TILE)); rod((-910 + s * 45, 436, t), (-910 + s * 45, 436, t + 92), 1.9, w, 6)
    n = 25; run, rise = 24., 22.; steps((-863 + (n - 1) * run, 490, t - n * rise), (-1, 0, 0), n * rise, n, run, 80, d)
    for y in (446, 534): rod((-880, y, t + 90), (-560, y, t - 180), .8, bare(), 5)
    rest(-.15, 150, .05)

@piece('BridgeDoor')
def f(): leaf_door()
@piece('BridgeChair')
def f(): put(one('painted_wooden_chair_02'), (0, 0, 0), (0, 0, 0), .73)

def where(): # in Unreal's terms, relative to WreckStern
    R = Matrix.Translation((0, 0, -1.5)) @ Matrix.Rotation(.05, 4, 'Y') @ Matrix.Rotation(-.15, 4, 'X'); S = Matrix.Diagonal((1, -1, 1, 1))
    lean = CHAIR
    for name, M in (('BridgeDoor', T3(DOOR[0], W - 3, Z + 6)), ('BridgeChair', lean), ('the log, its middle', T3(X0 + 52.5, 18, Z + 95.6)), ('SAHIL 4 on the chart', T3(X0 + 33, -56, Z + 94)), ('hand through the window', T3(-1290, W, Z + 130)), ('before the door', T3(-1395, 290, TOP)), ('middle of the floor', T3(-1310, 0, Z + 1)), ('foot of the first stair', T3(-1018, -90, D)), ('foot of the gangway', T3(-263, 490, 0))):
        m = S @ R @ M @ S; x, y, z = (m.col[i].to_3d().normalized() for i in range(3)); p = math.atan2(x.z, math.hypot(x.x, x.y)); q = math.atan2(x.y, x.x); s = Vector((-sin(q), cos(q), 0)); r = math.atan2(z.dot(s), y.dot(s)); print(f'WW at {name}: ({", ".join(f"{v * 100:.1f}" for v in m.translation)}), pitch {math.degrees(p):.2f} yaw {math.degrees(q):.2f} roll {math.degrees(r):.2f}')
CHAIR = T3(-1379, 172, Z + 1) @ Matrix.Rotation(-.30, 4, 'X')
if __name__ == '__main__': run(('Ship', 'Bridge')); where()
