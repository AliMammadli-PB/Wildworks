"""The things of the story of 23:16 as the game asks for them, from the designer's files: Art/genesis/found/GX_<Name>.glb.
Each is one mesh with its own name; what stands in several pieces in the source is put together, what turns by itself in the game
(the crank) goes into a file of its own with its axis at zero. The front looks to +X in the game, the foot is at zero.
  python3 Tools/story_models.py <the designer's folder> [name ...]        needs numpy only"""
import json, struct, sys
import numpy as np
from pathlib import Path
OUT = Path(__file__).resolve().parents[1] / 'Art/genesis/found'
# name in the game: (file, the pieces that belong to it or None for all, those that do not, turned about the upright in degrees, zero at the pivot of this piece)
MODELS = {
    'Radio': ('GX_FieldRadio.glb', None, ('GX_FieldRadio_Crank',), 90, None),
    'RadioCrank': ('GX_FieldRadio.glb', ('GX_FieldRadio_Crank',), (), 90, 'GX_FieldRadio_Crank'),
    'HandRadio': ('GX_HandRadio.glb', None, ('GX_FieldRadio_Crank', 'GX_FieldRadio_Clock'), 90, None),   # the one he holds: a grip on its left, a clock on it; the crank is the same
    **{f'RadioDigit{n}': ('GX_HandRadio.glb', ('GX_FieldRadio_Clock',), (), 90, None) for n in range(10)},   # one digit of that clock, its middle at zero
    'OldBox': ('GX_ShoreJunction.glb', None, (), 90, None),
    'OldBedA': ('GX_OldBedA.glb', None, (), 90, None), 'OldBedB': ('GX_OldBedB.glb', None, (), 90, None), 'OldBedC': ('GX_OldBedC.glb', None, (), 90, None),   # the foot, with its plate, to +X
    'ScratchWall': ('GX_ScratchWall.glb', None, (), 90, None),
    'WallRubble': ('GX_WallRubble.glb', None, (), 90, None), 'OldCup': ('GX_EnamelCup.glb', None, (), 90, None),
    'Reader': ('GX_Reader.glb', None, ('GX_Reader_ReelL', 'GX_Reader_ReelR', 'GX_Reader_Tape'), 90, None),   # its reels turn; the left one and the tape are not there before he has put them on
    'ReaderReelL': ('GX_Reader.glb', ('GX_Reader_ReelL',), (), 90, 'GX_Reader_ReelL'), 'ReaderReelR': ('GX_Reader.glb', ('GX_Reader_ReelR',), (), 90, 'GX_Reader_ReelR'), 'ReaderTape': ('GX_Reader.glb', ('GX_Reader_Tape',), (), 90, None),
    **{n: (f'GX_{n}.glb', None, (), 90, None) for n in ('Antenna', 'Vest', 'ShipTable', 'Canopy', 'Diagram', 'Plate4')},   # the vest hangs from zero; the drawing and the plate have their backs at zero
}

def read(f):
    b = f.read_bytes(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); return j, b[20 + n + 8:]

def points(j, blob, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
    kind = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a['componentType']]
    wide = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; at = v.get('byteOffset', 0) + a.get('byteOffset', 0); one = np.dtype(kind).itemsize * wide
    step = v.get('byteStride', one)
    if step == one: return np.frombuffer(blob, kind, a['count'] * wide, at).reshape(-1, wide)
    return np.stack([np.frombuffer(blob, kind, wide, at + k * step) for k in range(a['count'])])

def placed(node):
    if 'matrix' in node: return np.array(node['matrix'], float).reshape(4, 4).T
    x, y, z, w = node.get('rotation', (0, 0, 0, 1)); m = np.eye(4)
    m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(node.get('scale', (1, 1, 1)))
    m[:3, 3] = node.get('translation', (0, 0, 0)); return m

def make(name, folder):
    file, only, but, turn, pivot = MODELS[name]
    src = next(iter(sorted((p for p in folder.rglob(file) if 'ilkin' not in str(p.parent)), key=lambda p: p.stat().st_mtime, reverse=True)), None)   # files_ilkin: his first tries
    if not src: print(f'{name}: no {file} yet'); return
    j, blob = read(src); out, views, accs, prims, where = bytearray(), [], [], [], {}
    def walk(i, m):
        m = m @ placed(j['nodes'][i]); where[i] = m
        for c in j['nodes'][i].get('children', ()): walk(c, m)
    for r in j['scenes'][j.get('scene', 0)]['nodes']: walk(r, np.eye(4))
    for i in where:   # the radio's needle points at 2.316 MHz, as in every picture of the story
        if j['nodes'][i].get('name') == 'GX_FieldRadio_Needle':
            n = np.radians(18.7); where[i] = where[i] @ np.array([[np.cos(n), -np.sin(n), 0, 0], [np.sin(n), np.cos(n), 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])
    a = np.radians(turn); round1 = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])   # +Z of the file, its front, becomes +X
    zero = next((m[:3, 3] for i, m in where.items() if j['nodes'][i].get('name') == pivot), np.zeros(3))
    def keep(data, target=None):
        while len(out) % 4: out.append(0)
        views.append({'buffer': 0, 'byteOffset': len(out), 'byteLength': len(data)} | ({'target': target} if target else {})); out.extend(data); return len(views) - 1
    def add(x, kind, target):
        x = np.ascontiguousarray(x); word = {np.dtype('f4'): 5126, np.dtype('u4'): 5125, np.dtype('u2'): 5123, np.dtype('u1'): 5121}[x.dtype]
        accs.append({'bufferView': keep(x.tobytes(), target), 'componentType': word, 'count': len(x), 'type': kind} | ({'min': x.min(0).tolist(), 'max': x.max(0).tolist()} if kind == 'VEC3' and target == 34962 else {})); return len(accs) - 1
    digit = int(name[-1]) if name.startswith('RadioDigit') else None
    lo, hi, tris, used = np.full(3, 9e9), np.full(3, -9e9), 0, []
    for i, m in where.items():
        n = j['nodes'][i]
        if 'mesh' not in n or n.get('name') in but or (only and n.get('name') not in only): continue
        turn1 = round1 @ m[:3, :3]
        for p in j['meshes'][n['mesh']]['primitives'][:None if digit is None else 1]:
            at = p['attributes']; new = {}
            if digit is not None: q = points(j, blob, at['POSITION']); m = m.copy(); m[:3, 3] = -m[:3, :3] @ ((q.min(0) + q.max(0)) / 2)
            v = ((points(j, blob, at['POSITION']) @ m[:3, :3].T + m[:3, 3] - zero) @ round1.T).astype('f4'); lo, hi = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0)); new['POSITION'] = add(v, 'VEC3', 34962)
            stand = np.linalg.inv(turn1).T
            for k in at:
                if k == 'NORMAL': q = points(j, blob, at[k]) @ stand.T; new[k] = add((q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)).astype('f4'), 'VEC3', 34962)
                elif k == 'TANGENT': q = points(j, blob, at[k]); t = q[:, :3] @ turn1.T; new[k] = add(np.hstack([t / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9), q[:, 3:]]).astype('f4'), 'VEC4', 34962)
                elif k.startswith('TEXCOORD'): q = points(j, blob, at[k]).astype('f4'); new[k] = add(q if digit is None else (q + [digit / 10 - q[:, 0].min(), 0]).astype('f4'), 'VEC2', 34962)   # ten digits side by side in one picture
            ix = points(j, blob, p['indices']); tris += len(ix) // 3
            if p['material'] not in used: used.append(p['material'])
            prims.append({'attributes': new, 'indices': add(ix.reshape(-1, 1).astype('u4'), 'SCALAR', 34963), 'material': used.index(p['material'])})
    assert prims, f'{name}: nothing of {file} is left'
    g = {'asset': {'version': '2.0', 'generator': 'story_models.py'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'name': f'GX_{name}', 'mesh': 0}], 'meshes': [{'name': f'GX_{name}', 'primitives': prims}]}
    text = json.dumps([j['materials'][m] for m in used]); mats = json.loads(text); tex, img, pics = [], [], {}
    def again(o):   # the pictures that are still used, once each
        if isinstance(o, dict):
            for k, x in o.items():
                if k.endswith('Texture') and isinstance(x, dict) and 'index' in x:
                    if x['index'] not in pics:
                        t = j['textures'][x['index']]; s = j['images'][t['source']]; v = j['bufferViews'][s['bufferView']]
                        img.append({'mimeType': s['mimeType'], 'name': s.get('name', f'{name}_{len(img)}'), 'bufferView': keep(blob[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])}); tex.append({'source': len(img) - 1, 'sampler': 0}); pics[x['index']] = len(tex) - 1
                    x['index'] = pics[x['index']]
                again(x)
        elif isinstance(o, list): [again(x) for x in o]
    again(mats); g['materials'] = mats
    for m in mats:   # the lamp of the radio is green in the story; the game makes it beat (GenesisSignal.cpp)
        if m.get('name') == 'GX_FieldRadio_Lamp': m['pbrMetallicRoughness']['baseColorFactor'], m['emissiveFactor'] = [.05, .3, .1, 1], [.04, 1., .24]
    if tex: g |= {'textures': tex, 'images': img, 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}]}
    if j.get('extensionsUsed'): g['extensionsUsed'] = j['extensionsUsed']
    while len(out) % 4: out.append(0)
    g |= {'accessors': accs, 'bufferViews': views, 'buffers': [{'byteLength': len(out)}]}
    head = json.dumps(g, separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4)
    (OUT / f'GX_{name}.glb').write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(head) + len(out)) + struct.pack('<II', len(head), 0x4E4F534A) + head + struct.pack('<II', len(out), 0x004E4942) + bytes(out))
    cm = lambda v: [round(float(100 * x), 1) for x in (v[0], v[2], v[1])]
    print(f'{name}: from {src.name}, {tris} triangles, {len(mats)} materials, {len(img)} pictures, {len(out) / 1e6:.1f} MB; in the game from {cm(lo)} to {cm(hi)} cm' + (f'; its axis stands at {cm(round1 @ zero)}' if pivot else ''))

if __name__ == '__main__':
    for name in sys.argv[2:] or MODELS: make(name, Path(sys.argv[1]))
