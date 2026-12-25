"""What makes an animal look alive close by, for beasts.py, hare.py and the deer: eyes that sit under lids, cupped ears, and fur of cards
(a picture of many tapered hairs on a small bent leaf) that takes the colour of the coat it grows from. Places are in metres, facing -Y, as in the finished animal."""
import bpy, numpy as np, cv2
from math import sin, cos, tan, pi, radians
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
from pathlib import Path
from scipy.spatial import cKDTree
rng = np.random.default_rng(11)
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def noise(P, size, seed=0, n=24):  # soft uneven spots about `size` across, from -1 to 1
    r = np.random.default_rng(seed); k = unit(r.normal(0, 1, (n, 3))) * r.uniform(.6, 1.6, (n, 1)) * 2 * pi / size; return np.clip(np.sin(P @ k.T + r.uniform(0, 2 * pi, n)).sum(1) / n ** .5 * .9, -1, 1)
def mesh(name, V, F, uv=None, mat=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    l = me.uv_layers.new(name='UVMap')
    if uv is not None: idx = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', idx); l.data.foreach_set('uv', np.asarray(uv, np.float32)[idx].ravel())
    if mat: me.materials.append(mat)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); return o
def tree(o): me = o.data; return BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])

# --- eyes --------------------------------------------------------------------------------------------------------------
class Eye:
    """One eye of a pair, given for the left side (+X). at: a point inside the head behind the eye; look: which way it looks; both as places in the world.
    wide, up, low: half of the opening in degrees; tilt: how much the outer corner stands higher; gaze: where the pupil looks, when not straight out of the lids; reach: how far the lids run out over the face, in eyeballs."""
    def __init__(s, bvh, at, look, r, wide=62, up=38, low=30, tilt=12, reach=2.1, sink=.66, gaze=None, dive=.10, cut=.8):
        s.r, s.g = r, unit(np.array(look, float)); s.bvh = bvh; hit = bvh.ray_cast(Vector(at), Vector(s.g))[0]; assert hit is not None, 'no skin before the eye'
        s.h = np.array(hit); b = np.array([0, 1., 0]); b = unit(b - s.g * (b @ s.g)); u = np.cross(b, s.g); u = u if u[2] > 0 else -u; t = radians(tilt); s.b, s.u = b * cos(t) + u * sin(t), u * cos(t) - b * sin(t)
        s.c = s.h - s.g * r * sink; s.gaze = unit(np.array(gaze, float)) if gaze is not None else s.g; s.wide, s.up, s.low, s.reach = radians(wide), radians(up), radians(low), reach; s.dive, s.cut = dive, cut   # how deep the last ring of the lids goes under the face, in eyeballs; how far out the face is cut away for them
    def spot(s, a, b, k): d = s.g + s.b * tan(a) + s.u * tan(b); return s.c + unit(d) * s.r * k
    def rim(s, t, k): q = sin(t); return s.wide * cos(t) * k, (s.up if q > 0 else -s.low) * abs(q) ** 1.35 * k
    def skin(s, t, k):  # the face k of the way out to where the lids end
        p = s.h + (s.b * cos(t) + s.u * sin(t) * .86) * s.r * s.reach * k; q = s.bvh.ray_cast(Vector(p + s.g * s.r * 3), Vector(-s.g), s.r * 7)[0]; return np.array(q) if q is not None else p - s.g * s.r * .3 * k
    def inside(s, P): k = s.cut; d = P - s.h; return (np.hypot(d @ s.b, d @ s.u / .86) < s.r * s.reach * k) & (np.abs(d @ s.g) < s.r * 2.2)
    def near(s, P): Q = np.abs(P[:, :1]) * [1, 0, 0] + P * [0, 1, 1]; return np.linalg.norm(Q - s.h, axis=1) / s.r   # how many eyeballs away, for both sides
    def edge(s, P):  # how many eyeballs outside the opening itself: 0 within it
        Q = np.abs(P[:, :1]) * [1, 0, 0] + P * [0, 1, 1]; d = Q - s.c; g = np.maximum(d @ s.g, 1e-6); a, b = np.arctan2(d @ s.b, g), np.arctan2(d @ s.u, g); q = np.sqrt(np.clip(1 - (a / s.wide) ** 2, 0, 1)); held = (np.abs(a) < s.wide) & (b < s.up * q ** 1.35) & (b > -s.low * q ** 1.35) & (np.linalg.norm(d, axis=1) < 2 * s.r)
        if not hasattr(s, 'line'): s.line = cKDTree(np.array([s.spot(*s.rim(t, 1.), 1.07) for t in np.linspace(0, 2 * pi, 96)]))
        return np.where(held, 0., s.line.query(Q)[0] / s.r)
    def liner(s, P, wide=.16, fade=.16, duct=.75, tail=1.5):  # the dark skin of the lids, the tear duct before them and the line that runs back from the outer corner: 0 to 1
        Q = np.abs(P[:, :1]) * [1, 0, 0] + P * [0, 1, 1] - s.c; a, b = Q @ s.b / s.r, Q @ s.u / s.r; e = sin(s.wide) * 1.07; near = np.abs(Q @ s.g) < 2.2 * s.r; k = np.clip((wide + fade - s.edge(P)) / fade, 0, 1)
        front = np.clip((1.25 - np.hypot((a + e + duct * .5) / (duct * .75), (b + .10 * duct - (a + e) * .22) / .17)) / .4, 0, 1) * near; back = np.clip((1.2 - np.hypot((a - e - tail * .45) / (tail * .62), (b + .10 - (a - e) * -.10) / .13)) / .6, 0, 1) * near * .8 if tail else 0; return np.maximum(np.maximum(k, front), back)
    def lids(s, side, coatmat, wet, n=36):  # rings from the wet edge out to the face
        V = []; rings = 9
        for k in range(rings):
            for j in range(n):
                t = 2 * pi * j / n; fold = .10 * max(0, sin(t)) * abs(sin(t))   # the upper lid is the thicker one
                if k == 0: p = s.spot(*s.rim(t, .97), .95)
                elif k == 1: p = s.spot(*s.rim(t, 1.), 1.07)
                elif k == 2: p = s.spot(*s.rim(t, 1.07), 1.13 + fold * .6)
                elif k == 3: p = s.spot(*s.rim(t, 1.2), 1.15 + fold)
                else:
                    out = (.62, .74, .87, 1., 1.16)[k - 4]; q = s.skin(t, out); w = (.42, .74, .93, 1, 1)[k - 4]; a, b = s.rim(t, 1.2 + .22 * (k - 3)); p = s.spot(min(a, 1.25) if a > 0 else max(a, -1.25), b, 1.12) * (1 - w) + q * w; p = p + s.g * s.r * (0, .0, .015, .02, -s.dive)[k - 4]
                V.append(p)
        F = [(k * n + j, k * n + (j + 1) % n, k * n + n + (j + 1) % n, k * n + n + j) for k in range(rings - 1) for j in range(n)]; V = np.array(V)
        c = np.cross(V[F[n * 5][1]] - V[F[n * 5][0]], V[F[n * 5][3]] - V[F[n * 5][0]]); flip = c @ s.g < 0
        if side < 0: V = V * [-1, 1, 1]; flip = not flip
        if flip: F = [f[::-1] for f in F]
        o = mesh('lids', V, F); far = np.cumsum([s.wide * s.r * .9] + [np.linalg.norm(V[(k + 1) * n:(k + 2) * n] - V[k * n:(k + 1) * n], axis=1).mean() for k in range(rings - 1)]); flat = np.array([(far[k] * cos(2 * pi * j / n), far[k] * sin(2 * pi * j / n) * side, 1.) for k in range(rings) for j in range(n)], np.float32); o.data.attributes.new('flat', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', flat.ravel()); o.data.materials.append(coatmat); o.data.materials.append(wet); o.data.polygons.foreach_set('material_index', [1 if i < 2 * n else 0 for i in range(len(F))]); return o
    def ball(s, side, mat, n=28, m=14):
        g = s.gaze; b = unit(s.b - g * (s.b @ g)); u = np.cross(g, b); V, U = [s.c + g * s.r], [(.5, .5)]
        for i in range(1, m):
            a = i / (m - 1) * pi * .72
            for j in range(n): t = 2 * pi * j / n; x, y = sin(a) * cos(t), sin(a) * sin(t); V.append(s.c + (b * x + u * y + g * cos(a)) * s.r); q = min(1, a / (pi / 2)); U.append((.5 + .49 * q * cos(t), .5 + .49 * q * sin(t)))
        F = [(0, 1 + j, 1 + (j + 1) % n) for j in range(n)] + [(1 + (i - 1) * n + j, 1 + i * n + j, 1 + i * n + (j + 1) % n, 1 + (i - 1) * n + (j + 1) % n) for i in range(1, m - 1) for j in range(n)]; V = np.array(V)
        flip = np.cross(V[1] - V[0], V[2] - V[0]) @ g < 0
        if side < 0: V = V * [-1, 1, 1]; flip = not flip
        return mesh('eye', V, [f[::-1] for f in F] if flip else F, U, mat)
def iris(size=512, inner=(150, 104, 42), outer=(92, 58, 20), pupil=.30, edge=.66, slot=None, white=(60, 44, 34), shade=0.):  # an eye as seen from ahead; the picture's middle is where it looks. slot: a lying pupil (deer, goat): how much wider than high
    y, x = np.mgrid[0:size, 0:size] / (size - 1) * 2 - 1; r = np.hypot(x, y); t = np.arctan2(y, x); g = np.random.default_rng(3); rays = sum(g.uniform(.3, 1) * np.sin(t * k + g.uniform(0, 6)) for k in (17, 29, 41, 57, 83)) / 3; f = np.clip((r - pupil) / (edge - pupil), 0, 1)[..., None]
    c = np.array(inner, float) * (1 - f) + np.array(outer, float) * f; c = c * (1 + .16 * rays[..., None] * (1 - f * .5)); c = c * (1 - .75 * np.clip((r - edge * .82) / (edge * .18), 0, 1))[..., None]; out = np.clip((r - edge) / .04, 0, 1)[..., None]; c = c * (1 - out) + np.array(white, float) * out
    p = r / pupil if slot is None else np.maximum(np.hypot(x / (pupil * slot), y / pupil), np.abs(y) / pupil * .98); k = np.clip((1.06 - p) / .10, 0, 1)[..., None]; c = c * (1 - k) + 5 * k; return np.clip(c * (1 - shade * np.clip((.42 - y) / .5, 0, 1)[..., None] ** 1.5), 0, 255).astype(np.uint8)   # shade: the shadow of the upper lid

# --- ears --------------------------------------------------------------------------------------------------------------
def ear(root, axis, face, high, width, side, form, wrap=(118, 46), thick=.0035, bend=.0, n=15, m=16, foot=.12):
    """A cupped leaf with two skins. root: middle of its foot; axis: the way it stands; face: the way it opens; form(v): share of the width at height v; foot: how much of its height goes on down into the skull; wrap: how far it closes at the foot and at the tip (degrees)."""
    a = unit(np.array(axis, float)); f = np.array(face, float); f = unit(f - a * (f @ a)); s = np.cross(a, f); V, kind = [], []
    for skin in (0, 1):   # inside, outside
        for i in range(m):
            v = -foot + (1 + foot) * (1 - (1 - i / (m - 1)) ** 1.35); w = width / 2 * form(max(v, 0)); q = radians(wrap[0] + (wrap[1] - wrap[0]) * max(0, min(1, v * 1.25)) ** .7); r = w / max(sin(min(q, pi / 2)), .3)
            for j in range(n):
                u = -1 + 2 * j / (n - 1); h = q * u; out = thick * (1 - u ** 4) * (1 - .6 * max(v, 0)) * skin * 1.
                V.append(np.array(root) + a * high * v + s * (r + out) * sin(h) - f * ((r + out) * cos(h) - r * cos(q)) + f * bend * max(v, 0) ** 2); kind.append((max(v, 0), u, skin))
    F = [(k * m * n + i * n + j, k * m * n + i * n + j + 1, k * m * n + i * n + n + j + 1, k * m * n + i * n + n + j)[:: 1 if k else -1] for k in (0, 1) for i in range(m - 1) for j in range(n - 1)]; g = m * n
    F += [(i * n, i * n + n, g + i * n + n, g + i * n) for i in range(m - 1)] + [(i * n + n - 1, g + i * n + n - 1, g + i * n + 2 * n - 1, i * n + 2 * n - 1) for i in range(m - 1)] + [(g - n + j, g - n + j + 1, 2 * g - n + j + 1, 2 * g - n + j) for j in range(n - 1)]
    V = np.array(V); k = g + (m // 2) * n + n // 2; q = next(p for p in F if k in p); flip = np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]]) @ -f < 0
    if side < 0: V = V * [-1, 1, 1]; flip = not flip
    o = mesh('ear', V, [p[::-1] for p in F] if flip else F); at = o.data.attributes.new('ear', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.array(kind, np.float32).ravel()); return o

# --- fur of cards --------------------------------------------------------------------------------------------------------
def spread(o, share):  # picture layout: each piece as large as its share says (per face), the lids as one round patch, then packed anew
    me = o.data; n = len(me.loops); uv = np.empty(n * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); v = np.empty(n, int); me.loops.foreach_get('vertex_index', v); count = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', count); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    me.calc_loop_triangles(); L = np.array([t.loops for t in me.loop_triangles]); a, b, c = (uv[L[:, k]] for k in range(3)); A, B, C = (co[v[L[:, k]]] for k in range(3)); d1, d2 = b - a, c - a; scale = (np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]).sum() / np.linalg.norm(np.cross(B - A, C - A), axis=1).sum()) ** .5
    if 'flat' in me.attributes: f = np.empty(len(me.vertices) * 3, np.float32); me.attributes['flat'].data.foreach_get('vector', f); f = f.reshape(-1, 3)[v]; on = f[:, 2] > .5; uv[on] = f[on, :2] * scale + np.sign(co[v[on], :1]) * 3
    uv *= np.repeat(share, count)[:, None]; me.uv_layers[0].data.foreach_set('uv', uv.ravel()); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(margin=.0015, rotate=False); bpy.ops.object.mode_set(mode='OBJECT')
def ground(s, paint, size, near, over=5):  # the first layer of the coat's picture: one tone for a face, and every point by itself where near(P) says so
    mid, nn = s.V[s.T].mean(1), s.N[s.T].mean(1); C = paint(mid, nn); base = np.zeros((size, size, 3), np.uint8); base[:] = np.median(C, 0); Q = np.stack([s.UV[..., 0], 1 - s.UV[..., 1]], -1) * size
    for q, c in zip(np.round(Q).astype(np.int32), C.tolist()): cv2.fillConvexPoly(base, q, c); cv2.polylines(base, [q], True, c, over)
    return fine(s, paint, base, near)
def fine(s, paint, base, near):  # every point of the picture by itself, on the faces near(P) picks
    size = len(base); Q = np.stack([s.UV[..., 0], 1 - s.UV[..., 1]], -1) * size; at, P, N = [], [], []
    for t in np.flatnonzero(near(s.V[s.T].mean(1))):
        q = Q[t]; lo, hi = np.floor(q.min(0) - 2).astype(int), np.ceil(q.max(0) + 2).astype(int); x, y = (v.ravel() for v in np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))); a, b, c = q; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-6: continue
        u = ((x + .5 - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y + .5 - a[1])) / d; v = ((b[0] - a[0]) * (y + .5 - a[1]) - (x + .5 - a[0]) * (b[1] - a[1])) / d; e = 1.6 / max(1., abs(d) ** .5); k = (u > -e) & (v > -e) & (u + v < 1 + e) & (x >= 0) & (y >= 0) & (x < size) & (y < size); w = np.stack([1 - u - v, u, v], 1)[k]; at.append(np.stack([y[k], x[k]], 1)); P.append(w @ s.V[s.T[t]]); N.append(w @ s.N[s.T[t]])
    if at: at, P, N = np.concatenate(at), np.concatenate(P), np.concatenate(N); base[at[:, 0], at[:, 1]] = np.clip(paint(P, unit(N)), 0, 255)
    return base
def facing(n, g, least=.12): return unit(n + g * np.maximum(0, least - (n * g).sum(1, keepdims=True)))   # a light direction n that never looks away from the side g one sees
class Fur:
    TONES, ROWS, W, H = 16, 2, 128, 512
    def __init__(s, name, hairs=30, dark=.55, tip=.62, wide=1.): s.name, s.hairs, s.dark, s.tip, s.wide, s.jobs = name, hairs, dark, tip, wide, []
    def grow(s, skin, count, length, weight, colour, flow, width=.012, lift=.30, droop=.25, roll=.6, steps=2, row=None, own=.15, sink=.0015, free=False, vary=.07):
        """count leaves on a Skin; length(P), weight per triangle, colour(P, N) as in the coat, flow(P, N): which way it lies. lift: how far the tip stands off (share of the length); droop: how much of that it loses again; own: how much a leaf is lit by its own lie and not the skin's; sink: how deep it is rooted; free: it hangs and does not lie on the skin"""
        t, q = skin.spots(count, weight); P, N = skin.at(skin.V, t, q), unit(skin.at(skin.N, t, q)); L = length(P) * rng.uniform(.7, 1.2, count); D = flow(P, N) + rng.normal(0, .10, (count, 3)); D = unit(D if free else D - N * (D * N).sum(1, keepdims=True))
        S = np.cross(D, N); a = rng.normal(0, roll, count)[:, None]; S = S * np.cos(a) + N * np.sin(a); S *= (np.minimum(width, L * .55) * rng.uniform(.75, 1.25, count))[:, None] / 2; up = (lift * rng.uniform(.5, 1.5, count) * L)[:, None]; rows = []
        for i in range(steps + 1): k = i / steps; rows.append(P - N * sink + D * (L * k)[:, None] + N * up * (k - droop * k * k) - np.array([0, 0, 1.]) * (L * np.clip(L - .04, 0, .1) * 1.6 * k * k)[:, None])
        s.jobs.append((skin, t, q, P, N, S, np.stack(rows, 1), np.clip(colour(P, N) * rng.normal(1, vary, (count, 1)), 0, 255), rng.integers(0, s.ROWS, count) if row is None else np.asarray(row(P, N)) if callable(row) else np.full(count, row), own))
    def picture(s, tones):  # every tone in its own column: a bundle of hairs, root below
        k = 2; W, H = s.W * k, s.H * k; big = np.zeros((s.ROWS * s.H, s.TONES * s.W, 4), np.uint8)
        for c, tone in enumerate(tones):
            for r in range(s.ROWS):
                col = np.zeros((H, W, 3), np.uint8); col[:] = np.clip(tone * .8, 0, 255); alpha = np.zeros((H, W), np.uint8); tips = rng.uniform(.2, .8, 5) * W
                for i in range(s.hairs * 2):
                    first = i < s.hairs; x0 = rng.uniform(.10, .90) * W; g = tips[rng.integers(0, 5)]; high = rng.uniform(.45, .98) if first else rng.uniform(.25, .7); x1 = x0 + (g - x0) * rng.uniform(.2, .8) + rng.normal(0, .05) * W; x1 = np.clip(x1, .06 * W, .94 * W); bow = rng.normal(0, .05) * W; shade = rng.normal(1, .16) * (1. if first else .82); wide = rng.uniform(2., 3.8) * s.wide * k / 2; n = 14; old = None
                    for j in range(n + 1):
                        v = j / n; p = (x0 + (x1 - x0) * v ** 1.3 + bow * sin(pi * v), H - 1 - v * high * H)
                        if old: light = (s.dark + (1.06 - s.dark) * min(1, v / .25)) * (1 if v < .72 else 1 - (1 - s.tip) * (v - .72) / .28); z = tuple(float(q) for q in np.clip(tone * shade * light, 0, 255)); a, b = (tuple(int(round(e * 16)) for e in q) for q in (old, p)); w = max(1, int(round(wide * (1 - v ** 2.2 * .85)))); cv2.line(col, a, b, z, w, cv2.LINE_AA, 4); cv2.line(alpha, a, b, 255, w, cv2.LINE_AA, 4)
                        old = p
                alpha[:, :6] = alpha[:, -6:] = 0; big[r * s.H:(r + 1) * s.H, c * s.W:(c + 1) * s.W] = np.dstack([cv2.resize(col, (s.W, s.H), interpolation=cv2.INTER_AREA), cv2.resize(alpha, (s.W, s.H), interpolation=cv2.INTER_AREA)])
        return big
    def done(s):  # all leaves as one mesh, both faces drawn, lit as the skin below them; returns (object, material)
        col = np.concatenate([j[7] for j in s.jobs]); pick = col[rng.choice(len(col), min(len(col), 6000), replace=False)].astype(np.float32); _, _, tones = cv2.kmeans(pick, s.TONES, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, .5), 2, cv2.KMEANS_PP_CENTERS); near = cKDTree(tones).query(col)[1]
        p = Path('/tmp/animals'); p.mkdir(exist_ok=True); p /= s.name + 'Fur.png'; Image.fromarray(s.picture(tones)).save(p); img = bpy.data.images.load(str(p)); img.pack(); m = bpy.data.materials.new(s.name + 'Fur'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .72; b.inputs['Specular IOR Level'].default_value = .22
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .42; nt.links.new(t.outputs[0], b.inputs['Base Color']); nt.links.new(t.outputs[1], g.inputs[0]); nt.links.new(g.outputs[0], b.inputs['Alpha']); m.use_backface_culling = True
        V, F, NN, UV, W = [], [], [], [], []; base = 0; i0 = 0; names = list(dict.fromkeys(g for j in s.jobs for g in j[0].names))
        for skin, t_, q, P, N, S, R, c, row, own in s.jobs:
            n, m_ = len(P), R.shape[1]; k = np.linspace(0, 1, m_); tone = near[i0:i0 + n]; i0 += n; taper = 1 - .25 * k
            v = np.stack([R - S[:, None] * taper[None, :, None], R + S[:, None] * taper[None, :, None]], 2).reshape(n, -1, 3); u0 = (tone + .03) / s.TONES; u1 = (tone + .97) / s.TONES; swap = rng.random(n) < .5; u0, u1 = np.where(swap, u1, u0), np.where(swap, u0, u1); v0 = 1 - (row + 1) / s.ROWS + .002; hh = 1 / s.ROWS - .004
            uv = np.stack([np.stack([np.repeat(u0[:, None], m_, 1), np.repeat(u1[:, None], m_, 1)], 2), np.repeat((v0[:, None] + hh * k)[:, :, None], 2, 2)], -1).reshape(n, -1, 2); a = np.array([[2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2] for j in range(m_ - 1)]); f = (np.arange(n)[:, None, None] * 2 * m_ + a).reshape(-1, 4) + base
            total = n * 2 * m_; V += [v.reshape(-1, 3), v.reshape(-1, 3)]; UV += [uv.reshape(-1, 2)] * 2; F += [f, f[:, [0, 3, 2, 1]] + total]; G = unit(np.cross(S, R[:, -1] - R[:, 0])); G *= np.sign((G * N).sum(1, keepdims=True) + 1e-9); first = np.sign((np.cross(v[:, 1] - v[:, 0], v[:, 3] - v[:, 0]) * G).sum(1, keepdims=True)); gap = (G * first * np.linalg.norm(S, axis=1, keepdims=True) * .010)[:, None]; V[-2], V[-1] = (v + gap).reshape(-1, 3), (v - gap).reshape(-1, 3); NN += [np.repeat(facing(unit(N * (1 - own) + g * own), g), 2 * m_, 0) for g in (G * first, -G * first)]; w = np.zeros((n, len(names)), np.float32); w[:, [names.index(g) for g in skin.names]] = skin.at(skin.W, t_, q); w = np.repeat(w, 2 * m_, 0); W += [w, w]; base += 2 * total
        V, F, NN, UV, W = map(np.concatenate, (V, F, NN, UV, W)); o = mesh('fur', V, F, UV, m); o.data.normals_split_custom_set_from_vertices([tuple(x) for x in NN.tolist()])
        W[W < .03] = 0; W /= np.maximum(W.sum(1, keepdims=True), 1e-6)
        for j, g_ in enumerate(names):
            vg = o.vertex_groups.new(name=g_); on = np.flatnonzero(W[:, j]); val = np.round(W[on, j], 2)
            for x in np.unique(val): vg.add(on[val == x].tolist(), float(x), 'REPLACE')
        return o, m

def islands(UV):  # which piece of the picture each triangle belongs to
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    _, v = np.unique(np.round(UV.reshape(-1, 2) * 1e5).astype(np.int64), axis=0, return_inverse=True); v = v.reshape(-1, 3); n = v.max() + 1; g = coo_matrix((np.ones(len(v) * 2), (np.r_[v[:, 0], v[:, 1]], np.r_[v[:, 1], v[:, 2]])), (n, n)); return connected_components(g, False)[1][v[:, 0]]
def groomed(s, paint, base, hairs, length, flow, bare, tip=None, black=(40, 36, 33), wide=None, deep=.022, blur=.6, root=.70, stray=.0011):
    """The coat's picture with every hair drawn by itself, darker at the root, and its normals. length(P): metres; tip(P): the share of black-tipped hairs; wide(P, points to a metre): how many points of the picture a hair is thick; as many hairs go to a place as it has points in the picture"""
    size = len(base); Q = np.stack([s.UV[..., 0], 1 - s.UV[..., 1]], -1) * size; e1, e2 = Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]; patch = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]); t, q = s.spots(hairs, patch / np.maximum(s.area, 1e-12) * ~(bare(s.V[s.T].mean(1)) & np.all([bare(s.V[s.T[:, k]]) for k in range(3)], 0)))
    P, N = s.at(s.V, t, q), unit(s.at(s.N, t, q)); on = ~bare(P); t, q, P, N = t[on], q[on], P[on], N[on]; n = len(t); D = flow(P, N) + rng.normal(0, .10, (n, 3)); D = unit(D - N * (D * N).sum(1, keepdims=True)); L = length(P) * rng.uniform(.6, 1.25, n)
    a, b, c = (s.V[s.T[t][:, k]] for k in range(3)); u1, u2 = b - a, c - a; g11, g12, g22 = (u1 * u1).sum(1), (u1 * u2).sum(1), (u2 * u2).sum(1); d1, d2 = (D * u1).sum(1), (D * u2).sum(1); det = np.maximum(g11 * g22 - g12 ** 2, 1e-14); step = ((g22 * d1 - g12 * d2) / det)[:, None] * e1[t] + ((g11 * d2 - g12 * d1) / det)[:, None] * e2[t]
    step *= L[:, None]; far = np.linalg.norm(step, axis=1); step *= np.minimum(1, size / 28 / np.maximum(far, 1e-6))[:, None]; A = (Q[t] * q[..., None]).sum(1)
    own = islands(s.UV); fine = np.sqrt(patch / np.maximum(2 * s.area, 1e-12)); usual = np.array([np.median(fine[own == i]) for i in range(own.max() + 1)]); most = L * usual[own[t]] * 1.4; step *= np.minimum(1, most / np.maximum(np.linalg.norm(step, axis=1), 1e-6))[:, None]   # no hair is drawn long because its triangle is stretched in the picture
    field = np.zeros((size, size), np.int32); [cv2.fillConvexPoly(field, x, i) for x, i in zip(np.round(Q).astype(np.int32), (own + 1).tolist())]; free, out = np.ones(n), np.ones(n)   # a hair ends where its piece of the picture ends: it must not run into another piece
    for k in np.linspace(1, .1, 10): x, y = np.clip(A + step * k, 0, size - 1).astype(int).T; there = field[y, x]; free = np.where((there != 0) & (there != own[t] + 1), k - .1, free); out = np.where(there != own[t] + 1, k - .1, out)
    over = np.flatnonzero(out < .95); go = D[over] * (L[over] * np.minimum(1, size / 28 / np.maximum(far[over], 1e-6)))[:, None]; mids = s.V[s.T].mean(1); cand = cKDTree(mids).query(P[over] + go * (out[over] + .05)[:, None], k=8)[1]; hit = (own[cand] != own[t[over]][:, None]) & ((unit(s.N[s.T].mean(1))[cand] * N[over][:, None]).sum(2) > .5); first = cand[np.arange(len(over)), hit.argmax(1)]; ok = hit.any(1); over, go, first = over[ok], go[ok], first[ok]   # ... but goes on in the piece that lies next to it on the body, so that no seam shows
    v0, v1, v2 = (s.V[s.T[first][:, k]] for k in range(3)); w1, w2 = v1 - v0, v2 - v0; h11, h12, h22 = (w1 * w1).sum(1), (w1 * w2).sum(1), (w2 * w2).sum(1); dt = np.maximum(h11 * h22 - h12 ** 2, 1e-16)
    def onto(X): z = X - v0; z1, z2 = (z * w1).sum(1), (z * w2).sum(1); return Q[first, 0] + ((h22 * z1 - h12 * z2) / dt)[:, None] * e1[first] + ((h11 * z2 - h12 * z1) / dt)[:, None] * e2[first]
    more = [onto(P[over] + go * (out[over] + (1 - out[over]) * k)[:, None]) for k in (0, .55, 1.)]; sane = (np.linalg.norm(more[2] - more[0], axis=1) < np.minimum(size / 24, 3 + 1.6 * np.linalg.norm(go, axis=1) * (1 - out[over]) * np.sqrt(patch[first] / np.maximum(2 * s.area[first], 1e-12)))); more = [np.clip(m, -99, size + 99) for m in more]
    for m in more: x, y = np.clip(m, 0, size - 1).astype(int).T; sane &= (field[y, x] == 0) | (field[y, x] == own[first] + 1)
    step *= free[:, None]; side = np.stack([-step[:, 1], step[:, 0]], 1) * rng.normal(0, .07, (n, 1)); tone = np.clip(rng.normal(1, .13, n), .6, 1.5); col = paint(P + rng.normal(0, stray, P.shape), N) * tone[:, None]
    ends = rng.random(n) < (tip(P) if tip else 0); root, end = np.clip(col * root, 0, 255), np.where(ends[:, None], np.array(black) * tone[:, None], np.clip(col * 1.08, 0, 255)); col = np.clip(col, 0, 255); high = np.clip(120 + (tone - 1) * 250 + rng.normal(0, 22, n), 30, 235); w = np.ones(n, int) if wide is None else np.maximum(1, np.round(wide(P, fine[t]))).astype(int)
    img = np.ascontiguousarray(base.copy()); H = np.full((size, size), 110, np.uint8); K = [np.round((A + step * k + side * sin(pi * k)) * 16).astype(int).tolist() for k in (0, .34, .7, 1.)]; tones = [x.tolist() for x in (root, col, end)]; hs = [np.clip(high * k, 0, 255).tolist() for k in (.55, 1., .9)]; w = w.tolist()
    G = [np.round(m * 16).astype(int).tolist() for m in more]; next_ = {int(over[i]): i for i in np.flatnonzero(sane).tolist()}
    for i in range(n):
        for j in range(3): cv2.line(img, K[j][i], K[j + 1][i], tones[j][i], w[i], cv2.LINE_AA, 4); cv2.line(H, K[j][i], K[j + 1][i], hs[j][i], w[i], cv2.LINE_AA, 4)
        if i in next_:   # its end in the next piece, in its turn among the hairs of that piece and not on top of them all
            g = next_[i]
            for j in (0, 1): cv2.line(img, G[j][g], G[j + 1][g], tones[j + 1][i], w[i], cv2.LINE_AA, 4); cv2.line(H, G[j][g], G[j + 1][g], hs[j + 1][i], w[i], cv2.LINE_AA, 4)
    h = cv2.GaussianBlur(H.astype(np.float32), (0, 0), blur); return img, h, deep
def normals(h, deep):  # a height picture to a normal picture
    gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(h, cv2.CV_32F, 0, 1) / 8; n = np.dstack([-gx * deep, gy * deep, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True); return ((n * .5 + .5) * 255).astype(np.uint8)
def leather(P, cell=.0011):  # the grain of a bare nose: small flat cells with furrows between them, 0 to 255
    lo, hi = P.min(0), P.max(0); vol = np.prod(np.maximum(hi - lo, cell)); r = np.random.default_rng(5); C = r.uniform(lo, hi, (int(min(4e5, vol / cell ** 3)) + 8, 3)); d = cKDTree(C).query(P, k=2)[0]; return np.clip((d[:, 1] - d[:, 0]) / cell * 330, 0, 150) + 60

class Banded(Fur):
    """Fur of fine hairs in small locks, some of them pale below and dark (`black`) at the tip. Rows: 0 plain, 1 half of the hairs dark tipped, 2 nearly all, 3 short plain fur for face, ears and legs"""
    TONES, ROWS, W, H = 16, 4, 128, 512; black = (40, 36, 33)
    def picture(s, tones):
        k = 2; W, H_ = s.W * k, s.H * k; big = np.zeros((s.ROWS * s.H, s.TONES * s.W, 4), np.uint8)
        for c, tone in enumerate(tones):
            for r in range(s.ROWS):
                col = np.zeros((H_, W, 3), np.uint8); col[:] = np.clip(tone * .8, 0, 255); alpha = np.zeros((H_, W), np.uint8); locks = np.sort(rng.uniform(.12, .88, (5, 5, 5, 8)[r])) * W; tall = rng.uniform(.62, 1., len(locks)); n = 16; hairs = (46, 46, 44, 60)[r]
                for i in range(hairs * 2):
                    first = i < hairs; x0 = np.clip(rng.normal(.5, .24), .05, .95) * W; j = np.argmin(np.abs(locks - x0) + rng.uniform(0, .10, len(locks)) * W); g = locks[j]; high = tall[j] * (rng.uniform(.70, .98) if not first else rng.uniform(.45, .85)); x1 = np.clip(x0 + (g - x0) * rng.uniform(.45, .95) + rng.normal(0, .02) * W, .03 * W, .97 * W); bow = rng.normal(0, .03) * W; v0 = rng.uniform(0, .12) if i % 3 else 0
                    shade = rng.normal(.80 if first else 1.04, .13); black = not first and rng.random() < (.06, .50, .85, .05)[r]; start = rng.uniform(.42, .66); wide = rng.uniform(*((2.6, 4.2) if first else (1.6, 3.0))) * k / 2 * s.wide; old = None
                    for q in range(n + 1):
                        v = v0 + (1 - v0) * q / n; p = (x0 + (x1 - x0) * v ** 1.3 + bow * sin(pi * v), H_ - 1 - v * high * (H_ - 12))
                        if old:
                            light = s.dark + (1.05 - s.dark) * min(1, v / .35); z = tone * shade * light; t = min(1., max(0., (v - start) / .16)) if black else 0.; z = z * (1 - t) + np.array(s.black) * rng.uniform(.8, 1.15) * t if black else z * (1 + (.0 if r == 3 else .16) * max(0, v - .5)); z = tuple(float(e) for e in np.clip(z, 0, 255)); a, b = (tuple(int(round(e * 16)) for e in y) for y in (old, p)); w = max(1, int(round(wide * (1 - v ** 2 * .85) * min(1, .4 + v * 5)))); cv2.line(col, a, b, z, w, cv2.LINE_AA, 4); cv2.line(alpha, a, b, 255, w, cv2.LINE_AA, 4)
                        old = p
                alpha[:, :6] = alpha[:, -6:] = 0; big[r * s.H:(r + 1) * s.H, c * s.W:(c + 1) * s.W] = np.dstack([cv2.resize(col, (s.W, s.H), interpolation=cv2.INTER_AREA), cv2.resize(alpha, (s.W, s.H), interpolation=cv2.INTER_AREA)])
        return big

# --- for the deer, the fawn and the goat, whose bodies are the CC0 ones: their own eyes and fur ---------------------------------------
LEFT = .90   # so much of the head's picture stays for the head; the lids have their patches in the strip beside it
def shrunk(a): n = len(a); k = int(round(n * LEFT)); out = np.zeros_like(a); out[:] = np.median(a.reshape(-1, a.shape[2]), 0); out[n - k:, :k] = cv2.resize(a, (k, k), interpolation=cv2.INTER_AREA); return out
def sockets(head, eyes, r, look, **how):  # the old eyes go, new ones under lids stand in their places; the head's layout makes room. Gives the Eye
    V = np.array([v.co for v in eyes.data.vertices]); c = V[V[:, 0] > 0].mean(0); both = BVHTree.FromPolygons([v.co.copy() for m in (head.data, eyes.data) for v in m.vertices], [tuple(p.vertices) for p in head.data.polygons] + [tuple(i + len(head.data.vertices) for i in p.vertices) for p in eyes.data.polygons]); g = unit(np.array(look, float)); e = Eye(both, c - g * .12, g, r, **how); print('WW eye', e.h.round(3), 'was', c.round(3))
    import bmesh
    me = head.data; b = bmesh.new(); b.from_mesh(me); M = np.array([f.calc_center_median() for f in b.faces]); M[:, 0] = np.abs(M[:, 0]); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[i] for i in np.flatnonzero(e.inside(M))], context='FACES'); b.to_mesh(me); b.free(); l = me.uv_layers[0]; l.name = 'UVMap'; uv = np.empty(len(me.loops) * 2, np.float32); l.data.foreach_get('uv', uv); l.data.foreach_set('uv', uv * LEFT)
    dry, wet = (bpy.data.materials.get(n) or bpy.data.materials.new(n) for n in ('dry', 'wet')); me.materials.clear(); me.materials.append(dry); me.materials.append(wet); lids = []
    for side in (1, -1):
        o = e.lids(side, dry, wet); m = o.data; f = np.empty(len(m.vertices) * 3, np.float32); m.attributes['flat'].data.foreach_get('vector', f); f = f.reshape(-1, 3)[:, :2]; f = f / np.abs(f).max() * .045 + ((1 + LEFT) / 2, .06 if side > 0 else .17); v = np.empty(len(m.loops), int); m.loops.foreach_get('vertex_index', v); m.uv_layers[0].data.foreach_set('uv', f[v].ravel()); m.attributes.remove(m.attributes['flat']); o.vertex_groups.new(name='Head').add(list(range(len(m.vertices))), 1., 'REPLACE'); o.matrix_world = head.matrix_world; lids.append(o)
    with bpy.context.temp_override(active_object=head, selected_objects=[head] + lids, selected_editable_objects=[head] + lids): bpy.ops.object.join()
    bpy.data.objects.remove(eyes); return e
def balls(e, mat):
    out = [e.ball(side, mat) for side in (1, -1)]; [o.vertex_groups.new(name='Head').add(list(range(len(o.data.vertices))), 1., 'REPLACE') for o in out]; return out
def seen(s, img):  # the colours of a picture asked for by place
    t, q = s.spots(150000); uv = (s.UV[t] * q[..., None]).sum(1); soft = cv2.GaussianBlur(np.clip(img, 0, 255).astype(np.uint8), (0, 0), 9); n = len(soft); x, y = np.clip((uv * [1, -1] + [0, 1]) * n, 0, n - 1).astype(int).T; col = soft[y, x].astype(float); near = cKDTree(s.at(s.V, t, q)); return lambda P, N: col[near.query(P, k=16)[1]].mean(1)
def shaded(s, img, factor):  # a picture made lighter or darker by place: factor(P, N)
    t, q = s.spots(500000); P, N = s.at(s.V, t, q), s.at(s.N, t, q); uv = (s.UV[t] * q[..., None]).sum(1); n = 1024; x, y = np.clip((uv * [1, -1] + [0, 1]) * n, 0, n - 1).astype(int).T; im, no = np.ones((n, n), np.float32), np.ones((n, n), np.uint8); im[y, x] = factor(P, N); no[y, x] = 0; _, lab = cv2.distanceTransformWithLabels(no, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); table = np.ones(lab.max() + 1, np.float32); table[lab[no == 0]] = im[no == 0]
    k = cv2.resize(cv2.GaussianBlur(table[lab], (0, 0), 3), (img.shape[1], img.shape[0])); return np.clip(img.astype(np.float32) * k[..., None], 0, 255).astype(np.uint8)
def opened(e, paint, to, much=.7):  # the dark patch about an eye lightened, so that it is no black hole from afar
    def f(P, N): c = paint(P, N); k = much * np.clip((4.6 - e.near(P)) / 1.8, 0, 1)[:, None]; return c * (1 - k) + np.maximum(c, np.array(to, float)) * k
    return f
def rimmed(e, paint, dark=(26, 20, 17)):  # the same colours with the dark skin of the lids and the tear duct
    def f(P, N):
        c = paint(P, N); k = np.clip((1.24 - e.near(P)) / .22, 0, 1)[:, None]; Q = np.abs(P[:, :1]) * [1, 0, 0] + P * [0, 1, 1] - e.h; a, b = Q @ e.b / e.r, Q @ e.u / e.r; duct = np.clip(1.25 - np.hypot((a + 1.75) / .75, (b + .28 + (a + 1.4) * -.25) / .26), 0, 1)[:, None] * .85 * (np.abs(Q @ e.g) < 3 * e.r)[:, None]; k = np.maximum(k, duct); return c * (1 - k) + np.array(dark, float) * k
    return f
def lie(s):  # which way the hair of an animals.Skin lies, asked for by place alone
    near = cKDTree(s.V); return lambda P, N: s.flow(P, N, s.leg[near.query(P)[1]])
def snout(paint, nose, high, wide=.13, deep=.17, dark=(40, 32, 29)):  # the bare black nose with its nostrils; nose: how far ahead its tip is, high: at what height
    def f(P, N):
        c = paint(P, N); y, z, x = P[:, 1] - nose, P[:, 2] - high, np.abs(P[:, 0]); k = np.clip((1.12 - np.hypot(np.hypot(x / wide, y / deep), z / .15)) / .22, 0, 1)[:, None]; c = c * (1 - k) + np.array(dark, float) * k; h = np.clip(1.3 - np.hypot(np.hypot((x - wide * .62) / .034, (y - deep * .36) / .05), (z + .005 - (x - wide * .62) * .5) / .024), 0, 1)[:, None]; return c * (1 - h) + np.array([7, 5, 5.]) * h
    return f
