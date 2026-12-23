"""Draws Art/genesis/ui/Frost.png: ice that has grown in from the edges of the view, as on a window. The HUD lays it over the
screen when the player is freezing (GenesisHUD.cpp). Ferns of ice, each a stem with side needles that carry needles of their
own at sixty degrees, over a thin rime. python3 Tools/frost_art.py, then Tools/ui_import.py in the editor."""
import math, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, UP = 1280, 720, 2
rnd = random.Random(5); layers = []   # each layer lets the ones under it show through


def fern(x, y, a, long, wide, level):
    step, bend = long / 26, rnd.uniform(-.012, .012); side = rnd.choice((-1, 1))
    for k in range(26):
        t = k / 26; nx, ny = x + math.cos(a) * step, y + math.sin(a) * step
        pen.line((x, y, nx, ny), fill=int(pale * (1 - .45 * t)), width=max(1, round(wide * (1 - .8 * t)))); x, y = nx, ny; a += bend + rnd.uniform(-.02, .02)
        if level and k > 1:
            for s in (side, -side):
                if rnd.random() < .82: fern(x, y, a + s * math.radians(rnd.uniform(52, 62)), long * (.26 if level > 1 else .2) * (1 - t) ** .6 * rnd.uniform(.35, 1.25), wide * .5, level - 1)


for k in range(560):   # rooted along the frame, longest in the corners
    if k % 70 == 0: layers.append(Image.new('L', (W * UP, H * UP), 0)); pen = ImageDraw.Draw(layers[-1])
    pale = rnd.uniform(70, 190)
    p = rnd.uniform(0, 2 * (W + H)); x, y, a = (p, 0, 90) if p < W else (W, p - W, 180) if p < W + H else (2 * W + H - p, H, -90) if p < 2 * W + H else (0, 2 * (W + H) - p, 0)
    corner = (abs(x / W - .5) * 2) ** 2 * (abs(y / H - .5) * 2) ** 2
    fern(x * UP, y * UP, math.radians(a + rnd.uniform(-62, 62)), UP * rnd.uniform(18, 74) * (1 + 1.9 * corner) * rnd.choice((1, 1, 1, 1.7)), 1.1 * UP, 2)
ferns = 1 - np.prod([1 - np.asarray(l.resize((W, H), Image.LANCZOS), np.float32) / 255 for l in layers], 0)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); edge = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
noise = np.random.default_rng(2).random((H, W), np.float32); soft = lambda r: np.asarray(Image.fromarray((noise * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
cloud = soft(34); cloud = (cloud - cloud.min()) / np.ptp(cloud); grain = soft(1.1); grain = (grain - grain.min()) / np.ptp(grain)
corner = (np.abs(xx / W - .5) * 2) ** 3 * (np.abs(yy / H - .5) * 2) ** 3
rime = np.clip(1.1 - edge / (18 + 190 * cloud ** 1.5 + 190 * corner), 0, 1) ** 1.5
fade = np.clip(1.3 - edge / (110 + 90 * cloud + 190 * corner), 0, 1)
alpha = np.clip(rime * (.42 + .4 * grain) + ferns * fade * .85, 0, .93)
light = np.clip(.72 + .28 * ferns + .12 * (grain - .5), 0, 1)
out = np.dstack([light * 226, light * 240, light * 252, alpha * 255]).clip(0, 255).astype(np.uint8)
out[..., 3] = np.maximum(out[..., 3], 1)   # Unreal blackens the colour under an alpha of nothing
f = Path(__file__).resolve().parents[1] / 'Art/genesis/ui/Frost.png'; Image.fromarray(out).save(f); print(f, f.stat().st_size // 1024, 'KB')
