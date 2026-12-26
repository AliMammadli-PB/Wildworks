"""Dominoes in the cellar of the big house: twenty-eight tiles of two layers, ivory on ebony, held by a brass pin, and the table they are played on.
  python dominoset.py -- [Table Tile00 ...]     WW_QUICK=1: a look only
Writes Art/genesis/found/GX_Domino<Name>.glb. Centimetres, the frame of the chess table (robotchess.py): the player sits at -X, the robot at +X. The robot, the stool and the rope of the lamp are those of the chess table.
Tile<low><high>: 5 x 2.5 x 1, its middle at nought, its face up, the lower number at -X. The holes are drilled: real bowls of black, not painted dots. All shapes are our own."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from robotchess import *
import robotchess; from steel import _r
from mathutils.geometry import delaunay_2d_cdt
models.clear()
steel.REAL.update(ivory=_r((.56, .485, .355), 'polished', 0., (.22, .32), 'brush', 0, .10, .07), pit=_r((.012, .011, .011), 'plain', 0., (.34, .46), 'smooth', 0, .10, .02),
    paper=_r((.55, .51, .42), 'plain', 0., (.86, .94), 'grime', 0, .16, .07), yellowwood=_r((.46, .25, .035), 'polished', 0., (.34, .44), 'smooth', 0, .1, .04), oak=_r((.165, .088, .038), 'polished', 0., (.34, .46), 'brush', 0, .16, .12), oak2=_r((.150, .080, .035), 'polished', 0., (.34, .46), 'brush', 0, .16, .12))
robotchess.GRAIN.update(oak=('y', (9.5, 999, 38., 500.), .85, .45), oak2=('x', None, .85, .45))
L, W, T, PIT = 5., 2.5, 1., .27
AT = {0: (), 1: ((0, 0),), 2: ((-1, -1), (1, 1)), 3: ((-1, -1), (0, 0), (1, 1)), 4: ((-1, -1), (-1, 1), (1, -1), (1, 1)), 5: ((-1, -1), (-1, 1), (0, 0), (1, -1), (1, 1)), 6: ((-1, -1), (0, -1), (1, -1), (-1, 1), (0, 1), (1, 1))}   # the six in two rows along the tile
def pits(low, high): return [(s * 1.25 + .66 * x, .70 * y) for n, s in ((low, -1), (high, 1)) for x, y in AT[n]]
def outline(inset, r=.24, n=5): # a rectangle with round corners, against the clock
    hx, hy = L / 2 - inset, W / 2 - inset; q = max(.05, r - inset)
    return [(cx * (hx - q) + q * cos(a), cy * (hy - q) + q * sin(a)) for cx, cy, a0 in ((1, 1, 0), (-1, 1, pi / 2), (-1, -1, pi), (1, -1, 1.5 * pi)) for a in [a0 + pi / 2 * i / n for i in range(n + 1)]]
def tile(low, high):
    # the body in rings from the back up; its two layers meet in a fine groove
    rings = [(-.50, .13), (-.475, .05), (-.43, .012), (-.38, 0), (-.185, 0), (-.175, .022), (-.165, .022), (-.155, 0), (.38, 0), (.43, .012), (.475, .05), (.50, .13)]
    def body(R, mat, foot):
        V = [(x, y, z) for z, d in R for x, y in outline(d)]; n = len(outline(0)); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(R) - 1) for j in range(n)]
        return mesh(V, F + ([tuple(range(n))[::-1]] if foot else []), S(mat), 1.2)
    body(rings[:7], 'ebony', True); body(rings[6:], 'ivory', False)
    # the face with its holes, and a bowl in each
    top = outline(.13); m = 24; holes = [[(x + PIT * cos(2 * pi * i / m), y + PIT * sin(2 * pi * i / m)) for i in range(m)] for x, y in pits(low, high)]
    P = top + [p for h in holes for p in h]; rim = [list(range(len(top)))]; k = len(top)
    for h in holes: rim.append(list(range(k, k + m))); k += m
    E = [(r[i], r[(i + 1) % len(r)]) for r in rim for i in range(len(r))]; V, _, F, *_ = delaunay_2d_cdt([Vector(p) for p in P], E, [], 0, 1e-6)
    keep = [f for f in F for c in [sum((V[i] for i in f), Vector((0, 0))) / len(f)] if all(math.hypot(c.x - x, c.y - y) > PIT * .98 for x, y in pits(low, high))]
    keep = [f if (V[f[1]] - V[f[0]]).cross(V[f[2]] - V[f[0]]) > 0 else f[::-1] for f in map(tuple, keep)]; mesh([(v.x, v.y, .5) for v in V], keep, S('ivory'), .7)
    for x, y in pits(low, high):
        prof = [(PIT, .5), (PIT * .97, .485), (PIT * .86, .452), (PIT * .62, .422), (PIT * .32, .408)]; V = [(x + r * cos(2 * pi * i / m), y + r * sin(2 * pi * i / m), z) for r, z in prof for i in range(m)] + [(x, y, .404)]
        mesh(V, [(a * m + i, a * m + (i + 1) % m, (a + 1) * m + (i + 1) % m, (a + 1) * m + i) for a in range(len(prof) - 1) for i in range(m)] + [((len(prof) - 1) * m + i, (len(prof) - 1) * m + (i + 1) % m, len(prof) * m) for i in range(m)], S('pit'), 1.2)
    [box((0, s * .62, .499), (.075, .80, .010), S('pit')) for s in (-1, 1)]   # the line between the halves, filled with black
    lathe((0, 0, .49), [(.175, 0), (.175, .02), (.145, .045), (.08, .06), (0, .064)], S('brass'), 'z', 24); lathe((0, 0, -.49), [(.15, 0), (.15, -.014), (0, -.02)], S('brass'), 'z', 20)
for hi in range(7):
    for lo in range(hi + 1): models[f'Tile{lo}{hi}'] = ((lambda lo=lo, hi=hi: tile(lo, hi)), 512)

@model('Table', 2048)
def f():
    # four tapered legs, rails between them, a drawer for the tiles on the player's side
    for x in (-36, 36):
        for y in (-52, 52):
            V = [(x + a * w / 2, y + b * w / 2, z) for z, w in ((1.4, 4.2), (52, 6.4), (70, 6.4)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; soft(mesh(V, [(0, 3, 2, 1), (8, 9, 10, 11)] + [(r * 4 + i, r * 4 + (i + 1) % 4, r * 4 + 4 + (i + 1) % 4, r * 4 + 4 + i) for r in range(2) for i in range(4)], S('oak2'), .7), .4, 2); lathe((x, y, 0), [(2.3, 0), (2.6, .3), (2.6, 1.6), (2.2, 1.9)], S('brass'), 'z', 24)
    for x in (-37, 37): soft(box((x, 0, 65.6), (2.4, 98, 9.4), S('oak')), .2, 2)
    for y in (-53, 53): soft(box((0, y, 65.6), (66, 2.4, 9.4), S('oak2')), .2, 2)
    for y in (-52, 52): soft(box((0, y, 18), (66, 2.6, 4), S('oak2')), .35, 2)
    soft(box((0, 0, 18), (3.2, 102, 3.4), S('oak')), .35, 2)
    soft(box((-38.4, 0, 65.6), (1.2, 40, 7), S('oak')), .3, 2); [box((-38.25, 0, 65.6 + s * 3.75), (.3, 41, .25), S('pit')) for s in (-1, 1)]; [box((-38.25, s * 20.3, 65.6), (.3, .25, 7.6), S('pit')) for s in (-1, 1)]
    for y in (-9, 9): lathe((-39, y, 65.6), [(1.1, 0), (1.1, -.25), (.55, -.5), (.5, -1.2), (1.05, -1.8), (1.25, -2.3), (.95, -2.8), (0, -2.95)], S('brass'), 'x', 24)
    # the top: boards in a frame, a low lip round it so that no tile is swept to the floor
    for i in range(8): soft(box((-33.25 + 9.5 * i, 0, 75.2), (9.46, 110, 3.6), S('oak')), .10, 2)
    for s in (-1, 1):
        soft(box((s * 40.4, 0, 74.9), (4.7, 118, 4.2), S('oak')), .5, 3); soft(box((0, s * 57.0, 74.9), (76, 4., 4.2), S('oak2')), .5, 3)
        soft(box((s * 42.2, 0, 77.5), (1.1, 118, 1.6), S('walnut')), .4, 3); soft(box((0, s * 58.4, 77.5), (83.2, 1.1, 1.6), S('walnut2')), .4, 3)
        box((s * 37.95, 0, 76.95), (.35, 109.8, .16), S('brass')); box((0, s * 54.9, 76.95), (75.9, .35, .16), S('brass'))
        [lathe((s * 41., t * 57.4, 77), [(.9, 0), (.9, .14), (.6, .26), (0, .28)], S('brass'), 'z', 18) for t in (-1, 1)]
    # the box the tiles come in; on the player's left, which is +Y here
    q = len(parts); [soft(box((0, s * 2.9, 2.3), (16.6, .7, 4.4), S('walnut2')), .15, 2) for s in (-1, 1)]; [soft(box((s * 8., 0, 2.3), (.7, 5.2, 4.4), S('walnut')), .15, 2) for s in (-1, 1)]; box((0, 0, .5), (15.6, 5.2, .5), S('walnut2')); box((0, 0, .8), (15.2, 5.0, .16), S('felt')); [lathe((8.4, s * 1.6, 2.3), [(.3, 0), (.2, .12)], S('brass'), 'x', 12) for s in (-1, 1)]
    set_down(q, (-32.2, 51.6, 77), .03)
    # the score is kept on paper, with a pencil; on the player's right
    q = len(parts); [soft(box((random.uniform(-.06, .06), random.uniform(-.06, .06), .06 + .11 * i), (12.4, 9., .1), S('paper'), (0, 0, random.uniform(-.008, .008))), .02) for i in range(6)]; soft(box((6.0, 0, .42), (1., 9.3, .86), S('leather')), .15, 2)
    [box((-5.4 + 1.0 * i, 0, .668), (.03, 8.2, .006), S('ink')) for i in range(11)]; box((0, 0, .669), (11, .05, .006), S('red'))
    rng = random.Random(4)
    for row in range(4): # what was written the last time: strokes of a pencil
        for side in (-1, 1): [strut((4.1 - row + .32 * rng.uniform(-1, 1), side * 2.2 + k * .55 - .5, .672), (4.6 - row + .2 * rng.uniform(-1, 1), side * 2.2 + k * .55 - .5 + rng.uniform(-.2, .25), .672), sq(.045, .006), S('pit')) for k in range(2 + rng.randrange(2))]
    set_down(q, (-33.4, -46.2, 77), -.05)
    q = len(parts); lathe((-6.2, 0, .40), [(.37, 0), (.37, 10.2), (.10, 11.9), (0, 12.3)], S('yellowwood'), 'x', 6); lathe((-7.1, 0, .40), [(.34, 0), (.36, .1), (.36, .9)], S('red'), 'x', 14); lathe((5.5, 0, .40), [(.13, 0), (0, .62)], S('pit'), 'x', 8); set_down(q, (-33.6, -39.6, 77), .22)

def icons(): # for the flat table: one tile from straight above, its face without holes, its back, lying and standing, so that the light always falls from the upper left; and one hole
    out = steel.ROOT / 'Art/genesis/found'; [o.hide_set(False) for o in bpy.data.objects]; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
    bpy.ops.import_scene.gltf(filepath=str(out / 'GX_DominoTile00.glb')); o = next(q for q in bpy.data.objects if q.type == 'MESH'); o.parent = None; o.rotation_mode = 'XYZ'
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.location = (0, 0, 1)
    def sun(way, power, size, tint): s = bpy.data.objects.new('s', bpy.data.lights.new('s', 'AREA')); sc.collection.objects.link(s); s.data.energy = power; s.data.size = size; s.data.color = tint; s.location = Vector(way) * .5; s.rotation_euler = Vector(way).to_track_quat('Z', 'Y').to_euler()
    sun((-.8, .9, .9), 5.2, .30, (1., .93, .82)); sun((.8, -.6, 1.2), 1.4, .6, (.8, .88, 1.)); world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True; world.node_tree.nodes['Background'].inputs[0].default_value = (.32, .32, .34, 1)
    sc.render.film_transparent = True; sc.view_settings.view_transform = 'Standard'; sc.cycles.samples = 24 if steel.QUICK else 128; sc.cycles.use_denoising = False; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    for name, face, stand in (('Face', 0, 0), ('FaceUp', 0, 1), ('Back', 1, 0), ('BackUp', 1, 1)):
        o.rotation_euler = (pi * face, 0, pi / 2 * stand); sc.render.resolution_x, sc.render.resolution_y = ((260, 510) if stand else (510, 260)); cam.data.ortho_scale = .051; sc.render.filepath = str(out / f'Icon_Domino{name}.png'); bpy.ops.render.render(write_still=True)
    # the bare wood of the table from above, for the flat table to lie on: 74 cm of it, the player below
    bpy.data.objects.remove(o); bpy.ops.import_scene.gltf(filepath=str(out / 'GX_DominoTable.glb')); cam.location = (.0, 0, 2); cam.rotation_euler = (0, 0, -pi / 2); cam.data.ortho_scale = .74
    for q in [q for q in bpy.data.objects if q.type == 'LIGHT']: bpy.data.objects.remove(q)
    sun((-.8, .9, 3.4), 22, 2.4, (1., .90, .76)); sc.render.resolution_x, sc.render.resolution_y = 1400, 760; sc.render.film_transparent = False; sc.render.image_settings.color_mode = 'RGB'; sc.cycles.samples = 32 if steel.QUICK else 96; sc.render.filepath = str(out / 'Icon_DominoDesk.png'); bpy.ops.render.render(write_still=True)
    from PIL import Image
    n = 256; y, x = np.mgrid[0:n, 0:n] / (n / 2) - 1 + 1 / n; r = np.hypot(x, y) / .94; a = np.clip((1 - r) * n * .47 / 1.5, 0, 1); lit = np.clip((x + y) / 1.9 * r ** 2, -1, 1); v = 20 + 46 * np.clip(lit, 0, 1) ** 1.5 + 6 * (1 - r).clip(0); v = np.where(r > .93, v + 34 * np.clip(lit, 0, 1), v)
    Image.fromarray(np.dstack([v * 1.05, v, v * .95, a * 255]).clip(0, 255).astype('uint8'), 'RGBA').resize((64, 64), Image.LANCZOS).save(out / 'Icon_DominoPip.png')
def go():
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    for name, (make, size) in models.items():
        if want and name not in want: continue
        parts.clear(); random.seed(sum(map(ord, name))); make(); rng = random.Random(7)
        if name == 'Table':
            for p in parts: g = rng.uniform(.00001, .0001); p.data.transform(Matrix.Translation((g, g, g)))   # two faces in one plane bake each other black
        [setattr(m.node_tree.nodes['GROUND'].outputs[0], 'default_value', 0.) for m in made.values() if m.node_tree.nodes.get('GROUND')]; [grained(m) for m in made.values()]
        mats = list(parts); parts.clear(); o = join(mats, 'GX_Domino' + name)
        if name == 'Table': buried(o)
        unwrap([o], size); weighted(o) if size > 512 else None; m = bake([o], 'Domino' + name, size, steel.ROOT / 'Art/genesis/found/sheets'); wear(o, m); tell(o); send([o], OUT / f'GX_Domino{name}.glb'); o.hide_render = True; o.hide_set(True)
    if not want or 'Icons' in want: icons()
if __name__ == '__main__': go()
