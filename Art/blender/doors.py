"""Can every door be opened? Swings each door of the large machines by a quarter turn and names what stands in its way.
  blender -b -P Art/blender/doors.py [-- names]       No bake, no file written; ends with an error if a door is blocked."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
names = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
import modern, bigworks, works
from modern import *
from math import radians
from mathutils.bvhtree import BVHTree
todo = dict(modern.pieces); import bigpower; todo.update(bigpower.pieces); bad = 0
for name, (make, _) in todo.items():
    if names and name not in names: continue
    parts.clear(); modern.DOORS.clear(); bigworks.GROUPS.clear(); works.random.seed(sum(map(ord, name))); make(); bpy.context.view_layer.update(); V, F, who = [], [], []
    for o in parts:
        n = len(V); V += [o.matrix_world @ v.co * 100 for v in o.data.vertices]
        for p in o.data.polygons: F.append([n + i for i in p.vertices]); who.append(o.data.materials[0].name)
    tree = BVHTree.FromPolygons(V, F); count = len(modern.DOORS)
    for at, yaw, w, h in modern.DOORS:
        out, along = Vector((cos(yaw), sin(yaw), 0)), Vector((-sin(yaw), cos(yaw), 0)); hinge = at + along * (w / 2 - 2) + out * 3; hit = {}
        for a in range(20, 91, 5): # the leaf at this angle: rays from the hinge to its edge
            d = -along * cos(radians(a)) + out * sin(radians(a))
            for k in (-.42, -.2, 0, .2, .42):
                p, _, i, r = tree.ray_cast(hinge + d * 20 + Vector((0, 0, h * k)), d, w - 24)
                if p: hit.setdefault(who[i], (a, [round(c) for c in p]))
        if hit: bad += 1; print('DOOR', name, 'at', [round(c) for c in at], 'yaw', round(math.degrees(yaw)), 'blocked:', hit)
    print('DOORS', name, count, flush=True)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
if bad: sys.exit(f'{bad} doors blocked')
