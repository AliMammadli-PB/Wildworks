"""What the truck carries, and the pictures of the road's things for the interface.
  blender -b -P Art/blender/cargo.py [-- names]      after Tools/fetch_polyhaven.py and road.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does; `-- icons` writes the pictures.
The origin of every load is the middle of the bed's floor: on the truck that is x -144.5, y 0, z 75.5. Front (the cab) to +X. Centimetres.
Crates stand in the front half and TruckOre lies in the back half, so that both fit; TruckOreFull fills the whole bed and goes alone."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from places import *
from found import iron, thin, middle, paint, scan, twin, put
import found
import cv2, math
import numpy as N
pieces.clear()
BED = (-76.2, 76.7, -91.9, 91.9)   # the boards' inner faces

def boxed(name, tag, at, turn, tilt=0.): # one of the scanned crates, shut
    got = [o for o in scan(name) if not tag or (o.name.endswith(tag) or f'{tag}.' in o.name)]; got = [o for o in got if not any(k in o.name for k in ('cloth', 'latch', 'loop')) or bpy.data.objects.remove(o)]; keep = {o for o in got}
    for o in [o for o in bpy.data.objects if o.name.startswith(name) and o not in keep and o not in parts]: bpy.data.objects.remove(o)
    lid = next(o for o in got if '_lid' in o.name); rest = [o for o in got if o != lid]; pts = [Vector(c) for o in rest for c in o.bound_box]; lo, hi = (Vector([f(p[i] for p in pts) for i in range(3)]) for f in (min, max)); mid = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    f = [(q.area, q.normal.copy(), q.center.copy()) for q in lid.data.polygons]; big = max(f, key=lambda a: sum(b[0] for b in f if b[1].dot(a[1]) > .99))[1]; up = sum((b[1] * b[0] for b in f if b[1].dot(big) > .98), Vector()).normalized(); up = up if up.z > 0 else -up   # the scan's lid leans: its boards are laid flat, its length along the crate's
    lid.data.transform(up.rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4()); (_, (a, b), t) = cv2.minAreaRect(N.array([q.co[:2] for q in lid.data.vertices], 'f4') * 100); t = math.radians(t if (a > b) == (hi.x - lo.x > hi.y - lo.y) else t + 90); t = (t + pi / 2) % pi - pi / 2; lid.data.transform(Matrix.Rotation(-t, 4, 'Z')); middle(lid)
    under = [(q.area, q.center.z) for q in lid.data.polygons if q.normal.z < -.95]; z = sum(a * b for a, b in under) / sum(a for a, _ in under); lid.data.transform(Matrix.Translation(Vector((0, 0, hi.z - lo.z - z - .002)))); [o.data.transform(Matrix.Translation(-mid)) for o in rest]
    for o in got: put(o, at, (0, tilt, turn))
@piece('TruckCrate1')
def f(): boxed('wooden_crate_02', '', (47, -30, 0), .03)
@piece('TruckCrate2')
def f(): boxed('old_military_crate', '_a', (35, 62, 0), -.05)
@piece('TruckCrate3')
def f(): boxed('old_military_crate', '_b', (46, -34, 46.5), pi / 2 + .16)

def ore(x0, x1, top, count): # a load of broken ironstone: small stuff below, lumps over it; it leans on the boards
    y0, y1 = BED[2:]; r = random.Random(7); seed = Vector((r.uniform(0, 50), 3, 8)); X, Y = (x0 + x1) / 2, 0.
    def H(x, y):
        a, b = min(1, abs(x - X) / (x1 - x0) * 2), min(1, abs(y) / y1); back = 1. if x1 > 60 else 1 - max(0, (x - x1 + 26) / 26) ** 1.6   # toward the crates it runs out
        return max(.4, top * (1 - .42 * a ** 2.2) * (1 - .45 * b ** 2.2) * back + 5 * noise.noise(Vector((x, y, 0)) * .035 + seed) + 1.6 * noise.noise(Vector((x, y, 9)) * .13 + seed))
    nx, ny = int((x1 - x0) / 5), 36; V = [(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny) for i in range(nx + 1) for j in range(ny + 1)]; V = [(x, y, H(x, y)) for x, y in V]; F = [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1) for i in range(nx) for j in range(ny)]
    fine = once('orefines', lambda: ph('ganges_river_pebbles', (.42, .22, .15), .25)); o = shape('fines', V, F, fine, [[(V[v][0] / 70, V[v][1] / 70) for v in f] for f in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
    src = paint(found.heap(tris=800), iron, 'TruckOre', 1024); parts.remove(src); bpy.ops.object.select_all(action='DESELECT'); src.select_set(True); bpy.context.view_layer.objects.active = src; bpy.ops.mesh.separate(type='LOOSE'); rocks = sorted(bpy.context.selected_objects, key=lambda q: -len(q.data.polygons))[:4]
    for q in list(bpy.context.selected_objects):
        if q not in rocks: bpy.data.objects.remove(q)
    for q in rocks: middle(q); m = max(q.dimensions); q.data.transform(Matrix.Scale(.01 / m, 4))
    got = []
    for _ in range(count * 40):
        if len(got) == count: break
        s = r.uniform(9, 24) if len(got) < count * .45 else r.uniform(6, 12); x, y = r.uniform(x0 + s * .52, x1 - s * .52), r.uniform(y0 + s * .52, y1 - s * .52)
        if any((x - a) ** 2 + (y - b) ** 2 < (.40 * (s + t)) ** 2 for a, b, t in got): continue
        got.append((x, y, s)); q = twin(r.choice(rocks)); put(q, (x, y, max(H(x, y) + s * .10, s * .36)), (r.uniform(0, 6.3), r.uniform(0, 6.3), r.uniform(0, 6.3)), s)
    for q in rocks: bpy.data.objects.remove(q)
@piece('TruckOre')
def f(): ore(BED[0], -9, 38, 120)
@piece('TruckOreFull')
def f(): ore(BED[0], BED[1], 52, 230)

def icons(): # each on nothing, in the light of found.run
    d = lambda n: str(OUT / f'GX_{n}.glb'); W = [(x, y, 37, 0 if y > 0 else pi) for x in (135, -135) for y in (74, -74)]
    sets = {'Truck': [('Truck', 0, 0, 0, 0)] + [('TruckWheel', *w) for w in W], 'TruckStop': [('TruckStop', 0, 0, 0, 0)], 'CableTower': [('CableTower', 0, 0, 0, 0)], 'Ropeway': [('CableTower', 0, 0, 0, 0), ('CableCabin', 330, -170, 930, pi)]}
    for name, things in sets.items():
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = 256; sc.cycles.samples = 64; sc.view_settings.view_transform = 'Standard'; P = []
        for n, x, y, z, t in things:
            old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=d(n))
            for o in [o for o in bpy.data.objects if o not in old and o.type == 'MESH']: o.matrix_world = Matrix.Translation(Vector((x, y, z)) * .01) @ Matrix.Rotation(t, 4, 'Z') @ o.matrix_world; P += [o.matrix_world @ Vector(c) for c in o.bound_box]
        if name in ('Ropeway', 'CableTower'): # the ropes, a little thicker than they are, or a small picture loses them
            m = bpy.data.materials.new('rope'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.05, .05, .05, 1)
            for y in (170, -170): a = 560 if name == 'Ropeway' else 210; bpy.ops.mesh.primitive_cylinder_add(radius=.035, depth=2 * a * .01, location=(0, y * .01, 9.3), rotation=(0, pi / 2, 0)); bpy.context.object.data.materials.append(m)
        w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.75, .85, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .9
        sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4.5; sun.data.angle = .15; sun.rotation_euler = (.75, .15, .6); sc.collection.objects.link(sun); cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 70
        lo, hi = (Vector([f(p[i] for p in P) for i in range(3)]) for f in (min, max)); lo.z = max(lo.z, 0); way = Vector((.75, -1, .62 if name != 'Ropeway' else .1)).normalized(); cam.location = (lo + hi) / 2 + way * (3.7 if name != 'Ropeway' else 3.9) * (hi - lo).length / 2; cam.rotation_euler = way.to_track_quat('Z', 'Y').to_euler(); sc.render.filepath = str(OUT / f'Icon_{name}.png'); bpy.ops.render.render(write_still=True); print('WW icon', name)
if __name__ == '__main__': icons() if 'icons' in sys.argv else run(('TruckOre', 'TruckCrate'))
