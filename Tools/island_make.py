"""The island as the game gets it: the plan (Tools/island_shape.py) with the real Fir Vale set into it, river beds dug where the land lets water run,
and the pictures and tables Unreal reads. Numbers only (numpy, scipy, pillow), no Unreal. Everything in cm, X east, Y south.
    python3 Tools/island_make.py                     reads Art/island/plan.xz and Art/island/vale.xz, writes Art/island/out/ (not in the repository)
    python3 Tools/island_make.py -- pack <folder>    makes plan.xz from what island_shape.py wrote there
out/height.r16      4033 x 4033, 16 bits: 32768 is Z 0, 128 steps a metre
out/ground1.tga     1024 x 1024, how much of each ground there is: R old wood, G heath, B dry land, A sand
out/ground2.tga     R wet, G rock, B snow, A river stones
out/shore.png       2048 x 2048, one channel: the land over the sea's level, 128 and 4 cm a step (what the waves and their foam feel)
out/even.png        4036 x 4036, one channel, a pixel for each point of the land: where a bed of stones an arm's length across lies on the ground all round (white), and where it would stand out over it (black)
out/maps.bin        1008 x 1008 bytes each: the biome's number, snow, wet, the lake from 1 (AWWIsland::Take)
out/island.json     rivers, lakes, beds, places"""
import json, lzma, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[1] / 'Art/island'
SIZE, SEA = 4033, -1400.
CX, CY, HALF = 6000., 12000., 26000.        # the square of Fir Vale, whose ground stays as it is
BIOMES = ['Sea', 'Beach', 'FirVale', 'OldWood', 'Fen', 'PineMeadow', 'Heath', 'DryLand', 'Mountain', 'Snow']


def ease(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def squeeze(h):   # 16-bit heights: the differences between neighbours, high and low bytes apart
    d = np.diff(np.diff(h.astype(np.int32), axis=1, prepend=0), axis=0, prepend=0).astype(np.uint16)
    return (d & 255).astype(np.uint8).tobytes() + (d >> 8).astype(np.uint8).tobytes()
def spread(b, shape):
    n = shape[0] * shape[1]; a = np.frombuffer(b, np.uint8, 2 * n)
    d = a[:n].astype(np.uint16) + (a[n:].astype(np.uint16) << 8)
    return np.cumsum(np.cumsum(d.reshape(shape), axis=0, dtype=np.uint16), axis=1, dtype=np.uint16)


if 'pack' in sys.argv:
    src = Path(sys.argv[sys.argv.index('pack') + 1])
    h = np.fromfile(src / 'island_height.r16', '<u2').reshape(SIZE, SIZE)
    head = json.dumps(json.loads((src / 'island_places.json').read_text()), ensure_ascii=False).encode() + b'\n'
    pics = b''.join(np.diff(np.asarray(Image.open(src / f'island_{n}.png')).astype(np.int16), axis=1, prepend=0).astype(np.uint8).tobytes() for n in ('biome', 'wet', 'snow'))
    ROOT.mkdir(parents=True, exist_ok=True); (ROOT / 'plan.xz').write_bytes(lzma.compress(head + squeeze(h) + pics, preset=6))
    assert (spread(squeeze(h), h.shape) == h).all()
    print('plan.xz', (ROOT / 'plan.xz').stat().st_size); sys.exit()

raw = lzma.decompress((ROOT / 'plan.xz').read_bytes()); cut = raw.index(b'\n'); plan = json.loads(raw[:cut]); raw = raw[cut + 1:]
plan['places'] = json.loads((ROOT / 'places.json').read_text())   # newer than the plan: the film's landing places came later
N2 = SIZE * SIZE
h = (spread(raw, (SIZE, SIZE)).astype(np.float32) - 32768) / 1.28
biome, wet, snow = (np.cumsum(np.frombuffer(raw, np.uint8, N2, (2 + k) * N2).reshape(SIZE, SIZE), axis=1, dtype=np.uint8) for k in range(3))
ax = (np.arange(SIZE, dtype=np.float32) - SIZE // 2) * 100; X, Y = np.meshgrid(ax, ax)
say = lambda *a: print(*a, flush=True)
# The vale is a square, its wood must not look like one: old wood grows out of it over the meadow and the heath, now far, now not at all.
g = nd.zoom(nd.gaussian_filter(np.random.default_rng(12).normal(size=(256, 256)), 3.2), SIZE / 256, order=1)[:SIZE, :SIZE]; g = np.clip(.5 + g / g.std() * .28, 0, 1)
away = np.maximum(np.maximum(np.abs(X - CX), np.abs(Y - CY)) - HALF, 0); biome = np.where((away > 0) & (away < 2500 + 14000 * g) & np.isin(biome, [BIOMES.index('PineMeadow'), BIOMES.index('Heath')]), BIOMES.index('OldWood'), biome).astype(np.uint8); del g, away


def at(a, x, y):   # between the metres
    return nd.map_coordinates(a, [np.atleast_1d(y) / 100 + SIZE // 2, np.atleast_1d(x) / 100 + SIZE // 2], order=1, mode='nearest')
def even(p, step):
    p = np.asarray(p, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]; t = np.arange(0, s[-1], step)
    return np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)
def near(line, reach):   # for every metre within reach of a line: how far from it, and which of its points is nearest
    x0, x1, y0, y1 = (int(np.clip(v / 100 + SIZE // 2, 0, SIZE)) for v in (line[:, 0].min() - reach, line[:, 0].max() + reach + 200, line[:, 1].min() - reach, line[:, 1].max() + reach + 200))
    mark = np.ones((y1 - y0, x1 - x0), bool); who = np.zeros(mark.shape, np.int32)
    i, j = np.round(line[:, 0] / 100 + SIZE // 2 - x0).astype(int), np.round(line[:, 1] / 100 + SIZE // 2 - y0).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < mark.shape[1]) & (j < mark.shape[0]); mark[j[ok], i[ok]] = False; who[j[ok], i[ok]] = np.flatnonzero(ok)
    a, b = nd.distance_transform_edt(mark, return_distances=False, return_indices=True); w = who[a, b]
    xs, ys = X[y0:y1, x0:x1], Y[y0:y1, x0:x1]; best = np.full(w.shape, 1e9); row = w.copy()
    for k in (-3, -2, -1, 0, 1, 2, 3):   # the nearest mark is a metre's guess: the points beside it are tried too
        q = np.clip(w + k, 0, len(line) - 1); d = np.hypot(xs - line[q, 0], ys - line[q, 1]); m = d < best; best[m] = d[m]; row[m] = q[m]
    return (slice(y0, y1), slice(x0, x1)), best, row


# The plan drew its valleys with one stencil, even as canals: what lies beside a river is taken from a few metres to one side or the other, now more, now less.
dice = np.random.default_rng(77)
def swell(much, by): a = nd.zoom(nd.gaussian_filter(dice.normal(size=(SIZE // 4 + 2,) * 2).astype(np.float32), much / 4), 4, order=1)[:SIZE, :SIZE]; return a / a.std() * by
still = np.zeros((SIZE, SIZE), np.float32)
for r in plan['rivers']:   # not the river's own bed
    where, dist, _ = near(even(np.array(r['points'], float)[:, [0, 1, 3]], 100), 4000); still[where] = np.maximum(still[where], 1 - ease((dist - 500) / 1500))
for f in [*plan['flats'], *(dict(pos=p['pos'], radius=30000 if p['kind'] == 'Peak' else 1500) for p in plan['places']), *(dict(pos=l['pos'], radius=l['radius'] * 1.2) for l in plan['lakes'])]: still = np.maximum(still, 1 - ease((np.hypot(X - f['pos'][0], Y - f['pos'][1]) - f['radius']) / 3000))
still = np.maximum(still, 1 - ease((np.maximum(np.abs(X - CX), np.abs(Y - CY)) - HALF - 2000) / 6000)); r, c = np.mgrid[:SIZE, :SIZE].astype(np.float32)
dx, dy = ((1 - still) * (swell(22, 7.5) + swell(7, 1.2)) for _ in 'xy'); bent = nd.map_coordinates(h, [r + dy, c + dx], order=1, mode='nearest'); coast = ease((h - SEA - 100) / 500)   # and the shore stays where it is
h = h * (1 - coast) + bent * coast; say('the land bent by %.1f m on the average, %.0f at most' % (np.hypot(dx, dy).mean(), np.hypot(dx, dy).max())); del r, c, dx, dy, bent, still, coast

# ---------------------------------------------------------------- the real vale
stream = None
if (ROOT / 'vale.xz').exists():
    raw = lzma.decompress((ROOT / 'vale.xz').read_bytes()); cut = raw.index(b'\n'); vale = json.loads(raw[:cut]); n = vale['side']
    b = np.frombuffer(raw, np.uint8, 2 * n * n, cut + 1); d = b[:n * n].astype(np.uint16) + (b[n * n:].astype(np.uint16) << 8)
    real = (np.cumsum(d, dtype=np.uint16).reshape(n, n).astype(np.float32) - 32768) / 1.28
    i, j = int(vale['x0'] / 100) + SIZE // 2, int(vale['y0'] / 100) + SIZE // 2; box = (slice(j, j + n), slice(i, i + n))
    out = np.maximum(np.maximum(np.abs(X[box] - CX), np.abs(Y[box] - CY)) - HALF, 0)
    keep = 1 - ease(out / 12000)
    stream = np.array(vale['path'], float); banks = np.array(vale['banks'], float)
    where, dist, row = near(stream, 6000); full = np.zeros((SIZE, SIZE), np.float32); full[where] = 1 - ease((dist - stream[row, 3] - banks[row].max(-1) - 150) / 2200)
    keep = np.maximum(keep, full[box]); edge = (out == 0)
    say('vale: %.0f to %.0f cm within its square, %.0f to %.0f along its edge; the plan there %.0f to %.0f' % (real[edge].min(), real[edge].max(), real[(out > 0) & (out < 200)].min(), real[(out > 0) & (out < 200)].max(), h[box][edge].min(), h[box][edge].max()))
    h[box] = h[box] * (1 - keep) + real * keep; mine = np.zeros((SIZE, SIZE), bool); mine[box] = out == 0
else:
    say('NO vale.xz: the plan alone, to look at'); mine = np.maximum(np.abs(X - CX), np.abs(Y - CY)) <= HALF

# ---------------------------------------------------------------- lakes, then the rivers, dug where the ground lets them run
stones = np.zeros((SIZE, SIZE), np.float32); water = np.full((SIZE, SIZE), -1e6, np.float32)
lakes, pond = [], np.zeros((SIZE, SIZE), np.uint8)
for k, l in enumerate(plan['lakes']):   # the plan's lakes are round, and stand in pits with walls: their shores are bent into bays and spits, and the land comes down to them
    x, y, z = l['pos']; R = l['radius']; i, j, n = int(x / 100) + SIZE // 2, int(y / 100) + SIZE // 2, int(R / 100 * 2.6); w = (slice(max(0, j - n), j + n), slice(max(0, i - n), i + n)); g = h[w]
    lab, _ = nd.label((g < z) & (np.hypot(X[w] - x, Y[w] - y) < R * 1.12)); m = lab == lab[j - w[0].start, i - w[1].start]
    dice = np.random.default_rng(40 + k); wave = lambda much: (lambda a: a / a.std())(nd.gaussian_filter(dice.normal(size=g.shape), much))
    s = (nd.distance_transform_edt(~m) - nd.distance_transform_edt(m)) * 100 + np.clip(R * .085, 500, 1500) * wave(R / 100 * .16) + 260 * wave(6)   # so far outside its shore, cm
    calm = ease((np.hypot(X[w] - x, Y[w] - y) - R * 1.9) / (R * .6))   # and further off everything stays
    for f in plan['flats']: calm = np.maximum(calm, 1 - ease((np.hypot(X[w] - f['pos'][0], Y[w] - f['pos'][1]) - f['radius'] - 300) / 2500))
    bank = z + 14 + np.maximum(s, 0) * (.10 + .62 * ease(s / 4000)) + np.maximum(s - 3000, 0) * (1.25 if z > 3000 else .1) + 40 * wave(4) * ease(s / 900)
    new = np.where(s > 0, np.where(m, z + 10 + np.minimum(s, 900) * .07, np.maximum(np.minimum(g, bank), z + 16 + 10 * wave(5) - np.maximum(s - 1100, 0) * .22)), np.minimum(g, z - 12 + np.maximum(s, -4000) * .11)); h[w] = nd.gaussian_filter(new, 1.) * (1 - calm) + g * calm
for l in plan['lakes']:
    x, y, z = l['pos']; lab, _ = nd.label((h < z) & (np.hypot(X - x, Y - y) < l['radius'] * 1.3)); i, j = int(x / 100) + SIZE // 2, int(y / 100) + SIZE // 2; m = lab == lab[j, i]
    size = m.sum() / 1e4; assert lab[j, i] and size < 40, (l['name'], size)
    d = np.hypot(X - x, Y - y); m &= d < l['radius'] * 1.28; dam = z + 30 - np.maximum(d - l['radius'] * 1.28 - 1000, 0) * .3   # level for ten metres past the edge, as far as the sheet of water reaches   # the land that lets it out is raised; its brook is cut through that below
    h = np.where((d < l['radius'] * 1.6) & ~m & (h < dam) & (d > l['radius'] * .8), dam, h).astype(np.float32)
    m = nd.binary_dilation(m, iterations=3); c = m[:4032, :4032].reshape(1008, 4, 1008, 4).any((1, 3)); cells = [[int(a), int(b)] for a, b in zip(*np.nonzero(c)[::-1])]   # squares of 4 m, from the corner
    ys, xs = np.nonzero(m)
    mid = (float(ax[xs].mean()), float(ax[ys].mean())); reach = float(np.hypot(ax[xs] - mid[0], ax[ys] - mid[1]).max())
    water[m] = z; pond[m] = len(lakes) + 1; stones = np.maximum(stones, m * 1.); lakes.append(dict(name=l['name'], pos=[round(mid[0]), round(mid[1]), z], reach=round(reach + 200), hectares=round(size, 1), cells=cells))
    say(l['name'], '%.1f ha, %.1f m deep' % (size, (z - h[m].min()) / 100))

rivers, full, beside = [], pond.copy(), np.full((SIZE, SIZE), 1e6, np.float32)   # beside: how far from the edge of the nearest running water
for r in plan['rivers']:
    p = even(np.array(r['points'], float)[:, [0, 1, 3]], 100); name = r['name']
    if name == 'Vale River' and stream is not None:   # it takes over where the stream ends, in its direction and as wide
        tip, way = stream[-1], stream[-1, :2] - stream[-24, :2]; way /= np.hypot(*way)
        head = [[*(tip[:2] + way * 100 * k), 2 * tip[3]] for k in range(0, 9)]; rest = p[np.hypot(p[:, 0] - tip[0], p[:, 1] - tip[1]) > 3000]
        rest = rest[rest[:, 0] < tip[0] - 2200]; p = even(np.vstack([head, rest]), 100)
    for k in (0, 1): p[:, k] = np.r_[p[:2, k], nd.gaussian_filter1d(p[:, k], 5, mode='nearest')[2:]]
    p = even(p, 100); i, j = np.round(p[:, 0] / 100 + SIZE // 2).astype(int).clip(0, SIZE - 1), np.round(p[:, 1] / 100 + SIZE // 2).astype(int).clip(0, SIZE - 1)
    inside = water[j, i] > h[j, i] + 5; inside[400:] = False                             # one that comes out of a lake begins at its shore
    if inside.any(): p = p[max(0, np.flatnonzero(inside)[-1] - 5):]
    half = nd.gaussian_filter1d(p[:, 2] / 2, 8, mode='nearest'); n = len(p)
    way = np.gradient(p[:, :2], axis=0); way /= np.hypot(*way.T)[:, None]; side = np.stack([-way[:, 1], way[:, 0]], 1)
    low = np.min([at(h, p[:, 0] + side[:, 0] * half * f, p[:, 1] + side[:, 1] * half * f) for f in (-.6, -.3, 0, .3, .6)], 0)
    start = stream[-1, 2] if name == 'Vale River' and stream is not None else r['points'][0][2]
    want = nd.gaussian_filter1d(low, 6, mode='nearest') + 45                              # water as high over the lowest ground as it is deep there
    level = np.minimum.accumulate(np.r_[start, np.minimum(want[1:], start)])              # and never uphill
    level = nd.gaussian_filter1d(np.r_[np.full(40, level[0]), level], 7, mode='nearest')[40:]
    lip = ease((np.arange(n) - 6) / 12); level = start * (1 - lip) + level * lip          # it leaves the lake at the lake's own level
    level = np.minimum.accumulate(level - np.arange(n) * .12); mouth = int(np.argmax(level <= SEA + 2)) if (level <= SEA + 2).any() else n - 1
    level = np.maximum(level, SEA + 1)
    fall = np.clip(-np.gradient(nd.gaussian_filter1d(level, 3)) / 100, 0, .5); deep = np.clip(34 + half * .09 - 260 * fall, 16, 130)
    white = np.clip((nd.gaussian_filter1d(fall, 2) - .012) / .07, 0, 1); speed = np.clip(45 + 900 * np.sqrt(np.maximum(fall, 0) * .06), 25, 260) * (1 - .6 * ease((np.arange(n) - mouth + 60) / 60))
    where, dist, row = near(p, 2600); g = h[where]; hf, lv, dp = half[row], level[row], deep[row]
    bed = lv - dp * (1 - np.clip(dist / hf, 0, 1) ** 2.2); out = np.clip((dist - hf) / (260 + hf * .5), 0, 1)
    dry = np.maximum(g, lv + 22 + 14 * np.sin(X[where] / 310) * np.sin(Y[where] / 270))  # nothing beside the water lies lower than it
    new = np.where(dist < hf, bed, lv + (dry - lv) * ease(out * .92 + .08 * (out > 0)))
    past = ease((dist - hf - 900) / 900); new = np.where(dist < hf + 260 + hf * .5, new, dry * (1 - past) + g * past)
    beside[where] = np.minimum(beside[where], dist - hf)
    lake = water[where] > g + 5; sea = g < SEA - 20; hold = mine[where] | lake | sea      # not in the vale's own square, nor in standing water
    end = row >= n - 2; new = np.where(hold | end, g, new)
    h[where] = new; soft = nd.gaussian_filter(h[where], 1.3); h[where] = np.where((dist > hf + 80) & (dist < hf + 1400) & ~hold, soft, h[where])
    pond[where] = np.where((dist < hf + 900) & (level[row] < plan['lakes'][int(pond[where].max()) - 1]['pos'][2] - 6 if pond[where].any() else False), 0, pond[where])   # the brook that leaves it is not the lake
    stones[where] = np.maximum(stones[where], 1 - ease((dist - hf - 120) / 420)); wet[where] = np.maximum(wet[where], 255 * (1 - ease((dist - hf) / 1200))).astype(np.uint8)
    last = min(n, mouth + 25); q = slice(0, last)
    rows = [dict(x=round(float(a), 1), y=round(float(b), 1), z=round(float(c), 1), half=round(float(d)), deep=round(float(e)), white=round(float(f), 2), speed=round(float(s))) for (a, b, _), c, d, e, f, s in zip(p[q], level[q], half[q], deep[q], white[q], speed[q])]
    under = level[q] - at(h, p[q, 0], p[q, 1]); rivers.append(dict(name=name, rows=rows))
    rim = np.min([at(h, p[:mouth, 0] + side[:mouth, 0] * k * (half[:mouth] + 300), p[:mouth, 1] + side[:mouth, 1] * k * (half[:mouth] + 300)) - level[:mouth] for k in (-1, 1)], 0) if mouth > 5 else np.zeros(1)
    say(f"{name}: {last} m, {level[0]:.0f} to {level[last - 1]:.0f} cm, {under.min():.0f} to {under.max():.0f} cm deep in the middle, steepest {fall.max() * 100:.0f} %, white {np.mean(white > .3) * 100:.0f} %, cut {np.percentile(low[:mouth] - level[:mouth], 99):.0f} cm into the land at most, lowest bank {rim.min():.0f} cm over it")

for k, l in enumerate(lakes):   # nor does its sheet of water reach out over the brook: that hung up to 90 cm in the air where the bed goes down
    kept, lost = [(m[:4032, :4032]).reshape(1008, 4, 1008, 4).any((1, 3)) for m in (pond == k + 1, (full == k + 1) & (pond != k + 1))]
    l['cells'] = [[int(a), int(b)] for a, b in zip(*np.nonzero(kept & ~lost)[::-1])]; say(l['name'], 'gives', int(lost.sum()), 'squares to its brook')
    # Where the sheet ends beside the brook the lake would stand open, up to 90 cm over the ground: a low bank closes it there, round, and flat under the water.
    gone = np.zeros((SIZE, SIZE), np.float32); gone[:4032, :4032] = np.kron(lost, np.ones((4, 4), np.float32)); soft = nd.gaussian_filter(gone, 2.5); rim = l['pos'][2]
    t = ease((beside - 30) / 130) * ease(soft / .12) * (soft > .002); up = np.minimum(rim - 45 + 260 * soft + 6 * np.sin(X / 170) * np.sin(Y / 140), rim + 22 + 5 * np.sin(X / 210 + Y / 160))
    was = h.copy(); h = np.where((t > 0) & (h < up), h + (up - h) * t, h).astype(np.float32); say(l['name'], 'closed by a bank of', int((h > was + 1).sum()), 'square metres, up to %.0f cm' % (h - was).max())

if stream is not None:   # the river's first bank was heaped over the last metres of the stream that feeds it: its own bed is dug free again
    where, dist, row = near(stream, 900); was = np.full((SIZE, SIZE), np.nan, np.float32); was[box] = real; was = was[where]
    k = (1 - ease((dist - stream[row, 3] - 40) / 260)) * (row < len(stream) - 2) * (row > 20) * ~mine[where] * np.isfinite(was)
    h[where] = np.where(k > 0, h[where] * (1 - k) + np.nan_to_num(was) * k, h[where])
    path = stream[24:]; under = path[:, 2] - at(h, path[:, 0], path[:, 1]); say('stream: %.0f to %.0f cm deep in the middle' % (under.min(), under.max())); assert under.min() > 8, 'the stream runs under the land'

# ---------------------------------------------------------------- the closed shaft goes into a knoll: the plateau it stands on is flat
x, y = next(p['pos'][:2] for p in plan['places'] if p['kind'] == 'Shaft'); a = np.radians(40.)   # the way it opens, as in island_build.py
f, r = (X - x) * np.cos(a) + (Y - y) * np.sin(a), (Y - y) * np.cos(a) - (X - x) * np.sin(a); rough = 60 * np.sin(f / 330 + 1) * np.sin(r / 410)
h += (430 + rough) * ease((-f - 40 - .22 * np.abs(r)) / 380) * (1 - ease((np.abs(r) - 550) / 1500)) * (1 - ease((-f - 1300) / 2600)) * (1 - ease((330 - np.abs(r)) / 100) * ease((f + 930) / 100))   # the tunnel is hollow: no earth where it runs

# ---------------------------------------------------------------- the dry land is a desert: the wind has heaped its sand into dunes, a long slope on the side it comes from, a short steep one behind
def drift(much, seed): a = nd.zoom(nd.gaussian_filter(np.random.default_rng(seed).normal(size=(SIZE // 4 + 2,) * 2).astype(np.float32), much / 4), 4, order=1)[:SIZE, :SIZE]; return a / a.std()
gy, gx = np.gradient(nd.gaussian_filter(h, 3), 100.); dune = nd.gaussian_filter((biome == BIOMES.index('DryLand')).astype(np.float32), 9)
dune = ease((dune - .45) / .5) * (1 - ease((np.hypot(gx, gy) - .22) / .2)) * ease((h - SEA - 250) / 400) * ~mine   # not on the tables of rock, nor at the shore
calm = np.zeros_like(h)   # nor where something stands or is to be built; of the great pan its middle stays, 150 m across
for q in [*plan['places'], *plan['beds'], *plan['flats']]: r = q.get('radius', dict(Plane=5500, Rig=4500, StoneArch=3500).get(q.get('kind'), 1500)); calm = np.maximum(calm, 1 - ease((np.hypot(X - q['pos'][0], Y - q['pos'][1]) - r * (.42 if q.get('name') == 'Dry pan' else 1.)) / 3200))
for r in rivers:
    where, dist, _ = near(np.array([[a['x'], a['y'], 0] for a in r['rows']]), 6000); calm[where] = np.maximum(calm[where], 1 - ease((dist - 2500) / 3500))
wind = np.radians(24.); along, across = X * np.cos(wind) + Y * np.sin(wind), Y * np.cos(wind) - X * np.sin(wind)
def ridges(wide, high, lee, seed):   # their crests wander, swell and die out
    t = along / wide + .55 * drift(wide / 100 * .9, seed) + .1 * drift(wide / 100 * .22, seed + 1); t -= np.floor(t); size = np.clip(.62 + .42 * drift(wide / 100 * .8, seed + 2), .08, 1.35)
    return high * size * np.where(t < 1 - lee, ease(t / (1 - lee)) ** .85, 1 - ease((t - 1 + lee) / lee))
heap = dune * ((1 - calm) * (ridges(8800, 780, .24, 90) + ridges(3100, 150, .26, 94)) + (.25 + .75 * (1 - calm)) * ridges(1300, 42, .3, 97)); heap = nd.gaussian_filter(heap, .8)
def slid(a):   # what is steeper than sand can stand, 32 degrees, has run down: no point is higher over another than that
    a = a.copy()
    for _ in range(26):
        for by in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)): np.minimum(a, np.roll(a, by, (0, 1)) + 62.5 * np.hypot(*by), out=a)
    return a
ys, xs = np.nonzero(heap > 1); part = np.s_[ys.min() - 30:ys.max() + 31, xs.min() - 30:xs.max() + 31]; sand, rock = heap[part], h[part]
sand = (slid(sand) - slid(-sand)) / 2   # as much heaped up at the foot as came down from the crest
heap[part] = nd.gaussian_filter(np.maximum(slid(rock + sand) - rock, 0), .6) * ~mine[part]; h += heap
if stream is not None: assert not heap[box][edge].any()
say('dunes over %.0f ha, %.1f m high at most, steepest %.0f degrees' % ((heap > 30).sum() / 1e4, heap.max() / 100, np.degrees(np.arctan(np.percentile(np.hypot(*np.gradient(h, 100.))[heap > 150], 99))))); del gx, gy, calm, along, across

# ---------------------------------------------------------------- pictures and tables
O = ROOT / 'out'; O.mkdir(parents=True, exist_ok=True)
np.clip(np.round(32768 + h * 1.28), 0, 65535).astype('<u2').tofile(O / 'height.r16')
gy, gx = np.gradient(h, 100.); steep = np.hypot(gx, gy)
B = {n: k for k, n in enumerate(BIOMES)}
def small(a, blur, n=1024): a = nd.gaussian_filter(a.astype(np.float32), blur); return nd.map_coordinates(a, np.meshgrid(*[np.linspace(.5, n - .5, n) * 4032 / n] * 2, indexing='ij'), order=1)
sand = np.maximum((biome == B['Beach']) * 1., (h < SEA + 120) * (h > SEA - 4000) * (steep < .5) * (biome != B['Fen']) * 1.)
g1 = [biome == B['OldWood'], biome == B['Heath'], biome == B['DryLand'], sand]
g2 = [np.maximum(wet / 255., (biome == B['Fen']) * .35), np.maximum((biome == B['Mountain']) * .75, ease((steep - .62) / .35) * ~mine), snow / 255., stones]
for name, g in (('ground1', g1), ('ground2', g2)):   # not PNG: Unreal paints over the colours of a PNG wherever its fourth channel is empty
    Image.fromarray(np.stack([np.clip(small(a, 2.5) * 255 + .5, 0, 255).astype(np.uint8) for a in g], -1), 'RGBA').save(O / f'{name}.tga')
deep = small(h, .5, 2048) - SEA   # at four metres a pixel the line of the foam lay up to two metres beside the water's edge, in steps like the teeth of a saw
Image.fromarray(np.clip(np.round(128 + deep / 4), 0, 255).astype(np.uint8), 'L').save(O / 'shore.png')
def lean():   # the upright part of the land's normal at every metre, from the metre on either side of it
    return 1 / np.sqrt(1 + np.square((np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 200) + np.square((np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 200))
def even(reach=58., good=3., bad=6.):   # a bed is set square to the triangle of the land under it; past that triangle the land may fall away, and the stones hang in the air (over a quarter of the beds)
    out = np.zeros((SIZE, SIZE), np.float32); g = np.pad(h, 2, mode='edge').astype(np.float32); z = {(j, i): g[2 + j:SIZE + 1 + j, 2 + i:SIZE + 1 + i] for j in range(-1, 3) for i in range(-1, 3)}
    for low in (True, False):   # the cell's two triangles: beside the x axis, beside the y axis
        x, y = (z[0, 1] - z[0, 0], z[1, 1] - z[0, 1]) if low else (z[1, 1] - z[1, 0], z[1, 0] - z[0, 0])
        for u, v in ((.67, .33), (.9, .1)):
            if not low: u, v = v, u
            for a in np.arange(12) * np.pi / 6:
                p, q = u + reach / 100 * np.cos(a), v + reach / 100 * np.sin(a); i, j = int(np.floor(p)), int(np.floor(q)); f, e = p - i, q - j
                there = z[j, i] + (f * (z[j, i + 1] - z[j, i]) + e * (z[j + 1, i + 1] - z[j, i + 1]) if f > e else e * (z[j + 1, i] - z[j, i]) + f * (z[j + 1, i + 1] - z[j + 1, i]))
                over = z[0, 0] + x * p + y * q - there
                for m, n in ((0, 0), (0, 1), (1, 0), (1, 1)): part = out[m:SIZE - 1 + m, n:SIZE - 1 + n]; np.maximum(part, over, out=part)   # a corner speaks for every cell beside it
    return np.clip((bad - out) / (bad - good), 0, 1)
up = lean()
Image.fromarray(np.clip(np.round(nd.map_coordinates(up, np.meshgrid(*[np.linspace(.5, 2047.5, 2048) * 4032 / 2048] * 2, indexing='ij'), order=1) * 255), 0, 255).astype(np.uint8), 'L').save(O / 'lean.png')
flat = even() * np.clip((nd.minimum_filter(up, 3) - np.cos(np.radians(33))) / (np.cos(np.radians(29)) - np.cos(np.radians(33))), 0, 1)   # loose stones lie no steeper than this, at their middle and at their rim
say('beds of stones may lie on %.0f%% of the land' % (flat[h > SEA].mean() * 100))
Image.fromarray(np.pad(np.round(flat * 255).astype(np.uint8), (0, 3)), 'L').save(O / 'even.png'); del flat, up
q = np.arange(1008) * 4 + 2
b4 = biome[np.ix_(q, q)].copy(); h4 = h[np.ix_(q, q)]; b4[(h4 < SEA + 5)] = 0
(O / 'maps.bin').write_bytes(b4.tobytes() + snow[np.ix_(q, q)].tobytes() + wet[np.ix_(q, q)].tobytes() + pond[np.ix_(q, q)].tobytes())
def seat(x, y): return round(float(at(h, x, y)[0]))
beds = [dict(b, pos=[b['pos'][0], b['pos'][1], seat(*b['pos'][:2])]) for b in plan['beds']]; places = [dict(b, pos=[b['pos'][0], b['pos'][1], seat(*b['pos'][:2])]) for b in plan['places']]
(O / 'island.json').write_text(json.dumps(dict(sea=SEA, biomes=BIOMES, rivers=rivers, lakes=lakes, beds=beds, places=places, flats=plan['flats']), ensure_ascii=False))
land = h > SEA; say('land %.2f km2, highest %.0f m over the sea' % (land.sum() / 1e6, (h.max() - SEA) / 100))
if '--look' in sys.argv:   # a shaded picture of it for people
    s = np.clip(.62 + (gx * .75 + gy * .5) * -.9, .15, 1.25)[..., None]
    c = np.array([[24, 60, 92], [214, 196, 150], [52, 92, 50], [38, 70, 40], [92, 96, 56], [104, 128, 62], [128, 118, 84], [198, 146, 92], [128, 124, 118], [236, 240, 246]], np.float32)[biome]
    c[water > h] = (54, 116, 150); c[(h < SEA)] = (24, 60, 92); c = c * np.where((h < SEA)[..., None], 1, s)
    for r in rivers:
        for a in r['rows']: i, j = int(a['x'] / 100 + 2016.5), int(a['y'] / 100 + 2016.5); w = max(1, int(a['half'] / 100)); c[max(0, j - w):j + w, max(0, i - w):i + w] = (190, 214, 226) if a['white'] > .3 else (54, 116, 150)
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).save(O / 'look.png')
