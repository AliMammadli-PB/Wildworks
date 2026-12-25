"""The works of today: machines inside clean covers, large, with doors, steps and screens at the size of people.
  blender -b -P Art/blender/modern.py [-- names]       WW_QUICK=1: a look only
Writes Art/genesis/works/GX_<Name>.glb, as works.py does. Centimetres, X forward, Blender's Y: in the game it is -Y.
Three colours to a machine: light covers (paint, white), a frame of graphite (dark), one accent (yellow) where hands and feet must take care."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bigworks import *
import bigworks, works
KIND_ = sys.modules['steel'].KIND
KIND_['engine'] = dict(c=(.17, .18, .185), worn=.12, dirt=.5, r=(.44, .58)); KIND_['body'] = dict(c=(.45, .145, .018), worn=.10, dirt=.55, r=(.32, .42), oil=0.); KIND_['foam'] = dict(c=(.27, .28, .285), worn=0, dirt=.3, r=(.8, .92), oil=0.); KIND_['lag'] = dict(c=(.40, .39, .36), worn=0, dirt=.5, r=(.78, .92), oil=0.)   # a painted casting; the cloth and foil round what is hot
pieces.clear()
SEAM = 1.2   # the dark line between two covers
FACE = dict(front=0., left=pi / 2, back=pi, right=-pi / 2)

def screws(w, h, step=30, m=2.6, x=2.): # hex heads round the edge of a sheet
    P = [(-w / 2 + m + (w - 2 * m) * i / n, e * (h / 2 - m)) for n in (max(1, round(w / step)),) for i in range(n + 1) for e in (-1, 1)] + [(e * (w / 2 - m), -h / 2 + m + (h - 2 * m) * i / n) for n in (max(1, round(h / step)),) for i in range(1, n) for e in (-1, 1)]
    [lathe((x - .05, y, z), [(1.15, 0), (1.15, .18), (.75, .2), (.72, .75)], S('zinc'), 'x', 6, .4) for y, z in P]
def hinge(y, z, side): # two leaves, a knuckle in three parts, four screws
    [box((2.5, y + k * 2.3, z), (.5, 3.6, 9), S('dark')) for k in (-1, 1)]; [lathe((2.9, y, z + a), [(.95, 0), (.95, 2.8)], S('dark'), 'z', 12) for a in (-4.5, -1.4, 1.7)]; [lathe((2.7, y + k * 2.7, z + e * 2.7), [(.6, 0), (.5, .3)], S('zinc'), 'x', 8) for k in (-1, 1) for e in (-1, 1)]
def latch(y, z): # a sunk swing handle with its lock
    soft(box((2.2, y, z), (.8, 5.4, 25), S('black')), .25); soft(box((2.75, y, z - 1), (.9, 2.6, 17), S('zinc')), .3, 2); lathe((2.6, y, z + 9.4), [(1.5, 0), (1.5, .5), (1.1, .6), (1.1, .4)], S('steel'), 'x', 16); lathe((2.6, y, z - 10.6), [(1.2, 0), (1.2, .35)], S('steel'), 'x', 12)
def cover(w, h, kind='plain', mat='paint'): # one sheet of 2 mm folded at its edges, its back at x 0, its middle at y 0, z 0, looking along +X
    w, h = w - SEAM, h - SEAM; box((-.3, 0, 0), (.6, w + SEAM, h + SEAM), S('ink'))
    if mat == 'paint' and random.random() < .35: mat = 'paint2'
    if kind in ('vent', 'grille'): # folded blades in a frame, a mesh against birds and the dark behind them
        f = 4.2; box((.2, 0, 0), (.4, w - 4, h - 4), S('ink')); [soft(box((1., e * (w / 2 - f / 2), 0), (2., f, h), S(mat)), .22, 2) for e in (-1, 1)]; [soft(box((1., 0, e * (h / 2 - f / 2)), (2., w - 2 * f, f), S(mat)), .22, 2) for e in (-1, 1)]
        n = max(3, round((h - 2 * f) / 5.6)); d = (h - 2 * f) / n; m = max(1, round(w / 62)); W_ = w - 2 * f
        for i in range(n): z = -h / 2 + f + (i + .5) * d; beam([(-W_ / 2, 0), (W_ / 2, 0), (W_ / 2, .22), (-W_ / 2, .22)], -.0, d * 1.05, S(mat)).data.transform(Matrix.Translation((.016, 0, (z + d * .3) * .01)) @ Matrix.Rotation(2.45, 4, 'Y'))
        [box((1.1, -W_ / 2 + i * W_ / m, 0), (1.4, 1.2, h - 2 * f), S(mat)) for i in range(1, m)]; screws(w, h, 34, 2.1); return
    if kind == 'corr': # a wall as a container has it: folds of 28 cm between two rails
        n = max(2, round((w - 6) / 27.8)); d = (w - 6) / n; F_ = [(-w / 2 + 3, 3.4)]
        for i in range(n): y = -w / 2 + 3 + i * d; F_ += [(y + d * .12, 3.4), (y + d * .37, .3), (y + d * .63, .3), (y + d * .88, 3.4)]
        F_ += [(w / 2 - 3, 3.4)]; P = F_ + [(w / 2 - 3, -.4), (-w / 2 + 3, -.4)]; V = [(x, y, z) for z in (-h / 2 + 3, h / 2 - 3) for y, x in P]; k = len(P)
        mesh(V, [(i + 1, i, i + k, i + 1 + k) for i in range(len(F_) - 1)][::1] and [(i, i + k, i + 1 + k, i + 1) for i in range(len(F_) - 1)], S(mat), .3)
        [soft(box((1.8, 0, e * (h / 2 - 2.6)), (4.4, w, 5.2), S(mat)), .4, 2) for e in (-1, 1)]; [soft(box((1.8, e * (w / 2 - 1.6), 0), (4.4, 3.2, h - 10), S(mat)), .4, 2) for e in (-1, 1)]; return
    soft(box((1., 0, 0), (2., w, h), S(mat)), .22, 2)
    if kind == 'door':
        for e in ((-.5, .5) if h > 100 else (0,)): soft(box((2.05, 4, e * h * .5), (.5, w - 34, h * (.38 if h > 100 else .6)), S(mat)), .22, 1)   # stiffened by a shallow press
        y = w / 2 - .4; [hinge(y - 2.6, z, 1) for z in ([-h * .38, 0, h * .38] if h > 120 else [-h * .32, h * .32])]; latch(-w / 2 + 6.5, 0 if h < 130 else -12)
        beam([(0, 0), (3.6, -.4), (3.8, -1.6), (3.5, -1.6), (3.3, -.7), (0, -.4)], -w / 2 + .6, w / 2 - .6, S(mat)).data.transform(Matrix.Translation((.019, 0, (h / 2 - 1.2) * .01)) @ Matrix.Rotation(-pi / 2, 4, 'Z') @ Matrix.Diagonal((1, -1, 1, 1)) if False else Matrix.Translation((.019, 0, (h / 2 - 1.2) * .01)) @ Matrix.Rotation(pi / 2, 4, 'Z') @ Matrix.Diagonal((1, -1, 1, 1)))   # the drip edge over it
    else: screws(w, h)
    if kind == 'hatch': latch(0, 0)
def wall(face, at, cols, rows): # covers side by side: at = the lower corner on their left as one looks at them; cols [width], rows [(height, [kind, ...])] from below
    yaw = FACE[face]; R = Matrix.Rotation(yaw, 3, 'Z'); z = at[2]
    for h, kinds in rows:
        y = 0
        for w, k in zip(cols, kinds):
            if k: q = len(parts); k, _, m = k.partition(':'); cover(w, h, k, m or 'paint'); set_down(q, Vector((at[0], at[1], z + h / 2)) + R @ Vector((0, y + w / 2, 0)), yaw)
            y += w
        z += h
def strip(a, b, face, kind='Calm', w=1.8): # the thin light that tells from afar how it does
    n = Vector((cos(FACE[face]), sin(FACE[face]), 0)); a, b = Vector(a), Vector(b); up = (0, 0, 1) if abs((b - a).normalized().z) < .5 else n; strut(a, b, sq(w + 2.4, 1.6) if up == n else [(-.8, -w / 2 - 1.2), (.8, -w / 2 - 1.2), (.8, w / 2 + 1.2), (-.8, w / 2 + 1.2)], S('ink'), up); d = (b - a).normalized() * 1.2; a, b = a + n * .7 + d, b + n * .7 - d; strut(a, b, sq(w, .6) if up == n else [(-.3, -w / 2), (.3, -w / 2), (.3, w / 2), (-.3, w / 2)], lit(kind), up)
def diesel(X, Y, Z): # twelve cylinders in a V and what turns with them, 215 long; X its cold end, Y its middle, Z the floor
    q0 = len(parts); I, D = 'engine', 'dark'
    for y in (-34, 34): strut((0, y, 13), (214, y, 13), channel(9, 20, 1.2), S(D)); [(lathe((x, y, 0), [(6, 0), (6, 1.5), (4.6, 2), (4.6, 5), (6, 5.4), (6, 6.4)], S('rubber'), 'z', 18), bolt((x, y, 6.4), 'z', S('zinc'), 1.4)) for x in (12, 74, 140, 202)]
    [strut((x, -34, 13), (x, 34, 13), channel(8, 14, 1.), S(D)) for x in (4, 108, 210)]
    # sump, case with its doors, both sides
    beam([(-24, 26), (24, 26), (31, 46), (31, 52), (-31, 52), (-31, 46)], 14, 144, S(D)); beam([(-35, 52), (35, 52), (35, 55), (-35, 55)], 13, 145, S(I)); [bolt((18 + i * 9.4, e * 33.4, 52), 'z', S('zinc'), .8, -1) for i in range(14) for e in (-1, 1)]; lathe((22, -29, 34), [(2.2, 0), (2.2, -2), (1.6, -3)][::-1], S('steel'), 'y', 6)
    beam([(-33, 55), (33, 55), (36, 62), (36, 92), (22, 112), (-22, 112), (-36, 92), (-36, 62)], 14, 144, S(I))
    for e in (-1, 1):
        [(soft(box((25 + i * 21.6, e * 36.6, 76), (18, 1.6, 22), S(I)), .5, 1), bolts((25 + i * 21.6, e * 37.4, 76), 'y', 14.4, 18.4, 2, 3, r=.75, s=e)) for i in range(6)]
        [box((14.4 + i * 21.6, e * 36.4, 76), (1.8, 1.6, 31), S(I)) for i in range(7)]
    for e in (-1, 1): # a head, its cover, its injector and pipe to each cylinder
        q = len(parts)
        for i in range(6):
            x = 25 + i * 21.6; soft(box((x, 0, 8), (20, 25, 16), S(I)), .7, 2); [lathe((x + a * 7.6, b * 10, 16), [(1.7, 0), (1.7, 1.8), (1.1, 1.9), (1.1, 3)], S('steel'), 'z', 6, .4) for a in (-1, 1) for b in (-1, 1)]
            soft(box((x, 0, 17), (17, 17.5, 2), S('dark')), .3); soft(box((x, 0, 22), (16, 16.5, 9), S('alu')), 1.6, 2); [lathe((x + a * 4.4, 0, 26.4), [(1.5, 0), (1.5, .7), (.9, .7), (.9, 1.7)], S('steel'), 'z', 6, .4) for a in (-1, 1)]; lathe((x, -11, 16), [(2, 0), (2, 5), (1.2, 6), (1.2, 8)], S('steel'), 'z', 10)
            tube([(x, -11, 23.6), (x, -13, 26), (x + 3, -16, 23), (x + 3, -17.4, 12), (x + 3, -18, 4)], .55, S('steel'), 6); soft(box((x, 13.6, 8), (13, 4, 11), S(D)), .8, 1); hose([(x - 5, -9, 25), (x - 5, -15, 27.4), (x - 5, -19.4, 21)], .5, 'black', 6, False)
        strut((14, -18.4, 3), (144, -18.4, 3), sq(5, 5), S('steel')); [box((x, -18.4, 12), (3, 2, 18), S(D)) for x in (36, 79, 122)]; [bolt((25 + i * 21.6, -21, 3), 'y', S('zinc'), .8, -1) for i in range(6)]; strut((12, -19.6, 20), (146, -19.6, 20), channel(4, 3, .4), S(D))
        m = Matrix.Diagonal((1, -1 if e > 0 else 1, 1, 1)); [(o.data.transform(m @ Matrix.Translation((0, -.27, 1.0)) @ Matrix.Rotation(.62, 4, 'X')), o.data.flip_normals() if e > 0 else None) for o in parts[q:]]
    # exhaust in the V, wrapped; two turbos over the drive end, a duct up through the roof
    for y in (-7.6, 7.6):
        lathe((16, y, 124), [(5.2, 0), (6.4, 1), (6.4, 128), (5.2, 129)], S('lag'), 'x', 20); [lathe((25 + i * 21.6 - 10.8, y, 124), [(6.8, -.7), (6.8, .7)], S('steel'), 'x', 20) for i in range(7)]
    for e in (-1, 1):
        c = Vector((158, e * 23, 132)); lathe(c, [(9, 0), (15, 1.5), (16.4, 5), (16.4, 9), (13, 12.6), (9, 13)], S('cast'), 'x', 32); lathe(c + Vector((13, 0, 0)), [(8, 0), (8, 9)], S('dark'), 'x', 24); lathe(c + Vector((22, 0, 0)), [(9, 0), (13.6, 1.4), (15, 5), (14, 9), (9.6, 11), (9.6, 17), (10.4, 17), (10.4, 19)], S('alu'), 'x', 32); ring(c + Vector((21.4, 0, 0)), 'x', 12, 8, b=.7)
        tube([c + Vector((6, e * 12, 2)), c + Vector((6, e * 13, 22)), c + Vector((6, 6 * e, 38)), c + Vector((6, -e * 10, 46))], 6.6, S('lag'), 18); tube([(144, e * 7.6, 124), (152, e * 11, 125), (159, e * 17, 127)], 6.2, S('lag'), 16); tube([(171, e * 23, 148), (171, e * 22, 156), (168, e * 11, 165)], 1.3, S('steel'), 8); hose([(169, e * 23, 124), (168, e * 25, 108), (160, e * 32, 96)], 1.1, 'black', 7)
        # air from the compressor along the side into the case
        pipe([(175, e * 37, 128), (175, e * 48, 122), (150, e * 50, 118), (30, e * 50, 118)], 5.4, 'alu', 10, 18, False); [lathe((x, e * 50, 118), [(6, -.9), (6, .9)], S('steel'), 'x', 18) for x in (140, 88, 36)]; [strut((x, e * 50, 112), (x, e * 37, 94), sq(3, .8), S(D), (1, 0, 0)) for x in (124, 52)]
    lathe((164, 0, 172), [(13, 0), (13, 5), (11.4, 6), (12.4, 9), (11.4, 12), (12.4, 15), (11.4, 18), (12.4, 21), (11.4, 24), (13, 25), (13, 29)], S('steel'), 'z', 28); lathe((164, 0, 200), [(12, 0), (12, 60)], S('lag'), 'z', 28); [lathe((164, 0, z), [(12.6, 0), (12.6, 1.4)], S('steel'), 'z', 28) for z in (214, 236)]; lathe((164, 0, 160), [(16, 0), (16, 10), (13, 12)], S('lag'), 'z', 24)
    # filters, a cooler, a pump, cables, all on the side one sees
    for i in range(4): x = 42 + i * 12.4; lathe((x, -45, 34), [(3.4, 0), (4.9, 1), (4.9, 19), (4.2, 20)], S('white'), 'z', 20); lathe((x, -45, 54), [(5.3, 0), (5.3, 3)], S(D), 'z', 20); box((x, -50, 44), (5, .3, 8), S('ink'))
    soft(box((60.6, -43, 60), (52, 12, 7), S(I)), .8, 2); soft(box((60.6, -37, 60), (30, 8, 6), S(I)), .5); lathe((106, -45, 50), [(5, 0), (8, 1), (8, 34), (5, 35)], S('steel'), 'x', 24); [lathe((x, -45, 50), [(9.4, 0), (9.4, 2)], S(D), 'x', 24) for x in (107, 137)]; ring((109.6, -45, 50), 'x', 8.6, 8, b=.6); tube([(114, -45, 58), (114, -44, 64), (114, -38, 68)], 2.4, S(D), 12); tube([(134, -45, 42), (134, -44, 36), (134, -36, 32), (134, -28, 32)], 2.4, S(D), 12)
    pipe([(15, -41, 98), (15, -44, 60), (24, -44, 44), (24, -29, 38)], 3.2, D, 9, 14, False); [hose([(20 + i * 2.2, -39.4 - i * .8, 97), (60, -40 - i, 93 - i * 1.5), (120, -40 - i, 94 - i * 1.5), (150, -39 - i, 84 - i * 3), (176, -34, 72 - i * 5)], .9, 'black', 7, False) for i in range(4)]; [box((x, -39.8, 92.5), (1.6, 6, 7), S('zinc')) for x in (48, 90, 132)]; tag((74, -38.6, 89), -pi / 2, 12, 6)
    # the cold end: damper, belt wheels
    lathe((4, 0, 74), [(4, 0), (17, 1), (17, 9), (12, 10)], S(D), 'x', 32); lathe((8, 22, 96), [(3, 0), (8, .6), (8, 5)], S('steel'), 'x', 24); lathe((8, -22, 98), [(3, 0), (6, .6), (6, 5)], S('steel'), 'x', 24)
    # wheel case, coupling, the machine that makes the current
    lathe((144, 0, 74), [(38, 0), (39, 1), (39, 9), (37, 10)], S(I), 'x', 44); ring((154, 0, 74), 'x', 36.6, 20, b=.9); lathe((154, 0, 74), [(30, 0), (33, 6)], S(I), 'x', 40); lathe((160, 0, 74), [(33, 0), (37, 1), (37, 7), (35.4, 8), (35.4, 40), (37, 41), (37, 47), (31, 50), (12, 51)], S('paint2'), 'x', 48)
    [box((187, 36 * cos(a), 74 + 36 * sin(a)), (31, .7, 2.6), S('paint2'), (a - pi / 2, 0, 0)) for a in [2 * pi * i / 44 for i in range(44)] if sin(a) < .72]; [soft(box((x, e * 26, 34), (16, 16, 22), S('paint2')), 1) for x in (168, 200) for e in (-1, 1)]; [bolt((x, e * 34, 25), 'z', S('zinc'), 1.5) for x in (168, 200) for e in (-1, 1)]; ring((208, 0, 74), 'x', 34, 12, b=1.)
    soft(box((186, 0, 116), (40, 46, 16), S('paint2')), .6, 2); soft(box((186, 0, 124.6), (42, 48, 1.4), S('paint2')), .3, 2); [bolt((186 + a * 18.6, b * 21.6, 125.2), 'z', S('zinc'), .8) for a in (-1, 0, 1) for b in (-1, 1)]; sign((186, -23.2, 116), -pi / 2, 10); [hose([(176 + i * 7, 23, 116), (176 + i * 7, 36, 116), (178 + i * 7, 60, 150), (178 + i * 7, 92, 184)], 1.9, 'black', 8) for i in range(4)]
    [strut((211.6, y, 60), (211.6, y, 88), sq(.8, 3), S(D), (1, 0, 0)) for y in range(-20, 21, 5)]
    m = Matrix.Translation(Vector((X, Y, Z + 1)) * .01); [o.data.transform(m) for o in parts[q0:]]
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def title(t, at, face, h, mat='dark'): # bold figures, h tall
    c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = h * .0137; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.resolution_u = 5; c.font = bpy.data.fonts.load(BOLD, check_existing=True); o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); q = len(parts); mesh([(0, v.co.x * 100, v.co.y * 100) for v in me.vertices], [tuple(p.vertices) for p in me.polygons], S(mat)); set_down(q, at, FACE[face])
def eye(at): tube(arc(Vector(at) + Vector((-6, 0, 0)), Vector(at) + Vector((0, 0, 17)), Vector(at) + Vector((6, 0, 0)), 10), 1.7, S('dark'), 8); box(Vector(at) + Vector((0, 0, .8)), (22, 8, 1.6), S('dark')) # to lift it by
def desk(at, face, w=62, h=40, i=1): # a large dark screen in a slim frame, at the height of the eyes
    q = len(parts); soft(box((2.2, 0, 0), (4.4, w, h), S('ink')), 1.4, 2); box((4.5, 0, 1), (.3, w - 6, h - 8), panel(i)); set_down(q, at, FACE[face])
def fan(at, r): # a wide fan under its guard, looking up
    lathe(at, [(r + 7, 0), (r + 7, 5), (r + 1, 16), (r - 1.4, 16), (r - 1.4, 1)], S('dark'), 'z', 48); lathe(Vector(at) + Vector((0, 0, .6)), [(r - 1.4, 0), (r - 1.4, .5)], S('ink'), 'z', 40); lathe(Vector(at) + Vector((0, 0, 4)), [(r * .2, 0), (r * .2, 7), (r * .13, 9)], S('dark'), 'z', 24)
    for a in [2 * pi * k / 7 for k in range(7)]: q = len(parts); box((r * .58, 0, 0), (r * .76, r * .34, .9), S('alu'), (.45, 0, 0)); set_down(q, Vector(at) + Vector((0, 0, 7)), a)
    [tube([Vector(at) + Vector((k * cos(t), k * sin(t), 15.4)) for t in [2 * pi * j / 40 for j in range(41)]], .5, S('dark'), 5) for k in (r * .25, r * .5, r * .75)]; [strut(Vector(at) + Vector((cos(t) * -r, sin(t) * -r, 14.6)), Vector(at) + Vector((cos(t) * r, sin(t) * r, 14.6)), sq(1.2, 1.2), S('dark')) for t in (0, pi / 3, 2 * pi / 3)]
def frame(x0, x1, y0, y1, z0, z1, w=9): # posts and beams of graphite, a finger behind the covers' faces
    X, Y_ = (x0 + w / 2, x1 - w / 2), (y0 + w / 2, y1 - w / 2)
    [soft(box((x, y, (z0 + z1) / 2), (w, w, z1 - z0), S('dark')), .8) for x in X for y in Y_]; [box(((x0 + x1) / 2, y, z), (x1 - x0 - 2 * w, w, w), S('dark')) for y in Y_ for z in (z0 + w / 2, z1 - w / 2)]; [box((x, (y0 + y1) / 2, z), (w, y1 - y0 - 2 * w, w), S('dark')) for x in X for z in (z0 + w / 2, z1 - w / 2)]
def ground(X, Y0, Y1, h=26, deep=60): # runners on their footing, deep enough for ground that is not level
    for y in (Y0 + 9, Y1 - 9): strut((-X, y, h / 2), (X, y, h / 2), hbeam(18, h, 2.), S('dark')); box((0, y, -deep / 2), (2 * X - 14, 14, deep), S("concrete"))
    for x in (-X + 9, -X / 3, X / 3, X - 9): strut((x, Y0 + 18, h / 2), (x, Y1 - 18, h / 2), hbeam(14, h - 4, 1.6), S('dark'))
def steps(at, face, n, w=78, rise=17, go=26): # treads between two cheeks, a rail each side; at: the edge they lead up to, on the ground; face: the way one goes down
    q = len(parts)
    for i in range(n - 1): z = rise * (n - 1 - i); soft(box((go * (i + .5), 0, z - 1.6), (go + 2, w, 3.2), S('zinc')), .3); box((go * (i + 1) - .2, 0, z - .2), (3, w, .9), S('yellow'))
    for s in (-1, 1):
        e = go * (n - 1); strut((0, s * (w / 2 + 1.6), rise * n - 8), (e + 4, s * (w / 2 + 1.6), 2 + rise - 8), sq(2, 18), S('dark')); tube([(0, s * (w / 2 + 1.6), rise * n + 92), (e, s * (w / 2 + 1.6), rise + 92), (e + 8, s * (w / 2 + 1.6), rise + 84), (e + 8, s * (w / 2 + 1.6), 0)], 2., S('yellow'), 10)
        rod((e * .5, s * (w / 2 + 1.6), rise * n * .5 + 2), (e * .5, s * (w / 2 + 1.6), rise * (n + 1) * .5 + 92), 1.7, 'yellow', 8)
    set_down(q, at, FACE[face])

# ---- burning oil: a V of twelve cylinders in one long house that keeps its noise in, on a skid that is its tank; 7.6 m long, 3 m wide
def leaf(w, h, k, lock=(0,), hinges=3): # a door: one flat sheet, its edge folded back 4 cm; locks down one side, hinges down the other. Its hinge side at y 0, it goes to y w; faces +X
    soft(box((-1.6, w / 2, 0), (4., w, h), S(k)), .45, 3); box((-3.8, w / 2, 0), (.5, w - 5, h - 5), S('foam')); [box((-3.9, y, 0), (1.2, 1.6, h - 3), S('rubber')) for y in (2, w - 2)]; [box((-3.9, w / 2, e * (h / 2 - 2)), (1.2, w - 3, 1.6), S('rubber')) for e in (-1, 1)]
    for z in [(-.5 + (i + .5) / hinges) * h * .9 for i in range(hinges)]: soft(box((.75, 3.4, z), (.7, 5.4, 6.6), S('black')), .2, 2); lathe((1.1, -.2, z - 3.6), [(.8, 0), (.8, 7.2)], S('black'), 'z', 12)
    for z in lock: soft(box((.7, w - 8, z), (.7, 11, 8), S('black')), .3, 2); soft(box((1.2, w - 8.6, z), (.7, 7.4, 4.6), S('dark')), .3, 2); lathe((1.1, w - 4.4, z), [(.9, 0), (.9, .35)], S('zinc'), 'x', 12)
def louvre(w, h, k, pitch=7.4): # a wide field of pressed blades set in the end of a house; faces +X
    f = 5.; [soft(box((-1.2, e * (w / 2 - f / 2), 0), (4., f, h), S(k)), .45, 3) for e in (-1, 1)]; [soft(box((-1.2, 0, e * (h / 2 - f / 2)), (4., w - 2 * f + .4, f), S(k)), .45, 3) for e in (-1, 1)]; box((-13, 0, 0), (.6, w - 2, h - 2), S('ink')); [box((-7, e * (w / 2 - f), 0), (12, .5, h - 2 * f), S('dark')) for e in (-1, 1)]
    n = round((h - 2 * f) / pitch); d = (h - 2 * f) / n; m = max(1, round(w / 90)); W_ = w - 2 * f
    for i in range(n): z = -h / 2 + f + (i + .5) * d; o = beam([(-W_ / 2, -d * .34), (W_ / 2, -d * .34), (W_ / 2, d * .62), (-W_ / 2, d * .62)], -.09, .09, S(k)); o.data.transform(Matrix.Translation((-.016, 0, z * .01)) @ Matrix.Rotation(-.72, 4, 'Y'))
    [box((-3.4, -W_ / 2 + i * W_ / m, 0), (2.4, .5, h - 2 * f), S(k)) for i in range(1, m)]
@piece('FuelGenBig', 4096)
def f():
    K = 'body'; X0, X1, Y0, Y1 = -374, 374, -150, 150; F, T = 74, 318   # the house from F to T; under it the skid
    # what it stands on: a slab with a worn edge, plates and bolts
    soft(box((0, 0, -25), (812, 424, 74), S('concrete')), 1.6, 2)
    for x in (-340, -113, 113, 340):
        for e in (-1, 1): box((x, e * 158, 13), (22, 24, 2), S('dark')); [lathe((x + a * 7.4, e * 163, 14), [(2.2, 0), (2.2, .3), (1.6, .35), (1.6, 1.7), (.9, 1.8), (.9, 4)], S('zinc'), 'z', 6, .4) for a in (-1, 1)]
    # the skid: two deep channels with ribs, the tank between them, eyes to lift it by, pockets for forks
    for e in (-1, 1):
        y = e * 148; strut((X0 - 10, y, 43), (X1 + 10, y, 43), [(a * e, b) for a, b in ((-8, -29), (8, -29), (8, -26.6), (-5.6, -26.6), (-5.6, 26.6), (8, 26.6), (8, 29), (-8, 29))][::e], S('dark'))
        for i in range(17): x = X0 + 8 + i * 45.6; x = x if min(abs(x - 113), abs(x + 113)) > 20 else None; x and box((x, e * 148.6, 43), (1., 13.6, 53), S('dark'))
        for x in (-113, 113): soft(box((x, e * 146.4, 26), (36, 12, 16), S('dark')), .5, 2); box((x, e * 152.5, 26), (31, .2, 11), S('ink'))
        for f_ in (-1, 1): plate([(f_ * 372, 16), (f_ * 392, 16), (f_ * 400, 26), (f_ * 400, 58), (f_ * 392, 70), (f_ * 372, 70)][::f_], e * 150 - 1.2, e * 150 + 1.2, S('dark')); lathe((f_ * 389, e * 148.7, 52), [(6, 0), (6, 2.7)], S('dark'), 'y', 24); lathe((f_ * 389, e * 151.45 if e > 0 else -151.45, 52), [(3.8, 0), (3.8, .12 * e)][::e], S('ink'), 'y', 22)
    [strut((f_ * (X1 + 6), -146, 43), (f_ * (X1 + 6), 146, 43), channel(8, 54, 1.4), S('dark')) for f_ in (-1, 1)]; box((0, 0, 44), (740, 284, 52), S('dark')); [box((x, 0, 44), (4, 286.4, 52), S('dark')) for x in range(-330, 331, 66)]
    # the house itself, hollow: a floor, corner posts bent from the sheet, a rail over and under the doors, one roof
    box((0, 0, F - 1), (742, 294, 3), S('dark')); [soft(box((x, y, (F + T) / 2), (15, 15, T - F), S(K)), 3.2, 4) for x in (X0 + 7.5, X1 - 7.5) for y in (Y0 + 7.5, Y1 - 7.5)]
    [soft(box((0, e * 147.6, z), (720, 4.4, h), S(K)), .4, 2) for e in (-1, 1) for z, h in ((F + 4.4, 8), (T - 7, 14))]; [soft(box((f_ * 371.6, 0, z), (4.4, 272, h), S(K)), .4, 2) for f_ in (-1, 1) for z, h in ((F + 4.4, 8), (T - 7, 14))]
    q = len(parts); o = beam([(-154, 0), (154, 0), (154, 2.), (148, 3.6), (0, 9), (-148, 3.6), (-154, 2.)], X0 - 4, X1 + 4, S(K)); soft(o, .5, 2); set_down(q, (0, 0, T))
    [box((x, 0, T + 7.2), (1., 300, 2.2), S(K)) for x in (-187, 0, 187)]; [soft(box((x, e * 118, T + 5), (22, 18, 1.4), S(K)), .3, 2) for x in (-300, 300) for e in (-1, 1)]; [tube(arc((x - 6, e * 118, T + 5), (x, e * 118, T + 24), (x + 6, e * 118, T + 5), 10), 1.5, S('zinc'), 10) for x in (-300, 300) for e in (-1, 1)]
    # five doors on each side; the second from the back stands open and shows what works in there
    z0, z1 = F + 9, T - 14.6; H_ = z1 - z0; Zm = (z0 + z1) / 2; w = 143.6; OPEN = 3
    for e, face in ((-1, 'right'), (1, 'left')):
        for i in range(5):
            x = -359 + i * w; q = len(parts); D = i == OPEN and e < 0
            leaf(w - .5, H_ - .5, K, (0,), 3); yaw = FACE[face]
            if D: [(o.data.transform(Matrix.Diagonal((1, -1, 1, 1))), o.data.flip_normals()) for o in parts[q:]]; set_down(q, (x + w - .25, Y0 + .2, Zm), yaw + 1.98)
            elif e < 0: set_down(q, (x + .25, Y0 + .2, Zm), yaw)
            else: set_down(q, (x + w - .25, Y1 - .2, Zm), yaw)
            if D: strut((x + w - 6, Y0 + 2, z1 - 6), (x + w + 20, Y0 - 62, z1 - 16), sq(1.4, 1.4), S('zinc'))
        [box((-359 + i * w, e * 143.4, Zm), (7, 5, H_ + 4), S('dark')) for i in range(6)]
    # the ends: cold air in at the back, warm air out at the front, each through one wide louvre
    for f_, face in ((-1, 'back'), (1, 'front')): q = len(parts); louvre(266, H_, K); set_down(q, (f_ * 372.4, 0, Zm), FACE[face])
    # inside, where the door is open: sheets with holes over grey wool, a floor of ribbed plate, a lamp
    A, B = -30, 232; box(((A + B) / 2, 118, Zm), (B - A, 3, H_ + 8), S('foam')); [box((x, -10, Zm), (3, 256, H_ + 8), S('foam')) for x in (A, B)]; box(((A + B) / 2, -10, T - 5), (B - A, 270, 3), S('foam')); [strut((x, 116, F + 2), (x, 116, T - 8), channel(5, 3, .4), S('zinc'), (1, 0, 0)) for x in (A + 48, A + 120, A + 192)]
    q = len(parts); diesel(-8, -2, F); m = Matrix.Translation((0, 0, F * .01)) @ Matrix.Diagonal((1, 1, .985, 1)) @ Matrix.Translation((0, 0, -F * .01)); [o.data.transform(m) for o in parts[q:]]; soft(box((110, -100, T - 11), (90, 9, 6), S('dark')), .6); box((110, -100, T - 14.2), (84, 6, .5), lit('Tube'))
    # the switch room is behind the last door: a window of dark glass, the screen behind it, the red button
    x = -359 + 4.5 * w; soft(box((x, Y0 - 1.6, 236), (62, 3, 46), S('black')), 1.2, 3); box((x, Y0 - 3.2, 237), (50, .3, 33), panel(1)); stop((x + 40, Y0 - .6, 236), -pi / 2); strip((x - 14, Y0 - 3.4, 210), (x + 14, Y0 - 3.4, 210), 'right', w=1.)
    title('145 kW', (-359 + .5 * w, Y0 - .55, 268), 'right', 15, 'black'); title('145 kW', (359 - .5 * w, Y1 + .55, 268), 'left', 15, 'black'); [sign((x_, y, 262), a, 13) for x_, y, a in ((-359 + 4.88 * w, Y0 - .5, -pi / 2), (359 - 4.88 * w, Y1 + .5, pi / 2))]; tag((-359 + .16 * w, Y0 - .5, 100), -pi / 2, 14, 9); [sign((-359 + 1.12 * w, Y0 - .5, 268), -pi / 2, 9, 'mind')]
    # the roof: smoke goes out through a steel pipe with a flap, warm air of the engine room through a low cowl
    lathe((250, 0, T + 7), [(24, 0), (24, 1), (15, 5), (13.4, 6)], S('steel'), 'z', 40); lathe((250, 0, T + 8), [(11.4, 0), (11.4, 116), (10.6, 116), (10.6, 104)], S('tint'), 'z', 40); lathe((250, 0, T + 111), [(10.7, 0), (10.7, .3)], S('ink'), 'z', 30); q = len(parts); lathe((0, 0, 0), [(12.6, 0), (12.6, .7)], S('steel'), 'z', 32); [o.data.transform(Matrix.Translation((.03, 0, 0)) @ Matrix.Rotation(.62, 4, 'Y')) for o in parts[q:]]; set_down(q, (249, 0, T + 131)); box((239, 0, T + 126), (3, 4, 9), S('steel'))
    for x in (-250,): soft(box((x, 0, T + 15), (150, 150, 16), S(K)), 1., 3); [box((x, e * 75.3, T + 13), (138, .5, 9), S('ink')) for e in (-1, 1)]; [box((x, e * 75.8, T + 9.4 + i * 2.4), (138, .8, .5), S(K)) for e in (-1, 1) for i in range(4)]
    # its fuel comes in low at the back, through a cock, into the tank under it; how much there is shows on a glass; a neck to fill it by hand, a pipe it breathes through
    port((-404, -44, 62), (-1, 0, 0), 12, 8, 'steel'); pipe([(-394, -44, 62), (-376, -44, 62)], 5.4, 'steel', 6, 18, False); lathe((-386, -44, 62), [(7.4, -3.4), (7.4, 3.4)], S('dark'), 'x', 20); strut((-386, -44, 69), (-386, -30, 72), sq(1, 2.6), S('yellow'))
    x = -359 + .5 * w; lathe((x, -153.5, 52), [(5.4, 0), (5.4, -5), (6.6, -5), (6.6, -8), (5.6, -8.6)][::-1], S('dark'), 'y', 24); box((x + 40, -146, 46), (7, 11, 34), S('dark')); box((x + 40, -151.8, 46), (3, .4, 26), lit('Level')); pipe([(-330, 153, 60), (-330, 159, 60), (-330, 159, T + 22), (-330, 164, T + 27), (-330, 169, T + 20)], 2.2, 'zinc', 5, 12, False); [box((-330, 154, z), (6, 8, 1.4), S('zinc')) for z in (120, 220, 300)]
    # where the player's wire comes in: a post of its own on the slab, its cable goes down into the ground and up into the skid
    soft(box((0, -200, 62), (9, 9, 100), S('dark')), .5, 2); box((0, -200, 13), (18, 18, 2), S('dark')); [lathe((a * 6.4, -200 + b * 6.4, 14), [(1.3, 0), (1.3, 1.4)], S('zinc'), 'z', 6, .4) for a in (-1, 1) for b in (-1, 1)]; soft(box((0, -203, 112), (28, 13, 32), S('paint2')), .8, 3); lathe((0, -209.5, 112), [(5, -2.5), (5, 0)], S('black'), 'y', 20); tube([(0, -194, 100), (0, -192, 86), (0, -192, 12)], 1.7, S('black'), 8); tube([(30, -172, 11), (30, -172, 40), (30, -166, 47), (30, -154, 47)], 3.2, S('black'), 12); lathe((30, -172, 12), [(5.4, 0), (5.4, 3), (4, 4)], S('dark'), 'z', 18); lathe((30, -157, 47), [(5, 0), (5, 5)], S('dark'), 'y', 18)
    # two steps and a slim rail to the open door
    x = -359 + (OPEN + .5) * w; [(soft(box((x + 6, y, z), (92, 27, 3), S('zinc')), .3, 2), box((x + 6, y - 13.2, z), (92, .8, 3.4), S('yellow'))) for y, z in ((-169, 53), (-196, 32.5))]
    for e in (-1, 1): plate([(-183, 12), (-155, 12), (-155, 54), (-182, 54), (-182, 34), (-210, 34), (-210, 12)], -.4, .4, S('dark')).data.transform(Matrix.Translation(((x + 6 + e * 46.6) * .01, 0, 0)) @ Matrix.Rotation(pi / 2, 4, 'Z'))
    tube([(x - 43, -206, 12), (x - 43, -206, 132), (x - 43, -198, 140), (x - 43, -160, 170), (x - 43, -153, 170)], 1.7, S('dark'), 10); beacon((330, -110, T + 6), 3.4)

# ---- the press in clean covers: what moves and where the belts join is as in bigworks.py
@piece('PressNew', 4096)
def f():
    K, N = 'paint', 'dark'; W = 152
    for s in (-1, 1): strut((-66, s * (W - 9), 11), (66, s * (W - 9), 11), hbeam(16, 22, 1.8), S(N)); box((0, s * (W - 9), -13), (126, 6, 26), S('concrete')); box((s * 60, 0, -13), (6, 2 * W - 12, 26), S('concrete'))
    [strut((x, -W + 16, 12), (x, W - 16, 12), hbeam(12, 18, 1.4), S(N)) for x in (-60, 0, 60)]; [soft(box((0, y, 22.6), (131, 100, 1.4), S('zinc')), .3) for y in (-101, 0, 101)]; box((0, -W + .4, 21.6), (131, 1.4, 3.4), S('yellow')); G('Skid')
    soft(box((0, 0, 40), (90, 164, 34), S(N)), 1.8, 2); [(lambda q: (cover(w, 30, 'plain', K), set_down(q, at, a)))(len(parts)) for w, at, a in ((90, (0, 82, 41), pi / 2),)]; q = len(parts); cover(90, 30, 'hatch', K); set_down(q, (0, -82, 41), -pi / 2)
    for s in (-1, 1): soft(box((0, s * 45, 58), (92, 34, 5), S('steel')), .5); [box((0, s * y, 60.7), (92, 2, .5), S('ink')) for y in (36, 46, 56)]
    box((0, 0, 60.4), (92, 50, .9), S('rubber')); [lathe((x, -25, 57.4), [(2.4, 0), (2.4, 50)], S('zinc'), 'y', 12) for x in (-40, -30, 30, 40)]; soft(box((0, 0, 59.4), (48, 58, 5), S('tool')), .8); [soft(box((x, 0, 62.3), (3.4, 40, 1.6), S('tool')), .6) for x in (-12, -4, 4, 12)]; [lathe((x * 19, y * 23, 63), [(2, 0), (2, 15), (1.2, 16.4)], S('steel'), 'z', 14) for x in (-1, 1) for y in (-1, 1)]; G('Bed')
    for x in (-1, 1):
        for y in (-1, 1): c = (x * 37, y * 66); lathe((*c, 56), [(9.4, 0), (9.4, 190)], S('bright'), 'z', 40); lathe((*c, 57), [(14.4, 0), (14.4, 10), (13, 11.4), (11, 11.4)], S(N), 'z', 40); lathe((*c, 230), [(11, 0), (13, 0), (14.4, 1.4), (14.4, 14)], S(N), 'z', 40)
    G('Columns')
    # the crown behind six covers; over the cylinders a hood that lets their warmth out
    box((0, 0, 272), (100, 172, 54), S(N)); soft(box((0, 0, 243.4), (108, 180, 4), S(N)), .8); soft(box((0, 0, 301), (108, 180, 4), S(N)), .8)
    for face, at, c in (('right', (-50, -86, 246), [100]), ('front', (50, -86, 246), [86, 86]), ('back', (-50, 86, 246), [86, 86])): wall(face, at, c, [(54, ['plain' if len(c) == 1 else 'plain', 'plain'][:len(c)])])
    strip((-20, -90.6, 243.4), (20, -90.6, 243.4), 'right'); title('10', (-30, -90, 275), 'right', 24); title('6 kW', (-30, -90, 256), 'right', 8); sign((32, -90, 272), -pi / 2, 16, 'mind')
    box((0, 0, 334), (70, 140, 62), S(N)); wall('right', (-35, -70, 303), [70], [(62, ['vent'])]); wall('left', (35, 70, 303), [70], [(62, ['plain'])]); wall('front', (35, -70, 303), [70, 70], [(62, ['vent', 'vent'])]); wall('back', (-35, 70, 303), [70, 70], [(62, ['vent', 'vent'])]); soft(box((0, 0, 367), (80, 150, 4), S(K)), 1., 2)
    lathe((0, 0, 232), [(27, 0), (27, 11)], S(N), 'z', 40); [lathe((0, s * 54, 236), [(11, 0), (11, 7)], S(N), 'z', 24) for s in (-1, 1)]; [box((0, s * 40, 240.6), (60, 5, 2), lit('Tube')) for s in (-1, 1)]; G('Crown')
    z = 162; soft(box((0, 0, z), (90, 162, 34), S(N)), 2.4, 2); [(lambda q: (cover(w, h, 'plain', K), set_down(q, at, a)))(len(parts)) for w, h, at, a in ((56, 17, (0, -81, z + 6), -pi / 2), (56, 17, (0, 81, z + 6), pi / 2), (76, 17, (45, 0, z + 6), 0), (76, 17, (-45, 0, z + 6), pi))]; soft(box((0, 0, z - 10.4), (96, 168, 9), S('steel')), .9, 2); [bolts((0, s * 84, z - 10.4), 'y', 78, 0, 5, 1, 'zinc', 1.5, s) for s in (-1, 1)]; [bolts((s * 48, 0, z - 10.4), 'x', 92, 0, 6, 1, 'zinc', 1.5, s) for s in (-1, 1)]; box((0, -84.2, z - 16.6), (92, 1., 2.4), S('yellow'))
    for x in (-1, 1):
        for y in (-1, 1): lathe((x * 37, y * 66, z - 24), [(11, 0), (13.6, 1.4), (13.6, 45), (11, 47)], S(N), 'z', 40); lathe((x * 37, y * 66, z + 23), [(10.2, 0), (10.2, 1.4), (9.7, 1.8)], S('grease'), 'z', 40)
    lathe((0, 0, z + 17), [(24, 0), (24, 5), (22, 7), (15.6, 7), (15.6, 122)], S('bright'), 'z', 40); [lathe((0, s * 54, z + 17), [(9, 0), (9, 4), (5, 5), (5, 122)], S('bright'), 'z', 22) for s in (-1, 1)]
    soft(box((0, 0, z - 20), (72, 84, 7), S('steel')), .6); soft(box((0, 0, z - 28), (48, 56, 10), S('tool')), .8); [soft(box((x, 0, z - 34.4), (4.4, 40, 3.6), S('tool')), 1., 2) for x in (-16, -8, 0, 8, 16)]; [bolts((0, 0, z - 23.4), 'z', 62, 74, 2, 2, r=1.5, s=-1)]; [lathe((x * 19, y * 23, z - 36), [(3.6, 0), (3.6, 4)], S('steel'), 'z', 16) for x in (-1, 1) for y in (-1, 1)]; G('Ram', (0, 0, z))
    beam([(-9, 0), (9, 0), (7.4, 11), (-7.4, 11)], -21, 21, S('hot')).data.transform(Matrix.Translation((-.33, 0, .626)) @ Matrix.Rotation(pi / 2, 4, 'Z')); G('Plate', (-33, 0, 62.4))
    soft(box((35, 0, 63.4), (32, 44, 1.6), S('bright')), .5); [soft(box((35 + x, 0, 64.6), (3.6, 36, 1.8), S('bright')), .8, 2) for x in (-12, -4, 4, 12)]; G('Part', (33, 0, 62.7))
    for s in (-1, 1): strut((-44, s * 30.6, 66), (44, s * 30.6, 66), sq(3.4, 5), S('alu')); [soft(box((x, s * 26, 66), (5, 8, 3), S(N)), .4) for x in (-40, -26, 26, 40)]; [box((x, s * 31, 62), (6, 5, 4), S(N)) for x in (-38, 38)]
    G('Transfer', (0, 0, 66))
    for s in (-1, 1): # where the belts come in and go out: a tunnel of graphite, brushes, a lit edge
        q = len(parts); [soft(box((57, y * 35.6, 80), (22, 4, 52), S(N)), .8, 2) for y in (-1, 1)]; soft(box((57, 0, 107), (22, 75, 5), S(N)), .8, 2); box((57, 0, 56.8), (21, 67, 1), S(N)); lathe((62, -31, 59.8), [(.8, 0), (.8, 1), (2.2, 1), (2.2, 61), (.8, 61), (.8, 62)], S('zinc'), 'y', 12); [box((54, -28.5 + i * 9.5, 87), (.45, 9.3, 36), S('rubber')) for i in range(7)]; box((68.2, 0, 107), (.5, 60, 1.8), lit('Calm' if s < 0 else 'CalmAmber')); set_down(q, (0, 0, 0), 0 if s > 0 else pi)
    G('Mouths')
    for s in (-1, 1): soft(strut((s * 50, -96, 23), (s * 50, -96, 246), sq(7, 7), S(N), (1, 0, 0)), 1., 2); box((s * 50, -92, 244), (7, 10, 6), S(N)); box((s * 50, -99.7, 126), (2.4, .5, 130), S('ink'))
    G('GuardFrame'); q = len(parts); [strut((-45, 0, zz), (45, 0, zz), sq(3), S('yellow')) for zz in (-24, 24)]; [strut((s * 45, 0, -24), (s * 45, 0, 24), sq(3), S('yellow'), (1, .01, 0)) for s in (-1, 1)]; [strut((x, 0, -24), (x, 0, 24), sq(.8), S(N), (1, .01, 0)) for x in range(-38, 45, 7)]; set_down(q, (0, -96, 208)); G('Guard', (0, -96, 208))
    # behind, in a house of its own: oil, pumps, valves
    box((0, 121, 162), (118, 52, 276), S(N)); wall('left', (59, 147, 24), [59, 59], [(200, ['door', 'door']), (76, ['vent', 'vent'])]); wall('front', (59, 94, 24), [53], [(60, ['vent']), (140, ['plain']), (76, ['plain'])]); wall('back', (-59, 147, 24), [53], [(60, ['vent']), (140, ['plain']), (76, ['plain'])]); soft(box((0, 121, 302), (124, 60, 4), S(K)), 1., 2); soft(box((0, 94, 176), (112, 1.4, 120), S(K)), .6)
    [(soft(box((0, 92, zz), (108, 1, 1.2), S('ink')), .2)) for zz in (146, 206)]; title('10', (-30, 151, 190), 'left', 22); G('Pumps')
    [hose([(x, 91, 190), (x, 97, 160), (x * 1.1, 92, 138), (x, 86, 150), (x, 80, z)], 2., 'black', 9) for x in (-24, 24)]; G('Hoses')
    # in front: a slim pillar with the screen; the wire of the player comes in on the left
    soft(box((48, -130, 58), (20, 12, 70), S(N)), 2, 2); soft(box((48, -130, 24.6), (32, 26, 3), S(N)), .8); q = len(parts); soft(box((0, 0, 0), (5, 58, 38), S('ink')), 1.6, 2); box((2.65, 0, .6), (.3, 52, 31), panel(1)); box((2.7, 22, 17.6), (.3, 5, 1.6), lit('Calm')); [o.data.transform(Matrix.Rotation(-.5, 4, 'Y')) for o in parts[q:]]; set_down(q, (48, -134, 104), -pi / 2); stop((48, -136, 74), -pi / 2)
    soft(box((0, 60, 94), (54, 1.6, 54), S('white')), .5); soft(box((0, 57, 118), (52, 7, 6), S(N)), .8); box((0, 53.2, 118), (47, .5, 4), lit('Tube'))
    soft(box((-54, -140, 38), (12, 10, 30), S(N)), 1.); soft(box((-54, -140, 66), (26, 14, 30), S('white')), 1.4, 2); lathe((-54, -147, 66), [(5, -3), (5, 0)], S(N), 'y', 18); G('Front')
    rail([(52, 146), (-52, 146), (-52, -84), (52, -84), (52, 146)], 303, h=100, mat=N); ladder(65, 121, 24, 413, 0, N); beacon((-50, -84, 405), 3.); G('Top')

if __name__ == '__main__': works.go()
