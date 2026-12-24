"""The storage chest: as wide as three belts, with a mouth in each long side that a belt really runs into.
  blender -b -P Art/blender/chest.py      after Tools/fetch_polyhaven.py and fetch_ambientcg.py; writes Art/genesis/found/GX_Chest.glb and its icon.
Our own shape; planks, iron and rope are CC0 photographs. X forward, Y left, Z up, centimetres; 0 is the ground.
The game's ports count on these: outside X -68..68, Y -106..106; mouths at X -68 and 68, Y -98..98, Z 44..100; a belt goes in 14 (its top at 62, its frame down to 47), so the first 16 stay empty."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from power import *
from house import board, nail, widths, wood, WOOD, P1, P2
from island import ramp, cloud, save
pieces.clear()

WOOD['Chest'] = ('weathered_brown_planks', True, P1, 200, (1.10, .93, .76), .30)
WOOD['ChestBeam'] = ('brown_planks_03', False, P2, 200, (.74, .60, .48), .10)
WOOD['ChestDark'] = ('weathered_brown_planks', True, P1, 200, (.16, .14, .12), .5)
X, Y, LOW, HIGH, W = 68., 106., 44., 100., 98.
forged = lambda: rusty('Forged', (66, 64, 62), .34, 1024, .55)
def flap_(): # belt rubber cut in strips: grey, scuffed by what has passed, dust in its pores
    def make():
        n = 512; a, g, h = cloud(n, 1.5, seed=3), cloud(n, 1.2, (.35, 3.), 8), cloud(n, .5, seed=5); t = ramp(a * .5 + g * .6, .42, .95)[..., None]; c = np.array([.17, .168, .165], 'f') * (.75 + .5 * h[..., None]); c = c * (1 - .6 * t) + np.array([.40, .345, .28], 'f') * .6 * t
        return surface('FlapRubber', picture(save(c, 'flaprubber_c.jpg')), picture(SRC / 'rough_linen/rough_linen_nor_gl.jpg', data=True), picture(save(np.repeat(.70 + .25 * t, 3, -1), 'flaprubber_r.jpg'), data=True), bump=.35)
    return once('flap', make)
def vault(x): return 109.5 + 14.4 * (1 - (x / 67.) ** 2)   # the outer skin of the lid

def strap(line, across, w, t=.8, gap=17.): # a band of iron that follows a line; line: (point, the way it faces). Rivets along its middle
    a = Vector(across).normalized(); V, F = [], []
    for p, n in line: p, n = Vector(p), Vector(n).normalized(); V += [p - a * w / 2, p - a * (w / 2 - .25) + n * t, p + a * (w / 2 - .25) + n * t, p + a * w / 2]
    for i in range(len(line) - 1): k = 4 * i; F += [(k + j, k + j + 1, k + j + 5, k + j + 4) for j in range(3)]
    e = 4 * (len(line) - 1); F += [(3, 2, 1, 0), (e, e + 1, e + 2, e + 3)]; o = solid_(V, F, forged()); me = o.data; bm = __import__('bmesh').new(); bm.from_mesh(me); __import__('bmesh').ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    run_ = 0.; at = gap * .4
    for (p, n), (q, m) in zip(line, line[1:]):
        p, q = Vector(p), Vector(q); L = (q - p).length
        while at < run_ + L: s = (at - run_) / L; f = Vector(n).lerp(Vector(m), s).normalized(); c = p.lerp(q, s) + f * t; turned(c - f * .2, [(1.25, 0), (1.15, .5), (.7, .85), (.1, .95)], forged(), f, 9); at += gap
        run_ += L

@piece('Chest')
def f():
    b, k, d = 'Chest', 'ChestBeam', 'ChestDark'
    # runners, their feet in the ground: on a slope the lower ones still reach it
    for sx in (-1, 1):
        board((sx * 52, -103, 4.5), (sx * 52, 103, 4.5), 14, 9, (0, 0, 1), k, .9, 0)
        for y in (-92, 0, 92): board((sx * 52, y, -25), (sx * 52, y, 1), 12, 12, (0, 1, 0), k, .8, 0)
    # the four corner posts, a floor, a dark wall down the middle: whoever looks in sees only darkness
    for sx in (-1, 1):
        for sy in (-1, 1): board((sx * 61.5, sy * 101.7, 7), (sx * 61.5, sy * 101.7, 108.5), 11.5, 7.2, (0, sy, 0), k, .7, 0)
    for x, q in widths(-64, 64, 21): board((x, -98, 39.6), (x, 98, 39.6), q - .4, 3, (0, 0, 1), d, .3, .1)
    for x in (-24, 24): [board((x, -98, z), (x, 98, z), q - .3, 3, (1, 0, 0), d, .3, .1) for z, q in widths(41, 101, 20)]
    for x, q in widths(-62, 62, 21): board((x, -98, 102.6), (x, 98, 102.6), q - .3, 3, (0, 0, 1), d, .3, .1)
    # long sides: two planks under the mouth, a lintel over it; a worn iron lip where the belts go in
    for sx in (-1, 1):
        for z, q in ((16.2, 18.2), (34.0, 17.4)): board((sx * 65., -98.5, z), (sx * 65., 98.5, z), q, 3.8, (sx, 0, 0), b, .5, .2); [nail((sx * 67., sy * (94 - r_), z + e), (sx, 0, 0), .8) for sy in (-1, 1) for r_ in (0,) for e in (-5, 5)]
        board((sx * 64.6, -98.5, 103.2), (sx * 64.6, 98.5, 103.2), 6.4, 5.2, (sx, 0, 0), k, .6, 0)
        strap([((sx * 58, 0, 42.9), (0, 0, 1)), ((sx * 66.6, 0, 42.9), (.5 * sx, 0, 1)), ((sx * 67.1, 0, 42.2), (sx, 0, .5)), ((sx * 67.1, 0, 37.5), (sx, 0, 0))], (0, 1, 0), 196, .8, 99.); [turned((sx * 67.7, y, 39.8), [(1., 0), (.9, .3), (.4, .55)], forged(), (sx, 0, 0), 9) for y in range(-92, 93, 23)]
        for y in (-32, 32): strap([((sx * 66.9, y, 7.5), (sx, 0, 0)), ((sx * 66.9, y, 37), (sx, 0, 0))], (0, 1, 0), 6., .8, 11.)
        # strips of old belt rubber hang before the darkness; each has its own bend, some are torn short
        rod((sx * 50.4, -98, 99.4), (sx * 50.4, 98, 99.4), 1.1, bare(), 8); n = 22; r = random.Random(7 + sx)
        for i in range(n):
            y = -98 + 196 * (i + .5) / n; w = 196 / n / 2 + .55; off = .55 * (i % 2); foot = 46.2 + r.uniform(0, 2.6) + (r.uniform(6, 15) if r.random() < .14 else 0); bend, tw = r.uniform(-1.6, .6), r.uniform(-.9, .9); Vs = []; m = 7
            for j in range(m + 1): # t: 0 at the rail, 1 at its lower end
                t = j / m; z = 100 + (foot - 100) * t; x = 49.6 - off + bend * t * t + .5 * sin(3 * t + i)
                for e in (-1, 1): Vs.append((sx * (x + e * tw * t), y + e * w * (1 - .05 * t), z + (e * r.uniform(-1.2, 1.2) if j == m else 0)))
            back = [(p[0] - sx * .5, p[1], p[2]) for p in Vs]; N = len(Vs); F = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(m)]; F = F if sx < 0 else [q[::-1] for q in F]; G = [tuple(N + v for v in q[::-1]) for q in F]; solid_(Vs + back, F + G + [(2 * m, 2 * m + 1, N + 2 * m + 1, N + 2 * m)], flap_()).data.polygons.foreach_set('use_smooth', [True] * (2 * m + 1))
    # the short ends: planks, two ledges, a rope to lift it by
    for sy in (-1, 1):
        for z, q in widths(7, 108, 20): board((-56, sy * 102.2, z), (56, sy * 102.2, z), q - .4, 3.8, (0, sy, 0), b, .5, .25); [nail((e * 51, sy * 104.2, z + g), (0, sy, 0), .8) for e in (-1, 1) for g in (-4.5, 4.5)]
        for x in (-26, 26): turned((x, sy * 103.9, 80), [(4.2, 0), (4., .7), (2.4, 1.2), (2.2, 1.9)], forged(), (0, sy, 0), 14)
        q = [(-26, sy * 104.2, 80), (-24.5, sy * 105.2, 74), (-14, sy * 105., 63.5), (0, sy * 104.9, 60.5), (14, sy * 105., 63.5), (24.5, sy * 105.2, 74), (26, sy * 104.2, 80)]; pipe(path(*q, n=6), 1.35, once('rope', lambda: acg('Rope001', (.92, .84, .70), .3)), 9, (.5, 9)); [lump(lambda v, x=x: Vector((x, sy * 104.4, 80)) + Vector((v.x * 2.6, v.y * 1.5, v.z * 2.8)) * (1 + .15 * noise.noise(v * 3)), once('rope', None), (14, 9), tile=1.) for x in (-26, 26)]
    # iron round the corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z0, z1 in ((7.5, 26), (88, 107)):
                V = [(sx * 48, sy * 105.2, z0), (sx * 67.2, sy * 105.2, z0), (sx * 67.2, sy * 98.4, z0)]; h = z1 - z0; line = [(Vector(V[0]) + Vector((0, 0, h / 2)), (0, sy, 0)), (Vector(V[1]) + Vector((-sx * .4, 0, h / 2)), (sx * .4, sy, 0)), (Vector(V[1]) + Vector((0, -sy * .4, h / 2)), (sx, sy * .4, 0)), (Vector(V[2]) + Vector((0, 0, h / 2)), (sx, 0, 0))]; strap(line, (0, 0, 1), h, .7, 400.)
                [turned((sx * x, sy * 105.8, z), [(1.1, 0), (1., .35), (.4, .6)], forged(), (0, sy, 0), 9) for x in (51, 62) for z in (z0 + 4, z1 - 4)]; [turned((sx * 67.8, sy * 101.6, z), [(1.1, 0), (1., .1), (.4, .2)], forged(), (sx, 0, 0), 9) for z in (z0 + 4, z1 - 4)]
    # the lid: staves over a low arch, a rim, ends cut to the curve; it is heavy and shut
    n = 7; c = [-67 + 134 * i / n for i in range(n + 1)]
    for x0, x1 in zip(c, c[1:]):
        p, q = Vector((x0, 0, vault(x0))), Vector((x1, 0, vault(x1))); u = (q - p).normalized(); up_ = Vector((-u.z, 0, u.x)); m = (p + q) / 2 - up_ * 1.8; board(m + Vector((0, -105, 0)), m + Vector((0, 105, 0)), (q - p).length + .3, 3.6, up_, b, .55, .12)
    for sx in (-1, 1): board((sx * 65.5, -105, 108.3), (sx * 65.5, 105, 108.3), 3.7, 3.6, (sx, 0, 0), k, .5, 0)
    for sy in (-1, 1):
        top = [(x, vault(x) - 1.) for x in [-65 + 130 * i / 14 for i in range(15)]]; V = [(x, sy * y, z) for y in (100., 104.6) for x, z in [(-65, 107.6)] + top + [(65, 107.6)]]; K = 17; F = [tuple(range(K)), tuple(range(K, 2 * K))[::-1]] + [(i, K + i, K + (i + 1) % K, (i + 1) % K) for i in range(K)]; F = F if sy > 0 else [q[::-1] for q in F]; shape('cheek', V, F, wood(k), [[(.30 + (V[i][2] - 100) / 200, V[i][0] / 200) for i in q] for q in F])
    arc = [-66.6 + 133.2 * i / 14 for i in range(15)]; norm = lambda x: (2 * 14.4 * x / 67 ** 2, 0, 1)
    for y in (-101.5, -36, 36, 101.5): strap([((-67.35, y, 104.5), (-1, 0, 0)), ((-67.35, y, 109.6), (-1, 0, .3))] + [((x, y, vault(x) + .35), norm(x)) for x in arc] + [((67.35, y, 109.6), (1, 0, .3)), ((67.35, y, 104.5), (1, 0, 0))], (0, 1, 0), 7., .8, 21.)
    # a hasp and a peg on either long side, short enough to stay off the mouth
    for sx in (-1, 1): strap([((sx * 58., 0, vault(58) + .4), (sx * .4, 0, 1)), ((sx * 66.6, 0, 110.4), (sx * .5, 0, 1)), ((sx * 67.35, 0, 109.6), (sx, 0, .3)), ((sx * 67.35, 0, 100.8), (sx, 0, 0))], (0, 1, 0), 9, .7, 7.)

if __name__ == '__main__': run(())
