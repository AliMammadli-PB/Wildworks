"""Broken, mossy branches that lie in the wild and can be picked up as wood.
  blender -b -P Art/blender/wildwood.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
One sheet for all: bark with moss on its upper side (u .25 is up), at the right the torn wood of the ends. Every blade of moss is a triangle. Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from things import *
from island import n2
import numpy as N, cv2
pieces.clear(); S, BARK, LEN = 1024, .86, 55.    # LEN: centimetres of length to one sheet
def sheet():
    r = N.random.default_rng(5)
    def cloud(k, seed): # a noise that closes on itself both ways
        q = N.random.default_rng(seed).normal(size=(S, S)); f = N.hypot(N.fft.fftfreq(S)[:, None], N.fft.fftfreq(S)[None]) * S; q = N.fft.ifft2(N.fft.fft2(q) * N.exp(-(f / k) ** 2)).real; return (q / q.std()).astype('f')
    w = int(S * BARK); a = cv2.resize(cv2.imread(str(ROOT / 'Art/polyhaven/bark_brown_02/bark_brown_02_Diffuse.jpg')), (S, S), interpolation=cv2.INTER_AREA)[..., ::-1].astype('f') / 255
    b = N.concatenate([a, a[:, :80]], 1); t = N.linspace(0, 1, 80)[None, :, None]; b = b[:, :S].copy(); b[:, -80:] = b[:, -80:] * (1 - t) + a[:, :80] * t; b = cv2.resize(b, (w, S), interpolation=cv2.INTER_AREA)
    g = b.mean(-1, keepdims=True); hi = g[..., 0] - cv2.GaussianBlur(g[..., 0], (0, 0), 12); b = (b * .45 + g * .55) * N.array((.80, .72, .64), 'f') * .85; c1, c2, c3 = cloud(5, 1)[:, :w], cloud(26, 2)[:, :w], cloud(190, 3)[:, :w]
    u = N.arange(w) / w; top = N.cos((u - .25) * 2 * pi)[None]; moss = N.clip((top * 1.15 + .42 * c1 + .22 * c2 + hi * -1.2 - .42) / .30, 0, 1); lichen = N.clip((c2 * .8 + .5 * c3 - 1.55) / .25, 0, 1) * (1 - moss) * .7
    green = N.array((.20, .235, .055), 'f') * (1 + .30 * c3[..., None] + .16 * c2[..., None]) + N.array((.05, .035, -.01), 'f') * c1[..., None] * .5; b = b * (1 - lichen[..., None]) + N.array((.46, .50, .42), 'f') * lichen[..., None]; b = b * (1 - moss[..., None]) + N.clip(green, .03, 1) * moss[..., None]
    wood = N.tile(cloud(300, 9)[:1, :S - w], (S, 1)) * .10 + .05 * cloud(60, 11)[:, :S - w] + .72; wood = wood[..., None] * N.array((.56, .455, .34), 'f'); img = N.concatenate([b, wood], 1); h = N.concatenate([hi * 1.8 * (1 - moss) + moss * (.35 + .10 * c3 + .1 * c2), wood[..., 0] * .5], 1)
    gx, gy = N.gradient(h, axis=1) * 5, N.gradient(h, axis=0) * 5; nz = 1 / N.sqrt(gx ** 2 + gy ** 2 + 1); nor = N.stack([-gx * nz, gy * nz, nz], -1) * .5 + .5
    return img, nor, moss
def mat():
    def make(): img, nor, mat.moss = sheet(); m = surface('WildWood', picture(save(img, 'wildwood_c.jpg')), picture(save(nor, 'wildwood_n.jpg'), data=True), None, k=.86); m.use_backface_culling = False; return m
    return once('wildwood', make)
unit = lambda v: v / (N.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def branch(points, r0, r1, seed, ends=(1, 1), n=14, hair=44., ground=True): # points: its way; ends: 1 torn off, 0 grown on; hair: blades of moss to a square of 2 cm
    r = N.random.default_rng(seed); m_ = mat(); P = N.array(points, 'f'); d = N.r_[0, N.cumsum(N.linalg.norm(N.diff(P, axis=0), axis=1))]; L = d[-1]; k = max(6, int(L / 2.4)); s = N.linspace(0, L, k + 1); sm = N.linspace(-1, 1, 9)
    c = N.stack([N.mean([N.interp(s + e * 2.5, d, P[:, i]) for e in sm], 0) for i in range(3)], 1); c[:, 1] += [.5 * n2(x / 16, seed) for x in s]; c[:, 2] += [.4 * n2(x / 14, seed, 7) for x in s]; t = unit(N.gradient(c, axis=0)); side = unit(N.cross(t, (0, 0, 1.))); up = N.cross(side, t); A = N.arange(n + 1) / n * 2 * pi
    R = r0 + (r1 - r0) * (s / L) ** .9; knots = [(r.uniform(.1, .9) * L, r.uniform(0, 2 * pi)) for _ in range(int(L / 22))]; RR = N.array([[R[i] * (1 + .10 * n2(cos(a) * 1.2, sin(a) * 1.2 + s[i] / 9, seed) + .07 * n2(cos(a) * 3, sin(a) * 3 + s[i] / 3, seed + 4) + sum(.35 * math.exp(-((s[i] - ks) / 2.) ** 2 - ((a - ka + pi) % (2 * pi) - pi) ** 2 * 3) for ks, ka in knots)) for a in A] for i in range(k + 1)]); RR[:, -1] = RR[:, 0]
    X = c[:, None] + side[:, None] * (N.cos(A)[None] * RR)[..., None] + up[:, None] * (N.sin(A)[None] * RR)[..., None]; off = r.random()
    if ground: X[:, :, 2] = N.where(X[:, :, 2] < .1, .1 - (.1 - X[:, :, 2]) * .35, X[:, :, 2])
    V, F, U = [tuple(q) for q in X.reshape(-1, 3)], [], []; uv = lambda i, j: (j / n * BARK * .996 + .002, s[i] / LEN + off)
    for i in range(k):
        for j in range(n): F.append([i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1]); U.append([uv(i, j), uv(i + 1, j), uv(i + 1, j + 1), uv(i, j + 1)])
    for e, i, w in ((ends[0], 0, -1), (ends[1], k, 1)): # torn: long splinters at one side, a hollow at the other
        if not e: continue
        a0 = r.uniform(0, 2 * pi); lean = lambda a: .5 + .5 * cos(a - a0); base = i * (n + 1); q = len(V); m2 = n * 2
        for ring, (f, l) in enumerate(((.93, .5), (.62, 1.1), (.28, .8))):
            for j in range(m2): a = j / m2 * 2 * pi; spike = (r.uniform(.1, .5) if j % 2 else r.uniform(.6, 1.5)) * (.4 + 2.0 * lean(a)) * R[i] * l * .62; p = c[i] + (side[i] * cos(a) + up[i] * sin(a)) * R[i] * f + t[i] * w * spike; V.append((p[0], p[1], max(.1, p[2])))
        V.append(tuple(c[i] + t[i] * w * R[i] * .15)); W = lambda a, h: (BARK + .01 + .125 * a, h)
        for j in range(m2):
            o, o2 = base + j // 2, base + (j + 1) // 2; g = [o, q + j, q + (j + 1) % m2] + ([o2] if o2 != o else []); g = g[::-1] if w < 0 else g; F.append(g); U.append([W((j + (v >= q) * (v - q == (j + 1) % m2)) / m2, 0 if v < q else .06) for v in g])
            for ring in (0, 1): g = [q + ring * m2 + j, q + ring * m2 + m2 + j, q + ring * m2 + m2 + (j + 1) % m2, q + ring * m2 + (j + 1) % m2]; g = g[::-1] if w < 0 else g; F.append(g); U.append([W(((v - q) % m2 if (v - q) % m2 or j < m2 - 1 else m2) / m2, .06 + .06 * ((v - q) // m2)) for v in g])
            g = [q + 2 * m2 + j, len(V) - 1, q + 2 * m2 + (j + 1) % m2]; g = g[::-1] if w < 0 else g; F.append(g); U.append([W(j / m2, .18), W(j / m2, .24), W((j + 1) / m2, .18)])
    o = shape('branch', V, F, m_, U); o.data.polygons.foreach_set('use_smooth', [x < k * n for x in range(len(F))])
    # moss: blades where the sheet is green
    m = int(L * 2 * pi * (r0 + r1) / 2 * hair / 4); a = r.uniform(0, 1, m); x = r.uniform(0, L, m); v_ = 1 - (x / LEN + off) % 1; ok = mat.moss[N.clip((v_ * S).astype(int), 0, S - 1), N.clip((a * S * BARK).astype(int), 0, int(S * BARK) - 1)] > .75; a, x = a[ok], x[ok]; m = len(a)
    if not m: return
    fi = x / L * k; i = N.minimum(fi.astype(int), k - 1); fj = a * n; j = N.minimum(fj.astype(int), n - 1); fi, fj = (fi - i)[:, None], (fj - j)[:, None]; p = (X[i, j] * (1 - fi) + X[i + 1, j] * fi) * (1 - fj) + (X[i, j + 1] * (1 - fi) + X[i + 1, j + 1] * fi) * fj; nrm = unit(p - (c[i] * (1 - fi) + c[i + 1] * fi)); tan = unit(N.cross(nrm, unit(r.normal(size=(m, 3))))); h = r.uniform(.22, .55, (m, 1)); lean = unit(nrm * .75 + r.normal(0, .8, (m, 3))); lean = unit(lean + nrm * N.maximum(0, .25 - (lean * nrm).sum(1, keepdims=True))); tan = unit(N.cross(lean, nrm)); w = r.uniform(.07, .13, (m, 1))
    T = N.stack([p + tan * w - nrm * .04, p - tan * w - nrm * .04, p + lean * h], 1); flip = (N.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * nrm).sum(1) < 0; T[flip] = T[flip][:, (1, 0, 2)]; cu, cv = a * BARK, x / LEN + off; UV = N.stack([N.stack([cu + e, cv + g], 1) for e, g in ((-.003, 0), (.003, 0), (0, .006))], 1); me = bpy.data.meshes.new('moss'); me.from_pydata((T.reshape(-1, 3) / 100).tolist(), [], N.arange(m * 3).reshape(-1, 3).tolist()); ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', UV.astype('f').ravel()); me.materials.append(m_); me.polygons.foreach_set('use_smooth', [True] * m); me.normals_split_custom_set_from_vertices(N.repeat(unit(nrm + .3 * lean), 3, 0).tolist()); q = bpy.data.objects.new('moss', me); sc.collection.objects.link(q); parts.append(q)
def one(): # an arm-long piece with stubs
    branch([(-48, 3, 3.6), (-20, -2, 3.4), (8, 1, 4.6), (47, -6, 3.0)], 4.0, 2.7, 1); branch([(4, 0, 5), (12, 8, 9), (17, 13, 15)], 1.7, 1.2, 2, (0, 1), 9); branch([(24, -2, 4), (32, -10, 5), (39, -16, 5)], 1.4, .9, 3, (0, 1), 8); branch([(-26, 0, 4), (-30, -7, 7)], 1.3, 1.0, 4, (0, 1), 8)
def two(): # two broken from one another
    branch([(-36, -9, 3.4), (0, -5, 3.2), (33, -11, 3.3)], 3.4, 3.0, 11); branch([(-25, 14, 2.6), (-4, 4, 3.4), (8, -6, 8.2), (24, -22, 4.0), (30, -27, 2.4)], 2.5, 1.8, 12); branch([(-14, 8, 4), (-16, 0, 8), (-15, -5, 12)], 1.0, .7, 13, (0, 1), 8)
def three(): # a fork
    branch([(-55, -3, 4.2), (-25, 2, 3.9), (0, 0, 4.4)], 4.4, 3.5, 21, (1, 0)); branch([(-6, 0, 4.4), (14, 9, 4.2), (38, 14, 5.6), (62, 26, 2.4)], 3.0, 1.6, 22, (0, 1), 12); branch([(-6, 0, 4.2), (16, -9, 3.2), (44, -15, 2.4)], 2.5, 1.5, 23, (0, 1), 11); branch([(30, 13, 5), (36, 5, 9), (45, 3, 14)], 1.1, .6, 24, (0, 1), 8)
def four(): # thin stuff for a fire
    for q in range(6): r = N.random.default_rng(40 + q); a = r.normal(0, .32) + .25; l = r.uniform(18, 27); y = r.uniform(-6, 6); z = 1. + q * .75; branch([(-l * cos(a), y - l * sin(a), z), (0, y + r.normal(0, 1.5), z + .5), (l * cos(a), y + l * sin(a), max(.9, z - .8))], r.uniform(.8, 1.3), r.uniform(.5, .8), 50 + q, (1, 1), 8, 24.)
pieces.update(WoodWild1=one, WoodWild2=two, WoodWild3=three, WoodWild4=four)
if __name__ == '__main__': run()
