"""What runs on the island's roads and over them: a small old truck, its stop, a cable way, a motor boat. No real make; the numbers and names are left out.
  blender -b -P Art/blender/road.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
The bodies are carved out of a field of distances (Solid), so that their panels run into each other as pressed steel does. Front to +X. Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from places import *
from house import nail, widths
from power import soften, black_, turned, angle_, flange, bolt, sharp, bare, grey, green, yellow, red, steel, rubber
from island import n2, chain
import numpy as N
from scipy.ndimage import map_coordinates
from skimage.measure import marching_cubes
pieces.clear()
def rbox(X, Y, Z, x, y, z, r): # a box with round edges; x, y, z: from, to
    q = [N.abs(A - (a + b) / 2) - (b - a) / 2 + r for A, (a, b) in zip((X, Y, Z), (x, y, z))]; return N.sqrt(sum(N.maximum(t, 0) ** 2 for t in q)) + N.minimum(N.maximum(N.maximum(q[0], q[1]), q[2]), 0) - r
def rrect(A, B, a, b, r): p, q = N.abs(A - (a[0] + a[1]) / 2) - (a[1] - a[0]) / 2 + r, N.abs(B - (b[0] + b[1]) / 2) - (b[1] - b[0]) / 2 + r; return N.hypot(N.maximum(p, 0), N.maximum(q, 0)) + N.minimum(N.maximum(p, q), 0) - r
def join(a, b, k): h = N.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
class Solid: # half of a body (Y over 0) on a grid; the other half is its picture in the mirror
    def __init__(s, x, y, z, step): s.o = (x[0], y[0], z[0]); s.h = step; s.X, s.Y, s.Z = N.meshgrid(*[N.arange(a, b + step, step, dtype='f4') for a, b in (x, y, z)], indexing='ij')
    def skin(s, D, mat, tris, tile=250., only=None, out=1.):
        V, F, _, _ = marching_cubes(D, 0., spacing=(s.h,) * 3); g = [N.gradient(D, axis=i) for i in range(3)]; c = (V / s.h).T; M = N.stack([map_coordinates(q, c, order=1, mode='nearest') for q in g], 1); M /= N.linalg.norm(M, axis=1, keepdims=True) + 1e-9; V = V + s.o; e = V[F]; n = N.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
        if (n * M[F[:, 0]]).sum() < 0: F = F[:, ::-1]
        if only is not None: F = F[only(V[F].mean(1))]; used, i = N.unique(F, return_inverse=True); F = i.reshape(-1, 3); V = V[used]
        k = len(V); W = V * (1, -1, 1); F = N.concatenate([F, F[:, ::-1] + k]); V = N.concatenate([V, W]); o = mesh('solid', V.tolist(), F.tolist(), mat, [(0, 0)] * (3 * len(F))); parts.append(o); bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.object.mode_set(mode='OBJECT'); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, tris / len(o.data.polygons)); m.use_symmetry = True; m.symmetry_axis = 'Y'; bpy.ops.object.modifier_apply(modifier='d')
        me = o.data; v = N.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) * 100; side = N.where(v[:, 1:2] < 0, -1., 1.); q = N.abs(v) * (1, 1, 1); q = N.concatenate([v[:, :1], N.abs(v[:, 1:2]), v[:, 2:]], 1); c = ((q - s.o) / s.h).T; M = N.stack([map_coordinates(a, c, order=1, mode='nearest') for a in g], 1) * out; M[:, 1:2] *= side; M /= N.linalg.norm(M, axis=1, keepdims=True) + 1e-9
        f = N.empty(len(me.polygons) * 3, 'f'); me.polygons.foreach_get('normal', f); f = N.abs(f.reshape(-1, 3)); ax = f.argmax(1); l = N.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', l); p = v[l].reshape(-1, 3, 3); uv = N.where((ax == 2)[:, None, None], p[:, :, :2], N.where((ax == 1)[:, None, None], p[:, :, (0, 2)], p[:, :, (1, 2)])) / tile; me.uv_layers[0].data.foreach_set('uv', uv.astype('f').ravel()); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set_from_vertices(M.tolist()); return o
def ring(at, r0, r1, mat, axis=(0, 1, 0), n=32, m=10): # a hoop: r0 to its middle, r1 thick
    at, w = Vector(at), Vector(axis).normalized(); u = w.orthogonal().normalized(); v = w.cross(u); return pipe([at + (u * cos(a) + v * sin(a)) * r0 for a in [k * 2 * pi / n for k in range(n + 1)]], r1, mat, m, (.1, 90))
def chrome(): return once('chrome', lambda: flat('OldChrome', (.50, .49, .46), .30, 1.))
def leather(): return once('seat', lambda: ph('brown_leather', (.62, .52, .44), .35))
def lampglass(): return once('lampglass', lambda: flat('LampGlass', (.72, .72, .66), .12))
def redglass(): return once('redglass', lambda: flat('RedGlass', (.42, .02, .015), .18))

# ---- the truck: 4.4 m; its middle between the axles, x 135 and -135, on the road
AX, WR = 135., 37.
def truck():
    s = Solid((-70, 206), (0, 98), (36, 198), 1.4); X, Y, Z = s.X, s.Y, s.Z; paint_ = rusty('TruckGreen', (92, 122, 108), .27)
    t = N.clip((Z - 116) / 72, 0, 1.2); cabin = rbox(X, Y, Z, (-62, 60), (-80, 80), (50, 126), 9); fx, bx, hy = 52 - 25 * t, -61 + 7 * t, 75 - 10 * t; u = (X - bx) / (fx - bx) * 110; top = rbox(u, Y / hy * 70, Z, (0, 110), (-70, 70), (90, 188), 15) * .9; cab = join(cabin, top, 7)
    k = N.clip((X - 55) / 125, 0, 1); nose = rbox(X, Y / (46 - 13 * k ** 1.5) * 40, Z - 2 - 14 * (1 - k) ** .8 * (Z > 0) + 13 * N.clip((X - 150) / 32, 0, 1) ** 2, (40, 183), (-40, 40), (52, 116), 17); body = join(cab, nose, 7)
    arch = lambda r, x=AX: N.hypot(X - x, Z - WR) - r; wing = rbox(X - .10 * (Z - 60), Y + .0008 * (X - AX) ** 2, Z + .0042 * N.maximum(X - 128, 0) ** 2 + .0026 * N.maximum(118 - X, 0) ** 2, (62, 196), (30, 90), (30, 95), 19); body = join(body, wing, 9); body = N.maximum(body, -N.maximum(arch(45.5), 47 - Y)); step_ = rbox(X, Y, Z, (-62, 84), (60, 89), (42, 47), 2); body = join(body, step_, 5)
    bowl = N.hypot(N.hypot(Y - 65, Z - 79.5), N.maximum(N.abs(X - 172) - 12, 0)) - 12.2; body = join(body, N.maximum(bowl, X - 185), 5)
    inner = join(rbox(X, Y, Z, (-58.5, 56), (-76.5, 76.5), (53, 126), 7), rbox(u, Y / hy * 70, Z, (4, 106), (-66.5, 66.5), (90, 184.5), 13) * .9, 7); hood = rbox(X, Y, Z, (60, 178), (-30, 30), (30, 104), 10); body = N.maximum(body, -inner); body = N.maximum(body, -hood); body = N.maximum(body, -(rbox(X, Y, Z, (80, 172), (48, 84), (20, 80), 14)))
    side = rrect(X - .10 * (Z - 140) * (X > -10), Z, (-45, 30), (122, 166), 7); front = rrect(Y, Z, (3.5, 58), (124, 167), 8); back = rrect(Y, Z, (-34, 34), (130, 163), 9);
    door = rrect(X, Z, (-49, 45), (52, 173), 9); outer = body.copy(); body = N.maximum(body, -N.where((Y > 55) & (Z < 167) & (N.abs(body) < 3), N.abs(door) - .7, 9)); lid = N.abs(Z - (103 - 6 * k)) - .7; body = N.maximum(body, -N.where((X > 62) & (Y > 24) & (X < 172), lid, 9)); body = N.maximum(body, -N.where((N.abs(X - 61.5) < .75) & (Z > 98), -.7, 9)) # the gaps of door and bonnet
    holes = N.minimum(N.minimum(N.where(Y > 45, side, 9), N.where(X > 10, front, 9)), N.where(X < -45, back, 9)); swell = N.where(N.abs(holes) < 3.2, 1.1 * N.cos(N.clip(holes, 0, 3.2) / 3.2 * pi / 2), 0) * (outer > -4); cabw = N.maximum(body - swell, -holes); s.skin(cabw.astype('f4'), paint_, 52000)
    pane = (cab + 2.2).astype('f4'); inside = lambda p: ((p[:, 1] > 45) & (rrect(p[:, 0] - .10 * (p[:, 2] - 140) * (p[:, 0] > -10), p[:, 2], (-45, 30), (122, 166), 7) < .8)) | ((p[:, 0] > 10) & (rrect(p[:, 1], p[:, 2], (3.5, 58), (124, 167), 8) < .8)) | ((p[:, 0] < -45) & (rrect(p[:, 1], p[:, 2], (-34, 34), (130, 163), 9) < .8)); s.skin(pane, window_glass_(), 1500, only=inside)
    # the face: bars, lamps, bumper
    soften(box((181.5, 0, 82), (3, 58, 36), black_()), 1); [soften(box((184.5 - abs(i - 3) * .35, 0, 66 + i * 5.3), (3.4, 60 - i * 1.6, 2.3), chrome()), .8) for i in range(7)]; soften(box((185.5, 0, 82.5), (3, 3.4, 42), chrome()), .8); pipe(path((60, 0, 119.5), (110, 0, 116.5), (150, 0, 111), (176, 0, 101), n=6), 1.0, chrome(), 8)
    for sy in (-1, 1): # headlamps in the wings, side lamps, mirrors, handles, wipers
        turned((184, sy * 65, 80), [(6, -8), (11.6, 0), (12.6, 4), (12.8, 6.5), (11.2, 8.4), (10.5, 6.6), (8.4, 3.6), (5, 2), (1.8, 1.7)], chrome(), (1, 0, -.04), 28); turned((184, sy * 65, 80), [(1.5, 1.6), (1.5, 4), (.9, 5.2)], lampglass(), (1, 0, -.04), 10); turned((184, sy * 65, 80), [(10.9, 7.6), (9.4, 9.2), (6, 10.4), (.4, 11)], window_glass_(), (1, 0, -.04), 28)   # a dish, its bulb, a bowed glass; turned((186, sy * 73, 60), [(4.2, 0), (4.2, 2.6), (3, 3.8)], once('amber', lambda: flat('AmberGlass', (.62, .24, .02), .2)), (1, 0, 0), 16)
        pipe(path((42, sy * 74, 128), (50, sy * 90, 131), (50, sy * 96, 142), n=5), .8, chrome(), 8); turned((49, sy * 97, 145), [(7.6, 0), (7.6, 1.6), (6.4, 2.8)], chrome(), (1, 0, 0), 20); turned((48.9, sy * 97, 145), [(7, 0), (7, .3)], once('mirror', lambda: flat('Mirror', (.75, .77, .78), .04, 1.)), (-1, 0, 0), 20)
        soften(box((-36, sy * 82.6, 108), (15, 1.6, 2.2), chrome()), .6); [turned((-41 + d, sy * 79.5, 108), [(1.2, 0), (1.2, 3)], chrome(), (0, sy, 0), 8) for d in (0, 10)]; [soften(box((46.5, sy * 80.4, z), (2.4, 2, 7), chrome()), .6) for z in (72, 112)]
        rod((43.5, sy * 24, 127), (35, sy * 40, 150), .5, black_(), 6); soften(box((10, sy * 80, 47.6), (134, 14, .8), rubber()), .3)
    b = path((186, -92, 48), (199, -60, 48), (203, 0, 48), (199, 60, 48), (186, 92, 48), n=8); [pipe([Vector((p[0], p[1], 48 + d)) for p in b], 3.6, grey(), 10, (.1, 250)) for d in (-4.5, 0, 4.5)]; [soften(box((190, sy * 31, 47), (22, 5, 9), bare()), .7) for sy in (-1, 1)]; soften(box((206.6, 30, 49), (1, 34, 11), white_()), .3)
    # the frame, axles, springs, engine from below, exhaust
    [soften(box((-14, sy * 36, 50), (398, 6, 12), black_()), .8) for sy in (-1, 1)]; [soften(box((x, 0, 50), (7, 70, 9), black_()), .8) for x in (-196, -150, -100, -40, 30, 100, 170)]
    for x in (AX, -AX): rod((x, -58, WR), (x, 58, WR), 4.2, bare(), 14); [pipe([(x - 50, sy * 44, 47), (x - 25, sy * 44, 40 - d * 1.8), (x, sy * 44, 38.5 - d * 1.8), (x + 25, sy * 44, 40 - d * 1.8), (x + 50, sy * 44, 47)][d:5 - d] if d < 2 else [(x - 14, sy * 44, 35), (x + 14, sy * 44, 35)], 1.1, bare(), 6, flat_=2.6) for sy in (-1, 1) for d in range(3)]; [turned((x, sy * 52, WR), [(15, 0), (16, 2), (16, 8), (12, 9)], bare(), (0, sy, 0), 24) for sy in (-1, 1)]
    lump(lambda q: Vector((-AX, 3, WR)) + Vector((q.x * 15, q.y * 13, q.z * 14)), bare(), (20, 14)); rod((-AX + 10, 0, 40), (20, 0, 52), 3.4, bare(), 12); soften(box((112, 0, 66), (76, 34, 46), bare()), 4); soften(box((48, 0, 56), (52, 26, 24), bare()), 4); soften(box((-85, 60, 50), (62, 30, 22), black_()), 4); pipe(path((90, -24, 44), (40, -28, 38), (-60, -28, 38), (-120, -28, 52), (-170, -30, 50), (-215, -44, 46), n=5), 2.6, bare(), 10); turned((-52, -28, 38), [(3, 0), (8, 3), (8, 50), (3, 53)], bare(), (1, 0, 0), 16)
    # inside: floor, bench, board, wheel, levers
    soften(box((-4, 0, 54), (112, 150, 3), black_()), .5); soften(box((-30, 0, 76), (46, 140, 15), leather()), 5); soften(box((-52, 0, 107), (12, 140, 52), leather()), 5); soften(box((-30, 0, 62), (40, 134, 14), black_()), 1); soften(box((45, 0, 113), (18, 150, 20), paint_), 4); [turned((35.8, y, 115), [(r_, 0), (r_, 1), (r_ - .8, 1.6)], chrome(), (-1, 0, .15), 24) for y, r_ in ((34, 7), (17, 4.5), (51, 4.5))]; [turned((34.7, y, 115.2), [(r_, 0), (r_, .3)], once('dial', lambda: flat('Dial', (.62, .60, .52), .4)), (-1, 0, .15), 24) for y, r_ in ((34, 6), (17, 3.6), (51, 3.6))]
    a = Vector((-.86, 0, .50)); c = Vector((14, 34, 118)); rod(c - a * 48, c, 2.1, black_(), 10); turned(c - a * 2, [(5, 0), (6, 2), (4, 5)], black_(), a, 20); ring(c + a * 2, 19.5, 1.35, black_(), a, 36, 8); u_ = a.orthogonal().normalized(); v_ = a.cross(u_); [rod(c + a, c + a * 2 + (u_ * cos(q) + v_ * sin(q)) * 19, .9, chrome(), 8) for q in (.5, .5 + 2 * pi / 3, .5 + 4 * pi / 3)]
    pipe(path((30, 4, 55), (24, 4, 78), (8, 4, 96), n=5), 1., bare(), 8); lump(lambda q: Vector((7, 4, 97.5)) + q * 3, black_(), (12, 8)); [soften(box((38, y, 64), (3, 6, 9), rubber(), (0, .5, 0)), .8) for y in (24, 37, 50)]
    # the bed: beams, boards, stakes, a tail board
    Z0, B, x0, x1 = 80, 92, -222, -68; [board((x, -B, Z0 - 13), (x, B, Z0 - 13), 9, 9, (0, 0, 1), 'Tarred', .6, .2) for x in (-212, -178, -92, -76)]; [board((x0, sy * 36, Z0 - 21), (x1, sy * 36, Z0 - 21), 7, 8, (0, 0, 1), 'Tarred', .6, .2) for sy in (-1, 1)]
    for y, d in widths(-B, B, 18): board((x0, y, Z0 - 6.5), (x1, y, Z0 - 6.5), d - rnd(.3, .9), 4, (0, 0, 1), 'Beam', .4, .3)
    for sy in (-1, 1):
        for i in range(3): board((x0 + 1, sy * (B + 1.5), Z0 + 4 + i * 16.5), (x1 - 1, sy * (B + 1.5), Z0 + 4 + i * 16.5), 15 - rnd(0, .8), 2.6, (0, sy, 0), 'Board', .4, .3)
        for x in (-206, -170, -122, -82): soften(box((x, sy * (B + 4.2), Z0 + 11), (6, 2.2, 66), black_()), .5); [bolt((x, sy * (B + 5.2), Z0 + 4 + i * 16.5 + e), (0, sy, 0), 1.2) for i in range(3) for e in (-4, 4)]
        arc = [(-AX + 48 * cos(q), WR + 48 * sin(q)) for q in [pi * (.04 + .92 * i / 20) for i in range(21)]]; V = [(x, sy * y, min(z + d, Z0 - 19.5 + d)) for x, z in arc for y, d in ((58, 0), (91, 0), (91, .8), (58, .8))]; F = [(i * 4 + a_, i * 4 + b_, i * 4 + 4 + b_, i * 4 + 4 + a_) for i in range(20) for a_, b_ in ((0, 1), (1, 2), (2, 3), (3, 0))]; solid(V, F if sy < 0 else [f[::-1] for f in F], black_())
        soften(box((x0 - 1, sy * 70, 62), (4, 22, 9), black_()), .8); turned((x0 - 3, sy * 74, 62), [(4, 0), (4, 1.6), (2.6, 2.6)], redglass(), (-1, 0, 0), 18); turned((x0 - 3, sy * 64.5, 62), [(3.2, 0), (3.2, 1.4), (2, 2.2)], redglass(), (-1, 0, 0), 18)
    for i in range(3): board((x1 + 1.5, -B, Z0 + 4 + i * 16.5), (x1 + 1.5, B, Z0 + 4 + i * 16.5), 15.4, 2.6, (1, 0, 0), 'Board', .4, .3); board((x0 - 1.5, -B + .5, Z0 + 4 + i * 16.5), (x0 - 1.5, B - .5, Z0 + 4 + i * 16.5), 15 - rnd(0, .8), 2.6, (-1, 0, 0), 'Board', .4, .3)
    for y in (-64, 0, 64): soften(box((x0 - 4, y, Z0 + 14), (2.2, 6, 58), black_()), .5)
    for sy in (-1, 1): chain([Vector((x0 - 3, sy * (B - 4), Z0 + 44)), Vector((x0 - 6, sy * (B + 2), Z0 + 34)), Vector((x0 + 4, sy * (B + 6), Z0 + 36))], bare(), .5, 4.5)
def window_glass_(): return once('truckglass', lambda: (lambda m: (setattr(m, 'name', 'GX_ClearTruck'), m)[1])(window_glass()))
pieces['Truck'] = truck
def tread(at, R, w, mat, n=40): # a wheel about Y: a tyre with blocks, a pressed disc, five nuts
    prof = [(.60, -.40), (.66, -.47), (.80, -.50), (.92, -.47), (.975, -.40), (.985, 0), (.975, .40), (.92, .47), (.80, .50), (.66, .47), (.60, .40)]; m = 60; V = [(R * r * cos(a), w * y, R * r * sin(a)) for a in [i * 2 * pi / m for i in range(m)] for r, y in prof]; k = len(prof); F = [(i * k + j, i * k + j + 1, ((i + 1) % m) * k + j + 1, ((i + 1) % m) * k + j) for i in range(m) for j in range(k - 1)]; o = shape('tyre', V, F, mat, [[(0, 0)] * 4] * len(F)); o.data.polygons.foreach_set('use_smooth', [True] * len(F)); import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free()
    if (o.data.polygons[4].normal.dot(o.data.polygons[4].center)) < 0: o.data.flip_normals()
    for i in range(n):
        for sy in (-1, 1): a = (i + .25 * sy) * 2 * pi / n; soften(box((R * .985 * cos(a), sy * w * .27, R * .985 * sin(a)), (R * 2 * pi / n * .62, w * .40, 2.6), mat, (0, -a + pi / 2, sy * .32)), .35)
        a = (i + .5) * 2 * pi / n; soften(box((R * .984 * cos(a), 0, R * .984 * sin(a)), (R * 2 * pi / n * .5, w * .15, 2.4), mat, (0, -a + pi / 2, 0)), .3)
def wheel():
    tread((0, 0, 0), WR, 17, once('tyre', lambda: flat('Tyre', (.028, .027, .026), .88))); m = rusty('TruckCream', (186, 176, 148), .34, 1024); r = WR * .61
    turned((0, -7.4, 0), [(r + .6, 0), (r, 1), (r - 1.2, 4), (r - 1.6, 9), (r - 1.0, 13.6), (r + .6, 14.8)], m, (0, 1, 0), 48); o = turned((0, 0, 0), [(r - 1.4, 0), (r - 5, .8), (r - 7.5, 3.6), (9, 4.2), (7.6, 2.6), (6.8, 2.6), (6.6, 7.5), (5.6, 8.6), (.4, 9)], m, (0, 1, 0), 48); turned((0, -.6, 0), [(r - 1.4, 0), (4, 0)], bare(), (0, -1, 0), 32); [bolt((8.6 * cos(a), 3.4, 8.6 * sin(a)), (0, 1, 0), 1.3) for a in [i * 2 * pi / 5 for i in range(5)]]; rod((r - 1.5, 5, 0), (r - .5, 9, 0), .4, rubber(), 6)
pieces['TruckWheel'] = wheel # its outer side is +Y

# ---- where it is loaded: a floor on posts at the height of its bed, a way up for a cart, a roof
def corrugated(x0, x1, y0, y1, z, mat): # its waves run along X; z(x): the height
    n, m = int(abs(y1 - y0) / 1.9), 8; V, F, U = [], [], []; xs = [x0 + (x1 - x0) * i / m for i in range(m + 1)]
    for t in (0, .35): V += [(x, y0 + (y1 - y0) * j / n, z(x) + 1.0 * cos(j * pi / 2) + t + .5 * n2(x / 60, j / 25)) for x in xs for j in range(n + 1)]
    W, K = n + 1, (n + 1) * (m + 1)
    for i in range(m):
        for j in range(n): a = i * W + j; q = (a, a + 1, a + W + 1, a + W); F += [q[::-1], tuple(v + K for v in q)]
    F = F if (x1 - x0) * (y1 - y0) < 0 else [f[::-1] for f in F]; o = shape('roof', V, F, mat, [[(V[v][1] / 250, V[v][0] / 250) for v in f] for f in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
def trunk(a, b, r=9.): return pipe([Vector(a), (Vector(a) + Vector(b)) / 2 + Vector((rnd(-1, 1), rnd(-1, 1), 0)), Vector(b)], lambda t: r * (1 - .08 * t), logwood(), 14, (1.4, 80), ends=once('cut', lambda: acg('TreeEnd001')), lumps=.05)
def stop():
    H, X, Y = 75, 200, 300; [board((x, -Y, H - 14), (x, Y, H - 14), 14, 18, (0, 0, 1), 'Tarred', .9, .3) for x in (-X + 12, -66, 66, X - 12)]
    for y, d in widths(-Y, Y, 21): board((-X - rnd(0, 3), y, H - 2.5), (X, y, H - 2.5), d - rnd(.4, 1.4), 5, (0, 0, 1), 'Beam', .6, .5); [nail((x, y + e, H + .1), (0, 0, 1), .8) for x in (-X + 12, -66, 66, X - 12) for e in (-5, 5)]
    for x in (-X + 12, -66, 66, X - 12): [trunk((x, y, -40), (x, y, H - 23), 11) for y in (-Y + 14, -100, 100, Y - 14)]
    [board((X + 3, -Y, H - 14 - i * 24), (X + 3, Y, H - 14 - i * 24), 22, 5, (1, 0, 0), 'Tarred', .8, .5) for i in range(2)]; board((X + 1, -Y, H - .8), (X + 1, Y, H - .8), 10, 5, (0, 0, 1), 'Beam', .8, 0)
    for y in (-210, -70, 70, 210): n = len(parts); tread((0, 0, 0), 31, 15, once('tyre', lambda: flat('Tyre', (.028, .027, .026), .88)), 30); moved(n, T(X + 13, y, H - 28, pi / 2)); pipe([(X + 6, y, H + 1), (X + 21, y, H - 8), (X + 22, y, H - 17)], 1.1, rope_(), 6, (1, 14))
    a, b = -X + 14, 60 # the way up: from -Y
    L = 380; z = lambda y: H - 2 + (y + Y) * (H + 1) / L
    [board((x, -Y + 2, z(-Y) - 12), (x, -Y - L + 8, z(-Y - L) - 6), 12, 15, (0, 0, 1), 'Tarred', .8, .2) for x in (a + 8, (a + b) / 2, b - 8)]
    for i in range(19): y = -Y - 10 - i * 20; board((a, y, z(y)), (b, y, z(y)), 19 - rnd(0, 1), 5, (0, -(H + 1) / L, 1), 'Beam', .6, .4)
    for i in range(1, 9): y = -Y - i * 42; board((a + 6, y, z(y) + 4), (b - 6, y, z(y) + 4), 5, 3, (0, -(H + 1) / L, 1), 'Beam', .5, .3)
    [trunk((x, -Y - 170, -30), (x, -Y - 170, z(-Y - 170) - 19), 9) for x in (a + 8, b - 8)]
    R = lambda x: 292 + (x + X) * .16 + H # the roof leans to the back
    for y in (-Y + 14, 0, Y - 14): trunk((-X + 12, y, H - 6), (-X + 12, y, R(-X + 12) - 17), 9); trunk((90, y, H - 6), (90, y, R(90) - 17), 9); board((-X - 40, y, R(-X - 40) - 9), (170, y, R(170) - 9), 9, 15, (0, 0, 1), 'Tarred', .8, .3); [board((x, y, R(x) - 74), (x + s * 58, y, R(x + s * 58) - 17), 9, 6, (0, 1, 0), 'Beam', .6, 0) for x, s in ((-X + 12, 1), (90, -1))]
    [board((x, -Y - 30, R(x) + 2.6), (x, Y + 30, R(x) + 2.6), 11, 7, (0, 0, 1), 'Beam', .6, .3) for x in (-X - 30, -120, -10, 84, 158)]
    for i in range(8): y = -Y - 34 + i * 83.5; corrugated(-X - 46 - rnd(0, 5), 176 + rnd(0, 5), y, y + 89, lambda x, i=i: R(x) + 7.6 + (i % 2) * .6, rusty('Zinc', (150, 154, 152), .30 if i != 5 else .62, 1024, .45) if i != 5 else bare())
    for d in (64, 100): board((-X + 1, -Y + 14, H + d), (-X + 1, Y - 14, H + d), 14, 3.4, (-1, 0, 0), 'Board', .5, .5)
    [board((-X + 14, sy * (Y - 5), H + d), (90, sy * (Y - 5), H + d), 14, 3.4, (0, sy, 0), 'Board', .5, .5) for sy in (1,) for d in (64, 100)]
    turned((60, 0, R(60) - 44), [(15, 0), (14.4, 1), (7, 9), (3.4, 11), (3.4, 17)], green(), n=28); turned((60, 0, R(60) - 48), [(.4, 0), (3.2, 2), (4, 5), (2.4, 9)], once('bulb', lambda: flat('LampBulb', (.92, .88, .76), .3)), n=16); rod((60, 0, R(60) - 28), (60, 0, R(60) - 4), .7, black_(), 6)
    board((178, 226, 330), (178, 130, 330), 44, 3, (1, 0, 0), 'Board', .6, .2); [rod((178, y, 352), (174, y, R(170) - 10), .6, bare(), 6) for y in (140, 216)]
pieces['TruckStop'] = stop

# ---- the cable way: the ropes run along X at z 930, 170 to each side
def concrete(): return once('concrete', lambda: ph('concrete_floor_02', (.80, .78, .74), .5))
CZ, CY = 930., 170.
def bar(a, b, w, mat, t=1.): # an angle iron from a to b
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); u = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((1, 0, 0))).normalized(); v = d.cross(u); V = [p + u * i + v * j for p in (a, b) for i, j in ((0, 0), (w, 0), (w, t), (t, t), (t, w), (0, w))]; solid(V, [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)] + [(i, 6 + i, 6 + (i + 1) % 6, (i + 1) % 6) for i in range(6)], mat)
def tower():
    m = rusty('TowerGrey', (128, 134, 130), .30); hw = lambda z: 118 - 74 * (z / 900) ** .85; zs = [0, 130, 250, 362, 466, 562, 650, 730, 800, 862]
    for sx in (-1, 1):
        for sy in (-1, 1): [bar((sx * hw(a), sy * hw(a), a), (sx * hw(b + 6), sy * hw(b + 6), b + 6), 9, m, 1.1) for a, b in zip(zs, zs[1:])]; o = solid([(sx * 118 + x * (1 - .25 * k), sy * 118 + y * (1 - .25 * k), z) for k, z in ((0, -90), (1, 14)) for x, y in ((-38, -38), (38, -38), (38, 38), (-38, 38))], QUADS_, concrete()); soften(o, 2.5); box((sx * 118, sy * 118, 15.4), (34, 34, 2.4), m); [bolt((sx * 118 + x, sy * 118 + y, 16.5), (0, 0, 1), 1.8) for x in (-12, 12) for y in (-12, 12)]
    for i, (a, b) in enumerate(zip(zs, zs[1:])):
        for k in range(4):
            c = lambda z, s: Vector((s * hw(z), -hw(z), z)) if k == 0 else Vector((s * hw(z), hw(z), z)) if k == 1 else Vector((-hw(z), s * hw(z), z)) if k == 2 else Vector((hw(z), s * hw(z), z)); bar(c(b, -1), c(b, 1), 5.5, m, .8); bar(c(a, -1), c(b, 1), 5, m, .8); bar(c(a, 1), c(b, -1), 5, m, .8); q = (c(a, -1) + c(b, 1) + c(a, 1) + c(b, -1)) / 4; turned(q, [(8, -.6), (8, .6)], m, (0, 1, 0) if k < 2 else (1, 0, 0), 8)
    Z = 880; [soften(box((x, 0, Z), (9, 430, 20), m), .8) for x in (-34, 34)]; [soften(box((0, y, Z), (60, 7, 14), m), .6) for y in (-208, -100, -40, 40, 100, 208)]
    for i in range(20): box((0, -201 + i * 21.2, Z + 11.6), (58, 19, 2.6), grey())     # a grid to stand on
    for sx in (-1, 1): fence_ = [(sx * 40, y, Z + 10) for y in (-206, -70, 70, 206)]; [rod(p, (p[0], p[1], Z + 108), 1.7, yellow(), 8) for p in fence_]; [rod((sx * 40, -206, Z + z), (sx * 40, 206, Z + z), 1.7 if z > 70 else 1.2, yellow(), 8) for z in (60, 108)]
    for s in (-1, 1): # four wheels in a rocking beam carry each rope
        y = s * CY; soften(box((0, y - s * 16, Z + 20), (14, 9, 34), m), .8); [soften(box((0, y + e * 6.4, CZ - 18), (150, 1.8, 15), m), .5) for e in (-1, 1)]; rod((0, y - s * 24, CZ - 18), (0, y + s * 9, CZ - 18), 3.4, bare(), 14)
        for x in (-60, -20, 20, 60): turned((x, y - 4.2, CZ - 18), [(14, 0), (17.6, .6), (17.6, 2), (15.6, 4.2), (17.6, 6.4), (17.6, 7.8), (14, 8.4)], bare(), (0, 1, 0), 32); turned((x, y - 9, CZ - 18), [(3.2, 0), (3.2, 18)], steel(), (0, 1, 0), 14)
    # a ladder up the back, in hoops
    at = lambda z, y: (-hw(z) - 15, y, z); [rod(at(40, y), at(900, y), 1.7, bare(), 8) for y in (-20, 20)]; [rod(at(z, -20), at(z, 20), 1.1, bare(), 6) for z in range(55, 890, 30)]; [rod(at(z, y), (-hw(z), y, z), 1.2, bare(), 6) for z in range(70, 880, 160) for y in (-20, 20)]
    for z in range(260, 880, 90): c = at(z, 0); pipe([Vector((c[0] - 62 * sin(a), 34 * cos(a) * (1 if sin(a) > .3 else .62 + .38 * sin(a) / .3), z)) for a in [pi * i / 14 for i in range(15)]], .9, bare(), 6)
    [rod((at(260, 0)[0] - 62 * sin(a), 34 * cos(a), 260), (at(870, 0)[0] - 62 * sin(a), 34 * cos(a), 870), .8, bare(), 6) for a in (pi * .3, pi * .5, pi * .7)]
pieces['CableTower'] = tower
def cabin_(): # hangs from the rope: the rope is the origin. It rides along X; doors on both sides
    paint_ = rusty('CabinRed', (150, 52, 34), .20); s = Solid((-112, 112), (0, 88), (-352, -132), 1.5); X, Y, Z = s.X, s.Y, s.Z; k = N.clip(-(Z + 240) / 105, 0, 1); body = rbox(X / (1 - .10 * k ** 2), Y / (1 - .12 * k ** 2), Z, (-106, 106), (-80, 80), (-346, -140), 22) * .95; inner = body + 3.2; outer = body.copy()
    side = N.minimum(rrect(N.abs(X), Z, (42, 92), (-246, -176), 9), rrect(X, Z, (-28, 28), (-246, -176), 7)); front = rrect(Y, Z, (4, 64), (-250, -176), 10); door = rrect(X, Z, (-35, 35), (-338, -166), 8); holes = N.minimum(N.where(Y > 60, side, 9), N.where(N.abs(X) > 80, front, 9)); body = N.maximum(body, -N.where((Y > 55) & (N.abs(body) < 2.6), N.abs(door) - .75, 9)); band = N.where((N.abs(Z + 262) < 5.5) & (outer > -3), .9 * N.cos((Z + 262) / 5.5 * pi / 2), 0); swell = N.where(N.abs(holes) < 3.4, 1.2 * N.cos(N.clip(holes, 0, 3.4) / 3.4 * pi / 2), 0) * (outer > -3)
    s.skin(N.maximum(N.maximum(body - swell - band, -inner), -holes).astype('f4'), paint_, 30000)
    hole = lambda p: ((p[:, 1] > 60) & (N.minimum(rrect(N.abs(p[:, 0]), p[:, 2], (42, 92), (-246, -176), 9), rrect(p[:, 0], p[:, 2], (-28, 28), (-246, -176), 7)) < .8)) | ((N.abs(p[:, 0]) > 80) & (rrect(p[:, 1], p[:, 2], (4, 64), (-250, -176), 10) < .8)); s.skin((outer + 1.6).astype('f4'), window_glass_(), 2200, only=hole)
    soften(box((0, 0, -341), (176, 126, 3), rubber()), .5); [soften(box((sx * 74, 0, -303), (34, 118, 5), wood('Beam')), 1) for sx in (-1, 1)]; [soften(box((sx * 74, y, -322), (28, 5, 34), bare()), .6) for sx in (-1, 1) for y in (-46, 46)]; [rod((-80, y, -172), (80, y, -172), 1.5, steel(), 10) for y in (-40, 40)]
    for sy in (-1, 1): soften(box((22, sy * 81.5, -254), (3, 3, 18), steel()), .8); [soften(box((x, sy * 74, -347), (6, 20, 5), bare()), .8) for x in (-60, 60)]; pipe([(-96, sy * 74, -344), (0, sy * 78, -345), (96, sy * 74, -344)], 3, rubber(), 10)
    [turned((sx * 105, sy * 44, -290), [(6.4, 0), (6.8, 2), (5.4, 3.4)], lampglass() if sx > 0 else redglass(), (sx, 0, 0), 20) for sx in (-1, 1) for sy in (-1, 1)]
    # hanger and carriage: the arm goes round the rope's wheels on the outer side
    soften(box((0, 0, -138), (120, 40, 7), bare()), 1); [soften(box((sx * 40, 0, -128), (12, 30, 16), bare()), 1) for sx in (-1, 1)]; g = paint_; [pipe(path((sx * 40, 0, -124), (sx * 30, 14, -96), (sx * 14, 24, -60), (sx * 9, 25, -20), (sx * 9, 23, 10), n=7), 4.2, g, 14, (.12, 250)) for sx in (-1, 1)]; soften(box((0, 24, -58), (30, 5, 9), g), .8); soften(box((0, 17.5, 11), (104, 5, 17), g), 1.2); soften(box((0, 10, 11), (30, 14, 13), g), 1.2)
    for x in (-39, -13.5, 13.5, 39): turned((x, -3.8, 12.4), [(9, 0), (11.8, .5), (11.8, 1.6), (10.2, 3.8), (11.8, 6), (11.8, 7.1), (9, 7.6)], bare(), (0, 1, 0), 28); turned((x, -6, 12.4), [(2.4, 0), (2.4, 22)], steel(), (0, 1, 0), 12)
pieces['CableCabin'] = cabin_

# ---- the motor boat: 5.6 m, the water at z 0
def motorboat():
    s = Solid((-286, 296), (0, 104), (-44, 84), 1.6); X, Y, Z = s.X, s.Y, s.Z; pos = lambda q: N.maximum(q, 0); bow = pos((X - 20) / 268); b = 97 * pos(1 - bow ** 2.3) ** .62 * (.93 + .07 * N.clip((X + 270) / 200, 0, 1)); keel = -30 + 84 * pos((X - 110) / 180) ** 2.4; sheer_ = 50 + 20 * ((X + 270) / 560) ** 2; dead = .26 + .75 * pos((X - 0) / 290) ** 1.6; chine = keel + dead * b * .84
    def hull(o): up = N.clip((Z - chine) / (sheer_ - chine + 1), -.5, 1.2); side = (Y - (b - o) * (.84 + .16 * up)) * .94; floor = (keel + dead * Y - Z + o * 1.15) / N.sqrt(1 + dead ** 2); q = N.maximum(side, floor); h = N.clip(1 - N.abs(side - floor) / 5, 0, 1); return q + h * h * 5 / 4
    crown = sheer_ + 5 * (1 - (Y / 100) ** 2) * (X > 60); out = N.maximum(N.maximum(hull(0), Z - crown), -272 - X); W = pos(b - 15); pit = N.maximum(N.maximum(rrect(X, Y / (W + .1) * 82, (-256, 84), (-82, 82), 16), hull(4)), 5 - Z); body = N.maximum(out, -pit); line = 9 + 10 * pos((X - 40) / 250) ** 2
    lineat = lambda x: 9 + 10 * N.maximum((x - 40) / 250, 0) ** 2; s.skin(body.astype('f4'), rusty('BoatShell', (204, 200, 186), .16), 26000, only=lambda p: (p[:, 2] >= lineat(p[:, 0])) | ((p[:, 0] > -268) & (p[:, 0] < 90) & (rrect(p[:, 0], p[:, 1] * 0, (-262, 90), (-82, 82), 10) < 0) & (p[:, 2] > 3.5) & (p[:, 1] < 70))); s.skin(body.astype('f4'), rusty('BoatBelow', (128, 44, 32), .24), 14000, only=lambda p: (p[:, 2] < lineat(p[:, 0]) + 1) & ~((p[:, 0] > -262) & (p[:, 0] < 90) & (p[:, 2] > 3.5) & (p[:, 1] < 70)))
    xs = N.r_[N.arange(-272, 220, 14.), N.arange(220, 262, 6.), N.arange(262, 292, 1.6)]; ix = N.round((xs + 286) / 1.6).astype(int)
    def edge(zf): # how far out the hull is at a height
        q = []
        for x, i in zip(xs, ix): z = zf(x); k = int(round((z + 44) / 1.6)); c = N.flatnonzero(out[i, :, k] < 0); q.append((x, (c[-1] + .5) * 1.6 if len(c) else 0, z))
        return q
    sh = lambda x: 50 + 20 * ((x + 270) / 560) ** 2
    for sy in (-1, 1):
        q = [(x, y, z) for x, y, z in edge(lambda x: sh(x) - 5) if y > 1]; pipe([Vector((x, sy * (y + .8), z)) for x, y, z in q] + [Vector((q[-1][0] + 1.6, 0, q[-1][2]))], 2.6, rubber(), 10, (.1, 60)); q = [(x, y, z) for x, y, z in edge(lineat) if y > 1]; pipe([Vector((x, sy * (y + .1), z)) for x, y, z in q] + [Vector((q[-1][0] + 1.6, 0, q[-1][2]))], 1.0, rusty('BoatBelow', (128, 44, 32), .24), 8)
        [(soften(box((x, sy * y, z + 5), (17, 2.4, 2.2), steel()), .9), [rod((x + e, sy * y, z - 1), (x + e, sy * y, z + 5), 1.1, steel(), 8) for e in (-4, 4)]) for x, y, z in ((-240, 86, 50), (20, 89, 57))]
        r = path((96, sy * 80, 62), (110, sy * 74, 84), (170, sy * 58, 88), (226, sy * 34, 92), (262, 0, 95), n=6); pipe([Vector(p) for p in r], 1.5, steel(), 10); [rod((x, sy * y, 60), (x, sy * y, z), 1.2, steel(), 8) for x, y, z in ((140, 66, 86), (190, 49.5, 89), (232, 30, 92.4))]
    tip = [t for t in edge(lambda x: sh(x) - 5) if t[1] > 1][-1]; lump(lambda q: Vector((tip[0] - 2 + q.x * 6, q.y * 8, tip[2] + 3.5 + q.z * 10.5)), rubber(), (16, 12))
    turned((252, 0, 69), [(5, 0), (5, 1.2), (2, 2), (2, 7), (4.4, 8), (4.4, 9.4)], steel(), n=18)
    # screen, board, wheel, seats
    F0 = [(96, -84, 60), (108, -40, 64), (108, 40, 64), (96, 84, 60)]; F1 = [(74, -76, 98), (82, -37, 102), (82, 37, 102), (74, 76, 98)]; F0 = [(60, -86, 57)] + F0 + [(60, 86, 57)]; F1 = [(38, -80, 90)] + F1 + [(38, 80, 90)]
    for i in range(5): solid([F0[i], F0[i + 1], F1[i + 1], F1[i]], [(0, 1, 2, 3)], window_glass_())
    [pipe([Vector(p) for p in q], 1.4, steel(), 8) for q in (F0, F1)]; [rod(a, b_, 1.2, steel(), 8) for a, b_ in zip(F0, F1)]
    soften(box((78, 0, 48), (22, 146, 22), black_(), (0, -.25, 0)), 3); c = Vector((62, 34, 50)); a = Vector((-.9, 0, .43)).normalized(); rod(c - a * 10, c + a * 2, 2, steel(), 10); ring(c + a * 2, 17, 1.4, black_(), a, 36, 8); u_ = a.orthogonal().normalized(); v_ = a.cross(u_); [rod(c + a, c + a * 2 + (u_ * cos(q) + v_ * sin(q)) * 17, 1., steel(), 8) for q in (.5, .5 + 2 * pi / 3, .5 + 4 * pi / 3)]
    for y in (10, 58): turned((66.6, y, 54), [(4.4, 0), (4.4, .8), (3.6, 1.4)], steel(), (-1, 0, .28), 20); turned((66., y, 54.3), [(3.8, 0), (3.8, .3)], once('dial', lambda: flat('Dial', (.62, .60, .52), .4)), (-1, 0, .28), 20)
    soften(box((56, 64, 36), (12, 7, 16), black_()), 1.5); rod((56, 64, 42), (62, 64, 60), 1., steel(), 8); lump(lambda q: Vector((62, 64, 61)) + q * 2.6, red(), (12, 8))
    for y in (-36, 36): soften(box((14, y, 18), (30, 34, 26), wood('Beam')), 1); soften(box((14, y, 35), (42, 44, 9), leather()), 3.6); soften(box((-8, y, 56), (9, 44, 44), leather(), (0, -.14, 0)), 3.6)
    soften(box((-206, 0, 19), (40, 142, 28), rusty('BoatShell', (204, 200, 186), .16)), 2); soften(box((-206, 0, 37), (46, 146, 9), leather()), 3.6); [board((-250, y, 6.4), (78, y, 6.4), 13.4, 2, (0, 0, 1), 'Board', .3, .1) for y in [(i - 4) * 14 for i in range(9)]]
    # the motor, on the stern
    x = -290; o = lump(lambda q: Vector((x - 6, 0, 78)) + Vector([(1 if t > 0 else -1) * abs(t) ** .62 * w for t, w in zip(q, (25, 17, 23))]), rusty('MotorBlue', (40, 66, 92), .12, 1024), (36, 24)); soften(box((x - 5, 0, 58), (44, 30, 5), black_()), 1.4)
    lump(lambda q: Vector((x - 2, 0, 12)) + Vector((q.x * (11 + 2 * q.z), q.y * 6.5, q.z * 48)), grey(), (24, 18)); soften(box((x - 14, 0, -20), (46, 22, 1.6), grey()), .6); turned((x - 26, 0, -36), [(1, 0), (6.4, 3), (7, 12), (7, 26), (4, 40), (.5, 46)], grey(), (1, 0, 0), 20); solid([(x + 10, -1, -40), (x - 12, -1, -40), (x - 8, -1, -58), (x + 10, 1, -40), (x - 12, 1, -40), (x - 8, 1, -58)], [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], grey())
    [soften(box((x - 28, 11 * cos(a_), -36 + 11 * sin(a_)), (1.4, 14, 10), brass(), (a_, .5, 0)), .6) for a_ in (0, 2.09, 4.19)]; soften(box((x + 13, 0, 44), (12, 26, 26), black_()), 1.5); [turned((x + 26, y, 40), [(3, 0), (3, 1.4), (1, 2), (1, 6)][::-1], steel(), (1, 0, 0), 12) for y in (-7, 7)]
    pipe(path((x + 14, 6, 62), (-262, 30, 60), (-240, 76, 48), (-160, 82, 44), n=6), 1.5, black_(), 8); [lash((-150 + 0, 52, 9 + k * 2.6), 15 - k, (0, 0, 1), 3, 1.2) for k in range(2)]
pieces['MotorBoat'] = motorboat
if __name__ == '__main__': run(('Truck', 'Cable', 'MotorBoat'))
