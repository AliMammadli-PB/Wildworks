"""Spruces with branches down to the ground, for the edges of the wood and the gaps in it; the young ones also under snow; and drifts of snow.
  blender -b -P Art/blender/spruce.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
Our own shapes. A needle is one opaque pointed blade, a little larger than life; two sided, no mask; the normals come with it. Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from things import *
from island import n2
from places import snow_
import numpy as N
pieces.clear()
TONES = [((36, 46, 26), (52, 76, 40), (82, 112, 56)), ((32, 44, 28), (46, 72, 44), (72, 102, 60)), ((40, 48, 26), (62, 82, 38), (102, 122, 58)), ((34, 46, 32), (54, 78, 54), (86, 112, 76)), ((58, 44, 28), (80, 60, 38), (98, 76, 48)), ((40, 32, 24), (52, 42, 32), (60, 50, 38)), ((214, 222, 232), (232, 238, 244), (244, 247, 250)), ((196, 208, 224), (222, 230, 240), (240, 244, 248))]
DEAD, WOOD, SNOW = 4, 5, 6
def needles():
    def make():
        n, w = 512, 64; t = N.linspace(1, 0, n)[:, None]; im = N.zeros((n, n, 3), 'f'); r = N.random.default_rng(3)
        for i, q in enumerate(TONES): a, b, c = (N.array(x, 'f') / 255 for x in q); im[:, i * w:(i + 1) * w] = (N.where(t < .5, a + (b - a) * t * 2, b + (c - b) * (t * 2 - 1)))[:, None] * (1 if i >= SNOW else .96 + .46 * r.random(w)[None, :, None])
        m = surface('SpruceNeedles', picture(save(im, 'spruce_c.jpg')), None, None, k=.7); m.use_backface_culling = False; return m
    return once('spruceneedles', make)
def bark(): m = once('sprucebark', lambda: ph('bark_brown_02', (.62, .55, .50), .45)); m.name = 'GX_SpruceTrunk'; return m
unit = lambda v: v / (N.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def facing(V, T, M): # two sided: on the back the renderer turns the normal over. Its front has to be where its normal looks; half of the needles had it the other way round and stood dark in the sun
    back = (N.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) * M[T].sum(1)).sum(1) < 0; return N.where(back[:, None], T[:, ::-1], T)
class Net:
    def __init__(f): f.V, f.T, f.U, f.M, f.k = [], [], [], [], 0
    def add(f, V, T, U, M): f.V.append(V.reshape(-1, 3)); f.T.append(T.reshape(-1, 3) + f.k); f.U.append(U.reshape(-1, 2)); f.M.append(M.reshape(-1, 3)); f.k += len(f.V[-1])
    def blades(f, A, B, side, w, col, v0, v1, M): # one triangle each, from A to B
        n = len(A); u = (N.asarray(col) + .5) / 8 * N.ones(n); s = side * N.reshape(w, (-1, 1)) / 2; f.add(N.stack([A - s, A + s, B], 1), N.arange(3 * n), N.stack([N.stack([u - .03, v0 * N.ones(n)], 1), N.stack([u + .03, v0 * N.ones(n)], 1), N.stack([u, v1 * N.ones(n)], 1)], 1), N.repeat(M, 3, 0))
    def done(f):
        V, T, U, M = (N.concatenate(q) for q in (f.V, f.T, f.U, f.M)); T = facing(V, T, M); me = bpy.data.meshes.new('needles'); me.from_pydata((V / 100).tolist(), [], T.tolist()); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', U[T.ravel()].astype('f').ravel()); me.materials.append(needles()); me.polygons.foreach_set('use_smooth', [True] * len(T)); me.normals_split_custom_set_from_vertices(unit(M).tolist()); o = bpy.data.objects.new('needles', me); sc.collection.objects.link(o); parts.append(o)

def spruce(seed, H, wide, foot, apart, twig_, per, snow=0., bare=0.): # H: height; wide: longest branch; foot: where the branches start; apart: between two twigs; per: needles on a twig
    r = N.random.default_rng(seed); f = Net(); R0 = H * .0135 + 1.5; bend = [r.normal(0, H * .006, 2) for _ in range(2)]; mid = lambda z: N.stack([bend[0][0] * N.sin(z / H * 3.) + bend[1][0] * N.sin(z / H * 6), bend[0][1] * N.sin(z / H * 3.) + bend[1][1] * N.sin(z / H * 6)], -1); up = N.array((0, 0, 1.))
    zs = [H * t for t in (-.012, 0, .01, .03, .07, .15, .25, .37, .5, .63, .76, .88, .96, 1.)]; pipe([Vector((*mid(z), z)) for z in zs], lambda t: max(.35, R0 * (1 - t) ** .85 * (1 + .55 * math.exp(-t * 60))), bark(), 12 if H > 500 else 8, (2, 70), lumps=.05)
    z0, az = [], []; z = foot; k = 0
    while z < H * .985: # whorls, closer together near the top
        n = r.integers(5, 8) if z < H * .9 else 5; z0 += list(z + r.normal(0, H * .004, n)); az += list(k * 2.4 + N.arange(n) * 2 * pi / n + r.normal(0, .22, n)); k += 1; z += max(9, H * .0135) * (1.25 - .55 * z / H) * r.uniform(.8, 1.2)
    z0, az = N.array(z0), N.array(az); t = N.clip(z0 / H, 0, 1); lob = N.array([1 + .30 * n2(cos(a) * 1.3 + seed, sin(a) * 1.3, h * 3.5) for a, h in zip(az, t)]); L = wide * (1 - t) ** .82 * (.62 + .38 * N.clip(t / .12, 0, 1)) * lob * r.uniform(.72, 1.12, len(t)) + 5; e = -.42 + 1.25 * t ** 1.3 + r.normal(0, .07, len(t)); lift = .30 - .15 * t
    out = N.stack([N.cos(az), N.sin(az), az * 0], 1); root = N.concatenate([mid(z0), z0[:, None]], 1); C = lambda i, s: root[i] + out[i] * (L[i] * s * N.cos(e[i] * .8))[:, None] + up * (L[i] * (N.sin(e[i]) * s + lift[i] * s ** 2.2))[:, None]
    m = 5; I = N.arange(len(z0)); S = N.linspace(0, 1, m + 1); cen = N.stack([C(I, N.full(len(I), s)) for s in S], 1); cen[:, :, 2] = N.maximum(cen[:, :, 2], 3 + 4 * S[None]); side = unit(N.cross(out, up)); thick = (.35 + L * .0085)[:, None, None] * (1 - .8 * S)[None, :, None] # the wood of the branches: three sided
    ring = N.stack([cen + (side[:, None] * cos(a) + up * sin(a)) * thick for a in (pi / 2, pi / 2 + 2.1, pi / 2 + 4.2)], 2); idx = N.array([(j * 3 + a, j * 3 + (a + 1) % 3, j * 3 + 3 + (a + 1) % 3, j * 3 + a, j * 3 + 3 + (a + 1) % 3, j * 3 + 3 + a) for j in range(m) for a in range(3)]).ravel(); nb = len(I); f.add(ring, idx[None] + N.arange(nb)[:, None] * (3 * m + 3), N.tile(N.array(((WOOD + .5) / 8, .5)), (nb * (3 * m + 3), 1)), N.repeat((up * .5 + out)[:, None], 3 * m + 3, 1))
    # twigs on both sides of each, hanging a little
    cnt = N.maximum(3, (L / apart * (1 - bare)).astype(int)); i = N.repeat(I, cnt * 2); s = N.concatenate([N.repeat(N.linspace(.10, .985, c), 2) for c in cnt]) + r.normal(0, .012, len(i)); s = N.clip(s, .05, 1); sg = N.where(N.arange(len(i)) % 2, 1., -1.); P = C(i, s); P2 = C(i, N.clip(s + .03, 0, 1.05)); tan = unit(P2 - P); P[:, 2] = N.maximum(P[:, 2], 3 + 4 * s)
    l = N.clip(twig_ * (L[i] / wide) ** .35 * N.minimum(1, 2.3 * (1.06 - s)) * N.minimum(1, .45 + 2.4 * s) * r.uniform(.6, 1.2, len(i)), 5, 99); a = r.normal(.95, .16, len(i)) * (1 - .55 * s ** 3); D = unit(tan * N.cos(a)[:, None] + side[i] * (sg * N.sin(a))[:, None] - up * (r.choice((.15, .5, 1.1, 1.7, -.45), len(i), p=(.26, .24, .22, .14, .14)) * r.uniform(.6, 1.2, len(i)) * (1 - .75 * t[i]))[:, None]); tip = P + D * l[:, None]; tip[:, 2] = N.maximum(tip[:, 2], 1.5); D = unit(tip - P)
    age = N.clip(r.normal(0, .5, len(i)), 0, 1); col = r.integers(0, 4, len(i)); dead_ = (s < .34) & (r.random(len(i)) < .35 * (1 - t[i])); col = N.where(dead_, DEAD, col); frost = (r.random(len(i)) < snow * .42) & (D[:, 2] > -.75); col = N.where(frost, SNOW + 1, col); face = unit(N.cross(D, up + r.normal(0, .55, D.shape))); o = unit(P - N.concatenate([mid(P[:, 2]), P[:, 2:]], 1)); Mt = o * .55 + up * .6
    lay = unit(N.cross(face, D)); [f.blades(P + D * (l * g)[:, None], tip, x, N.minimum(4.6, 1.5 + l * .10) * k, col, .22, .8, Mt + x * h) for x, k, g, h in ((face, 1., .04, .25), (lay, .8, .12, .25))] # the body of the twig: two crossed blades
    q = N.repeat(N.arange(len(i)), per); w = N.tile((N.arange(per) + .5) / per, len(i)) + r.normal(0, .02, len(q)); j = N.where(N.arange(len(q)) % 2, 1., -1.); A = P[q] + D[q] * (l[q] * w)[:, None]; ln = N.clip(l[q] * .17, 2.8, 5.4) * r.uniform(.8, 1.25, len(q)) * (1 - .3 * w); th = r.uniform(0, 2 * pi, len(q)); B = A + unit(D[q] * .8 + face[q] * N.cos(th)[:, None] + lay[q] * N.sin(th)[:, None]) * ln[:, None]
    if per: f.blades(A, B, unit(D[q] + r.normal(0, .2, D[q].shape)), N.clip(ln * .30, .8, 1.5), col[q], .25 + .25 * s[q], .55 + .43 * w, Mt[q] + unit(B - A) * .4)
    top = C(I, N.ones(nb)); f.blades(top - unit(tan[N.cumsum(cnt * 2) - 1]) * 4, top + unit(tan[N.cumsum(cnt * 2) - 1]) * N.clip(L * .09, 3, 14)[:, None], side, N.clip(L * .012, .8, 2.4), 2, .4, .95, up * .6 + out)
    if snow: # what lay down on the branches: two or three lumps on each, round above and closed below, with a ragged edge. As one smooth plank it was a sheet of paper near the eye
        pick = N.repeat(N.flatnonzero((r.random(nb) < snow) & (L > 14)), 3); pick = pick[r.random(len(pick)) < .85]; k = len(pick); ms, mc = 9, 9; s0 = r.uniform(.12, .78, k); s1 = N.minimum(.98, s0 + r.uniform(.12, .30, k)); c = N.stack([C(pick, s0 + (s1 - s0) * x) for x in N.linspace(0, 1, ms)], 1); c[:, :, 2] = N.maximum(c[:, :, 2], 4); rough = lambda lo, hi: (lambda q: (q + .35 * (N.roll(q, 1, 1) + N.roll(q, -1, 1))) / 1.7)(r.uniform(lo, hi, (k, ms, mc)))
        W = (N.clip(L[pick] * .075, 2., 7.5) * r.uniform(.6, 1.25, k))[:, None] * (N.sin(N.linspace(.1, pi - .1, ms)) ** .55)[None]; th = N.linspace(0, 2 * pi, mc)[None, None]; o = rough(.55, 1.45); o[:, :, -1] = o[:, :, 0]; y = W[..., None] * N.cos(th) * o; h = W[..., None] * N.where(N.sin(th) > 0, 1.05, .30) * N.sin(th) * o + .4
        row = c[:, :, None] + side[pick][:, None, None] * y[..., None] + up * h[..., None]; g = N.array([v for i in range(ms - 1) for j in range(mc - 1) for v in (i * mc + j, i * mc + j + mc + 1, i * mc + j + 1, i * mc + j, i * mc + j + mc, i * mc + j + mc + 1)]); nrm = unit(row - (c[:, :, None] + up * .2)); light = .5 + .45 * N.sin(th) * N.ones((k, ms, mc))
        f.add(row, g[None] + N.arange(k)[:, None] * ms * mc, N.stack([N.full(k * ms * mc, (SNOW + .5) / 8), light.ravel()], 1), nrm + up * .25)
    f.done()
pieces['SpruceA'] = lambda: spruce(1, 1750, 390, 45, 8.6, 44, 17); pieces['SpruceB'] = lambda: spruce(2, 1320, 300, 30, 8., 40, 17); pieces['SpruceC'] = lambda: spruce(3, 860, 205, 18, 7., 34, 16)
pieces['SpruceYoungA'] = lambda: spruce(4, 330, 98, 8, 4.8, 22, 14); pieces['SpruceYoungB'] = lambda: spruce(5, 190, 66, 5, 4.2, 16, 13)
pieces['SnowSpruceA'] = lambda: spruce(6, 900, 200, 16, 8., 34, 12, .6); pieces['SnowSpruceB'] = lambda: spruce(7, 380, 105, 8, 5.2, 23, 11, .65); pieces['SnowSpruceC'] = lambda: spruce(8, 200, 68, 5, 4.4, 16, 11, .7)

def clean_snow(): # the same without the litter in its photograph
    def make():
        c = N.asarray(Image.open(ROOT / 'Art/island/surfaces/snow_02_c.jpg').convert('RGB').resize((1024, 1024), Image.LANCZOS), 'f') / 255; g = N.maximum(c.mean(-1, keepdims=True), .70); return surface('SnowDrift', picture(save((.55 * g + .42) * N.array((.955, .975, 1.)), 'snowdrift_c.jpg')), picture(MADE / 'snowcap_n.jpg', data=True), None, k=.72)
    snow_(); return once('snowdrift', make)
def drift(seed, L, W, H, bow, nx=72, ny=44): # snow the wind has laid down: a long back towards the wind (-X), a sharp crest, a hollow lee; its edges run under the ground
    V = []
    for i in range(nx + 1):
        for j in range(ny + 1):
            v = j / ny * 2 - 1; x = (i / nx * 2 - 1); crest = .22 + .16 * n2(v * 1.3, seed) + .05 * n2(v * 5, seed + 3); end = max(0, 1 - abs(v) ** 2.2 * (1 + .25 * n2(v * 2, seed + 8))); up_ = (min(1, max(0, (x + 1) / (1 + crest))) ** 1.7 if x < crest else max(0, 1 - ((x - crest) / (.40 + .1 * n2(v * 2, seed + 5)))) ** 1.9); y = v * W / 2; X = x * L / 2 - bow * v * v
            h = H * up_ * end * (.82 + .3 * n2(v * 1.7, x * 1.2, seed)) + (.9 * sin((X + 9 * n2(X / 40, y / 40, seed)) / 3.4) * n2(X / 60, y / 50, seed + 2) + 2.2 * n2(X / 35, y / 35, seed)) * min(1, up_ * end * 5); rim = max(abs(x), abs(v)); V.append((X, y + 14 * n2(X / 90, seed), h - 5 * max(0, rim - .8) / .2 - 1.2))
    m = ny + 1; F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(nx) for j in range(ny)]; o = shape('drift', V, F, clean_snow(), [[(V[k][0] / 160, V[k][1] / 160) for k in q] for q in F]); o.data.polygons.foreach_set('use_smooth', [True] * len(F))
pieces['SnowDrift1'] = lambda: drift(3., 460, 300, 62, 50); pieces['SnowDrift2'] = lambda: drift(11., 320, 520, 78, 95); pieces['SnowDrift3'] = lambda: drift(23., 240, 170, 30, 22, 48, 32)

if __name__ == '__main__': run(('Spruce', 'Snow'))
