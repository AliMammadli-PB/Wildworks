"""The island of Wildworks as numbers: land, sea, biomes, rivers, places. Plain Python (numpy, scipy, numba), no Unreal.
    python3 island_shape.py <folder>
writes  island_height.r16   4033 x 4033, uint16 little-endian, row by row from the north-west corner: 32768 is Z = 0, 128 steps a metre
        island_biome.png    the same grid, one byte a metre: the index in BIOMES
        island_wet.png      0..255, how wet the ground is (river banks, fen, lake shore)
        island_snow.png     0..255, how much snow lies
        island_places.json  every place, bed, river (all in cm, Unreal's axes: X east, Y south)
        island_map.png      a picture of it for people
X is east, +Y is south, the origin is Fir Vale's own. Everything below is in metres."""
import json, sys
from pathlib import Path
import numpy as np
from numba import njit
from scipy import ndimage as nd

SIZE, SEA, VALE, VALE_HALF = 4033, -14.0, (60., 120.), 260.
BIOMES = ['Sea', 'Beach', 'FirVale', 'OldWood', 'Fen', 'PineMeadow', 'Heath', 'DryLand', 'Mountain', 'Snow']
STEP = 2                                    # the land is shaped on a 2 m grid, then drawn at 1 m
N = (SIZE - 1) // STEP + 1
ax = (np.arange(N) - N // 2) * float(STEP)
X, Y = np.meshgrid(ax, ax)
rng = np.random.default_rng(2087)


def noise(size, seed, x=None, y=None, octaves=1, keep=.5):
    """Smooth noise, about -1 to 1, with hills `size` metres across."""
    x, y = (X if x is None else x), (Y if y is None else y)
    out, amp, total = np.zeros_like(x), 1., 0.
    for o in range(octaves):
        g = np.random.default_rng(seed * 31 + o); s = size / 2 ** o
        n = int(6200 / s) + 8; grid = g.uniform(-1, 1, (n, n))
        c = np.stack([(y + 3100) / s + 2, (x + 3100) / s + 2])
        out += amp * nd.map_coordinates(grid, c, order=3, mode='nearest'); total += amp * amp; amp *= keep
    return out / total ** .5 * 1.45


def ease(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def far(x, y): return np.hypot(X - x, Y - y)
def bump(x, y, reach, inner=0.): return 1 - ease((far(x, y) - reach * inner) / (reach * (1 - inner)))


def along(points, w=0):
    """Distance to a line through points, and how far along it (0..1) the nearest place is."""
    p = np.array(points, float); best = np.full(X.shape, 1e9); at = np.zeros(X.shape)
    lens = np.hypot(*np.diff(p, axis=0).T); done = 0
    for a, b, l in zip(p, p[1:], lens):
        t = np.clip(((X - a[0]) * (b[0] - a[0]) + (Y - a[1]) * (b[1] - a[1])) / l ** 2, 0, 1)
        d = np.hypot(X - a[0] - t * (b[0] - a[0]), Y - a[1] - t * (b[1] - a[1]))
        m = d < best; best[m] = d[m]; at[m] = ((done + t * l) / lens.sum())[m]; done += l
    return best, at


def curve(points, n=14):
    """The same way, rounded (Catmull-Rom)."""
    p = np.array([points[0], *points, points[-1]], float); out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [p[-1]])


# ---------------------------------------------------------------- where things are (metres)
WRECK = (-905, 395)
RIVERS = {   # way, water level at the start and the end, half width at the start and the end
    'Vale River': (curve([(-275, 143), (-370, 190), (-470, 170), (-560, 250), (-660, 235), (-750, 320), (-835, 345), (-1050, 352)]), -2.6, SEA, 2.2, 8),
    'Glass Brook': (curve([(-930, -560), (-1010, -470), (-1130, -450), (-1210, -350), (-1330, -330), (-1500, -310), (-1640, -300)]), 7., SEA, 3, 6),
    'Snow Beck': (curve([(235, -690), (330, -590), (300, -510), (420, -400), (560, -330), (600, -200), (730, -120), (860, -150), (1010, -60), (1180, -90), (1330, -20), (1560, 0)]), None, SEA, 1.6, 7),
}
LAKES = {'Glass Lake': (-850, -640, 150, 7.0, 9.0), 'Tarn': (215, -720, 60, None, 6.0), 'Fen Pool': (-430, 960, 90, -12.6, 2.2)}   # x, y, reach, water level, depth
FLATS = [   # level ground to build on: x, y, reach. Its height is the mean of the land that was there.
    ('Lake meadow', -600, -400, 150), ('Heath shelf', 700, 210, 150), ('Dry pan', 1050, 640, 180), ('South terrace', 180, 850, 130),
    ('Snow shelf', -330, -800, 105), ('Fen bank', -640, 760, 110), ('Beach terrace', -760, 480, 85), ('High camp', 560, -640, 80)]


def shape():
    warp = 90
    wx, wy = X + warp * noise(520, 1, octaves=2), Y + warp * noise(520, 2, octaves=2)
    qx, qy = X + 110 * noise(300, 31, octaves=3), Y + 110 * noise(300, 32, octaves=3)
    bay = lambda x, y, reach, inner: 1 - ease((np.hypot(qx - x, qy - y) - reach * inner) / (reach * (1 - inner)))
    ang, r = np.arctan2(wy + 40, wx + 60), np.hypot(wx + 60, (wy + 40) * 1.04)
    rim = 1560 + 120 * np.cos(ang * 2 - .5) + 70 * np.cos(ang * 3 + 1.1) + 60 * np.sin(ang * 5 + .7)
    shore = rim - r                                         # metres inland, about; below zero at sea
    shore -= 950 * bay(-1330, 350, 600, .2)                # Wreck Bay
    shore -= 520 * bay(-330, 1560, 500, .2)                 # the fen's lagoon mouth
    shore -= 560 * bay(1560, -120, 470, .15) + 420 * bay(-250, -1620, 420, .1) + 380 * bay(900, 1330, 380, .1)                 # the beck's bay
    shore += 90 * noise(260, 3, octaves=4)
    islet = 165 - far(-1560, 1330) + 26 * noise(80, 4, octaves=3)   # Lamp Rock
    shore = np.maximum(shore, islet)
    # height of the land by itself
    roll = noise(420, 5, octaves=5)
    fine = noise(130, 6, octaves=4)
    ridge = np.clip(1 - np.abs(noise(330, 7, wx, wy, octaves=5, keep=.52)), 0, 1)
    h = SEA + 16 * ease(shore / 260) + (13 * roll + 15 * ease((ridge - .7) / .25)) * ease((shore - 60) / 300) + 1.6 * fine * ease(shore / 200)
    d, t = along([(-640, -960), (-330, -1000), (40, -960), (330, -930), (640, -860)])
    top = 185 + 80 * np.exp(-((t - .52) / .17) ** 2) + 38 * np.exp(-((t - .1) / .12) ** 2) + 16 * np.exp(-((t - .82) / .1) ** 2)
    mass = np.clip(1 - (d + 70 * noise(260, 33, octaves=3)) / 640, 0, 1)
    h += top * (.5 * mass ** 1.6 + .5 * mass ** 1.9 * (.25 + .95 * ridge ** 1.5)) * ease((shore + 10) / 380) + 24 * mass * roll * ease(shore / 300)
    heath = ease((X - 330) / 260) * ease((520 - np.abs(Y - 40)) / 260)
    h += heath * (11 + 9 * roll + 13 * ease((ridge - .72) / .2)) * ease(shore / 260)
    south = bump(230, 980, 620, .2); h += south * (15 + 20 * ridge ** 2) * ease(shore / 170)
    dry = bay(1080, 620, 660, .4)
    n = noise(250, 9, wx, wy, octaves=4)
    mesa = ease((n - .18) / .13) * 26 + ease((n - .55) / .1) * 20                        # tables of rock with steps
    h += dry * (4 + mesa + 3 * fine) * ease(shore / 200)
    fen = bay(-480, 900, 500, .55); h = h * (1 - fen) + fen * np.where(shore > 0, -11.6 + 1.5 * roll + 1.1 * fine, h)
    west = bump(-560, -480, 520, .3); h = h * (1 - .45 * west) + .45 * west * (12 + 4 * roll)
    low = SEA + (2.5 + 7.5 * ease((shore - 40) / 260)) * (1 - fen) - 1.2 * fen                          # no accidental seas inland
    h = np.where(shore > 0, low + np.logaddexp(0, (h - low) / 3) * 3 - 2.08 * np.exp(-np.abs(h - low) / 4), h)
    h = np.where(shore > 0, h, SEA - 34 * ease(-shore / 420) - 1.2 * ease(-shore / 30) + .8 * fine * ease(-shore / 200))
    h += np.where((shore > 0) & (islet > -5), 15 * ease(islet / 90) , 0)
    # beaches: a gentle foot to the west and south-east, cliffs elsewhere
    soft = np.clip(bump(-1000, 420, 620, .4) + bump(1150, 1150, 520, .3) + bump(-480, 1150, 560, .4) + bump(1300, -150, 420, .3), 0, 1)
    foot = SEA + np.clip(shore, 0, 400) * .045
    h = np.where(shore > 0, h * (1 - soft) + soft * np.minimum(h, foot + 14 * ease((shore - 60) / 200)), h)
    cliff = (1 - soft) * ease(shore / 14) * (5 + 9 * ease(.5 + noise(300, 11))) * (1 - ease(shore / 240)) * (1 - fen)
    return h + np.where(shore > 0, cliff, 0), shore, soft, dict(heath=heath, south=south, dry=dry, fen=fen, west=west, mass=mass)


@njit(cache=True)
def rain(h, hard, drops, seed):
    """Drops of water run down, take soil where they run fast and leave it where they slow: gullies, fans, soft valley floors."""
    np.random.seed(seed); n = h.shape[0]
    for _ in range(drops):
        x, y = np.random.uniform(2, n - 3), np.random.uniform(2, n - 3); dx = dy = 0.; v = 1.; w = 1.; load = 0.
        for _ in range(70):
            i, j = int(x), int(y); u, q = x - i, y - j
            if i < 2 or j < 2 or i > n - 4 or j > n - 4: break
            a, b, c, d = h[j, i], h[j, i + 1], h[j + 1, i], h[j + 1, i + 1]
            gx = (b - a) * (1 - q) + (d - c) * q; gy = (c - a) * (1 - u) + (d - b) * u
            here = a * (1 - u) * (1 - q) + b * u * (1 - q) + c * (1 - u) * q + d * u * q
            if here < -13.5: break
            dx = dx * .25 - gx * .75; dy = dy * .25 - gy * .75; l = (dx * dx + dy * dy) ** .5
            if l < 1e-6: break
            dx /= l; dy /= l; x += dx; y += dy
            i2, j2 = int(x), int(y); u2, q2 = x - i2, y - j2
            new = h[j2, i2] * (1 - u2) * (1 - q2) + h[j2, i2 + 1] * u2 * (1 - q2) + h[j2 + 1, i2] * (1 - u2) * q2 + h[j2 + 1, i2 + 1] * u2 * q2
            fall = here - new; can = max(fall, .02) * v * w * 5
            if load > can or fall < 0:
                put = min(load, -fall) if fall < 0 else (load - can) * .3
                load -= put
                h[j, i] += put * (1 - u) * (1 - q); h[j, i + 1] += put * u * (1 - q); h[j + 1, i] += put * (1 - u) * q; h[j + 1, i + 1] += put * u * q
            else:
                take = min((can - load) * .22 * hard[j, i], fall)
                load += take
                for dj in range(-1, 3):
                    for di in range(-1, 3): h[j + dj, i + di] -= take / 16
            v = min(8., max(.2, (v * v + fall * 3)) ** .5); w *= .975


def talus(h, steep, rounds):
    """Ground steeper than `steep` (a rise in metres over a cell) slides down."""
    for _ in range(rounds):
        move = np.zeros_like(h)
        for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            d = h - np.roll(h, s, a); m = np.clip(d - steep, 0, None) * .2; move -= m; move += np.roll(m, -s, a)
        h = h + move
    return h


TRAILS = [[(-420, -520), (-300, -600), (-230, -690), (-300, -780)],                                                    # to the snow shelf
          [(-300, -780), (-180, -830), (-60, -800), (68, -752)]]                                                       # from there to the titanium


def climb(h, start):
    """The easiest way on foot from a place to the highest point of the main mountain: it winds where the ground is steep."""
    import heapq
    k = 3; g = nd.gaussian_filter(h, 1.5)[::k, ::k]; m = g.shape[0]; cell = STEP * k
    at = lambda x, y: (int((y + 2016) / cell), int((x + 2016) / cell))
    top = np.unravel_index(np.where(far(20, -960)[::k, ::k] < 300, g, -99).argmax(), g.shape); first = at(*start)
    cost = {first: 0.}; came = {}; heap = [(0., first)]; ways = [(a, b) for a in range(-2, 3) for b in range(-2, 3) if (a or b) and not (abs(a) == 2 and abs(b) in (0, 2)) and not (abs(b) == 2 and a == 0)]
    while heap:
        c, p = heapq.heappop(heap)
        if p == top: break
        if c > cost[p]: continue
        for a, b in ways:
            q = (p[0] + a, p[1] + b)
            if not (0 <= q[0] < m and 0 <= q[1] < m) or g[q] < SEA: continue
            l = cell * (a * a + b * b) ** .5; n = c + l * (1 + (abs(g[q] - g[p]) / l / .36) ** 4)
            if n < cost.get(q, 1e18): cost[q] = n; came[q] = p; heapq.heappush(heap, (n, q))
    way = [top]
    while way[-1] != first: way.append(came[way[-1]])
    return np.array([(j * cell - 2016., i * cell - 2016.) for i, j in reversed(way)])


def trails(h):
    """Ways a person can climb: a shoulder three metres wide with no step steeper than about 30 degrees, cut into the slope or built out from it."""
    for way in [climb(h, (330, -560))] + TRAILS:
        p = way if len(way) > 9 else curve(way, 30); seg = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; s = np.arange(0, seg[-1], 2.)
        # zigzag, so that the climb is spread over a longer way
        px, py = np.interp(s, seg, p[:, 0]), np.interp(s, seg, p[:, 1]); tx, ty = np.gradient(px), np.gradient(py); l = np.hypot(tx, ty)
        sway = (26 if len(way) < 9 else 0) * np.sin(s / 17.) * np.sin(np.pi * s / s[-1]); px, py = px - ty / l * sway, py + tx / l * sway
        z = nd.map_coordinates(h, [(py + 2016) / STEP, (px + 2016) / STEP], order=1); run = np.hypot(np.gradient(px), np.gradient(py))
        z = nd.gaussian_filter1d(z, 5, mode='nearest')
        for _ in range(4):
            for i in range(1, len(z)): z[i] = np.clip(z[i], z[i - 1] - .5 * run[i], z[i - 1] + .5 * run[i])
            for i in range(len(z) - 2, -1, -1): z[i] = np.clip(z[i], z[i + 1] - .5 * run[i], z[i + 1] + .5 * run[i])
        mask = np.ones(h.shape, bool); zz = np.zeros(h.shape); j, i = np.round((py + 2016) / STEP).astype(int), np.round((px + 2016) / STEP).astype(int)
        mask[j, i] = False; zz[j, i] = z
        d, (a, b) = nd.distance_transform_edt(mask, sampling=STEP, return_indices=True); near = nd.gaussian_filter(np.where(d < 60, zz[a, b], h), .8)
        print(f'  trail {seg[-1]:.0f} m, from {z[0]:.0f} to {z[-1]:.0f} m')
        f = 1 - ease((d - 3) / 10); h[:] = h * (1 - f) + f * near


def build():
    h, shore, soft, w = shape()
    hard = np.clip(.5 + .7 * w['mass'] + .3 * w['south'] - .3 * w['fen'], .15, 1.2)
    before = h.copy()
    rain(h, hard, 1500000, 11)
    h = before + np.clip(nd.gaussian_filter(h - before, .8), -14, 9)
    h = talus(h, 2.3 + 1.6 * w['dry'] + 1.2 * w['mass'], 30)
    h = np.where(h > 130, 130 + 105 * np.tanh((h - 130) / 130), h)                         # the landscape's own ceiling is 256 m
    trails(h)
    edgy = 1 + .2 * noise(130, 22, octaves=2)
    for _, x, y, reach in FLATS:
        z = min(max(h[far(x, y) < reach].mean(), SEA + 3), 78.); f = 1 - ease((far(x, y) * edgy - reach) / (reach * 1.5))
        h = h * (1 - f) + f * (z + .35 * noise(60, 21) + .03 * (h - z))
    x, y, reach, _, depth = LAKES['Tarn']; ring = np.abs(far(x, y) - reach * 1.3) < 15
    pools = {}; LAKES['Tarn'] = (x, y, reach, round(float(np.percentile(h[ring], 25)), 1), depth)
    p, _, down, thin, wide = RIVERS['Snow Beck']; RIVERS['Snow Beck'] = (p, LAKES['Tarn'][3], down, thin, wide)
    for name, (x, y, reach, level, depth) in LAKES.items():
        edge = reach * (1 + .22 * noise(110, 23)) - far(x, y)
        pools[name] = edge; bowl = level - depth * ease(edge / (reach * .55)) - .4
        lip = np.maximum(h, level + .5)                     # water does not run out over the side
        h = np.where(edge > 0, np.minimum(h, bowl), np.where(edge > -60, h + (lip - h) * ease(1 + edge / 60) * (h < lip), h))
    wet = np.zeros_like(h); water = np.full_like(h, np.nan)
    # Fir Vale: level, the real ground is laid over it. Then the river leaves it.
    square = np.maximum(np.abs(X - VALE[0]), np.abs(Y - VALE[1])) - VALE_HALF
    f = 1 - ease(square / 190); h = h * (1 - f) + f * (.8 * noise(90, 25, octaves=2))
    for name, (way, up, down, thin, wide) in RIVERS.items():
        d, t = along(way); d = d + 0
        level = up + (down - up) * np.minimum(1, t / .93) ** (.8 if up > 20 else 1.)
        half = thin + (wide - thin) * t
        bed = level - .25 - (.7 + .8 * t) * (1 - np.clip(d / half, 0, 1) ** 2)
        bank = level + .45 + np.clip(d - half, 0, None) * (.05 + .28 * ease((d - half * 3) / 60)) + 2.5 * np.clip(d - half - 55, 0, None)
        ground = np.minimum(h, bank)                                                       # a valley wide enough for the water
        dam = (d < half * 2.6) & (shore > 25)
        ground = np.where(dam, np.maximum(ground, level + .35), ground)
        s = 1 - ease((d - half) / (half * .8 + 1.5))
        keep = (square > -10) | (name != 'Vale River')
        h = np.where(keep, np.where(d < half * 2.6, np.where(shore > 0, ground * (1 - s) + s * bed, h), np.where(shore > 0, ground, h)), h)
        wet = np.maximum(wet, 1 - ease((d - half) / 16)); water = np.where((d < half * 1.25) & keep & (level > SEA + .05), level, water)
    for name, (x, y, reach, level, depth) in LAKES.items():                                  # close the shores the river valleys opened, but for the mouth
        mouth = np.zeros(h.shape, bool)
        for way, _, _, thin, wide in RIVERS.values(): mouth |= along(way)[0] < wide * 1.6
        rim = (pools[name] <= 0) & (pools[name] > -30) & ~mouth & (name != 'Fen Pool')
        h = np.where(rim, np.maximum(h, level + .5 * ease((pools[name] + 30) / 24) - 6 * (1 - ease((pools[name] + 30) / 24))), h)
    for name, (x, y, reach, level, depth) in LAKES.items():
        m = (pools[name] > -6) & (h < level); lab, _ = nd.label(m); i, j = int((x + 2016) / STEP), int((y + 2016) / STEP)
        water = np.where(lab == lab[j, i], level, water); wet = np.maximum(wet, 1 - ease((far(x, y) - reach) / 40))
    gy, gx = np.gradient(nd.gaussian_filter(h, 1), STEP); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    wet = np.clip(np.maximum(wet, w['fen'] * ease((-8.5 - h) / 3)) * (h > SEA), 0, 1)
    patch = noise(150, 27, octaves=3)
    snow = ease((h - 56 - 13 * patch) / 20) * (1 - ease((slope - 46) / 12)) * (Y < -250)
    b = np.zeros(h.shape, np.uint8)
    def lay(name, where): b[where] = BIOMES.index(name)
    # every place belongs to the nearest of these, by a crooked measure, so that no border is straight
    sx, sy = X + 130 * noise(380, 41, octaves=4), Y + 130 * noise(380, 42, octaves=4)
    seeds = [('PineMeadow', -700, -450), ('PineMeadow', -1200, -700), ('PineMeadow', -150, -480), ('PineMeadow', -650, 130), ('PineMeadow', -500, -1300), ('OldWood', 150, 850), ('OldWood', -150, 620), ('OldWood', 480, 1150),
             ('OldWood', -950, 850), ('OldWood', -1560, 1330), ('Heath', 700, 120), ('Heath', 480, -420), ('Heath', 1150, -500), ('Heath', 1350, 50), ('Heath', 700, -1300), ('Heath', 60, -1450)]
    near = np.argmin([np.hypot(sx - x, sy - y) for _, x, y in seeds], 0)
    for i, (name, _, _) in enumerate(seeds): lay(name, near == i)
    lay('DryLand', w['dry'] + .12 * patch > .4)
    lay('Fen', w['fen'] + .1 * patch > .5)
    lay('FirVale', (np.maximum(np.abs(X + .5 * (sx - X) - VALE[0]), np.abs(Y + .5 * (sy - Y) - VALE[1])) < 300) | (square < 0))
    lay('Mountain', (h > 42 + 10 * patch) & (Y < -300)); lay('Snow', snow > .5)
    lay('Beach', (h < SEA + 2.6 + patch) & (w['fen'] < .5) & (slope < 22)); lay('Sea', (h < SEA))
    return h, water, wet, snow, b, slope


# ---------------------------------------------------------------- beds and places. kind, name, x, y, reach, note
BEDS = [
    ('Clay', -610, 262, 14, 'river bank, 9 minutes in: the first clay a new player meets'), ('Clay', -330, 215, 10, 'river bank just outside the vale'), ('Clay', -560, 800, 22, 'the fen: endless, a miner may stand on it'),
    ('Stone', -690, 420, 16, 'above the beach'), ('Coal', -700, -330, 14, 'lake meadow'), ('CopperOre', -520, -500, 14, 'lake meadow'),
    ('IronOre', 640, 150, 22, 'heath: rich'), ('Coal', 790, 260, 20, 'heath: rich'), ('Stone', 560, 330, 20, 'heath'), ('CopperOre', 200, 900, 20, 'south terrace: rich'),
    ('IronOre', 430, 900, 18, 'south hills'), ('Oil', 1010, 700, 16, 'dry pan'), ('Oil', 1160, 590, 16, 'dry pan'), ('Sand', 1080, 640, 30, 'dry pan: glass and silicon'),
    ('Sulfur', 1230, 760, 14, 'dry land'), ('Quartz', -300, -820, 16, 'snow shelf'), ('IronOre', 580, -670, 16, 'high camp: pure'), ('Titanium', 60, -820, 14, 'under the peak'), ('Salt', -500, 1130, 16, 'lagoon rim')]
PLACES = [
    ('Wreck', 'The wreck of the Sevil', WRECK[0], WRECK[1], 'start of a new game'), ('Camp', 'Old camp', 60, 120, 'the vale, start of an old save'),
    ('Mast', 'Weather mast', 700, 235, 'heath'), ('Ruin', 'Company rig', 1040, 700, 'dry pan'), ('Ruin', 'Ice station', -350, -790, 'snow shelf'), ('Peak', 'The peak', 40, -960, 'the whole island is seen from here'),
    ('Ruin', 'Lake house', -720, -500, 'on Glass Lake'), ('Ruin', 'Reed huts', -610, 790, 'fen'), ('Mine', 'Closed shaft', 510, -680, 'high camp: later the way under the mountain'),
    ('Giant', 'Ring of old firs', 180, 1010, 'old wood'), ('Light', 'Lamp Rock', -1560, 1330, 'islet with a lighthouse: needs a boat'), ('Arch', 'Stone arch', 1290, 480, 'dry coast')]


def main(folder):
    out = Path(folder); out.mkdir(parents=True, exist_ok=True)
    h, water, wet, snow, b, slope = build()
    fine = np.arange(SIZE) / STEP; cy, cx = np.meshgrid(fine, fine, indexing='ij')
    big = nd.map_coordinates(h, [cy, cx], order=3, mode='nearest')
    g = np.random.default_rng(3); small = nd.gaussian_filter(g.normal(size=big.shape), 2.2); small /= small.std()
    rough = nd.zoom(ease((slope - 8) / 30), 1, order=1); rough = nd.map_coordinates(rough, [cy, cx], order=1)
    near = nd.map_coordinates(np.nan_to_num(water, nan=-99), [cy, cx], order=0) > -90
    big += small * (.03 + .16 * rough) * ~near
    raw = np.clip(np.round(32768 + big * 128), 0, 65535).astype('<u2'); raw.tofile(out / 'island_height.r16')
    from PIL import Image
    up = lambda a: np.repeat(np.repeat(a, 2, 0), 2, 1)[:SIZE, :SIZE]
    Image.fromarray(up(b)).save(out / 'island_biome.png')
    for name, a in (('wet', wet), ('snow', snow)): Image.fromarray(np.round(np.clip(nd.map_coordinates(a, [cy, cx], order=1), 0, 1) * 255).astype(np.uint8)).save(out / f'island_{name}.png')
    at = lambda x, y: float(big[int(round(y)) + 2016, int(round(x)) + 2016])
    def snap(kind, name, x, y, r):
        near = far(x, y) < 70; k = None
        if name == 'The peak': k = np.where(far(x, y) < 420, h, -99).argmax()
        elif kind == 'Wreck': k = np.where(far(x, y) < 260, np.abs(h - SEA - .35) + np.abs(Y - y) * .01 + (~np.isnan(water)) * 9, 99).argmin()
        elif r: k = np.where(near & np.isnan(water), nd.uniform_filter(slope, int(r / STEP) * 2 + 1) + far(x, y) * .04, 999).argmin()
        return (x, y) if k is None else (float(X.flat[k]), float(Y.flat[k]))
    level = lambda x, y, r: float(np.percentile(slope[(far(x, y) < r)], 80))
    cm = lambda *v: [round(float(a) * 100) for a in v]
    beds = [(k, *snap(k, '', x, y, r), r, n) for k, x, y, r, n in BEDS]
    places = [(k, n, *snap(k, n, x, y, 0 if k in ('Camp', 'Arch') else 12), t) for k, n, x, y, t in PLACES]
    def run(p, up, down, thin, wide):                                                        # x, y, water level, width: by the way gone, as the bed was dug
        t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t /= t[-1]
        lev = up + (down - up) * np.minimum(1, t / .93) ** (.8 if up > 20 else 1.)
        return [cm(x, y, l) + [round((thin + (wide - thin) * q) * 200)] for (x, y), l, q in zip(p, lev, t)]
    data = dict(units='cm, X east, Y south', size=[SIZE, 100], zero=32768, steps_per_metre=128, sea=SEA * 100, biomes=BIOMES,
        beds=[dict(item=k, pos=cm(x, y, at(x, y)), radius=r * 100, note=n, slope=round(level(x, y, r), 1)) for k, x, y, r, n in beds],
        places=[dict(kind=k, name=n, pos=cm(x, y, at(x, y)), note=t) for k, n, x, y, t in places],
        flats=[dict(name=n, pos=cm(x, y, at(x, y)), radius=r * 100, slope=round(level(x, y, r), 1)) for n, x, y, r in FLATS],
        lakes=[dict(name=k, pos=cm(x, y, z), radius=r * 100, depth=d * 100) for k, (x, y, r, z, d) in LAKES.items()],
        rivers=[dict(name=k, points=run(*RIVERS[k])) for k in RIVERS])
    (out / 'island_places.json').write_text(json.dumps(data, indent=1, ensure_ascii=False))
    Path('/tmp/isl').mkdir(parents=True, exist_ok=True)
    np.savez_compressed('/tmp/isl/last.npz', h=h.astype('f4'), water=water.astype('f4'), b=b, slope=slope.astype('f4'), snow=snow.astype('f4'), wet=wet.astype('f4'))
    # can everything be reached on foot? (the game's character climbs 44 degrees; a boat is needed for Lamp Rock only)
    gy, gx = np.gradient(h, STEP); walk = (np.degrees(np.arctan(np.hypot(gx, gy))) < 42) & (h > SEA - 1.2); lab, _ = nd.label(walk)
    home = lab[1068, 1038]
    for x in data['beds'] + data['places'] + data['flats']:
        i, j = int((x['pos'][0] / 100 + 2016) / STEP), int((x['pos'][1] / 100 + 2016) / STEP)
        if not (lab[j - 6:j + 7, i - 6:i + 7] == home).any(): print('  CANNOT WALK TO', x.get('item', x.get('name')), x['pos'])
    print(f'  walkable from the camp: {(lab == home).sum() / (b > 0).sum():.0%} of the land')
    land = b > 0
    print(f'land {land.sum() * STEP ** 2 / 1e6:.2f} km2, top {big.max():.0f} m over zero, {big.max() - SEA:.0f} over the sea, deepest {big.min():.0f}')
    for i, n in enumerate(BIOMES): m = b == i; print(f'  {n:10} {m.sum() * STEP ** 2 / 1e4:6.0f} ha  level (<8 deg) {(slope[m] < 8).mean():.0%}  too steep to walk (>44) {(slope[m] > 44).mean():.1%}')
    for x in data['beds'] + data['flats']: print(' ', x.get('item', x.get('name')), [round(v / 100) for v in x['pos']], 'slope', x['slope'])
    for x in data['places']: print(' ', x['name'], [round(v / 100) for v in x['pos']])


if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else '.')
