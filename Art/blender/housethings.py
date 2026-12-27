"""What stands in the player's big house before he brings anything: table, dresser, firewood, pegs, barrels, a desk with the map, rugs, tools on the wall. Two pieces, their scans on one sheet each: a mesh of the game carries 64 surfaces at most.
  python Art/blender/housethings.py [-- names]      after Tools/fetch_polyhaven.py and `git lfs pull` of GX_Rope, GX_Bag, GX_BlanketRoll, GX_PaperMap; writes Art/genesis/found/GX_<Name>.glb.
BigHouseThings (both floors), BigHouseCellarThings: the origin of each is the origin of the big house, so all are spawned where the house is, unturned against it. X to the
porch, Y left, Z up, centimetres. Everything keeps to the walls: bed, chests, bench, kiln, racks, batteries and generator are the player's and their floor stays free (the plan with every
place: PLACES, LIGHTS and BOXES below; models.json carries them). Scans are Poly Haven's (CC0), the rest our own shapes under CC0 photographs."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from homestead import *
from math import atan2, degrees, radians, tan
pieces.clear()

UP, DOWN = 290., -450.      # the floors of the other two storeys
# the player's own things, where they stand best: model, x, y, turn in degrees about Z. Only the kiln and the generator have a fixed place
PLACES = {'G': [('Kiln', -320, 361, 0), ('Bench', -130, 494, 180), ('Chest', 30, 318, 90), ('Chest', 30, 432, 90),
                ('Bed', -290, 80, 0), ('Bed', -290, -390, 0), ('Chest', -119, 62, 90), ('Chest', -119, -262, 90), ('Chest', -248, -506, 0)],
          'U': [('Chest', -290, 8, 180), ('Chest', -165, 8, 180), ('Chest', 165, 8, 180), ('Chest', 290, 8, 180), ('Bed', -205, 116, 0), ('DryRack', 190, -200, 0)],
          'C': [('Burner', -358, 427, 0), ('Chest', -410, -520, 0), ('Chest', -295, -520, 0), ('Chest', -180, -520, 0),
                ('Chest', -65, -520, 0), ('Chest', -445, -395, -90), ('Chest', -445, -285, -90), ('SaltRack', -434, 206, -90)]}
# lights: model, x, y, height over that floor, turn. A torch looks along its +X from the wall, a hanging lamp hangs from its origin on the hooks of bighouse.py
LIGHTS = {'G': [('WallTorch', 398, -80, 172, 180), ('WallTorch', -83, 60, 168, 0), ('WallTorch', -83, -345, 168, 0), ('HangLamp', 160, -90, 261, 0),
                ('WallTorch', 53, 262, 168, 180), ('HangLamp', -160, 314, 261, 0), ('HangLamp', 230, 314, 261, 0), ('WallTorch', 398, 254, 172, 180), ('ClayLamp', 262, 362, 76, 200), ('HangLamp', -250, -205, 261, 0), ('ClayLamp', -372, -58, 54, 20), ('WallTorch', -97, -275, 168, 180), ('HangLamp', 335, 494, 261, 0), ('ClayLamp', 390, 440, 130, 180)],
          'U': [('HangLamp', 0, -230, 303, 0), ('HangLamp', 0, 180, 303, 0), ('ClayLamp', 44, 512, 76, 200), ('WallTorch', 95, 47, 165, 90), ('WallTorch', 100, 33, 165, -90), ('WallTorch', -196, 533, 150, -90), ('WallTorch', -200, -533, 150, 90), ('WallTorch', 196, 533, 150, -90), ('HangLamp', 0, 330, 303, 0)],
          'C': [('WallTorch', 306, -330, 165, 180), ('WallTorch', -246, 541, 175, -90), ('WallTorch', -466, -225, 175, 0), ('WallTorch', -20, -541, 175, 90), ('HangLamp', 100, 60, 275, 0), ('HangLamp', -250, 316, 275, 0), ('HangLamp', 110, 316, 275, 0)]}

marks, BOXES = [], {}
def span(got): # their box as they lie now (an object's own bound_box lags behind)
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for o in got: v = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); lo, hi = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0))
    return Vector(lo), Vector(hi)
def M(name): marks.append((name, len(parts)))      # what comes now is this thing
def boxes(piece_): # what each takes of the room: X0 X1 Y0 Y1 Z0 Z1. Pictures, curtains and rugs are left out
    out = []
    for (name, i), (_, j) in zip(marks, marks[1:] + [('', len(parts))]):
        if j > i and name != 'curtain': lo, hi = span(parts[i:j]); q = [round(v[k] * 100) for k in range(3) for v in (lo, hi)]; min(q[1] - q[0], q[3] - q[2], q[5] - q[4]) > 7 and out.append({'thing': name, 'box': q})
    marks.clear(); BOXES[piece_] = out
TINTS = {}
def tint(name, color, k=.6): # a plain colour for something small. All of them share one picture and one surface at the end (join_tints): a mesh of the game carries 64 surfaces at most
    m = once('tint' + name, lambda: flat('Tint' + name, color, k)); TINTS.setdefault(m.name, color); return m
def same(): # a model fetched twice brings its surface twice: one of them is enough
    import re; seen = {}
    def key(m):
        t = m.node_tree; ims = [n.image for n in t.nodes if n.type == 'TEX_IMAGE' and n.image]; out = [re.sub(r'\.\d{3}$', '', m.name)]
        for im in ims: n = im.size[0] * im.size[1] * 4; a = np.empty(n, 'f'); im.pixels.foreach_get(a); out.append((tuple(im.size), tuple(np.round(a[::4097], 3))))
        return tuple(out)
    for o in parts:
        for i, m in enumerate(o.data.materials):
            if m: known = seen.get(m.name) or seen.setdefault(m.name, key(m)); o.data.materials[i] = seen.setdefault(known, m)
    big = {}
    for o in parts:
        for m in o.data.materials: big[m] = max(big.get(m, 0), max(o.dimensions))
    for m, d in big.items(): # half the picture for what is smaller than a forearm
        if d > .45: continue
        for im in {n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.size[0] > 512 and str(SRC) in bpy.path.abspath(n.image.filepath) and str(MADE) not in bpy.path.abspath(n.image.filepath)}: im.scale(512, max(1, 512 * im.size[1] // im.size[0])); im.pack()
def bottle(at, h=29, c=(.030, .055, .022)): # dark glass, corked
    x, y, z = at; q = path(*[(r, 0, t * h) for r, t in ((.6, 0), (3.6, .01), (3.8, .08), (3.8, .56), (3.2, .67), (1.5, .78), (1.3, .92), (1.55, .94), (1.5, .98), (.1, .985))], n=2); n = 14; V = [(x + p.x * cos(2 * pi * i / n), y + p.x * sin(2 * pi * i / n), z + p.z) for p in q for i in range(n)]; m = len(q)
    glass = once(f'bottle{c[0]}', lambda: flat('Bottle', c, .08)); F = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(m - 1) for i in range(n)]; parts.append(mesh('bottle', V, F, glass, [(0, 0)] * (4 * len(F)))); pipe([(x, y, z + h * .96), (x + .1, y, z + h * 1.05)], 1.1, tint('Cork', (.42, .28, .15)), 8, (.3, 9))
TONE = {'Rockingchair_01': ((1.85, 2.05, 2.2), .35), 'small_wooden_table_01': ((1.35, 1.32, 1.3), .1), 'painted_wooden_bench': ((1.38, 1.3, 1.25), 0.), 'wooden_bookshelf_worn': ((1.04, 1.02, .9), .1), 'spinning_wheel_01': ((1.75, 1.75, 1.7), .1)}      # dark varnish taken nearer to the weathered oak of the rest: gain, grey
def atlas(name): # all scans of a piece on one sheet: a fifth of the surfaces, a third of the pictures
    use = {}
    for o in parts:
        ms = [m for m in o.data.materials]
        if len(ms) != 1 or ms[0] is None or not o.data.uv_layers.active: continue
        m = ms[0]; d = o.data.uv_layers.active.data; uv = np.empty(len(d) * 2, 'f'); d.foreach_get('uv', uv); base = next((l.from_node.image for l in m.node_tree.links if l.to_socket.name == 'Base Color' and l.from_node.type == 'TEX_IMAGE'), None)
        if base is None or 'made' in base.filepath or m.name.startswith('GX_') and not m.name.startswith('GX_Drawing'): continue
        lo, hi = uv.min(), uv.max(); e = use.setdefault(m, [[], 0., True]); e[0].append((o, uv)); e[1] = max(e[1], max(o.dimensions)); e[2] &= lo > -.02 and hi < 1.02
    use = {m: e for m, e in use.items() if e[2]}; W = 4096
    for far in (.45, .6, .8, 1., 9.): # what is longer than this gets a kilopixel, the rest half; the sheet is at most a square, and its height a power of two
        sizes = {m: 1024 if e[1] > far and 'Drawing' not in m.name else 512 for m, e in use.items()}; order = sorted(use, key=lambda m: -sizes[m]); big = [m for m in order if sizes[m] == 1024]; small = [m for m in order if sizes[m] == 512]
        at = {m: (i % 4 * 1024, i // 4 * 1024) for i, m in enumerate(big)}; free = [(x, y) for y in range(0, 16384, 512) for x in range(0, W, 512) if y // 1024 * 4 + x // 1024 >= len(big)]; at.update(zip(small, free)); H = max(at[m][1] + sizes[m] for m in order); H = 2 ** int(np.ceil(np.log2(H)))
        if H <= W: break
    from PIL import Image as I; sheets = [I.new('RGB', (W, H), c) for c in ((60, 50, 40), (128, 128, 255), (255, 180, 0))]
    def pic(im, s): a = np.empty(len(im.pixels), 'f'); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)[::-1, :, :3]; return I.fromarray((a.clip(0, 1) * 255 + .5).astype('uint8')).resize((s, s), I.LANCZOS)
    for m in order:
        t = m.node_tree; b = t.nodes['Principled BSDF']; back = lambda s: next((n.image for n in walk(t, s)), None); s = sizes[m]; x, y = at[m]
        for k, sock in enumerate(('Base Color', 'Normal', 'Roughness')):
            im = back(b.inputs[sock]); tone = next((v for q, v in TONE.items() if im and k == 0 and im.name.startswith(q)), None)
            if im and tone: a = np.asarray(pic(im, s), 'f'); a = a + (a.mean(2, keepdims=True) - a) * tone[1]; sheets[k].paste(I.fromarray((a * tone[0]).clip(0, 255).astype('uint8')), (x, y))
            elif im: sheets[k].paste(pic(im, s), (x, y))
            if im is None and k == 2: sheets[k].paste((255, int(b.inputs['Roughness'].default_value * 255), int(b.inputs['Metallic'].default_value * 255)), (x, y, x + s, y + s))
        for o, uv in use[m][0]: q = uv.reshape(-1, 2).clip(0, 1) * (s - 6) + 3; o.data.uv_layers.active.data.foreach_set('uv', np.stack([(x + q[:, 0]) / W, 1 - (y + s - q[:, 1]) / H], 1).astype('f').ravel())
    paths = [MADE / f'{name}_{k}.jpg' for k in ('c', 'n', 'arm')]; [im.save(p, quality=93) for im, p in zip(sheets, paths)]; ims = [bpy.data.images.load(str(p), check_existing=False) for p in paths]; sheet = surface(name, ims[0], ims[1], None, metal=0.); [setattr(im.colorspace_settings, 'name', 'Non-Color') for im in ims[1:]]
    t = sheet.node_tree; b = t.nodes['Principled BSDF']; n = t.nodes.new('ShaderNodeTexImage'); n.image = ims[2]; q = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(n.outputs[0], q.inputs[0]); t.links.new(q.outputs['Green'], b.inputs['Roughness']); t.links.new(q.outputs['Blue'], b.inputs['Metallic'])
    for m in order:
        for o, _ in use[m][0]: o.data.materials[0] = sheet
    print(f'WW sheet {name}: {len(order)} surfaces on {W} x {H}', flush=True)
def walk(t, socket): # the pictures that feed a socket
    for l in socket.links:
        n = l.from_node
        if n.type == 'TEX_IMAGE' and n.image: yield n
        for i in n.inputs: yield from walk(t, i)
def split_(): # one surface to a body
    for o in [o for o in parts if len(o.data.materials) > 1]:
        i = parts.index(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; before = set(bpy.data.objects); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT'); new = [n for n in bpy.data.objects if n not in before]
        for q in [o] + new: j = q.data.polygons[0].material_index if len(q.data.polygons) else 0; m = q.data.materials[j]; q.data.materials.clear(); q.data.materials.append(m); q.data.polygons.foreach_set('material_index', [0] * len(q.data.polygons))
        parts[i + 1:i + 1] = new
def done(name):
    boxes(name)
    for o in [o for o in parts if any(m and 'glass' in m.name.lower() for m in o.data.materials) and len(o.data.materials) == 1]: parts.remove(o); bpy.data.objects.remove(o)      # panes of a lantern and of a clock: nobody misses them
    split_(); same(); atlas(name); join_tints()
def join_tints():
    small = [o for o in parts if o.data.materials and o.data.materials[0] and o.data.materials[0].name in TINTS]
    if not small: return
    names = list(TINTS); im = bpy.data.images.new('T_Tints', 64, 64); a = np.ones((8, 8, 4), 'f')
    for i, n in enumerate(names): a[i // 8, i % 8, :3] = [(12.92 * c if c < .0031308 else 1.055 * c ** (1 / 2.4) - .055) for c in TINTS[n]]
    im.pixels.foreach_set(np.repeat(np.repeat(a, 8, 0), 8, 1).ravel()); im.pack(); one_ = surface('Tints', im, k=.6)
    for o in small:
        i = names.index(o.data.materials[0].name); u = o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', [(i % 8 + .5) / 8, (i // 8 + .5) / 8] * len(u.data)); o.data.materials.clear(); o.data.materials.append(one_)
def own_(name, at, turn, size, tris): # one of our own models, lighter
    n = len(parts); own(name, at, turn, size); have = sum(len(p.vertices) - 2 for o in parts[n:] for p in o.data.polygons)
    if have > tris: [thin(o, tris / have) for o in parts[n:]]

stock = {}
def thing(name, at, turn=0., size=1., tris=None, tilt=(0., 0.), pick=None, skip=()): # a scan, set down at a point, turned about Z; the second of its kind is a copy
    key = name, pick
    if key not in stock: stock[key] = scan(name, pick, tris, skip)
    return [put(twin(o), at, (*(radians(t) for t in tilt), radians(turn)), size) for o in stock[key]]
def turned_(n, at, turn): # what has been made since parts[n], about the middle, set down elsewhere
    [o.data.transform(Matrix.Translation(Vector(at) * .01) @ Matrix.Rotation(radians(turn), 4, 'Z')) for o in parts[n:]]
def leg(p, q, r=2.6): pipe([p, Vector(p).lerp(Vector(q), .5), q], lambda t: r * (1 - .12 * abs(t - .5)), peel(random.randrange(4)), 9, (.5, 120), ends=cut_(), lumps=.05)

# ---- woven things
def woven(name, W, H, rows, seed): # a flat weave: weft in bands, worn along its folds. rows(v 0..1, u 0..1) -> index into the colours
    def make():
        n, m = 1024, round(1024 * H / W); r = np.random.default_rng(seed); from scipy.ndimage import gaussian_filter as soft
        u, v = np.meshgrid(np.arange(n) / n, np.arange(m) / m); pal = np.array([(58, 44, 36), (118, 42, 30), (168, 120, 58), (186, 170, 138), (44, 52, 58), (142, 120, 88)], 'f') / 255
        c = pal[rows(v, u)]; c *= 1 + .10 * soft(r.standard_normal((m, n, 1)), (.6, 5, 0)) * 3; threads = .5 + .5 * np.sin(np.arange(m) * pi / 2.6)[:, None]; warp_ = .5 + .5 * np.cos(np.arange(n) * pi / 3.1 + (np.arange(m) // 5 % 2)[:, None] * pi); h = .6 * threads + .4 * warp_
        worn = np.clip(.5 + soft(r.standard_normal((m, n)), 40) * 26, 0, 1)[..., None]; c = c * (.66 + .34 * h[..., None]); c += (c.mean(2, keepdims=True) * 1.12 - c) * .34 * worn; hh = soft(h, .6); gy, gx = np.gradient(hh); N = np.dstack([-gx * 1.6, gy * 1.6, np.ones_like(hh)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
        a, b = MADE / f'{name}_c.jpg', MADE / f'{name}_n.jpg'; keep(Image.fromarray((np.clip(c, 0, 1) * 255).astype('uint8')), a); keep(Image.fromarray(((N * .5 + .5) * 255).astype('uint8')), b); return surface(name, picture(a), picture(b, data=True), k=.95)
    return once('weave' + name, make)
def rug(at, W, H, turn, mat, fringe=True): # lies on boards: never quite flat, one corner up
    k = len(parts); n, m = 24, 16; s = rnd(0, 99); lift_ = lambda x, y: 1.1 + .5 * noise.noise((x * .03 + s, y * .03, 0)) + 1.6 * max(0, noise.noise((x * .012, y * .02 + s, 3)) - .15) + 3.2 * max(0, (x / W + y / H) - .82) ** 1.5 * 3
    P = [((i / n - .5) * W, (j / m - .5) * H) for j in range(m + 1) for i in range(n + 1)]; edge = lambda x, y: (x + .8 * noise.noise((y * .05, s, 1)), y + .8 * noise.noise((x * .05, s, 5)))
    top = [(*edge(x, y), lift_(x, y)) for x, y in P]; low = [(x, y, z - .9) for x, y, z in top]; q = lambda i, j: j * (n + 1) + i; T = len(top); F = [(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)) for j in range(m) for i in range(n)]
    ring = [q(i, 0) for i in range(n)] + [q(n, j) for j in range(m)] + [q(i, m) for i in range(n, 0, -1)] + [q(0, j) for j in range(m, 0, -1)]; F += [(T + ring[a], T + ring[(a + 1) % len(ring)], ring[(a + 1) % len(ring)], ring[a]) for a in range(len(ring))]; uv = lambda k_: (P[k_ % T][0] / W + .5, P[k_ % T][1] / H + .5)
    parts.append(mesh('rug', top + low, F, mat, [uv(c) for f in F for c in f]))
    if fringe:
        yarn = tint('Yarn', (.40, .33, .22))
        for x in (-1, 1):
            for j in range(int(H / 2.6)): y = -H / 2 + 1.5 + j * 2.6; a = Vector((x * W / 2, y, 1.4)); b = a + Vector((x * rnd(4, 7), rnd(-1.6, 1.6), -1.1)); v = Vector((0, .42, 0)); shape('yarn', [a - v, a + v, b + v * .7, b - v * .7], [(0, 1, 2, 3) if x < 0 else (3, 2, 1, 0)], yarn, [[(0, 0)] * 4])
    turned_(k, at, turn)
def kilim(v, u): # bands with stepped diamonds between them
    b = (u * 9).astype(int); d = np.abs((v * 5) % 1 - .5) * 2; e = np.abs((u * 9) % 1 - .5) * 2; step = np.floor(d * 6) / 6 + np.floor(e * 6) / 6; c = np.where(b % 2 == 0, 1, 4); c = np.where((b % 2 == 0) & (step < .84), 3, c); c = np.where((b % 2 == 0) & (step < .5), 0, c); c = np.where((b % 2 == 1) & (np.abs(e) < .34), 2, c); c = np.where(e > .93, 3, c); return np.where((v < .035) | (v > .965), 0, c)
def kilim2(v, u): # two borders round a dark field with one row of large diamonds
    e = np.minimum(np.minimum(u, 1 - u) * 1.4, np.minimum(v, 1 - v)); d = np.abs((u * 3) % 1 - .5) * 2; f = np.abs(v - .5) * 2.6; m = np.floor((d + f) * 9) / 9; c = np.where(m < .3, 2, np.where(m < .55, 0, np.where(m < .8, 1, 4))); t = ((u * 40).astype(int) + (v * 28).astype(int)) % 2; c = np.where(e < .17, 1, c); c = np.where((e < .13) & (e > .08) & (t == 0), 3, c); c = np.where((e < .19) & (e > .17), 2, c); return np.where(e < .035, 0, c)
def curtains(along, at, out, a, b, z0, z1): # linen on a rod before a window, each half drawn to its side and tied. at: the wall; out: the way into the room; a, b, z0, z1: the opening
    cloth = woven('Curtain', 64, 112, linen_, 5); put_ = lambda u, d, z: (at + out * d, u, z) if along else (u, at + out * d, z); zr = z1 + 9
    pipe([put_(a - 15, 11.4, zr), put_((a + b) / 2, 11.4, zr - .8), put_(b + 15, 11.4, zr)], 1.3, peel(1), 9, (.4, 120), ends=cut_(), lumps=.06); [hewn(put_(u, -1, zr - 2.4), put_(u, 14, zr - 1.6), 2.2, 2.2, (0, 0, 1), 'Fresh', wave=.1) for u in (a - 11, b + 11)]
    for s, e in ((1, a - 10), (-1, b + 10)):
        n, m = 44, 24; q = rnd(0, 9); L = zr - z0 + rnd(5, 10); P = []; full = rnd(25, 38); knot = rnd(.56, .68); N = lambda u, t, k: noise.noise((u * 3.1 + q, t * 2.2, k + q))
        for j in range(m + 1):
            t = j / m; tie = 1 - .5 * max(0, 1 - abs(t - knot) / (.52 if t < knot else .36)) ** 1.3; w = full * tie * (1 + .08 * t)
            for i in range(n + 1):
                u = i / n; g = u + .075 * N(u, t * .5, 1) + .03 * N(u * 2, t, 4); f = sin(g * 2 * pi * 4.2 + q); f = f * (.65 + .8 * abs(N(u, t * .6, 2))) + .35 * sin(g * 2 * pi * 9.1 + 2 * q) * (.4 + N(u, t, 3)); sag = 1.9 * max(0, 1 - t * 4) * (.5 - .5 * cos(u * 2 * pi * 4)) # it hangs from five rings
                P.append(put_(e + s * (u * w + 1.2 * N(u, t, 5)), 12 + (1.2 + 2.1 * t) * f * (.5 + .5 * tie) + 1.6 * N(u * .7, t * 1.4, 6) * t, zr + 1.2 - t * L - sag + (1.1 * f + 1.6 * N(u, 0, 7)) * t))
        F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]; T = len(P); back = [Vector(x) + Vector((out * .25, 0, 0) if along else (0, out * .25, 0)) for x in P]; G = [tuple(T + k for k in f[::-1]) for f in F]
        uv = lambda k: ((k % T) % (n + 1) / n, 1 - (k % T) // (n + 1) / m); o = mesh('curtain', [tuple(x) for x in P] + [tuple(x) for x in back], F + G, cloth, [uv(k) for f in F + G for k in f]); parts.append(o)
        z = zr + 1.4 - knot * L; w = full * .5; pipe(path(put_(e - s * 1, 6, z + 2), put_(e + s * w * .3, 15.6, z), put_(e + s * (w + 1.5), 13.6, z - 1.5), put_(e + s * (w + .5), 8.6, z - 1), n=5), .55, tint('Yarn', (.40, .33, .22)), 6, (.2, 30))
def zigzag(v, u): # broad waves of slate and undyed wool, a thread of ochre between
    d = np.abs((v * 7) % 1 - .5) * 2; b = (u * 11 + np.floor(d * 9) / 9 * 1.3) % 4; c = np.where(b < 1.6, 4, np.where(b < 1.85, 2, np.where(b < 3.4, 3, np.where(b < 3.65, 1, 0)))); return np.where((v < .05) | (v > .95), 0, np.where((v < .065) | (v > .935), 3, c))
def broad(v, u): # undyed wool, a broad slate band at either end with a thin red line on both its sides
    e = np.minimum(v, 1 - v); c = np.where((e > .10) & (e < .20), 4, 3); c = np.where(((e > .075) & (e < .088)) | ((e > .212) & (e < .225)), 1, c); d = np.abs((u * 14) % 1 - .5) * 2; return np.where((np.abs(v - .5) < .05 * (1 - np.floor(d * 5) / 5)) & (np.abs(u - .5) < .43), 4, c)
def linen_(v, u): return np.where((np.abs(v - .10) < .018) | (np.abs(v - .15) < .006), 1, 3)       # undyed, two red lines above the hem
def onions(at, n=11): # plaited by their leaves, hung up to dry
    x, y, z = at; pipe([(x, y, z), (x + .4, y, z - 14), (x, y, z - n * 4.2)], 1., tint('Yarn', (.40, .33, .22)), 6, (.2, 30))
    for i in range(n):
        a = i * 2.4; r = rnd(3., 3.9); k = len(parts); turned((0, 0, 0), [(.3, -r * .92), (r * .6, -r * .8), (r, -r * .1), (r * .82, r * .5), (r * .3, r * .95), (.5, r * 1.5), (.2, r * 2.1)], tint('Onion' + 'AB'[i % 2], ((.36, .15, .05), (.27, .09, .05))[i % 2], .38), n=12)
        [o.data.transform(Matrix.Translation(Vector((x + cos(a) * r * .75, y + sin(a) * r * .75, z - 6 - i * 4.)) * .01) @ Matrix.Rotation(.5, 4, Vector((-sin(a), cos(a), 0)))) for o in parts[k:]]
def plain_(v, u): return np.where((np.abs(u - .09) < .02) | (np.abs(u - .91) < .02) | (np.abs(u - .13) < .008) | (np.abs(u - .87) < .008), 1, np.where((v * 80).astype(int) % 7 == 0, 3, 2))

def flour(v, u): d = np.abs(u - .5); return np.where((d < .012) | (np.abs(d - .03) < .006) | (np.abs(u - .02) < .004), 4, np.where((v * 260).astype(int) % 5 == 0, 2, 5))      # sackcloth with three blue threads down its front, as millers marked theirs
sackcloth = lambda: woven('Sackcloth', 132, 96, flour, 31)
def potato(): # their skin: dull brown, eyes, and the earth still on it
    from scipy.ndimage import gaussian_filter as soft
    r = np.random.default_rng(8); f = lambda k: (lambda a: (a - a.min()) / (a.max() - a.min()))(soft(r.standard_normal((512, 512)), k, mode='wrap')); c = np.array((150, 116, 76), 'f') * (.74 + .5 * f(26) + .16 * (f(1.2) - .5))[..., None]; earth = np.clip((f(20) * .7 + f(5) * .4 - .60) * 7, 0, 1)[..., None]; c += (np.array((66, 50, 37), 'f') * (.7 + .6 * f(1.5)[..., None]) - c) * earth * .7; h = f(9) * 2.5 + f(2.) * 1.6 + earth[..., 0]
    yy, xx = np.mgrid[:512, :512]
    for _ in range(34): x, y = r.uniform(20, 492, 2); q = np.exp(-(((xx - x) / 9) ** 2 + ((yy - y) / 5) ** 2)); c *= 1 - .5 * q[..., None]; h -= 3 * q
    gy, gx = np.gradient(h); N = np.dstack([-gx * 1.4, gy * 1.4, np.ones_like(h)]); N /= np.linalg.norm(N, axis=2, keepdims=True); a, b = MADE / 'Potato_c.jpg', MADE / 'Potato_n.jpg'; keep(Image.fromarray(c.clip(0, 255).astype('uint8')), a); keep(Image.fromarray(((N * .5 + .5) * 255).astype('uint8')), b); return surface('Potato', picture(a), picture(b, data=True), k=.92)
def sack(at, w, h, turn=0., tied=True): # a sack of real cloth: sacks.py let it fall. Tied by its neck, or its mouth rolled down and potatoes in it
    k = len(parts); kind = ('tied' if h >= 56 else 'slump') if tied else 'open'; p = np.load(ROOT / 'Art/genesis/drawings/Sacks.npz')[kind].astype('f8'); n, rows, R = 88, 72, 9; p[:, 2] -= p[:, 2].min(); s = w / 45; p = p * (s, s, s if tied else s * .86); base = (rows + 1) * n; c = len(p) - 1
    ring = lambda q, i: i % n if q == 0 else base + (q - 1) * n + i % n; cell = lambda j, i: (j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i); box = lambda j, i: ((i / n, j / rows), ((i + 1) / n, j / rows), ((i + 1) / n, (j + 1) / rows), (i / n, (j + 1) / rows))
    F = [cell(j, i) for j in range(rows) for i in range(n)]; T = [t for j in range(rows) for i in range(n) for t in box(j, i)]; foot = [(ring(q, i + 1), ring(q, i), ring(q + 1, i), ring(q + 1, i + 1)) for q in range(R - 1) for i in range(n)] + [(ring(R - 1, i + 1), ring(R - 1, i), c) for i in range(n)]
    lo, hi = p[:, :2].min(0), p[:, :2].max(0); T += [tuple((p[v, :2] - lo) / (hi - lo) * .3 + .1) for f in foot for v in f]; body = mesh('sack', p.tolist(), F + foot, sackcloth(), T); parts.append(body)
    j0 = 60 if tied else 48; N = np.empty(len(p) * 3, 'f'); body.data.vertices.foreach_get('normal', N); q = p - N.reshape(-1, 3) * .28; parts.append(mesh('inside', q[j0 * n:base].tolist(), [tuple(v - j0 * n for v in cell(j, i)[::-1]) for j in range(j0, rows) for i in range(n)], sackcloth(), [t for j in range(j0, rows) for i in range(n) for t in box(j, i)[::-1]]))      # the other side of the cloth, where it shows
    if tied:
        j = 58; r = p[j * n:(j + 1) * n]; m = r.mean(0); d = np.percentile(np.linalg.norm(r[:, :2] - m[:2], axis=1), 88) + .35; jute = once('jute', lambda: ph('rough_linen', (.52, .40, .24), .1)); a_ = [i * 2 * pi / 12 for i in range(31)]
        pipe([(m[0] + cos(a) * d, m[1] + sin(a) * d, m[2] - 1. + a * .16) for a in a_], .42, jute, 6, (.4, 5)); [pipe([(m[0] + d, m[1], m[2]), (m[0] + d + 2.4, m[1] + y * .4, m[2] - 1.), (m[0] + d + 3.6, m[1] + y, m[2] - 9 - y)], .36, jute, 5, (.4, 5)) for y in (-1.8, 2.2)]
    else:
        z = p[60 * n:base, 2].min() - 2; m = p[:base].mean(0)
        for i in range(30):
            a, d = i * 2.4, (i / 30) ** .5 * w * .36; r = rnd(2.4, 3.5); e = Vector((rnd(-1, 1), rnd(-1, 1), rnd(-.25, .25))).normalized(); long_, seed = rnd(.15, .5), rnd(0, 99); at_ = Vector((m[0] + cos(a) * d, m[1] + sin(a) * d, z + 4.6 * (1 - (d / (w * .36)) ** 2) + (1.5 if i % 3 == 0 else -.9) + rnd(-.4, .4)))
            lump(lambda v: at_ + (v + e * v.dot(e) * long_) * r * (.95 + .17 * noise.noise(v * 1.1 + Vector((seed, 0, 0))) + .045 * noise.noise(v * 2.8 + Vector((0, seed, 0)))), once('potato', potato), (16, 11), 1.)
    for o in parts[k:k + 2]: thin(o, .55)
    turned_(k, at, turn)
def crock(at, r, h, lid=True, gain=(1.12, .84, .64)): # a jar of burnt clay under a cloth
    clay = once(f'crock{gain[0]}', lambda: ph('clay_plaster', gain, 0.)); x, y, z = at; q = path(*[(k * r, 0, t * h) for k, t in ((.62, 0), (.92, .22), (1., .48), (.86, .74), (.62, .88), (.66, 1.))], n=3); n = 20; V = [(x + p.x * cos(2 * pi * i / n), y + p.x * sin(2 * pi * i / n), z + p.z) for p in q for i in range(n)]; m = len(q)
    F = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(m - 1) for i in range(n)]; parts.append(mesh('crock', V, F, clay, [(c, d) for a in range(m - 1) for i in range(n) for c, d in ((i / n, a / m), ((i + 1) / n, a / m), ((i + 1) / n, (a + 1) / m), (i / n, (a + 1) / m))]))
    if lid:
        R, N = [], 24
        for k, dz in ((0., .9), (.5, .8), (.72, .2), (.86, -2.6), (.98, -4.6)): R.append([(x + r * k * cos(2 * pi * i / N) * (1 + (.07 * sin(i * 2.6) if k > .8 else 0)), y + r * k * sin(2 * pi * i / N) * (1 + (.07 * sin(i * 2.6) if k > .8 else 0)), z + h + dz + (.6 * sin(i * 2.6) if k > .9 else 0)) for i in range(N)])
        V = [p for c in R for p in c]; F = [(a * N + i, (a + 1) * N + i, (a + 1) * N + (i + 1) % N, a * N + (i + 1) % N) for a in range(4) for i in range(N)]; parts.append(mesh('cloth', V, F, linen(), [(V[c][0] * .03, V[c][1] * .03) for f in F for c in f])); pipe([(x + r * .82 * cos(a), y + r * .82 * sin(a), z + h - 1.6) for a in [i * 2 * pi / 16 for i in range(17)]], .45, once('jute', lambda: ph('rough_linen', (.52, .40, .24), .1)), 5, (.4, 5))
def stack(at, turn, cols, rows): # split wood between two posts, its cut ends to the room
    k = len(parts)
    for row in range(rows):
        for i in range(cols - row % 2):
            j = len(parts); firewood(Vector((0, 0, 0)), 20, 6.7); [o.data.transform(Matrix.Translation(Vector((-cols * 6 + 6.4 + (row % 2) * 6 + i * 12 + rnd(-.7, .7), rnd(-1.6, 1.6), 6.4 + 10.2 * row)) * .01) @ Matrix.Rotation(pi / 2, 4, 'Z')) for o in parts[j:]]
    for s in (-1, 1): hewn((s * (cols * 6 + 4), 0, 0), (s * (cols * 6 + 4), 0, rows * 10.4 + 12), 7, 7, (0, 1, 0), wave=.2)
    turned_(k, at, turn)
def shelf(a, b, z, deep, wall, brackets=2, inset=.1): # a plank on hewn brackets. a, b: its ends against the wall; wall: the way out of it
    a, b, w = Vector((*a, z)), Vector((*b, z)), Vector((*wall, 0)); n = (b - a).normalized(); board(a + w * deep / 2, b + w * deep / 2, deep, 3.6, (0, 0, 1), 'Fresh', .6, .2)
    for i in range(brackets): p = a.lerp(b, inset + (1 - 2 * inset) * i / max(1, brackets - 1)); board(p + w * 2 - Vector((0, 0, 28)), p + w * (deep * .86) - Vector((0, 0, 2.6)), 5, 4.6, n, 'Beam', .4, 0); board(p + w * 1.8 - Vector((0, 0, 32)), p + w * 1.8 - Vector((0, 0, 2)), 7, 3.6, w, 'Beam', .4, 0)
def pegs(a, b, z, wall, n): # a rail with whittled pegs
    a, b, w = Vector((*a, z)), Vector((*b, z)), Vector((*wall, 0)); board(a + w * 1.6, b + w * 1.6, 11, 3, w, 'Fresh', .5, .1); out = [a.lerp(b, (i + .5) / n) for i in range(n)]; [hewn(p + w * 2.6, p + w * 14 + Vector((0, 0, 3.6)), 2.7, 2.7, (0, 0, 1), 'Fresh', wave=.12) for p in out]; return [p + w * 11 + Vector((0, 0, 1)) for p in out]
def seat(at, turn, W, D, H): # a bench of one thick board on four legs that go through it
    k = len(parts); [board((-W / 2 + rnd(-1, 1), s * D / 4, H - 2.4), (W / 2 + rnd(-1, 1), s * D / 4, H - 2.4), D / 2 - .5, 4.8, (0, 0, 1), 'Fresh', .9, .3) for s in (-1, 1)]
    for x in (-1, 1): board((x * (W / 2 - 16), -D / 2 + 1, H - 7), (x * (W / 2 - 16), D / 2 - 1, H - 7), 8, 4.4, (1, 0, 0), 'Beam', .5, 0); [leg((x * (W / 2 - 16), s * (D / 2 - 5), H - 5), (x * (W / 2 - 9), s * (D / 2 - 1), 0)) for s in (-1, 1)]
    turned_(k, at, turn)

def paper(name): return once('drawing' + name, lambda: surface('Drawing' + name, picture(ROOT / f'Art/genesis/drawings/{name}.jpg'), k=.9))   # charcoal on old paper: the people, the animals and the lighthouse of the island
def drawing(name, at, wall, w, framed=True, lean=0.): # at: the middle, on the wall; wall: the way out of it
    k = len(parts); im = Image.open(ROOT / f'Art/genesis/drawings/{name}.jpg'); h = w * im.size[1] / im.size[0]; n = 8; lift_ = (lambda u, v: .5) if framed else (lambda u, v: .5 + 2.6 * max(0, abs(u - .5) * 2 - .55) ** 2 * (1.2 - v) * 3 + .7 * max(0, .4 - v))
    V = [(lift_(i / n, j / n), (i / n - .5) * w, (j / n - .5) * h) for j in range(n + 1) for i in range(n + 1)]; F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]; parts.append(mesh('drawing', V, F, paper(name), [((c % (n + 1)) / n, c // (n + 1) / n) for f in F for c in f]))
    if framed:
        b = 5.2; [board((1.4, s * (w / 2 + b / 2 - .6), -h / 2 - b), (1.4, s * (w / 2 + b / 2 - .6), h / 2 + b), b, 2.8, (1, 0, 0), 'Frame', .5, 0) for s in (-1, 1)]; [board((1.7, -w / 2, s * (h / 2 + b / 2 - .6)), (1.7, w / 2, s * (h / 2 + b / 2 - .6)), b, 2.8, (1, 0, 0), 'Frame', .5, 0) for s in (-1, 1)]
    else: [nail((1.2, s * (w / 2 - 2.5), h / 2 - 2), (1, 0, 0), .5) for s in (-1, 1)]
    turn = degrees(atan2(wall[1], wall[0])); [o.data.transform(Matrix.Translation(Vector(at) * .01) @ Matrix.Rotation(radians(turn), 4, 'Z') @ Matrix.Rotation(radians(lean), 4, 'X')) for o in parts[k:]]
WOOD['Frame'] = ('brown_planks_03', False, P2, 200, (.62, .48, .36), 0.)
def base_(got): # lying flat, standing on its foot, its middle at the origin
    for o in got: o.data.transform(Matrix.Rotation(pi / 2, 4, 'X'))
    lo, hi = span(got); [o.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))) for o in got]; return got
def dart(p, up): # in the board, its point towards -X
    p = Vector(p); w = Vector((1, .06, radians(up))).normalized(); steel_, red = tint('Steel', (.30, .30, .31)), tint('DartRed', (.32, .03, .02)); pipe([p - w * 1.5, p + w * 2], .12, steel_, 5, (.2, 9)); pipe([p + w * 2, p + w * 3, p + w * 7], lambda t: .3 + .28 * (t > .2), tint('Brass', (.45, .30, .10)), 8, (.2, 9)); pipe([p + w * 7, p + w * 11], .2, cut_(), 6, (.2, 40)); s = w.orthogonal().normalized()
    for i in range(3): d = s * cos(i * 2.094) + w.cross(s) * sin(i * 2.094); q = [p + w * 9, p + w * 10.4 + d * 1.9, p + w * 13 + d * 1.9, p + w * 12.4]; shape('flight', q, [(0, 1, 2, 3)], red, [[(0, 0)] * 4]); shape('flight', q, [(3, 2, 1, 0)], red, [[(0, 0)] * 4])
BOARDS = (10.8, 39.2, 67.2, 96., 127.7, 166.3, 206.3)      # the tops of the scanned bookcase's shelves
def case(at, turn, wide): # the bookcase; returns a way to name a place on it: shelf, along it from its middle, out of its middle -> a point
    thing('wooden_bookshelf_worn', (*at, 0), turn, (wide / 138, .72, .97), 5200); a = radians(turn); return lambda n, u, v=0.: (at[0] + u * cos(a) - v * sin(a), at[1] + u * sin(a) + v * cos(a), BOARDS[n] * .97)
def dresser(at, turn):
    p = case(at, turn, 130); red, brown, pale_ = (1.12, .84, .64), (.86, .66, .50), (1.36, 1.22, .98)
    thing('wicker_basket_01', p(0, -34), turn + 3, 1.05, 4200); thing('ceramic_pot', p(0, 26), turn, .56, 1500)
    thing('brass_pot_02', p(1, -36), turn + 20, .95, 1500); thing('wooden_bowl_01', p(1, 4), turn + 40, .95, 1500); x, y, z = p(1, 4); thing('wooden_bowl_01', (x, y, z + 3), turn + 100, .9, 1500); crock(p(1, 40), 9, 18, True, pale_)
    [crock(p(2, u, v), r, h, l, g) for u, v, r, h, l, g in ((-44, 0, 8.5, 19, True, red), (-24, 2, 8, 17, True, red), (-5, -1, 8.5, 19, False, brown), (18, 1, 7.5, 16, True, pale_), (39, 0, 9, 19, True, red))]
    thing('metal_jug', p(3, -40), turn, .78, 1800); [thing('wooden_bowl_02', p(3, u), turn + u, 1.15, 900) for u in (-14, 4, 21)]; thing('wooden_cutting_board', p(3, 44, 6), turn + 90, .8, 500, tilt=(72, 0))
    thing('brass_pot_01', p(4, -32), turn, .95, 2400); thing('brass_pan_01', p(4, 8, 5), turn + 8, .70, 1800, tilt=(76, 0)); crock(p(4, 40), 9.5, 24, True, brown)
    thing('wicker_basket_02', p(5, -34), turn, 1.15, 6000); [bottle(p(5, u, v), h) for u, v, h in ((14, 2, 30), (24, -3, 28), (33, 3, 31))]; crock(p(5, 48), 7, 15, True, red)
    thing('wicker_basket_01', p(6, 14), turn + 4, 1.1, 4200)
def bookcase(at, turn):
    p = case(at, turn, 106)
    own_('BlanketRoll', p(0, -14), radians(turn) + pi / 2, 1., 4000); x, y, z = p(0, 30); crock((x, y, z), 9, 17)
    books(p(1, -43), turn, 88, .88, 1, 1); books(p(2, -6), turn, 51, .88, 2, 2); thing('wooden_bowl_02', p(2, -28), turn, 1.3, 900)
    thing('mantel_clock_01', p(3, -20), turn, 1.05, 6000); books(p(3, 3), turn, 41, .98, 1, 3); books(p(4, -43), turn, 60, 1.08, 2, 4); thing('metal_jug', p(4, 32), turn, .8, 1800)
    thing('wooden_lantern_01', p(5, -26), turn + 12, .6, 4200); [bottle(p(5, u, v), h) for u, v, h in ((8, 2, 29), (18, -3, 31))]; crock(p(5, 36), 8, 19, True, (.86, .66, .50))
    a = radians(turn); [put(o, p(6, 0), (0, 0, a), .0178) for o in shipped()]
def shipped(): # a ship under sail, whittled in the evenings; its middle over the origin, its keel at 0
    got = scan('dutch_ship_medium', None, None); [thin(o, .24 if 'hull' in o.name else .4) for o in got]; lo, hi = span(got); [o.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))) for o in got]; return got
def table(at, turn, W, D, H, stretch=True): # boards on four squared legs
    k = len(parts); [board((-W / 2 + rnd(-.8, .8), y, H - 2.1), (W / 2 + rnd(-.8, .8), y, H - 2.1), d - .3, 4.2, (0, 0, 1), 'Fresh', .7, .25) for y, d in widths(-D / 2, D / 2, 20)]; x, y = W / 2 - 13, D / 2 - 7
    for sx in (-1, 1): [hewn((sx * x, sy * y, 0), (sx * x, sy * y, H - 4), 8, 8, (1, 0, 0), wave=.25) for sy in (-1, 1)]; board((sx * x, -y, H - 10), (sx * x, y, H - 10), 10, 4, (1, 0, 0), 'Beam', .5, 0); board((sx * x, -y, 16), (sx * x, y, 16), 7, 4, (1, 0, 0), 'Beam', .5, 0)
    for sy in (-1, 1): board((-x, sy * y, H - 10), (x, sy * y, H - 10), 10, 4, (0, 1, 0), 'Beam', .5, 0)
    board((-x, 0, 16), (x, 0, 16), 8, 4, (0, 1, 0), 'Beam', .5, 0); turned_(k, at, turn)
def cards(at, n, seed): # a game broken off: a pack, two hands face down, some thrown on the table
    r = random.Random(seed); back, face = tint('CardBack', (.23, .045, .035)), tint('CardFace', (.62, .58, .48)); pip = tint('CardPip', (.30, .03, .02)); ink = tint('CardInk', (.02, .02, .02))
    def one_(x, y, z, a, m, count=0):
        c, s = cos(a), sin(a); q = lambda u, v, h=0: (at[0] + x + u * c - v * s, at[1] + y + u * s + v * c, at[2] + z + h); shape('card', [q(-3.1, -4.4), q(3.1, -4.4), q(3.1, 4.4), q(-3.1, 4.4), *[q(u, v, -.12) for u, v in ((-3.1, -4.4), (3.1, -4.4), (3.1, 4.4), (-3.1, 4.4))]], [(0, 1, 2, 3)] + [(4 + i, 4 + (i + 1) % 4, (i + 1) % 4, i) for i in range(4)], m, [[(0, 0)] * 4] * 5)
        for u, v in ((0, 0), (-1.4, 2.6), (1.4, -2.6), (1.4, 2.6), (-1.4, -2.6))[:count]: shape('pip', [q(u - .55, v, .04), q(u, v - .75, .04), q(u + .55, v, .04), q(u, v + .75, .04)], [(0, 1, 2, 3)], pip if a > 0 else ink, [[(0, 0)] * 4])
    for i in range(6): one_(-16 + r.uniform(-.3, .3), 4 + r.uniform(-.3, .3), .2 + i * .35, .3 + r.uniform(-.05, .05), back)
    for i in range(n): one_(r.uniform(-7, 12), r.uniform(-9, 9), .2 + i * .16, r.uniform(-1.5, 1.5), face, r.choice((1, 3, 5)))
    for sx, a0 in ((30, .2), (-34, -.3)): [one_(sx + i * 1.3, -13 + i * .5, .2 + i * .14, a0 + i * .12, back) for i in range(5)]
BOUND = ((92, 40, 32), (46, 58, 45), (44, 52, 66), (132, 96, 62), (68, 48, 36), (122, 113, 97), (38, 35, 34), (138, 108, 62), (58, 74, 71), (108, 62, 43), (66, 72, 50), (164, 149, 120))      # calf, cloth and vellum, long on a shelf
def bindings(): # one picture for all books: a back with its bands and label for each of BOUND, under it their boards, at the foot the edges of leaves
    from scipy.ndimage import gaussian_filter as soft
    r = np.random.default_rng(5); n = len(BOUND); c = np.zeros((1024, 128 * n, 3), 'f'); h = np.zeros((1024, 128 * n), 'f'); gilt = np.array((158, 126, 70), 'f')
    for i, tone in enumerate(BOUND):
        a = c[:, i * 128:(i + 1) * 128]; b = h[:, i * 128:(i + 1) * 128]; a[:900] = tone; cloth = i % 3 == 1
        for y in ((70, 190, 310, 430, 550) if i % 2 == 0 else (60, 560)): # raised bands with a gilt line to either side, or only the lines
            if not cloth: b[y - 7:y + 7] = np.sin(np.linspace(0, pi, 14))[:, None] * 5; a[y - 7:y + 7] *= 1.12
            for q in (y - 13, y + 11): a[q:q + 2] = gilt * (.55 + .45 * r.random((2, 128, 1)))
        y = 92 + 120 * (i % 2); a[y:y + 76, 16:112] = ((46, 30, 26), (150, 136, 108), (30, 34, 30))[i % 3] if not cloth else (158, 145, 116); ink = gilt if a[y + 5, 40].mean() < 80 else np.array((52, 42, 34), 'f')
        for q in range(4): w = int(r.uniform(18, 42)); m = r.random(w * 2) > .24; a[y + 12 + q * 15:y + 18 + q * 15, 64 - w:64 + w][:, m] = ink
        a[640:900] *= .94; b[:900] += (1.1 * np.sin(np.arange(900) * 1.6)[:, None] * np.sin(np.arange(128) * 1.6)) if cloth else soft(r.standard_normal((900, 128)), 1.6) * 5
        side = np.minimum(np.arange(128), 127 - np.arange(128)) / 9.; worn = np.maximum(np.exp(-side)[None], np.maximum(np.exp(-np.arange(640) / 9.), np.exp(-(639 - np.arange(640)) / 9.))[:, None]) * np.clip(.5 + soft(r.standard_normal((640, 128)), 5) * 9, 0, 1); a[:640] += (np.array((150, 124, 92), 'f') - a[:640]) * .55 * worn[..., None]
    c[900:] = np.array((176, 158, 122), 'f') * (.80 + .20 * soft(r.standard_normal((1, 128 * n)), (0, .7)) * 1.6)[..., None]; c *= 1 + .5 * np.clip(soft(r.standard_normal(h.shape), 14) * 16, -.4, .3)[..., None]
    gy, gx = np.gradient(h); N = np.dstack([-gx * .5, gy * .5, np.ones_like(h)]); N /= np.linalg.norm(N, axis=2, keepdims=True); a, b = MADE / 'Books_c.jpg', MADE / 'Books_n.jpg'; keep(Image.fromarray(c.clip(0, 255).astype('uint8')), a); keep(Image.fromarray(((N * .5 + .5) * 255).astype('uint8')), b); return surface('Books', picture(a), picture(b, data=True), k=.68)
def tome(kind, t, d, h): # a book on its foot, its back to -Y and its left board on X 0
    V, F, T = [], [], []; u0 = kind / len(BOUND); U = lambda u, v: (u0 + (.03 + .94 * u) / len(BOUND), v); y0, y1 = -d / 2, d / 2; e, k = .32, 8
    def face(q, uv): F.append(tuple(range(len(V), len(V) + len(q)))); V.extend(q); T.extend(uv)
    arc = [(t * (.5 - .5 * cos(pi * i / k)), y0 + .5 - (.5 + t * .13) * sin(pi * i / k) ** .7) for i in range(k + 1)]; n = len(V); V += [(x, y, z) for x, y in arc for z in (0, h)]      # the back is one round skin
    for i in range(k): F.append((n + 2 * i, n + 2 * i + 2, n + 2 * i + 3, n + 2 * i + 1)); T.extend((U(i / k, .377), U((i + 1) / k, .377), U((i + 1) / k, .998), U(i / k, .998)))
    out = [(0, y1)] + arc + [(t, y1)]; ins = [(e, y1)] + [(min(t - e, max(e, x)), y0 + .85) for x, _ in arc] + [(t - e, y1)]; C = [U(.1, .14), U(.9, .14), U(.9, .36), U(.1, .36)]
    face([(0, y1, 0), (0, y0 + .5, 0), (0, y0 + .5, h), (0, y1, h)], C); face([(t, y0 + .5, 0), (t, y1, 0), (t, y1, h), (t, y0 + .5, h)], C); face([(e, y0 + .85, 0), (e, y1, 0), (e, y1, h), (e, y0 + .85, h)], C); face([(t - e, y1, 0), (t - e, y0 + .85, 0), (t - e, y0 + .85, h), (t - e, y1, h)], C)
    for x in (0, t - e): face([(x + e, y1, 0), (x, y1, 0), (x, y1, h), (x + e, y1, h)], C)
    for a, b, p, q in zip(out, out[1:], ins, ins[1:]): face([(*a, h), (*b, h), (*q, h), (*p, h)], C); face([(*b, 0), (*a, 0), (*p, 0), (*q, 0)], C)
    a, b, c_, d_, lo, hi = e, t - e, y0 + .85, y1 - .45, .35, h - .4; P = [U(.1, .01), U(.9, .01), U(.9, .11), U(.1, .11)]; face([(a, c_, hi), (b, c_, hi), (b, d_, hi), (a, d_, hi)], P); face([(b, d_, lo), (a, d_, lo), (a, d_, hi), (b, d_, hi)], P)      # leaves
    parts.append(mesh('book', V, F, once('books', bindings), T)); return parts[-1]
def books(at, turn, wide, size=1., lean=1, seed=0): # upright, their backs to the room, till the shelf is full; the last ones lean on the rest. at: the foot of the first on the wall side
    r = np.random.default_rng(seed); k = len(parts); x, last, run, row = 0., 0., 0, []
    while True:
        if not run: run = int(r.integers(3, 6)) if r.random() < .3 else 1; kind = int(r.choice([q for q in range(len(BOUND)) if q not in [g[0] for g in row[-3:]]])); t, d, h = r.uniform(2.2, 4.9) * size, r.uniform(12.5, 16) * size, r.uniform(18.5, 26.5) * size      # now and then the volumes of one work
        run -= 1; row.append((kind, t, d, h + r.uniform(-.1, .1)))
        if sum(g[1] + .12 for g in row) > wide - (4.5 if lean else 0): row.pop(); break
    for i, (kind, t, d, h) in enumerate(row):
        o = tome(kind, t, d, h); tilt = radians(9.5) if i >= len(row) - lean else 0.
        if tilt and i == len(row) - lean: x += min(last * tan(tilt), h * sin(tilt))
        o.data.transform(Matrix.Translation(Vector((x, d / 2 - 8.2 + r.uniform(0, 1.3), 0)) * .01) @ Matrix.Rotation(-tilt, 4, 'Y')); x += t / cos(tilt) + .12; last = h
    turned_(k, at, turn)
def block(at, r=21, h=44): # a piece of trunk to split wood on, the axe left in it
    k = len(parts); pipe([(0, 0, 0), (.6, .3, h * .5), (0, 0, h)], lambda t: r * (1.06 - .06 * t), once('chopbark', lambda: ph('bark_brown_02', (1.1, .98, .84), .3)), 22, (3, 90), ends=ringed(), lumps=.05); turned_(k, at, 25)
@piece('BigHouseThings')
def f():
    # ---- the hall: pegs and a seat between two doors, a dresser, water by the front door
    y = 138.6; M('pegs and seat'); at = pegs((76, y), (162, y), 166, (0, -1), 4); shelf((64, y), (172, y), 192, 26, (0, -1), 2, .045); seat((118, 121, 0), 180, 104, 30, 44)
    j = len(parts); own_('Rope', (0, 0, 0), 0, 1.1, 5000); [o.data.transform(Matrix.Translation(Vector((at[0].x, at[0].y - 1, at[0].z - 12)) * .01) @ Matrix.Rotation(pi / 2, 4, 'X')) for o in parts[j:]]
    thing('wooden_lantern_01', (at[1].x, at[1].y - 2, at[1].z - 52), 25, 1., 5200); thing('fishermans_hat', (at[3].x, 134, at[3].z - 7), 0, 1., 1600, tilt=(74, 0)); own_('Bag', (142, 122, 44.4), radians(100), .86, 11000); own_('BlanketRoll', (92, 126, 194), pi / 2, 1., 4000); thing('wicker_basket_01', (142, 126, 194), 3, 1., 4200)
    thing('rubber_boots', (74 + 20, 122, 0), 184, 1., 4200, pick='boots_l'); thing('rubber_boots', (126 - 20, 120, 0), 176, 1., 4200, pick='boots_r')
    M('dresser'); dresser((-60, -262), 90)
    M('water barrel'); thing('wine_barrel_01', (360, -116, 0), 40, .92, 4600); thing('wooden_bowl_01', (362, -112, 87 * .92 - 3), 120, .8, 1500); M('bucket'); thing('wooden_bucket_01', (366, -178, 0), 30, 1.05, 2600)
    M('broom'); thing('wooden_broom', (384, 126, 13), 88, 1.05, 4600, tilt=(0, 5)); M('mat'); rug((345, 0, 0), 96, 72, 90, woven('Mat', 96, 72, plain_, 3))
    M('picture'); drawing('Light', (-83.6, -171, 158), (1, 0), 52); M('rug'); rug((168, -150, 0), 236, 160, 90, woven('Kilim', 200, 128, kilim, 7))
    M('curtain'); curtains(1, 401, -1, -290, -186, 96, 192); curtains(0, 531, -1, -200, -96, 84, 180); curtains(0, -531, 1, -300, -196, 84, 180); curtains(1, -401, 1, -250, -140, 96, 192); curtains(1, -401, 1, -470, -366, 96, 192); curtains(1, 401, -1, 290, 394, 96, 192); curtains(0, 531, -1, 180, 284, 84, 180)
    # ---- the room to work in: split wood, a block with the axe, tools on the wall
    M('firewood'); stack((-340, 178, 0), 0, 8, 8); thing('wicker_basket_01', (-262, 174, 0), 8, 1.35, 4200)
    for i in range(9): leg((-274 + i * 3 + rnd(-2, 2), 168 + rnd(-6, 6), 10 + i % 3 * 4), (-256 + i * 2 + rnd(-3, 3), 180 + rnd(-6, 6), 15 + i % 3 * 5), 1.5)
    M('chopping block'); block((-196, 226, 0)); thing('wooden_axe_03', (-217.7, 236.1, 74.4), 65, 1.2, 2600, tilt=(125, 0)); yw = 151.4; M('tools'); h = pegs((-224, yw), (-56, yw), 158, (0, 1), 7)
    thing('handsaw_wood', (h[1].x, h[1].y - 6, 152), 90, 1.1, 1700, tilt=(90, 0)); thing('rusted_spade_01', (h[6].x, h[6].y - 5, 99), 0, 1., 3400); thing('cross_pein_hammer', (h[3].x, h[3].y - 6, 134), 0, 1.15, 1500); thing('vintage_hand_drill', (h[4].x, h[4].y - 5, 140), 0, 1.15, 4200)
    j = len(parts); own_('Rope', (0, 0, 0), 0, 1., 5000); [o.data.transform(Matrix.Translation(Vector((h[5].x, h[5].y - 1, h[5].z - 11)) * .01) @ Matrix.Rotation(pi / 2, 4, 'X')) for o in parts[j:]]
    M('shelf'); shelf((53.6, 296), (53.6, 456), 128, 26, (-1, 0), 2); crock((42, 316, 130), 9, 22); crock((41, 340, 130), 8, 18, True, (.86, .66, .50)); thing('ceramic_pot', (41, 376, 130), 90, .5, 1500); thing('hand_plane_no4', (42, 414, 130), 80, 1., 3000); crock((42, 440, 130), 7.5, 20, False, (1.36, 1.22, .98)); M('onions'); onions((40, 330, 125)); onions((41, 352, 125), 8)
    # ---- the room to sleep in
    M('on the shelf'); books((-388, 24, 157.8), -90, 22, .92, 1, 5); thing('wooden_lantern_01', (-388, -60, 157.8), 80, .78, 4200); M('night table'); thing('small_wooden_table_01', (-372, -62, 0), 90, (.72, 1.1, .98)); thing('wooden_candlestick', (-380, -80, 52), 0, 1., 1200)
    M('rug'); rug((-246, -190, 0), 200, 128, 90, woven('Broad', 200, 128, lambda v, u: broad(u, v), 13)); M('picture'); drawing('Nigar', (-96.4, -175, 156), (-1, 0), 42); M('pegs'); h = pegs((-96.4, -470), (-96.4, -340), 162, (-1, 0), 4); M('basket'); thing('wicker_basket_01', (-120, -500, 0), 90, 1.3, 4200)
    M('suitcase'); [put(o, (-352, -488, 0), (0, 0, radians(16)), .95) for o in base_(scan('vintage_suitcase', 'case_01', None))]
    # ---- the room for the evening: a table with a game of cards, darts, books, a chair that rocks, an ukulele
    M('table'); table((232, 346, 0), 0, 158, 82, 76); T = 76.; cards((226, 344, T), 7, 4); thing('sungka_board', (290, 344, T), 8, 1., 3000); thing('wooden_candlestick', (252, 370, T), 0, 1., 1200); thing('wooden_bowl_02', (184, 370, T), 0, 1.25, 900); bottle((208, 374, T), 29)
    [put(twin(o), (x, y_, T), (0, 0, radians(a)), .62) for o, x, y_, a in [(middle(q, (.5, .5, 0)), *w) for q, w in zip(scan('brass_goblets', None, 2400), ((268, 322, 30), (196, 328, 200), (244, 316, 80)))]]
    for x, y_, a in ((186, 278, 10), (280, 280, 70), (240, 418, 130), (126, 350, 40)): M('stool'); thing('wooden_stool_01', (x, y_, 0), a, 1., 2600)
    M('rug'); rug((232, 348, 0), 232, 164, 0, woven('Hearthrug', 232, 164, kilim2, 9))
    M('darts'); j = len(parts); n = 26
    for i in range(n): a = 2 * pi * i / n; board((0, cos(a) * 30, sin(a) * 30), (3.4, cos(a) * 30, sin(a) * 30), 7.6, 6, (0, cos(a), sin(a)), 'Beam', .4, 0)
    [o.data.transform(Matrix.Translation(Vector((66.4, 341, 168)) * .01)) for o in parts[j:]]; thing('dartboard', (66.8, 341, 168), 90, 1.06, 4200)
    dart((71, 341 + 4, 168 + 9), 8); dart((71, 341 - 11, 168 + 2), -6); dart((71, 341 + 2, 168 - 5), 3); M('small shelf'); shelf((401, 418), (401, 480), 128, 20, (-1, 0), 2, .16); crock((390, 466, 130), 6, 13, False)
    M('bookcase'); bookcase((122, 508), 0)
    M('rocking chair'); thing('Rockingchair_01', (340, 470, -10), -42, 1.02, 7000); M('ukulele'); thing('Ukulele_01', (394, 226, 92), -90, 1.25, 5200); [hewn((400, 226 + s * 3.4, 158), (389, 226 + s * 3.4, 160), 1.8, 1.8, (0, 0, 1), 'Fresh', wave=.1) for s in (-1, 1)]; M('bench'); thing('painted_wooden_bench', (375, 338, 0), -90, (1.05, 1., .88))
    M('picture'); drawing('Wolf', (343, 527, 162), (0, -1), 60); M('picture'); drawing('Goat', (66.4, 220, 156), (1, 0), 52, False, 1.6)
    # ---- the upper floor: a desk under the window with the map of the island, portraits, stores where the roof is low
    T = 76.; k = len(parts); M('desk'); table((0, 492, 0), 0, 134, 62, 76); own('PaperMap', (-8, 493, T + .2), radians(94), .98); thing('seadogs_compass', (24, 482, T), -30, 1.3, 5200); thing('wooden_candlestick', (-54, 512, T), 0, 1., 1200); M('stool'); thing('wooden_stool_01', (4, 432, 0), 12, 1., 2600)
    M('books'); z = T + .1
    for kind, t, d, h, a in ((4, 4.2, 17, 25, 8), (1, 3.1, 15, 22, -5), (7, 2.6, 13, 19, 20)): o = tome(kind, t, d, h); o.data.transform(Matrix.Translation(Vector((50, 482, z)) * .01) @ Matrix.Rotation(radians(a), 4, 'Z') @ Matrix.Rotation(pi / 2, 4, 'Y') @ Matrix.Translation(Vector((-t, 0, -h / 2)) * .01)); z += t + .1      # three lie on the desk
    M('rug'); rug((0, 270, 0), 232, 150, 88, woven('Loft', 232, 150, zigzag, 11)); M('rocking chair'); thing('Rockingchair_01', (182, 330, -10), -70, 1.02, 7000); M('spinning wheel'); thing('spinning_wheel_01', (200, 455, 0), 200, 1., 9000); M('basket'); thing('wicker_basket_02', (140, 470, 0), 20, 1.5, 6000)
    M('picture'); drawing('Rauf', (-108, 533.6, 158), (0, -1), 46); M('picture'); drawing('Dost', (108, 533.6, 158), (0, -1), 46); M('picture'); drawing('Fawn', (221, 46.6, 156), (0, 1), 58)
    for y_, t, s in ((-300, 20, .74), (-232, 200, .76), (-164, 80, .72)): M('barrel'); thing('wine_barrel_01', (-356, y_, 0), t, s, 4600)
    M('sacks'); sack((352, -262, 0), 46, 58, 20); sack((356, -216, 0), 42, 52, 70); sack((312, -238, 0), 40, 34, 130, False); M('baskets'); thing('wicker_basket_02', (350, -168, 0), 20, 1.7, 6000); thing('wicker_basket_01', (352, -112, 0), 95, 1.3, 4200); M('basket'); thing('wicker_basket_01', (-352, -96, 0), 80, 1.4, 4200)
    M('curtain'); curtains(0, 531, -1, -62, 62, 106, 206)      # none at the other end: there one comes up the stairs, and it left him no room
    for o in parts[k:]: o.data.transform(Matrix.Translation((0, 0, UP * .01)))
    done('BigHouseThings')

@piece('BigHouseCellarThings')
def f():
    k = len(parts); M('firewood'); stack((-168, 518, 0), 180, 8, 9); W = -541.; M('shelves')   # wood for the generator beside its door
    for z, n in ((112, 4), (154, 4)): shelf((-450, W), (-40, W), z, 30, (0, 1), n)
    x = -440.
    while x < -62: r = rnd(8.5, 11.5); (crock((x + r, W + 16, 114), r, rnd(20, 27), random.random() < .75, random.choice(((1.12, .84, .64), (.86, .66, .50), (1.36, 1.22, .98))))); x += 2 * r + rnd(3, 9) + (rnd(20, 40) if random.random() < .18 else 0)
    y = W + 15; thing('wicker_basket_02', (-420, y, 156), 180, 1.15, 6000); thing('ceramic_pot', (-350, y, 156), 180, .5, 1500); thing('wicker_basket_01', (-290, y, 156), 0, 1., 4200); thing('brass_pot_02', (-226, y, 156), 20, .8, 1500); crock((-180, y, 156), 10, 24); thing('wicker_basket_01', (-128, y, 156), 4, 1., 4200); crock((-78, y, 156), 9, 20, True, (.86, .66, .50))
    M('barrel'); thing('wine_barrel_01', (36, -400, 0), 100, 1., 4600); M('barrel'); thing('wine_barrel_01', (114, -400, 0), 220, 1., 4600); M('jug'); thing('metal_jug', (76, -348, 0), 20, 1.7, 2200); M('sack'); sack((-446, -468, 0), 38, 48, 10)
    M('barrels on their side'); T = [(82, 482, 47.5), (160, 482, 47.5), (238, 482, 47.5), (121, 484, 112), (199, 480, 112)]      # against the end wall, their lids to the room, on two sills
    for y_ in (456, 510): hewn((40, y_, 5.5), (280, y_, 5.5), 11, 11, (0, 0, 1), 'Beam', wave=.3); [board((x + s * 27, y_, 9), (x + s * 38, y_, 21), 9, 7, (0, 1, 0), 'Beam', .5, 0) for x in (82, 160, 238) for s in (-1, 1)]
    for i, (x, y_, z) in enumerate(T): thing('wine_barrel_01', (x, y_ + 43, z), (3, -4, 2, 5, -3)[i], 1., 4600, tilt=(90, 0))
    M('sacks'); sack((4, 506, 0), 46, 58, 15); sack((-50, 510, 0), 48, 62, 80); sack((-78, 462, 0), 42, 40, 140, False); M('basket'); thing('wicker_basket_02', (-14, 452, 0), 30, 1.5, 6000)
    for o in parts[k:]: o.data.transform(Matrix.Translation((0, 0, DOWN * .01)))
    done('BigHouseCellarThings')

if __name__ == '__main__':
    run(('BigHouse',)); import json; p = OUT / 'models.json'; d = json.loads(p.read_text(encoding='utf-8')); lit = lambda ks: [{'model': m, 'at': [x, y, z + {'G': 0, 'U': UP, 'C': DOWN}[k]], 'yaw': t} for k in ks for m, x, y, z, t in LIGHTS[k]]; own_places = lambda ks: [{'model': m, 'at': [x, y, {'G': 0, 'U': UP, 'C': DOWN}[k]], 'yaw': t} for k in ks for m, x, y, t in PLACES[k]]
    for o in finished:
        n = o.name[3:]; ks = 'C' if 'Cellar' in n else 'GU'; d[n] = {'place': 'built by the player', 'bump': 'mesh', 'axe': False, 'note': ('BigHouseCellar' if ks == 'C' else 'BigHouse') + ', same transform. Nanite on. Axes as in BigHouse/points: Blender, cm; in Unreal Y and every yaw change sign', 'triangles': sum(len(p.vertices) - 2 for p in o.data.polygons), 'boxes': BOXES[n], 'lights': lit(ks), 'players_things': own_places(ks)}
    dump = lambda v: json.dumps(v, ensure_ascii=False); p.write_text('{\n' + ',\n'.join(f' {dump(k)}: {dump(v)}' for k, v in d.items()) + '\n}\n', encoding='utf-8')
