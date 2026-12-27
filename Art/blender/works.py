"""The factory's machines, near to: rolled steel, folded covers with doors and hinges, motors, hoses, plates and signs, all on one baked sheet each (one draw call and what glows).
  blender -b -P Art/blender/works.py [-- names]       after Tools/fetch_polyhaven.py; WW_QUICK=1: a look only
Writes Art/genesis/works/GX_<Name>.glb. Then Tools/works_import.py. Their measures, mouths and moving parts stand where those of Art/blender/factory.py stood.
Centimetres, X forward (belts leave at +68, come in at -68, their top at z 62), Blender's Y: in the game it is -Y. The post with the plug stands at y -67, keep it free."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from steel import *
OUT = Path(os.environ.get('WW_OUT') or ROOT / 'Art/genesis/works'); OUT.mkdir(parents=True, exist_ok=True); only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
S = stuff; pieces = {}
def piece(name, size=2048): return lambda f: pieces.setdefault(name, (f, size))
screen, amber, fire, red_, green_ = [(lambda k: lambda: light(k, (1, 1, 1), 1.))(k) for k in ('GX_Screen', 'GX_Amber', 'GX_Fire', 'GX_LampRed', 'GX_LampGreen')]; panel = lambda i: light(f'GX_Panel{i}', (1, 1, 1), 1.); lit = lambda k: light('GX_' + k, (1, 1, 1), 1.)   # their cells in glow.py

# ---- what every machine has
def base(w, d, h=12, mat='dark', deck=None): # channels welded to a frame, feet bolted to the floor
    for s in (-1, 1): strut((-w / 2, s * (d / 2 - 4), h / 2 + 1), (w / 2, s * (d / 2 - 4), h / 2 + 1), [(-s * a, b) for a, b in channel(8, h)][::-s], S(mat)); strut((s * (w / 2 - 4), -d / 2 + 8, h / 2 + 1), (s * (w / 2 - 4), d / 2 - 8, h / 2 + 1), [(s * a, b) for a, b in channel(8, h - .4)][::s], S(mat))
    for x in (-1, 1):
        for y in (-1, 1): soft(box((x * (w / 2 - 9), y * (d / 2 - 7), .8), (18, 14, 1.6), S(mat)), .3); [bolt((x * (w / 2 - 9) + q * 5.5, y * (d / 2 - 7) - y * 4, 1.6), 'z', S('zinc'), 1.2) for q in (-1, 1)]
    if deck: box((0, 0, h + 1.3), (w - 10, d - 10, .8), S(deck))
def bolts(at, axis, w, h, n, m, mat='zinc', r=.8, s=1): # n by m of them on a face that looks along axis
    for i in range(n):
        for j in range(m):
            if 0 < i < n - 1 and 0 < j < m - 1: continue
            a, b = -w / 2 + w * i / max(1, n - 1), -h / 2 + h * j / max(1, m - 1); bolt(Vector(at) + Vector({'x': (0, a, b), 'y': (a, 0, b), 'z': (a, b, 0)}[axis]), axis, S(mat), r, s)
def ring(at, axis, r, n, mat='zinc', b=.8, s=1):
    for i in range(n): a = 2 * pi * (i + .5) / n; bolt(Vector(at) + Vector({'x': (0, cos(a) * r, sin(a) * r), 'y': (cos(a) * r, 0, sin(a) * r), 'z': (cos(a) * r, sin(a) * r, 0)}[axis]), axis, S(mat), b, s)
def sign(at, yaw=0., size=9, kind='volt'): # a triangle of yellow with a black mark; looks along +X
    n = len(parts); h = size * .87; tri = lambda k, x0, x1, m: beam([(-size / 2 * k, -h / 3 * k), (size / 2 * k, -h / 3 * k), (0, h * 2 / 3 * k)], x0, x1, S(m)); tri(1.18, 0, .12, 'ink'); tri(1., .1, .2, 'sign')
    if kind == 'volt': beam([(-.02 * size, .36 * size), (-.12 * size, .02 * size), (0, .04 * size), (-.06 * size, -.20 * size), (.12 * size, .10 * size), (.01 * size, .09 * size), (.07 * size, .36 * size)], .18, .26, S('ink'))
    else: beam([(-.05 * size, .36 * size), (-.03 * size, 0), (.03 * size, 0), (.05 * size, .36 * size)], .18, .26, S('ink')); box((.22, 0, -.1 * size), (.08, .08 * size, .08 * size), S('ink'))
    set_down(n, at, yaw)
def tag(at, yaw=0., w=11, h=7): # the maker's plate
    n = len(parts); box((.2, 0, 0), (.5, w, h), S('nameplate')); r = random.Random(4)
    for i in range(6): # engraved: words and figures no one can read from here
        y = -w * .40
        while y < w * (.34 if i % 2 else .2): d = w * r.uniform(.04, .13); box((.5, y + d / 2, h * (.32 - .13 * i)), (.2, d, h * (.075 if i == 0 else .04)), S('ink')); y += d + w * .02
    [lathe((.2, y * w * .44, z * h * .4), [(.28, 0), (.2, .2)], S('steel'), 'x', 6) for y in (-1, 1) for z in (-1, 1)]; set_down(n, at, yaw)
def slats(at, yaw, w, h, n=7, mat='dark'): # a vent of folded blades in a frame; broad ones: narrow ones run into waves ten metres off
    n = min(n, max(3, round(h / 8.5))); q = len(parts); box((.1, 0, 0), (.3, w, h), S('ink')); [box((.9, 0, -h / 2 + (i + .5) * h / n), (.6, w - 1.6, h / n * 1.02), S(mat), (0, -.42, 0)) for i in range(n)]
    for s in (-1, 1): box((.8, s * (w / 2), 0), (1.6, 1.2, h + 1.2), S(mat)); box((.8, 0, s * (h / 2)), (1.6, w, 1.2), S(mat))
    set_down(q, at, yaw)
def cabinet(at, yaw, w, d, h, mat='paint', glass=False, vent=True): # at: the middle of its foot; its door looks along +X
    q = len(parts); soft(box((0, 0, h / 2), (d, w, h), S(mat)), .8); box((d / 2 + .05, 0, h / 2), (.5, w - 3.4, h - 3.4), S('ink')); soft(box((d / 2 + .7, 0, h / 2), (1.3, w - 4.2, h - 4.2), S(mat)), .5); soft(box((.8, 0, h + .6), (d + 4, w + 2.4, 1.4), S(mat)), .4)
    [lathe((d / 2 + 1, w / 2 - 1.9, h * z - 2.6), [(.8, 0), (.8, 5.2)], S('zinc'), 'z', 8) for z in (.18, .82)]; k = h * (.42 if glass else .52); box((d / 2 + 1.6, -w / 2 + 5, k), (.7, 2.4, 8), S('black')); soft(box((d / 2 + 2.8, -w / 2 + 5, k + 1), (1.2, 1.8, 6.4), S('black')), .4)
    if vent: slats((d / 2 + 1.35, 0, h * .20), 0, w * .55, h * .16, 6, mat)
    sign((d / 2 + 1.36, w * .12, h * (.50 if glass else .72)), 0, min(9, w * .26)); tag((d / 2 + 1.36, -w * .10, h * (.32 if glass else .38)), 0, min(9, w * .3), min(5.6, w * .2))
    if glass: soft(box((d / 2 + 1.7, 0, h * .78), (1.8, w * .66, h * .24), S('black')), .4); box((d / 2 + 2.62, 0, h * .79), (.1, w * .54, h * .17), panel(int(h) % 3)); [lathe((d / 2 + 1.3, w * (-.2 + .13 * i), h * .60), [(1.3, 0), (1.3, .7), (.9, .8), (.9, 1.6)], S(('zinc', 'green', 'red', 'black')[i]), 'x', 10) for i in range(4)]
    [lathe((0, y, -.2), [(1.5, -1.8), (1.5, 0)], S('black'), 'z', 8) for y in (-w * .22, w * .22)]; set_down(q, at, yaw)
def motor(at, axis=(0, 0, 1), r=11, L=34, mat='blue'): # ribbed, with a cowl over its fan and a box of terminals; its shaft goes along the axis, at its foot
    q = len(parts); lathe((0, 0, 0), [(r * 1.18, 0), (r * 1.18, L * .05), (r, L * .06), (r, L * .10)], S(mat), 'z', 24); lathe((0, 0, L * .08), [(r * .86, 0), (r * .86, L * .70)], S(mat), 'z', 24); [box((cos(a) * r * .90, sin(a) * r * .90, L * .42), (r * .24, .55, L * .62), S(mat), (0, 0, a)) for a in [2 * pi * i / 26 for i in range(26)]]
    lathe((0, 0, L * .74), [(r, 0), (r * 1.04, .4), (r * 1.04, L * .22), (r * .94, L * .26), (r * .5, L * .26), (r * .5, L * .255)], S('dark'), 'z', 24); [lathe((0, 0, L * 1.0 + .02), [(k, 0), (k, .3), (k - .5, .3)], S('ink'), 'z', 20) for k in (r * .84, r * .62)]
    soft(box((0, -r * 1.06, L * .40), (r * .9, r * .5, L * .30), S(mat)), .5); soft(box((0, -r * 1.34, L * .40), (r * .96, .8, L * .33), S(mat)), .2); lathe((r * .1, -r * 1.06, L * .25), [(1.3, -2.4), (1.3, 0)], S('black'), 'z', 8); tag((cos(.9) * r * .98, sin(.9) * r * .98, L * .42), .9, L * .2, L * .14); ring((0, 0, L * .05), 'z', r * 1.06, 4, 'zinc', .8)
    m = Vector(axis).to_track_quat('Z', 'X').to_matrix().to_4x4(); m.translation = Vector(at) * .01; [o.data.transform(m) for o in parts[q:]]
def hose(pts, r=1.5, mat='black', n=7, ends=True): # through points, smooth, with crimped steel ends
    p = [Vector(v) for v in pts]; e = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]; out = []
    for i in range(1, len(e) - 2): a, b, c, d = e[i - 1:i + 3]; out += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in [k / 5 for k in range(5)]]
    out.append(p[-1]); tube(out, r, S(mat), n)
    if ends:
        for a, b in ((out[0], out[1]), (out[-1], out[-2])): w = (b - a).normalized(); tube([a - w * .6, a + w * r * 2.8], r * 1.3, S('zinc'), 20); tube([a + w * r * .4, a + w * r * 1.5], r * 1.75, S('zinc'), 6)
def pipe(pts, r, mat='zinc', bend=8, n=14, flanges=True): # straight lengths and elbows
    p = [Vector(v) for v in pts]; out = [p[0]]
    for i in range(1, len(p) - 1): a, c = (p[i - 1] - p[i]), (p[i + 1] - p[i]); k = min(bend, a.length * .48, c.length * .48); out += arc(p[i] + a.normalized() * k, p[i], p[i] + c.normalized() * k, 6)
    out.append(p[-1]); tube(out, r, S(mat), n)
    if flanges:
        for a, b in ((p[0], p[1]), (p[-1], p[-2])): w = (b - a).normalized(); tube([a, a + w * 1.6], r * 1.65, S(mat), 40); tube([a + w * 1.8, a + w * 3.4], r * 1.65, S(mat), 40); u = w.orthogonal().normalized(); v = w.cross(u); [tube([a + (u * cos(t) + v * sin(t)) * r * 1.36 - w * .7, a + (u * cos(t) + v * sin(t)) * r * 1.36 + w * 4.2], .7, S('steel'), 6) for t in [2 * pi * i / 8 for i in range(8)]]
def mouth(side, y=0, mat='paint', high=33): # where a belt runs in (-1) or out (1): a folded hood, a roller, strips of rubber
    q = len(parts); z0 = 60.4; x0, x1 = 47, 68
    for s in (-1, 1): soft(box((57.5, s * 34, z0 - 4 + (high + 8) / 2), (21, 1.4, high + 8), S(mat)), .25); box((67.2, s * 35.6, z0 - 4 + (high + 8) / 2), (1.4, 4, high + 8), S(mat)); bolts((67.9, s * 35.8, z0 + high / 2), 'x', 0, high - 4, 1, 3, r=.65)
    soft(box((57.5, 0, z0 + high + 3.6), (21, 69.4, 1.4), S(mat)), .25); box((67.2, 0, z0 + high + 5.6), (1.4, 75, 4.6), S('hazard')); box((57.5, 0, z0 - 3.6), (21, 67, 1), S(mat)); [bolt((67.9, k, z0 + high + 5.6), 'x', S('zinc'), .65) for k in (-34, 34)]
    lathe((62, -31, z0 - .6), [(.8, 0), (.8, 1), (2.2, 1), (2.2, 61), (.8, 61), (.8, 62)], S('zinc'), 'y', 12); box((54, 0, z0 + high + .6), (3, 66, 3), S('zinc')); [box((54.4 + .5 * (i % 2), -28.5 + i * 9.5, z0 + high / 2 + 1), (.45, 9.3, high - 1.5), S('rubber'), (0, random.uniform(-.05, .05), 0)) for i in range(7)]
    set_down(q, (0, y, 0), 0 if side > 0 else pi)
def beacon(at, r=2.6): # a ribbed dome in a cage of wire
    at = Vector(at); q = r / 2.6; up = lambda k, z, a=0.: at + Vector((cos(a) * r * k, sin(a) * r * k, z * q))   # its foot goes 2 cm into what it stands on, a flange with four bolts, the cage welded to the flange
    [tube([up(k, z, a) for k, z in ((1.36, .5), (1.36, 5.4), (.95, 8.4), (0, 9.2))], .24 * q, S('zinc'), 6) for a in [pi / 2 * i + .4 for i in range(4)]]; tube([up(1.36, 5, 2 * pi * i / 24) for i in range(25)], .22 * q, S('zinc'), 6)
    lathe(at, [(r * 1.25, -2), (r * 1.75, -.1), (r * 1.75, .7 * q), (r * 1.1, .8 * q), (r, 1.2 * q), (r, 2 * q)], S('black'), 'z', 32); [bolt(up(1.56, .7, pi / 2 * i + 1.2), 'z', S('zinc'), .3 * q) for i in range(4)]; lathe(at + Vector((0, 0, 2 * q)), [(r * k, z * q) for k, z in ((.94, 0), (1, .6), (.92, 1.2), (1, 1.9), (.92, 2.6), (1, 3.3), (.9, 4.3), (.66, 5.6), (.2, 6.2))], amber(), 'z', 28)
def tower_light(at): # red, amber, green on a stalk
    at = Vector(at); lathe(at, [(1.1, 0), (1.1, 12)], S('alu'), 'z', 10); [lathe(at + Vector((0, 0, 12 + i * 5)), [(2.2, 0), (2.35, .7), (2.15, 1.4), (2.35, 2.1), (2.15, 2.8), (2.35, 3.5), (2.2, 4.6)], m, 'z', 14) for i, m in enumerate((green_(), amber(), red_()))]; [lathe(at + Vector((0, 0, 11.4 + i * 5)), [(2.5, 0), (2.5, .7)], S('black'), 'z', 14) for i in range(4)]
def lens(at, yaw, r, mat, lit_=None): # a signal lamp: a rim, coloured glass, its core brighter
    q = len(parts); lathe((0, 0, 0), [(r * 1.4, 0), (r * 1.4, .7), (r * 1.2, 1.3), (r, 1.4), (r, .9)], S('zinc'), 'x', 20); lathe((.8, 0, 0), [(r, 0), (r * .96, .5), (r * .84, .85)], S(mat), 'x', 20); lathe((.8, 0, 0), [(r * .84, .84), (r * .66, 1.12), (r * .38, 1.34), (r * .06, 1.42)], lit(lit_) if lit_ else S(mat), 'x', 20); set_down(q, at, yaw)
def words(t, at, yaw, h, mat='ink'): # painted letters, h tall, looking along +X before the yaw
    c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = h * .0138; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.resolution_u = 6; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); q = len(parts); mesh([(0, v.co.x * 100, v.co.y * 100) for v in me.vertices], [tuple(p.vertices) for p in me.polygons], S(mat)); set_down(q, at, yaw)
def stop(at, yaw=0.): # the red button under a yellow collar
    q = len(parts); soft(box((1.6, 0, 0), (3.2, 7, 7), S('yellow')), .4); lathe((3.2, 0, 0), [(1.5, 0), (1.5, 1), (2.45, 1.1), (2.6, 1.3), (2.6, 1.9), (2.3, 2.4), (1.5, 2.7), (.6, 2.8)], S('red'), 'x', 32); set_down(q, at, yaw)
def gauge(at, yaw=0., r=4.4): q = len(parts); lathe((0, 0, 0), [(r, 0), (r, 2.6), (r * .9, 2.9), (r * .9, 2.5)], S('steel'), 'x', 20); lathe((2.4, 0, 0), [(r * .89, 0), (r * .89, .15)], S('white'), 'x', 20); box((2.7, r * .18, r * .18), (.12, r * .9, .35), S('ink'), (.8, 0, 0)); [box((2.62, r * .72 * cos(a), r * .72 * sin(a)), (.1, r * .16, .22), S('ink'), (a, 0, 0)) for a in [pi * (-.2 + .2 * i) for i in range(8)]]; set_down(q, at, yaw)

# ---- the miner: a mast of angle steel over the hole, a head with two motors, a screw in its casing, a chute to the belt
@piece('Miner')
def f():
    base(134, 130, 12, 'blue2'); K = 'blue2'
    for x in (-1, 1):
        for y in (-1, 1): strut((x * 56, y * 54, 12), (x * 56, y * 54, 160), [(a * y, -b * x) for a, b in angle(9, 1.1)][::-x * y], S(K), (1, 0, 0)); box((x * 52, y * 50, 13.8), (18, 18, 1.4), S(K)); plate([(-x * 0, 14), (-x * 14, 14), (0, 32)], y * 54.6, y * 53.6, S(K)).data.transform(shift_(x * 56)); [bolt((x * 47, y * k, 14.4), 'z', S('zinc'), 1.1) for k in (45,)]
    for y in (-1, 1): # crossed flats, bolted where they meet
        for a, b in ((-1, 1), (1, -1)): strut((a * 54, y * (55.2 + (.5 if a > 0 else 0)), 22), (b * 54, y * (55.2 + (.5 if a > 0 else 0)), 102), sq(.8, 6), S(K)); [bolt((s * 51, y * 55.8, z), 'y', S('zinc'), 1., y) for s in (-1, 1) for z in (24.8, 99.2)]
        bolt((0, y * 56, 62), 'y', S('zinc'), 1.2, y); strut((-54, y * 54, 108), (54, y * 54, 108), angle(7), S(K)); strut((-60, y * 54, 164), (60, y * 54, 164), channel(9, 12), S(K)); [bolts((s * 54, y * 54 + y * 4.4, 164), 'y', 6, 6, 2, 2, s=y) for s in (-1, 1)]
    for a, b in ((-1, 1), (1, -1)): strut((-55.4, a * 52, 22), (-55.4, b * 52, 102), sq(6, .8), S(K), (1, 0, 0))
    for x in (-54, 54): strut((x, -50, 164), (x, 50, 164), channel(9, 12), S(K))
    for x in (-20, 20): strut((x, -50, 164), (x, 50, 164), hbeam(9, 12), S(K))
    soft(box((0, 0, 171), (62, 96, 2), S('dark')), .3); soft(box((0, 0, 182), (40, 74, 20), S('cast')), 2.6, 2); box((0, 0, 182), (42, 76, 1.6), S('cast')); [bolt((x, y, 183), 'z', S('zinc'), 1.) for x in (-19.8,) for y in (-28, -14, 0, 14, 28)]; [bolt((19.8, y, 183), 'z', S('zinc'), 1.) for y in (-28, -14, 0, 14, 28)]
    [motor((0, s * 23, 192), (0, 0, 1), 10.4, 25, 'blue') for s in (-1, 1)]; lathe((0, 0, 192), [(6, 0), (6, 5), (3, 6), (3, 9)], S('steel'), 'z', 14); tag((20.3, 0, 178), 0, 16, 8)
    lathe((0, 0, 150), [(12.5, 0), (12.5, 21)], S('cast'), 'z', 24); lathe((0, 0, 146), [(16, 0), (16, 3), (13, 4)], S('steel'), 'z', 24); ring((0, 0, 148.5), 'z', 14.4, 8, b=.7)
    for y in (-1, 1): lathe((0, y * 33, 124), [(5, 0), (5, 44), (5.6, 44), (5.6, 47)], S('dark'), 'z', 16); lathe((0, y * 33, 96), [(2.4, 0), (2.4, 30)], S('steel'), 'z', 12); soft(box((0, y * 33, 95), (9, 9, 5), S('cast')), .5); soft(box((0, y * 24, 97), (8, 20, 6), S('cast')), .6); hose([(5, y * 33, 160), (17, y * 34, 156), (24, y * 38, 164), (26, y * 44, 178), (12, y * 36, 184)], 1.3)
    lathe((0, 0, 92.4), [(12.8, 0), (17, 0), (17, 8.8), (12.8, 8.8), (12.8, 0)], S('cast'), 'z', 28); ring((0, 0, 101), 'z', 15, 8, b=.7)   # the bearing the two rods press down with
    C = 21.; w = [(C * cos(a), C * sin(a)) for a in [pi * .24 + i * pi * 1.52 / 18 for i in range(19)]]; w += [(x * (C - 1.1) / C, y * (C - 1.1) / C) for x, y in w[::-1]]; o = beam(w, 24, 56, S('paint')); o.data.transform(Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1))))
    for z in (24, 54): lathe((0, 0, z), [(C, 0), (C + 5, 0), (C + 5, 2), (C, 2)], S('paint'), 'z', 28); ring((0, 0, z + 2), 'z', C + 3, 10, b=.75)
    for y in (-1, 1): strut((0, y * 23, 54), (0, y * 54, 66), sq(6, 6), S(K)); weld([(0, y * 24, 57.4), (0, y * 27, 58.6)]); plate([(12, 95), (12, 66), (52, 58), (52, 92)], y * 25 - .5, y * 25 + .5, S('paint'))
    box((32, 0, 63.4), (42, 50, 1), S('steel'), (0, .16, 0)); box((32, 0, 95.4), (42, 52, 1.2), S('paint'), (0, .06, 0)); mouth(1, 0, K)
    cabinet((-46, 18, 100), pi, 40, 17, 50, 'paint'); [box((-46, 18, z), (20, 44, 3), S('dark')) for z in (98,)]; soft(box((-34, 0, 26), (36, 60, 25), S('blue')), 1.); lathe((-34, 14, 38), [(4, 0), (4, 2.5), (3, 4)], S('black'), 'z', 14); gauge((-15.8, -12, 32)); motor((-38, -10, 47), (0, -1, 0), 7.5, 28, 'blue'); [hose([(-30, y, 38), (-28, y, 58), (-44, y + 4, 84), (-50, y * .8 + 20, 130), (-44, y * .5 + 16, 168), (-16, y * .3 + 6, 176)], 1.4) for y in (4, 10)]
    beacon((50, -44, 170)); stop((57.5, 50, 118)); box((55.6, 50, 118), (3, 12, 12), S(K)); sign((58.9, 0, 163.5), 0, 8, 'mind'); [strut((57.4, y - 1.2 * (1 if y > 0 else -1), 34), (57.4, y - 1.2 * (1 if y > 0 else -1), 58), sq(8, .5), S('hazard'), (1, 0, 0)) for y in (-49, 49)]
def shift_(x): return Matrix.Translation((x * .01, 0, 0))
@piece('Drill', 1024)
def f(): # turns about Z; 28 of its shaft are above the origin, up into the gearbox
    lathe((0, 0, -30), [(8.6, 0), (8.6, 48), (11, 48), (11, 54), (9.6, 55), (9.6, 58)], S('steel'), 'z', 24); lathe((0, 0, -24), [(12, 0), (12, 7)], S('cast'), 'z', 6, .4); V, F, N = [], [], 100
    for i in range(N + 1):
        a = i * .28; z = -30 - i * .84; r = 17 if i < 86 else 17 - (i - 86) * .8
        V += [(4 * cos(a), 4 * sin(a), z + 1.6), (r * cos(a), r * sin(a), z + .5), (r * cos(a), r * sin(a), z - .5), (4 * cos(a), 4 * sin(a), z - 1.6)]
        if i: k = 4 * i; F += [(k - 4, k - 3, k + 1, k), (k - 3, k - 2, k + 2, k + 1), (k - 2, k - 1, k + 3, k + 2)]
    mesh(V, F, S('steel'), 1.2); lathe((0, 0, -112), [(4.4, 0), (4.4, 84)], S('cast'), 'z', 14); lathe((0, 0, -119), [(.6, 0), (7, 8), (4.4, 10)], S('steel'), 'z', 10); [box((9 * cos(a), 9 * sin(a), -115), (9, 2.4, 5), S('steel'), (0, .3, a)) for a in (0, 2 * pi / 3, 4 * pi / 3)]

# ---- the press: four polished columns, a crown with its cylinder, a slide over the bed, its oil at the back
@piece('Press')
def f():
    base(134, 124, 12, 'green'); K = 'green'; box((0, 0, 62 - 1.6), (134, 50, .9), S('rubber')); [lathe((x, -25, 57.4), [(2.4, 0), (2.4, 50)], S('zinc'), 'y', 12) for x in range(-40, 41, 16)]
    soft(box((0, 0, 34), (88, 100, 42), S(K)), 1.6); [plate([(x, 13), (x + 3, 13), (x + 3, 54), (x, 54)], s * 53, s * 50, S(K)) for x in (-40, -14, 11, 37) for s in (-1, 1)]; box((0, 0, 14.6), (100, 108, 3), S(K)); [bolts((0, s * 51.8, 14.6 + 1.5), 'z', 90, 0, 6, 1, r=1.) for s in (-1, 1)]
    for s in (-1, 1): soft(box((0, s * 40, 55.6), (88, 21, 4), S('steel')), .4)
    for x in (-1, 1):
        for y in (-1, 1): lathe((x * 34, y * 42, 54), [(5, 0), (5, 108)], S('steel'), 'z', 20); [lathe((x * 34, y * 42, z), [(8.4, 0), (8.4, 6)], S('cast'), 'z', 6, .4) for z in (57.6, 151, 193)]; lathe((x * 34, y * 42, 199), [(4.8, 0), (4.8, 5), (4.2, 5.6)], S('steel'), 'z', 16)
    soft(box((0, 0, 175), (88, 104, 35), S(K)), 2.4, 2); [soft(box((x, 0, 175), (1.6, 106, 28), S(K)), .3) for x in (-44.4, 44.4)]; [box((s * 45.3, 0, 175), (.6, 84, 17), S('dark')) for s in (-1, 1)]; tag((45.7, 22, 175), 0, 26, 12); sign((45.7, -18, 175), 0, 14, 'mind'); [lathe((s * 24, 0, 192), [(2.6, 0), (2.6, 2)], S('zinc'), 'z', 8) for s in (-1, 1)]
    for s in (-1, 1): tube([Vector((s * 24, 5 * cos(a), 196 + 5 * sin(a))) for a in [2 * pi * i / 14 for i in range(15)]], 1.2, S('zinc'), 6)
    lathe((0, 0, 192), [(20, 0), (20, 3), (15, 3), (15, 17), (17, 17), (17, 20), (6, 21)], S('dark'), 'z', 28); ring((0, 0, 195), 'z', 17.6, 10); lathe((0, 0, 138), [(11, 0), (11, 22)], S('steel'), 'z', 24); lathe((0, 0, 152), [(16, 0), (16, 6)], S('cast'), 'z', 24)
    soft(box((0, 0, 128), (84, 102, 20), S(K)), 1.6); [lathe((x * 34, y * 42, 116), [(8.6, 0), (8.6, 24)], S('cast'), 'z', 18) for x in (-1, 1) for y in (-1, 1)]; soft(box((0, 0, 114), (62, 62, 8), S('steel')), .5); soft(box((0, 0, 106), (44, 46, 8), S('steel')), .8); [bolts((0, 0, 118), 'z', 56, 54, 2, 2, r=1.4)]
    mouth(-1, 0, K, 31); mouth(1, 0, K, 31)
    # at the back: tank, pump, valves
    soft(box((-2, 56, 30), (72, 15, 32), S('blue')), 1.); gauge((20, 63.4, 36), pi / 2, 4); lathe((-22, 57, 46), [(3.4, 0), (3.4, 3)], S('black'), 'z', 12); motor((16, 57, 54), (-1, 0, 0), 7, 28, 'blue'); soft(box((-26, 57, 58), (20, 13, 14), S('alu')), .5); [lathe((-32 + i * 6, 57, 65), [(2, 0), (2, 7), (1.4, 8)], S('dark'), 'z', 10) for i in range(3)]
    for i, (x, z) in enumerate(((-32, 212), (-24, 206))): hose([(x, 63.5, 58), (x - 3, 68, 76), (x - 2, 66, 130), (x, 62, 190), (-14 + i * 6, 40, 214 + i * 3), (-6 + i * 6, 14, 206 + i * 2)], 1.6)
    # in front, beside the post of the plug: the controls
    cabinet((28, -57, 14), -pi / 2, 34, 11, 45, 'paint', True, False); stop((46, -51, 108), -pi / 2); soft(box((0, 0, 62.6), (46, 46, 2.6), S('steel')), .5); [lathe((x * 20, y * 20, 63.6), [(1.6, 0), (1.6, 9), (1., 10)], S('zinc'), 'z', 12) for x in (-1, 1) for y in (-1, 1)]; soft(box((0, 0, 64.8), (34, 38, 1.4), S('bright')), .4); [soft(box((x, 0, 65.8), (3.4, 32, 1.6), S('bright')), .7, 2) for x in (-11, -3.7, 3.7, 11)]; tower_light((-38, -46, 192)); [soft(box((x, s * 49, 93), (3.4, 4, 50), S('yellow')), .4) for x in (-46, 46) for s in (-1, 1)]; [box((x, s * 46.8, 93), (1.6, .4, 44), S('ink')) for x in (-46, 46) for s in (-1, 1)]; [box((s * 44.2, 0, 27), (.7, 98, 7), S('hazard')) for s in (-1, 1)]

# ---- the furnace: a steel shell lined with brick, a lid on an arm with three electrodes, cables cooled by water, its transformer at the back
@piece('Smelter')
def f():
    base(132, 188, 12, 'hot'); K = 'hot'; box((0, 0, 13.4), (120, 176, 1), S('dark'))
    for s in (-1, 1): plate([(-34, 14), (34, 14), (26, 36), (-26, 36)], s * 46, s * 43, S('dark')); [plate([(x - 1, 14), (x + 1, 14), (x + 1, 34), (x - 1, 34)], s * 52, s * 46, S('dark')) for x in (-20, 0, 20)]
    lathe((0, 0, 18), [(30, 0), (44, 7), (49, 16), (49, 82), (46, 82), (46, 74)], S(K), 'z', 44); lathe((0, 0, 92), [(46, 0), (46, 8.4), (37, 8.4), (37, 0)], S('brick'), 'z', 44)
    for z in (40, 68, 98): lathe((0, 0, z), [(49, 0), (52.4, 0), (52.4, 2), (49, 2)], S(K), 'z', 44)
    for i in range(16):
        a = 2 * pi * (i + .5) / 16
        if abs(sin(a)) > .62 : o = box((50.6, 0, 84), (3.2, 1.4, 28), S(K)); o.data.transform(Matrix.Rotation(a, 4, 'Z')); o = box((50.6, 0, 55), (3.2, 1.4, 25), S(K)); o.data.transform(Matrix.Rotation(a, 4, 'Z'))
    ring((0, 0, 100), 'z', 50.8, 24, b=.7); lathe((0, 0, 100.2), [(41, 0), (41, 7.6)], lit('Heat'), 'z', 44); [soft(box((44.6 * cos(a), 44.6 * sin(a), 104), (6, 9, 8), S('brick'), (0, 0, a)), .4) for a in [2 * pi * (i + .5) / 6 for i in range(6)]]
    lathe((0, 0, 107.6), [(50, 0), (51, .6), (51, 6), (46, 9), (30, 14), (23, 15), (23, 18), (0.5, 18)], S('hot'), 'z', 44); [o.data.transform(Matrix.Rotation(2 * pi * i / 12, 4, 'Z')) for i, o in enumerate([box((38, 0, 118.4), (22, 1.4, 4), S('hot'), (0, .27, 0)) for _ in range(12)])]
    lathe((0, 0, 125), [(24, 0), (24, 2.4), (22, 2.4)], S('dark'), 'z', 32)
    for k in range(3):
        a = k * 2 * pi / 3 + .5; x, y = 13 * cos(a), 13 * sin(a); lathe((x, y, 122), [(5.2, 0), (5.2, 65), (4.6, 66)], S('coal'), 'z', 18); lathe((x, y, 126.6), [(7.4, 0), (7.4, 3)], S('cast'), 'z', 18)
        lathe((x, y, 160), [(7, 0), (7, 9)], S('copper'), 'z', 18); box((x - 7, y - 0, 164.5), (8, 9, 7), S('copper')); [bolt((x - 11, y + q, 164.5), 'x', S('zinc'), .9, -1) for q in (-2.6, 2.6)]
        strut((x - 10, y, 164.5), (-46, -34 - k * 9 + 9, 164.5), sq(5, 5), S('dark'));
        for q in (-2.4, 2.4): hose([(x - 8, y + q, 169), (x - 22, y - 8 + q, 182 + 2 * k), (-44, -34 - k * 8 + q, 183), (-52, -56 - k * 9 + q, 172), (-50, -62 - k * 9 + q, 158)], 1.9, 'copper', 8)
    lathe((-48, -34, 14), [(7, 0), (7, 130), (5, 130), (5, 154)], S('dark'), 'z', 18); lathe((-48, -34, 141), [(9, 0), (9, 5)], S('cast'), 'z', 18); soft(box((-48, -34, 164.5), (13, 30, 11), S('dark')), .8); box((-48, -34, 15), (24, 24, 2), S('dark')); ring((-48, -34, 16), 'z', 9.4, 6, b=1.)
    # the transformer, up on a stand: the belt on this side runs in under it, and the furnace is seen past it
    soft(box((-44, -72, 122.5), (38, 38, 53), S('paint')), 1.2); [box((-44 + 20.4, -72 + y, 111), (3, 1.2, 27), S('paint')) for y in (-14, -8, -2, 4, 10, 16)]; [box((-44 + x, -92.6, 118), (1.2, 3.4, 40), S('paint')) for x in range(-15, 16, 6)]; box((-44, -72, 150.4), (42, 42, 2), S('paint'))
    soft(box((-44, -90, 91), (37, 5, 5), S('dark')), .4)
    for x in (-45, -27): soft(box((x, -62.5, 93.4), (5, 60, 5), S('dark')), .4); soft(box((x, -90, 52.6), (5, 5, 77), S('dark')), .4); box((x, -89, 15), (10, 9, 1.6), S('dark')); [bolt((x + e * 3.8, -86, 15.8), 'z', S('zinc'), .8) for e in (-1, 1)]; strut((x, -90, 78), (x, -76, 92), sq(3), S('dark'))
    soft(box((-44, -34, 93.4), (35, 5, 5), S('dark')), .4); lathe((-48, -34, 88), [(7, 0), (9.4, 0), (9.4, 11), (7, 11)], S('cast'), 'z', 18); soft(box((-36, -90, 34), (14, 3, 4), S('dark')), .4)
    for k in range(3): lathe((-50 , -62 - k * 9, 151), [(3.4, 0), (3.6, 1), (2.4, 1.6), (3.4, 2.6), (2.4, 3.2), (3.2, 4.2), (1.4, 5), (1.4, 8)], S('red'), 'z', 14)
    sign((-23.0, -80, 134), 0, 13); tag((-24.4, -62, 135), 0, 12, 8)
    # the tap: a trough of brick with the metal running, a hood over the belt
    for s in (-1, 1): soft(box((53, s * 9.4, 68.4), (24, 4.4, 9), S('brick')), .6); box((53, s * 12, 68), (24, .8, 11), S('hot'))
    box((53, 0, 63.6), (24, 15, 2.4), S('brick')); box((53, 0, 66.6), (25, 14.6, 1.6), lit('Molten')); mouth(1, 0, K); mouth(-1, 0, 'blue2')
    box((-46, 0, 61), (30, 50, 1), S('rubber'))
    q = len(parts); soft(box((50.4, 0, 74), (4, 27, 25), S('cast')), 1.); box((52.2, 0, 74), (.8, 16, 14), lit('Coals')); [soft(box((53, e * 9.8, 74), (3, 3.4, 21), S('brick')), .4) for e in (-1, 1)]; [soft(box((53, 0, 74 + e * 8.8), (3, 23, 3.4), S('brick')), .4) for e in (-1, 1)]; [box((54.4, y, 74), (1, 1, 15), S('cast')) for y in (-4, 0, 4)]; soft(box((56, 24, 74), (2, 20, 24), S('cast'), (0, 0, -.5)), .7); lathe((52.6, 14.6, 64), [(1.4, 0), (1.4, 20)], S('steel'), 'z', 10); set_down(q, (0, 0, 0), 1.02)   # a door left open: one sees that it burns
    for y in (-64, 64): # two more ways in
        for s in (-1, 1): box((-58, y + s * 31, 68), (20, 1.2, 16), S('blue2')); strut((-58, y + s * 29, 14), (-58, y + s * 29, 60), sq(5), S('dark'))
        lathe((-65, y - 29, 59.4), [(.8, 0), (.8, 1), (2.2, 1), (2.2, 57), (.8, 57), (.8, 58)], S('zinc'), 'y', 12); box((-57, y, 60.4), (18, 58, 1), S('steel')); e = 1 if y > 0 else -1; T_ = [(-49, 32), (-49, 88), (-17, 44), (-33, 32)]; mesh([(u, v * e, h) for h in (59.6, 60.8) for u, v in T_], [(0, 1, 2, 3), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], S('steel'))
        for (ax, ay), (bx, by) in (((-49, 33), (-35.4, 33)), ((-49, 87), (-18.6, 45.4)), ((-48.4, 95.6), (-48.4, 86.4))): d = Vector((bx - ax, (by - ay) * e, 0)); box(((ax + bx) / 2, (ay + by) / 2 * e, 68), (d.length, 1.2, 16), S('blue2'), (0, 0, math.atan2(d.y, d.x)))
        for w, h, t, m in ((29, 21, 3, 'cast'), (24, 16, 3.6, 'rubber')): o = soft(box((49.4, 0, 69.4), (t, w, h), S(m)), .4); o.data.transform(Matrix.Rotation(e * 2.13, 4, 'Z'))   # the door it goes in by
    cabinet((22, 78, 16), pi / 2, 44, 20, 78, 'paint', True); soft(box((22, 78, 15), (46, 22, 3), S('dark')), .3); hose([(6, 68, 40), (5, 62, 40), (-1, 57, 46), (-4, 54, 51), (-4.4, 50, 52)], 1.8); hose([(38, 68, 84), (40, 60, 100), (30, 50, 104)], 1.2); stop((43.8, 80, 78)); box((45, 84, 78), (3, 9, 9), S('yellow'))
    [pipe([(56 - i * 8, 89, 10), (56 - i * 8, 60, 10), (56 - i * 8, 60, 34 + i * 6), (33 - i * 8, 33 - i * 6, 34 + i * 6)], 2, 'blue' if i else 'red', 5, 10, False) for i in range(2)]; [box((x, s * 90.6, 7), (40, .6, 7), S('hazard')) for x in (-40, 40) for s in (-1, 1)]

# ---- the cell: two arms over the line, in a frame with its lights
def arm(at, yaw, reach=0.):
    q = len(parts); Y = 'sign2'; lathe((0, 0, 0), [(16, 0), (16, 2), (12, 3), (12, 9)], S('dark'), 'z', 24); ring((0, 0, 2), 'z', 14, 8, b=.8); lathe((0, 0, 9), [(11.6, 0), (12.4, 1), (12.4, 11), (10, 14)], S(Y), 'z', 24)
    soft(box((0, 0, 28), (15, 20, 14), S(Y)), 2, 2); lathe((0, -12, 33), [(8.6, 0), (9.6, .8), (9.6, 23.2), (8.6, 24)], S(Y), 'y', 22); [lathe((0, s * 12, 33), [(6, 0), (6, 1.6 * s), (4, 2.2 * s)], S('dark'), 'y', 18) for s in (-1, 1)]; [ring((0, s * 13.4, 33), 'y', 4.7, 6, b=.5, s=s) for s in (-1, 1)]
    a, b = Vector((0, 0, 33)), Vector((-9, 0, 72)); strut(a, b, [(-5, -7), (5, -7), (6, -4), (6, 4), (5, 7), (-5, 7), (-6, 4), (-6, -4)], S(Y), (1, 0, 0)); lathe((-9, -9.6, 72), [(7, 0), (8, .8), (8, 18.4), (7, 19.2)], S(Y), 'y', 20); [lathe((-9, s * 9.6, 72), [(5, 0), (5, 1.4 * s), (3, 2 * s)], S('dark'), 'y', 16) for s in (-1, 1)]
    motor((-9 - 6, 0, 78), (-.9, 0, .4), 4.6, 14, 'dark'); c = Vector((30, 0, 62)); d = (c - b); strut(b + d * .1, b + d * .52, [(-5, -5), (5, -5), (5.4, 0), (5, 5), (-5, 5), (-5.4, 0)], S(Y)); tube([b + d * .5, c - d * .06], 4, S(Y), 16); tube([b + d * .60, b + d * .64], 4.6, S('dark'), 16)
    lathe((30, -5, 62), [(4.6, 0), (4.6, 10)], S('dark'), 'y', 16); lathe((30, 0, 50), [(4.4, 0), (4.4, 2), (3.4, 2), (3.4, 9)], S('steel'), 'z', 16); soft(box((30, 0, 48.6), (9, 20, 3), S('alu')), .4); [soft(box((30, s * 7.9, 42), (3.4, 2, 11), S('alu')), .4) for s in (-1, 1)]; [box((30, s * 6.5, 38.4), (3.4, .8, 4), S('rubber')) for s in (-1, 1)]
    hose([(-7, 5, 15), (-14, 7.6, 18), (-16, 8, 32), (-17, 7.4, 54), (-15, 6.4, 80), (0, 6.6, 78), (14, 6.6, 69.6), (24, 6.8, 66.4), (30, 7.8, 60), (30, 7.8, 50)], 1.4, 'black', 10, False); [lathe(p, [(2.4, 0), (2.4, 1.6)], S('black'), 'z', 8) for p in ((-15.8, 7.9, 34), (-17, 7.4, 56), (30, 7.8, 50))]; box((22.2, 4.8, 65.6), (2.6, 6, 3), S('dark')); tube([b + d * .78, b + d * .82], 4.6, S('dark'), 16); lathe((-12.2, 6.9, 17), [(2.4, 0), (2.4, 1.6)], S('black'), 'x', 8)   # from the turret up the arm to the gripper, clipped on the way
    soft(box((-9, 0, 81), (9, 9, 4), S('dark')), .5); lathe((-9, 0, 83), [(2.7, 0), (2.7, 1.6), (2.1, 3)], S('zinc'), 'z', 10); set_down(q, at, yaw)   # the block is where the hose from the roof goes in
# the same arm in four parts for the game to move: each is made about its own joint, looks along +X and hangs in the one before it
# turret about Z at the arm's foot; upper arm about Y at (0, 0, 33) of the turret; forearm about Y at (-9, 0, 39) of the upper arm; hand about Y at (39, 0, -10) of the forearm
@piece('AsmTurret', 1024)
def f():
    Y = 'sign2'; lathe((0, 0, 9), [(11.6, 0), (12.4, 1), (12.4, 11), (10, 14)], S(Y), 'z', 24); soft(box((0, 0, 26), (15, 20, 10), S(Y)), 2, 2); [soft(plate([(-8.6, 22), (8.6, 22), (8.6, 33), (6, 39.4), (0, 41.6), (-6, 39.4), (-8.6, 33)], s * 10.6 - 1.4, s * 10.6 + 1.4, S(Y)), .5) for s in (-1, 1)]
    [lathe((0, s * 12, 33), [(6, 0), (6, 1.6 * s), (4, 2.2 * s)], S('dark'), 'y', 18) for s in (-1, 1)]; [ring((0, s * 13.4, 33), 'y', 4.7, 6, b=.5, s=s) for s in (-1, 1)]; motor((-13, 0, 26), (-1, 0, 0), 4.6, 12, 'dark'); hose([(-6, 8, 13), (-13, 10, 14), (-13, 10.6, 24), (-8, 10.4, 29)], 1.3, 'black', 8)
@piece('AsmUpper', 1024)
def f():
    Y = 'sign2'; lathe((0, -9, 0), [(7.4, 0), (8.2, .8), (8.2, 17.2), (7.4, 18)], S(Y), 'y', 22); a, b = Vector((0, 0, 0)), Vector((-9, 0, 39)); d = (b - a).normalized()
    strut(a, b - d * 6, [(-5, -7), (5, -7), (6, -4), (6, 4), (5, 7), (-5, 7), (-6, 4), (-6, -4)], S(Y), (1, 0, 0)); [soft(box((-9, s * 7.4, 39), (13, 2.4, 13), S(Y), (0, 0, 0)), 1.6) for s in (-1, 1)]; [soft(box(tuple(b - d * 8.4 + Vector((0, s * 6.4, 0))), (12, 4.4, 6), S(Y)), .6) for s in (-1, 1)]
    [lathe((-9, s * 8.6, 39), [(5, 0), (5, 1.4 * s), (3, 2 * s)], S('dark'), 'y', 16) for s in (-1, 1)]; [ring((-9, s * 10, 39), 'y', 3.9, 6, b=.45, s=s) for s in (-1, 1)]; o = Vector((0, 7.2, 0)); hose([tuple(a.lerp(b, .2) + o), tuple(a.lerp(b, .24) + o * 1.5 + Vector((-2, 0, 0))), tuple(a.lerp(b, .62) + o * 1.5 + Vector((-2, 0, 0))), tuple(a.lerp(b, .68) + o)], 1.2, 'black', 8); tag((-4.4 + 5.6, 0, 22), 0, 6, 4)
@piece('AsmFore', 1024)
def f():
    Y = 'sign2'; lathe((0, -6, 0), [(6, 0), (6.8, .8), (6.8, 11.2), (6, 12)], S(Y), 'y', 20); c = Vector((39, 0, -10)); strut(c * .02, c * .52, [(-5, -5), (5, -5), (5.4, 0), (5, 5), (-5, 5), (-5.4, 0)], S(Y)); tube([c * .5, c * .88], 4, S(Y), 16); [tube([c * t, c * (t + .04)], 4.7, S('dark'), 16) for t in (.60, .78)]
    motor((-5, 0, 6), (-.9, 0, .4), 4.6, 13, 'dark'); [soft(box((39, s * 4.4, -10), (9, 1.8, 9), S(Y)), .8) for s in (-1, 1)]; soft(box((34.6, 0, -8.9), (4, 10.4, 7), S(Y), (0, .25, 0)), .5); [lathe((39, s * 5.2, -10), [(3.4, 0), (3.4, 1.2 * s), (2, 1.8 * s)], S('dark'), 'y', 16) for s in (-1, 1)]; hose([(3, 5.4, 4), (9, 7.2, 5), (24, 7, 1.2), (31, 5.2, -4)], 1.2, 'black', 8)
@piece('AsmHand', 1024)
def f():
    lathe((0, -3.3, 0), [(4.4, 0), (4.4, 6.6)], S('dark'), 'y', 16); lathe((0, 0, -12), [(4.4, 0), (4.4, 2), (3.4, 2), (3.4, 10)], S('steel'), 'z', 16); soft(box((0, 0, -13.4), (9, 20, 3), S('alu')), .4); [soft(box((0, s * 7.9, -20), (3.4, 2, 11), S('alu')), .4) for s in (-1, 1)]; [box((0, s * 6.5, -23.6), (3.4, .8, 4), S('rubber')) for s in (-1, 1)]; hose([(2.6, 2.6, -4), (6.4, 5, -5), (6, 7, -9), (2.6, 7.4, -12.4)], 1., 'black', 8)
def cell(arms): # arms: the robots as one still model with the cell; without them the game sets its own on their feet at (26, 60, 60.8) and (-26, -60, 60.8)
    base(134, 200, 12, 'paint'); K = 'paint'; box((0, 0, 61.4), (134, 50, 1), S('rubber'))
    for s in (-1, 1): # two tables with the line between them, drawers and doors under them
        soft(box((0, s * 58, 36), (112, 62, 44), S(K)), .8); soft(box((0, s * 59, 59.4), (120, 66, 3), S('alu')), .4); [box((0, s * (31 + i * 9), 61), (118, 1.5, .5), S('ink')) for i in range(7)]
        q = len(parts); [(soft(box((.6, y, 0), (1.2, 34, 38), S(K)), .4), box((1.6, y + 11, 6), (1.2, 7, 2), S('black')), [lathe((.6, y - 16.6, z), [(.8, 0), (.8, 4)], S('zinc'), 'z', 8) for z in (-14, 10)]) for y in (-37, 0, 37)]; slats((1.2, 0, -8), 0, 22, 12); tag((1.2, -37, 10), 0, 10, 6); sign((1.2, 34, 9), 0, 9); set_down(q, (0, s * 89, 36), s * pi / 2)
        for x in (-1, 1): strut((x * 60, s * 92, 13), (x * 60, s * 92, 186), sq(7), S('blue2'), (1, 0, 0)); box((x * 60, s * 92, 14), (13, 13, 1.4), S('blue2')); strut((x * 60, s * 74, 180), (x * 60, s * 92, 162), sq(4), S('blue2'), (1, 0, 0)); [box((x * 63.7, s * 92, z), (.4, 5, 40), S('hazard')) for z in (36,)]
        strut((-56.5, s * 92, 183), (56.5, s * 92, 183), sq(7), S('blue2')); box((s * 60, 0, 183), (7, 177, 7), S('blue2'))
        soft(box((0, s * 32, 180), (92, 13, 5), S('white')), .8); box((0, s * 32, 177.3), (86, 9, .5), light('GX_Tube', (.95, .97, 1.), 6.)); [lathe((x, s * 32, 182), [(.5, 0), (.5, 5)], S('zinc'), 'z', 6) for x in (-36, 36)]
        arm((s * 26, s * 60, 60.8), -s * pi / 2) if arms else (lathe((s * 26, s * 60, 60.8), [(16, 0), (16, 2), (12, 3), (12, 9)], S('dark'), 'z', 24), ring((s * 26, s * 60, 62.8), 'z', 14, 8, b=.8)); soft(box((-s * 34, s * 50, 66), (30, 22, 10), S('blue')), .5); box((-s * 34, s * 50, 71.1), (27, 19, .3), S('ink')); [lathe((-s * 34 + i * 6 - 12, s * 50 + j * 6 - 6, 70), [(1.8, 0), (1.8, 2.6)], S(('steel', 'copper', 'zinc')[(i + j) % 3]), 'z', 8) for i in range(5) for j in range(3)]
        [soft(box((x, s * 27.4, 66), (3, 1.2, 9), S('zinc')), .2) for x in (-30, 30)]; box((0, s * 26.6, 69), (100, 1, 3), S('steel'))
    # what is being put together: a motor on its pallet, open at one end, a wheel in one hand and the lid in the other
    soft(box((0, 0, 63.4), (44, 34, 2.6), S('yellow')), .4); [soft(box((x, y, 65.6), (5, 5, 3), S('black')), .5) for x in (-15, 13) for y in (-9, 9)]; motor((12, 0, 77), (-1, 0, 0), 9.4, 25, 'blue'); lathe((-21, 0, 77), [(2, 0), (2, 9)], S('steel'), 'x', 12); lathe((-17, 0, 77), [(8.8, 0), (8.8, 2)], S('copper'), 'x', 24); box((8, 0, 66), (24, 13, 3), S('dark'))
    for s in (-1, 1): p_ = (s * 26, s * 30); lathe((p_[0], p_[1], 99.2), [(1.6, -1.4), (6.2, -1.4), (6.2, 1.4), (1.6, 1.4)], S('steel' if s > 0 else 'copper'), 'z', 22) if arms else None
    for x in (-24, 24): strut((x, -88, 185), (x, 88, 185), channel(9, 4), S('zinc')); [hose([(x, s * 60, 184), (x + s, s * 62, 172), (s * 26, s * 67.6, 160), (s * 26, s * 69, 145)], 1.5, ends=False) for s in (((-1,) if x < 0 else (1,)) if arms else ())]
    mouth(1, 0, 'blue2'); mouth(-1, 0, 'blue2')
    for y in (-64, 64): [box((-61, y + s * 31, 69), (15, 1.2, 15), S('yellow')) for s in (-1, 1)]; box((-61, y, 77.4), (15, 63, 1.2), S('yellow')); lathe((-66, y - 29, 59.6), [(.8, 0), (.8, 1), (2.1, 1), (2.1, 57), (.8, 57), (.8, 58)], S('zinc'), 'y', 12)
    q = len(parts); soft(box((0, 0, 0), (7, 34, 26), S('dark')), 1.); box((3.6, 1, 3), (.3, 28, 15), panel(3)); [lathe((3.5, -12 + i * 5, -9), [(1.5, 0), (1.5, .8), (1., 1.4)], S(('green', 'red', 'yellow', 'zinc', 'zinc')[i]), 'x', 10) for i in range(5)]; set_down(q, (34, 99, 118), pi / 2); strut((34, 94, 118), (60, 92, 118), sq(4), S('dark')); stop((63.6, 92, 104)); tower_light((60, 92, 186.5))

@piece('Assembler')
def f(): cell(True)
@piece('AssemblerCell')
def f(): cell(False)

# ---- where belts meet: a table of rollers in a frame like the belt's own, and what sends the goods their way
def table(mat, ways, turn_=False):
    K = 'paint'
    for x in (-1, 1):
        for y in (-1, 1): strut((x * 55, y * 55, 2), (x * 55, y * 55, 72), sq(6), S(K), (1, 0, 0)); lathe((x * 55, y * 55, 0), [(6, 0), (6, .9), (2, 2.4), (2, 4)], S('black'), 'z', 14); soft(box((x * 55, y * 55, 73), (9, 9, 2), S(mat)), .4)
    for s in (-1, 1): strut((-52, s * 57, 53), (52, s * 57, 53), [(-s * a, b) for a, b in channel(6, 14)][::-s], S(K)); strut((s * 57, -52, 53), (s * 57, 52, 53), [(s * a, b) for a, b in channel(6, 14)][::s], S(K)); strut((-52, s * 55, 16), (52, s * 55, 16), sq(5), S(K)); strut((s * 55, -52, 16), (s * 55, 52, 16), sq(5), S(K))
    for i, x in enumerate((-50, -40, -13.3, 13.3, 40, 50) if turn_ else range(-50, 51, 10)): lathe((x, -54, 57.6), [(1, 0), (1, 1), (3.9, 1), (3.9, 107), (1, 107), (1, 108)], S('zinc'), 'y', 14); [bolt((x, s * 60, 57.6), 'y', S('zinc'), .8, s) for s in (-1, 1)] if i % 2 else None
    if turn_: swivels()
    box((0, 0, 51), (108, 108, .8), S('dark'))
    for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        q = len(parts); lathe((63, -25, 57.6), [(.8, 0), (.8, 1), (4, 1), (4, 49), (.8, 49), (.8, 50)], S('rubber'), 'y', 14)
        for s in (-1, 1): soft(box((62, s * 27, 58), (13, 1.4, 13), S(K)), .3); soft(box((56.6, s * 41, 70), (1.4, 25, 13), S(mat)), .3); [bolt((57.3, s * k, 70), 'x', S('zinc'), .8) for k in (32, 50)]; box((57.5, s * 41, 75.2), (.5, 24.6, 2.4), S('hazard')) if (x, y) in ways else None
        tip = beam([(-6, -4), (6, -4), (0, 5)], 0, .4, S('sign' if (x, y) in ways else 'ink')); tip.data.transform(Matrix.Translation((.605, 0, .515)) @ Matrix.Rotation(0 if (x, y) in ways else pi, 4, 'X')); set_down(q, (0, 0, 0), math.atan2(y, x))
    motor((-34, 28, 34), (0, -1, 0), 8, 30, 'blue'); soft(box((-34, 22, 34), (17, 14, 17), S('cast')), 1.4); box((-34, 14, 44.6), (22, 60, 1.4), S(K)); hose([(-29, 6, 34), (-18, 12, 36), (-6, 34, 38), (8, 48, 28), (20, 51, 22)], 1.2, ends=False); cabinet((30, 44, 18), pi / 2, 26, 10, 28, 'paint', vent=False)
def swivels(): # rows of small wheels between the rollers, level with them; each pair sits on a disc that turns, so what lies on them is sent on, left or right
    for x in (-26.6, 0, 26.6):
        box((x, 0, 54.6), (18, 106, 1), S('dark')); [box((x + s * 8.8, 0, 57.6), (1, 106, 5.4), S('yellow')) for s in (-1, 1)]
        for y in (-45, -30, -15, 0, 15, 30, 45):
            if x and abs(y) > 40: continue   # the guides at the corners stand there
            q = len(parts); lathe((0, 0, 55.1), [(7.2, 0), (7.2, 1.6), (6.6, 2.2)], S('cast'), 'z', 22)
            for s in (-1, 1): lathe((0, s * 3.3 - 1.5, 57.3), [(3.2, 0), (4.1, .3), (4.3, .8), (4.3, 2.2), (4.1, 2.7), (3.2, 3)], S('rubber'), 'y', 18); lathe((0, s * 3.3 - 1.7, 57.3), [(1.9, 0), (1.9, 3.4)], S('zinc'), 'y', 12)
            lathe((0, -6, 57.3), [(.7, 0), (.7, 12)], S('steel'), 'y', 8); [soft(box((0, s * 6, 57.2), (3.4, .9, 3.6), S('cast')), .3) for s in (-1, 1)]; set_down(q, (x, y, 0), max(-1, min(1, y / 15)) * .6)
def fence(pts, h=9): # a strip of steel with a slippery lip, bent round
    p = [Vector((*q, 63)) for q in pts]; e = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]; o = []
    for i in range(1, len(e) - 2): a, b, c, d = e[i - 1:i + 3]; o += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in [k / 4 for k in range(4)]]
    o.append(p[-1]); V, F = [], []
    for i, q in enumerate(o): w = (o[min(i + 1, len(o) - 1)] - o[max(i - 1, 0)]).normalized(); n = Vector((-w.y, w.x, 0)); V += [q + n * a + Vector((0, 0, b)) for a, b in ((-.5, 0), (.5, 0), (.5, h), (-.5, h))]
    F = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(len(o) - 1) for j in range(4)] + [(0, 1, 2, 3), tuple(range(len(V) - 4, len(V)))]; mesh(V, F, S('zinc'), .8); tube([q + Vector((0, 0, h)) for q in o], .9, S('strip'), 6)
def corners(): [fence([(x * 60, s * 24), (x * 42, s * 25.5), (x * 29, s * 37), (x * 25, s * 60)]) for x in (-1, 1) for s in (-1, 1)]
def bridge(x, mat, z=112): # a yoke across the line
    for s in (-1, 1): strut((x, s * 58, 60), (x, s * 58, z), sq(6), S(mat), (1, 0, 0)); soft(box((x, s * 58, 62), (10, 5, 12), S(mat)), .3); [bolt((x + q, s * 60.6, 62), 'y', S('zinc'), .8, s) for q in (-3, 3)]
    soft(box((x, 0, z + 1), (10, 122, 8), S(mat)), .6)
@piece('Splitter')
def f(): table('blue', ((1, 0), (0, 1), (0, -1)), True); corners()
@piece('Merger')
def f(): table('green', ((1, 0),)); corners(); bridge(30, 'green'); [box((30, y, 92), (.6, 13, 34), S('rubber'), (0, random.uniform(-.1, .03), 0)) for y in (-27.2, -13.6, 0, 13.6, 27.2)]; beacon((30, 0, 117), 3.4); sign((35.1, 34, 113), 0, 7, 'mind')
@piece('Sorter')
def f(): # a camera and a scanner look at what passes under them
    table('blue2', ((1, 0), (0, 1), (0, -1)), True); corners(); bridge(-24, 'blue2', 108); soft(box((-22, 0, 118), (24, 34, 16), S('dark')), 1.6); lathe((-22, 0, 103), [(6, 0), (6, 3), (5, 3), (5, 8)], S('black'), 'z', 20); lathe((-22, 0, 102.6), [(4.6, 0), (4.6, .5)], screen(), 'z', 18)
    box((-9.8, 0, 119), (.4, 22, 9), panel(1)); [soft(box((-24, s * 26, 101), (8, 20, 5), S('alu')), .5) for s in (-1, 1)]; [box((-24, s * 26, 98.3), (4, 17, .5), light('GX_Tube', (.95, .97, 1.), 6.)) for s in (-1, 1)]; hose([(-32, 10, 120), (-40, 26, 122), (-34, 48, 118), (-29, 60, 100), (-28, 62, 70), (4, 60, 46)], 1.3, ends=False); tag((-18.9, 40, 109), 0, 9, 5); beacon((-24, 48, 113), 2.4)

def lattice(z0, z1): [strut((x * 35, y * 37, z0), (x * 35, y * 37, z1), [(a * y, -b * x) for a, b in angle(7, .8)][::-x * y], S('blue2'), (1, 0, 0)) for x in (-1, 1) for y in (-1, 1)]
@piece('LiftSeg', 1024)
def f(): # a metre of the tower a belt climbs in: angle steel, crossed flats, and on either side a belt with soft ribs. The two hold what stands between them and take it up. Open along X, where the belts come in; the same at both ends, so that one goes on another
    lattice(0, 100); [bolt((x * 31, y * 37.4, z), 'y', S('zinc2'), .8, y) for x in (-1, 1) for y in (-1, 1) for z in (3, 48, 53, 97)]
    for s in (-1, 1):
        for z in (3, 50, 97): box((0, s * 36.7, z), (68, .8, 5), S('yellow' if z == 50 else 'blue2'))
        for z, k in ((3, 1), (50, -1)): strut((-31 * k, s * 36, z + 1), (31 * k, s * 36, z + 46), sq(.7, 4), S('blue2'))
        box((0, s * 28, 50), (36, 1, 100), S('zinc2')); box((0, s * 26.9, 50), (30, 1.2, 100), S('rubber')); box((0, s * 32.4, 50), (30, 1.2, 100), S('rubber')) # up inside, down behind
        [(soft(box((0, s * 25.1, 5 + i * 10), (28, 2.8, 3.4), S('rubber')), .9), soft(box((0, s * 34, 5 + i * 10), (28, 2.2, 3.4), S('rubber')), .7)) for i in range(10)]; [box((x, s * 26.6, 50), (1.8, 2.4, 100), S('strip')) for x in (-17, 17)]
        for z in (25, 75):
            lathe((-20, s * 30.2, z), [(1.5, 0), (1.5, 40)], S('zinc'), 'x', 12); [(soft(box((x, s * 30.4, z), (3, 7, 7), S('cast')), .5), strut((x, s * 31, z), (x * 1.55, s * 36, z), sq(1, 5), S('blue2'))) for x in (-21, 21)]
@piece('LiftFoot', 1024)
def f(): # goes under the lowest metre, from -30 to 0: a plate on the ground, the wheels the belts turn round, a guard
    lattice(-29, 0); box((0, 0, -29.4), (92, 94, 1.2), S('dark')); [(box((x * 39, y * 41, -28.4), (12, 10, 1), S('blue2')), bolt((x * 42, y * 43, -28), 'z', S('zinc'), 1.5)) for x in (-1, 1) for y in (-1, 1)]
    for s in (-1, 1):
        lathe((-15.5, s * 29.7, -9), [(2.6, 0), (2.6, 31)], S('zinc'), 'x', 20); lathe((-15, s * 29.7, -9), [(3.4, 0), (3.4, 30)], S('rubber'), 'x', 24); [box((0, s * y, -4.5), (30, 1.2, 9), S('rubber')) for y in (26.9, 32.4)]; lathe((-33, s * 29.7, -9), [(1.5, 0), (1.5, 66)], S('steel'), 'x', 14)
        for x in (-33, 33): soft(box((x * .98, s * 29.7, -9), (6, 12, 12), S('cast')), 1.); [bolt((x * .98 + (3 if x > 0 else -3), s * 29.7 + k, -9 + m), 'x', S('zinc'), .8, 1 if x > 0 else -1) for k in (-4, 4) for m in (-4, 4)]; strut((x * .98, s * 29.7, -28), (x * .98, s * 29.7, -14), sq(5), S('blue2'), (1, 0, 0))
        box((0, s * 38.4, -14), (69, .8, 24), S('panel')); box((0, s * 39, -4), (69, .5, 3.6), S('hazard')); slats((-18 * s, s * 38.8, -17), s * pi / 2, 24, 12, 5, 'dark'); [bolt((x, s * 38.8, z), 'y', S('zinc'), .8, s) for x in (-31, 31) for z in (-23, -9)]
        box((s * 36.4, 0, -19), (.8, 71, 15), S('panel')); box((s * 37, 0, -13.4), (.5, 71, 3.6), S('hazard'))
    sign((16, -38.9, -16), -pi / 2, 13, 'mind')
@piece('LiftHead', 1024)
def f(): # stands on the highest metre, from 0 up: the wheels that pull, a gearbox and motor to each, a small roof
    lattice(0, 52); [box((0, s * 36.7, z), (68, .8, 5), S(m)) for s in (-1, 1) for z, m in ((3, 'blue2'), (49, 'yellow'))]; [box((s * 34.6, 0, 49), (.8, 72, 5), S('yellow')) for s in (-1, 1)]
    for s in (-1, 1):
        lathe((-16, s * 29.7, 14), [(2.4, 0), (2.4, 32)], S('zinc'), 'x', 22); lathe((-15, s * 29.7, 14), [(3.4, 0), (3.4, 30)], S('rubber'), 'x', 26); [box((0, s * y, 7), (30, 1.2, 14), S('rubber')) for y in (26.9, 32.4)]; [soft(box((0, s * 25.1, z), (28, 2.8, 3.4), S('rubber')), .9) for z in (5,)]
        lathe((-46, s * 29.7, 14), [(1.7, 0), (1.7, 80)], S('steel'), 'x', 14); [(soft(box((x, s * 29.7, 14), (6, 11, 12), S('cast')), 1.), strut((x, s * 31, 14), (x, s * 36.4, 14), sq(8, 3), S('blue2'), (1, 0, 0))) for x in (-31, 31)]
        soft(box((-47, s * 29.7, 14), (15, 17, 19), S('blue')), 1.6, 2); lathe((-54.4, s * 29.7, 14), [(5, 0), (5, -1.4)][::-1], S('cast'), 'x', 18); [bolt((-54.6, s * 29.7 + k, 14 + m), 'x', S('zinc'), .8, -1) for k in (-6, 6) for m in (-7, 7)]; motor((-47, s * 29.7, 23.5), (0, 0, 1), 7.4, 27, 'blue'); strut((-47, s * 36, 6), (-35, s * 36, 3), sq(6, 1.4), S('blue2'))
        hose([(-40, s * 29.7, 38), (-33, s * 26, 44), (-31, s * 32, 40), (-32, s * 34, 4)], 1.1, ends=False)
    soft(box((0, 0, 58), (88, 90, 12), S('panel')), 1.6, 2); soft(box((0, 0, 65), (92, 94, 3), S('dark')), .8); [box((0, s * 45.4, 60), (76, .6, 2.2), light('GX_LedGreen', (.1, 1., .3), 4.)) for s in (-1, 1)]; [box((s * 44.4, 0, 60), (.6, 78, 2.2), light('GX_LedGreen', (.1, 1., .3), 4.)) for s in (-1, 1)]; [box((x, y, 52.4), (30, 4, 1), light('GX_Tube', (.95, .97, 1.), 6.)) for x in (0,) for y in (-14, 14)]; [box((0, s * 45.2, 53), (88, .5, 2.6), S('hazard')) for s in (-1, 1)]; [box((s * 44.2, 0, 53), (.5, 90, 2.6), S('hazard')) for s in (-1, 1)]; beacon((28, -28, 66.4), 4); sign((0, -37.3, 26), -pi / 2, 15, 'mind'); box((0, -36.9, 25), (22, .6, 22), S('blue2'))

def go():
    for name, (make, size) in pieces.items():
        if only and name not in only: continue
        random.seed(sum(map(ord, name))); make(); o = one(name, OUT / 'sheets', size); o.hide_set(False); send([o], OUT / f'GX_{name}.glb'); bpy.data.objects.remove(o)
if __name__ == '__main__': go()
