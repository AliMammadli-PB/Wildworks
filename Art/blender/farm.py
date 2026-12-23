"""Food kept and food grown: a rack for salted meat and fish, a greenhouse with three ages of its plants; and what goes with them: a sheet of glass, the sulfur accumulator.
  blender -b -P Art/blender/farm.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does. Front to +X. Centimetres.
SaltRackFull is only what hangs and lies on SaltRack; GreenhouseCrop1..3 only the plants. Each has the origin of the thing it belongs to."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from places import *
from camping import stick, skin_, lash
from house import nail, widths, window_glass
from power import soften, black_, turned, angle_, flange, bolt, bare, grey, yellow, red, steel, rubber, copper, white, jar, insulator
from island import n2, rusty, salt_
from found import paint, twin, leaf
import life, bmesh
import numpy as N
pieces.clear()
def joined(k): # what was added to parts since k, as one object, taken out of parts
    got = parts[k:]; del parts[k:]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in got]; bpy.context.view_layer.objects.active = got[0]
    if len(got) > 1: bpy.ops.object.join()
    return bpy.context.object
def copies(o, places): # places: (at, turn, size)
    for at, rot, size in places: put(twin(o), at, rot, size)
    bpy.data.objects.remove(o)

# ---- the rack
RODS = ((-27, 157), (0, 160), (27, 157))
@piece('SaltRack')
def f():
    B = 'Beam'; X, Y = 94, 39
    for x in (-X, X):
        for y in (-Y, Y): board((x, y, -6), (x, y, 166), 8, 8, (1, 0, 0), B, .8, .4)
        for z in (30, 86, 150): board((x, -Y - 5.2, z), (x, Y + 5.2, z), 9, 4.5, (1 if x > 0 else -1, 0, 0), B, .5, .3)
        s = 1 if x > 0 else -1; board((x + s * 5.6, -Y, 96), (x + s * 5.6, Y, 146), 6.5, 2.6, (s, 0, 0), 'Board', .4, .3); [bolt((x + s * 6.8, y, z), (s, 0, 0), 1.1) for y, z in ((-Y, 97), (Y, 145))]; [[nail((x + s * 2.4, y + e, z), (s, 0, 0)) for e in (-2, 2)] for y in (-Y, Y) for z in (30, 86, 150)]
    for y in (-Y, Y): board((-X - 6, y, 169), (X + 6, y, 169), 9, 5, (0, 0, 1), B, .6, .4); [board((-X, y + (5.4 if y > 0 else -5.4), z), (X, y + (5.4 if y > 0 else -5.4), z), 9, 3, (0, 1 if y > 0 else -1, 0), 'Board', .4, .4) for z in (30, 86)]
    for y, z in RODS: stick((-101, y, z), (101, y, z + rnd(-1, 1)), 1.75, .8)
    for i in range(9): board((-X - 3, -36 + i * 9, 92.4), (X + 3, -36 + i * 9 + rnd(-.4, .4), 92.4), 5.2, 1.9, (0, 0, 1), 'Board', .3, .3)   # slats: air comes from below too
    for y, d in widths(-41, 41, 14): board((-X - 3, y, 35), (X + 3, y, 35), d - .3, 2.4, (0, 0, 1), 'Board', .3, .2)
    for s in (-1, 1): board((-X - 4, s * 42, 44), (X + 4, s * 42, 44), 17, 2.6, (0, s, 0), 'Board', .4, .3); board((s * (X - 7), -41, 44), (s * (X - 7), 41, 44), 17, 2.6, (s, 0, 0), 'Board', .4, .3)
def cured(old, fog, mix): # meat that has lain in salt: dark, dry, a white bloom on it
    red_ = mix(fog(14, 6, (.4, 1, 1)), (.060, .014, .010), (.20, .050, .030)); fat = fog(5, 6, (.6, 1, 1), .58, .66, 1.); bloom = fog(22, 7, (1, 1, 1), .55, .72); return mix(bloom, mix(fat, red_, (.44, .30, .19)), (.62, .57, .51)), mix(bloom, (.58,) * 3, (.85,) * 3)
def dryfish(): # the trout of life.py, split, salted and dried stiff
    s = life.Sheet(8); life.troutskin(s, False); a = s.img.astype('f4'); L = a.mean(2, keepdims=True); a = (L + (a - L) * .45) * (1.02, .88, .64) * .92 + 14; a += N.clip(s.r.normal(0, 1, a.shape[:2])[..., None] - 1.3, 0, 1) * 60; s.img[:] = N.clip(a, 0, 255); k = len(parts); g = life.Shape(); life.fish(g); g.v = [(x, y * .62 * (1 - .35 * max(0, 1 - abs(z) / 1.2)), z) for x, y, z in g.v]; o = g.done(s.surface('DryFish', k=.7, bump=.04), 'DryFish'); o.data.color_attributes.remove(o.data.color_attributes['Flap']); return joined(k)
def jerky(at, mat, thick=.9, tile=(.12, .6)): return skin_('strip', at, 4, 20, mat, tile, thick)
def meatskins(): # dried flesh: the long threads of it, dark, without the grain of a hide
    g = lambda n, gain, k: once(n, lambda: surface(n, picture(SRC / 'brown_leather/brown_leather_Diffuse.jpg', gain), picture(SRC / 'bark_brown_02/bark_brown_02_nor_gl.jpg', data=True), None, k=k)); return g('JerkyRed', (.92, .34, .24), .5), g('JerkyDark', (.52, .24, .165), .62)
@piece('SaltRackFull')
def f():
    V, F, U = [], [], []; nx, ny = 60, 26; H = lambda x, y: 45.5 + 2.6 * n2(x * .05, y * .05, 2) + 1.1 * n2(x * .16, y * .16, 4) + .5 * n2(x * .5, y * .5, 1)   # the trough full of coarse salt
    for i in range(nx + 1):
        for j in range(ny + 1): x, y = -85.6 + 171.2 * i / nx, -40.6 + 81.2 * j / ny; V.append((x, y, H(x, y))); U.append((x / 60, y / 60))
    F = [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1) for i in range(nx) for j in range(ny)]; salt = once('coarsesalt', lambda: surface('CoarseSalt', white_salt(), picture(SRC / 'sand_01/sand_01_nor_gl.jpg', data=True), None, k=.5)); o = shape('salt', V, F, salt, [[U[v] for v in f] for f in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
    for _ in range(110): x, y, s = rnd(-83, 83), rnd(-38, 38), rnd(.8, 2.1); box((x, y, H(x, y) + s * .25), (s, s, s), salt_(), (rnd(-.5, .5), rnd(-.5, .5), rnd(0, 3)), 40)
    slabs = [] # pieces of meat half sunk in it
    for i in range(9):
        x, y = -70 + 17.6 * i + rnd(-2, 2), (-17 if i % 2 else 17) + rnd(-4, 4); off = Vector((i * 7, 2, 5)); a = rnd(-.5, .5) + pi / 2; R = Matrix.Rotation(a, 3, 'Z'); w = (rnd(13, 17), rnd(7, 9.5), rnd(4.4, 5.6))
        slabs.append(lump(lambda d: Vector((x, y, H(x, y) + 1.2)) + R @ (Vector([math.copysign(abs(c) ** .62, c) * q for c, q in zip(d, w)]) + d * (1.6 * noise.noise(d * 2 + off) + .5 * noise.noise(d * 6 + off))), None, (30, 18)))
    paint(slabs, cured, 'CuredMeat', 1024, own=False, normal=picture(SRC / 'clay_plaster/clay_plaster_nor_gl.jpg', data=True), big=2.); raw, done = meatskins(); fish = dryfish(); places = []
    for i in range(11): places.append(((-80 + 16 * i + rnd(-1.5, 1.5), rnd(-3, 3) + (13 if i % 2 else -15), 95.2), (pi / 2 + rnd(-.06, .06), 0, pi / 2 * (1 if i % 2 else -1) + rnd(-.15, .15)), rnd(1.0, 1.25)))
    y, z = RODS[1]
    for i in range(13): x = -82 + 13.6 * i + rnd(-2, 2); q = rnd(.95, 1.2); places.append(((x, y + rnd(-.6, .6), z - 4.5 - 16 * q), (0, pi / 2 + rnd(-.05, .05), pi / 2 * 0 + rnd(-.5, .5)), q)); lash((x, y, z), 2.0, (1, 0, 0), 2, .4); pipe([(x, y, z - 1.6), (x, y, z - 6.5)], .28, rope_(), 5, (1, 8))
    copies(fish, places)
    for y, z in (RODS[0], RODS[2]): # strips of meat over the outer rods
        for i in range(17):
            x = -84 + 168 * (i + rnd(.3, .7)) / 17; L1, L2, w, q = rnd(20, 36), rnd(16, 32), rnd(3.4, 6.6), rnd(0, 99)
            def at(u, v, x=x, y=y, z=z, L1=L1, L2=L2, w=w, q=q):
                s = (v - L1 / (L1 + L2)) * (L1 + L2); k = 2.1; e = w * (.30 + .70 * sin(pi * min(1, max(0, .05 + v * .90))) ** .8) * (1 + .55 * n2(v * 4, q) + .35 * n2(v * 11, q + 5 * round(u))); X = x + (u - .5) * e + 1.8 * n2(v * 3, q + 9)
                if abs(s) < k * 1.6: return (X, y + k * sin(s / k), z + k * cos(s / k))
                d = 1 if s > 0 else -1; h = abs(s) - k * 1.6; return (X, y + d * (k + .8 * n2(h / 6, q + d) + .05 * h * (u - .5) * 4), z - h)
            jerky(at, raw if rnd(0, 1) < .35 else done)
def white_salt():
    im = picture(SRC / 'sand_01/sand_01_Diffuse.jpg'); w, h = im.size; a = N.empty(w * h * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(-1, 4); L = a[:, :3].mean(1); L = (L - L.mean()) / L.std(); q = N.clip(.86 + .05 * L, 0, 1); a[:, 0], a[:, 1], a[:, 2] = q, q * .985, q * .96; new = bpy.data.images.new('T_CoarseSalt', w, h); new.pixels.foreach_set(a.ravel()); new.pack(); return new
@piece('DriedMeat')
def f(): # a bundle of strips tied with cord, salt still on them
    raw, done = meatskins()
    for i in range(7):
        q, w, L = rnd(0, 99), rnd(4.6, 6.4), rnd(23, 29); row = i % 3 if i < 6 else 1; y0 = (-4.8, .2, 5.)[row] + rnd(-.6, .6); z0 = 1.0 + (0, 1.9, 3.7)[i // 3] + (.25 if row == 1 else 0); a = rnd(-.09, .09)
        def at(u, v, q=q, w=w, L=L, y0=y0, z0=z0, a=a): x = (v - .5) * L; e = w * (.36 + .64 * sin(pi * (.06 + .88 * v)) ** .8) * (1 + .5 * n2(v * 4, q) + .35 * n2(v * 11, q + 5 * round(u))); y = y0 + (u - .5) * e + x * a; return (x, y, z0 + .55 * n2(v * 4, q, u * 1.5) + abs(x / 14) ** 3 * 1.2 * n2(q, u) + .5 * (2 * u - 1) ** 2)
        jerky(at, raw if i in (2, 6) else done, 1.3)
    for x in (-5.6, 5.4): pipe([(x + .5 * sin(a * 2), 8.6 * abs(cos(a)) ** .6 * (1 if cos(a) > 0 else -1), 3. + 3.6 * abs(sin(a)) ** .8 * (1 if sin(a) > 0 else -.82)) for a in [2 * pi * i / 26 for i in range(27)]], .42, rope_(), 7, (.5, 8))
    for s in (-1, 1): pipe(path((5.4, 0, 6.5), (6.5, s * 2.2, 7.4), (7.5, s * 4.6, 6.6), (9, s * 6, 5.3), n=4), .36, rope_(), 6, (.5, 8))
    for _ in range(46): s = rnd(.22, .5); box((rnd(-12, 12), rnd(-7, 7), rnd(4.6, 6.)), (s, s, s), salt_(), (rnd(0, 1), rnd(0, 1), rnd(0, 1)), 40)

# ---- glass
def clear(name, tone, a, k=.05):
    def make(): m = window_glass(); m.name = 'GX_Clear' + name; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*tone, 1); b.inputs['Alpha'].default_value = a; b.inputs['Roughness'].default_value = k; return m
    return once('clear' + name, make)
@piece('Glass')
def f(): # two sheets, one a little askew on the other: green only where one looks into the edge
    face, edge = clear('Sheet', (.62, .74, .70), .24), once('glassedge', lambda: flat('GlassEdge', (.035, .20, .125), .08))
    for z, t, at in ((.0, 0, (0, 0)), (.75, .06, (1.2, -.8))):
        c, s = cos(t), sin(t); P = [(x * c - y * s + at[0], x * s + y * c + at[1]) for x, y in ((-20, -14.7), (-19.7, -15), (19.7, -15), (20, -14.7), (20, 14.7), (19.7, 15), (-19.7, 15), (-20, 14.7))]; n = 8; h = .6
        shape('sheet', [(x, y, z + h) for x, y in P], [tuple(range(n))], face, [[(x / 40, y / 40) for x, y in P]]); shape('edge', [(x, y, z + e) for e in (0, h) for x, y in P], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], edge, [[(0, 0)] * 4] * n)
        shape('rim', [(x * q + at[0] * (1 - q), y * q + at[1] * (1 - q), z + h + .01) for q in (1, .985) for x, y in P], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], edge, [[(0, 0)] * 4] * n)

# ---- the greenhouse
GX, GY, EAVE, RIDGE = 300, 200, 212, 316
roof = lambda y: EAVE + (RIDGE - EAVE) * (1 - abs(y) / GY)
def paintwork(): return rusty('GlassHouse', (188, 196, 184), .20, 1024, .5)
def bar(a, b, w, t, mat, face): # a straight bar: w across, t deep the way it faces
    a, b, n = Vector(a), Vector(b), Vector(face).normalized(); d = (b - a).normalized(); s = d.cross(n).normalized(); n = s.cross(d); q = [(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)]; V = [p + s * x + n * y for p in (a, b) for x, y in q]; L = (b - a).length; F = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)] + [(3, 2, 1, 0), (4, 5, 6, 7)]
    u0 = rnd(0, 3); UV = [[((u0 + i * .06), 0), (u0 + i * .06 + .05, 0), (u0 + i * .06 + .05, L / 90), (u0 + i * .06, L / 90)] for i in range(4)] + [[(0, 0), (.04, 0), (.04, .04), (0, .04)]] * 2; o = shape('bar', V, F, mat, UV); b_ = bmesh.new(); b_.from_mesh(o.data); bmesh.ops.recalc_face_normals(b_, faces=b_.faces); b_.to_mesh(o.data); b_.free(); return o
@piece('Greenhouse')
def f():
    m = paintwork(); glass = clear('Greenhouse', (.60, .68, .64), .17); stone = once('plinth', lambda: ph('concrete_floor_02', (.86, .84, .78), .4)); P0 = 24
    def pane(q): shape('pane', q, [tuple(range(len(q)))], glass, [[(i % 2, i // 2) for i in range(len(q))]])
    # foot: a low wall, open at the door
    for x0, x1, y0, y1 in ((-308, 308, 193, 208), (-308, 308, -208, -193), (293, 308, -193, 193), (-308, -293, 52, 193), (-308, -293, -193, -52)): soften(box(((x0 + x1) / 2, (y0 + y1) / 2, P0 / 2 - 8), (x1 - x0, y1 - y0, P0 + 16), stone, (0, 0, 0), 120), 1.2)
    box((-300, 0, -1), (16, 104, 6), stone, (0, 0, 0), 120)
    xs = [-GX + 60 * i for i in range(11)]
    for s in (-1, 1): # long sides and the roof
        y = s * GY; out = (0, s, 0); slope = Vector((0, s * (RIDGE - EAVE), GY)).normalized()
        for i, x in enumerate(xs): big = i in (0, 5, 10); bar((x, y, P0), (x, y, EAVE), 7 if big else 3.4, 7 if big else 5, m, out); bar((x, y, EAVE), (x, 0, RIDGE), 6 if big else 3.4, 7 if big else 5, m, slope)
        for z, w, t in ((P0 + 2, 6, 4.2), (112, 4, 4.2), (EAVE, 8, 7.8)): bar((-GX, y, z), (GX, y, z), t, w, m, (0, 0, 1))
        mid = Vector((0, y / 2, (EAVE + RIDGE) / 2)); bar(mid + Vector((-GX, 0, -2.4)), mid + Vector((GX, 0, -2.4)), 5, 4, m, slope); pipe([(x_, y + s * 7 + s * 1.5 * cos(0), EAVE + 1) for x_ in (-GX - 8, GX + 8)], 4.6, m, 10, (.4, 90))   # the gutter
        for i in range(10):
            a, b = xs[i] + 1.4, xs[i + 1] - 1.4; pane([(a, y, P0 + 4), (b, y, P0 + 4), (b, y, 110), (a, y, 110)]); pane([(a, y, 114), (b, y, 114), (b, y, EAVE - 3), (a, y, EAVE - 3)]); lo = lambda x, t: Vector((x, y * (1 - t), EAVE + (RIDGE - EAVE) * t)); pane([lo(a, .02), lo(b, .02), lo(b, .49), lo(a, .49)])
            if s > 0 and i in (2, 3, 6, 7): # a window in the roof, propped open
                h = lo(0, .97); d = Vector((0, 1, -.16)).normalized(); L = 108; e = [Vector((x_, h.y, h.z + 2)) + d * k for k in (0, L) for x_ in (a, b)]; pane([e[0], e[1], e[3], e[2]]); up = Vector((0, .16, 1)); [bar(p, q, 4, 3, m, up) for p, q in ((e[0], e[1]), (e[2], e[3]), (e[0], e[2]), (e[1], e[3]))]; c = (e[2] + e[3]) / 2; rod(c, lo((a + b) / 2, .52), .9, steel(), 6)
            else: pane([lo(a, .51), lo(b, .51), lo(b, .98), lo(a, .98)])
    soften(box((0, 0, RIDGE + 3), (2 * GX + 12, 16, 4), m, (0, 0, 0), 90), 1.2)
    for e in (-1, 1): # the ends
        x = e * GX; out = (e, 0, 0); ys = [-200, -150, -100, -50, 50, 100, 150, 200]
        for y in ys: bar((x, y, P0 if abs(y) != 50 or e > 0 else 0), (x, y, roof(y) - 2), 6 if abs(y) == 50 else 3.4, 6, m, out)
        for y0, y1 in ((-200, -50), (50, 200)) if e < 0 else ((-200, 200),): bar((x, y0, 112), (x, y1, 112), 4, 4.8, m, out); bar((x, y0, P0 + 2), (x, y1, P0 + 2), 5, 4.8, m, out)
        bar((x, -200, EAVE), (x, 200, EAVE), 6, 7, m, out); bar((x, 0, EAVE), (x, 0, RIDGE), 3.4, 5, m, out)
        for y0, y1 in zip([-200, -150, -100, -50, 0, 50, 100, 150], [-150, -100, -50, 0, 50, 100, 150, 200]):
            a, b = y0 + 1.6, y1 - 1.6; pane([(x, a, EAVE + 3), (x, b, EAVE + 3), (x, b, max(roof(b) - 3, EAVE + 3.1)), (x, a, max(roof(a) - 3, EAVE + 3.1))]); door = abs(y0 + y1) < 60
            if e < 0 and door: continue
            pane([(x, a, 114), (x, b, 114), (x, b, EAVE - 3), (x, a, EAVE - 3)])
            if e > 0 and (door or y0 == 100): continue
            pane([(x, a, P0 + 4), (x, b, P0 + 4), (x, b, 110), (x, a, 110)])
    # the door, folded back against the front
    x = -GX - 9; [bar((x, y, 6), (x, y, 208), 7, 4, m, (-1, 0, 0)) for y in (57, 151)]; [bar((x, 57, z), (x, 151, z), w, 4, m, (-1, 0, 0)) for z, w in ((9, 8), (74, 6), (206, 6))]; box((x, 104, 41), (1.2, 88, 60), m, (0, 0, 0), 90); pane([(x, 61, 78), (x, 147, 78), (x, 147, 202), (x, 61, 202)]); [box((x + 3, 54, z), (7, 6, 10), bare()) for z in (30, 180)]
    for s in (-1, 1): rod((x + s * 2, 144, 98), (x + s * 7, 144, 98), .8, steel(), 8); rod((x + s * 7, 136, 98), (x + s * 7, 146, 98), 1., steel(), 8)
    # behind: a mouth for the belt (80 wide, z 26 to 92) with rubber strips, a socket for the pipe (y 125, z 60)
    x = GX; tin = grey(); [box((x, y, z), (2, w, h), tin, (0, 0, 0), 90) for y, z, w, h in ((0, 101, 94, 18), (-43.5, 59, 7, 66), (43.5, 59, 7, 66), (125, 68, 47, 84))]
    for y in (-41, 41): soften(box((x + 5, y, 59), (22, 3, 70), yellow()), .6)
    soften(box((x + 5, 0, 94), (22, 85, 3), yellow()), .6); soften(box((x + 5, 0, 25.5), (24, 85, 3), bare()), .6); [box((x - 2, -35.5 + i * 10.1, 66 + .6 * (i % 2)), (.7, 9.7, 53), rubber(), (0, rnd(-.05, .05), 0)) for i in range(8)]
    turned((x - 6, 125, 60), [(10, 0), (10, 16)], tin, (1, 0, 0), 24); flange((x + 8, 125, 60), (1, 0, 0)); water = once('waterpipe', lambda: rusty('WaterPipe', (96, 104, 104), .3, 1024))
    pipe(path((x - 6, 125, 60), (x - 16, 125, 62), (x - 18, 125, 74), (x - 18, 125, 196), (x - 26, 125, 206), (x - 40, 125, 206), n=6), 3., water, 10, (.3, 60)); pipe([(x - 40, 125, 206), (-262, 125, 206)], 2.4, water, 10, (.3, 60)); pipe([(x - 40, 125, 206), (x - 40, -125, 206)], 2.4, water, 10, (.3, 60)); pipe([(x - 40, -125, 206), (-262, -125, 206)], 2.4, water, 10, (.3, 60)); lump(lambda d: Vector((x - 40, 125, 206)) + d * 4, water, (12, 8)); lump(lambda d: Vector((x - 40, -125, 206)) + d * 4, water, (12, 8)); turned((x - 21, 125, 120), [(1, 0), (1, 4), (7, 4), (7, 5.4), (1, 5.4)], red(), (-1, 0, 0), 16)
    for y in (-125, 125):
        for i in range(5): xx = -230 + i * 110; rod((xx, y, 204), (xx, y, 196), 1., bare(), 8); turned((xx, y, 190), [(3.6, 0), (3.4, 1.6), (1, 6)], bare(), n=12)
        for xx in (-240, 0, 200): rod((xx, y, 208), (xx, y, roof(y) - 4), .5, steel(), 5)
    # two beds of earth in boards, a way of slats between them
    earth = once('bedearth', lambda: ph('brown_mud_03', (.62, .52, .44), .1))
    for s in (-1, 1):
        x0, x1, y0, y1 = -268, 252, 62, 188
        for z in (8, 26): [board((x0, s * y, z), (x1, s * y, z), 17.4, 4, (0, 1, 0), 'Board', .5, .4) for y in (y0, y1)]; [board((x_, s * y0, z), (x_, s * y1, z), 17.4, 4, (1, 0, 0), 'Board', .5, .3) for x_ in (x0, x1)]
        for x_ in (x0 + 5, -95, 85, x1 - 5): [board((x_, s * (y + e), -8), (x_, s * (y + e), 38), 7, 7, (1, 0, 0), 'Beam', .6, .2) for y, e in ((y0, 5), (y1, -5))]
        nx, ny = 86, 24; V = [(x0 + 2 + (x1 - x0 - 4) * i / nx, s * (y0 + 2 + (y1 - y0 - 4) * j / ny)) for i in range(nx + 1) for j in range(ny + 1)]; V = [(x_, y, 27 + 4.5 * max(0, cos((abs(y) - 96) / 58 * 2 * pi)) + 1.6 * n2(x_ * .06, y * .06, s) + 1.0 * n2(x_ * .22, y * .22, s)) for x_, y in V]; F = [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1)[::s] for i in range(nx) for j in range(ny)]
        o = shape('earth', V, F, earth, [[(V[v][0] / 110, V[v][1] / 110) for v in f] for f in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
    for i in range(37): board((-284 + i * 14.6, -46, 2.4), (-284 + i * 14.6 + rnd(-.8, .8), 46, 2.4), 11.5, 2.2, (0, 0, 1), 'Board', .3, .3)
    for y in (-32, 32): board((-290, y, -.6), (250, y, -.6), 7, 4, (0, 0, 1), 'Tarred', .4, .2)
SPOTS = [(-234 + 52 * i, s * y) for s in (-1, 1) for y in (96, 154) for i in range(10)]
def bush(high, stems, leaves, size, fruit): # one plant: shoots out of one root, leaves along them, berries where the leaves sit
    k = len(parts); twig = once('twig', lambda: ph('bark_brown_02', (.72, .80, .42), .1)); blue = flat('Berry', (.035, .045, .16), .32) if 'berry' not in mats else mats['berry']; mats['berry'] = blue
    for i in range(stems):
        a = i * 2 * pi / stems + rnd(-.4, .4); r, h = high * rnd(.30, .55), high * rnd(.75, 1.08); q = path((0, 0, -2), (r * .35 * cos(a), r * .35 * sin(a), h * .5), (r * cos(a), r * sin(a), h), n=6); pipe(q, lambda t: (.18 + high * .011) * (1 - .65 * t), twig, 5, (.3, 9))
        for j in range(leaves): t = (j + 1) / leaves; p = q[min(len(q) - 1, int((.22 + .78 * t) * (len(q) - 1)))]; b = a + j * 2.4 + rnd(-.4, .4); leaf(p, (cos(b), sin(b), rnd(.0, .7)), (0, 0, 1), size * rnd(.75, 1.2), rnd(.15, .5))
        for c in range(fruit): # a cluster hanging out from under the leaves
            p = q[rndint(len(q) // 2, len(q) - 1)]; b = a + rnd(-.9, .9); c0 = p + Vector((cos(b), sin(b), 0)) * size * rnd(.5, .85) + Vector((0, 0, -1.5)); pipe([p, c0], .16, twig, 3, (.3, 9)); [lump(lambda d, w=c0 + Vector((rnd(-1.5, 1.5), rnd(-1.5, 1.5), rnd(-2, .6))), s=rnd(.85, 1.15): w + d * s, blue, (6, 4)) for _ in range(5)]
    return joined(k)
def rndint(a, b): return random.randint(a, b)
def crop(*how):
    kinds = [bush(*how) for _ in range(4)]; r = random.Random(5); at = {i: [] for i in range(4)}
    for i, (x, y) in enumerate(SPOTS): at[r.randrange(4)].append(((x + r.uniform(-4, 4), y + r.uniform(-4, 4), 30.5), (r.uniform(-.06, .06), r.uniform(-.06, .06), r.uniform(0, 6.3)), r.uniform(.85, 1.15)))
    for i, o in enumerate(kinds): copies(o, at[i])
@piece('GreenhouseCrop1')
def f(): crop(9, 2, 3, 5.5, 0)
@piece('GreenhouseCrop2')
def f(): crop(30, 5, 8, 8.5, 0)
@piece('GreenhouseCrop3')
def f(): crop(46, 6, 9, 9.5, 1)

# ---- the sulfur accumulator: Battery of power.py, larger, three floors of jars, marked yellow
def letter(text, at, out, high, mat): # cut from sheet metal, standing a little off the plate
    c = bpy.data.curves.new('t', 'FONT'); c.body = text; c.size = high * .01 * 1.38; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .0025; c.resolution_u = 6; o = bpy.data.objects.new('t', c); sc.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.materials.clear(); me.materials.append(mat)
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    me.uv_layers[0].name = 'UVMap'; n = Vector(out); u = Vector((0, 0, 1)); s = u.cross(n); me.transform(Matrix.Translation(Vector(at) * .01) @ Matrix((s, u, n)).transposed().to_4x4()); q = bpy.data.objects.new('letter', me); sc.collection.objects.link(q); parts.append(q); return q
@piece('BatteryS')
def f():
    blue_ = rusty('Blue', (44, 84, 112), .24, 1024); W, D, H = 92, 44, 212; acid = once('acidjar', lambda: flat('JarSulfur', (.56, .47, .16), .24))
    for x in (-1, 1):
        for y in (-1, 1): angle_((x * W, y * D, 0), (x * W, y * D, H), 8, blue_, out=(-x, -y)); box((x * (W - 5), y * (D - 5), 1), (17, 17, 2), bare()); bolt((x * (W - 10), y * (D - 10), 2), (0, 0, 1), 1.6)
    for k, z in enumerate((14, 70, 126)):
        for y in (-1, 1): box((0, y * (D - 1), z), (2 * W - 1, 2.4, 8), blue_)
        for i in range(12): box((-85 + i * 15.4, 0, z + 3.6), (9, 2 * D - 3, 1.6), blue_)
        for row in (-1, 1):
            for i in range(6):
                x, y = -75 + i * 30, row * 21; b = z + 4.6; soften(box((x, y, b + 17), (27, 36, 34), acid), 1.8); soften(box((x, y, b + 35.8), (27.8, 36.8, 4), black_()), 1.); box((x, y, b + 13), (27.2, 36.3, 3.2), yellow()); [box((x + j * 3.3, y, b + 24), (.6, 36.2, 14), bare()) for j in (-3, -1, 1, 3)]
                for s in (-1, 1): turned((x + s * 8, y, b + 37.8), [(2.6, 0), (2.6, 3.6), (1.7, 3.6), (1.7, 6)], copper() if s > 0 else grey(), n=12)
                turned((x, y, b + 37.8), [(2.8, 0), (2.8, 2.2), (2, 3)], yellow(), n=10)
                if i < 5: box((x + 15, y, b + 42.4), (19, 4, 1.2), copper())
        pipe(path((-83, -21, z + 46), (-95, -12, z + 48), (-95, 12, z + 48), (-83, 21, z + 46), n=5), 1.7, rubber(), 8, (.1, 30))
        if k < 2: pipe(path((83, 21, z + 46), (98, 23, z + 52), (98, 23, z + 88), (83, 21, z + 102), n=5), 1.7, rubber(), 8, (.1, 30))
    pipe(path((83, -21, 172), (96, -24, 176), (90, -24, 184), n=5), 2., rubber(), 8, (.1, 30)); soften(box((0, 0, 200), (2 * W + 8, 2 * D + 8, 40), grey()), 1.4); soften(box((0, 0, 222), (2 * W + 16, 2 * D + 18, 3.6), yellow()), .9)
    for s in (-1, 1): [box((s * (W + 4.8), 0, 187 + i * 5), (1.8, 66, 1.4), bare(), (0, s * .6, 0)) for i in range(6)]
    for s in (-1, 1):
        y = s * (D + 4.6); box((0, y - s * .2, 200), (166, .8, 34), grey())
        for x in (-70, -46): turned((x, y, 203), [(9, 0), (9, 1.8), (7.6, 1.8)], bare(), (0, s, 0), 28); turned((x, y + s * 1.84, 203), [(7.6, 0), (7.6, .06)], white(), (0, s, 0), 28); box((x + 2, y + s * 2.1, 205), (7, .2, .7), black_(), (0, -.7, 0))
        o = box((0, y + s * .5, 200), (26, 1., 26), yellow(), (0, pi / 4, 0)); soften(o, .4); [box((0, y + s * 1.0, 200), (24 - 0, .5, 24), black_(), (0, pi / 4, 0)), box((0, y + s * 1.15, 200), (22, .6, 22), yellow(), (0, pi / 4, 0))]; letter('S', (0, y + s * 1.6, 200), (0, s, 0), 17, black_())
        for i, m in enumerate((red, yellow, yellow)): turned((30 + i * 11, y, 206), [(2.6, 0), (2.6, 1), (2, 2.2)], m(), (0, s, 0), 14)
        box((70, y, 200), (12, 1.4, 28), bare()); box((70, y + s * 3, 206), (4, 6, 14), red())
    for y in (-20, 20): insulator((0, y, 234), 1.5)
if __name__ == '__main__': run(('SaltRackFull', 'GreenhouseCrop'))
