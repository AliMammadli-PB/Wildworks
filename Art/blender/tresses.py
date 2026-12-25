"""Real hair for the people of the game (Art/blender/people.py, afloat.py): strips with many cut-out strands on them, laid over the painted hair along the way it grows.
  python Art/blender/tresses.py IN.glb OUT.glb          the name of the file says whose hair it is: GX_Mate, GX_NigarAfloat or GX_RaufAfloat
Only adds one part, '<name>_opacity', with one picture, '<pre>_opacity_C', to the file: body, bones, weights and clip stay as they are, to the byte. No Blender needed (numpy, scipy, Pillow, OpenCV).
Places are in metres, Z up, facing -Y. The order is that of a groomer: regions with one arrow each, then clumps, then strips; the outline first, loose hairs last."""
import sys, json, struct, io
import numpy as np, cv2
from math import pi, sin, cos, radians
from pathlib import Path
from PIL import Image
from scipy.spatial import cKDTree
rng = np.random.default_rng(27)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def step(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def noise(P, size, seed=0, n=24):  # soft uneven spots about `size` across, from -1 to 1
    r = np.random.default_rng(seed); k = unit(r.normal(0, 1, (n, 3))) * r.uniform(.6, 1.6, (n, 1)) * 2 * pi / size; return np.clip(np.sin(P @ k.T + r.uniform(0, 2 * pi, n)).sum(1) / n ** .5 * .9, -1, 1)
KIND = {5121: ('u1', 1), 5123: ('<u2', 2), 5125: ('<u4', 4), 5126: ('<f4', 4)}; WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
up = lambda A: np.stack([A[:, 0], -A[:, 2], A[:, 1]], 1); down = lambda A: np.stack([A[:, 0], A[:, 2], -A[:, 1]], 1)   # glTF has Y up

class File:   # a .glb that is only added to
    def __init__(s, path): b = Path(path).read_bytes(); n = struct.unpack('<I', b[12:16])[0]; s.j = json.loads(b[20:20 + n]); s.b = bytearray(b[28 + n:28 + n + struct.unpack('<I', b[20 + n:24 + n])[0]])
    def get(s, i): a = s.j['accessors'][i]; v = s.j['bufferViews'][a['bufferView']]; t, w = KIND[a['componentType']][0], WIDE[a['type']]; assert v.get('byteStride') in (None, w * KIND[a['componentType']][1]); return np.frombuffer(s.b, t, a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w).copy()
    def view(s, data, target=None):
        s.b += b'\0' * (-len(s.b) % 4); v = {'buffer': 0, 'byteOffset': len(s.b), 'byteLength': len(data)}; s.b += data; s.j['bufferViews'].append({**v, 'target': target} if target else v); return len(s.j['bufferViews']) - 1
    def put(s, A, like, target=34962): A = np.asarray(A); a = {'bufferView': s.view(A.tobytes(), target), 'componentType': like, 'count': len(A), 'type': {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4'}[A.shape[1]]}; s.j['accessors'].append(a); return len(s.j['accessors']) - 1
    def part(s, word): m = s.j['materials']; return next(p for p in s.j['meshes'][0]['primitives'] if m[p['material']]['name'].endswith(word))
    def picture(s, name): i = next(i for i in s.j['images'] if i['name'].endswith(name)); v = s.j['bufferViews'][i['bufferView']]; o = v.get('byteOffset', 0); return Image.open(io.BytesIO(bytes(s.b[o:o + v['byteLength']]))), i
    def save(s, path):   # packed anew, without what nothing points to any more
        old, s.b = s.b, bytearray()
        for v in s.j['bufferViews']: o = v.get('byteOffset', 0); d = old[o:o + v['byteLength']]; s.b += b'\0' * (-len(s.b) % 4); v['byteOffset'] = len(s.b); s.b += d
        s.b += b'\0' * (-len(s.b) % 4); s.j['buffers'][0]['byteLength'] = len(s.b); t = json.dumps(s.j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); Path(path).write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(s.b)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(s.b), 0x004E4942) + bytes(s.b))

class Scalp:   # the outer skin of the head as many points: place, smooth normal, painted colour, whether hair is painted there
    def __init__(s, f, hair, n=160000, skin=lambda x, y: ~((y > .58) & (x < .40)) & (y < .72)):   # skin: which corner of the picture; mouth and eyeballs have their own
        p = f.part('_head'); a = p['attributes']; V, N, UV = up(f.get(a['POSITION'])).astype(float), up(f.get(a['NORMAL'])).astype(float), f.get(a['TEXCOORD_0']).astype(float); T = f.get(p['indices']).reshape(-1, 3).astype(int); s.J, s.W = f.get(a['JOINTS_0']), f.get(a['WEIGHTS_0']); T = T[skin(*UV[T].mean(1).T)]; s.T = T
        A, B, C = (V[T[:, k]] for k in range(3)); w = np.linalg.norm(np.cross(B - A, C - A), axis=1); t = rng.choice(len(T), n, p=w / w.sum()); u, v = np.sqrt(rng.random(n)), rng.random(n); s.t, s.q = t, np.stack([1 - u, u * (1 - v), u * v], 1); mix = lambda X: (X[T[t]] * s.q[..., None]).sum(1)
        s.P, s.uv = mix(V), mix(UV); im = np.asarray(f.picture('_head_C')[0].convert('RGB')); h = len(im); soft = cv2.GaussianBlur(im, (0, 0), h / 700); x, y = np.clip((s.uv % 1) * h, 0, h - 1).astype(int).T; s.C = soft[y, x].astype(float); s.raw = im[y, x].astype(float); s.near = cKDTree(s.P); N = unit(mix(N)); s.N = unit(N[s.near.query(s.P, k=60)[1][:, ::3]].mean(1)); s.N *= np.sign((s.N * N).sum(1, keepdims=True) + 1e-9)
        s.on = hair(s).astype(float); s.on = s.on[s.near.query(s.P, k=24)[1]].mean(1); s.edge = cKDTree(s.P[(s.on > .35) & (s.on < .65)])   # the hairline
    def at(s, P, k=6): d, i = s.near.query(P, k=k); w = 1 / (d + 1e-4); w = (w / w.sum(-1, keepdims=True))[..., None]; return (s.P[i] * w).sum(-2), unit((s.N[i] * w).sum(-2)), (s.on[i] * w[..., 0]).sum(-1)
    def scatter(s, gap, weight=None, least=.5):  # roots about gap(P) apart, everywhere where hair grows
        i = rng.permutation(np.flatnonzero(s.on > least)); i = i[:60000]; g = gap(s.P[i]) if callable(gap) else np.full(len(i), gap); keep, free = [], np.ones(len(i), bool); t = cKDTree(s.P[i])
        for k in range(len(i)):
            if free[k]: keep.append(k); free[t.query_ball_point(s.P[i[k]], g[k])] = False
        return i[keep]

class Groom:
    COLS, ROWS, W, H = 16, 2, 128, 512
    def __init__(s, scalp): s.s, s.out = scalp, []
    def strands(s, roots, length, flow, height, width, segs=5, clump=None, pull=.5, wave=(.0, .03), row=None, over=.010, flick=.35, roll=.25, stray=.12, tuck=.55, least=.5, wild=.26):
        """Strips from the roots. length(P), height(P), width(P): metres; flow(P, N): the way hair lies there; clump: points whose own line draws the strips near it, wild: how much these lines differ; wave: how far and how long it swings; over: how far past the hairline it may reach; tuck: how much of its height the tip gives back, flick: how much that differs; least: a strip that the hairline would cut to less of its length than this is left out"""
        S = s.s; P0 = S.P[roots]; n = len(P0); L = length(P0) * rng.uniform(.75, 1.15, n)
        if clump is None: c = None; phase = rng.uniform(0, 2 * pi, n); turn = rng.normal(0, stray, n)
        else: C0 = S.P[clump]; c = cKDTree(C0).query(P0)[1]; q = rng.uniform(0, 2 * pi, len(C0)); a = rng.normal(0, wild, len(C0)); phase = q[c] + rng.normal(0, .4, n); turn = a[c] + rng.normal(0, stray, n)
        def walk(P, L, phase, turn, fine=12):  # along the head, each step set back on it; also how far it has gone past the hairline
            path, past = [P], [np.zeros(len(P))]; o = P
            for i in range(fine):
                _, N, on = S.at(P); d = flow(P, N); d = unit(d - N * (d * N).sum(1, keepdims=True)); b = np.cross(N, d); g = turn + wave[0] * np.cos(phase + 2 * pi * (i / fine) * L / wave[1]); d = d * np.cos(g)[:, None] + b * np.sin(g)[:, None]; P = S.at(P + d * (L / fine)[:, None])[0]; path.append(P); past.append(past[-1] + (S.at(P)[2] < .4) * L / fine)
            return np.stack(path, 1), np.stack(past, 1)
        path, past = walk(P0, L, phase, turn); lim = (over(P0) if callable(over) else np.full(n, over)) * rng.uniform(.4, 1.25, n); far = np.where(past[:, -1] > lim, (past < lim[:, None]).sum(1) / past.shape[1], 1.); keep = (L * far > .006) & (far > least); P0, L, far, phase, turn, roots = (x[keep] for x in (P0, L, far, phase, turn, roots)); n = len(P0)
        path, _ = walk(P0, L * far, phase, turn, segs * 2); path = path[:, ::2]; k = np.linspace(0, 1, segs + 1)
        if c is not None: g, _ = walk(C0, length(C0), q, a, segs * 2); to = g[:, ::2][c[keep]]; path = path + (to - path) * (pull * k ** 1.4)[None, :, None] * step(np.linalg.norm(to[:, -1] - path[:, -1], axis=1), .05, .02)[:, None, None]
        for _ in range(2): path[:, 1:-1] = path[:, 1:-1] * .5 + (path[:, 2:] + path[:, :-2]) * .25   # no sharp bends
        flat, N, _ = S.at(path.reshape(-1, 3), 24); path, N = flat.reshape(n, -1, 3), N.reshape(n, -1, 3); H = height(P0) * rng.uniform(.65, 1.25, n); rise = (1 - np.clip(1 - k / .55, 0, 1) ** 2)[None] * (1 + (flick * rng.normal(0, 1., n) - tuck)[:, None] * (np.clip(k / .55 - 1, 0, 1)[None] / .82) ** 1.8); R = path + N * (H[:, None] * rise - .0012 * (1 - k)[None])[..., None]
        T = unit(np.gradient(R, axis=1)); B = unit(np.cross(T, N)); r = rng.normal(0, roll, n)[:, None, None]; B = B * np.cos(r) + N * np.sin(r); w = (width(P0) if callable(width) else np.full(n, width)) * rng.uniform(.6, 1.35, n); half = w[:, None] / 2 * np.interp(k, [0, .3, 1], [.8, 1, .82])[None]; G = unit(np.cross(B, T)); G *= np.sign((G * N).sum(-1, keepdims=True) + 1e-9)
        s.out.append(dict(R=R, B=B, half=half, N=unit(N * .8 + G * .35 + B * rng.normal(0, .30, n)[:, None, None] + T * (.22 * (.5 - k))[None, :, None]), G=G, C=S.C[roots], root=roots, row=rng.integers(0, s.ROWS, n) if row is None else np.full(n, row), H=H)); return s
    def picture(s, tones, hairs=(64, 26)):  # each tone in its own columns, root below; row 0 full locks, row 1 thin ones with ragged ends
        k = 2; W, H = s.W * k, s.H * k; big = np.zeros((s.ROWS * s.H, s.COLS * s.W, 4), np.uint8)
        for c in range(s.COLS):
            tone = tones[c % len(tones)]
            for r in range(s.ROWS):
                col = np.zeros((H, W, 3), np.uint8); col[:] = np.clip(tone * .75, 0, 255); alpha = np.zeros((H, W), np.uint8); tips = rng.uniform(.14, .86, 6 if r == 0 else 4) * W; tall = rng.uniform(.55, 1., len(tips)); n = 22; bend = rng.normal(0, .05) * W; mid = rng.uniform(.4, .6) * W; seq = [(0, i) for i in range(hairs[r])] + [(1, i) for i in range(hairs[r])] + [(2, i) for i in range(5 + 3 * r)]
                for kind, i in seq:   # below: dark and broad; above: thin, with light; last: single hairs that leave the lock
                    x0 = np.clip(rng.normal(.5, .21), .08, .92) * W; q = np.argmin(np.abs(tips - x0) + rng.uniform(0, .25, len(tips)) * W); g = tips[q]; high = tall[q] * (rng.uniform(.70, .98) if kind else rng.uniform(.45, .80)); x1 = np.clip(x0 + (g - x0) * rng.uniform(.6, 1.02) + rng.normal(0, .022) * W, .07 * W, .93 * W); bow, ph = bend + rng.normal(0, .02) * W, rng.uniform(0, 6)
                    if kind == 2: x1 = rng.uniform(.07, .93) * W; bow *= 2
                    v0 = rng.uniform(0, .10) if i % 3 else 0; shade = rng.normal((.66, 1.02, 1.12)[kind], .19); warm = rng.normal(0, .035); wide = rng.uniform(*((2., 3.6), (1.0, 2.0), (.9, 1.3))[kind]) * k / 2; old = None
                    for j in range(n + 1):
                        v = v0 + (1 - v0) * j / n; x = x0 + (x1 - x0) * v ** 1.25 + bow * sin(pi * v) + .012 * W * sin(ph + v * 9); x = mid + (x - mid) * min(1, .30 + v / .16); p = (np.clip(x, .05 * W, .95 * W), H - 1 - v * high * (H - 10))
                        if old:
                            light = (.50 + .50 * min(1, v / .30)) * (1 + .16 * sin(pi * min(1, max(0, (v - .25) / .6)))); z = tuple(float(q) for q in np.clip(tone * shade * light * (1 + warm, 1, 1 - warm), 0, 255)); a, b = (tuple(int(round(e * 16)) for e in q) for q in (old, p)); w = max(1, int(round(wide * (1 - v ** 2 * .88)))); cv2.line(col, a, b, z, w, cv2.LINE_AA, 4); cv2.line(alpha, a, b, 255, w, cv2.LINE_AA, 4)
                        old = p
                alpha[:, :8] = alpha[:, -8:] = 0; big[r * s.H:(r + 1) * s.H, c * s.W:(c + 1) * s.W] = np.dstack([cv2.resize(col, (s.W, s.H), interpolation=cv2.INTER_AREA), cv2.resize(alpha, (s.W, s.H), interpolation=cv2.INTER_AREA)])
        return big
    def gather(s, tones):  # all strips as one mesh. Low strips take the darker tones: light does not reach them
        S = s.s; V, N, UV, F, RT, base = [], [], [], [], [], 0; lum = tones @ (.3, .59, .11)
        for g in s.out:
            n, m = g['R'].shape[:2]; k = np.linspace(0, 1, m); want = np.minimum(g['C'] @ (.3, .59, .11) * 1.3, np.quantile(lum, .75)) * rng.normal(1, .12, n) * (.80 + .30 * np.argsort(np.argsort(g['H'])) / n); t = np.abs(want[:, None] - lum[None]).argmin(1); col = t + len(tones) * rng.integers(0, s.COLS // len(tones), n); u0, u1 = (col + .04) / s.COLS, (col + .96) / s.COLS; swap = rng.random(n) < .5; u0, u1 = np.where(swap, u1, u0), np.where(swap, u0, u1); v1 = (g['row'] + 1) / s.ROWS - .002; v = v1[:, None] - (1 / s.ROWS - .004) * k
            a, b = (g['R'] + q * g['B'] * g['half'][..., None] for q in (-1, 1)); X = np.stack([a, b], 2).reshape(-1, 3); q = np.arange(m - 1)[:, None] * 2 + np.array([0, 1, 3, 2]); f = (np.arange(n)[:, None, None] * 2 * m + q).reshape(-1, 4) + base; c = np.cross(X[f[:, 1] - base] - X[f[:, 0] - base], X[f[:, 2] - base] - X[f[:, 0] - base]); turn = (c * np.repeat(g['G'][:, :-1].reshape(-1, 3), 1, 0)).sum(1) < 0; f[turn] = f[turn][:, ::-1]
            V.append(X); N.append(np.repeat(g['N'].reshape(-1, 3), 2, 0)); UV.append(np.stack([np.stack([np.repeat(u0[:, None], m, 1), np.repeat(u1[:, None], m, 1)], 2), np.repeat(v[:, :, None], 2, 2)], -1).reshape(-1, 2)); F.append(f); RT.append(np.repeat(g['root'], 2 * m)); base += len(X)
        V, N, UV, F, RT = map(np.concatenate, (V, N, UV, F, RT)); F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); return V, unit(N), UV, F, RT
def tones_of(S, k=8, gain=1.36): c = S.raw[S.on > .97]; l = c @ (.3, .59, .11); c = c[(l < np.quantile(l, .97)) & (c[:, 0] < c[:, 2] * 1.9 + 14)] * gain; c = c[rng.choice(len(c), 8000)].astype(np.float32); _, _, t = cv2.kmeans(c, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, .5), 2, cv2.KMEANS_PP_CENTERS); return t[np.argsort(t.sum(1))].astype(float)
def weights(S, RT):   # those of the skin the roots stand in
    tri = S.T[S.t[RT]]; full = np.zeros((len(RT), 256), np.float32)
    for c in range(3):
        for b in range(4): np.add.at(full, (np.arange(len(RT)), S.J[tri[:, c], b]), S.W[tri[:, c], b] * S.q[RT, c])
    o = np.argsort(-full, 1)[:, :4]; W = np.take_along_axis(full, o, 1); W[W < .01] = 0; W /= W.sum(1, keepdims=True); return np.where(W > 0, o, 0).astype(np.uint8), W.astype(np.float32)
def add(f, meshes, img, name, pre):  # the new part into the file: meshes are pairs of a Scalp and what gather() gave for it. Hair that was there keeps its strips and gets the upper half of the picture
    V, N, UV, F, J, W, base = [], [], [], [], [], [], 0
    for S, (v, n, uv, t, RT) in meshes: j, w = weights(S, RT); [a.append(b) for a, b in ((V, v), (N, n), (UV, uv), (F, t + base), (J, j), (W, w))]; base += len(v)
    V, N, UV, F, J, W = map(np.concatenate, (V, N, UV, F, J, W)); V, N = down(V), down(N); new = len(F); before = [p for p in f.j['meshes'][0]['primitives'] if f.j['materials'][p['material']]['name'].endswith('_opacity')]
    if before:
        p = before[0]; a = p['attributes']; v, n, uv, j, w = (f.get(a[k]) for k in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0')); F = np.concatenate([f.get(p['indices']).reshape(-1, 3).astype(int), F + len(v)]); V, N, J, W = (np.concatenate(q) for q in ((v, V), (n, N), (j, J), (w, W))); UV = np.concatenate([np.clip(uv, [-9, 0], [9, 1]) * [1, .5], UV * [1, .5] + [0, .5]]); old = np.asarray(f.picture('_opacity_C')[0]); assert old.shape[:2] == img.shape[:2]; img = np.concatenate([old, img]); f.j['meshes'][0]['primitives'].remove(p)
    old = f.part('_head')['attributes']; X = V.astype('<f4'); at = {'POSITION': f.put(X, 5126), 'NORMAL': f.put(N.astype('<f4'), 5126), 'TEXCOORD_0': f.put(UV.astype('<f4'), 5126)}; f.j['accessors'][at['POSITION']].update(min=X.min(0).tolist(), max=X.max(0).tolist())
    if 'COLOR_0' in old: at['COLOR_0'] = f.put(np.full((len(V), 4), 255, 'u1'), 5121); f.j['accessors'][at['COLOR_0']]['normalized'] = True
    if 'COLOR_1' in old: at['COLOR_1'] = f.put(np.full((len(V), 4), 65535, '<u2'), 5123); f.j['accessors'][at['COLOR_1']]['normalized'] = True
    at['JOINTS_0'], at['WEIGHTS_0'] = f.put(J.astype('u1'), 5121), f.put(W.astype('<f4'), 5126); q = io.BytesIO(); Image.fromarray(img).save(q, 'PNG'); idx = f.put(F.reshape(-1, 1).astype('<u4'), 5125, 34963)
    if before: _, i = f.picture('_opacity_C'); v = f.j['bufferViews'][i['bufferView']]; v['byteOffset'], v['byteLength'] = len(f.b), len(q.getvalue()); f.b += q.getvalue(); m = p['material']
    else:
        f.j['images'].append({'bufferView': f.view(q.getvalue()), 'mimeType': 'image/png', 'name': f'{pre}_opacity_C'}); f.j['textures'].append({'sampler': 0, 'source': len(f.j['images']) - 1}); m = len(f.j['materials'])
        f.j['materials'].append({'name': f'{name}_opacity', 'alphaMode': 'MASK', 'alphaCutoff': .4, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorTexture': {'index': len(f.j['textures']) - 1}, 'metallicFactor': 0, 'roughnessFactor': .62}})
    f.j['meshes'][0]['primitives'].append({'attributes': at, 'indices': idx, 'material': m}); print('WW hair', name, new, 'new triangles,', len(F), 'in the part, picture', img.shape)

# --- the friend: tousled, a hand's width on top, short over the ears -----------------------------------------------------------------
def mate(f):
    lum = lambda s: s.C @ (.3, .59, .11); x = lambda s: s.uv[:, 0] % 1; y = lambda s: s.uv[:, 1] % 1
    S = Scalp(f, lambda s: (lum(s) < 88) & ~((np.abs(x(s) - .5) < .145) & (y(s) > .165)) & ~((np.abs(x(s) - .5) < .26) & (y(s) > .335)) & (y(s) < .47) & (s.P[:, 2] > 1.60)); g = Groom(S); crown = np.array([-.010, .072, 1.772])
    top = lambda P: step(P[:, 2], 1.705, 1.765); front = lambda P: step(P[:, 1], .0, -.075) * top(P); nape = lambda P: step(P[:, 2], 1.675, 1.635)
    def flow(P, N):
        d = unit(P - crown); d = d - N * (d * N).sum(1, keepdims=True); r = np.linalg.norm(P - crown, axis=1); a = .75 * np.exp(-(r / .045) ** 2); d = unit(d); d = d * np.cos(a)[:, None] + np.cross(N, d) * np.sin(a)[:, None]; d = unit(d) + np.array([1., 0, 0]) * (top(P) * (.6 * step(P[:, 1], .05, -.03) + .30 * step(P[:, 1], -.04, -.09)))[:, None] + np.array([0, 0, -.75]) * (1 - top(P))[:, None] + np.array([0, .30, 0]) * (nape(P) + .6 * step(np.abs(P[:, 0]), .06, .08) * step(P[:, 2], 1.72, 1.68))[:, None]
        t = .42 * noise(P, .07, 4); d = unit(d); return d * np.cos(t)[:, None] + np.cross(N, d) * np.sin(t)[:, None]
    length = lambda P: .027 + .032 * top(P) + .006 * front(P) - .006 * nape(P); height = lambda P: .0042 + .0085 * top(P) + .0055 * front(P); over = lambda P: .004 + .011 * front(P); c = S.scatter(lambda P: .014 + .006 * top(P))
    g.strands(S.scatter(.0085, least=.45), lambda P: length(P) * .62, flow, lambda P: height(P) * .38, .011, 3, None, over=over, roll=.15, flick=.1, least=.3)     # the low layer: closes the scalp
    g.strands(S.scatter(.0078), length, flow, lambda P: height(P) * .75, lambda P: .0095 + .003 * top(P) - .004 * front(P), 5, c, .40, (.14, .06), over=over)                           # the locks
    g.strands(S.scatter(.0100), lambda P: length(P) * 1.05, flow, lambda P: height(P) * 1.18, lambda P: .008 + .004 * top(P) - .005 * front(P), 6, c, .50, (.16, .06), over=over, flick=.5, tuck=.35)     # the outline
    g.strands(S.scatter(.0170), lambda P: length(P) * .95, flow, lambda P: height(P) * 1.35, .006, 5, None, 0, (.18, .06), row=1, over=over, flick=.6, stray=.35, tuck=0)  # loose ones
    rim = S.scatter(.0045, least=.45); rim = rim[S.on[rim] < .85]; g.strands(rim, lambda P: .013 + .017 * front(P), flow, lambda P: .0022 + .0085 * front(P), lambda P: .0055 - .001 * front(P), 4, None, 0, (.2, .04), row=1, over=lambda P: over(P) * 1.3, flick=.45, stray=.30, tuck=.25, least=.6)     # the hairline: narrow and thin
    t = tones_of(S); add(f, [(S, g.gather(t))], g.picture(t), 'GX_Mate', 'm027')

# --- Nigar: combed back into a tail ---------------------------------------------------------------------------------------------------
def nigar(f):
    lum = lambda s: s.C @ (.3, .59, .11); x = lambda s: np.abs(s.uv[:, 0] % 1 - .5); y = lambda s: s.uv[:, 1] % 1; tie = np.array([.001, .148, 1.667]); away = lambda P: np.linalg.norm(P - tie, axis=1)
    S = Scalp(f, lambda s: (lum(s) < 92) & ~((x(s) < .15) & (y(s) > .19)) & ~((x(s) > .22) & (x(s) < .295) & (y(s) > .29) & (y(s) < .43)) & (y(s) < .47) & (away(s.P) > .017)); g = Groom(S); g.H = 1024
    def flow(P, N): d = tie - P; d = unit(d - N * (d * N).sum(1, keepdims=True)); t = .10 * noise(P, .05, 7); return d * np.cos(t)[:, None] + np.cross(N, d) * np.sin(t)[:, None]
    left = lambda P: np.maximum(away(P) * 1.06 - .012, .008); high = lambda P: .0012 + .0022 * step(away(P), .02, .07); c = S.scatter(.016); long = lambda n: lambda P: np.minimum(n, left(P)); no = lambda P: .05
    g.strands(S.scatter(.0105, least=.45), long(.060), flow, lambda P: high(P) * .5, .011, 4, None, over=no, roll=.08, flick=.1, tuck=.4, stray=.03)
    g.strands(S.scatter(.0095, least=.42), long(.100), flow, high, .010, 6, c, .15, (.03, .10), over=no, roll=.14, flick=.2, tuck=.5, stray=.03, wild=.04)
    g.strands(S.scatter(.0115, least=.42), long(.090), flow, lambda P: high(P) * 1.35, .0075, 6, c, .20, (.04, .09), row=1, over=no, roll=.2, flick=.3, tuck=.5, stray=.05, wild=.05)
    rim = S.scatter(.0038, least=.30); rim = rim[(S.on[rim] < .85) & (away(S.P[rim]) > .05)]; g.strands(rim, lambda P: .034 + 0 * P[:, 0], flow, lambda P: .0016 + 0 * P[:, 0], .0055, 4, None, 0, (.08, .04), row=1, over=no, roll=.12, flick=.3, tuck=.4, stray=.08)   # the hairline
    fly = S.scatter(.030); g.strands(fly, long(.060), flow, lambda P: .0052 + 0 * P[:, 0], .004, 6, None, 0, (.30, .05), row=1, over=no, flick=.8, tuck=.1, stray=.22)   # single hairs that came loose
    # the tail: the same hair, hanging from the tie
    Q = Scalp(f, lambda s: np.linalg.norm(s.P - tie, axis=1) > .014, 60000, lambda x, y: (x > .45) & (y > .58)); Q.on[(Q.P[:, 1] < tie[1] - .002)] = 0; h = Groom(Q); h.H = 1024
    def hang(P, N): d = np.array([0, .5, -.25]) * step(np.linalg.norm(P - tie, axis=1), .06, .02)[:, None] + np.array([0, 0, -1.]); t = .16 * noise(P, .05, 9); d = unit(d - N * (d * N).sum(1, keepdims=True)); return d * np.cos(t)[:, None] + np.cross(N, d) * np.sin(t)[:, None]
    if (Q.on > .5).any():
        c = Q.scatter(.018); h.strands(Q.scatter(.0095), lambda P: .075 + 0 * P[:, 0], hang, lambda P: .0030 + 0 * P[:, 0], .010, 6, c, .4, (.12, .06), over=no, flick=.6, tuck=.2)
        h.strands(Q.scatter(.0130), lambda P: .085 + 0 * P[:, 0], hang, lambda P: .0060 + 0 * P[:, 0], .007, 6, c, .5, (.16, .06), row=1, over=no, flick=.9, tuck=0, stray=.2)
    t = tones_of(S, gain=1.2); add(f, [(S, g.gather(t)), (Q, h.gather(t))], g.picture(t), 'GX_Nigar', 'f007')

# --- Rauf: what the cap leaves free, and the beard ---------------------------------------------------------------------------------------
def rauf(f):
    lum = lambda s: s.C @ (.3, .59, .11); x = lambda s: np.abs(s.uv[:, 0] % 1 - .5); y = lambda s: s.uv[:, 1] % 1; cap = Scalp(f, lambda s: lum(s) < 999, 60000, lambda x, y: (y > .69) & (x > .18) | (y < .28) & (np.abs(x - .5) > .17))
    S = Scalp(f, lambda s: (lum(s) < 72) & (x(s) > .155) & ~((x(s) < .225) & (y(s) > .372)) & ~((x(s) > .215) & (x(s) < .285) & (y(s) > .30) & (y(s) < .43)) & (y(s) < .47) & (cap.near.query(s.P)[0] > .002), skin=lambda x, y: (y < .69) & (y > .20)); g = Groom(S)
    def flow(P, N): d = np.array([0, .30, -1.]); d = d - N * (d * N).sum(1, keepdims=True); d = unit(d); t = .35 * noise(P, .03, 5); return d * np.cos(t)[:, None] + np.cross(N, d) * np.sin(t)[:, None]
    one = lambda v: lambda P: v + 0 * P[:, 0]; c = S.scatter(.011)
    g.strands(S.scatter(.0058, least=.45), one(.014), flow, one(.0016), .007, 3, None, over=one(.0015), roll=.12, flick=.1, least=.6)
    g.strands(S.scatter(.0056), one(.019), flow, one(.0032), .0062, 4, c, .4, (.12, .04), over=one(.0025), flick=.4, tuck=.45, least=.7)
    g.strands(S.scatter(.0080), one(.020), flow, one(.0044), .0048, 4, c, .4, (.2, .04), row=1, over=one(.003), flick=.7, tuck=.3, stray=.2, least=.7)
    rim = S.scatter(.0030, least=.35); rim = rim[S.on[rim] < .85]; g.strands(rim, one(.008), flow, one(.0012), .0028, 3, None, 0, (.1, .03), row=1, over=one(.003), flick=.3, stray=.22, tuck=.3, least=.6)
    t = tones_of(S, gain=1.15); add(f, [(S, g.gather(t))], g.picture(t), 'GX_Rauf', 'm022')
WHO = {'GX_Mate': mate, 'GX_NigarAfloat': nigar, 'GX_RaufAfloat': rauf}
if __name__ == '__main__': a, b = sys.argv[1:3]; f = File(a); assert 'hair' not in f.j['asset'].get('extras', {}), 'this one has its hair already'; WHO[Path(a).stem](f); f.j['asset']['extras'] = {'hair': 'tresses.py'}; f.save(b)
