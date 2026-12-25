"""What the surfaces are made from: photographs of real steel, iron, rubber and paint (ambientCG, CC0), turned into two things.
masks: grey pictures in which every tone covers an equal part of the sheet, so that `mask > .97` is three hundredths of a surface. steel.py bakes with them.
WorkSkin: eight fine grains that come again every half metre, laid over the baked sheet by the game's material; R and G normal, B roughness, A colour, .5 is no change.
  python skin.py FOLDER_WITH_THE_SCANS"""
import sys, io
import numpy as np
from pathlib import Path
from PIL import Image, ImageFilter
HERE = Path(__file__).resolve().parents[1] / 'skin'
LAYERS = ['paint', 'cast', 'brushed', 'polished', 'zinc', 'rubber', 'concrete', 'plain']; TILE = .5   # metres that one sheet of grain covers
def scan(src, name, kind, size=1024): return np.asarray(Image.open(next((src / name).glob(f'*_{kind}.jpg'))).convert('RGB').resize((size, size), Image.LANCZOS), np.float32) / 255
def wide(a, r): # blurred, and still without a seam
    n = a.shape[0]; f = np.fft.fftfreq(n); g = np.exp(-2 * (np.pi * r) ** 2 * (f[:, None] ** 2 + f[None] ** 2)); return np.fft.ifft2(np.fft.fft2(a) * g).real.astype(np.float32)
def even(a): q = np.empty(a.size, np.float32); q[np.argsort(a, axis=None, kind='stable')] = np.linspace(0, 1, a.size, dtype=np.float32); return q.reshape(a.shape)
def masks(src):
    p = scan(src, 'PaintedMetal004', 'Color'); bare = 1 - (p.max(2) - p.min(2)); lum = lambda n, k: scan(src, n, k).mean(2)
    M = dict(chips=even(bare + .7 * wide(bare, 6) + .5 * wide(bare, 25)), scratch=even(np.clip(bare - wide(bare, 9), 0, None) * (wide(bare, 12) < .35) + 1e-4 * bare),
             grime=even(-lum('Metal016', 'Color')), blot=even(lum('Metal046B', 'Color')), worn=even(lum('Metal055A', 'Roughness')), smooth=even(lum('Metal061B', 'Roughness')), brush=even(lum('Metal009', 'Roughness')), stone=even(lum('Concrete034', 'Color')))
    HERE.mkdir(parents=True, exist_ok=True)
    for k, a in M.items(): Image.fromarray((a * 255).astype(np.uint8)).save(HERE / f'{k}.jpg', quality=92)
def grains(src):
    # sprayed paint is a skin of low round bumps, sand-cast iron the same but steeper: both have the even bumps of the rubber's scan, softened
    #       normal from, how steep; roughness from, how much; colour from, how much
    want = dict(paint=('Rubber004', .0024, 'Metal061B', .012, None, 0), cast=('Rubber004', .045, 'Metal046B', .060, 'Metal046B', .060), brushed=('Metal009', .005, 'Metal009', .028, 'Metal009', .015), polished=('Metal049A', .006, 'Metal061B', .030, None, 0),
                zinc=('Metal061B', .030, 'Metal055A', .070, 'Metal061B', .030), rubber=('Rubber004', .160, 'Rubber004', .050, 'Rubber004', .040), concrete=('Concrete034', .170, 'Concrete034', .060, 'Concrete034', .060), plain=None); out = []
    def fine(a, s, r=24): a = a - wide(a, r); return np.clip(a / max(a.std(), 1e-6) * s, -.49, .49)
    FLAKE = np.clip(np.random.default_rng(5).normal(0, .018, (1024, 1024)), -.04, .07).astype(np.float32)   # the metal in the paint glints, half a millimetre each
    for k in LAYERS:
        if not want[k]: out.append(np.full((1024, 1024, 4), .5, np.float32)); continue
        n, a, r, b, c, d = want[k]; N = scan(src, n, 'NormalGL', 512 if k == 'cast' else 1024); N = np.tile(N, (2, 2, 1)) if k == 'cast' else N; soft = dict(paint=2.2, cast=.8).get(k, 0); X, Y = ((wide(N[..., i], soft) if soft else N[..., i]) - wide(N[..., i], 24) for i in (0, 1)); s = max(np.hypot(X, Y).std(), 1e-6)
        out.append(np.stack([.5 + np.clip(X / s * a / 2, -.49, .49), .5 + np.clip(Y / s * a / 2, -.49, .49), .5 + fine(scan(src, r, 'Roughness').mean(2), b), .5 + (fine(scan(src, c, 'Color').mean(2), d) if c else FLAKE if k == 'paint' else 0 * X)], 2))
    for k, a in zip(LAYERS, out): Image.fromarray((a * 255 + .5).astype(np.uint8), 'RGBA').save(HERE / f'WorkSkin_{LAYERS.index(k)}_{k}.png')
if __name__ == '__main__': masks(Path(sys.argv[1])); grains(Path(sys.argv[1]))
