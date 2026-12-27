"""The works of today: machines inside clean covers, large, with doors, steps and screens at the size of people.
  blender -b -P Art/blender/modern.py [-- names]       WW_QUICK=1: a look only
Writes Art/genesis/works/GX_<Name>.glb, as works.py does. Centimetres, X forward, Blender's Y: in the game it is -Y.
Three darks to a machine: covers of black metallic (paint), gunmetal (white, gloss, panel), a flat black frame (dark); one accent (yellow) where hands and feet must take care."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bigworks import *
import bigworks, works
pieces.clear()
bigworks.APART['PressNew'] = dict(Ram='PressNewRam', Guard='PressNewGuard'); bigworks.APART['FuelGenBig'] = dict(FanA='FuelGenFanA', FanB='FuelGenFanB', Wheel='FuelGenWheel', Flap='FuelGenFlap', Beacon='FuelGenBeacon', Ready='FuelGenReady', Run='FuelGenRun')   # what turns, and what lights up by itself, in the game
SEAM = 1.2   # the dark line between two covers

def cover(w, h, kind='plain', mat='paint'): # one cover, its back at x 0, its middle at y 0, z 0, looking along +X
    w, h = w - SEAM, h - SEAM; mat = 'panel' if kind in ('vent', 'grille') else mat
    if kind in ('vent', 'grille'): # blades in a frame of graphite, the dark behind them
        box((.4, 0, 0), (.8, w - 4, h - 4), S('ink')); [soft(box((1.8, s * (w / 2 - 2.4), 0), (3.6, 4.8, h), S(mat)), .8, 2) for s in (-1, 1)]; [soft(box((1.8, 0, s * (h / 2 - 2.4)), (3.6, w - 9.6, 4.8), S(mat)), .8, 2) for s in (-1, 1)]
        n = max(3, round((h - 9.6) / 14)); d = (h - 9.6) / n; [box((1.2, 0, -(h - 9.6) / 2 + (i + .5) * d), (1.5, w - 9.6, d * .98), S('dark'), (0, -.34, 0)) for i in range(n)]   # broad blades: narrow ones run into waves ten metres off
        m = round(w / 70); [box((2.2, -w / 2 + (i + 1) * w / (m + 1), 0), (1.6, 1.6, h - 9.6), S('dark')) for i in range(m)]; return
    if mat == 'paint': mat = random.choice(('paint', 'paint2', 'paint3'))
    bowed(soft(box((1.5, 0, 0), (3., w, h), S(mat)), .9, 2))
    if kind == 'hatch': soft(box((3.1, 0, h * .18), (.5, 26, 7), S('dark')), .2); strut((4.4, -9, h * .18), (4.4, 9, h * .18), sq(1.4, 1.6), S('alu')); [box((3.8, y, h * .18), (1.4, 1.4, 1.4), S('alu')) for y in (-8, 8)]
    if kind == 'door': # a sunk handle, two hinges
        y = -w / 2 + 11; z = min(0, 6 - h * .04); soft(box((3.4, y, z), (1.2, 8, 26), S('dark')), .3); soft(strut((5.2, y, z - 9), (5.2, y, z + 9), sq(1.8, 1.4), S('alu'), (1, 0, 0)), .3); [box((4.5, y, z + s * 8), (1.6, 1.6, 1.6), S('alu')) for s in (-1, 1)]; lathe((3.2, y, z - 16.5), [(1.5, 0), (1.5, .5), (1.2, .7)], S('steel'), 'x', 14)
        [lathe((3.2, w / 2 - 2.6, s * h * .36 - 5), [(1.5, 0), (1.5, 10)], S('dark'), 'z', 12) for s in (-1, 1)]
def bowed(o, n=6): # no sheet is flat: up to two millimetres in at its middle, never out, or it would swallow what is written on it, so that each one mirrors another piece of the sky
    me = o.data; b = bmesh.new(); b.from_mesh(me); f = max(b.faces, key=lambda f: f.calc_area() * (f.normal.x > .9)); q = [v.co.copy() for v in f.verts]; (y0, y1), (z0, z1) = ((min(c[i] for c in q), max(c[i] for c in q)) for i in (1, 2)); x = q[0].x; bmesh.ops.delete(b, geom=[f], context='FACES_ONLY')
    a, s, t = -random.uniform(.0005, .0022), random.uniform(-.25, .25), random.uniform(-.25, .25); at = [[b.verts.new((x + a * (1 - u * u) * (1 - v * v) * (1 + s * u + t * v), (y0 + y1) / 2 + u * (y1 - y0) / 2, (z0 + z1) / 2 + v * (z1 - z0) / 2)) for v in [2 * j / n - 1 for j in range(n + 1)]] for u in [2 * i / n - 1 for i in range(n + 1)]]
    for i in range(n):
        for j in range(n): b.faces.new((at[i][j], at[i + 1][j], at[i + 1][j + 1], at[i][j + 1])).smooth = True
    b.to_mesh(me); b.free(); return o
DOORS = []   # where each door is, its yaw and size, for doors.py
def wall(face, at, cols, rows): # covers side by side: at = the lower corner on their left as one looks at them; cols [width], rows [(height, [kind, ...])] from below
    yaw = FACE[face]; R = Matrix.Rotation(yaw, 3, 'Z'); z = at[2]
    for h, kinds in rows:
        y = 0
        for w, k in zip(cols, kinds):
            if k: q = len(parts); k, _, m = k.partition(':'); cover(w, h, k, m or 'paint'); k == 'door' and DOORS.append((Vector((at[0], at[1], z + h / 2)) + R @ Vector((0, y + w / 2, 0)), yaw, w, h)); set_down(q, Vector((at[0], at[1], z + h / 2)) + R @ Vector((0, y + w / 2, 0)), yaw)
            y += w
        z += h
def plate_(at, face, w, h, *lines): # the maker's plate one can read: (left, right) in each line, engraved
    q = len(parts); soft(box((.25, 0, 0), (.6, w, h), S('nameplate')), .15); n = len(lines); step = h * .84 / n
    for i, pair in enumerate(lines):
        for t, side in [q for q in zip(pair, (-1, 1)) if q[0]]:
            c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = min(step * (.0086 if i == 0 else .0074), w * .88 / (len(pair[0]) + len(pair[1]) + 2) / 64); c.align_x = 'LEFT' if side < 0 else 'RIGHT'; c.align_y = 'CENTER'; c.resolution_u = 2; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
            me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); mesh([(.58, v.co.x * 100 + side * w * .44, v.co.y * 100 + h * .42 - step * (i + .5)) for v in me.vertices], [tuple(p.vertices) for p in me.polygons], S('ink'))
        if i < n - 1: box((.57, 0, h * .42 - step * (i + 1)), (.06, w * .9, h * .012), S('ink'))
    [lathe((.4, y * w * .475, z * h * .44), [(.4, 0), (.3, .25)], S('steel'), 'x', 6) for y in (-1, 1) for z in (-1, 1)]; set_down(q, at, FACE[face])
def eye(at): tube(arc(Vector(at) + Vector((-6, 0, 0)), Vector(at) + Vector((0, 0, 17)), Vector(at) + Vector((6, 0, 0)), 10), 1.7, S('dark'), 8); box(Vector(at) + Vector((0, 0, .8)), (22, 8, 1.6), S('dark')) # to lift it by
def desk(at, face, w=62, h=40, i=1): # a large dark screen in a slim frame, at the height of the eyes
    q = len(parts); soft(box((2.2, 0, 0), (4.4, w, h), S('ink')), 1.4, 2); box((4.5, 0, 1), (.3, w - 6, h - 8), panel(i)); [box((4.6, s * (w / 2 - 2.6), 1), (.7, .9, h - 6.4), S('ink')) for s in (-1, 1)]; [box((4.6, 0, 1 + s * (h / 2 - 3.6)), (.7, w - 4.4, .9), S('ink')) for s in (-1, 1)]; set_down(q, at, FACE[face])
def fan(at, r, name): # a wide fan under its guard, looking up
    lathe(at, [(r + 7, 0), (r + 7, 5), (r + 1, 16), (r - 1.4, 16), (r - 1.4, 1)], S('dark'), 'z', 48); lathe(Vector(at) + Vector((0, 0, .6)), [(r - 1.4, 0), (r - 1.4, .5)], S('ink'), 'z', 40); lathe(Vector(at) + Vector((0, 0, 4)), [(r * .22, -3.6), (r * .22, 7), (r * .13, 9)], S('dark'), 'z', 24)
    G('Body')
    for a in [2 * pi * k / 7 for k in range(7)]: q = len(parts); box((r * .58, 0, 0), (r * .76, r * .34, .9), S('alu'), (.45, 0, 0)); set_down(q, Vector(at) + Vector((0, 0, 7)), a)
    G(name, tuple(Vector(at) + Vector((0, 0, 7))))
    [tube([Vector(at) + Vector((k * cos(t), k * sin(t), 15.4)) for t in [2 * pi * j / 40 for j in range(41)]], .5, S('dark'), 5) for k in (r * .25, r * .5, r * .75)]; [strut(Vector(at) + Vector((cos(t) * -r, sin(t) * -r, 14.6)), Vector(at) + Vector((cos(t) * r, sin(t) * r, 14.6)), sq(1.2, 1.2), S('dark')) for t in (0, pi / 3, 2 * pi / 3)]
def frame(x0, x1, y0, y1, z0, z1, w=9): # posts and beams of graphite, a finger behind the covers' faces
    X, Y_ = (x0 + w / 2, x1 - w / 2), (y0 + w / 2, y1 - w / 2)
    [soft(box((x, y, (z0 + z1) / 2), (w, w, z1 - z0), S('dark')), .8) for x in X for y in Y_]; [box(((x0 + x1) / 2, y, z), (x1 - x0 - 2 * w, w, w), S('dark')) for y in Y_ for z in (z0 + w / 2, z1 - w / 2)]; [box((x, (y0 + y1) / 2, z), (w, y1 - y0 - 2 * w, w), S('dark')) for x in X for z in (z0 + w / 2, z1 - w / 2)]
def ground(X, Y0, Y1, h=26, deep=60): # runners on their footing, deep enough for ground that is not level
    for y in (Y0 + 9, Y1 - 9): strut((-X, y, h / 2), (X, y, h / 2), hbeam(18, h, 2.), S('dark')); box((0, y, -deep / 2), (2 * X - 14, 14, deep), S("concrete"))
    for x in (-X + 9, -X / 3, X / 3, X - 9): strut((x, Y0 + 18, h / 2), (x, Y1 - 18, h / 2), hbeam(14, h - 4, 1.6), S('dark'))
def webbing(x0, x1, y, z0=57, z1=101, step=5.5): # a low guard of welded mesh between two posts of a bay, whose inner faces are at x0 and x1: dark, so that the yellow rail before it stays the only one
    K = S('dark'); a, b = x0 + 1, x1 - 1; [box(((a + b) / 2, y, z), (b - a, 3, 3), K) for z in (z0 + 1.5, z1 - 1.5)]; [box((x, y, (z0 + z1) / 2), (3, 3, z1 - z0 - 6), K) for x in (a + 1.5, b - 1.5)]; n = round((b - a - 6) / step); m = round((z1 - z0 - 6) / step)
    [box((a + 3 + (b - a - 6) * i / n, y + .25, (z0 + z1) / 2), (.6, .6, z1 - z0 - 5), K) for i in range(1, n)]; [box(((a + b) / 2, y - .25, z0 + 3 + (z1 - z0 - 6) * i / m), (b - a - 5, .6, .6), K) for i in range(1, m)]
    for x, s in ((x0, 1), (x1, -1)): [(box((x + s * .5, y, z), (1.2, 13, 7), K), bolt((x + s * 1.1, y - 4.2, z), 'x', S('zinc'), 1., s)) for z in (z0 + 8, z1 - 8)]
def steps(at, face, n, w=78, rise=17, go=26): # treads between two cheeks, a rail each side; at: the edge they lead up to, on the ground; face: the way one goes down
    q = len(parts)
    for i in range(n - 1): z = rise * (n - 1 - i); soft(box((go * (i + .5), 0, z - 1.6), (go + 2, w + 2, 3.2), S('zinc')), .3); box((go * (i + 1) - .2, 0, z - .2), (3, w, .9), S('yellow'))
    for s in (-1, 1):
        e = go * (n - 1); strut((0, s * (w / 2 + 1.6), rise * n - 8), (e + 4, s * (w / 2 + 1.6), 2 + rise - 8), sq(2, 18), S('dark')); tube([(-4, s * (w / 2 + 1.6), rise * n + 70), (-4, s * (w / 2 + 1.6), rise * n + 92), (e, s * (w / 2 + 1.6), rise + 92), (e + 8, s * (w / 2 + 1.6), rise + 84), (e + 8, s * (w / 2 + 1.6), 0)], 2., S('yellow'), 10)
        rod((e * .5, s * (w / 2 + 1.6), rise * n * .5 + 2), (e * .5, s * (w / 2 + 1.6), rise * (n + 1) * .5 + 92), 1.7, 'yellow', 8)
    set_down(q, at, FACE[face])
# ---- eight fields of half a metre, one for each grain, on a frame: to look at the grain's size and gloss in the game
@piece('SkinPlate', 2048)
def f():
    box((0, 0, 4), (412, 62, 8), S('dark'))
    for i, k in enumerate(('yellow', 'cast', 'steel', 'bright', 'zinc', 'rubber', 'concrete', 'black')): soft(box((-178.5 + i * 51, 0, 10), (50, 50, 5), S(k)), .5, 2); words(str(i), (-178.5 + i * 51, -31.1, 4), -pi / 2, 5, 'figure')

# ---- burning oil: a V of twelve cylinders in a house that keeps its noise in; 8 m long, 4 m wide
@piece('FuelGenBig', 4096)
def f():
    ground(396, -196, 196); F = 30; x0, x1, y0, y1, T = -262, 392, -74, 192, 338
    box((65, 59, F - 2), (654, 266, 4), S('dark'))
    # the house: its frame, what closes it, a bay left open on the side one walks along
    frame(x0, x1, y0, y1, F, T); A, B = 30, 262   # the bay, along X
    box(((x0 + A) / 2, 59, 184), (A - x0 - 20, 248, 300), S('white')); box(((B + x1) / 2, 59, 184), (x1 - B - 20, 248, 300), S('white')); box((146, 146, 184), (232, 6, 300), S('white')); box((146, 59, T - 7), (232, 252, 6), S('dark')); box((146, 50, F + 1), (232, 230, 2), S('zinc'))
    [soft(box((x, -66, 184), (12, 18, 306), S('dark')), 1.) for x in (A, B)]; soft(box((146, -66, 308), (244, 18, 58), S('dark')), 1.)
    wall('right', (x0, y0, F + 2), [146, 146], [(66, ['vent', '']), (144, ['plain', '']), (92, ['plain', 'plain:panel'])]); wall('right', (x0 + 146, y0, F + 2), [146], [(210, ['door:panel'])])
    wall('right', (B, y0, F + 2), [130], [(210, ['door']), (92, ['vent'])]); wall('right', (A, y0 - 9, 282), [116, 116], [(52, ['plain', 'plain'])])
    wall('left', (x1, y1, F + 2), [130, 131, 131, 131, 131], [(46, ['plain', 'vent', 'vent', 'vent', 'plain']), (164, ['door', 'door', 'door', 'door', 'door']), (92, ['vent', 'plain', 'plain', 'plain', 'vent'])])
    wall('front', (x1, y0, F + 2), [133, 133], [(150, ['door', 'door']), (152, ['vent', 'vent'])]); wall('back', (x0, y1, F + 2), [133, 133], [(302, ['', 'plain'])])
    box((65, 190.6, 184), (640, 2.4, 298), S('ink')); box((146, -78, 308), (230, 11, 48), S('dark'))   # what the covers are screwed to
    # the hood its air comes in through
    soft(box((-325, 118, 146), (126, 148, 228), S('dark')), 1.); wall('back', (-388, 192, 34), [148], [(224, ['vent'])]); wall('left', (-262, 192, 34), [126], [(224, ['vent'])]); wall('right', (-388, 44, 34), [126], [(224, ['plain:panel'])]); soft(plate([(-394, 260), (-262, 260), (-262, 306), (-276, 306), (-394, 270)], 42, 194, S('dark')), 1.2, 2)
    # the engine in the bay, clean, lit from above
    e_ = len(parts); [strut((44, y, 40), (244, y, 40), hbeam(14, 18, 2), S('dark')) for y in (18, 74)]
    soft(box((116, 46, 78), (136, 50, 54), S('white')), 3, 2); soft(box((116, 46, 52), (122, 46, 16), S('engine')), 2)
    for s in (-1, 1):
        q = len(parts)
        for i in range(6): x = 58 + i * 23; soft(box((x, 0, 26), (21, 27, 34), S('white')), 1.6, 2); soft(box((x, 0, 48), (20, 24, 12), S('engine')), 2.4, 2); [bolt((x, y, 54), 'z', S('zinc'), 1.1) for y in (-6, 6)]
        soft(box((116, -s * 21 * -1, 22), (138, 9, 11), S('engine')), 2.4, 2)
        for o in parts[q:]: o.data.transform(Matrix.Translation((0, .46, .92)) @ Matrix.Rotation(-s * .62, 4, 'X'))
    drum((52, 46, 176), 11, 128, 'steel', 'x', 40); [tube([(66 + i * 34, 46, 166), (66 + i * 34, 46, 98)], 6, S('engine'), 24) for i in range(4)]
    w_ = len(parts); lathe((187, 46, 86), [(33, 0), (34, 1), (34, 11), (33, 12)], S('dark'), 'x', 48); ring((199, 46, 86), 'x', 30, 12, b=1.2)
    for i in range(18): q = len(parts); box((0, 0, 35.4), (9, 3.4, 4), S('steel' if i % 6 else 'yellow')); [o.data.transform(Matrix.Translation((1.93, .46, .86)) @ Matrix.Rotation(2 * pi * i / 18, 4, 'X')) for o in parts[q:]]
    W_ = parts[w_:];  lathe((200, 46, 86), [(33, 0), (36, 3), (36, 46), (32, 50), (12, 51)], S('white'), 'x', 40); soft(box((226, 46, 128), (40, 44, 16), S('white')), 2, 2)
    [tube([(60 + i * 23, 18, 112), (60 + i * 23, 8, 104), (60 + i * 23, 6, 96)], 2.4, S('steel'), 10) for i in range(6)]; tube([(52, 6, 94), (186, 6, 94)], 5, S('steel'), 16); lathe((50.4, 6, 94), [(1, 0), (6.4, 0), (6.4, 2.4), (1, 2.4)], S('steel'), 'x', 24)
    m = Matrix.Translation((1.46, .40, .32)) @ Matrix.Diagonal((1.02, 1.42, 1.42, 1)) @ Matrix.Translation((-1.46, -.46, -.31)); [o.data.transform(m) for o in parts[e_:]]; rest = [o for o in parts if o not in W_]; parts[:] = rest; G('Body'); parts[:] = W_; G('Wheel', tuple(m @ Vector((1.93, .46, .86)) * 100)); parts[:] = rest + W_; [box((146, y, 280), (210, 13, 3), lit('Tube')) for y in (-46, 20, 86)];box((146, 40, 283), (228, 200, 3), S('white'))
    webbing(A + 6, B - 6, -66)
    lathe((70, 40, 244), [(13.4, 0), (13.4, 5), (10, 13), (10, 40)], S('steel'), 'z', 24); [lathe((70, 40, z), [(10, 0), (13.6, 0), (13.6, 2), (10, 2)], S('steel'), 'z', 24) for z in (263, 265.4)]; [bolt((70 + 12 * cos(a), 40 + 12 * sin(a), 267.4), 'z', S('zinc'), .8) for a in [pi / 3 * i for i in range(6)]]; lathe((70, 40, 279.4), [(10, 0), (13, 0), (13, 2.4), (10, 2.4)], S('dark'), 'z', 24)   # what it burned leaves its header here, through the ceiling into the silencer on the roof
    # the roof: covers, the silencer and its stack, two fans that cool it, a rail for those who go up
    for i in range(5): soft(box((x0 + 65.4 + i * 130.8, 59, T + 2.4), (129.4, 268, 4.8), S('paint')), 1., 2)
    [fan((x, 62, T + 4), 58, n) for x, n in ((-186, 'FanA'), (-52, 'FanB'))]
    [strut((x, 58, T + 4), (x, 58, T + 22), hbeam(56, 14, 2), S('dark'), (1, 0, 0)) for x in (90, 214)]; drum((52, 58, T + 48), 31, 200, 'steel', 'x', 64); [lathe((x, 58, T + 48), [(31.6, -2.4), (31.6, 2.4)], S('dark'), 'x', 44) for x in (90, 214)]
    pipe([(250, 58, T + 48), (296, 58, T + 48), (296, 58, 452)], 14, 'tint', 26, 28, False); lathe((296, 58, 440), [(15.4, 0), (15.4, 3)], S('dark'), 'z', 28); lathe((296, 58, 451.8), [(12.6, 0), (12.6, .4)], S('ink'), 'z', 28); lathe((312, 50, 453), [(1.6, 0), (1.6, 16)], S('steel'), 'y', 14); G('Body'); lathe((296, 58, 453), [(15.6, 0), (16, .4), (16, 1.), (15.4, 1.4)], S('steel'), 'z', 40); box((309, 58, 454), (12, 5, 1.4), S('steel')); box((318, 58, 451.4), (9, 6, 6), S('cast')); G('Flap', (312, 58, 453)); tube([(70, 58, T + 4), (70, 58, T + 24)], 10, S('steel'), 24); lathe((70, 58, T + 4.6), [(10, 0), (12.8, 0), (12.8, 3), (10, 3)], S('dark'), 'z', 24)
    rail([(-254, -66), (384, -66), (384, 184), (-254, 184)], T + 4, 100, 'dark'); ladder(-262 + 40, 192 + 9, 6, T + 100, pi / 2, 'dark'); [strut((-222 + s * 9, 201, T + 102), (-222 + s * 9, 183, T + 102), sq(3, 1), S('dark')) for s in (-1, 1)]
    # its fuel: a tank on saddles, in at the back, a filter, a glass
    drum((-386, -138, 118), 52, 250, 'gloss', 'x', 72, .22); [lathe((x, -138, 118), [(51.8, -1.3), (52.5, -1.), (52.95, -.4), (52.95, .4), (52.5, 1.), (51.8, 1.3)], S('gloss'), 'x', 72) for x in (-373, -261, -149)]; strut((-373, -138, 170.1), (-149, -138, 170.1), sq(1.2, .7), S('gloss')); [(soft(box((x, -138, 48), (22, 84, 44), S('dark')), 2, 2), lathe((x, -138, 118), [(51.6, -4.4), (52.5, -4.4), (52.5, 4.4), (51.6, 4.4)], S('steel'), 'x', 72), lathe((x, -138, 118), [(51.8, -5.4), (52.2, -5.4), (52.2, 5.4), (51.8, 5.4)], S('rubber'), 'x', 72)) for x in (-326, -196)]; [box((-261, -138, 27), (260, 108, 3), S('dark'))]
    port((-404, -44, 62), (-1, 0, 0), 14, 8, 'steel'); pipe([(-390, -44, 62), (-300, -44, 62), (-300, -72, 62), (-300, -100, 94)], 5.4, 'steel', 14, 18, False); wheel((-352, -44, 76), (0, 0, 1), 8, 'yellow'); lathe((-352, -44, 62), [(8, -9), (8, 9)], S('dark'), 'x', 32); lathe((-352, -44, 66), [(1.6, 0), (1.6, 11)], S('steel'), 'z', 14); lathe((-261, -138, 169), [(17, 0), (17, 5), (15, 6)], S('dark'), 'z', 28); soft(box((-236, -138, 173), (12, 12, 10), S('alu')), 1.); [soft(box((-338, -190.4, 118), (6, 3, 62), S('dark')), .8), box((-338, -192.1, 118), (3, .5, 54), lit('Level'))]; sign((-296, -190.2, 118), -pi / 2, 22, 'mind')
    # where one walks: a deck of grating, a rail, steps, the screen beside its door
    D = F + 26; [grate(a, a + 100, -190, -82, D) for a in (-108, -8, 92, 192, 292)]; [strut((x, -186, 26), (x, -186, D - 3), sq(7), S('dark'), (1, 0, 0)) for x in (-104, 0, 96, 192, 288, 388)]; box((142, -186, D - 5), (500, 5, 7), S('dark'))
    rail([(-104, -84), (-104, -186), (302, -186)], D + 2, 100, 'yellow'); rail([(390, -186), (390, -84)], D + 2, 100, 'yellow'); steps((347, -190, 0), "right", 3, 78, 19, 26)
    desk((-43, y0 - 2.9, 196), 'right', 84, 50, 1); stop((14, y0 - 2.8, 160), -pi / 2); title('01', (-190, y0 - 3.4, 292), 'right', 38); plate_((-43, y0 - 2.9, 148), 'right', 20, 13, ('WILDWORKS', '01'), ('FUEL GENERATOR', ''), ('145 kW', '400 V'), ('50 Hz', 'No 01-0145'))
    strip((A + 4, y0 - 12.2, 284.5), (B - 4, y0 - 12.2, 284.5), 'right', 'LedGreen', 2.4); strip((x1 + 3.6, y0 + 8, F + 153), (x1 + 3.6, y1 - 8, F + 153), 'front', 'LedGreen', 2.4); [(soft(box((x1 + 7, y, F + 149), (9, 46, 2.4), S('dark')), .6), box((x1 + 7.4, y, F + 147.5), (5, 42, .8), lit('Tube'))) for y in (y0 + 66, y1 - 66)]; title('145', (x1 + 3.4, 125, 142), 'front', 32); sign((x1 + 3.2, -8, 142), 0, 22)
    [eye((x, y, T + 4.8)) for x in (x0 + 20, x1 - 20) for y in (y0 + 22, y1 - 22)]
    # where the player's wire comes in: on the deck's edge
    strut((0, -196, 20), (0, -196, 100), sq(9), S('dark'), (1, 0, 0)); soft(box((0, -198, 112), (30, 14, 34), S('paint2')), 1.4, 2); lathe((0, -205, 112), [(5, -3), (5, 0)], S('dark'), 'y', 18); wirebox(0, -205, 112, 30, 34); beacon((384, -66, T + 106), 4); service([(0, -190, 36), (0, -90, 36), (399, -90, 36), (399, -79, 36), (399, -79, 498)], (-8, 0, 0))
    [(soft(box((x, y1 + 7, F + 209), (46, 9, 2.4), S('dark')), .6), box((x, y1 + 7.4, F + 207.5), (42, 5, .8), lit('Tube'))) for x in (-130, 196)]   # and light where one stands behind it
    al = list(parts); kinds = lambda *k: [o for o in al if o.data.materials[0].name.split('.')[0] in ['GX_' + n for n in k]]
    for name, own in (('Ready', kinds('LedGreen', 'Panel1')), ('Run', kinds('Tube')), ('Beacon', kinds('Amber'))): parts[:] = own; [o.data.attributes.remove(o.data.attributes['body']) for o in own if 'body' in o.data.attributes]; G(name)
    parts[:] = al; G('Body')

# ---- the press in clean covers: what moves and where the belts join is as in bigworks.py
@piece('PressNew', 4096)
def f():
    K, N = 'paint', 'dark'; W = 152
    for s in (-1, 1): strut((-66, s * (W - 9), 11), (66, s * (W - 9), 11), hbeam(16, 22, 1.8), S(N)); box((0, s * (W - 9), -13), (126, 6, 26), S('concrete')); box((s * 60, 0, -13), (6, 2 * W - 12, 26), S('concrete'))
    [strut((x, -W + 16, 12), (x, W - 16, 12), hbeam(12, 18, 1.4), S(N)) for x in (-60, 0, 60)]; [soft(box((0, y, 22.6), (131, 100, 1.4), S('zinc')), .3) for y in (-101, 0, 101)]; box((0, -W + .4, 21.6), (131, 1.4, 3.4), S('yellow')); G('Skid')
    soft(box((0, 0, 40), (90, 164, 34), S(N)), 1.8, 2); [(lambda q: (cover(w, 30, 'plain', 'panel'), set_down(q, at, a)))(len(parts)) for w, at, a in ((90, (0, 82, 41), pi / 2),)]; q = len(parts); cover(90, 30, 'hatch', 'panel'); set_down(q, (0, -82, 41), -pi / 2)
    for s in (-1, 1): soft(box((0, s * 45, 58), (92, 34, 5), S('steel')), .5); [box((0, s * y, 60.7), (92, 2, .5), S('ink')) for y in (36, 46, 56)]
    box((0, 0, 60.4), (92, 50, .9), S('rubber')); [lathe((x, -25, 57.4), [(2.4, 0), (2.4, 50)], S('zinc'), 'y', 12) for x in (-40, -30, 30, 40)]; soft(box((0, 0, 59.4), (48, 58, 5), S('tool')), .8); [soft(box((x, 0, 62.3), (3.4, 40, 1.6), S('tool')), .6) for x in (-12, -4, 4, 12)]; [lathe((x * 19, y * 23, 61), [(2, 0), (2, 17), (1.2, 18.4)], S('steel'), 'z', 14) for x in (-1, 1) for y in (-1, 1)]; G('Bed')
    for x in (-1, 1):
        for y in (-1, 1): c = (x * 37, y * 66); lathe((*c, 56), [(9.4, 0), (9.4, 190)], S('bright'), 'z', 40); lathe((*c, 57), [(14.4, 0), (14.4, 10), (13, 11.4), (11, 11.4)], S(N), 'z', 40); lathe((*c, 230), [(11, 0), (13, 0), (14.4, 1.4), (14.4, 14)], S(N), 'z', 40)
    G('Columns')
    # the crown behind six covers; over the cylinders a hood that lets their warmth out
    box((0, 0, 272), (100, 172, 54), S(N)); soft(box((0, 0, 243.4), (108, 180, 4), S(N)), .8); soft(box((0, 0, 301), (108, 180, 4), S(N)), .8)
    for face, at, c in (('right', (-50, -86, 246), [100]), ('front', (50, -86, 246), [86, 86]), ('back', (-50, 86, 246), [86, 86])): wall(face, at, c, [(54, ['plain' if len(c) == 1 else 'plain', 'plain'][:len(c)])])
    strip((-48, -90.6, 243.4), (48, -90.6, 243.4), 'right', 'LedGreen', 2.4); strip((54.6, -84, 243.4), (54.6, 84, 243.4), 'front', 'LedGreen', 2.4); title('10', (-25, -89.1, 273), 'right', 30); sign((32, -89.2, 272), -pi / 2, 16, 'mind')
    box((0, 0, 334), (70, 140, 62), S(N)); wall('right', (-35, -70, 303), [70], [(62, ['vent'])]); wall('left', (35, 70, 303), [70], [(62, ['plain'])]); wall('front', (35, -70, 303), [70, 70], [(62, ['vent', 'vent'])]); wall('back', (-35, 70, 303), [70, 70], [(62, ['vent', 'vent'])]); soft(box((0, 0, 367), (80, 150, 4), S(K)), 1., 2)
    lathe((0, 0, 232), [(27, 0), (27, 11)], S(N), 'z', 40); [lathe((0, s * 54, 236), [(11, 0), (11, 7)], S(N), 'z', 24) for s in (-1, 1)]; [box((0, s * 40, 240.6), (60, 5, 2), lit('Tube')) for s in (-1, 1)]; G('Crown')
    z = 162; soft(box((0, 0, z), (90, 162, 34), S(N)), 2.4, 2); [(lambda q: (cover(w, h, 'plain', 'panel'), set_down(q, at, a)))(len(parts)) for w, h, at, a in ((56, 17, (0, -81, z + 6), -pi / 2), (56, 17, (0, 81, z + 6), pi / 2), (76, 17, (45, 0, z + 6), 0), (76, 17, (-45, 0, z + 6), pi))]; soft(box((0, 0, z - 10.4), (96, 168, 9), S('steel')), .9, 2); bolts((0, 84, z - 10.4), 'y', 78, 0, 5, 1, 'zinc', 1.5, 1); [bolts((s * 48, 0, z - 10.4), 'x', 92, 0, 6, 1, 'zinc', 1.5, s) for s in (-1, 1)]; box((0, -84.2, z - 10.8), (95, 1., 8.4), S('yellow'))
    for x in (-1, 1):
        for y in (-1, 1): lathe((x * 37, y * 66, z - 24), [(11, 0), (13.6, 1.4), (13.6, 45), (11, 47)], S(N), 'z', 40); lathe((x * 37, y * 66, z + 23), [(10.2, 0), (10.2, 1.4), (9.7, 1.8)], S('grease'), 'z', 40)
    lathe((0, 0, z + 17), [(24, 0), (24, 5), (22, 7), (15.6, 7), (15.6, 122)], S('bright'), 'z', 40); [lathe((0, s * 54, z + 17), [(9, 0), (9, 4), (5, 5), (5, 122)], S('bright'), 'z', 22) for s in (-1, 1)]
    soft(box((0, 0, z - 20), (72, 84, 7), S('steel')), .6); soft(box((0, 0, z - 28), (48, 56, 10), S('tool')), .8); [soft(box((x, 0, z - 34.4), (4.4, 40, 3.6), S('tool')), 1., 2) for x in (-16, -8, 0, 8, 16)]; [bolts((0, 0, z - 23.4), 'z', 62, 74, 2, 2, r=1.5, s=-1)]; [lathe((x * 19, y * 23, z - 36), [(3.6, 0), (3.6, 4)], S('steel'), 'z', 16) for x in (-1, 1) for y in (-1, 1)]; G('Ram', (0, 0, z))
    beam([(-9, 0), (9, 0), (7.4, 11), (-7.4, 11)], -21, 21, S('hot')).data.transform(Matrix.Translation((-.33, 0, .626)) @ Matrix.Rotation(pi / 2, 4, 'Z')); G('Plate', (-33, 0, 62.4))
    soft(box((35, 0, 63.4), (32, 44, 1.6), S('bright')), .5); [soft(box((35 + x, 0, 64.6), (3.6, 36, 1.8), S('bright')), .8, 2) for x in (-12, -4, 4, 12)]; G('Part', (33, 0, 62.7))
    for s in (-1, 1): strut((-44, s * 30.6, 66), (44, s * 30.6, 66), sq(3.4, 5), S('alu')); [soft(box((x, s * 26, 66), (5, 8, 3), S(N)), .4) for x in (-40, -26, 26, 40)]; [box((x, s * 31, 62), (6, 5, 4), S(N)) for x in (-38, 38)]
    G('Transfer', (0, 0, 66))
    for s in (-1, 1): # where the belts come in and go out: a tunnel of graphite, brushes, a lit edge
        q = len(parts); [soft(box((57, y * 35.6, 80), (22, 4, 52), S(N)), .8, 2) for y in (-1, 1)]; soft(box((57, 0, 107), (22, 75, 5), S(N)), .8, 2); box((57, 0, 56.8), (21, 67, 1), S(N)); lathe((62, -31, 59.8), [(.8, 0), (.8, 1), (2.2, 1), (2.2, 61), (.8, 61), (.8, 62)], S('zinc'), 'y', 12); [box((54, -28.5 + i * 9.5, 87), (.45, 9.3, 36), S('rubber')) for i in range(7)]; box((68.2, 0, 107), (.5, 60, 1.8), lit('LedGreen' if s < 0 else 'LedAmber')); set_down(q, (0, 0, 0), 0 if s > 0 else pi)
    G('Mouths')
    for s in (-1, 1): soft(strut((s * 50, -96, 23), (s * 50, -96, 246), sq(7, 7), S(N), (1, 0, 0)), 1., 2); box((s * 50, -92, 244), (7, 10, 6), S(N)); strip((s * 50, -100, 61), (s * 50, -100, 191), 'right', 'LedGreen')
    G('GuardFrame'); q = len(parts); [strut((-45, 0, zz), (45, 0, zz), sq(3), S('yellow')) for zz in (-24, 24)]; [strut((s * 45, 0, -24), (s * 45, 0, 24), sq(3), S('yellow'), (1, .01, 0)) for s in (-1, 1)]; [strut((x, 0, -24), (x, 0, 24), sq(.8), S(N), (1, .01, 0)) for x in range(-38, 45, 7)]; set_down(q, (0, -96, 208)); G('Guard', (0, -96, 208))
    # behind, in a house of its own: oil, pumps, valves
    box((0, 121, 162), (118, 52, 276), S(N)); wall('left', (59, 147, 24), [59, 59], [(200, ['door', 'door']), (76, ['vent', 'vent'])]); wall('front', (59, 94, 24), [53], [(60, ['vent']), (140, ['plain']), (76, ['plain'])]); wall('back', (-59, 147, 24), [53], [(60, ['vent']), (140, ['plain']), (76, ['plain'])]); soft(box((0, 121, 302), (124, 60, 4), S(K)), 1., 2); soft(box((0, 94, 176), (112, 1.4, 120), S(K)), .6)
    [(soft(box((0, 92.9, zz), (108, 1, 1.2), S('ink')), .2)) for zz in (146, 206)]; title('10', (-30, 150.1, 190), 'left', 22); G('Pumps')
    [hose([(x, 91, 190), (x, 97, 160), (x * 1.1, 92, 138), (x, 86, 150), (x, 80, z)], 2., 'black', 9) for x in (-24, 24)]; G('Hoses')
    # in front: a slim pillar with the screen; the wire of the player comes in on the left
    soft(box((48, -130, 58), (20, 12, 70), S(N)), 2, 2); soft(box((48, -130, 24.6), (32, 26, 3), S(N)), .8); soft(box((48, -129.6, 98), (13, 7, 16), S(N)), 1.); q = len(parts); soft(box((0, 0, 0), (5, 58, 38), S('ink')), 1.6, 2); box((2.65, 0, .6), (.3, 52, 31), panel(1)); box((2.7, 22, 17.6), (.3, 5, 1.6), lit('Calm')); [o.data.transform(Matrix.Rotation(-.5, 4, 'Y')) for o in parts[q:]]; set_down(q, (48, -134, 104), -pi / 2); stop((48, -136, 74), -pi / 2)
    soft(box((0, 60, 94), (54, 1.6, 54), S('white')), .5); soft(box((0, 57, 118), (52, 7, 6), S(N)), .8); box((0, 53.2, 118), (47, .5, 4), lit('Tube'))
    soft(box((-54, -140, 38), (7, 10, 30), S(N)), 1.); soft(box((-54, -140, 66), (26, 14, 30), S('paint2')), 1.4, 2); lathe((-54, -147, 66), [(5, -3), (5, 0)], S(N), 'y', 18); wirebox(-54, -147, 66, 26, 30); service([(-54, -134, 28), (-63.5, -120, 28), (-63.5, 138, 28), (-63.5, 138, 450)], (5, 0, 0)); G('Front')
    rail([(52, 146), (-52, 146), (-52, -84), (52, -84), (52, 146)], 303, h=100, mat=N); ladder(65, 121, 24, 413, 0, N); beacon((-50, -84, 405), 3.); G('Top')

if __name__ == '__main__': bigworks.go()
