"""Scene 4: she lifts her glass, not the glass with its saucer and the spoon. The saucer and the spoon that went with the glass stay on the table where it is put down, and the second saucer there goes (stage.json: GX_s4). After every new export of s4.
  python3 Tools/cup_props.py   then room_set.py"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); import reel; from drape import Glb, stands
ROOT = Path(__file__).resolve().parents[1]; HOME = ROOT / 'Art/genesis/stages/s4'; CUP, STAY = 'stekan_nigar', ('Saucer', 'Steel')
f = HOME / 'Props.glb'; g = Glb(f); names, up, _ = reel.bones(f); k = names.index(CUP); _, _, acts = reel.read(ROOT / 'Content/Genesis/Stages/s4.reel')['Things']; T, Q, S = (np.asarray(x, float)[-1:] for x in acts['Table'][:3])
at = stands(up, T, Q, S)[0, k]; bind = g[g.j['skins'][0]['inverseBindMatrices']].reshape(-1, 4, 4).transpose(0, 2, 1); go = at @ bind[k]; n = 0
def put(i, new):   # new numbers in the place of the old ones
    a = g.j['accessors'][i]; new = np.ascontiguousarray(new); g.b = bytes(g.b) + b'\0' * (-len(g.b) % 4); g.j['bufferViews'].append(dict(buffer=0, byteOffset=len(g.b), byteLength=new.nbytes)); g.b += new.tobytes(); a.update(bufferView=len(g.j['bufferViews']) - 1, byteOffset=0)
    if 'min' in a: a.update(min=new.min(0).tolist(), max=new.max(0).tolist())
for m in g.j['meshes']:
    for p in m['primitives']:
        if g.j['materials'][p['material']]['name'].split('.')[0] not in STAY: continue
        at_ = p['attributes']; J, W = g[at_['JOINTS_0']], g[at_['WEIGHTS_0']]; mine = J[np.arange(len(J)), W.argmax(1)] == k
        if not mine.any(): continue
        P, N = g[at_['POSITION']], g[at_['NORMAL']]; P[mine] = P[mine] @ go[:3, :3].T + go[:3, 3]; N[mine] = N[mine] @ go[:3, :3].T; J[mine] = 0; W[mine] = 0; W[mine, 0] = 1 if W.dtype.kind == 'f' else np.iinfo(W.dtype).max; put(at_['POSITION'], P); put(at_['NORMAL'], N); put(at_['JOINTS_0'], J); put(at_['WEIGHTS_0'], W); n += int(mine.sum()); print(g.j['materials'][p['material']]['name'], P[mine].min(0).round(3), P[mine].max(0).round(3))
if n: print('s4', n, 'corners stay,', g.save(f), 'bytes')
J = json.loads((HOME / 'stage.json').read_text(encoding='utf-8')); less = [x for x in J['puts'] if x[0] != 'GX_s4']
if len(less) < len(J['puts']): raw = (HOME / 'stage.json').read_text(encoding='utf-8'); J['puts'] = less; (HOME / 'stage.json').write_text(json.dumps(J, ensure_ascii=False, **({'indent': 1} if '\n ' in raw else {})) + ('\n' if raw.endswith('\n') else ''), encoding='utf-8'); print('the second saucer goes')
