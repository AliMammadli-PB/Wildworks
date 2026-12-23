"""The clay deposit: a low bank whose crust has dried and cracked, cut open by a spade; crumbs and clods lie at its foot. Its rim goes under the ground.
  python Art/blender/clay.py      after Tools/ground_surfaces.py; writes Art/genesis/found/GX_OutcropClay.glb. The cut side looks to +X. Centimetres."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from island import *
import numpy as N
from scipy import ndimage as nd
pieces.clear()
WIDE, PIC = 330., 2048
def ground(name, k): return N.asarray(Image.open(ROOT / f'Art/island/surfaces/{name}_{k}.jpg').convert('RGB'), 'f') / 255
def laid(a, x, y, cm, turn=0.): c, s_ = cos(turn), sin(turn); n = a.shape[0]; u, v = (x * c - y * s_) / cm * n, (x * s_ + y * c) / cm * n; return N.stack([nd.map_coordinates(a[..., k], [v % n, u % n], order=1, mode='wrap') for k in range(a.shape[2])], -1)
def stones(x, y, cell, seed, share, small=.35): # a field of single lumps, each with its own height: 0 between them
    r = N.random.default_rng(seed); n = 64; jx, jy, size, there = r.random((n, n)), r.random((n, n)), r.uniform(small, 1, (n, n)), r.random((n, n)) < share; ci, cj = N.floor(x / cell).astype(int), N.floor(y / cell).astype(int); best = N.zeros_like(x)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1): i, j = (ci + a) % n, (cj + b) % n; d = N.hypot(x - (ci + a + jx[i, j]) * cell, y - (cj + b + jy[i, j]) * cell) / (cell * .62 * size[i, j]); best = N.maximum(best, N.sqrt(N.clip(1 - d * d, 0, 1)) * size[i, j] * there[i, j])
    return best
def shape_(x, y): # height, and what lies there: crust, cut face, loose earth
    f = lambda cm, seed: nd.map_coordinates(cloud(512, 2.7, seed=seed), [(y / cm * 512) % 512, (x / cm * 512) % 512], order=1, mode='wrap') - .5
    a = N.arctan2(y, x); r = N.hypot(x + 8, y * .95) / (118 + 26 * N.sin(a * 2 + 1) + 15 * N.sin(a * 3 + .4) + 30 * f(300, 3)); dome = 78 * (1 - ramp(r, .12, 1.05)) * (1 + .35 * f(170, 4))
    crack = laid(ground('mud_cracked_dry_riverbed_002', 'arh'), x, y, 130., .4)[..., 2]; edge = 26 + 24 * N.sin(y / 34 + 1.2) + 34 * f(140, 5) + 5 * f(24, 6); cut = ramp(x - edge, 0, 30) * ramp(105 - N.abs(y + 6), 0, 26) # the face runs crooked
    bite = N.round((y + 14 * f(80, 7)) / 21) * 7.3 % 11; floor_ = 5 + 4 * f(60, 8) + 17 * ramp(74 - x + bite, 0, 34) * ramp(x - edge, 3, 9); step = N.minimum(dome, floor_ + 0 * x)
    h = dome * (1 - cut) + step * cut; face = N.clip(ramp(x - edge, -2, 8) * (1 - ramp(x - edge, 27, 44)) * ramp(105 - N.abs(y + 6), 0, 26), 0, 1) * ramp(dome, 12, 24)
    loose = N.clip(ramp(x - edge, 20, 40) * ramp(145 - N.hypot(x - 45, y), 0, 45) + .8 * ramp(r, .72, .95) * ramp(f(70, 9), -.12, .12), 0, 1); crust = N.clip(1 - face - loose, 0, 1)
    h += crust * ((crack - .7) * 2.4 + 2 * f(40, 10)) + face * (4 * f(26, 11) + 1.5 * f(9, 12)) + loose * (6 * stones(x, y, 15, 1, .4) + 3 * stones(x + 7, y + 3, 7.5, 2, .5) + 1.0 * stones(x, y, 3.1, 3, .6) + 12 * stones(x + 4, y - 9, 30, 4, .2, .6))
    rim = N.maximum(N.abs(x), N.abs(y)) / (WIDE / 2); far = ramp(N.maximum(r * .82, rim), .82, 1.); return h * (1 - far) - 26 * far - 1.5, crust, face, loose
@piece('OutcropClay')
def _():
    n = 230; t = N.linspace(-WIDE / 2, WIDE / 2, n); x, y = N.meshgrid(t, t); h = nd.gaussian_filter(shape_(x, y)[0], .8); i, j = N.mgrid[:n - 1, :n - 1]; k = (i * n + j).ravel(); F = N.stack([k, k + 1, k + n + 1, k + n], 1); keep_ = (h.ravel()[F] > -24).any(1); F = F[keep_]
    p = (N.arange(PIC) + .5) / PIC * WIDE - WIDE / 2; X, Y = N.meshgrid(p, p); H, crust, face, loose = shape_(X, Y); c1 = laid(ground('mud_cracked_dry_riverbed_002', 'c'), X, Y, 130., .4) ** 2.2; c2 = laid(ground('brown_mud_03', 'c'), X, Y, 95., 1.1) ** 2.2; even = lambda c, to: c / c.reshape(-1, 3).mean(0) * N.array(to)
    beds = N.sin((H + 9 * (cloud(PIC, 1.8, seed=21) - .5)) / 3.1) * .5 + .5; dry, red, grey = even(c1, (.33, .150, .075)), even(c2, (.24, .10, .048)), even(c2, (.27, .16, .10)); inner = red + (grey - red) * (ramp(beds, .5, .95) * .6)[..., None]; damp = face * ramp(cloud(PIC, 1.7, (2, 1), 22), .45, .7)
    col = dry * crust[..., None] + inner * face[..., None] + (red * .55 + dry * .45) * loose[..., None]; col /= N.maximum(crust + face + loose, .01)[..., None]; col *= (1 - .42 * damp - .0 * loose)[..., None]; low = nd.gaussian_filter(H, 9) - H; col *= N.clip(1 - .05 * low, .5, 1.12)[..., None]; col *= (.86 + .28 * cloud(PIC, 1.6, seed=23))[..., None]
    fine = H + (cloud(PIC, 1.3, seed=24) - .5) * .9; s_ = WIDE / PIC; gy, gx = N.gradient(nd.gaussian_filter(fine, 1.) - nd.gaussian_filter(H, 7), s_); q = N.dstack([-gx * .55, -gy * .55, N.ones_like(H)]); q /= N.linalg.norm(q, axis=2, keepdims=True); up = lambda a: a[::-1] # rows go up in a mesh, down in a picture
    arm = N.dstack([N.clip(1 - .08 * low, .4, 1), .90 - .34 * damp, 0 * H]); m = surface('OutcropClay', picture(save(up(N.clip(col, 0, 1) ** (1 / 2.2)), 'outcrop_clay_c.jpg')), picture(save(up(q * .5 + .5), 'outcrop_clay_n.jpg'), data=True), picture(save(up(arm), 'outcrop_clay_arm.jpg'), data=True))
    V = N.stack([x.ravel(), y.ravel(), h.ravel()], 1); me = mesh('clay', V.tolist(), F.tolist(), m, [(V[a][0] / WIDE + .5, V[a][1] / WIDE + .5) for f in F for a in f]); parts.append(me)
if __name__ == '__main__': run()
