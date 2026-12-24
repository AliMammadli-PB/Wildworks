"""The small blue hut of the ice station: a sheet-metal box on legs, its corners held by riveted angle iron, its door shut, its windows frozen white, the snow blown up against its side.
  python Art/blender/iceshed.py      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_IceShed.glb, as found.py does.
It stands where the older one stood: the same foot, 370 x 250, its floor at 96, the origin on the ground in its middle, its long drift on the side of -Y. The door and its steps are at +X.
One cannot go in. Our own shapes under CC0 photographs. X forward, Y left, Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import icecabin as ic
from icecabin import *
from places import crust, snowcap, yellow_old
pieces.clear(); L, W, H, Z, CR = 370., 250., 250., 96., 16.; D = L / 2; N_ = 6
blue_ = lambda: rusty('Blue', (44, 84, 112), .24, 1024)
trim = lambda: rusty('BlueTrim', (58, 78, 92), .34, 1024)
ic.L, ic.D, ic.orange, ic.lining = L, D, blue_, lambda: once('dark', lambda: flat('Hollow', (.008, .008, .009), .9))

def frost(): # a pane frozen over from its edges: ferns of ice, darker where the glass still shows
    def make():
        n = 512; y, x = np.mgrid[0:n, 0:n].astype('f') / n * 2 - 1; edge = np.maximum(abs(x), abs(y)); f = big(cloud(256, 1.5, seed=3), n); fern = big(cloud(256, 1.25, seed=8), n)
        k = ramp(edge * 1.05 + f * .75 + fern * .22, .62, 1.42); k = .38 + .62 * k; ice = np.array([.70, .77, .82], 'f') * (.84 + .22 * fern[..., None]); glass_ = np.array([.045, .065, .075], 'f'); c = glass_ * (1 - k[..., None]) + ice * k[..., None]
        return surface('FrostPane', picture(save(c, 'frostpane_c.jpg')), None, picture(save(np.repeat((.16 + .6 * k)[..., None], 3, -1), 'frostpane_r.jpg'), data=True))
    return once('frostpane', make)
def rivet(at, out, r=1.1): turned(at, [(r, -.2), (r, .3), (r * .6, .8), (.05, .95)], trim(), out, 8)
def pane(at, turn, w=40., h=50., seed=0): # deep in its rubber: the wall's thickness shows round it. It looks to +X before it is turned
    n = len(parts); a, b = w / 2, h / 2
    for e in (-1, 1): soften(box((1.4, e * (a + 2.4), 0), (4.4, 5.6, h + 10.4), rubber()), 1.4); soften(box((1.4, 0, e * (b + 2.4)), (4.4, w + 1, 5.6), rubber()), 1.4)
    for e in (-1, 1): solid([(0, e * a, -b), (0, e * a, b), (-7, e * a, b), (-7, e * a, -b)], [(0, 1, 2, 3) if e < 0 else (3, 2, 1, 0)], trim(), 100); solid([(0, -a, e * b), (0, a, e * b), (-7, a, e * b), (-7, -a, e * b)], [(0, 1, 2, 3) if e > 0 else (3, 2, 1, 0)], trim(), 100)
    shape('pane', [(-5.4, -a, -b), (-5.4, a, -b), (-5.4, a, b), (-5.4, -a, b)], [(0, 1, 2, 3)], frost(), [[[(0, 0), (1, 0), (1, 1), (0, 1)][(q * (1 if seed % 2 else -1) + seed) % 4] for q in range(4)]]); r = random.Random(seed); k = 12; V, F = [], []
    for i in range(k + 1): # snow lying in the lower edge
        y = -a + w * i / k; q = (3.4 + 3.6 * abs(2 * i / k - 1) ** 2) * r.uniform(.75, 1.2); V += [(-5.3, y, -b + q), (-2.4, y, -b + q * .62), (.4, y, -b - .1)]
    for i in range(k): j = 3 * i; F += [(j, j + 1, j + 4, j + 3), (j + 1, j + 2, j + 5, j + 4)]
    o = shape('sillsnow', V, F, crust(), [[(V[q][1] / 60, V[q][2] / 60) for q in f_] for f_ in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); carry(n, Matrix.Translation(Vector(at) * .01) @ Matrix.Rotation(turn, 4, 'Z'))
def corner_iron(): # angle iron down the four upright edges and round the ends, with its rivets
    for sx in (-1, 1):
        for sy in (-1, 1):
            z0, z1 = Z + CR - 2, Z + H - CR + 2; soften(box((sx * (D + .9), sy * (W / 2 - 4.6), (z0 + z1) / 2), (1.4, 11, z1 - z0), trim()), .5); soften(box((sx * (D - 4.4), sy * (W / 2 + .9), (z0 + z1) / 2), (12, 1.4, z1 - z0), trim()), .5)
            for i in range(10): z = z0 + 9 + i * (z1 - z0 - 18) / 9; rivet((sx * (D + 1.6), sy * (W / 2 - 5), z), (sx, 0, 0)); rivet((sx * (D - 5), sy * (W / 2 + 1.6), z), (0, sy, 0))
        for z in (Z + 5.5, Z + H - 5.5): soften(box((sx * (D + .9), 0, z), (1.4, W - 2 * CR + 6, 11), trim()), .5); [rivet((sx * (D + 1.6), -W / 2 + 26 + i * 22, z), (sx, 0, 0)) for i in range(10)]
def door():
    x = D + .4; m = rusty('BlueDoor', (70, 92, 104), .22, 1024)
    for s in (-1, 1): soften(box((x + 1, s * 46.5, Z + 104), (9, 6, 202), rubber()), 1.6)
    soften(box((x + 1, 0, Z + 206), (9, 99, 6), rubber()), 1.6); box((x + 2, 0, Z + 4), (12, 92, 3), bare())
    for y0, y1, z0, z1 in ((-43, -20, 6, 203), (20, 43, 6, 203), (-20, 20, 6, 129), (-20, 20, 179, 203)): slab((x - 3, x + 1), (y0, y1), (Z + z0, Z + z1), m, 250)
    for z in (24, 64, 104): soften(box((x + 1.6, 0, Z + z), (2, 74, 5.4), m), .8)      # pressed ribs
    pane((x + 1, 0, Z + 154), 0, seed=5); pipe([(x + 1, 33, Z + 84), (x + 7, 33, Z + 86), (x + 7, 33, Z + 122), (x + 1, 33, Z + 124)], 1.5, bare(), 10, (.1, 60)); soften(box((x + 1.8, 33, Z + 104), (1.6, 7, 52), bare()), .5)
    for z in (30, 104, 178): rod((x + 4, -44.5, Z + z - 9), (x + 4, -44.5, Z + z + 9), 2.2, bare(), 12); soften(box((x + 2.4, -36, Z + z), (1.6, 17, 7), bare()), .5); [rivet((x + 3.2, -40 + i * 8, Z + z), (1, 0, 0), .9) for i in range(2)]
    # landing, rails, four steps
    box((D + 48, 0, Z - 2), (90, 124, 4), bare()); [rod((D + 88, s * 58, -40), (D + 88, s * 58, Z + 102), 2.4, yellow_old(), 10) for s in (-1, 1)]; [rod((D + 6, s * 58, h), (D + 88, s * 58, h), 1.8, yellow_old(), 10) for s in (-1, 1) for h in (Z + 54, Z + 102)]
    for i in range(4): box((D + 106 + i * 25, 0, Z - 22 - i * 22), (26, 88, 3), bare())
    for s in (-1, 1): box((D + 143, s * 46, Z - 48), (math.hypot(110, 96) + 14, 3, 16), bare(), (0, .72, 0))
    for i, (x0, w, z, h) in enumerate(((D + 48, 86, Z, 5.), (D + 106, 24, Z - 20.5, 4.), (D + 131, 24, Z - 42.5, 5.), (D + 156, 24, Z - 64.5, 6.))): # snow that has settled on them, thicker against the door
        n, m_ = 14, 20; V = []
        for a in range(n + 1):
            for b in range(m_ + 1): u, v = a / n * 2 - 1, b / m_ * 2 - 1; X, Y = x0 + u * w / 2, v * (56 if i == 0 else 41) + 2; e = max(0, 1 - abs(u) ** 6) * max(0, 1 - abs(v) ** 5); lean_ = (1.35 - .7 * u if i == 0 else 1.15 - .5 * u) * (1 - .35 * v); V.append((X, Y, z + h * e * lean_ * (1 + .8 * noise.noise(Vector((X / 24, Y / 24, i)))) - .8 * (e < .02)))
        F = [(a * (m_ + 1) + b, (a + 1) * (m_ + 1) + b, (a + 1) * (m_ + 1) + b + 1, a * (m_ + 1) + b + 1) for a in range(n) for b in range(m_)]; o = shape('stepsnow', V, F, crust(), [[(V[k][0] / 200, V[k][1] / 200) for k in f_] for f_ in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
def drift(): # the wind comes from -X-Y: snow leans on that side of the hut, is scoured out round the legs and runs away to nothing over the ground
    nx, ny = 104, 66; V = []; q = lambda x, y, s, k: noise.noise(Vector((x / s, y / s, k)))
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx * 2 - 1, j / ny * 2 - 1; x, y = -40 + 470 * u, -150 + 300 * v; r = math.hypot(u, v) if abs(u) + abs(v) > 0 else 0; k = max(abs(u), abs(v)); x, y = -40 + 470 * u * (k / r if r else 1), -150 + 300 * v * (k / r if r else 1)   # the square made round
            a = math.atan2(v, u); reach = .80 + .17 * noise.noise(Vector((cos(a) * 1.5, sin(a) * 1.5, 3))) + .08 * noise.noise(Vector((cos(a) * 5, sin(a) * 5, 6))); t = min(1, k / reach); wall = math.exp(-((y + 128) / 84) ** 2) if y < -128 else math.exp(-((y + 128) / 62) ** 2)
            long = max(0, 1 - (abs(u + .1) / (reach + .1)) ** 2.6) ** 1.6; h = 84 * wall * (.80 + .16 * sin(x / 62 + 1) + .55 * q(x, y, 130, 1)) * long * (1.15 - .4 * u) * (1 - t ** 6) + 25 * (1 + q(x, y, 150, 4)) * (1 - t * t) ** 1.7; along = (x * .8 + y * .5) / 34 + 1.6 * q(x, y, 90, 7); rip = along % 1.; h += (3.4 * (rip / .7 if rip < .7 else (1 - rip) / .3) + 3 * q(x, y, 26, 9)) * float(ramp(h, 4, 30))
            V.append((x, y, h - 2.5 * float(ramp(t, .82, 1)) - 14 * float(ramp(k, reach, reach + .12))))
    F = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]; F = [f_ for f_ in F if max(V[k][2] for k in f_) > -9]
    used = sorted({k for f_ in F for k in f_}); at = {k: i for i, k in enumerate(used)}; V = [V[k] for k in used]; F = [tuple(at[k] for k in f_) for f_ in F]; o = shape('drift', V, F, crust(), [[(V[k][0] / 200, V[k][1] / 200) for k in f_] for f_ in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))

@piece('IceShed')
def f():
    ic.corners(); ic.end(-D, -D + 8, False); ic.end(D - 8, D, True)
    for s in (1, -1):
        spots = [-D + (i + .5) * L / N_ for i in range(N_) if i % 2 == (1 if s > 0 else 0)]; a, b = sorted((s * (W / 2 - 4), s * W / 2)); ic.round_wall(0, (a, b), -D + .6, D - .6, [(x - 20, x + 20, Z + 129, Z + 179) for x in spots], (Z + CR, Z + H - CR), blue_())
        for x in spots: pane((x, s * W / 2, Z + 154), s * pi / 2, seed=int(x) + s)
        for i in range(1, N_): x = -D + i * L / N_; soften(box((x, s * (W / 2 + 1.2), Z + H / 2), (9, 2.6, H - 2 * CR + 8), blue_()), .8); [rivet((x + e * 7, s * W / 2 + s * .2, Z + 28 + q * 38), (0, s, 0), .9) for q in range(6) for e in (-1, 1)]
        soften(box((0, s * (W / 2 + .8), Z + CR + 3), (L - 4, 1.6, 9), trim()), .5)
    [box((-D + i * L / N_, 0, Z + H + 1), (9, W - 2 * CR + 4, 2.6), blue_()) for i in range(1, N_)]; corner_iron(); door()
    for x in (-L * .4, 0, L * .4):
        for s in (-1, 1): rod((x, s * 96, -40), (x, s * 88, Z + 1), 6, bare(), 12); turned((x, s * 96, -3), [(24, 0), (24, 4), (9, 7)], bare(), n=18)
        rod((x, -96, 8), (x, 88, Z - 6), 2.4, bare(), 8)
    [box((0, s * 88, Z - 8), (L - 30, 10, 18), bare()) for s in (-1, 1)]
    rim, _ = snowcap(D + 1, W / 2 + 1, Z + H, 7., 17.); r = random.Random(5); ice = once('icicle', lambda: flat('Icicle', (.62, .74, .80), .08))
    for i in range(46): # icicles under the lee edge, in groups
        p, d, back, h = rim(r.choice((.10, .14, .19, .27, .33)) + r.gauss(0, .013))
        if back > 4 or p.x > D - 20 and abs(p.y) < 60: continue
        l = r.uniform(5, 26) * r.random() + 4; a = Vector((p.x, p.y, Z + H - 8)) - d * 2; pipe([a, a + Vector((0, 0, -l * .5)), a + Vector((r.uniform(-.6, .6), 0, -l))], lambda t, l=l: (1 + l * .035) * (1 - t) ** .7 + .12, ice, 7, (.1, 60), lumps=.12)
    drift()
if __name__ == '__main__': run(('IceShed',))
