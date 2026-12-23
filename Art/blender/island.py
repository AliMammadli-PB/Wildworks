"""What the sea and the years left on the island: the wreck of the Sevil, its cargo, driftwood. Shapes made here, surfaces from scans (Poly Haven, ambientCG: CC0).
  python3 Tools/fetch_polyhaven.py && python3 Tools/fetch_ambientcg.py
  blender -b -P Art/blender/island.py [-- names]
Writes Art/genesis/found/GX_<Name>.glb, as found.py does. The ship lies along X, bow to +X; both halves have the same origin (amidships, on the sand), so that they fit when put in one place, and may be moved apart."""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from found import *
import found
from PIL import Image, ImageDraw, ImageFont, ImageFilter
pieces.clear()
MADE = SRC / 'made'; MADE.mkdir(parents=True, exist_ok=True)   # pictures put together here, on their way into the models
rng = np.random.default_rng(7)

# ---- rusty paint
def cloud(n, beta=1.6, stretch=(1, 1), seed=0): # fractal noise that repeats at its edges, 0..1 evenly spread
    r = np.random.default_rng(seed); fy, fx = np.meshgrid(np.fft.fftfreq(n) * n * stretch[1], np.fft.rfftfreq(n) * n * stretch[0], indexing='ij'); k = np.hypot(fx, fy); k[0, 0] = 1e9
    a = np.fft.irfft2(np.fft.rfft2(r.standard_normal((n, n))) / k ** beta, s=(n, n)); q = np.quantile(a, np.linspace(0, 1, 257)); return np.interp(a, q, np.linspace(0, 1, 257)).astype('f')
def big(a, n): return np.asarray(Image.fromarray(a).resize((n, n) if isinstance(n, int) else n, Image.BICUBIC), 'f')
def photo(name, kind, n, gray=False): return np.asarray(Image.open(SRC / name / f'{name}_{kind}.jpg').convert('L' if gray else 'RGB').resize((n, n), Image.LANCZOS), 'f') / 255
def ramp(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def save(a, name, q=93): return keep(Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')), MADE / name, q)
def keep(im, p, q=93): t = p.with_name(f'{os.getpid()}_{p.name}'); im.save(t, quality=q); os.replace(t, p); return p   # whole at once: another run may be reading it
def rust(n): # the rust alone, without the rest of blue paint in the photograph
    c = photo('rusty_metal_05', 'Diffuse', n); d = photo('rusty_metal_04', 'Diffuse', n); blue = ramp(c[..., 2] - c[..., 0], -.12, .02)[..., None]; return c * (1 - blue) + np.array([.34, .2, .13], 'f') * (.7 + c[..., :1] * .6) * blue, ramp(d.mean(-1), .22, .52)   # and where paint would still hold on
def rusty(name, color, worn, n=2048, k=.5, grime=.25):
    """A tile of painted steel, 2.5 m; worn: 0 new .. 1 bare"""
    if 'rusty_' + name not in mats:
        r, hold = rust(n); f = big(cloud(1024, 1.35, seed=len(name) + int(worn * 100)), n); keep = ramp(hold * .55 + f * .8 - worn * 1.25, -.05, .06); halo = ramp(hold * .4 + f * .8 - worn * 1.25, .0, .28)[..., None]; keep = keep[..., None]
        p = np.array(color, 'f') / 255 * (1 - grime * big(cloud(1024, 1.5, (2.5, .5), 3), n)[..., None]); p = p * halo + (p * .55 + np.array([.40, .22, .11], 'f') * .45) * (1 - halo)
        nm = photo('rusty_metal_04', 'nor_gl', n // 2) * .5 + photo('rusty_metal_05', 'nor_gl', n // 2) * .5; ro = np.repeat((.84 - (.84 - k) * keep), 3, -1)[::2, ::2]
        mats['rusty_' + name] = surface('Steel' + name, picture(save(r * (1 - keep) + p * keep, name + '_c.jpg')), picture(save(nm, name + '_n.jpg'), data=True), picture(save(ro, name + '_r.jpg'), data=True))
    return mats['rusty_' + name]
WHITE, RED, BLUE, DARK, GREY = (206, 200, 184), (134, 44, 30), (40, 78, 98), (58, 62, 62), (122, 126, 122)
white, deck_, bare, yard = (lambda: rusty('White', WHITE, .30)), (lambda: rusty('Deck', (84, 60, 48), .55)), (lambda: rusty('Bare', DARK, .93)), (lambda: rusty('Buff', (178, 138, 74), .42))
def once(name, make):
    if name not in mats: mats[name] = make()
    return mats[name]
glass, black = (lambda: once('glass', lambda: flat('SeaGlass', (.018, .03, .032), .12))), (lambda: once('black', lambda: flat('Hollow', (.008, .008, .009), .95)))

# ---- shapes; centimetres
TILE = 250.
def solid(verts, faces, mat, tile=TILE, smooth=False): # each face gets the picture at its true size
    uv, V = [], [Vector(v) for v in verts]
    for f in faces:
        n = (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]]); a = max(range(3), key=lambda i: abs(n[i])); x, y = ((1, 2), (0, 2), (0, 1))[a]; uv += [(V[i][x] / tile, V[i][y] / tile) for i in f]
    o = mesh('solid', V, faces, mat, uv, smooth); parts.append(o); return o
QUADS = [(4, 5, 6, 7), (3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
def box(at, size, mat, turn=(0, 0, 0), tile=TILE):
    from mathutils import Euler
    R = Euler(turn).to_matrix(); w, d, h = (s / 2 for s in size); o = solid([(x * w, y * d, z * h) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], QUADS, mat, tile); u = o.data.uv_layers[0].data; j = (at[0] * .37 + at[1] * .61) / tile
    for q in u: q.uv = (q.uv[0] + j, q.uv[1] + at[2] / tile)
    o.data.transform(Matrix.Translation(Vector(at) * .01) @ R.to_4x4()); return o
def rod(a, b, r, mat, sides=8): return pipe([a, b], r, mat, sides, (max(.1, 2 * pi * r / TILE), TILE))
def fence(q, mat, h=100, gap=130, gone=.12, rails=3, r=2.): # a rail along points on a deck
    q = [Vector(p) for p in q]
    for a, b in zip(q, q[1:]):
        n = max(1, round((b - a).length / gap)); foot = [a.lerp(b, i / n) for i in range(n + 1)]; tip = [p + Vector((rnd(-3, 3), rnd(-3, 3), h)) for p in foot]
        for i in range(n + 1):
            if random.random() > gone: rod(foot[i], tip[i], r, mat, 6)
        for k in range(rails):
            t = (k + 1) / rails
            for i in range(n):
                if random.random() > gone: rod(foot[i].lerp(tip[i], t), foot[i + 1].lerp(tip[i + 1], t) + Vector((0, 0, rnd(-4, 1))), r * .8, mat, 6)

# ---- the hull. s: 0 at the stern .. x in metres from -20 to 20; v: 0 at the keel .. 1 at the top edge
def sheer(x): return 5.4 + 1.9 * (max(0, x - 4) / 16) ** 2 + .7 * (max(0, -x - 10) / 10) ** 2
def half(x): # half the width at the top edge
    if x > 5: return max(.04, 4.4 * (1 - ((x - 5) / 15) ** 2.7) ** .75)
    return 4.4 - .95 * (max(0, -x - 9) / 11) ** 2
def section(x, v):
    """Where the plating is, in metres"""
    H, B = sheer(x), half(x); g = v * 9.2   # amidships: flat floor, round bilge, upright side
    if g < 3.3: m = (g / 4.4, 0.)
    elif g < 4.9: a = (g - 3.3) / 1.6 * pi / 2; m = ((3.3 + 1.1 * sin(a)) / 4.4, 1.1 * (1 - cos(a)) / 5.4)
    else: m = (1., (1.1 + (g - 4.9) * 1.0) / 5.4)
    if x > 0: w = min(1, max(0, (x - 3) / 14)); w = w * w * (3 - 2 * w); e = (.10 * v + .90 * v ** 2.1, v)
    else: w = min(1, max(0, (-x - 7) / 12)); w = w * w * (3 - 2 * w); t = min(1, max(0, (v - .26) / .42)); e = (.02 + .98 * t * t * (3 - 2 * t), v)
    y, z = (m[0] * (1 - w) + e[0] * w) * B, (m[1] * (1 - w) + e[1] * w) * H; lean = 1 - z / H
    if x > 8: x -= lean * 3.2 * ((x - 8) / 12) ** 2
    if x < -10: x += lean * 3.4 * ((-x - 10) / 10) ** 2
    return Vector((x, y, z))
def n2(a, b=0., c=0.): return noise.noise(Vector((a, b, c)))
def tear(v, side, half_): # where the plating ends, in metres along the ship
    c = v * 7; k = 11 * side + (40 if half_ > 0 else 0); step = n2(math.floor(c) * 3.7 + .5, k + .3) * 2.6
    return half_ * (1.9 + (1 - v) * .5) + step * .55 + 1.1 * n2(v * 3.1, k) + .5 * n2(v * 13, k + 5) + .22 * n2(v * 41, k + 9)
def cut(grid, field, faces): # the part of a net of quads where field > 0, cut along its zero; grid: points, faces: their numbers
    V, val, new, out = list(grid), list(field), {}, []
    for f in faces:
        g = []
        for a, b in zip(f, f[1:] + f[:1]):
            if val[a] > 0: g.append(a)
            if (val[a] > 0) != (val[b] > 0):
                k = (min(a, b), max(a, b))
                if k not in new: t = val[k[0]] / (val[k[0]] - val[k[1]]); t = min(.98, max(.02, t)); new[k] = len(V); V.append([p + (q - p) * t for p, q in zip(V[k[0]], V[k[1]])])
                g.append(new[k])
        if len(g) > 2: out.append(tuple(g))
    return V, out
def sheet(V, faces, uv, mats_, thick, inside=8.): # a plate with an inner side of its own surface
    used = sorted({i for f in faces for i in f}); at = {i: k for k, i in enumerate(used)}; o = mesh('sheet', [V[i] for i in used], [tuple(at[i] for i in f) for f in faces], mats_[0], [uv[i] for f in faces for i in f]); o.data.materials.append(mats_[1])
    bpy.context.view_layer.objects.active = o; m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = thick * .01; m.offset = -1; m.material_offset = m.material_offset_rim = 1; bpy.ops.object.modifier_apply(modifier='s')
    u = o.data.uv_layers[0].data
    for p in o.data.polygons:
        if p.material_index == 1:
            for i in p.loop_indices: u[i].uv = u[i].uv * inside
    parts.append(o); return o
def skin(x0): # the painted side of one half of the ship: 20 m along by 10 m up, port above, starboard below
    n = 4096; h = n // 2; px = 20 / n; r, hold = rust(2048); tile = lambda a: np.tile(a[::2, ::2], (4, 4) + (1,) * (a.ndim - 2))
    xs = x0 + (np.arange(n) + .5) * px; gx, gv = np.linspace(x0, x0 + 20, 81), np.linspace(0, 1, 61); z = np.array([[section(x, v).z for x in gx] for v in gv[::-1]], 'f'); z = np.asarray(Image.fromarray(z).resize((n, h), Image.BICUBIC), 'f'); v = np.linspace(1, 0, h, dtype='f')[:, None]; top = np.interp(xs, gx, [sheer(x) for x in gx]).astype('f')[None]
    out = []
    for side in (1, 0): # port first: it is the upper half of the picture
        s = 20 + side * 5 + (100 if x0 < 0 else 0); f = big(cloud(1024, 1.45, seed=s), n)[:h]; fine = tile(hold)[:h]; run = big(cloud(1024, 1.0, (3.2, .22), s + 1), n)[:h]; long = big(cloud(1024, 1.7, seed=s + 2), n)[h:]
        wl = 2.75 + .05 * (long - .5); sx = (xs + .8 * (np.floor(v * 6.2) % 2)) % 2.4; seam = np.minimum(np.abs(sx - 1.2), 9.) ; sv = np.abs((v * 6.2) % 1 - .5) * 10 / 6.2; weld = np.minimum(np.abs(seam), np.abs(sv - 5 / 6.2))   # metres to the nearest weld
        blue, red, wht = (np.array(c, 'f') / 255 for c in (BLUE, RED, WHITE)); a = ramp(z, wl - .012, wl + .012)[..., None]; b = ramp(z - (top - 1.0), -.01, .01)[..., None]; line = (ramp(np.abs(z - wl - .10), .055, .045))[..., None]
        p = red * (1 - a) + blue * a; p = p * (1 - line) + wht * line; p = p * (1 - b) + wht * b
        spare = 0.
        if x0 >= 0:
            t = Image.new('L', (n, h)); d = ImageDraw.Draw(t); F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(1.05 / px))
            d.text(((15.1 - x0) / px, h * .22), 'SEVİL', 255, F, anchor='mm')
            q = np.asarray(t, 'f') / 255
            if side: c = int((15.1 - x0) / px); w = int(3.2 / px); q = q.copy(); q[:, c - w:c + w] = q[:, c - w:c + w][:, ::-1]
            p = p * (1 - q[..., None]) + wht * .95 * q[..., None]; spare = .30 * ramp(np.abs(xs[None] - 15.1), 3.4, 2.) * ramp(np.abs(v - .78), .2, .1)
        p = p * (.80 + .34 * long[..., None])                                                    # bleached by the sun here, dirty there
        age = .46 + .20 * ramp(z, wl + .7, wl - .1) - .10 * ramp(z, wl + 1, wl + 2.4) + .22 * ramp(run, .55, .95) * ramp(z, top, top - 2.2) + .25 * ramp(weld, .10, .0) + .12 * ramp(np.abs(xs[None]), 5, 1)
        keep = fine * .35 + f * .9 - (age - spare) * 1.1; halo = ramp(keep, .0, .3)[..., None]; keep = ramp(keep, -.03, .04)[..., None]; p = p * (.55 + .45 * halo) + np.array([.42, .23, .11], 'f') * .42 * (1 - halo)
        c = tile(r)[:h] * (.75 + .4 * long[..., None]) * (1 - keep) + p * keep
        streak = (ramp(run, .62, .98) * ramp(z, wl - .3, wl + 1.2) * (.55 - spare))[..., None]; c = c * (1 - streak) + np.array([.36, .19, .09], 'f') * streak
        weed = (ramp(z + .5 * f + .3 * fine, wl + .1, wl - 1.) * .55 * ramp(f, .2, .6))[..., None]; c = c * (1 - weed) + np.array([.20, .20, .12], 'f') * (.6 + .6 * fine[..., None]) * weed
        shell_ = ramp(f * .5 + fine * .5, .42, .62) * ramp(z, wl + .15, wl - .35) * ramp(z, .9, 1.5); dots = tile(big((np.random.default_rng(s).random((512, 512)) * 255).astype('u1'), 2048) / 255)[:h]; shell_ = (shell_ * ramp(dots, .60, .74))[..., None]; c = c * (1 - .8 * shell_) + np.array([.56, .53, .45], 'f') * (.7 + .4 * dots[..., None]) * .8 * shell_   # barnacles where the sea stood
        sand = (ramp(z + .55 * (long - .5) + .35 * (f - .5), 2.15, 1.25) * (.45 + .5 * fine))[..., None] * .8; c = c * (1 - sand) + np.array([.50, .42, .30], 'f') * (.85 + .2 * long[..., None]) * sand   # the beach has blown against it
        hgt = 1.2 * shell_[..., 0] + 1.0 * ramp(weld, .022, .004) + 1.3 * np.cos(2 * pi * xs / .6).astype('f')[None] * (.4 + long) + .10 * keep[..., 0]       # centimetres: welds, plates pressed in between the ribs, paint
        out.append((c, hgt[::2, ::2], (.86 - .36 * keep)[::2, ::2]))
    c = np.concatenate([q[0] for q in out]); g = np.concatenate([q[1] for q in out]); ro = np.concatenate([q[2] for q in out]); m = n // 2; cm = 2000 / m
    nm = np.tile(photo('rusty_metal_04', 'nor_gl', 256), (8, 8, 1)) * 2 - 1; nm[..., 0] -= (np.roll(g, -1, 1) - np.roll(g, 1, 1)) / (2 * cm); nm[..., 1] -= (np.roll(g, 1, 0) - np.roll(g, -1, 0)) / (2 * cm); nm /= np.linalg.norm(nm, axis=-1, keepdims=True)
    k = 'bow' if x0 >= 0 else 'stern'
    return surface('Hull' + k.title(), picture(save(c, k + '_c.jpg', 92)), picture(save(nm * .5 + .5, k + '_n.jpg'), data=True), picture(save(np.repeat(ro, 3, -1), k + '_r.jpg'), data=True))
def shell(half_):
    """Plating, ribs, deck beams; half_: 1 bow, -1 stern"""
    x0 = 0 if half_ > 0 else -20; m, rusted = skin(x0), bare(); nx, nv = 84, 46; lo, hi = (-1.4, 20) if half_ > 0 else (-20, 1.4)
    for side in (1, -1):
        G, F = [], []; k = 3 * side
        for i in range(nx + 1):
            x = lo + (hi - lo) * i / nx
            for j in range(nv + 1):
                v = j / nv; e = (x - tear(v, side, half_)) * half_; p = section(x, v); q = Vector((p.x, p.y * side, p.z)) * 100
                near = math.exp(-max(0, e) / .7); a = section(x, min(1, v + .02)) - section(x, max(0, v - .02)); out = Vector((0, a.z, -a.y)).normalized(); out.y *= side; q += out * (near * 34 * n2(v * 4.3, k, half_ * 3) + 5 * n2(x * .5, v * 5, k) * ramp(abs(p.z - deckz(x)), .12, .7))   # bent where it tore, dented elsewhere
                hole = .47 + .5 * ramp(abs(x), 4, 11) - (n2(x * .9, v * 7, k + 20) + .45 * n2(x * 2.6, v * 20, k + 8)); G.append((*q, (x - x0) / 20, (.5 if side > 0 else 0) + v * .5)); F.append(min(e, hole * .8))
        faces = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nx) for j in range(nv)]
        if side > 0: faces = [f[::-1] for f in faces]
        V, f = cut(G, F, faces); sheet([v[:3] for v in V], f, [v[3:] for v in V], (m, rusted), 2.6)
        for i in range(int(-1.8 / .65) if half_ > 0 else int(-18 / .65), int(18 / .65) if half_ > 0 else int(1.8 / .65) + 1):   # ribs; beyond the tear some still stand
            x = i * .65; over = [tear(v / 20, side, half_) for v in range(21)]; free = (x - sum(over) / 21) * half_; top = .985 if free > .8 else max(.2, min(.95, .62 + free * .16 + .6 * n2(i * 1.7, k)))
            rib(x, .0, top, side, rusted, bend=0 if free > .8 else 26 * n2(i * 2.3, k + 2))
    return m
def rib(x, v0, v1, side, mat, bend=0.):
    n = max(4, int((v1 - v0) * 13)); web, fl = [], []
    for i in range(n + 1):
        v = v0 + (v1 - v0) * i / n; p = section(x, v); a = section(x, min(1, v + .03)) - section(x, max(0, v - .03)); a = Vector((0, a.y, a.z)).normalized(); inn = Vector((0, -a.z, a.y)); p = Vector((x, p.y, p.z)) if abs(x) < 8 else p; p = p * 100 + Vector((bend * (i / n) ** 2, 0, 0))
        w = min(17, max(2, p.y * .8)); b, c = p + inn * 2.5, p + inn * w; q = [b + Vector((-.7, 0, 0)), b + Vector((.7, 0, 0)), c + Vector((.7, 0, 0)), c + Vector((-.7, 0, 0))]; web += q; q = [c + Vector((-.7, 0, 0)), c + Vector((8, 0, 0)), c + Vector((8, 0, 0)) + inn * 1.4, c + Vector((-.7, 0, 0)) + inn * 1.4]; fl += q
    for pts in (web, fl): f = [(k * 4 + a, k * 4 + (a + 1) % 4, k * 4 + 4 + (a + 1) % 4, k * 4 + 4 + a) for k in range(n) for a in range(4)] + [(3, 2, 1, 0), tuple(n * 4 + a for a in range(4))]; solid([(p.x, p.y * side, p.z) for p in pts], f if side > 0 else [g[::-1] for g in f], mat)
def deckz(x): return sheer(x) - .95
def deck(half_, lo, hi, hatch, mat):
    G, F, n, m = [], [], int((hi - lo) / .3), 30
    for i in range(n + 1):
        x = lo + (hi - lo) * i / n
        for j in range(m + 1):
            s = j / m * 2 - 1; w = max(.02, inside_(x, deckz(x)) - .02); y = s * w; e = (x - tear(.86 + .1 * n2(s * 2, 3), 1 if s > 0 else -1, half_)) * half_ - .3 + 1.3 * n2(s * 2.3, 7, half_) + .4 * n2(s * 8, 1, half_); sag = -34 * math.exp(-max(0, e) / .9) * (.6 + n2(s * 2, 9)); h = max(abs(x - (hatch[0] + hatch[1]) / 2) - (hatch[1] - hatch[0]) / 2, abs(y) - hatch[2]) if hatch else 1; hole = .5 - n2(x * .8, y * .8, 31) - .4 * n2(x * 3, y * 3, 2)
            G.append((x * 100, y * 100, deckz(x) * 100 + sag + 4 * (1 - s * s), x / 2.5, y / 2.5)); F.append(min(e, h, hole))
    V, f = cut(G, F, [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n) for j in range(m)]); sheet([v[:3] for v in V], f, [v[3:] for v in V], (mat, bare()), 2., 1.)
    for i in range(int(lo / .65), int(hi / .65)):
        x = i * .65; w = inside_(x, deckz(x)) - .2
        if (x - 2.4 * half_) * half_ < 0: continue
        for a, b in ((-w, -hatch[2]), (hatch[2], w)) if hatch and hatch[0] < x < hatch[1] else ((-w, w),): box((x * 100, (a + b) * 50, deckz(x) * 100 - 12), (1.4, (b - a) * 100, 18), bare())
    if hatch:
        a, b, c = (h * 100 for h in hatch); z = deckz(sum(hatch[:2]) / 2) * 100 + 28
        for s in (-1, 1): box(((a + b) / 2, s * c, z), (b - a, 3, 78), mat); box((a if s < 0 else b, 0, z), (3, 2 * c, 78), mat); box(((a + b) / 2, s * (c + 5), z + 36), (b - a, 9, 3), mat)
def inside_(x, z): # half the width at a height
    lo, hi = 0., 1.
    for _ in range(22):
        q = (lo + hi) / 2; lo, hi = (q, hi) if section(x, q).z < z else (lo, q)
    return section(x, hi).y
def edge(half_, side, lo, hi, mat): # the rail on top of the plating
    pts = [section(lo + (hi - lo) * i / 30, 1) * 100 for i in range(31)]; pipe([(p.x, p.y * side, p.z + 1) for p in pts], 6.5, mat, 6, (.2, TILE), flat_=.6)
def rest(heel, sink, turn=0.): # the ship as it lies: leaning, its keel in the sand
    for o in parts: o.data.transform(Matrix.Translation((0, 0, -sink * .01)) @ Matrix.Rotation(turn, 4, 'Y') @ Matrix.Rotation(heel, 4, 'X'))
def chain(q, mat, r=1.7, l=15.):
    q = [Vector(p) for p in q]; d = [0.]
    for a, b in zip(q, q[1:]): d.append(d[-1] + (b - a).length)
    s, k = 0., 0
    while s < d[-1]:
        i = max(j for j in range(len(q) - 1) if d[j] <= s); p = q[i].lerp(q[i + 1], (s - d[i]) / (d[i + 1] - d[i])); w = (q[i + 1] - q[i]).normalized(); u = w.orthogonal().normalized(); u = u if k % 2 else w.cross(u); pipe([p + w * cos(a) * l * .62 + u * sin(a) * l * .34 for a in [j * 2 * pi / 10 for j in range(11)]], r, mat, 5, (.1, 80)); s += l * .92; k += 1
def anchor(at, mat, turn=(0, 0, 0)):
    n = len(parts); box((0, 0, 70), (13, 11, 140), mat); box((0, 0, 4), (26, 70, 24), mat); pipe([(9 * cos(a), 0, 146 + 9 * sin(a)) for a in [k * pi / 6 for k in range(13)]], 2.4, mat, 6, (.1, 80))
    for s in (-1, 1): solid([(-9, s * 24, 0), (9, s * 24, 0), (9, s * 42, 0), (-9, s * 42, 0), (13, s * 30, 78), (17, s * 30, 78), (17, s * 36, 78), (13, s * 36, 78)], QUADS if s > 0 else [q[::-1] for q in QUADS], mat)
    from mathutils import Euler
    [o.data.transform(Matrix.Translation(Vector(at) * .01) @ Euler(turn).to_matrix().to_4x4()) for o in parts[n:]]
def bollard(x, y, z, mat):
    box((x, y, z + 2), (70, 26, 4), mat); [(rod((x + s * 20, y, z), (x + s * 20, y, z + 42), 8, mat, 12), rod((x + s * 20, y, z + 38), (x + s * 20, y, z + 44), 10.5, mat, 12)) for s in (-1, 1)]
@piece('WreckBow')
def f():
    shell(1); d, w, b, y_ = deck_(), white(), bare(), yard(); deck(1, -1.4, 13.6, (4.2, 11., 2.3), d); [edge(1, s, 3.4, 19.9, w) for s in (1, -1)]
    # the raised deck at the bow and the wall in front of it
    top = lambda x: sheer(x) + .05; G, F = [], []; n, m = 20, 10
    for i in range(n + 1):
        x = 13.4 + 6.5 * i / n
        for j in range(m + 1): y = (j / m * 2 - 1) * max(.02, inside_(x, sheer(x) - .02)); G.append((x * 100, y * 100, top(x) * 100 + 5 * (1 - (j / m * 2 - 1) ** 2), x / 2.5, y / 2.5))
    sheet([g[:3] for g in G], [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n) for j in range(m)], [g[3:] for g in G], (d, b), 2., 1.)
    x = 13.45; h = inside_(x, deckz(x)) * 100; z0, z1 = deckz(x) * 100 - 4, top(x) * 100; box((x * 100, 0, (z0 + z1) / 2), (3, 2 * h, z1 - z0), w)
    # an anchor winch, bollards, the mast with its boom down
    z = top(16) * 100; [box((1590, s * 48, z + 26), (62, 7, 52), y_) for s in (-1, 1)]; rod((1590, -84, z + 44), (1590, 84, z + 44), 9, b, 12); [rod((1590, s * 60, z + 44), (1590, s * 82, z + 44), 21, y_, 16) for s in (-1, 1)]; rod((1590, -22, z + 44), (1590, 22, z + 44), 26, y_, 16); box((1545, 0, z + 20), (40, 60, 40), y_)
    [bollard(1760, s * 95, top(17.6) * 100, b) for s in (-1, 1)]; [bollard(q, s * (inside_(q / 100, deckz(q / 100)) * 100 - 42), deckz(q / 100) * 100, b) for s in (-1, 1) for q in (300, 1150)]
    z = deckz(12.4) * 100; pipe([(1240, 0, z - 10), (1240, 0, z + 400), (1236, 3, z + 820)], lambda t: 17 - 7 * t, y_, 14, (.4, TILE)); box((1240, 0, z + 560), (12, 220, 14), y_); box((1240, 0, z + 60), (70, 70, 100), y_); pipe(path((1225, 10, z + 95), (800, 60, z + 88), (330, 180, z + 62), n=4), lambda t: 10 - 3 * abs(2 * t - 1), y_, 10, (.3, TILE))
    pipe(path((1238, 20, z + 700), (1000, 30, z + 330), (700, 80, z + 110), (420, 170, z + 85), n=5), 1.3, b, 5, (.1, 90)); [rod((1236, s * 100, z + 560), (1290 + 60, s * 330, z + 105), 1.2, b, 5) for s in (-1, 1)]
    # what is left of the hatch covers, one slid into the hold
    planks = ph('weathered_planks'); c = deckz(7.6) * 100 + 69
    for i, x in enumerate((455, 530, 905, 980, 1055)): box((x + rnd(-4, 4), rnd(-6, 6), c + rnd(0, 3)), (71, 470, 7), planks, (0, rnd(-.01, .01), rnd(-.03, .03)), 180)
    box((700, -40, c - 180), (71, 470, 7), planks, (.9, .1, .2), 180); fence([(1350, s * 330, top(13.5) * 100) for s in (-1, 1)], w, gone=.1)
    for s in (1, -1): fence([(p.x, p.y * s * .97, p.z) for p in (section(q, 1) * 100 for q in (13.6, 15, 16.4, 17.8, 19, 19.7))], w, gone=.2)
    for s in (1, -1): # anchors: one in its place, the chain of the other ran out
        p = section(17.2, .74) * 100; rod((p.x - 6, (p.y - 22) * s, p.z + 14), (p.x + 4, (p.y + 7) * s, p.z - 2), 17, b, 14)
        if s > 0: anchor((p.x + 6, p.y + 14, p.z - 140), b, (.30, 0, pi / 2))
        else: chain(path((p.x + 4, -p.y - 8, p.z), (p.x + 20, -p.y - 26, p.z - 170), (p.x + 30, -p.y - 60, 150), (p.x + 60, -p.y - 150, 95), n=6), b)
    rest(.20, 105, -.035)
@piece('WreckStern')
def f():
    shell(-1); d, w, b, y_ = deck_(), white(), bare(), yard(); deck(-1, -19.9, 1.4, (-8.6, -3.4, 2.3), d); [edge(-1, s, -19.95, -3.6, w) for s in (1, -1)]
    # the flat stern with the name, from the counter up
    k = [section(-20, .26 + .74 * i / 14) * 100 for i in range(15)]; name = Image.new('RGB', (1024, 1024), BLUE); g = ImageDraw.Draw(name); z = [p.z for p in k]; H, W = z[-1] - z[0], 700.
    g.rectangle((0, 0, 1024, 1024 * 98 / H), fill=WHITE); fnt = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s); t = Image.new('RGBA', (1024, 560)); q = ImageDraw.Draw(t); q.text((512, 170), 'SEVİL', WHITE, fnt(210), anchor='mm'); q.text((512, 400), 'BAKI', WHITE, fnt(150), anchor='mm'); t = t.resize((820, int(560 * W / H * .8))); name.paste(t, (102, int(1024 * 108 / H)), t)
    r, hold = rust(1024); keep = ramp(hold * .5 + cloud(1024, 1.4, seed=77) * .8, .26, .34)[..., None]; pic = save(np.asarray(name, 'f') / 255 * keep * (.8 + .3 * cloud(1024, 1.7, seed=5)[..., None]) + r * (1 - keep), 'transom.jpg'); m = surface('Transom', picture(pic), picture(SRC / 'rusty_metal_04/rusty_metal_04_nor_gl.jpg', data=True), k=.7)
    V = [(p.x, s * p.y, p.z) for p in k for s in (1, -1)]; f = [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(14)]; parts.append(mesh('transom', V, f, m, [((W / 2 - V[i][1]) / W, (V[i][2] - z[0]) / H) for q in f for i in q], False))
    # screw and rudder
    x, z = -1560, 95; rod((x + 130, 0, z), (x - 34, 0, z), 9, b, 12); lump(lambda q: Vector((x - 20, 0, z)) + Vector((q.x * 26, q.y * 15, q.z * 15)), b, (14, 10))
    for i in range(4):
        a = i * pi / 2 + .5; u, t = Vector((0, cos(a), sin(a))), Vector((0, -sin(a), cos(a))); P = [[Vector((x - 20, 0, z)) + u * (12 + 66 * j / 6) + (t * cos(.6) + Vector((1, 0, 0)) * sin(.6 + .3 * (1 - j / 6))) * (c * (8 + 24 * sin(pi * min(1, .12 + .83 * j / 6)))) for c in (-1, 0, 1)] for j in range(7)]; pts = [p for q in P for p in q]; f = [(j * 3 + c, j * 3 + c + 1, j * 3 + c + 4, j * 3 + c + 3) for j in range(6) for c in range(2)]; o = solid(pts, f, b, smooth=True); bpy.context.view_layer.objects.active = o; s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .022; bpy.ops.object.modifier_apply(modifier='s')
    box((-1700, 14, 135), (120, 9, 215), b, (0, 0, .28)); rod((-1650, 0, 230), (-1650, 0, 380), 8, b, 10)
    # the house: two floors, the bridge on top, a funnel behind
    z = deckz(-14) * 100; a, c = -1790, -1090; h1, h2 = 245, 235
    def house(x0, x1, half_w, z0, h, mat): box(((x0 + x1) / 2, 0, z0 + h / 2), (x1 - x0, 2 * half_w, h), mat); box(((x0 + x1) / 2, 0, z0 + h + 3), (x1 - x0 + 46, 2 * half_w + 60, 7), mat)
    def pane(at, w_, h_, face, broken=False): # face: 'x', 'y', '-y'
        turn = {'x': 0, 'y': pi / 2, '-y': -pi / 2, '-x': pi}[face]; n = len(parts); box((0, 0, 0), (2, w_, h_), black() if broken else glass()); [box((1.5, s * (w_ / 2 + 2.5), 0), (5, 5, h_ + 10), w) for s in (-1, 1)]; [box((1.5, 0, s * (h_ / 2 + 2.5)), (5, w_ + 10, 5), w) for s in (-1, 1)]
        [o.data.transform(Matrix.Translation(Vector(at) * .01) @ Matrix.Rotation(turn, 4, 'Z')) for o in parts[n:]]
    def port(at, s): rod((at[0], at[1], at[2]), (at[0], at[1] + s * 3, at[2]), 20, w, 16); rod((at[0], at[1] + s * 1, at[2]), (at[0], at[1] + s * 3.6, at[2]), 15, glass(), 16)
    def door(at, s, open_=0.): # in a side wall
        x, y, q = at; box((x, y + s * 1, q + 92), (76, 3, 176), black()); [box((x + e * 41, y + s * 2, q + 92), (6, 7, 188), w) for e in (-1, 1)]; [box((x, y + s * 2, q + 92 + e * 91), (88, 7, 6), w) for e in (-1, 1)]; n = len(parts); box((38, 0, 92), (76, 5, 174), y_); box((38, 0, 92), (60, 8, 6), y_); rod((66, -9, 80), (66, 9, 104), 1.8, b, 6)
        [o.data.transform(Matrix.Translation((x * .01 - .38, (y + s * 4) * .01, q * .01)) @ Matrix.Rotation(s * open_, 4, 'Z')) for o in parts[n:]]
    house(a, c, 305, z, h1, w); z2 = z + h1 + 6; house(a + 150, c - 20, 265, z2, h2, w); z3 = z2 + h2 + 6; bx0, bx1 = a + 330, c - 40; house(bx0, bx1, 225, z3, 225, w); z4 = z3 + 232
    for s in (1, -1):
        [port((x, s * 306, z + 150), s) for x in (-1730, -1620, -1330, -1220)]; [port((x, s * 266, z2 + 140), s) for x in (-1590, -1480, -1180)]; [pane((x, s * 226, z3 + 142), 84, 74, 'y' if s > 0 else '-y', x == -1190 and s > 0) for x in (-1400, -1295, -1190)]
        door((-1470, s * 305, z), s, 1.9 if s > 0 else 0.); door((-1330, s * 265, z2), s, 0. if s > 0 else .5); fence([(a - 18, s * 328, z2), (c + 18, s * 328, z2)], w); fence([(a + 135, s * 290, z3), (c, s * 290, z3)], w, gone=.25)
        box((bx1 - 62, s * 300, z3 + 2), (120, 150, 7), w); fence([(bx1 - 2, s * 226, z3 + 4), (bx1 - 2, s * 372, z3 + 4), (bx1 - 120, s * 372, z3 + 4)], w, gone=.05)   # wings of the bridge
        for x in (-1700, -1590): pipe(path((x, s * 318, z2), (x, s * 330, z2 + 150), (x, s * 385, z2 + 215), (x, s * 445, z2 + 205), n=4), 6.5, y_, 8, (.2, TILE)); rod((x, s * 442, z2 + 204), (x + rnd(-8, 8), s * 445, z2 + rnd(20, 110)), 1.2, b, 5)   # davits: their boat is gone
    [pane((bx1 + 1, y, z3 + 142), 76, 82, 'x', y in (-88, 176)) for y in (-176, -88, 0, 88, 176)]; [pane((c - 19, y, z2 + 140), 66, 60, 'x') for y in (-170, 0, 170)]; [pane((c + 1, y, z + 145), 60, 52, 'x', y == 90) for y in (-200, 90, 215)]
    fence([(bx1 - 10, y, z4) for y in (-240, 240)], w, 90, gone=.3); m1 = (bx0 + bx1) / 2; rod((m1, 0, z4), (m1 - 20, 0, z4 + 420), 8, y_, 10); rod((m1 - 14, -110, z4 + 290), (m1 - 14, 110, z4 + 290), 4, y_, 8); box((m1 + 20, 0, z4 + 205), (16, 150, 14), w, (0, 0, .5)); rod((m1 + 20, 0, z4 + 150), (m1 + 20, 0, z4 + 200), 5, w, 8); [rod((m1 - 18, 0, z4 + 400), (m1 + e, q, z4 + 2), .8, b, 4) for e, q in ((-190, 180), (-190, -180), (150, 200))]
    lump(lambda q: Vector((m1 + 90, 70, z4 + 70)) + q * 26, w, (16, 10)); rod((m1 + 90, 70, z4), (m1 + 90, 70, z4 + 50), 6, w, 8)
    fx, fz = a + 235, z3; [pipe([(fx, 0, fz + p), (fx - 9, 0, fz + q)], 74, u, 24, (2., TILE), black() if e else None) for p, q, u, e in ((0, 190, y_, 0), (190, 250, rusty('Red', RED, .4), 0), (250, 300, y_, 1))]; [rod((fx + e, q, fz + 250), (fx + e - 8, q, fz + 350), 11, b, 10) for e, q in ((-15, 22), (22, -20))]
    lad = [(c + 25 - 0, 250, z + 2), (c + 5, 250, z2)]; [rod((c + 95, 250 + e, z), (c + 12, 250 + e, z2 + 60), 2.6, w, 6) for e in (-32, 32)]; [box((c + 95 - 83 * i / 9 * .8, 250, z + h1 * i / 9), (16, 62, 3), w) for i in range(1, 9)]
    [bollard(x, s * (inside_(x / 100, deckz(x / 100)) * 100 - 42), deckz(x / 100) * 100, b) for x in (-1880, -300) for s in (-1, 1)]; [box((x, 90 * s, deckz(-3) * 100 + 20), (60, 50, 40), y_) for x, s in ((-960, 1), (-960, -1))]
    planks = ph('weathered_planks'); q = deckz(-6) * 100 + 69; [box((x + rnd(-4, 4), rnd(-6, 6), q + rnd(0, 3)), (71, 470, 7), planks, (0, 0, rnd(-.03, .03)), 180) for x in (-825, -750, -600)]
    rest(-.15, 150, .05)
# ---- its cargo
def container(mat, open_=False):
    """A six metre container; the doors look along +X"""
    L, W, H = 606., 244., 259.; post = 14.
    def wall(a, b, z0, z1, out, step=27.8, deep=3.6): # corrugated plate from a to b
        a, b, out = Vector(a), Vector(b), Vector(out) * deep; n = max(1, round((b - a).length / step)); q = []
        for i in range(n):
            for t, d in ((.0, 0), (.25, 0), (.5, 1), (.75, 1)): q.append(a.lerp(b, (i + t) / n) + out * d)
        q.append(b); up = Vector((0, 0, 1)); V = [p + up * z for p in q for z in (z0, z1)]; F = [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) for i in range(len(q) - 1)]; solid(V, F, mat); solid([v - out * .12 for v in V], [f[::-1] for f in F], bare() if open_ else mat)
    for s in (1, -1): e = s * (W / 2 - 5); wall((-L / 2 + post, e, 0) if s < 0 else (L / 2 - post, e, 0), (L / 2 - post, e, 0) if s < 0 else (-L / 2 + post, e, 0), 16, H - 10, (0, s, 0)); [box((0, s * (W / 2 - 4), z), (L, 8, h), mat) for z, h in ((8, 16), (H - 5, 10))]
    wall((-L / 2 + 5, W / 2 - post, 0), (-L / 2 + 5, -W / 2 + post, 0), 16, H - 10, (-1, 0, 0)); [box((e * (L / 2 - 5), 0, z), (10, W, h), mat) for e in (1, -1) for z, h in ((8, 16), (H - 6, 12))]
    [box((x * (L / 2 - post / 2), y * (W / 2 - post / 2), H / 2), (post, post, H), mat) for x in (1, -1) for y in (1, -1)]; [box((x * (L / 2 - 8.5), y * (W / 2 - 7.5), z), (18, 16.5, 12), bare()) for x in (1, -1) for y in (1, -1) for z in (6, H - 5.5)]
    n = 22; V = [(-L / 2 + 8 + (L - 16) * (i + t) / n, y, H - 6 + d * 2.2) for i in range(n) for t, d in ((0, 0), (.25, 0), (.5, 1), (.75, 1)) for y in (-W / 2 + 6, W / 2 - 6)]; F = [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) for i in range(n * 4 - 1)]; solid(V, F, mat); solid([(x, y, z - .5) for x, y, z in V], [f[::-1] for f in F], bare())
    box((0, 0, 13), (L - 10, W - 14, 4), ph('weathered_planks'), tile=180)
    for s in (1, -1): # doors with their bars and handles
        n = len(parts); w, h = W / 2 - post, H - 30; box((0, -s * w / 2, 0), (4, w - 1, h), mat); [box((2.6, -s * w / 2, z), (2.4, w - 14, h / 5.6), mat) for z in (-h * .31, 0, h * .31)]
        for y in (.3, .72):
            rod((6.5, -s * w * y, -h / 2 - 4), (6.5, -s * w * y, h / 2 + 4), 1.8, bare(), 8); [box((5, -s * w * y, z), (5, 9, 6), bare()) for z in (-h * .42, -h * .15, h * .2, h * .42)]; box((9, -s * (w * y + 13), -h * .12), (1.6, 28, 4), bare(), (0, .05, 0))
        turn = (s * (2.35 if s > 0 else 1.25)) if open_ else 0; [o.data.transform(Matrix.Translation((L * .005 - .03, s * w * .01, H * .005)) @ Matrix.Rotation(turn, 4, 'Z')) for o in parts[n:]]
@piece('ContainerRed')
def f(): container(rusty('RedOld', RED, .56))
@piece('ContainerBlue')
def f(): container(rusty('BlueOld', BLUE, .54), True)
@piece('HullPlate')
def f(): # a torn piece of the side, bent, half in the sand
    G, F, n, m = [], [], 26, 20; b = rusty('Hull', BLUE, .5)
    for i in range(n + 1):
        for j in range(m + 1):
            x, y = i / n * 2 - 1, j / m * 2 - 1; r = max(abs(x) ** 1.4, abs(y)); G.append((x * 160, y * 105, 34 * x * x + 16 * y * y + 26 * n2(x * 1.4, y * 1.4, 4) + 12 * x * y, x * .64, y * .42)); F.append(.86 + .22 * n2(x * 2.2, y * 2.2, 8) + .16 * n2(x * 7, y * 7, 8) - r)
    V, f = cut(G, F, [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n) for j in range(m)]); sheet([v[:3] for v in V], f, [v[3:] for v in V], (b, bare()), 2.4, 1.)
    for x in (-70, 0, 68): pts = [Vector((x, y, 34 * (x / 160) ** 2 + 16 * (y / 105) ** 2 + 26 * n2(x / 160 * 1.4, y / 105 * 1.4, 4) + 12 * x * y / 16800 - 3)) for y in range(-88, 89, 16)]; V = [p + Vector(d) for p in pts for d in ((-.7, 0, 0), (.7, 0, 0), (.7, 0, -14), (-.7, 0, -14))]; solid(V, [(k * 4 + a, k * 4 + (a + 1) % 4, k * 4 + 4 + (a + 1) % 4, k * 4 + 4 + a) for k in range(len(pts) - 1) for a in range(4)] + [(3, 2, 1, 0), tuple(len(V) - 4 + a for a in range(4))], bare())
    [o.data.transform(Matrix.Translation((0, 0, .02)) @ Matrix.Rotation(.13, 4, 'X')) for o in parts]
def shore(old, fog, mix): return mix(.72, mix(1., old, (1.35, 1.33, 1.3), 'MULTIPLY'), mix(fog(3, 6, (.4, 1, 1)), (.20, .175, .15), (.44, .41, .37))), .85   # salt and sun take the colour out of wood
def lay(o): # its longest side along X
    v = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); v -= v.mean(0); _, _, R = np.linalg.svd(v[:: max(1, len(v) // 5000)], full_matrices=False); R[2] *= np.sign(np.linalg.det(R)); o.data.transform(Matrix([list(map(float, q)) for q in R]).to_4x4()); return middle(o)
def drift(kind, tris, long, name, sink=.2, pick=None): o = lay(one(kind, tris, pick=pick)); k = long / (o.dimensions.x * 100); h = o.dimensions.z * 100 * k; put(o, (0, 0, h * (.5 - sink)), (0, 0, 0), k); paint([o], shore, name, 2048, big=4.)
@piece('Driftwood1')
def f(): drift('dead_tree_trunk', 5000, 420, 'Driftwood1')
@piece('Driftwood2')
def f(): drift('dead_quiver_trunk', 4000, 260, 'Driftwood2')
@piece('Driftwood3')
def f(): # sticks and branches in a line, as the tide leaves them
    got = scan('dry_branches_medium_01', tris=5200)
    for i, o in enumerate(got): lay(o); put(o, (-60 + 125 * i / max(1, len(got) - 1), rnd(-14, 14), 2.5), (0, 0, rnd(-.45, .45)), 1.15)
    paint(got, shore, 'Driftwood3', 1024, big=4.)
def plank(at, long, turn, w=19, h=3.2): # the picture's boards run up; turned, one of them lies along this
    o = box(at, (long, w, h), ph('weathered_planks'), turn, 150)
    for q in o.data.uv_layers[0].data: q.uv = (q.uv[1], q.uv[0])
@piece('CrateAshore')
def f(): o = middle(one('wooden_crate_02'), (.5, .5, 0)); put(o, (0, 0, -13), (.17, -.12, .3), .85); paint([o], lambda old, fog, mix: (mix(fog(3, 6), mix(1., old, (.62, .6, .58), 'MULTIPLY'), shore(old, fog, mix)[0]), .8), 'CrateAshore', 1024, big=3.)
@piece('Flotsam1')
def f(): # a lifebuoy, a rope that came with it, boards
    [plank((x, y, z), l, t) for x, y, z, l, t in ((-20, 24, 3, 170, (.02, .01, .2)), (12, 8, 5, 130, (.05, .0, -.5)), (-30, -30, 2, 95, (0, .04, 1.1)))]; o = middle(one('lifebuoy')); d = o.dimensions; put(o, (22, -12, 13), (pi / 2 - .12 if d.y < d.z else -.1, .12, .4), 1.)
    pipe(path((44, -30, 4), (75, -46, 1.6), (92, -14, 1.6), (66, 10, 1.6), (84, 36, 1.6), (116, 22, 1.4), n=6), 1.5, acg('Rope001', (1.15, 1., .72)), 7, (.7, 8))
@piece('Flotsam2')
def f(): # a life jacket, a box that floated, a drum
    [plank((x, y, z), l, t) for x, y, z, l, t in ((-46, 40, 2.5, 150, (0, .02, -.3)), (40, 52, 2.5, 110, (.04, 0, .7)))]; o = middle(one('life_jacket')); d = o.dimensions; put(o, (52, -26, 7), (pi / 2 if d.y < d.z else 0, 0, 1.1), .9); put(middle(one('plastic_container'), (.5, .5, 0)), (-6, 4, -6), (.13, .06, .5), .9)
    o = middle(one('barrel_03')); put(o, (-78, -34, 20), (0, pi / 2 - .1, .8), .95)

# ---- beds of the far parts of the island, and what is dug from them
def prism(foot, way, long, r, mat, sides=6): # a crystal: six flat sides and a point
    foot, way = Vector(foot), Vector(way).normalized(); u = way.orthogonal().normalized(); w = way.cross(u); a0 = rnd(0, 6.28); k = [r * rnd(.8, 1.15) for _ in range(sides)]; ring = lambda t, g: [foot + way * long * t + (u * cos(a0 + i * 2 * pi / sides) + w * sin(a0 + i * 2 * pi / sides)) * k[i] * g for i in range(sides)]
    tip = foot + way * long + u * rnd(-.3, .3) * r + w * rnd(-.3, .3) * r; V = ring(0, .9) + ring(rnd(.66, .8), 1.) + [tip]; F = [(i, (i + 1) % sides, sides + (i + 1) % sides, sides + i) for i in range(sides)] + [(sides + i, sides + (i + 1) % sides, 2 * sides) for i in range(sides)]; return solid(V, F, mat, 40.)
def druse(at, up, n, long, r, mat, spread=.75): # a cluster of them out of one place
    for i in range(n): a, t = rnd(0, 6.28), spread * math.sqrt(random.random()); d = Vector(up).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); prism(Vector(at) + (u * cos(a) + w * sin(a)) * t * long * .35, d + (u * cos(a) + w * sin(a)) * t, long * rnd(.5, 1.1) * (1.15 - .5 * t), r * rnd(.6, 1.2), mat)
def yellow(old, fog, mix): # sulfur: bright crusts on pale burnt rock
    rock = mix(.6, old, mix(fog(9, 6), (.20, .17, .13), (.34, .30, .23))); y = mix(fog(16, 7), (.40, .28, .035), (.62, .49, .10)); v = fog(4.5, 7, (1, 1, 1.3), .40, .52, .8); return mix(v, rock, y), mix(v, (.9,) * 3, (.62,) * 3)
def milk(old, fog, mix): v = fog(5, 6, (1, 1, 2.4), .47, .57, 1.); return mix(v, mix(.45, old, (.24, .22, .20)), mix(fog(14, 5), (.55, .52, .48), (.80, .78, .75))), mix(v, (.85,) * 3, (.32,) * 3)
def dark(old, fog, mix): # ilmenite: black, half metal, blue where the light catches it
    c = mix(.75, mix(1., old, (.55, .55, .6), 'MULTIPLY'), mix(fog(12, 7), (.020, .022, .027), (.065, .070, .085))); v = fog(9, 6, (1, 1, 2.6), .55, .62, 1.3); return mix(v, c, (.26, .31, .40)), mix(v, (.62,) * 3, (.24,) * 3)
def sandy(old, fog, mix): return mix(fog(4, 5, (.4, .4, 5), .45, .65), mix(fog(30, 4), (.44, .32, .185), (.60, .46, .28)), (.40, .27, .145)), .93
def salty(old, fog, mix): v = fog(6, 6, (1, 1, 1), .56, .72); return mix(v, mix(fog(24, 5), (.46, .43, .41), (.64, .62, .60)), (.44, .29, .25)), mix(fog(20, 5), (.35,) * 3, (.75,) * 3)
def crystal(name, color, k=.12): return once(name, lambda: flat(name, color, k))
clear, sulfur, salt_ = (lambda: crystal('QuartzCrystal', (.60, .61, .64))), (lambda: crystal('SulfurCrystal', (.66, .47, .03), .3)), (lambda: crystal('SaltCrystal', (.62, .59, .57), .22))
@piece('Quartz')
def f():
    paint(heap(), milk, 'Quartz')
    for p, u, n in (((0, 0, 11.5), (0, .1, 1), 8), ((-7, -6, 6), (-.7, -.6, .8), 5), ((8, -5, 6), (.8, -.5, .7), 5)): druse(p, u, n, 7.5, 1.35, clear())
@piece('Sulfur')
def f(): paint(heap(), yellow, 'Sulfur'); [druse(p, u, 9, 2.6, .8, sulfur(), 1.) for p, u in (((1, -1, 11.6), (0, 0, 1)), ((-7, -7.6, 5), (-.3, -1, .5)), ((8.5, -7.5, 5), (.5, -1, .5)))]
@piece('Titanium')
def f(): paint(heap(), dark, 'Titanium')
@piece('Salt')
def f():
    paint(heap(), salty, 'Salt')
    for _ in range(26): a, q = rnd(0, 6.28), rnd(5, 13); s = rnd(1., 2.4); box((q * cos(a), q * sin(a), s * .4), (s, s, s), salt_(), (rnd(-.4, .4), rnd(-.4, .4), a), 40)
@piece('Sand')
def f(): # a heap, as it runs off a shovel
    off = Vector((4, 1, 8)); paint([lump(lambda d: Vector((d.x * 14.5, d.y * 14, 0)) * (1 + .1 * n2(d.x * 1.5, d.y * 1.5, 3)) + Vector((0, 0, max(-.05, 1 - math.hypot(d.x, d.y) ** 1.5) * 12 if d.z > 0 else -.2)) + d * .5 * noise.noise(d * 6 + off), None, (48, 40))], sandy, 'Sand', 1024, own=False, normal=picture(SRC / 'sand_01/sand_01_nor_gl.jpg', data=True))
@piece('OutcropSand')
def f(): dug(sandy, 'OutcropSand', 'sand_01/sand_01_nor_gl.jpg', 0, (9, 2, 5), 60)
@piece('OutcropSulfur')
def f():
    crag('namaqualand_boulder_05', yellow, 'Sulfur', (1.35, 1.7, 1.5)); top = put(parts[0], (0, 0, -16))
    for x, y, z in skinpoints(top, 6, .5): druse((x, y, z - 3), (rnd(-.4, .4), rnd(-.4, .4), 1), 16, 22, 4.6, sulfur(), 1.1)
def skinpoints(o, n, up): # places on it that look upwards
    f = [p for p in o.data.polygons if p.normal.z > up and p.center.z > .12]; return [tuple(p.center * 100) for p in random.sample(f, n)]
@piece('OutcropQuartz')
def f():
    crag('namaqualand_boulder_04', milk, 'Quartz', .95); o = parts[0]
    for i, (x, y, z) in enumerate(skinpoints(o, 9, .25)): druse((x, y, z - 8), (x * .012, y * .012, 1), 11, 66 if i < 4 else 34, 9. if i < 4 else 5., clear(), .8)
@piece('OutcropTitanium')
def f(): crag('namaqualand_boulder_02', dark, 'Titanium', (.95, 1.15, 1.35))
def disc(shape, r, mat, n=64, m=22, tile=120.): # ground cover: rings round a middle; shape(x, y, t) -> height; t: 0 middle .. 1 edge
    V, F, uv = [Vector((0, 0, shape(0, 0, 0)))], [], []
    for i in range(1, m + 1):
        for j in range(n): a = j * 2 * pi / n; q = r * i / m * (1 + .16 * noise.noise(Vector((cos(a) * 1.4, sin(a) * 1.4, r)))); x, y = q * cos(a), q * sin(a); V.append(Vector((x, y, shape(x, y, i / m))))
    F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)] + [(1 + (i - 1) * n + j, 1 + i * n + j, 1 + i * n + (j + 1) % n, 1 + (i - 1) * n + (j + 1) % n) for i in range(1, m) for j in range(n)]
    o = mesh('disc', V, F, mat, [(V[i].x / tile, V[i].y / tile) for q in F for i in q]); parts.append(o); return o
@piece('OutcropSalt')
def f(): # a pan of cracked white crust with blocks cut from it
    white_ = ph('mud_cracked_dry_03', (.95, 1., 1.08), .85); disc(lambda x, y, t: 7 * (1 - t ** 3) - 6 * t ** 6 + 2.5 * n2(x * .03, y * .03) + (9 * max(0, n2(x * .02, y * .02, 9)) if t < .9 else 0), 150, white_)
    blocks = []
    for x, y, z, s, a in ((-30, 10, 18, 1, .2), (12, 22, 17, .9, -.3), (-8, -26, 17, .95, .9), (-14, 4, 43, .85, .5), (55, -40, 14, .7, 1.3), (66, 30, 13, .6, .1)):
        blocks.append(lump(lambda d: Vector([math.copysign(abs(c) ** .34, c) for c in d]), None, (28, 18))); off = Vector((x, y, z)); put(blocks[-1], (0, 0, 0), (0, 0, 0), 1.); o = blocks[-1]
        for v in o.data.vertices: p = v.co * 100; k = max(abs(c) for c in p); v.co = Vector((p.x * 21, p.y * 16, p.z * 13)) * .01 * (1 + .10 * noise.noise(p * 1.3 + off) + .05 * noise.noise(p * 5 + off))
        put(o, (x, y, z), (rnd(-.1, .1), rnd(-.1, .1), a), s)
    paint(blocks, salty, 'SaltBlock', 1024, own=False, normal=picture(SRC / 'clay_plaster/clay_plaster_nor_gl.jpg', data=True), big=3.)
    for _ in range(40): a, q = rnd(0, 6.28), rnd(30, 135); s = rnd(3, 8); box((q * cos(a), q * sin(a), 6), (s, s, s), salt_(), (rnd(-.5, .5), rnd(-.5, .5), a), 40)
@piece('OutcropOil')
def f(): # oil that comes up by itself: a black pool, a stained rim, bubbles
    mud = ph('brown_mud_03', (.55, .48, .42)); tar = once('tar', lambda: flat('OilSkin', (.006, .005, .005), .05)); disc(lambda x, y, t: -10 + 21 * math.exp(-((t - .72) / .13) ** 2) * (1 + .7 * n2(x * .02, y * .02)) + 2.5 * n2(x * .06, y * .06) - 8 * max(0, t - .85) / .15, 190, mud, 80, 34)
    disc(lambda x, y, t: .5, 150, tar, 48, 3); [lump(lambda d, c=(rnd(-80, 80), rnd(-80, 80)), s=rnd(4, 11): Vector((c[0] + d.x * s, c[1] + d.y * s, .3 + max(0, d.z) * s * .6)), tar, (14, 8)) for _ in range(9)]
    for i in range(9): a = i * .7 + rnd(-.2, .2); q = rnd(125, 165); fieldstone((q * cos(a), q * sin(a), 3), rnd(18, 42), a, .7)

if __name__ == '__main__': run(('Outcrop', 'Wreck', 'Driftwood', 'Flotsam', 'Container', 'Crate', 'HullPlate'))
