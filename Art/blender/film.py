"""Models of the opening film (design/kino/ssenari.md): the plane, the parachutes, the pack, the receiver, the goose, the figure. Shapes are our own; surfaces are CC0 (Poly Haven, ambientCG).
  python3 Tools/fetch_polyhaven.py && python3 Tools/fetch_ambientcg.py
  blender -b -P Art/blender/film.py [-- names]
Writes Art/film/<Name>.blend for the film (pictures packed inside) and Art/film/<Name>.glb. Every moving part is an object of its own with its pivot in the right place. Metres in Blender, front to +X."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from island import *
from island import cloud, photo, ramp, save
import found
pieces.clear()
FILM = ROOT / 'Art/film'; FILM.mkdir(parents=True, exist_ok=True)

# ---- parts that stay apart
made = []
def part(name, pivot=(0, 0, 0), sharp=35):
    """Joins what was made since the last call into one object with its pivot here (metres)"""
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in parts]; bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1: bpy.ops.object.join()
    o = bpy.context.object; parts.clear(); o.name = o.data.name = name; o.data.transform(Matrix.Translation(-Vector(pivot))); o.location = pivot
    used = [s.material for s in o.material_slots]; order = list(dict.fromkeys(used)); idx = [order.index(used[p.material_index]) for p in o.data.polygons]; o.data.materials.clear(); [o.data.materials.append(m) for m in order]; o.data.polygons.foreach_set('material_index', idx)
    o.data.set_sharp_from_angle(angle=math.radians(sharp)); made.append(o); return o
def deliver(name):
    bpy.context.view_layer.update()
    print(f'WW {name}: ' + ', '.join(f'{o.name} {sum(len(p.vertices) - 2 for p in o.data.polygons)}' for o in made if o.type == 'MESH'), flush=True)
    keep = set(made); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o not in keep]
    for _ in range(3): bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=str(FILM / f'{name}.glb'), export_format='GLB', use_selection=True, export_yup=True, export_image_format='AUTO' if any('Clear' in m.name for m in bpy.data.materials) else 'JPEG', export_jpeg_quality=90, export_animations=True)
    for m in bpy.data.materials: # for the film the cloth lets light through; glTF has no word for it
        if 'Canopy' in m.name:
            t = m.node_tree; b = t.nodes['Principled BSDF']; out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); tr, mx = t.nodes.new('ShaderNodeBsdfTranslucent'), t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .5; t.links.new(b.inputs['Base Color'].links[0].from_socket, tr.inputs['Color']); t.links.new(b.outputs[0], mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs['Surface'])
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(FILM / f'{name}.blend'), compress=True)
def run_film():
    names = [n for n in pieces if not found.only or n in found.only]
    for n in names:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        parts.clear(); made.clear(); mats.clear(); random.seed(sum(map(ord, n))); noise.seed_set(5); pieces[n](); deliver(n)
def at(o_list, m): [o.data.transform(m) for o in o_list]
def M(p): return Vector(p) * 100
def rbox(c, size, r, mat, turn=(0, 0, 0), puff=0., seg=5, tile=60.): # a cushion: a box with round edges; centimetres
    from mathutils import Euler
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); [setattr(v, 'co', Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))) for v in bm.verts]; bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(r, min(size) * .49), segments=seg, profile=.5, affect='EDGES')
    if puff: bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > min(size) * .5], cuts=5, use_grid_fill=True)
    V = []
    for v in bm.verts:
        p = v.co.copy()
        if puff: q = max(0, 1 - (2 * p.x / size[0]) ** 2) * max(0, 1 - (2 * p.y / size[1]) ** 2); p.z += math.copysign(puff * q, p.z) if abs(p.z) > size[2] * .2 else 0
        V.append(p)
    F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); o = solid(V, F, mat, tile, True); o.data.transform(Matrix.Translation(Vector(c) * .01) @ Euler(turn).to_matrix().to_4x4()); return o
def cloth(name, gain=None, grey=0., tex='rough_linen'): return once_('c' + name, lambda: (lambda m: (setattr(m, 'name', 'GX_' + name), m)[1])(ph(tex, gain, grey) if tex[0].islower() else acg(tex, gain, grey)))
def once_(k, make):
    if k not in mats: mats[k] = make()
    return mats[k]
def metal(name='Alu', c=(.52, .53, .54), k=.38): return once_('m' + name, lambda: flat(name, c, k, .9))
def rubber(): return once_('rub', lambda: flat('Rubber', (.02, .02, .021), .8))
def plastic(name='Black', c=(.016, .016, .018), k=.5): return once_('p' + name, lambda: flat(name, c, k))
def clear(name='Clear', alpha=.10, image=None):
    def make():
        m = bpy.data.materials.new('GX_' + name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.75, .85, .85, 1); b.inputs['Roughness'].default_value = .04; b.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED'
        if image: n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(image)); t.links.new(n.outputs['Color'], b.inputs['Base Color']); t.links.new(n.outputs['Alpha'], b.inputs['Alpha'])
        return m
    return once_('g' + name, make)

# ---- the plane: high wing, one engine, four seats, our own design. Metres
def curve(x, table): # smooth through (x, value) without overshoot
    X, Y = zip(*table)
    if x <= X[0]: return Y[0]
    if x >= X[-1]: return Y[-1]
    i = max(k for k in range(len(X)) if X[k] <= x); d = [(Y[k + 1] - Y[k]) / (X[k + 1] - X[k]) for k in range(len(X) - 1)]
    def s(k): return 0 if k in (0, len(X) - 1) or d[k - 1] * d[k] <= 0 else 2 / (1 / d[k - 1] + 1 / d[k])
    h = X[i + 1] - X[i]; t = (x - X[i]) / h; return (2 * t ** 3 - 3 * t * t + 1) * Y[i] + (t ** 3 - 2 * t * t + t) * h * s(i) + (3 * t * t - 2 * t ** 3) * Y[i + 1] + (t ** 3 - t * t) * h * s(i + 1)
TOP = [(-5.5, 2.06), (-3.5, 2.16), (-1.9, 2.40), (-1.2, 2.54), (-.6, 2.57), (.38, 2.55), (1.10, 2.11), (1.5, 2.06), (2.1, 1.98), (2.42, 1.86)]
LOW = [(-5.5, 1.84), (-3.5, 1.44), (-1.9, 1.12), (-1.2, 1.03), (.4, .99), (1.4, 1.02), (2.1, 1.14), (2.42, 1.30)]
WIDE = [(-5.5, .035), (-3.5, .24), (-1.9, .46), (-1.1, .59), (.4, .60), (1.1, .57), (1.7, .52), (2.2, .43), (2.42, .33)]
ROUND = [(-5.5, 2.4), (-3.5, 3.), (-1.6, 4.2), (.2, 5.), (1.1, 3.6), (2.42, 2.5)]
def hullp(x, a):
    t, l, w, n = curve(x, TOP), curve(x, LOW), curve(x, WIDE), curve(x, ROUND); c, s = cos(a), sin(a); return Vector((x, w * math.copysign(abs(c) ** (2 / n), c), (t + l) / 2 + (t - l) / 2 * math.copysign(abs(s) ** (2 / n), s)))
ARC = (lambda A, P: (np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]) / np.linalg.norm(np.diff(P, axis=0), axis=1).sum(), A))(np.linspace(-pi / 2, 1.5 * pi, 4001), np.array([hullp(-.2, a)[1:] for a in np.linspace(-pi / 2, 1.5 * pi, 4001)]))
def round_(t): return float(np.interp(t, *ARC))   # 0..1 round the body from below, evenly by length -> angle
def rb(u, v, a, b, r): qx, qy = abs(u) - a + r, abs(v) - b + r; return min(max(qx, qy), 0) + math.hypot(max(qx, 0), max(qy, 0)) - r   # below 0: inside a rectangle with round corners
def in_screen(p): return rb(p.x - .74, p.y, .335, .50, .07) if p.z > 2.05 else 1
def in_front(p): return max(rb(p.x - .19, p.z - 2.19, .41, .22, .06), p.z - curve(p.x, TOP) + .115)
def in_rear(p): return rb(p.x + .71, p.z - 2.19, .35, .21, .06)
def in_back(p): return rb(p.x + 1.62, p.z - 2.16, .22, .13, .08)
def in_door(p): return rb(p.x + .69, p.z - 1.77, .51, .70, .10) if p.y < 0 else 1
def panes(p): return min(in_screen(p), in_front(p), in_back(p), in_rear(p) if p.y > 0 else 1)
NX, NA = 158, 112
def skinned(field, mats_, thick=1.4, x0=-5.5, x1=2.42, inside=1.):
    G, F = [], []
    for i in range(NX + 1):
        x = x0 + (x1 - x0) * i / NX
        for j in range(NA + 1): a = round_(j / NA); p = hullp(x, a); G.append((*M(p), (x + 5.5) / 8., j / NA)); F.append(field(p))
    V, f = cut(G, F, [(i * (NA + 1) + j, i * (NA + 1) + j + 1, (i + 1) * (NA + 1) + j + 1, (i + 1) * (NA + 1) + j) for i in range(NX) for j in range(NA)]); return sheet([v[:3] for v in V], f, [v[3:] for v in V], mats_, thick, inside)
CREAM, OXIDE, SLATE = (216, 208, 188), (150, 58, 38), (52, 66, 70)
def painted(name, W, H, tint, lines_x, lines_y, oil=None, wear=.30, n=4096, rivet=.045):
    """A picture of riveted, painted sheet W x H metres. tint(X, Y) -> sRGB 0..1; lines: where sheets meet, metres; oil(X, Y) -> 0..1"""
    m = int(n * H / W); X = ((np.arange(n) + .5) / n * W).astype('f')[None]; Y = (1 - (np.arange(m) + .5) / m).astype('f')[:, None] * H; sq = lambda a: np.tile(a, (1 + m // a.shape[0], 1 + n // a.shape[1]))[:m, :n]
    f, g = sq(big(cloud(1024, 1.4, seed=len(name)), 2048)), sq(big(cloud(1024, 1.8, seed=len(name) + 1), 2048)); r, hold = rust(2048); hold = sq(hold); near = lambda P, L: np.min([np.abs(P - l) for l in L], 0) if L else np.full_like(P, 9.); dx, dy = near(X, lines_x), near(Y, lines_y); d = np.minimum(dx, dy)
    c = tint(X, Y) * (.86 + .22 * g)[..., None]; age = wear + .20 * ramp(d, .05, 0); keep = ramp(hold * .45 + f * .8 - age, -.03, .03)[..., None]; alu = (.55 + .12 * f)[..., None] * np.array([1, 1.0, .99], 'f'); c = alu * (1 - keep) + c * keep
    dirt = (ramp(d, .03, .0) * .35 + .25 * ramp(g, .55, 1.))[..., None]; c = c * (1 - dirt) + np.array([.24, .20, .15], 'f') * dirt
    if oil: o = (oil(X, Y) * (.55 + .6 * f))[..., None].clip(0, .92); c = c * (1 - o) + np.array([.085, .060, .040], 'f') * o
    h = -.25 * ramp(d, .004, .0015); ax, ay = np.abs((X / rivet) % 1 - .5) * rivet, np.abs((Y / rivet) % 1 - .5) * rivet
    for l, along, e in ((dy, ax, lines_y), (dx, ay, lines_x)):
        if e: rr = np.hypot(np.abs(l - .018), along); h = h + .10 * ramp(rr, .0055, .003); c = c * (1 - .18 * (ramp(rr, .009, .006) - ramp(rr, .006, .003)))[..., None]
    h = h + .16 * np.cos(X * 2 * pi / .32) * np.cos(Y * 2 * pi / .32) * g + .05 * keep[..., 0]   # centimetres; the sheet is a little hollow between its frames
    cm = W * 100 / n; nx, ny = -(np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * cm), -(np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * cm); nm = np.stack([nx, ny, np.ones_like(nx)], -1); nm /= np.linalg.norm(nm, axis=-1, keepdims=True); ro = .36 + .16 * f + .10 * (1 - keep[..., 0])
    if oil: ro = ro - .1 * o[..., 0]
    return surface(name, picture(save(c, name + '_c.jpg')), picture(save(nm * .5 + .5, name + '_n.jpg'), data=True), picture(save(np.repeat(ro[::2, ::2, None], 3, -1), name + '_r.jpg'), data=True))
def srgb(c): return np.array(c, 'f') / 255
def fuselage():
    def make():
        A = [round_(t) for t in np.linspace(0, 1, 257)]; Xs = np.linspace(-5.5, 2.5, 201); Z = np.array([[hullp(min(x, 2.42), a).z for x in Xs] for a in A[::-1]], 'f'); Zb = np.asarray(Image.fromarray(Z).resize((4096, 2048), Image.BICUBIC), 'f')
        def tint(X, Y):
            z, x = Zb, X - 5.5; sweep = 1.60 + .10 * np.sin((x + 1) * .5) + .30 * ramp(x, -2.4, -5.3); up, lo = sweep + .055, sweep - .10; c = np.where((z > lo)[..., None], srgb(CREAM), srgb(OXIDE)); band = ((z > up) & (z < up + .035))[..., None]; c = np.where(band, srgb(SLATE), c); c = np.where(((x > 1.32) & (z > 1.72) & (Y > .75) & (Y < 3.25))[..., None], srgb(SLATE), c)   # dark in front of the glass
            patch = ((x > -2.62) & (x < -2.05) & (Y > .92) & (Y < 1.42))[..., None]; return np.where(patch, srgb((128, 138, 122)), c)   # a sheet that was replaced and never painted
        def oil(X, Y): x = X - 5.5; f = big(cloud(1024, 1.1, (.25, 3.4), 9), 4096)[:2048]; return ramp(x, -1.6, 1.9) * ramp(x, 2.2, 1.7) * ramp(np.abs(Y - .55), .5, .08) * ramp(f, .35, .8) * 1.1 + ramp(x, .6, 2.) * ramp(np.abs(Y - 3.4), .4, .05) * ramp(f, .45, .85) * .7
        return painted('PlaneSkin', 8., 4., tint, [1.0, 1.9, 2.88, 3.45, 4.2, 5.3, 6.0, 6.82, 7.6], [.02, .55, 1.12, 1.62, 2.38, 2.88, 3.45, 3.98], oil, .15)
    return once_('skin', make)
def lining(): return once_('lining', lambda: surface('Lining', picture(save(np.clip(np.full((512, 512, 3), srgb((168, 160, 140))) * (.86 + .2 * cloud(512, 1.6, seed=4)[..., None]), 0, 1), 'lining.jpg')), picture(SRC / 'Leather026/Leather026_1K-JPG_NormalGL.jpg', data=True), k=.7))
def leather(): return cloth('Seat', (1.9, 1.5, 1.15), .2, 'brown_leather')
def foil(t): return .5 * (.2969 * math.sqrt(t) - .126 * t - .3516 * t * t + .2843 * t ** 3 - .1036 * t ** 4) / .1    # half thickness of a wing over its depth, for a tenth
def wing(stations, mat, uv, n=22, thick=.13, camber=.02): # stations: (leading edge Vector, chord, span direction up?) from root to tip; closed at both ends
    V, F, U = [], [], []; prof = [(.5 * (1 + cos(pi * i / n)), 1) for i in range(n + 1)] + [(.5 * (1 - cos(pi * i / n)), -1) for i in range(1, n)]; m = len(prof)
    for lead, ch, k, upright in stations:
        for t, s in prof:
            z = s * foil(max(t, 1e-6)) * thick * 2 * k + camber * 4 * t * (1 - t) * k; q = Vector((-t * ch, 0, z * ch)) if not upright else Vector((-t * ch, z * ch, 0)); V.append(M(Vector(lead) + q)); U.append((t, s))
    w = len(stations)
    for i in range(w - 1):
        for j in range(m): F.append((i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j))
    F += [tuple(range(m))[::-1], tuple((w - 1) * m + j for j in range(m))]; return V, F
def surf(V, F, mat, uv, smooth=True): o = mesh('surf', V, F, mat, [uv(Vector(V[i]) / 100, f) for f in F for i in f], smooth); parts.append(o); return o
def fix_normals():
    import bmesh
    for o in parts: bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
WZ, WX, WC = 2.60, .52, 1.62
def wing_side(s):
    """Wing, flap, aileron and strut of one side; s: 1 left, -1 right"""
    def tint(X, Y): return np.where(((X > 4.55) & (X < 5.05))[..., None], srgb(OXIDE), srgb(CREAM))
    def streak(X, Y): return ramp(np.abs(X - 1.2), .5, .1) * ramp(np.abs(Y % 1.75 - .9), .8, .2) * .25
    m = once_('wing', lambda: painted('WingSkin', 5.6, 3.5, tint, [.62, 1.3, 2.0, 2.75, 3.5, 4.2, 4.9], [.04, .42, .95, 1.5, 1.79, 2.17, 2.7, 3.25], streak, .12, 4096)); up = lambda y: WZ + .018 * abs(y)
    uv = lambda p, f, V=None: (min(1, abs(p.y) / 5.6), ((WX - p.x) / 1.75 * .5 + (0 if p.z > up(p.y) - .01 + .0 else .5)) % 1)
    st = [(Vector((WX, s * y, up(y))), c, k, False) for y, c, k in ((.0, WC, 1), (.6, WC, 1), (2.9, WC, 1), (4.6, WC * .93, .97), (5.05, WC * .86, .9), (5.28, WC * .74, .72), (5.40, WC * .52, .42), (5.44, WC * .34, .12))]; st = [(l - Vector((( WC - c) * .32, 0, 0)), c, k, u) for l, c, k, u in st]
    V, F = wing(st, m, uv); surf(V, F, m, uv)
    # gaps of flap and aileron, seen as dark lines, and their horns
    for y0, y1 in ((.66, 2.72), (2.80, 4.55)):
        for z_, t in ((1, .73), (-1, .73)):
            q = [Vector((WX - WC * t, s * (y0 + (y1 - y0) * i / 8), up(y0 + (y1 - y0) * i / 8) + z_ * foil(t) * .26 * WC + .04 * 4 * t * (1 - t) * WC * .5)) for i in range(9)]; pipe([M(p) for p in q], .55, plastic(), 5, (.1, 50))
        for y in (y0 + .3, y1 - .3): box(M((WX - WC * .70, s * y, up(y) - .135)), (16, 1.2, 7), metal(), (0, .2, 0))
    a, b = Vector((.18, s * .60, 1.10)), Vector((.02, s * 2.85, up(2.85) - .10)) ; d = (b - a).normalized()
    for off, w in ((0, 6.2),): # the strut: a drop shape
        n = 14; ring = [Vector((cos(t) * w * (1 if cos(t) > 0 else 1.7), sin(t) * 1.9, 0)) for t in [i * 2 * pi / n for i in range(n)]]; u = Vector((1, 0, 0)); v = d.cross(u).normalized(); V = [M(e) + u * r.x + v * r.y for e in (a, b) for r in ring]; surf(V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], once_('cream', lambda: painted('Fittings', 2., 1., lambda X, Y: np.broadcast_to(srgb(CREAM), Y.shape[:1] + X.shape[1:] + (3,)).copy(), [], [], None, .30, 1024)), lambda p, f: (p.y % 1, p.x % 1))
    lump(lambda q: M(b) + Vector((q.x * 13, q.y * 6, q.z * 5)), metal(), (12, 8)); lump(lambda q: M(a) + Vector((q.x * 11, q.y * 5, q.z * 6)), metal(), (12, 8))
    if s > 0: rod(M((WX - .1, 3.6, up(3.6) - .10)), M((WX - .1, 3.6, up(3.6) - .32)), 1., metal()); rod(M((WX - .1, 3.6, up(3.6) - .32)), M((WX + .28, 3.6, up(3.6) - .32)), .8, metal())   # air speed
    lump(lambda q: M((WX - .75, s * 5.43, up(5.43))) + q * 4, clear('LampRed' if s > 0 else 'LampGreen', .8), (12, 8)); fix_normals()
def tail():
    m = once_('tail', lambda: painted('TailSkin', 2., 2., lambda X, Y: np.where((Y > 1.52)[..., None], srgb(OXIDE), srgb(CREAM)), [.5, 1.05, 1.5], [.45, .95, 1.5], None, .14, 2048)); uvh, uvv = (lambda p, f: (abs(p.y) / 2, (p.x + 5.9) / 2)), (lambda p, f: ((p.x + 6.2) / 2, (p.z - 1.55) / 2))
    for s in (1, -1): V, F = wing([(Vector((-4.52, 0, 2.0)), 1.12, 1, False), (Vector((-4.60, s * .8, 2.0)), .98, 1, False), (Vector((-4.70, s * 1.48, 2.0)), .82, .95, False), (Vector((-4.80, s * 1.66, 2.0)), .62, .7, False), (Vector((-4.92, s * 1.73, 2.0)), .38, .2, False)], m, uvh, 16, .09, 0.); surf(V, F, m, uvh); q = [M((-5.28, s * y, 2.0 + e)) for e in (.036,) for y in (.1, .7, 1.4)]; pipe(q, .5, plastic(), 5, (.1, 50)); rod(M((-4.95, s * .85, 1.97)), M((-4.75, s * .1, 1.66)), 1.3, metal())
    V, F = wing([(Vector((-3.72, 0, 2.02)), 1.95, .55, True), (Vector((-4.25, 0, 2.26)), 1.46, .8, True), (Vector((-4.62, 0, 2.75)), 1.10, 1, True), (Vector((-4.86, 0, 3.22)), .84, .95, True), (Vector((-4.98, 0, 3.36)), .66, .7, True), (Vector((-5.12, 0, 3.43)), .42, .2, True)], m, uvv, 16, .10, 0.); surf(V, F, m, uvv)
    V, F = wing([(Vector((-5.30, 0, 1.80)), .36, 1, True), (Vector((-5.30, 0, 2.05)), .42, 1, True)], m, uvv, 12, .16, 0.); surf(V, F, m, uvv); pipe([M((-5.27, .046, 2.1)), M((-5.35, .040, 3.2))], .5, plastic(), 5, (.1, 50)); pipe([M((-5.27, -.046, 2.1)), M((-5.35, -.040, 3.2))], .5, plastic(), 5, (.1, 50))
    lump(lambda q: M((-5.2, 0, 3.45)) + Vector((q.x * 5, q.y * 4, q.z * 5)), clear('LampRed', .8), (12, 8)); fix_normals()
def wheel(c, R, w): # a tyre and its hub, axle along Y
    c = M(c); q = [c + Vector((cos(a), 0, sin(a))) * (R - w * .5) for a in [i * 2 * pi / 32 for i in range(33)]]; pipe(q, lambda t: w * .52, rubber(), 14, (.4, 40)); rod(c - Vector((0, w * .36, 0)), c + Vector((0, w * .36, 0)), R - w * .85, metal('Hub', (.36, .36, .35), .5), 24); [rod(c + Vector((0, s * w * .36, 0)), c + Vector((0, s * w * .5, 0)), 4.5, metal(), 14) for s in (1, -1)]
def gear():
    leg = once_('leg', lambda: flat('GearLeg', (.20, .19, .17), .5, .4))
    for s in (1, -1):
        q = path(M((.72, s * .42, 1.04)), M((.74, s * .78, .78)), M((.78, s * 1.08, .32)), n=5); V, F = [], []; n = len(q)
        for i, p in enumerate(q): t = i / (n - 1); w, h = 9 - 4 * t, 1.6; V += [p + Vector((x * w, 0, z * h)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        F = [(i * 4 + a, i * 4 + (a + 1) % 4, i * 4 + 4 + (a + 1) % 4, i * 4 + 4 + a) for i in range(n - 1) for a in range(4)]; solid(V, F, leg, smooth=True); rod(M((.78, s * 1.04, .30)), M((.78, s * 1.30, .30)), 2.4, metal()); wheel((.78, s * 1.21, .30), 30, 17)
    pipe(path(M((-5.05, 0, 1.92)), M((-5.35, 0, 1.70)), M((-5.52, 0, 1.52)), n=4), 1.8, leg, 8, (.2, 60)); [box(M((-5.54, s * .045, 1.44)), (3, 1, 18), metal()) for s in (1, -1)]; wheel((-5.55, 0, 1.38), 9, 6)
def gauge_picture(n=1024): # sixteen instruments in a square
    S = Image.new('RGB', (n, n), (14, 14, 16)); d = ImageDraw.Draw(S); k = n // 4; F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
    for i in range(16):
        cx, cy, R = (i % 4 + .5) * k, (i // 4 + .5) * k, k * .47; d.ellipse((cx - R, cy - R, cx + R, cy + R), (9, 9, 10)); r = random.Random(i); marks = r.choice((8, 10, 12))
        if i == 1: # the horizon
            q = R * .9; d.pieslice((cx - q, cy - q, cx + q, cy + q), 176, 356, (72, 120, 150)); d.pieslice((cx - q, cy - q, cx + q, cy + q), -4, 176, (112, 78, 44)); d.line((cx - q * .55, cy, cx - q * .15, cy), (240, 200, 60), 6); d.line((cx + q * .15, cy, cx + q * .55, cy), (240, 200, 60), 6); continue
        a0, a1 = (-225, 45) if i % 3 else (-90, 270)
        if r.random() < .6: d.arc((cx - R * .9, cy - R * .9, cx + R * .9, cy + R * .9), a0 + 60, a0 + 190, (60, 150, 70), 7); d.arc((cx - R * .9, cy - R * .9, cx + R * .9, cy + R * .9), a0 + 190, a0 + 235, (200, 170, 50), 7)
        for t in range(marks * 5 + 1):
            a = math.radians(a0 + (a1 - a0) * t / (marks * 5)); b = .72 if t % 5 == 0 else .82; d.line((cx + cos(a) * R * b, cy + sin(a) * R * b, cx + cos(a) * R * .9, cy + sin(a) * R * .9), (225, 222, 205), 4 if t % 5 == 0 else 2)
            if t % 10 == 0 and t < marks * 5: d.text((cx + cos(a) * R * .54, cy + sin(a) * R * .54), str(t // 5), (225, 222, 205), F(int(k * .085)), anchor='mm')
        a = math.radians(a0 + (a1 - a0) * r.uniform(.2, .75)); d.polygon([(cx + cos(a) * R * .8, cy + sin(a) * R * .8), (cx + cos(a + 1.57) * 7, cy + sin(a + 1.57) * 7), (cx - cos(a) * R * .18, cy - sin(a) * R * .18), (cx + cos(a - 1.57) * 7, cy + sin(a - 1.57) * 7)], (245, 242, 230)); d.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), (30, 30, 32))
    p = MADE / 'gauges.png'; S.save(p); return p
def cabin():
    lin, lea, blk, alu = lining(), leather(), plastic(), metal(); floor_ = cloth('Mat', (.55, .55, .56), .6); face = once_('gauges', lambda: surface('Gauges', picture(gauge_picture()), k=.25)); dash = once_('dash', lambda: flat('Dash', (.085, .09, .09), .62)); tan = plastic('Knob', (.55, .50, .40), .5)
    # floor, walls behind and before, frames of the roof
    V = [M((x, s * (inside_h(x) - .02), 1.085)) for x in (-1.72, -1.2, -.4, .4, 1.1, 1.32) for s in (1, -1)]; solid(V, [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1)[::-1] for i in range(5)], floor_, 45)
    for x, m, zt in ((-1.74, lin, 9), (1.33, dash, 9)): q = [hullp(x, a) for a in [i * 2 * pi / 48 for i in range(48)]]; c = Vector((x, 0, 1.75)); V = [M(c + (p - c) * .97) for p in q]; o = solid(V, [tuple(range(48)) if x < 0 else tuple(range(48))[::-1]], m, 80); o2 = solid(V, [tuple(range(48))[::-1] if x < 0 else tuple(range(48))], m, 80)
    for x in (-1.30, -.26, .40): pipe([M(hullp(x, a) * 1. - Vector((0, hullp(x, a).y * .045, (hullp(x, a).z - 1.77) * .035))) for a in [-.75 + i * (pi + 1.5) / 40 for i in range(41)]], 1.5, once_('frame', lambda: flat('CabinFrame', (.30, .33, .30), .5)), 8, (.2, 60))
    # the board with its instruments: under the glass, in front of the two front seats
    x = .98; box(M((x, 0, 1.87)), (3, 100, 36), dash); rbox(M((x + .01, 0, 2.075)), (26, 104, 4), 1.8, once_('shade', lambda: flat('Shade', (.02, .02, .02), .95)))
    def dial(y, z, r, i): c = M((x - .017, y, z)); n = 28; pts = [c + Vector((-.6, cos(a) * r, sin(a) * r)) for a in [k * 2 * pi / n for k in range(n)]]; u, v = (i % 4 + .5) / 4, 1 - (i // 4 + .5) / 4; parts.append(mesh('dial', pts, [tuple(range(n))[::-1]], face, [(u - .1175 * cos(k * 2 * pi / n), v + .1175 * sin(k * 2 * pi / n)) for k in range(n)][::-1], False)); pipe([c + Vector((-.6, cos(a) * r, sin(a) * r)) for a in [k * 2 * pi / 28 for k in range(29)]], .42, blk, 6, (.1, 20)); [rod(c + Vector((-.2, a * r * .92, b * r * .92)), c + Vector((-.55, a * r * .92, b * r * .92)), .35, alu, 6) for a in (-1, 1) for b in (-1, 1)]
    for i in range(6): dial(.33 - (i % 3) * .088, 1.985 - (i // 3) * .092, 3.9, (4, 1, 6, 7, 8, 9)[i])
    for i in range(4): dial(-.24 - (i % 2) * .088, 1.985 - (i // 2) * .092, 3.4, 10 + i)
    [dial(-.44, 1.99 - i * .062, 2.5, 14 + i % 2) for i in range(3)]
    for k, z in enumerate((1.99, 1.925, 1.86)): box(M((x - .02, -.055, z)), (3, 17, 5.6), blk); box(M((x - .037, -.055, z + .006)), (.4, 9.5, 2.2), once_('lcd', lambda: flat('Digits', (.30, .10, .015), .4, 0, .12))); [rod(M((x - .035, -.055 + s * .068, z)), M((x - .058, -.055 + s * .068, z)), 1., tan, 12) for s in (1, -1)]
    for i in range(9): y = .40 - i * .045; rod(M((x - .012, y, 1.735)), M((x - .03, y, 1.735)), .5, alu, 8); rod(M((x - .03, y, 1.735)), M((x - .045, y, 1.75 if i % 3 else 1.72)), .3, alu, 6)
    for y, c in ((.0, blk), (-.045, plastic('Red', (.45, .03, .02), .4)), (-.09, plastic('Blue', (.03, .08, .30), .4))): rod(M((x - .01, y, 1.79)), M((x - .09, y, 1.79)), .5, alu, 8); lump(lambda q, y=y: M((x - .10, y, 1.79)) + q * 1.9, c, (12, 8))
    for s in (1, -1): # yokes and pedals
        c = M((.70, s * .255, 1.81)); rod(c + Vector((0, 0, 0)), M((x, s * .255, 1.81)), 1.4, alu, 12); q = [(0, -15, 9), (0, -16.5, 2), (0, -13, -4), (0, -5, -4.5), (0, 0, -2), (0, 5, -4.5), (0, 13, -4), (0, 16.5, 2), (0, 15, 9)]; pipe(path(*[c + Vector(p) for p in q], n=4), 1.25, blk, 10, (.2, 30)); rbox(c, (3.5, 9, 6), 1.2, blk); [box(M((1.22, s * .255 + e * .09, 1.22)), (2, 9, 13), alu, (0, -.4, 0)) for e in (1, -1)]
    lump(lambda q: M((.86, 0, 2.17)) + Vector((q.x * 3.2, q.y * 3.6, q.z * 3.8)), blk, (14, 10)); rod(M((.86, 0, 2.09)), M((.86, 0, 2.15)), 1, blk)
    for x0, y in ((.22, .285), (.22, -.285), (-.72, .285), (-.72, -.285)): # seats: tubes, cushions, belts
        rbox(M((x0, y, 1.46)), (47, 45, 11), 4.5, lea, (0, -.10, 0), 2.); rbox(M((x0 - .27, y, 1.78)), (11, 44, 58), 4.5, lea, (0, -.20, 0)); rbox(M((x0 - .21, y, 1.80)), (4, 27, 44), 1.9, lea, (0, -.20, 0)); rbox(M((x0 - .355, y, 2.13)), (7, 25, 15), 3., lea, (0, -.20, 0))
        for e in (1, -1): pipe(path(M((x0 + .20, y + e * .19, 1.09)), M((x0 + .19, y + e * .19, 1.38)), M((x0 - .20, y + e * .19, 1.40)), M((x0 - .33, y + e * .19, 1.09)), n=3), 1.1, alu, 8, (.1, 40)); rod(M((x0 - .32, y + e * .08, 2.0)), M((x0 - .36, y + e * .08, 2.10)), .6, alu, 6)
        web = cloth('Belt', (.55, .5, .42), .3); e = 1 if y > 0 else -1; b = path(M((x0 - .30, y + e * .16, 2.05)), M((x0 - .19, y + e * .10, 1.95)), M((x0 - .13, y, 1.70)), M((x0 - .08, y - e * .16, 1.535)), n=4); ribbon(b, 4.6, web); ribbon(path(M((x0 - .10, y + .23, 1.50)), M((x0 - .02, y + .1, 1.545)), M((x0, y - .1, 1.545)), M((x0 - .08, y - .23, 1.50)), n=4), 4.6, web); box(M((x0 - .01, y - e * .06, 1.555)), (5, 7, 1.4), alu)
    # what the door closes against, a handle to hold on to, a fire bottle, a net
    frame = [Vector((-.69 + u, 0, 1.77 + v)) for u, v in ((-.53, -.62), (-.53, .60), (-.42, .72), (.42, .72), (.53, .60), (.53, -.62), (.42, -.72), (-.42, -.72), (-.53, -.62))]; pipe(path(*[M((p.x, -inside_y(p.x, p.z) + .035, p.z)) for p in frame], n=4), 1.7, blk, 8, (.2, 40))
    pipe(path(M((-.10, -.53, 2.02)), M((-.10, -.47, 2.06)), M((-.10, -.47, 2.28)), M((-.10, -.52, 2.32)), n=4), 1.2, alu, 8, (.1, 30)); rod(M((-1.55, .30, 1.10)), M((-1.55, .30, 1.45)), 6, plastic('Red', (.45, .03, .02), .4), 18)
def ribbon(q, w, mat, thick=.25):
    V, F, n = [], [], len(q)
    for i, p in enumerate(q):
        d = (q[min(i + 1, n - 1)] - q[max(i - 1, 0)]).normalized(); s = d.cross(Vector((1, 0, .35))).normalized() if abs(d.x) < .8 else Vector((1, 0, 0)).cross(d).normalized(); s = Vector((0, 1, 0)) if s.length < .1 else s; u = s.cross(d); s = d.cross(Vector((-.6, 0, 1))).normalized(); u = s.cross(d); V += [p - s * w / 2 - u * thick, p + s * w / 2 - u * thick, p + s * w / 2 + u * thick, p - s * w / 2 + u * thick]
    solid(V, [(i * 4 + a, i * 4 + (a + 1) % 4, i * 4 + 4 + (a + 1) % 4, i * 4 + 4 + a) for i in range(n - 1) for a in range(4)] + [(3, 2, 1, 0), tuple(len(V) - 4 + a for a in range(4))], mat, 20)
def inside_h(x): return inside_y(x, 1.085)
def inside_y(x, z): # half the width of the body at a height
    t, l, w, n = curve(x, TOP), curve(x, LOW), curve(x, WIDE), curve(x, ROUND); u = min(.999, abs(z - (t + l) / 2) / ((t - l) / 2)); return w * (1 - u ** n) ** (1 / n)
def nose():
    alu, blk, dark_ = metal(), plastic(), metal('Exhaust', (.16, .11, .08), .6)
    q = [hullp(2.42, a) for a in [i * 2 * pi / 48 for i in range(48)]]; c = Vector((2.42, 0, 1.58)); skin_ = fuselage(); V = [M(p) for p in q] + [M(c + (p - c) * .93 + Vector((.045, 0, 0))) for p in q] + [M(c + (p - c) * .30 + Vector((.05, 0, 0))) for p in q]; surf(V, [(i, (i + 1) % 48, 48 + (i + 1) % 48, 48 + i) for i in range(48)] + [(48 + i, 48 + (i + 1) % 48, 96 + (i + 1) % 48, 96 + i) for i in range(48)], skin_, lambda p, f: (.985, .28 + .06 * (p.y + .5)))
    for s in (1, -1): # the mouths that cool the engine
        n = 28; ring = lambda k, x: [M((x, s * .185 + cos(a) * .105 * k, 1.60 + sin(a) * .085 * k)) for a in [i * 2 * pi / n for i in range(n)]]; pipe(ring(1., 2.475) + ring(1., 2.475)[:1], 1.6, skin_, 8, (.02, 4000)); parts.append(mesh('mouth', ring(1., 2.474), [tuple(range(n))], black(), [(0, 0)] * n)); [box(M((2.478, s * .185, 1.60 + z)), (.6, 19 - abs(z) * 90, .5), dark_) for z in (-.05, -.025, 0, .025, .05)]
        pipe(path(M((1.72, s * .22, 1.16)), M((1.66, s * .26, 1.02)), M((1.44, s * .27, .93)), n=5), 3.6, dark_, 14, (.2, 60), black())
    rbox(M((2.18, 0, 1.17)), (34, 26, 13), 5, skin_); box(M((2.352, 0, 1.17)), (.6, 17, 7), black())
@piece('Plane')
def f():
    out = fuselage(); skinned(lambda p: min(panes(p), in_door(p)), (out, lining()), 1.6, inside=9.); nose(); cabin(); gear()
    for y in (0,): pipe([M(hullp(x, pi / 2) + Vector((0, y, .004))) for x in (.42, .6, .8, 1.0, 1.07)], 1.5, once_('frame', lambda: 0), 8, (.1, 40))   # the bar down the middle of the glass
    box(M((-.55, -.80, .84)), (34, 16, 2.2), metal()); [rod(M((-.55 + e, -.42, 1.02)), M((-.55 + e, -.80, .85)), 1.1, metal()) for e in (-.13, .13)]; pipe([M((-2.4, 0, curve(-2.4, TOP))), M((-2.55, 0, 2.9))], .5, blk_ := plastic(), 6, (.1, 40)); rod(M((-1.3, .2, 2.53)), M((-4.7, .0, 3.33)), .25, blk_, 5)
    part('Plane_Body')
    skinned(lambda p: max(-in_front(p), -in_back(p), -in_rear(p) if p.y > 0 else -1) - .001, (clear(), clear()), .4); part('Plane_Windows')
    skinned(lambda p: min(-in_door(p) - .006, in_rear(p)), (out, lining()), 2.6, inside=9.); n = len(parts); y = -inside_y(-.2, 1.7); box(M((-.30, y - .02, 1.72)), (12, 2, 3), metal()); box(M((-.33, y + .055, 1.72)), (12, 2, 3), metal()); skinned(lambda p: -in_rear(p) - .001 if p.y < 0 else -1, (clear(), clear()), .4); part('Plane_Door', (-.18, -.60, 1.77))
    glass_ = lambda p: -in_screen(p) - .001; skinned(glass_, (clear(), clear()), .5); part('Plane_ScreenWhole')
    crack = shatter(); uv = lambda o: [setattr(o.data.uv_layers[0].data[i], 'uv', ((o.data.vertices[o.data.loops[i].vertex_index].co.y + .52) / 1.04, (o.data.vertices[o.data.loops[i].vertex_index].co.x - .38) / .74)) for i in range(len(o.data.loops))]
    m = clear('ClearCracked', image=crack); uv(skinned(glass_, (m, m), .5)); part('Plane_ScreenCracked').hide_render = True
    def hole(p): a = math.atan2(p.x - .72, p.y - .2); return min(glass_(p), math.hypot(p.x - .72, p.y - .2) - .17 - .06 * noise.noise(Vector((cos(a) * 2.5, sin(a) * 2.5, 3))) - .035 * noise.noise(Vector((cos(a) * 8, sin(a) * 8, 1))))
    uv(skinned(hole, (m, m), .5)); part('Plane_ScreenHoled').hide_render = True
    for s, n in ((1, 'Plane_WingLeft'), (-1, 'Plane_WingRight')): wing_side(s); part(n, (WX - .5, s * .6, WZ))
    tail(); part('Plane_Tail', (-4.4, 0, 2.0))
    hub = Vector((2.58, 0, 1.60)); prop(hub); part('Plane_Propeller', hub)
def prop(hub):
    pt = once_('blade', lambda: painted('Blade', 2., 1., lambda X, Y: np.where((np.abs(X - .06) < .10)[..., None], srgb((196, 150, 48)), srgb((40, 42, 44))), [], [], None, .24, 1024)); h = M(hub)
    n, m = 24, 14; prof = [(0, 0)] + [(20 * (t / m), 15.5 * math.sqrt(1 - (1 - t / m) ** 2)) for t in range(1, m + 1)]; V = [h + Vector((18 - x, r * cos(a), r * sin(a))) for x, r in prof for a in [i * 2 * pi / n for i in range(n)]]; surf(V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m) for j in range(n)] + [tuple(m * n + j for j in range(n))], once_('spinner', lambda: painted('Spinner', 1., 1., lambda X, Y: np.broadcast_to(srgb(OXIDE), Y.shape[:1] + X.shape[1:] + (3,)).copy(), [], [], None, .34, 1024)), lambda p, f: (p.y + .5, p.z + .5))
    for s in (1, -1):
        st = [(10, 7, 4.2, 1.1), (18, 11, 3.0, 1.0), (32, 15.5, 2.0, .82), (52, 17, 1.5, .62), (74, 15.5, 1.1, .47), (90, 12, .8, .40), (97, 7.5, .5, .37), (99.5, 2.5, .2, .36)]; V = []; k = 16
        for r, c, th, tw in st: V += [h + Vector((0, 0, s * r)) + (lambda u, v: Vector((u * sin(tw) + v * cos(tw), s * (u * cos(tw) - v * sin(tw)), 0)))(cos(a) * c / 2, sin(a) * th / 2 * (1 + .3 * cos(a))) for a in [i * 2 * pi / k for i in range(k)]]
        surf(V, [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(st) - 1) for j in range(k)] + [tuple((len(st) - 1) * k + j for j in range(k))], pt, lambda p, f: ((1 - abs(p.z - hub.z)) / 2 + .0, (p.y - hub.y) + .5))
    fix_normals()
def shatter(n=2048): # a blow at one point: rays, rings between them, white where the glass is crushed
    r = random.Random(8); S = Image.new('L', (n, n), 0); d = ImageDraw.Draw(S)
    for cx, cy, reach, rays in ((.69, .46, 1.0, 34), (.26, .62, .42, 20)):
        c = (cx * n, cy * n); A = sorted(r.uniform(0, 2 * pi) for _ in range(rays)); line = []
        for a in A:
            q, b, R = [c], a, 0; stop = reach * n * r.uniform(.35, 1.1)
            while R < stop: R += n * r.uniform(.02, .06); b += r.uniform(-.05, .05); q.append((c[0] + cos(b) * R, c[1] + sin(b) * R))
            line.append(q); [d.line((*q[i], *q[i + 1]), int(255 * max(.25, 1 - i / len(q))), max(1, 5 - i // 3)) for i in range(len(q) - 1)]
        for ring in range(1, 13):
            for i in range(rays):
                a, b = line[i], line[(i + 1) % rays]
                if ring < min(len(a), len(b)) and r.random() < 1.05 - ring * .075: d.line((*a[ring], *b[min(len(b) - 1, max(1, ring + r.choice((-1, 0, 0, 1))))]), int(240 * (1 - ring / 16)), 3 if ring < 5 else 2)
    a = np.asarray(S, 'f') / 255; soft = np.asarray(S.filter(ImageFilter.GaussianBlur(9)), 'f') / 255; yy, xx = np.mgrid[0:n, 0:n] / n; crush = ramp(np.hypot(xx - .69, yy - .46), .14, .02) * (.5 + .5 * big(cloud(1024, 1.0, seed=3), n)); al = np.clip(.10 + a * .85 + soft * .55 + crush * .8, 0, .96); rgb = np.repeat((.72 + .25 * np.clip(a + crush, 0, 1))[..., None], 3, -1)
    p = MADE / 'shatter.png'; Image.fromarray((np.dstack([rgb, al])[::-1] * 255).astype('u1'), 'RGBA').save(p); return p

# ---- the parachutes: round, 24 gores, 7.3 m of cloth
def silk(name, color): # four gores side by side, vent at the top: tapes on the seams, hems across, stains of nineteen years
    def make():
        n = 2048; Y, X = np.mgrid[0:n, 0:n].astype('f') / n; u = np.abs((X * 4) % 1 - .5) * 2; f, g = big(cloud(1024, 1.7, seed=11), n), big(cloud(1024, 1.3, (1, .4), 12), n); c = srgb(color) * (.80 + .28 * f)[..., None]; tape = ramp(u, .955, .965); row = np.min([np.abs(Y - v) for v in (.012, .26, .50, .74, .985)], 0); tape = np.maximum(tape, ramp(row, .008, .006)); c = c * (1 - .28 * tape)[..., None]
        st = (np.sin(Y * 1400) > 0) * ramp(np.abs(u - .952), .004, .002) + (np.sin(X * 1400) > 0) * ramp(np.abs(row - .010), .0012, .0006); c = c * (1 - .35 * np.clip(st, 0, 1))[..., None]; stain = ramp(g, .72, .95)[..., None]; c = c * (1 - .35 * stain) + srgb((112, 92, 58)) * .35 * stain; m_ = ramp(f, .90, .99)[..., None]; c = c * (1 - .4 * m_)
        h = .9 * tape + .5 * g + .10 * np.sin(X * 2 * pi * 160) * np.sin(Y * 2 * pi * 160); nx, ny = -(np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 1.6, -(np.roll(h, 1, 0) - np.roll(h, -1, 0)) * 1.6; nm = np.stack([nx, ny, np.ones_like(nx)], -1); nm /= np.linalg.norm(nm, axis=-1, keepdims=True)
        m = surface('Canopy' + name, picture(save(c, f'silk{name}_c.jpg')), picture(save(nm * .5 + .5, f'silk{name}_n.jpg'), data=True), k=.62); m.use_backface_culling = False; return m
    return once_('silk' + name, make)
BLUE_, ORANGE_, OLIVE_ = (48, 92, 150), (214, 98, 30), (104, 104, 66)
GORES, SEG, RINGS, DROP = 24, 12, 40, 5.6     # DROP: from the shoulders to the edge of the cloth, metres
def cloth_line(): return once_('line', lambda: flat('Line', (.50, .47, .38), .85))
def canopy(name, color, torn=False):
    G, F, K = [], [], []
    for j in range(GORES * SEG + 1):
        g = j / SEG; u = g % 1; a = g * 2 * pi / GORES; bulge = sin(pi * u) ** .8
        for i in range(RINGS + 1):
            t = i / RINGS; th = .07 + t * 1.68; R = 2.42 * sin(th) * (1 + .085 * bulge * t) + (.10 * bulge * t if t > .3 else 0); z = DROP + .25 + 1.85 * cos(th) + .10 * bulge * t - (.16 * (1 - bulge) - .02) * max(0, t - .85) / .15; R *= 1 + .02 * n2(cos(a) * 2, sin(a) * 2, t * 3); z += .05 * n2(cos(a) * 1.5, sin(a) * 1.5, t * 2 + 7); f = 1.
            if torn:
                for q, wide, low in ((5, .86, .10), (12, .60, .34)): # two gores open from the edge towards the vent
                    if int(min(g, GORES - 1e-6)) == q and t > low: k = (t - low) / (1 - low); e = wide * min(1, k * 2.2) * (.75 + .45 * n2(t * 9, q)) + .10 * n2(t * 40, q); f = min(f, (abs(u - .5 - .12 * n2(t * 5, q + 9)) - e / 2) * .4); side = 1 if u > .5 else -1; fl = k * max(0, 1 - max(0, abs(u - .5) - e / 2) / .25); z += .28 * fl * (.6 + n2(t * 6, q, u * 4)); R += .22 * fl * n2(t * 5 + 3, q, side)
            y_ = (R * cos(a), R * sin(a), z); fold = .10 + .16 * t + .05 * cos(pi * 2 * g); close = (fold * cos(a), fold * sin(a), DROP + 3.7 - 3.4 * t + .05 * cos(2 * pi * g)); G.append(tuple(c * 100 for c in y_) + (g / 4, 1 - t) + tuple(c * 100 for c in close)); F.append(f)
    V, f = cut(G, F, [(j * (RINGS + 1) + i, j * (RINGS + 1) + i + 1, (j + 1) * (RINGS + 1) + i + 1, (j + 1) * (RINGS + 1) + i) for j in range(GORES * SEG) for i in range(RINGS)]); used = sorted({i for q in f for i in q}); ix = {i: k for k, i in enumerate(used)}
    o = mesh('cloth', [V[i][:3] for i in used], [tuple(ix[i] for i in q) for q in f], silk(name, color), [V[i][3:5] for q in f for i in q]); parts.append(o); o = part('Canopy_Cloth', sharp=180); o.shape_key_add(name='Basis'); k = o.shape_key_add(name='Closed'); k.value = 0
    for a, i in enumerate(used): k.data[a].co = Vector(V[i][5:8]) / 100
    ends = [] # lines from every seam to four risers
    for g in range(GORES):
        i = g * SEG * (RINGS + 1) + RINGS; e = Vector(G[i][:3]); a = g * 2 * pi / GORES; r_ = M((.10 if cos(a) > 0 else -.10, .20 if sin(a) >= 0 else -.20, .62)); ends.append((g, e, r_))
        if torn and g == 13: pipe(path(r_, r_ + M((-.5, .25, .9)), r_ + M((-1.5, .9, 1.5)), r_ + M((-2.1, .6, 2.6)), r_ + M((-3.0, 1.0, 2.7)), n=6), .28, cloth_line(), 4, (.1, 50)); continue
        mid = r_.lerp(e, .5) + Vector((rnd(-2, 2), rnd(-2, 2), -3)); pipe([r_, r_.lerp(mid, .5) - Vector((0, 0, 1)), mid, mid.lerp(e, .5) + Vector((0, 0, -1)), e], .22, cloth_line(), 4, (.1, 50))
    web = cloth('Webbing', (.36, .36, .24), .2); [ribbon([M((x, y * 1.0, .62)), M((x * .9, y * .95, .3)), M((x * .55, y * .85, .02))], 4.4, web) for x in (.10, -.10) for y in (.20, -.20)]; [rbox(M((x, y, .63)), (3, 5, 3), .8, metal()) for x in (.10, -.10) for y in (.20, -.20)]
    part('Canopy_Lines')
pieces['CanopyBlue'] = lambda: canopy('Blue', BLUE_); pieces['CanopyOrange'] = lambda: canopy('Orange', ORANGE_); pieces['CanopyTorn'] = lambda: canopy('Olive', OLIVE_, True)
def fallen(name, color, things, start, tear=False, frames=90, lift=1.0, squeeze=.88, cut_below=None):
    """The cloth let fall once over things [(centre, radii)], metres, and kept as it lay"""
    n, m, R = 144, 34, 3.45; V, F, uv = [], [], []
    for i in range(m + 1):
        r_ = .16 + (R - .16) * i / m
        for j in range(n): a = j * 2 * pi / n; k = squeeze * (1 + .10 * n2(cos(a) * 1.7, sin(a) * 1.7, 5)); V.append(M((r_ * cos(a) * k, r_ * sin(a) * k, start + lift * (.55 * n2(r_ * cos(a) * .9, r_ * sin(a) * .9, 2) + .10 * cos(a * 12) * i / m + 0.10 * n2(r_ * cos(a) * 2.6, r_ * sin(a) * 2.6, 8)))))
    for i in range(m):
        for j in range(n):
            if tear and ((30 <= j < 35 and i > 5) or (72 <= j < 75 and i > 13)): continue
            k = (j + 1) % n; F.append((i * n + j, (i + 1) * n + j, (i + 1) * n + k, i * n + k)); uv += [(j / 24, 1 - i / m), (j / 24, 1 - (i + 1) / m), ((j + 1) / 24, 1 - (i + 1) / m), ((j + 1) / 24, 1 - i / m)]
    o = mesh('cloth', V, F, silk(name, color), uv); solids = []
    for c, q in things:
        if q is None: bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=60, size=14); g = bpy.context.object; [setattr(v.co, 'z', c * n2(v.co.x * .6, v.co.y * .6, 4)) for v in g.data.vertices]
        else: bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=c); g = bpy.context.object; g.scale = q; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        g.modifiers.new('c', 'COLLISION'); g.collision.thickness_outer = .02; g.collision.cloth_friction = 25; solids.append(g)
    c = o.modifiers.new('c', 'CLOTH'); q = c.settings; q.quality = 6; q.mass = .12; q.tension_stiffness = q.compression_stiffness = 12; q.shear_stiffness = 4; q.bending_stiffness = .02; q.air_damping = 1.5; c.collision_settings.distance_min = .015; c.collision_settings.use_self_collision = True; c.collision_settings.self_distance_min = .012; c.collision_settings.collision_quality = 3; c.point_cache.frame_end = frames
    for t in range(1, frames + 1): sc.frame_set(t)
    d = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(d)); o.modifiers.clear(); o.data = me; bpy.context.view_layer.objects.active = o; w = o.modifiers.new('s', 'SMOOTH'); w.factor = .5; w.iterations = 4; bpy.ops.object.modifier_apply(modifier='s'); [bpy.data.objects.remove(g) for g in solids]; sc.frame_set(1); parts.append(o); return o
def trailing(o, n, to, sag): # lines from its edge to where the harness lies
    e = [v.co * 100 for v in o.data.vertices[-144:]]
    for g in range(n): a = e[g * (144 // n)]; b = M(to) + Vector((rnd(-9, 9), rnd(-9, 9), 0)); q = [a.lerp(b, t) + Vector((rnd(-22, 22), rnd(-22, 22), 0)) * sin(pi * t) for t in (0, .25, .5, .75, 1)]; q = [q[0]] + [Vector((p.x, p.y, sag(p.x / 100, p.y / 100) * 100 + 1.2)) if sag else p - Vector((0, 0, 30 * sin(pi * t))) for p, t in zip(q[1:-1], (.25, .5, .75))] + [q[-1]]; pipe(path(*q, n=3), .35, cloth_line(), 4, (.1, 50))
@piece('CanopySnow')
def f(): o = fallen('Blue', BLUE_, [(.22, None), ((1.0, .5, 0), (.8, .6, .35)), ((-1.1, -.7, 0), (.6, .9, .28))], 1.1); trailing(o, 12, (4.6, .8, .25), lambda x, y: .22 * n2(x * .6, y * .6, 4)); part('CanopySnow', sharp=180)
@piece('CanopyHeath')
def f(): o = fallen('Orange', ORANGE_, [(.10, None), ((.9, .3, .2), (.55, .5, .75)), ((-.9, .9, .2), (.45, .5, .55)), ((-.3, -1.2, .2), (.6, .45, .65)), ((1.6, -1.1, .1), (.4, .4, .5))], 1.7); trailing(o, 12, (-4.5, -.6, .12), lambda x, y: .10 * n2(x * .6, y * .6, 4)); part('CanopyHeath', sharp=180)
@piece('CanopyHung')
def f(): # over the ends of four branches, 6 m up; its lines hang down
    o = fallen('Olive', OLIVE_, [((.5, .2, 6.1), (1.0, .16, .14)), ((-.8, .8, 6.6), (.8, .14, .14)), ((-.4, -1.0, 5.9), (.9, .15, .13)), ((1.5, -.9, 6.3), (.6, .13, .13)), ((0, 0, 7.0), (.14, .14, .7))], 7.9, True, 75); e = [v.co * 100 for v in o.data.vertices[-144:]]
    for g in range(14): a = e[g * 10]; b = Vector((a.x * .45 + 40, a.y * .45, rnd(120, 220) if g > 4 else rnd(260, 420))); pipe(path(a, a.lerp(b, .5) + Vector((rnd(-14, 14), rnd(-14, 14), -10)), b, n=5), .3, cloth_line(), 4, (.1, 50))
    web = cloth('Webbing', (.36, .36, .24), .2); [ribbon(path(M((.40 + s * .12, .0, 2.0)), M((.42 + s * .2, .05, 1.6)), M((.40 + s * .1, .02, 1.22)), n=5), 4.4, web) for s in (1, -1)]; part('CanopyHung', sharp=180)

# ---- the pack on the cabin floor, with the card that says how old it is
def card(n=1024):
    S = Image.new('RGB', (n, int(n * .68)), (214, 200, 164)); d = ImageDraw.Draw(S); r = random.Random(3); F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s); H = S.size[1]; ink = (44, 40, 38); d.text((40, 26), 'PARAŞÜT YOXLAMA VƏRƏQİ', ink, F(40)); d.line((40, 84, n - 40, 84), ink, 4)
    for i in range(10):
        y = 102 + i * 56; d.line((40, y + 48, n - 40, y + 48), (120, 108, 86), 2)
        if i == 9: continue
        c = tuple(int(a + (b - a) * (i / 8)) for a, b in zip((40, 48, 92), (128, 84, 46))); x = 60; d.text((x, y + 8), f'{i + 1}.', c, F(28)); q, x = [], 330 + r.randint(-20, 30); amp = r.randint(12, 20); L = r.randint(230, 380)
        for t in range(120): q.append((x + L * t / 120 + 9 * sin(t * .9 + i), y + 26 + amp * sin(t * r.uniform(.38, .42) + i * 2) * (1 - t / 170) + 5 * sin(t * 1.7)))
        d.line(q, c, 4, joint='curve'); q = [(130 + k * 9, y + 26 + 9 * sin(k * 1.9 + i * 3)) for k in range(17)]; d.line(q, c, 3)
        d.ellipse((850, y + 4, 894, y + 42), outline=(130, 50, 40), width=3)
    for x in (500, 505): d.line((x, 0, x, H), (180, 164, 128), 3)
    a = np.asarray(S, 'f') / 255 * (.80 + .24 * big(cloud(512, 1.7, seed=6), (n, H)))[..., None]; return save(a, 'card.jpg')
@piece('Pack')
def f():
    can = cloth('PackCanvas', (.40, .39, .24), .1); web = cloth('Webbing', (.46, .44, .30), .2); alu = metal(); thread = once_('thread', lambda: flat('Thread', (.55, .50, .36), .9))
    o = rbox((0, 0, 11), (44, 34, 20), 7, can, puff=2.5, tile=26, seg=6); o.data.transform(Matrix.Identity(4)); [setattr(v, 'co', v.co + Vector((0, 0, .004 * noise.noise(v.co * 18)))) for v in o.data.vertices]
    for s in (1, -1): # flaps folded over the top, held by a cord through eyelets
        V, F, n = [], [], 14
        for i in range(n + 1):
            for j in range(7): x = -19 + 38 * i / n; t = j / 6; V.append(Vector((x * (1 - .16 * t), s * (17.4 - 15.6 * t), 19.2 + 5.2 * math.sqrt(1 - (1 - t) ** 2) + .5 * n2(x * .15, t * 3, s) + (0 if j else -5))))
        solid(V, [(i * 7 + j, (i + 1) * 7 + j, (i + 1) * 7 + j + 1, i * 7 + j + 1)[::s] for i in range(n) for j in range(6)], can, 26, True); [pipe([Vector((x, s * 4.2, 24.6)) + Vector((cos(a), sin(a), 0)) * .9 for a in [k * pi / 6 for k in range(13)]], .22, alu, 6, (.1, 10)) for x in (-12, -4, 4, 12)]
    pipe(path(*[Vector((x, y, 25.0)) for k, x in enumerate((-12, -4, 4, 12)) for y in ((4.2, -4.2) if k % 2 else (-4.2, 4.2))], n=5), .32, thread, 6, (.1, 10))
    for x in (-15, 15): ribbon(path((x, 15, .4), (x, 17.6, 3), (x, 17.8, 12), (x, 15.4, 20.8), (x * .95, 0, 25.6), (x, -15.4, 20.8), (x, -17.8, 12), (x, -17.6, 3), (x, -15, .4), n=5), 4.4, web, .22)
    for s in (1, -1): ribbon(path((s * 14, 17, 14), (s * 22, 26, 9), (s * 27, 34, 2), (s * 17, 42, .8), (s * 4, 39, .8), n=6), 4.4, web, .22); rbox((s * 25.5, 31.5, 4.4), (5.6, 6.5, 1.), .4, alu, (.9, 0, s * .8))
    part('Pack_Body')
    pipe(path((23, -4, 13), (26.5, -4, 14), (27.5, -4, 18), (25, -4, 21), (22.4, -4, 19), (22.6, -4, 15), (24, -4, 13.2), n=5), .55, plastic('Red', (.42, .04, .025), .45), 9, (.2, 20)); pipe(path((22, -4, 13), (18, -4.4, 17.6), (12, -3, 24.8), n=5), .25, alu, 6, (.1, 10)); part('Pack_Handle', (.225, -.04, .13))
    c = once_('card', lambda: surface('Card', picture(card()), k=.75)); V = [Vector((x, y, .25 * sin(x * .4) + .25 * sin(y * .7))) for x in np.linspace(0, 15, 9) for y in np.linspace(-5.1, 5.1, 7)]; fs = [(i * 7 + j, (i + 1) * 7 + j, (i + 1) * 7 + j + 1, i * 7 + j + 1) for i in range(8) for j in range(6)]; o = mesh('card', V, fs, c, [(V[i].x / 15, V[i].y / 10.2 + .5) for q in fs for i in q]); parts.append(o); c.use_backface_culling = False; pipe([Vector((.7, 0, .2)) + Vector((cos(a), sin(a), 0)) * .45 for a in [k * pi / 5 for k in range(11)]], .1, alu, 5, (.1, 5)); at(parts, Matrix.Translation((-.06, -.03, .262)) @ Matrix.Rotation(-.10, 4, 'Y') @ Matrix.Rotation(-.12, 4, 'Z')); part('Pack_Card', (-.06, -.03, .262))
    for i in range(22): # stitches along one edge: whole, then a hand's breadth of them pulled out
        x = -19 + i * 1.7; b = Vector((x, 17.9, 16.6)); loose = 9 < i < 17; pipe(path(b, b + Vector((.5, .5 + loose * rnd(.8, 2.4), .3 + loose * rnd(-1.5, 1.2))), b + Vector((1.1, .1 + loose * rnd(.2, 1.4), loose * rnd(-1.6, .4))), n=3), .09, thread, 4, (.1, 5))
    pipe(path((-1, 18.2, 16.4), (1.5, 21, 15), (4, 22, 11.5), (3, 23.5, 8), (6, 24, 5), n=6), .08, thread, 4, (.1, 5)); part('Pack_Stitches')

# ---- the receiver: small enough for a hand, the one Ilkin is heard on
def scale_picture(n=1024):
    S = Image.new('RGB', (n, n // 2), (206, 190, 146)); d = ImageDraw.Draw(S); F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 58); c = (n / 2, n * .62)
    for i in range(61):
        a = math.radians(-150 + 120 * i / 60); R0, R1 = n * .46, n * (.40 if i % 10 == 0 else .425 if i % 5 == 0 else .44); d.line((c[0] + cos(a) * R0, c[1] + sin(a) * R0, c[0] + cos(a) * R1, c[1] + sin(a) * R1), (36, 32, 28), 6 if i % 10 == 0 else 3)
        if i % 10 == 0: d.text((c[0] + cos(a) * n * .345, c[1] + sin(a) * n * .345), str((3, 5, 7, 10, 14, 20, 30)[i // 10]), (36, 32, 28), F, anchor='mm')
    d.arc((c[0] - n * .38, c[1] - n * .38, c[0] + n * .38, c[1] + n * .38), -75, -45, (150, 40, 28), 8); d.text((n / 2, n * .42), 'MHs', (90, 78, 60), ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 40), anchor='mm'); return save(np.asarray(S, 'f') / 255 * (.82 + .2 * big(cloud(512, 1.7, seed=8), (n, n // 2)))[..., None], 'scale.jpg')
@piece('Receiver')
def f(): # stands upright, its face to +X: 7.4 wide, 12 high, 3.4 deep
    case = once_('case', lambda: painted('ReceiverCase', .2, .2, lambda X, Y: np.broadcast_to(srgb((74, 82, 60)), Y.shape[:1] + X.shape[1:] + (3,)).copy(), [], [], None, .22, 1024)); blk, alu, br = plastic(), metal(), once_('brass', lambda: flat('Brass', (.42, .30, .12), .4, .9))
    o = rbox((0, 0, 6), (3.4, 7.4, 12), .55, case, tile=20, seg=4); rbox((0, 0, 6), (3.52, 7.52, .5), .2, blk); rbox((1.72, 0, 9.0), (.22, 6.0, 3.9), .1, blk)
    face = once_('scale', lambda: surface('Scale', picture(scale_picture()), k=.4)); parts.append(mesh('scale', [(1.86, y, z) for y, z in ((-2.6, 7.7), (2.6, 7.7), (2.6, 10.3), (-2.6, 10.3))], [(0, 1, 2, 3)], face, [(0, 0), (1, 0), (1, 1), (0, 1)], False))
    for i in range(9): # the grille
        for j in range(5): y, z = -2.4 + i * .42, 1.3 + j * .72; rbox((1.70, y, z + .2), (.16, .20, .52), .08, black(), seg=2)
    for y, z in ((-3.2, .55), (3.2, .55), (-3.2, 11.4), (3.2, 11.4)): rod((1.68, y, z), (1.79, y, z), .24, alu, 12); box((1.80, y, z), (.02, .36, .06), blk, (rnd(0, 3), 0, 0))
    rod((0, -2.7, 12), (0, -2.7, 12.7), .52, blk, 14); pipe([(0, -2.7, 12.6), (0, -2.7, 18.4)], .22, alu, 8, (.1, 10)); pipe([(0, -2.7, 18.4), (0, -2.7, 23.2)], .15, alu, 8, (.1, 10)); lump(lambda d: Vector((0, -2.7, 23.3)) + d * .28, alu, (10, 6)); rod((0, 2.6, 12), (0, 2.6, 12.5), .75, blk, 18); rod((0, 1., 12), (0, 1., 12.25), .3, plastic('Red', (.42, .04, .025), .45), 12)
    for s in (1, -1): rod((-.2, s * 3.7, 10.6), (-.2, s * 4.1, 10.6), .45, br, 12)
    ribbon(path((-.2, 4.05, 10.6), (-1.4, 5.0, 9.0), (-2.4, 4.6, 5), (-2.6, 1.5, 1.6), (-2.7, -2.5, 1.4), (-2.3, -4.8, 5), (-1.3, -5.0, 9), (-.2, -4.05, 10.6), n=5), 1.0, cloth('Webbing', (.36, .30, .2), .2), .12); part('Receiver_Body')
    pipe([(1.90, 0, 7.75), (1.90, 0, 10.0)], .05, plastic('Red', (.42, .04, .025), .45), 5, (.1, 5)); part('Receiver_Needle', (.019, 0, .0771))
    n = 40; prof = [(1.72, 1.0), (1.72 + .2, 1.05), (1.72 + .95, .95), (1.72 + 1.05, .82)]; c = Vector((0, 2.25, 4.0)); V = [c + Vector((x, r * (1 + .035 * (i % 2)) * cos(i * 2 * pi / n), r * (1 + .035 * (i % 2)) * sin(i * 2 * pi / n))) for x, r in prof for i in range(n)]; solid(V, [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(3) for i in range(n)] + [tuple(3 * n + i for i in range(n))], blk, 20, True); box(c + Vector((2.79, 0, .5)), (.03, .10, .55), once_('mark', lambda: flat('Mark', (.8, .78, .7), .6))); part('Receiver_Knob', (.0172, .0225, .04))
    n = len(parts); [parts.append(mesh('glass', [(1.95, y, z) for y, z in ((-2.7, 7.6), (2.7, 7.6), (2.7, 10.4), (-2.7, 10.4))], [(0, 1, 2, 3)], clear(), [(0, 0)] * 4, False))]; part('Receiver_Glass')

if __name__ == '__main__': run_film()
