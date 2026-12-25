"""Where can the player's cable leave a machine? Looks for places on its outside where a conduit runs free up a wall, and counts how many ways a straight cable clears the machine from a head over them.
  blender -b -P Art/blender/risers.py -- Name [head height over the roof there] [x y of its socket: the nearest good places first]      nothing is written"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import steel, works, bigdrill; todo = dict(bigdrill.pieces); import bigworks; todo.update(bigworks.pieces)
import modern
from modern import *
from mathutils.bvhtree import BVHTree
todo.update(modern.pieces); import bigpower; todo.update(bigpower.pieces)
def scene(name):
    parts.clear(); bigworks.GROUPS.clear(); works.random.seed(sum(map(ord, name))); todo[name][0](); bpy.context.view_layer.update(); V, F = [], []
    for o in parts:
        n = len(V); V += [o.matrix_world @ v.co * 100 for v in o.data.vertices]; F += [[n + i for i in p.vertices] for p in o.data.polygons]
    return V, BVHTree.FromPolygons(V, F)
def ways(tree, head, far=1800, tall=740, n=36): # directions in which a cable to a pole that far away, that tall, touches nothing
    ok = []
    for k in range(n):
        a = 2 * pi * k / n; end = Vector((head.x + far * cos(a), head.y + far * sin(a), tall)); d = end - head; s = d.normalized()
        ok.append(tree.ray_cast(head + s * 8, s, d.length)[0] is None)
    return ok
if __name__ == '__main__':
    name, over = sys.argv[sys.argv.index('--') + 1], float((sys.argv[sys.argv.index('--') + 2:] or [30])[0])
    V, tree = scene(name); lo = [min(v[i] for v in V) for i in range(3)]; hi = [max(v[i] for v in V) for i in range(3)]; got = []; print('SIZE', name, [round(v) for v in lo], [round(v) for v in hi])
    for x in range(int(lo[0]) - 8, int(hi[0]) + 12, 6):
        for y in range(int(lo[1]) - 8, int(hi[1]) + 12, 6):
            z, near, free = 40, 0, True; top = 0
            while z < hi[2] + 40:
                p, _, _, d = tree.find_nearest(Vector((x, y, z)))
                if d < 4.6: free = False; break
                if d < 14: near += 1; top = z
                z += 12
            if not free or near < 18: continue
            head = Vector((x, y, top + over)); got.append((sum(ways(tree, head)), near * 12, x, y, round(head.z)))
    best = max(g[0] for g in got); where = [float(v) for v in sys.argv[sys.argv.index('--') + 3:]]
    got.sort(reverse=True) if not where else got.sort(key=lambda g: (g[0] < best - 1, math.hypot(g[2] - where[0], g[3] - where[1]))); print('BEST', name, got[:14])
