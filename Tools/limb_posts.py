"""How the wood of a broad tree runs: its trunk and every limb as thick as an arm, as a few straight round pieces, felt out on the models themselves
(Art/genesis/found/GX_Tree_*.glb) and written to Source/Wildworks/WWLimbs.inl. A felled tree is as solid as it looks by them (AWWResourceNode::Harden, 296).
  python3 Tools/limb_posts.py [kind ...]     (needs numpy and scipy; a kind: Apple. Without one all of them are done and the table is written)
A limb is followed by the way along the bark from the foot: what lies equally far up it is one ring, and rings that hang together are one piece of wood."""
import json, os, struct, subprocess, sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
root = Path(__file__).resolve().parents[1]
THIN, STEP, MOST = 5., 32., 40   # cm: the radius from which wood holds a man, how far apart the rings lie, and the most pieces of one tree


def bark(path):
    """The wood of the model as (points in the game's centimetres, triangles), seams closed."""
    raw = path.read_bytes()
    if raw[:4] != b'glTF': raw = subprocess.run(['git', 'lfs', 'smudge'], input=raw, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env={**os.environ, 'GIT_LFS_SKIP_SMUDGE': '0'}, cwd=root, check=True).stdout
    n = struct.unpack('<I', raw[12:16])[0]; j, data = json.loads(raw[20:20 + n]), raw[28 + n:]
    def read(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
        kind, wide = {5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']], {'SCALAR': 1, 'VEC3': 3}[a['type']]
        assert v.get('byteStride') in (None, wide * np.dtype(kind).itemsize)
        return np.frombuffer(data, kind, a['count'] * wide, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, wide)
    P, T, at = [], [], 0
    for q in j['meshes'][0]['primitives']:
        if 'Bark' not in j['materials'][q['material']]['name']: continue
        p = read(q['attributes']['POSITION'])[:, [0, 2, 1]] * 100.   # as the engine turns them
        P.append(p); T.append(read(q['indices']).reshape(-1, 3).astype(np.int64) + at); at += len(p)
    if not P: return None
    P, T = np.concatenate(P), np.concatenate(T)
    _, first, same = np.unique(np.round(P * 20).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    return P[first], same.reshape(-1)[T]


def pieces(P, T):
    """[(from, to, radius)] of the wood, thick enough to hold a man."""
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); E = E[E[:, 0] != E[:, 1]]
    far = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) + 1e-3
    G = coo_matrix((np.r_[far, far], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(len(P), len(P))).tocsr()
    G.data[:] = np.minimum(G.data, 1e9)
    many, part = connected_components(G, directed=False); out = []
    size = np.bincount(part)
    trunk = part[np.argmin(np.where(size[part] > 50, P[:, 2], 1e9))]
    for k in np.flatnonzero(size > 30):
        mine = np.flatnonzero(part == k)
        # A limb of its own begins at the end that is the nearer to the trunk, the trunk all round its foot, over the roots.
        low = mine[P[mine, 2] < 35] if k == trunk else mine[np.argmin(np.linalg.norm(P[mine][:, :2] - P[part == trunk][:, :2].mean(0), axis=1) + .5 * (P[mine, 2] - P[mine, 2].min()))]
        Way = dijkstra(G, indices=low, min_only=k == trunk)[mine]; ring = np.floor(Way / STEP).astype(int)
        name = np.full(len(P), -1); name[mine] = ring
        # rings that hang together
        a, b = E[:, 0], E[:, 1]; keep = (name[a] >= 0) & (name[a] == name[b])
        _, blob = connected_components(coo_matrix((np.ones(keep.sum()), (a[keep], b[keep])), shape=(len(P), len(P))), directed=False)
        blobs, blob_of = np.unique(blob[mine], return_inverse=True); full = np.full(len(P), -1); full[mine] = blob_of
        Mid = np.stack([np.bincount(blob_of, P[mine, i]) / np.bincount(blob_of) for i in range(3)], 1); Num = np.bincount(blob_of)
        cross = (full[a] >= 0) & (full[a] != full[b]) & (name[a] == name[b] - 1)
        cross |= (full[a] >= 0) & (full[a] != full[b]) & (name[b] == name[a] - 1)
        pair = np.sort(np.stack([full[a[cross]], full[b[cross]]], 1), 1); pair, times = np.unique(pair, axis=0, return_counts=True)
        level = np.zeros(len(blobs), int); level[blob_of] = ring
        Parent = {}
        for (x, y), t in zip(pair, times):
            lo, hi = (x, y) if level[x] < level[y] else (y, x)
            if Num[hi] >= 4 and (hi not in Parent or t > Parent[hi][1]): Parent[hi] = (lo, t)
        Radius = np.zeros(len(blobs))
        order = np.argsort(blob_of, kind='stable'); ends = np.r_[0, np.cumsum(Num)]
        kids = {}
        for hi, (lo, _) in Parent.items(): kids.setdefault(lo, []).append(hi)
        for i in range(len(blobs)):
            Q = P[mine[order[ends[i]:ends[i + 1]]]]
            to = Mid[max(kids[i], key=lambda c: Num[c])] if i in kids else Mid[i]; fr = Mid[Parent[i][0]] if i in Parent else Mid[i]
            ax = to - fr; ln = np.linalg.norm(ax)
            if ln < 1: continue
            d = Q - Mid[i]; d = d - np.outer(d @ (ax / ln), ax / ln); Radius[i] = np.median(np.linalg.norm(d, axis=1))
        # chains: from each fork along the thickest way
        done = set(); starts = [i for i in range(len(blobs)) if i not in Parent and Num[i] >= 4]
        while starts:
            i = starts.pop(); chain = [Parent[i][0], i] if i in Parent else [i]
            while kids.get(i):
                ways = sorted(kids[i], key=lambda c: -Radius[c]); i = ways[0]; chain.append(i); starts += ways[1:]
            R = Radius[chain].copy()
            if len(chain) > 1 and chain[0] in done: R[0] = R[1]   # it comes out of a thicker one
            done.update(chain); X = Mid[chain]
            stop = next((n for n in range(len(chain)) if R[n] < THIN), len(chain))
            X, R = X[:stop], R[:stop]
            if len(X) < 2 or np.linalg.norm(X[-1] - X[0]) < 25: continue
            out += [q for q in straight(X, R) if max(q[0][2], q[1][2]) > 45]   # the roots stay with the stump
    return out


def straight(X, R):
    """As few pieces as follow the line within a third of its thickness."""
    a, b = X[0], X[-1]; ax = b - a; ln = np.linalg.norm(ax) + 1e-6
    off = np.linalg.norm(np.cross(X - a, ax / ln), axis=1); w = np.abs(R - np.interp(np.arange(len(R)), [0, len(R) - 1], [R[0], R[-1]]))
    bad = np.maximum(off / (R * .34 + 2), (R.max() / max(R.min(), 1) - 1) / .5)
    if len(X) > 2 and bad.max() > 1:
        cut = int(np.clip(np.argmax(off) if (off / (R * .34 + 2)).max() > 1 else len(X) // 2, 1, len(X) - 2))
        return straight(X[:cut + 1], R[:cut + 1]) + straight(X[cut:], R[cut:])
    return [(a, b, float(np.median(R)))]


if __name__ == '__main__':
    kinds = sys.argv[1:]; rows = []
    for f in sorted((root / 'Art/genesis/found').glob('GX_Tree_*.glb')):
        kind = f.stem.removeprefix('GX_Tree_')
        if 'Young' in kind or 'Palm' in kind or kinds and kind not in kinds: continue   # a palm is one bent pole, felt out by the game itself (Grow)
        wood = bark(f)
        if wood is None: print(kind, 'no bark'); continue
        got = sorted(pieces(*wood), key=lambda q: -q[2] * np.linalg.norm(q[1] - q[0]))[:MOST]
        print(f'{kind}: {len(got)} pieces, {sum(np.linalg.norm(b - a) for a, b, _ in got) / 100:.1f} m of wood, radius {min((r for *_, r in got), default=0):.0f} to {max((r for *_, r in got), default=0):.0f} cm, up to {max((max(a[2], b[2]) for a, b, _ in got), default=0):.0f} cm', flush=True)
        rows += [f'\t{{TEXT("{f.stem}"),{{{a[0]:.0f},{a[1]:.0f},{a[2]:.0f}}},{{{b[0]:.0f},{b[1]:.0f},{b[2]:.0f}}},{r:.0f}}},\n' for a, b, r in got]
    if not kinds: (root / 'Source/Wildworks/WWLimbs.inl').write_text('\t// Tools/limb_posts.py: the tree, from, to, how thick (cm)\n' + ''.join(rows), encoding='utf-8')
