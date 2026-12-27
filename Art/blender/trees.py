"""Pines and saplings light enough for the game, from Poly Haven's scans of millions of triangles.
    python Art/blender/trees.py [-- PineA ...]     (after Tools/fetch_polyhaven.py)
The needles stand in shoots: where the scan has a handful of them, a tuft of slender opaque blades (pine) or a flat spray, toothed like a comb, (fir) is set, with the scan's own needles
on it, dark between them; some of the scan's needles stay as single blades and roughen the edge. One blade for each needle, as it was, covered too little: bare wood in a haze.
Nothing has to be cut out by a mask; twigs, cones and trunk are thinned.
The trunk's material has "trunk" or "bark" in its name: Tools/tree_sockets.py and Tools/notch_fx.py find it by that."""
import json, math, sys
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
import cv2
from mathutils.geometry import tessellate_polygon
from scipy.ndimage import distance_transform_edt, binary_closing, binary_fill_holes, label
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]; SRC, OUT, MADE = ROOT / 'Art/polyhaven', ROOT / 'Art/genesis/found', ROOT / 'Art/polyhaven/made'; MADE.mkdir(exist_ok=True); only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
#        scan, which, single needles left, shoots, their length, share left of branches / trunk, blades of a shoot and how wide each is
TREES = {'PineA': ('pine_tree_01', 0, 5000, 4250, .33, .6, .5, (15, .016)), 'PineB': ('pine_tree_01', 1, 5000, 4250, .30, .8, .5, (15, .0155)), 'PineC': ('pine_tree_01', 2, 5000, 4250, .32, .7, .8, (15, .016)),
         'PineYoungA': ('pine_sapling_medium', 0, 10000, 1100, .32, .7, 1., (24, .0095)), 'PineYoungB': ('pine_sapling_medium', 1, 11500, 960, .30, .8, 1., (26, .009)), 'PineYoungC': ('pine_sapling_medium', 2, 12000, 780, .27, 1., 1., (28, .0085)),
         'FirYoungA': ('fir_sapling_medium', 0, 8400, 1800, .42, 1., 1., (30, .027)), 'FirYoungB': ('fir_sapling_medium', 1, 12000, 1400, .40, 1., 1., (30, .026)), 'FirYoungC': ('fir_sapling_medium', 2, 12000, 1250, .36, 1., 1., (30, .024))}
# where the scan stands on its origin: the middle of all below 40 cm, needles too, as it came out in the models of 0.9.3. With other needles it would come out elsewhere, and the trees in the world would step aside
MIDDLE = {'PineYoungB': (.0776, .0761), 'FirYoungA': (.0414, .0762), 'FirYoungB': (.0830, .1066), 'FirYoungC': (.5880, .5049)}
# the photographed shoots in the picture of the twigs, of 1024 dots a side: left, top, right, bottom, where the foot is
SHOOTS = {'fir': ((311, 407, 662, 796, 'low'), (648, 461, 982, 852, 'low'), (666, 39, 962, 380, 'low'), (192, 46, 441, 321, 'low'), (503, 264, 648, 411, 'low')), 'pine': ((34, 43, 228, 372, 'low'), (665, 348, 961, 533, 'left'))}
# needles lying side by side in the picture: left, right, their feet, their tips (of 1, up), and how wide a piece a blade takes: some three of them, dark between
STRIP = {'pine_tree_01': ((.685, .955, .195, .075, .042),), 'pine_sapling_medium': ((.685, .955, .195, .075, .035),), 'fir_sapling_medium': ((.155, .262, .185, .035, .034),)}
def shoots(kind, corners): # each: its outline (across, along from the foot, in lengths), where that is in the picture, its triangles; and a map of all that lies within an outline
    al = Image.open(next((SRC / kind / 'textures').glob('*twig*alpha*'))).convert('L'); n = al.size[0]; a = np.asarray(al) > 100; k = n / 1024; out = []; within = np.zeros((n, n), bool)
    for x0, y0, x1, y1, foot in SHOOTS['fir' if 'fir' in kind else 'pine']:
        m = np.zeros((n, n), bool); w = tuple(slice(int(p * k), int(q * k)) for p, q in ((y0, y1), (x0, x1))); m[w] = a[w]; m = binary_closing(m, iterations=int((2 if corners > 30 or 'pine' in kind else 4) * k)); lab, c = label(m); m = binary_fill_holes(lab == np.bincount(lab.ravel())[1:].argmax() + 1); within |= m
        c = max(cv2.findContours(m.astype('u1'), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea); e = 1.
        while len(q := cv2.approxPolyDP(c, e, True)) > (corners if y1 - y0 > 200 or foot == 'left' else corners * 2 // 3): e *= 1.06
        q = q[:, 0].astype(float)
        base = np.array(((q[q[:, 1] > q[:, 1].max() - 6 * k][:, 0].mean(), q[:, 1].max()) if foot == 'low' else (q[:, 0].min(), q[q[:, 0] < q[:, 0].min() + 6 * k][:, 1].mean()))); d = q - base; d = np.c_[d[:, 0], -d[:, 1]] if foot == 'low' else np.c_[d[:, 1], d[:, 0]]
        d /= d[:, 1].max(); T = np.array(tessellate_polygon([[Vector((*v, 0)) for v in d]])); out.append((d, np.c_[q[:, 0] / n, 1 - q[:, 1] / n], T))
    return out, within
def read(kind):
    d = SRC / kind; g = json.load(open(d / f'{kind}.gltf')); B = [np.memmap(d / b['uri'], 'u1', 'r') for b in g['buffers']]
    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; c = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]; t = {5126: 'f4', 5125: 'u4', 5123: 'u2'}[a['componentType']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); return np.frombuffer(B[v['buffer']][o:o + a['count'] * c * np.dtype(t).itemsize].tobytes(), t).reshape(-1, c)
    def one(p): V, U = acc(p['attributes']['POSITION']), acc(p['attributes']['TEXCOORD_0']); return np.c_[V[:, 0], -V[:, 2], V[:, 1]], np.c_[U[:, 0], 1 - U[:, 1]], acc(p['indices']).reshape(-1, 3).astype('i8')      # z up
    return g, one
def tones(kind, part, needles): # the scan's pictures; black between the needles is filled from their edge, or the far mips go dark
    res = '1k' if 'medium' in kind or kind == 'fir_tree_01' else '2k'; made = []
    for k in ('diff', 'nor_gl', 'arm'):
        p = SRC / kind / 'textures' / f'{kind}_{part}_{k}_{res}.jpg'
        if not p.exists(): p = next((SRC / kind / 'textures').glob(f'{kind}_{part}_{k}*'))
        if needles:
            q = MADE / f'{kind}_{part}_{k}.jpg'
            im = Image.open(p).convert('RGB'); d = np.asarray(Image.open(SRC / kind / 'textures' / p.name.replace(f'_{k}_', '_diff_')).convert('RGB').resize(im.size)); hole = d.max(-1) < 34; a = np.asarray(im); a = np.clip(a * (np.array((1.32, 1.6, 1.28) if 'pine' in kind else (1.5, 1.6, 1.25)) if k == 'diff' else 1.), 0, 255); i = distance_transform_edt(hole, return_distances=False, return_indices=True); a = a[i[0], i[1]]
            if k == 'diff': # within a shoot it is dark between the needles, but green
                inside = np.asarray(Image.fromarray(shoots(kind, 12)[1]).resize(im.size)) & hole; a = np.where(inside[..., None], cv2.GaussianBlur(a.astype('f4'), (0, 0), 3) * .42, a)
            Image.fromarray(a.astype('u1')).save(q, quality=91)
            p = q
        made.append(p)
    return made
def surface(kind, part, name, needles=False):
    m = bpy.data.materials.new('GX_' + name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; f = tones(kind, part, needles)
    def tex(p, data): n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(str(p)); n.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return n.outputs['Color']
    t.links.new(tex(f[0], False), b.inputs['Base Color']); m.use_backface_culling = not needles
    if needles: b.inputs['Roughness'].default_value = .6; return m      # a blade of three corners: its own normals say more than a picture
    n = t.nodes.new('ShaderNodeNormalMap'); t.links.new(tex(f[1], True), n.inputs['Color']); t.links.new(n.outputs[0], b.inputs['Normal']); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(tex(f[2], True), s.inputs[0]); t.links.new(s.outputs['Green'], b.inputs['Roughness']); return m
def mesh(name, V, U, I, mat, normals=None):
    used, ix = np.unique(I, return_inverse=True); ix = ix.reshape(-1, 3); me = bpy.data.meshes.new(name); me.from_pydata(V[used].tolist(), [], ix.tolist()); me.materials.append(mat); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', U[used][ix].ravel().astype('f')); me.polygons.foreach_set('use_smooth', [True] * len(ix))
    if normals is not None: me.normals_split_custom_set_from_vertices(normals[used].tolist())
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
def facing(P, I, nn): # two sided: the renderer turns the normal over on the back, so the front has to be where the normal looks. Four in ten needles had it the wrong way round and were black
    back = np.einsum('ij,ij->i', np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]), nn[I].sum(1)) < 0; return np.where(back[:, None], I[:, ::-1], I)
def spikes(V, U, lab, which): # each twig drawn anew along its own bend: three sides, running out to a point; short ones straight
    Vs, Us, Is = [], [], []; base = 0; order = np.argsort(lab, kind='stable'); at = np.searchsorted(lab[order], np.r_[which, which + 1]).reshape(2, -1)
    for lo, hi in at.T:
        i = order[lo:hi]; q = V[i]; mid = q.mean(0); way = np.linalg.svd((q - mid)[::max(1, len(q) // 80)], full_matrices=False)[2][0]; t = (q - mid) @ way; e = np.quantile(t, (.06, .94)); wide = [np.linalg.norm((z := q[t <= e[0]] if k_ == 0 else q[t >= e[1]]) - z.mean(0), axis=1).mean() for k_ in (0, 1)]
        if wide[1] > wide[0]: way, t = -way, -t   # the thick end is the foot
        a, b = t.min(), t.max(); cuts = (0., 1.) if b - a < .36 else (0., .5, 1.); s1 = np.cross(way, (.31, .22, .92)); s1 /= np.linalg.norm(s1); s2 = np.cross(way, s1); span = (b - a) / 9; n = 0
        for f in cuts:
            y = a + (b - a) * f; w = np.abs(t - y) < span; w = w if w.sum() > 2 else np.argsort(np.abs(t - y))[:4]; c = q[w].mean(0); c = c + way * (y - (c - mid) @ way); r = max(np.median(np.linalg.norm((q[w] - c) - ((q[w] - c) @ way)[:, None] * way, axis=1)), .0015)
            ring = np.array([c]) if f == 1 else np.array([c + (s1 * np.cos(g_) + s2 * np.sin(g_)) * min(r, .012) for g_ in (0, 2.094, 4.189)]); near = i[np.argmin(((ring[:, None] - q[None]) ** 2).sum(-1), 1)]; Vs.append(ring); Us.append(U[near]); n += len(ring)
        for k_ in range(0, n - 1, 3):
            for g_ in range(3):
                h = (g_ + 1) % 3
                if k_ + 3 == n - 1: Is.append((base + k_ + g_, base + k_ + h, base + n - 1))
                else: Is += [(base + k_ + g_, base + k_ + h, base + k_ + 3 + h), (base + k_ + g_, base + k_ + 3 + h, base + k_ + 3 + g_)]
        base += n
    return np.concatenate(Vs), np.concatenate(Us), np.array(Is)
def fewer(o, k):
    if k >= 1: return o
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=.0002); bpy.ops.object.mode_set(mode='OBJECT'); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = k; bpy.ops.object.modifier_apply(modifier='d'); return o
def tree(name, kind, which, single, count, long_, k_branch, k_trunk, tuft):
    g, one = read(kind); rng = np.random.default_rng(which + 5); objs = []; mats = {}; young = 'medium' in kind; nice = ('Pine' if 'pine' in kind else 'Fir') + ('Young' if young else '')
    P = np.concatenate([one(p)[0] for p in g['meshes'][which]['primitives'] if any(w in g['materials'][p['material']]['name'][len(kind) + 1:] for w in ('trunk', 'bark', 'branches')) and 'dead' not in g['materials'][p['material']]['name']]); zs = np.linspace(P[:, 2].min(), P[:, 2].max(), 24); c_ = np.array([np.median(P[np.abs(P[:, 2] - z) < zs[1] - zs[0]][:, :2], 0) for z in zs]); stem_ = zs, c_[:, 0], c_[:, 1] # about where the trunk is
    for p in g['meshes'][which]['primitives']:
        part = g['materials'][p['material']]['name'][len(kind) + 1:]; V, U, I = one(p)
        if 'twig' in part:
            m = mats.setdefault('twig', surface(kind, part, nice + 'Needles', True)); A = V[I]; area = np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1) / 2; n = len(V)
            k, lab = connected_components(coo_matrix((np.ones(len(I) * 2, 'u1'), (np.r_[I[:, 0], I[:, 1]], np.r_[I[:, 1], I[:, 2]])), (n, n)), False); T = lab[I[:, 0]]; tris = np.bincount(T, minlength=k); ca = np.bincount(T, area, k); hi, lo = np.full(k, -9.), np.full(k, 9.); mid = np.stack([np.bincount(lab, V[:, i], k) for i in range(3)], 1) / np.bincount(lab, minlength=k)[:, None]
            far = np.zeros(k); d = np.linalg.norm(V - mid[lab], axis=1); np.maximum.at(far, lab, d)
            needle = (tris <= 30) & (far > .018); order = np.lexsort((d, lab)); last = np.r_[np.flatnonzero(np.diff(lab[order])), n - 1]; a = order[last]          # the vertex farthest from the middle: one end
            e = np.linalg.norm(V - V[a][lab], axis=1); order = np.lexsort((e, lab)); b = order[np.r_[np.flatnonzero(np.diff(lab[order])), n - 1]]          # and the other
            # the foot is the end with brown sheath: up in the picture, for the lying ones to the right
            lying = np.abs(U[a][:, 0] - U[b][:, 0]) > np.abs(U[a][:, 1] - U[b][:, 1]); swap = np.where(lying, U[a][:, 0] < U[b][:, 0], U[a][:, 1] < U[b][:, 1])
            if 'fir' in kind: swap[:] = False
            foot, tip = V[np.where(swap, b, a)], V[np.where(swap, a, b)]; all_ = np.flatnonzero(needle); pick = np.where(foot[all_][:, 2] < 3.4, 5., 1.); c = np.sort(rng.choice(all_, min(single, len(all_)), False, pick / pick.sum())); L = tip[c] - foot[c]; ln = np.linalg.norm(L, axis=1, keepdims=True); order = np.lexsort((area, T)); big = order[np.r_[np.flatnonzero(np.diff(T[order])), len(T) - 1]]; bt = np.zeros(k, 'i8'); bt[T[big]] = big; bt = bt[c]; N = np.cross(A[bt, 1] - A[bt, 0], A[bt, 2] - A[bt, 0]); side = np.cross(N, L); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
            w = np.clip(ca[c][:, None] / ln * (1. if 'pine' in kind else .55) * 1.3, *((.0016, .003) if young else (.003, .008))); base = foot[c] + L * .04; P = np.stack([base - side * w / 2, base + side * w / 2, tip[c]], 1).reshape(-1, 3); uv = U[I[bt]]; uv = uv.mean(1, keepdims=True) * .5 + uv * .5
            cen = V.mean(0); out = P - np.array((cen[0], cen[1], 0)); out[:, 2] = 0; out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-6; clump = P - np.repeat(foot[c], 3, 0); clump /= np.linalg.norm(clump, axis=1, keepdims=True) + 1e-6; nn = out * .55 + np.array((0, 0, .6)) + clump * .5; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
            objs.append(mesh('needles', P, uv.reshape(-1, 2), facing(P, np.arange(len(P)).reshape(-1, 3), nn), m, nn)); wood = ~needle & (tris > 30)
            # ---- the shoots: the needles taken together by handfuls
            F, D = (foot[all_] + tip[all_]) / 2, tip[all_] - foot[all_]; lo, hi = .02, 1.
            for _ in range(18): # as wide a handful as gives so many
                g_ = (lo * hi) ** .5; _, h, num = np.unique(np.floor(F / g_).astype('i8'), axis=0, return_inverse=True, return_counts=True); full = num > .22 * np.quantile(num, .8); lo, hi = (g_, hi) if full.sum() > count else (lo, g_)
            h = h.ravel(); K = len(num); mean = lambda q: np.stack([np.bincount(h, q[:, i], K) for i in range(3)], 1) / num[:, None]; C, W = mean(F)[full], mean(D / (np.linalg.norm(D, axis=1, keepdims=True) + 1e-9))[full]; K = len(C); axis = np.c_[np.interp(C[:, 2], *stem_[:2]), np.interp(C[:, 2], stem_[0], stem_[2])]; away = C - np.c_[axis, C[:, 2]]; away[:, 2] = 0; away /= np.linalg.norm(away, axis=1, keepdims=True) + 1e-6; rnd = lambda q: rng.normal(0, q, (K, 3))
            if 'fir' in kind: # its needles stand off on all sides: the way is the twig's own, outwards, now to one side of it, now to the other
                tw = np.flatnonzero(wood[lab]); near = lab[tw[cKDTree(V[tw]).query(C)[1]]]; W = np.zeros((K, 3))
                for t_ in np.unique(near): q = V[lab == t_]; q = q - q.mean(0); W[near == t_] = np.linalg.svd(q[::max(1, len(q) // 60)], full_matrices=False)[2][0]
                W *= np.sign((W * (away + (0, 0, .12))).sum(1, keepdims=True) + 1e-9); sd = np.cross(W, (0, 0, 1.)); W = W + sd * rng.choice((-.75, -.4, 0, .4, .75), K)[:, None] + rnd(.13) - (0, 0, .10)
            else: W = W / (np.linalg.norm(W, axis=1, keepdims=True) + 1e-9) + away * .25 + rnd(.15) + (0, 0, .12)
            W /= np.linalg.norm(W, axis=1, keepdims=True); up = np.array((0, 0, 1.)) + away * .45 + rnd(.42); S0 = np.cross(W, up); S0 /= np.linalg.norm(S0, axis=1, keepdims=True) + 1e-9; U0 = np.cross(S0, W); size = long_ * rng.uniform(.72, 1.2, K) * (.62 + .38 * np.clip((V[:, 2].max() - C[:, 2]) / (.22 * np.ptp(V[:, 2])), 0, 1)); low = C - W * (size * .46)[:, None]
            # Slender blades with air between them, two triangles each. Whole shoots cut out of the picture read as the lobed leaves of an oak
            n_, wide_ = tuft; t_ = (np.arange(n_) + rng.random((K, n_))) / n_; z = size[:, None, None]
            if 'pine' in kind: round_, lean, along, much = np.arange(n_) * 2.4 + rng.uniform(0, 6.3, (K, 1)), 66 - 48 * t_, .12 + .50 * t_, .50 + .16 * rng.random((K, n_, 1))   # a tuft at the twig's end: wide open at its foot, nearly straight on at its tip
            else: round_, lean, along, much = np.array((0, np.pi, np.pi / 2))[np.arange(n_) % 3] + rng.normal(0, .4, (K, n_)), np.where(np.arange(n_) > n_ - 3, 8, 62 - 22 * t_), .92 * t_, .19 * (1 - .45 * t_[..., None] ** 2) * rng.uniform(.8, 1.15, (K, n_, 1))   # a flat spray: needles along the whole twig like the teeth of a comb, on both sides and on top, their feet touching
            lean = np.radians(lean + rng.normal(0, 7, (K, n_))); off_ = S0[:, None] * np.cos(round_)[..., None] + U0[:, None] * np.sin(round_)[..., None]
            D_ = W[:, None] * np.cos(lean)[..., None] + off_ * np.sin(lean)[..., None]; D_[..., 2] += .10 if 'pine' in kind else -.06; D_ /= np.linalg.norm(D_, axis=-1, keepdims=True); B_ = low[:, None] + W[:, None] * z * along[..., None]; l_ = z * much
            S_ = np.cross(D_, (off_ if 'pine' in kind else U0[:, None]) + rng.normal(0, .35, (K, n_, 3))); S_ /= np.linalg.norm(S_, axis=-1, keepdims=True) + 1e-9; w = wide_ * rng.uniform(.8, 1.2, (K, n_, 1)); mid_ = B_ + D_ * l_ * .42; tip_ = B_ + D_ * l_ - np.array((0, 0, 1.)) * l_ * .10
            if 'fir' in kind: e_ = W[:, None] * w / 2; B_, mid_ = B_ - e_, B_ + e_; S_ = S_ * 0   # one triangle, its broad foot along the twig
            P = np.stack([B_, mid_ + S_ * w / 2, tip_, mid_ - S_ * w / 2], 2).reshape(-1, 3); q = np.arange(K * n_)[:, None, None] * 4; I_ = (q + np.array(((0, 1, 2), (0, 2, 3)) if 'pine' in kind else ((0, 1, 2),))).reshape(-1, 3); st = np.array(STRIP[kind])[rng.integers(0, len(STRIP[kind]), K * n_)]
            u0 = st[:, 0] + rng.random(K * n_) * (st[:, 1] - st[:, 0] - st[:, 4]); uv = np.stack([np.stack([u0 + st[:, 4] * a, st[:, 2] + (st[:, 3] - st[:, 2]) * b], 1) for a, b in (((.5, 0.), (1., .42), (.5, 1.), (0., .42)) if 'pine' in kind else ((0., 0.), (1., 0.), (.5, 1.), (0., 0.)))], 1).reshape(-1, 2)
            nn = np.repeat((away[:, None] * .5 + (off_ * .5 if 'pine' in kind else U0[:, None] * .5) + D_ * .2 + np.array((0, 0, .55))).reshape(-1, 3), 4, 0); nn /= np.linalg.norm(nn, axis=1, keepdims=True); objs.append(mesh('shoots', P, uv, facing(P, I_, nn), m, nn))
            wood &= far > .09
            J = I[wood[T]]
            objs.append(mesh('twigs', *spikes(V, U, lab, np.flatnonzero(wood)), m)) # there are so many that four corners were left of each: dark shards under the pines, blades of half a metre among the firs
        elif 'trunk' in part: objs.append(fewer(mesh('trunk', V, U, I, surface(kind, 'trunk_b' if part.endswith('b') else 'trunk_a', nice + ('Trunk' if part.endswith('a') else 'Trunk' + part[-1].upper()))), k_trunk))
        else: # branches, and the bare dead ones; on a sapling the stem too
            m = mats.get('bark') or mats.setdefault('bark', surface(kind, 'branches' if 'fir' in kind and young else 'bark', nice + 'Bark')); objs.append(fewer(mesh('bark', V, U, I, m), k_branch))
    stem = next((o for o in objs if o.name.startswith('trunk')), None)
    if stem and 'pine' in kind: # the scan's crown is thin: the same branches once more, turned about the trunk, which stands nearly straight
        P = np.array([v.co for v in stem.data.vertices]); zs = np.linspace(3, P[:, 2].max() - .3, 12); mids = np.array([P[np.abs(P[:, 2] - z) < .4].mean(0)[:2] for z in zs]); c = mids[4:].mean(0); print('WW axis off by', np.abs(mids[4:] - c).max().round(2)); turn = 1.9 + which * .5
        for o in [o for o in objs if o is not stem]:
            n = o.copy(); n.data = o.data.copy(); sc.collection.objects.link(n); C = Vector((c[0], c[1], 0)); M = __import__('mathutils').Matrix; n.matrix_world = M.Translation(C) @ M.Rotation(turn, 4, 'Z') @ M.Translation(-C); objs.append(n)
        bpy.context.view_layer.update()
    count = {o.name: len(o.data.polygons) for o in objs}; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = o.data.name = 'GX_' + name
    foot = [v.co for v in o.data.vertices if v.co.z < .4]; low = min(v.z for v in foot); cx, cy = (sum(v[i] for v in foot) / len(foot) for i in (0, 1)); cx, cy = MIDDLE.get(name, (cx, cy)); o.data.transform(__import__('mathutils').Matrix.Translation((-cx, -cy, 0)))
    if stem and 'pine' in kind: # the scan took a slab of its soil along, cut off straight some twenty centimetres over the ground: it runs down into the earth now, as roots do
        P = np.empty(len(o.data.vertices) * 3, 'f'); o.data.vertices.foreach_get('co', P); P = P.reshape(-1, 3); q = np.clip((np.hypot(P[:, 0], P[:, 1]) - .24) / .30, 0, 1); P[:, 2] -= .36 * q * q * (3 - 2 * q) * (P[:, 2] < .45); o.data.vertices.foreach_set('co', P.ravel()); o.data.update()
    print('WW', name, len(o.data.polygons), count, 'size', [round(v, 2) for v in o.dimensions], 'low', round(low, 2), [m.name for m in o.data.materials], flush=True); return o
if __name__ == '__main__':
    info = {}
    for name, how in TREES.items():
        if only and name not in only: continue
        [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; [bpy.data.materials.remove(m) for m in list(bpy.data.materials)]; o = tree(name, *how)
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.export_scene.gltf(filepath=str(OUT / f'GX_{name}.glb'), export_format='GLB', use_selection=True, export_yup=True, export_image_format='JPEG', export_jpeg_quality=88, export_animations=False)
        big = not 'Young' in name; info[name] = {'place': 'pine wood, sandy ridges' if big else 'edges and clearings' if 'Pine' in name else 'fir wood, young growth', 'bump': 'trunk', 'axe': big, 'note': 'two sided needles, no mask; its own normals: import them, do not compute', 'triangles': len(o.data.polygons)}
    full = json.load(open(OUT / 'models.json')); full.update(info); (OUT / 'models.json').write_text('{\n' + ',\n'.join(f' {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in full.items()) + '\n}\n')
