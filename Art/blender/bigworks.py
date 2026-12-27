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
from bigdrill import rail, grate, lamp, rod, flangebolts, service, HEADS, FACE, strip, title, round_on
import works, steel
pieces.clear(); Y, K = 'yellow2', 'blue2'

# what each machine leaves on itself (steel.MARKS). Every spot has its cause: where it burns, where it is greased, where one steps or takes hold
USED = dict(
    FuelGenBig=[('soot', (296, 58, 452), (44, 44, 60), 1.), ('heat', (296, 58, 372), (60, 60, 90), .9), ('oil', (146, 40, 32), (70, 34, 26), .95), ('rub', (0, -150, 24), (70, 40, 14), .8), ('rub', (120, -150, 128), (150, 30, 12), .7)],
    CoalGenBig=[('soot', (-94, -84, 232), (46, 90, 64), .75), ('soot', (-94, -84, 222), (20, 90, 58), 1.), ('soot', (-94, -84, 138), (50, 90, 26), 1.), ('heat', (-94, -76, 160), (40, 26, 44), .8), ('soot', (-20, 136, 805), (60, 60, 90), 1.), ('soot', (-191, -130, 40), (58, 48, 40), .85), ('oil', (150, -20, 34), (60, 40, 24), .8), ('dust', (-94, 60, 420), (190, 160, 90), .7), ('rub', (-94, -150, 24), (60, 46, 14), .9), ('scrape', (-94, -96, 78), (44, 40, 14), 1.), ('scrape', (-94, -96, 150), (44, 40, 9), 1.)],
    FusionBig=[('rub', (0, -190, 24), (90, 46, 14), .7), ('heat', (0, 0, 250), (120, 120, 60), .5), ('oil', (-150, 60, 30), (44, 40, 22), .6)],
    BioGenBig=[('chips', (-352, -118, 30), (110, 90, 60), .95), ('chips', (-300, -60, 24), (90, 70, 14), .7), ('soot', (366, 120, 440), (48, 48, 80), 1.), ('heat', (366, 120, 350), (50, 50, 90), .9), ('oil', (162, 26, 32), (66, 34, 24), .95), ('rub', (100, -270, 26), (80, 40, 14), .8)],
    BatteryBig=[('rub', (-20, -92, 24), (60, 26, 14), .6), ('dust', (0, 0, 230), (150, 80, 20), .6)],
    BatterySBig=[('rub', (0, -118, 24), (80, 30, 14), .6), ('soot', (-26, 52, 400), (24, 24, 40), .8), ('heat', (-26, 52, 330), (26, 26, 60), .8), ('dust', (0, 0, 266), (250, 100, 20), .6)],
    PressNew=[('oil', (0, 0, 60), (60, 44, 16), .8), ('rub', (0, -44, 62), (76, 18, 14), 1.), ('oil', (0, 90, 26), (70, 40, 20), .7)],
    SmelterBig=[('slag', (0, -116, 58), (46, 40, 40), .9), ('soot', (0, -116, 196), (60, 90, 58), 1.), ('scrape', (0, -140, 84), (46, 40, 14), 1.), ('slag', (100, 0, 52), (56, 34, 32), .95), ('heat', (0, 0, 120), (100, 100, 60), .45), ('soot', (0, 0, 175), (90, 90, 34), .6), ('slag', (20, -136, 24), (100, 60, 14), 1.), ('rub', (-66, -176, 24), (60, 24, 12), .8), ('oil', (8, 165, 30), (60, 30, 12), .6)],
    AssemblerBig=[('oil', (-60, 88, 56), (24, 24, 8), .8), ('oil', (58, 90, 56), (24, 24, 8), .8), ('rub', (26, -160, 24), (86, 40, 8), .9), ('rub', (0, -31, 62), (130, 8, 12), .8)],
    PressBig=[('oil', (0, 0, 60), (60, 44, 16), .8)],
    SynthBig=[('oil', (-20, -120, 25), (60, 34, 12), .5), ('rub', (30, -150, 24), (80, 42, 10), .8), ('dust', (0, 60, 304), (130, 140, 24), .6)],
    ServerBig=[('dust', (0, 12, 216), (150, 116, 14), .8), ('rub', (30, -140, 24), (100, 44, 10), .8)],
    RefineryBig=[('soot', (35, -124, 135), (48, 22, 82), .9), ('heat', (35, -122, 120), (52, 24, 74), .6), ('soot', (122, 168, 700), (34, 34, 70), 1.), ('heat', (122, 168, 620), (34, 34, 100), .9), ('oil', (-78, -96, 38), (64, 34, 22), .95), ('rub', (60, -160, 24), (84, 32, 8), .9), ('rub', (-109, -96, 128), (18, 26, 18), .8)],
    OilRigBig=[('oil', (116, 0, 34), (56, 46, 40), 1.), ('oil', (-84, 0, 48), (64, 52, 34), .9), ('oil', (-84, 0, 74), (52, 46, 16), .7), ('rub', (74, -140, 24), (70, 30, 8), .8), ('rub', (52, 0, 250), (30, 20, 230), .8)],
    PumpBig=[('oil', (-46, -22, 60), (34, 34, 14), .85), ('rub', (104, 40, 24), (50, 40, 9), .8), ('rub', (-20, -138, 24), (130, 16, 8), .8)],
    TankBig=[('dust', (6, 16, 366), (110, 110, 46), .9), ('rub', (-96, -140, 24), (54, 20, 8), .9), ('oil', (110, -132, 24), (30, 20, 8), .6)],
    WindmillBig=[('oil', (108, -20, 24), (40, 40, 12), .5), ('rub', (108, -140, 24), (46, 30, 12), .8)],
    BoosterBig=[('oil', (0, 46, 53), (34, 30, 22), .95), ('rub', (-106, -130, 24), (50, 34, 8), .9)],
    ForesterBig=[('chips', (72, 0, 26), (84, 62, 16), 1.), ('chips', (72, 6, 62), (76, 40, 16), .85), ('chips', (72, -56, 24), (80, 40, 9), .7), ('rub', (-106, -168, 24), (52, 24, 9), .9), ('oil', (72, 10, 90), (26, 18, 20), .5)],
    DronePortBig=[('dust', (0, 0, 331), (330, 330, 12), .55), ('rub', (60, 150, 330), (46, 46, 14), 1.), ('rub', (0, 0, 331), (110, 90, 8), .7), ('rub', (66, -140, 20), (90, 26, 12), 1.)],
    DroneBig=[('rub', (0, 0, 4), (60, 46, 6), .9)],
    SplitterBig=[('oil', (0, 0, 251), (40, 40, 12), .6), ('rub', (0, 0, 92), (70, 70, 10), .6), ('scrape', (0, -62, 58), (60, 12, 7), .7), ('scrape', (62, 0, 58), (12, 60, 7), .7), ('scrape', (0, 62, 58), (60, 12, 7), .7), ('scrape', (-62, 0, 58), (12, 60, 7), .7)], MergerBig=[('oil', (44, 0, 120), (24, 50, 14), .6), ('rub', (0, 0, 96), (70, 70, 12), .6)], SorterBig=[('dust', (0, 0, 230), (70, 70, 8), .7), ('rub', (0, 0, 92), (70, 70, 10), .6)])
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
def skid(X, W, kind='beam'): # what a machine stands on: each kind of works has its own, all in the same outline, their deck at 23
    # its footing, for ground that is not quite level
    [box((s * (X - 7), 0, -13), (6, 2 * W - 12, 26), S('concrete')) for s in (-1, 1)]; [box((0, s * (W - 9), -13), (2 * X - 14, 6, 26), S('concrete')) for s in (-1, 1)]
    runner = lambda w=16, h=22, z=11, mat='dark': [strut((-X, s * (W - 1 - w / 2), z), (X, s * (W - 1 - w / 2), z), hbeam(w, h, 1.8), S(mat)) for s in (-1, 1)]
    ribs = lambda step, w=1.6, z=11, h=18: [box((-X + step * (i + .5), s * (W - 3.4), z), (w, 5, h), S('dark')) for i in range(round(2 * X / step)) for s in (-1, 1)]
    cross = lambda xs: [strut((x, -W + 16, 12), (x, W - 16, 12), hbeam(12, 18, 1.4), S('dark')) for x in xs]
    def deck(cols, rows, mats, w=6): # plates with their seams; cols and rows: the share each one takes
        a = -X; A, B = sum(cols), sum(rows)
        for i, c in enumerate(cols):
            c = c * 2 * X / A; b = -W + w / 2
            for k, r in enumerate(rows): r = r * (2 * W - w) / B; box((a + c / 2, b + r / 2, 22.6), (c - .8, r - .8, 1.2), S(mats[(i * len(rows) + k) % len(mats)])); b += r
            a += c
    lug = lambda x, s, mat='dark': (plate([(x - 9, 13), (x + 9, 13), (x + 6, 34), (x - 6, 34)], s * (W - 1.6), s * (W + .2), S(mat)), lathe((x, s * (W - 2.2), 27), [(3.4, 0), (3.4, 2.8 * s)][::s], S('ink'), 'y', 14))
    ends, E = (-X + 22, X - 22), 1
    if kind == 'slab': # the furnace: poured concrete with a steel angle round its edge, chequered plate where one walks. Nothing here would be lifted away again
        box((0, 0, 10.6), (2 * X - 2, 2 * W - 2, 20.8), S('slab')); [strut((-X, s * W, 22), (X, s * W, 22), [(-s * a, -b) for a, b in angle(9, 1.2)][::s], S('dark')) for s in (-1, 1)]; [strut((s * X, -W + 1.4, 22), (s * X, W - 1.4, 22), [(s * a, -b) for a, b in angle(9, 1.2)][::-s], S('dark')) for s in (-1, 1)]
        [(soft(box((x, s * (W - .8), 8), (15, .9, 11), S('dark')), .3), [bolt((x + a * 4.6, s * (W - .3), 8), 'y', S('zinc'), 1.1, s * .5) for a in (-1, 1)]) for x in (-X + 38, -8, X - 46) for s in (-1, 1)]; [box((x, s * (W - 1), 10), (1., .5, 19), S('ink')) for x in (-X / 2 + 8, X / 2 - 14) for s in (-1, 1)]   # anchors, and the joints that keep it from cracking where it likes
        deck((1, 1.5, 1), (1, 1.6, 1), ('zinc2', 'zinc2', 'dark', 'dark', 'slab', 'dark', 'zinc2'), 20); return
    if kind == 'box': # the assembling cell: closed box beams with long holes, on rubber feet, a thin yellow edge where people pass
        for s in (-1, 1):
            soft(box((0, s * (W - 8), 13.4), (2 * X, 14, 17), S('blue2')), .8); n = 7
            for i in range(n): x = -X + (i + .5) * 2 * X / n; soft(box((x, s * (W - .95), 13), (24, .5, 7.4), S('dark')), .2); soft(box((x, s * (W - .75), 13), (20, .5, 4.4), S('ink')), .2)
            [lathe((x, s * (W - 11), 0), [(9, 0), (9, 2), (7, 3), (7, 5)], S('rubber'), 'z', 20) for x in (-X + 12, -X / 3, X / 3, X - 12)]; box((0, s * (W - .55), 20.6), (2 * X - 60, .5, 1.6), S(Y))
        cross((-X + 6, 0, X - 6)); deck((1, 1, 1), (.35, 1, 1, .35), ('dark', 'zinc2', 'zinc2', 'dark')); return
    if kind == 'skirt': # the reactor: smooth covers to the floor with a dark toe under them, screwed feet that level it
        for s in (-1, 1):
            strut((-X + 1, s * (W - 9), 11), (X - 1, s * (W - 9), 11), sq(10, 20), S('ink')); n = 4
            for i in range(n): x = -X + (i + .5) * 2 * X / n; soft(box((x, s * (W - 1.5), 14.4), (2 * X / n - .9, 2, 14.4), S('paint')), .5); [bolt((x + a * (X / n - 5), s * (W - .5), 14.4), 'y', S('zinc'), .9, s * .5) for a in (-1, 1)]
            [(lathe((x, s * (W - 5), 0), [(5, 0), (5, 1.4), (2, 2.4), (2, 8)], S('zinc'), 'z', 18), lathe((x, s * (W - 5), 4), [(3.2, 0), (3.2, 2)], S('zinc'), 'z', 6)) for x in (-X + 8, -X / 3, X / 3, X - 8)]
        cross((-X + 6, 0, X - 6)); deck((1.2, 1, 1.2), (1, 1), ('dark', 'zinc2')); return
    if kind == 'vent': # the computers: their floor is a duct, cold air goes in along the whole foot
        runner(7, 22, 11)
        for s in (-1, 1):
            n = 5
            for i in range(n): x = -X + (i + .5) * 2 * X / n; q = 2 * X / n; (slats((x, s * (W - 2.4), 11), s * pi / 2, q - 7, 15, 4, 'dark') if i != 2 else soft(box((x, s * (W - 1.6), 11), (q - 7, 1.8, 16), S('panel')), .4)); box((x - q / 2 + .2 * X / n, s * (W - 1.6), 11), (4, 2, 21), S('dark'))
        cross((-X + 6, -X / 3, X / 3, X - 6)); deck((1,) * 5, (1, 1, 1), ('dark', 'zinc2', 'dark', 'dark', 'dark', 'zinc2')); return
    if kind == 'channel': # the refinery: channels back to back, gussets with bolts, a tray for cables along the foot
        [strut((-X, s * (W - 5.4), 11), (X, s * (W - 5.4), 11), [(-s * a, b) for a, b in channel(9, 22, 1.6)][::-s], S('dark')) for s in (-1, 1)]
        for s in (-1, 1):
            for x in (-X + 14, -X / 3, X / 3, X - 14): soft(box((x, s * (W - .8), 11), (17, 1., 18), S('blue2')), .3); [bolt((x + a * 5.6, s * (W - .3), 11 + b * 5.8), 'y', S('zinc'), 1.05, s * .5) for a in (-1, 1) for b in (-1, 1)]
            [tube([(-X + 24, s * (W - 1.8), z), (X - 24, s * (W - 1.8), z)], 1., S('black' if z < 6 else 'zinc'), 8) for z in (5, 8.4)]
        cross((-X + 6, -X / 2, 0, X / 2, X - 6)); deck((1, 1), (.5, 1, 1, .5), ('dark', 'zinc2', 'dark', 'dark', 'dark', 'dark', 'zinc2')); return
    if kind == 'beam': # the oil well came on a lorry: two plain beams, a round bar through their ends to drag them by
        runner(); ribs(58)
        [(lathe((e * (X - 9), -W + 2, 11), [(4.6, 0), (4.6, 2 * W - 4)], S('steel'), 'y', 24), [lathe((e * (X - 9), s * (W - 1.6), 11), [(7.4, 0), (7.4, 1.2 * s)][::s], S('dark'), 'y', 24) for s in (-1, 1)]) for e in (-1, 1)]
        cross((-X + 24, -X / 2, 0, X / 2, X - 24)); deck((1, 1, 1, 1, 1), (1, 1), ('dark', 'zinc2', 'zinc2', 'dark', 'dark')); return
    if kind == 'pad': # the pump: a block of concrete heavy enough to keep still, a grating over the drain on the side where one works
        box((0, 0, 10.6), (2 * X - 3, 2 * W - 3, 20.8), S('slab')); [box((x, s * (W - 1.5), 10), (1., .5, 19), S('ink')) for x in (-X / 3, X / 3) for s in (-1, 1)]
        [strut((-X + 1, s * (W - .8), 21.4), (X - 1, s * (W - .8), 21.4), sq(1.2, 3.6), S('zinc2')) for s in (-1, 1)]; [strut((e * (X - .8), -W + 1.4, 21.4), (e * (X - .8), W - 1.4, 21.4), sq(1.2, 3.6), S('zinc2')) for e in (-1, 1)]; g = -W + 12; box((0, g, 21.2), (2 * X - 6, 17, .6), S('ink')); n = int(2 * X / 7); [box((-X + 5 + (i + .5) * (2 * X - 10) / n, g, 22.4), (1., 17, 1.8), S('zinc2')) for i in range(n)]; [box((0, g + a * 8.4, 22.4), (2 * X - 8, 1.2, 1.9), S('zinc2')) for a in (-1, 1)]
        box((0, 11, 22), (2 * X - 6, 2 * W - 32, 1.8), S('slab')); lathe((X - 40, -W + 1.6, 9), [(4.6, 0), (4.6, -1.4), (3.2, -1.4), (3.2, 0)], S('zinc'), 'y', 24); return
    if kind == 'bund': # the tank: a tray that would hold what leaks, its sheet pressed into ribs, a tap to empty it
        for s in (-1, 1):
            box((0, s * (W - 4), 11), (2 * X, 3, 21), S('dark')); n = 17; [soft(box((-X + (i + .5) * 2 * X / n, s * (W - 1.8), 11), (9.6, 2.6, 15), S('paint2')), 1.) for i in range(n)]; strut((-X, s * (W - 2.2), 21.6), (X, s * (W - 2.2), 21.6), sq(4, 3), S('dark'))
        lathe((X - 30, -W + .6, 6), [(3.4, 1), (3.4, -.2), (2.2, -.4)], S('zinc'), 'y', 6); cross((-X + 6, 0, X - 6)); deck((1, 1), (1, 2.4, 1), ('dark', 'dark', 'dark', 'zinc2', 'dark', 'dark')); return
    if kind == 'spring': # the booster hums: its frame rides on springs over a second one that lies on the ground
        [(box((0, s * (W - 8), 2.4), (2 * X, 13, 4.8), S('dark')), strut((-X, s * (W - 8), 17.4), (X, s * (W - 8), 17.4), hbeam(14, 9.6, 1.5), S('dark'))) for s in (-1, 1)]
        for x in (-X + 16, -X / 2 + 4, 0, X / 2 - 4, X - 16):
            for s in (-1, 1): c = Vector((x, s * (W - 6), 4.8)); lathe(c, [(3.4 if k % 2 else 5., .1 + 7.8 * k / 8) for k in range(9)], S('steel'), 'z', 16); lathe(c, [(2.2, 0), (2.2, 8)], S('rubber'), 'z', 12); soft(box((x, s * (W - 1.4), 17.4), (15, 1.6, 7.6), S('blue2')), .3); [bolt((x + a * 4.6, s * (W - .6), 17.4), 'y', S('zinc'), 1., s * .5) for a in (-1, 1)]
        [strut((x, -W + 14, 16), (x, W - 14, 16), hbeam(12, 11, 1.4), S('dark')) for x in (-X + 6, 0, X - 6)]; deck((1, 2, 1), (1, 1), ('dark', 'dark', 'zinc2', 'dark', 'dark', 'dark')); return
    if kind == 'timber': # the forester: logs bump against it, so it wears boards of oak
        runner(12, 22, 11)
        for s in (-1, 1):
            for z, d in ((6.2, 0), (15.6, 0)): n = 3; [(soft(box((-X + (i + .5) * 2 * X / n, s * (W - 1.8), z), (2 * X / n - 1.2, 3.2, 8.8), S('wood2')), .6), [lathe((-X + (i + .5) * 2 * X / n + a * (X / n - 9), s * (W - .3), z), [(1.6, 0), (1.6, .4 * s)][::s], S('zinc'), 'y', 14) for a in (-1, 1)]) for i in range(n)]
        cross((-X + 6, -X / 2, 0, X / 2, X - 6)); deck((1, 1, 1), (1, 1), ('dark', 'dark', 'zinc2', 'dark')); [lug(x, s) for x in ends for s in (-1, 1)]; return
    # the landing place, where something comes down: the only one that warns
    runner(); ribs(40); cross((-X + 6, -X / 2, 0, X / 2, X - 6)); deck((1, 1, 1, 1), (1, 1), ('dark', 'zinc2', 'zinc2')); [lug(x, s, Y) for x in ends for s in (-1, 1)]; box((-8, -W + 1.2, 17), (2 * X - 96, .5, 8), S('hazard'))
def bottle(x, y, z, back): # a fire extinguisher on its hook: back = the side (-1, 1 along Y) of what it hangs on
    lathe((x, y, z), [(6.6, 0), (7.4, 1), (7.4, 38), (6.4, 42), (3, 46), (3, 48)], S('red'), 'z', 28); lathe((x, y, z + 48), [(3.4, 0), (3.4, 2), (2.2, 3), (2.2, 6)], S('zinc'), 'z', 18); [soft(box((x + 4.4, y, z + h), (13, 2.2, 1.3), S('black'), (0, r_, 0)), .3) for h, r_ in ((52.6, .10), (56, -.16))]; lathe((x, y - back * 2.6, z + 51), [(1.7, 0), (1.7, -1.4 * back)][::1 if back < 0 else -1], S('figure'), 'y', 16)
    hose([(x - 2, y, z + 51), (x - 9, y, z + 50), (x - 10.4, y, z + 34), (x - 9.4, y, z + 12)], 1.1, ends=False); lathe((x - 9.4, y, z + 4), [(1.9, 0), (1.3, 9)], S('black'), 'z', 14); q = len(parts); soft(box((0, -7.5, 21), (8.6, .5, 13), S('figure')), .2); [box((0, -7.8, 23.6 - 2.6 * i), (6.4 - i, .2, 1.1), S('ink')) for i in range(4)]; set_down(q, (x, y, z), 0 if back > 0 else pi)
    [lathe((x, y, z + h), [(7.4, 0), (8, 0), (8, 2), (7.4, 2)], S('dark'), 'z', 28) for h in (9, 33)]; [box((x, y + back * 9.4, z + h + 1), (6, 4.4, 2.4), S('dark')) for h in (9, 33)]; box((x, y + back * 11.8, z + 22), (9, 1.2, 34), S('dark'))
def stone(at, size, seed, soot=0., yaw=None): # a fire brick: no two alike, a corner gone here and there, black where the smoke licks it
    r = random.Random(seed); o = box((0, 0, 0), [s * r.uniform(.97, 1.01) for s in size], S('brick3' if r.random() < soot else 'brick2' if r.random() < .25 + soot else 'brick'))
    for v in o.data.vertices:
        if v.co.y < 0 and r.random() < .38: v.co *= 1 - r.uniform(.05, .16)
    soft(o, r.uniform(.4, 1.1), 2); o.data.transform((yaw or Matrix()) @ Matrix.Translation(Vector(at) * .01) @ Matrix.Rotation(r.uniform(-.02, .02), 4, 'Z')); return o
def gates(mat): # three ways in side by side under one hood, each with its roller and strips of rubber
    z0, x0, x1, top = 60.4, -150, -112, 104
    for y in (-100, -33, 33, 100): soft(box(((x0 + x1) / 2, y, (22 + top) / 2), (x1 - x0, 5, top - 22), S(mat)), .5); box((x0 + .4, y, (z0 + top) / 2), (2, 8, top - z0 + 8), S(mat)); bolts((x0 - .6, y, 82), 'x', 0, 34, 1, 3, r=.9, s=-1)
    soft(box(((x0 + x1) / 2, 0, top + 1.4), (x1 - x0 + 4, 208, 3), S(mat)), .6); box((x0 - 1, 0, top - 4), (1.6, 208, 9), S('hazard')); [bolt((x0 - 1.8, y, top - 4), 'x', S('zinc'), .9, -1) for y in (-96, -66, -33, 0, 33, 66, 96)]; [box(((x0 + x1) / 2 + 3, y, 46), (x1 - x0 - 8, 61, 22), S('dark')) for y in (-66.5, 0, 66.5)]
    for y in (-66.5, 0, 66.5): lathe((x0 + 6, y - 29.5, z0 - 1), [(.9, 0), (.9, 1), (2.6, 1), (2.6, 58), (.9, 58), (.9, 59)], S('zinc'), 'y', 14); box((-131, y, z0 - 1), (30, 58, 1.4), S('rubber')); [box((-140 + .6 * (i % 2), y - 25.2 + i * 10.1, 80), (.5, 9.8, 37), S('rubber'), (0, random.uniform(-.06, .06), 0)) for i in range(6)]
    q = len(parts); sign((0, 0, 0), 0, 13, 'mind'); set_down(q, (-131, -102.6, 82), -pi / 2)
    [signal((x0 - 1.8, y, top + 7), pi, 'LampGreen', 3.4) for y in (-66.5, 0, 66.5)] # green: here it goes in. Amber, at the other end: here it comes out
def out(mat): q = len(parts); mouth(1, 0, mat); set_down(q, (82, 0, 0)); signal((150.4, 0, 106), 0, 'Amber', 3.4)
def plugpost(): # where the wire of the player's comes in
    strut((-54, -178, 23), (-54, -178, 98), sq(8), S(K), (1, 0, 0)); box((-54, -178, 24), (18, 14, 2), S(K)); soft(box((-54, -178, 111), (24, 14, 30), S('paint')), .8); bolts((-54, -185.1, 111), 'y', 19, 25, 2, 2, r=.7, s=-1); hose([(-54, -171, 100), (-54, -164, 84), (-60, -160, 50), (-66, -160, 24)], 1.8); wirebox(-54, -185, 111)
def wirebox(x, y, z, w=24, h=30): # what a connection box has on its face, which looks along -Y: a switch one turns, the mark, a label, glands under it. The middle stays free: there the wire goes in
    a, b = x + w / 2 - 5.4, z + h / 2 - 6; soft(box((a, y - .3, b), (7.6, .8, 8.4), S('yellow2')), .3); lathe((a, y - .6, b), [(2.6, 0), (2.4, -1.6), (0, -1.6)], S('red'), 'y', 20); soft(box((a, y - 2.8, b), (1.5, 1.8, 6.4), S('red'), (0, .5, 0)), .4)
    sign((x - w / 2 + 5.4, y - .2, b - .4), -pi / 2, 6.4); soft(box((x, y - .3, z - h / 2 + 4.6), (w - 8, .5, 3.6), S('nameplate')), .15); [box((x - 1.2, y - .62, z - h / 2 + 4.6 + k), (w - 13, .2, .5), S('ink')) for k in (-.7, .7)]
    [strut((x + k * (w / 2 + .3), y + 2.4, z - 9), (x + k * (w / 2 + .3), y + 2.4, z + 9), sq(1.4), S('zinc'), (1, 0, 0)) for k in (-1,)]; [lathe((x + k, y + 7, z - h / 2), [(2.5, .4), (2.5, -1.6), (1.9, -2.2), (1.9, -4)], S('zinc'), 'z', 6 if k > 0 else 18) for k in (-w / 4, w / 4)]
def signal(at, way=0., kind='LampGreen', r=3.2, body='dark'): # a lamp in a housing with a hood: a bulb behind ribbed glass, in a cage; looks along +X turned by way
    q = len(parts); soft(box((1.6, 0, 0), (3.2, r * 2.9, r * 2.9), S(body)), .5); lathe((3.2, 0, 0), [(r * 1.22, 0), (r * 1.22, 1.), (r * 1.05, 1.4)], S('zinc'), 'x', 18); lathe((4.2, 0, 0), [(r, 0), (r * .97, 1.), (r * .8, 2.), (r * .45, 2.7), (r * .05, 2.9)], lit(kind), 'x', 16)
    lathe((3.2, 0, 0), [(r * 1.3, 0), (r * 1.3, 4.6), (r * 1.22, 4.6), (r * 1.22, 0)], S(body), 'x', 18); [bolt((3.2, y * r * 1.2, z * r * 1.2), 'x', S('zinc'), .5) for y in (-1, 1) for z in (-1, 1)]; hose([(1.6, 0, -r * 1.4), (1.6, 0, -r * 1.4 - 3), (-.5, 0, -r * 1.4 - 5)], .7, ends=False); set_down(q, at, way)
def clamp(at, r, way): # holds a pipe to the wall behind it: way = from the pipe to the wall
    a, w = Vector(at), Vector(way); strut(a, a + w, sq(3.2, 1.2), S('dark')); lathe(a - Vector((0, 0, 1.4)), [(r * 1.22, 0), (r * 1.22, 2.8)], S('dark'), 'z', 14); bolt(a - w.normalized() * r * 1.2, 'x' if abs(w.x) > abs(w.y) else 'y', S('zinc'), .6, -1 if (w.x + w.y) > 0 else 1)
def chain(a, b, w=2.): # links, each turned a quarter from the last
    a, b = Vector(a), Vector(b); L = (b - a).length; n = max(2, round(L / (w * 2.1))); d = (b - a).normalized(); u = d.orthogonal().normalized(); v = d.cross(u); h = L / n * .72
    for i in range(n): c = a + (b - a) * (i + .5) / n; e = u if i % 2 else v; tube([c + e * w * .62 * cos(t) + d * (h * sin(t)) for t in [2 * pi * k / 10 for k in range(11)]], w * .26, S('cast'), 5)
def on_ring(r, a, z): return Vector((r * cos(a), r * sin(a), z))
def hoop(r, z, t, mat, a0=0., a1=2 * pi, n=56): tube([on_ring(r, a0 + (a1 - a0) * i / n, z) for i in range(n + 1)], t, S(mat), 9)

# ---- the smelter: ore goes up in an elevator and in through the roof, three electrodes melt it, the metal runs out at the front over a brick gutter into a caster
def through(objs, X, Y_, Z): # an opening cut straight through whatever stands in it, centimetres
    for o in objs:
        b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[f for f in b.faces if len(f.verts) > 20], context='FACES')   # the discs that close a ring across the pot: nobody sees them, and in pieces they would float in the opened furnace
        for k, (lo, hi) in enumerate((X, Y_, Z)):
            for e in (lo, hi): n = Vector((0, 0, 0)); n[k] = 1; bmesh.ops.bisect_plane(b, geom=[*b.verts, *b.edges, *b.faces], plane_co=n * e * .01, plane_no=n)
        gone = [f for f in b.faces if all(q[0] * .01 < c < q[1] * .01 for c, q in zip(f.calc_center_median(), (X, Y_, Z)))]
        if gone: bmesh.ops.delete(b, geom=gone, context='FACES'); b.to_mesh(o.data)
        b.free()
    objs[:] = [o for o in objs if len(o.data.polygons)]
@piece('SmelterBig', 4096)
def f():
    skid(146, 194, 'slab'); gates(K); G('Skid'); R = 82; D, T = -pi / 2, 0.   # the door looks to the side, the tap along the line
    far_ = lambda a, b: abs((a - b + pi) % (2 * pi) - pi)
    # the pot: a cast bowl on four feet, a riveted shell with stays, over it panels cooled by water
    lathe((0, 0, 32), [(30, 0), (56, 5), (74, 18), (R, 32), (R, 118), (R - 4, 118), (R - 4, 100)], S('hot'), 'z', 72); G('Wall', cut=True)
    for i in range(4): q = len(parts); [plate([(50, 23), (96, 23), (90, 74), (74, 74), (58, 42)], s * 10 - 1.2, s * 10 + 1.2, S('dark')) for s in (-1, 1)]; box((74, 0, 24.4), (52, 34, 2.6), S('dark')); [bolt((x, y, 25.6), 'z', S('zinc'), 1.6) for x in (54, 94) for y in (-13, 13)]; spin(q, pi / 4 + i * pi / 2)
    G('Skid')
    for i in range(16): # what splashed over and froze on the plates; one takes a bar to it at the end of the shift
        r_, a_ = 1.1 + (i * 37 % 11) * .24, i * 2.399; x_, y_ = (92 + 26 * cos(a_) * (.4 + i / 26), -64 + 20 * sin(a_) * (.4 + i / 26)) if i % 2 else (26 + 34 * cos(a_) * (.6 + i / 40), -150 + 24 * sin(a_) * (.6 + i / 40)); lathe((x_, y_, 23), [(r_ * 1.25, 0), (r_ * 1.1, .5), (r_ * .5, .9), (0, 1.)], S('cast'), 'z', 9)
    for z in (66, 146): lathe((0, 0, z), [(R, 0), (R + 7, 0), (R + 7, 3), (R, 3)], S('hot'), 'z', 72); ring((0, 0, z + 3), 'z', R + 4, 36, b=1.)
    for i in range(20):
        a = 2 * pi * (i + .5) / 20
        if far_(a, D) < .50 or far_(a, T) < .3: continue
        q = len(parts); strut((R + 3, 0, 69), (R + 3, 0, 146), hbeam(8, 6, 1.), S('hot'), (1, 0, 0)); spin(q, a)
    lathe((0, 0, 149), [(R - 3, 0), (R - 3, 84)], S('dark'), 'z', 72)
    for i in range(18): # the panels, each with its bend of pipe
        a = 2 * pi * (i + .5) / 18; q = len(parts); soft(box((R - .6, 0, 191), (5, 26.4, 79), S(K)), 1.2); [tube([(R + 3.4, y, 158), (R + 3.4, y, 222)], 1.8, S(K), 8) for y in (-8, 0, 8)]; [tube(arc((R + 3.4, y, z), (R + 3.4, y + 4, z + e * 6), (R + 3.4, y + 8, z), 6), 1.8, S(K), 8) for y, z, e in ((-8, 222, 1), (0, 158, -1))]
        tube([(R + 3.4, -8, 158), (R + 7, -8, 153), (R + 11, -8, 153)], 1.3, S('red'), 7); tube([(R + 3.4, 8, 222), (R + 7, 8, 228), (R + 11, 8, 228)], 1.3, S('blue'), 7); [bolt((R + 1.9, y, z), 'x', S('zinc'), .9) for y in (-11.4, 11.4) for z in (155, 227)]; spin(q, a)
    hoop(R + 12, 153, 2.6, 'red', D + .42, D + 2 * pi - .42); [tube([((R + 12) * cos(D + s * v), (R + 12) * sin(D + s * v), 153) for v in (.425, .395)], 3.5, S('zinc'), 14) for s in (-1, 1)]; hoop(R + 12, 228, 2.6, 'blue')
    [(lathe(on_ring(R + 12, a, z - 4), [(4, 0), (4, 8)], S('cast'), 'z', 14)) for a in (.6, 1.8, 3.4, 5.6) for z in (153, 228)]
    through(parts, (-27, 27), (-99, -40), (91, 156)); G('Wall', cut=True); lathe((0, 0, 233.4), [(R - 9, 0), (R - 9, 5)], lit('Heat'), 'z', 60); lathe((0, 0, 230.6), [(R - 10, 0), (R + .6, 0), (R + .6, 2.8), (R - 8.4, 3.2), (R - 8.4, 2.6)], S('brick'), 'z', 60); G('Rim')
    # the roof, its ribs, the brick in the middle and the electrodes through it
    lathe((0, 0, 238), [(R + 2, 0), (R + 5, .8), (R + 5, 9), (R - 2, 12), (58, 23), (38, 28), (38, 32), (33, 32)], S('lid'), 'z', 72); lathe((0, 0, 262), [(35, 0), (35, 7), (31, 10), (.5, 10.6)], S('crown'), 'z', 40); ring((0, 0, 247), 'z', R + 1.6, 30, b=1.)
    for i in range(14): q = len(parts); beam([(-.9, 0), (.9, 0), (.9, 7), (-.9, 7)], 38, 80, S('lid')).data.transform(Matrix.Translation((0, 0, 2.722)) @ Matrix.Rotation(.36, 4, 'Y')); spin(q, 2 * pi * (i + .3) / 14)
    [tube(arc((c * 74, s_ * 74, 250), (c * 80, s_ * 80, 272), (c * 66, s_ * 66, 257), 8), 2, S('dark'), 8) for c, s_ in ((cos(a), sin(a)) for a in (.7, 2.6, 4.2, 5.6))]
    [lathe((17 * cos(a), 17 * sin(a), 270), [(11, 0), (11, 5), (9.4, 6)], S('gland'), 'z', 24) for a in (pi / 2, pi * 7 / 6, pi * 11 / 6)]; q = len(parts); [soft(box((s * 22, 0, 6), (3, 44, 20), S('cast')), .5) for s in (-1, 1)]; [soft(box((0, s * 21, 6), (44, 3, 20), S('cast')), .5) for s in (-1, 1)]; [box((0, s * 24.6, 1), (46, 5, 2), S('cast')) for s in (-1, 1)]; [bolt((x, s * 25, 2), 'z', S('zinc'), .9) for x in (-16, 0, 16) for s in (-1, 1)]; box((0, 0, 8), (41, 40, .8), S('ink')); [o.data.transform(Matrix.Rotation(-.36, 4, 'Y')) for o in parts[q:]]; set_down(q, (-54, 0, 263))
    soft(box((-35.4, 0, 297), (3, 46, 40), S('cast')), .6); [soft(box((-32.8, y, 298), (2.4, 3, 36), S('lid')), .4) for y in (-14, 0, 14)]; [lathe((-33.6, y, 277), [(2.6, 0), (2.6, 9)], S('steel'), 'y', 14) for y in (-20, 11)]; strut((-34, 25, 279), (-25, 25, 274), sq(3), S('dark')); lathe((-26, 25, 272), [(5, 0), (5, 9)], S('cast'), 'y', 20); tube([(-34, -25, 281), (-34, -25, 308)], 1.6, S('steel'), 8)   # the hole for the ore: a collar, its flap standing open on a hinge, a hand clear of the electrodes, a weight to shut it
    G('Lid', cut=True)
    for k in range(3):
        a = pi / 2 + k * 2 * pi / 3; x, y = 17 * cos(a), 17 * sin(a); mx = (0, -25, 25)[k]; top = (388, 372, 380)[k]; hz = (336, 324, 330)[k]
        lathe((x, y, 264), [(7.6, 0), (7.6, 40), (7.3, 40.5), (7.3, 42), (7.6, 42.5), (7.6, top - 264), (4, top - 262), (4, top - 256)], S('coal'), 'z', 24)
        lathe((x, y, hz - 7), [(10.6, 0), (10.6, 14)], S('copper'), 'z', 24); soft(box((x, y + 11, hz), (17, 8, 15), S('cast')), .8); [bolt((x + s * 6, y + 6.6, hz + e * 5), 'y', S('zinc'), 1.1, -1) for s in (-1, 1) for e in (-1, 1)] if k else None
        strut((x, y + 12, hz), (mx, 112, hz), sq(11, 12), S(K)); [strut((x + s * 3.4, y + 12, hz + 8.6), (mx + s * 3.4, 116, hz + 8.6), sq(3, 3), S('copper')) for s in (-1, 1)]; [box((mx, yy, hz + 6.7), (13, 3, 1.6), S('red')) for yy in (60, 90)]
        G(f'Electrode{k + 1}', (x, y, 264)); strut((mx, 118, 23), (mx, 118, 350), sq(13), S(K), (1, 0, 0)); soft(box((mx, 118, hz), (20, 21, 26), S('dark')), 1.); [lathe((mx - 8, 118 + s * 9.4, hz + e * 14), [(3.2, 0), (3.2, 16)], S('steel'), 'x', 14) for s in (-1, 1) for e in (-1, 1)]; box((mx, 118, 351), (16, 16, 2), S('dark')); lathe((mx, 130, 40), [(4.6, 0), (4.6, 128), (2.4, 129), (2.4, hz - 60)], S('dark'), 'z', 14)
        G('Masts')
        for s in (-3.4, 0, 3.4): hose([(mx + s, 122, hz + 8), (mx + s, 146, hz + 2), (mx * 1.35 + s, 160, hz - 46), (mx * 1.5 + s, 164, 250)], 2.1, 'black', 9)
    G('PowerCables'); strut((-38, 118, 200), (38, 118, 200), sq(10, 12), S(K)); [strut((s * 25, 118, 60), (s * 60, 118, 23), sq(8), S(K)) for s in (-1, 1)]
    G('Masts')
    # the transformer behind it all
    soft(box((8, 166, 118), (118, 42, 178), S('paint')), 1.8); soft(box((8, 166, 208.6), (124, 48, 3), S('paint')), .6); [box((x, 189, 112), (1.6, 7, 140), S('paint')) for x in range(-40, 60, 8)]; [box((8, 189, z), (100, 5, 3), S('paint')) for z in (46, 178)]; [(box((8 + s * 62, y, 112), (8, 1.6, 140), S('paint'))) for s in (-1, 1) for y in (150, 158, 166, 174, 182)]
    [lathe((x, 164, 210), [(6, 0), (6.4, 2), (4.2, 3), (6.4, 7), (4.2, 8), (6.2, 12), (4.2, 13), (6, 17), (4, 18), (2.4, 26), (2.4, 40)], S('red'), 'z', 20) for x in (-37, 0, 37)]; [weld([(8 + e * 59, y, 30), (8 + e * 59, y, 206)], .8) for e in (-1, 1) for y in (145, 187)]; [bolts((8, 190.2 * (e > 0) + 141.6 * (e < 0), 208.6), 'y', 112, 0, 9, 1, r=.8, s=e) for e in (-1, 1)]; drum((46, 178, 224), 9, 40, 'paint', 'x', 22); [box((x, 178, 212), (3, 12, 6), S('dark')) for x in (54, 78)]; tag((8, 144.6, 190), -pi / 2, 24, 14); sign((60, 144.8, 160), -pi / 2, 18)
    G('Transformer')
    # what burns off: out of the roof, through a cyclone that drops its dust in a barrel, up the chimney
    pipe([(-46, 36, 256), (-46, 36, 318), (-70, 104, 318), (-90, 118, 318)], 13, 'zinc2', 26, 22); cx, cy = -108, 142; lathe((cx, cy, 120), [(9, 0), (9, 8), (30, 92), (31, 94), (31, 210), (28, 214), (17, 220)], S('zinc2'), 'z', 40)
    [lathe((cx, cy, z), [(31, 0), (34, 0), (34, 3), (31, 3)], S('zinc2'), 'z', 40) for z in (212, 270, 326)]; ring((cx, cy, 215), 'z', 32.4, 16, b=.9); lathe((cx, cy, 338), [(16, 0), (16, 206), (15, 206), (15, 190)], S('hot'), 'z', 30); [lathe((cx, cy, z), [(16, 0), (19.4, 0), (19.4, 4), (16, 4)], S('hot'), 'z', 30) for z in (342, 440)]; [ring((cx, cy, z), 'z', 17.8, 10, b=.8) for z in (346, 444)]
    lathe((cx, cy, 556), [(25, 0), (25, 1), (1, 12)], S('hot'), 'z', 30); [rod((cx + 15.4 * cos(a), cy + 15.4 * sin(a), 530), (cx + 18 * cos(a), cy + 18 * sin(a), 557), .8, 'hot', 6) for a in (.5, 2.1, 3.7, 5.2)]; lathe((cx, cy, 24), [(24, 0), (24, 2), (23, 3), (23, 30), (24, 31), (24, 33), (23, 34), (23, 66), (24, 67), (24, 69), (9, 70), (9, 96)], S('blue'), 'z', 32)
    for x, y in ((-1, -1), (-1, 1), (1, -1), (1, 1)): strut((cx + x * 27, cy + y * 27, 23), (cx + x * 27, cy + y * 27, 212), angle(7, 1), S(K), (1, 0, 0))
    [strut((cx + x * 27, cy - 27, 120), (cx + x * 27, cy + 27, 206), sq(1., 6), S(K)) for x in (-1, 1)]; [strut((cx - 27, cy + y * 27, 120), (cx + 27, cy + y * 27, 206), sq(1., 6), S(K)) for y in (-1, 1)]; [strut((cx - 27, cy + y * 27, 118), (cx + 27, cy + y * 27, 118), sq(5), S(K)) for y in (-1, 1)]
    G('Chimney')
    # the elevator that lifts the ore: a tall casing in bolted lengths, its head with a motor, a chute into the roof
    ex = -101; soft(box((ex, 0, 180), (26, 58, 314), S('paint')), .8); [weld([(ex + s * 13, y * 29, 30), (ex + s * 13, y * 29, 330)], .7) for s in (-1, 1) for y in (-1, 1)]; soft(box((ex, -29.8, 62), (20, 1.4, 44), S('paint')), .4); [lathe((ex - 10, -31, z), [(1, 0), (1, 6)], S('zinc'), 'z', 8) for z in (46, 72)]; box((ex + 7, -31.4, 62), (2, 1.6, 9), S('black')); tag((ex, -30.6, 74), -pi / 2, 13, 8); [box((ex, 0, z), (30, 62, 3), S('paint')) for z in (106, 190, 274)]; [[bolt((ex + s * 9, -31.4, z + e * 3.4), 'y', S('zinc'), .8, -1) for s in (-1, 0, 1)] for z in (106, 190, 274) for e in (-1, 1)]; [box((ex, s * 29.6, z), (18, 1.4, 34), S('paint')) for s in (-1, 1) for z in (148, 232)]; [bolts((ex, -30.6, z), 'y', 14, 29, 2, 3, r=.7, s=-1) for z in (148, 232)]
    lathe((ex, -31, 336), [(33, 0), (34, 1), (34, 61), (33, 62)], S('paint'), 'y', 40, .5); lathe((ex, -35, 336), [(9, 0), (9, 4)], S('cast'), 'y', 20); lathe((ex, -40, 336), [(4, 0), (4, 80)], S('steel'), 'y', 16); motor((ex, 44, 336), (0, -1, 0), 12, 36, 'blue'); box((ex, 58, 320), (20, 46, 3), S('dark')); [strut((ex + s * 8, 30, 300), (ex + s * 8, 78, 319), sq(3, 5), S('dark')) for s in (-1, 1)]
    strut((ex + 12, 0, 326), (-54, 0, 272), sq(34, 20), S(K)); strut((-61, 0, 281.6), (-53.4, 0, 271.4), sq(35.4, 21.4), S('cast')); [strut((ex + 12 + 47 * t, 0, 326 - 54 * t), (ex + 14.4 + 47 * t, 0, 323.2 - 54 * t), sq(39, 25), S(K)) for t in (.1, .66)]; [bolt((ex + 13.2 + 47 * t, s * 19.6, 324.6 - 54 * t), 'y', S('zinc'), .9, s) for t in (.1, .66) for s in (-1, 1)]; tower_light((ex, -20, 370))
    G('Elevator')
    # the door: an arch of brick with the fire behind, its leaf drawn up on chains, a pot for the slag below
    yd = -R - 26; w, z0, z1 = 27., 92., 128.; yb = -R + 60; box((0, (yb - R + 6) / 2, 162), (84, yb + R - 6, 3), S('brick')); [mesh(V, [(0, 1, 2, 3)], lit('Kiln')) for V in ([(-40, yb, 86), (40, yb, 86), (40, yb, 161), (-40, yb, 161)], [(-40, -R + 6, 86), (-40, yb, 86), (-40, yb, 161), (-40, -R + 6, 161)], [(40, yb, 86), (40, -R + 6, 86), (40, -R + 6, 161), (40, yb, 161)])]
    mesh([(-40, -R + 4, 88.6), (40, -R + 4, 88.6), (40, yb, 88.6), (-40, yb, 88.6)], [(0, 1, 2, 3)], lit('Molten')); [box((s * 34, -R + 6.6, 124), (14, 2, 76), S('brick')) for s in (-1, 1)]; G('DoorFire')
    for s in (-1, 1): [stone((s * (w + 7), (yd - R + 6) / 2, z0 + 5 + i * 9.2), (13.4 if i % 2 else 14.4, 32, 8.7), 10 * s + i, .06 * i) for i in range(4)]
    for i in range(9): a = pi * (i + .5) / 9; q = len(parts); stone((w + 7, 0, 0), (14, 32, 11.4), 40 + i, .75 if 2 < i < 6 else .35); m = Matrix.Translation((0, (yd - R + 6) * .005, (z1 + 1) * .01)) @ Matrix.Rotation(-a, 4, 'Y'); [o.data.transform(m) for o in parts[q:]]
    box((0, (yd - R) / 2 + 1, z0 - 5), (84, 36, 9), S('brick')); soft(box((0, yd - 6, z0 - 3.4), (46, 16, 4), S('cast'), (.22, 0, 0)), .8); [box((s * (w + 16.4), yd + 1, 122), (4, 9, 84), S('cast')) for s in (-1, 1)]; [strut((s * 30, yd + 12, 40), (s * 30, yd + 12, z0 - 9), hbeam(9, 9, 1.2), S('dark'), (1, 0, 0)) for s in (-1, 1)]
    for s in (-1, 1): strut((s * 52, yd - 6, 23), (s * 52, yd - 6, 262), channel(9, 11, 1.2), S('blue2'), (1, 0, 0)); box((s * 52, yd - 6, 24.2), (20, 20, 2.4), S(K)); [bolt((s * 52 + e * 7, yd - 13, 25.4), 'z', S('zinc'), 1.2) for e in (-1, 1)]; [lathe((s * 34, yd - 6 + k * 2.2, 270), [(8, 0), (9, .6), (8, 1.2)], S('cast'), 'y', 22) for k in (-1, 1)]; chain((s * 34, yd - 6, 216), (s * 34, yd - 6, 270), 2.1); strut((s * 52, yd - 6, 240), (s * 52, -R - 2, 240), sq(6), S(K))
    strut((-60, yd - 6, 262), (60, yd - 6, 262), hbeam(11, 13, 1.4), S('blue2')); G('DoorFrame'); soft(box((0, yd - 7, 185), (88, 8, 64), S('cast')), 1.2); [box((0, yd - 12, z), (84, 3, 4), S('cast')) for z in (157, 171, 199, 213)]; [box((x, yd - 12, 185), (4, 3, 60), S('cast')) for x in (-36, -12, 12, 36)]; lathe((0, yd - 15.6, 185), [(4.6, 3.6), (4.6, .6), (5.2, 0), (7, 0), (7.6, .6), (7.6, 4.6)], S('dark'), 'y', 30); lathe((0, yd - 12.8, 185), [(4.7, 0), (4.7, .5)], lit('Peep'), 'y', 24); G('Door', (0, yd - 7, 185))
    lathe((62, yd - 6, 90), [(4, 0), (4, 110), (2, 111), (2, 170)], S('steel'), 'z', 14); hose([(62, yd - 1, 94), (70, yd + 8, 80), (74, yd + 8, 40), (70, yd + 4, 24)], 1.4)
    G('DoorFrame'); lathe((0, yd - 34, 27), [(15, 0), (20, 3), (29, 36), (32, 38), (32, 42), (27, 42), (25, 34)], S('cast'), 'z', 36); lathe((0, yd - 34, 61.4), [(26, 0), (.5, 1.4)], lit('Coals'), 'z', 30); [lathe((s * 31, yd - 34, 52), [(5, 0), (5, 7 * s)][::s], S('cast'), 'x', 14) for s in (-1, 1)]; box((0, yd - 34, 25), (66, 50, 3), S('dark')); [lathe((x, yd - 34 + s * 20, 24), [(4.6, 0), (4.6, 5)], S('rubber'), 'x', 14) for x in (-30, 25) for s in (-1, 1)]
    G('SlagPot', (0, yd - 34, 24))
    # the tap: metal in a gutter of brick, a box that feeds the moulds, the caster with its slot, the hood to the belt
    a, b = Vector((R - 2, 0, 128)), Vector((112, 0, 117)); [strut(a + Vector((0, s * 9, 2)), b + Vector((0, s * 9, 2)), sq(6, 13), S('brick')) for s in (-1, 1)]; strut(a - Vector((0, 0, 5)), b - Vector((0, 0, 5)), sq(24, 5), S('hot')); strut(a, b, sq(12.4, 3), lit('Molten')); [strut(a + Vector((0, s * 12.6, 1)), b + Vector((0, s * 12.6, 1)), sq(1.2, 16), S('hot')) for s in (-1, 1)]; [soft(box((R + 4, s * 16, 132), (12, 9, 26), S('brick')), .5) for s in (-1, 1)]; soft(box((R + 4, 0, 149), (13, 42, 9), S('brick')), .5)
    [soft(box((118 + s * 17, 0, 113), (5, 44, 18), S('brick')), .5) for s in (-1, 1)]; [soft(box((118, s * 20, 113), (38, 5, 18), S('brick')), .5) for s in (-1, 1)]; box((118, 0, 114), (30, 36, 2), lit('Molten')); [box((118, s * 23.4, 112), (42, 1.4, 20), S('hot')) for s in (-1, 1)]
    G('Tap')
    # under the box of brick a mould on a sliding table, open to both sides so that one sees it: the metal falls in, sets, and the bar goes on over rollers under a hood that sprays it, to the belt
    lathe((110, 0, 97), [(4.2, 0), (5.6, 3), (6.4, 8)], S('brick'), 'z', 16); [box((118, s * 23, 101.6), (52, 5, 3), S('dark')) for s in (-1, 1)]; soft(box((114, 0, 39), (58, 84, 34), S('dark')), 1.); [box((118, 0, 57), (58, 88, 2.4), S(K))]
    for x in (95, 144):
        for y in (-41, 41): strut((x, y, 23), (x, y, 105), sq(6), S(K), (1, 0, 0)); [weld([(x - 3.4, y + e * 3.2, 58.6), (x + 3.4, y + e * 3.2, 58.6)]) for e in (-1, 1)]
    strut((92, 41, 103), (147, 41, 103), channel(6, 7), S('blue2')); [strut((s, -38, 103), (s, 38, 103), sq(5), S(K)) for s in (95, 144)]; [soft(box((118, s * 41, 48), (43, 1.4, 17), S('dark')), .3) for s in (-1, 1)]; [bolts((118, s * 41.8, 48), 'y', 37, 11, 4, 2, r=.8, s=s) for s in (-1, 1)]
    G('Caster')
    lathe((110, 0, 75), [(1.4, 0), (1.8, 8), (2.6, 23)], lit('Molten'), 'z', 12); G('Stream', (110, 0, 98)); C0 = 113   # an iron mould in two storeys: two bars below, one above, as they will lie on the belt; the metal goes in at the top. Its front wall drops and the three slide out
    soft(box((C0, 0, 60.4), (49, 52, 3.6), S('cast')), .4); [soft(box((C0, s * 22.2, 67.6), (46, 7.6, 11.4), S('cast')), .6) for s in (-1, 1)]; [soft(box((C0, s * 17.4, 74.3), (46, 17.2, 2.2), S('cast')), .5) for s in (-1, 1)]; [soft(box((C0, s * 11.7, 79.6), (46, 5.4, 9), S('cast')), .6) for s in (-1, 1)]; soft(box((C0 - 22, 0, 67.8), (3.4, 50, 12.4), S('cast')), .5); soft(box((C0 - 22, 0, 79), (3.4, 28, 10), S('cast')), .5)
    [soft(box((C0 + x, s * 27, 67.4), (2.4, 3, 13), S('cast')), .4) for x in (-19, -9.5, 0, 9.5, 19) for s in (-1, 1)]; [plate([(-1.2, 75.4), (1.2, 75.4), (1.2, 82), (-1.2, 82)], s * 14 - 1.6, s * 14 + 4.4 * (s > 0) - (4.4 if s < 0 else 0) + 1.6, S('cast')).data.transform(Matrix.Translation(((C0 + x) * .01, 0, 0))) for x in (-14, 0, 14) for s in (-1, 1)]; [lathe((C0 + x, s * 23.6, 73), [(2.2, 0), (2.2, 3), (1.4, 3.4), (1.4, 6)], S('zinc'), 'z', 6, .4) for x in (-19, 19) for s in (-1, 1)]; G('Mould', (C0, 0, 60))
    soft(box((C0 + 22, 0, 67.8), (3, 50, 12), S('cast')), .5); soft(box((C0 + 22, 0, 79), (3, 28, 10), S('cast')), .5); [box((C0 + 24, y, 70), (1.6, 2.6, 17), S('cast')) for y in (-9, 0, 9)]; [lathe((C0 + 23.6, y, 70), [(1.8, 0), (1.8, 2)], S('zinc'), 'x', 6, .4) for y in (-20, 20)]; G('MouldGate', (C0 + 22, 0, 62)); [lathe((C0 + 22, s * 27.6, 58), [(1.3, 0), (1.3, 26)], S('steel'), 'z', 12) for s in (-1, 1)]; G('Caster')
    box((C0, 0, 79.4), (40.8, 16.8, 5), lit('Molten')); G('IngotHot', (C0, 0, 74))
    [beam([(-8.2, 0), (8.2, 0), (7.2, 10.4), (-7.2, 10.4)], -20, 20, lit('Bar')).data.transform(Matrix.Translation((C0 * .01, y * .01, z_ * .01))) for y, z_ in ((-8.9, 62.6), (8.9, 62.6), (0, 73.1))]; G('IngotSet', (C0, 0, 62.6))
    [lathe((x, -30, 60), [(1, 0), (1, 1), (2.6, 1), (2.6, 59), (1, 59), (1, 60)], S('steel'), 'y', 14) for x in (141, 147.4)]; [strut((137, s * 31, 60), (152, s * 31, 60), channel(4, 7, .8), S('dark')) for s in (-1, 1)]
    pipe([(139, 47, 34), (139, 47, 94), (139, 28, 94)], 1.8, 'blue', 6, 10); [lathe((139, y, 94), [(1.6, 0), (1.6, 60)], S('zinc'), 'y', 10) for y in (-30,)]; [lathe((139, y, 88.6), [(1.9, 0), (1.2, 2), (1.2, 4)], S('copper'), 'z', 10) for y in (-20, -7, 7, 20)]; box((118, 0, 58.6), (50, 78, .8), S('ink')); pipe([(110, 47, 52), (110, 54, 52), (110, 54, 28)], 2.4, 'zinc', 5, 10)
    G('Caster'); motor((104, -60, 38), (0, 1, 0), 10, 28, 'blue'); [soft(box((146.6, s * 36, 80), (7, 4, 48), S(K)), .5) for s in (-1, 1)]; soft(box((146.6, 0, 106.4), (7, 76, 5), S(K)), .5); box((150.3, 0, 106.4), (.8, 74, 4.4), S('hazard')); [bolts((150.2, s * 36, 80), 'x', 0, 38, 1, 4, r=.7) for s in (-1, 1)]; [box((147 + .5 * (i % 2), -28.5 + i * 9.5, 94), (.45, 9.3, 20), S('rubber'), (0, random.uniform(-.05, .05), 0)) for i in range(7)]; signal((150, 0, 115), 0, 'Amber', 3.4)
    G('Skid')
    # a deck beside the roof, its stairs and rail; lamps on it
    z = 214; X0, X1, Y0, Y1 = 94, 146, 44, 134; grate(X0, X1, Y0, Y1, z - 2.5); [strut((x, y, 23), (x, y, z - 6), sq(8), S(K), (1, 0, 0)) for x in (X0 + 4, X1 - 4) for y in (Y0 + 4, Y1 - 4)]; [strut((X0 + 4, y, z - 10), (X1 - 4, y, z - 10), channel(6, 11), S('blue2')) for y in (Y0 + 4, Y1 - 4)]; [strut((x, Y0 + 4, z - 10), (x, Y1 - 4, z - 10), channel(6, 11), S('blue2')) for x in (X0 + 4, X1 - 4)]; [strut((x, y, z - 50), (x, y + e * 38, z - 14), sq(5), S(K)) for x in (X0 + 4, X1 - 4) for y, e in ((Y0 + 4, 1), (Y1 - 4, -1))]
    rail([(X1 - 1, Y1 - 1), (X1 - 1, Y0 + 1), (X0 + 1, Y0 + 1), (X0 + 1, Y0 + 30)], z, mat=Y); ladder(120, Y1 + 9, 23, z + 88, pi / 2, Y); lamp((X1 - 2, Y0 + 4, z + 116), -pi / 2 + .35, .7); rod((X1 - 2, Y0 + 2, z + 88), (X1 - 2, Y0 + 4, z + 96), 1.6, 'zinc'); beacon((X1 - 4, Y1 - 4, z + 95), 3.4)
    soft(box(((X0 + X1) / 2, Y0 - 1.6, z + 46), (49, 2.4, 40), S('paint')), .8, 2); title('11', ((X0 + X1) / 2, Y0 - 3, z + 46), 'right', 28); strip((X0 + 2, Y0 - 1.4, z - 9), (X1 - 2, Y0 - 1.4, z - 9), 'right', 'LedGreen', 2.4)
    G('Deck')
    # water: a pump, its valves, the two mains
    motor((72, -166, 38), (1, 0, 0), 12, 36, 'blue'); lathe((80, -166, 38), [(9, 0), (15, 2), (15, 13), (8, 15)], S('cast'), 'x', 24); box((66, -166, 25.4), (66, 26, 4), S('dark')); pipe([(88, -166, 50), (88, -166, 92), (88, -118, 92), (74, -72, 120), (72, -68, 153)], 3.6, 'red', 12, 14); pipe([(102, -166, 38), (112, -166, 38), (112, -132, 38), (112, -104, 60), (86, -56, 170), (84, -52, 228)], 3.6, 'blue', 12, 14); wheel((88, -175, 72), (0, -1, 0), 8); gauge((88, -170.6, 88), -pi / 2, 5); lathe((88, -174, 72), [(5, 0), (5, 9)], S('cast'), 'y', 16)
    G('Water')
    # who runs it: desk, stop, the plug, spare bars of carbon, an extinguisher
    cabinet((-104, -156, 23), -pi / 2, 66, 36, 128, K, True); stop((-66, -176, 100), -pi / 2); strut((-66, -172, 23), (-66, -172, 98), sq(5), S(K), (1, 0, 0)); plugpost(); bottle(80, 163, 40, -1); service([(-66, -160, 26), (-66, -160, 12), (-66, 120, 12), (157, 120, 12), (157, 120, 350)], (-8, 0, 0)); box((80, 150.4, 54), (22, 1.6, 66), S(K)); sign((-134.4, 106, 92), pi / 2, 12, 'mind'); G('Desk')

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
    for k in range(3): a = pi / 2 + k * 2 * pi / 3; x, y = 17 * cos(a), 17 * sin(a); lathe((x, y, 176), [(7.5, 0), (7.55, 14), (7.6, 90)], S('coal2'), 'z', 24); lathe((x, y, 137), [(.4, 0), (4.2, .6), (6., 5), (6.6, 12), (7.3, 22), (7.55, 32), (7.55, 39.4)], lit('Tip'), 'z', 24); G(f'Tip{k + 1}', (x, y, 264))
    strut((60, 0, 121), (84, 0, 124), sq(12, 6), lit('Molten')); G('Taphole')

# ---- the assembler: a cell of heavy frame. The line runs through, two robots take parts from the feeders, a head on a gantry drives them home, reels of wire wait behind
def robot(N, at, yaw, el=(-12, 118), wr=(62, 124), tip=78.): # turret, two arms with their covers and bolts, a balance spring, hoses, a gripper
    q = len(parts); O = 'sign2'; c_, s_ = cos(yaw), sin(yaw); P = lambda v: (at[0] + v[0] * c_ - v[1] * s_, at[1] + v[0] * s_ + v[1] * c_, at[2] + v[2]); lathe((0, 0, 0), [(27, 0), (27, 3), (22, 5), (20, 26), (23, 28)], S('dark'), 'z', 36); ring((0, 0, 3), 'z', 24.6, 12, b=1.2); G(N + 'Foot', at, yaw); lathe((0, 0, 28), [(21, 0), (22, 1), (22, 13), (18, 17)], S(O), 'z', 36); ring((0, 0, 45), 'z', 15.6, 10, b=.7)
    sh = Vector((8, 0, 62)); e = Vector((el[0], 0, el[1])); w = Vector((wr[0], 0, wr[1])); [plate([(-12, 42), (20, 42), (19, 66), (13, 74), (2, 74), (-5, 62)], s * 13 - 3, s * 13 + 3, S(O)) for s in (-1, 1)]; soft(box((-9, 0, 54), (18, 24, 22), S(O)), 2., 2); tag((0, -16.4, 58), -pi / 2, 9, 5); hose([(-18, -8, 30), (-27, -9, 44), (-28, -9, 56)], 1.9, 'black', 9, False); G(N + 'Turret', P((0, 0, 28)), yaw, N + 'Foot')
    for M, c, r, h in (('Arm', sh, 11, 17), ('Fore', e, 9.4, 14)): lathe(c - Vector((0, h, 0)), [(r - 1.6, 0), (r, 1), (r, 2 * h - 1), (r - 1.6, 2 * h)], S(O), 'y', 30); [lathe(c + Vector((0, s * h, 0)), [(r - 3, 0), (r - 3, 1.6 * s), (r - 5, 2.4 * s)][::s], S('dark'), 'y', 24) for s in (-1, 1)]; [ring(c + Vector((0, s * (h + 1.4), 0)), 'y', r - 4.2, 8, b=.55, s=s) for s in (-1, 1)]; G(N + M, P(c), yaw, N + ('Turret' if M == 'Arm' else 'Arm'))
    o8 = lambda a, b, k=.35: [(-a, -b * k), (-a * k, -b), (a * k, -b), (a, -b * k), (a, b * k), (a * k, b), (-a * k, b), (-a, b * k)]; strut(sh.lerp(e, .06), sh.lerp(e, .94), o8(9, 9.6, .6), S(O), (1, 0, 0)); [strut(sh.lerp(e, .22) + Vector((0, s * 9.2, 0)), sh.lerp(e, .78) + Vector((0, s * 9.2, 0)), sq(1.2, 10), S(O), (1, 0, 0)) for s in (-1, 1)]; d = (w - e).normalized()
    tube([sh + Vector((-15, 11, -6)), e + Vector((-12, 11, -22))], 3.6, S('dark'), 14); hose([(-28, -9, 56), (-22, -10, 88), tuple(e + Vector((-20, -9, 4)))], 1.9, 'black', 9, False); lathe((-22, -10, 86.4), [(3.2, 0), (3.2, 3.2)], S('cast'), 'z', 10); G(N + 'Arm')
    strut(e - d * 13, e + d * 16, o8(9.4, 10.4, .6), S(O)); [tube([e - d * 13 + Vector((0, s * 5.4, 1)), e - d * 25 + Vector((0, s * 5.4, 1))], 4.4, S('dark'), 16) for s in (-1, 1)]; tube([e + d * 15, w - d * 11], 6.6, S(O), 22); [tube([e + d * k, e + d * (k + 3)], 7.4, S('dark'), 22) for k in (15.4, 44)]; soft(turn(box((0, 0, 0), (22, 15, 15), S(O)), (0, 0, 0), tuple(w)), 2.4, 2); hose([tuple(e + Vector((-20, -9, 4))), tuple(e + Vector((-8, -8, 17))), tuple(e + d * 34 + Vector((0, -6, 11))), tuple(w + Vector((-4, -8, 11)))], 1.9, 'black', 9, False); tube([e + Vector((-12, 11, -24)), e + Vector((-7, 11, -6))], 1.7, S('steel'), 10); G(N + 'Fore')
    lathe(w - Vector((0, 9, 0)), [(5.6, 0), (6.4, .6), (6.4, 17.4), (5.6, 18)], S('dark'), 'y', 22); lathe((w.x, 0, tip + 16), [(4, 0), (6.6, 1), (6.6, 5), (4.6, 6), (4.6, w.z - tip - 20)], S('steel'), 'z', 22); soft(box((w.x, 0, tip + 13), (13, 26, 7), S('alu')), .8); [(soft(box((w.x, s * 8.6, tip + 5), (6, 3.4, 13), S('alu')), .5), box((w.x, s * 6.6, tip + 1.4), (6, .9, 6), S('rubber'))) for s in (-1, 1)]
    G(N + 'Grip', P(w), yaw, N + 'Fore'); T = Vector((w.x, 0, tip)) # what it brings: a wheel with its shaft, or a wound rotor
    lathe(T + Vector((0, 0, -3)), [(1.6, 0), (1.6, 4), (6, 4), (6, 5), (4.6, 5.4), (4.6, 9), (1.6, 9.4), (1.6, 13)] if N == 'A' else [(1.4, -3), (1.4, 0), (5.2, 0), (6, 1.4), (6, 8), (5.2, 9.4), (1.4, 9.4), (1.4, 13)], S('steel' if N == 'A' else 'copper'), 'z', 26); [box(T + Vector((6.4 * cos(a), 6.4 * sin(a), 1.5)), (1.4, 1, 1), S('steel'), (0, 0, a)) for a in ([2 * pi * i / 20 for i in range(20)] if N == 'A' else [])]
    G(N + 'Held', P(T), yaw, N + 'Grip'); set_down(q, at, yaw)
def mesh_(a, b, z0, z1, step=7.): # a guard of welded wire in a frame, from a to b
    a, b = Vector((*a, 0)), Vector((*b, 0)); L = (b - a).length; up = Vector((0, 0, 1)); [strut(a + up * z, b + up * z, sq(3), S(Y)) for z in (z0, z1)]; [strut(p + up * z0, p + up * z1, sq(3), S(Y), (1, .01, 0)) for p in (a, b)]; n = round(L / step); [strut(a.lerp(b, i / n) + up * z0, a.lerp(b, i / n) + up * z1, sq(.7), S('dark'), (1, .01, 0)) for i in range(1, n)]; m = round((z1 - z0) / 14); [strut(a + up * (z0 + (z1 - z0) * i / m), b + up * (z0 + (z1 - z0) * i / m), sq(.7), S('dark')) for i in range(1, m)]
def reel(at, r=33, w=26, mat='copper'): # a drum of wire lying on its axle, turn beside turn
    x, y, z = at; lathe((x - w / 2, y, z), [(r * .82 + (.9 if i % 2 else 0), i * w / 26) for i in range(27)], S(mat), 'x', 40, 1.2); [(lathe((x + s * (w / 2 + 1), y, z), [(5, -1.2), (r, -1.2), (r + .8, 0), (r, 1.2), (5, 1.2)], S('wood' if mat == 'copper' else 'blue'), 'x', 40), [bolt((x + s * (w / 2 + 2.2), y + 12 * cos(a), z + 12 * sin(a)), 'x', S('zinc'), 1.1, s) for a in (.4, 2.5, 4.6)], lathe((x + s * (w / 2 + 2), y, z), [(6, 0), (6, 1.4 * s)][::s], S('cast'), 'x', 18)) for s in (-1, 1)]
@piece('AssemblerBig', 4096)
def f():
    skid(146, 186, 'box'); gates(K); out(K); G('Skid')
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
    for x, y in P: s = 1 if y > 0 else -1; strut((x, y, 23), (x, y, 312), hbeam(13, 13, 1.6), S('blue2'), (1, 0, 0)); box((x, y * .985, 24.4), (26, 24, 2.8), S(K)); [bolt((x + a * 9.6, y * .985 + b * 8.6, 25.8), 'z', S('zinc'), 1.5) for a in (-1, 1) for b in (-1, 1)]; [(plate([(x + e * 6, 302), (x + e * 30, 302), (x + e * 6, 276)][::e], y - .8, y + .8, S(K))) for e in ((1,) if x < 0 else (-1,) if x > 0 else (-1, 1))]
    for y in (-178, 178): strut((-138, y, 309), (138, y, 309), hbeam(12, 16, 1.6), S('blue2')); [bolts((x * 124, y + (6.4 if y > 0 else -6.4), 309), 'y', 14, 9, 2, 2, r=1.1, s=1 if y > 0 else -1) for x in (-1, 1)]
    for x in (-138, 0, 138): strut((x, -172, 309), (x, 172, 309), hbeam(12, 16, 1.6), S('blue2'))
    [strut((s * 138, e * 172, 268), (s * 138, e * 134, 301), sq(7), S(K), (1, 0, 0)) for s in (-1, 1) for e in (-1, 1)]
    for x in (-1, 1): box((x * 66.2, -185.4, 291), (131.6, 1.6, 34), S(K)); bolts((x * 69, -186.4, 291), 'y', 116, 14, 7, 2, r=.9, s=-1)
    soft(box((-30, -187.2, 290), (30, 2, 27), S('paint')), .4); sign((-30, -188.4, 291), -pi / 2, 20); tag((69, -186.6, 291), -pi / 2, 30, 16); soft(box((-104, -187.6, 291), (46, 2.6, 31), S('paint')), .6, 2); title('12', (-104, -189.1, 291), 'right', 25); strip((-134, -186.6, 271.6), (134, -186.6, 271.6), 'right', 'LedGreen', 2.4); G('Frame')
    for i in range(46): x0 = -146 + i * 6.4; box((x0 + 3.2, 96, 322 + (1.6 if i % 2 else 0)), (6.6, 172, .9), S(K)); (box((x0, 96, 322.8), (.9, 172, 2.4), S(K)))
    [strut((-140, y, 319), (140, y, 319), channel(5, 5), S('zinc2')) for y in (16, 96, 172)]; [bolt((x, y, 324), 'z', S('zinc'), .9) for x in range(-134, 140, 25) for y in (20, 96, 168)]
    lathe((-134, 60, 338), [(15, 0), (15, 190)], S('zinc2'), 'x', 30); lathe((-136, 60, 338), [(17.6, 0), (17.6, 2)], S('zinc2'), 'x', 30); ring((-136, 60, 338), 'x', 15.8, 12, b=.7, s=-1)
    for x in (-37, 37): lathe((x, 60, 250), [(26, 0), (26.6, 1), (26.6, 3), (11, 25), (11, 74)], S('zinc2'), 'z', 30); [lathe((x, 60, z), [(11, 0), (12.4, 0), (12.4, 2), (11, 2)], S('zinc2'), 'z', 30) for z in (276, 300)]; lathe((x, 60, 249.4), [(24, 0), (24, .6)], S('ink'), 'z', 30); lathe((x, 60, 325.6), [(17, 0), (17, 1.4), (12, 3)], S('dark'), 'z', 30); [tube([(x + a * 25, 60, 252), (x + a * 25, 60, 316)], .6, S('steel'), 6) for a in (-1, 1)]   # two hoods over the work: what the soldering gives off goes up here
    lathe((112, 60, 338), [(14, 0), (14, 6)], S('zinc2'), 'x', 30); soft(box((126, 60, 338), (22, 32, 32), S('zinc2')), .8); lathe((126, 60, 353), [(12, 0), (12, 34)], S('zinc2'), 'z', 28); lathe((126, 60, 392), [(17, 0), (17, 1.4), (2, 9)], S('zinc2'), 'z', 28); [strut((126 + 11 * cos(a), 60 + 11 * sin(a), 384), (126 + 14 * cos(a), 60 + 14 * sin(a), 393), sq(1.6, .6), S('zinc')) for a in (0, 2.09, 4.19)]; [tube([(126 + 12 * cos(a), 60 + 12 * sin(a), 382), (126 + 40 * cos(a), 60 + 40 * sin(a), 326)], .8, S('rubber'), 6) for a in (1.2, 2.6, 5.)]; [lathe((x, 60, 338), [(15, 0), (17.6, 0), (17.6, 2.4), (15, 2.4)], S('zinc2'), 'x', 30) for x in (-134, -72, -10, 53)]; lathe((56, 60, 338), [(15, 0), (22, 8), (22, 34), (15, 42)], S('dark'), 'x', 32); lathe((98, 60, 338), [(15, 0), (15, 6), (19, 16), (18, 16), (14, 7)], S('zinc2'), 'x', 30); [box((x, 60, 325), (8, 30, 6), S('dark')) for x in (-100, 0, 77)]
    G('Roof')
    # guards: sheets below, wire above
    for a, b in (((-131, 178), (-7, 178)), ((7, 178), (131, 178))): x, w = (a[0] + b[0]) / 2, b[0] - a[0]; soft(box((x, 178, 66), (w, 3, 84), S(K)), .5); [box((x + k * w / 4, 180, 66), (3, 2, 82), S(K)) for k in (-1, 0, 1)]; bolts((x, 179.6, 66), 'y', w - 8, 76, 5, 3); mesh_(a, b, 111, 214)
    for s in (-1, 1): soft(box((s * 138, 142, 66), (3, 60, 84), S(K)), .5); mesh_((s * 138, 112), (s * 138, 171), 111, 214); mesh_((s * 138, -171), (s * 138, -112), 111, 214); soft(box((s * 138, -142, 66), (3, 60, 84), S(K)), .5); bolts((s * 139.6, -142, 66), 'x', 52, 76, 3, 3, s=s); [strut((s * 138, e * 108, 23), (s * 138, e * 108, 216), sq(7), S(K), (1, 0, 0)) for e in (-1, 1)]; strut((s * 138, -108, 214), (s * 138, 108, 214), sq(7), S(K))
    sign((139.8, -142, 84), 0, 22, 'mind'); tag((139.8, -142, 48), 0, 24, 13)
    G('Guard')
    # overhead: two rails, a carriage across them, the head that comes down on the work
    for y in (-52, 30): strut((-131, y, 286), (131, y, 286), hbeam(10, 14, 1.4), S('dark')); strut((-128, y, 294.4), (128, y, 294.4), sq(3, 2.6), S('steel')); [strut((x, y, 294), (x, y, 302), sq(9, 9), S('dark'), (1, 0, 0)) for x in (-131, 0, 131)]
    G('Rails'); c = -2; soft(box((c, -11, 276), (44, 108, 12), S(K)), 1.4); [lathe((c + a * 15, y + b * 7.4, 283), [(4, 0), (4, 3)], S('steel'), 'y', 16) for a in (-1, 1) for y in (-52, 30) for b in (-1,)]; soft(box((c, -4, 236), (34, 34, 74), S('white')), 2.4, 2); box((c, -21.3, 242), (22, .8, 44), S('dark')); sign((c, -21.9, 254), -pi / 2, 12); tag((c, -21.9, 230), -pi / 2, 12, 8); G('Head', (c, -4, 276)); [lathe((c + s * 11, -4, 128), [(2.6, 0), (2.6, 74)], S('steel'), 'z', 14) for s in (-1, 1)]; lathe((c, -4, 126), [(5, 0), (5, 78)], S('steel'), 'z', 20)
    soft(box((c, -4, 122), (36, 28, 10), S('dark')), 1.); lathe((c, -4, 90), [(2, 0), (4.4, 3), (4.4, 14), (7, 16), (7, 28)], S('cast'), 'z', 20); G('Ram', (c, -4, 204), 0., 'Head'); motor((c + 24, -4, 244), (0, 0, 1), 8, 30, 'blue'); hose([(c + 10, 14, 268), (c + 30, 22, 262), (c + 52, 26, 272), (c + 74, 28, 278)], 2.2); G('Head'); [hose([(c - 14 + i * 5, 14, 210), (c - 16 + i * 5, 22, 176), (c - 12 + i * 5, 14, 128)], 1.1, ('black', 'red', 'blue')[i]) for i in range(3)]
    G('Ram')
    for y in (-96, 97): soft(box((0, y, 296), (232, 15, 6), S('white')), .8); [box((x, y, 292.7), (106, 10, .5), lit('Tube')) for x in (-57, 57)]
    [strut((-134, y + s * 9, 298), (134, y + s * 9, 298), sq(.9, 6), S('zinc')) for y in (128,) for s in (-1, 1)]; [box((x, 128, 295.4), (2, 18, .8), S('zinc')) for x in range(-130, 131, 13)]; [tube([(-134, 122 + 3 * k, 297), (-40, 122.6 + 3 * k, 297.6), (50, 121.6 + 3 * k, 297), (134, 122 + 3 * k, 297.4)], 1.3, S(('black', 'red', 'black', 'blue', 'black')[k]), 7) for k in range(5)]; [hose([(x, 124, 296), (x - 4, 122, 262), (x - 6, 116, 180), (x - 6, 104, 112), (x, 101, 88)], 1.9, ends=False) for x in (-66, 62)]
    G('Cables')
    # wire on its reels behind the robots, led over a wheel to the line
    for x in (-124, -62, 0, 62, 124): strut((x, 146, 23), (x, 146, 206), sq(6), S('dark'), (1, 0, 0))
    for z in (92, 168): lathe((-128, 146, z), [(2.2, 0), (2.2, 256)], S('steel'), 'x', 14); G('Rack'); [(reel((x, 146, z), 32, 34, m), G(f'Reel{i + 1 + 4 * (z > 100)}', (x, 146, z))) for i, (x, m) in enumerate(zip((-93, -31, 31, 93), ('copper', 'zinc', 'copper', 'black') if z < 100 else ('zinc', 'copper', 'copper', 'zinc')))]
    # before it: bowls that shake the parts into order, bins, the desk, light gates at the open side
    for x in (-14, 56): soft(box((x, -92, 40), (44, 44, 34), S('paint')), 1.2); lathe((x, -92, 57), [(12, 0), (12, 4), (18, 6), (27, 15), (28, 27), (29.4, 27), (29.4, 28.6), (26.6, 28.6), (25.6, 16), (14, 9), (.5, 11)], S('alu'), 'z', 40); [lathe((x + 17 * cos(t) * k, -92 + 17 * sin(t) * k, 70), [(1.8, 0), (1.8, 2), (.8, 2), (.8, 5)], S(('steel', 'copper', 'zinc')[i % 3]), 'z', 8) for i, (t, k) in enumerate([(random.uniform(0, 6.28), random.uniform(.2, 1.1)) for _ in range(26)])]; strut((x + 10, -66, 80), (x + 10, -34, 72), channel(9, 5, .6), S('alu')); tag((x, -114.4, 46), -pi / 2, 12, 7); [lathe((x + a * 18, -92 + b * 18, 22), [(3, 0), (3, 3)], S('rubber'), 'z', 10) for a in (-1, 1) for b in (-1, 1)]
    for k, z in enumerate((40, 68, 96)): soft(box((112, -148, z), (44, 34, 1.6), S('zinc2')), .3); [(soft(box((100 + 24 * i, -150, z + 7), (21, 30, 12), S(('graphite', 'panel')[(i + k) % 2])), .6), box((100 + 24 * i, -165.2, z + 7), (9, .5, 5), S(('figure', 'yellow', 'figure', 'nameplate')[(i + 2 * k) % 4])), box((100 + 24 * i, -150, z + 13.1), (18, 26, .4), S('ink')), [lathe((94 + 24 * i + 6 * a, -158 + 8 * b, z + 12), [(2, 0), (2, 3)], S(('steel', 'copper', 'zinc')[(a + b + k) % 3]), 'z', 8) for a in range(3) for b in range(3)]) for i in (0, 1)]
    [strut((x, y, 23), (x, y, 120), sq(4), S('zinc2'), (1, 0, 0)) for x in (89, 135) for y in (-133, -165)]
    cabinet((-104, -152, 23), -pi / 2, 60, 34, 100, 'paint', False); q = len(parts); soft(box((0, 0, 0), (10, 62, 40), S('dark')), 1.4); box((5.2, 0, 4), (.4, 50, 26), panel(3)); [lathe((5, -22 + i * 8.6, -14), [(2, 0), (2, 1), (1.4, 1.8)], S(('green', 'red', 'yellow', 'zinc', 'zinc', 'black')[i]), 'x', 12) for i in range(6)]; [o.data.transform(Matrix.Rotation(-.34, 4, 'Y')) for o in parts[q:]]; set_down(q, (-104, -152, 146), -pi / 2); box((-104, -148, 126), (30, 16, 10), S('dark')); stop((-68, -172, 100), -pi / 2); strut((-68, -168, 23), (-68, -168, 98), sq(5), S(K), (1, 0, 0)); plugpost()
    for x in (-34, 86): soft(box((x, -178, 80), (9, 9, 114), S(K)), 1.); box((x, -178, 133), (9.5, 9.5, 5), S(Y)); box((x + (4.7 if x < 0 else -4.7), -178, 82), (.6, 4, 92), S('ink')); [box((x + (5 if x < 0 else -5), -178, z), (.4, 1.6, 1.6), lit('LedGreen' if z < 130 else 'LedAmber')) for z in (48, 126, 132)]; box((x, -178, 24.4), (18, 14, 2), S(K))
    tower_light((138, -178, 317.4)); beacon((-138, -178, 317.4), 3.4); strut((70, -160, 23), (70, -160, 104), sq(5), S(K), (1, 0, 0)); box((70, -160, 24.2), (14, 12, 1.4), S(K)); bottle(70, -174.8, 44, 1); service([(-66, -160, 26), (-66, -160, 12), (-149, -160, 12), (-149, -160, 372)], (9, 0, 0)); G('Front')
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
    [weld([(x + e * 1.8, s * 84.4, 25.8), (x + e * 1.8, s * 84.4, 55)]) for x in (-42, -14, 14, 42) for s in (-1, 1) for e in (-1, 1)]; [weld([(-46, s * 84.3, 25.8), (46, s * 84.3, 25.8)], 1.) for s in (-1, 1)]; [weld([(s * 46.2, -84, 25.8), (s * 46.2, 84, 25.8)], 1.) for s in (-1, 1)]; [weld([(s * 46.6, y + e * 2.3, 25.8), (s * 46.6, y + e * 2.3, 54)]) for s in (-1, 1) for y in (-78, -48, 48, 78) for e in (-1, 1)]
    for s in (-1, 1): soft(box((0, s * 45, 58), (92, 34, 5), S('steel')), .5); [box((0, s * y, 60.7), (92, 2, .5), S('ink')) for y in (36, 46, 56)]
    box((0, 0, 60.4), (92, 50, .9), S('rubber')); [lathe((x, -25, 57.4), [(2.4, 0), (2.4, 50)], S('zinc'), 'y', 12) for x in (-40, -30, 30, 40)]; soft(box((0, 0, 59.4), (48, 58, 5), S('tool')), .8); [soft(box((x, 0, 62.3), (3.4, 40, 1.6), S('tool')), .6) for x in (-12, -4, 4, 12)]; [bolt((x * 21, y * 26, 61.9), 'z', S('zinc'), 1.4) for x in (-1, 1) for y in (-1, 1)]; [lathe((x * 19, y * 23, 63), [(2, 0), (2, 15), (1.2, 16.4)], S('zinc'), 'z', 14) for x in (-1, 1) for y in (-1, 1)]; G('Bed')
    # thick columns, bright where the ram runs; nuts as big as a head
    for x in (-1, 1):
        for y in (-1, 1):
            c = (x * 37, y * 66); lathe((*c, 56), [(9.4, 0), (9.4, 262), (8.6, 263)], S('steel'), 'z', 36); [lathe((*c, z), [(14.6, 0), (15.6, 1), (15.6, 9), (14.6, 10)], S(N), 'z', 6, .4) for z in (57.6, 232, 302)]; lathe((*c, 67.6), [(12.4, 0), (12.4, 6), (10, 8)], S(N), 'z', 28); lathe((*c, 75.6), [(10.4, 0), (10.4, 16)], S('hazard'), 'z', 28)
    G('Columns')
    # the crown: two side plates of three fingers' thickness with holes cut in them, a box between, ribs, all of it welded; hooks, the main cylinder on top and two that draw the ram up again
    soft(box((0, 0, 272), (88, 160, 56), S(K)), 1.2); box((0, 0, 243.4), (106, 178, 3.8), S(K)); box((0, 0, 300.8), (106, 178, 3.2), S(K))
    for s in (-1, 1): # the long sides, where the belt passes under
        x = s * 48; soft(box((x, 0, 272), (8, 172, 53), S(K)), .8); [weld([(x + s * 4, -86, zz), (x + s * 4, 86, zz)], 1.1) for zz in (246, 298.6)]
        for y in (-84, -30, 30, 84): plate([(0, 245.4), (0, 299), (s * 4.6, 299), (s * 1.4, 262), (s * 4.6, 245.4)][::s], -1.6, 1.6, S(K)).data.transform(Matrix.Translation((s * .52, y * .01, 0))); [weld([(s * 52, y + e * 2, 246), (s * 52, y + e * 2, 298)]) for e in (-1, 1)]
        for y in (-57, 57): lathe((x + s * 4, y, 272), [(16, 0), (16, 1.4 * s), (12.6, 1.4 * s), (12.6, .2 * s)][::s], S(K), 'x', 28); lathe((x + s * 4.1, y, 272), [(12.6, 0), (12.6, .3 * s)][::s], S('ink'), 'x', 24); [box((x + s * 4.9, y, 272 + e * 5), (.8, 23, 1.6), S('zinc')) for e in (-1.2, 0, 1.2)]; ring((x + s * 5.4, y, 272), 'x', 14.3, 8, b=.8, s=s)   # hand holes behind a grille
        lathe((x + s * 4, 0, 272), [(13, 0), (13, 2 * s), (9, 2 * s), (9, 9 * s), (11.4, 9 * s), (11.4, 11.4 * s), (.5, 11.8 * s)][::s], S(N), 'x', 28); ring((x + s * 6, 0, 272), 'x', 11, 8, b=.9, s=s)   # a stub to sling it by
    for s in (-1, 1): # the ends: a bolted hatch between four ribs
        y = s * 80; soft(box((0, s * 82, 272), (88, 8, 53), S(K)), .8); [soft(box((x, s * 87, 272), (3.4, 4, 52), S(K)), .4) for x in (-46, -21, 21, 46)]; [weld([(x + e * 2, s * 86, 246), (x + e * 2, s * 86, 298)]) for x in (-46, -21, 21, 46) for e in (-1, 1)]; [weld([(-46, s * 86.2, zz), (46, s * 86.2, zz)], 1.) for zz in (246, 298.4)]
        soft(box((0, s * 86.6, 272), (34, 1.6, 42), S(K)), .5); bolts((0, s * 87.4, 272), 'y', 29, 37, 4, 5, r=.95, s=s); lathe((0, s * 87.4, 263), [(1., 0), (1., 3 * s)][::s], S('zinc'), 'y', 8); strut((-6, s * 90.6, 263), (6, s * 90.6, 263), sq(1.6), S('zinc'))
    [box((0, s * 89.4, 247), (106, .7, 7), S('hazard')) for s in (-1, 1)]; [box((s * 53.4, 0, 247), (.7, 178, 7), S('hazard')) for s in (-1, 1)]; sign((-33, -86.4, 276), -pi / 2, 15, 'mind'); tag((33, -86.2, 278), -pi / 2, 18, 12); tag((-33, 86.2, 278), pi / 2, 18, 12)
    [tube(arc((x * 40, y * 30 - 7, 302), (x * 40, y * 30, 323), (x * 40, y * 30 + 7, 302), 10), 1.8, S('dark'), 8) for x in (-1, 1) for y in (-1, 1)]
    lathe((0, 0, 302), [(31, 0), (31, 5), (25, 5), (25, 40), (28, 40), (28, 47), (20, 49), (.5, 49)], S('dark'), 'z', 44); ring((0, 0, 307), 'z', 28, 16, b=1.8); hoop(25.4, 307.6, .9, 'weld'); [lathe((0, 0, zz), [(25, 0), (26, .4), (26, 2.4), (25, 2.8)], S('zinc'), 'z', 40) for zz in (316, 332)]; ring((0, 0, 349), 'z', 24.4, 14, b=1.2); lathe((0, 0, 351), [(6, 0), (6, 5), (3.4, 6), (3.4, 8)], S(N), 'z', 16)
    for s in (-1, 1): lathe((0, s * 54, 302), [(12, 0), (12, 3), (8.6, 3), (8.6, 34), (10, 34), (10, 38), (.5, 39)], S('dark'), 'z', 28); ring((0, s * 54, 305), 'z', 10.4, 8, b=.9)
    lathe((0, 0, 232), [(27, 0), (27, 11)], S(N), 'z', 36); ring((0, 0, 232), 'z', 23, 12, b=1.2, s=-1); [lathe((0, s * 54, 236), [(11, 0), (11, 7)], S(N), 'z', 24) for s in (-1, 1)]; [lathe((s * 24, -62, 239.4), [(4.4, 0), (4.4, 2)], lit('Tube'), 'z', 18) for s in (-1, 1)]; G('Crown')
    # the ram, up: its slab and guides, rods, the upper die. It comes down by 52
    z = 162; soft(box((0, 0, z), (92, 164, 34), S(K)), 2.4, 2); [soft(box((x, s * 83.4, z), (4, 4, 30), S(K)), .5) for x in (-20, 0, 20) for s in (-1, 1)]; box((0, -85.8, z - 9), (88, .7, 11), S('hazard')); box((0, 0, z + 18), (70, 110, 3), S(K)); [weld([(x + e * 2.4, s * 82.6, z - 15), (x + e * 2.4, s * 82.6, z + 15)]) for x in (-20, 0, 20) for s in (-1, 1) for e in (-1, 1)]; [(soft(box((s * 46.4, y, z), (2, 26, 22), S(K)), .5), bolts((s * 47.4, y, z), 'x', 21, 17, 3, 3, r=.8, s=s)) for s in (-1, 1) for y in (-22, 22)]; [weld([(-35, s * 55, z + 19.6), (35, s * 55, z + 19.6)]) for s in (-1, 1)]; q_ = len(parts); beam([(-5, 0), (5, 0), (5, 14), (9, 14), (0, 24), (-9, 14), (-5, 14)], 0, .5, S('white')); [o.data.transform(Matrix.Rotation(pi, 4, 'X')) for o in parts[q_:]]; set_down(q_, (0, -83.4, z + 14), -pi / 2)
    for x in (-1, 1):
        for y in (-1, 1): lathe((x * 37, y * 66, z - 24), [(12, 0), (14.4, 1), (14.4, 6), (13, 7), (13, 41), (14.4, 42), (14.4, 47), (11, 49)], S(N), 'z', 32); ring((x * 37, y * 66, z + 23), 'z', 13, 8, b=.7)
    lathe((0, 0, z + 19), [(24, 0), (24, 5), (15.6, 7), (15.6, 122)], S('steel'), 'z', 40); ring((0, 0, z + 24), 'z', 20.4, 12, b=1.3); [lathe((0, s * 54, z + 19), [(9, 0), (9, 4), (5, 5), (5, 122)], S('steel'), 'z', 22) for s in (-1, 1)]
    soft(box((0, 0, z - 20), (72, 84, 7), S('steel')), .6); soft(box((0, 0, z - 28), (48, 56, 10), S('tool')), .8); [soft(box((x, 0, z - 34.4), (4.4, 40, 3.6), S('tool')), 1., 2) for x in (-16, -8, 0, 8, 16)]; [bolts((0, 0, z - 23.4), 'z', 62, 74, 3, 3, r=1.5, s=-1)]; [lathe((x * 19, y * 23, z - 36), [(3.6, 0), (3.6, 4)], S('copper'), 'z', 16) for x in (-1, 1) for y in (-1, 1)]; [strut((s * 48, -46, z - 14), (s * 48, -46, z + 14), sq(2, 5), S('yellow')) for s in (-1, 1)]; G('Ram', (0, 0, z))
    # what it works on: a bar as it comes from the furnace at the way in, the plate at the way out, bright from the dies, wide and thin, four ribs pressed in it; arms that hand them on
    beam([(-9, 0), (9, 0), (7.4, 11), (-7.4, 11)], -21, 21, S('hot')).data.transform(Matrix.Translation((-.33, 0, .626)) @ Matrix.Rotation(pi / 2, 4, 'Z')); G('Plate', (-33, 0, 62.4))
    soft(box((35, 0, 63.4), (32, 44, 1.6), S('bright')), .5); [soft(box((35 + x, 0, 64.6), (3.6, 36, 1.8), S('bright')), .8, 2) for x in (-12, -4, 4, 12)]; G('Part', (33, 0, 62.7))
    for s in (-1, 1): strut((-44, s * 30.6, 66), (44, s * 30.6, 66), sq(3.4, 5), S('yellow')); [soft(box((x, s * 26, 66), (5, 8, 3), S('alu')), .4) for x in (-40, -26, 26, 40)]
    G('Transfer', (0, 0, 66)); mouth(-1, 0, K, 40); mouth(1, 0, K, 40); signal((-68, 0, 112), pi, 'LampGreen', 3.2); signal((68, 0, 112), 0, 'Amber', 3.2); G('Mouths')
    # the guard in front, drawn up so that one sees the work; the curtain of light keeps hands out
    for s in (-1, 1): strut((s * 50, -96, 23), (s * 50, -96, 238), channel(5, 6, 1.), S(K), (1, 0, 0)); box((s * 50, -96, 24.4), (16, 16, 2.4), S(K)); strut((s * 50, -96, 236), (s * 50, -87, 246), sq(5), S(K), (1, 0, 0)); box((s * 45.6, -98, 96), (1, 3, 70), S('ink')); [box((s * 45, -98, zz), (.4, 1.6, 1.6), lit('LedGreen')) for zz in (64, 128)]
    strut((-50, -96, 236), (50, -96, 236), sq(5, 6), S(K)); G('GuardFrame'); q = len(parts)
    [strut((-45, 0, zz), (45, 0, zz), sq(3), S('yellow2')) for zz in (-24, 24)]; [strut((s * 45, 0, -24), (s * 45, 0, 24), sq(3), S('yellow2'), (1, .01, 0)) for s in (-1, 1)]; [strut((x, 0, -24), (x, 0, 24), sq(.7), S('dark'), (1, .01, 0)) for x in range(-39, 45, 6)]; [strut((-45, 0, zz), (45, 0, zz), sq(.7), S('dark')) for zz in (-16, -8, 0, 8, 16)]; soft(box((0, -2.4, -20), (30, 2, 4), S('black')), .8); set_down(q, (0, -96, 208)); G('Guard', (0, -96, 208))
    # behind: a tank of oil, two pumps, bottles of pressure, a block of valves, a cooler; pipes up the back to the cylinders
    soft(box((0, 124, 56), (112, 46, 66), S(K)), 1.6); box((0, 124, 90), (118, 52, 2.4), S(K)); [bolts((0, 124 + s * 23, 91.2), 'z', 106, 0, 8, 1, r=.8) for s in (-1, 1)]; [lathe((s * 30, 147, 54), [(14, 0), (14, 2), (12, 3)], S(K), 'y', 26) for s in (-1, 1)]; [ring((s * 30, 149, 54), 'y', 12.6, 10, b=.8) for s in (-1, 1)]; box((0, 147.4, 62), (4, 1, 34), lit('Level')); lathe((46, 136, 91), [(5, 0), (5, 3), (3.4, 4), (3.4, 7)], S('black'), 'z', 18); [(seam((0, 124, 56), (112, 46, 66), f, .7)) for f in ('+y', '-x', '+x')]; [(soft(box((s * 56.6, 124, 58), (1.6, 34, 44), S(K)), .5), bolts((s * 57.4, 124, 58), 'x', 29, 39, 3, 4, r=.8, s=s)) for s in (-1, 1)]; pipe([(66, 112, 44), (66, 112, 34), (56, 112, 34)], 2.2, 'zinc', 5, 10); wheel((66, 112, 48), (0, 0, 1), 5, 'blue')
    for s in (-1, 1): motor((s * 30, 118, 118), (0, 0, 1), 13, 46, 'blue'); lathe((s * 30, 118, 91), [(15, 0), (15, 4), (10, 5), (10, 23), (15, 24), (15, 27)], S(N), 'z', 26); ring((s * 30, 118, 95), 'z', 12.6, 8, b=.9)
    for i in range(3): x = -20 + i * 20; lathe((x, 140, 92), [(3, 0), (7, 5), (8, 10), (8, 84), (6, 91), (3, 94), (3, 99)], S('red' if i == 1 else 'blue'), 'z', 24)
    [box((0, 140, zz), (62, 19, 2.4), S('zinc')) for zz in (116, 160)]; soft(box((0, 96, 190), (54, 18, 30), S('alu')), .8); [(lathe((-18 + i * 12, 105, 196), [(4, 0), (4, 12), (3, 13)], S('dark'), 'y', 16), lathe((-18 + i * 12, 105, 182), [(2.6, 0), (2.6, 3)], S('zinc'), 'y', 6)) for i in range(4)]; box((0, 91, 172), (60, 8, 4), S(K)); gauge((-18, 96, 210), pi / 2, 5); gauge((18, 96, 210), pi / 2, 5)
    pipe([(-30, 106, 96), (-40, 100, 96), (-40, 100, 184), (-27, 96, 184)], 2.6, 'zinc', 7, 12); pipe([(30, 106, 96), (40, 100, 96), (40, 100, 184), (27, 96, 184)], 2.6, 'zinc', 7, 12); pipe([(-10, 96, 204), (-10, 96, 330), (-10, 24, 330)], 4.4, 'zinc', 14, 16); pipe([(12, 96, 204), (12, 96, 318), (12, 62, 318)], 2.6, 'zinc', 9, 12)
    for s, c in ((1, 'red'), (-1, 'blue')): # up the outside of the crown and in to the main cylinder
        pipe([(s * 27, 92, 194), (s * 61, 92, 194), (s * 61, 92, 322), (s * 61, 30, 322), (s * 61, 0, 326), (s * 24, 0, 326)], 3.4, 'zinc2', 11, 14); [lathe((s * 61, 92, zz), [(4., 0), (4., 7)], S(c), 'z', 16) for zz in (208, 288)]; [clamp((s * 61, 92, zz), 3.4, (-s * 14, -6, 0)) for zz in (252, 280)]; lathe((s * 61, 92, 226), [(5.6, 0), (5.6, 2), (4.6, 2), (4.6, 10), (5.6, 10), (5.6, 12)], S(N), 'z', 18); wheel((s * 69, 92, 232), (s, 0, 0), 5.4, c); lathe((s * 61, 92, 232), [(1.4, 0), (1.4, 8 * s)][::s], S('steel'), 'x', 8)
        [lathe((s * 61, yy, 322), [(4., 0), (4., 6)], S(c), 'y', 16) for yy in (52,)]; [strut((s * 52, yy, 302), (s * 61, yy, 318), sq(3, 1.2), S('dark')) for yy in (68, 36)]
    G('Pumps')
    [hose([(x, 92, 180), (x, 96, 150), (x * 1.1, 92, 128), (x, 86, 142), (x, 80, z)], 2., 'black', 9) for x in (-24, -16, 16, 24)]; hose([(22, 0, 336), (40, -20, 344), (44, -50, 330), (12, -56, 326)], 2.4, 'black', 9); G('Hoses')
    # in front: a low desk, so that one sees over it to the work, dies in their rack; where the player's wire comes in
    cabinet((40, -130, 23), -pi / 2, 46, 26, 40, 'paint', False); q = len(parts); soft(box((0, 0, 0), (7, 44, 28), S('dark')), 1.2); box((3.7, 4, 1), (.4, 30, 18), panel(1)); [lathe((3.5, -16.4, 9 - i * 7), [(2.4, 0), (2.4, 1), (1.8, 2)], S(('green', 'red', 'yellow')[i]), 'x', 14) for i in range(3)]; [o.data.transform(Matrix.Rotation(-.62, 4, 'Y')) for o in parts[q:]]; set_down(q, (40, -130, 74), -pi / 2)
    stop((26, -144, 50), -pi / 2)
    soft(box((0, 60, 94), (54, 1.6, 54), S('white')), .5); [bolts((0, 59, 94), 'y', 46, 46, 3, 3, r=.8, s=-1)]; soft(box((0, 57, 118), (52, 7, 6), S('white')), .8); box((0, 53.2, 118), (47, .5, 4), lit('Tube')) # a pale splash screen and a light behind the dies: the work stands out before it
    strut((-54, -140, 23), (-54, -140, 52), sq(8), S('yellow2'), (1, 0, 0)); box((-54, -140, 24), (18, 14, 2), S('yellow2')); soft(box((-54, -140, 65), (24, 14, 30), S('paint')), .8); bolts((-54, -147.1, 65), 'y', 19, 25, 2, 2, r=.7, s=-1); hose([(-54, -133, 58), (-54, -124, 48), (-48, -118, 36), (-40, -116, 24)], 1.8)
    [soft(box((-30, -112, 26 + i * 9), (28 - 3 * i, 20 - i, 8), S('steel')), .7) for i in range(2)]; G('Front')
    # on top: a rail, the lamp, a ladder up the back corner
    rail([(-50, 84), (-50, -84), (50, -84), (50, 84)], 302, h=52, mat='yellow2'); lamp((50, -84, 362), -pi / 2 + .3, .8); rod((50, -84, 352), (50, -84, 358), 1.6, 'zinc'); tower_light((-50, -84, 354)); beacon((-50, 84, 355), 3.); ladder(58, 108, 92, 350, 0, 'yellow2'); G('Top')
APART = dict(PressBig=dict(Ram='PressRam', Guard='PressGuard'), SmelterBig=dict(Stream='SmelterStream', IngotSet='SmelterBars', MouldGate='SmelterGate'))
def cut(c, keep): # leaves the faces whose body is wanted
    b = bmesh.new(); b.from_mesh(c.data); L = b.faces.layers.int['body']; bmesh.ops.delete(b, geom=[f for f in b.faces if not keep(f[L])], context='FACES'); b.to_mesh(c.data); b.free()
def alone(p): # wears the sheet of its machine, so no pictures of its own
    bpy.ops.object.select_all(action='DESELECT'); p.hide_set(False); p.select_set(True); bpy.ops.export_scene.gltf(filepath=str(works.OUT / f'{p.name}.glb'), export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_image_format='NONE')
LOOSE = {'Lid', 'Electrode', 'Door', 'Stream', 'Mould', 'MouldGate', 'IngotHot', 'IngotSet', 'Ore', 'Tip', 'Ram', 'Head', 'Plate', 'Part', 'Transfer', 'Reel', 'Pallet', 'Guard'} | {N + g for N in 'AB' for g in ('Turret', 'Arm', 'Fore', 'Grip', 'Held')}
# the number once more at the back, so that one knows from there too which machine it is: number, where on a flat wall, or with a plate of its own on what carries it (width, height, the stays behind it, how far the number is off its middle: a ladder)
REAR = dict(FuelGenBig=('01', (-26, 195, 200), 36), CoalGenBig=('02', (-2, 193, 200), 36), BioGenBig=('04', (106, 193, 180), 36), BatteryBig=('05', (-26, 67, 200)), SynthBig=('14', (-26, 185, 200)), ServerBig=('15', (-26, 127, 196)), PumpBig=('18', (98, 125, 128)), ForesterBig=('22', (-30, 187.8, 108), (50, 32)), DronePortBig=('23', (-26, 127, 172)), OilRigBig=('17', (-178, 55, 108)),
    SmelterBig=('11', (8, 194.8, 160), (50, 32)), AssemblerBig=('12', (0, 186.4, 296), (50, 32)), RefineryBig=('16', (-72, 144, 208), (50, 32), 8), TankBig=('19', (6, 138.2, 150), (104, 34), 0, 32), BoosterBig=('21', (0, 19.6, 286), (50, 32)))
def rear(name):
    if name not in REAR: return
    no, (x, y, z), *own = REAR[name]
    big = own.pop() if own and isinstance(own[0], int) else 23 if own else 28; aside = own.pop() if own[2:] else 0
    if own:
        w, h = own[0]; soft(box((x, y - 1.3, z), (w, 2.6, h), S('paint')), .6, 2); [bolt((x + a * (w / 2 - 3), y, z + b * (h / 2 - 3)), 'y', S('zinc'), .9) for a in (-1, 1) for b in (-1, 1)]
        if any(own[1:]): [box((x + a * 10, y - 2.4 - own[1] / 2, z + b * 9), (4, own[1], 4), S('dark')) for a in (-1, 1) for b in (-1, 1)]
    title(no, (x + aside, y + .4, z), 'left', big); G('Rear')
def go(): # as works.go, and taken apart for the film
    for name, (make, size) in pieces.items():
        if works.only and name not in works.only: continue
        GROUPS.clear(); [steel.made.pop(k) for k in list(steel.made) if isinstance(k, tuple)]; steel.MARKS[:] = USED.get(name, ()); works.random.seed(sum(map(ord, name))); make(); rear(name); steel.MOVING = {k[0] for g, k in GROUPS.items() if g in APART.get(name, ()) or g in LOOSE or g.rstrip('0123456789') in LOOSE}; o = one(name, works.OUT / 'sheets', size); o.hide_set(False)
        if os.environ.get('WW_FILM'): film(o, Path(os.environ['WW_FILM']) / f'Film_{name}.glb')
        if name == 'AssemblerBig': # its robots again as models for the game to move, and the cell without them; the still one stays whole until the game does so
            cell = o.copy(); cell.data = o.data.copy(); cell.name = cell.data.name = 'GX_AssemblerBigCell'; bpy.context.scene.collection.objects.link(cell); take = {GROUPS[N + g][0] for N in 'AB' for g in ('Turret', 'Arm', 'Fore', 'Grip', 'Held')}; cut(cell, lambda k: k not in take); cell.data.attributes.remove(cell.data.attributes['body']); alone(cell); bpy.data.objects.remove(cell)
            for N in 'AB':
                for g in ('Turret', 'Arm', 'Fore', 'Grip', 'Held'):
                    k, at, yaw = GROUPS[N + g][:3]; p = o.copy(); p.data = o.data.copy(); p.name = p.data.name = f'GX_Big{g}{N}'; bpy.context.scene.collection.objects.link(p); cut(p, lambda q: q == k); p.data.attributes.remove(p.data.attributes['body']); p.data.transform(Matrix.Rotation(-yaw, 4, 'Z') @ Matrix.Translation(Vector(at) * -.01)); alone(p); bpy.data.objects.remove(p); print('ARM', f'Big{g}{N}', [round(v, 1) for v in at], round(yaw, 4))
        if name in APART: # these move in the game: models of their own that wear the machine's sheet, as the wheel of the miner does (bigdrill.py); each hangs at the pivot named in GROUPS
            for g, title in APART[name].items():
                k, at = GROUPS[g][:2]; ram = o.copy(); ram.data = o.data.copy(); ram.name = ram.data.name = 'GX_' + title; bpy.context.scene.collection.objects.link(ram); ram.hide_set(False)
                for c, keep in ((o, False), (ram, True)): b = bmesh.new(); b.from_mesh(c.data); L = b.faces.layers.int['body']; bmesh.ops.delete(b, geom=[f for f in b.faces if (f[L] == k) != keep], context='FACES'); b.to_mesh(c.data); b.free()
                ram.data.attributes.remove(ram.data.attributes['body']); ram.data.transform(Matrix.Translation(Vector(at) * -.01)); bpy.ops.object.select_all(action='DESELECT'); ram.select_set(True); bpy.ops.export_scene.gltf(filepath=str(works.OUT / f'GX_{title}.glb'), export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_image_format='NONE', export_vertex_color='ACTIVE'); print('APART', title, tuple(at), len(ram.data.polygons), [m.name for m in ram.data.materials]); bpy.data.objects.remove(ram)
            o.data.attributes.remove(o.data.attributes['body'])
        elif 'body' in o.data.attributes: o.data.attributes.remove(o.data.attributes['body'])
        if name != 'SmelterInside': send([o], works.OUT / f'GX_{name}.glb')
        bpy.data.objects.remove(o)
if __name__ == '__main__': go()
