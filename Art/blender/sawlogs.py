"""The logs that lie at the sawyer's machine: one on the bench, six in the rack. The same trunks as the firewood (firewood.py): photographed bark, ends sawn and cracked by drying.
  python Art/blender/sawlogs.py out.glb      yard.py calls it for the Forester. After Tools/fetch_polyhaven.py and Tools/fetch_ambientcg.py (TreeEnd001). Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); out = sys.argv[-1]
from firewood import *
q = random.Random(12); at(log(63, 10.2, 0, 41, .6, 1, taper=.05), -35, 0, 72, (.7, 0, 0))
for r in range(3):
    for i in range(3 - r): at(log(q.uniform(106, 114), q.uniform(7.7, 8.3), 0, 50 + r * 3 + i, q.uniform(-.8, .8), i % 2, taper=q.uniform(.04, .10)), q.uniform(-7, -2), 50 + 9 * r + 18 * i, 29 + 15.6 * r, (q.uniform(0, 6.28), 0, q.uniform(-.012, .012) + pi * q.randint(0, 1)))
bpy.ops.object.select_all(action='DESELECT')
for o in parts: # half the net of the firewood is enough here
    m = o.modifiers.new('d', 'DECIMATE'); m.ratio = .55; o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_image_format='JPEG', export_jpeg_quality=93)
