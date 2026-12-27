"""Some sixty kinds of tree for the lands of the island, each in the look its place and season gives it: green, turned, bare, under snow, of the dry land.
  python Art/blender/species.py [-- names]      after Tools/fetch_ambientcg.py; writes Art/genesis/found/GX_Tree_<Kind>.glb. Centimetres.
Our own shapes: a crown grows towards the light by itself (space colonisation: Runions, Lane, Prusinkiewicz 2007), its wood as thick as what it carries asks for.
Every leaf is cut out along its own outline from a photographed one (ambientCG, CC0), opaque, folded a little; no masks. The leaves stand in boughs with air between them (boughs, dress), some on the wood inside. Every trunk spreads into roots that go under the ground.
The trunk's material has "Bark" in its name: Tools/tree_sockets.py finds it by that."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from island import *
import numpy as N
import cv2
from scipy import ndimage as nd
from scipy.spatial import cKDTree
pieces.clear()
unit = lambda v: v / (N.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
UP = N.array((0., 0, 1))
line = lambda c: (N.asarray(c, 'f') / 255) ** 2.2
GREEN = ((82, 108, 40), (98, 124, 48), (70, 95, 36), (118, 138, 56)); OLIVE = ((92, 100, 68), (108, 116, 82), (78, 88, 58), (126, 132, 100)); DARK = ((56, 82, 36), (68, 95, 42), (47, 70, 33), (86, 108, 52)); FRESH = ((98, 126, 42), (116, 142, 50), (84, 112, 38), (134, 154, 66))
YELLOW = ((206, 158, 34), (222, 178, 48), (190, 134, 30), (160, 146, 48)); ORANGE = ((196, 104, 28), (210, 130, 36), (172, 78, 24), (190, 150, 50)); RED = ((158, 40, 24), (178, 58, 28), (128, 30, 22), (190, 92, 34)); BROWN = ((122, 82, 46), (138, 96, 56), (104, 68, 38), (150, 112, 66)); PURPLE = ((74, 32, 34), (90, 42, 40), (60, 26, 30), (100, 56, 44))
GREYGREEN = ((112, 122, 92), (128, 136, 106), (98, 108, 80), (144, 148, 120)); PINK = ((236, 196, 204), (244, 214, 218), (226, 176, 190), (250, 232, 234)); STRAW = ((150, 122, 74), (166, 140, 90), (132, 104, 60), (176, 154, 106))

# ---- what they are made of
def cells(name, count=4): # the leaves of a photograph, each with its foot down: colour, mask
    d = SRC / name; c = N.asarray(Image.open(d / f'{name}_1K-JPG_Color.jpg').convert('RGB'), 'f') / 255; a = N.asarray(Image.open(d / f'{name}_1K-JPG_Opacity.jpg').convert('L')) > 128
    lab, n = nd.label(nd.binary_opening(a, iterations=1)); size = N.bincount(lab.ravel()); size[0] = 0; good = [k for k in N.argsort(-size) if size[k] > size.max() * .3]; whole = lambda k: size[k] / max(1, cv2.contourArea(cv2.convexHull(N.argwhere(lab == k).astype('i4')))); good = sorted(good[:12], key=lambda k: -whole(k))[:count]; out = []
    for k in good:
        y, x = N.nonzero(lab == k); mid = N.array((x.mean(), y.mean())); w, v = N.linalg.eigh(N.cov(N.stack([x, y]))); ax_ = v[:, 1]; p = (x - mid[0]) * ax_[0] + (y - mid[1]) * ax_[1]; q = -(x - mid[0]) * ax_[1] + (y - mid[1]) * ax_[0]
        lo, hi = p.min(), p.max(); wide = [N.ptp(q[(p >= lo + (hi - lo) * i / 40) & (p <= lo + (hi - lo) * (i + 1) / 40)]) if ((p >= lo + (hi - lo) * i / 40) & (p <= lo + (hi - lo) * (i + 1) / 40)).any() else 0 for i in range(40)]; thin = N.array(wide) < max(wide) * .16
        head = int(N.argmin(thin)) ; tail = int(N.argmin(thin[::-1])); foot_low = head > tail if head != tail else sum(wide[:8]) > sum(wide[-8:]) # the stalk is the longer thin end
        if not foot_low: ax_ = -ax_; p = -p; q = -q; lo, hi = p.min(), p.max(); head = tail
        lo = lo + (hi - lo) * max(0, head - 3) / 40; L = (hi - lo) * 1.04; n = 256; s = L / n; u, t = N.meshgrid(N.arange(n) - n / 2, (n - 1 - N.arange(n)) - n * .02); X = mid[0] + ax_[0] * (lo + t * s) - ax_[1] * u * s; Y = mid[1] + ax_[1] * (lo + t * s) + ax_[0] * u * s
        m = cv2.remap((lab == k).astype('f4'), X.astype('f4'), Y.astype('f4'), cv2.INTER_LINEAR); out.append((cv2.remap(c, X.astype('f4'), Y.astype('f4'), cv2.INTER_AREA), m > .5))
    return [out[i % len(out)] for i in range(count)]
def outline(m, corners): # few corners round a mask: x across, y up, 0..1; the first is the foot
    m = nd.binary_fill_holes(nd.binary_opening(m, iterations=4) if m.sum() > 9000 else m); c = max(cv2.findContours(m.astype('u1'), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea); e = 1.
    while len(q := cv2.approxPolyDP(c, e, True)) > corners: e *= 1.12
    q = q[:, 0].astype('f'); q[:, 1] = 255 - q[:, 1]; area = N.sum(q[:, 0] * N.roll(q[:, 1], -1) - N.roll(q[:, 0], -1) * q[:, 1]); q = q[::-1] if area < 0 else q; return N.roll(q, -int(N.argmin(q[:, 1])), 0) / 255
leaf_made = {}
def leaf_of(name, tones, corners=8, own=.35): # material and four outlines. The picture: four leaves by four tones
    key = (name, tones, corners)
    if key in leaf_made: return leaf_made[key]
    if (name, tones) in leaf_made: leaf_made[key] = (leaf_made[name, tones], [outline(m, corners) for _, m in cells(name)]); return leaf_made[key]
    im = N.zeros((1024, 1024, 3), 'f'); shapes = []
    for i, (c, m) in enumerate(cells(name)):
        shapes.append(outline(m, corners)); inner = nd.binary_erosion(m, iterations=2); near = nd.distance_transform_edt(~inner, return_distances=False, return_indices=True); c = line(c * 255)[near[0], near[1]]; grey = c.mean(-1, keepdims=True); mean = c[inner].mean(0)
        for k, tone in enumerate(tones): t = line(tone) * {'DARK': 1.5, 'GREEN': 1.15}.get('DARK' if tones == DARK else 'GREEN' if tones == GREEN else '', 1.); im[i * 256:(i + 1) * 256, k * 256:(k + 1) * 256] = N.clip(own * c / mean * t + (1 - own) * (grey / grey[inner].mean()) ** 1.15 * t, 0, 1) ** (1 / 2.2)
    tag = f'{name}_{abs(hash(tones)) % 9973}' if False else f'{name}_{sum(v * (i + 3) for i, t in enumerate(tones) for v in t)}'; m = surface('TreeLeaf_' + tag.replace('LeafSet', 'L'), picture(save(im, f'tree_{tag}_c.jpg')), None, None, k=.55); m.use_backface_culling = False; leaf_made[name, tones] = m; leaf_made[key] = (m, shapes); return leaf_made[key]
LIT = {'3660': (1.85, 1.82, 1.6), '2790': (1.85, 1.75, 1.6), '3712': (1.65, 1.6, 1.5), '2809': (1.45, 1.45, 1.35), '4610': (1.2, 1.2, 1.15)} # stone pine, black pine, cedar, yew, cypress: so deep a crown shades itself; with the tones as they are it was black in full sun. The name keeps the old number
def blade_of(tones): # for needles and stiff blades: darker at the foot
    if tones in leaf_made: return leaf_made[tones]
    t = N.linspace(1, 0, 256)[:, None]; im = N.zeros((256, 256, 3), 'f'); r = N.random.default_rng(3)
    for i, c in enumerate(tones): im[:, i * 64:(i + 1) * 64] = ((.55 + .6 * t) * (.86 + .28 * r.random((1, 64))))[..., None] * N.asarray(c) / 255
    tag = str(sum(v * (i + 3) for i, q in enumerate(tones) for v in q)); im = N.clip(im * N.array(LIT.get(tag, (1., 1., 1.))), 0, 1); m = surface('TreeBlade_' + tag, picture(save(im, f'tree_blade_{tag}.jpg')), None, None, k=.6); m.use_backface_culling = False; leaf_made[tones] = m; return m
def snow_mat(): return once('treesnow', lambda: surface('TreeSnow', picture(save(N.clip(.86 + .05 * (cloud(256, 1.6, seed=3)[..., None] - .5) * N.ones(3) + N.array((-.02, 0, .03)), 0, 1), 'tree_snow.jpg')), None, None, k=.7))
FOOT, FOOT_CM = .30, 95. # the birch's picture: below this share of its height the dark cracked foot (so many centimetres of it), above it white paper that repeats every 110 cm. bark_v lays the wood out on it
def birch_picture(n=2048): # white paper with dark pores and bands across it, strips that begin to peel, black rough patches where branches were, and at the foot black furrowed bark that climbs in tongues between the white: rough, each of its own shape. Black diamonds with clean edges looked glued on (224)
    r = N.random.default_rng(4); f, wide, fine, warp, warp2 = cloud(n, 1.7, (3, 1), 5), cloud(n, 2.2, (1, 1), 6), cloud(n, 1., (1, 1), 7), cloud(n, 1.5, (1, 1), 8) - .5, cloud(n, 1.5, (1, 1), 9) - .5
    paper = cloud(n, 1.3, (9, 1), 10); im = N.array((.80, .775, .73), 'f') * (.80 + .22 * f + .10 * (fine - .5) + .10 * (paper - .5))[..., None]; im *= 1 + N.array((.03, -.03, -.09)) * (N.clip(wide - .5, 0, 1) * 2.)[..., None] # here and there a breath of pink
    im *= 1 - (.30 * N.clip(cloud(n, 1.8, (5, 1), 12) - .62, 0, 1) * 2)[..., None] # grey bands
    yy, xx = N.mgrid[:n, :n].astype('f'); m, h = N.zeros((n, n), 'f'), .5 * f + .10 * fine + .25 * paper
    for q_ in range(700): # the pores: thin at both ends; every seventh a long dark band
        long_ = q_ % 7 == 0; y, x, L, t, a = r.integers(n), r.integers(n), int(r.uniform(150, 560)) if long_ else int(r.gamma(2, 30)) + 18, r.uniform(4., 11.) if long_ else r.uniform(1.8, 5.5), r.uniform(.6, .95); i = N.arange(L); half = t * N.sin(N.pi * (i + .5) / L) ** .6 * (.45 + 1.1 * fine[y, (x + i) % n]); sway = N.cumsum(r.normal(0, .14, L)); k = N.arange(-20, 21)[:, None]
        q = N.clip(half[None] - N.abs(k - sway[None]) + .5, 0, 1) * a * r.uniform(.75, 1.1, L)[None]; at = N.ix_((y + k[:, 0]) % n, (x + i) % n); m[at] = N.maximum(m[at], q); h[at] += q * .5
    for _ in range(26): # a strip lets go: a thin shadow under its edge, warm new bark beside it
        y, x, L, t = r.integers(n), r.integers(n), int(r.uniform(150, 520)), r.uniform(8, 26); i = N.arange(L); s = N.sin(N.pi * i / L) ** .5; e = N.cumsum(r.normal(0, .35, L)); k = N.arange(-4, 34)[:, None]; at = N.ix_((y + k[:, 0]) % n, (x + i) % n); d = k - e[None]
        new = N.clip(d, 0, 1) * N.clip(t * s[None] - d, 0, 1); im[at] *= 1 - new[..., None] * N.array((.08, .20, .32)); m[at] = N.maximum(m[at], N.clip(1.6 - N.abs(d), 0, 1) * .5 * s[None]); h[at] -= new * .35
    for q_ in range(17): # a branch was here: a dark rough patch and the two folds that hang from it
        cy, cx, w = (q_ + r.random()) / 17 * n, r.integers(n), r.uniform(60, 185); t = w * r.uniform(.34, .62); dy, dx = (yy - cy + n / 2) % n - n / 2 + warp * 95 + (fine - .5) * 16, (xx - cx + n / 2) % n - n / 2 + warp2 * 120 + (fine - .5) * 16
        eye = 1 - (N.abs(dx / w) ** 1.35 + N.abs(dy / t) ** 1.35) ** (1 / 1.35); fold = N.exp(-((dy - N.abs(dx) * .42 - t * .1) / (6 + 9 * fine)) ** 2) * N.clip(2.1 - N.abs(dx) / w, 0, 1) * N.clip(N.abs(dx) / w * 2, 0, 1)
        crack = .78 + .22 * N.clip((fine - .35) * 3, 0, 1); q = N.maximum(N.clip(eye * 5, 0, 1) * crack, fold * .8 * N.clip(fine * 2.2 - .3, 0, 1)); m = N.maximum(m, q * .95); im *= 1 - (.22 * N.clip(eye * .8 + .75, 0, 1) ** 2)[..., None]; h += N.clip(eye * 2 + .8, 0, 1) * .8 - N.clip(eye * 3, 0, 1) * (.6 + .9 * fine)
    # paper above, and the same paper going on under the foot
    top = int(round(n * (1 - FOOT))); low = n - top; squeeze = lambda a: cv2.resize(a, (n, top), interpolation=cv2.INTER_AREA); im, m, h, fine_ = (squeeze(a) for a in (im, m, h, fine)); under = N.arange(low) % top; im, m, h, fine_ = (N.concatenate([a, a[under]]) for a in (im, m, h, fine_))
    c = photo('Bark001', '1K-JPG_Color', n, True); c = N.roll(c, 300, 0)[:low]; c = N.clip((c - N.quantile(c, .02)) / (N.quantile(c, .98) - N.quantile(c, .02)), 0, 1); rise = N.linspace(1, 0, low)[:, None] # 1 where it meets the paper
    tongue = cloud(n, 1.5, (1, 9), 21)[:low] * .62 + cloud(n, 1.2, (2, 3), 22)[:low] * .22 + (1 - c) * .16; cover_ = ramp(tongue - (rise - .20) * 1.05, -.035, .035) * (1 - ramp(rise, .93, 1.)); cover_ = N.maximum(cover_, 1 - ramp(rise, .12, .24)) # black below, tongues of it further up
    dark = (N.array((.050, .046, .042)) + N.array((.30, .285, .265)) * c[..., None] ** 1.5) * (.75 + .5 * cloud(n, 1.8, (1, 1), 23)[:low, :, None]); edge = N.clip(1 - N.abs(cover_ - .5) * 2, 0, 1)
    m = nd.gaussian_filter(m, .7, mode='wrap'); ink = N.array((.13, .115, .10)) * (.6 + .9 * fine_)[..., None]; im = im * (1 - m[..., None]) + ink * m[..., None]; h = nd.gaussian_filter(h - m * .5, .8, mode='wrap')
    im[top:] = im[top:] * (1 - cover_[..., None]) + dark * cover_[..., None]; im[top:] *= 1 - .25 * edge[..., None]; h[top:] = h[top:] * (1 - cover_) + (nd.gaussian_filter(c, 1.2) * 3.4 + .4) * cover_
    up, side = (N.roll(h, -1, 0) - N.roll(h, 1, 0)) / 2, (N.roll(h, -1, 1) - N.roll(h, 1, 1)) / 2; q = N.dstack([-side * 4.5, up * 4.5, N.ones_like(h)]); return im, q / N.linalg.norm(q, axis=2, keepdims=True)
def bark_v(P, R, s, trunk): # the birch: where on its picture each ring of a stem lies. Gives rings (as places along s) and their v, in runs: where the paper starts anew a ring is there twice
    runs = []; end = s[-1]; at = FOOT_CM if trunk else 0.; thin_ = N.flatnonzero(R < 2.1); dark = s[thin_[0]] if len(thin_) and not trunk else end + 1 if not trunk else (s[thin_[0]] if len(thin_) else end + 1); swing = lambda x: .03 + .09 * N.abs((x / 60) % 2 - 1)
    mark = lambda a, b: N.unique(N.r_[a, s[(s > a + 1) & (s < b - 1)], b])
    if trunk: t = mark(0, min(at, end)); runs.append((t, FOOT * t / FOOT_CM))
    k = 0 if trunk else (P[0] @ N.array((.37, .73, .19))) % 90; stop = min(dark, end)
    while at < stop - .5: # so much of the paper as is left of this turn
        b = min(at + 110 - k, stop); t = mark(at, b); runs.append((t, FOOT + (1 - FOOT) * (t - at + k) / 110)); at, k = b, 0
    if at < end - .5: t = mark(at, end) if end - at < 45 else N.unique(N.r_[mark(at, at + 45), mark(at + 45, end)]); runs.append((t, N.where(t < at + 45, FOOT - (FOOT - .12) * (t - at) / 45, swing(t - at - 45 + 0.)))) # twigs are dark: down through the tongues of the foot
    return runs
def birchbark():
    def make(): im, q = birch_picture(); return surface('BirchBark', picture(save(im, 'tree_birch_c.jpg', 88)), picture(save(q * .5 + .5, 'tree_birch_n.jpg', 86), data=True), None, k=.75)
    return once('birchbark', make)
def bark(kind, gain=None, grey=0.):
    if kind == 'birch': return birchbark()
    def make(): m = acg(kind, gain, grey) if (SRC / kind / f'{kind}_1K-JPG_Color.jpg').exists() else ph(kind, gain, grey); m.name = f'GX_{kind.replace("bark", "Bark") if "ark" in kind else kind + "Bark"}_{int(sum(gain or (1, 1, 1)) * 100)}'; return m
    return once(f'{kind}{gain}{grey}', make)

class Net:
    def __init__(f): f.q = {}
    def add(f, m, V, T, U, M): # one body, or many alike: V n,k,3; T t,3
        V, U, M = N.asarray(V, 'f'), N.asarray(U, 'f'), N.asarray(M, 'f'); g = f.q.setdefault(m, [[], [], [], [], 0])
        if V.ndim == 3: n, k = V.shape[:2]; T = (N.asarray(T)[None] + (N.arange(n) * k)[:, None, None])
        T = N.asarray(T).reshape(-1, 3)
        if not m.use_backface_culling: # two sided: the renderer turns the normal over on the back, so the front has to be where the normal looks. Half of all needles had it the wrong way round and were black
            v, w = V.reshape(-1, 3), M.reshape(-1, 3); back = N.einsum('ij,ij->i', N.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]), w[T].sum(1)) < 0; T = N.where(back[:, None], T[:, ::-1], T)
        g[0].append(V.reshape(-1, 3)); g[1].append(N.asarray(T).reshape(-1, 3) + g[4]); g[2].append(U.reshape(-1, 2)); g[3].append(M.reshape(-1, 3)); g[4] += len(g[0][-1])
    def done(f):
        for m, (V, T, U, M, _) in f.q.items():
            V, T, U, M = (N.concatenate(x) for x in (V, T, U, M)); me = bpy.data.meshes.new('t'); me.vertices.add(len(V)); me.vertices.foreach_set('co', (V / 100).astype('f').ravel()); me.loops.add(T.size); me.loops.foreach_set('vertex_index', T.astype('i4').ravel()); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', N.arange(len(T), dtype='i4') * 3); me.update(calc_edges=True)
            u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', U[T.ravel()].astype('f').ravel()); me.materials.append(m); me.polygons.foreach_set('use_smooth', N.ones(len(T), bool)); me.normals_split_custom_set_from_vertices(unit(M).tolist()); o = bpy.data.objects.new('t', me); sc.collection.objects.link(o); parts.append(o)

# ---- wood
def tube(f, m, P, R, sides, tile=110., lump=None, v0=0., root=False): # a branch along points P with radii R
    P, R = N.asarray(P, float), N.asarray(R, float); D = unit(N.gradient(P, axis=0)); a = N.array((1., 0, 0)) if abs(D[0][0]) < .8 else N.array((0, 1., 0)); A = []
    for d in D: a = a - d * (a @ d); a /= N.linalg.norm(a) + 1e-9; A.append(a)
    A = N.array(A); B = N.cross(D, A); th = N.linspace(0, 2 * pi, sides + 1); r = R[:, None] * (lump(P, th) if lump else 1.); out = A[:, None] * N.cos(th)[None, :, None] + B[:, None] * N.sin(th)[None, :, None]; V = P[:, None] + out * (r * N.ones((len(P), sides + 1)))[..., None]
    s = v0 + N.r_[0, N.cumsum(N.linalg.norm(N.diff(P, axis=0), axis=1))]; turns = max(1, round(2 * pi * R.max() / tile)) if R.max() > 8 else max(.12, 2 * pi * R.max() / tile); U = N.stack(N.broadcast_arrays(th[None] / (2 * pi) * turns, s[:, None] / tile), -1); n, k = len(P), sides + 1; i, j = N.mgrid[:n - 1, :sides]; a0 = (i * k + j).ravel()
    if m.name == 'GX_BirchBark':
        s = s - v0; s0 = s; runs = [(s, .02 + .10 * N.abs((s / 60) % 2 - 1))] if root else bark_v(P, R, s, lump is not None)
        for t, v in runs:
            W, O = (N.stack([N.stack([N.interp(t, s0, Q[:, a, b]) for b in range(3)], 1) for a in range(k)], 1) for Q in (V, out)); n = len(t); i, j = N.mgrid[:n - 1, :sides]; a0 = (i * k + j).ravel()
            f.add(m, W.reshape(-1, 3), N.concatenate([N.stack([a0, a0 + 1, a0 + k + 1], 1), N.stack([a0, a0 + k + 1, a0 + k], 1)]), N.stack(N.broadcast_arrays(U[:1, :, 0], v[:, None]), -1).reshape(-1, 2), O.reshape(-1, 3))
        return
    f.add(m, V.reshape(-1, 3), N.concatenate([N.stack([a0, a0 + 1, a0 + k + 1], 1), N.stack([a0, a0 + k + 1, a0 + k], 1)]), U.reshape(-1, 2), out.reshape(-1, 3))
def crown(r, H, wide, bole, shape, seg, points, lean=0., droop=0., wander=.25, kill=2., stems=1, spread=0.): # nodes, their parents
    prof = {'round': lambda t: N.sqrt(N.clip(1 - (2 * t - 1) ** 2, 0, 1)), 'oval': lambda t: N.clip(t * 6, 0, 1) ** .5 * N.sqrt(N.clip(1 - N.clip((t - .35) / .65, 0, 1) ** 2, 0, 1)), 'cone': lambda t: N.clip(t * 9, 0, 1) * (1 - t) ** .85, 'column': lambda t: N.clip(t * 7, 0, 1) ** .6 * N.clip((1 - t) * 3, 0, 1) ** .7,
            'vase': lambda t: (.22 + .78 * t ** .8) * N.sqrt(N.clip(1 - N.clip((t - .7) / .3, 0, 1) ** 2, 0, 1)), 'umbrella': lambda t: N.where(t > .62, N.sqrt(N.clip(1 - ((t - .62) / .38) ** 2, 0, 1)), .5 * t / .62), 'wide': lambda t: N.clip(t * 4, 0, 1) ** .5 * N.sqrt(N.clip(1 - t ** 2.4, 0, 1))}[shape]
    q = N.zeros((0, 3)); z0 = bole * .8; lobes = r.normal(0, 1, (7, 3))
    while len(q) < points:
        t = r.random(points * 3); a = r.uniform(0, 2 * pi, len(t)); rad = r.random(len(t)) ** .55; w = wide * prof(t); lump = 1 + .22 * sum(N.sin(N.cos(a) * l[0] * 2.4 + N.sin(a) * l[1] * 2.4 + t * l[2] * 5 + i) for i, l in enumerate(lobes)) / 2.2; keep_ = r.random(len(t)) < N.maximum(w / wide, .02) ** 1.5; R = rad * w * lump; q = N.concatenate([q, N.stack([R * N.cos(a) + lean * t * H, R * N.sin(a), z0 + t * (H - z0)], 1)[keep_]])
    if shape == 'umbrella': q = q[q[:, 2] > z0 + .5 * (H - z0)]
    q = q[:points]; X, par = [], []
    for s in range(stems): # the bole, or several from one foot
        a = 2 * pi * s / max(stems, 1) + r.normal(0, .4); way = unit(N.array((cos(a) * spread, sin(a) * spread, 1.)) + N.array((lean * .5, 0, 0))); p = N.zeros(3); last = -1; k = max(3, int(bole / seg)); bend = r.normal(0, wander * .18, 2)
        if stems > 1 and s: last = 0
        else: X.append(p.copy()); par.append(-1); last = len(X) - 1
        for i in range(k): d = unit(way + N.array((bend[0] * sin(i * .9 + s), bend[1] * cos(i * .7), 0)) * 1.6); p = p + d * seg; X.append(p.copy()); par.append(last); last = len(X) - 1
    X, par = N.array(X), N.array(par); best, who = cKDTree(X).query(q); grown = N.zeros(len(X), int); far = N.inf
    for it in range(170):
        if not len(q): break
        use = best < max(far if far < N.inf else 1e9, seg * 9) if it > 4 else N.ones(len(q), bool)
        if not use.any(): use[N.argsort(best)[:max(1, len(q) // 3)]] = True # the light is far above the bole yet
        d = unit(q[use] - X[who[use]]); S = N.zeros_like(X); N.add.at(S, who[use], d); w = N.flatnonzero((N.linalg.norm(S, axis=1) > 1e-6) & (grown < 5))
        if not len(w): break
        back = unit(X[w] - X[N.maximum(par[w], 0)]); dirs = unit(unit(S[w]) + .45 * back + r.normal(0, wander, (len(w), 3)) + UP * (-droop)); new = X[w] + dirs * seg; base = len(X); X = N.concatenate([X, new]); par = N.concatenate([par, w]); grown[w] += 1; grown = N.concatenate([grown, N.zeros(len(w), int)])
        d2, w2 = cKDTree(new).query(q); b = d2 < best; best = N.where(b, d2, best); who = N.where(b, base + w2, who); ok = best > seg * kill; q, best, who = q[ok], best[ok], who[ok]; far = seg * 12
    return X, par
def chains(par, load): # each branch from where it leaves its bearer to its end
    kids = [[] for _ in par]; [kids[p].append(i) for i, p in enumerate(par) if p >= 0]; out, todo = [], [(0, -1)]
    while todo:
        i, p = todo.pop(); c = ([p] if p >= 0 else []) + [i]
        while kids[i]: k = sorted(kids[i], key=lambda j: -load[j]); todo += [(j, i) for j in k[1:]]; i = k[0]; c.append(i)
        out.append(c)
    return out
def wood(f, r, X, par, R0, mat, tip=.45, flare=.8, roots_=7, tile=110., bottle=0., thin_=1.): # gives radii and, for every node, the way it goes
    n = len(X); load = N.zeros(n); kids = N.bincount(par[par >= 0], minlength=n); load[kids == 0] = 1.; order = N.arange(n)[::-1]
    for i in order:
        if par[i] >= 0: load[par[i]] += load[i]
    e = max(1.6, math.log(load[0]) / math.log(R0 / tip)); R = tip * load ** (1 / e); bole_ = load > load[0] * .995; R[bole_] = N.maximum(R[bole_], R0 * (1 - .3 * X[bole_, 2] / max(1, X[bole_, 2].max()))); way = unit(X - X[N.maximum(par, 0)]); phase = r.uniform(0, 6, 4); H = X[:, 2].max()
    def lump(P, th): z = P[:, 2][:, None]; rise = N.exp(-N.maximum(z, 0) / (R0 * 1.6)); return 1 + rise * flare * (.55 + .5 * N.cos(th * 5 + phase[0]) * .6 + .3 * N.cos(th * 3 + phase[1])) + .05 * N.sin(th * 2 + z / 60 + phase[2]) + .035 * N.sin(th * 5 + z / 27 + phase[3]) + bottle * N.exp(-((z - H * .14) / (H * .22)) ** 2)
    for c in chains(par, load):
        P = X[c].copy(); rr = R[c].copy(); big_ = c[0] == 0
        if not big_: rr[0] = min(rr[0] * .7, rr[1] * 1.25)   # its end stays inside its bearer: as thick as that, it stood out of the bark like a sawn pipe
        if len(P) > 4: P[1:-1] = nd.gaussian_filter1d(P, .8, axis=0, mode='nearest')[1:-1]
        rr = nd.gaussian_filter1d(rr, .8, mode='nearest') if len(rr) > 4 else rr; rr[-1] *= .45; t = N.linspace(0, len(P) - 1, max(2, int((len(P) - 1) * (3 if big_ else 1.6 if rr[0] > 3 else thin_)) + 1)); P = N.stack([N.interp(t, range(len(rr)), P[:, k]) for k in range(3)], 1) if len(t) != len(P) else P; rr = N.interp(t, range(len(rr)), rr)
        if big_: P = N.concatenate([[P[0] - UP * R0 * 1.4], [P[0] - UP * R0 * .5], P[:1], [P[0] + (P[1] - P[0]) * .33], P[1:]]); rr = N.r_[rr[0], rr[0], rr[0], rr[0], rr[1:]]
        if len(P) > 1: tube(f, mat, P, rr, 26 if big_ else int(N.clip(3 + rr[0] * .9, 3, 14)), tile, lump if big_ else None)
    for k in range(roots_): # they run out over the ground and go under: thick only at the trunk, winding, each of its own size. Straight cones of one kind stood round the foot like a starfish
        a = 2 * pi * k / roots_ + phase[0] * .2 + r.normal(0, .22); big_ = r.uniform(.55, 1.15); L = R0 * r.uniform(2.6, 4.6) * big_ + 14; s = N.linspace(0, 1, 12); g = a + r.normal(0, .55) * s ** 1.3 + r.uniform(.12, .34) * N.sin(s * r.uniform(5, 9) + k); D = N.stack([N.cos(g), N.sin(g), 0 * g], 1); P = N.cumsum(D, 0) * L / 12 + D[0] * R0 * .5
        rr = R0 * .46 * big_ * ((1 - s) ** 1.5 * .9 + .1) * (1 + .16 * N.sin(s * 11 + k * 2)) + .7; P[:, 2] = R0 * .55 * big_ * N.exp(-s * 6) + rr * (.05 - 1.25 * s ** .8) - 2.2 * N.clip(s - .75, 0, 1) * rr + .25 * rr * N.sin(s * 8 + k) * (1 - s)
        # each comes out of the trunk like a buttress, from its middle a little higher up. Begun at the bark, they stood off it with their ends open and dark
        P = N.concatenate([[D[0] * R0 * .12 + UP * (P[0][2] + R0 * .95 * big_), D[0] * R0 * .42 + UP * (P[0][2] + R0 * .48 * big_)], P]); rr = N.r_[rr[0] * .75, rr[0] * .98, rr]
        tube(f, mat, P, rr, 9, tile, root=True)
    return R, way, load
def snowed(f, r, X, par, R, least=.9, much=1.): # snow lies along whatever is not steep
    i = N.flatnonzero((par >= 0) & (R > least)); d = unit(X[i] - X[par[i]]); i = i[(N.abs(d[:, 2]) < .82) & (r.random(len(i)) < .85)]; A, B = X[par[i]], X[i]; d = unit(B - A); s = unit(N.cross(d, UP)); w = (R[i] * 1.05 + 1.1)[:, None]; h = (N.clip(R[i] * 1.0 + 2.2, 2.4, 9) * r.uniform(.7, 1.3, len(i)) * much)[:, None]; top = R[i][:, None] * .55 * UP; q = []
    for p in (A - d * 1.5, (A + B) / 2, B + d * 1.5): k = 1.25 if len(q) == 5 else .8; q += [p + top - s * w, p + top - s * w * .55 + UP * h * .8 * k, p + top + UP * h * k, p + top + s * w * .55 + UP * h * .8 * k, p + top + s * w]
    T = [(j * 5 + a, j * 5 + a + 1, j * 5 + a + 6) for j in range(2) for a in range(4)] + [(j * 5 + a, j * 5 + a + 6, j * 5 + a + 5) for j in range(2) for a in range(4)]; V = N.stack(q, 1); f.add(snow_mat(), V, T, V[..., :2] / 60, V - V.mean(1, keepdims=True) + UP * 3)

# ---- leaves
def leaves(f, r, look, P, D, up_, L, mid, soft=.5, fold=.16, curl=.2, tone=None, corners=7, tones_own=.35, round_=None): # P feet, D ways, up_ which side is up, L lengths; mid: middle of the crown, for soft light
    m, shapes = leaf_of(look[0], look[1], corners, tones_own); D = unit(D); S = unit(N.cross(D, up_)); U = unit(N.cross(S, D)); which = r.integers(0, 4, len(P)); tone = r.choice(4, len(P), p=(.34, .3, .22, .14)) if tone is None else tone; M0 = (unit(P - mid) if round_ is None else round_) * soft
    for k, q in enumerate(shapes):
        i = which == k
        if not i.any(): continue
        x, y = q[:, 1], q[:, 0] - .5; l = L[i][:, None, None]; V = P[i][:, None] + l * (D[i][:, None] * x[None, :, None] + S[i][:, None] * y[None, :, None] + U[i][:, None] * (N.abs(y) * fold * 2 - curl * x ** 2)[None, :, None]); n = len(q); uv, T, yy = q, [(0, a, a + 1) for a in range(1, n - 1)], y
        if n > 6: C = P[i][:, None] + l * (D[i][:, None] * .5 - U[i][:, None] * curl * .25); V = N.concatenate([V, C], 1); uv, T, yy = N.concatenate([q, [(.5, .5)]]), [(n, a, (a + 1) % n) for a in range(n)], N.r_[y, 0] # a fan about the middle rib; the small ones from the foot
        u = N.stack([(tone[i][:, None] + uv[None, :, 0]) / 4, N.broadcast_to(1 - (k + 1 - uv[None, :, 1]) / 4, (i.sum(), len(uv)))], -1); M = U[i][:, None] + S[i][:, None] * (-yy * fold * 3)[None, :, None]; f.add(m, V, T, u, unit(M) * (1 - soft) + M0[i][:, None])
def blades(f, r, tones, P, D, L, w, mid, soft=.5, droop=0., tone=None, two=False, round_=None): # needles, stiff leaves: one triangle each, or bent in two
    m = blade_of(tones); D = unit(D); S = unit(N.cross(D, r.normal(0, 1, D.shape))); L = L[:, None]; w = (w * N.ones(len(P)))[:, None]; tone = r.choice(4, len(P), p=(.34, .3, .22, .14)) if tone is None else tone; B = P + D * L - UP * L * droop; n = unit(N.cross(S, D)); o = unit(P - mid) if round_ is None else round_; n *= N.sign(n[:, 2:] + 1e-6 if round_ is None else N.sum(n * o, 1, keepdims=True) + 1e-6); M = n * (1 - soft) + o * soft; u = (tone + .5) / 4
    if two: C = P + D * L * .5 - UP * L * droop * .2; V = N.stack([P - S * w / 2, P + S * w / 2, C - S * w / 2, C + S * w / 2, B], 1); f.add(m, V, [(0, 1, 3), (0, 3, 2), (2, 3, 4)], N.stack([N.stack([u - .08, 0 * u + .05], 1), N.stack([u + .08, 0 * u + .05], 1), N.stack([u - .08, 0 * u + .5], 1), N.stack([u + .08, 0 * u + .5], 1), N.stack([u, 0 * u + .97], 1)], 1), N.repeat(M[:, None], 5, 1))
    else: f.add(m, N.stack([P - S * w / 2, P + S * w / 2, B], 1), [(0, 1, 2)], N.stack([N.stack([u - .08, 0 * u + .05], 1), N.stack([u + .08, 0 * u + .05], 1), N.stack([u, 0 * u + .97], 1)], 1), N.repeat(M[:, None], 3, 1))
def sprays(f, r, tones, P, D, up_, L, mid, soft=.5, droop=.12, tone=None, sides=8): # scale-leaved foliage: a flat twig with side twigs that fork again, each a pointed kite. As one cut-out card it was a sheet of paper near the eye
    tones = tuple(tuple(min(255, int(v * 1.3)) for v in t) for t in tones) # so fine a crown shades itself more
    m = blade_of(tones); D = unit(D); S = unit(N.cross(D, up_)); U = unit(N.cross(S, D)); n = len(P); blades(f, r, tones, P, D, L, L * .035, mid, soft, droop, tone, two=True); s = .06 + .9 * (N.arange(sides) + .5) / sides
    def kites(A, d, l, w, face, tn, v0, one=False): # from A along d, widest a little below the middle; one: a single pointed blade
        e = unit(N.cross(d, face)) * (w / 2)[:, None]; c = A + d * (l * .42)[:, None]; b = A + d * l[:, None] - UP * (l * droop)[:, None]; u = (tn + .5) / 4; k = len(A); t = lambda x, y: N.stack([u + x, N.full(k, y)], 1); M = face * N.sign(face[:, 2:] + 1e-6) * (1 - soft) + unit(A - mid) * soft
        if one: f.add(m, N.stack([A - e, A + e, b], 1), [(0, 1, 2)], N.stack([t(-.08, v0), t(.08, v0), t(0, .97)], 1), N.repeat(M[:, None], 3, 1))
        else: f.add(m, N.stack([A, c - e, c + e, b], 1), [(0, 2, 1), (1, 2, 3)], N.stack([t(0, v0), t(-.08, .5), t(.08, .5), t(0, .97)], 1), N.repeat(M[:, None], 4, 1))
    i = N.repeat(N.arange(n), sides); q = N.tile(s, n) + r.normal(0, .015, n * sides); g = N.where(N.tile(N.arange(sides), n) % 2, 1., -1.); A = P[i] + D[i] * (L[i] * q)[:, None] - UP * (L[i] * droop * q ** 2)[:, None]; d = unit(D[i] * .8 + S[i] * (g * r.uniform(.6, 1., len(i)))[:, None] + U[i] * r.normal(.05, .16, len(i))[:, None]); l = L[i] * (.44 * (1 - q) ** .7 + .10) * r.uniform(.75, 1.2, len(i)); face = unit(U[i] + r.normal(0, .18, (len(i), 3))); tn = tone[i]; kites(A, d, l, l * .17, face, tn, .25)
    e = unit(N.cross(d, face))
    for at, sg in ((.28, 1.), (.50, -1.)): kites(A + d * (l * at)[:, None], unit(d * .85 + e * (sg * r.uniform(.5, .9, len(i)))[:, None]), l * .52 * (1.15 - at) * r.uniform(.8, 1.2, len(i)), l * .10, face, tn, .4, True)
def boughs(r, X, R, mid, thick, span, air): # where the crown gathers: middles that keep apart, each with its size; those within hold a small one
    t = N.flatnonzero(R <= thick); t = t[X[t][:, 2] >= N.quantile(X[t][:, 2], .012)]; far = N.linalg.norm((X[t] - mid) / N.maximum(N.ptp(X[t], 0), 1), axis=1); far /= far.max(); taken = []
    for i in r.permutation(len(t)):
        if all(N.sum((X[t[i]] - X[t[j]]) ** 2) > (span * 1.42) ** 2 for j in taken): taken.append(i)
    first = len(taken); open_ = cKDTree(X[t[taken]]).query(X[t])[0] > span * air # what is left between and beyond them, the top above all, gets small ones
    for i in r.permutation(N.flatnonzero(open_)):
        if all(N.sum((X[t[i]] - X[t[j]]) ** 2) > (span * .9) ** 2 for j in taken[first:]): taken.append(i)
    far = far[taken]; C = X[t[taken]]; return C, span * N.where(N.arange(len(C)) < first, r.uniform(.66, 1.06, len(C)) * N.where(far > .5, 1., .85), r.uniform(.42, .6, len(C))), far
def dress(f, r, X, par, R, way, how, look, n, per, size, twig_, mat, mid, droop=.25, thick=1.2, span=None, flat=.62, within=.10, fill=.36, fill_size=1.4, air=1.22, **kw):
    """Sprigs on the thin wood. how: leaf, pin (feathered), spray, tuft. They stand in boughs, with air between them: spread evenly over the wood they made a thin shell round an empty crown.
    span: half the width of a bough; flat: its height to that; within: share of the sprigs on the wood inside; fill: share of the leaves, deep in the boughs, that are larger and of few corners; air: how far from a bough, in spans, the wood may stay bare"""
    if how == 'spray':
        thin_ = N.flatnonzero(R <= thick); out = N.linalg.norm((X[thin_] - mid) / N.maximum(N.ptp(X, 0), 1), axis=1); p = .25 + out / out.max(); i = r.choice(thin_, n, p=p / p.sum()); P = X[i] + r.normal(0, 3, (n, 3)); D = unit(way[i] * .7 + unit(P - mid) * .55 + r.normal(0, .55, (n, 3)) - UP * droop); L = twig_ * r.uniform(.6, 1.3, n)
        tone = r.integers(0, 4, n); U = unit(UP * .6 + r.normal(0, .55, (n, 3)) + unit(P - mid) * .4); sprays(f, r, look[1], P, D, U, L, mid, tone=tone, **kw); return
    span = span or .115 * (N.ptp(X[:, 0]) + N.ptp(X[:, 1])) / 2 + 22; C, S_, far = boughs(r, X, R, mid, thick, span, air); K = len(C); thin_ = N.flatnonzero((R <= thick) & (X[:, 2] >= N.quantile(X[R <= thick][:, 2], .012))); gap = cKDTree(C).query(X[thin_])[0] / span; bare = thin_[gap > .85]; share = S_ ** 2 * (.45 + .55 * far); b = r.choice(K, n, p=share / share.sum()); inner = r.random(n) < within; stray = ~inner & (r.random(n) < min(.12, len(bare) * 1.2 / n)) # ends of wood that no bough covers: a sprig here and there, or they stood out as bare wires
    ball = unit(r.normal(0, 1, (n, 3)) + UP * .35); deep = r.random(n) ** .5; c = C[b] - UP * (S_[b] * flat * .25)[:, None]; aim = c + ball * N.array((1, 1, flat)) * (S_[b] * deep)[:, None]; room = N.array((1, 1, .3)) * twig_ * .3; aim = N.clip(aim, X.min(0) - room, X.max(0) + room) # the crown keeps its size
    wood_ = N.flatnonzero(R <= max(thick * 2.2, 2.6)); foot = wood_[cKDTree(X[wood_]).query(aim)[1]]; lone = N.flatnonzero((R <= thick * 4 + 1) & (X[:, 2] > X[R <= thick][:, 2].min() + 20)); near = N.linalg.norm((X[lone] - mid) / N.maximum(N.ptp(X, 0), 1), axis=1); q = N.exp(-(near / near.max() / .42) ** 2) + .02
    foot = N.where(inner, r.choice(lone, n, p=q / q.sum()), foot); foot = N.where(stray, r.choice(bare, n), foot) if len(bare) else foot; own_ = inner | stray; aim = N.where(own_[:, None], X[foot] + unit(r.normal(0, 1, (n, 3)) + UP * .3) * twig_ * .5, aim); deep = N.where(own_, 1., deep)
    P = X[foot] + r.normal(0, 1.2, (n, 3)); go = aim - P; reach = N.linalg.norm(go, axis=1); dome = unit(aim - (c - UP * (S_[b] * .35)[:, None])); dome = N.where(own_[:, None], unit(aim - mid + UP * 60), dome); D = unit(unit(go) * N.clip(reach / twig_, .3, 1.3)[:, None] + dome * .5 + way[foot] * .25 + r.normal(0, .32, (n, 3)) - UP * droop * .55); L = N.clip(reach * 1.0 + twig_ * .45, twig_ * .7, twig_ * 2.3) * r.uniform(.8, 1.15, n)
    glow = unit(dome * .65 + unit(P - mid) * .45 + UP * .12); side = unit(N.cross(D, glow + UP * .4 + r.normal(0, .3, (n, 3)))); U = unit(N.cross(side, D)); w = N.clip(L * .02, .35, .9); blades(f, r, BROWN, P, D, L, w, mid, .2, two=True)
    mood = r.choice(4, K, p=(.36, .30, .18, .16))[b]; mood = N.where(r.random(n) < .6, mood, r.integers(0, 4, n)); mood = N.where((deep < .5) | inner, N.where(r.random(n) < .6, 2, mood), mood); j = N.repeat(N.arange(n), per); k = N.tile(N.arange(per), n)
    if how == 'tuft': # needles round the twig
        s = 1 - .8 * r.random(len(j)) ** 1.25 ; a = r.uniform(0, 2 * pi, len(j)); away = side[j] * N.cos(a)[:, None] + U[j] * N.sin(a)[:, None]; blades(f, r, look[1], P[j] + D[j] * (L[j] * s)[:, None], away * .8 + D[j] * r.uniform(.3, 1, len(j))[:, None], size * r.uniform(.7, 1.2, len(j)), look[2], mid, .62, tone=mood[j], round_=glow[j]); return foot
    tone = N.where(r.random(len(j)) < .72, mood[j], r.integers(0, 4, len(j)))
    if how == 'pin': s = .18 + .8 * (k // 2 + .5) / ((per + 1) // 2); sg = N.where(k % 2, 1., -1.); d = D[j] * .45 + side[j] * sg[:, None] - UP * .22; u_ = U[j] + glow[j] * .4 + r.normal(0, .18, (len(j), 3)); l = size * (1 - .35 * N.abs(s - .5)) * r.uniform(.85, 1.1, len(j)); P_ = P[j] + D[j] * (L[j] * s)[:, None] - UP * (L[j] * s ** 2 * .22)[:, None]; big_ = N.zeros(len(j), bool)
    else: s = 1 - .92 * ((per - 1 - k + r.random(len(j))) / per) * N.minimum(1, twig_ * 1.25 / L[j]); sg = N.where(k % 2, 1., -1.); d = D[j] * (.35 + s[:, None]) + side[j] * (sg * (1.25 - s * .6))[:, None] - UP * droop * .9 + r.normal(0, .3, (len(j), 3)); u_ = glow[j] * .95 + UP * .45 + r.normal(0, .36, (len(j), 3)); l = size * r.uniform(.68, 1.2, len(j)); P_ = P[j] + D[j] * (L[j] * s)[:, None]; big_ = r.random(len(j)) < fill * N.where(deep[j] < .7, 1.9, .15)
    for take, much, cut in ((~big_, 1., kw.get('corners', 7)), (big_, fill_size, 7 if kw.get('corners', 7) > 8 else min(5, kw.get('corners', 7)))):
        if take.any(): leaves(f, r, look, P_[take], d[take], u_[take], l[take] * much, mid, tone=tone[take], round_=glow[j][take], **{**kw, 'corners': cut})
    return foot
def strands(f, r, X, way, i, L, look, size, gap, mid, mat): # long thin twigs that hang, with their leaves
    for k in i:
        l = L * r.uniform(.55, 1.15); l = min(l, X[k][2] - 45); 
        if l < 40: continue
        s = N.linspace(0, 1, 9); o = unit(way[k] * N.array((1, 1, 0)) + r.normal(0, .3, 3) * N.array((1, 1, 0))); P = X[k] + o * (34 * N.sqrt(s) + 10 * N.sin(s * 5 + k))[:, None] - UP * (l * s ** 1.15)[:, None]; tube(f, mat, P, .5 - .35 * s, 3); n = int(l / gap); t = (N.arange(n) + .5) / n; Q = N.stack([N.interp(t, s, P[:, a]) for a in range(3)], 1); a = r.uniform(0, 2 * pi, n); leaves(f, r, look, Q, N.stack([N.cos(a) * .5, N.sin(a) * .5, -1 + 0 * a], 1), N.stack([N.cos(a), N.sin(a), .6 + 0 * a], 1), size * r.uniform(.7, 1.15, n), mid, corners=6)
def fruit(f, r, X, par, R, n, size, colour, cluster=7, hang=6.): # berries in clusters
    i = r.choice(N.flatnonzero(R < .9), n); P = N.repeat(X[i] - UP * hang, cluster, 0) + r.normal(0, size * 1.3, (n * cluster, 3)); a = N.arange(3) * 2 * pi / 3; ring = N.stack([N.cos(a), N.sin(a), 0 * a], 1); O = N.concatenate([[UP], ring, [-UP]]); f.add(blade_of(colour), P[:, None] + O[None] * size, [(0, 1, 2), (0, 2, 3), (0, 3, 1), (4, 2, 1), (4, 3, 2), (4, 1, 3)], N.full((len(P), 5, 2), (.125, .8)), N.broadcast_to(O, (len(P), 5, 3)))

def tree(seed, H, wide, bole, shape, R0, skin, how='leaf', look=None, n=2600, per=8, size=11., twig=26., points=1500, seg=None, droop=.25, lean=0., wander=.25, kill=2., sag=0., stems=1, spread=0., thick=1.2, snow=0., tip=.45, berries=None, hanging=None, flare=.8, bottle=0., roots_=7, fine=1500, tile=110., **kw):
    r = N.random.default_rng(seed); f = Net(); seg = seg or max(9., H / 62); mat = bark(*skin) if isinstance(skin, tuple) else bark(skin); X, par = crown(r, H, wide, bole, shape, seg, points, lean, sag, wander, kill, stems, spread); R, way, load = wood(f, r, X, par, R0, mat, tip, flare, roots_, tile, bottle); mid = N.array((lean * H * .5, 0, bole + (H - bole) * .42))
    if look and how in ('leaf', 'pin'): size, n = size * 1.6, int(n * 1.3) # a little larger than life: a real crown has ten times as many
    if look and how == 'tuft': look, size, per, n = (*look[:2], look[2] * 2.4), size * 1.6, int(per * 1.35), int(n * 1.485)
    if look and how == 'spray': n, twig = int(n * 1.894), twig * .82
    leafy = None
    if look and how != 'spray' and shape in ('cone', 'column'): kw.setdefault('air', .95) # a narrow top with one gap in it is a tuft on a bare wire
    if look: leafy = dress(f, r, X, par, R, way, how, look, n, per, size, twig, mat, mid, droop, thick, **kw)
    fine = int(fine * .97)
    if fine: # the finest twigs
        t = N.flatnonzero(R < max(1., tip * 1.4)); i = r.choice(t if leafy is None else N.union1d(leafy, leafy), fine); D = unit(way[i] + r.normal(0, .5, (fine, 3)) + UP * (.15 - sag)); L = r.uniform(14, 34, fine) * (H / 1000) ** .3; j = N.repeat(N.arange(fine), 3); s = r.uniform(.2, .9, len(j)); blades(f, r, BROWN, X[i], D, L, .8, mid, .2, two=True); blades(f, r, BROWN, X[i][j] + D[j] * (L[j] * s)[:, None], D[j] + r.normal(0, .55, (len(j), 3)), L[j] * .5, .55, mid, .2)
    if snow: snowed(f, r, X, par, R, .3, snow)
    if berries: fruit(f, r, X, par, R, *berries)
    if hanging: i = r.choice(N.flatnonzero((R < 1.4) & (X[:, 2] > H * .45)), hanging[0]); strands(f, r, X, way, i, hanging[1], hanging[2], hanging[3], hanging[4], mid, mat)
    f.done()

# ---- palms and their like
def ringed(): return once('palmbark', lambda: _palm())
def _palm(): # rings round a grey trunk
    n = 1024; f = cloud(n, 1.5, (1, 5), 9); g = cloud(n, 1.4, (4, 1), 11); y = N.arange(n)[:, None] / n; w = (y * 11 + .05 * (g - .5)) % 1; ring = N.exp(-(w / .09) ** 2) + N.exp(-((w - 1) / .05) ** 2); im = N.array((.40, .345, .275)) * (.62 + .7 * f)[..., None] * (1 - .55 * N.clip(ring, 0, 1))[..., None]; h = f * 5 + 9 * w - 6 * ring; gy, gx = N.gradient(h); q = N.dstack([-gx, gy, N.ones_like(h) * 1.6]); q /= N.linalg.norm(q, axis=2, keepdims=True); return surface('PalmBark', picture(save(im, 'tree_palm_c.jpg')), picture(save(q * .5 + .5, 'tree_palm_n.jpg'), data=True), None, k=.9)
def frond(f, r, at, az, rise, L, tones, mid, pairs=46, leaf_l=46., sag=.9, stiff=.55, w=3.4): # a feather: its rib bends down, the leaflets hang from it
    s = N.linspace(0, 1, 15); o = N.array((cos(az), sin(az), 0)); e = rise - sag * s ** 1.4 * 1.5; d = o[None] * N.cos(e)[:, None] + UP * N.sin(e)[:, None]; P = at + N.concatenate([[N.zeros(3)], N.cumsum(d[:-1], 0)]) * L / 14; tube(f, flat_rib(tones), P, 2.1 * (1 - s) ** .8 + .35, 4); t = N.repeat(.12 + .87 * (N.arange(pairs) + .5) / pairs, 2); g = N.tile((1., -1.), pairs); Q = N.stack([N.interp(t, s, P[:, k]) for k in range(3)], 1); T = unit(N.stack([N.interp(t, s, d[:, k]) for k in range(3)], 1)); side = unit(N.cross(T, UP)); nn = N.cross(side, T)
    l = leaf_l * N.sin(N.clip(t * 1.05 + .08, 0, 1) * pi) ** .55 * r.uniform(.85, 1.1, len(t)); way = side * g[:, None] + T * (.5 + .7 * t)[:, None] + nn * r.uniform(.05, .5, len(t))[:, None]; blades(f, r, tones, Q, way, l, w, mid, .35, 1 - stiff, tone=N.full(len(t), r.integers(0, 4)), two=True)
def flat_rib(tones): return once(f'rib{tones[0]}', lambda: flat(f'PalmRib{sum(tones[0])}', tuple(float(v) for v in line(tones[3])), .7))
def palm(seed, H, R0, lean, n, L, tones, dead=7, pairs=46, leaf_l=46., stubs=True, fan=False, bulge=0., heads=((0., 0., 1.),), sag=.9, w=3.4, clump=1):
    r = N.random.default_rng(seed); f = Net(); m = ringed(); az = r.uniform(0, 6)
    for c in range(clump):
        a = 2 * pi * c / clump + az; base = N.array((cos(a), sin(a), 0)) * (R0 * 2.4 if clump > 1 else 0); lean_ = lean * (1.6 if clump > 1 else 1); h = H * (1 if c == 0 else r.uniform(.55, .85)); s = N.linspace(-.03, 1, 34); o = N.array((cos(a), sin(a), 0)); P = base + o * (lean_ * h * N.clip(s, 0, 1) ** .8 * (1 - .35 * N.clip(s, 0, 1)))[:, None] + UP * (h * s)[:, None]; R = R0 * (.78 + .5 * N.exp(-N.maximum(s, 0) * 16) + bulge * N.exp(-((s - .45) / .2) ** 2)) * (1 - .12 * N.clip(s, 0, 1)); tube(f, m, P, R, 18, 60., lambda P_, th: 1 + .03 * N.sin(th * 7 + P_[:, 2][:, None] / 5))
        for k in range(16): g = r.uniform(0, 2 * pi); q = base + N.array((cos(g), sin(g), 0)) * R0 * .9; e = N.array((cos(g), sin(g), 0)); t = N.linspace(0, 1, 5); tube(f, m, q + e * (R0 * 1.1 * t)[:, None] + UP * (R0 * .5 * (1 - t) - 12 * t)[:, None], 2.4 - 1.2 * t, 4, 60.)
        tops = [(P[-1], P[-1] - P[-3], 1.)]
        if len(heads) > 1: # forks: a doum palm
            tops = []; start = P[-1]
            for x, y, k in heads: t = N.linspace(0, 1, 9); Q = start + N.array((x, y, 0)) * (N.sin(t * pi / 2) * h * .30)[:, None] + UP * (t * h * .34 * k)[:, None]; tube(f, m, Q, R0 * (.72 - .1 * t), 12, 60.); tops.append((Q[-1], Q[-1] - Q[-2], .8))
        for top, d, k in tops:
            mid = top + UP * 20
            if stubs: # the feet of old leaves
                j = N.arange(90); g = j * 2.4; z = -j * 1.5 * R0 / 16; e = N.stack([N.cos(g), N.sin(g), 0 * g], 1); q = top + e * R0 * .7 + UP * z[:, None]; blades(f, r, STRAW, q, e * .7 + UP, N.full(90, R0 * .95), R0 * .55, mid, .3, two=True)
            for i in range(n + dead):
                g = i * 2.39996 + r.normal(0, .1); old = i >= n; u = i / n; rise = (1.35 - 1.25 * u if not old else r.uniform(-1.25, -.75)); tn = STRAW if old else tones; l = L * k * (r.uniform(.85, 1.08) if not old else .8)
                if not fan: frond(f, r, top + UP * (-u * R0 * .8), g, rise, l, tn, mid, pairs, leaf_l * k, sag if not old else .35, w=w)
                else: # a stalk and a round fan at its end
                    o = N.array((cos(g) * cos(rise), sin(g) * cos(rise), sin(rise))); e = top + o * l * .5 - UP * l * .04; tube(f, flat_rib(tn), N.stack([top, (top + e) / 2 + UP * 3, e]), N.array((1.6, 1.3, 1.)), 4); side = unit(N.cross(o, UP)); nn = N.cross(side, o); q = N.linspace(-2.1, 2.1, 30); blades(f, r, tn, N.repeat(e[None], 30, 0), o * N.cos(q)[:, None] + side * N.sin(q)[:, None] + nn * .18, l * .5 * (1 - .10 * N.abs(q)), l * .062, mid, .3, .28 if not old else .5, tone=N.full(30, r.integers(0, 4)), two=True)
    f.done()
def rosette(seed, H, wide, bole, R0, skin, tones, size, w, per, shape='umbrella', points=90, seg=26, tip=7., n=None, droop=0., dead=0, tile=110., **kw): # thick arms, each with a head of stiff blades: dragon trees, joshua trees
    r = N.random.default_rng(seed); f = Net(); mat = bark(*skin); X, par = crown(r, H, wide, bole, shape, seg, points, 0, -.12, .16, 1.6); R, way, load = wood(f, r, X, par, R0, mat, tip, .5, 7, tile, thin_=2.); mid = N.array((0, 0, bole)); ends = N.flatnonzero(N.bincount(par[par >= 0], minlength=len(X)) == 0)
    for i in ends:
        a = N.arange(per) * 2.4; e = N.linspace(1.4, -.35, per); P = X[i] + way[i] * r.uniform(-14, 6, per)[:, None]; blades(f, r, tones, P, N.stack([N.cos(a) * N.cos(e), N.sin(a) * N.cos(e), N.sin(e)], 1), size * r.uniform(.8, 1.1, per), w, X[i] - UP * 20, .4, droop, two=True)
        if dead: a = r.uniform(0, 6.3, dead); P = X[i] - way[i] * r.uniform(8, 60, dead)[:, None]; blades(f, r, STRAW, P, N.stack([N.cos(a), N.sin(a), -1.6 + 0 * a], 1), size * r.uniform(.6, .9, dead), w, X[i], .3, .1, two=True)
    f.done()

# The kinds of tree (species.py). T(name, seed, height, half width of the crown, bole, shape of the crown, radius of the trunk, bark, ...), centimetres
def T(name, *a, **k): pieces['Tree_' + name] = lambda: tree(*a, **k)
def turned(name, seed, *a, look, tones, **k): # the same kind in other seasons: green, and under the names given with other tones; None: bare; snow: a number
    T(name, seed, *a, look=look, **k)
    for i, (more, t, snow) in enumerate(tones): T(name + more, seed + 1 + i, *a, look=None if t is None else (look[0], t, *look[2:]), snow=snow, **{**k, **({'fine': 6500 if name != 'Birch' else 5950, 'tip': .7, 'points': int(k.get('points', 1500) * 1.35)} if t is None else {})})
# old wood and meadow
turned('Birch', 10, 1350, 290, 330, 'oval', 13, 'birch', look=('LeafSet014', FRESH), n=5250, per=12, size=5.4, corners=4, points=1500, sag=.10, droop=.55, wander=.2, tones=[('Autumn', YELLOW, 0), ('Snow', None, 1.)])
turned('Oak', 20, 1250, 620, 260, 'wide', 38, ('Bark001', (.95, .88, .78)), look=('LeafSet016', GREEN), n=4800, per=11, size=8.5, corners=6, points=2100, wander=.38, tones=[('Autumn', BROWN, 0), ('Snow', None, 1.)])
turned('Maple', 30, 1200, 440, 260, 'round', 24, 'Bark002', look=('LeafSet010', GREEN), n=3800, per=10, size=10, points=1700, corners=9, tones=[('Autumn', ORANGE, 0), ('Red', RED, 0)])
turned('Beech', 40, 1550, 480, 420, 'oval', 30, ('Bark005', (2.1, 2.0, 1.9), .4), look=('LeafSet024', GREEN), n=4500, per=12, size=7.4, corners=5, points=1900, tones=[('Autumn', ORANGE, 0), ('Copper', PURPLE, 0)])
T('Hornbeam', 50, 1050, 400, 180, 'oval', 21, ('Bark008', (.9, .9, .95), .4), look=('LeafSet011', GREEN), n=2900, per=8, size=11, points=1600, wander=.32)
T('Elm', 55, 1450, 520, 380, 'vase', 29, ('Bark001', (.85, .78, .68)), look=('LeafSet001', DARK), n=3200, per=8, size=11, points=1800)
T('Linden', 60, 1350, 430, 240, 'oval', 27, 'Bark012', look=('LeafSet004', GREEN), n=5000, per=10, size=8, corners=6, points=1700, sag=.06)
T('Alder', 65, 1150, 300, 220, 'cone', 15, ('Bark002', (.62, .58, .54)), look=('LeafSet009', DARK), n=2700, per=7, size=11, points=1400, stems=2, spread=.18)
T('Willow', 70, 950, 460, 180, 'round', 30, ('Bark001', (.88, .8, .66)), look=('LeafSet013', GREYGREEN), n=3400, per=9, size=15, points=1600, corners=6, wander=.35)
T('WeepingWillow', 72, 1050, 520, 230, 'umbrella', 34, ('Bark001', (.9, .82, .68)), look=('LeafSet013', FRESH), n=870, per=8, size=15, points=1300, corners=6, hanging=(420, 430, ('LeafSet013', FRESH), 15, 8.5))
T('Ash', 75, 1450, 430, 380, 'oval', 25, ('Bark012', (1.0, 1.0, 1.0), .5), how='pin', look=('LeafSet018', GREEN), n=2100, per=11, size=11, twig=34, points=1500, corners=6)
turned('Rowan', 80, 720, 240, 150, 'oval', 9, ('Bark007', (.8, .78, .72), .5), how='pin', look=('LeafSet011', GREEN), n=1300, per=13, size=8, twig=24, points=1000, corners=6, berries=(149, 1.1, ((190, 44, 20),) * 4, 12), tones=[('Snow', None, .9)])
T('Poplar', 85, 1900, 190, 160, 'column', 23, ('Bark002', (.85, .82, .76), .3), look=('LeafSet023', GREEN), n=3300, per=8, size=10, points=1900, sag=-.45, droop=.1, seg=24)
turned('Aspen', 90, 1250, 270, 420, 'oval', 13, ('Bark007', (1.05, 1.05, 1.0), .5), look=('LeafSet023', FRESH), n=4500, per=12, size=5.3, corners=5, points=1300, tones=[('Autumn', YELLOW, 0)])
T('CherryBloom', 95, 720, 390, 170, 'vase', 17, ('Bark010', (.62, .5, .46), .3), look=('LeafSet009', PINK), n=3800, per=9, size=7, twig=20, points=1300, corners=6)
T('Apple', 100, 520, 300, 130, 'wide', 13, ('Bark006', (.8, .74, .68), .5), look=('LeafSet022', GREEN), n=2100, per=8, size=10, points=1000, wander=.42, corners=6, berries=(90, 3.6, ((168, 46, 28),) * 4, 1, 8))
T('Hawthorn', 105, 480, 230, 70, 'round', 9, ('Bark006', (.75, .7, .62), .5), look=('LeafSet030', DARK), n=2270, per=8, size=8, twig=18, points=1100, wander=.45, stems=3, spread=.4, berries=(120, 1.1, ((150, 30, 22),) * 4, 6))
T('Plane', 110, 1650, 580, 480, 'oval', 36, 'Bark009', look=('LeafSet021', GREEN), n=2800, per=7, size=18, points=1700, corners=11)
T('Walnut', 115, 1150, 540, 220, 'wide', 27, ('Bark002', (.95, .95, .95), .5), how='pin', look=('LeafSet018', GREEN), n=1900, per=9, size=15, twig=38, points=1500, corners=6)
T('Chestnut', 120, 1450, 560, 260, 'round', 38, ('Bark014', (.9, .85, .8), .3), look=('LeafSet005', DARK), n=2700, per=8, size=18, points=1700)
T('Hazel', 125, 480, 270, 40, 'vase', 5, ('Bark003', (.9, .85, .75)), look=('LeafSet009', GREEN), n=2000, per=7, size=11, points=1000, stems=7, spread=.42, roots_=5)
T('RedOak', 130, 1400, 500, 330, 'round', 29, ('Bark011', (.75, .73, .7), .4), look=('LeafSet030', RED), n=3000, per=8, size=16, points=1700, corners=11)
T('SweetgumAutumn', 135, 1300, 330, 260, 'cone', 20, ('Bark002', (.8, .78, .75), .4), look=('LeafSet028', RED), n=2800, per=7, size=13, points=1500, corners=10, tones_own=.75)
T('Magnolia', 140, 780, 340, 130, 'round', 16, ('Bark005', (2.2, 2.1, 1.95), .4), look=('LeafSet022', DARK), n=2100, per=8, size=18, points=1100, corners=6, berries=(70, 6.5, ((240, 228, 214),) * 4, 2, -8))
T('Ivied', 145, 1100, 420, 300, 'round', 25, 'Bark016', look=('LeafSet029', DARK), n=3000, per=8, size=11, points=1500)
T('BareOld', 150, 1150, 560, 240, 'wide', 36, ('Bark015', (.85, .85, .85), .5), fine=5200, points=1700, wander=.5)
# needles
T('Larch', 200, 1650, 300, 220, 'cone', 20, ('Bark014', (.85, .78, .72), .3), how='tuft', look=('', ((112, 138, 58), (128, 152, 70), (96, 122, 50), (140, 158, 84)), 1.), n=4200, per=20, size=6.5, twig=30, points=1900, sag=.12, droop=.35)
T('LarchAutumn', 201, 1550, 290, 240, 'cone', 19, ('Bark014', (.85, .78, .72), .3), how='tuft', look=('', YELLOW, 1.), n=4200, per=20, size=6.5, twig=30, points=1900, sag=.12, droop=.35)
T('LarchSnow', 202, 1600, 280, 260, 'cone', 19, ('Bark014', (.8, .75, .7), .4), fine=6500, points=2500, tip=.7, sag=.12, snow=1.2)
T('Cedar', 205, 1550, 640, 220, 'wide', 40, ('Bark012', (.8, .75, .7), .4), how='tuft', look=('', ((52, 74, 52), (64, 88, 62), (42, 62, 46), (82, 102, 78)), 1.9), n=4800, per=20, size=10.5, twig=32, flat=.26, points=2100, sag=-.02, droop=-.05)
T('StonePine', 210, 1350, 520, 560, 'umbrella', 27, ('Bark004', (.95, .8, .7)), how='tuft', look=('', ((58, 82, 38), (72, 96, 44), (46, 68, 32), (92, 112, 54)), .8), n=3600, per=22, size=13, twig=22, points=1500, droop=-.2)
T('BlackPine', 212, 1200, 380, 380, 'oval', 23, ('Bark004', (.75, .68, .62), .3), how='tuft', look=('', ((40, 60, 32), (52, 74, 38), (32, 50, 28), (66, 86, 46)), .9), n=3300, per=22, size=14, twig=22, points=1300, wander=.42)
T('Cypress', 215, 1350, 130, 40, 'column', 17, ('Bark013', (.85, .78, .7), .4), how='spray', look=('LeafSet019', DARK), n=5200, twig=52, points=1700, sag=-.5, droop=-.5, seg=20, fine=200)
T('Thuja', 220, 950, 210, 20, 'cone', 16, ('Bark014', (.9, .8, .72)), how='spray', look=('LeafSet019', GREEN), n=5200, twig=50, points=1600, sag=-.1, droop=.05, fine=200)
T('Juniper', 225, 420, 170, 15, 'column', 9, ('Bark014', (.85, .8, .75), .3), how='spray', look=('LeafSet019', OLIVE), n=3800, twig=32, points=1100, sag=-.2, droop=-.25, stems=3, spread=.25, fine=200)
T('Yew', 230, 850, 420, 60, 'round', 30, ('Bark014', (.95, .72, .62)), how='spray', look=('LeafSet019', ((30, 48, 26), (38, 58, 30), (24, 40, 22), (50, 70, 34))), n=5000, twig=46, points=1700, wander=.35, fine=200, stems=3, spread=.2)
T('ThujaSnow', 235, 800, 190, 20, 'cone', 14, ('Bark014', (.85, .78, .72), .2), how='spray', look=('LeafSet019', ((52, 70, 50), (232, 238, 244), (44, 60, 44), (222, 230, 240))), n=4600, twig=48, points=1500, droop=.35, fine=200, snow=1.)
# the dry land
T('Acacia', 300, 720, 520, 330, 'umbrella', 20, ('Bark012', (1.0, .92, .8), .3), how='pin', look=('LeafSet018', ((104, 112, 54), (118, 126, 62), (90, 98, 46), (134, 138, 78))), n=2700, per=14, size=4.6, twig=16, points=1300, wander=.4, droop=0, corners=4)
T('AcaciaYoung', 301, 380, 260, 120, 'umbrella', 9, ('Bark012', (1.05, .98, .85), .3), how='pin', look=('LeafSet018', ((112, 118, 60), (126, 132, 70), (96, 104, 52), (140, 142, 84))), n=1500, per=14, size=4.2, twig=14, points=800, wander=.4, droop=0, corners=4)
T('AcaciaDead', 302, 640, 430, 270, 'umbrella', 18, ('Bark015', (1.05, 1.0, .95), .6), fine=2600, points=900, wander=.5)
T('Tamarisk', 305, 420, 270, 40, 'round', 8, ('Bark002', (.9, .75, .62)), how='tuft', look=('', GREYGREEN, .5), n=4200, per=18, size=4, twig=36, points=1200, sag=.1, droop=.5, stems=5, spread=.45)
T('Saxaul', 310, 460, 300, 45, 'round', 19, ('Bark015', (1.0, .95, .85), .5), how='tuft', look=('', ((116, 124, 78), (130, 136, 92), (102, 110, 66), (146, 150, 108)), .45), n=2300, per=12, size=13, twig=20, points=900, wander=.6, droop=.35, stems=2, spread=.5)
T('SaxaulDead', 311, 340, 260, 40, 'round', 17, ('Bark015', (1.15, 1.1, 1.05), .7), fine=1500, points=520, wander=.7, stems=2, spread=.6)
T('Olive', 315, 560, 330, 130, 'round', 32, ('Bark016', (1.0, .95, .9), .6), look=('LeafSet013', OLIVE), n=3500, per=10, size=8, twig=22, points=1300, wander=.45, corners=5, flare=1.3)
T('Mesquite', 320, 500, 380, 80, 'wide', 15, ('Bark001', (.8, .68, .56)), how='pin', look=('LeafSet018', ((96, 110, 52), (108, 122, 60), (82, 96, 44), (126, 136, 76))), n=2500, per=16, size=5, twig=22, points=1200, wander=.45, droop=.5, corners=4, stems=2, spread=.5)
T('PaloVerde', 325, 520, 340, 90, 'vase', 12, ('Bark008', (.85, 1.05, .6)), how='pin', look=('LeafSet018', ((150, 152, 64), (166, 164, 72), (132, 138, 58), (190, 176, 70))), n=2000, per=12, size=3.6, twig=22, points=1300, droop=.2, corners=4, stems=2, spread=.4)
T('Baobab', 330, 1050, 560, 620, 'umbrella', 118, ('Bark005', (2.5, 2.2, 1.95), .3), look=('LeafSet018', GREEN), n=1500, per=7, size=12, twig=20, points=700, seg=24, tip=2.2, thick=4., wander=.5, corners=5, flare=.35, bottle=.22, tile=200)
T('Mulga', 335, 480, 250, 60, 'vase', 8, ('Bark002', (.85, .72, .62), .2), look=('LeafSet013', GREYGREEN), n=2100, per=8, size=9, twig=18, points=900, stems=5, spread=.45, corners=5, droop=-.3)
pieces['Tree_DragonTree'] = lambda: rosette(340, 620, 340, 260, 33, ('Bark005', (1.45, 1.32, 1.15), .5), ((88, 108, 78), (102, 122, 90), (74, 94, 66), (118, 134, 104)), 62, 4., 46, points=150)
pieces['Tree_Joshua'] = lambda: rosette(345, 560, 210, 190, 21, ('Bark012', (.95, .85, .72), .3), ((104, 116, 76), (118, 128, 88), (90, 102, 64), (134, 142, 104)), 34, 3., 54, 'round', 60, 22, 9., dead=46)
pieces['Tree_DatePalm'] = lambda: palm(350, 760, 22, .06, 36, 370, ((104, 116, 74), (118, 130, 86), (90, 102, 62), (134, 142, 104)), dead=9, pairs=56, leaf_l=50, w=5.2)
pieces['Tree_DatePalmClump'] = lambda: palm(351, 520, 17, .22, 28, 310, ((104, 116, 74), (118, 130, 86), (90, 102, 62), (134, 142, 104)), dead=6, pairs=48, leaf_l=46, w=5., clump=3)
pieces['Tree_DoumPalm'] = lambda: palm(352, 400, 16, .05, 18, 190, OLIVE, dead=5, fan=True, stubs=False, heads=((.8, .2, 1.), (-.6, .55, .9), (-.1, -.8, 1.1)))
pieces['Tree_FanPalm'] = lambda: palm(353, 740, 26, .03, 34, 240, GREEN, dead=26, fan=True)
pieces['Tree_CoconutPalm'] = lambda: palm(354, 1150, 14, .34, 24, 400, FRESH, dead=3, pairs=56, leaf_l=62, stubs=False, sag=1.05, w=6.)
pieces['Tree_DwarfPalm'] = lambda: palm(355, 110, 10, .1, 22, 120, GREYGREEN, dead=7, fan=True, clump=3)

if __name__ == '__main__': run(('Tree_',))
