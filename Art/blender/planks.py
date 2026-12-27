"""One picture for every board, beam and shingle of the timber pieces: twenty planks lie across it, each four metres long and in one length, taken from seven photographs of old wood (Poly Haven, CC0).
  python Art/blender/planks.py      after Tools/fetch_polyhaven.py; writes Art/polyhaven/made/planks_{c,n,arm}.jpg. Art/blender/house.py calls it by itself.
The photographs show a metre or two of a wall. A plank here is laid together from pieces of planks of one and the same photograph; where two of them meet they run into each other over a hand's breadth or two, dark
grain first, so that no joint and no change of tone is seen across a board. Rows 0-10 boards, 11-14 beams, 15-17 shingles, 18 a shingle under a thin green film, 19 moss, for the cushions that grow over the shingles. The picture closes on itself along the grain."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d as run, gaussian_filter as soft
SRC = Path(__file__).resolve().parents[2] / 'Art/polyhaven'; MADE = SRC / 'made'
N, ROWS = 2048, 20
LONG = 400.                                      # centimetres of board along the picture
BOARDS, BEAMS, SHAKES = (0, 11), (11, 15), (15, 20)
# photograph: (does its grain stand upright?, how wide it is in cm, where its planks part, in 1024ths)
SCANS = dict(old_planks_02=(1, 200, (21, 167, 320, 467, 611, 757, 899)), dark_wooden_planks=(0, 200, (57, 164, 275, 389, 511, 628, 742, 852)), wood_planks=(0, 150, (139, 256, 380, 484, 589, 713, 817, 922)),
    wood_planks_grey=(1, 150, (204, 408, 614, 819, 1022)), brown_planks_09=(0, 100, (63, 217, 348, 492, 655, 810, 942)), brown_planks_03=(1, 100, (126, 247, 358, 469, 573, 678, 793, 904)), wooden_planks=(0, 200, (75, 144, 214, 282, 352, 421, 492, 544, 614, 683, 753, 816, 890, 955)))
GREY, SILVER, TAN, BROWN, UMBER = (.345, .309, .266), (.372, .342, .302), (.362, .307, .246), (.322, .272, .216), (.285, .242, .196)      # as the picture holds them, not linear
HOUSE = np.array((.345, .304, .254)) / .301           # the hue one house has as a whole: every tone goes half of the way to it and keeps its own lightness
def of_house(t, k=.5): t = np.array(t); l = t.mean(); return tuple(l * ((1 - k) * t / l + k * HOUSE))
GREY, SILVER, TAN, BROWN, UMBER = map(of_house, (GREY, SILVER, TAN, BROWN, UMBER)); ROOF, ROOF2, ROOF3 = (.352, .334, .308), (.338, .322, .298), (.345, .325, .294)     # a roof has weathered as a whole
OLD, SAW, FIR, ASH, OAK, TAR, PINE = SCANS
PLAN = [(OLD, GREY), (SAW, TAN), (TAR, GREY), (OLD, BROWN), (OAK, SILVER), (SAW, UMBER), (TAR, TAN), (ASH, SILVER), (OLD, TAN), (OAK, BROWN), (OAK, GREY),      # FIR and PINE are not used: their photographs are softer than the others, and beside those a board of them looks out of focus
    (OLD, BROWN), (SAW, BROWN), (TAR, UMBER), (OLD, UMBER),
    (TAR, ROOF), (ASH, ROOF2), (OLD, ROOF3), (TAR, ROOF2), (ASH, ROOF3)]
def load(name):
    up = SCANS[name][0]; f = lambda k: np.asarray(Image.open(SRC / name / f'{name}_{k}.jpg').convert('RGB').resize((1024, 1024), Image.LANCZOS), 'f') / 255
    c, n, a = f('Diffuse'), f('nor_gl') * 2 - 1, f('arm')
    if up: c, n, a = (np.rot90(q) for q in (c, n, a)); n = np.dstack([-n[..., 1], n[..., 0], n[..., 2]])       # the grain lies; what leaned right leans up
    return c, n, a
def scaled(q, w, h): return np.dstack([np.asarray(Image.fromarray(q[..., i].astype('f')).resize((w, h), Image.LANCZOS)) for i in range(q.shape[2])])
def plank(name, tone, r, had):
    """One row of the picture: colour, slope and roughness, N long"""
    up, wide, cuts = SCANS[name]
    if name not in had: had[name] = load(name)
    c, n, a = had[name]
    cuts = [1024 - q for q in cuts][::-1] if up else list(cuts); h = N // ROWS + 1; out = np.zeros((h, N, 9), 'f'); done = np.zeros(N, bool); px = N / LONG; full = int(wide * px); lap = int(min(46, wide * (.12 if name == FIR else .3)) * px); x, first = 0, None
    order = list(r.permutation(len(cuts) - 1)); k = 0
    while x < N:
        i = order[k % len(order)]; k += 1; t, b = cuts[i] + 9, cuts[i + 1] - 9; part = np.dstack([c[t:b], n[t:b], a[t:b]]); size = full
        if name == FIR: at = (28, 540)[k % 2]; part = part[:, at:at + 456]; size = full * 456 // 1024      # these planks meet end to end in the middle and at the edge of the picture
        elif k % 2: part = np.roll(part, int(r.integers(1024)), 1)
        if r.random() < .5: part = part[:, ::-1]; part = part * np.array([1, 1, 1, -1, 1, 1, 1, 1, 1], 'f')
        if r.random() < .5: part = part[::-1]; part = part * np.array([1, 1, 1, 1, -1, 1, 1, 1, 1], 'f')
        part = scaled(part, size, h); L = part[..., :3].mean(2); low = np.stack([run(run(part[..., j], full * .10, 1, mode='wrap'), h * .45, 0, mode='nearest') for j in range(3)], -1); part[..., :3] = part[..., :3] / np.maximum(low, .02) * (1 + .55 * (low.mean(2) / low.mean() - 1))[..., None]      # its light and dark patches at half strength, its colour even: the next piece goes on from there
        at = np.arange(x, x + size); on = at[(at < N + lap)] ; part = part[:, :len(on)]
        w = np.ones((h, len(on)), 'f')
        if x: # the darker grain of either wins inside the lap: no soft haze where they meet
            g = np.clip(np.arange(len(on)) / lap, 0, 1)[None]; seam = soft(r.standard_normal((h, len(on))).astype('f'), (1.2, 30)); seam = seam / seam.std() * .16; w = np.clip((g + seam * (g > 0) * (g < 1) - .5) / .34 + .5, 0, 1)
        i_ = on % N; new = on >= N
        if new.any(): # the end runs into the beginning
            g = np.clip((on - N) / lap, 0, 1)[None]; w = np.where(new[None], w * (1 - np.clip((g - .5) / .5 + .5, 0, 1)), w)
        out[:, i_] = out[:, i_] * (1 - w[..., None]) + part * w[..., None]; x += size - lap
    C = out[..., :3]; C /= C.mean((0, 1)); own = C.mean(2, keepdims=True); C = own + (C - own) * .35; C = np.clip(C, 0, 2.2) ** .92
    own = C.mean(2); C = C * ((soft(own, (12, 16), mode=('nearest', 'wrap')) / own.mean()) ** -.75)[..., None]; own = C.mean(2); fine = own - soft(own, 2.2, mode=('nearest', 'wrap')); C = C + (fine * (np.clip(.062 / fine.std(), .85, 1.8) - 1))[..., None]      # clouds at a quarter of their strength, and all rows about equally sharp
    for j, k in ((3, .4), (4, .4), (7, .5)): q = out[..., j]; low = soft(q, (10, 14), mode=('nearest', 'wrap')); out[..., j] = q - (low - low.mean()) * (1 - k)      # nor do they come back as stains in the light
    wave = np.zeros(N); f = np.arange(N) / N * 2 * np.pi
    for j in (1, 2, 3, 5): wave += r.normal(0, .035) * np.sin(j * f + r.uniform(0, 7))
    C = C * np.array(tone, 'f') * 1.12 * (1 + wave)[None, :, None]; return np.dstack([C, out[..., 3:]])
def make():
    r = np.random.default_rng(20); had = {}; edge = np.linspace(0, N, ROWS + 1).round().astype(int); P = np.zeros((N, N, 9), 'f')
    for k, (name, tone) in enumerate(PLAN): q = plank(name, tone, r, had); P[edge[k]:edge[k + 1]] = q[:edge[k + 1] - edge[k]]
    m = lambda k: np.asarray(Image.open(SRC / 'Moss002' / f'Moss002_1K-JPG_{k}.jpg').convert('RGB').resize((N, N), Image.LANCZOS), 'f') / 255
    t = edge[18]; h = N - t; cl = soft(r.standard_normal((h, N)).astype('f'), (13, 16), mode='wrap'); cl /= cl.std(); fine = soft(r.standard_normal((h, N)).astype('f'), 2.2, mode='wrap'); fine /= fine.std(); dark = P[t:, :, :3].mean(2); dark = (dark / soft(dark, 20)) - 1
    film = (np.arange(h) < edge[19] - t)[:, None]; w = np.where(film, 0, np.clip((cl + .45 * fine - dark * .6 + 3.2) / .5, 0, 1))[..., None]; thin = (film * np.clip((cl + .25 * fine - dark + .8) / 2.6, 0, .62))[..., None]; own = P[t:, :, :3].mean(2, keepdims=True); P[t:, :, :3] = P[t:, :, :3] * (1 - thin) + own * np.array([.74, .74, .42], 'f') * thin; g = m('Color')[t:]; g = (g * .4 + g.mean(2, keepdims=True) * .6) * np.array([1.02, .90, .60], 'f') * .95; P[t:, :, :3] = P[t:, :, :3] * (1 - w) + g * w; P[t:, :, 7:8] = np.maximum(P[t:, :, 7:8], w * .95); b = m('NormalGL')[t:] * 2 - 1; P[t:, :, 3:6] = P[t:, :, 3:6] * (1 - w) + b * w
    n = P[..., 3:6]; n = n * np.array([1.25, 1.25, 1], 'f'); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-4); A = P[..., 6:9]; A[..., 1] = np.clip(A[..., 1] * .5 + .46, .62, 1); A[..., 2] = 0
    MADE.mkdir(exist_ok=True)
    for q, k, s in ((P[..., :3], 'c', N), (n * .5 + .5, 'n', N), (A, 'arm', N // 2)): Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype('uint8')).resize((s, s), Image.LANCZOS).save(MADE / f'planks_{k}.jpg', quality=94)
def pictures():
    p = [MADE / f'planks_{k}.jpg' for k in ('c', 'n', 'arm')]
    if not all(q.exists() for q in p) or '--anew' in sys.argv: make()
    return p
if __name__ == '__main__': make()
