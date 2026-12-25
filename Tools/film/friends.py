"""Ali, Nigar and Rauf, dressed and posed: friend('ali', pose, mood) puts one of them in the scene, standing at the origin and looking to -y."""
from person import *
LOOK = {
    'ali': (dict(Race_MiddleEastern=.8, Neck_Girth=.2, Eyes_EyeBagSize=.35, Mouth_Lips_Height=-.35, Eyes_EyelidsCrease=.5), dict(Melanin=.21, Age=1.05)),
    'nigar': (dict(Body_FemaleNew=1., Race_MiddleEastern=.15, Jaw_Mandible=-.9, Nose_NoseHeight=-.3, Neck_Girth=.35, Eyes_EyelidsCrease=.4), dict(Melanin=.12, Estrogen=1., Age=.75)),
    'rauf': (dict(Race_Whiteman=.35, Race_MiddleEastern=.35, Body_ReomFat=.35, Jaw_Mandible=1.2, Cheeks_Zygomatic_Bone=.8, Nose_NoseHeight=-.6, Neck_Girth=.9, Eyes_EyeBagSize=.4, Eyes_EyelidsCrease=.5, Mouth_Lips_Height=-.6), dict(Melanin=.14, Age=1.05)),
}
HEIGHT = {'ali': 1.0, 'nigar': .955, 'rauf': 1.03}
def grid(c, x, z, out, nx=12, nz=12, side=-1):
    """Rows of points on the draped cloth over a rectangle of the resting front: straight edges, whatever the folds."""
    X, Z = np.linspace(*x, nx), np.linspace(*z, nz); rows = []
    for k in Z: p, n = c.at(c.front(X, np.full(nx, k), side)); rows.append(p + n * out)
    R = np.array(rows)
    for _ in range(2): R[1:-1] = R[1:-1] * .5 + (R[:-2] + R[2:]) * .25; R[:, 1:-1] = R[:, 1:-1] * .5 + (R[:, :-2] + R[:, 2:]) * .25
    return [*R]
def pocket(c, x, z0, z1, w, look, flap=.034, out=.0025):
    bulge = np.sin(np.linspace(0, np.pi, 12)) ** .6; r = grid(c, (x - w / 2, x + w / 2), (z0, z1), out); n = grid(c, (x - w / 2, x + w / 2), (z0, z1), out + .004); r = [a + (b - a) * np.outer(np.full(12, bulge[i]), np.ones(3)) * bulge[:, None] for i, (a, b) in enumerate(zip(r, n))]; sheet('Pocket', r, look, .0016, 1, False)
    if flap: sheet('Flap', grid(c, (x - w / 2 - .003, x + w / 2 + .003), (z1 - flap, z1 + .006), out + .005, 12, 5), look, .002, 1, False)
def cuff(e, way, look, long=.045, tight=.86, rows=9, out=.001):
    """A knitted band that goes on from the edge `e` along `way`, pulled in."""
    mid = e.mean(0); R = []
    for i in range(rows): t = i / (rows - 1); s = 1 + (tight - 1) * min(1, t * 2.2) + .02 * math.sin(t * 9); R.append(mid + (e - mid) * s * (1 + out) + way * (long * t - .004))
    return sheet('Cuff', R, look, .0024, 1)
def pick(c, R, where, r=.12): return next((k for k in sorted(R, key=lambda k: np.linalg.norm(c.rest[k].mean(0) - where)) if np.linalg.norm(c.rest[k].mean(0) - where) < r), None)
def suit(name, o, co, W, a, kind, pal, frames=(26, 12)):
    """The clothes of one friend: a jacket, a hoodie or a flight suit, and what is sewn on them."""
    B = a.data.bones; HEAD = W['spine.004'] + W['spine.005'] * 2 + W['spine.006'] * 3; neck = np.array(B['spine.004'].head_local); chest = lambda z: neck[2] - z; low = {'suit': .10}.get(kind, neck[2] - pal.get('long', .47)); V = lambda *v: Vector(v)
    pl = [(V(0, neck[1] - .03, neck[2] + .012), V(0, -.42, 1).normalized(), lambda v: abs(v.x) < .13 and v.z > neck[2] - .1)]
    if kind != 'suit': pl.append((V(0, 0, low), V(0, 0, -1), lambda v: abs(v.x) < .27))
    ends = {}
    for s, k in (('L', 1), ('R', -1)):
        f = B['forearm.' + s]; d = (f.tail_local - f.head_local).normalized(); at_ = f.tail_local - d * .030; ends[s] = (np.array(at_), np.array(d)); pl.append((at_.copy(), d, lambda v, t=f.tail_local.copy(): (v - t).length < .095 + .04))
        if kind == 'suit': h = B['shin.' + s].tail_local; pl.append((V(0, 0, h.z + .05), V(0, 0, -1), lambda v: v.z < .3))
    hands = W['hand.L'] + W['hand.R']; feet = W['foot.L'] + W['foot.R'] + W['toe.L'] + W['toe.R']; keep = lambda p, w: (hands < .97) & (HEAD < 2.4) & (feet < .9) & (p[:, 2] > low - .08); g = garment(name + '_cloth', o, co, W, (3, 4, 5, 6), keep, {'hoodie': .021, 'suit': .015}.get(kind, pal.get('ease', .016)), {'hoodie': 45, 'suit': 40}.get(kind, 26), 2, pl); islands(g)
    def hold(p): return np.maximum(np.maximum(*[np.clip((.03 - abs((p - q) @ d)) / .02, 0, 1) * (np.linalg.norm(p - q, axis=1) < .08) for q, d in ends.values()]) * .35, 0 if kind == 'suit' else np.clip((low + .03 - p[:, 2]) / .02, 0, 1) * (abs(p[:, 0]) < .25) * .25)
    drape(g, o, co, W, a, hold, *frames, grow_=pal.get('grow', .03), bend=pal.get('bend', .4), leash=pal.get('leash', .032), wind=pal.get('wind')); c = Cloth(g, a); g.data.attributes.new('restn', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', c.nr.astype('f').ravel()); g.data.materials.clear(); g.data.materials.append(pal['main']); R = rims(g); M = {b.name: np.array(a.pose.bones[b.name].matrix @ b.matrix_local.inverted())[:3, :3] for b in B}
    for s in 'LR': k = pick(c, R, ends[s][0]); cuff(ring(c.p[k], 72), M['forearm.' + s] @ ends[s][1], pal['rib'], .050, pal.get('tight', .70))
    n = pick(c, R, neck + [0, 0, .02], .2); e = ring(c.p[n], 96); raw = e; e0 = e.mean(0); e = e0 + (e - e0) * ([.80, .86, 1] if kind == 'hoodie' else [.90, .92, 1]); mid = e.mean(0); out = unit((e - mid) * [1, 1, .0]); up = M['spine.004'] @ np.array([0, -.12, 1.]); up /= np.linalg.norm(up); way = np.arctan2(e[:, 0] - mid[0], -(e[:, 1] - mid[1])); i0 = int(np.argmin(abs(way))); roll = lambda r, cut: np.roll(r, -i0 - cut, 0)[:len(r) - 2 * cut + 1]; z0 = low + .004
    if kind != 'suit': h = pick(c, R, np.array([0, neck[1], low]), .2); cuff(ring(c.p[h], 160), np.array([0, 0, -1.]), pal['rib'], .055, pal.get('hem', .965))
    if kind == 'jacket':
        prof = ((-.004, 0, 1), (.014, -.004, 1), (.030, -.009, 1), (.041, -.010, 1), (.046, -.004, 1), (.040, .004, 1), (.018, .011, 1), (-.002, .017, 1), (-.012, .019, 1)); sheet('Collar', [roll(raw - up * .006, 2)] + [roll(e + up * u + out * v, 2) for u, v, _ in prof], pal['main'], .0022, 2, False)
        slider(zipper(c, z0, neck[2] + .006, 0., pal['rib'], pal['metal'])[2], pal['metal'])
        for x in (-.078, .078): pocket(c, x, neck[2] - .235, neck[2] - .115, .092, pal['main'])
        shirt(o, co, W, a, pal['under'], HEAD, neck)
        if pal.get('back'):   # seen from behind: the seam of the yoke over the shoulder blades and the one down the middle, each a thin welt with its thread
            for name_, q in (('Yoke', [(x, neck[2] - .135 + .7 * x * x) for x in np.linspace(-.165, .165, 60)]), ('Spine', [(0, z) for z in np.linspace(neck[2] - .140, low + .02, 60)])):
                q = np.array(q); p, n_ = c.at(c.front(q[:, 0], q[:, 1], 1)); p, n_ = np.array(p), np.array(n_)
                for _ in range(3): p[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
                cord(name_, p + n_ * .0002, .0021, pal['main'])
    if kind == 'suit':
        prof = ((-.004, 0), (.010, -.003), (.024, -.005), (.036, -.003), (.040, .003)); sheet('Collar', [roll(raw - up * .006, 1)] + [roll(e + up * u + out * v, 1) for u, v in prof], pal['main'], .0024, 2, False); z_ = zipper(c, .98, neck[2] + .006, 0., pal['band'], pal['metal'])[2]; placket(z_, pal['main']); slider(z_, pal['metal'])
        for x in (-.075, .075): pocket(c, x, neck[2] - .20, neck[2] - .115, .080, pal['main'], .026)
        shirt(o, co, W, a, pal['under'], HEAD, neck, 'suit')
    if kind == 'hoodie':
        wide = np.clip(np.cos(way) * -.5 + .5, 0, 1)[:, None] ** 1.2; back = np.array([0, 1., 0]); prof = ((-.006, .0, 0), (.012, .002, .03), (.022, .006, .10), (.026, .014, .22), (.020, .028, .42), (.004, .056, .66), (-.040, .056, .85), (-.075, .040, .95), (-.088, .015, .90), (-.070, -.004, .8)); rng = np.random.default_rng(5); wob = lambda k: (np.sin(way * 3 + k * .7) * .004 + np.sin(way * 7 - k) * .002)[:, None] * wide
        sheet('Hood', [raw - up * .008] + [e + up * (u * (.55 + .45 * wide) if u < 0 else u * (.75 + .5 * wide)) + out * (v * (.45 + .9 * wide) + wob(k)) + back * w * .055 * wide for k, (u, v, w) in enumerate(prof)], pal['main'], .004, 2)
        w = .125; sheet('Kangaroo', grid(c, (-w, w), (low + .012, low + .165), .004, 28, 14), pal['main'], .003, 1, False)
        for x in (-1, 1):
            i = int(np.argmin(abs(way - x * .42))); p = e[i] + up * .008 + out[i] * .012; L = np.linspace(0, 1, 30); q, nn = c.at(c.front(np.full(30, x * .035), neck[2] - .055 - L * (.19 + .02 * x))); T = np.array(q + nn * .006); T[:6] = p + (T[6] - p) * np.linspace(0, 1, 7)[:6, None]; cord('Cord', T, .0024, pal['cord'])
    s = g.modifiers.new('Fine', 'SUBSURF'); s.levels = s.render_levels = 1; return g, c
def legs(name, o, co, W, a, pal, who, frames):
    """Trousers (not for the flight suit) and laced boots."""
    B = a.data.bones; feet = W['foot.L'] + W['foot.R'] + W['toe.L'] + W['toe.R']; hip = B['thigh.L'].head_local.z; hands = sum(v for k, v in W.items() if k[:2] == 'f_' or k[:4] in ('hand', 'palm', 'thum', 'fore', 'uppe')); an = B['shin.L'].tail_local.z; top = B['spine.004'].head_local.z - pal.get('waist', .478)
    if who != 'nigar':
        g = garment(name + '_trousers', o, co, W, (4, 5, 6), lambda p, w: (p[:, 2] < hip + .16) & (feet < .97) & (hands < .02), pal.get('legroom', .011), 14, 2, [(Vector((0, 0, top)), Vector((0, 0, 1)), lambda v: v.z > hip), (Vector((0, 0, an + .035)), Vector((0, 0, -1)), lambda v: v.z < .3)], mend=lambda q: abs(q[0]) < .06 and abs(q[2] - hip) < .14); islands(g); drape(g, o, co, W, a, lambda p: np.clip((p[:, 2] - top + .04) / .03, 0, 1), *frames, grow_=pal.get('leggrow', .035), bend=pal.get('legbend', .5), leash=pal.get('legleash', pal.get('leash', .028)), wind=pal.get('legwind', pal.get('wind'))); c = Cloth(g, a); g.data.attributes.new('restn', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', c.nr.astype('f').ravel()); g.data.materials.clear(); g.data.materials.append(pal['legs']); q = g.modifiers.new('Fine', 'SUBSURF'); q.levels = q.render_levels = 1
    from scipy.spatial import ConvexHull
    b = [x.name for x in B]; M = matrices(a, b, sum(frames)); lo = co[:, 2].min(); wb = weights(co, W, b)
    for s, n in ((1, 'L'), (-1, 'R')):
        k = (co[:, 0] * s > 0) & (co[:, 2] < an + .20); q, w = co[k], wb[k]; T = M[b.index('foot.' + n)]; T2 = M[b.index('shin.' + n)]; rows = []; mid0 = None
        for z in np.r_[np.linspace(lo + .006, an, 13), an + .035, an + .07, an + .105, an + .125]:
            d = .011 if z < an else .016; u = q[abs(q[:, 2] - z) < d][:, :2]; h = u[ConvexHull(u).vertices]; e = ring(np.c_[h, np.zeros(len(h))], 72)[:, :2]; m = (e.max(0) + e.min(0)) / 2; ang = np.arctan2(e[:, 0] - m[0], -(e[:, 1] - m[1])); e = np.roll(e, -int(np.argmin(abs(ang))), 0); e = e if (e[5] - e[0])[0] * (m - e[0])[1] - (e[5] - e[0])[1] * (m - e[0])[0] > 0 else np.roll(e[::-1], 1, 0); g_ = .009 if z < an else .012; rows.append(np.c_[m + (e - m) * (1 + g_ / np.linalg.norm(e - m, axis=1, keepdims=True)), np.full(72, z + (.012 if z < lo + .05 else 0))])
        for _ in range(3): rows = [rows[0]] + [(rows[i - 1] + 2 * rows[i] + rows[i + 1]) / 4 for i in range(1, len(rows) - 1)] + [rows[-1]]
        out = [];
        for r in rows: f = np.clip((r[:, 2:] - an + .02) / .07, 0, 1); out.append((r @ T[:3, :3].T + T[:3, 3]) * (1 - f) + (r @ T2[:3, :3].T + T2[:3, 3]) * f)
        sheet('Boot', out, pal['boot'], .003, 1); lace = simple_lace()
        for i in range(4, 13): r = out[i]; p = np.stack([r[-6] + (r[6] - r[-6]) * t + (r[0] - (r[6] + r[-6]) / 2) * 1.10 * math.sin(t * math.pi) for t in np.linspace(0, 1, 10)]); cord('Lace', p, .0020, lace)
        e = rows[1][:, :2]; m = e.mean(0); R = [np.c_[m + (e - m) * k_, np.full(72, lo + z) + .012 * np.clip((m[1] - .06 - e[:, 1]) / .10, 0, 1) ** 2] for k_, z in ((.0, -.012), (.98, -.014), (1.05, -.011), (1.06, .004), (1.05, .016), (1.0, .018))]; sheet('Sole', [r @ T[:3, :3].T + T[:3, 3] for r in R], pal['sole'], 0, 1)
def simple_lace(): m = plain_dark(); m.name = 'Lace'; return m
def shirt(o, co, W, a, look, HEAD, neck, name_=''):
    """What shows at the open collar."""
    pl = [(Vector((0, neck[1] - .03, neck[2] + .026)), Vector((0, -.35, 1)).normalized(), lambda v: abs(v.x) < .13)]; g = garment('Shirt', o, co, W, (3, 4), lambda p, w: (HEAD < 2.6) & (p[:, 2] > neck[2] - {'suit': .022, 'hood': .10}.get(name_, .055)) & (abs(p[:, 0]) < {'suit': .066, 'hood': .150}.get(name_, .085)), .003, 3, 2, pl); islands(g); p = np.empty(len(g.data.vertices) * 3, 'f'); g.data.vertices.foreach_get('co', p); b = [x.name for x in a.data.bones]; x = skinned(p.reshape(-1, 3), groups(g, b), matrices(a, b, bpy.context.scene.frame_current)); g.data.vertices.foreach_set('co', x.astype('f').ravel()); g.data.materials.clear(); finish_on(g, look); return g
def finish_on(g, look): g.data.materials.append(look); s = g.modifiers.new('Thick', 'SOLIDIFY'); s.thickness = .0018; s.offset = 1
def cord(name, p, r, look): c = D.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 3; s = c.splines.new('POLY'); s.points.add(len(p) - 1); s.points.foreach_set('co', np.c_[p, np.ones(len(p))].astype('f').ravel()); o = D.objects.new(name, c); bpy.context.scene.collection.objects.link(o); c.materials.append(look); return o
def islands(g):
    """Only the largest piece is the garment: snippets round the thumbs go."""
    from scipy.sparse.csgraph import connected_components
    import bmesh
    n, l = connected_components(graph([tuple(p.vertices) for p in g.data.polygons], len(g.data.vertices)), False); big = np.bincount(l).argmax()
    if n > 1: b = bmesh.new(); b.from_mesh(g.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[int(i)] for i in np.where(l != big)[0]], context='VERTS'); b.to_mesh(g.data); b.free()
def laid(path, normal, on, reach=.012):
    """The path let down along its normals on to the finished cloth `on`; where it misses the cloth it is left out."""
    from mathutils.bvhtree import BVHTree
    t = BVHTree.FromObject(on, bpy.context.evaluated_depsgraph_get()); P, N = [], []
    for p, n in zip(path, normal):
        n = Vector(n).normalized(); hit, m, _, _ = t.ray_cast(Vector(p) + n * reach, -n, reach * 2)
        if hit is not None: P.append(hit[:]); N.append((m if m.dot(n) > 0 else -m)[:])
    return np.array(P), np.array(N)
def stitches(name, path, normal, look, step=.0038, long=.0030, r=.00030, on=None):
    """A row of thread along a path on the cloth: each stitch a small spindle, half of it pressed into the cloth, its ends gone down into it."""
    path, normal = laid(path, normal, on) if on else (np.asarray(path, float), np.asarray(normal, float)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; at = lambda q, u: np.array([np.interp(u, l, q[:, k]) for k in range(3)]); V_, F_ = [], []
    for u in np.arange(step / 2, l[-1] - long, step):
        a, b = at(path, u), at(path, u + long); d = (b - a) / max(1e-9, np.linalg.norm(b - a)); n = at(normal, u); n = n - d * (n @ d); n /= np.linalg.norm(n); side = np.cross(d, n); o = len(V_)
        for t, k in ((0, .35), (.22, .9), (.5, 1.), (.78, .9), (1, .35)): c = a + (b - a) * t + n * r * (1.0 * math.sin(math.pi * t) - .85); V_ += [c + (side * math.cos(q) + n * math.sin(q)) * r * k for q in np.arange(6) * math.pi / 3]
        F_ += [(o + i * 6 + j, o + i * 6 + (j + 1) % 6, o + i * 6 + 6 + (j + 1) % 6, o + i * 6 + 6 + j) for i in range(4) for j in range(6)]
    m = D.meshes.new(name); m.from_pydata([tuple(v) for v in V_], [], F_); m.shade_smooth(); m.materials.append(look); o = D.objects.new(name, m); bpy.context.scene.collection.objects.link(o); return o
def cap(sk, look, brim):
    """A worn peaked cap: six panels sewn with two rows of thread at every seam, eyelets, a covered button, a hem, a stitched peak with a rubbed edge. The front stands up, the back has gone soft."""
    p, n = sk[0], sk[1]; top = p[:, 2].max(); mid = np.array([0, .062, 0]); from_ = top - .072; A, T = 360, 34; ang = np.linspace(0, 2 * np.pi, A, endpoint=False); bpy.context.view_layer.update(); rng = np.random.default_rng(12); thread = simple_thread('CapThread', (.040, .072, .160)); pale = simple_thread('CapRub', (.105, .130, .190))
    k = p[(abs(p[:, 2] - from_) < .012)]; rx, ry0, ry1 = abs(k[:, 0]).max() + .006, k[:, 1].min() - .006, k[:, 1].max() + .009; mid[1] = (ry0 + ry1) / 2; ry = (ry1 - ry0) / 2
    waves = [(rng.integers(2, 9), rng.uniform(2, 7), rng.uniform(0, 6.283), rng.uniform(.4, 1.)) for _ in range(12)]; back = np.clip((-np.cos(ang) + .35) / 1.1, 0, 1); near = abs(((ang / (np.pi / 3) + .5) % 1) - .5) * (np.pi / 3); L = []
    for t in np.r_[0, .012, .03, np.linspace(.055, 1, T - 3)]:
        h = from_ - .016 + (top + .006 - from_ + .016) * np.sin(t * 1.5708); s = max(.012, np.cos(t * 1.5708) ** .60); arc = near * rx * s; w = sum(a * np.cos(m * ang + q + v * t * 3) for m, v, q, a in waves) / 4.5; soft_ = (.0004 + .0030 * back) * np.sin(np.pi * min(1, t * 1.15)) ** .8
        out = w * soft_ - .0011 * np.exp(-(arc / .0011) ** 2) * (t > .02) + .0009 * np.exp(-((arc - .0050) / .0032) ** 2) + .0005 * np.exp(-((arc - .0045) / .003) ** 2) * np.sin(t * 95 + 5 * w) + (.0012 if t <= .03 else 0)
        L.append(np.c_[np.sin(ang) * (rx * s + out), mid[1] - np.cos(ang) * (ry * s + out), np.full(A, h) + .010 * np.cos(ang) * (1 - t) * .8 - .0035 * back * t * (1 - t) * 4 + w * soft_ * .6])
    c = sheet('Cap', L, look, .0016, 1); bpy.context.view_layer.update(); R = np.array(L); C = np.array([0, mid[1], from_ - .01]); lift = .0019; H = [c]
    def on(i, a): q = (a % (2 * np.pi)) / (2 * np.pi) * A; a0 = int(q) % A; return R[i, a0] * (1 - q % 1) + R[i, (a0 + 1) % A] * (q % 1)
    def face(q): v = q - C; v = v / np.array([rx, ry, .085]) ** 2; return v / np.linalg.norm(v, axis=-1, keepdims=True)
    for j in range(6):
        for side in (-1, 1): q = np.array([on(i, j * np.pi / 3 + side * .0052 / max(.02, rx * max(.012, np.cos(i_t * 1.5708) ** .60))) for i, i_t in enumerate(np.r_[0, .012, .03, np.linspace(.055, 1, T - 3)]) if .03 <= i_t < .93]); H.append(stitches('CapStitch', q, face(q), thread, on=c))
        e = on(int(T * .56), (j + .5) * np.pi / 3); f = face(e); u = np.cross(f, (0, 0, 1)); u /= np.linalg.norm(u); v = np.cross(f, u); a = np.linspace(0, 2 * np.pi, 21)[:-1]; ring_ = lambda r, z: e + f * (lift + z) + (np.outer(np.cos(a), u) + np.outer(np.sin(a), v)) * r; H.append(sheet('Eyelet', [ring_(r, z) for r, z in ((.0046, -.0008), (.0043, .0004), (.0036, .0009), (.0027, .0005), (.0022, -.0006))], thread, 0, 1)); H.append(sheet('EyeletHole', [ring_(r, -.0001) for r in (.0026, .0002)], plain_dark(), 0, 0))
    for i in (4, 6): q = np.concatenate([R[i], R[i][:1]]); H.append(stitches('CapStitch', q, face(q), thread, on=c))
    a2 = np.linspace(-1.02, 1.02, 90); half = np.sqrt(np.maximum(0, 1 - (a2 / 1.022) ** 2)); e = np.c_[np.sin(a2) * rx * 1.005, mid[1] - np.cos(a2) * ry * 1.005, np.full(90, from_ - .012)]; rows = [(e - [0, mid[1], 0]) * [.975, .975, 1] + [0, mid[1], .022], (e - [0, mid[1], 0]) * [.99, .99, 1] + [0, mid[1], .012]]   # the peak is sewn up inside the band
    brow = lambda t: e + np.c_[np.sin(a2) * .010 * t, -.070 * half * t, -.0150 * (abs(a2) / 1.02) ** 2 * half * (.4 + t) * 1.6 - .008 * t * t + .008 + .0006 * np.sin(a2 * 7 + 2 * t) * t]
    for t in np.linspace(0, 1, 16): rows.append(brow(t))
    peak = sheet('Peak', rows, brim, .0026, 1, False); H.append(peak); bpy.context.view_layer.update(); up = np.tile([0, -.12, 1.], (90, 1))
    for t in (.16, .33, .50, .67, .84): k_ = 7 + int(12 * t); q = brow(t); H += [stitches('CapStitch', q[k_:-k_], sg * up[k_:-k_], thread, on=peak) for sg in (1, -1)]   # they end before they meet at the corner of the peak
    q = brow(1.) + [0, 0, .0013]; a = np.linspace(0, 2 * np.pi, 13)[:-1]; thin_ = [.04 + .96 * math.sin(min(1, i / 16, (89 - i) / 16) * math.pi / 2) for i in range(90)]; tube = [q[i] + [0, .002 * (1 - thin_[i]), -.0013 * (1 - thin_[i])] + (np.outer(np.cos(a), [0, -1, 0]) * .0019 + np.outer(np.sin(a), [0, 0, 1]) * .0023) * thin_[i] for i in range(90)]   # the edging runs out to nothing where the peak goes under the band; H.append(sheet('PeakEdge', tube, pale, 0, 0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.0078, segments=48, ring_count=24, location=(0, mid[1], top + .0085)); u = bpy.context.object; u.name = 'CapButton'; u.scale.z = .42; u.data.materials.append(look); [r.data.foreach_set('vector', [x for v in u.data.vertices for x in v.co]) for r in (u.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'),)]; u.data.shade_smooth(); return H + [u]
def simple_thread(name, rgb): m = D.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = .7; b.inputs['Sheen Weight'].default_value = .08; return m
def mood(co, m):
    for k, v in m.items(): morph(co, k, v, 'L3')
_pal = {}
CAST = {}   # who -> everything act.py needs to make the still move
def boot_look(who): m = cloth_look('Boot' + who, 'cotton_jersey', {'ali': (.055, .032, .018), 'nigar': (.028, .022, .020), 'rauf': (.040, .034, .030)}[who], .10, .9, .5, rough=-.35, sheen=0); return m
def plain_dark(): m = D.materials.new('Band'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.02, .02, .025, 1); b.inputs['Roughness'].default_value = .8; return m
def palette(who):
    if who in _pal: return _pal[who]
    C = cloth_look; tape = C('Tape', 'hessian_230', (.02, .02, .016), .06); brass = metal('Brass'); under = C('Under' + who, 'cotton_jersey', {'ali': (.10, .10, .10), 'nigar': (.45, .43, .38), 'rauf': (.3, .3, .3)}[who], .15, .8, .15)
    if who == 'ali': p = dict(main=C('Olive', 'stretch_poplin', (.085, .090, .045), .30, 1.3, .45, seams=True), rib=C('RibA', 'ribbed_corduroy', (.030, .032, .022), .10, 1.4, .2, turn=True))
    if who == 'nigar': p = dict(main=C('Orange', 'terlenka', (.52, .125, .022), .27, 1.2, .4, seams=True), rib=C('RibN', 'terlenka', (.42, .10, .02), .27, 1.2, .3), band=C('ZipBand', 'hessian_230', (.03, .028, .024), .06), tight=.62, grow=.035)
    if who == 'rauf': p = dict(main=C('Blue', 'jogging_melange', (.035, .075, .165), .27, 1.5, .35, seams=True, creased=.6), rib=C('RibR', 'ribbed_corduroy', (.030, .062, .135), .09, 1.2, .2, turn=True), cord=C('CordR', 'hessian_230', (.5, .5, .46), .05), cap=C('CapR', 'stretch_poplin', (.030, .057, .132), .22, 1.7, .5, creased=.5), grow=.045, bend=.6, leash=.036, tight=.62)
    p.update(legs=C('Legs' + who, 'denim_fabric', (.055, .060, .072) if who == 'ali' else (.10, .085, .062), .22, 1.2, .35, creased=.35), boot=boot_look(who), sole=C('Sole' + who, 'hessian_230', (.016, .015, .014), .1, 1., .2), tape=tape, metal=brass, under=under); _pal[who] = p; return p
WIND = {}    # who -> the way the air pulls the hair, in the body's own axes
MESSY = {}   # who -> 0..1: the wind, a fall and wet ground got into the hair
def head_hair(who, o, co, sk, rng):
    H = []; dark = hair_look(who + 'Hair', {'ali': .93, 'nigar': .89, 'rauf': .88}[who])
    H.append(fuzz(sk, rng))
    if who == 'ali':
        # cropped sides, a longer top pushed up and over to one side with the fingers: no fringe that sticks out
        r, n, u = sow(sk, scalp(1.779), 85000, rng); top = np.clip((r[:, 2] - 1.755) / .045, 0, 1); front_ = np.clip((.050 - r[:, 1]) / .09, 0, 1); L = (.011 + .036 * top ** 1.3 * (.72 + .28 * front_)) * (.62 + .60 * rng.random(len(r))); L *= .45 + .55 * np.clip((r[:, 2] - 1.777 + .06 * np.clip(r[:, 1] + .02, 0, 1) * 10) / .014, 0, 1)
        wild = MESSY.get(who, 0); blow = np.array(WIND.get(who, (0, 0, 0))); L = L * (1 + .45 * wild * rng.random(len(r))) + .008 * wild * front_ * rng.random(len(r))
        def comb(p): t = np.clip((p[:, 2] - 1.765) / .04, 0, 1)[:, None]; swirl = (.35 + .9 * wild) * np.sin(p[:, :1] * 95 + p[:, 1:2] * 60); return unit(np.c_[.70 + swirl, .28 + 0 * swirl, .42 - 0 * swirl] * t + np.c_[p[:, :1] * 1.5, .55 + 0 * t, -.85 + 0 * t] * (1 - t) + blow)
        H.append(strands('hair', grow(sk, r, n, L, comb, 12, .74, .62, .30, rng, .24 + .22 * wild, (46 + int(50 * wild), .82)), .000042, dark))
        r, n, u = sow(sk, 'beard', 17000, rng); H.append(strands('beard', grow(sk, r, n, .0045 * (.5 + rng.random(len(r))), lambda p: np.tile([0, -.3, -1.], (len(p), 1)), 5, .6, .4, .4, rng, .15), .000038, dark)); H += [brows(o, sk, dark, rng, 560, .0055, .005), lashes(o, sk, dark, .0065, rng)]
    if who == 'rauf':
        r, n, u = sow(sk, scalp(1.785), 30000, rng); p_ = sk[0]; z_ = p_[:, 2].max() - .072; b_ = p_[abs(p_[:, 2] - z_) < .012][:, 1]; free = r[:, 2] < z_ - .013 + .008 * np.clip(((b_.min() + b_.max()) / 2 - r[:, 1]) / ((b_.max() - b_.min()) / 2), -1, 1); r, n = r[free], n[free]   # no hair under the cap: it would come through the cloth
        L = (.0085 - .0035 * np.clip((r[:, 1] - .06) / .08, 0, 1)) * (.7 + .5 * rng.random(len(r))); H.append(strands('hair', grow(sk, r, n, L, lambda p: np.tile([0, .5, -1.], (len(p), 1)), 8, .75, .3, .3, rng, .08, (70, .5)), .000042, dark))
        r, n, u = sow(sk, 'beard', 9000, rng); k = 1 + 2.2 * np.exp(-((r[:, 2] - 1.648) / .010) ** 2) * (abs(r[:, 0]) < .034) * (r[:, 1] < -.01); H.append(strands('beard', grow(sk, r, n, .0022 * k * (.6 + .7 * rng.random(len(r))), lambda p: np.c_[np.sign(p[:, 0]) * .8, 0 * p[:, 0] - .2, 0 * p[:, 0] - 1], 5, .6, .35, .3, rng, .12), .000038, dark)); H += [brows(o, sk, dark, rng, 620, .0065, .003), lashes(o, sk, dark, .0060, rng)]
    if who == 'nigar':
        tie = np.array([-.012, .170, 1.655]); r, n, u = sow(sk, scalp(1.779, .003, 1.728), 62000, rng); part = np.array([.018, 0, 0]); dist = np.linalg.norm(r - tie, axis=1); s0 = np.sign(r[:, 0] - .018 + 1e-6)[:, None]
        def comb(p, s0=s0): v = tie - p; far = np.linalg.norm(v, axis=1)[:, None]; front_ = np.clip((.10 - p[:, 1:2]) / .10, 0, 1); return unit(unit(v) + front_ * np.c_[s0[:, 0] * .75, 0 * p[:, 0] + .1, 0 * p[:, 0] - .35]) * np.minimum(1, far / .02)
        full = .0022 + .0065 * np.clip((r[:, 2] - 1.70) / .06, 0, 1) * (.25 + .75 * rng.random(len(r))); inner = np.clip((scalp(1.779, .003, 1.728)(u, r) - .30) / .60, 0, 1); inner = inner * np.clip((abs(r[:, 0] - .018) + .10 * (r[:, 1] > .085)) / .012, .15, 1); P = grow(sk, r, n, dist * 1.22, comb, 18, .60, .16, .03, rng, .055, (70, .8, inner), .0035); lift = np.sin(np.linspace(0, 1, 18) ** .8 * np.pi)[None, :, None]; P = P + unit(P - [0, .062, 1.71]) * full[:, None, None] * lift
        pick_ = rng.choice(len(P), 420, False); own = near_tree(r[pick_]).query(r)[1]; core = P[pick_][own]; P = P + (core - P) * (np.linspace(.10, .62, 18)[None, :, None] * (.5 + .5 * rng.random((len(P), 1, 1))) * inner[:, None, None]) + unit(P - [0, .062, 1.71]) * (rng.normal(0, .0017, 420)[own] * inner)[:, None, None] * lift   # a comb leaves ridges: the hairs lie together in locks
        k = len(P); a = rng.random((k, 1)) * 6.28; q = np.sqrt(rng.random((k, 1))); P = P + np.cumsum(rng.normal(0, .00062, P.shape), 1) * np.linspace(0, 1, 18)[None, :, None]; tail = [P]; L = .27 + .07 * rng.random((k, 1)); Q = np.array([tie, tie + [-.002, .034, -.004], tie + [-.008, .066, -.045], tie + [-.012, .078, -.120], tie + [-.010, .074, -.215], tie + [-.006, .066, -.320]])
        for s in range(1, 17):
            t = s / 16; e = np.clip(t * (.80 + .7 * (L - .27)), 0, .9999) * (len(Q) - 1); i = np.minimum(e.astype(int), len(Q) - 2); w = e - i; g = lambda j: Q[np.clip(j, 0, len(Q) - 1)][:, 0]; c = .5 * (2 * g(i) + (g(i + 1) - g(i - 1)) * w + (2 * g(i - 1) - 5 * g(i) + 4 * g(i + 1) - g(i + 2)) * w ** 2 + (3 * g(i) - g(i - 1) - 3 * g(i + 1) + g(i + 2)) * w ** 3); R = (.010 + .020 * np.sin(min(t * 1.6, 1) * 1.57) * (1 - .72 * t * t)) * q; tail.append((c + np.c_[np.cos(a) * R, np.sin(a) * R * .8, np.sin(a * 2) * R * .3] + np.c_[.005 * np.sin(t * 8 + a), .005 * np.cos(t * 7 + a * 2), 0 * a])[:, None])
        # the parting is a line, not a bare strip: finer hair crosses it from both sides
        r2 = np.random.default_rng(77); rp, np_, _u = sow(sk, lambda uv, p: np.exp(-((p[:, 0] - .018) / .0075) ** 2) * (p[:, 1] < .080) * np.clip((p[:, 2] - 1.768) / .006, 0, 1), 5200, r2); H.append(strands('baby', grow(sk, rp, np_, .018 + .045 * r2.random(len(rp)), lambda p: unit(np.c_[np.sign(p[:, 0] - .018 + .004 * np.sin(p[:, 1] * 410)) * .75 + .35 * np.sin(p[:, 1] * 230), .80 + 0 * p[:, 0], .05 * np.sin(p[:, 0] * 300)]), 10, .62, .22, .08, r2, .30, (12, .5), .0006), .000036, dark))
        # the short new hair along the hairline that never stays in a tie
        rb, nb, _u = sow(sk, lambda uv, p: np.exp(-((p[:, 2] - (1.777 - .055 * np.clip((p[:, 1] - .005) / .035, 0, 1) - .012 * np.clip((abs(p[:, 0]) - .035) / .02, 0, 1))) / .006) ** 2) * (p[:, 1] < .055), 3400, rng); H.append(strands('baby', grow(sk, rb, nb, .004 + .034 * rng.random(len(rb)) ** 2.2, lambda p: unit(np.c_[np.sign(p[:, 0]) * .55, .75 + 0 * p[:, 0], .10 * np.sin(p[:, 0] * 300)]), 10, .72, .35, .10, rng, .35, (3, .35), .0008), .000022, dark, .1))
        # what lies under the combed hair: short, close to the head, so that no skin shines between the locks
        ru, nu, _u = sow(sk, scalp(1.779, .003, 1.728), 52000, np.random.default_rng(91)); H.append(strands('under', grow(sk, ru, nu, .010 + .012 * np.random.default_rng(92).random(len(ru)), lambda p, s1=np.sign(ru[:, 0] - .018 + np.random.default_rng(94).normal(0, .010, len(ru)))[:, None]: comb(p, s1), 6, .5, .10, .0, np.random.default_rng(93), .05, (0, 0), .0006), .000050, dark, .15))
        H.append(strands('hair', np.concatenate(tail, 1), .000042, dark)); band = np.linspace(0, 6.283, 25); H.append(cord('Band', np.c_[tie[0] + np.cos(band) * .012, tie[1] + .006 + np.sin(band) * .009, tie[2] + np.sin(band) * .006 - .002], .0032, plain_dark())); m = 80; low = r[(r[:, 2] > 1.690) & (r[:, 2] < 1.728)]; edge = np.concatenate([(q := low[low[:, 0] * k > .05])[np.argsort(q[:, 1])[:160]] for k in (-1, 1)]); r0 = edge[rng.choice(len(edge), m, False)]; t = rng.integers(0, 4, m); W_ = rng.uniform(.055, .115, m)   # a few hairs before the ears that got loose
        H.append(strands('locks', grow(sk, r0, unit(r0 - [0, .06, 1.70]), W_, lambda p: unit(np.c_[np.sign(p[:, 0]) * .30 + .3 * np.sin(p[:, 2] * 60 + t), 0 * p[:, 0] - .06, 0 * p[:, 0] - 1.]), 18, .86, .75, .20, rng, .10, (18, .55), .005), .000030, dark, .1)); H += [brows(o, sk, dark, rng, 360, .0036, .0065), lashes(o, sk, dark, .0088, rng)]
    return H
def friend(who, pose, face=None, clothes=True, hair=True, seed=3, size='4K', gaze=(0, 0), frames=(26, 12), at=(0, 0, 0), turn_z=0, hands=None, grip=None, wear=None, below=False):
    """`pose`: turn() arguments; `face`: ARKit-like expressions 0..1; `gaze`: degrees right and up. Returns an empty that carries everything."""
    S = bpy.context.scene; before = set(D.objects); rng = np.random.default_rng(seed); shape, skin = LOOK[who]; o, co = body(who, shape, skin, size); base = co.copy(); a, W = rig(o, co); mood(co, face or {}); eyes(co, o, gaze); o.data.vertices.foreach_set('co', co.astype('f').ravel()); o.data.update()
    turn(a, 1, **{k: (0, 0, 0) for k in pose}); turn(a, frames[0], **pose); a.pose.bones['spine.005'].location.y = {'nigar': -.013, 'ali': -.004}.get(who, 0); place = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn_z), 4, 'Z') @ Matrix.Diagonal([HEIGHT[who]] * 3 + [1]); reach(a, place, hands or {}, frames[0]); fists(a, grip or {}, frames[0]); S.frame_set(1); o.modifiers['Bones'].show_viewport = False; sk = skin_mesh(o); H = head_hair(who, o, co, sk, rng) if hair else []; H += cap(sk, palette(who)['cap'], palette(who)['cap']) if who == 'rauf' else []
    if clothes: worn = suit(who, o, base, W, a, {'ali': 'jacket', 'nigar': 'suit', 'rauf': 'hoodie'}[who], palette(who), frames); wear and wear(who, worn[1], a); below and legs(who, o, base, W, a, palette(who), who, frames)
    S.frame_set(sum(frames)); o.modifiers['Bones'].show_viewport = True; bpy.context.view_layer.update(); b = a.pose.bones['spine.006']; M = b.matrix @ b.bone.matrix_local.inverted()
    for h in H: h.matrix_world = M @ h.matrix_world
    if clothes: hide_under(o, W, who)
    e = D.objects.new(who, None); S.collection.objects.link(e); e.matrix_world = place
    for x in set(D.objects) - before - {e}:
        if x.parent is None: x.parent = e
    e['bones'] = a.name; e['body'] = o.name; CAST[who] = dict(e=e, pose=pose, face=face, gaze=gaze, hands=hands, still=sum(frames), place=place.copy()); return e
def eyes(co, o, gaze):
    me = o.data; parts = [set(), set()]
    for p in me.polygons:
        if p.material_index in (0, 1, 2):
            for v in p.vertices: parts[0 if co[v][0] > 0 else 1].add(v)
    for s in parts:
        i = np.array(sorted(s)); c = (co[i].min(0) + co[i].max(0)) / 2; ax, az = math.radians(-gaze[1]), math.radians(gaze[0]); R = np.array(Matrix.Rotation(az, 3, 'Z') @ Matrix.Rotation(ax, 3, 'X')); r = (co[i].max(0) - co[i].min(0))[2] / 2; c = np.array([c[0], co[i][:, 1].min() + r * 1.02, c[2]]); co[i] = (co[i] - c) @ R.T + c
def hide_under(o, W, who):
    """Skin that no one can see is not drawn, so it cannot come through the cloth."""
    c = np.zeros(len(o.data.vertices)); n = sum(v for k, v in W.items() if k[:2] == 'f_' or k[:4] in ('hand', 'palm', 'thum')); h = W['spine.004'] + W['spine.005'] + W['spine.006']; c = (n < .02) & (h < .10)
    if who == 'rauf': q = np.array([v.co for v in o.data.vertices]); c &= ~((q[:, 2] > 1.40) & (abs(q[:, 0]) < .15))   # a hood stands open: the neck and the collar bones are there
    g = o.vertex_groups.new(name='under')
    for i in np.where(c)[0]: g.add([int(i)], 1., 'REPLACE')
    m = o.modifiers.new('Under', 'MASK'); m.vertex_group = 'under'; m.invert_vertex_group = True; o.modifiers.move(len(o.modifiers) - 1, 1)
def reach(a, place, hands, f):
    """hands = {'R': (wrist, fingers, back, elbow)}: where the wrist is in the world, where the fingers point, where the back of the hand looks, and a point the elbow leans to."""
    S = bpy.context.scene; inv = place.inverted(); P = a.pose.bones; r3 = inv.to_3x3().normalized()
    for s, (at_, way, back, elbow) in hands.items():
        S.frame_set(f); u, l, h = P['upper_arm.' + s], P['forearm.' + s], P['hand.' + s]; par = lambda b: b.parent.matrix @ b.parent.bone.matrix_local.inverted() @ b.bone.matrix_local; A = par(u).translation.copy(); T = inv @ Vector(at_); d = T - A; la, lb = u.length, l.length; n = min(d.length, (la + lb) * .995)
        if d.length > n + .003: print('short arm', a.name, s, round(d.length - n, 3), flush=True)
        d.normalize(); T = A + d * n; side = (inv @ Vector(elbow)) - A; side = (side - d * side.dot(d)).normalized(); c = (la * la + n * n - lb * lb) / (2 * la * n); E = A + d * la * c + side * la * math.sqrt(max(0, 1 - c * c)); y1, y2 = (E - A).normalized(), (T - E).normalized(); x = y2.cross(y1).normalized()
        def put(b, y, x_):
            x_ = (x_ - y * x_.dot(y)).normalized(); W = Matrix((x_, y, x_.cross(y))).transposed(); q = (par(b).to_3x3().normalized().inverted() @ W).to_quaternion(); b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (1, 0, 0, 0); b.keyframe_insert('rotation_quaternion', frame=1); b.rotation_quaternion = q; b.keyframe_insert('rotation_quaternion', frame=f); S.frame_set(f); bpy.context.view_layer.update()
        y = (r3 @ Vector(way)).normalized(); z = r3 @ Vector(back); z = (z - y * z.dot(y)).normalized(); xh = y.cross(z); put(u, y1, x); x2 = x - y2 * x.dot(y2); t = (xh - y2 * xh.dot(y2)); x2.normalize(); t.normalize(); half = (x2 + t); put(l, y2, half if half.length > .4 else x2); put(h, y, xh)   # the forearm shares the twist of the hand
def held(e, side):
    """What a closed hand holds: the middle of the fist and the way a bar runs through it, from the little finger to the forefinger."""
    a = D.objects[e['bones']]; bpy.context.view_layer.update(); W = e.matrix_world; P = lambda n, t=0: W @ (a.pose.bones[f'{n}.{side}'].tail if t else a.pose.bones[f'{n}.{side}'].head)
    c = sum((P(f'f_{n}.02') + P(f'f_{n}.03', 1) + P(f'f_{n}.01') * .9 for n in ('index', 'middle', 'ring', 'pinky')), Vector()) / 11.6; return c, (P('f_index.02') - P('f_pinky.02')).normalized()
def fists(a, grip, f):
    """grip = {'R': dict(index=(20, 30, 20), ..., thumb=((x, y, z), ...), spread=0)}: how far each joint is closed."""
    for s, g in grip.items():
        for n, v in g.items():
            if n == 'palm':   # degrees that draw the knuckles together, as in a hand that holds on
                for k, w in zip('1234', (1, .33, -.33, -1)): b = f'palm__0{k}_{s}'; turn(a, 1, **{b: (0, 0, 0)}); turn(a, f, **{b: (0, 0, v * w * (1 if s == 'L' else -1))})
                continue
            for j, r in enumerate(v): b = ('thumb' if n == 'thumb' else 'f_' + n) + f'__0{j + 1}_{s}'; r = (r[0] * (1 if n == 'thumb' else -1), *r[1:]) if isinstance(r, tuple) else (r if n == 'thumb' else -r, 0, 0); turn(a, 1, **{b: (0, 0, 0)}); turn(a, f, **{b: r})
RELAX = dict(index=(14, 18, 10), middle=(20, 24, 14), ring=(25, 28, 16), pinky=(30, 30, 18), thumb=(6, 8, 10))
PINCH = dict(index=(42, 38, 18), middle=(48, 44, 22), ring=(56, 52, 28), pinky=(60, 55, 30), thumb=(14, 14, 18))
