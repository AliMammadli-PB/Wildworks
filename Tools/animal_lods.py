"""Lighter bodies of the animals for further off: Art/genesis/animals/lod/<Name>_1.glb, _2, _3, taken from Art/genesis/animals/<Name>.glb.
A coat of hair is thousands of small leaves. A program that merges triangles tears them; here whole leaves are left out, evenly over the body,
and those that stay grow wider and take the middle tone of the leaves they stand for (wide dark ones made the hare spotted), so that the outline and the tone stay. The skin under them is simplified by Blender and wears its old weights.
No pictures inside: Tools/lighter.py hangs the bodies behind the first one, which has the pictures. Run again whenever an animal changes:
  python Tools/animal_lods.py [Wolf Boar ...]      (needs numpy, scipy, pillow and bpy; the source's fingerprint is kept in the file, lighter.py asks for it)"""
import hashlib, io, json, struct, sys
import numpy as np
from PIL import Image
from pathlib import Path
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
SRC = Path(__file__).resolve().parents[1] / 'Art/genesis/animals'
# share of the leaves that stays, how much wider they get, whether a leaf keeps its bend, share of the skin that stays
TONES = 16   # pelt.py
STEPS = {1: (.45, 1.35, True, .5), 2: (.30, 1.6, False, .2), 3: (.14, 2., False, .07)}
KIND = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}; WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

def read(f):
    b = f.read_bytes(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), b[28 + n:]
def take(j, raw, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; w = WIDE[a['type']]; t = KIND[a['componentType']]; assert 'byteStride' not in v
    x = np.frombuffer(raw, t, a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)
    return x / np.iinfo(t).max if a.get('normalized') else x
def tones_of(j, raw, m):   # the fur's picture has every tone in a column of its own: how many columns, and the mean colour of the hairs in each
    v = j['bufferViews'][j['images'][j['textures'][j['materials'][m]['pbrMetallicRoughness']['baseColorTexture']['index']]['source']]['bufferView']]; o = v.get('byteOffset', 0)
    x = np.asarray(Image.open(io.BytesIO(raw[o:o + v['byteLength']])).convert('RGBA')).astype(float); x = x.reshape(len(x), TONES, -1, 4); a = (x[..., 3:] > 107) * 1.; return (x[..., :3] * a).sum((0, 2)) / a.sum((0, 2))
def unit(x): return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
def welded(P): return np.unique(np.round(P * 1e6).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)

def thinner(V, T, keep, wide, bend, tones, seed):   # the leaves: each is one to three squares in a row, seen from one side, with corners of its own
    P, UV = V['POSITION'].astype(float), V['TEXCOORD_0']; _, leaf = connected_components(coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (len(P), len(P))), False)
    many = leaf.max() + 1; assert set(np.bincount(leaf)) <= {4, 6, 8}, 'the leaves of the coat are made in another way now'
    stay = np.zeros(many, bool); stay[np.random.default_rng(seed).permutation(many)[:max(1, round(many * keep))]] = True
    row = np.unique(np.stack([leaf, np.round(UV[:, 1] * 1e5).astype(np.int64)], 1), axis=0, return_inverse=True)[1].reshape(-1); count = np.bincount(row); assert (count == 2).all(), 'a row of a leaf has two ends'
    mid = np.stack([np.bincount(row, P[:, k]) / count for k in range(3)], 1)[row]; V = dict(V, POSITION=(mid + (P - mid) * wide).astype(np.float32)); T = T[stay[leaf[T[:, 0]]]]
    size = np.bincount(leaf); heart = np.stack([np.bincount(leaf, P[:, k]) / size for k in range(3)], 1); column = np.floor(np.bincount(leaf, UV[:, 0]) / size * TONES).astype(int)
    _, near = cKDTree(heart).query(heart, k=round(1.6 / keep)); fit = np.linalg.norm(tones[column][near].mean(1)[:, None] - tones[None], axis=2).argmin(1); shift = (fit - column)[leaf] / TONES
    UV = V['TEXCOORD_0'] = np.stack([UV[:, 0] + shift, UV[:, 1]], 1).astype(np.float32)
    if not bend:   # root and tip alone, one square for each leaf, wound as the leaf was
        far = lambda x, f, start: (lambda out: (f.at(out, leaf, x), out[leaf])[1])(np.full(many, start)); u, v = UV.astype(float).T
        at = np.where(v == far(v, np.minimum, 9.), 0, np.where(v == far(v, np.maximum, -9.), 1, 2)); side = (u > far(u, np.minimum, 9.) + 1e-4).astype(int)
        q = np.flatnonzero(stay[leaf] & (at < 2)); q = q[np.lexsort((side[q], at[q], leaf[q]))].reshape(-1, 4); assert (leaf[q] == leaf[q[:, :1]]).all(); a, b, c, d = q.T
        total = np.zeros((many, 3)); np.add.at(total, leaf[T[:, 0]], np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])); turn = (np.cross(P[b] - P[a], P[d] - P[a]) * total[leaf[a]]).sum(1) < 0
        T = np.concatenate([np.where(turn[:, None], np.stack(x, 1), np.stack(y, 1)) for x, y in (((a, d, b), (a, b, d)), ((a, c, d), (a, d, c)))])
    return V, T

def simpler(V, T, keep):   # the skin: Blender merges its edges, then every corner takes the normal and the weights of the nearest old point
    import bpy
    P = V['POSITION'].astype(float); spot = welded(P); n = spot.max() + 1; at = np.zeros((n, 3)); at[spot] = P; F = spot[T]; good = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); T, F = T[good], F[good]
    m = bpy.data.meshes.new('m'); m.from_pydata(at.tolist(), [], F.tolist()); uv = m.uv_layers.new(name='uv')
    assert len(m.loops) == len(F) * 3; uv.data.foreach_set('uv', V['TEXCOORD_0'][T.reshape(-1)].astype(np.float32).reshape(-1))
    o = bpy.data.objects.new('o', m); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = keep; d.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); L = np.zeros(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get('loops', L)
    vi = np.zeros(len(e.loops), np.int32); e.loops.foreach_get('vertex_index', vi); X = np.zeros(len(e.vertices) * 3, np.float32); e.vertices.foreach_get('co', X); U = np.zeros(len(e.loops) * 2, np.float32); e.uv_layers[0].data.foreach_get('uv', U)
    p, t = X.reshape(-1, 3)[vi[L]], U.reshape(-1, 2)[L]; g = np.cross(p[1::3] - p[::3], p[2::3] - p[::3]); g = np.repeat(unit(g.astype(float)), 3, 0)
    _, near = cKDTree(P).query(p, k=8); fit = (V['NORMAL'][near] * g[:, None]).sum(2); best = near[np.arange(len(p)), np.argmax(fit > .2, 1)]   # not the other side of an ear
    bpy.data.objects.remove(o); bpy.data.meshes.remove(m)
    out = {k: V[k][best] for k in V}; out['POSITION'], out['TEXCOORD_0'] = p, t; return out, np.arange(len(p)).reshape(-1, 3)

def packed(V, T):   # each different corner once
    row = np.concatenate([np.round(V[k].astype(float) * 1e6).astype(np.int64) for k in sorted(V)], 1)[T.reshape(-1)]; _, first, back = np.unique(row, axis=0, return_index=True, return_inverse=True)
    at = T.reshape(-1)[first]; return {k: V[k][at] for k in V}, back.reshape(-1, 3)

def build(f, step):
    keep, wide, bend, skin = STEPS[step]; j, raw = read(f); out, views, acc = bytearray(), [], []
    def put(x, kind, w, target=None, **more):
        while len(out) % 4: out.append(0)
        views.append(dict(buffer=0, byteOffset=len(out), byteLength=x.nbytes, **({'target': target} if target else {}))); out.extend(x.tobytes())
        acc.append(dict(bufferView=len(views) - 1, componentType=kind, count=len(x), type=w, **more)); return len(acc) - 1
    prims, told = [], {}
    for p in j['meshes'][0]['primitives']:
        name = j['materials'][p['material']]['name']; T = take(j, raw, p['indices']).reshape(-1, 3).astype(np.int64); V = {k: take(j, raw, i) for k, i in p['attributes'].items() if k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0')}
        if name.endswith('Fur'): V, T = thinner(V, T, keep, wide, bend, tones_of(j, raw, p['material']), 7)
        elif len(T) > 200: V, T = simpler(V, T, max(skin, 60 / len(T)))
        V, T = packed(V, T); told[name] = len(T); P = V['POSITION'].astype(np.float32); w = V['WEIGHTS_0'].astype(np.float32); w /= w.sum(1, keepdims=True)
        a = dict(POSITION=put(P, 5126, 'VEC3', 34962, min=P.min(0).tolist(), max=P.max(0).tolist()), NORMAL=put(unit(V['NORMAL']).astype(np.float32), 5126, 'VEC3', 34962), TEXCOORD_0=put(V['TEXCOORD_0'].astype(np.float32), 5126, 'VEC2', 34962),
            JOINTS_0=put(V['JOINTS_0'].astype(np.uint16), 5123, 'VEC4', 34962), WEIGHTS_0=put(w, 5126, 'VEC4', 34962))
        prims.append(dict(attributes=a, indices=put(T.astype(np.uint32).reshape(-1), 5125, 'SCALAR', 34963), material=p['material']))
    bind = take(j, raw, j['skins'][0]['inverseBindMatrices']).astype(np.float32); s = dict(j['skins'][0], inverseBindMatrices=put(bind, 5126, 'MAT4'))
    plain = [{k: v for k, v in m.items() if k in ('name', 'doubleSided', 'alphaMode', 'alphaCutoff')} for m in j['materials']]
    new = dict(asset=dict(version='2.0', generator='Tools/animal_lods.py', extras=dict(source=hashlib.sha256(f.read_bytes()).hexdigest(), step=step, triangles=told)), scene=0, scenes=j['scenes'], nodes=j['nodes'], skins=[s],
        meshes=[dict(j['meshes'][0], primitives=prims)], materials=plain, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(out))])
    head = json.dumps(new, separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4)
    while len(out) % 4: out.append(0)
    to = f.parent / 'lod' / f'{f.stem}_{step}.glb'; to.parent.mkdir(exist_ok=True)
    to.write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(head) + len(out)) + struct.pack('<II', len(head), 0x4E4F534A) + head + struct.pack('<II', len(out), 0x004E4942) + bytes(out)); return sum(told.values()), told

if __name__ == '__main__':
    for f in sorted(SRC.glob('*.glb')):
        if len(sys.argv) > 1 and f.stem not in sys.argv[1:]: continue
        for step in STEPS: n, told = build(f, step); print(f.stem, step, n, told, flush=True)
