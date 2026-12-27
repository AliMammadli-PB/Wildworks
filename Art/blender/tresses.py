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
import faces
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
    def paint(s, name, im): _, i = s.picture(name); q = io.BytesIO(); Image.fromarray(im).save(q, 'PNG'); i['bufferView'] = s.view(q.getvalue()); i['mimeType'] = 'image/png'
    def rough(s, zones):   # the head's roughness anew; zones(X, Y, colour): pairs of a mask and the value from 0 to 1
        im = np.asarray(s.picture('_head_R')[0].convert('RGB')).copy(); c = np.asarray(s.picture('_head_C')[0].convert('RGB').resize(im.shape[1::-1])).astype(float); Y, X = (np.mgrid[:im.shape[0], :im.shape[1]] + .5) / im.shape[0]
        for m, v in zones(X, Y, c): m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5); im[..., 1] = im[..., 1] * (1 - m) + 255 * v * m
        s.paint('_head_R', im)
    def save(s, path):   # packed anew, without what nothing points to any more
        old, s.b = s.b, bytearray()
        for v in s.j['bufferViews']: o = v.get('byteOffset', 0); d = old[o:o + v['byteLength']]; s.b += b'\0' * (-len(s.b) % 4); v['byteOffset'] = len(s.b); s.b += d
        s.b += b'\0' * (-len(s.b) % 4); s.j['buffers'][0]['byteLength'] = len(s.b); t = json.dumps(s.j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4); Path(path).write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(t) + len(s.b)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(s.b), 0x004E4942) + bytes(s.b))

class Scalp:   # the outer skin of the head as many points: place, smooth normal, painted colour, whether hair is painted there
    def __init__(s, f, hair, n=160000, skin=lambda x, y: ~((y > .58) & (x < .40)) & (y < .72)):   # skin: which corner of the picture; mouth and eyeballs have their own
        p = f.part('_head'); a = p['attributes']; V, N, UV = up(f.get(a['POSITION'])).astype(float), up(f.get(a['NORMAL'])).astype(float), f.get(a['TEXCOORD_0']).astype(float); T = f.get(p['indices']).reshape(-1, 3).astype(int); s.J, s.W = f.get(a['JOINTS_0']), f.get(a['WEIGHTS_0']); T = T[skin(*UV[T].mean(1).T)]; s.T = T
        A, B, C = (V[T[:, k]] for k in range(3)); w = np.linalg.norm(np.cross(B - A, C - A), axis=1); t = rng.choice(len(T), n, p=w / w.sum()); u, v = np.sqrt(rng.random(n)), rng.random(n); s.t, s.q = t, np.stack([1 - u, u * (1 - v), u * v], 1); mix = lambda X: (X[T[t]] * s.q[..., None]).sum(1)
        s.P, s.uv = mix(V), mix(UV); im = np.asarray(f.picture('_head_C')[0].convert('RGB')); h = len(im); soft = cv2.GaussianBlur(im, (0, 0), h / 700); x, y = np.clip((s.uv % 1) * h, 0, h - 1).astype(int).T; s.C = soft[y, x].astype(float); s.raw = im[y, x].astype(float); s.near = cKDTree(s.P); N = unit(mix(N)); s.N = unit(N[s.near.query(s.P, k=60)[1][:, ::3]].mean(1)); s.N *= np.sign((s.N * N).sum(1, keepdims=True) + 1e-9)
        s.on = hair(s).astype(float); s.on = s.on[s.near.query(s.P, k=24)[1]].mean(1); s.on *= cKDTree(s.P[s.on > .5]).query_ball_point(s.P, .010, return_length=True) > .30 * s.near.query_ball_point(s.P, .010, return_length=True); s.edge = cKDTree(s.P[(s.on > .35) & (s.on < .65)])   # the hairline
    def at(s, P, k=6): d, i = s.near.query(P, k=k); w = 1 / (d + 1e-4); w = (w / w.sum(-1, keepdims=True))[..., None]; return (s.P[i] * w).sum(-2), unit((s.N[i] * w).sum(-2)), (s.on[i] * w[..., 0]).sum(-1)
    def inward(s, P): return s.edge.query(P)[0]   # how far from the hairline
    def scatter(s, gap, least=.5, thin=0.):  # roots about gap(P) apart, everywhere where hair grows; over the last `thin` metres to the hairline fewer and fewer
        i = rng.permutation(np.flatnonzero(s.on > least)); i = i[:60000]; g = gap(s.P[i]) if callable(gap) else np.full(len(i), gap); keep, free = [], np.ones(len(i), bool); t = cKDTree(s.P[i])
        for k in range(len(i)):
            if free[k]: keep.append(k); free[t.query_ball_point(s.P[i[k]], g[k])] = False
        i = i[keep]; return i[s.inward(s.P[i]) >= thin * rng.random(len(i))] if thin else i

class Groom:
    COLS, ROWS, W, H = 16, 2, 128, 512
    def __init__(s, scalp): s.s, s.out = scalp, []
    def strands(s, roots, length, flow, height, width, segs=5, clump=None, pull=.5, wave=(.0, .03), row=None, over=.010, flick=.35, roll=.25, stray=.12, tuck=.55, least=.5, wild=.26, facet=1., foot=.8):
        """Strips from the roots. length(P), height(P), width(P): metres; flow(P, N): the way hair lies there; clump: points whose own line draws the strips near it, wild: how much these lines differ; wave: how far and how long it swings; over: how far past the hairline it may reach; tuck: how much of its height the tip gives back, flick: how much that differs; least: a strip that the hairline would cut to less of its length than this is left out; facet: how much the strips differ in the light they catch, foot: how broad a strip begins"""
        S = s.s; P0 = S.P[roots]; n = len(P0); stray = stray(P0) if callable(stray) else stray; L = length(P0) * rng.uniform(.75, 1.15, n)
        if clump is None: c = None; phase = rng.uniform(0, 2 * pi, n); turn = rng.normal(0, stray, n)
        else: C0 = S.P[clump]; c = cKDTree(C0).query(P0)[1]; q = rng.uniform(0, 2 * pi, len(C0)); a = rng.normal(0, wild, len(C0)); phase = q[c] + rng.normal(0, .4, n); turn = a[c] + rng.normal(0, stray, n)
        def walk(P, L, phase, turn, fine=12):  # along the head, each step set back on it; also how far it has gone past the hairline
            path, past = [P], [np.zeros(len(P))]; o = P
            for i in range(fine):
                _, N, on = S.at(P); d = flow(P, N); d = unit(d - N * (d * N).sum(1, keepdims=True)); b = np.cross(N, d); g = turn + wave[0] * np.cos(phase + 2 * pi * (i / fine) * L / wave[1]); d = d * np.cos(g)[:, None] + b * np.sin(g)[:, None]; P = S.at(P + d * (L / fine)[:, None])[0]; path.append(P); past.append(past[-1] + (S.at(P)[2] < .4) * L / fine)
            return np.stack(path, 1), np.stack(past, 1)
        path, past = walk(P0, L, phase, turn); lim = (over(P0) if callable(over) else np.full(n, over)) * rng.uniform(.1, 1.5, n); far = np.where(past[:, -1] > lim, (past < lim[:, None]).sum(1) / past.shape[1], 1.); keep = (L * far > .006) & (far > least); P0, L, far, phase, turn, roots = (x[keep] for x in (P0, L, far, phase, turn, roots)); n = len(P0)
        path, _ = walk(P0, L * far, phase, turn, segs * 2); path = path[:, ::2]; k = np.linspace(0, 1, segs + 1)
        if c is not None: g, _ = walk(C0, length(C0), q, a, segs * 2); to = g[:, ::2][c[keep]]; path = path + (to - path) * (pull * k ** 1.4)[None, :, None] * step(np.linalg.norm(to[:, -1] - path[:, -1], axis=1), .05, .02)[:, None, None]
        for _ in range(2 if segs < 7 else 9): path[:, 1:-1] = path[:, 1:-1] * .5 + (path[:, 2:] + path[:, :-2]) * .25   # no sharp bends
        flat, N, _ = S.at(path.reshape(-1, 3), 24); path, N = flat.reshape(n, -1, 3), N.reshape(n, -1, 3)
        for _ in range(6): N[:, 1:-1] = N[:, 1:-1] * .5 + (N[:, 2:] + N[:, :-2]) * .25   # the head has facets, the hair over it has none
        N = unit(N); H = height(P0) * rng.uniform(.65, 1.25, n); bob = flick(P0) if callable(flick) else flick; rise = (1 - np.clip(1 - k / .55, 0, 1) ** 2)[None] * (1 + (bob * rng.normal(0, 1., n) - tuck)[:, None] * (np.clip(k / .55 - 1, 0, 1)[None] / .82) ** 1.8); R = path + N * (H[:, None] * rise - .0012 * (1 - k)[None])[..., None]
        for _ in range(0 if segs < 7 else 3): R[:, 1:-1] = R[:, 1:-1] * .5 + (R[:, 2:] + R[:, :-2]) * .25
        T = unit(np.gradient(R, axis=1)); B = unit(np.cross(T, N)); r = rng.normal(0, roll, n)[:, None, None]; B = B * np.cos(r) + N * np.sin(r); w = (width(P0) if callable(width) else np.full(n, width)) * rng.uniform(.6, 1.35, n); half = w[:, None] / 2 * np.interp(k, [0, .3, 1], [foot, 1, .82])[None]; G = unit(np.cross(B, T)); G *= np.sign((G * N).sum(-1, keepdims=True) + 1e-9)
        s.out.append(dict(R=R, B=B, half=half, N=unit(N * .8 + G * .35 + B * rng.normal(0, .42 * facet, n)[:, None, None] + T * (.22 * (.5 - k)[None] + rng.normal(0, .20 * facet, n)[:, None])[..., None]), G=G, C=S.C[roots], root=roots, row=rng.integers(0, s.ROWS, n) if row is None else np.full(n, row), H=H)); return s
    def picture(s, tones, hairs=(64, 26), late=.10):  # late: over how much of the height the hairs begin; hair combed back shows where it begins
        # each tone in its own columns, root below; row 0 full locks; row 1 thin ones with ragged ends in the left half, a few single short hairs (kind 2) in the right half
        k = 2; W, H = s.W * k, s.H * k; big = np.zeros((s.ROWS * s.H, s.COLS * s.W, 4), np.uint8)
        for c in range(s.COLS):
            tone = tones[c % len(tones)]
            for r in range(s.ROWS):
                wisp = r == 1 and c >= s.COLS // 2; col = np.zeros((H, W, 3), np.uint8); col[:] = np.clip(tone * (.9 if wisp else .75), 0, 255); alpha = np.zeros((H, W), np.uint8); tips = rng.uniform(.14, .86, 6 if r == 0 else 4) * W; tall = rng.uniform(.55, 1., len(tips)); n = 22; bend = rng.normal(0, .05) * W; mid = rng.uniform(.4, .6) * W; seq = [(0, i) for i in range(hairs[r])] + [(1, i) for i in range(hairs[r])] + [(2, i) for i in range(5 + 3 * r)]
                if wisp: seq = [(3, i) for i in range(11)]
                for kind, i in seq:   # below: dark and broad; above: thin, with light; last: single hairs that leave the lock
                    x0 = np.clip(rng.normal(.5, .21), .08, .92) * W; q = np.argmin(np.abs(tips - x0) + rng.uniform(0, .25, len(tips)) * W); g = tips[q]; high = tall[q] * (rng.uniform(.70, .98) if kind else rng.uniform(.45, .80)); x1 = np.clip(x0 + (g - x0) * rng.uniform(.6, 1.02) + rng.normal(0, .022) * W, .07 * W, .93 * W); bow, ph = bend + rng.normal(0, .02) * W, rng.uniform(0, 6)
                    if kind == 3: x0 = rng.uniform(.08, .92) * W; x1 = np.clip(x0 + rng.normal(0, .16) * W, .07 * W, .93 * W); high = rng.uniform(.35, .97); bow = rng.normal(0, .07) * W
                    if kind == 2: x1 = rng.uniform(.07, .93) * W; bow *= 2
                    v0 = rng.uniform(0, late) if i % 3 or late > .2 else 0; shade = rng.normal((.66, 1.02, 1.12, 1.05)[kind], .19); warm = rng.normal(0, .035); wide = rng.uniform(*((2., 3.6), (1.0, 2.0), (.9, 1.3), (1.7, 2.6))[kind]) * k / 2; old = None
                    for j in range(n + 1):
                        v = v0 + (1 - v0) * j / n; x = x0 + (x1 - x0) * v ** 1.25 + bow * sin(pi * v) + .012 * W * sin(ph + v * 9); x = x if wisp else mid + (x - mid) * min(1, .30 + v / .16); p = (np.clip(x, .05 * W, .95 * W), H - 1 - v * high * (H - 10))
                        if old:
                            light = 1 if wisp else (.50 + .50 * min(1, v / .30)) * (1 + .16 * sin(pi * min(1, max(0, (v - .25) / .6)))); z = tuple(float(q) for q in np.clip(tone * shade * light * (1 + warm, 1, 1 - warm), 0, 255)); a, b = (tuple(int(round(e * 16)) for e in q) for q in (old, p)); w = max(1, int(round(wide * (1 - v ** 2 * .88)))); cv2.line(col, a, b, z, w, cv2.LINE_AA, 4); cv2.line(alpha, a, b, 255, w, cv2.LINE_AA, 4)
                        old = p
                alpha[:, :8] = alpha[:, -8:] = 0; big[r * s.H:(r + 1) * s.H, c * s.W:(c + 1) * s.W] = np.dstack([cv2.resize(col, (s.W, s.H), interpolation=cv2.INTER_AREA), cv2.resize(alpha, (s.W, s.H), interpolation=cv2.INTER_AREA)])
        return big
    def gather(s, tones, even=0.):  # even: how much the painted light and shade under the strips is left out, from 0 to 1. all strips as one mesh. Low strips take the darker tones: light does not reach them
        S = s.s; V, N, UV, F, RT, base = [], [], [], [], [], 0; lum = tones @ (.3, .59, .11)
        for g in s.out:
            n, m = g['R'].shape[:2]; k = np.linspace(0, 1, m); want = g['C'] @ (.3, .59, .11); want = np.minimum((want + (np.quantile(S.C[S.on > .9] @ (.3, .59, .11), .6) - want) * even) * 1.3, np.quantile(lum, .75)) * rng.normal(1, .12, n) * (.80 + .22 * even + (.30 - .20 * even) * np.argsort(np.argsort(g['H'])) / n); t = np.abs(want[:, None] - lum[None]).argmin(1); half = s.COLS // 2; col = np.where(g['row'] == 0, t + half * rng.integers(0, 2, n), np.where(g['row'] == 1, t, t + half)); g['row'] = np.minimum(g['row'], 1); u0, u1 = (col + .04) / s.COLS, (col + .96) / s.COLS; swap = rng.random(n) < .5; u0, u1 = np.where(swap, u1, u0), np.where(swap, u0, u1); v1 = (g['row'] + 1) / s.ROWS - .002; v = v1[:, None] - (1 / s.ROWS - .004) * k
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
    if before: _, i = f.picture('_opacity_C'); v = f.j['bufferViews'][i['bufferView']]; v['byteOffset'], v['byteLength'] = len(f.b), len(q.getvalue()); f.b += q.getvalue(); m = p['material']; f.j['materials'][m]['pbrMetallicRoughness']['roughnessFactor'] = .8; f.j['materials'][m].setdefault('extensions', {})['KHR_materials_specular'] = {'specularFactor': .35}; f.j['extensionsUsed'] = sorted({*f.j.get('extensionsUsed', []), 'KHR_materials_specular'})
    else:
        f.j['images'].append({'bufferView': f.view(q.getvalue()), 'mimeType': 'image/png', 'name': f'{pre}_opacity_C'}); f.j['textures'].append({'sampler': 0, 'source': len(f.j['images']) - 1}); m = len(f.j['materials'])
        f.j['materials'].append({'name': f'{name}_opacity', 'alphaMode': 'MASK', 'alphaCutoff': .4, 'doubleSided': True, 'pbrMetallicRoughness': {'baseColorTexture': {'index': len(f.j['textures']) - 1}, 'metallicFactor': 0, 'roughnessFactor': .8}, 'extensions': {'KHR_materials_specular': {'specularFactor': .35}}}); f.j['extensionsUsed'] = sorted({*f.j.get('extensionsUsed', []), 'KHR_materials_specular'})   # hair lying flat would else mirror the sky as one grey sheet
    f.j['meshes'][0]['primitives'].append({'attributes': at, 'indices': idx, 'material': m}); print('WW hair', name, new, 'new triangles,', len(F), 'in the part, picture', img.shape)

def rounder(f, parts, where, passes=2, least=.007, bend=9.):
    """Outlines without corners: edges that bend by more than `bend` degrees between their ends (below 0: all of them) are parted in the middle, and the middle goes out onto the arc. parts: names of the parts, where(P): which places. Both sides of a seam get the same middle, so nothing opens."""
    for z in range(passes):
        least, bend = (least, bend) if z == 0 else (least * 1.2, bend * 1.1); P = [p for p in f.j['meshes'][0]['primitives'] if f.j['materials'][p['material']]['name'].endswith(parts)]; D = [{k: f.get(i) for k, i in p['attributes'].items()} for p in P]; X = np.concatenate([d['POSITION'] for d in D]).astype(float); N = np.concatenate([d['NORMAL'] for d in D]).astype(float); _, key = np.unique(np.round(X, 5), axis=0, return_inverse=True); key = key.ravel(); M = np.zeros((key.max() + 1, 3)); np.add.at(M, key, N); M = unit(M)[key]; o = 0
        for p, d in zip(P, D):
            n = len(d['POSITION']); x, m, w = X[o:o + n], M[o:o + n], key[o:o + n]; o += n; T = f.get(p['indices']).reshape(-1, 3).astype(int); E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); U, back = np.unique(E, axis=0, return_inverse=True); back = back.ravel().reshape(3, -1).T; a, b = U.T
            split = (np.linalg.norm(x[a] - x[b], axis=1) > least) & ((bend < 0) | ((m[a] * m[b]).sum(1) < cos(radians(bend)))) & ((m[a] * m[b]).sum(1) > -.2) & where(up((x[a] + x[b]) / 2)); new = np.full(len(U), -1); new[split] = n + np.arange(split.sum()); a, b = a[split], b[split]; mid = (x[a] + x[b]) / 2; mid = mid - .25 * (((mid - x[a]) * m[a]).sum(1, keepdims=True) * m[a] + ((mid - x[b]) * m[b]).sum(1, keepdims=True) * m[b]); at = {}
            for k, v in d.items():
                if k == 'POSITION': q = mid
                elif k == 'NORMAL': q = unit(v[a].astype(float) + v[b])
                elif k in ('JOINTS_0', 'WEIGHTS_0'): continue
                elif k == 'TEXCOORD_0': q = (v[a].astype(float) + v[b]) / 2
                else: q = v[a]
                at[k] = np.concatenate([v, q.astype(v.dtype)])
            full = np.zeros((len(a), 256), np.float32)
            for e in (a, b):
                for c in range(4): np.add.at(full, (np.arange(len(e)), d['JOINTS_0'][e, c]), d['WEIGHTS_0'][e, c] / 2)
            j = np.argsort(-full, 1)[:, :4]; q = np.take_along_axis(full, j, 1); q /= q.sum(1, keepdims=True); at['JOINTS_0'] = np.concatenate([d['JOINTS_0'], np.where(q > 0, j, 0).astype(d['JOINTS_0'].dtype)]); at['WEIGHTS_0'] = np.concatenate([d['WEIGHTS_0'], q]); out = []
            for t, e in zip(T, new[back]):   # e: the new middles of the edges 0-1, 1-2, 2-0
                c = int((e >= 0).sum())
                if c == 0: out.append(t); continue
                if c == 3: out += [(t[0], e[0], e[2]), (e[0], t[1], e[1]), (e[2], e[1], t[2]), (e[0], e[1], e[2])]; continue
                k = int(np.flatnonzero(e >= 0)[0]) if c == 1 else (int(np.flatnonzero(e < 0)[0]) + 1) % 3; t, e = np.roll(t, -k), np.roll(e, -k)   # the edge(s) to part come first
                out += [(t[0], e[0], t[2]), (e[0], t[1], t[2])] if c == 1 else [(e[0], t[1], e[1]), (t[0], e[0], e[1]), (t[0], e[1], t[2])]
            for k, v in at.items(): i = f.put(v, f.j['accessors'][p['attributes'][k]]['componentType']); f.j['accessors'][i].update({q: f.j['accessors'][p['attributes'][k]][q] for q in ('normalized',) if q in f.j['accessors'][p['attributes'][k]]}); p['attributes'][k] = i
            v = at['POSITION']; f.j['accessors'][p['attributes']['POSITION']].update(min=v.min(0).tolist(), max=v.max(0).tolist()); p['indices'] = f.put(np.array(out, '<u4').reshape(-1, 1), 5125, 34963); print('WW rounder', f.j['materials'][p['material']]['name'], len(T), 'to', len(out))

# --- the friend: tousled, a hand's width on top, short over the ears -----------------------------------------------------------------
def mate(f):
    rounder(f, ('_body', '_head', '_Jacket'), lambda P: (P[:, 2] > 1.38) & (np.abs(P[:, 0]) < .27)); rounder(f, ('_head',), lambda P: P[:, 2] > 1.52, 1, .0055, 7.)
    faces.move(f, up, down, [('brow', -1, (0, .3, 1.7), 13), ('browin', 1, (-.4, .2, -1.1), 9), ('mouth', 1, (1.1, -.6, 1.7), 9), ('mouth', -1, (.3, 0, .4), 8), ('cheek', 1, (0, .8, .9), 14), ('lid', 1, (0, 0, -1.5), 7), ('lid', -1, (0, 0, -1.2), 7)]); med = faces.paint(f, (.262, .931), 1., fringe=lambda x, y: .88 * step(np.abs(x - .5), .10, .15) * step(y, .39, .31), spots=16, seed=3, thin=lambda x, y: .85 * step(y, .335, .415) * step(np.abs(x - .5), .165, .175) * step(np.abs(x - .5), .235, .222))
    lum = lambda s: s.C @ (.3, .59, .11); x = lambda s: s.uv[:, 0] % 1; y = lambda s: s.uv[:, 1] % 1
    S = Scalp(f, lambda s: (lum(s) < 88 + 10 * ((np.abs(x(s) - .5) < .25) & (np.abs(x(s) - .5) > .125) & (y(s) > .145) & (y(s) < .31))) & ~((np.abs(x(s) - .5) < .132) & (y(s) > .165)) & ~((np.abs(x(s) - .5) < .26) & (y(s) > .335)) & (y(s) < .47) & (s.P[:, 2] > 1.60)); g = Groom(S); crown = np.array([-.010, .072, 1.772])
    top = lambda P: step(P[:, 2], 1.705, 1.765) * (.06 + .94 * step(S.N[S.near.query(P)[1], 2], .15, .60)); front = lambda P: step(P[:, 1], .0, -.075) * top(P); nape = lambda P: step(P[:, 2], 1.675, 1.635)
    def flow(P, N):
        d = unit(P - crown); d = d - N * (d * N).sum(1, keepdims=True); r = np.linalg.norm(P - crown, axis=1); a = .75 * np.exp(-(r / .045) ** 2); d = unit(d); d = d * np.cos(a)[:, None] + np.cross(N, d) * np.sin(a)[:, None]; d = unit(d) + np.array([1., 0, 0]) * (top(P) * (.6 * step(P[:, 1], .05, -.03) + .30 * step(P[:, 1], -.04, -.09)))[:, None] + np.array([0, 0, -.75]) * (1 - top(P))[:, None] + np.array([0, .30, 0]) * (nape(P) + .6 * step(np.abs(P[:, 0]), .06, .08) * step(P[:, 2], 1.72, 1.68))[:, None]
        t = .42 * noise(P, .07, 4); d = unit(d); return d * np.cos(t)[:, None] + np.cross(N, d) * np.sin(t)[:, None]
    length = lambda P: .019 + .038 * top(P) + .006 * front(P) - .002 * nape(P); calm = lambda v: lambda P: v * (.22 + .78 * top(P)); height = lambda P: (.0022 + .0060 * top(P) + .0030 * front(P)) * (.40 + .60 * step(S.inward(P), .0, .022)); over = lambda P: .004 + .013 * front(P); up_ = lambda q: q[top(S.P[q]) > .16]; low = lambda q: q[top(S.P[q]) < .30]; c = S.scatter(lambda P: .014 + .006 * top(P)); temple = lambda q: (np.abs(S.uv[q, 0] % 1 - .5) < .25) & (S.uv[q, 1] % 1 > .145); back = lambda q, d: q[~temple(q) | (S.inward(S.P[q]) > d)]   # at the temple no broad strip begins near the edge: there the single hairs below do the work
    g.strands(back(S.scatter(.0095, least=.45, thin=.004), .010), lambda P: length(P) * .62, flow, lambda P: height(P) * .38, .011, 3, None, over=over, roll=.12, flick=.1, least=.3, facet=.5)     # the low layer: closes the scalp
    # the sides and the nape: clipped, so many narrow strips that lie close and overlap; no single one may be told from the rest
    side = lambda v: lambda P: v * (1 - .25 * nape(P)); g.strands(back(low(S.scatter(.0052, thin=.007)), .006), side(.021), flow, lambda P: height(P) * .75, .0046, 4, None, 0, (.10, .05), over=over, roll=.10, flick=.12, stray=.10, tuck=.5, facet=.30, row=1)
    g.strands(low(S.scatter(.0040, thin=.009)), side(.017), flow, lambda P: height(P) * .95, .0044, 3, None, 0, (.12, .05), over=over, roll=.10, flick=.18, stray=.13, tuck=.45, facet=.30, row=2)
    # the top: laid forward and to one side, each lock on the one behind it
    g.strands(up_(S.scatter(.0072, thin=.009)), length, flow, lambda P: height(P) * .80, lambda P: .0058 - .0022 * front(P), 8, c, .35, (.12, .06), over=over, flick=calm(.14), roll=.14, stray=.08, tuck=.62, facet=.55)
    g.strands(up_(S.scatter(.0070, thin=.014)), lambda P: length(P) * 1.05, flow, lambda P: height(P) * 1.10, lambda P: .0042 - .0010 * front(P), 9, c, .40, (.14, .06), over=over, flick=calm(.20), roll=.14, stray=.09, tuck=.58, facet=.55, row=1)
    fine = up_(S.scatter(.0062)); g.strands(fine, length, flow, lambda P: height(P) * 1.22, .0032, 9, c, .28, (.16, .06), row=1, over=over, flick=.20, roll=.14, stray=.12, tuck=.52, facet=.5)   # thin locks over the broad ones
    g.strands(S.scatter(.0190), lambda P: length(P) * .95, flow, lambda P: height(P) * 1.35, .0042, 8, None, 0, (.18, .06), row=2, over=over, flick=calm(.35), stray=calm(.30), tuck=.25, facet=.5)  # single ones that came loose
    rim = S.scatter(.0050, least=.45); rim = rim[(S.on[rim] < .9) & ~temple(rim)]; g.strands(rim, lambda P: .013 + .013 * front(P), flow, lambda P: .0020 + .0050 * front(P), .0048, 4, None, 0, (.2, .04), row=1, over=lambda P: over(P) * 1.1, flick=.45, stray=.30, tuck=.25, least=.6)     # the hairline: narrow and thin
    rim = S.scatter(.0022, least=.45); rim = rim[temple(rim) & (S.inward(S.P[rim]) < .012)]; g.strands(rim, lambda P: .011 + 0 * P[:, 0], flow, lambda P: .0012 + 0 * P[:, 0], .0042, 3, None, 0, (.12, .04), row=2, over=lambda P: .003 + 0 * P[:, 0], roll=.08, flick=.2, stray=.16, tuck=.3, least=.5, facet=.25)   # the temple: short, fine and close
    rim = S.scatter(.0027, least=.10); rim = rim[(S.on[rim] < .85) & ~temple(rim)]; g.strands(rim, lambda P: .010 + .014 * front(P), flow, lambda P: .0014 + .0030 * front(P), .0065, 3, None, 0, (.25, .04), row=2, over=lambda P: over(P) * 1.3, flick=.5, stray=.45, tuck=.2, least=.5)     # and single short hairs before it
    t = tones_of(S); add(f, [(S, g.gather(t, .75)), faces.hairs(f, Scalp, Groom, t, med, 34)], g.picture(t), 'GX_Mate', 'm027')

# --- Nigar: combed back into a tail ---------------------------------------------------------------------------------------------------
def nigar(f):
    rounder(f, ('_body', '_head'), lambda P: (P[:, 2] > 1.30) & (np.abs(P[:, 0]) < .27)); rounder(f, ('_head',), lambda P: P[:, 2] > 1.44, 1, .0055, 7.)
    faces.move(f, up, down, [('browout', 1, (0, .2, 1.4), 12), ('browin', -1, (0, 0, .7), 9), ('mouth', -1, (1.2, -.7, 1.6), 8.5), ('mouth', 1, (.6, -.3, .6), 8.5), ('cheek', -1, (0, .8, .8), 13), ('lid', -1, (0, 0, -1.3), 7), ('lid', 1, (0, 0, -1.0), 7)]); med = faces.paint(f, (.262, .931), .85, .55, 1., spots=10, seed=5, tail=lambda x, y: (x > .829) & (y > .64) | (x > .50) & (y > .814))   # not the neck and the breast beside it
    lum = lambda s: s.C @ (.3, .59, .11); x = lambda s: np.abs(s.uv[:, 0] % 1 - .5); y = lambda s: s.uv[:, 1] % 1; tie = np.array([.001, .148, 1.667]); away = lambda P: np.linalg.norm(P - tie, axis=1)
    S = Scalp(f, lambda s: (lum(s) < 108) & ~((x(s) < .15) & (y(s) > .19) & ((y(s) > .30) | (np.hypot(x(s) / .155, (y(s) - .30) / .115) < 1))) & ~((x(s) > .22) & (x(s) < .295) & (y(s) > .29) & (y(s) < .43)) & (y(s) < .47) & (away(s.P) > .017)); g = Groom(S); g.H = 1024
    def flow(P, N): d = tie - P; d = unit(d - N * (d * N).sum(1, keepdims=True)); t = .10 * noise(P, .05, 7); return d * np.cos(t)[:, None] + np.cross(N, d) * np.sin(t)[:, None]
    left = lambda P: np.maximum(away(P) * 1.06 - .012, .008); high = lambda P: .0012 + .0022 * step(away(P), .02, .07); c = S.scatter(.016); long = lambda n: lambda P: np.minimum(n, left(P)); no = lambda P: .05
    g.strands(S.scatter(.0105, least=.45, thin=.004), long(.060), flow, lambda P: high(P) * .5, .010, 4, None, over=no, roll=.08, flick=.1, tuck=.4, stray=.03, facet=.3, foot=.4)
    g.strands(S.scatter(.0090, least=.42, thin=.010), long(.100), flow, high, .0085, 6, c, .15, (.03, .10), over=no, roll=.09, flick=.2, tuck=.5, stray=.03, wild=.04, facet=.3, foot=.3)
    g.strands(S.scatter(.0100, least=.42, thin=.014), long(.090), flow, lambda P: high(P) * 1.35, .0058, 6, c, .20, (.04, .09), row=1, over=no, roll=.12, flick=.3, tuck=.5, stray=.05, wild=.05, facet=.35, foot=.3)
    far = lambda q: q[away(S.P[q]) > .05]; rim = far(S.scatter(.0027, least=.14)); rim = rim[S.inward(S.P[rim]) < .013]; g.strands(rim, lambda P: .042 + 0 * P[:, 0], flow, lambda P: .0014 + 0 * P[:, 0], .0052, 5, None, 0, (.08, .04), row=1, over=no, roll=.08, flick=.3, tuck=.4, stray=.08, facet=.25)   # the hairline
    f.rough(lambda X, Y, c: [((c @ (.3, .59, .11) < 96) & (Y < .47) & ~((np.abs(X - .5) < .15) & (Y > .19)), 1.)])
    rim = far(S.scatter(.0019, least=.02)); rim = rim[S.on[rim] < .85]; g.strands(rim, lambda P: .021 + 0 * P[:, 0], flow, lambda P: .0014 + 0 * P[:, 0], .0058, 4, None, 0, (.22, .03), row=2, over=no, roll=.12, flick=.6, tuck=.35, stray=.26, facet=.3)   # baby hairs before it, at the brow, the temples and the nape
    fly = S.scatter(.030); g.strands(fly, long(.060), flow, lambda P: .0052 + 0 * P[:, 0], .004, 6, None, 0, (.30, .05), row=1, over=no, flick=.8, tuck=.1, stray=.22, facet=.25, roll=.1)   # single hairs that came loose
    # the tail: the same hair, hanging from the tie
    Q = Scalp(f, lambda s: np.linalg.norm(s.P - tie, axis=1) > .014, 60000, lambda x, y: (x > .45) & (y > .58)); Q.on[(Q.P[:, 1] < tie[1] - .002)] = 0; h = Groom(Q); h.H = 1024
    def hang(P, N): d = np.array([0, .5, -.25]) * step(np.linalg.norm(P - tie, axis=1), .06, .02)[:, None] + np.array([0, 0, -1.]); t = .16 * noise(P, .05, 9); d = unit(d - N * (d * N).sum(1, keepdims=True)); return d * np.cos(t)[:, None] + np.cross(N, d) * np.sin(t)[:, None]
    if (Q.on > .5).any():
        c = Q.scatter(.018); h.strands(Q.scatter(.0095), lambda P: .075 + 0 * P[:, 0], hang, lambda P: .0030 + 0 * P[:, 0], .010, 6, c, .4, (.12, .06), over=no, flick=.6, tuck=.2, facet=.45, roll=.15)
        h.strands(Q.scatter(.0130), lambda P: .085 + 0 * P[:, 0], hang, lambda P: .0060 + 0 * P[:, 0], .007, 6, c, .5, (.16, .06), row=1, over=no, flick=.9, tuck=0, stray=.2, facet=.45, roll=.15)
    t = tones_of(S, gain=1.2); add(f, [(S, g.gather(t, .75)), (Q, h.gather(t, .3)), faces.hairs(f, Scalp, Groom, t, med, 0, (.0088, .0030, .0021), .88)], g.picture(t, (80, 34), .42), 'GX_Nigar', 'f007')

# --- Rauf: what the cap leaves free, and the beard ---------------------------------------------------------------------------------------
def rauf(f):
    CAP = lambda x, y: (y > .69) & (x > .30) | (y < .28) & (np.abs(x - .5) > .17); was = faces.sewn(f, up, CAP)
    rounder(f, ('_body', '_head'), lambda P: (P[:, 2] > 1.36) & (np.abs(P[:, 0]) < .27)); rounder(f, ('_head',), lambda P: P[:, 2] > 1.52, 1, .0055, 7.); rounder(f, ('_head',), lambda P: P[:, 2] > 1.735, 1, .010, -1.); faces.iron(f, up, down, was, CAP)
    faces.move(f, up, down, [('brow', 1, (0, .3, 2.2), 13), ('browout', 1, (0, 0, .6), 9), ('browin', -1, (-.3, .2, -.8), 9), ('mouth', -1, (1.0, -.6, 1.5), 9), ('mouth', 1, (.2, 0, -.3), 8), ('cheek', -1, (0, .7, .7), 13), ('lid', -1, (0, 0, -1.7), 7), ('lid', 1, (0, 0, -1.3), 7)]); med = faces.paint(f, (.189, .716), .75, .25, spots=12, seed=7); faces.lining(f, was, lambda x, y: (x < .31) & (y < .285))
    lum = lambda s: s.C @ (.3, .59, .11); x = lambda s: np.abs(s.uv[:, 0] % 1 - .5); y = lambda s: s.uv[:, 1] % 1; cap = Scalp(f, lambda s: lum(s) < 999, 60000, lambda x, y: (y > .69) & (x > .18) | (y < .28) & (np.abs(x - .5) > .17))
    S = Scalp(f, lambda s: (lum(s) < 72) & (x(s) > .155) & ~((x(s) < .225) & (y(s) > .372)) & ~((x(s) > .215) & (x(s) < .285) & (y(s) > .30) & (y(s) < .43)) & (y(s) < .47) & (cap.near.query(s.P)[0] > .002), skin=lambda x, y: (y < .69) & (y > .20)); g = Groom(S)
    def flow(P, N): d = np.array([0, .30, -1.]); d = d - N * (d * N).sum(1, keepdims=True); d = unit(d); t = .35 * noise(P, .03, 5); return d * np.cos(t)[:, None] + np.cross(N, d) * np.sin(t)[:, None]
    def low(P): i = S.near.query(P)[1]; return 1 - .72 * step(S.uv[i, 1] % 1, .305, .368) * (np.abs(S.uv[i, 0] % 1 - .5) < .225)   # before the ear shorter and flatter toward the bottom
    one = lambda v: lambda P: v * low(P); same = lambda v: lambda P: v + 0 * P[:, 0]; c = S.scatter(.011); burn = lambda q: np.abs(S.uv[q, 0] % 1 - .5) < .235; deep = lambda q, d: q[~burn(q) | (S.inward(S.P[q]) > d)]   # before the ear no broad lock comes near the edge: there the short single hairs below do the work
    slim = lambda v: lambda P: v * (1 - .45 * burn(S.near.query(P)[1]))
    g.strands(deep(S.scatter(.0055, least=.45), .006), one(.014), flow, one(.0016), slim(.007), 3, None, over=same(.0015), roll=.12, flick=.1, least=.6)
    g.strands(deep(S.scatter(.0052, thin=.005), .009), one(.019), flow, one(.0030), slim(.0062), 4, c, .4, (.12, .04), over=same(.0025), flick=.4, tuck=.45, least=.7)
    g.strands(deep(S.scatter(.0072, thin=.008), .010), one(.020), flow, one(.0042), slim(.0048), 4, c, .4, (.2, .04), row=1, over=same(.003), flick=.7, tuck=.3, stray=.2, least=.7)
    rim = S.scatter(.0034, least=.40); rim = rim[(S.on[rim] < .9) & ~burn(rim)]; g.strands(rim, one(.009), flow, one(.0011), .0034, 3, None, 0, (.1, .03), row=1, over=same(.003), roll=.1, flick=.3, stray=.2, tuck=.3, least=.6)
    fine = S.scatter(.0021, least=.30); fine = fine[burn(fine)]; g.strands(fine, same(.0085), flow, same(.0010), .0045, 4, None, 0, (.10, .03), row=2, over=same(.0025), roll=.05, flick=.15, stray=.16, tuck=.1, least=.5, facet=.2)   # the sideburn: short single hairs, dense
    lock = S.scatter(.0034, least=.55); lock = lock[burn(lock) & (S.inward(S.P[lock]) > .003)]; g.strands(lock, one(.0135), flow, one(.0024), .0040, 4, None, 0, (.12, .03), row=1, over=same(.002), roll=.14, flick=.3, stray=.20, tuck=.35, least=.55, facet=.55)   # and over them, away from the edge, locks one can tell apart
    rim = S.scatter(.0026, least=.12); rim = rim[(S.on[rim] < .9) & ~burn(rim)]; g.strands(rim, one(.010), flow, one(.0008), .0050, 2, None, 0, (.1, .03), row=2, over=same(.006), roll=.1, flick=.3, stray=.30, tuck=.3, least=.5)
    B = Scalp(f, lambda s: (s.C @ (.3, .59, .11) < 78) & (x(s) < .10) & (y(s) > .375) & (y(s) < .56) & ~((x(s) < .048) & (y(s) > .385) & (y(s) < .432)), 60000, lambda x, y: (np.abs(x - .5) < .12) & (y > .36) & (y < .58)); h = Groom(B)   # moustache and chin: short single hairs, down and a little outward
    def grown(P, N): d = np.stack([np.sign(P[:, 0]) * np.minimum(np.abs(P[:, 0]) / .02, 1) * .45, np.full(len(P), -.25), -np.ones(len(P))], 1); d = unit(d - N * (d * N).sum(1, keepdims=True)); t = .35 * noise(P, .012, 8); return d * np.cos(t)[:, None] + np.cross(N, d) * np.sin(t)[:, None]
    h.strands(B.scatter(.0019, least=.35), lambda P: .0072 + 0 * P[:, 0], grown, lambda P: .0014 + 0 * P[:, 0], .0040, 3, None, 0, (.12, .02), row=2, over=lambda P: .0015 + 0 * P[:, 0], roll=.2, flick=.5, stray=.25, tuck=0, least=.4, facet=.5)
    t = tones_of(S, gain=1.15); add(f, [(S, g.gather(t)), (B, h.gather(t)), faces.hairs(f, Scalp, Groom, t, med, 36)], g.picture(t, late=.45), 'GX_Rauf', 'm022')
    eye = lambda X, Y: np.hypot(X - .189, Y - .716) < .061; f.rough(lambda X, Y, c: [((X > .198) & (Y > .69) & ~eye(X, Y) | (Y < .22) & ((X < .285) | (X > .695)), .84)])   # the cap is cloth; the wet of the eyeball used to run over it
WHO = {'GX_Mate': mate, 'GX_NigarAfloat': nigar, 'GX_RaufAfloat': rauf, 'GX_Nigar': nigar, 'GX_Rauf': rauf}   # the same heads, standing and in the water
if __name__ == '__main__': a, b = sys.argv[1:3]; f = File(a); assert 'hair' not in f.j['asset'].get('extras', {}), 'this one has its hair already'; WHO[Path(a).stem](f); f.j['asset']['extras'] = {'hair': 'tresses.py'}; f.save(b)
