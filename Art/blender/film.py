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
    c = M(c); q = [c + Vector((cos(a), 0, sin(a))) * (R - w * .5) for a in [i * 2 * pi / 32 for i in range(34)]]; pipe(q, lambda t: w * .52, rubber(), 14, (.4, 40)); rod(c - Vector((0, w * .36, 0)), c + Vector((0, w * .36, 0)), R - w * .85, metal('Hub', (.36, .36, .35), .5), 24); [rod(c + Vector((0, s * w * .36, 0)), c + Vector((0, s * w * .5, 0)), 4.5, metal(), 14) for s in (1, -1)]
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

exec(compile((Path(__file__).resolve().parent / 'rig.py').read_text(encoding='utf-8'), 'rig.py', 'exec'), globals())
# ---- the parachutes: round, 24 gores, 7.3 m of cloth
def silk(name, color): # four gores side by side, vent at the top: cut from panels, tapes on the seams, hems across, the folds of nineteen years in a pack, water marks, mended places
    def make():
        n = 4096; Y, X = np.mgrid[0:n, 0:n].astype('f') / n; gore = (X * 4).astype(int); u = np.abs((X * 4) % 1 - .5) * 2; f, g = big(cloud(1024, 1.7, seed=11), n), big(cloud(1024, 1.15, (1, .5), 12), n); fine = big(cloud(1024, .7, seed=13), n); rows = (.008, .26, .50, .74, .992); pan = np.digitize(Y, rows[1:4]); shade = np.random.default_rng(5).normal(1, .035, (4, 4))[gore, pan]
        c = srgb(color) * (shade * (.84 + .16 * f + .10 * (fine - .5)))[..., None]; pale = (.10 + .22 * ramp(1 - Y, .75, .5))[..., None] * (.5 + .5 * g)[..., None]; c = c * (1 - pale) + (srgb(color) * .55 + .33) * pale   # the sun has taken the most at the crown
        tape = ramp(u, .950, .004); row = np.min([np.abs(Y - v) for v in rows], 0); hem = ramp(row, .0062, .0008); both = np.maximum(tape, hem); c = c * (1 - .20 * both)[..., None]
        dash = lambda t, k: (np.sin(t * 2 * pi * k) > -.35).astype('f'); st = np.max([ramp(np.abs(u - q), .0022, .0012) * dash(Y, 620) for q in (.957, .985)] + [ramp(np.abs(row - q), .0004, .0002) * dash(X, 620) for q in (.0014, .0050)], 0)
        rip = np.maximum(np.abs(np.sin(X * pi * 420)) ** 40, np.abs(np.sin(Y * pi * 460)) ** 40); weave = np.sin((X + Y * .7) * 2 * pi * 900) * .5 + .5; crease = np.zeros_like(Y)
        for k, y0 in enumerate(np.linspace(.09, .95, 10)): d = Y - y0 - .004 * (g - .5) - .003 * np.sin(X * 2 * pi * 3 + k); crease += np.exp(-(d / .0022) ** 2) * (.4 + .6 * fine) * (1 if k % 2 else -1)
        for k, x0 in enumerate((.10, .19, .33, .45, .58, .69, .80, .92)): d = X - x0 - .003 * (f - .5); crease += np.exp(-(d / .0020) ** 2) * (.3 + .7 * g) * (1 if k % 2 else -1) * .8
        tide = np.exp(-((g - .70) / .010) ** 2) * ramp(f, .45, .30); wet = ramp(g, .70, .015); stain = np.clip(.45 * tide + .10 * wet, 0, .6)[..., None]; c = c * (1 - stain) + srgb((92, 74, 44)) * stain; c = c * (1 - .06 * np.abs(crease))[..., None]; lift = np.zeros_like(Y)
        for x0, y0, w, t_ in ((.155, .39, .018, .022), (.655, .62, .024, .018), (.40, .155, .014, .020)):   # cloth sewn over a hole
            d = np.maximum(np.abs(X - x0) - w, np.abs(Y - y0) - t_); on_ = ramp(-d, -.0004, .0004); c = c * (1 - on_)[..., None] + srgb(color) * (.80 + .1 * f)[..., None] * on_[..., None]; st = np.maximum(st, ramp(np.abs(d + .0022), .0004, .0002) * dash(X + Y, 420)); lift += on_ * .5
        c = c * (1 - st)[..., None] + (srgb(color) * .4 + .42) * st[..., None]; h = 1.6 * both + lift * 2 + .55 * crease + .30 * rip + .16 * weave + .8 * g * (1 - both) - .7 * st; m = surface('Canopy' + name, picture(save(np.clip(c, 0, 1), f'silk{name}_c.jpg')), picture(save(heights(h, 1.1), f'silk{name}_n.jpg'), data=True), k=.50); m.use_backface_culling = False; return m
    return once_('silk' + name, make)
BLUE_, ORANGE_, OLIVE_ = (48, 92, 150), (214, 98, 30), (104, 104, 66)
GORES, SEG, RINGS, DROP = 24, 16, 120, 5.6     # DROP: from the shoulders to the edge of the cloth, metres
def cloth_line(): return once_('line', lambda: flat('Line', (.50, .47, .38), .85))
def canopy(name, color, torn=False):
    G, F, K = [], [], []
    for j in range(GORES * SEG + 1):
        g = j / SEG; u = g % 1; a = g * 2 * pi / GORES; bulge = sin(pi * u) ** .8
        for i in range(RINGS + 1):
            t = i / RINGS; th = .07 + t * 1.68; R = 2.42 * sin(th) * (1 + .085 * bulge * t) + (.10 * bulge * t if t > .3 else 0); z = DROP + .25 + 1.85 * cos(th) + .10 * bulge * t - (.16 * (1 - bulge) - .02) * max(0, t - .85) / .15; R *= 1 + .02 * n2(cos(a) * 2, sin(a) * 2, t * 3); d_ = min(u, 1 - u); q_ = int(min(g, GORES - 1e-6)); w_ = n2(q_ * 3.1, t * 5, d_ * 2); R += t ** .5 * (.011 * math.exp(-d_ / .07) * sin(2 * pi * (t * 46 + 1.5 * n2(t * 9, q_))) + .010 * math.exp(-d_ / .22) * sin(2 * pi * (t * 15 + d_ * 3.2 + 1.8 * w_)) + .012 * n2(t * 11, u * 2.5, q_ + 40.)); z += .05 * n2(cos(a) * 1.5, sin(a) * 1.5, t * 2 + 7); f = 1.
            if torn:
                for q, wide, low in ((5, .86, .10), (12, .60, .34)): # two gores open from the edge towards the vent
                    if int(min(g, GORES - 1e-6)) == q and t > low: k = (t - low) / (1 - low); e = wide * min(1, k * 2.2) * (.75 + .45 * n2(t * 9, q)) + .10 * n2(t * 40, q); f = min(f, (abs(u - .5 - .12 * n2(t * 5, q + 9)) - e / 2) * .4); side = 1 if u > .5 else -1; fl = k * max(0, 1 - max(0, abs(u - .5) - e / 2) / .25); z += .28 * fl * (.6 + n2(t * 6, q, u * 4)); R += .22 * fl * n2(t * 5 + 3, q, side)
            y_ = (R * cos(a), R * sin(a), z); fold = .10 + .16 * t + .05 * cos(pi * 2 * g); close = (fold * cos(a), fold * sin(a), DROP + 3.7 - 3.4 * t + .05 * cos(2 * pi * g)); G.append(tuple(c * 100 for c in y_) + (g / 4, 1 - t) + tuple(c * 100 for c in close)); F.append(f)
    V, f = cut(G, F, [(j * (RINGS + 1) + i, j * (RINGS + 1) + i + 1, (j + 1) * (RINGS + 1) + i + 1, (j + 1) * (RINGS + 1) + i) for j in range(GORES * SEG) for i in range(RINGS)]); used = sorted({i for q in f for i in q}); ix = {i: k for k, i in enumerate(used)}
    o = mesh('cloth', [V[i][:3] for i in used], [tuple(ix[i] for i in q) for q in f], silk(name, color), [V[i][3:5] for q in f for i in q]); parts.append(o); o = part('Canopy_Cloth', sharp=180); o.shape_key_add(name='Basis'); k = o.shape_key_add(name='Closed'); k.value = 0
    for a, i in enumerate(used): k.data[a].co = Vector(V[i][5:8]) / 100
    top_, web, sew = .62, webbing(), webbing(sewn=True)   # lines from every seam to four risers, each on its own place on the bar of a link
    for sx in (1, -1):
        for sy in (1, -1):
            c = M((sx * .10, sy * .20, top_)); s_, d_, m_ = Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)); a_ = (c, s_, d_, m_); ringed(a_, 5.6, 2.8, .30); pipe([c + s_ * 2.8 - d_ * .75, c + s_ * 2.8 + d_ * .75], .46, steel(), 6, (.1, 10))
            low = M((sx * .018, sy * .165, .135)); way_ = [(low.lerp(c - d_ * 1.0, t) + Vector((sx * .7 * sin(pi * t), 0, 0)), m_ * sx) for t in [k / 10 for k in range(11)]]; band(way_, 4.4, web, .30); band([(p + m_ * sx * .36, m_ * sx) for p, _ in way_[7:]] + [(c + m_ * sx * .52 + d_ * -.9, (sx, 0, .3)), (c + m_ * sx * .35 + d_ * -.55, (sx, 0, 2)), (c + m_ * sx * -.3 + d_ * -.6, (-sx, 0, 1)), (c + m_ * sx * -.42 + d_ * -1.6, (-sx, 0, 0))], 4.4, sew, .30); band([(p + m_ * sx * .36, m_ * sx) for p, _ in way_[:4]], 4.4, sew, .30)
    for sy in (1, -1): c = M((0, sy * .165, .12)); ringed((c, Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0))), 6.2, 4.2, .42, corner=1.6)
    seat = {}
    for g in range(GORES):
        i = g * SEG * (RINGS + 1) + RINGS; e = Vector(G[i][:3]); a = g * 2 * pi / GORES; key = (1 if cos(a) > 1e-6 or (abs(cos(a)) < 1e-6 and g % 2) else -1, 1 if sin(a + .01) >= 0 else -1); k = seat[key] = seat.get(key, -1) + 1; r_ = M((key[0] * .10, key[1] * .20, top_)) + Vector((0, (k - 2.5) * .78, 1.35)); out_ = Vector((cos(a), sin(a), 0))
        for q in (-3, 3): hem_ = G[((g * SEG + q) % (GORES * SEG)) * (RINGS + 1) + RINGS]; band([(Vector(hem_[:3]) + Vector((0, 0, 3)), out_), (Vector(hem_[:3]) * .6 + (e - Vector((0, 0, 2))) * .4, out_), (e - Vector((0, 0, 7)), out_)], 1.7, web, .12)   # the tape that takes the pull of the line into the hem
        if torn and g == 13: pipe(path(r_, r_ + M((-.5, .25, .9)), r_ + M((-1.5, .9, 1.5)), r_ + M((-2.1, .6, 2.6)), r_ + M((-3.0, 1.0, 2.7)), n=9), .26, braid(), 8, (1, 1.4)); continue
        e = e - Vector((0, 0, 7)); mid = r_.lerp(e, .5) + Vector((rnd(-2, 2), rnd(-2, 2), -4)); d_ = (e - r_).normalized(); way_ = [r_ - Vector((0, 0, 1.7)), r_ + d_ * 1.0, r_.lerp(mid, .5) - Vector((0, 0, 1.3)), mid, mid.lerp(e, .5) + Vector((0, 0, -1.3)), e]; pipe(way_, .21, braid(), 8, (1, 1.4)); pipe([r_ + d_ * .8, r_ + d_ * 15], .33, braid(), 8, (1, 1.4)); pipe([e - d_ * 14, e + Vector((0, 0, .6))], .31, braid(), 8, (1, 1.4))
        x_ = r_ - Vector((0, 0, 1.35)); pipe([x_ + Vector((.46 * cos(t), 0, .46 * sin(t))) for t in [k * 2 * pi / 12 for k in range(13)]], .20, braid(), 6, (1, 1.4))
    for g in range(12): p, q = (Vector(G[(j % (GORES * SEG)) * (RINGS + 1)][:3]) for j in (g * SEG, (g + 12) * SEG)); pipe([p, (p + q) / 2 + Vector((0, 0, 1.2 + .1 * g)), q], .22, braid(), 6, (1, 1.4))   # across the vent
    part('Canopy_Lines', sharp=60)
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

# ---- a person: MakeHuman's base body (CC0) under our own clothes; nothing of the body itself is left to see
MH = ROOT / 'Art/makehuman'
def body():
    """Points (metres, feet at 0, looking along +X), faces, joints and bones, weights of each point"""
    import json
    def make():
        V, F, use = [], [], False
        for l in open(MH / 'base.obj'):
            if l.startswith('v '): x, y, z = map(float, l.split()[1:4]); V.append((z * .1, x * .1, y * .1 + .8168))
            elif l.startswith('g '): use = l.split()[1] == 'body'
            elif l.startswith('f ') and use: F.append(tuple(int(q.split('/')[0]) - 1 for q in l.split()[1:]))
        V = np.array(V); K = json.load(open(MH / 'default.mhskel')); J = {k: V[i].mean(0) for k, i in K['joints'].items()}; B = {k: (J[b['head']], J[b['tail']], b['parent']) for k, b in K['bones'].items()}
        W = {}; [W.setdefault(i, {}).__setitem__(b, w) for b, q in json.load(open(MH / 'default_weights.mhw'))['weights'].items() for i, w in q]; return V, F, B, W
    return once_('body', make)
FACE = ('jaw', 'oris', 'levator', 'orbicularis', 'risorius', 'special', 'tongue', 'temporalis', 'oculi', 'eye')
def limb(i): # which part of the body a point belongs to most
    _, _, _, W = body(); g = {}
    for b, w in W.get(i, {'spine01': 1}).items():
        k = 'hand' if b.startswith(('wrist', 'finger', 'metacarpal')) else 'foot' if b.startswith(('foot', 'toe')) else 'arm' if b.startswith(('upperarm', 'lowerarm')) else 'leg' if b.startswith(('upperleg', 'lowerleg')) else 'head' if b.startswith(('head', 'neck') + FACE) else 'trunk'; g[k] = g.get(k, 0) + w
    return max(g, key=g.get)
def garment(keep, out, mat, folds=.0, smooth=0, sub=1, name='g', tile=.30, thick=.004, fold=(9, 9, 9), voxel=0):
    """A layer over the part of the body where keep(point, part) holds, out metres from the skin"""
    V, F, _, _ = body(); part_ = once_('limbs', lambda: [limb(i) for i in range(13380)]); ok = [i < 13380 and keep(V[i], part_[i]) for i in range(len(V))]; f = [q for q in F if all(ok[i] for i in q)]; used = sorted({i for q in f for i in q}); ix = {i: k for k, i in enumerate(used)}
    o = mesh(name, [V[i] * 100 for i in used], [tuple(ix[i] for i in q) for q in f], mat); bpy.context.view_layer.objects.active = o
    def mod(kind, **kw): m = o.modifiers.new('m', kind); [setattr(m, k, v) for k, v in kw.items()]; bpy.ops.object.modifier_apply(modifier='m')
    mod('DISPLACE', strength=out, mid_level=0)
    if voxel: import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0); bmesh.ops.triangulate(b, faces=[q for q in b.faces if len(q.verts) > 4]); b.to_mesh(o.data); b.free()
    if voxel: mod('REMESH', mode='VOXEL', voxel_size=voxel)
    if smooth: mod('SMOOTH', factor=.5, iterations=smooth)
    if sub: mod('SUBSURF', levels=sub, render_levels=sub)
    if folds:
        me = o.data; me.update(); n = [v.normal.copy() for v in me.vertices]
        for v, q in zip(me.vertices, n): p = v.co; e = Vector((p.x * fold[0], p.y * fold[1], p.z * fold[2])); w = noise.noise(e); r_ = 1 - abs(noise.noise(e * 1.7 + Vector((5, 1, 3)))) * 2.2; v.co = p + q * folds * (.9 * w + .8 * max(0, r_) ** 2 - .25)
    u = o.data.uv_layers.new(name='UVMap') if not o.data.uv_layers else o.data.uv_layers[0]
    for q in o.data.polygons:
        a = max(range(3), key=lambda i: abs(q.normal[i])); x, y = ((1, 2), (0, 2), (0, 1))[a]
        for i in q.loop_indices: c = o.data.vertices[o.data.loops[i].vertex_index].co; u.data[i].uv = (c[x] / tile, c[y] / tile)
    if thick: mod('SOLIDIFY', thickness=thick, offset=-1)
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); parts.append(o); return o
def tree(objs):
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for o in objs: n = len(V); V += [v.co.copy() for v in o.data.vertices]; F += [tuple(i + n for i in q.vertices) for q in o.data.polygons]
    return BVHTree.FromPolygons(V, F)
def on(T, p, lift=.002): c, n, _, _ = T.find_nearest(Vector(p)); d = (Vector(p) - c); n = n if n.dot(d) >= 0 or d.length < .01 else -n; return c + n * lift, n
def strap(T, pts, w, mat, lift=.003, n=6, closed=False, thick=.25): # webbing that lies on the clothes through these points, metres
    q = path(*[M(p) for p in pts], n=n); P = []
    for p in q: c, m = on(T, p / 100, lift); P.append((c * 100, m))
    for _ in range(2): P = [P[0]] + [((P[i - 1][0] + P[i][0] * 2 + P[i + 1][0]) / 4, P[i][1]) for i in range(1, len(P) - 1)] + [P[-1]]
    V = []
    for i, (p, m) in enumerate(P): d = (P[min(i + 1, len(P) - 1)][0] - P[max(i - 1, 0)][0]).normalized(); s = m.cross(d).normalized(); V += [p - s * w / 2, p + s * w / 2, p + s * w / 2 + m * thick, p - s * w / 2 + m * thick]
    return solid(V, [(i * 4 + a, i * 4 + (a + 1) % 4, i * 4 + 4 + (a + 1) % 4, i * 4 + 4 + a) for i in range(len(P) - 1) for a in range(4)] + [(3, 2, 1, 0), tuple(len(V) - 4 + a for a in range(4))], mat, 12, True)
def patch_(T, y, z, w, h, mat, lift=.004, side=1): # a pocket or badge pressed onto the front (side 1) or the back
    V, U = [], []; n, m = 8, 8
    for i in range(n + 1):
        for j in range(m + 1): q = Vector((side * .6, y + (i / n - .5) * w, z + (j / m - .5) * h)); hit = T.ray_cast(q, Vector((-side, 0, 0))); c = hit[0] if hit[0] else q; e = min(i, n - i, j, m - j); V.append(M(c + Vector((side, 0, 0)) * (lift if e else -.003)))
    solid(V, [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1)[::side] for i in range(n) for j in range(m)], mat, 30, True)
POSES = { # bone, turn about the world's x (roll out), y (lean), z (left), degrees; from the trunk outwards
    'Stand': [('upperarm01.L', -38, 0, 0), ('upperarm01.R', 38, 0, 0), ('lowerarm01.L', -6, -14, 0), ('lowerarm01.R', 6, -14, 0)],
    'Sit': [('upperleg01.L', 0, -82, 4), ('upperleg01.R', 0, -82, -4), ('lowerleg01.L', 0, 74, 0), ('lowerleg01.R', 0, 74, 0), ('spine03', 0, -8, 0), ('neck01', 0, 8, 0), ('upperarm01.L', -40, -14, 0), ('upperarm01.R', 40, -14, 0), ('lowerarm01.L', -8, -20, -14), ('lowerarm01.R', 8, -20, 14)],
    'Fly': [('upperleg01.L', 0, -80, 5), ('upperleg01.R', 0, -80, -5), ('lowerleg01.L', 0, 52, 0), ('lowerleg01.R', 0, 52, 0), ('spine03', 0, -5, 0), ('neck01', 0, 5, 0), ('upperarm01.L', -34, -44, 0), ('upperarm01.R', 34, -44, 0), ('lowerarm01.L', -6, -40, -16), ('lowerarm01.R', 6, -40, 16)],
    'Door': [('spine04', 0, 14, 0), ('spine02', 0, 8, -10), ('head', 0, -12, 46), ('upperleg01.L', 0, -34, 4), ('lowerleg01.L', 0, 40, 0), ('upperleg01.R', 0, 4, -6), ('lowerleg01.R', 0, 14, 0), ('upperarm01.R', -34, -46, 0), ('lowerarm01.R', 0, -34, 0), ('upperarm01.L', -26, 12, 0), ('lowerarm01.L', 0, -30, 0)],
    'Hang': [('upperarm01.L', 72, -24, 0), ('upperarm01.R', -72, -24, 0), ('lowerarm01.L', 38, -20, 0), ('lowerarm01.R', -38, -20, 0), ('upperleg01.L', 0, -26, 5), ('upperleg01.R', 0, -14, -5), ('lowerleg01.L', 0, 34, 0), ('lowerleg01.R', 0, 26, 0), ('foot.L', 0, 22, 0), ('foot.R', 0, 22, 0), ('neck01', 0, 10, 0)]}
MOST = 8
NEAR = 10   # how many points of the body lend a point of the clothes their weights; bare skin wants more
def skeleton(o):
    from mathutils.kdtree import KDTree
    V, _, B, W = body(); arm = bpy.data.objects.new('Figure_Bones', bpy.data.armatures.new('Figure_Bones')); sc.collection.objects.link(arm); bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = arm; arm.select_set(True); keep = {b for b in B if not any(q in b for q in FACE) and not b.startswith(('toe', 'breast'))}; bpy.ops.object.mode_set(mode='EDIT')
    for b in keep: e = arm.data.edit_bones.new(b); e.head, e.tail = Vector(B[b][0]), Vector(B[b][1])
    for b in keep:
        q = B[b][2]
        while q and q not in keep: q = B[q][2]
        if q: arm.data.edit_bones[b].parent = arm.data.edit_bones[q]
    bpy.ops.object.mode_set(mode='OBJECT'); kd = KDTree(13380); [kd.insert(Vector(V[i]), i) for i in range(13380)]; kd.balance(); groups = {b: o.vertex_groups.new(name=b) for b in keep}
    def up(b):
        while b not in keep: b = B[b][2] or 'root'
        return b
    names = [m.name for m in o.data.materials]; pack = [False] * len(o.data.vertices)
    for p in o.data.polygons:
        if 'PackCanvas' in names[p.material_index] or ('Webbing' in names[p.material_index] and p.center.x < -.262):
            for i in p.vertices: pack[i] = True
    for v in o.data.vertices:
        if v.co.x < -.118 and abs(v.co.y) < .175 and .915 < v.co.z < 1.365 and pack[v.index]: groups['spine02'].add([v.index], 1, 'REPLACE'); continue      # the pack stays a box
        g = {}
        for _, i, d in kd.find_n(v.co, NEAR):
            for b, w in W.get(i, {}).items(): q = up(b); g[q] = g.get(q, 0) + w / (d + .004)
        top = sorted(g.items(), key=lambda q: -q[1])[:MOST]; t = sum(w for _, w in top)
        for b, w in top: groups[b].add([v.index], w / t, 'REPLACE')
    m = o.modifiers.new('Bones', 'ARMATURE'); m.object = arm; m.use_deform_preserve_volume = True; o.parent = arm; arm.animation_data_create()
    for name, turns in POSES.items():
        for b in arm.pose.bones: b.matrix_basis = Matrix()
        bpy.context.view_layer.update()
        for b, rx, ry, rz in turns:
            p = arm.pose.bones[b]; R = Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(ry), 4, 'Y') @ Matrix.Rotation(math.radians(rx), 4, 'X'); h = p.head.copy(); p.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ p.matrix; bpy.context.view_layer.update()
        a = bpy.data.actions.new('Pose_' + name); a.use_fake_user = True; arm.animation_data.action = a
        for b in arm.pose.bones: b.rotation_mode = 'QUATERNION'; b.keyframe_insert('rotation_quaternion', frame=1); b.keyframe_insert('location', frame=1)
        t = arm.animation_data.nla_tracks.new(); t.name = 'Pose_' + name; t.strips.new('Pose_' + name, 1, a); t.mute = True; arm.animation_data.action = None
    arm.animation_data.action = bpy.data.actions['Pose_Stand']; made.append(arm); return arm
def figure(color, name):
    shell_ = cloth('Jacket' + name, tuple(c / m * 1.05 for c, m in zip(color, (145, 171, 205)))); pants = cloth('Trousers', (.42, .36, .26)); web = cloth('Webbing', (.52, .46, .32), .2); hide_ = cloth('HelmetHide', (1.05, .95, .95), .1, 'brown_leather'); glove = cloth('GloveHide', (.62, .62, .7), .5, 'brown_leather'); wool = cloth('Scarf', (.30, .26, .24), .4); blk, alu = plastic(), metal()
    low = lambda x, y, z: z > .90
    jk = garment(lambda p, k: (k in ('trunk', 'arm') and p[2] > .865 and not (k == 'trunk' and p[2] < .90 and abs(p[1]) > .5)) or (k == 'head' and p[2] < 1.445), .024, shell_, .011, 7, 1, 'jacket', fold=(8, 8, 15))
    tr = garment(lambda p, k: (k in ('leg', 'trunk') and p[2] < .985) and p[2] > .13, .015, pants, .009, 5, 1, 'trousers', fold=(9, 9, 13)); T = tree([jk, tr])
    # hem, cuffs and collar: knitted bands
    ring = lambda z, dx, dy, r_, m, cx=0.: pipe([M((cx + dx * cos(a), dy * sin(a), z)) for a in [i * 2 * pi / 40 for i in range(41)]], r_, m, 10, (.3, 12), flat_=1.7)
    waist = [on(T, (.26 * cos(a), .30 * sin(a), .885), .003)[0] * 100 for a in [i * 2 * pi / 40 for i in range(41)]]; pipe(waist, 1.7, wool, 10, (.3, 12), flat_=1.9)
    neck = [Vector((.004 + .083 * cos(a), .083 * sin(a), 1.452 - .018 * cos(a))) * 100 for a in [i * 2 * pi / 40 for i in range(41)]]; pipe(neck, 2.3, cloth('Collar', (.75, .62, .45), .3), 12, (.3, 12), flat_=1.5)
    garment(lambda p, k: k == 'head', .007, wool, 0, 7, 1, 'hood'); garment(lambda p, k: k == 'head' and p[2] < 1.528, .017, cloth('Collar', (.75, .62, .45), .3), .004, 14, 1, 'scarf', fold=(14, 14, 40))
    garment(lambda p, k: k == 'head' and p[2] > 1.495 and not (p[0] > .068 and p[2] < 1.598), .021, hide_, .001, 5, 1, 'helmet', tile=.22, thick=.005)
    for s in (1, -1): # ear cups with their band, goggles pushed onto the face
        c = Vector((.012, s * .100, 1.545)); lump(lambda d: M(c) + Vector((d.x * 3.6, d.y * 2.3, d.z * 4.4)), blk, (20, 14)); pipe([M(c) + Vector((3.4 * cos(a), -s * .6, 4.2 * sin(a))) for a in [i * 2 * pi / 24 for i in range(25)]], .9, cloth('GloveHide'), 8, (.1, 10))
        g = Vector((.150, s * .034, 1.553)); frame_ = [M(g) + Vector((-.9 * abs(sin(a / 2 + (0 if s > 0 else 0))) * 0 - (1.5 * max(0, cos(a)) ** 2), s * 3.1 * cos(a), 2.6 * sin(a))) for a in [i * 2 * pi / 28 for i in range(29)]]; pipe(frame_, .75, blk, 8, (.1, 10)); n = 28; parts.append(mesh('lens', [M(g) + Vector((.25, 0, 0))] + [p + Vector((.05, 0, 0)) for p in frame_[:-1]], [(0, 1 + i, 1 + (i + 1) % n)[::s] for i in range(n)], once_('lens', lambda: flat('LensDark', (.05, .032, .012), .06, .3)), [(0, 0)] * 3 * n))
    H = tree([p for p in parts if p.name.startswith(('helmet', 'hood'))]); strap(H, [(.135, .066, 1.553), (.07, .094, 1.558), (0, .11, 1.562), (-.08, .07, 1.565), (-.1, 0, 1.565), (-.08, -.07, 1.565), (0, -.11, 1.562), (.07, -.094, 1.558), (.135, -.066, 1.553)], 2.6, blk, .004, 5)
    pipe(path(M((.03, .125, 1.52)), M((.11, .10, 1.490)), M((.158, .03, 1.478)), n=5), .22, blk, 6, (.1, 10)); lump(lambda d: M((.160, .02, 1.478)) + Vector((d.x * .8, d.y * 1.3, d.z * .9)), blk, (12, 8))
    # gloves and boots
    garment(lambda p, k: k == 'hand' or (k == 'arm' and p[2] < 1.115 and abs(p[1]) > .37), .0045, glove, .0008, 1, 1, 'gloves', tile=.12, thick=.002, fold=(40, 40, 40)); V, _, B, _ = body()
    for s in (1, -1):
        q = Vector(B['lowerarm02.' + ('L' if s > 0 else 'R')][1]); d = (q - Vector(B['lowerarm02.' + ('L' if s > 0 else 'R')][0])).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); c = q - d * .028; pipe([M(c + (u * cos(a) + w * sin(a)) * .043) for a in [i * 2 * pi / 24 for i in range(25)]], 1.5, wool, 8, (.2, 10))
    boot = garment(lambda p, k: k == 'foot' or (k == 'leg' and p[2] < .27), .011, glove, .002, 9, 0, 'boots', tile=.16, thick=.004, fold=(20, 20, 30), voxel=.009)
    for s in (1, -1):
        P = sorted({(round(v.co.x, 3), round(v.co.y, 3)) for v in boot.data.vertices if v.co.z < .06 and v.co.y * s > 0})
        def half_(Q):
            h = []
            for q in Q:
                while len(h) > 1 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0: h.pop()
                h.append(q)
            return h[:-1]
        h = half_(P) + half_(P[::-1]); n = len(h); cx = sum(q[0] for q in h) / n; heel = min(q[0] for q in h); V_ = [M((x, y, z)) for z in (-.026, .012) for x, y in h]; solid(V_, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))], rubber(), 10)
        by = sum(q[1] for q in h) / n; K = tree([boot]); [strap(K, [(.075 + .0 - .012 * i, by - .035, .075 + .026 * i), (.12 - .016 * i, by, .09 + .026 * i), (.075 - .012 * i, by + .035, .075 + .026 * i)], .5, web, .002, 4, thick=.35) for i in range(6)]
    # pockets, zip, harness and the pack on the back
    for s in (1, -1): patch_(T, s * .085, 1.20, .105, .12, shell_, .007); patch_(T, s * .085, 1.255, .115, .035, shell_, .012)
    strap(T, [(.3, 0, 1.42), (.3, 0, 1.25), (.3, 0, 1.05), (.3, 0, .90)], 1.6, alu, .001, 8)
    web, sew = webbing(), webbing(sewn=True)
    for s in (1, -1):
        P = laid(T, [(-.2, s * .05, 1.15), (-.18, s * .10, 1.32), (-.05, s * .12, 1.50), (.10, s * .125, 1.42), (.22, s * .135, 1.28), (.24, s * .13, 1.12), (.2, s * .16, .98), (.1, s * .24, .90), (-.12, s * .2, .90)], 4.4); band(P, 4.4, web); slide(P, .47, 4.4); dee(spot(P, .30), 5.4, 4.2, .36, .45); band([(p + m * .30, m) for p, m in P[int(len(P) * .26):int(len(P) * .32)]], 4.4, sew, .30); band([(p + m * .30, m) for p, m in P[int(len(P) * .63):int(len(P) * .69)]], 4.4, sew, .30)
        Q = laid(T, [(-.2, s * .1, .92), (-.13, s * .16, .84), (.02, s * .03, .80), (.13, s * .06, .845), (.14, s * .15, .90), (.06, s * .21, .93)], 4.4, .006); band(Q, 4.4, web); slide(Q, .70, 4.4)
    P = laid(T, [(.24, .14, 1.22), (.28, 0, 1.225), (.24, -.14, 1.22)], 4.4, .008, 14); k = len(P) // 2; band(P[:k - 1], 4.4, web); band(P[k + 5:], 4.4, web); clasp(spot(P, (k - 1) / (len(P) - 1)), 4.4); [band([(p + m * .30, m) for p, m in q_], 4.4, sew, .30) for q_ in (P[1:4], P[-4:-1])]
    can = cloth('PackCanvas', (.62, .54, .30), .1); rbox((-19.5, 0, 114), (15, 33, 42), 6, can, tile=26); pw = webbing('WebbingPack'); [band([(Vector((x, s * 7, z)), n_) for x, z, n_ in ((-20, 93.2, (-.2, 0, -1)), (-25.5, 93.4, (-.6, 0, -1)), (-27.1, 95.5, (-1, 0, -.4)), (-27.4, 104, (-1, 0, 0)), (-27.4, 124, (-1, 0, 0)), (-27.1, 132.5, (-1, 0, .4)), (-25.5, 134.7, (-.6, 0, 1)), (-20, 134.9, (-.2, 0, 1)))], 4.4, pw) for s in (1, -1)]; [pipe([(-27.0, y0, z0), (-27.3, (y0 + y1) / 2, (z0 + z1) / 2), (-27.0, y1, z1)], .22, pw, 6, (.1, 6)) for y0, z0, y1, z1 in ((-14, 96, 0, 114), (14, 96, 0, 114), (-14, 132, 0, 114), (14, 132, 0, 114))]; [eyelet((-27.35, 0, z), (-1, 0, 0)) for z in (108, 114, 120)]; pipe([(-27.8, 0, 105), (-27.8, 0, 123)], .16, steel(), 6, (.1, 10)); pipe(path((14, 17.5, 116), (16, 19, 113), (16, 18.5, 108), (13.5, 17, 107), (13, 16.6, 112), (14, 17.5, 116), n=4), .5, plastic('Red', (.42, .04, .025), .45), 8, (.1, 20))
    H_ = laid(T, [(-.15, -.05, 1.38), (-.06, -.10, 1.50), (.10, -.10, 1.43), (.2, -.09, 1.30), (.15, .175, 1.165)][:4], 1.2, .012); pipe([p for p, _ in H_], .55, once_('hose', lambda: flat('Hose', (.23, .22, .20), .42, 1.)), 10, (.1, 3), lumps=.0)   # the housing of the cord
    o = part('Figure_' + name, sharp=60); skeleton(o); softened(o)
pieces['FigureOrange'] = lambda: figure(ORANGE_, 'Orange'); pieces['FigureBlue'] = lambda: figure(BLUE_, 'Blue'); pieces['FigureOlive'] = lambda: figure((96, 92, 62), 'Olive')

# ---- a goose on the wing: 80 cm long, 1.6 m across; wing beat of 4 a second, six frames at 24
def plumage(n=1024):
    Y, X = np.mgrid[0:n, 0:n].astype('f') / n; Y = 1 - Y; f = big(cloud(1024, 1.2, seed=21), n)   # X: beak .. tail, Y: 0 belly .. 1 back
    row = X * 46; col = Y * 22 + .5 * (np.floor(row) % 2); e = np.hypot(((row % 1) - .15) * 1., ((col % 1) - .5) * 1.5); scale_ = ramp(e, .55, .78); back = srgb((104, 92, 78)) * (.8 + .3 * f)[..., None]; back = back * (1 - .5 * scale_[..., None]) + srgb((176, 164, 146)) * .5 * scale_[..., None]; neck = srgb((126, 112, 94)) * (.82 + .25 * f)[..., None]; belly = srgb((206, 200, 188)) * (.85 + .2 * f)[..., None]
    k = ramp(X, .30, .40)[..., None]; c = neck * (1 - k) + back * k; b = (ramp(Y, .42, .16) * ramp(X, .36, .62))[..., None]; c = c * (1 - b) + belly * b; w = ramp(X, .86, .90)[..., None]; c = c * (1 - w) + srgb((226, 222, 214)) * w; return save(c, 'plumage.jpg')
def feather_pic(n=512):
    Y, X = np.mgrid[0:n, 0:n].astype('f') / n; Y = 1 - Y; u = np.abs(X - .5) * 2; f = big(cloud(512, 1.1, (.2, 3), 22), n); barb = .5 + .5 * np.sin((Y * 1. + u * .35) * 420); c = srgb((82, 74, 66)) * (.72 + .3 * f + .12 * barb)[..., None]; edge = ramp(u, .80, .95)[..., None]; c = c * (1 - .55 * edge) + srgb((190, 180, 164)) * .55 * edge; tip = ramp(Y, .60, .95)[..., None]; c = c * (1 - .55 * tip); s = ramp(u, .05, .02)[..., None]; return save(c * (1 - s) + srgb((206, 196, 176)) * s, 'feather.jpg')
def plume(root_, way, up, long, wide, mat, bend=.10): # one feather: a narrow leaf with a round end, bent back
    root_, way, up = Vector(root_), Vector(way).normalized(), Vector(up); side = way.cross(up).normalized(); up = side.cross(way); V, F, uv = [], [], []; n = 7
    for i in range(n + 1): t = (0, .12, .3, .6, .82, .92, .975, 1)[i]; w = wide * (.35 + .65 * min(1, t * 4)) * math.sqrt(max(0, 1 - max(0, (t - .80) / .203) ** 2)); p = root_ + way * long * t - up * bend * long * t * t; V += [p - side * w * .42, p + up * wide * .05, p + side * w * .58]
    for i in range(n):
        for j in range(2): F.append((i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3)); uv += [(.5 * j + (.02 if j == 0 else 0), i / n), (.5 * (j + 1) - (.02 if j else 0), i / n), (.5 * (j + 1) - (.02 if j else 0), (i + 1) / n), (.5 * j + (.02 if j == 0 else 0), (i + 1) / n)]
    o = mesh('plume', V, F, mat, uv); parts.append(o); return o
@piece('Goose')
def f():
    skin_ = once_('plumage', lambda: surface('Plumage', picture(plumage()), k=.8)); fe = once_('feather', lambda: surface('Feather', picture(feather_pic()), k=.7)); fe.use_backface_culling = False; beak = once_('beak', lambda: flat('Beak', (.55, .20, .04), .4))
    prof = [(41, 1.5, 1.0, 1.0), (39.5, 1.5, 2.0, 2.1), (36.5, 1.6, 2.9, 3.2), (33.5, 1.2, 2.7, 3.0), (30, .2, 2.0, 2.3), (24, -.6, 2.0, 2.2), (18, -1., 2.6, 2.9), (13, -1.4, 4.2, 4.6), (7, -1.9, 6.9, 7.1), (0, -2.1, 8.3, 8.2), (-8, -1.7, 8.2, 7.8), (-16, -.8, 6.8, 6.3), (-23, .3, 4.6, 4.0), (-29, 1.1, 2.6, 1.9), (-32, 1.5, 1.3, .8)]; X = [q[0] for q in prof][::-1]; at_ = lambda x, k: curve(x, list(zip(X, [q[k] for q in prof][::-1])))
    n, m = 60, 20; V = []
    for i in range(n + 1): x = 41 - 73 * i / n; z, w, h = at_(x, 1), at_(x, 2), at_(x, 3); V += [Vector((x, w * cos(a), z + h * sin(a) * (1.08 if sin(a) < 0 else 1))) for a in [-pi / 2 + j * 2 * pi / m for j in range(m)]]
    F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m)[::-1] for i in range(n) for j in range(m)] + [tuple(range(m)), tuple(n * m + j for j in range(m))[::-1]]; hh = lambda j: 1 - abs((j / m) * 2 - 1); body_ = mesh('body', V, F, skin_, [(1 - (V[i].x + 32) / 73 if True else 0, max(.01, min(.99, hh(i % m)))) for q in F for i in q]); parts.append(body_)
    lump(lambda d: Vector((42.5, 0, 1.0)) + Vector((d.x * 4.4, d.y * (1.35 - .3 * max(0, d.x)), d.z * (1.25 - .55 * max(0, d.x)) - .5 * max(0, d.x))), beak, (14, 10)); [lump(lambda d, s=s: Vector((37.6, s * 2.55, 2.7)) + d * .55, once_('eye', lambda: flat('Eye', (.012, .008, .006), .08)), (10, 8)) for s in (1, -1)]
    for i in range(9): t = i / 8 - .5; plume((-27, t * 4.4, 1.2 - .3 * abs(t)), (-1, t * .75, -.02), (0, 0, 1), 15 - 4 * abs(t), 4.2, fe, .02)
    for s in (1, -1): pipe(path((-14, s * 2.6, -7.4), (-22, s * 2.4, -5.2), (-29, s * 2.0, -2.8), n=3), .55, beak, 6, (.1, 10)); [plume((-28, s * 2.0, -2.8), (-1, s * .18 * k, .02), (0, 0, 1), 7, 1.8, beak, .05) for k in (-1, 0, 1)]
    for s in (1, -1): # the wing spread flat along Y: arm to 40 cm, hand to 52, feathers beyond
        lead = lambda y: 9 + 5.5 * sin(min(1, y / 40) * pi * .62) - max(0, y - 38) ** 1.35 * .42; V, F, U = [], [], []; k, c_ = 16, 9
        for i in range(k + 1):
            y = 4 + 52 * i / k; ch = 15 * (1 - .55 * max(0, (y - 36) / 20)); th = 2.3 * (1 - .75 * i / k)
            for j in range(c_ * 2): t = (j / (c_ - 1)) if j < c_ else 1 - (j - c_) / (c_ - 1); z = (1 if j < c_ else -.35) * th * math.sqrt(max(0, t * (1 - t))) * 2 * (1 - .4 * t) + 1.2 * sin(pi * t) + 3.2; V.append(Vector((lead(y) - ch * t, s * y, z))); U.append((.42 + .4 * i / k, .95 - .3 * t if j < c_ else .10))
        w = c_ * 2; F = [(i * w + j, i * w + (j + 1) % w, (i + 1) * w + (j + 1) % w, (i + 1) * w + j)[::-s] for i in range(k) for j in range(w)] + [tuple(k * w + j for j in range(w))]; parts.append(mesh('arm', V, F, skin_, [U[i] for q in F for i in q]))
        for i in range(17): y = 5 + 34 * i / 16; plume((lead(y) - 10, s * y, 3.5 + .04 * (i % 2)), (-1, s * (-.05 + .012 * i), .0), (0, 0, 1), 21 - .15 * i, 4.6, fe, .06)
        for i in range(17): y = 5 + 36 * i / 16; plume((lead(y) - 5, s * y, 4.5 - .05 * i + .04 * (i % 2)), (-1, s * .02 * i, -.04), (0, 0, 1), 12, 4.2, fe, .06)
        for i in range(10): t = i / 9; y = 40 + 15.5 * t; a = .18 + 1.05 * t; plume((lead(y) - 4.5 * (1 - t) - 1.2, s * y, 3.5 + .05 * i), (-cos(a), s * sin(a), 0), (0, 0, 1), 26 + 7 * sin(t * 2.4), 6.2 - 1.0 * t, fe, .05)
        for i in range(8): t = i / 7; y = 40 + 14 * t; a = .15 + 1.15 * t; plume((lead(y) - 2.5, s * y, 4.1 + .03 * i), (-cos(a), s * sin(a), -.03), (0, 0, 1), 13, 3.6, fe, .05)
    o = part('Goose', sharp=70); arm = bpy.data.objects.new('Goose_Bones', bpy.data.armatures.new('Goose_Bones')); sc.collection.objects.link(arm); bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); E = arm.data.edit_bones
    def bone(n, a, b, p=None): e = E.new(n); e.head, e.tail = M(a) / 100 * .01, M(b) / 100 * .01; e.parent = E[p] if p else None; e.roll = 0
    bone('body', (0, 0, 0), (12, 0, 0)); [(bone('arm' + q, (4, s * 6, 3.4), (8, s * 24, 3.4), 'body'), bone('fore' + q, (8, s * 24, 3.4), (8, s * 41, 3.4), 'arm' + q), bone('hand' + q, (8, s * 41, 3.4), (-4, s * 70, 3.4), 'fore' + q)) for q, s in (('.L', 1), ('.R', -1))]; bpy.ops.object.mode_set(mode='OBJECT')
    g = {b.name: o.vertex_groups.new(name=b.name) for b in arm.data.bones}; st = lambda y, c, w: min(1, max(0, (y - c + w) / (2 * w)))
    wing_v = set()
    for v in o.data.vertices:
        y = abs(v.co.y) * 100; q = '.L' if v.co.y > 0 else '.R'; is_wing = (v.co.z * 100 > 2.15 or y > 9) and y > 3.8 and v.co.x < .20 and not (v.co.x < -.24 and y < 6); a, b, c = (st(y, 7, 3), st(y, 24, 6), st(y, 41, 4)) if is_wing else (0, 0, 0)
        for n_, w in (('body', 1 - a), ('arm' + q, a * (1 - b)), ('fore' + q, a * b * (1 - c)), ('hand' + q, a * b * c)):
            if w > 0: g[n_].add([v.index], w, 'REPLACE')
    mod = o.modifiers.new('Bones', 'ARMATURE'); mod.object = arm; o.parent = arm; sc.render.fps = 24; a = bpy.data.actions.new('WingBeat'); a.use_fake_user = True; arm.animation_data_create().action = a
    for fr in range(7):
        ph_ = 2 * pi * fr / 6; [setattr(b, 'matrix_basis', Matrix()) for b in arm.pose.bones]; bpy.context.view_layer.update(); arm.pose.bones['body'].location = (0, 0, 0); B = arm.pose.bones['body']; B.matrix = Matrix.Translation((0, 0, -.022 * cos(ph_))) @ B.matrix; bpy.context.view_layer.update()
        for q, s in (('.L', 1), ('.R', -1)):
            for n_, mean, amp, lag, tw in (('arm', 8, 36, 0, 7), ('fore', -6, 13, .7, 5), ('hand', -5, 26, 1.25, 12)):
                p = arm.pose.bones[n_ + q]; h = p.head.copy(); R = Matrix.Rotation(math.radians(s * (mean + amp * cos(ph_ - lag))), 4, 'X') @ Matrix.Rotation(math.radians(-tw * sin(ph_ - lag)), 4, 'Y'); p.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ p.matrix; bpy.context.view_layer.update()
        for b in arm.pose.bones: b.rotation_mode = 'QUATERNION'; b.keyframe_insert('rotation_quaternion', frame=fr + 1); b.keyframe_insert('location', frame=fr + 1)
    sc.frame_start, sc.frame_end = 1, 6; made.append(arm)
@piece('Feathers')
def f(): # five loose feathers for the burst; scatter them as instances
    fe = once_('feather', lambda: surface('Feather', picture(feather_pic()), k=.7)); fe.use_backface_culling = False; down = once_('down', lambda: flat('Down', (.62, .59, .54), .95)); down.use_backface_culling = False
    for i, (l, w, b, m) in enumerate(((24, 4.2, .12, fe), (15, 3.4, .25, fe), (9, 3., .3, fe), (6, 3.4, .4, down), (4, 2.8, .5, down))): plume((-l / 2, 0, 0), (1, 0, 0), (0, 0, 1), l, w, m, b); o = part(f'Feather{i + 1}', sharp=180); o.location = (0, i * .08, 0)

if __name__ == '__main__': run_film()
