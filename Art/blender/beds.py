"""Sulfur, salt and sand: their beds in the ground, and what is taken from them. They take the place of the first ones (island.py).
  blender -b -P Art/blender/beds.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does. Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from island import *
from island import druse, skinpoints, disc, sulfur, salt_, n2, once
from found import scan, put, middle, twin, heap, thin
import numpy as N
pieces.clear()
def burnt(old, fog, mix): # rock baked grey and rusty by the gas, sulfur grown on it: pale at its edge, full yellow in the middle, orange where it was hot
    rock = mix(.72, mix(1., old, (.95, .86, .78), 'MULTIPLY'), mix(fog(7, 7), (.085, .066, .052), (.27, .23, .185))); rust = mix(fog(5, 7, (1, 1, 1), .56, .68), rock, (.20, .085, .035))
    pale = mix(.75, old, mix(fog(40, 5), (.47, .43, .27), (.64, .60, .42))); full = mix(fog(26, 7, (1, 1, 1), .35, .65), (.46, .30, .025), (.72, .56, .085)); full = mix(.55, full, mix(1., mix(1., full, old, 'MULTIPLY'), (2.6, 2.6, 2.6), 'MULTIPLY')); full = mix(fog(8, 6, (1, 1, 1), .62, .72), full, (.52, .20, .02))
    a, b = fog(3.4, 9, (1, 1, 1.5), .42, .51, .5), fog(3.4, 9, (1, 1, 1.5), .475, .55, .5); return mix(b, mix(a, rust, pale), full), mix(b, (.93,) * 3, (.72,) * 3)
def grown(old, fog, mix): # the same in the hand: mostly sulfur, some of the rock it came with
    rock = mix(.6, old, mix(fog(9, 6), (.12, .095, .075), (.30, .26, .21))); full = mix(fog(16, 8, (1, 1, 1), .35, .65), (.44, .29, .025), (.74, .58, .10)); full = mix(.6, full, mix(1., mix(1., full, old, 'MULTIPLY'), (2.5, 2.5, 2.5), 'MULTIPLY')); pale = mix(fog(30, 6, (1, 1, 1), .55, .7), full, (.68, .62, .40)); v = fog(5, 9, (1, 1, 1.3), .43, .50, .6); return mix(v, rock, pale), mix(v, (.92,) * 3, (.55,) * 3)
@piece('Sulfur')
def f(): paint(heap(), grown, 'Sulfur'); [druse(p, u, 11, 1.7, .5, sulfur(), 1.1) for p, u in (((1, -1, 11.4), (0, 0, 1)), ((-7, -7.4, 5), (-.3, -1, .5)), ((8.5, -7.3, 5), (.5, -1, .5)), ((3, 2, 11), (.3, .4, 1)))]
@piece('OutcropSulfur')
def f(): # three rocks on a slope where gas came out of the ground, crusted over, broken lumps at their feet
    got = []
    for kind, at, turn, size, tris in (('namaqualand_boulder_05', (-12, 18, -20), .3, (1.6, 1.7, 2.3), 6500), ('namaqualand_boulder_02', (72, -46, -12), 1.7, (.75, .8, .95), 3000), ('namaqualand_boulder_03', (-78, -52, -10), 2.6, (.42, .40, .5), 2400)):
        for o in scan(kind, tris=tris): put(middle(o, (.5, .5, .04)), at, (0, 0, turn), size); got.append(o)
    for i, o in enumerate(scan('namaqualand_rocks_01', tris=1600)): m = max(o.dimensions) * 100; a = (.4, 2.0, 3.6, 5.2)[i % 4]; put(middle(o, (.5, .5, .15)), (128 * cos(a), 104 * sin(a) - 12, -1), (0, 0, a), (34 - 4 * i) / m); got.append(o)
    top = paint(got, burnt, 'OutcropSulfur', 2048, big=4.5)
    for x, y, z in skinpoints(top, 16, .25): druse((x, y, z - 1.5), (rnd(-.5, .5), rnd(-.5, .5), 1), 9, 7.5, 2.0, sulfur(), 1.3)

def pan(name, photo): # cracked mud turned about: what was a crack is a ridge of white salt
    def make():
        d = SRC / photo; out = []
        for k in ('Diffuse', 'nor_gl'):
            im = picture(d / f'{photo}_{k}.jpg', data=k != 'Diffuse'); w, h = im.size; a = N.empty(w * h * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(-1, 4)
            if k == 'Diffuse': L = a[:, :3].mean(1); L = N.clip((L - N.percentile(L, 3)) / (N.percentile(L, 90) - N.percentile(L, 3)), 0, 1.2); q = .80 + .16 * (1 - L); a[:, 0], a[:, 1], a[:, 2] = q * .985, q * .965, q * .93
            else: a[:, :2] = 1 - a[:, :2]
            new = bpy.data.images.new(f'T_{name}_{k}', w, h)
            if k != 'Diffuse': new.colorspace_settings.name = 'Non-Color'
            new.pixels.foreach_set(a.ravel()); new.pack(); out.append(new)
        return surface(name, out[0], out[1], None, k=.62)
    return once(name, make)
@piece('OutcropSalt')
def f(): # a dried pool by the sea: a white crust with raised seams, broken open in the middle, its slabs pushed up
    m = pan('SaltPan', 'mud_cracked_dry_03'); H = lambda x, y: 2.2 * n2(x * .025, y * .025, 2) + 1.1 * n2(x * .09, y * .09, 5); hole = lambda x, y: math.hypot((x - 8) / 42, (y + 6) / 34) + .28 * n2(x * .05, y * .05, 7)
    bed = disc(lambda x, y, t: 7.2 * (1 - t ** 4) - 7 * t ** 7 + H(x, y) - 4.6 * max(0, min(1, (1.05 - hole(x, y)) / .22)) * (t < .9), 150, m, n=80, m=34, tile=130.)
    r = random.Random(4); bpy.context.view_layer.update()
    for i in range(15): # slabs of the crust, standing against each other round the hole and lying about
        a = i * 2 * pi / 11 + r.uniform(-.25, .25); far = i >= 11; q = r.uniform(82, 112) if far else 1.; x, y = (q * cos(a), q * sin(a)) if far else (8 + 41 * cos(a), -6 + 33 * sin(a)); s = r.uniform(9, 14) if far else r.uniform(13, 23); n = r.choice((5, 6, 7)); t = r.uniform(3., 4.6); w = [(b * 2 * pi / n + r.uniform(-.25, .25), s * r.uniform(.8, 1.15)) for b in range(n)]; u0 = r.uniform(0, 9)
        rot = Matrix.Rotation(a, 3, 'Z') @ Matrix.Rotation(r.uniform(-.1, .1) if far else r.uniform(.25, .62) * -1, 3, 'Y') @ Matrix.Rotation(r.uniform(-.2, .2), 3, 'X'); at = Vector((x, y, 8.5 if far else r.uniform(8, 12))); V, F, UV = [], [], []
        rings = [(.0, t / 2), (.55, t / 2), (.93, t / 2 - .1), (1., t / 2 - .7), (1.02, -t / 2 + .9), (.92, -t / 2), (0, -t / 2)]; k = 4 * n
        for e, z in rings:
            for j in range(k): b = j / 4; b0 = int(b) % n; f_ = b - int(b); p0, p1 = (Vector((w[c][1] * cos(w[c][0]), w[c][1] * sin(w[c][0]), 0)) for c in (b0, (b0 + 1) % n)); p = p0.lerp(p1, f_) * e; p.z = z + .5 * n2(p.x * .2 + u0, p.y * .2, z); p += Vector((n2(p.y * .3, z * .8, u0), n2(p.x * .3, z * .8, u0 + 4), 0)) * .9 * e; V.append(at + rot @ p); UV.append(((p.x + u0 * 30 + (z * 2 if e > .95 else 0)) / 130, (p.y + z * (3 if e > .95 else 0)) / 130))
        F = [(i_ * k + j, (i_ + 1) * k + j, (i_ + 1) * k + (j + 1) % k, i_ * k + (j + 1) % k) for i_ in range(len(rings) - 1) for j in range(k)]; o = mesh('slab', V, F, m, [UV[v] for f__ in F for v in f__]); parts.append(o)
    for _ in range(130): a, q = r.uniform(0, 6.3), r.gauss(1.0, .3); s = r.uniform(.9, 3.0); x, y = (8 + 40 * q * cos(a), -6 + 32 * q * sin(a)) if r.random() < .75 else (r.uniform(-95, 95), r.uniform(-95, 95)); hit = bed.ray_cast(Vector((x, y, 200)) * .01, Vector((0, 0, -1))); hit[0] and box((x, y, hit[1].z * 100 + s * .3), (s, s, s), salt_(), (r.uniform(-.5, .5), r.uniform(-.5, .5), a), 40)

def quartzsand(): return once('quartzsand', lambda: ph('sand_01', (1.28, 1.16, .98), .1, bump=.45))
def pile(R, high, seed, tile, n, m, mat): # sand as it lies: slopes at rest, soft at top and foot, a slip or two, ripples of the wind
    def shape_(x, y, t):
        a = math.atan2(y, x); w = 1 + .13 * n2(cos(a) * 1.3 + seed, sin(a) * 1.3); d = t / w; z = high * (math.sqrt((1 - d) ** 2 + .035) - .07 if d < 1 else -.10 * (d - 1)) ; k = max(0, 1 - d); foot = .10 * high * max(0, 1 - abs(d - .92) / .3); slip = max(0, n2(cos(a) * 2.2 + seed * 2, sin(a) * 2.2)) * k * d * high * .55
        return z + foot - slip + (R / 150) * (.55 * sin((x * .8 + y * .5 + 9 * n2(x / R * 2, y / R * 2, seed)) / R * 95) * min(1, 2.5 * k) * max(0, .5 + n2(x / R * 1.5, y / R * 1.5, seed + 3)) + 1.4 * n2(x / R * 6, y / R * 6, seed)) - (.22 * high * max(0, t - .88) / .12)
    return disc(shape_, R, mat, n=n, m=m, tile=tile)
@piece('Sand')
def f(): pile(15.5, 9.5, 4, 26., 64, 30, quartzsand())
@piece('OutcropSand')
def f(): # a bank of clean pale sand on dry ground, small stones washed out round its foot
    o = pile(150, 62, 9, 105., 128, 60, quartzsand()); r = random.Random(3); src = scan('namaqualand_rocks_01', tris=560); [middle(q) for q in src]; bpy.context.view_layer.update()
    for i in range(70):
        a, q = r.uniform(0, 6.3), r.gauss(132, 13); s = min(26, 3.5 + r.expovariate(.18)); x, y = q * cos(a), q * sin(a); hit = o.ray_cast(Vector((x, y, 200)) * .01, Vector((0, 0, -1))); z = hit[1].z * 100 if hit[0] else 0; c = twin(r.choice(src)); m = max(c.dimensions) * 100; put(c, (0, 0, 0), (0, 0, 0), s / m); put(c, (x, y, z + s * .10), (r.uniform(-.4, .4), r.uniform(-.4, .4), r.uniform(0, 6.3)))
    for q in src: bpy.data.objects.remove(q)
if __name__ == '__main__': run(('Outcrop',))
