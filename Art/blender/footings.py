"""The deep footing of the long machines as a piece of its own. On a slope it fills what the ground leaves open; on a platform it would hang out below, so the game leaves it away there
(UGenesisSession::DressWorks). No bake: the walls of the machine's own footing are cut off at 26 cm, their pictures with them, and the rest is made new with a small sheet.
  python footings.py cut FOLDER       every Big model in FOLDER whose footing is deeper loses it, in place (a second time changes nothing); prints what the rest must measure
  python footings.py -- [BioGenFoot ...]   writes Art/genesis/works/GX_<Name>.glb"""
import json, struct, sys
from pathlib import Path
KEEP, DEEP = -.26, {'BatteryS': (239, 58), 'BioGen': (393, 60), 'FuelGen': (389, 60), 'CoalGen': (333, 110), 'Fusion': (433, 110)}   # half the length of its two walls, and how deep they go
LINES = dict(BatteryS=(-89, 103), BioGen=(-187, 187), FuelGen=(-187, 187), CoalGen=(-187, 187), Fusion=(-291, 291))   # where they run
def cut(path):
    import numpy as np
    d = bytearray(path.read_bytes()); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); base = 28 + n; done = 0
    for p in (p for m in j['meshes'] for p in m['primitives']):
        def view(i):
            a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; kind = {5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']]; w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; size = np.dtype(kind).itemsize
            return np.ndarray((a['count'], w), kind, d, base + v.get('byteOffset', 0) + a.get('byteOffset', 0), (v.get('byteStride', w * size), size))
        at = view(p['attributes']['POSITION']); uvs = [view(p['attributes'][k]) for k in ('TEXCOORD_0', 'TEXCOORD_1') if k in p['attributes']]; tri = view(p['indices']).reshape(-1, 3); new = {}
        for t in tri[(at[tri][:, :, 1] < KEEP - .005).any(1)]: # a corner slides up its wall, and in the picture by as much
            for i in t:
                if at[i, 1] > KEEP - .005 or i in new: continue
                m = np.vstack([at[t[1]] - at[t[0]], at[t[2]] - at[t[0]]]); up = np.array([0, KEEP - at[i, 1], 0]); k, off, *_ = np.linalg.lstsq(m.T, up, rcond=None); k = k if np.abs(m.T @ k - up).max() < 1e-4 else np.zeros(2)
                new[i] = [u[i] + k[0] * (u[t[1]] - u[t[0]]) + k[1] * (u[t[2]] - u[t[0]]) for u in uvs]
        low = at[list(new)] if new else None
        for i, q in new.items():
            for u, x in zip(uvs, q): u[i] = x
            at[i, 1] = KEEP
        if new:
            done += len(new); j['accessors'][p['attributes']['POSITION']]['min'][1] = float(at[:, 1].min()); print(f'{path.name}: {len(new)} corners from {low[:, 1].min() * 100:.0f}; X {np.unique(np.abs(low[:, 0]).round(2)) * 100}, Y {np.unique(-low[:, 2].round(2)) * 100}')
    if not done: return
    text = json.dumps(j, separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4); path.write_bytes(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(text) + len(d) - 20 - n) + struct.pack('<I4s', len(text), b'JSON') + text + d[20 + n:])
if sys.argv[1:2] == ['cut']: [cut(f) for f in sorted(Path(sys.argv[2]).glob('GX_*Big.glb')) if 'Pump' not in f.name and 'Miner' not in f.name]; sys.exit()
sys.path.insert(0, str(Path(__file__).parent))
from modern import *
import steel, works
pieces.clear(); steel.SPARE = {}
def rest(name): # two walls, from just inside the cut down to the bottom
    X, deep = DEEP[name]; return lambda: [soft(box((0, y, -(deep + 25) / 2), (2 * X - .6, 13.4, deep - 25), S('concrete')), .6, 2) for y in LINES[name]]
for name in DEEP: piece(name + 'Foot', 512)(rest(name))
if __name__ == '__main__':
    for name, (make, size) in pieces.items():
        if works.only and name not in works.only: continue
        works.random.seed(sum(map(ord, name))); make(); o = one(name, works.OUT / 'sheets', size); o.hide_set(False); steel.tell(o); send([o], works.OUT / f'GX_{name}.glb'); bpy.data.objects.remove(o)
