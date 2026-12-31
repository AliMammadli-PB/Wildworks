"""A dry floor under the boards of GX_Rowboat: the sea goes on inside a hull, and between the boards it was to be seen. A sheet as wide as the hull at that height, of the boards' own wood.
Run once on a new model of the boat: python3 Tools/boat_pan.py Art/genesis/found/GX_Rowboat.glb"""
import json, struct, sys; from pathlib import Path
import numpy as np
f = Path(sys.argv[1]); d = f.read_bytes(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); b = bytearray(d[28 + n:]); H = .044
def get(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]; assert 'byteStride' not in v; return np.frombuffer(b, t, a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w).copy()
def put(x, kind, **more):
    while len(b) % 4: b.append(0)
    j['bufferViews'].append(dict(buffer=0, byteOffset=len(b), byteLength=x.nbytes)); b.extend(x.tobytes()); j['accessors'].append(dict(bufferView=len(j['bufferViews']) - 1, componentType={'f': 5126, 'u': 5125}[x.dtype.kind], count=len(x), type=kind, **more)); return len(j['accessors']) - 1
prim = {j['materials'][p['material']]['name']: p for m in j['meshes'] for p in m['primitives']}; white, board = prim['GX_BoatWhite'], prim['GX_Board']; assert not j.get('dry'), 'it has one'
P, I = get(white['attributes']['POSITION']), get(white['indices']).reshape(-1, 3); T = P[I]; s = T[:, :, 1] - H; cut = []
for t, h in zip(T, s):
    if h.min() < 0 < h.max():
        q = [t[a] + (t[c] - t[a]) * h[a] / (h[a] - h[c]) for a, c in ((0, 1), (1, 2), (2, 0)) if h[a] * h[c] < 0]
        if len(q) == 2: cut.append((*q[0][[0, 2]], *q[1][[0, 2]]))
cut = np.array(cut); X = np.arange(cut[:, [0, 2]].min() + .004, cut[:, [0, 2]].max() - .002, .08); W = []
for x in X: z = [a + (c - a) * (x - u) / (v - u) for u, a, v, c in cut if min(u, v) <= x <= max(u, v) and abs(u - v) > 1e-6]; W.append(min(abs(k) for k in z) + .006)
x = np.repeat(X, 2); z = np.stack([-np.array(W), np.array(W)], 1).ravel(); new = np.stack([x, np.full(len(x), H), z], 1).astype('<f4'); k = np.arange(len(X) - 1) * 2; tri = np.concatenate([np.stack([k, k + 1, k + 2], 1), np.stack([k + 1, k + 3, k + 2], 1)])
up = np.cross(new[tri[0, 1]] - new[tri[0, 0]], new[tri[0, 2]] - new[tri[0, 0]])[1]; tri = tri if up > 0 else tri[:, ::-1]
old = {a: get(i) for a, i in board['attributes'].items()}; m = len(old['POSITION']); assert set(old) == {'POSITION', 'NORMAL', 'TEXCOORD_0'}
P = np.r_[old['POSITION'], new].astype('<f4'); board['attributes'] = dict(POSITION=put(P, 'VEC3', min=P.min(0).tolist(), max=P.max(0).tolist()), NORMAL=put(np.r_[old['NORMAL'], np.tile([0, 1, 0], (len(new), 1))].astype('<f4'), 'VEC3'), TEXCOORD_0=put(np.r_[old['TEXCOORD_0'], np.stack([x / 2, .5 + z / 2], 1)].astype('<f4'), 'VEC2'))
board['indices'] = put(np.r_[get(board['indices']).ravel(), (tri + m).ravel()].astype('<u4'), 'SCALAR'); j['buffers'][0]['byteLength'] = len(b)
while len(b) % 4: b.append(0)
h = json.dumps(j, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4); f.write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(h) + len(b)) + struct.pack('<II', len(h), 0x4E4F534A) + h + struct.pack('<II', len(b), 0x4E4942) + bytes(b)); print(f.name, len(X), 'stations', np.round([X[0], X[-1]], 2), 'half widths', np.round(W[::6], 3), len(tri), 'triangles')
