"""The floor of the fir wood as one sees it at one's feet: patches two metres across, laid edge to edge like those of cover.py, but with relief of their own.
Cushions of moss and heaps of needles rise out of the ground (their edge is under it, so that no rim shows), and in them stand moss shoots, wood sorrel, thin grass; on them lie twigs, cones, bark.
  python3 Tools/island_surfaces.py; python3 Tools/fetch_polyhaven.py; python3 Tools/fetch_ambientcg.py
  blender -b -P Art/blender/carpet.py [-- names]      writes Art/genesis/found/GX_<Name>.glb, as found.py does.
Scans: ambientCG Ground037 and Poly Haven forest_ground_06 (CC0), the sheet of nature.py. Three materials, all without a mask: FirCarpet<n> (the relief, a picture of its own), Undergrowth, GroundCover. Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cover import *
from nature import floor, cuts, lay_cut, twig, barkbit, cone, litter, sorrel_, patch
from scipy.ndimage import gaussian_filter as soft, map_coordinates as at
pieces.clear()
READY, SIDE = SRC.parent / 'island/ready', 2048
L = R + 6 # half the width of a patch's own square of the picture

def scanned(k, name, kind): return N.asarray(Image.open(READY / f'{k:02d}_{name}_{kind}.png').convert('RGB'), 'f') / 255
def lay(seed): # where the moss is, how high everything stands (cm), all on the picture's own dots
    mounds, holes = cloud(SIDE, 2.1, seed=seed), cloud(SIDE, 1.6, seed=seed + 50); moss, bed = scanned(2, 'Ground037', 'arh')[..., 2], scanned(1, 'forest_ground_06', 'arh')[..., 2]
    x = N.linspace(-L, L, SIDE); q = N.hypot(x[None], x[:, None]); rim = ramp(q + (holes - .5) * 60, R * 1.04, R * .7)
    m = ramp(mounds * .85 + moss * .15, .40, .66); high = (m * (1.4 + 3.2 * ramp(mounds, .5, 1.)) + moss * m * 1.3 + bed * (1 - m) * 1.3) * rim - 9 * (1 - rim) ** 1.5 - 1.6 * ramp(holes, .66, .8) * (1 - m) * rim - .1
    return m, high
def carpet(i): # the picture of one patch's relief, moss and needles mixed as they lie
    def make():
        m, high = lay(21 + i); m = m[..., None]; both = lambda kind: scanned(2, 'Ground037', kind) * m + scanned(1, 'forest_ground_06', kind) * (1 - m)
        c = (scanned(2, 'Ground037', 'c') * N.array((1.04, 1.02, .62)) * m + scanned(1, 'forest_ground_06', 'c') * N.array((1.16, .98, .78)) * (1 - m)) * (1 - .4 * ramp(soft(high, 26) - high, .05, 1.4))[..., None]; n = both('n'); n[..., 1] = 1 - n[..., 1]; a = both('arh'); a[..., 1] = N.clip(a[..., 1], .72, 1); a[..., 2] = 0
        return surface(f'FirCarpet{i + 1}', picture(save(c, f'fircarpet{i}_c.jpg')), picture(save(n, f'fircarpet{i}_n.jpg'), data=True), picture(save(a, f'fircarpet{i}_a.jpg'), data=True))
    return once(f'carpet{i}', make)
def relief(i, cells): # what of the lay stands above the ground, as a net
    m, high = lay(21 + i); g = N.linspace(-L, L, cells + 1); px = (g + L) / (2 * L) * (SIDE - 1); Y, X = N.meshgrid(px, px, indexing='ij'); fine = soft(high, SIDE / cells * .6); z = at(fine, (Y, X), order=1); k = N.arange((cells + 1) ** 2).reshape(cells + 1, -1)
    q = N.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4); up = z.ravel()[q].max(1) > -5.5; q = q[up]; used, q = N.unique(q, return_inverse=True); q = q.reshape(-1, 4)
    P = N.stack([N.repeat(g[None], cells + 1, 0).ravel(), -N.repeat(g[:, None], cells + 1, 1).ravel(), z.ravel()], 1)[used]; uv = N.stack([X.ravel() / SIDE, 1 - Y.ravel() / SIDE], 1)[used] # the picture's rows run down, the land's y up
    me = bpy.data.meshes.new('relief'); me.from_pydata((P / 100).tolist(), [], q.tolist()); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', uv[q.ravel()].astype('f').ravel()); me.materials.append(carpet(i)); me.polygons.foreach_set('use_smooth', [True] * len(q)); me.update()
    o = bpy.data.objects.new('relief', me); sc.collection.objects.link(o); parts.append(o)
    spot = lambda A, p: at(A, ((L - p[:, 1]) / (2 * L) * (SIDE - 1), (p[:, 0] + L) / (2 * L) * (SIDE - 1)), order=1); return (lambda p: spot(m, p)), (lambda p: spot(fine, p))

def fir(i, moss, grass, sorrel, twigs, cones, bark, seedlings=0):
    mossy, high = relief(i, 150); f = Field(40 + i); near = lambda n, want, r=R * .9, **kw: (lambda P: P[(mossy(P) > .55) == want] if want is not None else P)(f.spots(n, r=r, **kw))
    P = near(moss * 5, True); P = P[high(P) > .3]; f.blades(P, 2.6, .7, .9, ('grass3', 'grass1', 'grass3', 'sedge2'), 1, None, (.0, .95), -.9, high(P)) # shoots that make its edge soft against the light
    P = near(2600, False); f.blades(P, 1.9, .17, .2, ('rust', 'straw', 'heath2', 'rust'), 1, None, (1.25, 1.62), .25, N.maximum(high(P), 0)) # fallen needles
    P = f.spots(grass, .82, 13, r=R * .95); f.blades(P, 20, .5, 1.7, ('grass1', 'grass3', 'grass3'), 4, None, (.05, .6), -1.2, N.maximum(high(P), 0)); P = f.spots(grass // 4, .8, 13); f.blades(P, 19, .34, 2., ('straw',), 4, None, (.3, 1.1), -1.2, N.maximum(high(P), 0))
    P = near(sorrel, None, clump=.88, size=20); z = N.maximum(high(P), 0); a = N.repeat(f.r.uniform(0, 6.28, len(P)), 3) + N.tile(N.arange(3) * 2 * pi / 3, len(P)); h = N.repeat(z + f.r.uniform(2.5, 6.5, len(P)), 3); f.leaves(N.concatenate([N.repeat(P, 3, 0), h[:, None]], 1), N.stack([N.cos(a), N.sin(a), a * 0 - .1], 1), 2.5, 2.4, ('grass1', 'leaf2', 'grass1'), (.45, .9), .12)
    if seedlings: P = f.spots(seedlings, r=R * .8); f.sprigs(P, 24, ('leaf1', 'leaf2'), 46, 3., .3, .12, .08)
    f.done(); lift = len(parts)
    for _ in range(twigs): twig(R * .85, 240)
    for _ in range(cones): cone(*patch(R * .8))
    for _ in range(bark): barkbit(R * .8, .8, 200)
    for o in parts[lift:]: # each lies on what is under it
        c = N.array([v.co for v in o.data.vertices]) * 100; p = c[:, :2].mean(0)[None]; o.data.transform(Matrix.Translation((0, 0, max(0, float(high(p)[0])) / 100)))
pieces['FirCarpet1'] = lambda: fir(0, 3400, 900, 110, 3, 3, 2)
pieces['FirCarpet2'] = lambda: fir(1, 3000, 1250, 50, 4, 5, 3, 2)
pieces['FirCarpet3'] = lambda: fir(2, 3800, 620, 210, 2, 2, 1)

if __name__ == '__main__': run(('FirCarpet',))
