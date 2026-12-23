"""The filter house of the crew: the hut whose lever somebody once lifted, with the two drums the smoke went through behind it.
  python Art/blender/filterhouse.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
It stands where GenesisFilters.cpp puts the one built of the house's pieces: the origin is the middle of the floor, the door to +X, the floor's top at 0, the wall with
the lever at -X. The windows are alike on both sides, so it needs no mirrored twin. FilterHouseDoor has its origin where Door has it, (150, 0, 0) of the house, its hinge at
Y = -65 here (+65 in Unreal). FilterBox and FilterLever have theirs at the lever's hinge: (-128, 34, 64) here, (-128, -34, 64) in Unreal. Our own shapes under CC0 photographs.
X forward, Y left, Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from places import *
from island import rusty, Image, ImageDraw, ImageFont, QUADS
pieces.clear()

XB, XF, YS, EAVE, RIDGE, MID = -146., 134., 139., 272., 352., -7.      # inner faces; the eaves; the ridge and where it runs
stone_ = lambda: once('masonry', lambda: ph('castle_wall_slates', (1., .97, .92)))
lime, dado = (lambda: washed('Limewash', (206, 201, 184), .36)), (lambda: washed('Dado', (92, 116, 100), .17))
upper = lambda: washed('PlasterOld', (204, 196, 174), .13)
conc = lambda: once('concrete', lambda: ph('concrete_floor_02', (.82, .80, .76), .2))
zinc, dark, green_, ochre, red_ = (lambda: rusty('Zinc', (150, 154, 152), .30, 1024, .5)), (lambda: rusty('Bare', (58, 62, 62), .55, 1024)), (lambda: rusty('DoorGreen', (52, 84, 66), .34, 1024)), (lambda: rusty('Yellow', (196, 146, 34), .24, 1024)), (lambda: rusty('LeverRed', (150, 28, 18), .12, 1024, .4))
tin = lambda: rusty('RoofTin', (128, 126, 118), .62, 1024, .6)
def slab(x, y, z, mat, tile=600.): # a block between these limits; its picture runs on from one block to the next
    (x0, x1), (y0, y1), (z0, z1) = x, y, z; return solid([(a, b, c) for c in (z0, z1) for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], QUADS, mat, tile)
def round_wall(along, across, lo, hi, holes, z, mat): # a wall with openings. along: 0 it runs in X, 1 in Y; across: its two faces; holes: (from, to, foot, top)
    def put_(a, b, c, d):
        if b - a > .1 and d - c > .1: slab((a, b) if not along else across, across if not along else (a, b), (c, d), mat)
    at = lo
    for a, b, f, t in holes: put_(at, a, *z); put_(a, b, z[0], min(max(f, z[0]), z[1])); put_(a, b, min(max(t, z[0]), z[1]), z[1]); at = b
    put_(at, hi, *z)
def sign(name, w, h, words, back, ink, n=512, frame_=None): # an enamelled plate, chipped at its edges; its picture fills it
    def make():
        k = int(n * h / w); S = Image.new('RGB', (n, k), back); d = ImageDraw.Draw(S)
        if frame_: d.rectangle((n * .025, n * .025, n - n * .025, k - n * .025), outline=frame_, width=int(n * .012))
        for i, (t, s) in enumerate(words):
            F = lambda q: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', max(8, int(q * n))); s = min(s, s * n * .84 / max(1, F(s).getlength(t))); d.text((n / 2, k * (.09 + .82 * (sum(q for _, q in words[:i]) + words[i][1] / 2) / sum(q for _, q in words))), t, ink, F(s), anchor='mm')   # never wider than the plate
        a = np.asarray(S, 'f') / 255; f = big(cloud(512, 1.3, seed=len(name)), (n, k)); e = np.minimum(np.minimum(*np.meshgrid(np.minimum(np.arange(n), n - 1 - np.arange(n)) / n * 1.0, np.minimum(np.arange(k), k - 1 - np.arange(k)) / n * 1.0)), .08) / .08
        gone = ramp(f * .75 + (1 - e) * .33, .74, .80)[..., None]; r = np.asarray(Image.fromarray((photo('rusty_metal_05', 'Diffuse', n) * 255).astype('u1')).crop((0, 0, n, k)), 'f') / 255
        return surface(name, picture(save(a * (.80 + .2 * f[..., None]) * (1 - gone) + r * gone, name + '_c.jpg')), k=.45)
    return once(name, make)
def plate_x(x, y, z, w, h, mat, s=1, t=.5): # hangs on a wall that looks along s * X
    box((x - s * t / 2, y, z), (t, w, h), dark()); q = [(x + s * .06, y - s * w / 2, z - h / 2), (x + s * .06, y + s * w / 2, z - h / 2), (x + s * .06, y + s * w / 2, z + h / 2), (x + s * .06, y - s * w / 2, z + h / 2)]
    shape('sign', q, [(0, 1, 2, 3)], mat, [[(0, 0), (1, 0), (1, 1), (0, 1)]]); [bolt((x, y + a * (w / 2 - 2), z + b * (h / 2 - 2)), (s, 0, 0), .6) for a in (-1, 1) for b in (-1, 1)]
def wavy(o, u, v, L, W, mat, h=1.0, pitch_=7.6, seg=6, both=True): # corrugated sheet: from o, W wide along u (the waves), L long along v
    o, u, v = Vector(o), Vector(u).normalized(), Vector(v).normalized(); n = u.cross(v); m = round(W / pitch_ * seg); du, dv = rnd(0, 1), rnd(0, 1); bow = rnd(-.8, .8); V, F, uv = [], [], []
    for j in range(4):
        t = j / 3
        for i in range(m + 1): s = i / m * W; V.append(o + u * s + v * (t * L) + n * (h * sin(2 * pi * i / seg) + bow * sin(pi * t) + .5 * noise.noise(Vector((s * .03, t * 2, du * 9)))))
    for j in range(3):
        for i in range(m): a = j * (m + 1) + i; F.append((a, a + 1, a + m + 2, a + m + 1)); uv.append([(du + (i + p) / m * W / 250, dv + (j + q) / 3 * L / 250) for p, q in ((0, 0), (1, 0), (1, 1), (0, 1))])
    a = shape('sheet', V, F, mat, uv); a.data.polygons.foreach_set('use_smooth', [True] * len(F))
    if both: b = shape('under', [p - n * .15 for p in V], [f[::-1] for f in F], mat, [q[::-1] for q in uv]); b.data.polygons.foreach_set('use_smooth', [True] * len(F))
def duct(q, r, mat, n=20): return pipe(q, r, mat, n, (max(.2, 2 * pi * r / 250), 250))
def hoop(at, r, axis, mat, w=3.): turned(Vector(at) - Vector(axis) * w / 2, [(r, 0), (r + .9, .2), (r + .9, w - .2), (r, w)], mat, axis, 20)
def elbow(a, corner, b, r=28., n=6): # a way with one round corner
    a, c, b = Vector(a), Vector(corner), Vector(b); p, q = c + (a - c).normalized() * r, c + (b - c).normalized() * r; return [a] + [p * (1 - t) ** 2 + c * 2 * t * (1 - t) + q * t * t for t in [i / n for i in range(n + 1)]] + [b]
def gauge_(x, y, z, r=6., turn_=.6, face=None): # looks along +X
    turned((x, y, z), [(r, 0), (r + .5, .4), (r + .5, 2.6), (r - .5, 3)], dark(), (1, 0, 0), 24); turned((x + 3, y, z), [(r - .7, 0), (r - .7, .1)], face or white(), (1, 0, 0), 24)
    [box((x + 3.15, y + cos(a) * r * .72, z + sin(a) * r * .72), (.1, 1.1, .3), black_(), (a, 0, 0)) for a in [pi * 1.25 - i * pi * 1.5 / 8 for i in range(9)]]; box((x + 3.25, y + cos(turn_) * r * .3, z + sin(turn_) * r * .3), (.12, r * .75, .4), red_(), (turn_, 0, 0))
def cassette(at, turn=(0, 0, 0), dirty=True, s=40., t=12.): # a filter in its frame: folded cloth behind a wire
    n = len(parts); f = zinc()
    for a in (-1, 1): box((0, a * (s / 2 - 1), 0), (t, 2, s), f); box((0, 0, a * (s / 2 - 1)), (t, s - 4, 2), f)
    m = 13; V = [(x, -s / 2 + 2 + (s - 4) * i / (2 * m), z) for z in (-s / 2 + 2, s / 2 - 2) for i, x in enumerate([(-1) ** i * t * .34 for i in range(2 * m + 1)])]; k = 2 * m + 1; F = [(i, i + 1, k + i + 1, k + i) for i in range(2 * m)]
    cl = once('soot' if dirty else 'cloth', lambda: flat('ClothSoot' if dirty else 'ClothFilter', (.055, .05, .044) if dirty else (.36, .33, .27), .95)); solid(V, F, cl); solid([(x - .1, y, z) for x, y, z in V], [f_[::-1] for f_ in F], cl); [box((a * t * .42, 0, b * s * .22), (.4, s - 4, .4), dark()) for a in (-1, 1) for b in (-1, 1)]
    from mathutils import Euler
    M = Matrix.Translation(Vector(at) * .01) @ Euler(turn).to_matrix().to_4x4(); [o.data.transform(M) for o in parts[n:]]

@piece('FilterHouse')
def f():
    W0, W1 = XB - 20, XF + 18; Y1 = 156.; door = (-65, 65, 0, 226); win = (-46, 46, 100, 214); top = EAVE - 14
    # the foot goes 130 into the slope; a floor of concrete, a way of steel to the lever
    slab((W0 - 4, W1 + 4), (-Y1, Y1), (-130, -6), stone_(), 200.); slab((W0 - 5, W1 + 5), (-Y1 - .4, Y1 + .4), (-6.5, 0), conc(), 300.)
    for i in range(4): box((-78 + i * 60, 0, .5), (59, 74, 1.), dark()); [bolt((-78 + i * 60 + a * 26, b * 33, 1), (0, 0, 1), 1.) for a in (-1, 1) for b in (-1, 1)]
    slab((W1 + 5, W1 + 62), (-84, 84), (-130, -17), conc(), 300.); slab((W1 + 62, W1 + 100), (-84, 84), (-130, -34), conc(), 300.)
    # walls: lime over stones outside, oil paint to the height of the breast and old plaster inside
    round_wall(1, (XF + 2, W1), -Y1, Y1, [door], (0, top), lime()); round_wall(1, (W0, XB - 2), -Y1, Y1, [], (0, top), lime()); [round_wall(0, sorted((s * (YS + 2), s * Y1)), XB - 2, XF + 2, [win], (0, top), lime()) for s in (-1, 1)]
    for z, m in (((0, 112), dado()), ((112, top), upper())): round_wall(1, (XF, XF + 2), -YS - 2, YS + 2, [door], z, m); round_wall(1, (XB - 2, XB), -YS - 2, YS + 2, [], z, m); [round_wall(0, sorted((s * YS, s * (YS + 2))), XB, XF, [win], z, m) for s in (-1, 1)]
    for s in (-1, 1): [slab(a, sorted((s * YS, s * (YS - .25))), (110.6, 113.4), green_()) for a in ((XB, win[0] - 5), (win[1] + 5, XF))]
    slab((XB, XB + .25), (-YS, YS), (110.6, 113.4), green_()); [slab((XF - .25, XF), sorted((s * 74, s * YS)), (110.6, 113.4), green_()) for s in (-1, 1)]
    # the ring beam under the roof, the ends of the roof, lintels and sills
    for s in (-1, 1): slab((W0 - 2, W1 + 2), sorted((s * (YS + 1), s * (Y1 + .6))), (top, EAVE), conc(), 300.)
    slab((W0 - 2, XB), (-YS - 1, YS + 1), (top, EAVE), conc(), 300.); slab((XF, W1 + 2), (-YS - 1, YS + 1), (top, EAVE), conc(), 300.)
    for s in (-1, 1):
        a, b = sorted((s * (YS + 2), s * Y1)); V = [(x, y, z) for y in (a, b) for x, z in ((W0, EAVE), (W1, EAVE), (MID, RIDGE))]; solid(V, [(0, 1, 2), (5, 4, 3), (1, 0, 3, 4), (2, 1, 4, 5), (0, 2, 5, 3)], lime(), 600.)
        slab((win[0] - 14, win[1] + 14), sorted((s * (YS + 3), s * (Y1 + 1.2))), (win[3], win[3] + 15), conc(), 300.); slab((win[0] - 5, win[1] + 5), sorted((s * (YS - 3), s * (Y1 + 1.4))), (win[2] - 5, win[2]), conc(), 300.)
        y = s * (YS + 9)
        for x in (-44.5, 44.5): box((x, y, 157), (3, 5, 114), green_())
        for z in (101.5, 212.5, 176): box((0, y, z), (86, 5 if z != 176 else 3.4, 3), green_())
        for x in (-15, 15): box((x, y, 157), (2.4, 3.4, 110), green_())
        pane = once('pane', window_glass); q = [(-43, y, 102), (43, y, 102), (43, y, 211), (-43, y, 211)]; shape('pane', q[::s], [(0, 1, 2, 3)], pane, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
        [rod((x, s * (Y1 - 3), 100), (x, s * (Y1 - 3), 214), .8, dark(), 6) for x in range(-36, 37, 12)]; box((0, s * (Y1 - 3), 157), (90, 1, 3), dark())
    slab((XF - 1, W1 + 1.4), (-82, 82), (226, 246), conc(), 300.)
    for s in (-1, 1): box((W1 - 6, s * 66.5, 113), (17, 3, 226), green_())
    box((W1 - 6, 0, 227), (17, 136, 3), green_()); box((W1 - 9, 0, .8), (16, 130, 1.6), dark())
    # the roof: two rows of corrugated sheets a side, on boards and rafters
    for s, xe in ((-1, W0 - 17), (1, W1 + 17)):
        e = Vector((xe, 0, EAVE + 5 - 17 * (RIDGE - EAVE) / (W1 - MID))); r = Vector((MID, 0, RIDGE + 5)); way = (r - e).normalized(); L = (r - e).length; up_ = Vector((-way.z * (1 if way.x > 0 else -1), 0, abs(way.x))); u = Vector((0, 1, 0)) if way.cross(up_).y < 0 else Vector((0, -1, 0)); y0 = -159 * u.y
        for row, (a, b, lift_) in enumerate(((-2, L * .56, 0), (L * .5, L + 1, 1.7))):
            for i in range(4): wavy(e + way * (a + rnd(-2.5, 2.5) * (row == 0)) + up_ * (lift_ + .5 * (i % 2)) + Vector((0, y0 + u.y * i * 78.6, 0)), u, way, b - a, 83, tin() if (i + row * 2 + (s > 0)) % 5 else rusty('RoofPatch', (84, 104, 96), .42, 1024))
        n = 9; [board(e + way * ((i + .5) * L / n) + up_ * -3.2 + Vector((0, -155, 0)), e + way * ((i + .5) * L / n) + up_ * -3.2 + Vector((0, 155, 0)), L / n - .6, 2.4, up_, warp=.1) for i in range(n)]
        for y in (-128, -44, 44, 128): board(e + way * 5 + up_ * -10 + Vector((0, y, 0)), r + up_ * -10 + Vector((0, y, 0)), 8, 11, up_, 'Beam', .7, 0)
        for i in range(11): y = -150 + i * 30; [bolt(e + way * d + up_ * 1.2 + Vector((0, y, 0)), up_, .9) for d in (12, L * .53, L - 14)]
    for s in (-1, 1): box((MID + s * 9.5, 0, RIDGE + 4.6), (21, 320, .7), zinc(), (0, s * .40, 0))
    for y in (-44, 44): board((XB, y, EAVE - 6), (XF, y, EAVE - 6), 10, 13, (0, 0, 1), 'Beam', .8, 0)
    c = Vector((MID, 62, RIDGE - 6)); turned(c, [(17, 0), (17, 34), (18, 34.4), (18, 36)], zinc(), n=24); [box(c + Vector((cos(a) * 16, sin(a) * 16, 42)), (1, 3, 14), dark(), (0, 0, a)) for a in [i * pi / 3 for i in range(6)]]; turned(c + Vector((0, 0, 47)), [(1, -1), (27, -2), (27, -1), (20, 6), (3, 13), (1, 13)], zinc(), n=24)
    # over the door a little roof and a lamp in a cage; beside it the plate
    e = Vector((W1 + 56, 0, 243)); r = Vector((W1 + .5, 0, 262)); wavy(e + Vector((0, 92, 0)), (0, -1, 0), r - e, 59, 184, tin())
    for s in (-1, 1): p = Vector((W1, s * 84, 0)); rod(p + Vector((0, 0, 258)), p + Vector((54, 0, 239)), 1.6, dark(), 8); rod(p + Vector((0, 0, 212)), p + Vector((50, 0, 238)), 1.4, dark(), 8); box(p + Vector((.5, 0, 236)), (1, 6, 56), dark())
    rod((W1 + 54, -90, 238.5), (W1 + 54, 90, 238.5), 1.6, dark(), 8)
    p = Vector((W1, -104, 196)); box(p + Vector((1.5, 0, 0)), (3, 11, 15), dark()); turned(p + Vector((3, 0, 0)), [(5.4, 0), (5.4, 3), (4.6, 3.4)], dark(), (1, 0, 0), 16); o = turned(p + Vector((6.2, 0, 0)), [(4.2, 0), (4.4, 5), (3.6, 9), (1.6, 11), (.2, 11.5)], once('milk', lambda: flat('MilkGlass', (.55, .53, .46), .25)), (1, 0, 0), 16)
    for a in [i * pi / 3 for i in range(6)]: d = Vector((0, cos(a), sin(a))); pipe([p + d * 5.6 + Vector((6, 0, 0)), p + d * 5.8 + Vector((12, 0, 0)), p + d * 4 + Vector((17.5, 0, 0)), p + Vector((19.4, 0, 0))], .35, dark(), 5, (.1, 30))
    pipe(elbow(p + Vector((2, 0, 7)), p + Vector((2, 0, 54)), p + Vector((2, -46, 54)), 6), .9, zinc(), 8, (.1, 30)); plate_x(W1 + 1.6, 106, 172, 58, 25, sign('HouseSign', 58, 25, [('FİLTR EVİ', .145)], (34, 62, 92), (226, 220, 200), frame_=(226, 220, 200)))
    # inside: the duct under the roof, the box's rod to its flap, dials, the board for the letter
    a, z = 34, 226; duct([(XB - 22, 0, z), (XF - 70, 0, z)], 19, zinc()); duct(elbow((XF - 71, 0, z), (XF - 40, 0, z), (XF - 40, 0, EAVE + 34), 24), 19, zinc()); [hoop((x, 0, z), 19, (1, 0, 0), zinc()) for x in (-120, -60, 0, 61)]
    [pipe([Vector((x, s * 20.4, z)) if t == 0 else Vector((x, s * 20.4, EAVE + 1)) for t in (0, 1)], .7, dark(), 6, (.1, 30)) for x in (-90, 30) for s in (-1, 1)]; [pipe([Vector((x, 20.4 * cos(t), z + 20.4 * sin(t))) for t in [pi + pi * i / 12 for i in range(13)]], .8, dark(), 6, (.1, 30)) for x in (-90, 30)]
    turned((XB, 0, z), [(26, 0), (26, 2)], dark(), (1, 0, 0), 28); [bolt((XB + 2, 23 * cos(t), z + 23 * sin(t)), (1, 0, 0), 1.2) for t in [i * pi / 5 for i in range(10)]]
    box((XB + 6, 23, z), (5, 12, 5), dark()); turned((XB + 6, 28, z), [(6, -1.5), (6, 1.5)], ochre(), (1, 0, 0), 16); rod((XB + 6, a, z), (XB + 6, a, 96), 1.1, dark(), 8); rod((XB + 6, 27, z), (XB + 6, a + 1, z), 1.4, dark(), 8); [box((XB + 3, a, h), (6, 5, 3), zinc()) for h in (112, 196)]
    box((XB + 1, 86, 170), (2, 62, 30), green_()); [gauge_(XB + 2, 86 + i * 19, 172, 7, t) for i, t in ((-1, 2.6), (0, 2.2), (1, 3.4))]; [pipe(elbow((XB + 2, 86 + i * 19, 156), (XB + 2, 86 + i * 19, 146 - i * 3), (XB + 2, a + 6, 146 - i * 3), 4, 4), .5, copper(), 6, (.1, 30)) for i in (-1, 0, 1)]
    for y, d in widths(-78, -10, 17): board((XB + 8, y, 116), (XB + 8, y, 172), d - .3, 1.8, (1, 0, 0), warp=.05)
    for h in (120, 168): board((XB + 4, -78, h), (XB + 4, -10, h), 7, 6, (1, 0, 0), 'Beam', .4, 0)
    board((XB + 9.2, -80, 173), (XB + 9.2, -8, 173), 4, 3, (1, 0, 0), 'Beam', .4, 0); board((XB + 9.2, -80, 115), (XB + 9.2, -8, 115), 4, 3, (1, 0, 0), 'Beam', .4, 0)
    # along one wall clean and black filters in a rack, along the other a table; two filters thrown on the floor
    y0 = YS - 23
    for x in (-126, -38, 50): [box((x, y0 + s * 19, 44), (3, 3, 88), dark()) for s in (-1, 1)]
    for h in (3, 46, 88): [box((-38, y0 + s * 19, h), (179, 3, 3), dark()) for s in (-1, 1)]
    for k in range(2):
        for i, x in enumerate((-105, -61, -15, 29)):
            if (k, i) != (1, 2): cassette((x, y0 - 8, 25 + k * 43), (0, rnd(-.03, .03), -pi / 2 + rnd(-.05, .05)), dirty=(i + k) % 3 != 0)
    cassette((70, 112, 6.4), (0, pi / 2, .5)); cassette((92, 98, 20), (0, .32, 2.2))
    for y, d in widths(-YS + 3, -YS + 57, 18): board((-96, y, 75), (34, y, 75), d - .3, 3.4, (0, 0, 1), warp=.12)
    for x in (-88, 26): [board((x, y, 0), (x, y, 73), 7, 7, (1, 0, 0), 'Beam', .6, 0) for y in (-YS + 8, -YS + 52)]; board((x, -YS + 6, 66), (x, -YS + 54, 66), 9, 4, (1, 0, 0), 'Beam', .5, 0)
    board((-86, -YS + 53, 66), (24, -YS + 53, 66), 9, 3, (0, 1, 0), 'Beam', .5, 0); board((-86, -YS + 30, 14), (24, -YS + 30, 14), 9, 4, (0, 0, 1), 'Beam', .5, 0)
    # behind: a bed of concrete, two drums on legs, a header from the wall, a stack
    xd = W0 - 78; slab((xd - 60, W0 - 4), (-134, 134), (-130, -10), conc(), 300.); H = 262
    for s in (-1, 1):
        c = Vector((xd, s * 68, 0)); body = rusty('DrumGrey', (138, 142, 132), .36, 1024, .5); turned(c, [(7, 28), (7, 40), (44, 92), (47, 94), (47, 240), (44, 246), (24, 262), (15, 264), (15, 268)], body, n=36); [hoop(c + Vector((0, 0, h)), 47, (0, 0, 1), dark(), 4) for h in (98, 168, 236)]
        turned(c + Vector((0, 0, 24)), [(10, 0), (10, 5)], dark(), n=16); rod(c + Vector((-14, 0, 32)), c + Vector((14, 0, 32)), 1.3, ochre(), 8)
        for a in [pi / 4 + i * pi / 2 for i in range(4)]:
            p = c + Vector((cos(a) * 46, sin(a) * 46, 0)); box(p + Vector((0, 0, 52)), (7, 7, 124), dark(), (0, 0, a)); box(p + Vector((0, 0, -9.2)), (16, 16, 1.6), dark(), (0, 0, a)); q = c + Vector((cos(a + pi / 2) * 46, sin(a + pi / 2) * 46, 0)); rod(p + Vector((0, 0, 4)), q + Vector((0, 0, 76)), 1.2, dark(), 6)
        d = Vector((-1, 0, 0)); turned(c + Vector((-45, 0, 200)), [(17, 0), (17, 4), (19, 4), (19, 6), (4, 7)], body, d, 24); [bolt(c + Vector((-51, 17 * cos(t), 200 + 17 * sin(t))), d, 1.2) for t in [i * pi / 4 for i in range(8)]]; box(c + Vector((-54, 0, 200)), (3, 20, 3), ochre())
        duct(elbow(Vector((W0 - 32, 0, 226)), Vector((W0 - 32, s * 68, 226)), Vector((xd + 40, s * 68, 226)), 20), 15, zinc()); hoop((W0 - 32, s * 30, 226), 15, (0, 1, 0), zinc())
        duct(elbow(c + Vector((0, 0, 266)), Vector((xd, s * 68, 306)), Vector((xd, s * 8, 306)), 24), 14, zinc()); hoop(c + Vector((0, 0, 272)), 14, (0, 0, 1), dark()); plate_x(xd - 48.4, s * 68, 142, 22, 22, sign(f'Drum{s}', 22, 22, [('1' if s > 0 else '2', .7)], (196, 150, 40), (24, 22, 20)), -1)
    duct([(W0 + 4, 0, 226), (W0 - 48, 0, 226)], 19, zinc()); turned((W0, 0, 226), [(27, 0), (27, 2)], dark(), (-1, 0, 0), 28); hoop((W0 - 47, 0, 226), 19, (1, 0, 0), dark())
    turned((xd, 0, 288), [(17, 0), (17, 2), (17, 210), (16, 212)], rusty('Stack', (86, 78, 70), .7, 1024), n=28); [hoop((xd, 0, h), 17, (0, 0, 1), dark(), 3) for h in (292, 330, 400, 470)]; [box((xd + cos(a) * 15, sin(a) * 15, 506), (1, 3, 16), dark(), (0, 0, a)) for a in [i * pi / 2 for i in range(4)]]; turned((xd, 0, 512), [(1, -1), (26, -2), (26, -1), (2, 13)], zinc(), n=24)
    rod((xd, 0, -8), (xd, 0, 290), 5, dark(), 10); box((xd, 0, -9), (26, 26, 2), dark())
    for x in (-1, 1): rod((xd + x * 17, -119, -8), (xd + x * 17, -119, 292), 1.7, ochre(), 8); rod((xd + x * 17, -119, 262), (xd + x * 17, -104, 262), 1.4, ochre(), 6); rod((xd + x * 17, -119, 120), (xd + x * 17, -112, 120), 1.4, ochre(), 6)
    [rod((xd - 17, -119, h), (xd + 17, -119, h), 1.1, dark(), 6) for h in range(16, 290, 30)]
    pipe(elbow((W0 - 1.5, -120, EAVE - 2), (W0 - 9, -120, EAVE - 16), (W0 - 9, -120, 4), 6), 4, zinc(), 10); box((W0 - 9, 0, EAVE - 1), (11, 316, 1), zinc()); [box((W0 - 14.5 + k * 11, 0, EAVE + 4), (.8, 316, 10), zinc()) for k in (0, 1)]

@piece('FilterHouseDoor')
def f(): # a steel leaf on two straps, shut by a lock that wants the yellow key; it swings about Y = -65
    slab((-2, 1), (-63, 63), (2, 224), green_(), 250.); [box((2, y, 113), (2.4, 5, 221), green_()) for y in (-60.4, 60.4)]; [box((2, 0, z), (2.4, 121, 5), green_()) for z in (5, 90, 221)]; box((2, 0, 155), (1.4, 5, 126), green_())
    [bolt((1, y, z), (1, 0, 0), .8) for z in range(14, 220, 17) for y in (-56, 56)]
    for z in (38, 186): box((3.8, -36, z), (1.2, 52, 6), dark()); [bolt((4.4, y, z), (1, 0, 0), 1.2) for y in (-54, -36, -16)]; turned((3, -64, z - 5), [(2, 0), (2, 10)], dark(), n=12)
    box((3.6, 48, 106), (3.6, 13, 22), dark()); box((5.6, 48, 98), (.5, 6, 9), ochre()); turned((5.8, 48, 99), [(1., 0), (1., .1)], black_(), (1, 0, 0), 12); box((5.9, 48, 96.6), (.2, .7, 3.4), black_())
    pipe(path((4, 48, 111), (10, 48, 111), (11, 44, 111), (11, 32, 110), n=4), 1.1, dark(), 8, (.1, 30)); box((-2.8, 48, 106), (1.6, 11, 18), dark()); pipe(path((-3, 48, 111), (-9, 48, 111), (-10, 44, 111), (-10, 32, 110), n=4), 1.1, dark(), 8, (.1, 30))
    plate_x(3.4, 0, 166, 44, 22, sign('KeepOut', 44, 22, [('GİRİŞ', .12), ('QADAĞANDIR', .105)], (198, 190, 168), (140, 26, 18), frame_=(140, 26, 18)))
    for i in range(6): box((2.2, 0, 24 + i * 6), (1.6, 60, 4), green_(), (0, .55, 0))

@piece('FilterBox')
def f(): # the hinge of its lever is the origin; its back is 20 behind it. A slot in front, in which the arm goes down
    m = rusty('BoxIron', (74, 82, 78), .30, 1024); o = box((-15, 0, 0), (10, 34, 62), m); soften(o, .8); [box((-6, s * 11, 0), (12, 11.6, 60), m) for s in (-1, 1)]; [box((-7, 0, s * 28), (10, 11, 5), m) for s in (-1, 1)]
    [turned((0, s * 17, 0), [(6.4, 0), (6.4, 1.6), (4, 2), (4, 3.4), (2.6, 3.6)], dark(), (0, s, 0), 20) for s in (-1, 1)]; rod((0, -17, 0), (0, 17, 0), 2.2, steel(), 12)
    [bolt((0, y, z), (1, 0, 0), .9) for y in (-14.6, 14.6) for z in (-27, 27)]
    turned((-6, 0, 30.5), [(4.6, 0), (4.6, 1.6), (3.8, 1.8)], dark(), n=16); turned((-6, 0, 32), [(3.6, 0), (3.6, 4), (2.6, 6.6), (.3, 7.6)], once('lampred', lambda: flat('LampRed', (.32, .012, .008), .18)), n=16); [pipe([Vector((-6 + 4.4 * cos(a), 4.4 * sin(a), 32)), Vector((-6 + 4.4 * cos(a), 4.4 * sin(a), 38)), Vector((-6, 0, 41.4))], .25, dark(), 5, (.1, 30)) for a in (0, pi / 2, pi, -pi / 2)]
    plate_x(.6, 0, -40, 34, 13, sign('DoNotLower', 34, 13, [('ENDİRMƏYİN', .105)], (206, 158, 34), (26, 22, 18), frame_=(26, 22, 18))); [rod((-.2, s * 13, -30), (-.2, s * 13, -36), .7, dark(), 6) for s in (-1, 1)]
    rod((-14, 0, 31), (-14, 0, 36), 2, zinc(), 10); [box((-18, s * 19.5, z), (4, 6, 5), dark()) for s in (-1, 1) for z in (-20, 20)]

@piece('FilterLever')
def f(): # upright from its hinge; both hands go on the bar across its end
    red = red_()
    turned((0, -4.2, 0), [(6.2, 0), (6.6, .4), (6.6, 8), (6.2, 8.4)], red, (0, 1, 0), 24); [turned((0, s * 4.2, 0), [(3.6, 0), (3.6, 1), (2.4, 1.3)], steel(), (0, s, 0), 16) for s in (-1, 1)]
    o = solid([(x * k, y * j, z) for z, k, j in ((4, 3.4, 2.0), (76, 2.1, 1.5)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], QUADS, red); soften(o, .7)
    turned((0, -6, 80), [(3, 0), (3.3, .5), (3.3, 11.5), (3, 12)], red, (0, 1, 0), 18); rod((0, -17, 80), (0, 17, 80), 1.5, steel(), 12)
    for s in (-1, 1): turned((0, s * 6.4, 80), [(2.05, 0), (2.2, .5)] + [(2.2 + .14 * (i % 2), 1 + i * .9) for i in range(10)] + [(2.2, 10.2), (1.4, 11)], once('grip', lambda: flat('GripRubber', (.02, .02, .021), .62)), (0, s, 0), 18)

if __name__ == '__main__': run(('FilterHouse',))
