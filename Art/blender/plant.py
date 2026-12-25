"""Power, water, oil and thought: the generators, pumps, the well, tanks and the server, of the same parts as the machines of works.py.
  blender -b -P Art/blender/plant.py [-- names]       Writes Art/genesis/works/GX_<Name>.glb; then Tools/works_import.py
Pipes join at x +-68 (Tank: and at y +-64, +-68), their middle at z 62. The post with the plug stands at y -67, keep it free."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from works import *
pieces.clear()

def port(at, way, L=16, r=8, mat='zinc'): # where a pipe of the player's joins: its flange looks along way
    at, w = Vector(at), Vector(way); pipe([at, at - w * L], r, mat)
def wrap(q, r): # what was made since q, flat on a drum's side at +X, bent round it
    for o in parts[q:]:
        b = bmesh.new(); b.from_mesh(o.data)
        for i in range(-9, 10): bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=1e-6, plane_co=(0, i * .015, 0), plane_no=(0, 1, 0))
        for v in b.verts: a = v.co.y / (r * .01); v.co = (v.co.x * cos(a), v.co.x * sin(a), v.co.z)
        b.to_mesh(o.data); b.free()
def seam_ring(at, axis, r, b=.7): lathe(at, [(r - .3, -b), (r + b * .7, -b * .3), (r + b * .7, b * .3), (r - .3, b)], S('weld'), axis, 40) # a bead round a drum
def bands(at, axis, r, zs, mat='steel', w=1.6): # hoops round a drum, with their locks
    i = 'xyz'.index(axis)
    for z in zs: p = Vector(at); p[i] = z; lathe(p, [(r, -w / 2), (r + .5, -w / 2), (r + .5, w / 2), (r, w / 2)], S(mat), axis, 40)
def drum(at, r, L, mat, axis='z', n=36, dome=.28): # a pressed vessel with domed ends
    d = r * dome; e = [(r * cos(t), d - d * sin(t)) for t in (1.45, 1.1, .75, .4, 0)]; f = [(r * cos(t), L - d + d * sin(t)) for t in (0, .4, .75, 1.1, 1.45)]; lathe(at, e + f, S(mat), axis, n)
def ladder(x, y, z0, z1, yaw=0., mat='yellow', cage=None): # stands 6 cm off what is behind it, looks along +X
    q = len(parts); [strut((0, s * 9, z0), (0, s * 9, z1), sq(3, 1), S(mat), (1, 0, 0)) for s in (-1, 1)]; n = int((z1 - z0) / 13); [tube([(0, -9, z0 + 8 + i * 13), (0, 9, z0 + 8 + i * 13)], .9, S('zinc'), 6) for i in range(n)]
    [strut((0, s * 9, z), (-10.6, s * 9, z), sq(3, 1), S(mat)) for s in (-1, 1) for z in (z0 + 14, (z0 + z1) / 2, z1 - 10)]; set_down(q, (x, y, 0), yaw)
def wheel(at, axis, r=7, mat='red'): # a valve's handwheel
    q = len(parts); tube([Vector((0, r * cos(a), r * sin(a))) for a in [2 * pi * i / 20 for i in range(21)]], .9, S(mat), 6); [box((0, 0, 0), (.8, 1.2, r * 1.9), S(mat), (a, 0, 0)) for a in (0, pi / 3, 2 * pi / 3)]; lathe((-5, 0, 0), [(1, 0), (1, 6), (1.8, 6), (1.8, 7)], S('steel'), 'x', 8)
    m = Vector(axis).to_track_quat('X', 'Z').to_matrix().to_4x4(); m.translation = Vector(at) * .01; [o.data.transform(m) for o in parts[q:]]
def stack(at, r, h, mat='hot', cap=True): # a chimney with a collar at its joint
    lathe(at, [(r, 0), (r, h), (r * .88, h), (r * .88, h - 6)], S(mat), 'z', 24); [lathe(Vector(at) + Vector((0, 0, z)), [(r * 1.35, 0), (r * 1.35, 1.6)], S(mat), 'z', 24) for z in (0, 2)]; ring(Vector(at) + Vector((0, 0, 3.6)), 'z', r * 1.18, 8, b=.7)

# ---- burning oil: a six-cylinder diesel on a frame, a radiator with its fan, an alternator
@piece('FuelGen')
def f():
    base(132, 116, 12, 'yellow'); K = 'yellow'
    for s in (-1, 1): strut((-60, s * 15, 17), (62, s * 15, 17), hbeam(8, 10), S('dark')); [lathe((x, s * 15, 22), [(4, 0), (4.4, 1), (4.4, 3), (4, 4)], S('rubber'), 'z', 14) for x in (-40, 8, 32, 54)]
    plate([(-46, 26), (16, 26), (18, 34), (18, 70), (-48, 70), (-48, 34)], -15, 15, S(K)); soft(box((-15, 0, 28), (56, 22, 9), S('dark')), 1.5); [bolt((x, s * 15.2, 31), 'y', S('zinc'), .9, s) for s in (-1, 1) for x in range(-42, 15, 8)]
    for i in range(6): # heads and covers, injectors with their pipes
        x = -42 + 10.6 * i; soft(box((x, 0, 75), (9.8, 27, 11), S('cast')), .8); soft(box((x, 2, 84), (9.2, 18, 8), S(K)), 2, 2); [bolt((x, y, 88), 'z', S('zinc'), .9) for y in (-3, 7)]; lathe((x, -10.5, 80), [(1.5, 0), (1.5, 6), (1, 7)], S('steel'), 'z', 8); tube([(x, -10.5, 87), (x + 1, -14.5, 86), (x * .5 - 12, -18, 74), (-26 + i * 3.4, -19, 63)], .45, S('zinc'), 5)
    soft(box((-17, -20, 54), (26, 9, 14), S('alu')), 1); [lathe((-26 + i * 3.4, -19, 61), [(1.1, 0), (1.1, 2.4)], S('zinc'), 'z', 6) for i in range(6)]; [lathe((x, -22, 34), [(4.6, 0), (4.6, 13), (3.4, 14.4)], S(('white', 'black')[i]), 'z', 18) for i, x in enumerate((-36, -2))]; [box((x, -18, 49), (9, 8, 3), S('cast')) for x in (-36, -2)]
    tube([(-46, 18.5, 77), (-30, 19.5, 77), (0, 19.5, 77), (10, 19, 79), (14, 14, 86), (14, 6, 96), (14, 0, 104)], 4.2, S('hot'), 14); [tube([(-42 + 10.6 * i, 12, 76), (-42 + 10.6 * i, 19, 77)], 3, S('hot'), 10) for i in range(6)]; stack((14, 0, 104), 5, 24); drum((14, 0, 112), 10, 38, 'hot', n=28); stack((14, 0, 148), 4.4, 25); lathe((14, 0, 173), [(5.4, -2), (5.4, 0), (4.4, 0)], S('hot'), 'z', 20)
    lathe((-10, 26, 72), [(3, 0), (8, 1.4), (8, 7), (5, 9), (5, 13)], S('cast'), 'x', 22); hose([(3, 26, 72), (12, 27, 70), (18, 24, 58), (16, 15, 52)], 3, 'black', 10, True)
    # the alternator, and the box over it
    lathe((18, 0, 48), [(21, 0), (24, 2), (24, 7), (22, 8), (22, 36), (24, 37), (24, 42), (19, 44), (8, 44.2)], S('blue'), 'x', 32); [box((38, 22.4 * cos(a), 48 + 22.4 * sin(a)), (28, 1.2, 2.4) if abs(cos(a)) > .7 else (28, 2.4, 1.2), S('blue')) for a in [2 * pi * i / 22 for i in range(22)] if sin(a) < .8]; [slats((62.3, y, 48), 0, 12, 18, 6, 'blue') for y in (-9, 9)]; ring((60, 0, 48), 'x', 21, 8, b=.9)
    soft(box((40, 0, 78), (30, 30, 15), S('blue')), 1); soft(box((40, 0, 86.4), (31, 31, 1.6), S('blue')), .3); sign((55.2, 0, 78), 0, 9)
    # the radiator with the fan behind it
    for s in (-1, 1): soft(box((-58, s * 40.7, 61), (12.4, 5, 82), S(K)), .5)
    soft(box((-58, 0, 105), (13, 87, 8), S(K)), 1.2); soft(box((-58, 0, 17), (13, 87, 8), S(K)), .8); box((-54.6, 0, 61), (3, 78, 82), S('ink')); [box((-56.4, y, 61), (.8, 1., 82), S('copper')) for y in range(-37, 38, 3) if abs(y) > 31]; [box((-56.6, 0, z), (.5, 78, .5), S('dark')) for z in range(22, 101, 4) if abs(z - 60) > 30]
    # the fan pulls through a round mouth: a shroud, seven blades, a guard of wire
    lathe((-63.4, 0, 60), [(36, 0), (36, 1.2), (33.6, 1.2), (33.6, 7), (32.6, 7), (32.6, 0)], S(K), 'x', 40)
    for y, z, w, h in ((0, 98, 78, 8), (0, 23, 78, 6), (-37, 60, 5, 70), (37, 60, 5, 70)): soft(box((-61.8, y, z), (1.4, w, h), S(K)), .3)
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): mesh([(-62.4, a * 35, 60 + b * 35)] + [(-62.4, a * 34.4 * cos(t), 60 + b * 34.4 * sin(t)) for t in [pi / 2 * i / 8 for i in range(9)]] + [(-61.2, a * 35, 60 + b * 35)] + [(-61.2, a * 34.4 * cos(t), 60 + b * 34.4 * sin(t)) for t in [pi / 2 * i / 8 for i in range(9)]], [(0, i, i + 1) for i in range(1, 9)] + [(10, 10 + i + 1, 10 + i) for i in range(1, 9)] + [(i, 10 + i, 11 + i, i + 1) for i in range(1, 9)] + [(0, 10, 11, 1), (0, 9, 19, 10)], S(K))
    for a in [2 * pi * i / 7 for i in range(7)]: q = len(parts); o = box((0, 0, 19), (.8, 13, 25), S('white'), (0, 0, .62)); o.data.transform(Matrix.Translation((-.59, 0, .60)) @ Matrix.Rotation(a, 4, 'X'))
    lathe((-62.4, 0, 60), [(2, 0), (6.5, 1), (7, 5)], S('red'), 'x', 20); [tube([(-64.6, r_ * cos(t), 60 + r_ * sin(t)) for t in [2 * pi * i / 32 for i in range(33)]], .35, S('zinc'), 5) for r_ in (8, 14, 20, 26, 32)]; [tube([(-64.6, 8 * cos(t), 60 + 8 * sin(t)), (-64.6, 34 * cos(t), 60 + 34 * sin(t)), (-62.6, 35.4 * cos(t), 60 + 35.4 * sin(t))], .45, S('zinc'), 5) for t in [2 * pi * i / 8 for i in range(8)]]; lathe((-58, 20, 108.6), [(3.4, 0), (3.4, 3), (2.8, 4)], S('steel'), 'z', 14)
    lathe((-54, 0, 58), [(30, 0), (30, 6), (28.8, 6), (28.8, 0)], S('black'), 'x', 36); [strut((-50.5, 4 * cos(a), 58 + 4 * sin(a)), (-50.5, 26 * cos(a), 58 + 26 * sin(a)), sq(8, .6), S('dark'), (1, .5, .1)) for a in [2 * pi * i / 7 for i in range(7)]]; lathe((-52, 0, 58), [(6, 0), (6, 4), (3, 5)], S('cast'), 'x', 18); lathe((-51.5, -30, 104.6), [(4.2, 0), (4.2, 1.4), (3, 1.4), (3, 4.6)], S('cast'), 'x', 20); lathe((-43.6, -13, 74.4), [(3.4, -5), (3.4, -2), (5, -2), (5, 0)], S('cast'), 'y', 20); hose([(-47.6, -30, 104.6), (-40, -30, 104.2), (-36.4, -30, 98), (-37.4, -30, 86), (-42, -29.6, 77), (-43.6, -25, 74.6), (-43.6, -17.4, 74.4)], 2.6, 'black', 10)   # hot water: from the head to the tank on top of the radiator
    
    # its oil, in at the back
    drum((-54, -45, 30), 12, 88, 'red', 'x', 30); [seam_ring((x, -45, 30), 'x', 12.1) for x in (-46, -10, 26)]; bands((0, -45, 30), 'x', 12, (-40, 20)); [box((x, -45, 16), (6, 20, 9), S('dark')) for x in (-40, 20)]; port((-68, -44, 62), (-1, 0, 0), 14, 6); lathe((-61, -44, 62), [(7, 0), (7, 5)], S('red'), 'x', 18); tag((4, -57.1, 31), -pi / 2, 12, 7); pipe([(-54, -44, 62), (-46, -44, 62), (-46, -44, 41)], 3.4, 'zinc', 6, 12, False); wheel((-46, -51, 55), (0, -1, 0), 5); lathe((8, -45, 41), [(2.6, 0), (2.6, 4), (3, 4), (3, 6)], S('black'), 'z', 12); hose([(24, -45, 41), (24, -34, 46), (0, -26, 48), (-14, -25, 48)], .9)
    cabinet((30, 45, 13), pi / 2, 46, 22, 98, K, True); hose([(30, 34, 90), (32, 26, 96), (38, 16, 88)], 1.6); stop((52.8, 45, 96)); beacon((30, 45, 113)); box((0, 58.2, 7), (60, .5, 7), S('hazard'))

# ---- burning coal: a riveted boiler, a hopper over its grate, a turbine beside it
@piece('CoalGen')
def f():
    base(134, 190, 12, 'hot'); Y = 8; K = 'cast'
    for x in (-38, 0, 38): strut((x, -90, 8), (x, 90, 8), hbeam(9, 9), S('dark'))
    for x in (-40, 38): q = beam([(-34, 14), (34, 14), (34, 30), (30, 52), (-30, 52), (-34, 30)], x - 5, x + 5, S('dark')); q.data.transform(Matrix.Translation((0, Y * .01, 0))); [bolt((x + q, Y + s * 38, 14.4), 'z', S('zinc'), 1.1) for s in (-1, 1) for q in (-3, 3)]; box((x, Y, 14), (16, 84, 1.4), S('dark'))
    lathe((-62, Y, 78), [(30, 0), (38, 1.2), (38, 112), (34, 115), (14, 119)], S(K), 'x', 44); lathe((55.4, Y, 78), [(15, 0), (15, 3), (12, 4.4), (4, 5)], S(K), 'x', 28); ring((58.4, Y, 78), 'x', 13.2, 10, b=.9); ring((52, Y, 78), 'x', 36, 24, b=.8); gauge((57, Y + 20, 92), 0, 5); gauge((57, Y - 20, 92), 0, 5)
    for x in (-61, -26, 8, 42): lathe((x, Y, 78), [(38, 0), (38.8, 0), (38.8, 7), (38, 7)], S(K), 'x', 44); [bolt((x + k, Y + 38.6 * cos(a), 78 + 38.6 * sin(a)), 'z' if abs(sin(a)) > .7 else 'y', S(K), .75, (1 if sin(a) > 0 else -1) if abs(sin(a)) > .7 else (1 if cos(a) > 0 else -1)) for k in (3.5,) for a in [2 * pi * i / 30 for i in range(30)] if sin(a) > -.6]
    strut((-60, Y + 38.4, 78), (50, Y + 38.4, 78), sq(.8, 7), S(K)) # the seam along it
    lathe((-64.4, Y, 78), [(35, 0), (35, 2.4)], S(K), 'x', 40); ring((-64.2, Y, 78), 'x', 32.6, 18, b=1., s=-1)
    for z, w, h in ((86, 27, 19), (52, 27, 11)): ([soft(box((-66.9, Y + k * (w / 2 + 2), z), (5, 4, h + 8), S('hot')), .5) for k in (-1, 1)], [soft(box((-66.9, Y, z + k * (h / 2 + 2)), (5, w, 4), S('hot')), .5) for k in (-1, 1)]) if z > 60 else soft(box((-65.8, Y, z), (2.6, w + 4, h + 4), S('hot')), .6); soft(box((-67.2, Y, z), (1.6, w, h), S('hot')), .7) if z < 60 else (box((-64.4, Y, z), (1., w, h), lit('Coals')), [box((-66.6, Y + s * w / 2, z), (3.6, .5, h), lit('Dim')) for s in (-1, 1)], box((-66.6, Y, z - h / 2), (3.6, w, .5), lit('Dim')), box((-66.6, Y, z + h / 2), (3.6, w, .5), lit('Dim')))
    [box((-69, Y - 13.5 + i * 3, 86), (.9, 1.1, 20), S('cast')) for i in range(10)]; [box((-68, Y + s * 16, 86 + k), (1.2, 5, 2.2), S('steel')) for s in (-1, 1) for k in (-6, 6)]; lathe((-68.2, Y - 9, 52), [(1.6, 0), (1.6, 1.4)], S('steel'), 'x', 10)
    box((-59, 0, 61), (17, 52, 1.2), S('rubber')); [(soft(box((-64, s * 31, 63), (12, 2, 13), S('dark')), .3), lathe((-66, s * 31 - 1.8, 59.4), [(3, 0), (3, 3.6)], S('cast'), 'y', 14), box((-60, s * 28.5, 63), (4, 6, 9), S('dark')), [bolt((-61, s * 32, 63 + k), 'y', S('zinc'), .8, s) for k in (-4, 4)]) for s in (-1, 1)]; lathe((-66, -30, 59.4), [(.8, 0), (.8, 1), (2.2, 1), (2.2, 59), (.8, 59), (.8, 60)], S('zinc'), 'y', 12)
    # a bunker with coal in it
    H = [(-66, 154), (-34, 154), (-34, 126), (-42, 112), (-58, 112), (-66, 126)]
    for s in (-1, 1): plate(H, Y + s * 31 - .6, Y + s * 31 + .6, S('paint')); [strut((x, Y + s * 32.4, 122), (x, Y + s * 32.4, 154), sq(2.4, 2), S('paint'), (1, 0, 0)) for x in (-58, -50, -42)]
    box((-66, Y, 140), (1.2, 62, 28), S('paint')); box((-34, Y, 138), (1.2, 62, 32), S('paint')); box((-62, Y, 119), (1.2, 62, 17), S('paint'), (0, -.52, 0)); box((-38, Y, 119), (1.2, 62, 17), S('paint'), (0, .52, 0)); [box((x, Y, 154), (3.4, 66, 2.4), S('paint')) for x in (-66, -34)]; [box((-50, Y + s * 32, 154), (35, 3.4, 2.4), S('paint')) for s in (-1, 1)]; box((-50, Y, 150), (30, 60, 2), S('coal')); sign((-67.2, Y, 142), pi, 13, 'mind')
    for i in range(120): r = random.uniform(2.4, 5.6); u, v = random.uniform(-1, 1), random.uniform(-1, 1); soft(box((-50 + 13.5 * u, Y + 27.5 * v, 151 + 11 * (1 - max(u * u, v * v)) + random.uniform(-1, 1.5)), (r * 1.3, r, r), S('coal'), [random.uniform(0, 3) for _ in range(3)]), r * .22)
    # smoke, steam and safety
    lathe((-34 + 13, Y, 112), [(16, 0), (13, 6), (12, 10)], S('hot'), 'z', 28); stack((-21, Y, 121), 9.4, 60)
    tube([(-21, Y, 178)] + arc((-21, Y, 182), (-21, Y, 191), (-28, Y, 196), 5) + arc((-28, Y, 196), (-34, Y, 200), (-34, Y, 208), 5) + [(-34, Y, 220)], 8.4, S('hot'), 20); [lathe((-34, Y, z), [(9.6, 0), (9.6, 2)], S('hot'), 'z', 22) for z in (208, 217)]
    lathe((16, Y, 113), [(13, 0), (13, 14), (15, 14), (15, 17), (11, 22), (4, 24)], S(K), 'z', 28); ring((16, Y, 130), 'z', 13.6, 10, b=.8); pipe([(16, Y + 0, 137), (16, Y, 150), (16, -58, 150), (16, -58, 90)], 5, 'zinc', 12, 16); lathe((16, -58, 66), [(8, 0), (7.4, 17), (10, 18.5), (10, 21), (6, 21)], S('green'), 'z', 24); ring((16, -58, 87), 'z', 8.6, 8, b=.7); pipe([(8, -58, 58), (-5, -58, 58), (-5, -58, 134), (-5, -30, 134), (-21, -30, 134), (-21, Y - 7, 134)], 4.6, 'hot', 8, 14, False); lathe((3.4, -58, 58), [(9, 0), (9, 2.6)], S('green'), 'x', 24); lathe((-21, Y - 14, 134), [(6.6, 0), (6.6, 2), (5.4, 6)], S('hot'), 'y', 20); [(lathe((-5, -58, z), [(5.6, 0), (5.6, 2)], S('hot'), 'z', 18)) for z in (80, 112)]; strut((-5, -46, 116), (-5, -20, 96), sq(3, 1), S('dark'), (1, 0, 0)); soft(box((-5, -52, 114), (12, 14, 3), S('dark')), .4); wheel((16, -22, 163), (0, 0, 1), 8); lathe((16, -22, 154), [(3.6, 0), (3.6, 4), (1, 4), (1, 9)], S('cast'), 'z', 12); lathe((16, -22, 145), [(7, 0), (7, 10)], S('cast'), 'z', 16)
    for x in (34, 42): lathe((x, Y, 114), [(3, 0), (3, 7), (2, 8), (2, 15), (3, 15), (3, 18)], S('copper'), 'z', 12)
    # the turbine, its generator
    for x in (12, 44): strut((x, -84, 24), (x, -34, 24), hbeam(8, 20), S('dark'))
    lathe((6, -58, 58), [(12, 0), (15, 3), (18, 5), (18, 8), (23, 10), (27, 24), (27, 31), (21, 32), (12, 35)], S('green'), 'x', 40); [lathe((x, -58, 58), [(29, 0), (29, 2)], S('green'), 'x', 40) for x in (30, 32.2)]; ring((34.2, -58, 58), 'x', 27.6, 16, b=.8); soft(box((24, -58, 58), (36, 60, 3), S('green')), .4); [bolt((x, -58 + s * 28.6, 59.5), 'z', S('zinc'), .9) for s in (-1, 1) for x in (12, 20, 28, 36)]
    lathe((44, -58, 58), [(20, 0), (22, 1), (22, 18), (18, 20), (6, 20.2)], S('blue'), 'x', 36); slats((64.3, -58, 58), 0, 22, 20, 7, 'blue'); [box((53, -58 + 22.4 * cos(a), 58 + 22.4 * sin(a)), (15, 2, 1.4), S('blue'), (a, 0, 0)) for a in [2 * pi * i / 24 for i in range(24)]]; soft(box((52, -58, 84), (16, 22, 9), S('blue')), .8); sign((60.1, -58, 84), 0, 7)
    # water in: a pump on the way to the drum, a glass that shows how much there is
    port((-68, -64, 62), (-1, 0, 0), 18, 8); pipe([(-50, -64, 62), (-42, -64, 62), (-42, -64, 30), (-22, -64, 30)], 6, 'zinc', 9, 14, False); lathe((-24, -64, 30), [(8, 0), (11, 2), (11, 10), (7, 12)], S('blue'), 'x', 22); box((-14, -64, 17), (24, 18, 6), S('dark')); tube([(-19, -64, 40), (-19, -64, 52), (-19, -44, 62), (-19, -20, 68)], 4, S('zinc'), 12); lathe((-19, -31.6, 65.4), [(7, 0), (7, 2.4)], S('cast'), 'y', 20); wheel((-42, -72, 50), (0, -1, 0), 5.5)
    gauge((-46, Y - 40.5, 92), -pi / 2, 5.4); gauge((-33, Y - 40.5, 92), -pi / 2, 4); lathe((30, Y - 43, 62), [(1.6, 0), (1.6, 32)], S('steel'), 'z', 10); [tube([(30, Y - 36, z), (30, Y - 43, z)], 1.6, S('copper'), 8) for z in (62, 94)]
    # behind: a step, a rail and pipes along the shell
    for i, z in enumerate((70, 63, 56)): tube([(-52, Y + 28, z)] + [(-48, Y + 42.4, z), (44, Y + 42.4, z), (48, Y + 28, z)], 1.7, S(('copper', 'zinc', 'red')[i]), 8); [box((x, Y + 41.4, 63), (3, 4, 20), S('dark')) for x in (-30, 6, 38)]
    cabinet((38, 82, 13), pi / 2, 42, 18, 82, 'paint', True); hose([(38, 74, 88), (40, 60, 98), (46, 40, 100), (50, -40, 96), (52, -52, 86)], 1.6); stop((58.8, 82, 84)); [box((x, s * 94.6, 7), (40, .6, 7), S('hazard')) for x in (-40, 40) for s in (-1, 1)]
    # a deck of grating to stand on by the drum
    [strut((-62, y, 14), (4, y, 14), sq(4, 3), S('dark')) for y in (55, 89)]; box((-26, 72, 30), (62, 40, 2), S('dark')); [box((-26, 53.5 + i * 3.4, 31.4), (62, .8, 1.4), S('zinc')) for i in range(12)]; [strut((x, y, 13), (x, y, 30), sq(4), S('dark')) for x in (-54, 2) for y in (55, 89)]; [strut((x, 91, 30), (x, 91, 92), sq(3.4), S('yellow')) for x in (-55, -26, 3)]; [strut((-56, 91, z), (4, 91, z), sq(3), S('yellow')) for z in (62, 92)]; box((-26, 92, 35), (62, .8, 8), S('yellow'))

# ---- burning what rots: a digester's stove, its hopper of chips, a small engine
def guy(a): # one stay of the chimney: from an eye on the clamp down to a lug on the dome, a turnbuckle to tighten it
    P = lambda r, z: (-10 + r * cos(a), r * sin(a), z); L = lambda t: P(11.8 + 21.8 * t, 187 - 68 * t); loop = lambda r, z: tube([P(r + 1.3 * cos(t), z + 1.3 * sin(t)) for t in [2 * pi * i / 10 for i in range(11)]], .45, S('zinc'), 5)
    tube([L(.02), L(.98)], .45, S('zinc'), 5); tube([L(.74), L(.86)], 1.25, S('zinc'), 8); [tube([L(t - .012), L(t + .012)], 1.6, S('steel'), 6) for t in (.74, .86)]
    box(P(10.6, 187), (3.6, 1.2, 3), S('zinc2'), (0, 0, a)); loop(12., 187); soft(box(P(33.4, 115), (6, 1.4, 8), S('hot'), (0, 0, a)), .3); loop(33.4, 119)
@piece('Bio')
def f():
    base(130, 126, 12, 'green'); K = 'green'
    lathe((-10, 0, 14), [(34, 0), (40, 3), (40, 88), (36, 92)], S(K), 'z', 44); [lathe((-10, 0, z), [(40, 0), (41.6, 0), (41.6, 4), (40, 4)], S(K), 'z', 44) for z in (17, 56, 98)]; ring((-10, 0, 102), 'z', 39.4, 20, b=.8)
    lathe((-10, 0, 106), [(39, 0), (37, 5), (28, 12), (16, 18), (14, 20), (14, 24)], S('hot'), 'z', 40); lathe((-10, 0, 127), [(17, 0), (17, 2), (17, 4)], S('hot'), 'z', 28); stack((-10, 0, 131), 8.4, 66); [(lathe((-10, 0, z), [(8.4, 0), (9.8, 0), (9.8, 2.6), (8.4, 2.6)], S('zinc2'), 'z', 28), soft(box((-10, -10.6, z + 1.3), (4, 3, 2.6), S('zinc2')), .3), bolt((-7.4, -10.6, z + 1.3), 'x', S('zinc'), .7)) for z in (150, 168, 186)]; weld([(-1.55, 0, 132), (-1.55, 0, 192)], .5); lathe((-10, -13, 142), [(1, 0), (1, 26)], S('steel'), 'y', 8); strut((-10, -13.6, 142), (-10, -13.6, 151), sq(2, 1), S('red'), (0, 1, 0)); [guy(a) for a in (.9, 3., 5.1)]; lathe((-10, 0, 199), [(13, 0), (13, .8), (2, 7)], S('hot'), 'z', 24); [tube([(-10 + 8 * cos(a), 8 * sin(a), 194), (-10 + 10.4 * cos(a), 10.4 * sin(a), 200)], .7, S('hot'), 5) for a in (0, 2.1, 4.2)]
    # a door with a glass, in which it burns
    q = len(parts); soft(box((39.6, 0, 44), (5, 34, 36), S('cast')), 1.4); soft(box((42.8, 0, 44), (2.4, 28, 30), S('cast')), 1.); box((43.4, 0, 46), (2.2, 17, 15), lit('Coals')); [soft(box((44.4, s * 9.6, 46), (3.4, 3, 21), S('brick')), .4) for s in (-1, 1)]; [soft(box((44.4, 0, 46 + s * 8.8), (3.4, 21, 3), S('brick')), .4) for s in (-1, 1)]; [box((45.2, -6 + 4 * i, 46), (1., 1., 15), S('cast')) for i in range(4)]; [lathe((43, 15.4, z), [(1.6, 0), (1.6, 6)], S('steel'), 'z', 10) for z in (34, 50)]; tube([(44, -12, 42), (47, -12, 42), (47, -12, 50), (44, -12, 50)], .9, S('steel'), 7); soft(box((41, 0, 21), (5, 28, 6), S('cast')), .8); set_down(q, (-10, 0, 0), pi / 2)
    mouth(-1, 0, K); box((-46, 0, 61), (14, 48, 1), S('rubber')); [plate([(-48, 57), (-34, 57), (-34, 96), (-48, 96)], s * 26 - .6, s * 26 + .6, S(K)) for s in (-1, 1)]
    # a gas engine and its generator across the front
    for s in (-1, 1): strut((44 + s * 11, -44, 17), (44 + s * 11, 50, 17), hbeam(7, 9), S('dark'))
    soft(box((44, -18, 40), (26, 40, 34), S('yellow')), 2, 2); [soft(box((44, -30 + 13 * i, 64), (22, 11, 14), S('cast')), 1.) for i in range(3)]; [box((44, -30 + 13 * i, 60 + k * 3.4), (25, 12.4, .8), S('cast')) for i in range(3) for k in range(4)]; [soft(box((44, -30 + 13 * i, 73), (15, 10, 5), S('red')), 1.2) for i in range(3)]; [hose([(52, -30 + 13 * i, 76), (59, -29 + 12 * i, 72), (58, -22 + 5 * i, 54)], .6, 'black', 5, False) for i in range(3)]
    lathe((44, 6, 40), [(14, 0), (17, 2), (17, 34), (14, 37), (5, 37.2)], S('blue'), 'y', 30); slats((44, 43.3, 40), pi / 2, 18, 16, 6, 'blue'); [box((44 + 17.3 * cos(a), 24, 40 + 17.3 * sin(a)), (1.6, 28, 1.2), S('blue'), (0, -a, 0)) for a in [2 * pi * i / 20 for i in range(20)]]; soft(box((44, 24, 63), (18, 20, 12), S('blue')), .8); sign((53.2, 24, 63), 0, 8); lathe((44, -44, 40), [(12, 0), (12, 5)], S('cast'), 'y', 26); lathe((44, -46, 40), [(5, 0), (5, 3)], S('steel'), 'y', 14)
    pipe([(4, -20, 112), (14, -20, 112), (32, -20, 112), (32, -20, 68)], 4.4, 'zinc', 8, 14, False); lathe((11, -20, 112), [(9, 0), (9, 3), (7, 5)], S('hot'), 'x', 20); soft(box((30.6, -17, 61), (7, 38, 9), S('cast')), 1.2); lathe((32, -20, 65), [(7.4, 0), (7.4, 2), (7.4, 2.4), (7.4, 4.4)], S('zinc'), 'z', 20); ring((32, -20, 69.4), 'z', 6, 6, b=.6); [bolt((26.9, -17 + d, 61), 'x', S('zinc'), .8, -1) for d in (-15, 0, 15)]; soft(box((58.6, -17, 53), (4.6, 17, 9), S('black')), .8); lathe((22, -20, 112), [(7, -5), (7, 5)], S('blue'), 'x', 18); wheel((22, -20, 125), (0, 0, 1), 6); lathe((22, -20, 116), [(1.2, 0), (1.2, 8)], S('steel'), 'z', 8)
    gauge((-33, 34.6, 94), 2.2, 5); cabinet((-40, 48, 13), pi / 2, 34, 18, 74, 'paint', True); hose([(-28, 48, 80), (-10, 52, 92), (20, 46, 90), (40, 32, 69)], 1.5); stop((15, 59, 88), pi / 2); strut((15, 57, 13), (15, 57, 92), sq(4), S('yellow'), (1, 0, 0)); drum((-42, -46, 13), 11, 62, 'red', n=26); lathe((-42, -46, 74), [(3, 0), (3, 5), (1.6, 6), (1.6, 9)], S('steel'), 'z', 12); bands((-42, -46, 0), 'z', 11, (30, 58)); hose([(-42, -46, 82), (-32, -44, 90), (-26, -36, 84)], .9)
    [box((x, s * 62.6, 7), (30, .5, 7), S('hazard')) for x in (-40, 40) for s in (-1, 1)]

# ---- water
@piece('Pump')
def f(): # a tall motor on a volute; up from the ground, out at the front; a pressure tank beside it
    base(128, 118, 10, 'blue', deck='dark'); K = 'blue'; X = -14
    lathe((X, 0, 11), [(24, 0), (24, 3), (15, 4), (15, 10)], S('cast'), 'z', 30); ring((X, 0, 14), 'z', 20, 8, b=1.2); n = 40; P = [(27 + 7 * (i / n)) for i in range(n)]
    for z0, z1, k in ((20, 25, .86), (25, 43, 1.), (43, 48, .86)): V = [(X + P[i] * k * cos(2 * pi * i / n), P[i] * k * sin(2 * pi * i / n), z) for z in (z0, z1) for i in range(n)]; mesh(V, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], S(K), .9)
    lathe((X, 0, 48), [(23, 0), (23, 3), (14, 4), (13, 16), (17, 17), (17, 20)], S('cast'), 'z', 30); ring((X, 0, 51), 'z', 19, 10, b=1.); lathe((X, 0, 56), [(6, 0), (6, 9)], S('steel'), 'z', 16); motor((X, 0, 68), (0, 0, 1), 17.5, 66, K)
    pipe([(X, 28, 34), (X, 47, 34), (X, 47, -30)], 8, 'zinc', 14, 18); lathe((X, 47, 10.6), [(14, 0), (14, 2.6), (9.4, 3.2), (8.6, 5)], S('zinc'), 'z', 28); ring((X, 47, 13.2), 'z', 11.6, 8, b=.9); wheel((X, 47, 62), (0, 0, 1), 8); lathe((X, 47, 38), [(6, 0), (6, 12), (3, 14), (1.2, 14), (1.2, 22)], S('cast'), 'z', 16)
    pipe([(20, 6, 34), (36, 6, 34), (36, 0, 62), (56, 0, 62)], 8, 'zinc', 12, 18, False); port((68, 0, 62), (1, 0, 0), 22, 8); lathe((22, 6, 34), [(13, -1.6), (13, 0), (13, 1.8)], S('zinc'), 'x', 24)
    # its tank
    drum((32, -38, 16), 18, 94, K, n=36); [(strut((32 + 16.6 * cos(a), -38 + 16.6 * sin(a), 11), (32 + 16.6 * cos(a), -38 + 16.6 * sin(a), 30), sq(2.4, 5), S(K), (cos(a), sin(a), 0)), box((32 + 18.4 * cos(a), -38 + 18.4 * sin(a), 11.4), (7, 7, 1.4), S(K), (0, 0, a)), bolt((32 + 20 * cos(a), -38 + 20 * sin(a), 12.1), 'z', S('zinc'), .9)) for a in (-.6, 1.5, 3.6)]; bands((32, -38, 0), 'z', 18, (38, 88), K); q = len(parts); tag((18.1, 0, 66), 0, 10, 7); wrap(q, 18); set_down(q, (32, -38, 0), 0); lathe((32, -38, 109), [(4, 0), (4, 3), (1.4, 4), (1.4, 7)], S('steel'), 'z', 14); tube([(32, -22, 24), (32, -12, 24), (34, -4, 30), (36, 2, 40)], 3, S('zinc'), 12)
    gauge((41, -1, 82), 0, 5.4); lathe((38, -1, 69), [(1.3, 0), (1.3, 10)], S('copper'), 'z', 8); lathe((36, -1, 78), [(1.6, 0), (1.6, 6)], S('copper'), 'x', 8)
    cabinet((34, 42, 11), pi / 2, 34, 18, 82, 'paint', True); hose([(26, 33.4, 82), (26, 27, 83), (20, 17, 95), (8, 8, 99), (-2, 2, 96)], 1.5); lathe((26, 33.2, 82), [(3.4, 0), (3.4, -1), (2.6, -1.4)][::-1], S('zinc'), 'y', 16); stop((50.8, 42, 80)); [box((s * 64.2, 0, 6), (.5, 60, 6), S('hazard')) for s in (-1, 1)]
@piece('Booster', 1024)
def f(): # a pump in the line: a split casing between two flanges, its motor above
    base(126, 96, 10, 'paint'); K = 'blue'; port((-68, 0, 62), (-1, 0, 0), 26, 8.6); port((68, 0, 62), (1, 0, 0), 26, 8.6)
    lathe((0, -13, 62), [(15, 0), (24, 2), (26, 6), (26, 20), (24, 24), (15, 26)], S(K), 'y', 36); lathe((0, -1.4, 62), [(29, 0), (29, 2.8)], S(K), 'y', 36); ring((0, 1.4, 62), 'y', 27.4, 14, b=.8); [lathe((s * 24, 0, 62), [(12, 0), (9.6, s * 18)], S(K), 'x', 24) for s in (-1, 1)]; lathe((0, -18, 62), [(8, 0), (8, 36)], S('cast'), 'y', 20); [lathe((0, s * 18, 62), [(5, 0), (5, s * 1.4)], S('steel'), 'y', 14) for s in (-1, 1)]
    [strut((x, -44, 6.4), (x, 44, 6.4), hbeam(9, 8), S('dark')) for x in (-48, -19, 19, 48)]
    for s in (-1, 1): soft(box((s * 19, 0, 28), (6, 34, 34), S('dark')), .5); box((s * 19, 0, 11), (16, 44, 1.6), S('dark')); strut((s * 48, 0, 11), (s * 48, 0, 53), sq(7), S('dark'), (1, 0, 0)); soft(box((s * 48, 0, 53), (9, 24, 2.4), S('dark')), .4)
    for s in (-1, 1): # bolted covers with the way it pushes cast on them, bolted feet, hoops over the pipes
        lathe((0, s * 12.2, 62), [(23.4, 0), (23.4, s * 1.8), (22.6, s * 2.4), (8, s * 2.6)][::s], S(K), 'y', 36); ring((0, s * 14.4, 62), 'y', 20.8, 10, b=1.25, s=s); plate([(-11, 73.6), (3, 73.6), (3, 71.2), (11, 75.6), (3, 80), (3, 77.6), (-11, 77.6)], s * 14.7, s * 15.6, S('yellow')) if s > 0 else plate([(-11, 73.6), (3, 73.6), (3, 71.2), (11, 75.6), (3, 80), (3, 77.6), (-11, 77.6)], -15.6, -14.7, S('yellow'))
        [bolt((s * 19 + k * 5.6, m, 11.8), 'z', S('zinc'), 1.1) for k in (-1, 1) for m in (-19, 19)]; [(tube([(s * 48 + k * 2.4, 9.7 * cos(a), 62 + 9.7 * sin(a)) for a in [pi * n / 12 for n in range(13)]], .8, S('zinc'), 8), [(tube([(s * 48 + k * 2.4, m * 9.7, 62), (s * 48 + k * 2.4, m * 9.7, 51)], .8, S('zinc'), 8), bolt((s * 48 + k * 2.4, m * 9.7, 54.4), 'z', S('zinc'), .9)) for m in (-1, 1)]) for k in (-1, 1)]
        plate([(-18, 4.4), (6, 4.4), (6, 2), (18, 6.4), (6, 10.8), (6, 8.4), (-18, 8.4)], *sorted((s * 47.6, s * 48.3)), S('yellow'))
    lathe((0, 0, 86), [(12, 0), (12, 6), (17, 7), (17, 10)], S('cast'), 'z', 24); motor((0, 0, 96), (0, 0, 1), 16, 44, 'yellow'); gauge((-43, -2.4, 86), -pi / 2, 5); tube([(-43, 0, 70), (-43, 0, 88)], 1.2, S('copper'), 7); gauge((43, -2.4, 86), -pi / 2, 5); tube([(43, 0, 70), (43, 0, 88)], 1.2, S('copper'), 7)
    cabinet((34, 38, 11), pi / 2, 28, 12, 50, 'paint', vent=False); hose([(28, 38, 61), (26, 36, 80), (20, 20, 100), (14, 4, 106)], 1.4); [box((s * 62.6, 0, 6), (.5, 50, 6), S('hazard')) for s in (-1, 1)]
@piece('Tank')
def f(): # stands on a skirt; six flanges where the game joins pipes: three ways in at -X, out at +X and both sides, a ladder, a glass that shows the level
    base(128, 128, 10, 'zinc'); box((0, 0, 11), (118, 118, 1.2), S('dark')); R = 48; lathe((0, 0, 11.4), [(46, 0), (53, 0), (53, 1.6), (46, 1.6)], S('dark'), 'z', 48); ring((0, 0, 13), 'z', 50.4, 16, b=1.2); lathe((0, 0, 10), [(46, 0), (46, 14)], S('dark'), 'z', 48); [box((46.6 * cos(a), 46.6 * sin(a), 17), (3, 1.4, 14), S('dark'), (0, 0, a)) for a in [2 * pi * i / 16 for i in range(16)]]
    lathe((0, 0, 23), [(36, 0), (44, 2), (R, 7), (R, 303), (44, 312), (30, 320), (10, 324)], S('white'), 'z', 56)
    for z in (96, 170, 244): lathe((0, 0, z), [(R, 0), (R + .5, .3), (R + .5, 1.7), (R, 2)], S('white'), 'z', 56)
    lathe((0, 0, 345), [(9, 0), (9, 4)], S('white'), 'z', 24); lathe((0, 0, 340), [(12, 0), (12, 2), (12, 8), (3, 10)], S('zinc'), 'z', 24); ring((0, 0, 348), 'z', 10, 8, b=.8); pipe([(20, 0, 338), (20, 0, 366), (32, 0, 366), (32, 0, 356)], 2.8, 'zinc', 5, 12, False)
    for s in (-1, 1): port((s * 68, 0, 62), (s, 0, 0), 24, 8); port((0, s * 68, 62), (0, s, 0), 24, 8); [(port((s * 68, y, 62), (s, 0, 0), 14, 7), pipe([(s * 55, y, 62), (s * 44, y, 62), (s * 30, y * .5, 62)], 7, 'zinc', 9, 16, False)) for y in (-64, 64) if s < 0]; wheel((s * 52, 0, 78), (0, 0, 1), 6); lathe((s * 52, 0, 66), [(4, 0), (4, 6), (1, 6), (1, 11)], S('cast'), 'z', 12)
    [strut((.7071 * a - .7071 * v, .7071 * a + .7071 * v, z0), (.7071 * b - .7071 * v, .7071 * b + .7071 * v, z1), sq(3, 1), S('yellow')) for v in (-9, 9) for a, z0, b, z1 in ((55, 342, 36, 337),)]; ladder(39, 40, 12, 352, pi / 4); [tube([Vector((39 + .7071 * (u * 1. ) - .7071 * v, 40 + .7071 * u + .7071 * v, z)) for u, v in [(0, 9), (12, 17), (28, 14), (34, 0), (28, -14), (12, -17), (0, -9)]], .9, S('yellow'), 5) for z in (150, 200, 250, 300, 344)]; [strut((39 + .7071 * u - .7071 * v, 40 + .7071 * u + .7071 * v, 150), (39 + .7071 * u - .7071 * v, 40 + .7071 * u + .7071 * v, 344), sq(2, .5), S('yellow')) for u, v in ((28, 14), (34, 0), (28, -14))]
    # sheets welded up and down between the seams, a patch where it once leaked, iron to stiffen it, clips for a cable
    for i, z in enumerate((30, 98, 172, 246)): [box((cos(a) * (R + .1), sin(a) * (R + .1), z + 33), (.7, 1.3, 65), S('white'), (0, 0, a)) for a in [i * .9 + 2 * pi * k / 3 for k in range(3)]]
    for a, z, w, h in ((-1.55, 143, 24, 30), (2.7, 210, 18, 22), (.1, 268, 16, 18)): q = len(parts); m = 5; [box((cos(t) * (R + .7), sin(t) * (R + .7), z), (.9, w / m + .5, h), S('white' if z > 200 else 'zinc2'), (0, 0, t)) for t in [(j - 2) * w / m / R for j in range(m)]]; [bolt((R * cos(t) + 1.0 * cos(t), (R + 1.0) * sin(t), z + k), 'x', S('zinc2'), .8) for t in (-.42 * w / R, 0, .42 * w / R) for k in (-h * .42, h * .42)]; set_down(q, (0, 0, 0), a)
    lathe((0, 0, 284), [(R, 0), (R + 3, 0), (R + 3, .9), (R, .9)], S('zinc2'), 'z', 56); [plate([(R - .4, 284), (R + 2.8, 284), (R - .4, 278)], -.4, .4, S('zinc2')).data.transform(Matrix.Rotation(k * pi / 6, 4, 'Z')) for k in range(12)]
    q = len(parts); lathe((R - 2, 0, 52), [(19, 0), (19, 4), (22, 4), (22, 6), (22, 8.4), (20.5, 9), (4, 9.6)], S('zinc2'), 'x', 32); ring((R + 6.6, 0, 52), 'x', 20.4, 14, b=1.1); [tube([(R + 7, y, 52), (R + 11, y, 52), (R + 11, y + 6 * (1 if y > 0 else -1) * -1, 52), (R + 7, y + 6 * (1 if y > 0 else -1) * -1, 52)], .8, S('steel'), 6) for y in (-8, 8)]; tube([(R - 9, -23.4, 74), (R + 9, -23.4, 74), (R + 9, 0, 76), (R + 9, 0, 71)], 1.4, S('zinc2'), 8); set_down(q, (0, 0, 48), -1.18)
    [seam_ring((0, 0, z), 'z', R + .1, .6) for z in (62, 133, 207)]
    # the glass
    q = len(parts); lathe((R + 7, 0, 88), [(2.4, 0), (2.4, 204)], lit('Level'), 'z', 12); box((R + 5.4, 9, 190), (.6, 11, 218), S('alu'))
    for z, e in ((80, 1), (300, -1)): # an elbow at either end with a cock in it, screwed into a boss on the shell
        lathe((R - 1, 0, z), [(5, 0), (5, 1.6), (3, 2.2), (3, 3.6)], S('zinc'), 'x', 16); tube([(R, 0, z), (R + 7, 0, z), (R + 7, 0, z + e * 6)], 1.7, S('zinc'), 10); lathe((R + 7, -4, z), [(2.7, 0), (3, .5), (3, 6), (2.7, 6.5)], S('cast'), 'y', 14); lathe((R + 7, 0, z + (4.6 if e > 0 else -9.6)), [(3.2, 0), (3.6, .5), (3.6, 4.5), (3.2, 5)], S('zinc'), 'z', 6, .4); strut((R + 7, -5, z), (R + 7, -5.6, z - 11), sq(1, 2.4), S('red'), (1, 0, 0)); [box((R + 2.6, 9, z + e * k), (6, 3, .8), S('zinc')) for k in (10,)]
    [(tube([(R - 1, 0, z), (R + 5, 0, z)], .9, S('zinc'), 8), lathe((R + 7, 0, z - 1.4), [(3, 0), (3, 2.8)], S('zinc'), 'z', 12)) for z in (139, 190, 241)]; [words(str(25 * i), (R + 5.8, 11.2, 90 + 50 * i), 0, 3.8) for i in range(5)]; [box((R + 5.8, 6.4 if i % 4 else 5.6, 90 + i * 12.5), (.3, 2 if i % 4 else 3.6, .8), S('ink')) for i in range(17)]; set_down(q, (0, 0, 0), -2.72); q = len(parts); sign((R + .1, 0, 221), 0, 22, 'mind'); tag((R + .1, 0, 197), 0, 18, 9); wrap(q, R); set_down(q, (0, 0, 0), -.66); gauge((36, -36, 136), -pi / 4, 6)

# ---- oil: a pumpjack. Its beam is a model of its own and rocks about Y at (0, 0, 252)
@piece('OilRig')
def f():
    soft(box((0, 0, 1), (136, 124, 14), S('concrete')), 1.8); soft(box((0, 0, 10.4), (138, 108, 7.2), S('concrete')), 1.2); [(lathe((x, y, 8), [(2.6, 0), (2.6, 5)], S('zinc'), 'z', 6, .4)) for x in (-60, 60) for y in (-58.4, 58.4)]; K = 'green'
    for s in (-1, 1): strut((-66, s * 22, 20), (62, s * 22, 20), hbeam(9, 12), S('dark')); [bolt((x, s * 27, 14.2), 'z', S('zinc'), 1.4) for x in (-50, -20, 10, 40)]
    for x in (-60, -28, 28): strut((x, -22, 20), (x, 22, 20), hbeam(8, 11), S('dark'))
    for s in (-1, 1): # the post
        for x in (-26, 28): w = -s if x < 0 else s; strut((x, s * 28, 26), (x * .16, s * 8, 240), [(u * w, v) for u, v in angle(8, 1)], S(K), (0, -s, 0)); box((x, s * 27, 27), (14, 12, 2), S(K)); [bolt((x + k, s * 31, 28), 'z', S('zinc'), 1.) for k in (-4, 4)]
        leg = lambda x, z: x * (1 - .84 * (z - 26) / 214); deep = lambda z: 28 - 20 * (z - 26) / 214   # where a leg's outer edge is at a height
        for z in (70, 120, 170): # bars flush with the legs, a brace to the next bar, a small plate with two bolts on every joint
            l_, r_, d_ = leg(-26, z), leg(28, z), deep(z); strut((l_ + .6, s * (d_ + .4), z), (r_ - .6, s * (d_ + .4), z), sq(.9, 5), S(K)); e = r_ + .4 if s > 0 else l_ - .4; strut((e, .6 - d_, z), (e, d_ - .6, z), sq(.9, 4), S(K)); [bolt((e + s * .5, q * (d_ - 3), z), 'x', S('zinc'), .8, s) for q in (-1, 1)]
            if z < 170: u_ = z + 50; strut((l_ + 4, s * (d_ + 1.1), z + 1), (leg(28, u_) - 4, s * (deep(u_) + 1.1), u_ - 1), sq(.7, 4.4), S(K))
            for x in (l_ + 4.4, r_ - 4.4): box((x, s * (d_ + 1.8), z), (8, .8, 9 if z < 170 else 6.4), S(K)); [bolt((x + k, s * (d_ + 2.2), z + k * (1 if x < 0 else -1)), 'y', S('zinc'), .9, s) for k in (-2, 2)]
    box((0, 0, 241), (18, 26, 3), S(K)); [soft(box((0, s * 11, 249), (13, 6, 15), S('cast')), 1.5) for s in (-1, 1)]; lathe((0, -15, 252), [(3.6, 0), (3.6, 30)], S('steel'), 'y', 16)
    [tube([(28 - i * 1.98 + 1.4, -7, 40 + i * 17), (28 - i * 1.98 + 1.4, 7, 40 + i * 17)], .9, S('yellow'), 6) for i in range(11)]; [strut((30, s * 7, 26), (7.2, s * 7, 226), sq(2.6, 1), S('yellow'), (0, 1, 0)) for s in (-1, 1)]
    # gearbox, cranks with their weights, the rods up to the beam's tail
    soft(box((-44, 0, 34), (34, 32, 18), S('dark')), .8); soft(box((-45, 0, 56), (33, 29, 27), S(K)), 3, 2); box((-45, 0, 57), (37, 33, 2), S(K)); [bolt((-45 + x, s * 15.4, 58), 'z', S('zinc'), .8) for x in (-14, -5, 5, 14) for s in (-1, 1)]; lathe((-42, -36, 58), [(4.4, 0), (4.4, 72)], S('steel'), 'y', 18); [lathe((-42, s * 14.4, 58), [(9, 0), (9, s * 3), (7, s * 4)], S('cast'), 'y', 20) for s in (-1, 1)]
    motor((-16, 14, 42), (0, -1, 0), 9, 28, 'blue'); soft(box((-16, 0, 29), (22, 34, 6), S('dark')), .5); soft(box((-30, -17, 50), (52, 5, 26), S('yellow')), 2, 2); [slats((x, -19.6, 50), -pi / 2, 14, 12, 4, 'yellow') for x in (-42, -20)]
    # the well's head
    lathe((58, 0, 13), [(14, 0), (14, 3), (9, 3), (9, 20), (14, 20), (14, 23), (14, 26), (8, 26), (8, 38)], S('cast'), 'z', 26); ring((58, 0, 39), 'z', 11.6, 8, b=1.); lathe((58, 0, 50), [(8, 0), (10, 3), (10, 21), (7, 24), (7, 28), (9.6, 28), (9.6, 32), (4, 33), (4, 42), (5.6, 42), (5.6, 46), (2, 47)], S('red'), 'z', 24)
    pipe([(58, 0, 62), (62, 0, 62)], 8, 'zinc', 4, 16, False); lathe((64.4, 0, 62), [(13, 0), (13, 1.6), (13, 3.6)], S('zinc'), 'x', 22); ring((67, 0, 62), 'x', 10.8, 8, b=.7); pipe([(58, 8, 62), (58, 22, 62), (58, 22, 30)], 3.4, 'zinc', 6, 12); wheel((58, -15, 74), (0, -1, 0), 7); wheel((58, 20, 78), (0, 0, 1), 5.5); lathe((58, 20, 64), [(2.6, 0), (2.6, 6), (1, 6), (1, 10)], S('cast'), 'z', 10); gauge((67.4, 0, 86), 0, 4)
    cabinet((26, 38, 14), pi / 2, 28, 14, 62, 'paint', True, False); hose([(20, 34, 16), (8, 30, 17), (-8, 18, 26), (-14, 8, 32)], 1.4, ends=False); [strut((x, s * 50.6, 14), (x, s * 50.6, 94), sq(3.4), S('yellow'), (1, 0, 0)) for s in (-1, 1) for x in (-67.4, -14)]; [strut((-67.4, -50, z), (-67.4, 50, z), sq(2.6), S('yellow')) for z in (54, 92)]; [strut((-67, s * 50.6, z), (-14, s * 50.6, z), sq(2.6), S('yellow')) for s in (-1, 1) for z in (54, 92)]; box((-68.4, 0, 73), (.8, 26, 24), S('yellow')); sign((-69.2, 0, 73), pi, 18, 'mind')
@piece('Beam', 1024)
def f(): # rocks about Y at (0, 0, 252); the head is an arc round the pivot, so that the rod goes straight
    K = 'green'; strut((-63, 0, 1), (48, 0, 1), hbeam(16, 25, 2.), S(K)); [plate([(x - .7, -10.2), (x + .7, -10.2), (x + .7, 12.2), (x - .7, 12.2)], -7.4, 7.4, S(K)) for x in (-52, -36, -18, 18, 36)]; [weld([(-62, s * 7.9, 1 + e * 11.2), (47, s * 7.9, 1 + e * 11.2)], .7) for s in (-1, 1) for e in (-1, 1)]; box((-2, 0, 14.2), (60, 18, 1.4), S(K)); box((-2, 0, -12.2), (40, 18, 1.4), S('cast')); soft(box((0, 0, -7), (15, 15, 9), S('cast')), 1.5); lathe((0, -10, 0), [(5, 0), (5, 20)], S('cast'), 'y', 18)
    for s in (-1, 1): plate([(55.2 * cos(a), 55.2 * sin(a)) for a in [-.74 + 1.48 * i / 16 for i in range(17)]] + [(43, 32), (38, 9), (38, -9), (43, -32)], s * 6 - .6, s * 6 + .6, S(K))
    V = [(r * cos(a), y, r * sin(a)) for a in [-.74 + 1.48 * i / 16 for i in range(17)] for r, y in ((55.2, -7.6), (57.2, -7.6), (57.2, 7.6), (55.2, 7.6))]; mesh(V, [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(16) for j in range(4)] + [(0, 1, 2, 3), (64, 65, 66, 67)], S('strip')); [strut((42, -5.6, z), (42, 5.6, z), angle(4, .6), S(K)) for z in (-26, 24)]
    [tube([(58 * cos(a), y, 58 * sin(a)) for a in [.72 - 1.06 * i / 14 for i in range(15)]], .7, S('steel'), 6) for y in (-3.4, 3.4)]   # laid on the head; below it they belong to the rod, for they stay upright
    [soft(box((-58, s * 6, -14.6), (11, 3, 13), S('cast')), .6) for s in (-1, 1)]; soft(box((-58, 0, -11), (15, 16, 2), S('cast')), .4); lathe((-58, -9, -20), [(3, 0), (3, 18)], S('steel'), 'y', 14); [lathe((-58, s * 7.5, -20), [(5.6, 0), (5.6, 1.6 * s)], S('cast'), 'y', 16) for s in (-1, 1)]; [box((-9, s * 1.35, 1), (16, .3, 9), S('white')) for s in (-1, 1)]
@piece('OilCrank', 1024)
def f(): # turns about Y at (-42, 0, 58); the pin 16 above the shaft, the weights across from it
    for s in (-1, 1):
        lathe((0, s * 32.6, 0), [(7.4, 0), (7.4, s * 6)], S('cast'), 'y', 20); soft(plate([(-6, -6), (6, -6), (5, 20), (-5, 20)], s * 34 - 1.4, s * 34 + 3.4, S('cast')), .4) if s > 0 else soft(plate([(-6, -6), (6, -6), (5, 20), (-5, 20)], -37.4, -32.6, S('cast')), .4)
        soft(plate([(23 * cos(a), 23 * sin(a)) for a in [pi + .2 + (pi - .4) * i / 14 for i in range(15)]], min(s * 32.8, s * 38.8), max(s * 32.8, s * 38.8), S('yellow')), .6); [bolt((x, s * 38.8, -10), 'y', S('zinc'), 1.5, s) for x in (-10, 0, 10)]; box((0, s * 38.9, -16.4), (22, .3, 5), S('hazard')); bolt((0, s * 38.8, 0), 'y', S('zinc'), 2.2, s)
        lathe((0, s * 34, 16), [(2.6, 0), (2.6, s * 12)], S('steel'), 'y', 14)
@piece('OilArms', 1024)
def f(): # hangs from the beam's tail, turns about Y there, (-58, 0, 232); its lower bearings hold the crank's pins 174.7 below
    K = 'green'; strut((0, -45, 0), (0, 45, 0), hbeam(8, 9), S(K)); lathe((0, -5.6, 0), [(6, 0), (6, 11.2)], S('cast'), 'y', 18)
    for s in (-1, 1):
        strut((0, s * 42.4, -4), (0, s * 42.4, -168), hbeam(4.6, 5.4), S(K), (1, 0, 0)); lathe((0, s * 42.4 - 2.6, -174.7), [(5.6, 0), (6, .5), (6, 4.7), (5.6, 5.2)], S('cast'), 'y', 20); soft(box((0, s * 42.4, -167), (8, 5, 6), S('cast')), .5); box((0, s * 42.4, -7), (9, 7, 1.6), S(K)); [bolt((e * 3, s * 42.4, -7.8), 'z', S('zinc'), .9, -1) for e in (-1, 1)]; lathe((0, s * 45, -174.7), [(3.4, 0), (3.4, s * 1.2)], S('zinc'), 'y', 6)
@piece('OilRod', 1024)
def f(): # goes up and down by 58 cm for each radian of the beam; made where it stands when the beam lies level, about (58, 0, 0)
    lathe((0, 0, 74), [(1.7, 0), (1.7, 134), (1.2, 135)], S('steel'), 'z', 12); soft(box((0, 0, 202), (6, 13, 6), S('cast')), .6)
    for y in (-3.4, 3.4): tube([(0, y, 204), (0, y, 253)], .7, S('steel'), 6); lathe((0, y, 205), [(1.5, 0), (1.5, 3), (1, 4)], S('zinc'), 'z', 8)

# ---- small power
@piece('Switch', 1024)
def f(): # a lever in a box on a post
    soft(box((0, 0, 4), (44, 44, 8), S('concrete')), 1); soft(box((0, 0, 8.8), (22, 26, 1.6), S('zinc')), .3); [bolt((x, y, 9.6), 'z', S('zinc'), 1.2) for x in (-7, 7) for y in (-9, 9)]; strut((-2, 0, 9), (-2, 0, 74), channel(9, 6), S('zinc'), (1, 0, 0)); [box((-1, 0, z), (4, 34, 4), S('zinc')) for z in (70, 104)]
    q = len(parts); soft(box((0, 0, 88), (18, 44, 52), S('paint')), 1); soft(box((0, 0, 115.2), (24, 47, 1.8), S('paint')), .4); box((9.1, 0, 88), (.5, 41, 49), S('ink')); soft(box((9.8, 0, 88), (1.4, 40, 48), S('paint')), .5); [lathe((10, 18, z), [(1, 0), (1, 5)], S('zinc'), 'z', 8) for z in (69, 102)]; sign((10.6, -11, 100), 0, 10); tag((10.6, -11, 88), 0, 11, 6)
    soft(box((11, 8, 88), (2.6, 15, 30), S('yellow')), .5); box((12.4, 8, 88), (.4, 5, 24), S('ink')); [lathe((12, 8 + s * 5, 92), [(3, 0), (3, 2.4)], S('steel'), 'x', 12) for s in (-1, 1)]; [strut((14, 8 + s * 5, 92), (18, 8 + s * 5, 107), sq(2, 1), S('steel'), (0, 1, 0)) for s in (-1, 1)]; lathe((18, 0, 107), [(2, 0), (2.3, .6), (2.3, 15.4), (2, 16)], S('red'), 'y', 14)
    [box((12.6, 8, z), (.2, 9, 2.4), S(m)) for z, m in ((101, 'green'), (77, 'red'))]; lens((10.5, -14, 74), 0, 1.7, 'green', 'LedGreen'); lens((10.5, -7, 74), 0, 1.7, 'red')
    [hose([(-2, s * 13, 61), (-2, s * 13, 40), (-2, s * 11, 16), (-2, s * 9, 6)], 1.9, 'black', 8, False) for s in (-1, 1)]; [lathe((-2, s * 13, 57), [(2.8, 0), (2.8, 5)], S('black'), 'z', 10) for s in (-1, 1)]; [lathe((0, s * 11, 116), [(3.2, 0), (3.4, 1), (2, 2), (3.2, 3.4), (2, 4.4), (2.8, 6), (1, 7)], S('red'), 'z', 14) for s in (-1, 1)]
def cords(y, z, ports, sag): # patch cords: out of the sockets, hanging a little, into the duct at the right
    c = random.choice(('blue', 'yellow', 'white', 'red'))
    for i, k in enumerate(ports):
        a, b = Vector((2, y - 11 + 2.6 * k, z)), Vector((4.6, y + 15.9, z - 1.2 - .9 * i - random.uniform(0, 1.5))); p = arc(a + Vector((2.6, .3, -.3)), (6.2, (a.y + b.y) / 2, min(a.z, b.z) - sag - random.uniform(0, 1.4)), b, 7)
        tube([a, *p], .42, S(c if i % 3 else 'blue'), 6); soft(box(a + Vector((.6, 0, 0)), (1.6, 1.1, 1.1), S('white')), .2)
@piece('Server')
def f(): # three racks on each side of an aisle of belts; cold air comes in at the doors, warm air leaves by the fans on top
    base(132, 128, 12, 'paint'); soft(box((0, 0, 108), (105, 112, 190), S('black')), .8); mouth(-1, 0, 'dark'); mouth(1, 0, 'dark')
    for s in (-1, 1):
        q = len(parts)
        for i in range(3):
            y = -36 + 36 * i; [soft(box((1.4, y + k * 16.9, 108), (3, 1.8, 186), S('dark')), .3) for k in (-1, 1)]; box((1.4, y, 200), (3, 33, 3), S('dark')); box((1.4, y, 15.4), (3, 33, 3), S('dark')); z = 20.; [(soft(box((4.6, y + k * 17.1, 108), (3.4, 2.9, 184), S('black')), .5), [box((6.35, y + k * 17.1, 20 + 8 * j), (.2, 1.8, 4.6), S('ink')) for j in range(23)]) for k in ((-1, 1) if i == 0 else (1,))]   # a duct on every post; the cords go into it
            while z < 192:
                kind = random.choice('bbbbsdf'); h = {'b': 8.8, 's': 4.4, 'd': 8.8, 'f': 4.4}[kind]; w = 31
                if kind == 'f': box((.3, y, z + h / 2), (.8, w, h - .4), S('dark'))
                else:
                    soft(box((.9, y, z + h / 2), (2, w, h - .5), S('alu' if kind == 's' else 'dark')), .2); [box((2, y + k * 14.4, z + h / 2), (1.2, 1, h * .66), S('zinc')) for k in (-1, 1)]
                    if kind == 'd': [box((2.1, y - 11 + 3.65 * k, z + h / 2), (.6, 3.2, h - 1.6), S('zinc' if k % 2 else 'steel')) for k in range(7)]
                    elif kind == 'b': slats((1.7, y - 3, z + h / 2), 0, 17, h - 2.4, 5, 'black'); box((2., y + 10, z + h / 2 + 1), (.3, 4.4, 2.6), S('ink'))
                    else: [box((2., y - 11 + 2.6 * k, z + h / 2), (.3, 2, 1.8), S('ink')) for k in range(9)]; cords(y, z + h / 2, random.choice(((0, 1, 2, 3), (1, 3, 4, 7), (0, 2, 5, 6, 8), (4, 5, 6))), random.choice((2.5, 5., 8.)))
                    [box((2.15, y + 9 + 1.5 * k, z + h * .28), (.35, .7, .7), lit(random.choice(('LedGreen', 'LedGreen', 'Screen', 'LedGreen', 'LedAmber')))) for k in range(3)]
                z += h
        set_down(q, (0, s * 56.4, 0), s * pi / 2)
    for x in (-30, 30): lathe((x, 0, 203), [(25, 0), (24, 7), (22.6, 7), (22.6, 1)], S('dark'), 'z', 36); lathe((x, 0, 203.4), [(22, 0), (22, .4)], S('ink'), 'z', 30); lathe((x, 0, 204), [(6, 0), (6, 3.4), (4, 4.4)], S('red'), 'z', 18); [strut((x + 5 * cos(a), 5 * sin(a), 206), (x + 21 * cos(a), 21 * sin(a), 206), sq(9, .5), S('alu'), (.3 * -sin(a), .3 * cos(a), 1)) for a in [2 * pi * i / 7 for i in range(7)]]; [tube([(x + r * cos(t), r * sin(t), 210) for t in [2 * pi * i / 24 for i in range(25)]], .4, S('zinc'), 4) for r in (6, 11, 16, 21)]; [box((x, 0, 209.6), (46, .8, .8), S('zinc'), (0, 0, a)) for a in (.4, 1.97)]
    for y in (-46, 46): # trays of cable over the racks
        [strut((-55, y + s * 8, 213), (55, y + s * 8, 213), sq(.8, 6), S('zinc')) for s in (-1, 1)]; [box((x, y, 210.4), (2, 16, .6), S('zinc')) for x in range(-40, 41, 10)]; [strut((x, y, 203), (x, y, 210), sq(3), S('zinc')) for x in (-44, 44)]; [tube([(-49.6, y - 5 + 2.4 * k, 201), (-49.6, y - 5 + 2.4 * k, 208), (-47.6, y - 5 + 2.4 * k, 211.4), (-43, y - 5 + 2.4 * k, 212), (-20, y - 5 + 2.3 * k + random.uniform(-1, 1), 212), (20, y - 5 + 2.4 * k + random.uniform(-1, 1), 212 + (k % 2)), (43, y - 5 + 2.4 * k, 212), (47.6, y - 5 + 2.4 * k, 211.4), (49.6, y - 5 + 2.4 * k, 208), (49.6, y - 5 + 2.4 * k, 201)], 1.1, S(('blue', 'black', 'yellow', 'black', 'blue')[k]), 6) for k in range(5)]; [soft(box((e * 49.6, y, 203.6), (5, 14, 2.4), S('black')), .5) for e in (-1, 1)]
    for s in (-1, 1): # the ends of the aisle: a frame, a grille over it, two doors beside the screen, sheets with vents at the belts; gaps, hinges, locks and screws between them
        q = len(parts); F = 52.4; K = 'paint'; [soft(box((F + 1.2, k * 54, 108), (3.4, 4.4, 189), S('dark')), .5) for k in (-1, 1)]; [soft(box((F + 1.0, 0, z), (3, 104, 3.2), S('dark')), .4) for z in (201, 158.6, 99.4)]; box((F + 1.0, 0, 15), (3, 104, 4), S('dark'))
        soft(box((F + .8, 0, 180), (2.2, 102, 38), S(K)), .5); slats((F + 1.9, 0, 180), 0, 74, 27, 9, 'dark'); [bolts((F + 1.9, k * 45, 180), 'x', 9, 32, 2, 4, 'zinc', .7) for k in (-1, 1)]
        for k in (-1, 1): # doors
            soft(box((F + 1.2, k * 36.4, 129), (2.8, 28.6, 55), S(K)), .7); box((F + 2.7, k * 36.4, 129), (.5, 23, 49), S(K)); [lathe((F + 2.4, k * 51.2, z), [(1, 0), (1, 6)], S('zinc'), 'z', 9) for z in (108, 144)]; soft(box((F + 3.3, k * 24.6, 128), (.8, 2.6, 11), S('zinc')), .3); soft(box((F + 4.6, k * 24.6, 129), (1.4, 1.5, 7), S('black')), .4); lathe((F + 3.2, k * 24.6, 121), [(1, 0), (1, .8)], S('steel'), 'x', 10)
            [box((F + 3.05, k * 37 + 1.9 * j, 112.5), (.3, .8, 9), S('ink')) for j in range(-4, 5)]
            soft(box((F + .8, k * 44.2, 56.5), (2.2, 15.4, 79), S(K)), .5); slats((F + 1.9, k * 44.2, 62), 0, 11, 52, 12, 'dark'); [bolt((F + 1.9, k * 44.2 + a, z), 'x', S('zinc'), .7) for a in (-5.8, 5.8) for z in (21, 92)]
        sign((F + 3.0, -36.4, 141), 0, 11); tag((F + 3.0, 37, 143), 0, 13, 7.6); soft(box((F + 1.2, 0, 129), (2.8, 42.6, 55), S('dark')), .6); soft(box((F + 3.2, 0, 135), (2.4, 36, 24), S('black')), .7); box((F + 4.5, 0, 135), (.3, 30, 17), panel(2 if s > 0 else 3)); bolts((F + 2.6, 0, 129), 'x', 38.6, 50, 3, 3, 'zinc', .6)
        [lathe((F + 2.4, -14 + 5.4 * i, 113), [(1.7, 0), (1.7, .8), (1.2, .9), (1.2, 1.9)], S(('green', 'black', 'red')[i]), 'x', 12) for i in range(3)]; box((F + 2.8, 9, 113), (.6, 13, 5), S('strip')); [box((F + 3.2, 9, 111.6 + 1.4 * i), (.3, 12, .4), S('ink')) for i in range(3)]; hose([(F + 2, 19, 107), (F + 4, 21, 104), (F + 3.4, 26, 101.5), (F + 2, 34, 99)], .8, 'black', 6); set_down(q, (0, 0, 0), 0 if s > 0 else pi)

if __name__ == '__main__': go()
