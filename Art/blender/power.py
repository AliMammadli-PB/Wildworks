"""Poles, sockets, batteries, pipes, lifts and junctions, in real sizes and with what such things are made of.
  blender -b -P Art/blender/power.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
They stand where the pieces of Art/blender/factory.py of the same name stood. New: the pole is 7.6 m tall, its wires meet at z 742 (was 252). LiftSeg and PipeRise are
one metre: put one on the other, do not stretch them. X forward, Y left, Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from house import *
from island import rusty, DARK
pieces.clear()
WOOD['Tarred'] = ('brown_planks_03', False, P2, 200, (.42, .33, .27), .35)
grey, bare, green, yellow, blue, red = (lambda: rusty('Zinc', (150, 154, 152), .12, 1024, .45)), (lambda: rusty('Bare', DARK, .55, 1024)), (lambda: rusty('Green', (62, 92, 68), .24, 1024)), (lambda: rusty('Yellow', (196, 146, 34), .24, 1024)), (lambda: rusty('Gunmetal', (66, 68, 72), .05, 1024, .34)), (lambda: rusty('Red', (150, 40, 28), .2, 1024))
rubber, white, brown, copper, steel, glass_ = (lambda: once('rubber', lambda: flat('Rubber', (.022, .022, .023), .78))), (lambda: once('white', lambda: flat('Cover', (.62, .60, .54), .42))), (lambda: once('glaze', lambda: flat('Glaze', (.10, .036, .018), .16))), (lambda: once('copper', lambda: flat('CopperBar', (.55, .24, .12), .38, 1.))), (lambda: once('steel', lambda: flat('CleanSteel', (.42, .42, .41), .34, 1.))), (lambda: once('jar', window_glass))
def turned(at, prof, mat, axis=(0, 0, 1), n=16): # a body on the lathe. prof: (radius, height) from its foot
    at, w = Vector(at), Vector(axis).normalized(); u = w.orthogonal().normalized(); v = w.cross(u); V = [at + (u * cos(2 * pi * i / n) + v * sin(2 * pi * i / n)) * r + w * h for r, h in prof for i in range(n)]
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(prof) - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple(range((len(prof) - 1) * n, len(prof) * n))]
    q = [0]; [q.append(q[-1] + math.hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(prof, prof[1:])]; uv = [[(i / n * .3, q[k] / 250), ((i + 1) / n * .3, q[k] / 250), ((i + 1) / n * .3, q[k + 1] / 250), (i / n * .3, q[k + 1] / 250)] for k in range(len(prof) - 1) for i in range(n)]
    uv += [[(prof[k][0] * cos(2 * pi * i / n) / 250, prof[k][0] * sin(2 * pi * i / n) / 250) for i in o] for k, o in ((0, range(n)[::-1]), (-1, range(n)))]
    o = shape('turned', V, F, mat, uv); o.data.polygons.foreach_set('use_smooth', [len(p.vertices) == 4 for p in o.data.polygons]); sharp(o); return o
def sharp(o, angle=.7): # edges stay edges
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data)
    for e in b.edges: e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(4) < angle
    b.to_mesh(o.data); b.free()
def bolt(at, axis, r=1.1): turned(at, [(r, 0), (r, r * .9), (r * .8, r * 1.1)], bare(), axis, 6)
def angle_(a, b, w, mat, t=.6, out=(1, 1)): # an L of rolled steel, upright
    a, b = Vector(a), Vector(b); L = (b - a).length; m = (a + b) / 2; box(m + Vector((out[0] * w / 2, 0, 0)), (w, t, L), mat); box(m + Vector((0, out[1] * w / 2, 0)), (t, w, L), mat)
def flange(at, axis, r=14, t=1.6, n=8, mat=None):
    w = Vector(axis).normalized(); at = Vector(at); turned(at - w * t, [(r - .3, 0), (r, .3), (r, 2 * t - .3), (r - .3, 2 * t)], mat or grey(), axis, 28); u = w.orthogonal().normalized(); v = w.cross(u)
    for i in range(n): d = u * cos(2 * pi * (i + .5) / n) + v * sin(2 * pi * (i + .5) / n); [bolt(at + d * (r - 2.1) + w * s * t, w * s, 1.) for s in (-1, 1)]

# ---- the pole: a tarred trunk with irons to climb by, a crossarm, a transformer
def insulator(at, s=1., axis=(0, 0, 1)):
    turned(at, [(1.1, -9), (1.1, 0)], bare(), axis, 8); turned(at, [(r * s, h * s) for r, h in ((2.6, 0), (5.6, .4), (5.8, 1.4), (3.4, 2.8), (3.2, 4), (5.0, 4.4), (5.1, 5.4), (2.9, 6.8), (2.7, 8), (3.6, 8.6), (3.5, 10.2), (1.6, 11.2))], brown(), axis, 18)
@piece('Pole')
def f():
    n, r = 16, lambda z: 13.6 - .0062 * (z + 40); rings = [-40, 0, 90, 190, 300, 420, 540, 650, 742, 745]; lean = lambda z: Vector((1.6 * sin(z / 260), 1.2 * sin(z / 190 + 1) - 1.0, z)); V, uv = [], []
    for z in rings: V += [lean(z) + Vector((cos(2 * pi * i / n), sin(2 * pi * i / n), 0)) * r(z) * (1 + .05 * noise.noise(Vector((cos(2 * pi * i / n) * 1.4, sin(2 * pi * i / n) * 1.4, z / 130)))) * (.88 if z == 745 else 1) for i in range(n)]
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)]; uv = [[(i / n * .45, rings[k] / 200), ((i + 1) / n * .45, rings[k] / 200), ((i + 1) / n * .45, rings[k + 1] / 200), (i / n * .45, rings[k + 1] / 200)] for k in range(len(rings) - 1) for i in range(n)]
    F.append(tuple(range((len(rings) - 1) * n, len(rings) * n))); uv.append([(.3 + cos(2 * pi * i / n) * .05, .3 + sin(2 * pi * i / n) * .05) for i in range(n)]); o = shape('trunk', V, F, wood('Tarred'), uv); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); sharp(o, 1.)
    c = lean(700); board(c + Vector((13, -96, 0)), c + Vector((13, 96, 0)), 12, 10, (1, 0, 0), 'Tarred', .8, 0); rod(c + Vector((-12, 0, 0)), c + Vector((19, 0, 0)), 1., bare()); bolt(c + Vector((18, 0, 0)), (1, 0, 0), 2.)
    for s in (-1, 1): # a flat brace from the arm to the pole, bent at both ends and bolted there
        a, b = c + Vector((19, s * 52, -2)), c + Vector((12, s * 3.4, -56)); m = (a + b) / 2; o = box((0, 0, 0), (1, (b - a).length, 4), bare()); w = (b - a).normalized(); n_ = w.cross(Vector((1, 0, 0))).cross(w).normalized(); o.data.transform(Matrix.Translation(m * .01) @ Matrix((n_, w, n_.cross(w))).transposed().to_4x4()); [insulator(c + Vector((13, s * y, 15))) for y in (46, 88)]; bolt(c + Vector((19, s * 52, 0)), (1, 0, 0), 1.6)
    box(c + Vector((10.4, 0, -56)), (2.4, 13, 6), bare()); [bolt(c + Vector((11.8, y, -56)), (1, 0, 0), 1.5) for y in (-3.6, 3.6)]
    insulator(lean(745) + Vector((0, 0, 7)), 1.05); turned(lean(738), [(12, 0), (12, 5)], bare(), n=16)
    t = lean(585) + Vector((31, 0, -30))
    for s in (-1, 1): e = t + Vector((3, s * 8, 57 + 11.2 * .7)); pipe(path(c + Vector((13, s * 46, 24)), c + Vector((22, s * 36, 6)), c + Vector((27, s * 16, -36)), e + Vector((0, 0, 9)), e, n=6), .8, rubber(), 6, (.1, 30)); turned(e - Vector((0, 0, .6)), [(1.9, 0), (1.9, 1.2), (1.2, 1.4), (1.2, 2.8)], copper(), n=10)   # down in front of the arm and onto the two caps
    turned(t, [(15.5, -2), (17, 0), (17, 52), (18.2, 52.2), (18.2, 55), (12, 58.5)], grey(), n=28); [box(t + Vector((22 * cos(a), 22 * sin(a), 26)), (9, .8, 40), grey(), (0, 0, a)) for a in (-1.9, -1.4, -.95, -.5, 0, .5, .95, 1.4, 1.9)]
    for s in (-1, 1): insulator(t + Vector((3, s * 8, 57)), .7)
    for z in (6, 46): box(t + Vector((-17, 0, z)), (13, 9, 3), bare()); turned(lean(585 - 30 + z) - Vector((0, 0, 2.5)), [(12, 0), (12, 5)], bare(), n=16)
    pipe(path(t + Vector((0, 0, 0)), t + Vector((-6, 0, -16)), lean(520) + Vector((11.6, 0, 0)), lean(420) + Vector((12.4, 0, 0)), lean(230) + Vector((13, 0, 0)), n=4), 1.7, rubber(), 8, (.1, 30))
    b = lean(200) + Vector((17.5, 0, 0)); box(b, (12, 24, 34), grey()); box(b + Vector((6.4, 0, 0)), (1, 22, 32), grey()); box(b + Vector((7.1, 0, 7)), (.4, 9, 8), yellow()); rod(b + Vector((7, 9, -5)), b + Vector((9.5, 9, -5)), 1.1, bare()); rod(b + Vector((-3, 0, -17)), lean(-30) + Vector((15.6, 0, 0)), 2.1, grey(), 10); [turned(lean(z) - Vector((0, 0, 1.4)), [(r(z) + 1.1, 0), (r(z) + 1.1, 2.8)], bare(), n=16) for z in (60, 150)]
    for i in range(10): z = 262 + i * 45; s = 1 if i % 2 else -1; p = lean(z); pipe([p + Vector((0, s * 8, 0)), p + Vector((0, s * 26, 0)), p + Vector((0, s * 26.8, 3.4))], .95, bare(), 7, (.1, 30))
    pipe([lean(z) + Vector((-r(z) - .4, 1.5, 0)) for z in (-30, 90, 190, 300, 420, 540, 650, 735)], .45, copper(), 5, (.1, 30))
@piece('Socket')
def f(): # on a wall; it looks along X: two outlets in one cover, 15 by 9 cm, fed from above by a conduit
    turned((0, 0, 0), [(1, 0), (1, .1)], white(), (1, 0, 0), 4); o = box((1.7, 0, 0), (3.4, 15.6, 9.4), white()); soften(o, .7); o = box((3.5, 0, 0), (.9, 14.4, 8.4), white()); soften(o, .35)
    for y in (-3.55, 3.55):
        turned((3.9, y, 0), [(2.75, 0), (2.75, .55), (2.35, .55), (2.2, -.0)], white(), (1, 0, 0), 24); turned((3.98, y, 0), [(2.2, 0), (2.2, .05)], black_(), (1, 0, 0), 20); turned((3.2, y, 0), [(2.0, 0), (2.0, .95)], white(), (1, 0, 0), 20)
        [turned((4.16, y + s * .95, 0), [(.28, 0), (.28, .04)], black_(), (1, 0, 0), 8) for s in (-1, 1)]; [box((4.3, y, s * 2.1), (.35, .5, .5), steel()) for s in (-1, 1)]
    turned((3.95, 0, 0), [(.42, 0), (.3, .2)], steel(), (1, 0, 0), 8); rod((1.5, 0, 4), (1.5, 0, 62), 1.0, grey(), 10); [box((1.2, 0, z), (2.6, 4.6, 1.3), grey()) for z in (16, 52)]; turned((1.5, 0, 4.4), [(1.5, 0), (1.5, 2)], grey(), n=6)
def black_(): return once('dark', lambda: flat('Hollow', (.008, .008, .009), .9))
def soften(o, r): # rounds its edges
    m = o.modifiers.new('b', 'BEVEL'); m.width = r * .01; m.segments = 3; m.limit_method = 'NONE'; bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.modifier_apply(modifier='b'); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); n = o.modifiers.new('n', 'WEIGHTED_NORMAL'); bpy.ops.object.modifier_apply(modifier='n'); return o
@piece('Battery')
def f(): # accumulators in jars on a rack, tied by copper; over them the cabinet that turns their current into the net's
    W, D, H = 58, 30, 168
    for x in (-1, 1):
        for y in (-1, 1): angle_((x * W, y * D, 0), (x * W, y * D, H), 6, blue(), out=(-x, -y)); box((x * (W - 4), y * (D - 4), .8), (13, 13, 1.6), bare()); bolt((x * (W - 8), y * (D - 8), 1.6), (0, 0, 1), 1.4)
    for k, z in enumerate((16, 72)):
        for y in (-1, 1): box((0, y * (D - 1), z), (2 * W - 1, 2, 7), blue())
        for i in range(9): box((-52 + i * 13, 0, z + 3.2), (8, 2 * D - 3, 1.4), blue())
        for row in (-1, 1):
            for i in range(5):
                x, y = -45 + i * 22.5, row * 14; b = z + 4; o = box((x, y, b + 15), (19.6, 24, 30), jar()); soften(o, 1.4); o = box((x, y, b + 31.4), (20.2, 24.6, 3.4), black_()); soften(o, .9); box((x, y, b + 22.4 - 10), (19.75, 24.2, 1.1), red() if (i + k) % 4 == 3 else grey())
                [box((x + j * 2.4, y, b + 13), (.5, 21, 22), bare()) for j in range(-3, 4)]
                for s in (-1, 1): turned((x + s * 5.8, y, b + 33), [(1.9, 0), (1.9, 3), (1.2, 3), (1.2, 5)], copper() if s > 0 else grey(), n=10)
                turned((x, y, b + 33), [(2.1, 0), (2.1, 1.8), (1.5, 2.4)], yellow(), n=10)
                if i < 4: box((x + 11.25, y, b + 37), (14.4, 3, .9), copper())
        pipe(path((-51, -14, z + 42), (-60, -8, z + 44), (-60, 8, z + 44), (-51, 14, z + 42), n=5), 1.3, rubber(), 8, (.1, 30))
    pipe(path((51, 14, 58 + 4), (62, 16, 66), (62, 16, 100), (52, 14, 114), n=5), 1.3, rubber(), 8, (.1, 30)); pipe(path((51, -14, 114), (60, -16, 122), (55, -16, 136), n=5), 1.6, rubber(), 8, (.1, 30))
    o = box((0, 0, 146), (2 * W + 6, 2 * D + 6, 40), grey()); soften(o, 1.2); [box((0, s * (D + 3.3), 146), (112, .8, 34), grey()) for s in (-1, 1)]; o = box((0, 0, 168), (2 * W + 12, 2 * D + 14, 3), blue()); soften(o, .8)
    for s in (-1, 1): [box((s * (W + 3.5), 0, 133 + i * 4.4), (1.6, 46, 1.2), bare(), (0, s * .6, 0)) for i in range(7)]
    for y, s in ((-(D + 3.8), -1), (D + 3.8, 1)):
        for x in (-34, -16): turned((x, y, 150), [(6.6, 0), (6.6, 1.4), (5.6, 1.4)], bare(), (0, s, 0), 24); turned((x, y + s * 1.42, 150), [(5.6, 0), (5.6, .06)], white(), (0, s, 0), 24); box((x + 1.6, y + s * 1.7, 151.4), (5, .2, .5), black_(), (0, -.7, 0))
        for i, m in enumerate((red, green, yellow)): turned((10 + i * 9, y, 152), [(2, 0), (2, .8), (1.5, 1.8)], m(), (0, s, 0), 14)
        box((44, y, 146), (9, 1.2, 22), bare()); box((44, y + s * 2.5, 150), (3, 5, 11), red())
    for y in (-14, 14): insulator((0, y, 178), 1.1)
def jar(): return once('jarbody', lambda: flat('Jar', (.50, .53, .47), .28))

# ---- pipes and lifts, by the metre
@piece('PipeSeg')
def f(): # along X; it is bent along its way, so it has rings to bend at
    n = 24; turned((-50, 0, 0), [(10, i * 100 / 12) for i in range(13)], grey(), (1, 0, 0), n); flange((-47, 0, 0), (1, 0, 0)); flange((47, 0, 0), (1, 0, 0))
    turned((-1, 0, 0), [(10, -.6), (10.5, -.1), (10.6, .7), (10.4, 1.4), (10, 2)], bare(), (1, 0, 0), n); rod((22, 0, 9), (22, 0, 14), 1.6, bare(), 8); turned((22, 0, 13.4), [(2.6, 0), (2.6, 2.6), (1.8, 3.4)], bare(), n=6)
@piece('PipeRise')
def f(): turned((0, 0, 0), [(10, i * 25) for i in range(5)], grey(), n=24); flange((0, 0, 3), (0, 0, 1)); flange((0, 0, 97), (0, 0, 1)); turned((0, 0, 48), [(10, 0), (10.5, .4), (10.6, 1.2), (10, 2.2)], bare(), n=24)
@piece('PipeLeg')
def f(): # from the pipe's middle down, a hand beside the joint: a post under its middle, a saddle it lies in, a hoop over it; its foot goes to the ground
    X = 13; box((X, 0, -56), (6, 6, 85), grey()); box((X, 0, -98.4), (22, 22, 1.6), grey()); [bolt((X + a * 8, b * 8, -97.6), (0, 0, 1), 1.3) for a in (-1, 1) for b in (-1, 1)]; [box((X + a * 5, b * 5, -92), (6 if b == 0 else .8, 6 if a == 0 else .8, 11), grey()) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    box((X, 0, -13.6), (9, 27, 1.6), grey()); [box((X, 10.7 * cos(a), 10.7 * sin(a)), (8, 3.6, .9), grey(), (a + pi / 2, 0, 0)) for a in [-pi / 2 + (i - 4) * .27 for i in range(9)]]; [box((X, s * 6, -11.6), (8, 1, 3.4), grey()) for s in (-1, 1)]
    for x in (X - 2.6, X + 2.6): pipe([Vector((x, 11.2 * cos(a), 11.2 * sin(a))) for a in [pi * i / 10 for i in range(11)]], .8, grey(), 6, (.1, 30)); [(rod((x, s * 11.2, 0), (x, s * 11.2, -16), .8, grey(), 6), turned((x, s * 11.2, -12.8), [(1.5, 0), (1.5, 1.5)], bare(), n=6), turned((x, s * 11.2, -16), [(1.5, 0), (1.5, 1.6)], bare(), n=6)) for s in (-1, 1)]
@piece('LiftSeg')
def f(): # one metre of a bucket lift: a frame of angle iron with braces, two chains, a shelf every 50 cm. Open along X, where the belts come in
    for x in (-1, 1):
        for y in (-1, 1): angle_((x * 34, y * 37, 0), (x * 34, y * 37, 100), 6, yellow(), .7, (-x, -y))
    for s in (-1, 1):
        for z in (2.5, 52.5): box((0, s * 36.6, z), (67, .8, 5), yellow()); [bolt((x * 31, s * 37, z), (0, s, 0)) for x in (-1, 1)]
        for z in (2, 52): L = math.hypot(64, 46); box((0, s * 36, z + 25), (L, .7, 4), yellow(), (0, -math.atan2(46, 64), 0))
        box((0, s * 30, 50), (5, .8, 100), bare())
        for x in (-7, 7):
            for i in range(20): box((x, s * (28.6 if i % 2 else 27.4), i * 5 + 2.5), (1.8, .5, 6.2), steel()); rod((x, s * 26.6, i * 5), (x, s * 29.2, i * 5), .75, bare(), 6)
    for i, x in ((0, 1), (1, -1)):
        z = 22 + i * 50; box((x * 18, 0, z), (22, 50, 1), bare()); box((x * 28.6, 0, z + 3.5), (.9, 50, 8), bare()); [box((x * 18, s * 25, z + 4), (22, .9, 9), bare()) for s in (-1, 1)]; [box((x * 8, s * 26, z + 4), (4, 3, 6), steel()) for s in (-1, 1)]

# ---- junctions of belts: a table of rollers, and what sends the goods their way
def table(mat, ways): # 124 cm wide, the rollers' top at 62. ways: which sides give
    for x in (-1, 1):
        for y in (-1, 1): angle_((x * 57, y * 57, 0), (x * 57, y * 57, 88), 7, mat, .8, (-x, -y)); box((x * 54, y * 54, .8), (15, 15, 1.6), bare()); bolt((x * 50, y * 50, 1.6), (0, 0, 1), 1.3); box((x * 57, y * 57, 88.6), (9, 9, 1.4), bare())
    for s in (-1, 1): box((0, s * 56, 14), (110, 1, 6), mat); box((s * 56, 0, 14), (1, 110, 6), mat); [box((0, s * 56.4, 52), (114, 1.2, 12), mat), box((s * 56.4, 0, 52), (1.2, 114, 12), mat)]
    for i in range(12): turned((-55 + i * 10, -54, 57.6), [(1, -2), (1, 0), (4, 0), (4, 108), (1, 108), (1, 110)], steel(), (0, 1, 0), 14)
    for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a = math.atan2(y, x); u = Vector((-y, x, 0)); c = Vector((x, y, 0)); turned(c * 62 - u * 25 + Vector((0, 0, 57.6)), [(4.2, 0), (4.2, 50)], rubber(), u, 14)
        for s in (-1, 1): box(c * 57 + u * s * 40 + Vector((0, 0, 70)), (.9 if x else 26, 26 if x else .9, 24), mat); box(c * 61 + u * s * 27.6 + Vector((0, 0, 58)), (12 if x else 1.2, 1.2 if x else 12, 14), bare())
        if (x, y) in ways: [box(c * 57.9 + u * s * 40 + Vector((0, 0, 78)), (.6 if x else 25.6, 25.6 if x else .6, 6), yellow()) for s in (-1, 1)]   # yellow edges: here it gives
    o = box((-30, 30, 36), (34, 30, 26), bare()); turned((-30, 30, 36), [(11, 15), (11, 46), (9, 48)], grey(), (0, -1, 0), 20); [box((-30, 30 - 17 - i * 4, 36), (25, 1, 25), grey()) for i in range(6)]   # its motor, below
def guard(q, mat, h=9): # a strip on edge along points, with a rubbing lip
    q = [Vector(p) for p in q]
    for a, b in zip(q, q[1:]): d = b - a; box((a + b) / 2 + Vector((0, 0, h / 2)), (d.length + .6, .8, h), mat, (0, 0, math.atan2(d.y, d.x))); rod(a + Vector((0, 0, h)), b + Vector((0, 0, h)), .9, steel(), 6)
@piece('Splitter')
def f(): # goods come from -X and meet a wedge that swings: ahead, left or right
    table(blue(), ((1, 0), (0, 1), (0, -1))); z = 63
    turned((6, 0, z), [(9, 0), (9, 1.4), (5, 2.4), (5, 13), (6.4, 13), (6.4, 15), (3, 16)], yellow(), n=24); V = [(-24, 0), (4, -12), (12, -9), (12, 9), (4, 12)]; F = [tuple(range(5))[::-1], tuple(range(5, 10))] + [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)]; o = solid_([(x, y, z + 1.6 + h) for h in (0, 9.5) for x, y in V], F, yellow()); soften(o, .7)
    [guard(path((-56, s * 24, z), (-38, s * 26, z), (-27, s * 38, z), (-25, s * 56, z), n=4), grey()) for s in (-1, 1)]; [guard(path((56, s * 24, z), (38, s * 26, z), (27, s * 38, z), (25, s * 56, z), n=4), grey()) for s in (-1, 1)]
@piece('Merger')
def f(): # three belts run together between bent rails, under a bridge with a lamp
    table(green(), ((1, 0),)); z = 63
    for s in (-1, 1):
        guard(path((-56, s * 24, z), (-40, s * 25, z), (-29, s * 36, z), (-26, s * 56, z), n=4), grey()); guard(path((24, s * 56, z), (25, s * 40, z), (32, s * 29, z), (44, s * 24, z), (57, s * 23, z), n=4), grey())
        box((30, s * 55.6, 104), (7, 2, 50), green()); box((30, s * 52, 123), (6.4, 16, 3), green(), (s * .8, 0, 0))
    box((30, 0, 130), (12, 118, 6), green()); [turned((30, y, 118), [(1, 0), (1, 10)], bare(), n=8) for y in (-16, 0, 16)]; [box((30, y, 101), (.7, 14.5, 36), rubber(), (0, rnd(-.12, .04), 0)) for y in (-16, 0, 16)]; turned((30, 0, 133), [(4.4, 0), (4.4, 2), (3.6, 2.2), (3.4, 8), (1.5, 9.6)], yellow(), n=18)
def solid_(V, F, mat): from island import solid; return solid(V, F, mat)

if __name__ == '__main__': run(('PipeLeg', 'PipeRise', 'LiftSeg', 'PipeSeg'))
