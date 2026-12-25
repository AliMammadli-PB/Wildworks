"""The big steel container for goods: a belt runs in at one short end and out at the other.
  blender -b -P Art/blender/container.py      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_Container.glb and its icon.
Our own shape; paint and rust are CC0 photographs. X forward, Y left, Z up, centimetres; 0 is the ground.
The game's ports count on these: a port's face at X -210 (in, blue) and X 210 (out, orange), its opening Y -36..36, Z 44..112; a belt's top is at 62 and it goes 14 in.
Nothing solid stands behind a face above 62 for 80 cm, only strips of rubber hang there and goods pass through them: the container's own rollers, their tops at 61.6, begin where the belt ends, 14 behind it, and run into the dark, where goods appear and vanish.
BeltTray is the steel tub that loose goods ride in on a belt: 44 along X, 40 wide, 16 tall, its underside at 0."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from power import *
from island import mats, cloud, big, save, picture, surface, flat
pieces.clear()

BX, BY, LOW, TOP, FACE = 165., 110., 16., 222., 210.
def coat(name, color, metal=.9, rough=.27, wave=1.): # the paint of the machines (steel.py REAL): metal in it, even, its sheet never quite flat, so that the sky bends in it. No rust, no peeling
    if name not in mats:
        n = 512; h, f = big(cloud(256, 2.8, seed=len(name)), n), big(cloud(256, 1.2, seed=len(name) + 9), n)[..., None]; k = 900. * wave / 64; dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k * .06, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k * .06; m = np.dstack([-dx, dy, np.ones_like(h)]); m /= np.linalg.norm(m, axis=-1, keepdims=True)
        mats[name] = surface(name, picture(save(np.array(color, 'f') / 255 * (.96 + .08 * f), name + '_c.jpg')), picture(save(m * .5 + .5, name + '_n.jpg'), data=True), picture(save(np.repeat(np.clip(rough - .03 + .06 * f, 0, 1), 3, -1), name + '_r.jpg'), data=True), metal=metal)
    return mats[name]
wall, frame_, dark, mark = (lambda: coat('Hold', (68, 69, 72))), (lambda: coat('HoldFrame', (104, 106, 110), .9, .32)), (lambda: once('holddark', lambda: flat('HoldDark', (.018, .018, .018), .85))), (lambda: coat('HoldMark', (138, 140, 143), .2, .45, .3))
worn = lambda: coat('HoldMotor', (100, 102, 106), .9, .32, .3)   # the motors
bare, grey = (lambda: coat('HoldBare', (84, 85, 88), .9, .34, .3)), (lambda: coat('HoldZinc', (134, 137, 140), 1., .42, .3))   # as on the machines: dark steel, and castings a step lighter than the frame
glass = lambda: once('holdlamp', lambda: flat('HoldLamp', (.86, .27, .015), .16))
rubber = lambda: once('holdrubber', lambda: flat('HoldRubber', (.020, .020, .021), .8))
orange = lambda: coat('HoldOut', (206, 98, 26), 0., .36, .4)
blue = lambda: coat('HoldIn', (40, 94, 146), 0., .36, .4)
def soften(o, r): # two cuts to an edge are enough here
    m = o.modifiers.new('b', 'BEVEL'); m.width = r * .01; m.segments = 2; m.limit_method = 'NONE'; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='b'); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); o.modifiers.new('n', 'WEIGHTED_NORMAL'); bpy.ops.object.modifier_apply(modifier='n'); return o
def bar(at, size, mat, r=1.2, turn=(0, 0, 0)): return soften(box(at, size, mat, turn), r)
def prism(outline, y0, y1, mat, r=1.2): # an outline in X and Z, from y0 to y1
    import bmesh
    n = len(outline); o = solid_([(x, y, z) for y in (y0, y1) for x, z in outline], [tuple(range(n)), tuple(range(n, 2 * n))[::-1]] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], mat)
    b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free(); return soften(o, r) if r else o
def ribbed(a, b, z0, z1, out, mat, step=21., deep=4.2): # pressed sheet between a and b, its ribs upright; out: where it looks
    a, b, out = Vector(a), Vector(b), Vector(out); L = (b - a).length; way = (b - a) / L; n = max(1, round(L / step)); w = L / n; line = []
    for i in range(n): line += [(i * w, 0), ((i + .32) * w, 0), ((i + .45) * w, -deep), ((i + .87) * w, -deep)]
    line.append((L, 0)); V = [a + way * u + out * d + Vector((0, 0, z)) for z in (z0, z1) for u, d in line]; k = len(line); F = [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)]
    if way.cross(Vector((0, 0, 1))).dot(out) < 0: F = [f[::-1] for f in F]
    q = [0.]; [q.append(q[-1] + math.hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(line, line[1:])]; o = random.random(); T = [(o + q[i % k] / 250, V[i].z / 250) for i in range(2 * k)]; shape('ribbed', V, F, mat, [[T[i] for i in f] for f in F])   # the picture follows the folds
def arrow(at, u, v, size, mat): # a chevron painted on a face: u the way it points, v across
    at, u, v = Vector(at), Vector(u), Vector(v); s = size; q = [(-.5, -1), (0, -1), (.55, 0), (0, 1), (-.5, 1), (.05, 0)]; V = [at + u * x * s + v * y * s for x, y in q]; F = [(0, 1, 2, 5), (5, 2, 3, 4)]; n = u.cross(v); solid_(V, F if n.dot(arrow.out) > 0 else [f[::-1] for f in F], mat)
def looks(d): arrow.out = Vector(d)

@piece('Container')
def f():
    Z = (LOW + TOP) / 2; H = TOP - LOW
    # ---- the hold itself is shut and dark; what one sees stands before it
    for s in (-1, 1): box((0, s * (BY - 12), Z), (2 * BX - 12, 2, H - 8), dark()); box((s * (BX - 13), 0, 170), (2, 2 * BY - 20, 96), dark()); [box((s * (BX - 13), e * 74, 70), (2, 56, 108), dark()) for e in (-1, 1)]
    box((0, 0, LOW + 1), (2 * BX - 16, 2 * BY - 16, 1.6), frame_())
    # ---- two runners, cross beams, feet that reach into a slope
    for s in (-1, 1):
        y = s * 84; box((0, y, 1), (2 * BX + 6, 17, 2), frame_()); box((0, y, 15), (2 * BX + 6, 17, 2), frame_()); box((0, y, 8), (2 * BX + 6, 2, 12), frame_())
        for x in (-150, -52, 52, 150): bar((x, y, -11.5), (15, 15, 27), frame_(), .8); [box((x + e * 10, y + s * 4, 8), (1.4, 7, 12), frame_()) for e in (-1, 1)]
    for x in range(-150, 151, 50): box((x, 0, 9), (8, 168, 12), frame_())
    # ---- the frame: posts and rails of box section, castings on the eight corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            bar((sx * (BX - 6.5), sy * (BY - 6.5), Z), (13, 13, H), frame_(), 1.4)
            for z in (LOW + 6, TOP - 5):
                c = bar((sx * (BX - 8), sy * (BY - 8), z), (18, 18, 15), grey(), 1.6)
                for a, q in (((sx, 0, 0), (sx * (BX + .9), sy * (BY - 8), z)), ((0, sy, 0), (sx * (BX - 8), sy * (BY + .9), z))): turned(Vector(q), [(4.2, 0), (4.2, .5), (2.9, .5), (2.7, .1)], bare(), a, 20); turned(Vector(q), [(2.7, 0), (2.7, .12)], dark(), a, 16)
        bar((sx * (BX - 6), 0, TOP - 6), (12, 2 * BY - 24, 12), frame_()); [bar((sx * (BX - 6), e * 76, LOW + 7), (12, 46, 14), frame_()) for e in (-1, 1)]
        for z in (LOW + 7, TOP - 6): bar((0, sx * (BY - 6), z), (2 * BX - 24, 12, 13), frame_())
        for x in (-55, 55): bar((x, sx * (BY - 5), Z), (10, 10, H - 24), frame_())
    # ---- long sides: ribbed bays, and in the middle a pair of doors
    z0, z1 = LOW + 13, TOP - 12
    for sy in (-1, 1):
        n = (0, sy, 0)
        for x0, x1 in ((-152.5, -60), (60, 152.5)):
            ribbed((x0, sy * (BY - 4), 0), (x1, sy * (BY - 4), 0), z0, z1, n, wall()); bar(((x0 + x1) / 2, sy * (BY - 3.4), 128), (x1 - x0, 3, 9), frame_(), .8)
            [bolt((x, sy * (BY - 1.9), 128), n, .9) for x in (x0 + 5, (x0 + x1) / 2, x1 - 5)]
        for e in (-1, 1):
            c = e * 24.6; bar((c, sy * (BY - 5), Z), (48.4, 3.4, z1 - z0 - 1.5), wall(), .8)
            for z, h in ((62, 58), (165, 66)): # each leaf is stiffened by pressed panels with a rim
                bar((c + e * 2, sy * (BY - 3), z), (37, 1.6, h), wall(), .7); bar((c + e * 2, sy * (BY - 2.3), z), (30, 1.4, h - 7), wall(), .6)
            for z in (44, 119, 194): bar((e * 47, sy * (BY - 1.6), z), (13, 2.2, 8), grey(), .6); rod((e * 52, sy * (BY + .6), z - 6), (e * 52, sy * (BY + .6), z + 6), 1.9, bare(), 10); [bolt((e * x, sy * (BY - .6), z), n, .8) for x in (43, 47.5)]
            rod((e * 6.5, sy * (BY + .5), z0 + 1), (e * 6.5, sy * (BY + .5), z1 - 1), 1.6, grey(), 12)   # the bar that locks it
            for z in (38, 92, 146, 200): bar((e * 6.5, sy * (BY - .4), z), (7.5, 4.6, 4.5), frame_(), .7)
            bar((e * 14.5, sy * (BY + 2.4), 108), (22, 1.5, 3.6), bare(), .5); bar((e * 24, sy * (BY - .6), 108), (3.4, 6.4, 7.5), frame_(), .6); rod((e * 6.5, sy * (BY + .5), 104), (e * 6.5, sy * (BY + .5), 112), 2.5, bare(), 10)
        # what stands on it: a white plate with a crate on it weights sprayed on a door as on any container
        face = Matrix(((-sy, 0, 0, 0), (0, 0, sy, 0), (0, 1, 0, 0), (0, 0, 0, 1))); right = -sy
        def words(t, size, x, y, z, mat): # upright on this side, its middle at x, z
            c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.size = size * .01; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.resolution_u = 3; c.space_character = 1.12; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); me.transform(Matrix.Translation(Vector((x, y, z)) * .01) @ face)
            solid_([v.co * 100 for v in me.vertices], [tuple(p.vertices) for p in me.polygons], mat)
        x = -106; y = sy * (BY + .4); bar((x, y - sy * .9, 172), (38, 1.8, 36), grey(), .5); [bolt((x + a, y, 172 + b), n, .8) for a in (-16, 16) for b in (-15, 15)]
        k = x; [box((k + a, y + sy * .1, 172 + b), q, dark()) for a, b, q in ((0, 10.2, (23, .3, 2.6)), (0, -10.2, (23, .3, 2.6)), (-10.2, 0, (2.6, .3, 22)), (10.2, 0, (2.6, .3, 22)))]; [box((k, y + sy * .1, 172), (27, .3, 2.2), dark(), (0, d * pi / 4, 0)) for d in (-1, 1)]
        X = 26.6; words('MAX 24000 KG', 4.6, X, sy * (BY - 1.6) + sy * .12, 180, mark()); words('TARA 2200 KG', 4.6, X, sy * (BY - 1.6) + sy * .12, 171.5, mark()); words('33.2 M3', 4.6, X, sy * (BY - 1.6) + sy * .12, 163, mark())
        looks(n); [arrow((x, sy * (BY + .15 - 1.75 + .15), 128), (1, 0, 0), (0, 0, 1), 3.4, mark()) for x in (-118, -112, -106, 94, 100, 106)]
    # ---- the roof: two hatches, ribs between them, eyes to lift it by
    box((0, 0, TOP - 7), (2 * BX - 22, 2 * BY - 22, 3), wall())
    for x in (-148, -74, 0, 74, 148): bar((x, 0, TOP - 3.4), (8, 2 * BY - 24, 6), frame_(), .8)
    for x in (-111, 111):
        for y in (-81, 81): [bar((x, y + d, TOP - 4.6), (60, 6, 3), wall(), .8) for d in (-9, 3, 15) if abs(y + d) < 97]
        bar((x, 0, TOP - 2.6), (60, 132, 8), frame_(), 1.2); bar((x, 0, TOP + 3.6), (54, 126, 5), wall(), 1.8); bar((x, 0, TOP + 6.4), (38, 104, 2), wall(), .8)
        for y in (-40, 40): bar((x - 31, y, TOP + 3), (9, 16, 4), grey(), .8); rod((x - 31, y - 9, TOP + 5), (x - 31, y + 9, TOP + 5), 2., bare(), 10)
        pipe(path((x + 22, -17, TOP + 6), (x + 22, -16, TOP + 12), (x + 22, 16, TOP + 12), (x + 22, 17, TOP + 6), n=5), 1.3, bare(), 8, (.1, 30)); [bar((x + 29, y, TOP + 4), (7, 6, 6), grey(), .7) for y in (-46, 46)]
    for x in (-37, 37): [bar((x, y, TOP - 4.6), (62, 7, 3), wall(), .8) for y in range(-88, 89, 16)]
    for sx in (-1, 1):
        for sy in (-1, 1): prism([(sx * 128 - 9, TOP - 1), (sx * 128 + 9, TOP - 1), (sx * 128 + 5.5, TOP + 9), (sx * 128 - 5.5, TOP + 9)], sy * 104 - 1.3, sy * 104 + 1.3, bare(), .5); turned((sx * 128, sy * 104 - 1.6, TOP + 4), [(2.7, 0), (2.7, 3.2)], dark(), (0, 1, 0), 16)
    # ---- the ladder, at the back of one long side
    for x in (74, 104): rod((x, BY + 9, 24), (x, BY + 9, TOP + 8), 1.7, grey(), 10); [rod((x, BY - 3, z), (x, BY + 9, z), 1.3, grey(), 8) for z in (40, 128, 212)]; pipe(path((x, BY + 9, TOP + 8), (x, BY + 5, TOP + 17), (x, BY - 4, TOP + 17), (x, BY - 8, TOP + 8), (x, BY - 8, TOP - 2), n=5), 1.7, grey(), 10, (.1, 30))
    for i in range(7): rod((74, BY + 9, 38 + i * 28), (104, BY + 9, 38 + i * 28), 1.3, bare(), 8)
    # ---- the ends: ribbed bays, and the port, which stands out from them
    for s in (-1, 1):
        rim = blue if s < 0 else orange; n = (s, 0, 0)
        for e in (-1, 1): ribbed((s * (BX - 4), e * 50, 0), (s * (BX - 4), e * 97.5, 0), z0, z1, n, wall(), 23.); bar((s * (BX - 5), e * 53, Z + 6), (8, 7, H - 26), frame_())
        bar((s * (BX - 5), 0, 172), (4, 98, 76), wall(), 1.)
        for i in range(9): box((s * (BX - 1.8), 0, 153 + i * 5), (4.6, 62, .8), frame_(), (0, s * .7, 0))
        for z in (148, 198): bar((s * (BX - 1.4), 0, z), (4, 72, 3.6), frame_(), .6)
        for y in (-34, 34): bar((s * (BX - 1.4), y, 173), (4, 3.6, 50), frame_(), .6)
        # the port's box: a foot, two cheeks, a hood that slopes for the rain
        x0, x1 = s * (BX - 14), s * (FACE - 5)
        prism([(x0, 8), (x1 - s * 6, 8), (x1, 16), (x1, 43), (x0, 43)], -49, 49, frame_())
        for e in (-1, 1): prism([(x0, 40), (x1, 40), (x1, 116), (x0, 116)], e * 37, e * 49, frame_())
        prism([(x0, 113), (x1, 113), (x1, 121), (x1 - s * 7, 125), (x0, 133)], -49, 49, frame_()); bar((s * (BX + 12), 0, 131), (18, 64, 3), rim(), .7, (0, s * .2, 0))
        # its collar, by whose colour one knows which way it works
        for e in (-1, 1): prism([(s * (FACE - 9), 34), (s * FACE, 34), (s * FACE, 122), (s * (FACE - 9), 122)], e * 36, e * 51, rim(), 1.4); [bolt((s * (FACE - .1 - 1.2), e * 45.5, z), n, 1.3) for z in (40, 64, 90, 116)]
        for a, b in ((34, 44), (112, 122)): prism([(s * (FACE - 9), a), (s * FACE, a), (s * FACE, b), (s * (FACE - 9), b)], -36.4, 36.4, rim(), 1.4)
        bar((s * (FACE - 4.7), 0, 44.1), (9.2, 70, .8), grey(), .2)   # bare steel on the lower lip, where goods slide
        [bolt((s * (FACE - 1.3), y, 117), n, 1.3) for y in (-24, 0, 24)]
        # the way in: plates, then rollers from 18 behind the face into the dark
        d0, d1 = s * (FACE - 8), s * (FACE - 84)
        for e in (-1, 1): box(((d0 + d1) / 2, e * 36.8, 78), (abs(d1 - d0), 1.2, 69), grey()); box((s * (FACE - 51), e * 33.8, 68), (66, 1.4, 7), mark())
        box(((d0 + d1) / 2, 0, 113), (abs(d1 - d0), 73, 1.6), grey()); box(((d0 + d1) / 2, 0, 43.4), (abs(d1 - d0), 73, 1.6), bare()); box((d1, 0, 78), (2, 74, 70), dark())
        for i in range(7): turned((s * (FACE - 18.2 - i * 9.4), -35, 58), [(1, -1), (1, 0), (3.6, 0), (3.6, 70), (1, 70), (1, 71)], grey(), (0, 1, 0), 16)
        [bar((s * (FACE - 11), -30.6 + i * 10.2, 99 + (i * 7 % 3) * .7), (.7, 9.6, 27), rubber(), .3, (0, s * (.05 + .03 * (i * 5 % 4)), 0)) for i in range(7)]; bar((s * (FACE - 11), 0, 112.4), (3, 72, 3), grey(), .5)   # strips that keep the rain out
        # the drive on one cheek, a lamp on the hood, arrows along the flow
        q = Vector((s * (BX + 20), -49, 62)); bar(q + Vector((0, -6, 0)), (24, 12, 26), worn(), 1.6); turned(q + Vector((0, -12, 0)), [(9.5, 0), (9.5, 21), (8.6, 22.4), (6, 23)], worn(), (0, -1, 0), 24); [box(q + Vector((10.4 * cos(a), -22.5, 10.4 * sin(a))), (3, 17, .7), worn(), (0, -a, 0)) for a in [i * pi / 8 for i in range(16)]]
        pipe(path(q + Vector((0, -16, 9)), q + Vector((0, -17, 22)), q + Vector((-s * 14, -12, 34)), (s * (BX - 2), -66, 100), n=5), 1.1, dark(), 8, (.1, 30))
        bar((s * (BX - 2.5), -68, 106), (9, 14, 18), grey(), .8); [bolt((s * (BX + 1.8), -68 + d, 106 + d), n, .8) for d in (-5, 5)]
        c = Vector((s * (FACE - 20), 34, 124.5)); turned(c, [(6.6, -2), (6.6, 1.2), (6, 1.8), (4.8, 1.8)], frame_(), n=20); turned(c, [(4.6, 1.8)] + [(R + (.28 if k % 2 else 0), 2.4 + k * .62) for k, R in enumerate([4.3] * 12)] + [(4.1, 10.2), (3.2, 11.8), (1.6, 12.6)], glass(), n=20)   # a ribbed dome that lights up orange when the sun is on it
        [pipe([c + Vector((6.1 * cos(a) * min(1, sin(t) * 1.25), 6.1 * sin(a) * min(1, sin(t) * 1.25), 1.2 + 13.4 * cos(t))) for t in [pi / 2 * (1 - i / 7) for i in range(8)]], .42, grey(), 6, (.1, 30)) for a in [i * pi / 3 for i in range(6)]]; pipe([c + Vector((6.15 * cos(a), 6.15 * sin(a), 6.4)) for a in [i * pi / 9 for i in range(19)]], .36, grey(), 6, (.1, 30))
        looks((0, 1, 0)); [arrow((s * 180 + d, 49.15, 84), (1, 0, 0), (0, 0, 1), 9, mark()) for d in (-11, 0, 11)]
        looks((0, -1, 0)); [arrow((s * 180 + d, -49.15, 97), (1, 0, 0), (0, 0, 1), 7, mark()) for d in (-9, 0, 9)]
        for e in (-1, 1): prism([(s * (BX - 2), 14), (s * (BX + 34), 34), (s * (BX + 34), 42), (s * (BX - 2), 42)], e * 53 - 1, e * 53 + 1, frame_(), .4)

@piece('BeltTray')
def f():
    m = rusty('Tray', (222, 214, 190), .10, 1024, .5, .3); from island import solid
    def loop(x, y, z, c): return [(sx * (x - (c if k else 0)), sy * (y - (0 if k else c)), z) for sx, sy, ks in ((1, 1, (0, 1)), (-1, 1, (1, 0)), (-1, -1, (0, 1)), (1, -1, (1, 0))) for k in ks]
    R = [loop(17.6, 15.6, 0, 2.5), loop(18.6, 16.6, .8, 3), loop(20.6, 18.6, 14, 3.2), loop(22, 20, 14.3, 3.6), loop(22, 20, 16, 3.6), loop(20.9, 18.9, 16, 3.3), loop(20., 18., 14.4, 3.2), loop(17.8, 15.8, 1.6, 2.6)]
    V = [v for q in R for v in q]; F = [tuple(range(8))[::-1], tuple(range(56, 64))] + [(k * 8 + i, k * 8 + (i + 1) % 8, k * 8 + 8 + (i + 1) % 8, k * 8 + 8 + i) for k in range(7) for i in range(8)]; solid(V, F, m, 90.)
    for s in (-1, 1): # ribs pressed into the long walls, a handle on each end
        for x in (-9.5, 0, 9.5): solid([(x + a, s * y, z) for a, y, z in ((-1.6, 16.7, 2), (1.6, 16.7, 2), (1.6, 18.5, 13.4), (-1.6, 18.5, 13.4), (-.8, 17.8, 2.6), (.8, 17.8, 2.6), (.8, 19.5, 12.8), (-.8, 19.5, 12.8))], [f if s < 0 else f[::-1] for f in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))], m, 90.)
        pipe([(s * 19.4, -6, 9), (s * 21.2, -5.4, 8.6), (s * 21.2, 5.4, 8.6), (s * 19.4, 6, 9)], .65, bare(), 6, (.1, 30))

if __name__ == '__main__': run(('Container', 'BeltTray'))
