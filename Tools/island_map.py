"""Draws the paper map the player carries: Art/genesis/ui/MapIsland.png (what is drawn of a place once it has been walked), MapCoast.png (the
coast alone, from the chart in the plane) and MapPaper.png (the empty sheet). From Art/island/out, after Tools/island_make.py; then Tools/ui_import.py.
North is up. The square of land is 1536 pixels for 4032 m on a sheet of 2048 x 1536; MapIsland and MapCoast are that square.   python3 Tools/island_map.py"""
import json, lzma, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[1]; OUT, UI = ROOT / 'Art/island/out', ROOT / 'Art/genesis/ui'
isle = json.loads((OUT / 'island.json').read_text(encoding='utf-8')); B = isle['biomes'].index
N, S = 1536, 3072   # drawn at twice the size
h = np.fromfile(OUT / 'height.r16', '<u2'); side = int(len(h) ** .5); h = (h.reshape(side, side).astype(np.float32) - 32768) / 1.28
raw = np.fromfile(OUT / 'maps.bin', np.uint8); m = int((len(raw) / 4) ** .5); biome = raw[-4 * m * m:].reshape(4, m, m)[0]
h = nd.zoom(nd.gaussian_filter(h, 1.2), S / side, order=1)[:S, :S]; h = np.pad(h, ((0, S - h.shape[0]), (0, S - h.shape[1])), 'edge')
sea = isle['sea']; land = nd.gaussian_filter(h, 3) > sea; px = lambda v: v / 100 / 4032 * S + S / 2   # centimetres to pixels
rng = np.random.default_rng(9)
def cloud(r, size=S): c = nd.zoom(nd.gaussian_filter(rng.normal(size=(256, 256)).astype(np.float32), r, mode='wrap'), size / 256, order=1)[:size, :size]; return (c - c.mean()) / c.std()
def over(img, colour, a): a = np.clip(a, 0, 1)[..., None]; img[:] = img * (1 - a) + np.array(colour, np.float32) * a

# ---- the sheet: old paper with its fibres, its folds and what has been spilled on it
W, H = 2048, 1536
fine = rng.normal(size=(H, W)).astype(np.float32); fibre = nd.gaussian_filter(fine, (.5, 2.2)) + nd.gaussian_filter(rng.normal(size=(H, W)).astype(np.float32), (2.2, .5)); fibre /= fibre.std()
blot = np.pad(cloud(9, 2048)[:H, :W], 0) * .6 + cloud(28, 2048)[:H, :W]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); edge = np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy))
tone = 1 + .011 * fibre + .022 * blot - .20 * np.exp(-edge / 38) - .05 * np.exp(-edge / 190)
for at, axis in ((W / 3, xx), (2 * W / 3, xx), (H / 3, yy), (2 * H / 3, yy)):
    d = axis - at + 2 * np.sin((yy if axis is xx else xx) / 170); tone += -.07 * np.exp(-(d / 2.2) ** 2) + .035 * np.exp(-((d - 5) / 5) ** 2) - .02 * np.exp(-np.abs(d) / 26)
ring = np.hypot(xx - 1790, yy - 1290); tone -= .05 * np.exp(-((ring - 92 - 3 * np.sin(np.arctan2(yy - 1290, xx - 1790) * 3)) / 4) ** 2) + .012 * (ring < 90)   # a cup stood here
paper = np.clip(np.array([226, 209, 172], np.float32) * tone[..., None] * np.array([1, 1, 1], np.float32), 0, 255)
Image.fromarray(paper.astype(np.uint8)).save(UI / 'MapPaper.png')

# ---- the land in thin washes of colour
wash = {'Beach': (222, 200, 150), 'FirVale': (150, 160, 108), 'OldWood': (138, 152, 104), 'Fen': (150, 164, 138), 'PineMeadow': (190, 192, 128), 'Heath': (186, 168, 142), 'DryLand': (220, 176, 114), 'Mountain': (176, 160, 142), 'Snow': (232, 234, 234)}
img = np.zeros((S, S, 3), np.float32); near = nd.zoom(biome, S / m, order=0)
shake = [nd.gaussian_filter(rng.normal(size=(S // 8, S // 8)).astype(np.float32), 5) for _ in (0, 1)]; shake = [nd.zoom(s / s.std(), 8, order=1)[:S, :S] * 7 for s in shake]
iy, ix = np.clip(np.mgrid[0:S, 0:S] + np.array(shake), 0, S - 1).astype(np.int32); near = near[iy, ix]   # a brush does not follow squares of four metres
for name, c in wash.items(): img[near == B(name)] = c
img[(near == B('Sea')) & land] = wash['Beach']
img = np.dstack([nd.gaussian_filter(img[..., k], 5) for k in range(3)]); weight = nd.gaussian_filter(land.astype(np.float32), 5); img /= np.maximum(weight, .05)[..., None]
img *= (1 + .035 * cloud(5) + .03 * cloud(1.4))[..., None]
gy, gx = np.gradient(nd.gaussian_filter(h, 2), 403200 / S); steep = np.hypot(gx, gy)
light = (-gx - gy) / np.sqrt(2 * (1 + steep ** 2)); img *= (1 + np.clip(light, -.55, .45) * .5)[..., None]   # the light comes from the north-west, as on every map
ink = np.zeros((S, S), np.float32)
def lines(level, wide): z = h - level; g = np.hypot(*np.gradient(z)) + 1e-3; return np.clip(wide - np.abs(z) / g, 0, 1) * land
for k in range(-14, 230, 10): ink = np.maximum(ink, lines(k * 100, 1.7 if k % 50 == 0 else 1.05) * (.62 if k % 50 == 0 else .33))
over(img, (120, 84, 52), ink * (steep < 1.4))

pic = Image.fromarray(img.clip(0, 255).astype(np.uint8)); pen = ImageDraw.Draw(pic, 'RGBA'); R = np.random.default_rng(3)
spot = lambda step: ((x + R.uniform(-.42, .42) * step, y + R.uniform(-.42, .42) * step) for y in np.arange(step / 2, S, step) for x in np.arange(step / 2, S, step))
at = lambda a, x, y: a[int(min(max(y, 0), S - 1)), int(min(max(x, 0), S - 1))]
def fir(x, y, s, dark):
    c = (52, 62, 38, dark); pen.polygon([(x, y - 2.2 * s), (x - .8 * s, y), (x + .8 * s, y)], fill=(84, 98, 60, dark), outline=c); pen.line((x, y, x, y + .55 * s), fill=c, width=2); pen.polygon([(x, y - 2.1 * s), (x + .1 * s, y), (x + .75 * s, y)], fill=(52, 62, 38, dark // 2))
for x, y in spot(17):
    if not at(land, x, y): continue
    b, s = at(near, x, y), at(steep, x, y)
    if s > .75:   # cliffs: short strokes the way the ground falls
        gxx, gyy = at(gx, x, y), at(gy, x, y); l = math.hypot(gxx, gyy); long = min(15, 5 + 8 * s); pen.line((x, y, x - gxx / l * long, y - gyy / l * long), fill=(74, 58, 46, 170), width=3 if s > 1.4 else 2)
    elif b in (B('OldWood'), B('FirVale')) and R.random() < .74: fir(x, y, R.uniform(6.5, 9), 215)
    elif b == B('PineMeadow') and R.random() < .1 + .12 * (math.sin(x / 90) * math.sin(y / 120) > .3): fir(x, y, R.uniform(5.5, 7.5), 190)
    elif b == B('Fen') and R.random() < .32:
        for k in (-4, 0, 4): pen.line((x + k * .5, y, x + k, y - 9 + abs(k) * .6), fill=(70, 88, 66, 190), width=2)
        pen.line((x - 7, y + 1, x + 7, y + 1), fill=(84, 112, 116, 150), width=2)
    elif b == B('DryLand') and R.random() < .5: pen.ellipse((x - 1.6, y - 1.6, x + 1.6, y + 1.6), fill=(140, 96, 54, 150))
    elif b == B('Heath') and R.random() < .16: pen.arc((x - 5, y - 4, x + 5, y + 5), 190, 350, fill=(112, 88, 74, 170), width=2)
    elif b == B('Snow') and R.random() < .1: pen.line((x - 4, y, x + 4, y), fill=(132, 150, 168, 120), width=2)
vale = lzma.decompress((ROOT / 'Art/island/vale.xz').read_bytes()); vale = json.loads(vale[:vale.index(b'\n')])['path']   # the stream of Fir Vale is not among the rivers
for p in [[(px(q[0]), px(q[1])) for q in vale[::6]]] + [[(px(q['x']), px(q['y'])) for q in r['rows'][::3]] for r in isle['rivers']]:
    pen.line(p, fill=(60, 88, 104, 235), width=9, joint='curve'); pen.line(p, fill=(142, 176, 186, 255), width=5, joint='curve')
wet = Image.new('L', (S, S), 0); d = ImageDraw.Draw(wet)
for l in isle['lakes']:
    for i, j in l['cells']: a, b = (4 * i - (side - 1) / 2) / 4032 * S + S / 2, (4 * j - (side - 1) / 2) / 4032 * S + S / 2; d.rectangle((a, b, a + 4 * S / 4032 + 1, b + 4 * S / 4032 + 1), fill=255)
wet = nd.gaussian_filter(np.asarray(wet, np.float32) / 255, 4); under = np.zeros_like(wet, bool)
for l in isle['lakes']: x, y, z = l['pos']; r = l['reach'] / 100 / 4032 * S; box = np.hypot(*(np.mgrid[0:S, 0:S] - np.array([px(y), px(x)])[:, None, None])) < r; under |= box & (h < z)
wet = nd.gaussian_filter((under & (wet > .3)).astype(np.float32), 1.5); img = np.asarray(pic, np.float32).copy()
over(img, (146, 178, 188), wet * 1.); over(img, (58, 84, 100), np.clip(1 - np.abs(wet - .5) * 4, 0, 1) * .9)

land |= under   # the lake in the fen lies as low as the sea

# ---- the coast: a firm line, and the sea in ever paler ones along it
out = nd.distance_transform_edt(~land); inside = nd.distance_transform_edt(land); firm = np.clip(3.6 - np.maximum(out, inside), 0, 1)
seaink = np.zeros((S, S), np.float32)
for k, r in enumerate((9, 20, 34, 52, 75)): seaink = np.maximum(seaink, np.clip(1.5 - np.abs(out - r - 2 * shake[0] / 7), 0, 1) * (.62 - .11 * k))
tint = np.exp(-out / 70) * .5 * (~land)
def save(name, colour, alpha):
    a = np.dstack([np.clip(colour, 0, 255), np.clip(alpha, 0, 1)[..., None] * 255]).astype(np.uint8); p = Image.fromarray(a).resize((N, N), Image.LANCZOS); q = np.asarray(p).copy(); q[..., 3] = np.maximum(q[..., 3], 1)
    Image.fromarray(q).save(UI / name); print(name, (UI / name).stat().st_size // 1024, 'KB')
sheet = np.zeros((S, S, 3), np.float32) + np.array((138, 172, 184), np.float32); alpha = tint.copy()
a = seaink * (~land); sheet = sheet * (1 - a[..., None]) + np.array((62, 92, 112), np.float32) * a[..., None]; alpha = np.maximum(alpha, a)
sheet[land] = img[land]; alpha = np.where(land, .84, alpha); over(sheet, (52, 44, 40), firm); alpha = np.maximum(alpha, firm); save('MapIsland.png', sheet, alpha)
line = np.zeros((S, S, 3), np.float32) + np.array((58, 52, 50), np.float32); save('MapCoast.png', line, np.maximum(firm * .8, seaink * (~land) * .5))
