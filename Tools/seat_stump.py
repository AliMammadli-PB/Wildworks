"""The stump Rauf sits on by the fire (GenesisSignal.cpp): 36 cm high, 38 across, sawn above and below. Bark and end grain are the pictures of the bed's own logs (GX_Bed.glb), CC0.
  python3 Tools/seat_stump.py        writes Art/genesis/found/GX_SeatStump.glb, front and foot as everything there; numpy only"""
import json, struct
import numpy as np
from pathlib import Path
FOUND = Path(__file__).resolve().parents[1] / 'Art/genesis/found'
b = (FOUND / 'GX_Bed.glb').read_bytes(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); blob = b[28 + n:]
rng = np.random.default_rng(2316); out, views, accs, mats, tex, img, prims = bytearray(), [], [], [], [], [], []
def keep(d):
    while len(out) % 4: out.append(0)
    views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(d)}); out.extend(d); return len(views) - 1
def add(x, kind):
    x = np.ascontiguousarray(x); accs.append({'bufferView': keep(x.tobytes()), 'componentType': 5126 if x.dtype == np.float32 else 5125, 'count': len(x), 'type': kind} | ({'min': x.min(0).tolist(), 'max': x.max(0).tolist()} if kind == 'VEC3' else {})); return len(accs) - 1
def skin(name):   # a material of the bed with its pictures
    m = json.loads(json.dumps(next(m for m in j['materials'] if m['name'] == name)))
    def own(o):
        for k, v in o.items():
            if k.endswith('Texture'):
                s = j['images'][j['textures'][v['index']]['source']]; w = j['bufferViews'][s['bufferView']]; at = w.get('byteOffset', 0)
                if s.get('name') not in [i['name'] for i in img]: img.append({'mimeType': s['mimeType'], 'name': s.get('name'), 'bufferView': keep(blob[at:at + w['byteLength']])}); tex.append({'source': len(img) - 1, 'sampler': 0})
                v['index'] = [i['name'] for i in img].index(s.get('name')); v.pop('extensions', None)
            elif isinstance(v, dict): own(v)
    own(m); mats.append(m)
    if 'End' in name: m['pbrMetallicRoughness']['baseColorFactor'] = [.42, .37, .31, 1]   # sawn long ago: grey, not fresh
    return len(mats) - 1
def part(P, UV, F, mat):
    N = np.zeros_like(P); f = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for k in range(3): np.add.at(N, F[:, k], f)
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    prims.append({'attributes': {'POSITION': add(P.astype('f4'), 'VEC3'), 'NORMAL': add(N.astype('f4'), 'VEC3'), 'TEXCOORD_0': add(UV.astype('f4'), 'VEC2')}, 'indices': add(F.reshape(-1, 1).astype('u4'), 'SCALAR'), 'material': mat})
R, H, A = .19, 36, 180; a = np.linspace(0, 2 * np.pi, A + 1)
wave = lambda t: sum(rng.uniform(.3, 1) / k * np.cos(k * t + p) for k, p in ((2, .7), (3, 2.1), (5, 4.), (7, 1.3)))
low = wave(a) * .012; ridge = sum(np.cos(k * a + rng.uniform(0, 6.28)) for k in (17, 23, 31, 44)) * .0016   # the trunk is no pipe, and its bark is furrowed
y = np.linspace(-.07, .36, H + 1); wander = np.cumsum(rng.normal(0, .02, H + 1))
P = np.array([[(R + low[i] + np.interp((a[i] + wander[k]) % (2 * np.pi), a, ridge) + .022 * np.exp(-(yy + .07) / .09)) * f(a[i]) if f else yy for f in (np.cos, None, np.sin)] for k, yy in enumerate(y) for i in range(A + 1)])
UV = np.array([[a[i] / (2 * np.pi) * 2, -yy / .6] for yy in y for i in range(A + 1)])
F = np.array([t for k in range(H) for i in range(A) for q in [k * (A + 1) + i] for t in ((q, q + A + 1, q + 1), (q + 1, q + A + 1, q + A + 2))])
part(P, UV, F, skin('GX_bark_brown_02'))
seam = np.r_[np.arange(H + 1) * (A + 1), np.arange(H + 1) * (A + 1) + A]   # one normal on both sides of the seam
v = accs[prims[0]['attributes']['NORMAL']]; o = views[v['bufferView']]['byteOffset']; q = np.frombuffer(bytes(out[o:o + 12 * v['count']]), 'f4').reshape(-1, 3).copy(); m = q[seam[:H + 1]] + q[seam[H + 1:]]; m /= np.linalg.norm(m, axis=1, keepdims=True); q[seam[:H + 1]] = q[seam[H + 1:]] = m; out[o:o + q.nbytes] = q.astype('f4').tobytes()
rim = P[-(A + 1):]; rings = 10; T = np.concatenate([np.stack([rim[:, 0] * s, np.full(A + 1, .36 + .004 * (1 - s ** 6) + 0 * s), rim[:, 2] * s], 1) for s in np.linspace(1, .001, rings)]); T[:, 1] += np.where(np.hypot(T[:, 0], T[:, 2]) < .17, np.cos(T[:, 0] * 90 + .4) * .0008, 0)   # sawn by hand: a little hollow and waved
part(T, np.stack([.5 + T[:, 0] / .44, .5 + T[:, 2] / .44], 1), np.array([t for k in range(rings - 1) for i in range(A) for q in [k * (A + 1) + i] for t in ((q, q + A + 1, q + 1), (q + 1, q + A + 1, q + A + 2))]), skin('GX_TreeEnd001'))
while len(out) % 4: out.append(0)
g = {'asset': {'version': '2.0', 'generator': 'seat_stump.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': 'GX_SeatStump', 'mesh': 0}], 'meshes': [{'name': 'GX_SeatStump', 'primitives': prims}], 'materials': mats, 'textures': tex, 'images': img, 'samplers': [{'wrapS': 10497, 'wrapT': 10497}], 'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(out)}]}
if j.get('extensionsUsed'): g['extensionsUsed'] = j['extensionsUsed']
head = json.dumps(g).encode(); head += b' ' * (-len(head) % 4)
(FOUND / 'GX_SeatStump.glb').write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(head) + len(out)) + struct.pack('<II', len(head), 0x4E4F534A) + head + struct.pack('<II', len(out), 0x004E4942) + bytes(out))
print(sum(accs[p['indices']]['count'] // 3 for p in prims), 'triangles,', round(len(out) / 1e6, 1), 'MB')
