"""The clock on the shelf of the big house (a scan of Poly Haven, CC0) stood at three o'clock for ever: its hands are part of the furniture's one mesh. This takes them out of
Art/genesis/found/GX_BigHouseThings.glb; the game hangs GX_ClockHour and GX_ClockMinute there instead and turns them (UGenesisSession::Hang, FGXParlour::Hands). Whatever comes out
of Art/blender/housethings.py needs it once more; a second run finds nothing to do.
  python3 -I Tools/clock_hands.py Art/genesis/found/GX_BigHouseThings.glb
  python3 -I Tools/clock_hands.py --make <mantel_clock_01.gltf> Art/genesis/found        the two hands themselves, from the scan"""
import json, struct, sys
import numpy as np
from pathlib import Path
SIZE, FOOT = 1.05, (102., -508., 93.12)   # as housethings.py sets it down: how large, and where its foot stands (centimetres of the house in the game)
AXIS = (0., .0915)                 # of the scan: what the hands turn about, across and up
# of the scan, metres: across, up, out of its middle to the front
HANDS = {'Minute': ((-.0045, .0045), (.0869, .1378), (.0475, .0485)), 'Hour': ((-.0045, .0357), (.0869, .0961), (.0468, .0478))}

def read(p):
    b = Path(p).read_bytes(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), bytearray(b), 28 + n
def view(g, b, at, i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    assert not v.get('byteStride') or v['byteStride'] == np.dtype(t).itemsize * k
    return np.frombuffer(b, t, a['count'] * k, at + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)

def take(path):
    g, b, at = read(path); gone = 0
    for m in g['meshes']:
        for p in m['primitives']:
            P = view(g, b, at, p['attributes']['POSITION']) * 100.; I = view(g, b, at, p['indices'])
            T = I.reshape(-1, 3); x, y, z = P[:, 0] - FOOT[0], P[:, 2] - FOOT[1], P[:, 1]   # in the game's room: across, out of the shelf, up
            near = (abs(x) < 19) & (abs(y) < 8) & (z > 92) & (z < 112)
            if not near.any(): continue
            # what hangs together: a hand is an island of its own, and lies in its box as a whole
            pt = np.unique(P.round(3), axis=0, return_inverse=True)[1].ravel(); G = np.arange(pt.max() + 1); L = pt[T[near[T].all(1)]]
            while True:
                low = G[L].min(1); was = G.copy(); [np.minimum.at(G, L[:, k], low) for k in range(3)]; G = G[G]
                if (was == G).all(): break
            isle = G[pt]
            for name, box in HANDS.items():
                q = np.stack([x, z - FOOT[2], y], 1) / (100 * SIZE); inside = near & np.all([(q[:, k] > box[k][0]) & (q[:, k] < box[k][1]) for k in range(3)], 0)
                whole = [i for i in np.unique(isle[inside]) if inside[(isle == i) & near].all()]; hit = np.isin(isle, whole)[T].all(1) & near[T].all(1)
                hit &= ~((T[:, 0] == T[:, 1]) & (T[:, 1] == T[:, 2]))
                if hit.any(): print(f'{name}: {hit.sum()} triangles, {P[T[hit].ravel()].min(0).round(2)} .. {P[T[hit].ravel()].max(0).round(2)}'); gone += int(hit.sum()); T[hit] = T[hit][:, :1]   # no room is made in the file: three times the same corner is nothing
    if gone: Path(path).write_bytes(b)
    print(f'WW clock hands: {gone} triangles taken out' if gone else 'WW clock hands: nothing left to take out')

def make(src, out):
    g = json.loads(Path(src).read_text()); b = (Path(src).parent / g['buffers'][0]['uri']).read_bytes(); p = g['meshes'][0]['primitives'][0]
    P, N, I = (view(g, b, 0, i).copy() for i in (p['attributes']['POSITION'], p['attributes']['NORMAL'], p['indices'])); T = I.reshape(-1, 3)
    for name, box in HANDS.items():
        q = np.stack([P[:, 0], P[:, 1], P[:, 2]], 1); ok = np.all([(q[:, k] > box[k][0]) & (q[:, k] < box[k][1]) for k in range(3)], 0); t = T[ok[T].all(1)]; use, t = np.unique(t, return_inverse=True); t = t.reshape(-1, 3)
        v, n = P[use].copy(), N[use].copy(); v -= np.array([AXIS[0], AXIS[1], 0], 'f4')
        if name == 'Hour': v, n = (np.stack([-a[:, 1], a[:, 0], a[:, 2]], 1) for a in (v, n))   # it lay at three; both point at twelve
        v = (v * SIZE).astype('<f4'); n = n.astype('<f4'); t = t.astype('<u4'); uv = np.zeros((len(v), 2), '<f4'); parts = [v.tobytes(), n.tobytes(), uv.tobytes(), t.tobytes()]; at = np.cumsum([0] + [len(x) for x in parts]).tolist()
        j = {'asset': {'version': '2.0', 'generator': 'clock_hands.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': f'GX_Clock{name}', 'mesh': 0}], 'meshes': [{'name': f'GX_Clock{name}', 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2}, 'indices': 3, 'material': 0}]}],
             'materials': [{'name': 'GX_ClockHand', 'pbrMetallicRoughness': {'baseColorFactor': [.052, .052, .052, 1], 'metallicFactor': 0., 'roughnessFactor': .56}}], 'buffers': [{'byteLength': at[-1]}],
             'bufferViews': [{'buffer': 0, 'byteOffset': at[k], 'byteLength': len(parts[k]), 'target': 34963 if k == 3 else 34962} for k in range(4)],
             'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': len(v), 'type': 'VEC3', 'min': v.min(0).tolist(), 'max': v.max(0).tolist()}, {'bufferView': 1, 'componentType': 5126, 'count': len(v), 'type': 'VEC3'}, {'bufferView': 2, 'componentType': 5126, 'count': len(v), 'type': 'VEC2'}, {'bufferView': 3, 'componentType': 5125, 'count': t.size, 'type': 'SCALAR'}]}
        h = json.dumps(j).encode(); h += b' ' * (-len(h) % 4); d = b''.join(parts); d += b'\0' * (-len(d) % 4)
        (Path(out) / f'GX_Clock{name}.glb').write_bytes(struct.pack('<4sIIII', b'glTF', 2, 28 + len(h) + len(d), len(h), 0x4E4F534A) + h + struct.pack('<II', len(d), 0x004E4942) + d)
        print(f'GX_Clock{name}.glb: {len(t)} triangles, {(v.min(0) * 100).round(2)} .. {(v.max(0) * 100).round(2)} cm')

if __name__ == '__main__': make(*sys.argv[2:4]) if sys.argv[1] == '--make' else take(sys.argv[1])
