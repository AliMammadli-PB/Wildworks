"""Where a body gets to in a house: it walks from a place on the floor through the models as they are packed, and says how high it came. No game is needed for it.
  python Art/blender/walk.py X,Y,Z Model[,Model ...] [heights that must be reached]
  python Art/blender/walk.py 200,0,0 BigHouse,BigHouseThings,BigHouseCellar,BigHouseCellarThings 290 -450      from the hall up to the second floor and down to the cellar
  python Art/blender/walk.py 170,250,-450 BigHouse,BigHouseThings,BigHouseCellar,BigHouseCellarThings 0 290    and up again
Coordinates as in the game (Y turned round against Blender), centimetres. The body is that of the player: 34 wide to each side, 176 high, it steps up 43. It tries every way from every
place on a net of 5 cm; doors are not there, and what is steep is not asked. The real .glb have to be there, not their Git LFS pointers. Some seven minutes for the big house."""
import collections, sys
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
FOUND = Path(__file__).resolve().parents[2] / 'Art/genesis/found'
R, H, STEP, NET = 34., 88., 43., 5.
start, names, wanted = tuple(map(float, sys.argv[1].split(','))), sys.argv[2].split(','), [float(v) for v in sys.argv[3:]]
bpy.ops.wm.read_factory_settings(use_empty=True); V, F = [], []
for n in names:
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(FOUND / f'GX_{n}.glb'))
    for o in set(bpy.data.objects) - before:
        if o.type != 'MESH': continue
        k = len(V); V += [Vector((p.x, -p.y, p.z)) for p in (o.matrix_world @ v.co * 100 for v in o.data.vertices)]; F += [[k + i for i in f.vertices] for f in o.data.polygons]
tree = BVHTree.FromPolygons(V, F); balls = [R + (2 * H - 2 * R) * i / 12 for i in range(13)]
def hit(x, y, z): return any(tree.find_nearest(Vector((x, y, z + h)), R - .4)[0] is not None for h in balls)      # his feet at z
def drop(x, y, z, most): # down until something holds him
    d = 0
    while d < most and not hit(x, y, z - d - 2): d += 2
    if d >= most: return None
    while not hit(x, y, z - d - .5): d += .5
    return z - d
z = drop(start[0], start[1], start[2] + 20, 90); assert z is not None and not hit(start[0], start[1], z + .5), 'he does not stand there'
first = round(start[0] / NET), round(start[1] / NET); seen = {(*first, round(z / 12)): z}; todo = collections.deque([(*first, z)])
while todo:
    i, j, z = todo.popleft(); up = 0
    while up < STEP and not hit(i * NET, j * NET, z + up + 3): up += 3
    for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        x, y = (i + a) * NET, (j + b) * NET
        if x > 420 or x < -560 or abs(y) > 600: continue      # the house and no more
        if not hit(x, y, z + up): t = z + up
        elif not hit(x, y, z + 1): t = z + 1
        else: continue
        n = drop(x, y, t, 140)
        if n is not None and (k := (i + a, j + b, round(n / 12))) not in seen: seen[k] = n; todo.append((i + a, j + b, n))
heights = collections.Counter(round(v / 10) * 10 for v in seen.values()); print('WW walk: heights and places', sorted(heights.items()))
missed = [w for w in wanted if not any(abs(v - w) < 8 for v in seen.values())]
for w in wanted: print(f'WW walk: {w:.0f} is', 'NOT reached' if w in missed else 'reached')
sys.exit(1 if missed else 0)
