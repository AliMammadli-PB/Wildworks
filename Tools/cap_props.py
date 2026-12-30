"""The cap on the table is the cap on his head: gives the props of the stages (s2, s4: GX_Rauf_Papaq) the pictures of Art/genesis/room/RaufCap.glb. After every new cap.
  python3 Tools/cap_props.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from drape import Glb
ART = Path(__file__).resolve().parents[1] / 'Art/genesis'; SLOT = 'GX_Rauf_Papaq'; cap = Glb(ART / 'room/RaufCap.glb')
def pictures(g): m = next(m for m in g.j['materials'] if m['name'] == SLOT); p = m['pbrMetallicRoughness']; return {k: g.j['textures'][t['index']]['source'] for k, t in (('C', p['baseColorTexture']), ('N', m['normalTexture']), ('O', p['metallicRoughnessTexture']))}
new = pictures(cap)
for f in sorted(ART.glob('stages/*/Props.glb')):
    g = Glb(f)
    if not any(m['name'] == SLOT for m in g.j['materials']): continue
    for k, i in pictures(g).items():
        x = cap.j['images'][new[k]]; b = cap.raw(x['bufferView']); g.b = g.b + b'\0' * (-len(g.b) % 4); g.j['bufferViews'].append(dict(buffer=0, byteOffset=len(g.b), byteLength=len(b))); g.b += b; g.j['images'][i] = dict(name=x['name'], mimeType=x['mimeType'], bufferView=len(g.j['bufferViews']) - 1)
    for m in g.j['materials']:
        if m['name'] == SLOT: m.pop('extensions', None)   # no sheen the one on his head has not
    print(f.parent.name, g.save(f), 'bytes')
