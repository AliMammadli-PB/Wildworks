"""Folds the feet of Poly Haven's firs into the ground. fir_tree_01 was scanned with a disc of forest floor round each trunk, up to
70 cm out; on a slope that disc hung in the air like a plate. Here everything further from the axis than the trunk itself is bent
down, the more the further out, so that only the swell of the trunk is left to see and the roots of Art/blender/roots.py go on from it.
  python3 Tools/fir_foot.py [folder]     changes the points of <folder>/*.gltf's own .bin (default Art/polyhaven/fir_tree_01), once;
Tools/fetch_polyhaven.py brings the original back. Plain Python with numpy. Then import the three trees again, and Tools/fir_bark.py."""
import json, sys
from pathlib import Path
import numpy as np

HIGH = .5            # metres over the ground where the trunk is only a trunk: its axis and radius are taken here
here = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'Art/polyhaven/fir_tree_01'
book = next(here.glob('*.gltf')); g = json.loads(book.read_text())
if g['asset'].get('extras', {}).get('foot') == 'folded': sys.exit('The feet are folded already')
assert len(g['buffers']) == 1; store = here / g['buffers'][0]['uri']; data = np.memmap(store, np.uint8, 'r+')


def points(i):
    a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]
    assert a['componentType'] == 5126 and a['type'] == 'VEC3' and v.get('byteStride', 12) == 12, a
    at = v.get('byteOffset', 0) + a.get('byteOffset', 0); return a, data[at:at + 12 * a['count']].view(np.float32).reshape(-1, 3)


done = set()
for m in g['meshes']:
    for p in m['primitives']:
        if 'trunk' not in g['materials'][p['material']]['name'] or p['attributes']['POSITION'] in done: continue
        done.add(p['attributes']['POSITION']); a, at = points(p['attributes']['POSITION']); _, normal = points(p['attributes']['NORMAL'])   # x, up, z
        ring = at[np.abs(at[:, 1] - HIGH) < .08][:, ::2]; axis = (ring.min(0) + ring.max(0)) / 2; r0 = np.median(np.hypot(*(ring - axis).T)) * 1.12
        low = np.flatnonzero(at[:, 1] < HIGH + .1); q = at[low].astype(np.float64); n = normal[low].astype(np.float64)
        away = q[:, ::2] - axis; r = np.maximum(np.hypot(*away.T), 1e-6); d = np.maximum(r - r0, 0)
        k = np.clip((HIGH + .1 - q[:, 1]) / .25, 0, 1); k = k * k * (3 - 2 * k)
        q[:, 1] -= k * (1.3 * d + 2.2 * d * d); fall = k * (1.3 + 4.4 * d) * (d > 0); n[:, ::2] += (away / r[:, None]) * (fall * n[:, 1])[:, None]
        at[low] = q; normal[low] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        a['min'], a['max'] = [float(x) for x in at.min(0)], [float(x) for x in at.max(0)]
        print(f"{m['name']}: trunk {r0 * 200 / 1.12:.0f} cm thick, {(d > 0).sum()} points bent, lowest {at[:, 1].min() * 100:.0f} cm")
data.flush(); g['asset'].setdefault('extras', {})['foot'] = 'folded'; book.write_text(json.dumps(g))
