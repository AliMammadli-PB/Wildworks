"""Ground that used to be a picture alone, as real relief: the pebbles of the shore and the rubble of the mountain.
The pebbles are raised from the height that was scanned together with the picture the ground itself wears there, dot by dot, so stone and colour belong together
and the bed goes over into the ground round it; the rubble is stones of our own, dropped one after the other until they lie. Each edge runs out under the ground.
All opaque, no wind, for Nanite: Tools/island_ground.py sets them out where the ground shows the same surface (grass types IsleShingle, IsleScree).
  python3 Tools/island_surfaces.py; blender -b -P Art/blender/stonebeds.py [-- names]      writes Art/genesis/found/GX_<Name>.glb, as found.py does.
Scans: Poly Haven ganges_river_pebbles, rock_face_03 (CC0). Centimetres."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from island import *
import numpy as N
from scipy import ndimage as nd
pieces.clear()
READY = SRC.parent / 'island/ready'
def scanned(k, name, kind, mode='RGB'): return N.asarray(Image.open(READY / f'{k:02d}_{name}_{kind}.png').convert(mode), 'f') / 255
def skin_(k, name, side, bump=.6): # the picture the ground wears there, its normals turned to Blender's way
    def make():
        im = lambda a, q: Image.fromarray((N.clip(a, 0, 1) * 255 + .5).astype('u1')).resize((side, side), Image.LANCZOS)
        n = scanned(k, name, 'n'); n[..., 1] = 1 - n[..., 1]; a = scanned(k, name, 'arh'); a[..., 2] = 0
        f = [keep(im(x, 0), MADE / f'bed_{name}_{w}.jpg', 92) for x, w in ((scanned(k, name, 'c'), 'c'), (n, 'n'), (a, 'a'))]
        return surface('Bed_' + name, picture(f[0]), picture(f[1], data=True), picture(f[2], data=True), bump=bump)
    return once('bed' + name, make)

def body(name, P, F, uv, mat): # P: cm; uv: one for each point
    me = bpy.data.meshes.new(name); me.from_pydata((P / 100).tolist(), [], F.tolist()); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', uv[F.ravel()].astype('f').ravel())
    me.materials.append(mat); me.polygons.foreach_set('use_smooth', [True] * len(F)); me.update(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); parts.append(o); return o

def raised(k, name, wide, corner, across, cell, shape, tris, side=2048, bump=.6):
    """A window of the scan, `across` cm wide, from `corner` (0..1 in the picture), as a net of `cell` cm. shape(height 0..1, x, y, cell) -> cm over the ground"""
    n = int(across / cell); g = (N.arange(n + 1) / n - .5) * across; X, Y = N.meshgrid(g, g); u, v = corner[0] + (X + across / 2) / wide, corner[1] + (Y + across / 2) / wide
    h = scanned(k, name, 'arh')[..., 2]; h = nd.gaussian_filter(h, cell / wide * len(h) * .35, mode='wrap'); H = nd.map_coordinates(h, [v * len(h), u * len(h)], order=1, mode='grid-wrap')
    Z = shape(H, X, Y, cell); I = N.arange((n + 1) ** 2).reshape(n + 1, -1); F = N.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); F = F[Z.ravel()[F].max(1) > -8]
    used, F = N.unique(F, return_inverse=True); F = F.reshape(-1, 4); P = N.stack([X.ravel(), -Y.ravel(), Z.ravel()], 1)[used]; uv = N.stack([u.ravel(), 1 - v.ravel()], 1)[used]
    o = body(name, P, F, uv, skin_(k, name, side, bump)); have = 2 * len(F); return thin(o, tris / have) if have > tris else o

def rim_(X, Y, r, seed, rough=.36): # 1 within, 0 at a crooked edge about r from the middle
    c = cloud(256, 2., seed=seed); q = N.hypot(X, Y); a = N.arctan2(Y, X); i = ((N.cos(a) * 60 + 128).astype(int), (N.sin(a) * 60 + 128).astype(int)); return N.clip((r * (1 - rough * c[i]) - q) / 14, -1, 1)

def shingle(i, corner, r, heap): # stones as the water leaves them; whole ones at the edge, none cut through
    def shape(H, X, Y, cell):
        e = rim_(X, Y, r, 40 + i); swell = heap * nd.gaussian_filter(cloud(H.shape[0], 2.2, seed=60 + i), 6 / cell); tops = nd.gaussian_filter(nd.maximum_filter(H, int(5 / cell)), 2.5 / cell)
        z = (H ** .9) * 6.6 - 3. + swell; out = N.clip(.55 - e + (.62 - tops) * .9, 0, 1.6) * (e < .98); return z - 9 * out
    raised(19, 'ganges_river_pebbles', 220, corner, 2 * r + 8, .62, shape, 42000)
    boulders(300 + i, 7, r * .7, (7, 14), .7, 'ganges_river_pebbles', 19)
    boulders(400 + i, 110, r * .98, (3, 9.5), .7, 'ganges_river_pebbles', 19, level=2, ring=.72)   # the loose ones that hide where the relief ends
# ---- single stones
def ico(level):
    import bmesh
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=level, radius=1); b.verts.ensure_lookup_table(); P = N.array([v.co for v in b.verts]); F = N.array([[v.index for v in f.verts] for f in b.faces]); b.free(); return P, F
BALLS = {}
def rough_(D, r, sharp): # directions -> how far out the skin lies: a block broken along planes (sharp), or worn round
    n = r.normal(size=(8 if sharp > .5 else 10, 3)); n /= N.linalg.norm(n, axis=1, keepdims=True); far = r.uniform(.42, 1., len(n)) if sharp > .5 else r.uniform(.62, 1., len(n)); d = N.maximum(D @ n.T, 1e-3); cut = far / d; k = 70 if sharp > .5 else 7
    low = cut.min(1); out = low - N.log(N.exp(-k * (N.minimum(cut, 9) - low[:, None])).sum(1)) / k; off = r.uniform(-50, 50, 3); wob = N.array([noise.fractal(Vector(p * 2.1 + off), 1., 2.1, 4) for p in D]); return N.clip(out, .3, 1.15) * (1 + .03 * wob)
def boulders(seed, n, reach, sizes, flat_, name, k, sharp=.1, level=3, tile=None, deep=.3, ring=0.):
    """n stones, the largest first; each falls until it lies on the ground or on others. ring: only from this part of the reach outwards"""
    r = N.random.default_rng(seed); g = 1.; m = int(reach * 1.5 / g); land = N.full((2 * m, 2 * m), 0.); D, F = BALLS.setdefault(level, ico(level)); Ps, Fs, Us = [], [], []; base = 0; gx = N.arange(-m, m) * g; GX, GY = N.meshgrid(gx, gx)
    for s in N.sort(sizes[0] * (sizes[1] / sizes[0]) ** (r.random(n) ** 1.9))[::-1]:
        q, a = reach * (N.sqrt(r.random()) * (.55 + .45 * r.random()) if not ring else r.uniform(ring, 1.04)), r.uniform(0, 2 * pi); x, y = q * N.cos(a), q * N.sin(a); P = D * rough_(D, r, sharp)[:, None] * N.array([1, r.uniform(.62, .92), flat_ * r.uniform(.7, 1.05)]) * s / 2
        t, l = r.uniform(0, 2 * pi), r.uniform(-.3, .3, 2) * (1.3 if sharp > .5 else .6); R = N.array(Matrix.Rotation(t, 3, 'Z') @ Matrix.Rotation(l[0], 3, 'X') @ Matrix.Rotation(l[1], 3, 'Y')); P = P @ R.T
        near = (GX - x) ** 2 + (GY - y) ** 2 < (s * .36) ** 2; floor_ = N.percentile(land[near], 42 if sharp > .5 else 70) if near.any() else 0; P += [x, y, floor_ - P[:, 2].min() - deep * s * r.uniform(.6, 1.1)]
        top = (GX - x) ** 2 / (s * .46) ** 2 + (GY - y) ** 2 / (s * .4) ** 2; land = N.maximum(land, N.where(top < 1, floor_ + (P[:, 2].max() - floor_) * N.sqrt(N.clip(1 - top, 0, 1)), -99))
        if P[:, 2].max() < 1.: continue
        # the picture from the side each face looks to: three-sided, so no smear; a point is split where its faces look different ways
        T = P[F]; c = N.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ax = N.abs(c).argmax(1); w = tile; o1 = r.random(2)
        if w is None: o1 = STONES[r.integers(len(STONES))]; Us.append((o1 + (T[:, :, :2] - [x, y]) / s * .045 * [1, 1]).reshape(-1, 2))   # one pebble of the scan stretched over the whole stone
        else: pick = N.array([[1, 2], [0, 2], [0, 1]])[ax]; Us.append(o1 + N.take_along_axis(T, pick[:, None, :].repeat(3, 1), 2).reshape(-1, 2) / w)
        Ps.append(P); Fs.append(F + base); base += len(P)
    P, F, uv = N.concatenate(Ps), N.concatenate(Fs), N.concatenate(Us)
    me = bpy.data.meshes.new('stones'); me.from_pydata((P / 100).tolist(), [], F.tolist()); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', uv.astype('f').ravel()); me.materials.append(skin_(k, name, 2048) if k is not None else rubble()); me.polygons.foreach_set('use_smooth', [True] * len(F)); me.update()
    if sharp > .5: me.set_sharp_from_angle(angle=.62)
    o = bpy.data.objects.new('stones', me); sc.collection.objects.link(o); parts.append(o); return o
def rubble(): # the cliffs' own stone (RockCliff), in the grey of the mountain's ground
    def make():
        f = lambda kind: Image.open(SRC / f'rock_face_03/rock_face_03_{kind}.jpg').convert('RGB'); c = N.asarray(f('Diffuse'), 'f') / 255; g = c.mean(-1, keepdims=True); c = c * .16 + g * .84; c = N.clip((c - c.mean()) * 1.15 + .40, .04, .9) * N.array((.985, 1., 1.03))
        return surface('Bed_rubble', picture(save(c, 'bed_rubble_c.jpg')), picture(SRC / 'rock_face_03/rock_face_03_nor_gl.jpg', data=True), None, k=.88)
    return once('rubble', make)
def inside_pebbles(n): # middles of the largest pebbles of the scan, where a stone may take its colour
    h = scanned(19, 'ganges_river_pebbles', 'arh')[::4, ::4, 2]; e = nd.distance_transform_edt(h > .52); spots = N.argwhere((e == nd.maximum_filter(e, 25)) & (e > 9)); e = e[spots[:, 0], spots[:, 1]]; s = spots[e.argsort()[::-1][:n]] / len(h); return N.stack([s[:, 1], 1 - s[:, 0]], 1)
STONES = inside_pebbles(26)
def scree(i, n, r, big): boulders(500 + i, n, r, (2.6, big), .5, 'rock_face_03', None, sharp=1, level=3, tile=95, deep=.3)

for i, c in enumerate(((.02, .05), (.45, .3), (.2, .6))): pieces[f'Shingle{i + 1}'] = lambda i=i, c=c: shingle(i, c, 78, 2.)
for i, (n, big) in enumerate(((150, 36), (190, 26), (110, 48))): pieces[f'Scree{i + 1}'] = lambda i=i, n=n, big=big: scree(i, n, 74, big)
SAID = dict(Shingle='shore and river, where the ground shows pebbles', Scree='mountain, heath, foot of cliffs')
if __name__ == '__main__':
    run(('Shingle', 'Scree'))
    f = OUT / 'models.json'; info = json.loads(f.read_text(encoding='utf-8'))
    for o in finished: info[o.name[3:]] = dict(place=SAID[o.name[3:-1]], bump='none', axe=False, note='set out by the ground (Tools/island_ground.py); its rim lies under the ground', triangles=sum(len(p.vertices) - 2 for p in o.data.polygons))
    f.write_text('{\n' + ',\n'.join(f' {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in info.items()) + '\n}\n', encoding='utf-8')
