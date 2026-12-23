"""The bank of bare roots (Poly Haven root_cluster_01, CC0) as a thing that can lie in the wood. The scan is a thin sheet off a steep slope: as it comes it stands
in the air, 35 degrees up, open below. Here it is laid level, its rim is bent into the ground, and it is closed underneath by a skirt of the same earth.
  blender -b -P Art/blender/bank.py      writes Art/genesis/found/GX_RootBank.glb. Tools/root_bank.py puts it in the place of the scan, wherever that lies."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from found import *
from scipy.spatial import cKDTree
pieces.clear()

@piece('RootBank')
def f():
    o = one('root_cluster_01', 26000); me = o.data; n = len(me.vertices); V = np.empty(n * 3, 'f'); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) * 100
    c = V.mean(0); normal = np.linalg.svd(V - c, full_matrices=False)[2][2]; normal *= np.sign(normal[2])                      # the plane it lies in, made level
    turn = np.array(Vector(normal.tolist()).rotation_difference(Vector((0, 0, 1))).to_matrix()); V = (V - c) @ turn.T
    count = {}
    for p in me.polygons:
        for k in p.edge_keys: count[k] = count.get(k, 0) + 1
    rim = np.array(sorted({v for k, m in count.items() if m == 1 for v in k})); flat = V[:, :2]
    outer = np.array([v for v in rim if np.hypot(*flat[v]) > 40]); d = cKDTree(flat[outer]).query(flat)[0]                      # how far each point is from the edge
    t = np.clip(d / 62, 0, 1); t = t * t * (3 - 2 * t); base = np.percentile(V[d > 40, 2], 12)
    z = V[:, 2] - base; V[:, 2] = np.where(z > 0, z * .8, z * .3) * t + 7 * t - 17 * (1 - t)                                    # inside a low swelling with its roots on it, at the edge a hand deep in the ground
    V[:, :2] *= (1 + .05 * (1 - t))[:, None]; me.vertices.foreach_set('co', (V / 100).astype('f').ravel()); me.update(); parts.append(o)
    paint(parts[:], lambda old, fog, mix: (mix(.86, old, mix(fog(8, 7), (.024, .018, .011), (.066, .050, .033))), .93), 'RootBank', 2048, big=3.)   # the scan is of red earth, ours is the soil of the wood

if __name__ == '__main__': run(('RootBank',))
