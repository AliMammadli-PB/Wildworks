"""Where the scanned rocks end below: writes Source/Wildworks/RockFeet.inl, which AWWIsland::Hangs asks when it sets them out.
A scan is an open sheet, and its lower edge is not level: at the ends of a cliff it lies metres above the foot in the middle. The box round the model
knows nothing of that, so the middle stood in the ground and the ends hung in the air. A cliff (its open side along +X) gives where it ends below in
24 strips across, each time the highest of three narrow ones; a heap of stones, on its own sheet of ground, the highest point of its rim in each of 32 directions.
    git lfs pull -I "Art/genesis/found/GX_*Cliff*.glb,Art/genesis/found/GX_Rubble*.glb,Art/genesis/found/GX_ShoreRock*.glb"
    python3 Tools/rock_feet.py        again whenever one of these models is made anew (numpy; no Unreal)"""
import json, struct
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
CLIFFS, HEAPS = ('RockCliff', 'SeaCliff1', 'SeaCliff2', 'SeaCliff3'), ('Rubble1', 'Rubble2', 'Rubble3', 'ShoreRock1', 'ShoreRock2')


def model(name):
    """Points in Unreal's axes (cm; a glb's Z is Blender's -Y and Unreal's Y), and the triangles over points that are welded."""
    raw = (ROOT / f'Art/genesis/found/GX_{name}.glb').read_bytes(); assert raw[:4] == b'glTF', f'GX_{name}.glb is not here: git lfs pull'
    n = struct.unpack('<I', raw[12:16])[0]; doc = json.loads(raw[20:20 + n]); body = 20 + n + 8
    def read(i):
        a = doc['accessors'][i]; v = doc['bufferViews'][a['bufferView']]; kind = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]; k = {'VEC3': 3, 'SCALAR': 1}[a['type']]
        assert v.get('byteStride', k * np.dtype(kind).itemsize) == k * np.dtype(kind).itemsize
        return np.frombuffer(raw, kind, a['count'] * k, body + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
    points, corners, count = [], [], 0
    for node in doc['nodes']:
        if 'mesh' not in node: continue
        assert not {'matrix', 'rotation', 'translation'} & set(node), f'GX_{name}: a part that is moved or turned'
        for part in doc['meshes'][node['mesh']]['primitives']:
            p = read(part['attributes']['POSITION']) * np.array(node.get('scale', [1, 1, 1])); points.append(p); corners.append(read(part['indices']).reshape(-1, 3).astype(int) + count); count += len(p)
    p, c = np.concatenate(points)[:, [0, 2, 1]] * 100., np.concatenate(corners)
    _, first, same = np.unique(np.round(p, 1), axis=0, return_index=True, return_inverse=True); c = same.ravel()[c]
    return p[first], c[(c[:, 0] != c[:, 1]) & (c[:, 1] != c[:, 2]) & (c[:, 0] != c[:, 2])]


def feet(name):
    p, c = model(name); low, high = p.min(0), p.max(0); out = []
    if name in CLIFFS:
        strip = np.minimum(((p[:, 1] - low[1]) / (high[1] - low[1]) * 72).astype(int), 71); end = [own[p[own, 2].argmin()] for k in range(72) if (own := np.flatnonzero(strip == k)).size]
        out = [max((p[i] for i in end[k:k + 3]), key=lambda q: q[2]) for k in range(0, len(end), 3)]
    else:
        e = np.sort(np.concatenate([c[:, [0, 1]], c[:, [1, 2]], c[:, [2, 0]]]), 1); pair, times = np.unique(e, axis=0, return_counts=True); rim = np.unique(pair[times == 1])
        rim = rim[np.abs((p[rim, :2] - (low + high)[:2] / 2) / ((high - low)[:2] / 2)).max(1) > .5]   # not a hole in the middle
        way = (np.arctan2(p[rim, 1] - (low + high)[1] / 2, p[rim, 0] - (low + high)[0] / 2) / (2 * np.pi) * 32).astype(int) % 32
        for k in range(32):
            if (own := rim[way == k]).size: out.append(p[own[p[own, 2].argmax()]])
    return low, high, np.array(out)


if __name__ == '__main__':
    text = ['// Written by Tools/rock_feet.py from the models themselves; not by hand. Where a scanned rock ends below, cm, in its own axes.', '// { model, the box it was measured in (least, most), points }']
    for name in CLIFFS + HEAPS:
        low, high, out = feet(name); v = lambda q: '{ ' + ', '.join(f'{x:.0f}' for x in q) + ' }'
        text.append(f'{{ TEXT("GX_{name}"), {v(low)}, {v(high)}, {{ ' + ', '.join(v(q) for q in out) + ' } },'); print(f'GX_{name}: {len(out)} points, {out[:, 2].min() - low[2]:.0f} to {out[:, 2].max() - low[2]:.0f} cm over its lowest')
    (ROOT / 'Source/Wildworks/RockFeet.inl').write_text('\n'.join(text) + '\n', encoding='utf-8')
