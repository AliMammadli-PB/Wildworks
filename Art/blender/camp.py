"""Night camp models: blender -b -P Art/blender/camp.py   (or python3 with the bpy module)
Campfire, bed, lamp post, hand lantern, flame and oil seep. Procedural wood, stone, iron and cloth are baked into one
texture set per model. Writes Art/genesis/camp/CampKit.glb, the interface icons beside it, then Tools/camp_import.py."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *

out = Path(__file__).resolve().parents[1] / 'genesis/camp'
out.mkdir(parents=True, exist_ok=True)

def lantern(z, s=1.):
    """A storm lantern standing at height z: tank, wire cage, glass with a flame in it, hood and carrying loop."""
    tube((0, 0, z + 2.6 * s), 6.6 * s, 5.2 * s, 'iron', top=6. * s); ring((0, 0, z + .5 * s), 6.5 * s, .45 * s, 'iron'); ring((0, 0, z + 5.2 * s), 6.1 * s, .4 * s, 'iron')
    tube((0, 0, z + 6.3 * s), 3.2 * s, 2.2 * s, 'iron')
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14)
    g = bpy.context.object; g.scale = Vector((4.3, 4.3, 5.6)) * s * .01; g.location = (0, 0, (z + 12.6 * s) * .01); keep(g, glow)
    for i in range(4):
        a = i * pi / 2 + pi / 4
        log((5.6 * s * cos(a), 5.6 * s * sin(a), z + 5 * s), (5.2 * s * cos(a), 5.2 * s * sin(a), z + 19.5 * s), .34 * s, 'iron', 'iron', bent=0, taper=1, sides=8)
    ring((0, 0, z + 12.5 * s), 5.5 * s, .25 * s, 'iron')
    tube((0, 0, z + 20.4 * s), 6.6 * s, 2.6 * s, 'iron', top=3.4 * s); tube((0, 0, z + 23. * s), 3. * s, 2.8 * s, 'iron', top=2.4 * s); ring((0, 0, z + 24.4 * s), 2.8 * s, .4 * s, 'iron')
    ring((0, 0, z + 27.5 * s), 3.6 * s, .32 * s, 'iron', rot=(pi / 2, 0, 0))

# ---- campfire: a ring of stones, a bed of ash, burnt logs leaning together
for i in range(11):
    a = i * 2 * pi / 11 + random.uniform(-.08, .08)
    stone((41 * cos(a), 41 * sin(a), 6), random.uniform(10.5, 13.5), .8)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4); o = bpy.context.object; rough(o, .2, 3.); o.scale = (.35, .35, .07); keep(o, 'ash')
for i in range(6):
    a = i * 2 * pi / 6 + .3
    log((29 * cos(a), 29 * sin(a), 3), (4 * cos(a + 1.9), 4 * sin(a + 1.9), 37 + 5 * sin(i * 2.1)), 3.9, 'char' if i % 2 else 'bark', 'char' if i % 2 else 'cut')
for i in range(3): log((-20 + 7 * i, -22, 5), (14 + 4 * i, 21, 6), 3.1, 'char', 'char')
for i in range(12):
    a, d = random.uniform(0, 6.28), random.uniform(8, 27)
    stone((d * cos(a), d * sin(a), 6.5), random.uniform(1.4, 3.), .8, 'char')
finish('Campfire')

# ---- bed: peeled poles lashed at the corners, slats, a mattress of dry leaves, a blanket and a rolled pillow
for x in (-98, 98):
    for y in (-46, 46): log((x, y, 0), (x, y, 47 if x > 0 else 74), 5, 'bark', 'cut', bent=.01)
for y in (-46, 46): log((-106, y, 29), (106, y, 29), 4.4, 'bark', 'cut', bent=.012)
for x in (-98, 98): log((x + 5, -56, 34), (x + 5, 56, 34), 4, 'bark', 'cut', bent=.012)
log((-99, -53, 63), (-99, 53, 63), 3.6, 'bark', 'cut', bent=.012)
for x in range(-85, 95, 17): box((x, 0, 34), (12, 90, 2.4), 'plank', .5, (0, 0, random.uniform(-.03, .03)))
for x in (-98, 98):
    for y in (-46, 46):
        for k in range(3): ring((x, y, 27 + 2.1 * k), 6.2, 1.1, 'rope', (random.uniform(-.12, .12), random.uniform(-.12, .12), 0))
box((0, 0, 41), (186, 84, 13), 'straw', 5, cuts=3, wobble=4)
box((24, 0, 49), (136, 93, 7), 'cloth', 2.8, cuts=3, wobble=4)
box((-46, 0, 52), (18, 93, 5.5), 'linen', 1.9, cuts=3, wobble=4)
for y in (-47.5, 47.5): box((24, y, 40), (134, 3, 17), 'cloth', 1.3, cuts=3, wobble=4)
bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24); o = bpy.context.object
for v in o.data.vertices: v.co = Vector([math.copysign(abs(c) ** .62, c) for c in v.co])
rough(o, .1, 2.6); o.scale = (.17, .33, .085); o.location = (-.76, 0, .545); keep(o, 'linen')
finish('Bed')

# ---- lamp post: a pole in a collar of stones, an arm with a brace, a lantern hanging from it
log((0, 0, -20), (0, 0, 252), 6.4, 'bark', 'cut', bent=.006, taper=.8)
for i in range(6): stone((12 * cos(i * 1.05), 12 * sin(i * 1.05), 3), random.uniform(6, 8), .75)
log((-9, 0, 234), (52, 0, 234), 3.6, 'bark', 'cut', bent=.01)
log((3, 0, 196), (31, 0, 231), 2.6, 'bark', 'cut', bent=.01)
for k in range(4): ring((0, 0, 230 + 2.2 * k), 6.9, 1.1, 'rope', (.1 * (-1) ** k, 0, 0))
ring((0, 0, 120), 6.6, 1., 'iron'); box((7.5, 0, 131), (5, 9, 15), 'iron', .8)
start = len(parts); lantern(195, 1.15)
for o in parts[start:]: o.location.x += .44; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.transform_apply(location=True)
finish('Lamp')

lantern(0)
finish('Lantern', 512)

# ---- flame: tongues round a tall middle one; coloured and moved by the game's own material (M_Flame)
for i in range(7):
    h, r = (46, 9) if i == 0 else (random.uniform(20, 34), random.uniform(5, 7.5))
    a, d = i * 1.05, 0 if i == 0 else 7.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=16); o = bpy.context.object
    twist = random.uniform(0, 6.28)
    for v in o.data.vertices:
        t = (v.co.z + 1) / 2; w = (1 - t) ** .8 * 1.25 if t > .3 else (t / .3) ** .5 * .94
        l = math.hypot(v.co.x, v.co.y) or 1
        v.co = Vector((v.co.x / l * w * r + sin(t * 5 + twist) * t * r * .55 + d * cos(a) * (1 - t * .55), v.co.y / l * w * r + cos(t * 4 + twist) * t * r * .55 + d * sin(a) * (1 - t * .55), t * h)) * .01
    keep(o, fire)
finish('Flame', 0)

# ---- oil seep: a low black pool with a ragged shore of stones
bpy.ops.mesh.primitive_circle_add(vertices=96, radius=1, fill_type='TRIFAN'); o = bpy.context.object
s = o.modifiers.new('s', 'SUBSURF'); s.subdivision_type = 'SIMPLE'; s.levels = 2; bpy.ops.object.modifier_apply(modifier='s')
for v in o.data.vertices:
    d = v.co.length; a = math.atan2(v.co.y, v.co.x)
    v.co *= 1 + .32 * noise.noise(Vector((cos(a) * 1.4, sin(a) * 1.4, 3)))
    v.co.z = .06 * (1 - d ** 6) + .004 * noise.noise(v.co * 5) - .03 * d ** 6
o.scale = (1.5, 1.5, 1); keep(o, 'oil')
for i in range(26):
    a = random.uniform(0, 6.28); d = 150 * (1 + .32 * noise.noise(Vector((cos(a) * 1.4, sin(a) * 1.4, 3)))) + random.uniform(-10, 14)
    stone((d * cos(a), d * sin(a), 1), random.uniform(4, 14), .55)
finish('Seep')

# ---- icons
SHOWN['Campfire'] = {'Flame': (0, 0, 8)}
icons(out, skip=('Flame', 'Seep'), aim={'Lamp': ((.24, 0, 2.12), .43)})   # the lantern and its arm: a whole post is a hair at this size
export(out / 'CampKit.glb')
