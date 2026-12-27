"""Chess in the cellar of the big house: a table, a set of turned wood, and a robot that plays it with its own hands.
  python robotchess.py -- [Table Robot Head ...]     WW_QUICK=1: a look only
Writes Art/genesis/found/GX_Chess<Name>.glb. Centimetres. The table's frame: its middle on the floor is nought, the player sits at -X, the robot at +X and looks towards -X.
What moves is a model of its own, with its joint at nought (Source/Wildworks/ChessArm.h has the same numbers):
  Upper, Fore: from joint to joint along +X, 52 and 50 long, the hinge of the elbow along Y;  Hand: hangs down from its wrist, the fingers' roots at z -9.4;
  Finger: hangs from its hinge, its pad looks along +X;  Head: on its neck, looks along +X;  Eyes: the light in its lenses, in the head's frame.
Mark...: what lies lit on a square.
The pieces stand on nought and look along +X; W is boxwood, B is ebony. All shapes and colours are our own; the grain comes from Art/skin, as for the machines."""
import sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from modern import *
import steel
from steel import _r
OUT = steel.ROOT / 'Art/genesis/found'
steel.REAL.update(boxwood=_r((.35, .190, .075), 'polished', 0., (.30, .40), 'brush', 0, .20, .10), ebony=_r((.020, .0155, .0135), 'polished', 0., (.26, .36), 'brush', 0, .12, .20),
    maple=_r((.285, .168, .080), 'polished', 0., (.34, .44), 'brush', 0, .16, .08), walnut=_r((.070, .034, .017), 'polished', 0., (.32, .42), 'brush', 0, .16, .12),
    hemp=_r((.30, .215, .125), 'plain', 0., (.84, .95), 'grime', 0, .30, .16), plank=_r((.088, .047, .025), 'plain', 0., (.46, .60), 'brush', 0, .26, .14), felt=_r((.012, .034, .021), 'plain', 0., (.90, .97), 'grime', 0, .12, .2), leather=_r((.060, .030, .018), 'rubber', 0., (.44, .62), 'worn', 0, .3, .22))
steel.REAL['walnut2'] = dict(steel.REAL['walnut'])
# The grain of the woods: which way it runs, how large one piece of wood is on either side (no two are of one board), how strong, how fine
GRAIN = dict(boxwood=('z', None, .45, .30), ebony=('z', None, .6, .22), maple=('y', (6, 6), .55, .34), walnut=('y', (6, 6), .8, .34), walnut2=('x', None, .8, .34), plank=('y', (16.8, 999), .95, .55))
def grained(m):
    name = m.name[2:]
    if name not in GRAIN or m.get('grained'): return
    way, cut, much, fine = GRAIN[name]; t = m.node_tree; new, l = t.nodes.new, t.links.new; base, *rest = steel.WIRE[m.name]; m['grained'] = 1
    def do(op, a, b=None, c=None):
        n = new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b, c)): v is None or (setattr(n.inputs[i], 'default_value', v) if isinstance(v, (int, float)) else l(v, n.inputs[i]))
        return n.outputs[0]
    x, y, z = [do('MULTIPLY', q, 100.) for q in (lambda q: (l(new('ShaderNodeTexCoord').outputs['Object'], q.inputs[0]), q.outputs)[1])(new('ShaderNodeSeparateXYZ'))]
    piece = do('ADD', do('MULTIPLY', do('FLOOR', do('DIVIDE', do('ADD', x, cut[2] if len(cut) > 2 else 0. if cut[0] == 6 else 42.), cut[0])), 7.13), do('MULTIPLY', do('FLOOR', do('DIVIDE', do('ADD', y, cut[3]) if len(cut) > 2 else y, cut[1])), 3.71)) if cut else 0.
    def fog(across, along, detail, off=0., bend=0.):
        n = new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = detail; n.inputs['Distortion'].default_value = bend; c = new('ShaderNodeCombineXYZ')
        for i, (q, a) in enumerate(zip((x, y, z), 'xyz')): l(do('DIVIDE', q, along if a == way else across), c.inputs[i])
        l(c.outputs[0], n.inputs['Vector']); l(do('ADD', piece, off), n.inputs['W']) if cut else setattr(n.inputs['W'], 'default_value', off); return n.outputs['Fac']
    def step(v, a, b): n = new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; l(v, n.inputs[0]); n.inputs[1].default_value = a; n.inputs[2].default_value = b; return n.outputs[0]
    rings = do('ABSOLUTE', do('SUBTRACT', do('MULTIPLY', do('FRACT', do('MULTIPLY', fog(fine * 11, fine * 90, 2, 5., .4), 9.)), 2.), 1.))   # the year's rings, cut lengthwise
    pores = step(fog(fine * .30, fine * 9, 3, 11.), .58, .70); tone = fog(fine * 40, fine * 160, 2, 17.)
    k = do('MULTIPLY', do('SUBTRACT', 1. + .20 * much, do('MULTIPLY', step(rings, .25, 1.), .52 * much)), do('SUBTRACT', 1., do('MULTIPLY', pores, .42 * much))); k = do('MULTIPLY', k, do('ADD', .72, do('MULTIPLY', tone, .56)))
    if cut: w = new('ShaderNodeTexWhiteNoise'); w.noise_dimensions = '1D'; l(piece, w.inputs['W']); k = do('MULTIPLY', k, do('ADD', .80, do('MULTIPLY', w.outputs['Value'], .40)))
    g = new('ShaderNodeVectorMath'); g.operation = 'SCALE'; l(base, g.inputs[0]); l(k, g.inputs['Scale']); steel.WIRE[m.name] = (g.outputs[0], *rest)
models = {}
def model(name, size): return lambda f: models.setdefault(name, (f, size))
ARM1, ARM2, SHOULDER, NECK = 52, 50, (60, 26, 122), (64, 0, 137)

# ---- the table: four legs of square tube, a frame, five planks, the board let into them; a clock; a tray of felt on either side
@model('Table', 2048)
def f():
    for x in (-34, 34):
        for y in (-50, 50): soft(box((x, y, 35), (5, 5, 68), S('dark')), .5, 2); soft(box((x, y, .8), (9, 9, 1.6), S('dark')), .3); [bolt((x + a * 3.3, y + b * 3.3, 1.6), 'z', S('zinc'), .5) for a, b in ((-1, -1), (1, 1))]; weld([(x - 2.5, y - 2.6, 1.9), (x + 2.5, y - 2.6, 1.9)], .3)
        soft(box((x, 0, 66.4), (4, 95, 5), S('dark')), .4); soft(box((x, 0, 14), (3, 95, 3), S('dark')), .4)
    for y in (-50, 50): soft(box((0, y, 66.4), (63, 4, 5), S('dark')), .4)
    soft(box((0, 0, 14), (65, 3, 3), S('dark')), .4)
    [strut((s * 32, t * 47.5, 48), (s * 32, t * 32, 64), sq(2.4), S('dark'), (1, 0, 0)) for s in (-1, 1) for t in (-1, 1)]
    for i in range(5): soft(box((-33.6 + 16.8 * i, 0, 71.9), (16.5, 116, 6), S('plank')), .5, 2)
    [soft(box((0, y, 72.1), (84.8, .5, 6.6), S('dark')), .15) for y in (-58.1, 58.1)]; [bolt((x, y * 58.35, 72), 'y', S('steel'), .55, y) for x in (-33.6, -16.8, 0, 16.8, 33.6) for y in (-1, 1)]
    # the board (a1, at the player's left, is dark: here that is i 0, j 7): a frame of walnut, mitred, a thin line of brass, sixty-four squares of two woods with a hair between them
    for a in range(4): # mitred corners
        q = len(parts); me = mesh([(28, -28, 74.4), (28, 28, 74.4), (24.5, 24.5, 74.4), (24.5, -24.5, 74.4), (28, -28, 77.1), (28, 28, 77.1), (24.5, 24.5, 77.1), (24.5, -24.5, 77.1)], [(0, 1, 2, 3)[::-1], (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], S('walnut' if a % 2 == 0 else 'walnut2')); soft(me, .22, 2); set_down(q, (0, 0, 0), a * pi / 2)
    [box((s * 24.25, 0, 75.8), (.5, 49, 2.5), S('brass')) for s in (-1, 1)]; [box((0, s * 24.25, 75.8), (48, .5, 2.5), S('brass')) for s in (-1, 1)]; box((0, 0, 75.2), (48, 48, 1.6), S('ink'))
    for i in range(8):
        for j in range(8): soft(box((-21 + 6 * i, -21 + 6 * j, 76.3), (5.96, 5.96, 1.4), S('walnut' if (i + j) % 2 else 'maple')), .05)
    for s, x in ((1, 18), (-1, -18)): soft(box((x, s * 44.5, 75.1), (40, 22, .7), S('felt')), .2); [soft(box((x, s * 44.5 + t * 11.2, 75.5), (41, .7, 1.6), S('walnut')), .2) for t in (-1, 1)]; [soft(box((x + t * 20.2, s * 44.5, 75.5), (.7, 23, 1.6), S('walnut')), .2) for t in (-1, 1)]
    # what stands by the clock's place opposite: nothing but the maker's plate
    plate_((-42.1, 0, 72), 'back', 14, 3.6, ('WILDWORKS', 'CH-1'))
# ---- the clock stands on the robot's left, both its faces look along the edge of the board
@model('Clock', 1024)
def f():
    soft(box((0, 0, 4.6), (19, 6.6, 8.4), S('paint')), .9, 3); [soft(box((s * 7, 0, .5), (2.4, 6, 1), S('rubber')), .3) for s in (-1, 1)]
    for s in (-1, 1):
        q = len(parts); lathe((0, 0, 0), [(3.2, 0), (3.2, .5), (2.85, .7), (2.85, .3)], S('brass'), 'x', 40); lathe((.2, 0, 0), [(2.86, 0), (2.86, .1)], S('nameplate'), 'x', 40)
        for i in range(12): a = 2 * pi * i / 12; box((.36, 2.35 * sin(a), 2.35 * cos(a)), (.08, .16, .55 if i % 3 == 0 else .3), S('ink'), (-a, 0, 0))
        for a, l_ in ((-.35, 1.9), (.9, 1.3)): box((.44, l_ / 2 * sin(a), l_ / 2 * cos(a)), (.06, .2, l_), S('ink'), (-a, 0, 0))
        lathe((.3, 0, 0), [(.3, 0), (.2, .3)], S('brass'), 'x', 12); set_down(q, (s * 4.6, 3.3, 4.7), pi / 2)
    rod((0, 0, 8.4), (0, 0, 9.6), .8, 'steel', 14); q = len(parts); soft(box((0, 0, 0), (15, 1.8, .9), S('steel')), .3, 2); [lathe((s * 6.2, 0, .3), [(1.5, 0), (1.5, .8), (1.2, 1.1)], S('brass'), 'z', 24) for s in (-1, 1)]; [turn(o, (0, .07, 0), (0, 0, 9.8)) for o in parts[q:]]
# ---- a stool for the player: a turned seat of leather on a screw
@model('Stool', 1024)
def f():
    lathe((0, 0, 41), [(0, 0), (16, 0), (17, .8), (17, 2), (16.4, 2.4)], S('dark'), 'z', 48); lathe((0, 0, 43), [(16.6, 0), (17.6, 1), (17.6, 2.8), (16.2, 4.4), (11, 5.2), (0, 5.)], S('leather'), 'z', 48); [lathe((17.5 * cos(a), 17.5 * sin(a), 43.8), [(.5, 0), (.4, .35), (0, .5)], S('brass'), 'z', 10) for a in [2 * pi * i / 24 for i in range(24)]]
    rod((0, 0, 12), (0, 0, 42), 2., 'steel', 24); lathe((0, 0, 20), [(3.4, 0), (4.4, 1), (4.4, 7), (3.4, 8)], S('dark'), 'z', 28)
    for i in range(4): a = pi / 4 + i * pi / 2; c, s = cos(a), sin(a); tube([(3 * c, 3 * s, 25), (12 * c, 12 * s, 24), (20 * c, 20 * s, 1.4)], 1.5, S('dark'), 14); lathe((20 * c, 20 * s, 0), [(2.4, 0), (2.4, 1), (1.6, 2)], S('rubber'), 'z', 20)
    tube([(15.2 * cos(2 * pi * i / 40), 15.2 * sin(2 * pi * i / 40), 16) for i in range(41)], .9, S('steel'), 10)

# ---- the robot
def shell(rings, mat, n=44, k=2.9): # a body of sheet: rings (z, half depth, half width, how far forward), their corners round
    V = [(cx + a * math.copysign(abs(cos(t)) ** (2 / k), cos(t)), b * math.copysign(abs(sin(t)) ** (2 / k), sin(t)), z) for z, a, b, cx in rings for t in [2 * pi * i / n for i in range(n)]]
    F = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(len(rings) - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple((len(rings) - 1) * n + i for i in range(n))]
    return mesh(V, F, S(mat), .7)
def smooth(rings, m=4): # more rings between, round
    R = [rings[0]] + list(rings) + [rings[-1]]; out = []
    for i in range(1, len(R) - 2):
        for j in range(m): t = j / m; out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(R[i - 1], R[i], R[i + 1], R[i + 2])))
    return out + [rings[-1]]
def ball(at, r, mat, n=36): lathe(at, [(r * sin(pi * i / 18), -r * cos(pi * i / 18)) for i in range(19)], S(mat), 'z', n)
@model('Robot', 2048)
def f(): # all that stands still: the foot, the spine, the chest, the sockets of the shoulders. Built looking along +X at nought, then turned to its place
    soft(box((-4, 0, 2), (56, 62, 4), S('cast')), 1., 2); [bolt((-4 + a * 24, b * 27, 4), 'z', S('zinc'), 1.2) for a in (-1, 1) for b in (-1, 1)]
    lathe((-4, 0, 4), [(21, 0), (21, 2), (17, 4), (13.5, 10), (12.5, 16), (12.5, 44), (13.5, 48), (15, 50), (15, 53)], S('paint'), 'z', 56); ring((-4, 0, 6.2), 'z', 18.6, 12, 'zinc', .7); [lathe((-4, 0, z), [(12.6, 0), (12.9, .3), (12.9, 1.1), (12.6, 1.4)], S('steel'), 'z', 56) for z in (20, 46)]
    for i in range(6): a = 2 * pi * (i + .5) / 6; q = len(parts); plate([(0, 0), (8, 0), (2.4, 11), (0, 11)], -.7, .7, S('paint')); set_down(q, (-4 + 12.2 * cos(a), 12.2 * sin(a), 5.6), a)
    lathe((-4, 0, 57), [(12, 0), (12, 2), (10, 2.4), (10, 5), (12, 5.4), (12, 7.4)], S('steel'), 'z', 56)   # the bearing it could turn on
    lathe((-4, 0, 64), [(8.4, 0), (8.4, 20)], S('dark'), 'z', 40); [lathe((-4, 0, 65 + i * 3), [(8.4, 0), (11.4, .5), (11.4, 1.7), (8.4, 2.2)], S('rubber'), 'z', 44) for i in range(6)]   # the waist, in a bellows
    for s in (-1, 1): rod((-12, s * 11, 62), (-9, s * 12.5, 88), 1.9, 'alu', 18); rod((-12.4, s * 10.8, 59), (-10.8, s * 11.8, 75), 2.7, 'dark', 20)
    shell(smooth([(83, 8, 11, -4), (87, 11, 14.5, -4), (96, 13.4, 17.4, -3.6), (108, 14.8, 20.4, -3), (118, 14.6, 21.6, -3), (126, 12.2, 20.4, -3.4), (131, 8.4, 14, -4), (133, 6, 9, -4)]), 'paint')
    # the breast: a plate of gunmetal over it, a vent, a gauge, the maker's name; seams at the ribs
    q = len(parts); V = []; n, m = 16, 14
    for i in range(n + 1):
        for j in range(m + 1):
            z = 97 + 26 * j / m; w = (12.6 + 3.4 * j / m); y = w * (2 * i / n - 1); d = 14.4 if z < 118 else 14.4 - (z - 118) ** 2 * .055; b = 20 + (z - 97) * .08; V.append((-3. + (d + .75) * (1 - abs(y / b) ** 2.9) ** (1 / 2.9) + .25, y, z))
    F = [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n) for j in range(m)]; o = mesh(V, F, S('gloss'), .7); bpy.context.view_layer.objects.active = o; mod = o.modifiers.new('t', 'SOLIDIFY'); mod.thickness = .014; mod.offset = -1; bpy.ops.object.modifier_apply(modifier='t'); soft(o, .16, 2)
    q = len(parts); lathe((0, 0, 0), [(4.6, 0), (4.6, 1.2), (4., 1.5), (4., .7)], S('steel'), 'x', 44); lathe((.6, 0, 0), [(4., 0), (4., .15)], S('ink'), 'x', 44); [box((.82, 2.9 * sin(a), 2.9 * cos(a)), (.1, .22, .8), S('figure'), (-a, 0, 0)) for a in [pi * (-.75 + .25 * i) for i in range(7)]]; box((.9, .9, .9), (.1, .28, 3.4), S('red'), (-.8, 0, 0)); set_down(q, (12.2, 0, 114), 0)
    [box((12.35, 0, 100.2 + 1.7 * i), (.5, 13, .75), S('ink')) for i in range(4)]; [bolt((11.6 - (.9 if abs(y) > 11 else 0), y, z), 'x', S('zinc'), .42) for y, z in ((-9.6, 99), (9.6, 99), (-11.8, 119), (11.8, 119))]
    # the back: a box of nerves, two cables down into the foot
    soft(box((-17.4, 0, 108), (7, 22, 30), S('graphite')), 1.4, 3); [box((-21., 0, 98 + i * 3), (.5, 15, 1.2), S('ink')) for i in range(7)]; [hose([(-18, s * 7, 94), (-23, s * 8, 82), (-22, s * 7, 62), (-14, s * 6, 48)], 1.3) for s in (-1, 1)]
    lathe((-4, 0, 131), [(7.6, 0), (7.6, 1.6), (5.4, 2.4), (5.4, 6)], S('steel'), 'z', 40)   # the neck's foot, up to its joint at 137
    # the yoke of the shoulders: a beam through, sockets the balls of the arms sit in
    lathe((0, -21, 122), [(7.6, 0), (7.6, 42)], S('dark'), 'y', 40)
    for s in (-1, 1): lathe((0, s * 16.4, 122), [(8.4, 0), (10.6, s * .6), (10.6, s * 3.4), (9.4, s * 5.4), (7.4, s * 6.4)], S('paint2'), 'y', 48); lathe((0, s * 20.8, 122), [(9.9, 0), (9.9, s * .8)], S('steel'), 'y', 48)
    [turn(o, (0, 0, pi), (60, 0, 0)) for o in parts]
@model('Upper', 1024)
def f(): # the shoulder's ball at nought, the elbow at x 52: a cast arm, an electric muscle along it, the fork of the elbow
    ball((0, 0, 0), 7.2, 'steel'); lathe((3.4, 0, 0), [(6.8, 0), (7.4, 1), (7.4, 4), (6.4, 5.6)], S('paint2'), 'x', 44); ring((8.6, 0, 0), 'x', 6.2, 8, 'zinc', .42)
    q = len(parts); shell(smooth([(8, 6.2, 5.6, 0), (14, 6.4, 5.8, 0), (24, 5.8, 5.2, 0), (34, 5., 4.6, 0), (41, 4.5, 4.4, 0)]), 'paint', 40, 2.6); [turn(o, (0, pi / 2, 0)) for o in parts[q:]]
    soft(box((25, 0, 5.5), (19, 5.6, .9), S('gloss')), .25, 2); [bolt((25 + a * 8, b * 1.8, 5.9), 'z', S('zinc'), .35) for a in (-1, 1) for b in (-1, 1)]
    for s in (-1, 1): soft(plate([(38, -3.8), (46, -4.6), (52, -5.2), (56.2, -3), (57.2, 0), (56.2, 3), (52, 5.2), (46, 4.6), (38, 3.8)], s * 4.2 - .8, s * 4.2 + .8, S('paint2')), .25, 2); lathe((52, s * 5, 0), [(3.9, 0), (3.9, s * .9), (3.3, s * 1.3), (0, s * 1.3)], S('steel'), 'y', 36); lathe((52, s * 6.2, 0), [(1.1, 0), (1.1, s * .3)], S('ink'), 'y', 6)
    rod((12, 0, -7), (36, 0, -6.6), 2.2, 'dark', 24); rod((34, 0, -6.6), (45, 0, -5.4), 1.1, 'bright', 18); [soft(box((x, 0, -5.4), (2.6, 3.6, 4), S('paint2')), .4) for x in (13, 45)]
    hose([(6, 4.6, 5), (18, 6.8, 5.4), (34, 6, 4.6), (45, 5.8, 3.6)], .7)
@model('Fore', 1024)
def f(): # the elbow at nought, the wrist at x 50
    lathe((0, -3.3, 0), [(4.6, 0), (4.9, .3), (4.9, 6.3), (4.6, 6.6)], S('steel'), 'y', 44); q = len(parts); shell(smooth([(3, 3.6, 2.9, 0), (8, 4.6, 3.6, 0), (16, 4.9, 4.4, 0), (28, 4.2, 3.9, 0), (38, 3.3, 3.2, 0), (43, 3., 3., 0)]), 'paint', 40, 2.6); [turn(o, (0, pi / 2, 0)) for o in parts[q:]]
    lathe((42, 0, 0), [(3.1, 0), (3.6, .4), (3.6, 2.4), (3., 3)], S('brass'), 'x', 40); lathe((45, 0, 0), [(2.4, 0), (2.4, 2.4)], S('steel'), 'x', 32); ball((50, 0, 0), 3.3, 'steel', 32)
    soft(box((21, 0, 4.6), (15, 4.4, .8), S('gloss')), .22, 2); [bolt((21 + a * 6.2, 0, 4.9), 'z', S('zinc'), .32) for a in (-1, 1)]; [lathe((x, 0, 0), [(r, 0), (r + .22, .1), (r + .22, .7), (r, .8)], S('dark'), 'x', 40) for x, r in ((12, 4.75), (31, 3.95))]
    [rod((10, s * 4.4, -2.4), (41, s * 2.7, -1.9), .55, 'bright', 12) for s in (-1, 1)]; [soft(box((11, s * 4.2, -2.4), (3, 1.6, 1.8), S('paint2')), .25) for s in (-1, 1)]; hose([(4, 3.4, 4), (14, 5.2, 3.2), (30, 4.6, 2.4), (43, 3.4, 1.2)], .55)
@model('Hand', 1024)
def f(): # hangs down from the wrist at nought; the fingers' hinges at (+-2.1, 0, -9.4), the third part of a hand there is not: it is a gripper and does not pretend
    lathe((0, 0, -1.6), [(3.5, 0), (3.9, -.8), (3.9, -2.4), (3.2, -3)], S('paint2'), 'z', 36); soft(box((0, 0, -6.6), (6.6, 5.2, 4.8), S('paint')), 1., 3); soft(box((0, 2.75, -6.6), (4.4, .5, 3), S('gloss')), .15); soft(box((0, -2.75, -6.6), (4.4, .5, 3), S('gloss')), .15)
    for s in (-1, 1): [soft(box((s * 2.1, t * 1.45, -9.2), (1.7, .6, 2), S('steel')), .15) for t in (-1, 1)]; lathe((s * 2.1, -1.9, -9.4), [(.5, 0), (.5, 3.8)], S('bright'), 'y', 16)
    lathe((0, 0, -9), [(1.1, 0), (1.1, -.7), (.8, -.9), (0, -.9)], S('ink'), 'z', 20); [bolt((a * 2.6, b * 1.9, -4.15), 'z', S('zinc'), .3) for a in (-1, 1) for b in (-1, 1)]
@model('Finger', 512)
def f(): # from its hinge down 8.6, its pad looks along +X (towards the other one)
    lathe((0, -1., 0), [(.95, 0), (.95, 2)], S('steel'), 'y', 24); soft(plate([(-.75, .2), (.55, .2), (.35, -3.6), (.9, -5.6), (1.15, -8.3), (.3, -8.6), (-.35, -7.6), (-.95, -4.2)], -.8, .8, S('paint2')), .22, 2); lathe((-.25, -1., -3.9), [(.45, 0), (.45, 2.)], S('bright'), 'y', 14)
    soft(box((1.22, 0, -7.1), (.4, 1.7, 2.5), S('rubber'), (0, -.1, 0)), .15); [box((1.44, 0, -6.2 - i * .6), (.12, 1.6, .22), S('rubedge'), (0, -.1, 0)) for i in range(4)]
@model('Head', 1024)
def f(): # the neck's joint at nought; looks along +X
    ball((0, 0, 0), 4.6, 'steel'); lathe((0, 0, 2), [(4.8, 0), (4.8, 1.4), (4.1, 1.8), (4.1, 4)], S('dark'), 'z', 36)
    shell(smooth([(5, 6.4, 5.2, 1.), (7.4, 8.8, 7, 1.), (11.4, 9.9, 7.9, .8), (16, 10., 8.3, .4), (20, 9., 7.8, -.2), (23, 6.4, 5.8, -.8), (24.2, 3.6, 3.4, -1)]), 'paint', 48, 2.7)
    # the face: a visor let in, two lenses in deep rings, a grille where a mouth would be
    soft(box((8.9, 0, 15.2), (4.6, 14.4, 6.8), S('ink')), 1.4, 3); soft(box((10.2, 0, 19.2), (3.4, 14.9, 1.3), S('gloss')), .4, 2)
    for s in (-1, 1): lathe((10.4, s * 3.6, 15.2), [(2.9, 0), (2.9, 1.6), (2.5, 2.), (2.1, 1.7), (2.1, .6)], S('steel'), 'x', 40); lathe((10.6, s * 3.6, 15.2), [(2.12, 0), (2.12, .5)], S('ink'), 'x', 32)
    [box((10.6 - abs(i) * .12, i * 1.25, 9.2), (.9, .55, 2.7), S('ink')) for i in range(-3, 4)]; soft(box((9.9, 0, 9.2), (1., 10.2, 4), S('gloss')), .35, 2)
    for s in (-1, 1): lathe((0, s * 7.4, 14), [(4., 0), (4., s * .9), (3.3, s * 1.5), (3.3, s * 1.), (1.6, s * 1.), (1.4, s * 2.), (0, s * 2.)], S('paint2'), 'y', 40); ring((0, s * 8.5, 14), 'y', 2.5, 6, 'zinc', .28, s)
    strut((-9.4, 0, 9), (-9.4, 0, 20), sq(5, 1.2), S('graphite'), (1, 0, 0)); [box((-10.1, 0, 11 + i * 1.7), (.3, 3.6, .7), S('ink')) for i in range(5)]; hose([(-8.6, 0, 9), (-10.4, 0, 4), (-7, 0, 0), (-4, 0, -2.6)], .8)
def eyes(): # by themselves, so that it can blink
    m = light('ChessEye', (1., .36, .06), 7.)
    for s in (-1, 1): lathe((11.15, s * 3.6, 15.2), [(1.75, 0), (1.5, .32), (.9, .56), (0, .66)], m, 'x', 28)
def marks(): # thin plates of light on the squares, a hair over the wood: the chosen piece, where it may go, what it may take, the last move, a king in check
    amber, steel_, red = light('ChessAmber', (1., .42, .07), 3.), light('ChessPale', (.30, .42, .50), .8), light('ChessRed', (1., .06, .03), 4.); out = {}
    def frame(a, w, m): lathe_ = [(a, -a), (a, a), (a - w, a - w), (a - w, -a + w)]; [turn(mesh([(x, y, z) for z in (.02, .07) for x, y in lathe_], [(4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6)], m), (0, 0, k * pi / 2)) for k in range(4)]
    for name, make in dict(MarkHeld=lambda: frame(2.9, .28, amber), MarkLast=lambda: frame(2.9, .16, steel_), MarkCheck=lambda: frame(2.9, .34, red), MarkGo=lambda: lathe((0, 0, .02), [(.85, 0), (.85, .05), (0, .05)], amber, 'z', 32), MarkTake=lambda: lathe((0, 0, .02), [(2.75, 0), (2.75, .05), (2.45, .05), (2.45, 0)], amber, 'z', 48)).items():
        parts.clear(); make(); o = join(list(parts), 'GX_Chess' + name); parts.clear(); tell(o); send([o], OUT / f'GX_Chess{name}.glb'); o.hide_render = True

# ---- the pieces. Heights and feet are those of a set for squares of 6 cm
def foot(r, S_): lathe((0, 0, 0), [(0, 0), (r * .96, 0), (r, .12), (r, .55), (r * .93, .78), (r * .86, .86), (r * .88, 1.02), (r * .84, 1.25), (r * .62, 1.52)], S_, 'z', 40); lathe((0, 0, -.02), [(0, 0), (r * .9, 0), (r * .9, .08)], S('felt'), 'z', 32)
def turned(prof, S_, n=40): lathe((0, 0, 0), prof, S_, 'z', n, .7)
def collar(z, r, S_, h=.26): lathe((0, 0, z), [(r * .7, -h * .7), (r * .94, -h * .5), (r, 0), (r * .94, h * .5), (r * .7, h * .7)], S_, 'z', 36)
def P_(W): foot(1.5, W); turned([(.95, 1.45), (.74, 1.9), (.60, 2.5), (.54, 3.1), (.60, 3.4)], W); collar(3.5, 1.0, W); turned([(.94 * sin(t) + .0, 4.38 - .94 * cos(t)) for t in [.5 + (pi - .5) * i / 14 for i in range(15)]], W, 32)
def R_(W):
    foot(1.8, W); turned([(1.15, 1.45), (.98, 1.9), (.88, 2.8), (.86, 3.8), (.94, 4.3)], W); collar(4.4, 1.28, W); turned([(1.0, 4.5), (1.22, 4.75), (1.34, 5.1), (1.34, 5.5), (.86, 5.5), (.86, 5.15), (0, 5.15)], W)
    for i in range(6): # the battlements
        a0, a1 = 2 * pi * (i + .12) / 6, 2 * pi * (i + .88) / 6; A = [a0 + (a1 - a0) * j / 6 for j in range(7)]; V = [(r * cos(a), r * sin(a), z) for z in (5.4, 5.98) for r in (.87, 1.335) for a in A]; k = 7
        F = [(j, j + 1, k + j + 1, k + j) for j in range(6)] + [(2 * k + j + 1, 2 * k + j, 3 * k + j, 3 * k + j + 1) for j in range(6)] + [(j + 1, j, 2 * k + j, 2 * k + j + 1) for j in range(6)] + [(k + j, k + j + 1, 3 * k + j + 1, 3 * k + j) for j in range(6)] + [(0, k, 3 * k, 2 * k), (k + 6, 6, 2 * k + 6, 3 * k + 6)]; soft(mesh(V, F, W), .05, 2)
def B_(W):
    foot(1.75, W); turned([(1.05, 1.45), (.80, 2.), (.62, 3.), (.55, 4.1), (.60, 4.7)], W); collar(4.8, 1.12, W); collar(5.2, .86, W, .2); o = len(parts)
    turned([(.52, 5.1), (.78, 5.5), (.93, 6.), (.90, 6.5), (.70, 7.05), (.40, 7.5), (.20, 7.72)], W); q = parts[-1]
    c = bpy.data.objects.new('c', bpy.data.meshes.new('c')); b = bmesh.new(); bmesh.ops.create_cube(b, size=1); b.to_mesh(c.data); b.free(); c.data.materials.append(W); sc.collection.objects.link(c); c.matrix_world = Matrix.Translation((.0075, 0, .0685)) @ Matrix.Rotation(-.62, 4, 'Y') @ Matrix.Diagonal((.0022, .04, .022, 1)); bpy.context.view_layer.update()
    mod = q.modifiers.new('b', 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = c; mod.solver = 'EXACT'; bpy.context.view_layer.objects.active = q; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(c); lathe((0, 0, 7.9), [(.27 * sin(pi * i / 10), -.27 * cos(pi * i / 10)) for i in range(11)], W, 'z', 20)
def Q_(W):
    foot(1.95, W); turned([(1.2, 1.45), (.92, 2.1), (.70, 3.3), (.62, 4.8), (.70, 5.7)], W); collar(5.8, 1.28, W); collar(6.25, .96, W, .22); turned([(.60, 6.1), (.72, 6.7), (.98, 7.5), (1.20, 8.05), (1.22, 8.2), (1.02, 8.12), (.8, 8.1)], W); turned([(1.0, 8.02), (.86, 8.35), (.5, 8.6), (.2, 8.7)], W)
    for i in range(10): a = 2 * pi * i / 10; lathe((1.12 * cos(a), 1.12 * sin(a), 8.22), [(.17 * sin(pi * k / 6), -.17 * cos(pi * k / 6)) for k in range(7)], W, 'z', 10)
    lathe((0, 0, 8.86), [(.29 * sin(pi * i / 10), -.29 * cos(pi * i / 10)) for i in range(11)], W, 'z', 20)
def K_(W):
    foot(2.05, W); turned([(1.28, 1.45), (.98, 2.2), (.76, 3.5), (.68, 5.2), (.76, 6.2)], W); collar(6.3, 1.36, W); collar(6.76, 1.04, W, .22); turned([(.66, 6.6), (.78, 7.2), (1.02, 8.), (1.16, 8.5), (1.10, 8.66), (.7, 8.86), (.3, 8.98)], W); z = 9.5
    lathe((0, 0, 8.9), [(.34, 0), (.24, .2), (.2, .3)], W, 'z', 20); V = [(-.20, -.5), (.20, -.5), (.13, -.12), (.52, -.22), (.52, .27), (.13, .17), (.21, .55), (-.21, .55), (-.13, .17), (-.52, .27), (-.52, -.22), (-.13, -.12)]; q = len(parts); soft(plate(V, -.17, .17, W), .05, 2); [turn(o, (0, 0, pi / 2), (0, 0, z)) for o in parts[q:]]
def N_(W): # carved: its outline, thickest in the middle, the jaw and the eye raised, the mane cut in grooves
    foot(1.8, W); turned([(1.3, 1.4), (1.34, 1.62), (1.2, 1.9), (0, 1.95)], W)
    line = [(-1.25, 1.7), (-1.36, 2.6), (-1.28, 3.6), (-1.02, 4.7), (-.62, 5.6), (-.18, 6.15), (-.06, 6.75), (.22, 6.3), (.52, 6.15), (.80, 5.72), (1.06, 5.1), (1.42, 4.5), (1.52, 4.12), (1.36, 3.78), (1.04, 3.72), (.80, 3.94), (.46, 4.02), (.30, 3.84), (.50, 3.3), (.92, 2.6), (1.14, 1.7)]
    n = len(line); P = []
    for i in range(n): # rounded between the points
        a, b, c, d = [line[(i + k) % n] for k in (-1, 0, 1, 2)]
        for j in range(5):
            t = j / 5; s = 0. if (i in (5, 6) or i == n - 1) else 1.; P.append(tuple((1 - s) * (b[k] + (c[k] - b[k]) * t) + s * .5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t ** 3) for k in (0, 1)))
    from mathutils.geometry import delaunay_2d_cdt
    N = len(P); inner = [(x, z) for x in np.arange(-1.5, 1.6, .13) for z in np.arange(1.6, 6.9, .13)]
    E = [((ax, az), (bx, bz)) for (ax, az), (bx, bz) in zip(P, P[1:] + P[:1])]
    def edge(x, z): return min(math.hypot(x - (ax + u * (bx - ax)), z - (az + u * (bz - az))) for (ax, az), (bx, bz) in E for u in [max(0., min(1., ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / max((bx - ax) ** 2 + (bz - az) ** 2, 1e-9)))])
    def within(x, z): return sum((az > z) != (bz > z) and x < (bx - ax) * (z - az) / (bz - az) + ax for (ax, az), (bx, bz) in E) % 2 == 1
    inner = [p for p in inner if within(*p) and edge(*p) > .06]; V2, _, F2, *_ = delaunay_2d_cdt([Vector(p) for p in P + inner], [], [list(range(N))], 1, 1e-6)
    def thick(x, z, e):
        wide = 1.18 - .52 * max(0, min(1, (z - 2.) / 2.6)) - .10 * max(0, x - .8); t = wide * (1 - (1 - min(1, e / .62)) ** 2) ** .5
        jaw = math.exp(-((x - .22) ** 2 + (z - 4.62) ** 2) / .10) * .13; eye = math.exp(-((x - .48) ** 2 + (z - 5.42) ** 2) / .012) * .13; brow = math.exp(-((x - .40) ** 2 + (z - 5.62) ** 2) / .03) * .07; nose = -math.exp(-((x - 1.28) ** 2 + (z - 4.22) ** 2) / .007) * .11
        spine = max(0, min(1, (-.30 - .10 * (z - 3.4) + (z > 4.4) * (z - 4.4) * .42 - x) / .16)); mane = -.075 * spine * (.5 + .5 * sin(z * 11 + x * 5)) * min(1, e / .15) + .06 * spine
        return max(0, t + (jaw + eye + brow + nose + mane) * min(1, e / .2))
    T = [0. if i < N and edge(v.x, v.y) < 1e-3 else thick(v.x, v.y, edge(v.x, v.y)) for i, v in enumerate(V2)]; k = len(V2); V, back = [(v.x, -t, v.y) for v, t in zip(V2, T)], {}
    for i, (v, t) in enumerate(zip(V2, T)): back[i] = i if t == 0 else len(V); t and V.append((v.x, t, v.y))
    F = [tuple(f) for f in F2]; o = mesh(V, F + [tuple(back[i] for i in f)[::-1] for f in F2], W, 1.2); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()
    q = len(parts); [soft(plate([(-.30, 6.0), (.10, 6.02), (-.02, 6.86)], y - .09, y + .09, W), .05, 2) for y in (-.30, .30)]
for c, W in (('W', 'boxwood'), ('B', 'ebony')):
    for n, make in dict(Pawn=P_, Knight=N_, Bishop=B_, Rook=R_, Queen=Q_, King=K_).items(): models[n + c] = ((lambda make=make, W=W: make(S(W))), 512)

@model('Rope', 512)
def f(): # what the lamp over the board hangs on: three strands laid round each other, from the lamp's hook at nought up to the beam, a knot at the hook
    for j in range(3): tube([(.52 * cos(a), .52 * sin(a), 46.5 * i / 120) for i in range(121) for a in [2 * pi * (j / 3 + 46.5 * i / 120 / 6.2)]], .60, S('hemp'), 10)
    for z, r in ((1.0, 1.25), (2.1, 1.35), (3.2, 1.2)): tube([(r * cos(a), r * sin(a), z + .5 * a / (2 * pi)) for a in [2 * pi * i / 24 for i in range(27)]], .52, S('hemp'), 10)

def go():
    want = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])]
    for name, (make, size) in models.items():
        if want and name not in want: continue
        parts.clear(); random.seed(sum(map(ord, name))); make(); rng = random.Random(7)
        for p in parts: # two faces in one plane bake each other black
            g = rng.uniform(.00001, .0001); p.data.transform(Matrix.Translation((g, g, g)))
        [setattr(m.node_tree.nodes['GROUND'].outputs[0], 'default_value', 0.) for m in made.values() if m.node_tree.nodes.get('GROUND')]; [grained(m) for m in made.values()]
        mats = list(parts); parts.clear(); o = join(mats, 'GX_Chess' + name)
        if name not in ('KnightW', 'KnightB'): buried(o)
        unwrap([o], size); weighted(o) if size > 512 else None; m = bake([o], 'Chess' + name, size, steel.ROOT / 'Art/genesis/found/sheets'); wear(o, m); tell(o); send([o], OUT / f'GX_Chess{name}.glb'); o.hide_render = True; o.hide_set(True)
    if not want or 'Eyes' in want: parts.clear(); eyes(); o = join(list(parts), 'GX_ChessEyes'); parts.clear(); tell(o); send([o], OUT / 'GX_ChessEyes.glb')
    if not want or 'Marks' in want: marks()
if __name__ == '__main__': go()
