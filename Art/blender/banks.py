"""The sides of a stream: a bank the water has eaten under, with turf hanging over and roots bare; a spit of gravel; stones with moss, dark where they are wet.
  blender -b -P Art/blender/banks.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
The zero level is the water; +X looks to the middle of the stream, the piece is long along Y. Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from things import *
from island import n2
import cover
import numpy as N
pieces.clear(); WET = 6.   # so high the stones are dark
def soil(name, gain, k=.9): return once(f'bank{name}{gain}', lambda: surface('Bank_' + name, picture(ROOT / f'Art/island/surfaces/{name}_c.jpg', gain), picture(ROOT / f'Art/island/surfaces/{name}_n.jpg', data=True), None, k=k))
def wetten(o, level=WET): # what is under the line of the water gets the same surface, darker and smooth
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, level / 100), plane_no=(0, 0, 1)); low = [f for f in bm.faces if f.calc_center_median().z < level / 100]; new = []
    for m in list(o.data.materials):
        key = 'wet' + m.name
        if key not in mats:
            w = m.copy(); w.name = m.name.split('.')[0] + '_Wet'; b = w.node_tree.nodes['Principled BSDF']; n = b.inputs['Base Color'].links[0].from_node
            while n.type != 'TEX_IMAGE': n = [q for q in n.inputs if q.links][0].links[0].from_node
            im = n.image; a = N.empty(len(im.pixels), 'f'); im.pixels.foreach_get(a); a = a.reshape(-1, 4); a[:, :3] *= .60; d = bpy.data.images.new('T_' + w.name, *im.size); d.pixels.foreach_set(a.ravel()); d.pack(); n.image = d
            for l in list(b.inputs['Roughness'].links): w.node_tree.links.remove(l)
            b.inputs['Roughness'].default_value = .34; mats[key] = w
        new.append(mats[key])
    k = len(o.data.materials); [o.data.materials.append(m) for m in new]
    for f in low: f.material_index += k
    bm.to_mesh(o.data); bm.free(); return o
kept = {}
KINDS = ['low.001', 'moss rock 10.001', 'moss rock 13', 'moss rock 14.001', 'moss rock 11.001', 'moss rock 12', 'low.004']
def stone(i, at, turn, size, tilt=(0, 0)): # one of the seven scanned stones; size: how long it is, in centimetres
    if not kept or kept.get('v') != len(finished):
        kept.clear(); kept['v'] = len(finished); got = scan('rock_moss_set_02')
        for j, o in enumerate(got): kept[j] = o; middle(o, (.5, .5, .32)); o.hide_render = True
    o = twin(kept[i % (len(kept) - 1)]); o.hide_render = False; bpy.context.view_layer.objects.active = o; k = o.modifiers.new('d', 'DECIMATE'); k.ratio = min(1, max(.18, size / 110)); bpy.ops.object.modifier_apply(modifier='d'); s = size / 100 / max(o.dimensions); put(o, at, (*tilt, turn), s); return o
def clean(): [bpy.data.objects.remove(o) for k, o in kept.items() if k != 'v']; kept.clear()
def moss(objs, n, seed, tones=('grass1', 'grass2', 'sedge2', 'grass1'), low=WET + 5, patch=22.): # small leaves where a stone looks up, in patches
    r = N.random.default_rng(seed); C, D = [], []
    for o in objs:
        o.data.calc_loop_triangles(); V = N.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3) * 100; T = N.empty(len(o.data.loop_triangles) * 3, 'i'); o.data.loop_triangles.foreach_get('vertices', T); T = V[T.reshape(-1, 3)]; q = N.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = N.linalg.norm(q, axis=1) + 1e-9; q /= a[:, None]; w = a * N.clip((q[:, 2] - .35) / .35, 0, 1) * (T[:, :, 2].min(1) > low)
        if w.sum() < 1: continue
        k = r.choice(len(T), int(n * w.sum() / 2 / 5000), p=w / w.sum()); s = r.random((len(k), 2)); s = N.where(s.sum(1, keepdims=True) > 1, 1 - s, s); P = T[k, 0] + (T[k, 1] - T[k, 0]) * s[:, :1] + (T[k, 2] - T[k, 0]) * s[:, 1:]; ok = N.array([n2(p[0] / patch, p[1] / patch, seed) + .35 * n2(p[0] / 6, p[1] / 6, seed) > -.08 for p in P]); C.append(P[ok]); D.append(q[k][ok])
    C, D = N.concatenate(C), N.concatenate(D); f = cover.Field(seed); f.leaves(C - D * .1, D * .45 + r.normal(0, .5, C.shape), 1.2, .7, tones, (.45, .98), .2); f.done()

def bank(seed, long, cut, big, fine, stones): # cut: how deep the water has eaten in; big, fine: roots
    r = N.random.default_rng(seed); prof = N.array(((-165, 40), (-120, 68), (-70, 76), (-20, 78), (12, 75), (27, 68), (22, 58), (0, 50), (-1, 38), (-1, 22), (2, 6), (18, -10), (48, -28), (95, -52)), 'f'); q = N.r_[0, N.cumsum(N.hypot(*N.diff(prof, axis=0).T))]; m = 74; u = N.linspace(0, q[-1], m + 1); px, pz = (N.interp(u, q, prof[:, i]) for i in (0, 1)); k_ = N.array((1, 2, 1.)) / 4
    for _ in range(2): px[1:-1], pz[1:-1] = N.convolve(px, k_, 'valid'), N.convolve(pz, k_, 'valid')
    hollow = N.exp(-((pz - 30) / 24.) ** 2) * (u > N.interp(5, N.arange(14), q)); n = int(long / 4); lip = int(N.argmax(u > N.interp(5.4, N.arange(14), q))); V = N.zeros((n + 1, m + 1, 3))
    for i in range(n + 1):
        y = (i / n - .5) * long; e = max(0, abs(y) / (long / 2) - .62) / .38; way = 16 * n2(y / 120, seed) + 5 * n2(y / 35, seed); c = cut * (1 + .5 * n2(y / 90, seed + 3)) * (1 - e ** 2)
        for j in range(m + 1):
            top = u[j] < u[lip]; d = 7 * n2(y / 28, u[j] / 24, seed) + 2.6 * n2(y / 9, u[j] / 8, seed) + 1.0 * n2(y / 3.4, u[j] / 3.4, seed); d = d * (.45 if top else 1.); V[i, j] = (px[j] + way - hollow[j] * c - 150 * e ** 2.2 + (0 if top else d), y + (0 if top else 2 * n2(y / 9, u[j] / 9, seed + 7)), pz[j] - 16 * e ** 2 + (d if top else d * .3) + 5 * n2(y / 80, px[j] / 80, seed + 5))
    W = m + 1; P = V.reshape(-1, 3); parts_ = []
    for a, b, mat, t in ((0, lip, soil('leafy_grass', (.50, .66, .40)), 200.), (lip, m, soil('brown_mud_03', (.95, .84, .74)), 130.)):
        F = [(i * W + j, i * W + j + 1, (i + 1) * W + j + 1, (i + 1) * W + j) for i in range(n) for j in range(a, b)]; o = shape('bank', P.tolist(), F, mat, [[(P[v][1] / t, u[v % W] / t) for v in f] for f in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); parts_.append(o)
    wetten(parts_[1], WET - 2)
    at = lambda y, j: V[min(n, max(0, int(round((y / long + .5) * n)))), j]; under = lip + 3; bark = once('bankroot', lambda: ph('bark_brown_02', (1.0, .82, .66), .25)); R_ = long / 2 * .72
    def crawl(y, j, way, l, s, off, down, sides=8, z0=None): # a root feels its way along the face: turns, sinks, thins, and sends out smaller ones
        a = at(y, j); p = N.array(a) + (off, 0, 0); pts = [p - (10, way * 3, -2), p]; step = 6. if s > .8 else 4.; h = r.normal(0, .25) + down; n_ = int(l / step)
        for i_ in range(n_):
            h += r.normal(0, .38) + (down - h) * .18; y += way * cos(h) * step; z = pts[-1][2] - sin(h) * step; c = V[min(n, max(0, int(round((y / long + .5) * n)))), under:]; k = int(N.argmin(abs(c[:, 2] - z))); x = c[k, 0] + off * (1 - .9 * i_ / n_) + 1.2 * n2(i_ * .5, s * 9, y); pts.append(N.array((.4 * pts[-1][0] + .6 * x, y, z)))
            if s > .55 and r.random() < .34: b = pts[-1]; q_ = r.choice((-1, 1)); m_ = r.integers(3, 8); w = N.cumsum(r.normal(0, 1.3, (m_, 3)), 0); e_ = N.arange(m_)[:, None]; pipe([Vector(v) for v in b + w + e_ * N.array((.5, q_ * 1.8, -3.0))], lambda t, s_=s * r.uniform(.2, .4): s_ * (1 - .75 * t), bark, 5, (1, 14))
        pts.append(pts[-1] - (6, 0, 1)); pipe([Vector(v) for v in pts], lambda t: s * (1 - .78 * t), bark, sides, (1, 24), lumps=.16)
    for _ in range(big): crawl(r.uniform(-R_, R_), under + int(r.integers(-1, 5)), r.choice((-1, 1)), r.uniform(60, 150), r.uniform(1.2, 2.8), r.uniform(1.5, 5), r.uniform(.05, .5))
    for _ in range(big * 3): crawl(r.uniform(-R_, R_), under + int(r.integers(-2, 9)), r.choice((-1, 1)), r.uniform(25, 60), r.uniform(.35, .8), r.uniform(.5, 4), r.uniform(.3, 1.2), 6)
    for _ in range(fine): # threads that hang free from the turf
        y = r.uniform(-R_, R_); a = at(y, lip + r.integers(0, 6)); l = r.uniform(9, 34) * (1.35 if r.random() < .2 else 1); m_ = 6; w = N.cumsum(r.normal(0, 1.1, (m_, 3)) * (1, 1, .2), 0); s = r.uniform(.12, .34); pipe([Vector(v) for v in a + w + (N.arange(m_) / (m_ - 1))[:, None] * N.array((r.uniform(-4, 2), r.normal(0, 3), -l))], lambda t, s=s: s * (1 - .7 * t), bark, 4, (1, 14))
    rocks = []
    for i in range(stones): y = (i + .5) / stones * long * .8 - long * .4 + r.normal(0, 14); a = at(y, m - r.integers(12, 26)); s = r.uniform(18, 46); rocks.append(wetten(stone(int(r.integers(0, 7)), (a[0] + 2, a[1], a[2] + s * .06), r.uniform(0, 6), s)))
    clean(); rocks and moss(rocks, 16000, seed)
    f = cover.Field(seed); g = int(long * 7.5); i = r.integers(0, n, g); tt = r.random(g); j = N.minimum((tt ** .75 * lip * 1.0).astype(int) + 4, lip); p = V[i, j] + N.stack([r.normal(0, 2, g), r.uniform(-2, 2, g), 0 * tt], 1); f.blades(p[:, :2], 17, 1.5, 1.1, ('grass1', 'grass1', 'grass2', 'grass3', 'straw'), 2, z=p[:, 2])
    g = int(long * 4.5); i = r.integers(0, n, g); p = V[i, lip - r.integers(-2, 5, g)] + N.stack([r.normal(0, 1, g), r.uniform(-2, 2, g), 0 * i], 1); f.blades(p[:, :2], 24, 1.35, 1.5, ('grass1', 'grass2', 'grass3', 'straw'), 3, r.normal(0, .55, g), r.uniform(.5, 1.5, g), z=p[:, 2]); f.done()

def pebble(r, at, s, tone): # a rounded stone
    a, b = 9, 5; k = r.uniform(.6, 1.1, 3) * s * N.array((1.25, 1., .62)); w = r.uniform(0, 6); o = r.uniform(0, 99); V, F = [(0, 0, -1)], []
    for i in range(1, b):
        for j in range(a): p, q = pi * i / b, j / a * 2 * pi; V.append((sin(p) * cos(q), sin(p) * sin(q), -cos(p)))
    V.append((0, 0, 1)); F = [(0, 1 + (j + 1) % a, 1 + j) for j in range(a)] + [(1 + i * a + j, 1 + i * a + (j + 1) % a, 1 + (i + 1) * a + (j + 1) % a, 1 + (i + 1) * a + j) for i in range(b - 2) for j in range(a)] + [(len(V) - 1, 1 + (b - 2) * a + j, 1 + (b - 2) * a + (j + 1) % a) for j in range(a)]
    V = N.array([N.array(v) * k * (1 + .16 * n2(v[0] * 1.2 + o, v[1] * 1.2, v[2])) for v in V]); c, s_ = cos(w), sin(w); V = N.stack([V[:, 0] * c - V[:, 1] * s_, V[:, 0] * s_ + V[:, 1] * c, V[:, 2]], 1); U = V[:, :2] / 60 + o; return V + N.array(at), F, U
def gravel(seed, long, wide, count, rocks):
    r = N.random.default_rng(seed); nx, ny = int(wide / 4), int(long / 4); V = []; H = lambda x, y: (lambda e: 17 * (1 - e ** 2.2) * (1 + .35 * n2(x / 50, y / 60, seed)) - 14 * max(0, e - .55) if e < 1 else -10)(min(1, math.hypot(x / (wide / 2) * (1 + .25 * n2(y / 110, seed)), (y + .25 * x) / (long / 2)))) + 1.1 * n2(x / 9, y / 9, seed) + .7 * n2(x / 4, y / 4, seed)
    for i in range(nx + 1):
        for j in range(ny + 1): x, y = (i / nx - .5) * wide, (j / ny - .5) * long; e = math.hypot(x / wide * 2, y / long * 2); k = min(1, 1 / max(e, 1e-6)) if e > 1 else 1; x, y = x * k, y * k; V.append((x, y, H(x, y)))
    F = [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1) for i in range(nx) for j in range(ny)]; o = shape('gravel', V, F, soil('ganges_river_pebbles', (.80, .78, .74), .75), [[(V[v][0] / 130, V[v][1] / 130) for v in f] for f in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); wetten(o, 3.5)
    for tone, gain in enumerate(((.74, .72, .69), (1.02, .92, .80))): # loose ones on it, of three stones
        VV, FF, UU, k = [], [], [], 0
        for _ in range(count // 2): a, q = r.uniform(0, 2 * pi), r.random() ** .5 * .93; x, y = q * wide / 2 * cos(a), q * long / 2 * sin(a); s = r.uniform(1.6, 3.2) * (1 + 1.6 * r.random() ** 6); v, f, u = pebble(r, (x, y, H(x, y) + s * .12), s, tone); VV += v.tolist(); FF += [tuple(t + k for t in g) for g in f]; UU += [[tuple(u[t]) for t in g] for g in f]; k += len(v)
        o = shape('pebbles', VV, FF, once(f'pebble{tone}', lambda: ph('rock_face_03', gain, .55)), UU); o.data.polygons.foreach_set('use_smooth', [True] * len(FF)); wetten(o, 3.5)
    if rocks: q = [wetten(stone(i, (x, y, H(x, y) + s * .05), t, s)) for i, (x, y, t, s) in enumerate(rocks)]; clean(); moss(q, 16000, seed)
def stones(seed, list_): # kind, x, y, z, turn, size
    q = [wetten(stone(k, (x, y, z - 5 - s * .05), t, s, (.08 * n2(x, y, seed), .08 * n2(y, x, seed)))) for k, x, y, z, t, s in list_]; clean(); moss(q, 27000, seed)
pieces['StreamBank1'] = lambda: bank(1, 600, 26, 9, 230, 8); pieces['StreamBank2'] = lambda: bank(6, 430, 34, 9, 190, 5)
pieces['GravelSpit'] = lambda: gravel(3, 560, 210, 520, [(-30, 90, 1., 48), (22, 120, 2.6, 30), (-52, -120, 4., 38)])
pieces['WetStones1'] = lambda: stones(4, [(6, -10, -160, 2, .4, 120), (4, 40, -70, 0, 1.9, 92), (3, -45, -40, 4, 3.2, 105), (5, 10, 30, 2, .9, 88), (2, 62, 55, -2, 5.1, 66), (0, -40, 88, -1, 2.2, 58), (4, 18, 140, 1, 4.1, 100), (1, -48, 178, -2, .2, 62), (0, 55, 195, -2, 3.7, 44), (2, 70, -140, -3, 1.3, 46), (1, 6, -100, -3, 2., 40), (3, -8, 215, -2, 5.6, 40)])
pieces['WetStones2'] = lambda: stones(9, [(3, 0, -120, 5, 2.4, 135), (6, 35, 10, 3, .8, 112), (2, -40, 60, 2, 4.4, 84), (5, 20, 135, 2, 5.4, 96), (1, 70, 85, -2, 1.1, 56), (0, -30, -30, -2, 3.0, 50), (4, 60, -85, -1, 2.9, 64), (0, -45, 150, -2, .6, 42)])
if __name__ == '__main__': run(('Stream', 'Gravel', 'Wet'))
