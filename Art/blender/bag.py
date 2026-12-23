"""What a player carried, in a rucksack on the ground: canvas and leather, on its back, a red blanket rolled under it.
  blender -b -P Art/blender/bag.py      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_Bag.glb, as found.py does.
Our own shape; surfaces drawn here or CC0 photographs. The lid is at +X, Y left, Z up, centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from film import strap as belt, tree, on, ribbon
from camping import *
pieces.clear()

def canvas(name, color, seed): # linen in one colour, faded on the folds, with earth rubbed in; one tile is 60 cm
    def make():
        n = 2048; g = photo('rough_linen', 'Diffuse', n).mean(-1); g = g / g.mean(); fade = big(cloud(512, 1.5, seed=seed), n); earth = ramp(big(cloud(512, 1.1, seed=seed + 4), n), .55, .95)[..., None]
        c = np.array(color, 'f') / 255 * (g ** 1.3 * (.86 + .26 * fade))[..., None]; c = c * (1 - .30 * earth) + np.array([.20, .15, .095]) * (g[..., None] * .30 * earth)
        return surface(name, picture(save(c, name + '_c.jpg')), picture(SRC / 'rough_linen/rough_linen_nor_gl.jpg', data=True), picture(SRC / 'rough_linen/rough_linen_arm.jpg', data=True))
    return once(name, make)
def leather(): return once('bagleather', lambda: ph('brown_leather', (1.45, 1.10, .80), 0.))
def pale(): return once('paleleather', lambda: ph('brown_leather', (2.5, 2.5, 2.3), .72))
def stuffed(c, half, mat, k=16, p=4.5, fold=.9, seed=0., flat_=0.): # a full cloth body: a box gone round, with creases that run round it; flat_: how far it has sunk onto the ground
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=k - 1, use_grid_fill=True); V = []; q = Vector((seed, seed * 1.7, 3))
    for v in bm.verts:
        d = v.co.normalized(); r = (abs(d.x) ** p + abs(d.y) ** p + abs(d.z) ** p) ** (-1 / p); e = d * r; w = Vector((e.x * half[0], e.y * half[1], e.z * half[2])); n = Vector((d.x / half[0], d.y / half[1], d.z / half[2])).normalized()
        crease = 1 - abs(noise.noise(Vector((w.x * .16, w.y * .055, w.z * .06)) + q)) * 2.6; w += n * fold * (.9 * noise.noise(w * .09 + q) + .9 * max(0, crease) ** 3 * -1 + .35 * noise.noise(w * .32 + q)); w += Vector(c); w.z = max(w.z, flat_ + .05 * abs(d.z)); V.append(w)
    F = [tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); return solid(V, F, mat, 60., True)
def over(T, x, y): c, n, _, _ = T.ray_cast(Vector((x / 100, y / 100, 1)), Vector((0, 0, -1))); return (c * 100, n) if c else (Vector((x, y, 12)), Vector((0, 0, 1)))   # past the edge it hangs down
def laid(T, x0, x1, y, w, mat, lift=.35, k=24): # a strap pulled tight over the front, from one place to another: it bridges the hollows
    q = [over(T, x0 + (x1 - x0) * i / k, y)[0] for i in range(k + 1)]; z = [p.z for p in q]
    for _ in range(60): z = [z[0]] + [max(q[i].z, (z[i - 1] + z[i + 1]) / 2) for i in range(1, k)] + [z[-1]]
    L = [Vector((q[i].x, y, z[i] + lift)) for i in range(k + 1)]; V = []
    for i, p in enumerate(L):
        d = (L[min(i + 1, k)] - L[max(i - 1, 0)]).normalized(); u = Vector((-d.z, 0, d.x)); u = u if u.z > 0 else -u
        for s_ in (-1, 1): a = over(T, p.x, y + s_ * w / 2)[0].z; e = Vector((p.x, y + s_ * w / 2, max(p.z - .5, a + .15))); V += [e, e + u * .4] if 0 < i < k else [e.lerp(V[(s_ + 1) - 4], .75) if i else e, e + u * .4]
    return solid(V, [f_ for i in range(k) for a in (i * 4,) for f_ in ((a + 1, a + 3, a + 7, a + 5), (a, a + 4, a + 6, a + 2), (a, a + 1, a + 5, a + 4), (a + 2, a + 6, a + 7, a + 3))] + [(0, 2, 3, 1), (k * 4, k * 4 + 1, k * 4 + 3, k * 4 + 2)], mat, 20, False)
def buckle(T, x, y, w=3.4): # a brass frame and its tongue, on what lies under it
    c, n = over(T, x, y); c = c + n * .9; q = [Vector((sx * 1.7, sy * w / 2, .3)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]; R = Vector((0, 0, 1)).rotation_difference(n).to_matrix(); pipe([c + R @ v for v in q], .32, brass(), 6); pipe([c + R @ Vector(v) for v in ((-1.7, 0, .4), (1.9, 0, .7))], .22, brass(), 5)

@piece('Bag')
def f():
    cloth_ = canvas('BagCanvas', (126, 116, 76), 3); dark_ = canvas('BagLid', (84, 82, 54), 8); red_ = wool('RedWool', (168, 34, 24), [(.12, .15, (226, 206, 160)), (.86, .885, (226, 206, 160)), (.44, .56, (40, 30, 28))], 6)
    body = stuffed((-.5, 0, 12), (20.5, 17, 12), cloth_, 18, 4.2, 1.1, 1., 0.); [stuffed((-5, s * 17.6, 10.5), (9.5, 4.2, 7.6), cloth_, 8, 3.6, .7, 4. + s) for s in (1, -1)]
    lid = stuffed((15.5, 0, 13), (9.6, 18, 12.6), dark_, 14, 4., .9, 9., 0.); pocket = stuffed((-9, 0, 24.5), (8.6, 10.5, 4.4), cloth_, 9, 3.4, .5, 12.); flap = stuffed((-4.6, 0, 26.2), (4.8, 11, 3.5), dark_, 7, 3.4, .35, 15.)
    B = tree([body, lid, pocket, flap])
    hem = [on(B, (.066, .22 * cos(a), .12 + .16 * sin(a)), .002)[0] * 100 for a in [-.25 + i * (pi + .5) / 26 for i in range(27)]]; pipe(hem, .55, leather(), 6, (.1, 12)) # the edge of the lid
    for s in (1, -1): # two straps hold the lid, pale where hands have rubbed them
        laid(B, 24.0, -20.0, s * 12.5, 2.7, pale()); buckle(B, 1.2, s * 12.5, 4.2)
    laid(B, 1, -16.6, 0, 2.2, pale(), k=14); buckle(B, -10.4, 0, 3.4)
    for s in (1, -1): belt(tree(parts[1:3]), [(0, s * .3, .16), (-.05, s * .3, .16), (-.11, s * .3, .155)], 1.8, leather(), .003, 4, thick=.35)
    pipe(path((24.4, -4.5, 17), (28.2, -3, 18), (28.8, 2, 18), (24.4, 4.5, 17), n=5), .75, leather(), 7, (.1, 10)) # the handle
    # the blanket, rolled along the foot of the bag
    n = len(parts); at = lambda u, v: Vector(((1.6 + 5.2 * v + .25 * n2(u * 6, v * 9)) * cos(v * 2 * pi * 3.2 + 2.2), (u - .5) * (47 + 1.6 * n2(v * 7)) + .5 * n2(v * 11, 4), (1.6 + 5.2 * v + .25 * n2(u * 6, v * 9)) * sin(v * 2 * pi * 3.2 + 2.2) * .95)); skin_('roll', at, 9, 58, red_, (1., 1.2), .9); moved(n, T(-26.5, 0, 6.9))
    R = tree(parts[n:])
    for y in (-12.8, 12.8): q = [on(R, ((-26.5 + 12 * cos(a)) / 100, y / 100, (6.9 + 12 * sin(a)) / 100), .003)[0] * 100 for a in [i * 2 * pi / 20 for i in range(21)]]; [setattr(p, 'z', max(p.z, .2)) for p in q]; ribbon(q, 2.4, pale(), .4)
    # the shoulder straps, one thrown out on each side, and a strip of the orange canopy knotted to the lid
    ribbon(path((15, 12, .6), (17, 21, .9), (9, 28, .5), (-6, 27.5, .9), (-15, 20, .5), (-17, 12, .5), n=6), 5., leather(), .9); ribbon(path((14, -13, .6), (13, -21, 1.6), (4, -24.5, 1.), (-9, -24, .5), (-17, -14, .5), n=6), 5., leather(), .9)
    o_ = once('strip', lambda: ph('rough_linen', (2.4, .72, .16), .1)); k = Vector((17.5, 18.4, 18)); lump(lambda d: k + Vector((d.x * 1.8, d.y * 1.5, d.z * 1.7)) * (1 + .2 * noise.noise(d * 2.)), o_, (12, 8)); [skin_('strip', lambda u, v, a=a, l=l: k + Vector((a * u * l * .6 + (v - .5) * 4.2 * (.5 + .5 * u), 1.4 + 2.4 * u + 1.1 * sin(u * 5 + a), -u * l + .8 * sin(v * 5))), 9, 4, o_, (.4, .1), .25) for a, l in ((.7, 14), (-.55, 10.5))]
    # a tin mug hangs at the other side
    n = len(parts); tin = once('tin', lambda: rusty('Tin', (176, 178, 172), .06, 1024, .36)); turned((0, 0, 0), [(3.7, 0), (4.1, .4), (4.1, 7.4), (4.4, 7.8), (3.9, 7.7), (3.8, .8), (0, .7)], tin, n=20); pipe([(4 + 2.4 * sin(t), 0, 3.9 - 2.4 * cos(t)) for t in [i * pi / 9 for i in range(10)]], .35, tin, 6); moved(n, T(21.5, -19.2, 4.5) @ Matrix.Rotation(.35, 4, 'Z') @ Matrix.Rotation(pi / 2, 4, 'X') @ Matrix.Rotation(1.1, 4, 'Z'))
    lo = min(v.co.z for o in parts for v in o.data.vertices); [o.data.transform(Matrix.Scale(.92, 4) @ Matrix.Translation((.025, 0, -lo))) for o in parts]

if __name__ == '__main__': run()
