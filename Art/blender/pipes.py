"""Does every pipe and cable lead somewhere? Each end must sit in or on another part: a housing, a flange, a cap, a gland.
  blender -b -P Art/blender/pipes.py [-- names]       the large machines; `-- yard` (works, plant, yard, bigworks, power): that file's pieces. No bake, no file written; ends with an error if an end hangs in the air."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
names = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
import importlib, steel, works
of = importlib.import_module(names.pop(0)) if names and names[0] in ("works", "plant", "yard", "bigworks", "power", "bigmake", "bigdrill") else None; todo = dict(of.pieces) if of else {}
import modern, bigworks
from modern import *
from mathutils.bvhtree import BVHTree
if not of: todo = dict(modern.pieces); import bigpower; todo.update(bigpower.pieces)
bad = 0; GAP = 1. # cm
for name, (make, _) in todo.items():
    if names and name not in names: continue
    parts.clear(); steel.ENDS.clear(); modern.DOORS.clear(); bigworks.GROUPS.clear(); works.random.seed(sum(map(ord, name))); make(); bpy.context.view_layer.update(); V, F, who = [], [], []
    for o in parts:
        n = len(V); V += [o.matrix_world @ v.co * 100 for v in o.data.vertices]
        for p in o.data.polygons: F.append([n + i for i in p.vertices]); who.append(o)
    tree = BVHTree.FromPolygons(V, F); loose = {}
    for o, n, r in list(steel.ENDS):
        try: P = [o.matrix_world @ v.co * 100 for v in o.data.vertices]
        except ReferenceError: continue # made and thrown away again
        if (sum(P[:n], Vector()) / n - sum(P[-n:], Vector()) / n).length < 1: continue # a hoop
        open_, stud = [], len(P) == 2 * n and (P[0] - P[n]).length < 20 * r   # a stud: one free end is how it is
        for ring, next_ in ((P[:n], P[n:2 * n]), (P[-n:], P[-2 * n:-n])):
            c, b = sum(ring, Vector()) / n, sum(next_, Vector()) / n; w = (c - b).normalized()
            if c.z < 1.5: continue # stands on the ground
            if any(who[i] is not o for q in [c] + ring[::max(1, n // 8)] for _, _, i, _ in tree.find_nearest_range(q, GAP)): continue
            inside = False
            for d in (w, -w, w.orthogonal()): # inside another part: more ways out than in, counted along the whole ray
                at, more = c + d * .01, 0
                for _ in range(200):
                    p, no, i, _ = tree.ray_cast(at, d)
                    if p is None: break
                    if who[i] is not o: more += 1 if no.dot(d) > 0 else -1
                    at = p + d * .01
                inside = inside or more > 0
            if not inside: open_.append([round(q) for q in c])
        if stud and any(who[i] is not o for k in range(1, 10) for _, _, i, _ in tree.find_nearest_range(P[0].lerp(P[n], k / 10), GAP)): continue   # a bolt through a flange, a nut before each end
        if len(open_) > stud: loose.setdefault((o.data.materials[0].name, round(r, 1)), []).extend(open_)
    bad += len(loose); print('PIPES', name, len(steel.ENDS), 'loose:', sum(map(len, loose.values())), flush=True)
    for k, v in loose.items(): print('  LOOSE', name, *k, v[:12], flush=True)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
if bad: sys.exit(f'{bad} kinds of pipe end in the air')
