"""What makes the heads of tresses.py look like somebody: one side a little unlike the other, blood under the skin, pores, wet eyes, brows and lashes of single hairs.
Works on the same File as tresses.py and is called by it. All three heads are laid out alike in their picture (u to the right, v down), so one list of places does for all."""
import numpy as np, cv2
from PIL import Image
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree

PLACES = dict(brow=(.430, .250), browin=(.468, .262), browout=(.385, .258), mouth=(.454, .404), cheek=(.405, .352), under=(.430, .306), nose=(.500, .340), wing=(.472, .350), chin=(.500, .440), ear=(.250, .345), lid=(.430, .270))
def step(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def soft(shape, size, seed):   # uneven spots about `size` pixels across, mean 0, spread 1
    r = np.random.default_rng(seed); k = max(1, size // 4); a = cv2.GaussianBlur(r.normal(0, 1, (shape[0] // k + 2, shape[1] // k + 2)).astype(np.float32), (0, 0), size / k / 2); a = cv2.resize(a, (shape[1], shape[0]), interpolation=cv2.INTER_CUBIC); return (a - a.mean()) / a.std()

def move(f, up, down, pulls):
    """Expression in the resting face. pulls: (place, side, (x, y, z) in mm, reach in mm); side -1 is the left of the picture, 1 the right, 0 the middle; x counts outward, y forward, z up. Lashes and lids go along, eyeballs and teeth stay."""
    p = f.part('_head')['attributes']; V = up(f.get(p['POSITION'])).astype(float); UV = f.get(p['TEXCOORD_0']).astype(float); at = []
    for name, side, d, reach in pulls:
        u, v = PLACES[name]; u = u if side <= 0 else 1 - u; c = V[np.linalg.norm(UV - [u, v], axis=1).argmin()]; at.append((c, np.array([d[0] * (side or 1), -d[1], d[2]]) * .001, reach * .001))
    for q in f.j['meshes'][0]['primitives']:
        n = f.j['materials'][q['material']]['name'].split('_')[-1]
        if n not in ('head', 'opacity'): continue
        a = q['attributes']; X = up(f.get(a['POSITION'])).astype(float); t = f.get(a['TEXCOORD_0']).astype(float); on = np.ones(len(X)) if n == 'opacity' else (~((t[:, 1] > .58) & (t[:, 0] < .40)) & (t[:, 1] < .72)).astype(float); D = np.zeros_like(X)
        for c, d, r in at: D += d * np.exp(-(((X - c) / r) ** 2).sum(1))[:, None]
        X = down(X + D * on[:, None]).astype('<f4'); i = f.put(X, 5126); f.j['accessors'][i].update(min=X.min(0).tolist(), max=X.max(0).tolist()); a['POSITION'] = i

def sewn(f, up, where):
    """A cap before it is rounded, for iron(): its points, their places in the picture, its triangles inside where(u, v)"""
    p = f.part('_head'); a = p['attributes']; X = up(f.get(a['POSITION'])).astype(float); t = f.get(a['TEXCOORD_0']).astype(float); T = f.get(p['indices']).reshape(-1, 3).astype(int); return X, t, T[where(*t[T].mean(1).T)]

def edges(X, T, sharp=50.):   # points that lie on each other are one: which, where, triangles, edges, sharp or open ones, open ones, normals
    _, key = np.unique(np.round(X, 5), axis=0, return_inverse=True); key = key.ravel(); Q = np.zeros((key.max() + 1, 3)); Q[key] = X; K = key[T]; K = K[(K[:, 0] != K[:, 1]) & (K[:, 1] != K[:, 2]) & (K[:, 2] != K[:, 0])]
    n = np.cross(Q[K[:, 1]] - Q[K[:, 0]], Q[K[:, 2]] - Q[K[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); E = np.sort(np.concatenate([K[:, [0, 1]], K[:, [1, 2]], K[:, [2, 0]]]), 1); of = np.tile(np.arange(len(K)), 3); U, back, many = np.unique(E, axis=0, return_inverse=True, return_counts=True); s = np.zeros((len(U), 3)); np.add.at(s, back.ravel(), n[of]); return key, Q, K, U, (many == 1) | (np.linalg.norm(s, axis=1) / many < np.cos(np.radians(sharp / 2))), many == 1, n

def lining(f, was, where, rows=(.0045, .0105, .0165, .0235, .0315, .0405, .0505)):
    """The under side of the brim: dark cloth with rows of stitches along the rim. was = sewn(…) before rounding; where(u, v): its place in the picture; rows: how far from the rim, in metres"""
    X, t, T = was; T = T[where(*t[T].mean(1).T)]; im = np.asarray(f.picture('_head_C')[0].convert('RGB')).astype(np.float32); n = len(im); low = rims(was)[1]; d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(low, axis=0), axis=1))]); s = np.linspace(0, d[-1], 6000); line = CubicSpline(d, low)(s); near = cKDTree(line)
    for tri in T:
        q = t[tri] * n; a, b = np.maximum(np.floor(q.min(0)).astype(int) - 2, 0), np.minimum(np.ceil(q.max(0)).astype(int) + 3, n); y, x = np.mgrid[a[1]:b[1], a[0]:b[0]]; m = np.linalg.solve(np.array([[*q[0], 1], [*q[1], 1], [*q[2], 1]]).T, np.stack([x.ravel() + .5, y.ravel() + .5, np.ones(x.size)])).T; i = m.min(1) > -.02
        if not i.any(): continue
        far, k = near.query(m[i] @ X[tri]); u, v = x.ravel()[i], y.ravel()[i]; c = np.full(len(u), 37.) + 3.5 * ((u + v) % 4 < 2) + 7 * step(far, .0, .05); dash = step(np.abs((s[k] / .0042) % 1 - .5), .42, .34)
        for z in rows: h = np.abs(far - z); c = c - 7 * step(h, .0016, .0004) + 34 * step(h, .00055, .0002) * dash
        im[v, u] = c[:, None] * np.array([1.0, .99, .96])
    f.paint('_head_C', np.clip(im, 0, 255).astype(np.uint8))

def rims(was):   # the corners of the brim, above and below, from one end to the other
    X, _, T = was; key, R, K, U, hard, gap, _ = edges(X, T); q = R[np.unique(U[hard & ~gap])]; c = np.array([.010, -.060]); q = q[(-q[:, 1] > .0610) & (np.linalg.norm(q[:, :2] - c, axis=1) > .0722)]; way = lambda P: np.arctan2(P[:, 0] - c[0], c[1] - P[:, 1]); q = q[np.argsort(way(q))]; q = np.split(q, np.flatnonzero(np.diff(way(q)) > .03) + 1); q = np.array([k[np.argsort(-np.linalg.norm(k[:, :2] - c, axis=1))[:2]] for k in q]); top, low = (q[np.arange(len(q)), pick(q[:, :, 2], axis=1)] for pick in (np.argmax, np.argmin))   # in each corner the two outermost points
    return top, low

def hem(Q, O, was, fade=.012, reach=.016):
    """The rim of the cap's brim: one clean curve over it and one under it through the corners it had before. O: where each point lay on the cap before it was rounded; what lay on the straight lines between the corners now lies on the curves, and the cloth beside them follows."""
    top, low = rims(was)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff((top + low) / 2, axis=0), axis=1))]); k = np.linspace(0, d[-1], 3000); line = np.concatenate([np.stack([np.interp(k, d, v[:, c]) for c in range(3)], 1) for v in (top, low)]); go = np.concatenate([CubicSpline(d, v)(k) for v in (top, low)]) - line; go *= np.tile(step(k, 0, fade) * step(d[-1] - k, 0, fade), 2)[:, None]
    far, i = cKDTree(line).query(O); w = step(far, reach, .001)[:, None] * np.tile(step(k, 0, fade) * step(d[-1] - k, 0, fade), 2)[i][:, None]; return O + w * go[i] + (1 - w) * (Q - O)

def iron(f, up, down, was, where, rounds=14, sharp=50.):
    """A cap without corners: its points go toward the middle of their neighbours and half back again; those on a rim or a sharp edge only along it. Then every point goes back over the thread of the cloth it had in was = sewn(…), so that seams and stripes stay straight. where(u, v): the part of the picture"""
    p = f.part('_head'); a = p['attributes']; X = up(f.get(a['POSITION'])).astype(float); t = f.get(a['TEXCOORD_0']).astype(float); T = f.get(p['indices']).reshape(-1, 3).astype(int); inside = where(*t[T].mean(1).T); rest = np.unique(T[~inside]); T = T[inside]; key, Q, K, U, hard, _, n = edges(X, T, sharp)
    rim = np.zeros(len(Q), int); np.add.at(rim, U[hard].ravel(), 1); rim[key[rest]] = 99; use = np.concatenate([U, U[:, ::-1]]); h = np.concatenate([hard, hard]); use = use[np.where(rim[use[:, 0]] > 0, h & (rim[use[:, 0]] == 2), True)]; m = np.bincount(use[:, 0], minlength=len(Q)); on = (m > 0) & (rim < 99)
    for k in range(rounds * 2): s = np.zeros_like(Q); np.add.at(s, use[:, 0], Q[use[:, 1]]); Q[on] += (.5, -.52)[k % 2] * (s[on] / m[on, None] - Q[on])
    n = np.cross(Q[K[:, 1]] - Q[K[:, 0]], Q[K[:, 2]] - Q[K[:, 0]]); N = np.zeros_like(Q); np.add.at(N, K.ravel(), np.repeat(n, 3, 0)); N = unit(N); V, w, S = was; used = np.unique(T); A, B, C = (w[S[:, k]] for k in range(3)); area = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (C[:, 0] - A[:, 0]) * (B[:, 1] - A[:, 1]); area[np.abs(area) < 1e-12] = 1e-12; z = t[used][:, None]
    b = ((z[..., 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (C[:, 0] - A[:, 0]) * (z[..., 1] - A[:, 1])) / area; c = ((B[:, 0] - A[:, 0]) * (z[..., 1] - A[:, 1]) - (z[..., 0] - A[:, 0]) * (B[:, 1] - A[:, 1])) / area; L = V[S[:, 0]] + b[..., None] * (V[S[:, 1]] - V[S[:, 0]]) + c[..., None] * (V[S[:, 2]] - V[S[:, 0]]); out = np.maximum(np.maximum(-b, -c), b + c - 1); cost = np.linalg.norm(L - X[used][:, None], axis=2) + 9 * (out > 1e-3); best = cost.argmin(1); L = L[np.arange(len(used)), best]; ok = cost[np.arange(len(used)), best] < .02
    O = np.zeros_like(Q); many = np.zeros(len(Q)); np.add.at(O, key[used[ok]], L[ok]); np.add.at(many, key[used[ok]], 1); flat = (rim == 0) & (many > 0); O[many > 0] /= many[many > 0, None]; O[many == 0] = Q[many == 0]; Q[flat] = O[flat] + N[flat] * ((Q - O)[flat] * N[flat]).sum(1, keepdims=True); Q = hem(Q, O, was); part = np.isin(key, key[used]); Y = X.copy(); Y[part] = Q[key[part]]
    far = np.linalg.norm(Y - X, axis=1); X = down(Y).astype('<f4'); i = f.put(X, 5126); f.j['accessors'][i].update(min=X.min(0).tolist(), max=X.max(0).tolist()); a['POSITION'] = i; print('WW ironed', len(K), 'triangles, at most', (far.max() * 1000).round(1), 'mm')

def paint(f, ball, blood=1., pale=.35, fringe=0., spots=0, seed=1, tail=None, thin=None):
    """ball: middle of the eyeball in the picture; blood: how red cheeks, nose and ears are; pale: how much of its red the painted hair loses, so that it does not glow behind the strands; fringe: how much darker the thin painted hairs before the hairline get, a number or a function of (u, v); tail(u, v): where hair hangs loose, its bald light patches go down to the tone of the rest; thin(u, v): how far painted hair goes back to stubble"""
    im = np.asarray(f.picture('_head_C')[0].convert('RGB')).astype(np.float32); n = len(im); Y, X = (np.mgrid[:n, :n].astype(np.float32) + .5) / n; lum = im @ np.array([.3, .59, .11], np.float32)
    g = lambda u, v, a, b: np.exp(-((X - u) / a) ** 2 - ((Y - v) / b) ** 2); both = lambda k, a, b: g(*PLACES[k], a, b) + g(1 - PLACES[k][0], PLACES[k][1], a, b)
    face = step(np.abs(X - .5), .36, .30) * step(Y, .60, .50); med = np.median(lum[(np.abs(X - .5) < .06) & (np.abs(Y - .21) < .03)]); skin = step(cv2.GaussianBlur(lum, (0, 0), 3), med * .45, med * .70) * face; m1, m2, m3 = soft(im.shape, 26, seed), soft(im.shape, 80, seed + 1), soft(im.shape, 7, seed + 2)
    far = lambda k, a, b: (lambda q: q(PLACES[k][0]) + q(1 - PLACES[k][0]))(lambda u: (1 + ((X - u) / a) ** 2 + ((Y - PLACES[k][1]) / b) ** 2) ** -1.6)   # like g, but it ends nowhere
    red = (.25 * far('cheek', .058, .040) + .10 * np.exp(-((Y - .345) / .040) ** 2) * step(np.abs(X - .5), .30, .16)) * np.clip(1 + .55 * m1 + .50 * m2, .15, 2.2) + .40 * g(.5, .338, .022, .020) + .34 * both('wing', .015, .015) + .80 * both('ear', .034, .050) + .28 * g(.5, .445, .026, .018) + .26 * both('lid', .028, .010); red = np.clip(red, 0, 1.3) * blood * skin
    im *= 1 + red[..., None] * np.array([.02, -.155, -.125], np.float32); im *= 1 + skin[..., None] * (m2[..., None] * np.array([.004, -.016, -.014], np.float32) + m1[..., None] * np.array([.006, -.010, -.008], np.float32) + m3[..., None] * np.array([.006, .003, .003], np.float32))   # skin is nowhere one colour
    im *= 1 - (both('under', .024, .008) * skin)[..., None] * np.array([.075, .080, .045], np.float32)
    r = np.random.default_rng(seed + 9)
    for _ in range(spots): u, v, s = r.uniform(.37, .63), r.uniform(.17, .50), r.uniform(.8, 1.7) / n; im *= 1 - (g(u, v, s, s * r.uniform(.8, 1.2)) * skin)[..., None] * np.array([.28, .42, .50], np.float32)
    l = (im @ np.array([.3, .59, .11], np.float32))[..., None]; dark = (step(cv2.GaussianBlur(lum, (0, 0), 2), med * .86, med * .50) * (Y < .47) * (1 - np.maximum(step(np.hypot((X - .5) / .155, (Y - .30) / .115), 1.05, .90), step(np.abs(X - .5), .155, .135) * step(Y, .29, .31))) * (1 - step(im[..., 0] / (im[..., 1] + 1), 1.8, 2.3)))[..., None]   # not brows, eyes and mouth, not a red earring
    im += (l * np.array([1.12, .98, .84], np.float32) - im) * pale * dark
    if fringe:   # from skin to hair within a finger's breadth, in hairs, not as an edge
        b = cv2.GaussianBlur(dark[..., 0], (0, 0), 17); l = im @ np.array([.3, .59, .11], np.float32); fine = np.clip(cv2.GaussianBlur(l, (0, 0), 9) - l, -5, 30) / 30; w = (fringe(X, Y) if callable(fringe) else fringe) * np.clip(step(b, .06, .62) * (.80 + .9 * fine) + step(b, .02, .20) * np.clip(fine, 0, 1) * .8, 0, .92) * (Y < .47) * step(np.hypot((X - .5) / .155, (Y - .30) / .115), .90, 1.08) * (1 - step(both('ear', .030, .050), .22, .45)); to = np.array([58, 44, 34], np.float32) * (.70 + .75 * np.clip(l / med, 0, 1))[..., None]; im += np.minimum(to - im, 0) * w[..., None]
    if tail: q = np.array(tail(X, Y)); l = cv2.GaussianBlur(im @ np.array([.3, .59, .11], np.float32), (0, 0), 3); top = np.percentile(l[q], 45); im *= np.where(q, np.minimum(1, top / np.maximum(l, 1)), 1)[..., None]
    if thin: l = im @ np.array([.3, .59, .11], np.float32); w = thin(X, Y) * step(l, med * .92, med * .55); im += (cv2.GaussianBlur(im, (0, 0), 1) * .25 + np.array([1.10, .93, .82], np.float32) * med * .70 * .75 - im) * w[..., None]
    # the eye: the white is not white, the upper lid keeps the light off it, the rim of the iris is dark
    d = np.hypot(X - ball[0], Y - ball[1]); e = step(d, .064, .055); white = e * step(d, .0175, .0195); im *= 1 - white[..., None] * np.array([.10, .125, .14], np.float32) - (white * step(d, .024, .045))[..., None] * np.array([.02, .09, .09], np.float32); im *= 1 - (.42 * e * step(Y - ball[1], -.006, -.020))[..., None]; im *= 1 - (.30 * np.exp(-((d - .0172) / .0016) ** 2))[..., None]
    out = np.clip(im, 0, 255).astype(np.uint8); f.paint('_head_C', out)
    # pores and hairs of the photograph, as height
    pore = (.75 + 1.0 * g(.5, .335, .030, .036) + .75 * both('wing', .034, .026)) * (1 - .75 * (g(.355, .245, .040, .060) + g(.645, .245, .040, .060))) * (1 - .80 * both('lid', .042, .020)) * (1 - .70 * g(.5, .405, .062, .022)); pore = np.clip(pore, .12, 1.6)
    hp = np.clip(lum - cv2.GaussianBlur(lum, (0, 0), 3.2), -26, 14) * .7 + np.clip(lum - cv2.GaussianBlur(lum, (0, 0), 1.2), -16, 10); hp = cv2.GaussianBlur(hp, (0, 0), .7) * skin; gy, gx = np.gradient(hp); N = np.asarray(f.picture('_head_N')[0].convert('RGB')).astype(np.float32) / 127.5 - 1; k = .0115 * pore; N[..., :2] *= (1 - .65 * dark); N[..., 0] -= gx * k; N[..., 1] += gy * k; N /= np.linalg.norm(N, axis=2, keepdims=True); f.paint('_head_N', np.clip((N + 1) * 127.5, 0, 255).astype(np.uint8))
    R = np.asarray(f.picture('_head_R')[0].convert('RGB')).copy(); q = R[..., 1].astype(np.float32); oil = np.clip(.9 * g(.5, .325, .016, .040) + .8 * g(.5, .20, .07, .028) + .5 * both('cheek', .030, .020), 0, 1); q = q * (1 - skin) + skin * (138 - 26 * oil - hp * .55 * pore + 5 * m1); q -= 34 * g(.5, .405, .040, .012) * skin; R[..., 1] = np.clip(q, 0, 255).astype(np.uint8); f.paint('_head_R', R); return med

def hairs(f, Scalp, Groom, tones, med, lashes=0, brow=(.0092, .0036, .0021), dark=.70):
    """brows and, where the model has none, upper lashes, as strips for tresses.add(). brow: length, breadth and distance of the strips"""
    X = lambda s: np.abs(s.uv[:, 0] % 1 - .5); Y = lambda s: s.uv[:, 1] % 1; mask = lambda s: (s.C @ (.3, .59, .11) < med * dark) & (X(s) > .020) & (X(s) < .128) & (Y(s) > .228) & (Y(s) < .258); B = Scalp(f, mask, 90000, lambda x, y: (np.abs(x - .5) < .16) & (y > .20) & (y < .33)); B.on = mask(B).astype(float)[B.near.query(B.P, k=9)[1]].mean(1); g = Groom(B)   # too narrow for the rule that suits a scalp
    def flow(P, N): t = np.clip((np.abs(P[:, 0]) - .012) / .044, 0, 1); return np.stack([np.sign(P[:, 0]) * (.35 + .9 * t), np.full(len(P), -.10), 1.15 - 1.55 * t], 1)
    L, W, gap = brow; one = lambda v: lambda P: v + 0 * P[:, 0]; g.strands(B.scatter(gap, least=.55), one(L), flow, one(.0010), W, 3, None, 0, (.10, .02), row=2, over=one(.0012), roll=.15, flick=.4, stray=.16, tuck=.15, least=.1, facet=.3); print('WW brows', sum(len(q['R']) for q in g.out))
    if lashes:
        p = f.part('_head'); a = p['attributes']; V = np.stack([f.get(a['POSITION'])[:, 0], -f.get(a['POSITION'])[:, 2], f.get(a['POSITION'])[:, 1]], 1).astype(float); t = f.get(a['TEXCOORD_0']).astype(float); T = f.get(p['indices']).reshape(-1, 3).astype(int); c = t[T].mean(1); r = np.random.default_rng(4)
        for side in (-1, 1):
            u, v = PLACES['lid']; m = V[np.linalg.norm(t - [u if side < 0 else 1 - u, .285], axis=1).argmin()]; near = (np.linalg.norm(V[T].mean(1) - m, axis=1) < .034); eye = near & (c[:, 1] > .58) & (c[:, 0] < .40); lid = near & ~eye; xs = m[0] + np.linspace(-.0175, .0175, 71); zs = m[2] + np.linspace(-.012, .013, 126); GX, GZ = np.meshgrid(xs, zs, indexing='ij'); D = [np.full(GX.shape, 9.) for _ in range(2)]
            for k, tri in enumerate((T[lid], T[eye])):   # looked at from the front: what lies nearest, skin or eyeball
                for A, B_, C in V[tri]:
                    q = (B_[0] - A[0]) * (C[2] - A[2]) - (C[0] - A[0]) * (B_[2] - A[2])
                    if abs(q) < 1e-12: continue
                    s = ((GX - A[0]) * (C[2] - A[2]) - (C[0] - A[0]) * (GZ - A[2])) / q; w = ((B_[0] - A[0]) * (GZ - A[2]) - (GX - A[0]) * (B_[2] - A[2])) / q; i = (s >= -1e-6) & (w >= -1e-6) & (s + w <= 1 + 1e-6); y = A[1] + s * (B_[1] - A[1]) + w * (C[1] - A[1]); D[k][i] = np.minimum(D[k][i], y[i])
            seen = D[1] < D[0]; col = np.flatnonzero(seen.sum(1) > 6)
            if not len(col): print('WW no eye', side); continue
            top = np.array([np.flatnonzero(seen[i]).max() for i in col]); edge = np.stack([xs[col], np.minimum(D[0], D[1])[col, np.minimum(top + 1, 125)], zs[top]], 1); s = np.linspace(0, 1, len(edge)); q = np.sort(r.uniform(.02, .98, lashes)); E = np.stack([np.interp(q, s, np.convolve(np.pad(edge[:, k], 4, 'edge'), np.ones(9) / 9, 'valid')) for k in range(3)], 1); mid = E[:, 0].mean(); far = (E[:, 0] - mid) / .015
            outer = far * np.sign(m[0]); ln = (.0064 + .0024 * step(outer, -.6, .7)) * r.uniform(.8, 1.15, lashes); k = np.linspace(0, 1, 5); R = E[:, None] + ln[:, None, None] * (np.stack([far * .55 + r.normal(0, .10, lashes), np.full(lashes, -.88), np.full(lashes, -.10)], 1)[:, None] * k[None, :, None] + np.array([0, .16, .80]) * k[None, :, None] ** 2); Tn = np.gradient(R, axis=1); Tn /= np.linalg.norm(Tn, axis=2, keepdims=True); b = np.cross(Tn, [0, 0, 1.]); b /= np.linalg.norm(b, axis=2, keepdims=True); G = np.cross(b, Tn)
            root = B.near.query(E + [0, 0, .002])[1]; print('WW lashes', side, 'opening', (edge[-1, 0] - edge[0, 0]).round(4), 'high', (np.ptp(zs[top])).round(4)); g.out.append(dict(R=R, B=b, half=np.full((lashes, 5), .0011) * r.uniform(.7, 1.2, (lashes, 1)), N=G, G=G, C=np.full((lashes, 3), 14.), root=root, row=np.full(lashes, 2), H=np.zeros(lashes)))
    return B, g.gather(tones)
