"""The beds a miner stands on: broad slabs of the living rock, cracked across, with the ore showing in the cracks and heaped in the open middle. One for each thing that is dug.
  python Art/blender/lodes.py [-- names]      after Tools/ground_surfaces.py; writes Art/genesis/found/GX_Lode<Item>.glb. Centimetres.
Its zero level is the ground. The rim breaks up into rubble and dust that run out over it; within 165 of the middle nothing stands higher than TOP (GenesisLodes.cpp: Seat), so that the skid of the miner (bigdrill.py) lies on it. The hole is the middle."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from island import *
import numpy as N
from scipy import ndimage as nd
pieces.clear()
WIDE, PIC, CUT, TOP = 760., 2048, 250, 15. # how wide, points of the shape, points of the mesh, the height of the seat
def ground(name, k): return N.asarray(Image.open(ROOT / f'Art/island/surfaces/{name}_{k}.jpg').convert('RGB'), 'f') / 255
def laid(a, x, y, cm, turn=0.): c, s_ = cos(turn), sin(turn); n = a.shape[0]; u, v = (x * c - y * s_) / cm * n, (x * s_ + y * c) / cm * n; return N.stack([nd.map_coordinates(a[..., k], [v % n, u % n], order=1, mode='wrap') for k in range(a.shape[2])], -1).astype('f')
def fog(x, y, cm, seed, beta=2.4): return (nd.map_coordinates(cloud(512, beta, seed=seed), [(y / cm * 128) % 512, (x / cm * 128) % 512], order=1, mode='wrap') - .5).astype('f')
def broken(x, y, cell, seed, share=1., low=.45, flat_=.0, tall=1., where=None): # lumps with flat faces lying side by side: how high each stands (parts of a cell), and a number of its own; only where they are asked for
    from concurrent.futures import ThreadPoolExecutor
    r = N.random.default_rng(seed); n = 96; J = r.random((2, n, n)).astype('f') * .8 + .1; size = r.uniform(low, 1, (n, n)).astype('f'); there = r.random((n, n)) < share; own = r.random((n, n)).astype('f'); P = r.normal(0, 1, (7, 2, n, n)).astype('f'); P /= N.linalg.norm(P, axis=1, keepdims=True); K = r.uniform(.38, .62, (7, n, n)).astype('f'); st = r.uniform(.5, 1.5, (7, n, n)).astype('f') / tall; tilt = r.normal(0, .22, (2, n, n)).astype('f')
    spots = N.flatnonzero(where) if where is not None else N.arange(x.size); X, Y = x.ravel()[spots] / cell, y.ravel()[spots] / cell; ci, cj = N.floor(X).astype(int), N.floor(Y).astype(int); best, who = N.zeros_like(X), N.zeros_like(X)
    def part(q):
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                g = (ci[q] + a) % n * n + (cj[q] + b) % n; m = N.flatnonzero(there.ravel()[g]); g = g[m]; t = q.start + m; dx, dy = X[t] - (ci[t] + a + J[0].ravel()[g]), Y[t] - (cj[t] + b + J[1].ravel()[g]); s = size.ravel()[g]; h = .46 * s * tall ** .5 + tilt[0].ravel()[g] * dx + tilt[1].ravel()[g] * dy
                for k in range(7): h = N.minimum(h, (K[k].ravel()[g] * s - (P[k, 0].ravel()[g] * dx + P[k, 1].ravel()[g] * dy)) / st[k].ravel()[g])
                u = h > best[t]; best[t[u]] = h[u]; who[t[u]] = own.ravel()[g[u]]
    with ThreadPoolExecutor(3) as pool: list(pool.map(part, [slice(a, min(a + 131072, len(X))) for a in range(0, len(X), 131072)]))
    full = [N.zeros(x.size, 'f') for _ in range(2)]; full[0][spots], full[1][spots] = best, who; return tuple(f.reshape(x.shape) for f in full)
def slabs(x, y, cell, seed, wander): # the great plates: how far inside its plate a point lies (cm), the plate's number, its lean
    x, y = x + wander * fog(x, y, 210, seed + 1) + wander * .35 * fog(x, y, 46, seed + 2), y + wander * fog(x, y, 210, seed + 3) + wander * .35 * fog(x, y, 46, seed + 4); r = N.random.default_rng(seed); m = int(WIDE / cell) + 3; P = N.array([((i + r.uniform(.12, .88)) * cell - m * cell / 2, (j + r.uniform(.12, .88)) * cell - m * cell / 2) for i in range(m) for j in range(m)], 'f'); P = P[N.hypot(*P.T) > cell * .42]
    from scipy.spatial import cKDTree
    q = N.stack([x.ravel(), y.ravel()], 1); d, i = cKDTree(P).query(q, k=2, workers=-1); a, b = P[i[:, 0]], P[i[:, 1]]; inside = ((b - a) * ((a + b) / 2 - q)).sum(1) / N.linalg.norm(b - a, axis=1); lean = r.normal(0, .035, (len(P), 2)); lift = r.uniform(-1, 1, len(P)); h = ((q - a) * lean[i[:, 0]]).sum(1); f = lambda v: v.reshape(x.shape).astype('f'); return f(inside), f(lift[i[:, 0]]), f(h)
rgb = lambda *c: N.array(c, 'f')
#            rock: picture, tone, how much of a tint | plates: cell, crack | lumps: cell, height | the two tones of the ore, a third in spots with its share | metal, rough | what stains the rock
ORE = dict(
    IronOre=dict(rock=('rock_ground_02', (.150, .118, .100)), cell=185, crack=11, lump=(25, 1.), a=(.21, .185, .185), b=(.150, .044, .022), c=(.36, .125, .038), spots=.30, metal=.62, rough=.40, stain=(.215, .060, .026), much=.66),
    CopperOre=dict(rock=('rock_ground_02', (.175, .165, .145)), cell=150, crack=12, lump=(24, 1.), a=(.050, .140, .078), b=(.120, .092, .066), c=(.62, .27, .11), spots=.11, metal=.6, rough=.55, stain=(.052, .140, .080), much=.62, reach=13., vein=.75, green=.16),
    Coal=dict(rock=('rock_ground_02', (.125, .115, .105)), cell=190, crack=15, lump=(27, .9), a=(.013, .013, .015), b=(.030, .029, .030), c=(.055, .055, .060), spots=.25, metal=0., rough=.27, stain=(.018, .017, .017), much=.72, seams=(46., .52)),
    Stone=dict(rock=('rocks_ground_09', (.150, .145, .134)), cell=160, crack=12, lump=(33, 1.1), a=(.215, .208, .192), b=(.140, .134, .122), c=(.30, .29, .265), spots=.3, metal=0., rough=.86, stain=(.22, .21, .19), much=.35),
    Quartz=dict(rock=('rock_ground_02', (.115, .098, .088)), cell=185, crack=12, lump=(17, 2.1), a=(.80, .79, .77), b=(.58, .56, .56), c=(.74, .58, .52), spots=.22, metal=0., rough=.13, stain=(.50, .47, .44), much=.30, reach=16., vein=.6),
    Titanium=dict(rock=('rock_ground_02', (.118, .088, .068)), cell=185, crack=12, lump=(22, 1.1), a=(.030, .031, .037), b=(.052, .041, .036), c=(.135, .135, .145), spots=.16, metal=.60, rough=.36, stain=(.040, .030, .025), much=.45, reach=20., veins=1., soft=3.6),
    Sulfur=dict(rock=('rocks_ground_09', (.200, .185, .160)), cell=170, crack=13, lump=(21, 1.), a=(.80, .60, .040), b=(.62, .40, .018), c=(.90, .80, .30), spots=.3, metal=0., rough=.55, stain=(.66, .50, .060), much=.75),
    Salt=dict(rock=('mud_cracked_dry_riverbed_002', (.52, .47, .42)), cell=135, crack=10, lump=(24, .95), a=(.84, .81, .78), b=(.72, .56, .50), c=(.92, .91, .90), spots=.35, metal=0., rough=.22, stain=(.82, .80, .77), much=.80),
    Sand=dict(rock=('coast_sand_03', (.40, .29, .17)), cell=125, crack=12, lump=(0, 0), a=(.52, .39, .23), b=(.40, .28, .155), c=(.62, .52, .37), spots=.3, metal=0., rough=.95, stain=(.50, .37, .22), much=.55),
    Clay=dict(rock=('mud_cracked_dry_riverbed_002', (.30, .135, .066)), cell=105, crack=9, lump=(26, .85), a=(.27, .098, .047), b=(.20, .070, .034), c=(.33, .155, .090), spots=.3, metal=0., rough=.42, stain=(.30, .125, .066), much=.45))
def make(item):
    o = ORE[item]; s0 = 100 + 17 * list(ORE).index(item); soil = item in ('Clay', 'Sand', 'Salt'); p = ((N.arange(PIC) + .5) / PIC * WIDE - WIDE / 2).astype('f'); X, Y = N.meshgrid(p, p); R = N.hypot(X, Y); A = N.arctan2(Y, X)
    # the plates: thick in the middle ring, thinner outward, some sunk, the last ones lost in the ground
    edge = N.clip(312 + 34 * N.sin(2 * A + s0) + 22 * N.sin(3 * A + 2 * s0) + 170 * fog(X, Y, 230, s0 + 5) + 60 * fog(X, Y, 70, s0 + 4), 235, 306); inn, lift, lean = slabs(X, Y, o['cell'], s0, 52. if not soil else 30.); near = 1 - ramp(R, 60, 210); gap = o['crack'] * (.55 + 1.5 * near + 1.6 * N.clip(fog(X, Y, 180, s0 + 6), -.3, .5)); inside = inn - gap * .5 - 3 * fog(X, Y, 14, s0 + 7)
    hole = R - 62 - 34 * fog(X, Y, 90, s0 + 8) - 12 * N.sin(3 * A + s0); inside = N.minimum(inside, hole); plate = ramp(inside, 0, 2.6 if not soil else 5); round_ = 1 - N.exp(-N.clip(inside, 0, None) / (7. if not soil else 9.))
    rock = laid(ground(o['rock'][0], 'arh'), X, Y, 210. if not soil else 150., .7)[..., 2]; rock -= nd.gaussian_filter(rock, 40); chips, _ = broken(X, Y, 58, s0 + 9, 1., .5); steps = N.round((fog(X, Y, 120, s0 + 11) + .25 * chips) * 5) / 5
    # little cracks across the plates
    v = N.abs(fog(X, Y, 105, s0 + 12, 2.0)); w = N.abs(fog(X, Y, 60, s0 + 13, 2.0)); hair = N.maximum((1 - ramp(v, .0, .016)) * ramp(fog(X, Y, 200, s0 + 14), -.12, .08), .7 * (1 - ramp(w, .0, .016)) * ramp(fog(X, Y, 160, s0 + 15), .0, .15))
    outer = ramp(R, 175, 300); top = TOP - 3.4 + lift * (1.6 + 5 * outer) + lean * (.35 + 1.5 * outer) + (1.6 + 4 * outer) * steps + (3.4 if not soil else 2.) * rock + 5. * outer * chips - 3. * hair; top = N.where(R < 205, N.minimum(top, TOP), top)
    # what fills the cracks and the middle
    cell, tall = o['lump']; bed = -3 + 6 * fog(X, Y, 90, s0 + 20) + 3 * near
    if cell:
        t = 1.7 if item == 'Quartz' else 1.; open_ = plate < 1; h1, n1 = broken(X, Y, cell, s0 + 21, .9, .45, tall=t, where=open_); h2, n2 = broken(X + 9, Y - 5, cell * .48, s0 + 22, .95, .5, tall=t, where=open_); h3, n3 = broken(X - 3, Y + 7, cell * .22, s0 + 23, 1., .5, where=open_); L = N.stack([h1 * cell * tall * 1.15, h2 * cell * .48 * tall * 1.35 + 1.2, h3 * cell * .22 + .4]); k = L.argmax(0); lumps = N.take_along_axis(L, k[None], 0)[0]; own = N.choose(k, (n1, n2, n3)); fill = bed + lumps
        # and a few that were thrown out onto the plates
        q = ramp(fog(X, Y, 150, s0 + 26), -.10, .10) * (1 - ramp(R, 250, 320)); out1, on1 = broken(X + 31, Y + 17, cell * .8, s0 + 24, .13 if 'veins' not in o else 0, .35, tall=t, where=q > 0); out2, on2 = broken(X - 11, Y + 3, cell * .34, s0 + 25, .16, .5, tall=t, where=q > 0); out = N.maximum(out1 * cell * .8, out2 * cell * .34) * q; own_out = N.where(out1 * cell * .8 > out2 * cell * .34, on1, on2)
    else: rip = N.sin((X * .8 + Y * .6 + 40 * fog(X, Y, 90, s0 + 27)) / 2.6); fill = bed + 6 + 5 * near + .5 * rip + 5 * fog(X, Y, 60, s0 + 28); out = N.zeros_like(X); own = fog(X, Y, 8, s0 + 29) + .5; own_out = own
    H = N.where(plate > 0, fill * 0 + (N.minimum(fill, top - 2)) * (1 - plate) + (top - (6. if not soil else 5.) * (1 - round_)) * plate, fill); H = N.where((R < 200) & (H > TOP), TOP - .2 * (TOP - bed * 0) * 0, H); thrown = (out > .8) & (plate > .5) & ((R > 185) | (out < 2.5)); H = N.where(thrown, H + out, H)
    if 'veins' in o: # thin sharp lines of the ore along the edges of the plates and the little cracks, with grains of it standing out
        more = N.abs(fog(X, Y, 82, s0 + 55, 2.0)); wide_ = 1 + 1.3 * N.clip(fog(X, Y, 55, s0 + 54) + .1, -.35, .6); vein = N.maximum(1 - ramp(inside, 3.2 * wide_, 3.2 * wide_ + .9), 1 - ramp(N.minimum(N.minimum(v, w), more) + .004 * fog(X, Y, 7, s0 + 57), .013 * wide_, .013 * wide_ + .005)) * plate
        near_ = nd.gaussian_filter(vein, 7) * plate; grain, _ = broken(X, Y, 5.5, s0 + 58, .5, .4, where=near_ > .10); grain = grain * ramp(near_, .10, .30); H = H + grain * 5.5 * .45
    ore = N.where(thrown, 1., 1 - plate).astype('f'); own = N.where(thrown, own_out, own); far = ramp(R - edge + 34 * lift + 70 * fog(X, Y, 44, s0 + 30) + 14 * steps, -34, 16); rag = ramp(far + .5 * fog(X, Y, 30, s0 + 41), .12, .62)
    run_ = R - edge; dust = 3.4 - 6.5 * ramp(run_, -40, 66) + 9 * fog(X, Y, 62, s0 + 42) + 4 * fog(X, Y, 17, s0 + 43) - 22 * ramp(run_ + 50 * fog(X, Y, 50, s0 + 44), 48, 80); b_ = 21. if not soil else 15.; thin = ramp(run_, -70, -20) * (1 - ramp(run_, 30, 74)); r1, w1 = broken(X + 57, Y - 23, b_, s0 + 45, .34, .3, where=thin > 0); r2, w2 = broken(X - 41, Y + 19, b_ * .42, s0 + 46, .5, .35, where=thin > 0); r3, _ = broken(X + 5, Y + 61, b_ * .2, s0 + 47, .55, .4, where=thin > 0); rub = N.maximum(N.maximum(r1 * b_ * ramp(thin + .8 * fog(X, Y, 80, s0 + 48), .35, .6), r2 * b_ * .5 * ramp(thin, .1, .4)), r3 * b_ * .24 * ramp(thin, .05, .3)); low_edge = dust + rub
    H = N.maximum(H * (1 - far) - 24 * far, low_edge * ramp(run_, -90, -50) - 24 * (1 - ramp(run_, -90, -50))).astype('f'); H = N.where(R < 178, N.minimum(H, TOP), N.where(R > 372, N.minimum(H, -4), H)).astype('f'); stone = ((rub > 1.) & (H <= low_edge + .01)).astype('f'); rag = rag * (1 - .85 * stone); ore = ore * (1 - stone * (N.where(r1 * b_ > r2 * b_ * .5, w1, w2) > .3)); own = N.where(stone > 0, w1, own)
    # ---- colours, on twice as many points
    B = lambda a: nd.zoom(a, 2, order=1).astype('f'); big_ = PIC * 2; p2 = ((N.arange(big_) + .5) / big_ * WIDE - WIDE / 2).astype('f'); X2, Y2 = N.meshgrid(p2, p2); c = laid(ground(o['rock'][0], 'c'), X2, Y2, 210. if not soil else 150., .7) ** 2.2; lum = c.mean(-1, keepdims=True); c = c * .55 + lum * .45; c = c / c.reshape(-1, 3).mean(0) * rgb(*o['rock'][1])
    c = c * (.80 + .40 * B(cloud(PIC, 1.6, seed=s0 + 31)))[..., None] * (1 + .16 * B(lift))[..., None]
    lie = B(N.clip(1.15 - N.clip(inside, 0, 200) / o.get('reach', 42.) + 1.5 * fog(X, Y, 70, s0 + 32), 0, 1) * (.35 + .65 * ramp(fog(X, Y, 26, s0 + 33), -.16, .14)) * (1 - .55 * ramp(R, 200, 330))); g1, g2 = (B(cloud(PIC, b, seed=s0 + 34 + i)) for i, b in enumerate((1.25, 1.0))); lie = N.clip(lie * (.55 + .9 * g1), 0, 1) * o['much']; lie = N.maximum(lie, o.get('vein', 0) * B((1 - ramp(v, .008, .034)) * ramp(fog(X, Y, 200, s0 + 14), -.16, .06) * (1 - ramp(R, 220, 320))) * (.4 + .6 * g1)); c = c * (1 - lie[..., None]) + rgb(*o['stain']) * (.70 + .6 * g2)[..., None] * lie[..., None]
    own2 = nd.zoom(own, 2, order=0).astype('f'); mix_ = ramp(own2 * .75 + (g1 - .5) * .9, .22 + o.get('green', 0), .58 + o.get('green', 0))[..., None]; e = rgb(*o['a']) * mix_ + rgb(*o['b']) * (1 - mix_); spot = (ramp(g2 * .55 + .45 * ((own2 * 7.3) % 1), 1 - o['spots'] - .09, 1 - o['spots'] + .03) * .85)[..., None]; e = e * (1 - spot) + rgb(*o['c']) * spot; e = e * (.72 + .56 * g2)[..., None]
    if item == 'CopperOre': glint = spot[..., 0]
    else: glint = mix_[..., 0] if o['metal'] else spot[..., 0] * 0
    O = B(ore); O = ramp(O, .35, .65)
    if 'seams' in o: # the ore runs through the plates in bands too, out to the edge: the machine hides the middle
        apart, share = o['seams']; run = (X * .42 + Y * .91 + 95 * fog(X, Y, 260, s0 + 50) + 26 * fog(X, Y, 60, s0 + 51) + 16 * lift) / apart; band = N.abs((run % 1) - .5) * 2 + 1.1 * fog(X, Y, 34, s0 + 52) + .5 * fog(X, Y, 9, s0 + 53); O = N.maximum(O, B(1 - ramp(band, share - .06, share + .06)) * (.86 + .14 * g1))
    if 'veins' in o: O = N.maximum(O, B(N.maximum(vein, grain > .12))); loose = B(thrown * 1.); glint = glint * (1 - .9 * loose); g2 = g2 + .9 * loose # a loose piece with one flat face would flash like a mirror
    low = nd.gaussian_filter(H, 7) - H; low2 = nd.gaussian_filter(H, 24) - H; ao = N.clip(1 - .055 * N.clip(low, 0, None) - .030 * N.clip(low2, 0, None), .22, 1); ridge = N.clip(-low, 0, 4) / 4; dirt = B(N.clip(low, 0, 5) / 5) * (.5 + .5 * g1) * (.55 if item != 'Quartz' else .3)
    col = c * (1 - O[..., None]) + e * O[..., None]; col = col * (1 - dirt[..., None]) + rgb(.045, .036, .028) * dirt[..., None]; col *= (B(ao) ** .7)[..., None]; col *= (1 + .35 * B(ridge))[..., None]; hz = B(hair * plate); col *= (1 - .62 * hz)[..., None]
    earth = laid(ground('brown_mud_03' if item != 'Sand' else 'coast_sand_03', 'c'), X2, Y2, 120., .2) ** 2.2; earth = earth / earth.reshape(-1, 3).mean(0) * rgb(*((.098, .076, .054) if item != 'Sand' else (.40, .29, .17))); E = B(rag)[..., None]; col = col * (1 - E) + earth * E; O = O * (1 - E[..., 0])
    small = laid(ground(o['rock'][0], 'arh'), X2, Y2, 210. if not soil else 150., .7)[..., 2]; fine = B(H) + (1 - O) * 1.5 * small + O * (.55 if o['rough'] > .3 else .18) * g2; step = WIDE / big_; fine = fine - B(nd.gaussian_filter(H, 5)); gy, gx = N.gradient(fine, step); q = N.dstack([-gx * .75, -gy * .75, N.ones_like(gx)]); q /= N.linalg.norm(q, axis=2, keepdims=True); up = lambda a: a[::-1]
    half = lambda a: a[::2, ::2]; rough = N.clip((.80 + .16 * g1) * (1 - O) + O * (o['rough'] + .26 * (g2 - .5) + (.25 if o['metal'] else 0.) * (1 - glint)), .06, 1); rough = rough * (1 - .6 * dirt) + .9 * .6 * dirt; arm = N.dstack([ao, half(rough), half(N.clip(O * glint * o['metal'] * 1.25 * (1 - dirt), 0, 1))]); low_ = item.lower()
    m = surface('Lode' + item, picture(save(up(N.clip(col, 0, 1) ** (1 / 2.2)), f'lode_{low_}_c.jpg', 90)), picture(save(up(q * .5 + .5), f'lode_{low_}_n.jpg', 90), data=True), picture(save(up(arm), f'lode_{low_}_arm.jpg', 90), data=True)); t = m.node_tree; s = next(n for n in t.nodes if n.type == 'SEPARATE_COLOR'); t.links.new(s.outputs['Blue'], t.nodes['Principled BSDF'].inputs['Metallic'])
    n = CUT; g = N.linspace(-WIDE / 2 + 2, WIDE / 2 - 2, n); gx, gy = N.meshgrid(g, g); z = nd.map_coordinates(nd.gaussian_filter(H, o.get('soft', 1.1)), [(gy + WIDE / 2) / WIDE * PIC - .5, (gx + WIDE / 2) / WIDE * PIC - .5], order=1); i, j = N.mgrid[:n - 1, :n - 1]; k = (i * n + j).ravel(); F = N.stack([k, k + 1, k + n + 1, k + n], 1); F = F[(z.ravel()[F] > -22.5).any(1)]; V = N.stack([gx.ravel(), gy.ravel(), z.ravel()], 1); used = N.unique(F); new = N.zeros(len(V), int); new[used] = N.arange(len(used)); V, F = V[used], new[F]; U = V[:, :2] / WIDE + .5
    me = mesh('bed', V.tolist(), F.tolist(), m, [tuple(U[a]) for f in F for a in f]); parts.append(me); r_ = N.hypot(V[:, 0], V[:, 1]); print(f'WW bed {item}: {2 * len(F)} triangles, seat {V[r_ < 165][:, 2].max():.1f} at the highest, elsewhere {V[:, 2].max():.1f}, reach {r_[V[:, 2] > 0].max():.0f}', flush=True)
for it in ORE: piece('Lode' + it)(lambda it=it: make(it))
if __name__ == '__main__': run(('Lode',))
