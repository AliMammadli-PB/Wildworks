"""The first machine the player ever builds: a generator that burns wood (Burner, 6 kW). A cast firebox on a foot of field stones laid in clay, a riveted boiler, one
upright cylinder, a flywheel and an open two-pole dynamo with its copper to be seen. 2 m by 1.7 m, 2.5 m high; nothing electronic on it.
  python burner.py -- [Burner]      writes Art/genesis/works/GX_Burner.glb, GX_BurnerWheel.glb and GX_BurnerRun.glb, as bigworks.py does
The game: the fire door is at (72, 20, 90), logs go in by hand; smoke from (38, 20, 250); the wheel turns about Y at (-36, -78, 74); GX_BurnerRun is the fire, seen through the slots."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from modern import *
import bigworks, works
from mathutils import noise
from bigpower import lights, socket
pieces.clear()
bigworks.APART['Burner'] = dict(Wheel='BurnerWheel', Run='BurnerRun')
BY = 20; TOP = 34   # the middle of boiler and fire; how high the foot is
def rivet(p, n, r=1.25): # a round head on the skin, n: outward
    p, n = Vector(p), Vector(n).normalized(); q = len(parts); lathe((0, 0, -.2), [(r, 0), (r * .92, .5), (r * .55, .95), (0, 1.1)], S('paint2'), 'z', 14); [o.data.transform(Matrix.Translation(p * .01) @ Vector((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4()) for o in parts[q:]]
def field(at, size, seed): # a stone from the field: a block with its corners knocked off
    R = random.Random(seed); b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=3, radius=1); cut = [(Vector(a), R.uniform(.80, .92)) for a in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))] + [(Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized(), R.uniform(.94, 1.12)) for _ in range(7)]
    for v in b.verts: d = v.co.normalized(); v.co = d * min(k / max(d.dot(a), .05) for a, k in cut) * (1 + .035 * noise.noise(d * 3.1 + Vector((seed * 1.7, 0, 0))))
    me = bpy.data.meshes.new('s'); b.to_mesh(me); b.free(); V = [(v.co.x * size[0] * .60, v.co.y * size[1] * .60, v.co.z * size[2] * .60) for v in me.vertices]; o = mesh(V, [tuple(p.vertices) for p in me.polygons], S(R.choice(('field1', 'field1', 'field2', 'field3'))), .5); turn(o, (0, 0, R.uniform(-.04, .04)), at)
@piece('Burner', 4096)
def f():
    x0, x1, y0, y1 = -106, 84, -100, 68; R = random.Random(7)
    # the foot: stones laid in clay, two courses that show and one in the ground, plates of iron on top where the machine stands
    soft(box(((x0 + x1) / 2, (y0 + y1) / 2, 2), (x1 - x0 - 13, y1 - y0 - 13, 60), S('clay')), 3., 2); k = 0
    for z, h in ((-17, 21), (3, 19), (21, 18)):
        for a, b, fix, along in ((x0, x1, y0 + 6, 'x'), (x0, x1, y1 - 6, 'x'), (y0 + 13, y1 - 13, x0 + 6, 'y'), (y0 + 13, y1 - 13, x1 - 6, 'y')):
            p = a + 1
            while p < b - 3:
                w = min(R.uniform(19, 34), b - p); w = b - p if b - p - w < 12 else w; k += 1; c = p + w / 2; field((c, fix, z) if along == 'x' else (fix, c, z), (w + 1.5, 17, h + 1.5) if along == 'x' else (17, w + 1.5, h + 1.5), k); p += w
    soft(box(((x0 + x1) / 2, (y0 + y1) / 2, 31.6), (x1 - x0 - 20, y1 - y0 - 20, 3), S('clay')), 1.)
    [soft(box((x, BY, TOP), (w, 78, 3), S('cast')), .6, 2) for x, w in ((38, 74), (-62, 44))]; soft(box((-36, -50, TOP), (44, 62, 3), S('cast')), .6, 2); soft(box((40, -58, TOP), (58, 58, 3), S('cast')), .6, 2); [bolt((x, y, TOP + 1.6), 'z', S('zinc'), 1.4) for x, y in ((-80, 54), (-46, 54), (72, 54), (4, 54), (66, -82), (14, -82), (66, -34), (-54, -76), (-18, -76))]
    # the firebox: cast plates bolted at their flanges, a grate and ash door below, the fire door at the hand
    fx0, fx1, fy0, fy1, fz0, fz1 = 6, 68, BY - 34, BY + 34, 36, 128; cx = (fx0 + fx1) / 2
    fire = len(parts); soft(box((cx - 1.2, BY, (fz0 + fz1) / 2), (fx1 - fx0 - 5, 62, fz1 - fz0 - 3), S('cast')), 2., 3)
    [soft(box((cx, BY, z), (fx1 - fx0 + 4, 74, h), S('paint')), .9, 2) for z, h in ((fz0 + 3, 6), (fz1 - 2, 6))]; [soft(box((x, y, (fz0 + fz1) / 2), (7, 7, fz1 - fz0 - 8), S('paint')), 1., 2) for x in (fx0 + 1, fx1 - 1.5) for y in (fy0 + 1, fy1 - 1)]
    [rivet((cx + (i - 3) * 8.6, s * 32.6 + BY + s * -1.7, z), (0, s, 0)) for s in (-1, 1) for z in (48, 116) for i in range(7)]; [soft(box((cx, BY + s * 31.6, z), (48, 2.4, 3), S('cast')), .6) for s in (-1, 1) for z in (66, 82, 98)]
    X = fx1 - 2.6   # the front plate; its two openings are framed, and dark within
    through(parts[fire:fire + 1], (X - 14, X + 9), (BY - 17, BY + 17), (74, 107)); soft(box((X, BY, 82), (5, 60, 82), S('cast')), 1., 2); through(parts[-1:], (X - 9, X + 9), (BY - 15, BY + 15), (77, 104)); box((X - 14, BY, 90), (2, 40, 34), S('ink')); box((X - 9.6, BY, 90), (1.6, 30, 26), lit('Coals'))
    for y in (-1, 1): soft(box((X + 3, BY + y * 18.6, 90.5), (4.4, 5.4, 36), S('cast')), .8, 2)
    [soft(box((X + 3, BY, z), (4.4, 42, 4.6), S('cast')), .8, 2) for z in (74.6, 106.6)]
    dx = X + 6.4; door = len(parts); soft(box((dx, BY, 90.5), (3.4, 36, 30), S('paint')), 1.1, 3)   # the door, with three slots to see the fire by
    for i in range(3): through(parts[door:door + 1], (dx - 5, dx + 5), (BY - 10, BY + 10), (83.6 + i * 6, 86.2 + i * 6))
    [soft(box((dx + 2.1, BY, z), (1.8, 33, 2.4), S('cast')), .5) for z in (79, 102)]; [lathe((dx + .4, BY + 20.4, z), [(2.6, -4), (2.6, 4)], S('steel'), 'z', 20) for z in (80, 101)]; [soft(box((dx + 1.8, BY + 13, z), (2, 16, 4.6), S('cast')), .5) for z in (80, 101)]
    soft(box((dx + 2.6, BY - 17.4, 90.5), (2.4, 9, 4), S('steel')), .6); rod((dx + 3, BY - 14, 90.5), (dx + 10, BY - 14, 90.5), 1.2, 'steel', 12); tube([(dx + 10, BY - 14, 97), (dx + 10.6, BY - 14, 90.5), (dx + 10, BY - 14, 83.5)], 1.7, S('steel'), 14)
    soft(box((X + 3.4, BY, 53.4), (3.4, 38, 19), S('paint')), 1., 2); [box((X + 5.3, BY + (i - 2.5) * 5, 53.4), (.5, 2.6, 12), S('ink')) for i in range(6)]; soft(strut((X + 6, BY - 15, 60.6), (X + 6, BY + 15, 60.6), sq(1.4, 3), S('steel')), .3); lathe((X + 5, BY, 60.6), [(1.2, 0), (1.2, 5), (2.4, 6), (2.4, 8), (1, 9)], S('steel'), 'x', 18)   # the slide that gives it air
    soft(box((X + 12, BY, 71.2), (18, 46, 2.4), S('cast')), .7, 2); [strut((X + 4, BY + s * 17, 58), (X + 18, BY + s * 17, 70), sq(3, 1.4), S('cast')) for s in (-1, 1)]   # a sill to lay the log on
    # the chimney: rolled sheet in three lengths, riveted, a collar at its foot, a cap the smoke goes out under
    cz = [(130, 172, 11.4), (170, 212, 11.), (210, 243, 10.6)]; lathe((cx + 1, BY, 128), [(19, 0), (19, 2.4), (15, 3.6), (12.2, 9), (12.2, 12)], S('cast'), 'z', 40); [bolt((cx + 1 + 16.6 * cos(a), BY + 16.6 * sin(a), 130.6), 'z', S('zinc'), 1.2) for a in [pi / 4 + i * pi / 2 for i in range(4)]]
    for a, b, r in cz: lathe((cx + 1, BY, a), [(r - .8, 0), (r, 0), (r, b - a), (r - .8, b - a)], S('dark'), 'z', 48); [rivet((cx + 1 + r * cos(t), BY + r * sin(t), b - 1.8 if b < 240 else a + 2), (cos(t), sin(t), 0), .8) for t in [2 * pi * i / 12 for i in range(12)]]; [rivet((cx + 1 + r * cos(2.6), BY + r * sin(2.6), a + 5 + 6.2 * i), (cos(2.6), sin(2.6), 0), .7) for i in range(6)]
    lathe((cx + 1, BY, 243), [(9.4, 0), (12.4, 0), (12.4, 3), (9.4, 3)], S('cast'), 'z', 48); lathe((cx + 1, BY, 200), [(9.2, 0), (9.2, 43)], S('ink'), 'z', 40)
    # the boiler: two strakes of plate and the ends, every seam riveted, a manhole, a dome, on two saddles
    br, bz = 32, 98; bx0, bx1 = -84, 8; lathe((bx0, BY, bz), [(0, -5), (br * .5, -3.6), (br * .86, -.6), (br * .97, 2.4), (br, 5), (br, bx1 - bx0)], S('paint'), 'x', 72)
    for x in (-76, -39, -2): lathe((x, BY, bz), [(br, -3.6), (br + 1.1, -3.6), (br + 1.1, 3.6), (br, 3.6)], S('paint2'), 'x', 72); [rivet((x + e * 1.8, BY + (br + 1) * cos(t), bz + (br + 1) * sin(t)), (0, cos(t), sin(t)), 1.1) for e in (-1, 1) for t in [2 * pi * (i + (.5 if e > 0 else 0)) / 30 for i in range(30)]]
    [rivet((x, BY + br * cos(t), bz + br * sin(t)), (0, cos(t), sin(t)), 1.) for t in (2.2, 2.32) for x in [-70 + 5.4 * i + (2.7 if t > 2.3 else 0) for i in range(12) if abs(-70 + 5.4 * i + 39) > 6]]
    for x in (-68, -14): plate([(-27, 0), (27, 0), (27, 6), (24, 30), (-24, 30), (-27, 6)], x - 3, x + 3, S('cast')); o = parts[-1]; o.data.transform(Matrix.Translation(Vector((0, 0, 0)))); o.data.transform(Matrix.Translation(Vector((x, BY, TOP + 1.4)) * .01) @ Matrix.Rotation(pi / 2, 4, 'Z') @ Matrix.Translation(Vector((0, -x, 0)) * .01))
    lathe((bx0 - 4.4, BY, bz), [(12, 0), (12, -2.4), (9, -3), (0, -3.2)], S('cast'), 'x', 40); [bolt((bx0 - 6.6, BY + 10.2 * cos(a), bz + 10.2 * sin(a)), 'x', S('zinc'), 1.1, -1) for a in [2 * pi * i / 8 for i in range(8)]]; soft(box((bx0 - 9, BY, bz), (3, 5, 20), S('cast')), .8, 2)
    lathe((-58, BY, bz + br - 1.6), [(14, 0), (14, 2), (10.4, 4), (10.4, 20), (9.4, 24), (6, 27), (0, 28)], S('paint'), 'z', 44); [rivet((-58 + 12.4 * cos(a), BY + 12.4 * sin(a), bz + br + .4), (0, 0, 1), 1.) for a in [2 * pi * i / 12 for i in range(12)]]   # the steam gathers here
    lathe((-20, BY, bz + br - 1), [(5, 0), (5, 2), (3, 3), (3, 9), (4.2, 10), (4.2, 13), (1.4, 14), (1.4, 18)], S('brass'), 'z', 28); rod((-20, BY, bz + br + 15.6), (6, BY, bz + br + 15.6), 1., 'steel', 12); lathe((2, BY, bz + br + 7.6), [(3.6, 0), (3.6, 10)], S('cast'), 'z', 24); strut((-20, BY, bz + br + 11), (-26, BY, bz + br + 16), sq(2, 1.4), S('brass'))   # the safety valve, held down by a weight
    # how much water is in it, how much steam: where he who feeds the fire sees them
    gy = fy0 - 2.4; gauge((fx1 - 1, fy0 + 9, 119), 0, 6.2); [lathe((fx1 - 12, gy + 1, z), [(1.6, 0), (1.6, -5), (2.6, -5), (2.6, -8)], S('brass'), 'y', 20) for z in (94, 112)]; rod((fx1 - 12, gy - 5.6, 92), (fx1 - 12, gy - 5.6, 114), 1.1, 'nameplate', 14); [lathe((fx1 - 12, gy - 5.6, z), [(2, 0), (2, 3)], S('brass'), 'z', 16) for z in (91, 112)]
    # the engine: one cylinder upright on a closed case, steam by a copper pipe out of the dome, what is used up goes into the chimney
    ex, ey = -36, -46; soft(box((ex, ey, 63), (30, 30, 56), S('cast')), 3., 3); soft(box((ex, ey, 93), (34, 34, 5), S('paint')), 1., 2); soft(box((ex, ey, 39), (36, 40, 6), S('paint')), 1., 2)
    lathe((ex, ey, 95), [(9, 0), (9, 4), (11.6, 5), (11.6, 8), (10.4, 9), (10.4, 31), (12, 32), (12, 35), (11.4, 36), (4, 37.4), (4, 41), (2.4, 42)], S('paint'), 'z', 44); [lathe((ex, ey, 105 + 5 * i), [(10.4, 0), (11.5, 0), (11.5, 1.6), (10.4, 1.6)], S('brass'), 'z', 44) for i in (0, 4)]; [bolt((ex + 10 * cos(a), ey + 10 * sin(a), 131), 'z', S('zinc'), 1.1) for a in [2 * pi * i / 8 for i in range(8)]]
    [lathe((ex + s * 13, ey, 95.4), [(2.2, 0), (2.2, 2)], S('zinc'), 'z', 6) for s in (-1, 1)]; soft(box((ex + 14, ey, 116), (9, 13, 20), S('cast')), 1.2, 2); [bolt((ex + 18.6, ey + a * 4.4, 116 + b * 7), 'x', S('zinc'), .9) for a in (-1, 1) for b in (-1, 1)]
    pipe([(-58, BY - 9, bz + br + 14), (-58, ey, bz + br + 14), (ex + 14, ey, bz + br + 14), (ex + 14, ey, 125)], 2.3, 'copper', 7, 20, False); wheel((-58, -22, bz + br + 25), (0, 0, 1), 6.4, 'red'); lathe((-58, -22, bz + br + 14), [(3.6, -4), (4.4, -3), (4.4, 3), (2, 4), (2, 10)], S('brass'), 'z', 26); lathe((-58, BY - 8, bz + br + 14), [(4.4, 0), (4.4, -3)], S('brass'), 'y', 26)
    pipe([(ex + 14, ey, 107), (ex + 26, ey, 107), (ex + 26, ey, 144), (cx + 1, ey, 144), (cx + 1, BY - 9, 144)], 2.6, 'dark', 7, 20, False)
    # the bearing on the wheel's side, its oil cup
    WY, WZ = -78, 74; lathe((ex, ey - 14, WZ), [(8.4, 0), (8.4, -4), (6, -5), (6, -11)], S('cast'), 'y', 36); lathe((ex, ey - 22, WZ + 7), [(1.2, 0), (1.2, 2), (2.6, 3), (2.6, 7), (1, 8)], S('brass'), 'z', 20)
    # the dynamo: two upright limbs wound with copper, a yoke across them, the armature between their feet, brushes on its commutator
    dx, dy = 40, -52; soft(box((dx, dy, 39), (50, 34, 6), S('cast')), 1., 2)
    for s in (-1, 1):
        soft(box((dx + s * 14.4, dy, 53), (15, 26, 24), S('cast')), 1.4, 2); [lathe((dx + s * 14.4, dy, z), [(10.6, 0), (10.6, 1.6), (5, 1.6)], S('black'), 'z', 44) for z in (65.4, 94)]
        prof = [(7, 0)] + [(9.1 + .75 * sin(pi * (j % 4) / 3.) if j % 4 else 9.1, .3 + j * .4375) for j in range(61)] + [(7, 27)]; lathe((dx + s * 14.4, dy, 67), prof, S('copper'), 'z', 48)
        tube([(dx + s * 14.4, dy - 9, 68.4), (dx + s * 17, dy - 14, 62), (dx + s * 11, dy - 17, 55)], .8, S('copper'), 10)
    soft(box((dx, dy, 100.6), (50, 24, 10), S('cast')), 1.6, 3); [bolt((dx + s * 14.4, dy, 105.6), 'z', S('zinc'), 2.2) for s in (-1, 1)]; eye((dx, dy, 105.6))
    lathe((dx, dy + 15, 55), [(7.4, 0), (7.4, -4)] + [(7.2 if j % 2 else 6.8, -4.2 - j * .8) for j in range(28)] + [(7.4, -27), (7.4, -30)], S('copper'), 'y', 44); lathe((dx, dy + 21, 55), [(3, 0), (3, 4), (4.6, 4), (4.6, -4), (1.6, -5)][::-1], S('copper'), 'y', 32); [soft(box((dx + s * 6, dy + 20, 55), (4, 4, 6), S('ink')), .5) for s in (-1, 1)]
    [soft(box((dx, y, 47.6), (9, 4, 14), S('cast')), .8) for y in (dy + 27, dy - 19.4)]; [lathe((dx, y - 2.2, 55), [(5, 0), (5, 4.4)], S('brass'), 'y', 28) for y in (dy + 27, dy - 19.4)]; rod((dx, dy + 29, 55), (dx, WY - 6, 55), 1.7, 'steel', 18)
    lathe((dx, WY - 4.4, 55), [(1.6, 0), (8.6, 0), (9, 4.4), (8.6, 8.8), (1.6, 8.8)], S('steel'), 'y', 44)   # its pulley
    # the belt round wheel and pulley
    wr, pr = 40.6, 9.4; a, b = Vector((ex, 0, WZ)), Vector((dx, 0, 55)); d = b - a; L = d.length; u = math.atan2(d.z, d.x); g = math.acos((wr - pr) / L); O = []
    for i in range(49): t = u + g + (2 * pi - 2 * g) * i / 48; O.append((a.x + wr * cos(t), a.z + wr * sin(t)))
    for i in range(17): t = u - g + 2 * g * i / 16; O.append((b.x + pr * cos(t), b.z + pr * sin(t)))
    I = []
    for i in range(49): t = u + g + (2 * pi - 2 * g) * i / 48; I.append((a.x + (wr - .55) * cos(t), a.z + (wr - .55) * sin(t)))
    for i in range(17): t = u - g + 2 * g * i / 16; I.append((b.x + (pr - .55) * cos(t), b.z + (pr - .55) * sin(t)))
    n = len(O); V = [(x, y, z) for y in (WY - 3.4, WY + 3.4) for ring_ in (O, I) for x, z in ring_]; F = []
    for i in range(n): j = (i + 1) % n; F += [(i, j, 2 * n + j, 2 * n + i), (n + j, n + i, 3 * n + i, 3 * n + j), (j, i, n + i, n + j), (2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i)]
    mesh(V, F, S('rubber'), .5)
    # a rail before what turns, the plug for the wire, the cable's head at the corner
    [strut((x, y0 + 5, 30), (x, y0 + 5, 104), sq(4), S('dark'), (1, 0, 0)) for x in (-80, -8, 62)]; [tube([(-80, y0 + 5, z), (62, y0 + 5, z)], 1.6, S('dark'), 12) for z in (70, 104)]
    socket(-97, y0 + 4); strut((-97, -72, 30), (-97, -72, 204), angle(6, .9), S('dark'), (1, 0, 0)); service([(-97, y0 + 6, 40), (-97, -82, 40), (-97, -82, 226)], (0, 9, 0)); hose([(dx - 22, dy + 12, 44), (dx - 40, dy + 16, 37.5), (-20, -24, 37.5), (-70, -30, 37.5), (-92, -62, 38), (-96, -76, 46)], 1.4)
    tag((bx0 + 36, BY - br * .72, bz + br * .72), -pi / 2, 15, 8); sign((X + 3.4, BY + 24, 119), 0, 9, 'mind')
    G('Body'); wp = (ex, WY, WZ)   # the wheel: a heavy rim, six arms
    lathe((ex, WY - 5, WZ), [(33, 0), (40, 0), (40, 10), (33, 10), (33, 0)], S('paint'), 'y', 88); [lathe((ex, y, WZ), [(33.6, 0), (39.4, 0), (39.4, .7), (33.6, .7), (33.6, 0)], S('steel'), 'y', 88) for y in (WY - 5.6, WY + 4.9)]; lathe((ex, WY - 7, WZ), [(0, 0), (4, 0), (7, 1), (7, 13), (4, 14)], S('cast'), 'y', 36); lathe((ex, WY - 9, WZ), [(0, 0), (2.2, 0), (2.2, 30)], S('steel'), 'y', 20)
    for i in range(6): t = 2 * pi * i / 6; e = Vector((cos(t), 0, sin(t))); c = Vector((ex, WY, WZ)); soft(strut(c + e * 6, c + e * 34, sq(3.2, 6.4), S('paint'), (0, 1, 0)), .9, 2)
    soft(box((ex + 28, WY, WZ), (5, 5, 14), S('cast')), 1.); G('Wheel', wp); lights(Run=('Coals',))
if __name__ == '__main__': bigworks.go()
