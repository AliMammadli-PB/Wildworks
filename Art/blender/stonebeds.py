"""Ground that used to be a picture alone, as real relief: the pebbles of the shore and the rubble of the mountain.
The pebbles are raised from the height that was scanned together with the picture the ground itself wears there, dot by dot, so stone and colour belong together
and the bed goes over into the ground round it; the rubble is stones of our own, sunk into it by a quarter to a half. Each edge thins out: fewer, smaller, deeper.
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
    Z = shape(H, X, Y, cell); I = N.arange((n + 1) ** 2).reshape(n + 1, -1); F = N.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); F = F[Z.ravel()[F].max(1) > -11]
    used, F = N.unique(F, return_inverse=True); F = F.reshape(-1, 4); P = N.stack([X.ravel(), -Y.ravel(), Z.ravel()], 1)[used]; uv = N.stack([u.ravel(), 1 - v.ravel()], 1)[used]
    o = body(name, P, F, uv, skin_(k, name, side, bump)); have = 2 * len(F); return thin(o, tris / have) if have > tris else o

def rim_(X, Y, r, seed, rough=.36): # 1 within, 0 at a crooked edge about r from the middle
    c = cloud(256, 2., seed=seed); q = N.hypot(X, Y); a = N.arctan2(Y, X); i = ((N.cos(a) * 60 + 128).astype(int), (N.sin(a) * 60 + 128).astype(int)); return N.clip((r * (1 - rough * c[i]) - q) / 26, -1, 1)

def shingle(i, corner, r, heap): # stones as the water leaves them; whole ones at the edge, none cut through
    def shape(H, X, Y, cell):
        e = rim_(X, Y, r, 40 + i); swell = heap * nd.gaussian_filter(cloud(H.shape[0], 2.2, seed=60 + i), 6 / cell); tops = nd.gaussian_filter(nd.maximum_filter(H, int(5 / cell)), 2.5 / cell)
        z = (H ** .9) * 6.6 - 3. + swell; out = N.clip(.55 - e + (.62 - tops) * .9, 0, 1.6) * (e < .98); return z - 9 * out
    raised(19, 'ganges_river_pebbles', 220, corner, 2 * r + 48, .62, shape, 42000)   # wide enough that no stone is cut at the window
    lying('stones', 300 + i, ((8, 8, 14, 3), (130, 2.5, 9, 2)), 90, .72, skin_(19, 'ganges_river_pebbles', 2048))   # whole ones on it, and past it ever fewer, smaller and deeper in the sand
# ---- single stones
def ico(level):
    import bmesh
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=level, radius=1); b.verts.ensure_lookup_table(); P = N.array([v.co for v in b.verts]); F = N.array([[v.index for v in f.verts] for f in b.faces]); b.free(); return P, F
BALLS = {}
def rough_(D, r, sharp): # directions -> how far out the skin lies: a block broken along planes (sharp), or worn round
    n = r.normal(size=(8 if sharp > .5 else 10, 3)); n /= N.linalg.norm(n, axis=1, keepdims=True); far = r.uniform(.42, 1., len(n)) if sharp > .5 else r.uniform(.62, 1., len(n)); d = N.maximum(D @ n.T, 1e-3); cut = far / d; k = 70 if sharp > .5 else 7
    low = cut.min(1); out = low - N.log(N.exp(-k * (N.minimum(cut, 9) - low[:, None])).sum(1)) / k; off = r.uniform(-50, 50, 3); wob = N.array([noise.fractal(Vector(p * 2.1 + off), 1., 2.1, 4) for p in D]); return N.clip(out, .3, 1.15) * (1 + .03 * wob)
def lying(name, seed, groups, reach, flat_, mat, sharp=.1, still=25):
    """Stones lying in the ground, never on one another's points. groups: (how many, smallest, largest, level of the ball), the large first; each stone sinks by a quarter to
    nearly a half of its height, deeper and smaller the further out it lies, and is moved elsewhere when a larger one is in its way. They run out thinly at `reach`"""
    r = N.random.default_rng(seed); m = int(reach * 1.5); land = N.zeros((2 * m, 2 * m)); gx = N.arange(-m, m); GX, GY = N.meshgrid(gx, gx); Ps, Fs, Us = [], [], []; base = 0
    for n, lo, hi, level in groups:
        D, F = BALLS.setdefault(level, ico(level)); inner = hi > still
        for s in N.sort(lo * (hi / lo) ** (r.random(n) ** 1.6))[::-1]:
            for _ in range(12):
                q, a = r.random() ** (.8 if not inner else .6) * (1 if not inner else .55), r.uniform(0, 2 * pi); x, y = q * reach * N.cos(a), q * reach * N.sin(a); near = (GX - x) ** 2 + (GY - y) ** 2 < (s * .42 + .6) ** 2
                if land[near].max() < .16 * s: break
            else: continue
            s *= 1 - .45 * max(q - .4, 0) / .6 * (not inner)
            P = D * rough_(D, r, sharp)[:, None] * N.array([1, r.uniform(.62, .92), flat_ * r.uniform(.75, 1.3)]) * s / 2; l = r.uniform(-.16, .16, 2)   # the long side lies along the ground
            P = P @ N.array(Matrix.Rotation(r.uniform(0, 2 * pi), 3, 'Z') @ Matrix.Rotation(l[0], 3, 'X') @ Matrix.Rotation(l[1], 3, 'Y')).T; tall = N.ptp(P[:, 2])
            P += [x, y, -P[:, 2].min() - tall * (r.uniform(.25, .45) + .15 * max(q - .5, 0) / .5)]; up = P[:, 2].max(); root = P[:, 2] < 0; P[root, 2] *= 1 + (2 + 4 * min(q, 1)) * min(max(s / 6, .6), 1.3) / max(-P[:, 2].min(), .3)   # what is buried reaches on down, more so further out, for the land bends away under the bed
            top = ((GX - x) ** 2 + (GY - y) ** 2) / (s * .45 + .3) ** 2; land = N.maximum(land, N.where(top < 1, up * N.sqrt(N.clip(1 - top, 0, 1)), 0))
            # the picture from the side each face looks to: three-sided, so no smear; a point is split where its faces look different ways
            T = P[F]; c = N.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ax = N.abs(c).argmax(1)
            if sharp <= .5: o1 = STONES[r.integers(len(STONES))]; Us.append((o1 + (T[:, :, :2] - [x, y]) / s * .045).reshape(-1, 2))   # one pebble of the scan stretched over the whole stone
            else:   # one tone of the picture for a stone, and its dusty half for what looks up
                pick = N.array([[1, 2], [0, 2], [0, 1]])[ax]; mid = N.array([x, y, (P[:, 2].max() + P[:, 2].min()) / 2]); q2 = N.take_along_axis(T - mid, pick[:, None, :].repeat(3, 1), 2) / max(WIDE, s * 1.15 * TONES)
                tone = r.integers(TONES * TONES // 2); cell = N.stack([N.full(len(F), tone % TONES), tone // TONES + (ax == 2) * (TONES // 2)], 1); Us.append(((cell[:, None] + .5) / TONES + q2).reshape(-1, 2))
            Ps.append(P); Fs.append(F + base); base += len(P)
    P, F, uv = N.concatenate(Ps), N.concatenate(Fs), N.concatenate(Us)
    me = bpy.data.meshes.new(name); me.from_pydata((P / 100).tolist(), [], F.tolist()); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', uv.astype('f').ravel()); me.materials.append(mat); me.polygons.foreach_set('use_smooth', [True] * len(F)); me.update()
    if sharp > .5: me.set_sharp_from_angle(angle=.62)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); parts.append(o); return o
WIDE, TONES = 150, 4   # the rubble's picture is so many cm wide and holds four by four fields: eight tones, below them (v 0 to .5) bare, above them the same under dust and lichen
def rubble(): # the cliffs' own stone (RockCliff) in the tones of the ground it lies on
    def make():
        c = N.asarray(Image.open(SRC / 'rock_face_03/rock_face_03_Diffuse.jpg').convert('RGB').resize((2048, 2048), Image.LANCZOS), 'f') / 255; g = c.mean(-1); g = 1 + (g / nd.gaussian_filter(g, 160, mode='wrap') - 1) * .8
        soil = nd.zoom(scanned(11, 'rocks_ground_09', 'c'), (.125, .125, 1), order=1).reshape(-1, 3); soil = soil[soil.mean(1).argsort()]; mean = soil.mean(0) * .6 + soil.mean() * .4; r = N.random.default_rng(9); out = N.empty_like(c); w = 2048 // TONES
        for j in range(TONES // 2):
            for i in range(TONES):
                k = j * TONES + i; at_ = int((.3 + .67 * k / 7) * len(soil)); tone = soil[max(at_ - 400, 0):at_ + 400].mean(0) * .6 + mean * .55; tone = tone * .55 + tone.mean() * .45; tone = tone * (1 + N.array((.10, .0, -.12)) * r.uniform(-.8, .9))
                for dusty in (0, 1):
                    y0 = 2048 - w * (j + 1 + dusty * TONES // 2); f = N.s_[y0:y0 + w, i * w:(i + 1) * w]; a = g[f][..., None] * tone
                    if dusty:
                        d = cloud(w, 1.7, seed=90 + k); e = cloud(w, 1.1, seed=120 + k); a += (mean * 1.22 * (.55 + .45 * g[f][..., None]) - a) * N.clip(.38 + .35 * d, 0, .75)[..., None]
                        for col, lo in (((.50, .51, .42), 1.25), ((.47, .40, .17), 1.75)): a += (N.array(col) * g[f][..., None] - a) * (N.clip((e - lo) / .25, 0, 1) * .6)[..., None]; e = N.roll(-e, 77, 0)
                    out[f] = a
        return surface('Bed_rubble', picture(save(N.clip(out, .02, .95), 'bed_rubble_c.jpg')), picture(SRC / 'rock_face_03/rock_face_03_nor_gl.jpg', data=True), None, k=.88)
    return once('rubble', make)
def inside_pebbles(n): # middles of the largest pebbles of the scan, where a stone may take its colour
    h = scanned(19, 'ganges_river_pebbles', 'arh')[::4, ::4, 2]; e = nd.distance_transform_edt(h > .52); spots = N.argwhere((e == nd.maximum_filter(e, 25)) & (e > 9)); e = e[spots[:, 0], spots[:, 1]]; s = spots[e.argsort()[::-1][:n]] / len(h); return N.stack([s[:, 1], 1 - s[:, 0]], 1)
STONES = inside_pebbles(26)
def scree(i, blocks, big): lying('stones', 500 + i, ((blocks, big * .62, big, 4), (22, 9, 20, 3), (230, 2.2, 7.5, 2)), 86, .62, rubble(), sharp=1)

for i, c in enumerate(((.02, .05), (.45, .3), (.2, .6))): pieces[f'Shingle{i + 1}'] = lambda i=i, c=c: shingle(i, c, 78, 2.)
for i, (blocks, big) in enumerate(((3, 40), (1, 27), (2, 50))): pieces[f'Scree{i + 1}'] = lambda i=i, b=blocks, big=big: scree(i, b, big)
# a hand's reach of single stones: small enough to follow every bump, they lead from the beds out over the bare ground
for i in (4, 5, 6, 7):
    pieces[f'Shingle{i}'] = lambda i=i: lying('stones', 320 + i, ((4, 7, 12, 3), (40, 2.4, 7.5, 2)), 58, .7, skin_(19, 'ganges_river_pebbles', 2048))
    if i < 6: pieces[f'Scree{i}'] = lambda i=i: lying('stones', 520 + i, ((3, 9, 17, 3), (42, 2., 6.5, 2)), 50, .62, rubble(), sharp=1)
SAID = dict(Shingle='shore and river, where the ground shows pebbles', Scree='mountain, heath, foot of cliffs')
if __name__ == '__main__':
    run(('Shingle', 'Scree'))
    f = OUT / 'models.json'; info = json.loads(f.read_text(encoding='utf-8'))
    for o in finished: info[o.name[3:]] = dict(place=SAID[o.name[3:-1]], bump='none', axe=False, note='set out by the ground (Tools/island_ground.py); its rim lies under the ground', triangles=sum(len(p.vertices) - 2 for p in o.data.polygons))
    f.write_text('{\n' + ',\n'.join(f' {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in info.items()) + '\n}\n', encoding='utf-8')
