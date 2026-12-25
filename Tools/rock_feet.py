"""Where the scanned rocks end below: writes Source/Wildworks/RockFeet.inl, which AWWIsland::Hangs asks when it sets them out.
A scan is an open sheet, and its lower edge is not level: at the ends of a cliff it lies metres above the foot in the middle. The box round the model
knows nothing of that, so the middle stood in the ground and the ends hung in the air. A cliff (its open side along +X) gives where it ends below in
24 strips across, each time the highest of three narrow ones; a heap of stones, on its own sheet of ground, the highest point of its rim in each of 32 directions.
A boulder is closed all round, but round below: its box stood on the slope and its downhill rim a metre and more in the air. It gives the underside of its
outline, the lowest point of the outer fifth in each of 24 directions; so do our own rocks of the mountains, twenty metres wide, in each of 32, but right at the
rim: they lay over a gully like a bridge, and on a slope the ground under the rim is a metre lower than two metres further in, so that it stood out like the cap of a mushroom. The boulders are Poly Haven's own models (python3 Tools/fetch_polyhaven.py <names>),
their origin moved as Art/blender/prep_assets.py moves it: to the middle of the foot, the lowest point at zero.
    git lfs pull -I "Art/genesis/found/GX_*Cliff*.glb,Art/genesis/found/GX_Rubble*.glb,Art/genesis/found/GX_ShoreRock*.glb,Art/genesis/found/GX_MountainRock*.glb"
    python3 Tools/rock_feet.py        again whenever one of these models is made anew (numpy; no Unreal)"""
import json, struct
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
CLIFFS, HEAPS, WHOLE = ('RockCliff', 'SeaCliff1', 'SeaCliff2', 'SeaCliff3'), ('Rubble1', 'Rubble2', 'Rubble3', 'ShoreRock1', 'ShoreRock2'), ('MountainRock1', 'MountainRock2')
BOULDERS = {**{f'SM_Rock_{i:02}': ('rock_moss_set_01', f'rock_moss_set_01_rock{i:02}') for i in range(1, 6)}, **{f'SM_Rock_{i:02}': ('rock_moss_set_02', f'rock_moss_set_02_rock{i:02}') for i in (8, 10, 13)},
            'boulder_01': ('boulder_01', None), **{f'namaqualand_boulder_0{i}': (f'namaqualand_boulder_0{i}', None) for i in (2, 4, 5)}}   # the asset in /Game/Props: its folder in Art/polyhaven, its part there (none: the only one)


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


def belly(folder, part):
    at = ROOT / f'Art/polyhaven/{folder}/{folder}.gltf'; doc = json.loads(at.read_text()); raw = (at.parent / doc['buffers'][0]['uri']).read_bytes()
    nodes = [n for n in doc['nodes'] if 'mesh' in n and part in (None, n['name'])]; assert len(nodes) == 1 and not {'matrix', 'rotation'} & set(nodes[0]), f'{folder}: {part}'
    points = []
    for piece in doc['meshes'][nodes[0]['mesh']]['primitives']:
        a = doc['accessors'][piece['attributes']['POSITION']]; v = doc['bufferViews'][a['bufferView']]; assert a['componentType'] == 5126 and v.get('byteStride', 12) == 12
        points.append(np.frombuffer(raw, '<f4', a['count'] * 3, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3))
    p = np.concatenate(points)[:, [0, 2, 1]] * np.array(nodes[0].get('scale', [1, 1, 1]))[[0, 2, 1]] * 100.
    low, high = p.min(0), p.max(0); p = p - [*(low + high)[:2] / 2, low[2]]
    return p.min(0), p.max(0), under(p, 24)


def under(p, ways, rim=.8):   # the underside of an outline: of its lower half, where that is asked for right at the rim
    p = p[p[:, 2] < p[:, 2].min() + .6 * np.ptp(p[:, 2])] if rim > .8 else p
    at = p[:, :2] - (p.min(0) + p.max(0))[:2] / 2; far = np.hypot(at[:, 0], at[:, 1]); way = np.floor(np.arctan2(at[:, 1], at[:, 0]) / (2 * np.pi) * ways).astype(int) % ways; out = []
    for k in range(ways):
        own = np.flatnonzero(way == k); own = own[far[own] >= rim * far[own].max()]; out.append(p[own[p[own, 2].argmin()]])
    return np.array(out)


def feet(name):
    p, c = model(name); low, high = p.min(0), p.max(0); out = []
    if name in WHOLE: out = under(p, 32, .95)
    elif name in CLIFFS:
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
    for name in [f'GX_{n}' for n in CLIFFS + HEAPS + WHOLE] + list(BOULDERS):
        low, high, out = belly(*BOULDERS[name]) if name in BOULDERS else feet(name[3:]); v = lambda q: '{ ' + ', '.join(f'{x:.0f}' for x in q) + ' }'
        text.append(f'{{ TEXT("{name}"), {v(low)}, {v(high)}, {{ ' + ', '.join(v(q) for q in out) + ' } },'); print(f'{name}: {len(out)} points, {out[:, 2].min() - low[2]:.0f} to {out[:, 2].max() - low[2]:.0f} cm over its lowest')
    (ROOT / 'Source/Wildworks/RockFeet.inl').write_text('\n'.join(text) + '\n', encoding='utf-8')
