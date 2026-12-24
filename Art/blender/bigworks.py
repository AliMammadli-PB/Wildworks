"""The smelter, the assembler and the press as a works has them: taller than a man, with room to walk round what they do. The first two are three metres long, the press as long as the small one.
  blender -b -P Art/blender/bigworks.py [-- names]       after Tools/fetch_polyhaven.py; WW_QUICK=1: a look only
WW_FILM=<folder>: writes there Film_<Name>.glb too, the same model with every body that moves, and what hides its inside, as an object of its own.
Writes Art/genesis/works/GX_<Name>.glb, as works.py does; then Tools/works_import.py. The small ones (works.py, Smelter and Assembler) stay for the ones that stand in saved games.
Centimetres, X forward, Blender's Y: in the game it is -Y. Kept by the code (GenesisBelt.cpp): belts leave at x +150 and come in at x -150, y 0, 64 and -64, their top at z 62; the plug at (-54, -186, 112). The press: x +68 and -68, y 0; its plug (-54, -148, 66), low, so that one sees the plate go in; its ram is a model of its own, GX_PressRam, origin (0, 0, 162), and comes down by 56."""
import sys, os, math, bpy, bmesh
from math import degrees, sqrt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from plant import *
from bigdrill import rail, grate, lamp, rod, flangebolts
import works
pieces.clear(); Y, K = 'yellow2', 'blue2'

SEEN = (-150, -15) # degrees round the furnace: the part of its wall and lid the film takes away
GROUPS = {}        # name: (its place in the list, where it turns, its heading, what carries it, may a part of it be taken away)
def G(name, at=(0, 0, 0), yaw=0., on=None, cut=False): # all that was made since the last call belongs to this body: for the film, where bodies move
    k = GROUPS.setdefault(name, (len(GROUPS) + 1, at, yaw, on, cut))[0]
    for o in parts:
        if 'body' not in o.data.attributes: o.data.attributes.new('body', 'INT', 'FACE').data.foreach_set('value', [k] * len(o.data.polygons))
def film(o, path): # the same model once more, taken apart
    out = {}; place = lambda n: Matrix.Translation(Vector(GROUPS[n][1]) * .01) @ Matrix.Rotation(GROUPS[n][2], 4, 'Z')
    for n, (k, at, yaw, on, cut) in GROUPS.items():
        for half in ((False, True) if cut else (None,)):
            c = o.copy(); c.data = o.data.copy(); b = bmesh.new(); b.from_mesh(c.data); L = b.faces.layers.int['body']
            def seen(f): m = f.calc_center_median(); return SEEN[0] < degrees(math.atan2(m.y, m.x)) < SEEN[1]
            bmesh.ops.delete(b, geom=[f for f in b.faces if f[L] != k or (cut and (len(f.verts) > 20 or seen(f) != half))], context='FACES'); b.to_mesh(c.data); b.free()
            c.name = n + ('Cut' if half else ''); c.hide_render = False; bpy.context.scene.collection.objects.link(c); c.hide_set(False); c.data.transform(place(n).inverted()); c.matrix_world = place(n); out[c.name] = c
    bpy.context.view_layer.update()
    for n, g in GROUPS.items():
        if g[3]: c = out[n]; c.parent = out[g[3]]; c.matrix_local = place(g[3]).inverted() @ place(n)
    path.parent.mkdir(parents=True, exist_ok=True); send(list(out.values()), path); print('FILM', path.name, *out); [bpy.data.objects.remove(c) for c in out.values()]
def spin(q, a): m = Matrix.Rotation(a, 4, 'Z'); [o.data.transform(m) for o in parts[q:]]
def skid(X, W): # runners, cross beams, a deck of plates with their seams, lugs to lift it by
    for s in (-1, 1): strut((-X, s * (W - 9), 11), (X, s * (W - 9), 11), hbeam(16, 22, 1.8), S('dark')); [box((x, s * (W - .6), 11), (1.6, 6, 18), S('dark')) for x in range(-120, 121, 40)]; [plate([(x - 9, 13), (x + 9, 13), (x + 6, 34), (x - 6, 34)], s * (W - 1.6), s * (W + .2), S(Y)) for x in (-X + 22, X - 22)]; [lathe((x, s * (W - 2.2), 27), [(3.4, 0), (3.4, 2.8 * s)][::s], S('ink'), 'y', 14) for x in (-X + 22, X - 22)]
    [strut((x, -W + 16, 12), (x, W - 16, 12), hbeam(12, 18, 1.4), S('dark')) for x in (-X + 6, -X / 2, 0, X / 2, X - 6)]
    n = 4; [box((-X + (i + .5) * 2 * X / n, (j - .5) * (W - 6), 22.6), (2 * X / n - .8, W - 6.8, 1.2), S('zinc2' if (i + j) % 3 else 'dark')) for i in range(n) for j in (0, 1)]
    [box((s * (X - 7), 0, -13), (6, 2 * W - 12, 26), S('concrete')) for s in (-1, 1)]; [box((0, s * (W - 9), -13), (2 * X - 14, 6, 26), S('concrete')) for s in (-1, 1)] # its footing, for ground that is not quite level
    [box((x, s * (W - 1.2), 17), (52, .5, 8), S('hazard')) for x in (-X + 70, X - 70) for s in (-1, 1)]
def gates(mat): # three ways in side by side under one hood, each with its roller and strips of rubber
    z0, x0, x1, top = 60.4, -150, -112, 104
    for y in (-100, -33, 33, 100): soft(box(((x0 + x1) / 2, y, (22 + top) / 2), (x1 - x0, 5, top - 22), S(mat)), .5); box((x0 + .4, y, (z0 + top) / 2), (2, 8, top - z0 + 8), S(mat)); bolts((x0 - .6, y, 82), 'x', 0, 34, 1, 3, r=.9, s=-1)
    soft(box(((x0 + x1) / 2, 0, top + 1.4), (x1 - x0 + 4, 208, 3), S(mat)), .6); box((x0 - 1, 0, top - 4), (1.6, 208, 9), S('hazard')); [bolt((x0 - 1.8, y, top - 4), 'x', S('zinc'), .9, -1) for y in (-96, -66, -33, 0, 33, 66, 96)]; [box(((x0 + x1) / 2 + 3, y, 46), (x1 - x0 - 8, 61, 22), S('dark')) for y in (-66.5, 0, 66.5)]
    for y in (-66.5, 0, 66.5): lathe((x0 + 6, y - 29.5, z0 - 1), [(.9, 0), (.9, 1), (2.6, 1), (2.6, 58), (.9, 58), (.9, 59)], S('zinc'), 'y', 14); box((-131, y, z0 - 1), (30, 58, 1.4), S('rubber')); [box((-140 + .6 * (i % 2), y - 25.2 + i * 10.1, 80), (.5, 9.8, 37), S('rubber'), (0, random.uniform(-.06, .06), 0)) for i in range(6)]
    q = len(parts); sign((0, 0, 0), 0, 13, 'mind'); set_down(q, (-131, -102.6, 82), -pi / 2)
    [box((x0 - 2, y, top + 3.4), (2, 30, 2.4), lit('LedGreen')) for y in (-66.5, 0, 66.5)] # green: here it goes in. Amber, at the other end: here it comes out
def out(mat): q = len(parts); mouth(1, 0, mat); set_down(q, (82, 0, 0)); box((151.4, 0, 100), (2, 44, 2.4), lit('LedAmber'))
def plugpost(): # where the wire of the player's comes in
    strut((-54, -178, 23), (-54, -178, 98), sq(8), S(Y), (1, 0, 0)); box((-54, -178, 24), (18, 14, 2), S(Y)); soft(box((-54, -178, 111), (24, 14, 30), S('paint')), .8); bolts((-54, -185.1, 111), 'y', 19, 25, 2, 2, r=.7, s=-1); hose([(-54, -171, 100), (-54, -164, 84), (-60, -160, 50), (-66, -160, 24)], 1.8)
def on_ring(r, a, z): return Vector((r * cos(a), r * sin(a), z))
def hoop(r, z, t, mat, a0=0., a1=2 * pi, n=56): tube([on_ring(r, a0 + (a1 - a0) * i / n, z) for i in range(n + 1)], t, S(mat), 9)

# ---- the smelter: ore goes up in an elevator and in through the roof, three electrodes melt it, the metal runs out at the front over a brick gutter into a caster
@piece('SmelterBig', 4096)
def f():
    skid(146, 194); gates(Y); G('Skid'); R = 82; D, T = -pi / 2, 0.   # the door looks to the side, the tap along the line
    far_ = lambda a, b: abs((a - b + pi) % (2 * pi) - pi)
    # the pot: a cast bowl on four feet, a riveted shell with stays, over it panels cooled by water
    lathe((0, 0, 32), [(30, 0), (56, 5), (74, 18), (R, 32), (R, 118), (R - 4, 118), (R - 4, 100)], S('hot'), 'z', 72); G('Wall', cut=True)
    for i in range(4): q = len(parts); [plate([(50, 23), (96, 23), (90, 74), (74, 74), (58, 42)], s * 10 - 1.2, s * 10 + 1.2, S('dark')) for s in (-1, 1)]; box((74, 0, 24.4), (52, 34, 2.6), S('dark')); [bolt((x, y, 25.6), 'z', S('zinc'), 1.6) for x in (54, 94) for y in (-13, 13)]; spin(q, pi / 4 + i * pi / 2)
    G('Skid')
    for z in (66, 146): lathe((0, 0, z), [(R, 0), (R + 7, 0), (R + 7, 3), (R, 3)], S('hot'), 'z', 72); ring((0, 0, z + 3), 'z', R + 4, 36, b=1.)
    for i in range(20):
        a = 2 * pi * (i + .5) / 20
        if far_(a, D) < .50 or far_(a, T) < .3: continue
        q = len(parts); strut((R + 3, 0, 69), (R + 3, 0, 146), hbeam(8, 6, 1.), S('hot'), (1, 0, 0)); spin(q, a)
    lathe((0, 0, 149), [(R - 3, 0), (R - 3, 84)], S('dark'), 'z', 72)
    for i in range(18): # the panels, each with its bend of pipe
        a = 2 * pi * (i + .5) / 18; q = len(parts); soft(box((R - .6, 0, 191), (5, 26.4, 79), S(K)), 1.2); [tube([(R + 3.4, y, 158), (R + 3.4, y, 222)], 1.8, S(K), 8) for y in (-8, 0, 8)]; [tube(arc((R + 3.4, y, z), (R + 3.4, y + 4, z + e * 6), (R + 3.4, y + 8, z), 6), 1.8, S(K), 8) for y, z, e in ((-8, 222, 1), (0, 158, -1))]
        tube([(R + 3.4, -8, 158), (R + 7, -8, 153), (R + 11, -8, 153)], 1.3, S('red'), 7); tube([(R + 3.4, 8, 222), (R + 7, 8, 228), (R + 11, 8, 228)], 1.3, S('blue'), 7); [bolt((R + 1.9, y, z), 'x', S('zinc'), .9) for y in (-11.4, 11.4) for z in (155, 227)]; spin(q, a)
    hoop(R + 12, 153, 2.6, 'red', D + .42, D + 2 * pi - .42); hoop(R + 12, 228, 2.6, 'blue')
    [(lathe(on_ring(R + 12, a, z - 4), [(4, 0), (4, 8)], S('cast'), 'z', 14)) for a in (.6, 1.8, 3.4, 5.6) for z in (153, 228)]
    G('Wall', cut=True); lathe((0, 0, 233), [(R - 5, 0), (R - 5, 6)], lit('Molten'), 'z', 60); G('Rim')
    # the roof, its ribs, the brick in the middle and the electrodes through it
    lathe((0, 0, 238), [(R + 2, 0), (R + 5, .8), (R + 5, 9), (R - 2, 12), (58, 23), (38, 28), (38, 32), (33, 32)], S('hot'), 'z', 72); lathe((0, 0, 262), [(35, 0), (35, 7), (31, 10), (.5, 10.6)], S('brick'), 'z', 40); ring((0, 0, 247), 'z', R + 1.6, 30, b=1.)
    for i in range(14): q = len(parts); beam([(-.9, 0), (.9, 0), (.9, 7), (-.9, 7)], 38, 80, S('hot')).data.transform(Matrix.Translation((0, 0, 2.722)) @ Matrix.Rotation(.36, 4, 'Y')); spin(q, 2 * pi * (i + .3) / 14)
    [tube(arc((c * 74, s_ * 74, 250), (c * 80, s_ * 80, 272), (c * 66, s_ * 66, 262), 8), 2, S('dark'), 8) for c, s_ in ((cos(a), sin(a)) for a in (.7, 2.6, 4.2, 5.6))]
    [lathe((17 * cos(a), 17 * sin(a), 270), [(11, 0), (11, 5), (9.4, 6)], S('copper'), 'z', 24) for a in (pi / 2, pi * 7 / 6, pi * 11 / 6)]; G('Lid', cut=True)
    for k in range(3):
        a = pi / 2 + k * 2 * pi / 3; x, y = 17 * cos(a), 17 * sin(a); mx = (0, -25, 25)[k]; top = (388, 372, 380)[k]; hz = (336, 324, 330)[k]
        lathe((x, y, 264), [(7.6, 0), (7.6, 40), (7.3, 40.5), (7.3, 42), (7.6, 42.5), (7.6, top - 264), (4, top - 262), (4, top - 256)], S('coal'), 'z', 24)
        lathe((x, y, hz - 7), [(10.6, 0), (10.6, 14)], S('copper'), 'z', 24); soft(box((x, y + 11, hz), (17, 8, 15), S('cast')), .8); [bolt((x + s * 6, y + 6.6, hz + e * 5), 'y', S('zinc'), 1.1, -1) for s in (-1, 1) for e in (-1, 1)] if k else None
        strut((x, y + 12, hz), (mx, 112, hz), sq(11, 12), S(Y)); [strut((x + s * 3.4, y + 12, hz + 8.6), (mx + s * 3.4, 116, hz + 8.6), sq(3, 3), S('copper')) for s in (-1, 1)]; [box((mx, yy, hz + 6.7), (13, 3, 1.6), S('red')) for yy in (60, 90)]
        G(f'Electrode{k + 1}', (x, y, 264)); strut((mx, 118, 23), (mx, 118, 350), sq(13), S(Y), (1, 0, 0)); soft(box((mx, 118, hz), (20, 21, 26), S('dark')), 1.); [lathe((mx - 8, 118 + s * 9.4, hz + e * 14), [(3.2, 0), (3.2, 16)], S('steel'), 'x', 14) for s in (-1, 1) for e in (-1, 1)]; box((mx, 118, 351), (16, 16, 2), S('dark')); lathe((mx, 130, 40), [(4.6, 0), (4.6, 128), (2.4, 129), (2.4, hz - 60)], S('dark'), 'z', 14)
        G('Masts')
        for s in (-3.4, 0, 3.4): hose([(mx + s, 122, hz + 8), (mx + s, 146, hz + 2), (mx * 1.35 + s, 160, hz - 46), (mx * 1.5 + s, 164, 250)], 2.1, 'black', 9)
    G('PowerCables'); strut((-38, 118, 200), (38, 118, 200), sq(10, 12), S(Y)); [strut((s * 25, 118, 60), (s * 60, 118, 23), sq(8), S(Y)) for s in (-1, 1)]
    G('Masts')
    # the transformer behind it all
    soft(box((8, 166, 118), (118, 42, 178), S('paint')), 1.8); soft(box((8, 166, 208.6), (124, 48, 3), S('paint')), .6); [box((x, 189, 112), (1.6, 7, 140), S('paint')) for x in range(-40, 60, 8)]; [box((8, 189, z), (100, 5, 3), S('paint')) for z in (46, 178)]; [(box((8 + s * 62, y, 112), (8, 1.6, 140), S('paint'))) for s in (-1, 1) for y in (150, 158, 166, 174, 182)]
    [lathe((x, 164, 210), [(6, 0), (6.4, 2), (4.2, 3), (6.4, 7), (4.2, 8), (6.2, 12), (4.2, 13), (6, 17), (4, 18), (2.4, 26), (2.4, 40)], S('red'), 'z', 20) for x in (-37, 0, 37)]; drum((46, 178, 224), 9, 40, 'paint', 'x', 22); [box((x, 178, 212), (3, 12, 6), S('dark')) for x in (54, 78)]; tag((8, 144.6, 190), -pi / 2, 24, 14); sign((60, 144.8, 160), -pi / 2, 18)
    G('Transformer')
    # what burns off: out of the roof, through a cyclone that drops its dust in a barrel, up the chimney
    pipe([(-46, 36, 256), (-46, 36, 318), (-70, 104, 318), (-90, 118, 318)], 13, 'zinc2', 26, 22); cx, cy = -108, 142; lathe((cx, cy, 120), [(9, 0), (9, 8), (30, 92), (31, 94), (31, 210), (28, 214), (17, 220)], S('zinc2'), 'z', 40)
    [lathe((cx, cy, z), [(31, 0), (34, 0), (34, 3), (31, 3)], S('zinc2'), 'z', 40) for z in (212, 270, 326)]; ring((cx, cy, 215), 'z', 32.4, 16, b=.9); lathe((cx, cy, 338), [(16, 0), (16, 206), (15, 206), (15, 190)], S('hot'), 'z', 30); [lathe((cx, cy, z), [(16, 0), (19.4, 0), (19.4, 4), (16, 4)], S('hot'), 'z', 30) for z in (342, 440)]; [ring((cx, cy, z), 'z', 17.8, 10, b=.8) for z in (346, 444)]
    lathe((cx, cy, 556), [(25, 0), (25, 1), (1, 12)], S('hot'), 'z', 30); [rod((cx + 15.4 * cos(a), cy + 15.4 * sin(a), 530), (cx + 18 * cos(a), cy + 18 * sin(a), 557), .8, 'hot', 6) for a in (.5, 2.1, 3.7, 5.2)]; lathe((cx, cy, 24), [(24, 0), (24, 2), (23, 3), (23, 30), (24, 31), (24, 33), (23, 34), (23, 66), (24, 67), (24, 69), (9, 70), (9, 96)], S('blue'), 'z', 32)
    for x, y in ((-1, -1), (-1, 1), (1, -1), (1, 1)): strut((cx + x * 27, cy + y * 27, 23), (cx + x * 27, cy + y * 27, 212), angle(7, 1), S(Y), (1, 0, 0))
    [strut((cx + x * 27, cy - 27, 120), (cx + x * 27, cy + 27, 206), sq(1., 6), S(Y)) for x in (-1, 1)]; [strut((cx - 27, cy + y * 27, 120), (cx + 27, cy + y * 27, 206), sq(1., 6), S(Y)) for y in (-1, 1)]; [strut((cx - 27, cy + y * 27, 118), (cx + 27, cy + y * 27, 118), sq(5), S(Y)) for y in (-1, 1)]
    G('Chimney')
    # the elevator that lifts the ore: a tall casing in bolted lengths, its head with a motor, a chute into the roof
    ex = -101; soft(box((ex, 0, 180), (26, 58, 314), S('paint')), .8); [box((ex, 0, z), (30, 62, 3), S('paint')) for z in (106, 190, 274)]; [[bolt((ex + s * 9, -31.4, z + e * 3.4), 'y', S('zinc'), .8, -1) for s in (-1, 0, 1)] for z in (106, 190, 274) for e in (-1, 1)]; [box((ex, s * 29.6, z), (18, 1.4, 34), S('paint')) for s in (-1, 1) for z in (148, 232)]; [bolts((ex, -30.6, z), 'y', 14, 29, 2, 3, r=.7, s=-1) for z in (148, 232)]
    lathe((ex, -31, 336), [(33, 0), (34, 1), (34, 61), (33, 62)], S('paint'), 'y', 40, .5); lathe((ex, -35, 336), [(9, 0), (9, 4)], S('cast'), 'y', 20); lathe((ex, -40, 336), [(4, 0), (4, 80)], S('steel'), 'y', 16); motor((ex, 44, 336), (0, -1, 0), 12, 36, 'blue'); box((ex, 58, 320), (20, 46, 3), S('dark')); [strut((ex + s * 8, 30, 300), (ex + s * 8, 78, 319), sq(3, 5), S('dark')) for s in (-1, 1)]
    strut((ex + 14, 0, 322), (-52, 0, 268), sq(36, 22), S(Y)); [strut((ex + 14 + 47 * t, 0, 322 - 52 * t), (ex + 16.6 + 47 * t, 0, 319.2 - 52 * t), sq(41, 27), S(Y)) for t in (.1, .8)]; tower_light((ex, -20, 370))
    G('Elevator')
    # the door: an arch of brick with the fire behind, its leaf drawn up on chains, a pot for the slag below
    yd = -R - 26; w, z0, z1 = 27., 92., 128.; mesh([(-w - 1, -R + 1, z0), (w + 1, -R + 1, z0), (w + 1, -R + 1, z1 + 26), (-w - 1, -R + 1, z1 + 26), (-w - 1, -R - 2.6, z0), (w + 1, -R - 2.6, z0), (w + 1, -R - 2.6, z1 + 26), (-w - 1, -R - 2.6, z1 + 26)], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], lit('Coals')); G('DoorFire')
    for s in (-1, 1): [soft(box((s * (w + 7), (yd - R + 6) / 2, z0 + 5 + i * 9.2), (13.4 if i % 2 else 14.4, 32, 8.7), S('brick')), .5) for i in range(4)]
    for i in range(9): a = pi * (i + .5) / 9; q = len(parts); soft(box((w + 7, 0, 0), (14, 32, 11.4), S('brick')), .5); m = Matrix.Translation((0, (yd - R + 6) * .005, (z1 + 1) * .01)) @ Matrix.Rotation(-a, 4, 'Y'); [o.data.transform(m) for o in parts[q:]]
    box((0, (yd - R) / 2 + 1, z0 - 5), (84, 36, 9), S('brick')); soft(box((0, yd - 6, z0 - 3.4), (46, 16, 4), S('cast'), (.22, 0, 0)), .8); [box((s * (w + 16.4), yd + 1, 122), (4, 9, 84), S('cast')) for s in (-1, 1)]; [strut((s * 30, yd + 12, 40), (s * 30, yd + 12, z0 - 9), hbeam(9, 9, 1.2), S('dark'), (1, 0, 0)) for s in (-1, 1)]
    for s in (-1, 1): strut((s * 52, yd - 6, 23), (s * 52, yd - 6, 262), channel(9, 11, 1.2), S(Y), (1, 0, 0)); box((s * 52, yd - 6, 24.2), (20, 20, 2.4), S(Y)); [bolt((s * 52 + e * 7, yd - 13, 25.4), 'z', S('zinc'), 1.2) for e in (-1, 1)]; [lathe((s * 34, yd - 6 + k * 2.2, 270), [(8, 0), (9, .6), (8, 1.2)], S('cast'), 'y', 22) for k in (-1, 1)]; [lathe((s * 34, yd - 6 , 199 + i * 5.6), [(1.7, 0), (2.4, 1.2), (2.4, 3.4), (1.7, 4.6)], S('steel'), 'z', 6) for i in range(12)]; strut((s * 52, yd - 6, 240), (s * 52, -R - 2, 240), sq(6), S(Y))
    strut((-60, yd - 6, 262), (60, yd - 6, 262), hbeam(11, 13, 1.4), S(Y)); G('DoorFrame'); soft(box((0, yd - 7, 176), (88, 8, 42), S('cast')), 1.2); [box((0, yd - 12, z), (84, 3, 4), S('cast')) for z in (160, 176, 192)]; [box((x, yd - 12, 176), (4, 3, 38), S('cast')) for x in (-36, -12, 12, 36)]; lathe((0, yd - 14.6, 176), [(6, 0), (6, 3)], S('ink'), 'y', 18); lathe((0, yd - 15., 176), [(4, 0), (4, .5)], lit('Fire'), 'y', 14); G('Door', (0, yd - 7, 176))
    lathe((62, yd - 6, 90), [(4, 0), (4, 110), (2, 111), (2, 170)], S('steel'), 'z', 14); hose([(62, yd - 1, 94), (70, yd + 8, 80), (74, yd + 8, 40), (70, yd + 4, 24)], 1.4)
    G('DoorFrame'); lathe((0, yd - 34, 27), [(15, 0), (20, 3), (29, 36), (32, 38), (32, 42), (27, 42), (25, 34)], S('cast'), 'z', 36); lathe((0, yd - 34, 61.4), [(26, 0), (.5, 1.4)], lit('Coals'), 'z', 30); [lathe((s * 31, yd - 34, 52), [(5, 0), (5, 7 * s)][::s], S('cast'), 'x', 14) for s in (-1, 1)]; box((0, yd - 34, 25), (66, 50, 3), S('dark')); [lathe((x, yd - 34 + s * 20, 24), [(4.6, 0), (4.6, 5)], S('rubber'), 'x', 14) for x in (-30, 25) for s in (-1, 1)]
    G('SlagPot', (0, yd - 34, 24))
    # the tap: metal in a gutter of brick, a box that feeds the moulds, the caster with its slot, the hood to the belt
    a, b = Vector((R - 2, 0, 128)), Vector((112, 0, 117)); [strut(a + Vector((0, s * 9, 2)), b + Vector((0, s * 9, 2)), sq(6, 13), S('brick')) for s in (-1, 1)]; strut(a - Vector((0, 0, 5)), b - Vector((0, 0, 5)), sq(24, 5), S('hot')); strut(a, b, sq(12.4, 3), lit('Molten')); [strut(a + Vector((0, s * 12.6, 1)), b + Vector((0, s * 12.6, 1)), sq(1.2, 16), S('hot')) for s in (-1, 1)]; [soft(box((R + 4, s * 16, 132), (12, 9, 26), S('brick')), .5) for s in (-1, 1)]; soft(box((R + 4, 0, 149), (13, 42, 9), S('brick')), .5)
    [soft(box((118 + s * 17, 0, 113), (5, 44, 18), S('brick')), .5) for s in (-1, 1)]; [soft(box((118, s * 20, 113), (38, 5, 18), S('brick')), .5) for s in (-1, 1)]; box((118, 0, 114), (30, 36, 2), lit('Molten')); [box((118, s * 23.4, 112), (42, 1.4, 20), S('hot')) for s in (-1, 1)]
    G('Tap'); soft(box((120, 0, 82), (54, 92, 42), S(K)), 1.4); soft(box((114, 0, 40), (58, 84, 36), S('dark')), 1.); box((120, -46.4, 86), (40, 1.4, 20), S('ink')); box((120, -47, 84), (36, .8, 9), lit('Molten')); [box((106 + 9.4 * i, -47.8, 86), (2, 2, 20), S('cast')) for i in range(4)]; [box((120, -47.8, z), (44, 2.4, 3), S('cast')) for z in (75, 97)]; bolts((120, -46.2, 82), 'y', 49, 37, 3, 3, s=-1); G('Caster'); motor((104, -60, 38), (0, 1, 0), 10, 28, 'blue'); slats((120, 46.2, 82), pi / 2, 38, 26, 6, 'dark'); out(Y); box((150.5, 0, 111), (1.2, 40, 7), S('hazard'))
    G('Skid')
    # a deck beside the roof, its stairs and rail; lamps on it
    z = 214; X0, X1, Y0, Y1 = 94, 146, -58, 134; grate(X0, X1, Y0, Y1, z - 2.5); [strut((x, y, 23), (x, y, z - 6), sq(8), S(Y), (1, 0, 0)) for x in (X0 + 4, X1 - 4) for y in (Y0 + 4, Y1 - 4)]; [strut((X0 + 4, y, z - 10), (X1 - 4, y, z - 10), channel(6, 11), S(Y)) for y in (Y0 + 4, Y1 - 4)]; [strut((x, Y0 + 4, z - 10), (x, Y1 - 4, z - 10), channel(6, 11), S(Y)) for x in (X0 + 4, X1 - 4)]; [strut((x, y, z - 50), (x, y + e * 38, z - 14), sq(5), S(Y)) for x in (X0 + 4, X1 - 4) for y, e in ((Y0 + 4, 1), (Y1 - 4, -1))]
    rail([(X1 - 1, Y0 + 1), (X1 - 1, Y1 - 1), (X0 + 1, Y1 - 1)], z, mat=Y); rail([(X0 + 1, Y0 + 1), (X0 + 1, Y0 + 30)], z, mat=Y); ladder(120, Y0 - 9, 23, z + 88, -pi / 2, Y); lamp((X1 - 2, Y0 + 4, z + 116), -pi / 2 + .35, .7); rod((X1 - 2, Y0 + 2, z + 88), (X1 - 2, Y0 + 4, z + 96), 1.6, 'zinc'); beacon((X1 - 4, Y1 - 4, z + 95), 3.4)
    G('Deck')
    # water: a pump, its valves, the two mains
    motor((72, -166, 38), (1, 0, 0), 12, 36, 'blue'); lathe((80, -166, 38), [(9, 0), (15, 2), (15, 13), (8, 15)], S('cast'), 'x', 24); box((66, -166, 25.4), (66, 26, 4), S('dark')); pipe([(88, -166, 50), (88, -166, 92), (88, -118, 92), (74, -72, 120), (72, -68, 153)], 3.6, 'red', 12, 14); pipe([(102, -166, 38), (112, -166, 38), (112, -132, 38), (112, -104, 60), (86, -56, 170), (84, -52, 228)], 3.6, 'blue', 12, 14); wheel((88, -175, 72), (0, -1, 0), 8); gauge((88, -170.6, 88), -pi / 2, 5); lathe((88, -174, 72), [(5, 0), (5, 9)], S('cast'), 'y', 16)
    G('Water')
    # who runs it: desk, stop, the plug, spare bars of carbon, an extinguisher
    cabinet((-104, -156, 23), -pi / 2, 66, 36, 128, K, True); stop((-66, -176, 100), -pi / 2); strut((-66, -172, 23), (-66, -172, 98), sq(5), S(Y), (1, 0, 0)); plugpost(); lathe((134, -120, 24), [(8, 0), (8, 40), (5, 47), (2, 48), (2, 53)], S('red'), 'z', 18); box((134, -112, 46), (20, 2, 50), S(Y)); sign((-134.4, 106, 92), pi / 2, 12, 'mind'); G('Desk')

# ---- what the film shows when the wall is taken away; the game never sees it
def rev(prof, mat, a0=SEEN[1], a1=SEEN[0] + 360, n=45): # a closed outline [(radius, z)] swept round, its two ends closed
    k = len(prof); V = [(r * cos(math.radians(a0 + (a1 - a0) * i / n)), r * sin(math.radians(a0 + (a1 - a0) * i / n)), z) for i in range(n + 1) for r, z in prof]
    return mesh(V, [(i * k + j, (i + 1) * k + j, (i + 1) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(n) for j in range(k)] + [tuple(range(k)), tuple(n * k + j for j in reversed(range(k)))], mat)
@piece('SmelterInside', 2048)
def f():
    for i in range(20): z = 66 + i * 8.2; rev([(67 + .5 * (i % 3), z), (78.5, z), (78.5, z + 7.8), (67 + .5 * (i % 3), z + 7.8)], S('brick')) # course upon course
    rev([(1, 40), (54, 40), (70, 52), (78, 65.6), (66, 65.6), (50, 56), (1, 52)], S('brick')); [rev([(r, 243 + (58 - r) * .3), (r + 9.4, 240 + (58 - r) * .3), (r + 9.4, 247 + (58 - r) * .3), (r, 250 + (58 - r) * .3)], S('brick')) for r in (38, 48, 58)]; G('Lining')
    # the melt itself: melt.py
    for i in range(46): a, r = random.uniform(0, 6.28), 62 * sqrt(random.random()); r = max(r, 30); a = a if r * sin(a) > -6 else -a; w = random.uniform(4, 9); soft(box((r * cos(a), r * sin(a), 125 + w * .2), (w, w * .8, w * .7), S('cast' if i % 3 else 'hot'), (random.random(), random.random(), a)), w * .22, 1)
    G('Ore', (0, 0, 125))
    for k in range(3): a = pi / 2 + k * 2 * pi / 3; x, y = 17 * cos(a), 17 * sin(a); lathe((x, y, 150), [(4.6, 0), (7.2, 5), (7.6, 12), (7.6, 116)], S('coal'), 'z', 24); lathe((x, y, 137), [(.4, 0), (4.4, .6), (6.4, 6), (5.6, 13)], lit('Fire'), 'z', 20); G(f'Tip{k + 1}', (x, y, 264))
    strut((60, 0, 121), (84, 0, 124), sq(12, 6), lit('Molten')); G('Taphole')
    lathe((118, 0, 82), [(2.4, 0), (2.8, 33)], lit('Molten'), 'z', 14); G('Stream', (118, 0, 115))
    [box((118 + s * 14, 0, 73), (3, 62, 18), S('cast')) for s in (-1, 1)]; [box((118, s * 29.6, 73), (25, 3, 18), S('cast')) for s in (-1, 1)]; box((118, 0, 63), (31, 62, 3), S('cast')); [lathe((118, s * 31, 73), [(3, 0), (3, 6 * s)][::s], S('steel'), 'y', 14) for s in (-1, 1)]; G('Mould', (118, 0, 61))
    beam([(-11, 0), (11, 0), (9.4, 13), (-9.4, 13)], -27, 27, lit('Molten')).data.transform(Matrix.Translation((1.18, 0, .645)) @ Matrix.Rotation(pi / 2, 4, 'Z')); G('IngotHot', (118, 0, 64.5))
    beam([(-11, 0), (11, 0), (9.4, 13), (-9.4, 13)], -27, 27, S('copper')).data.transform(Matrix.Translation((1.8, 0, .645)) @ Matrix.Rotation(pi / 2, 4, 'Z')); G('Ingot', (180, 0, 64.5))

# ---- the assembler: a cell of heavy frame. The line runs through, two robots take parts from the feeders, a head on a gantry drives them home, reels of wire wait behind
def robot(N, at, yaw, el=(-12, 118), wr=(62, 124), tip=78.): # turret, two arms with their covers and bolts, a balance spring, hoses, a gripper
    q = len(parts); O = 'sign2'; c_, s_ = cos(yaw), sin(yaw); P = lambda v: (at[0] + v[0] * c_ - v[1] * s_, at[1] + v[0] * s_ + v[1] * c_, at[2] + v[2]); lathe((0, 0, 0), [(27, 0), (27, 3), (22, 5), (20, 26), (23, 28)], S('dark'), 'z', 36); ring((0, 0, 3), 'z', 24.6, 12, b=1.2); G(N + 'Foot', at, yaw); lathe((0, 0, 28), [(21, 0), (22, 1), (22, 13), (18, 17)], S(O), 'z', 36); ring((0, 0, 45), 'z', 15.6, 10, b=.7)
    sh = Vector((8, 0, 62)); e = Vector((el[0], 0, el[1])); w = Vector((wr[0], 0, wr[1])); [plate([(-12, 42), (20, 42), (19, 66), (13, 74), (2, 74), (-5, 62)], s * 13 - 3, s * 13 + 3, S(O)) for s in (-1, 1)]; soft(box((-9, 0, 54), (18, 24, 22), S(O)), 2., 2); tag((0, -16.4, 58), -pi / 2, 9, 5); hose([(-18, -8, 30), (-27, -9, 44), (-28, -9, 56)], 1.9, 'black', 9, False); G(N + 'Turret', P((0, 0, 28)), yaw, N + 'Foot')
    for M, c, r, h in (('Arm', sh, 11, 17), ('Fore', e, 9.4, 14)): lathe(c - Vector((0, h, 0)), [(r - 1.6, 0), (r, 1), (r, 2 * h - 1), (r - 1.6, 2 * h)], S(O), 'y', 30); [lathe(c + Vector((0, s * h, 0)), [(r - 3, 0), (r - 3, 1.6 * s), (r - 5, 2.4 * s)][::s], S('dark'), 'y', 24) for s in (-1, 1)]; [ring(c + Vector((0, s * (h + 1.4), 0)), 'y', r - 4.2, 8, b=.55, s=s) for s in (-1, 1)]; G(N + M, P(c), yaw, N + ('Turret' if M == 'Arm' else 'Arm'))
    o8 = lambda a, b, k=.35: [(-a, -b * k), (-a * k, -b), (a * k, -b), (a, -b * k), (a, b * k), (a * k, b), (-a * k, b), (-a, b * k)]; strut(sh.lerp(e, .06), sh.lerp(e, .94), o8(9, 9.6, .6), S(O), (1, 0, 0)); [strut(sh.lerp(e, .22) + Vector((0, s * 9.2, 0)), sh.lerp(e, .78) + Vector((0, s * 9.2, 0)), sq(1.2, 10), S(O), (1, 0, 0)) for s in (-1, 1)]; d = (w - e).normalized()
    tube([sh + Vector((-15, 11, -6)), e + Vector((-12, 11, -22))], 3.6, S('dark'), 14); hose([(-28, -9, 56), (-22, -10, 88), tuple(e + Vector((-20, -9, 4)))], 1.9, 'black', 9, False); lathe((-22, -10, 86.4), [(3.2, 0), (3.2, 3.2)], S('cast'), 'z', 10); G(N + 'Arm')
    strut(e - d * 13, e + d * 16, o8(9.4, 10.4, .6), S(O)); [tube([e - d * 13 + Vector((0, s * 5.4, 1)), e - d * 25 + Vector((0, s * 5.4, 1))], 4.4, S('dark'), 16) for s in (-1, 1)]; tube([e + d * 15, w - d * 11], 6.6, S(O), 22); [tube([e + d * k, e + d * (k + 3)], 7.4, S('dark'), 22) for k in (15.4, 44)]; soft(turn(box((0, 0, 0), (22, 15, 15), S(O)), (0, 0, 0), tuple(w)), 2.4, 2); hose([tuple(e + Vector((-20, -9, 4))), tuple(e + Vector((-8, -8, 17))), tuple(e + d * 34 + Vector((0, -6, 11))), tuple(w + Vector((-4, -8, 11)))], 1.9, 'black', 9, False); tube([e + Vector((-12, 11, -24)), e + Vector((-7, 11, -6))], 1.7, S('steel'), 10); G(N + 'Fore')
    lathe(w - Vector((0, 9, 0)), [(5.6, 0), (6.4, .6), (6.4, 17.4), (5.6, 18)], S('dark'), 'y', 22); lathe((w.x, 0, tip + 16), [(4, 0), (6.6, 1), (6.6, 5), (4.6, 6), (4.6, w.z - tip - 20)], S('steel'), 'z', 22); soft(box((w.x, 0, tip + 13), (13, 26, 7), S('alu')), .8); [(soft(box((w.x, s * 8.6, tip + 5), (6, 3.4, 13), S('alu')), .5), box((w.x, s * 6.6, tip + 1.4), (6, .9, 6), S('rubber'))) for s in (-1, 1)]
    G(N + 'Grip', P(w), yaw, N + 'Fore'); set_down(q, at, yaw)
def mesh_(a, b, z0, z1, step=7.): # a guard of welded wire in a frame, from a to b
    a, b = Vector((*a, 0)), Vector((*b, 0)); L = (b - a).length; up = Vector((0, 0, 1)); [strut(a + up * z, b + up * z, sq(3), S(Y)) for z in (z0, z1)]; [strut(p + up * z0, p + up * z1, sq(3), S(Y), (1, .01, 0)) for p in (a, b)]; n = round(L / step); [strut(a.lerp(b, i / n) + up * z0, a.lerp(b, i / n) + up * z1, sq(.7), S('dark'), (1, .01, 0)) for i in range(1, n)]; m = round((z1 - z0) / 14); [strut(a + up * (z0 + (z1 - z0) * i / m), b + up * (z0 + (z1 - z0) * i / m), sq(.7), S('dark')) for i in range(1, m)]
def reel(at, r=33, w=26, mat='copper'): # a drum of wire lying on its axle, turn beside turn
    x, y, z = at; lathe((x - w / 2, y, z), [(r * .82 + (.9 if i % 2 else 0), i * w / 26) for i in range(27)], S(mat), 'x', 40, 1.2); [(lathe((x + s * (w / 2 + 1), y, z), [(5, -1.2), (r, -1.2), (r + .8, 0), (r, 1.2), (5, 1.2)], S('wood' if mat == 'copper' else 'blue'), 'x', 40), [bolt((x + s * (w / 2 + 2.2), y + 12 * cos(a), z + 12 * sin(a)), 'x', S('zinc'), 1.1, s) for a in (.4, 2.5, 4.6)], lathe((x + s * (w / 2 + 2), y, z), [(6, 0), (6, 1.4 * s)][::s], S('cast'), 'x', 18)) for s in (-1, 1)]
@piece('AssemblerBig', 4096)
def f():
    skid(146, 186); gates(Y); out(Y); G('Skid')
    # the line: a frame of channel with rollers, a carriage with what is being put together
    for s in (-1, 1): strut((-112, s * 31, 54), (136, s * 31, 54), [(s * p, k) for p, k in channel(6, 15)][::s], S(K)); [strut((x, s * 31, 23), (x, s * 31, 47), sq(7), S(K), (1, 0, 0)) for x in (-96, -20, 56, 118)]; strut((-112, s * 35, 66), (124, s * 35, 66), sq(2, 6), S('alu')); [bolt((x, s * 34.2, 54), 'y', S('zinc'), .9, s) for x in range(-104, 130, 16)]
    [lathe((x, -28, 57.4), [(1, 0), (1, 1), (4, 1), (4, 55), (1, 55), (1, 56)], S('zinc'), 'y', 16) for x in range(-107, 132, 10)]; box((10, 0, 46), (240, 56, 1.2), S('dark')); motor((36, -44, 40), (-1, 0, 0), 9, 28, 'blue')
    G('Line')
    for i, x in enumerate((-44, 34)): soft(box((x, 0, 63.4), (46, 44, 4), S('alu')), .6); [lathe((x + a * 19, b * 18, 65), [(1.6, 0), (1.6, 6), (.8, 8)], S('steel'), 'z', 10) for a in (-1, 1) for b in (-1, 1)]; G(f'Pallet{i + 1}', (x, 0, 61.4))
    lathe((-54, 0, 73.6), [(8, 0), (9, 1), (9, 26), (8, 27)], S('blue'), 'x', 26); [box((-40.6 , 9.2 * cos(a), 73.6 + 9.2 * sin(a)), (22, 1, 2), S('blue'), (a, 0, 0)) for a in [2 * pi * i / 14 for i in range(14)]]; lathe((-27, 0, 73.6), [(2, 0), (2, 9)], S('steel'), 'x', 12); G('Pallet1'); lathe((34, 0, 65.4), [(17, 0), (17, 3), (15, 4), (15, 9), (17, 10), (17, 13)], S('zinc'), 'z', 30); lathe((34, 0, 69.6), [(16, 0), (16.6, 1), (16, 2), (16.6, 3), (16, 4)], S('copper'), 'z', 30)
    G('Pallet2')
    # what stands behind the line: a bed with doors, the robots on it
    soft(box((6, 92, 38), (232, 62, 31), S('paint')), 1.2); soft(box((6, 92, 54.6), (238, 68, 3), S('dark')), .5); q = len(parts); [(soft(box((.7, y, 0), (1.4, 54, 26), S('paint')), .5), box((1.9, y + 20, 5), (1.4, 8, 2.4), S('black')), [lathe((.8, y - 26.4, z), [(.9, 0), (.9, 4)], S('zinc'), 'z', 8) for z in (-9, 6)]) for y in (-87, -29, 29, 87)]; set_down(q, (6, 61, 37), -pi / 2)
    G('Bench'); robot('A', (-60, 88, 56), -pi / 2 + .18); robot('B', (58, 90, 56), -pi / 2 - .22, (-20, 112), (56, 136), 30.) ; [soft(box((x, 74, 63), (34, 24, 13), S(m)), .6) for x, m in ((-6, 'blue'),)]; [lathe((-18 + i * 6, 66 + j * 6, 69), [(2, 0), (2, 3)], S(('steel', 'copper', 'zinc')[(i + j) % 3]), 'z', 8) for i in range(5) for j in range(3)]
    G('Bench')
    # the frame: posts on shoes, beams with gussets, a roof of sheet over the back half, a duct
    P = [(x, y) for x in (-138, 138) for y in (-178, 178)] + [(0, 178)]
    for x, y in P: s = 1 if y > 0 else -1; strut((x, y, 23), (x, y, 312), hbeam(13, 13, 1.6), S(Y), (1, 0, 0)); box((x, y * .985, 24.4), (26, 24, 2.8), S(Y)); [bolt((x + a * 9.6, y * .985 + b * 8.6, 25.8), 'z', S('zinc'), 1.5) for a in (-1, 1) for b in (-1, 1)]; box((x, y + s * 6.8, 62), (13.6, .5, 60), S('hazard')); [(plate([(x + e * 6, 302), (x + e * 30, 302), (x + e * 6, 276)][::e], y - .8, y + .8, S(Y))) for e in ((1,) if x < 0 else (-1,) if x > 0 else (-1, 1))]
    for y in (-178, 178): strut((-138, y, 309), (138, y, 309), hbeam(12, 16, 1.6), S(Y)); [bolts((x * 124, y + (6.4 if y > 0 else -6.4), 309), 'y', 14, 9, 2, 2, r=1.1, s=1 if y > 0 else -1) for x in (-1, 1)]
    for x in (-138, 0, 138): strut((x, -172, 309), (x, 172, 309), hbeam(12, 16, 1.6), S(Y))
    [strut((s * 138, e * 172, 268), (s * 138, e * 134, 301), sq(7), S(Y), (1, 0, 0)) for s in (-1, 1) for e in (-1, 1)]
    for x in (-1, 1): box((x * 69, -185.4, 291), (126, 1.6, 34), S(K)); [box((x * 69, -186.4, z), (126, 1, 4), S('hazard')) for z in (276, 306)]; bolts((x * 69, -186.4, 291), 'y', 116, 14, 7, 2, r=.9, s=-1)
    sign((-69, -186.6, 291), -pi / 2, 20); tag((69, -186.6, 291), -pi / 2, 30, 16); G('Frame')
    for i in range(46): x0 = -146 + i * 6.4; box((x0 + 3.2, 96, 322 + (1.6 if i % 2 else 0)), (6.6, 172, .9), S(K)); (box((x0, 96, 322.8), (.9, 172, 2.4), S(K)))
    [strut((-140, y, 319), (140, y, 319), channel(5, 5), S('zinc2')) for y in (16, 96, 172)]; [bolt((x, y, 324), 'z', S('zinc'), .9) for x in range(-134, 140, 25) for y in (20, 96, 168)]
    lathe((-134, 60, 338), [(15, 0), (15, 190)], S('zinc2'), 'x', 30); [lathe((x, 60, 338), [(15, 0), (17.6, 0), (17.6, 2.4), (15, 2.4)], S('zinc2'), 'x', 30) for x in (-134, -72, -10, 53)]; lathe((56, 60, 338), [(15, 0), (22, 8), (22, 34), (15, 42)], S('dark'), 'x', 32); lathe((98, 60, 338), [(15, 0), (15, 6), (19, 16), (18, 16), (14, 7)], S('zinc2'), 'x', 30); [box((x, 60, 325), (8, 30, 6), S('dark')) for x in (-100, 0, 77)]
    G('Roof')
    # guards: sheets below, wire above
    for a, b in (((-131, 178), (-7, 178)), ((7, 178), (131, 178))): x, w = (a[0] + b[0]) / 2, b[0] - a[0]; soft(box((x, 178, 66), (w, 3, 84), S(K)), .5); [box((x + k * w / 4, 180, 66), (3, 2, 82), S(K)) for k in (-1, 0, 1)]; bolts((x, 179.6, 66), 'y', w - 8, 76, 5, 3); mesh_(a, b, 111, 214)
    for s in (-1, 1): soft(box((s * 138, 142, 66), (3, 60, 84), S(K)), .5); mesh_((s * 138, 112), (s * 138, 171), 111, 214); mesh_((s * 138, -171), (s * 138, -112), 111, 214); soft(box((s * 138, -142, 66), (3, 60, 84), S(K)), .5); bolts((s * 139.6, -142, 66), 'x', 52, 76, 3, 3, s=s); [strut((s * 138, e * 108, 23), (s * 138, e * 108, 216), sq(7), S(Y), (1, 0, 0)) for e in (-1, 1)]; strut((s * 138, -108, 214), (s * 138, 108, 214), sq(7), S(Y))
    sign((139.8, -142, 84), 0, 22, 'mind'); tag((139.8, -142, 48), 0, 24, 13)
    G('Guard')
    # overhead: two rails, a carriage across them, the head that comes down on the work
    for y in (-52, 30): strut((-131, y, 286), (131, y, 286), hbeam(10, 14, 1.4), S('dark')); strut((-128, y, 294.4), (128, y, 294.4), sq(3, 2.6), S('steel')); [strut((x, y, 294), (x, y, 302), sq(9, 9), S('dark'), (1, 0, 0)) for x in (-131, 0, 131)]
    G('Rails'); c = -2; soft(box((c, -11, 276), (44, 108, 12), S(Y)), 1.4); [lathe((c + a * 15, y + b * 7.4, 283), [(4, 0), (4, 3)], S('steel'), 'y', 16) for a in (-1, 1) for y in (-52, 30) for b in (-1,)]; soft(box((c, -4, 236), (34, 34, 74), S('white')), 2.4, 2); box((c, -21.3, 242), (22, .8, 44), S('dark')); sign((c, -21.9, 254), -pi / 2, 12); tag((c, -21.9, 230), -pi / 2, 12, 8); G('Head', (c, -4, 276)); [lathe((c + s * 11, -4, 128), [(2.6, 0), (2.6, 74)], S('steel'), 'z', 14) for s in (-1, 1)]; lathe((c, -4, 126), [(5, 0), (5, 78)], S('steel'), 'z', 20)
    soft(box((c, -4, 122), (36, 28, 10), S('dark')), 1.); lathe((c, -4, 90), [(2, 0), (4.4, 3), (4.4, 14), (7, 16), (7, 28)], S('cast'), 'z', 20); G('Ram', (c, -4, 204), 0., 'Head'); motor((c + 24, -4, 244), (0, 0, 1), 8, 30, 'blue'); hose([(c + 10, 14, 268), (c + 30, 22, 262), (c + 52, 26, 272), (c + 74, 28, 278)], 2.2); G('Head'); [hose([(c - 14 + i * 5, 14, 210), (c - 16 + i * 5, 22, 176), (c - 12 + i * 5, 14, 128)], 1.1, ('black', 'red', 'blue')[i]) for i in range(3)]
    G('Ram')
    for y in (-96, 60): soft(box((0, y, 296), (232, 15, 6), S('white')), .8); [box((x, y, 292.7), (106, 10, .5), lit('Tube')) for x in (-57, 57)]
    [strut((-134, y + s * 9, 298), (134, y + s * 9, 298), sq(.9, 6), S('zinc')) for y in (128,) for s in (-1, 1)]; [box((x, 128, 295.4), (2, 18, .8), S('zinc')) for x in range(-130, 131, 13)]; [tube([(-134, 122 + 3 * k, 297), (-40, 122.6 + 3 * k, 297.6), (50, 121.6 + 3 * k, 297), (134, 122 + 3 * k, 297.4)], 1.3, S(('black', 'red', 'black', 'blue', 'black')[k]), 7) for k in range(5)]; [hose([(x, 124, 296), (x - 4, 122, 262), (x - 6, 116, 180), (x - 6, 104, 112), (x, 101, 88)], 1.9, ends=False) for x in (-66, 62)]
    G('Cables')
    # wire on its reels behind the robots, led over a wheel to the line
    for x in (-124, -62, 0, 62, 124): strut((x, 146, 23), (x, 146, 206), sq(6), S('dark'), (1, 0, 0))
    for z in (92, 168): lathe((-128, 146, z), [(2.2, 0), (2.2, 256)], S('steel'), 'x', 14); G('Rack'); [(reel((x, 146, z), 32, 34, m), G(f'Reel{i + 1 + 4 * (z > 100)}', (x, 146, z))) for i, (x, m) in enumerate(zip((-93, -31, 31, 93), ('copper', 'zinc', 'copper', 'black') if z < 100 else ('zinc', 'copper', 'copper', 'zinc')))]
    # before it: bowls that shake the parts into order, bins, the desk, light gates at the open side
    for x in (-14, 56): soft(box((x, -92, 40), (44, 44, 34), S('paint')), 1.2); lathe((x, -92, 57), [(12, 0), (12, 4), (18, 6), (27, 15), (28, 27), (29.4, 27), (29.4, 28.6), (26.6, 28.6), (25.6, 16), (14, 9), (.5, 11)], S('alu'), 'z', 40); [lathe((x + 17 * cos(t) * k, -92 + 17 * sin(t) * k, 70), [(1.8, 0), (1.8, 2), (.8, 2), (.8, 5)], S(('steel', 'copper', 'zinc')[i % 3]), 'z', 8) for i, (t, k) in enumerate([(random.uniform(0, 6.28), random.uniform(.2, 1.1)) for _ in range(26)])]; strut((x + 10, -66, 80), (x + 10, -34, 72), channel(9, 5, .6), S('alu')); tag((x, -114.4, 46), -pi / 2, 12, 7); [lathe((x + a * 18, -92 + b * 18, 22), [(3, 0), (3, 3)], S('rubber'), 'z', 10) for a in (-1, 1) for b in (-1, 1)]
    for k, z in enumerate((40, 68, 96)): soft(box((112, -148, z), (44, 34, 1.6), S('zinc2')), .3); [(soft(box((100 + 24 * i, -150, z + 7), (21, 30, 12), S(('blue', 'red', 'yellow')[(i + k) % 3])), .6), box((100 + 24 * i, -150, z + 13.1), (18, 26, .4), S('ink')), [lathe((94 + 24 * i + 6 * a, -158 + 8 * b, z + 12), [(2, 0), (2, 3)], S(('steel', 'copper', 'zinc')[(a + b + k) % 3]), 'z', 8) for a in range(3) for b in range(3)]) for i in (0, 1)]
    [strut((x, y, 23), (x, y, 120), sq(4), S('zinc2'), (1, 0, 0)) for x in (89, 135) for y in (-133, -165)]
    cabinet((-104, -152, 23), -pi / 2, 60, 34, 100, 'paint', False); q = len(parts); soft(box((0, 0, 0), (10, 62, 40), S('dark')), 1.4); box((5.2, 0, 4), (.4, 50, 26), panel(3)); [lathe((5, -22 + i * 8.6, -14), [(2, 0), (2, 1), (1.4, 1.8)], S(('green', 'red', 'yellow', 'zinc', 'zinc', 'black')[i]), 'x', 12) for i in range(6)]; [o.data.transform(Matrix.Rotation(-.34, 4, 'Y')) for o in parts[q:]]; set_down(q, (-104, -152, 146), -pi / 2); box((-104, -148, 126), (30, 16, 10), S('dark')); stop((-68, -172, 100), -pi / 2); strut((-68, -168, 23), (-68, -168, 98), sq(5), S(Y), (1, 0, 0)); plugpost()
    for x in (-34, 86): soft(box((x, -178, 80), (9, 9, 114), S(Y)), 1.); box((x + (4.7 if x < 0 else -4.7), -178, 82), (.6, 4, 92), S('ink')); [box((x + (5 if x < 0 else -5), -178, z), (.4, 1.6, 1.6), lit('LedGreen' if z < 130 else 'LedAmber')) for z in (48, 126, 132)]; box((x, -178, 24.4), (18, 14, 2), S(Y))
    tower_light((138, -178, 317.4)); beacon((-138, -178, 317.4), 3.4); lathe((66, -168, 24), [(8, 0), (8, 40), (5, 47), (2, 48), (2, 53)], S('red'), 'z', 18); G('Front')
# ---- the press: no longer along the line than the small one, so that it takes its place; four columns, a ram of a ton or two between them, its oil and its pumps behind
@piece('PressBig', 4096)
def f():
    K, N = 'green', 'cast'; W = 152
    # the base: runners, a deck, a footing
    for s in (-1, 1): strut((-66, s * (W - 9), 11), (66, s * (W - 9), 11), hbeam(16, 22, 1.8), S('dark')); [box((x, s * (W - .6), 11), (1.6, 6, 18), S('dark')) for x in (-40, 0, 40)]; [box((x, s * (W - 1.2), 17), (34, .5, 8), S('hazard')) for x in (-20, 20)]; [plate([(x - 8, 13), (x + 8, 13), (x + 5, 32), (x - 5, 32)], s * (W - 1.6), s * (W + .2), S('yellow2')) for x in (-55, 55)]; [lathe((x, s * (W - 2.2), 26), [(3, 0), (3, 2.8 * s)][::s], S('ink'), 'y', 14) for x in (-55, 55)]
    [strut((x, -W + 16, 12), (x, W - 16, 12), hbeam(12, 18, 1.4), S('dark')) for x in (-60, 0, 60)]; [box((x, y, 22.6), (65.4, 71, 1.2), S('zinc2' if (i + j) % 2 else 'dark')) for i, x in enumerate((-33, 33)) for j, y in enumerate((-108, -36, 36, 108))]
    [box((s * 60, 0, -13), (6, 2 * W - 12, 26), S('concrete')) for s in (-1, 1)]; [box((0, s * (W - 9), -13), (126, 6, 26), S('concrete')) for s in (-1, 1)]; G('Skid')
    # the bed under the line, ribbed; the bolster with its slots, the lower die
    soft(box((0, 0, 40), (92, 168, 34), S(K)), 1.8, 2); [box((x, s * 85.4, 40), (3, 3, 32), S(K)) for x in (-42, -14, 14, 42) for s in (-1, 1)]; [box((s * 46.6, y, 40), (1.6, 4, 30), S(K)) for s in (-1, 1) for y in (-78, -48, 48, 78)]; box((0, 0, 24.4), (100, 176, 3), S(K)); [bolts((0, s * 86.6, 26), 'z', 92, 0, 6, 1, r=1.3) for s in (-1, 1)]; box((0, -87.2, 40), (24, .5, 10), S('hazard')); tag((-28, -86.8, 42), -pi / 2, 18, 10)
    for s in (-1, 1): soft(box((0, s * 45, 58), (92, 34, 5), S('steel')), .5); [box((0, s * y, 60.7), (92, 2, .5), S('ink')) for y in (36, 46, 56)]
    box((0, 0, 60.4), (92, 50, .9), S('rubber')); [lathe((x, -25, 57.4), [(2.4, 0), (2.4, 50)], S('zinc'), 'y', 12) for x in (-40, -30, 30, 40)]; soft(box((0, 0, 61.6), (46, 54, 5), S('steel')), .6); soft(box((0, 0, 65), (34, 38, 3), S('steel')), 1.2, 2); [lathe((x * 19, y * 23, 63), [(2, 0), (2, 15), (1.2, 16.4)], S('zinc'), 'z', 14) for x in (-1, 1) for y in (-1, 1)]; G('Bed')
    # thick columns, bright where the ram runs; nuts as big as a head
    for x in (-1, 1):
        for y in (-1, 1):
            c = (x * 37, y * 66); lathe((*c, 56), [(9.4, 0), (9.4, 262), (8.6, 263)], S('steel'), 'z', 36); [lathe((*c, z), [(14.6, 0), (15.6, 1), (15.6, 9), (14.6, 10)], S(N), 'z', 6, .4) for z in (57.6, 232, 302)]; lathe((*c, 67.6), [(12.4, 0), (12.4, 6), (10, 8)], S(N), 'z', 28); lathe((*c, 75.6), [(10.4, 0), (10.4, 16)], S('hazard'), 'z', 28)
    G('Columns')
    # the crown: a box of thick plate, ribs, hooks, the main cylinder on top and two that draw the ram up again
    soft(box((0, 0, 272), (98, 170, 58), S(K)), 2.6, 2); [soft(box((s * 49.4, 0, 272), (1.8, 172, 46), S(K)), .4) for s in (-1, 1)]; [soft(box((x, s * 86.2, 272), (4, 4, 54), S(K)), .5) for x in (-46, -16, 16, 46) for s in (-1, 1)]; box((0, 0, 243.6), (104, 176, 3.4), S(K)); box((0, 0, 301), (104, 176, 2.4), S(K))
    [box((0, s * 88.6, 247), (102, .7, 7), S('hazard')) for s in (-1, 1)]; [box((s * 52.6, 0, 247), (.7, 172, 7), S('hazard')) for s in (-1, 1)]; sign((-31, -88.6, 276), -pi / 2, 20, 'mind'); tag((31, -86.6, 276), -pi / 2, 24, 14); [bolts((x, -88.4, 272), 'y', 0, 40, 1, 4, r=1., s=-1) for x in (-46, -16, 16, 46)]
    [tube(arc((x * 40, y * 30 - 7, 301), (x * 40, y * 30, 322), (x * 40, y * 30 + 7, 301), 10), 1.8, S('dark'), 8) for x in (-1, 1) for y in (-1, 1)]
    lathe((0, 0, 302), [(31, 0), (31, 5), (25, 5), (25, 40), (28, 40), (28, 47), (20, 49), (.5, 49)], S('dark'), 'z', 44); ring((0, 0, 307), 'z', 28, 16, b=1.5); ring((0, 0, 349), 'z', 24.4, 14, b=1.2); lathe((0, 0, 351), [(6, 0), (6, 5), (3.4, 6), (3.4, 8)], S(N), 'z', 16)
    for s in (-1, 1): lathe((0, s * 54, 302), [(12, 0), (12, 3), (8.6, 3), (8.6, 34), (10, 34), (10, 38), (.5, 39)], S('dark'), 'z', 28); ring((0, s * 54, 305), 'z', 10.4, 8, b=.9)
    lathe((0, 0, 232), [(27, 0), (27, 11)], S(N), 'z', 36); ring((0, 0, 232), 'z', 23, 12, b=1.2, s=-1); [lathe((0, s * 54, 236), [(11, 0), (11, 7)], S(N), 'z', 24) for s in (-1, 1)]; [lathe((s * 24, -62, 239.4), [(4.4, 0), (4.4, 2)], lit('Tube'), 'z', 18) for s in (-1, 1)]; G('Crown')
    # the ram, up: its slab and guides, rods, the upper die. It comes down by 52
    z = 162; soft(box((0, 0, z), (92, 164, 34), S(K)), 2.4, 2); [soft(box((x, s * 83.4, z), (4, 4, 30), S(K)), .5) for x in (-20, 0, 20) for s in (-1, 1)]; box((0, -85.8, z - 9), (88, .7, 11), S('hazard')); box((0, 0, z + 18), (70, 110, 3), S(K))
    for x in (-1, 1):
        for y in (-1, 1): lathe((x * 37, y * 66, z - 24), [(12, 0), (14.4, 1), (14.4, 6), (13, 7), (13, 41), (14.4, 42), (14.4, 47), (11, 49)], S(N), 'z', 32); ring((x * 37, y * 66, z + 23), 'z', 13, 8, b=.7)
    lathe((0, 0, z + 19), [(24, 0), (24, 5), (15.6, 7), (15.6, 122)], S('steel'), 'z', 40); ring((0, 0, z + 24), 'z', 20.4, 12, b=1.3); [lathe((0, s * 54, z + 19), [(9, 0), (9, 4), (5, 5), (5, 122)], S('steel'), 'z', 22) for s in (-1, 1)]
    soft(box((0, 0, z - 20), (72, 84, 7), S('steel')), .6); soft(box((0, 0, z - 28), (48, 56, 10), S('steel')), .8); soft(box((0, 0, z - 34.6), (34, 38, 4), S('steel')), 1.2, 2); [bolts((0, 0, z - 23.4), 'z', 62, 74, 3, 3, r=1.5, s=-1)]; [lathe((x * 19, y * 23, z - 36), [(3.6, 0), (3.6, 4)], S('copper'), 'z', 16) for x in (-1, 1) for y in (-1, 1)]; [strut((s * 47, -40, z - 8), (s * 47, -40, z + 14), sq(2, 5), S('yellow')) for s in (-1, 1)]; G('Ram', (0, 0, z))
    # what it works on: a flat plate at the way in, a pan with ribs at the way out; arms that hand them on
    soft(box((-33, 0, 63), (19, 38, 1.2), S('alu')), .3); G('Plate', (-33, 0, 62.4)); soft(box((33, 0, 65), (19, 38, 4.6), S('alu')), 1.6, 2); [soft(box((33, y, 67.8), (13, 5, 1.8), S('alu')), .7) for y in (-12, 0, 12)]; [lathe((33 + x * 7.4, y * 17, 67.2), [(1.3, 0), (1.3, .5)], S('ink'), 'z', 10) for x in (-1, 1) for y in (-1, 1)]; G('Part', (33, 0, 62.7))
    for s in (-1, 1): strut((-44, s * 30.6, 66), (44, s * 30.6, 66), sq(3.4, 5), S('yellow')); [soft(box((x, s * 26, 66), (5, 8, 3), S('alu')), .4) for x in (-40, -26, 26, 40)]
    G('Transfer', (0, 0, 66)); mouth(-1, 0, K, 40); mouth(1, 0, K, 40); box((-69, 0, 109.4), (2, 34, 2.4), lit('LedGreen')); box((69, 0, 109.4), (2, 34, 2.4), lit('LedAmber')); G('Mouths')
    # the guard in front, drawn up so that one sees the work; the curtain of light keeps hands out
    for s in (-1, 1): strut((s * 50, -96, 23), (s * 50, -96, 238), channel(5, 6, 1.), S(K), (1, 0, 0)); box((s * 50, -96, 24.4), (16, 16, 2.4), S(K)); strut((s * 50, -96, 236), (s * 50, -87, 246), sq(5), S(K), (1, 0, 0)); box((s * 45.6, -98, 96), (1, 3, 70), S('ink')); [box((s * 45, -98, zz), (.4, 1.6, 1.6), lit('LedGreen')) for zz in (64, 128)]
    strut((-50, -96, 236), (50, -96, 236), sq(5, 6), S(K)); G('GuardFrame'); q = len(parts)
    [strut((-45, 0, zz), (45, 0, zz), sq(3), S('yellow2')) for zz in (-24, 24)]; [strut((s * 45, 0, -24), (s * 45, 0, 24), sq(3), S('yellow2'), (1, .01, 0)) for s in (-1, 1)]; [strut((x, 0, -24), (x, 0, 24), sq(.7), S('dark'), (1, .01, 0)) for x in range(-39, 45, 6)]; [strut((-45, 0, zz), (45, 0, zz), sq(.7), S('dark')) for zz in (-16, -8, 0, 8, 16)]; soft(box((0, -2.4, -20), (30, 2, 4), S('black')), .8); set_down(q, (0, -96, 208)); G('Guard', (0, -96, 208))
    # behind: a tank of oil, two pumps, bottles of pressure, a block of valves, a cooler; pipes up the back to the cylinders
    soft(box((0, 124, 56), (112, 46, 66), S(K)), 1.6); box((0, 124, 90), (118, 52, 2.4), S(K)); [bolts((0, 124 + s * 23, 91.2), 'z', 106, 0, 8, 1, r=.8) for s in (-1, 1)]; [lathe((s * 30, 147, 54), [(14, 0), (14, 2), (12, 3)], S(K), 'y', 26) for s in (-1, 1)]; [ring((s * 30, 149, 54), 'y', 12.6, 10, b=.8) for s in (-1, 1)]; box((0, 147.4, 62), (4, 1, 34), lit('Level')); lathe((46, 136, 91), [(5, 0), (5, 3), (3.4, 4), (3.4, 7)], S('black'), 'z', 18)
    for s in (-1, 1): motor((s * 30, 118, 118), (0, 0, 1), 13, 46, 'blue'); lathe((s * 30, 118, 91), [(15, 0), (15, 4), (10, 5), (10, 23), (15, 24), (15, 27)], S(N), 'z', 26); ring((s * 30, 118, 95), 'z', 12.6, 8, b=.9)
    for i in range(3): x = -20 + i * 20; lathe((x, 140, 92), [(3, 0), (7, 5), (8, 10), (8, 84), (6, 91), (3, 94), (3, 99)], S('red' if i == 1 else 'blue'), 'z', 24)
    [box((0, 140, zz), (62, 19, 2.4), S('zinc')) for zz in (116, 160)]; soft(box((0, 96, 190), (54, 18, 30), S('alu')), .8); [(lathe((-18 + i * 12, 105, 196), [(4, 0), (4, 12), (3, 13)], S('dark'), 'y', 16), lathe((-18 + i * 12, 105, 182), [(2.6, 0), (2.6, 3)], S('zinc'), 'y', 6)) for i in range(4)]; box((0, 91, 172), (60, 8, 4), S(K)); gauge((-18, 96, 210), pi / 2, 5); gauge((18, 96, 210), pi / 2, 5)
    pipe([(-30, 106, 96), (-40, 100, 96), (-40, 100, 184), (-27, 96, 184)], 2.6, 'zinc', 7, 12); pipe([(30, 106, 96), (40, 100, 96), (40, 100, 184), (27, 96, 184)], 2.6, 'zinc', 7, 12); pipe([(-10, 96, 204), (-10, 96, 330), (-10, 24, 330)], 4.4, 'zinc', 14, 16); pipe([(12, 96, 204), (12, 96, 318), (12, 62, 318)], 2.6, 'zinc', 9, 12); G('Pumps')
    [hose([(x, 92, 180), (x, 96, 150), (x * 1.1, 92, 128), (x, 86, 142), (x, 80, z)], 2., 'black', 9) for x in (-24, -16, 16, 24)]; hose([(22, 0, 336), (40, -20, 344), (44, -50, 330), (12, -56, 326)], 2.4, 'black', 9); G('Hoses')
    # in front: a low desk, so that one sees over it to the work, dies in their rack; where the player's wire comes in
    cabinet((30, -128, 23), -pi / 2, 62, 30, 40, 'paint', False); q = len(parts); soft(box((0, 0, 0), (7, 60, 30), S('dark')), 1.2); box((3.7, 6, 2), (.4, 40, 21), panel(1)); [lathe((3.5, -21, 9 - i * 7), [(2.4, 0), (2.4, 1), (1.8, 2)], S(('green', 'red', 'yellow')[i]), 'x', 14) for i in range(3)]; [o.data.transform(Matrix.Rotation(-.62, 4, 'Y')) for o in parts[q:]]; set_down(q, (30, -127, 76), -pi / 2)
    stop((10, -143.4, 50), -pi / 2)
    soft(box((0, 60, 94), (54, 1.6, 54), S('white')), .5); [bolts((0, 59, 94), 'y', 46, 46, 3, 3, r=.8, s=-1)]; soft(box((0, 57, 118), (52, 7, 6), S('white')), .8); box((0, 53.2, 118), (47, .5, 4), lit('Tube')) # a pale splash screen and a light behind the dies: the work stands out before it
    strut((-54, -140, 23), (-54, -140, 52), sq(8), S('yellow2'), (1, 0, 0)); box((-54, -140, 24), (18, 14, 2), S('yellow2')); soft(box((-54, -140, 65), (24, 14, 30), S('paint')), .8); bolts((-54, -147.1, 65), 'y', 19, 25, 2, 2, r=.7, s=-1); hose([(-54, -133, 58), (-54, -124, 48), (-48, -118, 36), (-40, -116, 24)], 1.8)
    [soft(box((-30, -112, 26 + i * 9), (28 - 3 * i, 20 - i, 8), S('steel')), .7) for i in range(2)]; G('Front')
    # on top: a rail, the lamp, a ladder up the back corner
    rail([(-50, 84), (-50, -84), (50, -84), (50, 84)], 302, h=52, mat='yellow2'); lamp((50, -84, 362), -pi / 2 + .3, .8); rod((50, -84, 352), (50, -84, 358), 1.6, 'zinc'); tower_light((-50, -84, 354)); beacon((-50, 84, 355), 3.); ladder(58, 108, 92, 350, 0, 'yellow2'); G('Top')
def go(): # as works.go, and taken apart for the film
    for name, (make, size) in pieces.items():
        if works.only and name not in works.only: continue
        GROUPS.clear(); works.random.seed(sum(map(ord, name))); make(); o = one(name, works.OUT / 'sheets', size); o.hide_set(False)
        if os.environ.get('WW_FILM'): film(o, Path(os.environ['WW_FILM']) / f'Film_{name}.glb')
        if name == 'PressBig': # the ram moves in the game: a model of its own that wears the press's sheet, as the wheel of the miner does (bigdrill.py)
            k, at = GROUPS['Ram'][:2]; ram = o.copy(); ram.data = o.data.copy(); ram.name = ram.data.name = 'GX_PressRam'; bpy.context.scene.collection.objects.link(ram); ram.hide_set(False)
            for c, keep in ((o, False), (ram, True)): b = bmesh.new(); b.from_mesh(c.data); L = b.faces.layers.int['body']; bmesh.ops.delete(b, geom=[f for f in b.faces if (f[L] == k) != keep], context='FACES'); b.to_mesh(c.data); b.free(); c.data.attributes.remove(c.data.attributes['body'])
            ram.data.transform(Matrix.Translation(Vector(at) * -.01)); bpy.ops.object.select_all(action='DESELECT'); ram.select_set(True); bpy.ops.export_scene.gltf(filepath=str(works.OUT / 'GX_PressRam.glb'), export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_image_format='NONE'); print('RAM', len(ram.data.polygons), [m.name for m in ram.data.materials]); bpy.data.objects.remove(ram)
        else: o.data.attributes.remove(o.data.attributes['body'])
        if name != 'SmelterInside': send([o], works.OUT / f'GX_{name}.glb')
        bpy.data.objects.remove(o)
if __name__ == '__main__': go()
