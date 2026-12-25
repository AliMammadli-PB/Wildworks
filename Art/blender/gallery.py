"""One picture of every machine from the eye of someone who walks up to it, for looking them over side by side.
  blender -b --factory-startup -P Art/blender/gallery.py -- OUT SKY.hdr BACKDROP.hdr CONCRETE_FOLDER WIDTH HEIGHT SAMPLES MODEL.glb...
A Film_<Name>.glb (its moving parts in their places) is better than a GX_<Name>.glb. MODEL.glb@back looks from behind. The same rim from behind as in gen_film.py parts the black metal from what is behind it."""
import sys
from math import radians, tan
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy, shots
from mathutils import Vector
out, sky, back, floor, W, H, N, *models = sys.argv[sys.argv.index('--') + 1:]; W, H, N = int(W), int(H), int(N); Path(out).mkdir(parents=True, exist_ok=True)
for a in models:
    glb, _, side = a.partition('@'); sc, cam = shots.stage(glb, sky, back, floor, W, H, N); sc.cycles.max_bounces = 10; sc.view_settings.exposure = .1
    P = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == 'MESH' and o.name not in ('Plane',) for c in o.bound_box]; lo, hi = (Vector([f(p[i] for p in P) for i in range(3)]) for f in (min, max)); lo.z = max(lo.z, 0); mid = (lo + hi) / 2; s = -1 if side else 1
    way = Vector((.60 * s, -.80 * s, 0)); cam.data.lens = 35; fx = 36 / 2 / 35; fy = fx * H / W; box = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]; d = 1.
    while d < 60: # as near as it fits, its edges a tenth off the frame's
        eye = mid + way * d; eye.z = 1.75 if hi.z < 5.2 else 2.4; look = (mid - eye).to_track_quat('-Z', 'Y'); q = [look.inverted() @ (p - eye) for p in box]
        if all(-v.z > .2 and abs(v.x / v.z) < fx * .88 and abs(v.y / v.z) < fy * .88 for v in q): break
        d *= 1.02
    cam.location = eye; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = look; R = max((hi - lo)[:]) / 2
    for at, size, watt, tint in ((mid - way * R * 2.2 + Vector((0, 0, R * 1.6)), (R * 2.4, R * .5), 34 * R * R, (.80, .90, 1.)), (mid + way * R * 2.8 + Vector((R, R * .5, R * 1.3)), (R * 2.8, R * .25), 12 * R * R, (1., .95, .88))):
        L = bpy.data.lights.new('LGT', 'AREA'); L.shape = 'RECTANGLE'; L.size, L.size_y = size; L.energy = watt; L.color = tint; o = bpy.data.objects.new('LGT', L); sc.collection.objects.link(o); o.location = at; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (mid - at).to_track_quat('-Z', 'Y'); o.visible_camera = False
    name = Path(glb).stem.split('_', 1)[1] + ('_back' if side else ''); sc.render.filepath = str(Path(out) / f'{name}.jpg'); bpy.ops.render.render(write_still=True); print('SHOT', name, flush=True)
