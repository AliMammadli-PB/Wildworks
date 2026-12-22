"""The stream of Fir Vale as numbers: its way through the wood, the level of its water, its bed, its stones. Plain Python, no Unreal,
so that it can be tried anywhere (run it: it lays a stream over a made-up valley and says what came out). Tools/vale_stream.py gives
it the real ground and builds what it returns. Everything is in cm; a row is a place along the stream, 25 cm from the next.
It rises among boulders on the hill in the south-east, comes down it from pool to pool, and crosses the vale to the fen in the west."""
import math, random

STEP = 25.
WAY = [(14300, 14850), (12600, 14050), (11200, 13700), (10200, 13620), (8900, 13230), (7600, 13080), (6000, 13500), (4300, 13850), (2200, 14150), (0, 13900),
       (-3000, 13350), (-6500, 14050), (-10000, 14350), (-14000, 14650), (-18000, 14250), (-22000, 14700), (-27500, 14300)]


def lerp(a, b, t): return a + (b - a) * t
def clamp(a, lo, hi): return max(lo, min(hi, a))
def ease(t): t = clamp(t, 0., 1.); return t * t * (3 - 2 * t)


def wave(seed, sizes):
    """A smooth random curve between about -1 and 1, made of a few sines of these lengths."""
    r = random.Random(seed); parts = [(2 * math.pi / s, r.uniform(0, 6.28)) for s in sizes]
    return lambda s: sum(math.sin(s * k + p) for k, p in parts) / len(parts) ** .5 / 1.2


def grain(x, y):
    """Noise from place to place, 0 to 1, smooth over about a unit."""
    def at(i, j): n = math.sin(i * 127.1 + j * 311.7) * 43758.5453; return n - math.floor(n)
    i, j = math.floor(x), math.floor(y); u, v = ease(x - i), ease(y - j)
    return lerp(lerp(at(i, j), at(i + 1, j), u), lerp(at(i, j + 1), at(i + 1, j + 1), u), v)


def route(things, beds):
    """The middle of the water, from the spring down. things: trunks and rocks (x, y, radius) it bends round; beds: places it may not touch."""
    bend = wave(5, (2300, 3100, 4700))
    def want(x):
        for (ax, ay), (bx, by) in zip(WAY, WAY[1:]):
            if bx <= x <= ax: return lerp(ay, by, ease((ax - x) / (ax - bx)) * .5 + (ax - x) / (ax - bx) * .5) + bend(x) * 170
        return WAY[-1][1]
    xs, ys = [WAY[0][0] - 100 * i for i in range(int((WAY[0][0] - WAY[-1][0]) / 100) + 1)], [12600 + 50 * j for j in range(61)]
    price = [[((y - want(x)) / 260) ** 2 for y in ys] for x in xs]
    for ox, oy, r, hard in [(*t, 0) for t in things] + [(*b, 1) for b in beds]:
        reach = r + (420 if hard else 330)
        for i in range(max(0, int((WAY[0][0] - ox - reach) / 100)), min(len(xs), int((WAY[0][0] - ox + reach) / 100) + 2)):
            for j, y in enumerate(ys):
                d = math.hypot(xs[i] - ox, y - oy)
                if d < reach: price[i][j] += 4000 if hard else 26 * (1 - max(0, d - r) / (reach - r)) + (40 if d < r + 150 else 0)
    best, came = [price[0][:]], []
    for i in range(1, len(xs)):
        row, back = [], []
        for j in range(len(ys)):
            c, k = min((best[-1][k] + ((k - j) * .5) ** 2 * 1.6, k) for k in range(max(0, j - 2), min(len(ys), j + 3)))
            row.append(c + price[i][j]); back.append(k)
        best.append(row); came.append(back)
    j = min(range(len(ys)), key=lambda j: best[-1][j]); line = [j]
    for back in reversed(came): j = back[j]; line.append(j)
    pts = [(x, ys[j]) for x, j in zip(xs, reversed(line))]
    for _ in range(2): pts = smooth(even(pts, STEP), 230 / STEP)
    return even(pts, STEP)


def even(pts, step):
    out, left = [pts[0]], step
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        l = math.hypot(bx - ax, by - ay); at = 0
        while l - at >= left: at += left; out.append((lerp(ax, bx, at / l), lerp(ay, by, at / l))); left = step
        left -= l - at
    return out


def smooth(pts, s):
    n = int(s * 2.5); k = [math.exp(-(i / s) ** 2 / 2) for i in range(-n, n + 1)]; out = []
    for i in range(len(pts)):
        m = min(i, len(pts) - 1 - i, n); w = k[n - m:n + m + 1]; t = sum(w)
        out.append(tuple(sum(a * pts[i - m + q][c] for q, a in enumerate(w)) / t for c in (0, 1)))
    return out


def shape(pts, ground, seed=8):
    """The rows: x, y, side (unit vector to the right of the flow), level, half (width of the water), deep, white, speed, banks (left and right of the flow), s."""
    rnd = random.Random(seed); n = len(pts); rows = []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 3)], pts[min(n - 1, i + 3)]; l = math.hypot(b[0] - a[0], b[1] - a[1])
        rows.append(dict(x=x, y=y, tx=(b[0] - a[0]) / l, ty=(b[1] - a[1]) / l, s=i * STEP))
    for i, r in enumerate(rows):
        a, b = rows[max(0, i - 6)], rows[min(n - 1, i + 6)]
        turn = math.atan2(a['tx'] * b['ty'] - a['ty'] * b['tx'], a['tx'] * b['tx'] + a['ty'] * b['ty'])
        r['radius'] = max(1., (b['s'] - a['s']) / max(abs(turn), 1e-4)); r['bend'] = clamp(turn * 1400 / (b['s'] - a['s']), -1, 1)   # above 0 it turns towards its side vector
        r['sx'], r['sy'] = -r['ty'], r['tx']
    side = lambda r, d: ground(r['x'] + r['sx'] * d, r['y'] + r['sy'] * d)
    raw = [min(side(r, d) for d in (-260, -130, 0, 130, 260)) for r in rows]
    low = [min(raw[max(0, i - 6):i + 7]) for i in range(n)]
    # What the land allows: never uphill, a hand's breadth and more under the lowest ground beside it.
    allow = []
    for g in low: allow.append(min(g - 24, allow[-1] - .0016 * STEP) if allow else g - 24)
    fall = [(allow[max(0, i - 24)] - allow[min(n - 1, i + 24)]) / (STEP * (min(n - 1, i + 24) - max(0, i - 24))) for i in range(n)]
    # Water does not run down an even slope: it stands in a pool, goes over its lip, and stands again.
    level, white, i = [allow[0]], [.2], 1
    def lip(f): return rnd.uniform(5, 9) if f < .012 else rnd.uniform(10, 18) if f < .045 else rnd.uniform(18, 40)
    drop = lip(fall[0])
    while i < n:
        now = level[-1] - .0009 * STEP
        if now - allow[i] < drop and now < low[i] - 9: level.append(now); white.append(white[-1] * .68); i += 1; continue
        run = 7 if fall[i] < .012 else 5 if fall[i] < .045 else 3
        to = min(allow[min(n - 1, i + run)], low[min(n - 1, i + run)] - 24); high = level[-1] - to
        for k in range(1, run + 1):
            if i >= n: break
            level.append(lerp(now, to, ease(k / run))); white.append(max(white[-1] * .68, clamp(.22 + high / 34, 0, 1))); i += 1
        drop = lip(fall[min(i, n - 1)])
    ragged = wave(6, (310, 740, 1900)), wave(7, (350, 820, 2100))
    broad, dip = wave(3, (900, 1700, 2900)), wave(4, (700, 1300))
    for i, r in enumerate(rows):
        steep = clamp(fall[i] / .06, 0, 1); head = ease(i / 40)
        slope = (level[max(0, i - 2)] - level[min(n - 1, i + 2)]) / (4 * STEP); after = max(white[max(0, i - 14):i + 1])
        r['level'], r['white'] = level[i], white[i]
        r['half'] = lerp(55, clamp(170 + 48 * broad(r['s']), 105, 235) * (1 - .3 * steep) * (1 + .16 * after * (white[i] < .5)), head)
        r['deep'] = lerp(8, clamp(27 + 9 * dip(r['s']), 14, 40), head) * (1 - .62 * clamp(slope / .05, 0, 1)) + 17 * after * (white[i] < after * .7) * head
    for key, w in (('half', 5), ('deep', 3)):
        was = [r[key] for r in rows]
        for i, r in enumerate(rows): part = was[max(0, i - w):i + w + 1]; r[key] = sum(part) / len(part)
    for i, r in enumerate(rows):
        r['speed'] = clamp(9000 / (r['half'] * r['deep'] / 45.) / 2.6, 14, 60) + 95 * r['white']
        # The outer side of a bend is eaten away and stands steep; on the inner one the water leaves a flat of gravel.
        r['banks'] = []
        for k in (0, 1):
            cut = side(r, (-1, 1)[k] * (r['half'] + 200)) - r['level']
            r['banks'].append(clamp(cut * 1.45, 90, 380) * clamp(1 + .75 * (-1, 1)[k] * r['bend'] + .42 * ragged[k](r['s']), .5, 2.1) * lerp(.55, 1, ease(i / 40)))
    for k in (0, 1):
        was = [r['banks'][k] for r in rows]
        for i, r in enumerate(rows):
            part = was[max(0, i - 7):i + 8]; b = clamp(sum(part) / len(part), 60, 430)
            r['banks'][k] = max(55., min(b, r['radius'] * .86 - r['half'])) if r['bend'] * (-1, 1)[k] > 0 else b   # inside a bend the rows must not cross
    return rows


IN, OUT = (-1, -.8, -.55, -.28, 0, .28, .55, .8, 1), (.12, .3, .55, .8, 1.)


def askew(rows, i, d, key):
    """A lip is never straight across: stones hold the water back here and let it go there. The level or the whiteness as it is at this side."""
    at = clamp(i + 7 * (grain(d / 52 + 7, rows[i]['s'] / 240) - .5) + 2.4 * (grain(d / 21, rows[i]['s'] / 90) - .5), 0, len(rows) - 1.001); k = int(at)
    return lerp(rows[k][key], rows[k + 1][key], at - k)


def bed(rows, ground, dug=None):
    """The bed and its banks: per row 21 points across, their colour (r how deep under water, g how wet, b how far up the bank).
    dug: the land after it was cut, whose metre-wide facets must stay under all this."""
    points, uv, colour = [], [], []
    for i, r in enumerate(rows):
        w, (left, right) = r['half'], r['banks']
        across = [-(w + left + 70)] + [-(w + left * o) for o in reversed(OUT)] + [w * f for f in IN] + [w + right * o for o in OUT] + [w + right + 70]
        for d in across:
            b = left if d < 0 else right; x, y = r['x'] + r['sx'] * d, r['y'] + r['sy'] * d; e = abs(d); t = clamp((e - w) / b, 0, 1); rough = grain(x / 38, y / 38) - .5; top = askew(rows, i, d, 'level')
            if e <= w: z = top - r['deep'] * (1 - (e / w) ** 2.2) + rough * 5 * (1 - (e / w) ** 4) - 1
            else:
                g = ground(x, y); z = lerp(top - 1, g, ease(t)) + rough * 9 * 4 * t * (1 - t)
                z = g - 16 if e > w + b + 1 else g - 1 if t > .999 else z
            if dug and t < .97: z = max(z, dug(x, y) + 3)
            points.append((x, y, z)); uv.append((d / 100, r['s'] / 100))
            colour.append((clamp((r['level'] - z) / 60, 0, 1), clamp(1 - (z - r['level'] - 3) / 26, 0, 1), t, 1))
    return points, uv, colour, 21


def water(rows, stones):
    """The surface: 11 points across, a little wider than the water so that the bank makes the edge. Colour: r speed (of 2 m/s), g foam, b depth (of 60 cm)."""
    points, uv, colour, cols = [], [], [], 11
    wake = {}
    for x, y, z, r, i, d in stones:   # white behind every stone that stands out of the water
        if abs(d) > rows[i]['half'] + r * .5 or r < 13 or z + r * .55 < rows[i]['level']: continue
        for k in range(i - int(r / STEP) - 1, min(len(rows), i + int(r * 4.5 / STEP) + 2)):
            if k >= 0: wake.setdefault(k, []).append((rows[k]['s'] - rows[i]['s'], d, r, rows[i]['speed']))
    for i, r in enumerate(rows):
        w = r['half'] + 22
        for c in range(cols):
            f = 2 * c / (cols - 1) - 1; d = f * w; x, y = r['x'] + r['sx'] * d, r['y'] + r['sy'] * d
            foam = askew(rows, i, d, 'white') * (.55 + .6 * grain(x / 45, y / 45)) * (1 - .35 * abs(f))
            for ds, sd, sr, v in wake.get(i, ()):
                near = 1 - abs(d - sd) / (sr * .95 + max(0, ds) * .16)
                if near > 0: foam = max(foam, near * (.95 if ds < 0 else .9 * (1 - ds / (sr * 4.8))) * clamp(v / 55, .25, 1))
            deep = r['deep'] * max(0, 1 - abs(d / r['half']) ** 2.2)
            points.append((x, y, askew(rows, i, d, 'level') + r['white'] * (grain(x / 22, y / 22) - .5) * 5))
            uv.append((d / 100, r['s'] / 100)); colour.append((clamp(r['speed'] * (1 - .7 * f * f) / 200, 0, 1), clamp(foam, 0, 1), clamp(deep / 60, 0, 1), 1))
    return points, uv, colour, cols


def stones(rows, ground, seed=21):
    """Where stones lie: x, y, z of the ground under each, radius, row, distance from the middle."""
    rnd = random.Random(seed); out = []; n = len(rows)
    def put(i, d, r):
        i = int(clamp(i, 0, n - 1)); q = rows[i]; x, y = q['x'] + q['sx'] * d, q['y'] + q['sy'] * d; e = abs(d)
        if any(math.hypot(x - a, y - b) < (r + c) * .8 for a, b, _, c, _, _ in out[-60:]): return
        z = q['level'] - q['deep'] * (1 - (e / q['half']) ** 2.2) if e < q['half'] else lerp(q['level'], ground(x, y), ease((e - q['half']) / q['banks'][d > 0]))
        out.append((x, y, z, r, i, d))
    for a in range(9): put(a * 2.2, (-1) ** a * rnd.uniform(30, 120), rnd.uniform(48, 105))   # the spring comes out from under these
    for i in range(20, n):
        q = rows[i]; w = q['half']; edge = rnd.choice((-1, 1))
        if rnd.random() < .16: put(i, edge * rnd.uniform(w * .72, w + 45), rnd.uniform(9, 24))
        if rnd.random() < .06: put(i, rnd.uniform(-.8, .8) * w, rnd.uniform(8, 20))
        if rnd.random() < .018: put(i, edge * rnd.uniform(w * .75, w + 60), rnd.uniform(34, 78))
        if q['white'] > .45 and q['white'] > rows[i - 1]['white'] + .1:   # the lip a pool stands behind
            for f in (-1.02, -.7, -.35, .05, .4, .72, 1.03):
                if rnd.random() < .5 + .45 * q['white']: put(i + rnd.randint(-1, 2), f * w + rnd.uniform(-12, 12), rnd.uniform(14, 24) * (1 + q['white'] * (.5 if abs(f) < .6 else 1.3)))
    return out


def sheet(cols, count):
    """Triangles of a grid of rows by cols; which way round is settled where the mesh is made."""
    out = []
    for i in range(count - 1):
        for c in range(cols - 1):
            a = i * cols + c; out += [a, a + 1, a + cols, a + 1, a + cols + 1, a + cols]
    return out


if __name__ == '__main__':
    roll = [wave(k, (6000, 9100)) for k in (1, 2)]
    def ground(x, y):   # what build_plains.py makes of this corner: the hill, the hollow, a gentle roll
        z = 12 * (roll[0](x) + roll[1](y))
        for px, py, reach, lift in [(16500, 14800, 8700 * f, 240) for f in (1, .82, .65, .49, .32)] + [(9000, 16000, 3000, -190), (-13600, 4500, 9400, 280)]:
            z += lift * (1 - ease((math.hypot(x - px, y - py) / reach - .6) / .4))
        return z
    rnd = random.Random(2); trees = [(rnd.uniform(-20000, 14000), rnd.uniform(12500, 15700), 35) for _ in range(150)]
    beds = [(10200, 12300, 900), (2600, 15800, 900), (4854, 12368, 700), (8800, 15900, 1300), (8300, 14500, 600)]
    rows = shape(route(trees, beds), ground); rocks = stones(rows, ground)
    p, _, c, n = bed(rows, ground); q, _, f, m = water(rows, rocks)
    up = max(b['level'] - a['level'] for a, b in zip(rows, rows[1:]))
    over = [r for r in rows if r['level'] > min(ground(r['x'] + r['sx'] * d, r['y'] + r['sy'] * d) for d in (-r['half'], 0, r['half']))]
    print(f"{len(rows) * STEP / 100:.0f} m, falls {(rows[0]['level'] - rows[-1]['level']) / 100:.1f} m, uphill {max(0, up):.1f} cm, over its banks {len(over)} rows")
    print('half width', *(f"{min(r['half'] for r in rows):.0f}-{max(r['half'] for r in rows):.0f}",), ' depth', f"{min(r['deep'] for r in rows):.0f}-{max(r['deep'] for r in rows):.0f}", ' bank', f"{min(min(r['banks']) for r in rows):.0f}-{max(max(r['banks']) for r in rows):.0f}",
          ' speed', f"{min(r['speed'] for r in rows):.0f}-{max(r['speed'] for r in rows):.0f}", ' lips', sum(b['white'] > a['white'] + .1 for a, b in zip(rows, rows[1:])))
    print('tightest bend', f"{min(r['radius'] for r in rows) / 100:.1f} m, bank reaches past it in", sum(r['radius'] < r['half'] + r['banks'][r['bend'] > 0] for r in rows), 'rows')
    print('nearest bed', f"{min(math.hypot(r['x'] - x, r['y'] - y) - k - r['half'] for r in rows for x, y, k in beds) / 100:.1f} m from the water;", 'trees in it', sum(min(math.hypot(r['x'] - x, r['y'] - y) - r['half'] for r in rows) < 60 for x, y, _ in trees), 'of', len(trees))
    print('stones', len(rocks), ' bed points', len(p), ' water points', len(q), ' cut under the land', f"{max(ground(r['x'], r['y']) - r['level'] for r in rows):.0f} cm at most")
