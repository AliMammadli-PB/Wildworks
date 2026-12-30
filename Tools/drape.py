"""What hangs on Nigar falls by its own weight: her scarf is cloth that is worked out picture by picture, and goes into the reels as a body of its own, NigarScarf, with bones enough for its folds. Skinned to her
back alone it stood off her shoulders like a ring, and its ends rose with her when she bent (Ali, 30 December).
  python3 Tools/drape.py cut            takes the scarf out of Art/genesis/room/NigarHere.glb and makes NigarScarf.glb of it: after every new NigarHere.glb (Tools/face_in.py); cut keep: when only her jacket is new
  python3 Tools/drape.py tail           gives NigarHair.glb and NigarHairLight.glb bones for what is tied behind her head: after every new hair
  python3 Tools/drape.py <stage> ...    works out how it moves in every act of these stages (all: wherever she is) and writes it into Content/Genesis/Stages/<stage>.reel: after room_acts.py, live_acts.py, stage_acts.py
  python3 Tools/drape.py hide           takes out of her jacket what the scarf covers in every picture: last, when all stages are done
How: every other point of the sheet that the scarf was modelled as, held to each other by their distances (extended position based dynamics), pushed out of her jacket, neck and head as these move, laid on the table's top,
kept out of each other where two layers meet. An act begins from cloth that has hung still for a while in its first picture; one that goes round is worked out three times and its end led into its beginning.
Needs numpy, scipy, numba."""
import json, os, struct, sys, time
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')   # small sums: more threads only wait for each other
from pathlib import Path
import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import ConvexHull, cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent)); import reel
ROOT = Path(__file__).resolve().parents[1]; ROOM = ROOT / 'Art/genesis/room'; AT = ROOT / 'Content/Genesis/Stages'; HER, BODY, SLOT = 'NigarHere', 'NigarScarf', 'GX_Nigar_Serf'
HANGS, HOLDS, RUBS = (1.22, 1.40), .06, .45   # below the first height (in the model) all is free, above the other it keeps its place on her, by so much in every step; how much wool sticks to linen
MITTS = 's29',   # stages in which her hands lie one in the other where the scarf's end hangs: caught between ten fingers it fluttered as in a wind. There the wool feels them as one smooth thing
FPS, SUB, THICK, LAYER = 30, 12, .008, .008   # steps in a picture; how near the middle of the wool comes to the jacket's points, and to itself (metres)
SHEET, TUFT, STEP, BONES = (303, 37), 20, 2, (51, 5)   # the scarf's rows and columns as it was modelled, the points of a thread of its fringe, every how many are worked out, and its bones along and across
KIND = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; WIDE = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)

class Glb:
    def __init__(s, f): b = Path(f).read_bytes(); n = struct.unpack('<I', b[12:16])[0]; s.j = json.loads(b[20:20 + n]); s.b = b[28 + n:]
    def raw(s, v): v = s.j['bufferViews'][v]; at = v.get('byteOffset', 0); return s.b[at:at + v['byteLength']]
    def __getitem__(s, i):
        a = s.j['accessors'][i]; w, d = WIDE[a['type']], np.dtype(KIND[a['componentType']]); x = np.zeros((a['count'], w), d)
        if 'bufferView' in a: v = s.j['bufferViews'][a['bufferView']]; x = np.ndarray(x.shape, d, s.b, v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride') or w * d.itemsize, d.itemsize)).copy()
        if 'sparse' in a: q = a['sparse']; x[np.frombuffer(s.raw(q['indices']['bufferView']), KIND[q['indices']['componentType']], q['count'], q['indices'].get('byteOffset', 0))] = np.frombuffer(s.raw(q['values']['bufferView']), d, q['count'] * w, q['values'].get('byteOffset', 0)).reshape(-1, w)
        return x
    def save(s, f):   # only what is still asked for
        j, out, views = s.j, bytearray(), []; used = {}
        def view(v):
            if v not in used: out.extend(b'\0' * (-len(out) % 4)); d = s.raw(v); used[v] = len(views); views.append({**j['bufferViews'][v], 'buffer': 0, 'byteOffset': len(out)}); out.extend(d)
            return used[v]
        keep, order = {}, []
        def acc(i):
            if i not in keep: keep[i] = len(order); order.append(j['accessors'][i])
            return keep[i]
        for m in j['meshes']:
            for p in m['primitives']:
                p['indices'] = acc(p['indices']); p['attributes'] = {k: acc(v) for k, v in p['attributes'].items()}
                if 'targets' in p: p['targets'] = [{k: acc(v) for k, v in t.items()} for t in p['targets']]
        for k in j['skins']: k['inverseBindMatrices'] = acc(k['inverseBindMatrices'])
        mats = sorted({p['material'] for m in j['meshes'] for p in m['primitives']}); tex = lambda m: [m[a] for a in ('normalTexture', 'occlusionTexture', 'emissiveTexture') if a in m] + [m.get('pbrMetallicRoughness', {})[a] for a in ('baseColorTexture', 'metallicRoughnessTexture') if a in m.get('pbrMetallicRoughness', {})]
        j['materials'] = [json.loads(json.dumps(j['materials'][m])) for m in mats]; [p.update(material=mats.index(p['material'])) for m in j['meshes'] for p in m['primitives']]; T = sorted({t['index'] for m in j['materials'] for t in tex(m)}); [t.update(index=T.index(t['index'])) for m in j['materials'] for t in tex(m)]
        j['textures'] = [dict(j['textures'][t]) for t in T]; I = sorted({t['source'] for t in j['textures']}); [t.update(source=I.index(t['source'])) for t in j['textures']]; j['images'] = [{**j['images'][i], 'bufferView': view(j['images'][i]['bufferView'])} for i in I]
        new = []
        for a in order:
            a = json.loads(json.dumps(a))
            if 'bufferView' in a: a['bufferView'] = view(a['bufferView'])
            if 'sparse' in a: [a['sparse'][k].update(bufferView=view(a['sparse'][k]['bufferView'])) for k in ('indices', 'values')]
            new.append(a)
        j['accessors'], j['bufferViews'] = new, views; out.extend(b'\0' * (-len(out) % 4)); j['buffers'] = [dict(byteLength=len(out))]; t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
        Path(f).write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(out)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out)); return Path(f).stat().st_size
    def add(s, x, kind, type_, **more):   # numbers of ours, behind what is there
        x = np.asarray(x, KIND[kind]); s.b = s.b + b'\0' * (-len(s.b) % 4); s.j['bufferViews'].append(dict(buffer=0, byteOffset=len(s.b), byteLength=x.nbytes)); s.b += x.tobytes(); s.j['accessors'].append(dict(bufferView=len(s.j['bufferViews']) - 1, componentType=kind, count=len(x), type=type_, **more)); return len(s.j['accessors']) - 1

def thin(P, gap):   # a point of every little cube
    k = np.floor(P / gap).astype(np.int64); return np.unique(k @ [1, 100003, 10000600009], return_index=True)[1]
def cut(keep=False):   # keep: only the jacket is new, the scarf and how it moves stay as they are
    g = Glb(ROOM / f'{HER}.glb'); j = g.j; slot = lambda p: j['materials'][p['material']]['name']; mine = [(m, p) for m in j['meshes'] for p in m['primitives'] if slot(p) == SLOT]; assert mine, f'{HER}.glb has no {SLOT}: it is cut already'
    if keep: m, p = mine[0]; m['primitives'].remove(p); return print(HER, g.save(ROOM / f'{HER}.glb'), 'bytes')
    (m, p), = mine; joints = [j['nodes'][k]['name'] for k in j['skins'][0]['joints']]; at = p['attributes']; P, N, J, W = g[at['POSITION']].astype(float), g[at['NORMAL']].astype(float), g[at['JOINTS_0']].astype(int), g[at['WEIGHTS_0']].astype(float); W /= W.sum(1, keepdims=True)
    T = m['extras']['targetNames']; dart = g[p['targets'][T.index('dart')]['POSITION']].astype(float) if 'dart' in T else np.zeros_like(P)
    new = np.r_[True, (P[1:] != P[:-1]).any(1)]; own = np.cumsum(new) - 1; first = np.flatnonzero(new); r, c = SHEET; n = r * c; hem = 2 * c * TUFT; assert len(first) in (2 * n, 2 * n + hem), f'a scarf of {len(first)} points: it is a sheet of {r} rows and {c} columns, its outer face first and then the inner, and a thread of {TUFT} points at the end of every column'; t = (own - 2 * n) // TUFT; of = np.where(own < 2 * n, own % n, np.where(t < c, t, (r - 2) * c + t))   # the blend's own order lies in the file still: a point stands as often as it has normals and places in the picture
    face = P[first[:2 * n]].reshape(2, n, 3); mid = face.mean(0); wide = np.zeros((n, len(joints))); np.add.at(wide, (np.repeat(np.arange(n), J.shape[1]), J[first[:n]].ravel()), W[first[:n]].ravel()); dart = dart[first[:2 * n]].reshape(2, n, 3).mean(0); M = mid.reshape(r, c, 3)
    i = np.arange(n).reshape(r, c); e = np.concatenate([np.stack([a.ravel(), b.ravel()], 1) for a, b in ((i[1:], i[:-1]), (i[:, 1:], i[:, :-1]), (i[1:, 1:], i[:-1, :-1]), (i[1:, :-1], i[:-1, 1:]))]); L = np.linalg.norm(mid[e[:, 0]] - mid[e[:, 1]], axis=1); G = coo_matrix((np.r_[L, L], (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()   # how far it is along the wool
    K = i[::STEP, ::STEP].ravel(); way = dijkstra(G, indices=K); z = dict(model=mid[K], weight=wide[K], dart=dart[K], apart=np.packbits(way[:, K] > .05, axis=1), grid=np.array(i[::STEP, ::STEP].shape)); her = Her(); cloth = Cloth(her, z)
    T1, Q1, S1, _ = reel.read(AT / 'otaq.reel')[HER][2]['Here_Loop']; X = cloth.settle(stands(her.up, T1[:1], Q1[:1], S1[:1])[0])   # the wool as it lies on her when she stands still is what all else goes from
    near = np.argpartition(way, 12, 0)[:12].T; wt = np.exp(-(np.take_along_axis(way.T, near, 1) / .009) ** 2) + 1e-9; wt /= wt.sum(1, keepdims=True); c0, c1 = (np.einsum('vk,vkj->vj', wt, q[near]) for q in (mid[K], X)); R = fit(np.einsum('vk,vki,vkj->vij', wt, mid[K][near] - c0[:, None], X[near] - c1[:, None]) + 1e-9 * np.eye(3)); u = c1 + np.einsum('vij,vj->vi', R, mid - c0)
    P1 = u[of] + np.einsum('vij,vj->vi', R[of], P - mid[of]); N1 = np.einsum('vij,vj->vi', R[of], N); br, bc = BONES; MANY = br * bc; rr, cc = np.linspace(0, r - 1, br), np.linspace(0, c - 1, bc); B = i[np.ix_(rr.round().astype(int), cc.round().astype(int))].ravel(); D = dijkstra(G, indices=B)
    y, x = np.divmod(np.arange(n), c); y, x = y / (r - 1) * (br - 1), x / (c - 1) * (bc - 1); y0, x0 = np.minimum(y.astype(int), br - 2), np.minimum(x.astype(int), bc - 2); y, x = y - y0, x - x0; y, x = (v * v * (3 - 2 * v) for v in (y, x)); near = np.stack([y0 * bc + x0, y0 * bc + x0 + 1, (y0 + 1) * bc + x0, (y0 + 1) * bc + x0 + 1], 1); w = np.stack([(1 - y) * (1 - x), (1 - y) * x, y * (1 - x), y * x], 1)
    np.savez_compressed(ROOM / f'{BODY}.npz', apart=z.pop('apart'), tobone=np.where(D[:, K] < .06, D[:, K], 9).astype('f2'), **{k: np.asarray(v, 'f4') for k, v in dict(z, at=X, own=cloth.own, bone=u[B]).items()})   # who lies far from whom along the wool, in bits: as numbers it was 32 MB
    s = Glb(ROOM / f'{HER}.glb'); q = next(q for mm in s.j['meshes'] for q in mm['primitives'] if s.j['materials'][q['material']]['name'] == SLOT); q.pop('targets', None); q['attributes'] = {k: v for k, v in q['attributes'].items() if k == 'TEXCOORD_0'}; q['attributes'].update(POSITION=s.add(P1, 5126, 'VEC3', min=P1.min(0).tolist(), max=P1.max(0).tolist()), NORMAL=s.add(N1 / np.linalg.norm(N1, axis=1, keepdims=True), 5126, 'VEC3'))
    q['attributes']['JOINTS_0'] = s.add(near[of] + 1, 5123, 'VEC4'); q['attributes']['WEIGHTS_0'] = s.add(w[of], 5126, 'VEC4'); own = [np.eye(4), *(np.block([[np.eye(3), -b[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]) for b in u[B])]
    s.j['skins'] = [dict(inverseBindMatrices=s.add(np.array(own).transpose(0, 2, 1).reshape(-1, 16), 5126, 'MAT4'), joints=list(range(1, MANY + 2)), name=f'{BODY}_Rig')]; s.j['meshes'] = [dict(name=BODY, primitives=[q])]
    s.j['nodes'] = [dict(name=f'{BODY}_Rig', children=[1, MANY + 2]), dict(name='root', children=list(range(2, MANY + 2))), *(dict(name=f's{i:03d}', translation=[float(x) for x in b]) for i, b in enumerate(u[B])), dict(name=BODY, mesh=0, skin=0)]; s.j['scenes'] = [dict(name='Scene', nodes=[0])]; s.j['scene'] = 0
    for k in ('animations',): s.j.pop(k, None)
    print(BODY, s.save(ROOM / f'{BODY}.glb'), 'bytes,', len(K), 'points of cloth,', MANY, 'bones'); m['primitives'].remove(p); print(HER, g.save(ROOM / f'{HER}.glb'), 'bytes')

def fit(H):   # the turns that bring the first points nearest to the second
    U, _, Vt = np.linalg.svd(H); V = np.swapaxes(Vt, -1, -2).copy(); V[..., 2] *= np.sign(np.linalg.det(V @ np.swapaxes(U, -1, -2)))[..., None]; return V @ np.swapaxes(U, -1, -2)
@njit(cache=True)
def step(X, V, W, E, L0, A, C, Cn, near, H, S, Ld, dt, sub, G, wind, top, mu, hold, Kt, Ks, stay, At, As, lap):   # one picture. X, V: points; E, L0, A: pairs, how far apart, how soft; C, Cn: her points now and then, near: which of them each may touch, H: how near; S, Ld: pairs of other layers
    n = len(X); lam = np.zeros(len(E)); P = X.copy()
    for s in range(sub):
        a = (s + 1.) / sub; b = s / float(sub)
        for i in range(n):
            for k in range(3): V[i, k] = (V[i, k] + dt * (G[k] + wind[k])) * (1 - 2.2 * dt); P[i, k] = X[i, k]; X[i, k] += dt * V[i, k]
            if hold[i] > 0:   # what her hand has hold of
                for k in range(3): X[i, k] += ((Kt[i, k] * (1 - a) + Ks[i, k] * a) - X[i, k]) * hold[i]
            if stay[i] > 0:   # what is wound round her neck keeps its place on her
                for k in range(3): X[i, k] += ((At[i, k] * (1 - a) + As[i, k] * a) - X[i, k]) * stay[i]
        lam[:] = 0
        for it in range(4):
            for q in range(len(E)):
                i, j = E[q, 0], E[q, 1]; x, y, z = X[i, 0] - X[j, 0], X[i, 1] - X[j, 1], X[i, 2] - X[j, 2]; l = np.sqrt(x * x + y * y + z * z) + 1e-12; al = A[q] / (dt * dt); dl = (-(l - L0[q]) - al * lam[q]) / (2 + al); lam[q] += dl; f = dl / l
                X[i, 0] += f * x; X[i, 1] += f * y; X[i, 2] += f * z; X[j, 0] -= f * x; X[j, 1] -= f * y; X[j, 2] -= f * z
            for q in range(len(S)):
                i, j = S[q, 0], S[q, 1]; x, y, z = X[i, 0] - X[j, 0], X[i, 1] - X[j, 1], X[i, 2] - X[j, 2]; l = np.sqrt(x * x + y * y + z * z) + 1e-12
                if l < Ld[q]: f = .5 * (Ld[q] - l) / l * .6; X[i, 0] += f * x; X[i, 1] += f * y; X[i, 2] += f * z; X[j, 0] -= f * x; X[j, 1] -= f * y; X[j, 2] -= f * z
        for i in range(n):
            for r in range(lap.shape[1]):
                m = lap[i, r]; d = 0.; far = 0.; nn = np.empty(3)
                for k in range(3): nn[k] = Cn[0, m, k] * (1 - a) + Cn[1, m, k] * a; q0 = X[i, k] - (C[0, m, k] * (1 - a) + C[1, m, k] * a); d += q0 * nn[k]; far += q0 * q0
                if -.035 < d < H[i] + .010 and far - d * d < .0004:
                    for k in range(3): X[i, k] += .5 * (H[i] + .010 - d) * nn[k]   # little by little: it slips out, it does not leap
                    break
            best, m = 1e9, -1
            for r in range(near.shape[1]):
                c = near[i, r]; d = 0.
                for k in range(3): d += (X[i, k] - (C[0, c, k] * (1 - a) + C[1, c, k] * a)) ** 2
                if d < best: best = d; m = c
            if best < .0025:
                d = 0.; nn = np.empty(3)
                for k in range(3): nn[k] = Cn[0, m, k] * (1 - a) + Cn[1, m, k] * a; d += (X[i, k] - (C[0, m, k] * (1 - a) + C[1, m, k] * a)) * nn[k]
                if d < H[i]:
                    for k in range(3): X[i, k] += (H[i] - d) * nn[k]
                    t = 0.; go = np.empty(3)   # wool on linen: it goes where the jacket goes
                    for k in range(3): go[k] = (X[i, k] - P[i, k]) - (C[1, m, k] - C[0, m, k]) / sub; t += go[k] * nn[k]
                    for k in range(3): X[i, k] -= mu * (go[k] - t * nn[k])
            if top[0] < X[i, 0] < top[1] and top[2] < X[i, 2] < top[3] and top[4] - .05 < X[i, 1] < top[4] + .006:
                X[i, 1] = top[4] + .006; X[i, 0] -= .5 * (X[i, 0] - P[i, 0]); X[i, 2] -= .5 * (X[i, 2] - P[i, 2])
        for i in range(n):
            v = 0.
            for k in range(3): V[i, k] = (X[i, k] - P[i, k]) / dt; v += V[i, k] ** 2
            if v > 36.: V[i] *= 6. / np.sqrt(v)

def stands(up, T, Q, S):   # every bone's matrix in the glTF's space, picture by picture
    x, y, z, w = np.moveaxis(Q / np.linalg.norm(Q, axis=-1, keepdims=True), -1, 0); R = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(*x.shape, 3, 3)
    M = np.zeros((*x.shape, 4, 4)); M[..., :3, :3] = R * S[..., None, None]; M[..., :3, 3] = T / 100; M[..., 3, 3] = 1; M = reel.SWAP @ M @ reel.SWAP; G = np.empty_like(M)
    for b, u in enumerate(up): G[:, b] = M[:, b] if u < 0 else G[:, u] @ M[:, b]
    return G
class Her:   # her jacket, neck, head and hands as points that push
    def __init__(s):
        g = Glb(ROOM / f'{HER}.glb'); s.names, s.up, s.rest = reel.bones(ROOM / f'{HER}.glb'); s.off = np.linalg.inv(s.rest); joints = [g.j['nodes'][k]['name'] for k in g.j['skins'][0]['joints']]; P, N, W = [], [], []; gone = hidden()
        for m in g.j['meshes']:
            for p in m['primitives']:
                if g.j['materials'][p['material']]['name'].split('_')[-1] not in ('body', 'head', 'el'): continue
                a = {k: g[v].astype(float) for k, v in p['attributes'].items() if k in ('POSITION', 'NORMAL', 'JOINTS_0', 'WEIGHTS_0')}; x = a['POSITION']; ok = (x[:, 1] > .42) & (x[:, 1] < 1.66); f = g[p['indices']].reshape(-1, 3).astype(int); f = np.concatenate([f, gone]) if len(gone) and gone.max() < len(x) and g.j['materials'][p['material']]['name'].endswith('_body') else f; f = f[ok[f].all(1)]
                area = np.linalg.norm(np.cross(x[f[:, 1]] - x[f[:, 0]], x[f[:, 2]] - x[f[:, 0]]), axis=1) / 2; r = np.random.default_rng(3); t = r.choice(len(f), int(area.sum() / 1.2e-5), p=area / area.sum()); b = r.dirichlet((1, 1, 1), len(t)); mix = lambda v: np.einsum('nk,nkj->nj', b, v[f[t]])   # over the cloth evenly: its own points lie far apart where it is smooth
                k = thin(mix(x), .008); f, b, t = f[t[k]], b[k], np.arange(len(k)); w = np.zeros((len(k), len(joints)))
                for c in range(3): np.add.at(w, (np.repeat(np.arange(len(k)), 4), a['JOINTS_0'][f[:, c]].astype(int).ravel()), (a['WEIGHTS_0'][f[:, c]] * b[:, c:c + 1]).ravel())
                P.append(mix(x)); N.append(mix(a['NORMAL'])); N[-1] /= np.maximum(np.linalg.norm(N[-1], axis=1, keepdims=True), 1e-9); W.append(w / w.sum(1, keepdims=True))
        P, N, W = map(np.concatenate, (P, N, W)); q = cKDTree(P).query_pairs(.05, output_type='ndarray'); q = np.concatenate([q, q[:, ::-1]]); d = P[q[:, 1]] - P[q[:, 0]]; up = (d * N[q[:, 0]]).sum(1); under = np.zeros(len(P), bool); o = (up > .003) & (np.linalg.norm(d - up[:, None] * N[q[:, 0]], axis=1) < .010); under[q[o, 0]] = True   # linings, and what lies under a lapel, touch no scarf
        flap = np.zeros(len(P), bool); flap[q[o & (up < .035) & ((N[q[:, 0]] * N[q[:, 1]]).sum(1) > .4), 1]] = True; flap &= ~under   # the lapels: wool that has slipped under them comes out over them
        s.P, s.N, s.W, s.flap = P[~under], N[~under], W[~under], np.flatnonzero(flap[~under]); print(int(under.sum()), 'points lie under others;', len(s.flap), 'of the lapels'); s.order = [s.names.index(n) for n in joints]; s.mitts = False
        side = np.array([-1 if not n.startswith(('hand_', 'thumb', 'index', 'middle', 'ring', 'pinky')) else int(n.endswith('_r')) for n in joints])[s.W.argmax(1)]; s.hands = [np.flatnonzero(side == k) for k in (0, 1)]
    def body(s, G):   # where all of her is that wool can touch
        P, N = s.skin(G, s.P, s.W, s.N)
        if not s.mitts: return P, N
        a, b = s.hands
        for k in ([np.r_[a, b]] if np.linalg.norm(P[a].mean(0) - P[b].mean(0)) < .16 else [a, b]):
            c = P[k].mean(0); f = ConvexHull(P[k]).equations; u = P[k] - c; u /= np.linalg.norm(u, axis=1, keepdims=True); up = u @ f[:, :3].T; t = np.where(up > 1e-3, -(f[:, :3] @ c + f[:, 3]) / np.maximum(up, 1e-3), 9.); q = t.argmin(1); P[k] = c + u * t[np.arange(len(k)), q][:, None]; n = f[q, :3] + u; N[k] = n / np.linalg.norm(n, axis=1, keepdims=True)
        return P, N
    def skin(s, G, P, W, N=None):
        M = (W @ (G @ s.off)[s.order].reshape(-1, 16)).reshape(-1, 4, 4); x = np.einsum('vij,vj->vi', M[:, :3, :3], P) + M[:, :3, 3]
        if N is None: return x
        if isinstance(N, str): return M[:, :3, :3], x
        n = np.einsum('vij,vj->vi', M[:, :3, :3], N); return x, n / np.linalg.norm(n, axis=1, keepdims=True)
class Cloth:
    def __init__(s, her, z=None):
        s.her = her; z = z or np.load(ROOM / 'NigarScarf.npz', allow_pickle=False); s.P, s.W, s.dart = (np.asarray(z[k], float) for k in ('model', 'weight', 'dart')); s.round = np.clip((s.P[:, 1] - HANGS[0]) / (HANGS[1] - HANGS[0]), 0, 1) ** 2 * HOLDS
        if 'at' in z: s.at, s.own, s.bone, tob = (np.asarray(z[k], float) for k in ('at', 'own', 'bone', 'tobone')); s.pull = np.exp(-(tob / .018) ** 2) * (tob < .06) + 1e-7 * (tob < .06); s.pull /= s.pull.sum(1, keepdims=True)
        i = np.arange(len(s.P)).reshape(np.asarray(z['grid']).astype(int)); E, A = [], []
        for dr, dc, soft in ((1, 0, 3e-8), (0, 1, 3e-8), (1, 1, 1e-6), (1, -1, 1e-6), (2, 0, 4e-6), (0, 2, 2e-6), (0, 4, 6e-6), (4, 0, 2e-5)):   # wool hardly stretches, gives way aslant, and is loth to leave its folds
            a, b = i[dr:, max(dc, 0):i.shape[1] + min(dc, 0)], i[:i.shape[0] - dr, max(-dc, 0):i.shape[1] - max(dc, 0)]; E.append(np.stack([a.ravel(), b.ravel()], 1)); A.append(np.full(a.size, soft))
        E, A = np.concatenate(E), np.concatenate(A); o = np.random.default_rng(1).permutation(len(E)); s.E, s.A = E[o].astype(np.int64), A[o]; s.L = np.linalg.norm(s.P[s.E[:, 0]] - s.P[s.E[:, 1]], axis=1)
        s.apart = np.unpackbits(z['apart'], axis=1, count=len(s.P)).astype(bool); s.move = np.linalg.norm(s.dart, axis=1); s.move /= max(s.move.max(), 1e-9); print(len(s.P), 'points,', len(s.E), 'ties;', len(her.P), 'points of hers')
    def settle(s, G):   # from the model's own place it falls onto her shoulders
        s.own = np.zeros_like(s.P); X = s.go([G] * 75, np.zeros(75), np.array([1., 0, 1, 0, 0]), s.her.skin(G, s.P, s.W))[-1]; R, x = s.her.skin(G, s.P, s.W, 'turn'); s.own = np.einsum('vji,vj->vi', R, X - x); print('settled; from the model', np.linalg.norm(s.own, axis=1).mean().round(3), 'round her', int((s.round > .01).sum())); return X
    def lies(s, G): R, x = s.her.skin(G, s.P, s.W, 'turn'); return x + np.einsum('vij,vj->vi', R, s.own)
    def go(s, Gs, dart, top, X, wind=None, before=0):   # picture by picture
        her, V, dt, out = s.her, np.zeros_like(X), 1 / FPS / SUB, []; X = X.copy(); H = None; was = None
        for t, G in enumerate(Gs):
            if was is not G: now = (*her.body(G), her.skin(G, s.P + s.dart * dart[t], s.W), s.lies(G) if hasattr(s, 'own') else None)
            old = now if was is None else old1; was = G; old1 = now
            if np.median(np.linalg.norm(now[2] - old[2], axis=1)) > .25: X = (now[3] if now[3] is not None else now[2]).copy(); V *= 0; old = now   # she is suddenly elsewhere: so is what she wears
            C, Cn = np.stack([old[0], now[0]]), np.stack([old[1], now[1]]); _, near = cKDTree(C[1]).query(X, 5)
            if H is None: first = np.minimum(((X - C[0][near[:, 0]]) * Cn[0][near[:, 0]]).sum(1), THICK)
            H = first + (THICK - first) * min(1., t / 15); p = cKDTree(X).query_pairs(LAYER + .006, output_type='ndarray'); p = p[s.apart[p[:, 0], p[:, 1]]].astype(np.int64) if len(p) else np.zeros((0, 2), np.int64); far = np.minimum(np.linalg.norm(s.P[p[:, 0]] - s.P[p[:, 1]], axis=1), LAYER)
            hold = np.clip((s.move - .55) / .3, 0, 1) * min(1., dart[t] * 3) * .25; blow = np.zeros(3) if wind is None else wind((t - before) / FPS, now[2].mean(0)); at = [o[3] if o[3] is not None else X for o in (old, now)]
            step(X, V, None, s.E, s.L, s.A, C, Cn, near.astype(np.int64), H, p, far, dt, SUB, np.array([0, -9.81, 0.]), blow, top, RUBS, hold, old[2], now[2], s.round, *at, her.flap[cKDTree(C[1][her.flap]).query(X, 8)[1]].astype(np.int64))
            if t == before - 1: V *= 0
            out.append(X.copy())
        return np.array(out)
    def run(s, G, shapes, loop, top, wind=None, note=''):
        n, before, t0 = len(G), 40, time.time(); dart = np.asarray(shapes.get('dart', np.zeros(n)), float); seq = [0] * before + ([f for _ in range(3) for f in range(n - 1)] if loop else list(range(n))); G = list(G)
        out = s.go([G[f] for f in seq], dart[seq], top, s.lies(G[0]), wind, before)[before:]
        if loop:   # the end of the last round turns into that of the round before, which led to where the last began
            m = n - 1; a, last = out[m:2 * m], out[2 * m:3 * m]; k = min(24, m // 2); w = np.clip((np.arange(m) - (m - k)) / k, 0, 1); w = (w * w * (3 - 2 * w))[:, None, None]; last = last * (1 - w) + a * w; out = np.concatenate([last, last[:1]])
        cuts = [0, *(np.flatnonzero(np.median(np.linalg.norm(np.diff(out, axis=0), axis=2), axis=1) > .25) + 1), len(out)]; out = np.concatenate([gaussian_filter1d(out[:-1], 1.1, axis=0, mode='wrap'), out[:1]]) if loop else np.concatenate([gaussian_filter1d(out[a:b], 1.1, axis=0, mode='nearest') for a, b in zip(cuts, cuts[1:])])
        if loop: out[-1] = out[0]
        go = np.linalg.norm(np.diff(out, axis=0), axis=2) * FPS; print(note, len(out), 'pictures', round(time.time() - t0, 1), 's; quickest', go.max().round(2), 'm/s; stretched', self_stretch(out[-1], s.E, s.L), flush=True); return out
    def bones(s, X):   # how each bone's patch of cloth has gone and turned since the wool settled
        n = len(X); M = np.zeros((n, len(s.bone), 4, 4)); M[..., 3, 3] = 1; c0 = s.pull @ s.at
        for i, w in enumerate(s.pull):
            k = np.flatnonzero(w > 1e-5); c = np.einsum('v,fvj->fj', w[k], X[:, k]); R = fit(np.einsum('v,vi,fvj->fij', w[k], s.at[k] - c0[i], X[:, k] - c[:, None])); M[:, i, :3, :3] = R; M[:, i, :3, 3] = c - np.einsum('fij,j->fi', R, c0[i])
        return M
def self_stretch(X, E, L): l = np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1) / L; return np.percentile(l, [1, 50, 99]).round(2).tolist()
def tail():   # the hair that is tied behind her head hangs too: a rope of ten points from where it is tied, and of the rest every hair goes with her head
    P = np.concatenate([g[p['attributes']['POSITION']].astype(float) for g in [Glb(ROOM / 'NigarHair.glb')] for m in g.j['meshes'] for p in m['primitives']]); b = P[P[:, 2] < P[:, 2].min() + .045]; top = np.percentile(b[:, 1], 99.5); low = np.percentile(b[:, 1], .2); y = np.linspace(top, low, 11); line = np.array([[*np.median(b[abs(b[:, 1] - h) < .009], 0)[[0]], h, np.median(b[abs(b[:, 1] - h) < .009], 0)[2]] for h in y]); line[:, 0] = line[:, 0].mean(); tie = line[0] + [0, 0, .012]; line = np.concatenate([tie[None], line[1:]])
    names, _, rest = reel.bones(ROOM / f'{HER}.glb'); head = rest[names.index('Head')]; print('tied at', tie.round(3), 'ends at', line[-1].round(3)); np.savez(ROOM / 'NigarHair.npz', line=line)
    for f in ('NigarHair', 'NigarHairLight'):
        g = Glb(ROOM / f'{f}.glb')
        for m in g.j['meshes']:
            for q in m['primitives']:
                x = g[q['attributes']['POSITION']].astype(float); along = np.interp(-x[:, 1], -line[:, 1], np.arange(11.)); on = np.clip((line[0, 2] + .004 - x[:, 2]) / .012, 0, 1) * (np.linalg.norm(x[:, [0, 2]] - np.stack([np.interp(along, np.arange(11), line[:, k]) for k in (0, 2)], 1), axis=1) < .05); on = on * np.clip(along / 1.4, 0, 1); i = np.clip(np.floor(along - .5).astype(int), 0, 9); t = np.clip(along - .5 - i, 0, 1); k = np.minimum(i + 1, 9)
                last = k == i; t = np.where(last, 0, t); q['attributes']['JOINTS_0'] = g.add(np.stack([i + 2, np.where(last, 0, k + 2), np.ones(len(x), int), 0 * i], 1), 5123, 'VEC4'); q['attributes']['WEIGHTS_0'] = g.add(np.stack([on * (1 - t), on * t, 1 - on, 0 * t], 1), 5126, 'VEC4')   # no bone twice at a point: Blender keeps only the second, and the tip stayed behind where she was modelled
        own = [np.eye(4), head, *(np.block([[np.eye(3), a[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]) for a in line[:-1])]; q, p0 = reel.turned(head[None, :3, :3])[0], head[:3, 3]
        g.j['skins'] = [dict(inverseBindMatrices=g.add(np.array([np.linalg.inv(a) for a in own]).transpose(0, 2, 1).reshape(-1, 16), 5126, 'MAT4'), joints=list(range(1, 13)), name='NigarHair_Rig')]
        g.j['nodes'] = [dict(name='NigarHair_Rig', children=[1, 13]), dict(name='root', children=list(range(2, 13))), dict(name='Head', translation=p0.tolist(), rotation=q.tolist()), *(dict(name=f't{i}', translation=a.tolist()) for i, a in enumerate(line[:-1])), dict(name=f, mesh=0, skin=0)]; g.j['scenes'] = [dict(name='Scene', nodes=[0])]; g.j['scene'] = 0; print(f, g.save(ROOM / f'{f}.glb'), 'bytes')
def between(a, b):   # the smallest turn from one way to another
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v, c = np.cross(a, b), a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / max(1 + c, 1e-6)
def swing(her, G, loop, wool, before=40):   # the rope behind her head, picture by picture; wool: where the scarf's points are
    L = np.load(ROOM / 'NigarHair.npz')['line']; h = her.names.index('Head'); off = her.off[h]; m = len(L); far = np.linalg.norm(np.diff(L, axis=0), axis=1); far2 = np.linalg.norm(L[2:] - L[:-2], axis=1); n = len(G); seq = [0] * before + ([f for _ in range(3) for f in range(n - 1)] if loop else list(range(n))); at = lambda f, x: (G[f][h] @ off @ np.r_[x, 1])[:3]; X = np.array([at(0, x) for x in L]); V = np.zeros_like(X); out = []; dt = 1 / FPS / 16; tree = {}
    def body(f):
        if f not in tree: C, N = her.skin(G[f], her.P, her.W, her.N); k = C[:, 1] > X[-1, 1] - .4; tree[f] = (C[k], N[k], cKDTree(C[k]), cKDTree(wool[f]))
        return tree[f]
    for j, f in enumerate(seq):
        e = seq[max(j - 1, 0)]
        if np.linalg.norm(at(f, L[0]) - at(e, L[0])) > .25: X = np.array([at(f, x) for x in L]); V *= 0; e = f
        C, N, t1, t2 = body(f)
        for s in range(16):
            a = (s + 1) / 16; root = at(e, L[0]) * (1 - a) + at(f, L[0]) * a; lead = at(e, L[1]) * (1 - a) + at(f, L[1]) * a; V = (V + dt * np.array([0, -9.81, 0])) * (1 - 9 * dt); P = X.copy(); X = X + dt * V; X[0] = root; X[1] += (lead - X[1]) * .08
            for _ in range(10):
                for i in range(m - 1): d = X[i + 1] - X[i]; l = np.linalg.norm(d); d *= (l - far[i]) / l; X[i] += d * (.5 if i else 0); X[i + 1] -= d * (.5 if i else 1)
                for i in range(m - 2): d = X[i + 2] - X[i]; l = np.linalg.norm(d); d *= (l - far2[i]) / l * .10; X[i] += d * (.5 if i else 0); X[i + 2] -= d * (.5 if i else 1)
                X[0] = root
            if s % 4 == 3:
                r, k = t1.query(X[1:]); d = ((X[1:] - C[k]) * N[k]).sum(1); w = (d < .013) & (r < .05); X[1:][w] += (.013 - d[w])[:, None] * N[k][w]; r, k = t2.query(X[1:]); w = r < .014; X[1:][w] += (X[1:][w] - wool[f][k[w]]) / np.maximum(r[w], 1e-4)[:, None] * (.014 - r[w])[:, None]
            V = (X - P) / dt; v = np.linalg.norm(V, axis=1, keepdims=True); V *= np.minimum(1, 5 / np.maximum(v, 1e-9))
        if j >= before: out.append(X.copy())
        if j == before - 1: V *= 0
    out = np.array(out)
    if loop: q = n - 1; a, last = out[q:2 * q], out[2 * q:3 * q]; k = min(24, q // 2); w = np.clip((np.arange(q) - (q - k)) / k, 0, 1); w = (w * w * (3 - 2 * w))[:, None, None]; last = last * (1 - w) + a * w; out = np.concatenate([last, last[:1]])
    M = np.tile(np.eye(4), (n, 12, 1, 1)); M[:, 1] = G[:, h]
    for f in range(n):
        R = (G[f][h] @ off)[:3, :3]
        for i in range(m - 1): T = between(R @ (L[i + 1] - L[i]), out[f, i + 1] - out[f, i]); R = T @ R; M[f, 2 + i, :3, :3] = R; M[f, 2 + i, :3, 3] = out[f, i]
    return M
def hidden(): f = ROOM / f'{HER}_hidden.npy'; return np.load(f) if f.exists() else np.zeros((0, 3), int)   # the corners of what hide() took out of her jacket
def far(X, I, seen):   # how far every point is from one that is seen, along the cloth
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra
    _, one = np.unique(np.round(X, 5), axis=0, return_inverse=True); one = one.ravel(); e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); d = np.linalg.norm(X[e[:, 0]] - X[e[:, 1]], axis=1) + 1e-7; n = one.max() + 1
    s = np.zeros(n, bool); s[one[seen]] = True; g = coo_matrix((np.r_[d, np.full(int(s.sum()), 1e-7)], (np.r_[one[e[:, 0]], np.full(int(s.sum()), n)], np.r_[one[e[:, 1]], np.flatnonzero(s)])), shape=(n + 1, n + 1)).tocsr(); return dijkstra(g, directed=False, indices=n, limit=.2)[one]
def hide():   # what lies under the wool in every picture is not drawn: when she turns her head her collar and lapels rise by a finger and would come through
    f = ROOM / f'{HER}.glb'; g = Glb(f); p = next(p for m in g.j['meshes'] for p in m['primitives'] if g.j['materials'][p['material']]['name'].endswith('_body')); I = np.concatenate([g[p['indices']].reshape(-1, 3).astype(int), hidden()]); a = p['attributes']; X, N = g[a['POSITION']].astype(float), g[a['NORMAL']].astype(float); her = Her()
    near = np.flatnonzero((X[:, 1] > 1.27) & (X[:, 1] < 1.60) & (abs(X[:, 0]) < .20)); J, V = g[a['JOINTS_0']][near].astype(int), g[a['WEIGHTS_0']][near].astype(float); W = np.zeros((len(near), len(her.order))); np.add.at(W, (np.repeat(np.arange(len(near)), J.shape[1]), J.ravel()), V.ravel()); W /= W.sum(1, keepdims=True)
    w = Glb(ROOM / f'{BODY}.glb'); q = w.j['meshes'][0]['primitives'][0]['attributes']; Y, K, Z = w[q['POSITION']].astype(float), w[q['JOINTS_0']].astype(int), w[q['WEIGHTS_0']].astype(float); own = np.cumsum(np.r_[True, (Y[1:] != Y[:-1]).any(1)]) - 1; r, c = SHEET; ok = (own < r * c) & (own % c > 2) & (own % c < c - 3) & (own % c % 2 == 0) & (own // c % 2 == 0); Y, K, Z = Y[ok], K[ok], Z[ok]; _, up, rest = reel.bones(ROOM / f'{BODY}.glb'); off = np.linalg.inv(rest); seen = 0; calm = np.ones(len(near), bool)   # calm: never comes through the wool, by however little
    for stage in sorted(AT.glob('*.reel')):
        R = reel.read(stage)
        if BODY not in R: continue
        for act, (T, Q, S, _) in R[BODY][2].items():
            t, q, k, _ = R[HER][2][act]; pick = np.arange(0, len(T), 12); M = stands(up, T[pick], Q[pick], S[pick]) @ off; H = stands(her.up, t[pick], q[pick], k[pick])
            for G, h in zip(M, H):
                m = np.einsum('vk,vkij->vij', Z, G[K][..., :3, :]); x = np.einsum('vij,vj->vi', m[..., :3], Y) + m[..., 3]; C, n = her.skin(h, X[near], W, N[near]); tree = cKDTree(x); hit, over = np.zeros(len(near), bool), np.zeros(len(near), bool)
                for d in (-.016, -.008, 0, .008, .016, .024, .034): at = tree.query(C + n * d, distance_upper_bound=.0085)[0] < .0085; hit |= at; over |= at & (d > .005)
                calm &= over; near, W, calm = near[hit], W[hit], calm[hit]; seen += 1   # only what has been hidden so far is asked on
    un = np.zeros(len(X), bool); un[near] = True; edge = far(X, I, ~un)[near]; keep = calm & (edge < .028) | (edge < .010); un[near[keep]] = False; print('left under the edge:', int(keep.sum()))   # a hand's edge of it goes on under the wool: when she bends, one sees in under it
    gone = un[I].all(1); print('under the wool in all of', seen, 'pictures:', len(near), 'points,', int(gone.sum()), 'of', len(I), 'faces'); np.save(ROOM / f'{HER}_hidden.npy', I[gone].astype(np.int32)); p['indices'] = g.add(I[~gone].ravel(), 5125, 'SCALAR'); print(HER, g.save(f), 'bytes')
def table(stage):   # x from, to, z from, to, how high: in the glTF's space
    f = AT / f'{stage}.json'; none = np.array([1., 0, 1, 0, 0]); 
    if not f.exists(): return none
    p = next((p for p in json.loads(f.read_text(encoding='utf-8'))['puts'] if 'RoomTable' in p[0]), None)
    if not p: return none
    g = Glb(ROOM / 'GX_RoomTable.glb'); q = np.concatenate([g[k['attributes']['POSITION']] for m in g.j['meshes'] for k in m['primitives']]); a = np.radians(p[4]); x, y = q[:, 0], -q[:, 2]; x, y = x * np.cos(a) - y * np.sin(a) + p[1], x * np.sin(a) + y * np.cos(a) + p[2]; return np.array([x.min(), x.max(), -y.max(), -y.min(), q[:, 1].max() + p[3]])
def work(stage, only=None):
    f = AT / f'{stage}.reel'; R = reel.read(f)
    if HER not in R: return print(stage, 'without her')
    her = Her(); her.mitts = stage in MITTS; cloth = Cloth(her); names, up, rest = reel.bones(ROOM / f'{BODY}.glb'); top = table(stage); print(stage, 'table', top.round(2)); acts = dict(R[BODY][2]) if BODY in R and R[BODY][0] == names else {}; hn, hu, hr = reel.bones(ROOM / 'NigarHair.glb'); locks = dict(R['NigarHair'][2]) if 'NigarHair' in R and R['NigarHair'][0] == hn else {}
    for act, (T, Q, S, shapes) in R[HER][2].items():
        if only and act not in only: continue
        here = np.asarray(S)[:, 0] > .5; to = np.where(here, np.arange(len(here)), 0); to = np.maximum.accumulate(to); to = np.where(here[to], to, int(here.argmax())); H = stands(her.up, T, Q, S)[to]; X = cloth.run(H, shapes, act.endswith('_Loop'), top, note=f'{stage} {act}')   # where she is made nothing, what she wears is too
        def told(G, up): t, q = reel.locals_(G, up); return np.where(here[:, None, None], t, 0), q, np.where(here, 1, .001)[:, None] * np.ones(t.shape[:2]), {}
        locks[act] = told(swing(her, H, act.endswith('_Loop'), X), hu); G = np.repeat(rest[None], len(X), 0); G[:, 1:] = cloth.bones(X) @ rest[1:]; acts[act] = told(G, up)
    acts, locks = ({a: c[a] for a in R[HER][2] if a in c} for c in (acts, locks)); T2, Q2 = reel.locals_(hr[None], hu); T0, Q0 = reel.locals_(rest[None], up); out = {}
    for b, (n, r, a) in R.items():
        if b in (BODY, 'NigarHair'): continue
        out[b] = (n, (np.array(r)[:, :3], np.array(r)[:, 3:]), a)
        if b == HER: out[BODY], out['NigarHair'] = (names, (T0[0], Q0[0]), acts), (hn, (T2[0], Q2[0]), locks)
    print(stage, reel.write(f, out), 'bytes')
if __name__ == '__main__':
    if sys.argv[1] == 'cut': cut('keep' in sys.argv)
    elif sys.argv[1] == 'tail': tail()
    elif sys.argv[1] == 'hide': hide()
    else:
        for s in (sorted(p.stem for p in AT.glob('*.reel')) if sys.argv[1] == 'all' else sys.argv[1:]): work(*s.split(':')[:1], only=s.split(':')[1].split('+') if ':' in s else None)
