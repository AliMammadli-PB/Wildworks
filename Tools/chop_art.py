"""Draws what an axe does to a trunk, into Art/genesis/chop: three stages of the cut (bark scuffed, bark off, a notch
down into the wood) and six splinters of different shapes. All of it is made here from numbers: no outside picture or
model. Plain Python (numpy, Pillow); Tools/chop_fx.py then brings it into the project."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

OUT = Path(__file__).resolve().parents[1] / 'Art/genesis/chop'
W, H = 1024, 512
r = np.random.default_rng(11)


def smooth(shape, cells_x, cells_y):
    """Soft noise 0..1: random cells blown up and blurred."""
    small = Image.fromarray((r.random((cells_y, cells_x)) * 255).astype('uint8'))
    return np.asarray(small.resize((shape[1], shape[0]), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))) / 255.


y, x = np.mgrid[0:H, 0:W]
u, v = (x - W / 2) / (W / 2), (y - H / 2) / (H / 2)
fibre = smooth((H, W), 440, 5) * .6 + smooth((H, W), 120, 3) * .4          # streaks up and down: the grain runs up the trunk
speck = r.random((H, W))
for stage, (wide, tall, depth) in enumerate(((.78, .5, .25), (.86, .66, .6), (.94, .8, 1.))):
    wobble = (smooth((H, W), 14, 7) - .5) * .5 + (smooth((H, W), 60, 30) - .5) * .16     # no straight edge anywhere
    d = np.sqrt((u / wide) ** 2 + (v / tall) ** 2) + wobble                             # 0 in the middle, 1 at the torn edge
    torn = np.clip((1 - d) * 9, 0, 1)                                                   # where the bark is gone at all
    inner = np.clip((.78 - d) * 6, 0, 1)                                                # bare wood inside a rim of under-bark
    pale = np.array([.83, .66, .42]); rim = np.array([.36, .22, .12]); dark = np.array([.20, .12, .07])
    wood = pale[None, None] * (.78 + .34 * fibre[..., None]) * (1 - .1 * (speck[..., None] > .97))
    # The notch: a wedge cut in from above and below, darker and deeper towards its line.
    line = np.clip(1 - np.abs(v + .05 * np.sin(u * 7)) / (.16 + .2 * depth * (1 - u ** 2)), 0, 1) * np.clip((.8 - np.abs(u) / wide) * 5, 0, 1)
    shade = 1 - depth * (.55 * line ** 1.5 + .28 * np.clip(-v * 2, 0, 1) * inner)       # the top lip shades the cut
    rgb = rim[None, None] * (.8 + .4 * fibre[..., None]) * (1 - inner[..., None]) + wood * inner[..., None]
    rgb = rgb * shade[..., None] + dark[None, None] * (depth * .25 * line ** 3)[..., None]
    alpha = torn * (.55 + .45 * np.clip(depth * 1.6, 0, 1)) if stage == 0 else torn
    if stage == 0: alpha = alpha * (.35 + .65 * np.clip((smooth((H, W), 110, 55) - .38) * 6, 0, 1))          # a first blow only scuffs the bark, in patches
    Image.fromarray((np.dstack([np.clip(rgb, 0, 1), np.clip(alpha, 0, 1)]) * 255).astype('uint8'), 'RGBA').save(OUT / f'Cut_{stage}.png')

# Splinters: a strip of wood split along the grain, tapered and twisted, each its own length, width and bend. In cm.
for n in range(6):
    long, wide, thick = r.uniform(5, 12), r.uniform(1.2, 3.2), r.uniform(.25, .9)
    rings = 6
    verts, faces = [], []
    for i in range(rings):
        t = i / (rings - 1)
        taper = np.sin(np.pi * (.08 + .84 * t)) ** r.uniform(.5, 1.2)
        twist = r.uniform(-.5, .5) * t
        bend = r.uniform(-1, 1) * np.sin(np.pi * t)
        for cx, cz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            px, pz = cx * wide / 2 * taper * r.uniform(.7, 1.1), cz * thick / 2 * taper * r.uniform(.6, 1.1)
            verts.append(((t - .5) * long, px * np.cos(twist) - pz * np.sin(twist), px * np.sin(twist) + pz * np.cos(twist) + bend))
    for i in range(rings - 1):
        for k in range(4):
            a, b = i * 4 + k, i * 4 + (k + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    faces.append((3, 2, 1, 0)); faces.append(tuple((rings - 1) * 4 + k for k in range(4)))
    with open(OUT / f'Chip_{n}.obj', 'w') as f:
        for p in verts: f.write('v %.4f %.4f %.4f\n' % p)
        for p in verts: f.write('vt %.4f %.4f\n' % (p[0] / long + .5, p[1] / 4 + .5))
        for q in faces: f.write('f ' + ' '.join(f'{i + 1}/{i + 1}' for i in q) + '\n')
print('drawn')
