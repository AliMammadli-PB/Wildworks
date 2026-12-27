"""The limbs that break off a crown as the tree comes down (AWWResourceNode::Shatter): two boughs of every kind that has leaves, taken out of the tree's own
model as it has grown them, with their twigs and their leaves, so they are of its wood, its colour and its season.
  python Art/blender/limbs.py [trees]      needs numpy and scipy, not Blender. Writes
    Art/genesis/limbs/GX_Limb_<Tree>.glb   GX_Limb_<Tree>_0 and _1: the broken end at the origin, the tip along +X, up as it grew. The materials are only names.
Tools/limb_import.py brings them into the game and gives them the skins of the tree. The firs' own model (Poly Haven, fir_tree_01, CC0) is not in this
repository; WW_FIR says where its glTF lies. The palms, the bare and the dead trees have none."""
import json, os, struct, sys
import numpy as np
from pathlib import Path
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[2]
SRC, OUT = ROOT / 'Art/genesis/found', ROOT / 'Art/genesis/limbs'
FIR = Path(os.environ.get('WW_FIR', ROOT.parent / 'Wildworks-film/Art/polyhaven/fir_tree_01/fir_tree_01.gltf'))
NONE = ('Dead', 'Bare', 'Palm', 'Joshua', 'Dragon', 'Young', 'Tamarisk', 'Saxaul', 'Mulga')   # no crown (UGenesisSession::CrownOf), or nothing one fells
MOST, KIND, WIDE = 16000, {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}, dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)

def parts(j, d, mesh):   # of one mesh: (material, points, normals, uv, triangles), one entry a material
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = np.dtype(KIND[a['componentType']]); n = WIDE[a['type']]; at = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        assert v.get('byteStride', t.itemsize * n) == t.itemsize * n; return np.array(d[at:at + t.itemsize * n * a['count']]).view(t).reshape(a['count'], n)
    for p in mesh['primitives']:
        P = acc(p['attributes']['POSITION']).astype('f8'); uv = p['attributes'].get('TEXCOORD_0')
        yield j['materials'][p['material']]['name'], P, acc(p['attributes']['NORMAL']), acc(uv) if uv is not None else np.zeros((len(P), 2), 'f4'), acc(p['indices']).reshape(-1, 3).astype('i8')

def loose(P, F):   # which piece each triangle belongs to, by the points it shares; and the points welded
    w = np.unique(np.round(P, 4), axis=0, return_inverse=True)[1].reshape(-1); G = w[F]; n = w.max() + 1
    n, l = connected_components(coo_matrix((np.ones(2 * len(G), 'i1'), (np.r_[G[:, 0], G[:, 1]], np.r_[G[:, 1], G[:, 2]])), (n, n)), directed=False)
    return n, l[G[:, 0]], G

def grown(tree, seed):
    """The boughs of a tree that hang on its trunk by themselves, best first: [[(part, triangles)], foot, tip, welded points of its own wood]."""
    r = np.random.default_rng(seed); high = max(p[1][:, 1].max() for p in tree); wood, leaf = [], []
    for k, (name, P, _, _, F) in enumerate(tree):
        n, l, _ = loose(P, F); (wood if any(w in name.lower() for w in ('bark', 'trunk', 'dead')) else leaf).append((k, n, l))
    trunk, bough = [], []   # the wood, piece by piece
    for k, n, l in wood:
        P, F = tree[k][1], tree[k][4]; order = np.argsort(l, kind='stable'); at = np.searchsorted(l[order], np.arange(n + 1))
        for i in range(n):
            t = order[at[i]:at[i + 1]]; v = np.unique(F[t]); y = P[v, 1]
            (trunk if 'trunk' in tree[k][0].lower() or np.ptp(y) > .35 * high else bough).append((k, t, P[v]))
    stem = cKDTree(np.concatenate([b[2] for b in trunk])); found = []
    middle = lambda y: np.mean(stem.data[np.abs(stem.data[:, 1] - y) < .35][:, [0, 2]], axis=0) if (np.abs(stem.data[:, 1] - y) < .35).any() else np.zeros(2)
    if len(bough) > 12:
        pts = np.concatenate([b[2] for b in bough]); own = np.repeat(np.arange(len(bough)), [len(b[2]) for b in bough]); near = cKDTree(np.r_[pts, stem.data]); foot, tip, long, gap = [], [], [], []
        for b in bough: d = stem.query(b[2])[0]; f = b[2][d.argmin()]; e = np.linalg.norm(b[2] - f, axis=1); foot.append(f); tip.append(b[2][e.argmax()]); long.append(e.max()); gap.append(d.min())
        long, gap = np.array(long), np.array(gap); green = []   # every leaf goes with the wood next to it
        for k, n, l in leaf:
            P, F = tree[k][1], tree[k][4]; c = P[F].mean(1); size = np.bincount(l, minlength=n); c = np.stack([np.bincount(l, c[:, a], n) for a in range(3)], 1) / size[:, None]; d, i = near.query(c, workers=-1)
            whose = np.where((i < len(own)) & (d < .45), own[np.minimum(i, len(own) - 1)], -1); green.append((k, l, whose, size))
        span = np.clip(.17 * high, 1.1, 2.4)
        for b in np.argsort(np.abs(long - span) + 4 * np.maximum(gap - .12, 0))[:40]:
            if not .55 * span < long[b] < 1.6 * span or gap[b] > .5: continue
            if ((bough[b][2] - foot[b]) @ (tip[b] - foot[b])).min() < -.5 * long[b]: continue   # it goes past the trunk and hangs down on both sides of it: that is no broken end (weeping willow)
            mine = {b}
            for _ in range(3):   # the twigs on it, and those on them
                all_ = cKDTree(np.concatenate([bough[i][2] for i in mine])); mine |= {i for i in range(len(bough)) if i not in mine and long[i] < .9 * long[b] and np.linalg.norm(bough[i][2].mean(0) - bough[b][2].mean(0)) < 1.6 * long[b] and all_.query(foot[i])[0] < .05}
            take = [(bough[i][0], bough[i][1]) for i in mine]; count = 0; most = max(MOST - sum(len(t[1]) for t in take), 2000)
            sets = [(k, l, np.isin(whose, list(mine)), size) for k, l, whose, size in green]; count = sum(int(size[m].sum()) for _, _, m, size in sets)
            if count < 200: continue
            for k, l, m, size in sets:   # and none that hangs in the air: from leaf to leaf it is a hand's breadth at most, down to the wood
                at = np.flatnonzero(m); P, F = tree[k][1], tree[k][4]; c = P[F].mean(1); mid = np.stack([np.bincount(l, c[:, a], len(m)) for a in range(3)], 1)[at] / size[at, None]
                twig = cKDTree(np.concatenate([bough[i][2] for i in mine])); held = twig.query(mid)[0] < .18; q = cKDTree(mid).query_pairs(.18, output_type='ndarray')
                g = connected_components(coo_matrix((np.ones(len(q), 'i1'), (q[:, 0], q[:, 1])), (len(at), len(at))), directed=False)[1]; m = np.zeros(len(m), bool); m[at[np.isin(g, np.unique(g[held]))]] = True
                if count > most: m = m & (r.random(len(m)) < most / count)   # lighter by whole leaves
                if m.any(): take.append((k, np.flatnonzero(m[l])))
            found.append((min(count, most) / most + .6 * (long[b] / span), take, foot[b], tip[b], bough[b]))
    else:   # the wood of its boughs is one with the needles: what lies round a line from the trunk out to the edge
        k, n, l = max(leaf, key=lambda x: len(x[2])); P, F = tree[k][1], tree[k][4]; c = P[F].mean(1)
        for _ in range(500):
            y, a = high * r.uniform(.22, .55), r.uniform(0, 2 * np.pi); m = middle(y); d = np.array([np.cos(a), 0, np.sin(a)]); s = r.uniform(-.55, .15)
            foot = np.array([m[0], y, m[1]]) + d * .12; way = d + [0, s, 0]; way /= np.linalg.norm(way); q = c - foot; x = q @ way; off = np.linalg.norm(q - x[:, None] * way, axis=1)
            t = (x > 0) & (x < 2.6) & (off < .10 + .17 * np.minimum(x, 1.6)); many = t.sum()
            if many < 400: continue
            long = np.percentile(x[t], 97); found.append((many / (long + .4) ** 2, [(k, np.flatnonzero(t) if many < MOST else np.sort(r.choice(np.flatnonzero(t), MOST, False)))], foot, foot + way * long, None))
    found.sort(key=lambda f: -f[0]); best = found[:1]
    for f in found[1:]:
        if len(best) < 2 and np.linalg.norm(f[2] - best[0][2]) > .5: best.append(f)
    return best

def torn(tree, bough, foot):   # the open end of the wood, where it broke: closed to a splintered point
    k, t, _ = bough; P, F = tree[k][1], tree[k][4][t]; w, G = loose(P, F)[2], None; e = np.sort(np.concatenate([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), 1); raw = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    _, i, n = np.unique(e, axis=0, return_index=True, return_counts=True); rim = raw[i[n == 1]]
    if not len(rim): return k, None
    rim = rim[np.linalg.norm(P[rim].mean(1) - foot, axis=1) < .25]
    return k, rim if len(rim) > 2 else None

def write(path, limbs):   # limbs: [(name, [(material, points, normals, uv, triangles)])]
    blob, views, accs, mats, meshes = b'', [], [], [], []
    def put(a, kind, target):
        nonlocal blob
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=a.nbytes, target=target)); blob += a.tobytes() + b'\0' * (-a.nbytes % 4)
        x = dict(bufferView=len(views) - 1, componentType=5125 if a.dtype == '<u4' else 5126, count=len(a) if kind != 'SCALAR' else a.size, type=kind)
        if kind == 'VEC3': x.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        accs.append(x); return len(accs) - 1
    for name, prims in limbs:
        got = []
        for m, P, N, U, F in prims:
            if m not in mats: mats.append(m)
            got.append(dict(attributes=dict(POSITION=put(P.astype('<f4'), 'VEC3', 34962), NORMAL=put(N.astype('<f4'), 'VEC3', 34962), TEXCOORD_0=put(U.astype('<f4'), 'VEC2', 34962)), indices=put(F.astype('<u4').reshape(-1), 'SCALAR', 34963), material=mats.index(m)))
        meshes.append(dict(name=name, primitives=got))
    j = json.dumps(dict(asset=dict(version='2.0', generator='Wildworks limbs.py'), scene=0, scenes=[dict(nodes=list(range(len(meshes))))], nodes=[dict(name=m['name'], mesh=i) for i, m in enumerate(meshes)],
        materials=[dict(name=m, doubleSided=True, pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.9)) for m in mats], meshes=meshes, accessors=accs, bufferViews=views, buffers=[dict(byteLength=len(blob))]), separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4); path.write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(blob)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(blob), 0x4E4942) + blob)

def make(name, tree):
    limbs = []
    for n, (_, take, foot, tip, own) in enumerate(grown(tree, sum(map(ord, name)))):
        x = tip - foot; x /= np.linalg.norm(x); z = np.cross(x, [0, 1, 0]); z /= np.linalg.norm(z); y = np.cross(z, x); R = np.stack([x, y, z], 1); prims = []
        def ahead(k, t):   # a weeping bough hangs back past the place where it broke: whole twigs and leaves that reach further behind it than a hand and a half stayed on the tree
            P, F = tree[k][1], tree[k][4][t]; l = loose(P, F)[1]; back = np.full(l.max() + 1, 9.); np.minimum.at(back, l, ((P[F] - foot) @ x).min(1)); return t[back[l] > -.3]
        take = [t for t in ((k, q if own and k == own[0] and q is own[1] else ahead(k, q)) for k, q in take) if len(t[1])]
        for k in sorted({k for k, _ in take}):
            m, P, N, U, F = tree[k]; F = F[np.concatenate([t for q, t in take if q == k])]; v, i = np.unique(F, return_inverse=True); prims.append([m, (P[v] - foot) @ R, N[v] @ R, U[v], i.reshape(-1, 3)])
        if own:
            k, rim = torn(tree, own, foot)
            if rim is not None:
                p = next(q for q in prims if q[0] == tree[k][0]); P = (tree[k][1][rim] - foot) @ R; mid = P.reshape(-1, 3).mean(0); r = np.linalg.norm(P.reshape(-1, 3) - mid, axis=1).max(); n0 = len(p[1])
                jag = np.array([[-r * (.5 + 1.1 * abs(np.sin(9.1 * i))), 0, 0] for i in range(len(rim))]); V = np.concatenate([P[:, 0] + jag * .5, P[:, 1] + np.roll(jag, 1, 0) * .5, np.repeat(mid[None] - [[.3 * r, 0, 0]], len(rim), 0), P[:, 0], P[:, 1]]); L = len(rim); i = np.arange(L)
                T = np.concatenate([np.stack(t, 1) for t in ((i, i + L, i + 2 * L), (i + L, i, i + 2 * L), (i + 3 * L, i + 4 * L, i + L), (i + 3 * L, i + L, i), (i + 4 * L, i + 3 * L, i + L), (i + L, i + 3 * L, i))]) + n0
                p[1] = np.r_[p[1], V]; p[2] = np.r_[p[2], np.tile([[-1, 0, 0]], (len(V), 1))]; p[3] = np.r_[p[3], np.tile(p[3][:1], (len(V), 1))]; p[4] = np.r_[p[4], T]
        limbs.append((f'GX_Limb_{name}_{n}', prims)); a = np.concatenate([p[1] for p in prims]); print(f'WW limb {name}_{n}: {sum(len(p[4]) for p in prims)} triangles, {np.round(np.ptp(a, axis=0), 2)} m, from {foot[1]:.1f} m up', flush=True)
    if not limbs: print(f'WW limb {name}: NONE FOUND'); return
    OUT.mkdir(parents=True, exist_ok=True); write(OUT / f'GX_Limb_{name}.glb', limbs)

if __name__ == '__main__':
    want = sys.argv[1:]; ok = lambda n: not any(w in n for w in NONE) and (not want or n in want)
    for f in sorted([*SRC.glob('GX_Tree_*.glb'), *SRC.glob('GX_Pine?.glb'), *SRC.glob('GX_Spruce?.glb'), SRC / 'GX_SnowSpruceA.glb']):
        if ok(f.stem): b = f.read_bytes(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); make(f.stem, list(parts(j, np.frombuffer(b, 'u1', offset=28 + n), j['meshes'][0])))
    if FIR.is_file() and any(ok(f'SM_Fir_{k}') for k in 'ABC'):
        j = json.loads(FIR.read_text(encoding='utf-8')); d = np.memmap(FIR.with_suffix('.bin'), 'u1', 'r')
        for k, mesh in zip('ABC', j['meshes']):
            if ok(f'SM_Fir_{k}'): make(f'SM_Fir_{k}', list(parts(j, d, mesh)))
