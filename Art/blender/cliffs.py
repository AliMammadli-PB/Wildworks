"""Rocks that are whole from every side and from above: a scanned cliff, bent round until its ends meet, over a core of our own that closes its top and its gaps .
The mountain's are the same scans in the colours of RockCliff.
  blender -b -P Art/blender/cliffs.py [-- names]      after Tools/fetch_polyhaven.py; writes Art/genesis/found/GX_<Name>.glb, as found.py does.
The zero level lies 3 m or more above the foot. The surface of the scan keeps its name: it is the same as that of SeaCliff1 and SeaCliff2."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from found import *
from island import n2
from scipy import ndimage as nd
import numpy as N
MADE = SRC / "made"
pieces.clear()
TINT = dict(leafy_grass=(.50, .66, .40), rocky_trail=(1., .88, .78))      # near the colours of the scans
ground = lambda name: mats.get('g' + name) or mats.setdefault('g' + name, surface('Top_' + name, picture(ROOT / f'Art/island/surfaces/{name}_c.jpg', TINT[name]), picture(ROOT / f'Art/island/surfaces/{name}_n.jpg', data=True), None, k=.92))
wall = lambda c: mats.get(c) or mats.setdefault(c, ph('rock_face_03', c, .6))
def filled(a, ok): # a smooth skin over the holes of a picture
    i = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); b = a[tuple(i)]; k = 0
    while k < 160: c = nd.uniform_filter(b, 5, mode='nearest'); b = N.where(ok, a, c); k += 1
    return b
def grid_(P, ok, mat, tile): # quads where ok, box mapped
    n, m = ok.shape; q = ok[:-1, :-1] & ok[1:, :-1] & ok[1:, 1:] & ok[:-1, 1:]; I = N.arange(n * m).reshape(n, m); F = N.stack([I[:-1, :-1][q], I[1:, :-1][q], I[1:, 1:][q], I[:-1, 1:][q]], 1); used = N.unique(F); new = N.zeros(n * m, int); new[used] = N.arange(len(used)); return P.reshape(-1, 3)[used], new[F]
def add(V, F, mat, uv):
    o = mesh('core', (V * 100).tolist(), F.tolist(), mat, uv.reshape(-1, 2).tolist()); parts.append(o); return o
def alike(m, kind): # the same scan in the stone of the mountain, that of RockCliff
    import glob
    from PIL import Image
    f = MADE / f'mountain_{kind}.jpg'; a = N.asarray(Image.open(glob.glob(str(SRC / kind / 'textures/*diff*'))[0]).convert('RGB'), 'f') / 255; g = a.mean(-1, keepdims=True); own = a - g; low = g - g.mean(); a = N.array((.47, .39, .335), 'f') * (1 + low * 1.9) + own * .30 + (own[..., :1] - own[..., 1:2]).clip(0) * N.array((.9, .1, -.3), 'f'); Image.fromarray((N.clip(a, .02, .95) * 255).astype('u1')).save(f, quality=92)
    n = m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_node
    while n.type != 'TEX_IMAGE': n = [q for q in n.inputs if q.links][0].links[0].from_node
    n.image = bpy.data.images.load(str(f)); m.name = 'GX_MountainStone'
def whole(kind, x0, x1, size, wide, tris, foot, seed, tall=1., flip=False, top='leafy_grass', lap=.045, lean=(0, 0), waist=0., tilt=0., oval=.16, tile=2.6, stone=False, side=(.95, .97, .95)):
    """x0..x1: the part of the scan, in its own metres; wide: about how far across; foot: how deep it goes under the zero level; waist: how much the sea has eaten away above the water"""
    o = one(kind); stone and alike(o.data.materials[0], kind); m = len(o.data.vertices); v = N.empty(m * 3, 'f'); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); out = (v[:, 0] < x0) | (v[:, 0] > x1)
    bm = __import__('bmesh').new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); __import__('bmesh').ops.delete(bm, geom=[bm.verts[i] for i in N.flatnonzero(out)], context='VERTS'); bm.to_mesh(o.data); bm.free(); v = v[~out].astype('f8')
    s = (v[:, 0] - x0) / (x1 - x0); e0, e1 = v[s < .03], v[s > .97]; hi = [N.percentile(e[:, 2], 99) for e in (e0, e1)]; lo = [N.percentile(e[:, 2], 1) for e in (e0, e1)]; fr = [N.percentile(e[:, 1], 10) for e in (e0, e1)]; ramp_ = (s - .5)
    z = v[:, 2] - lo[0] - (lo[1] - lo[0]) * s; z *= 1 + ((hi[0] - lo[0]) / (hi[1] - lo[1]) - 1) * s; z *= size * tall; d = -(v[:, 1] - fr[0] - (fr[1] - fr[0]) * s) * size; d -= N.median(d); h_ = N.clip(z / z.max(), 0, 1); q = N.linspace(0, 1, 13); prof = lambda e: N.array([(lambda w_: N.percentile(d[w_], 75) if w_.sum() > 5 else N.nan)(e & (abs(h_ - t) < .06)) for t in q]); D = prof(s < .05) - prof(s > .95); D = N.where(N.isnan(D), 0, D); d += N.interp(h_, q, nd.gaussian_filter1d(D, 1)) * N.clip((s - .7) / .3, 0, 1) ** 1.5      # both ends equally high and equally far out
    a = s * 2 * pi * (1 + lap); R0 = wide / 2; R = R0 * (1 + oval * N.cos(2 * a + seed) + .07 * N.cos(3 * a + seed * 2)); tuck = N.clip(1 - s / lap, 0, 1) ** 2 * .05 * R0; r = N.where(d > 0, R + d, R * N.exp(N.minimum(d, 0) / R)) - tuck
    H = N.percentile(z, 99.5); w = z - foot; r *= 1 - waist * N.exp(-((w - 1.2) / 2.2) ** 2) + .05 * N.clip(-w / foot, 0, 1); a = -a if flip else a
    X = N.stack([r * N.cos(a) + lean[0] * w, r * N.sin(a) + lean[1] * w, w + tilt * r * N.cos(a) * N.clip(w / H, 0, 1)], 1)
    o.data.vertices.foreach_set('co', X.astype('f').ravel()); flip and o.data.flip_normals(); o.data.update()
    # ---- the core. Sides: at every turn and height the farthest point of the scan, drawn in a little
    na, nh = 160, 70; c = N.stack([lean[0] * X[:, 2], lean[1] * X[:, 2]], 1); q = X[:, :2] - c; aa = N.arctan2(q[:, 1], q[:, 0]) % (2 * pi); rr = N.hypot(*q.T); z0, z1 = -foot - .4, X[:, 2].max(); ia, ih = N.minimum((aa / 2 / pi * na).astype(int), na - 1), N.clip(((X[:, 2] - z0) / (z1 - z0) * nh).astype(int), 0, nh - 1); far = N.zeros((nh, na)); N.maximum.at(far, (ih, ia), rr); ok = far > 0; three = lambda b: N.concatenate([b, b, b], 1); far = filled(three(far), three(ok))
    edge = N.array([N.percentile(X[ia == k, 2], 97) if (ia == k).any() else N.nan for k in range(na)]); edge = N.where(N.isnan(edge), N.nanmedian(edge), edge); edge = nd.uniform_filter1d(edge, 5, mode='wrap')
    far = nd.minimum_filter(far, (3, 5)); far = nd.gaussian_filter(far, (1, 1.5))[:, na:2 * na] * .97 - .22; rows = 44; V = []
    for j in range(rows + 1):
        for k in range(na + 1): b = k % na; h = z0 + (edge[b] - .9 - z0) * j / rows; g = far[min(nh - 1, max(0, int((h - z0) / (z1 - z0) * nh))), b] + .16 * n2(cos(b / na * 2 * pi) * 5, sin(b / na * 2 * pi) * 5 + h * .8, seed); t = b / na * 2 * pi; V.append((lean[0] * h + g * cos(t), lean[1] * h + g * sin(t), h))
    V = N.array(V); W = na + 1; F = N.array([(j * W + k, j * W + k + 1, j * W + W + k + 1, j * W + W + k) for j in range(rows) for k in range(na)]); turns = max(1, round(2 * pi * R0 / tile)); uv = N.array([[((i % W) / na * turns, V[i][2] / tile) for i in f] for f in F]); add(V, F, wall((1.02, .84, .74) if stone else side), uv)
    # ---- the top: what the scan left open, seen from above
    g = max(.12, wide / 110); n = int(wide * 1.5 / g); at = X[:, :2] - N.array(lean) * H * .8; I = N.floor(at / g).astype(int) + n // 2; inside = ((I >= 0) & (I < n)).all(1); hgt = N.full((n, n), -99.); N.maximum.at(hgt, (I[inside, 0], I[inside, 1]), X[inside, 2]); gx = (N.arange(n) - n // 2 + .5) * g; GX, GY = N.meshgrid(gx, gx, indexing='ij'); ang = N.arctan2(GY, GX) % (2 * pi); b = N.minimum((ang / 2 / pi * na).astype(int), na - 1); crest = edge[b]; have = hgt > crest - 1.6
    # it runs on under the scan to near its outer face, so that no gap is left at the rim
    face = N.full(na, 0.); hi_ = X[:, 2] > edge[ia] - 2.2; N.maximum.at(face, ia[hi_], N.hypot(at[hi_, 0], at[hi_, 1])); face = nd.gaussian_filter1d(nd.minimum_filter1d(N.where(face > 0, face, R0), 7, mode='wrap'), 1.5, mode='wrap'); dist = N.hypot(GX, GY)
    low = nd.minimum_filter(N.where(have, hgt, 99), 5); full = filled(N.where(have, low, 0), have); full = nd.gaussian_filter(full, 1.2); away = nd.distance_transform_edt(~have) * g; hole = N.clip(away / 1.6, 0, 1); rough = N.array([[.34 * n2(x * .35, y * .35, seed) + .16 * n2(x * 1.1, y * 1.1, seed) + .05 * n2(x * 3.5, y * 3.5, seed) for y in gx] for x in gx]); brim = N.clip(1 - nd.distance_transform_edt(have) * g / (.05 * wide + .3), 0, 1); high = filled(N.where(have, hgt, 0), have); high = nd.gaussian_filter(high, 1.2); Z = full - .16 + (high - full + .22 + .3 * rough) * brim * (hole == 0) + (away > 0) * .22 + hole * (rough * 1.2 - .06 + .035 * R0 * N.clip(1 - (dist / R0) ** 2, 0, 1)); keep_ = dist < face[b] - .45
    V, F = grid_(N.stack([GX + lean[0] * H * .8, GY + lean[1] * H * .8, Z], -1), keep_, None, 1); add(V, F, ground(top), V[F][:, :, :2] / tile)
    # ---- fewer triangles
    bpy.context.view_layer.objects.active = o; n = len(o.data.polygons)
    if n > tris: k = o.modifiers.new('d', 'DECIMATE'); k.ratio = tris / n; bpy.ops.object.modifier_apply(modifier='d')
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); parts.insert(0, o)
pieces['SeaRock1'] = lambda: whole('coastal_cliff_02', -20, 20, 1.75, 21, 170000, 4., 1.)
pieces['SeaRock2'] = lambda: whole('coastal_cliff_01', -44, -9, 1., 10.5, 100000, 3.2, 2.3, 1.15)
pieces['SeaStack'] = lambda: whole('coastal_cliff_02', 1.5, 20, 1.5, 8.2, 120000, 4.5, 4., 1.35, lean=(.05, .02), waist=.16, oval=.10)
pieces['MountainRock1'] = lambda: whole('coastal_cliff_02', -20, 2, 1.95, 11.6, 130000, 4.2, .6, .84, top='rocky_trail', oval=.12, stone=True)
pieces['MountainRock2'] = lambda: whole('coastal_cliff_02', -3, 17, 1.15, 6., 80000, 3.1, 2.6, 1., True, top='rocky_trail', oval=.10, stone=True)
if __name__ == '__main__': run(('SeaRock', 'SeaStack', 'MountainRock'))
