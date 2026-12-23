"""What machines leave on the ground they stand on: oil, ash, sawdust, water with rust in it. Pictures of 1024 for a decal of 2.6 x 2.6 m under each, with the machine in the middle.
  python3 Art/blender/stains.py        writes Art/genesis/works/Stain_<Name>.png (colour, and how much of it covers the ground); Tools/works_import.py makes a surface of each. All drawn here."""
import numpy as np
from pathlib import Path
from PIL import Image
N = 1024; OUT = Path(__file__).resolve().parents[1] / 'genesis/works'; y, x = (np.mgrid[0:N, 0:N].astype('f') / (N - 1) - .5) * 260   # centimetres from the middle
def fog(size, a=1.5, seed=0, stretch=1.): # clouds of about this many centimetres, 0 to 1
    r = np.random.default_rng(seed); fy, fx = np.fft.fftfreq(N)[:, None] * 260 / (260 / N), np.fft.rfftfreq(N)[None] * N * stretch; f = np.hypot(fx, fy) + 260 / size; q = np.fft.irfft2(np.fft.rfft2(r.standard_normal((N, N))) / f ** a, (N, N)); return np.clip((q - q.mean()) / q.std() * .2 + .5, 0, 1).astype('f')
def step(v, a, b): t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def pool(px, py, r, seed, soft=.16): # a puddle with a torn rim, longer one way
    t = seed * 1.7; u, v = (x - px) * np.cos(t) + (y - py) * np.sin(t), (y - py) * np.cos(t) - (x - px) * np.sin(t); q = np.hypot(u / 1.35, v * 1.25) / r + (fog(r * 1.2, 1.7, seed) - .5) * 1.1; return 1 - step(q, 1 - soft, 1 + soft)
def drops(n, near, seed, big=2.6): # spatter: many small, few large, thinner further out
    r = np.random.default_rng(seed); a = np.zeros((N, N), 'f')
    for _ in range(n):
        t, d, s = r.uniform(0, 2 * np.pi), near + r.exponential(17), min(big, .35 + r.exponential(.55)); cx, cy = d * np.cos(t), d * np.sin(t)
        if max(abs(cx), abs(cy)) > 122: continue
        i, j, k = int((cy / 260 + .5) * N), int((cx / 260 + .5) * N), int(s * 6) + 3; q = np.s_[max(i - k, 0):i + k, max(j - k, 0):j + k]; a[q] = np.maximum(a[q], 1 - step(np.hypot((x[q] - cx) * r.uniform(.7, 1), y[q] - cy) / s, .75, 1.05))
    return a
square = np.maximum(np.maximum(np.abs(x), np.abs(y)) - 52, 0) + .25 * np.hypot(np.maximum(np.abs(x) - 52, 0), np.maximum(np.abs(y) - 52, 0)); torn = fog(60, 1.6, 1); fine = fog(6, 1.1, 2); grain = fog(1.2, .7, 3)
foot = (1 - step(square + (torn - .5) * 95, 24, 74)) * (.45 + .55 * step(fog(24, 1.4, 4), .28, .56)) * (.6 + .4 * fine)   # what boots and rain spread round everything
fade = 1 - step(np.maximum(np.abs(x), np.abs(y)) + (fine - .5) * 14, 100, 124)
def save(name, layers): # layers from below: (colour, cover)
    c, a = np.zeros((N, N, 3), 'f'), np.zeros((N, N, 1), 'f')
    for col, al in layers: al = np.clip(al * fade, 0, 1)[..., None]; col = np.asarray(col, 'f') * (.8 + .4 * grain[..., None]); c = col * al + c * (1 - al); a = al + a * (1 - al)
    c = np.where(a > 1e-3, c / np.maximum(a, 1e-3), np.asarray(layers[0][0], 'f')); c = np.clip(c, 0, 1) ** (1 / 2.2); Image.fromarray((np.dstack([c, a]) * 255 + .5).astype('u1'), 'RGBA').save(OUT / f'Stain_{name}.png'); print(name, 'covers', round(float(a.mean()), 2))
mud, oil, old = (.060, .046, .032), (.009, .007, .006), (.024, .019, .014)
wide = lambda p, k: np.clip(sum(pool(*q[:2], q[2] * 1.5, q[3] + 50, .5) for q in p), 0, 1) * k   # what has soaked in round a puddle
P = [(74, 22, 17, 11), (-70, -44, 21, 12), (18, -80, 13, 13), (-30, 78, 15, 14), (82, -52, 8, 15)]
save('Oil', [(mud, foot * .85), (old, wide(P, .62) * (.6 + .4 * fine)), (oil, np.clip(sum(pool(*q) for q in P), 0, 1) * (.55 + .42 * step(fog(11, 1.4, 6), .30, .56))), (oil, drops(210, 62, 5, 1.7) * (.35 + .5 * fine))])
save('Ash', [((.050, .046, .042), foot * .85), ((.34, .32, .29), step(fog(20, 1.4, 21), .52, .74) * foot * .75), ((.012, .011, .011), (step(fog(9, 1.2, 22), .56, .72) * foot + pool(-72, 10, 26, 23, .7) * .8) * .85), ((.010, .009, .009), drops(420, 58, 24, 1.1) * .8)])
r_ = np.random.default_rng(31); chips = np.zeros((N, N), 'f')
for _ in range(7000): # shavings: short strokes, thickest near the saw
    t, d = r_.uniform(0, 2 * np.pi), abs(r_.normal(0, 30)) + 58; cx, cy, a, l = d * np.cos(t) + 14, d * np.sin(t), r_.uniform(0, np.pi), r_.uniform(.5, 2.); s = np.linspace(-l, l, 14); i, j = (((cy + s * np.sin(a)) / 260 + .5) * N).astype(int), (((cx + s * np.cos(a)) / 260 + .5) * N).astype(int); ok = (i > 0) & (i < N - 1) & (j > 0) & (j < N - 1); chips[i[ok], j[ok]] = r_.uniform(.5, 1); chips[i[ok] + 1, j[ok]] = np.maximum(chips[i[ok] + 1, j[ok]], .4)
save('Sawdust', [(mud, foot * .7), ((.36, .235, .125), step(fog(26, 1.5, 32), .44, .66) * foot * .95), ((.50, .35, .20), chips * .9), ((.12, .075, .045), drops(260, 60, 33, 1.6) * .8), (oil, pool(-62, -72, 13, 34) * .85)])
W = [(76, 8, 24, 41), (-60, 66, 19, 42), (-78, -20, 15, 43)]
save('Damp', [(mud, foot * .75), ((.030, .027, .023), wide(W, .75)), ((.16, .072, .030), step(fog(14, 1.3, 44), .54, .70) * foot * .5), ((.018, .017, .015), np.clip(sum(pool(*q, .22) for q in W), 0, 1) * .75)])
