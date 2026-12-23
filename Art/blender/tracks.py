"""Tracks of the small truck for a decal, in mud and in snow, and the mark of a boat that was dragged ashore: python Art/blender/tracks.py [Drag]
-> Art/genesis/ground/TruckTrack<Mud|Snow>_{Color,Normal,Alpha,Rough}.png and BoatDrag_*.png (its keel, flat to both sides, and the feet of the two who held it)
200 x 200 cm, 2048 dots; the truck goes from the bottom of the picture to its top, and top and bottom meet without a seam. The two tracks lie 148 cm apart
(74 cm to each side of the middle), each 25 cm wide with what it pushed up at its sides. The blocks are those of TruckWheel. Normals as Unreal reads them (green down).
Mud takes its grain and colour from Poly Haven's brown_mud_03 (CC0); the snow is drawn here."""
import sys, numpy as N, cv2
from pathlib import Path
ART = Path(__file__).resolve().parents[1]; OUT = ART / 'genesis/ground'; S = 2048; CM = 200 / S; rng = N.random.default_rng(3)
Y, X = N.mgrid[0:S, 0:S].astype('f4') * CM   # centimetres
def fog(cm, stretch=1., rough=1.7): # clouds without a seam, about this large; stretch: longer along the way
    f = N.fft.rfft2(rng.normal(0, 1, (S, S))); ky, kx = N.fft.fftfreq(S, CM)[:, None] * stretch, N.fft.rfftfreq(S, CM)[None]; k = N.hypot(kx, ky); n = N.fft.irfft2(f / (1 / cm ** 2 + k ** 2) ** rough, (S, S)); return ((n - n.mean()) / n.std()).astype('f4')
soft = lambda x: N.clip(x, 0, 1) ** 2 * (3 - 2 * N.clip(x, 0, 1))
def blur(a, s): m = 128; return cv2.GaussianBlur(cv2.copyMakeBorder(a, m, m, m, m, cv2.BORDER_WRAP), (0, 0), s / CM)[m:-m, m:-m]
def tread(d): # how high the tyre's blocks stand at this place (d: cm from the middle of the track): 34 rows in the picture
    p = 200 / 34; out = N.zeros_like(d)
    for s in (-1, 1): # the two slanting rows
        c = d - s * 4.6; y = (Y + s * p * .25 + s * c * .33) % p - p / 2; out = N.maximum(out, soft((3.4 - N.abs(c)) / .5 + .5) * soft((p * .31 - N.abs(y)) / .4 + .5))
    y = (Y + p / 2) % p - p / 2; return N.maximum(out, soft((1.3 - N.abs(d)) / .4 + .5) * soft((p * .25 - N.abs(y)) / .4 + .5))
def track(snow):
    a, b, c, e = fog(14, .35), fog(5), fog(1.6), fog(34, .6); H = N.zeros((S, S), 'f4'); alpha = N.zeros_like(H); floor = N.zeros_like(H); push = N.zeros_like(H)
    for side in (-1, 1):
        d = X - 100 - side * 74 + .5 * a; r = N.abs(d); half = 8.7 + .25 * b; rut = soft((half - r) / (1.1 if snow else 1.7) + .5); hold = soft(.75 + .35 * e * .8 + .15 * b)   # hold: here and there the print is smeared
        H += -rut * ((3.4 if snow else 2.9) + .25 * b) - rut * tread(d) * (1.0 if snow else 1.25) * hold; bank = N.exp(-((r - 10.4) / 1.25) ** 2) * (1 + .5 * a + .45 * b); H += N.maximum(bank, 0) * (1.0 if snow else 1.5); lumps = N.exp(-((r - 10.8) / 1.5) ** 2) * soft((c - .5) / .8); H += lumps * (.8 if snow else .9)
        push += N.exp(-((r - 10.6) / 1.6) ** 2); floor += rut; alpha = N.maximum(alpha, N.maximum(rut, soft((12.6 - r + .55 * b + .5 * c) / 2.4)))
    H += (.10 if snow else .16) * c + .05 * fog(.6); return H, N.clip(alpha, 0, 1), N.clip(floor, 0, 1), N.clip(push, 0, 1), a, b, c, e
def shoe(d, along): # a boot's print, long hardened: heel and sole, d across it, along towards its toe
    sole = soft((1 - N.hypot(d / 5.1, (along - 5.5) / 9.2)) * 4); heel = soft((1 - N.hypot(d / 3.7, (along + 9.5) / 4.6)) * 4); return N.maximum(sole, heel * 1.15)
def drag():
    a, b, c, e = fog(16, .3), fog(6, .5), fog(1.6), fog(34, .4); d = X - 100 + .6 * a; r = N.abs(d); flat = soft((38 + 2 * b - r) / 9); keel = soft((5.5 + .5 * b - r) / 3.4)
    lines = fog(1.3, .05); H = -1.9 * flat - 3.6 * keel + .5 * flat * lines; H += 2.6 * N.exp(-((r - 41 - 1.5 * b) / 3.4) ** 2) * N.maximum(1 + .5 * b, 0); alpha = N.maximum(flat, soft((48 - r + 2 * b + c) / 6)); floor = N.maximum(flat * .5, keel); push = N.exp(-((r - 42) / 5) ** 2)
    for side in (-1, 1):
        for n in range(4): # fifty centimetres to a step: they pulled
            cx = 100 + side * 66 + (5.5 if n % 2 else -5.5) + rng.normal(0, 1.1); y = (Y - (n * 50 + (22 if side > 0 else 0)) + rng.normal(0, 2.5) + 100) % 200 - 100; t = N.radians((8 if n % 2 else -8) + rng.normal(0, 3)); dx = X - cx; f = shoe(dx * N.cos(t) - y * N.sin(t), -(dx * N.sin(t) + y * N.cos(t)))
            H += -2.6 * f * (1 + .2 * b) + .9 * N.maximum(blur(f, 2.2) - f, 0) * 2; alpha = N.maximum(alpha, soft(blur(f, 1.2) * 2.2)); floor = N.maximum(floor, f)
    H += .2 * c + .05 * fog(.6); return H, N.clip(alpha, 0, 1), N.clip(floor, 0, 1), N.clip(push, 0, 1), a, b, c, e
def save(name, H, col, alpha, rough):
    k = 1 / CM; w = N.pad(H, 1, mode='wrap'); gx, gy = (w[1:-1, 2:] - w[1:-1, :-2]) / 2 * k, (w[2:, 1:-1] - w[:-2, 1:-1]) / 2 * k; gx, gy = N.clip(gx, -2.2, 2.2) * .8, N.clip(gy, -2.2, 2.2) * .8; l = N.sqrt(gx * gx + gy * gy + 1); n = N.stack([-gx / l, -gy / l, 1 / l], -1)   # rows go down as Unreal's green does
    for what, im in (('Color', col), ('Normal', (n * .5 + .5) * 255), ('Alpha', alpha * 255), ('Rough', rough * 255)): im = N.clip(im, 0, 255).astype(N.uint8); cv2.imwrite(str(OUT / f'{name}_{what}.png'), im[..., ::-1] if im.ndim == 3 else im)
    print(name, H.min(), H.max(), 'seam', float(N.abs(H[0] - H[-1]).max()), 'step', float(N.abs(H[1] - H[0]).max()))
OUT.mkdir(exist_ok=True); boat = 'Drag' in sys.argv
for snow in (False,) if boat else (False, True):
    H, alpha, floor, push, a, b, c, e = drag() if boat else track(snow); hollow = N.clip((blur(H, 1.6) - H) / 1.3, -1, 1); deep = N.clip((blur(H, 5) - H) / 3.5, 0, 1)
    if snow:
        col = N.array([222, 228, 236], 'f4') * (1 - .20 * N.maximum(hollow, 0) - .15 * deep + .05 * N.minimum(-N.minimum(hollow, 0), 1))[..., None]; col += (N.array([168, 186, 206]) - col) * (.30 * deep * floor)[..., None]; dirt = soft((.9 * b + .5 * e - .55) / 1.2) * floor * .33; col += (N.array([120, 104, 86]) - col) * dirt[..., None]; col += (c * 1.6)[..., None]; rough = N.clip(.74 - .24 * floor * soft(.5 + .4 * e) + .03 * c, .3, .95)
    else:
        m = cv2.resize(cv2.imread(str(ART / 'polyhaven/brown_mud_03/brown_mud_03_Diffuse.jpg'))[..., ::-1], (S, S), interpolation=cv2.INTER_AREA).astype('f4'); wet = N.clip(floor * (.55 + .25 * e + .35 * deep), 0, 1); col = m * (1.02 + .16 * push * soft(.5 + .5 * b) - .42 * wet - .40 * N.maximum(hollow, 0) - .16 * deep + .12 * N.minimum(-N.minimum(hollow, 0), 1))[..., None]; rough = N.clip(.88 - .52 * wet + .04 * c, .18, 1)
    if boat: col, rough = m * (1.12 - .30 * deep - .30 * N.maximum(hollow, 0) + .14 * push + .10 * N.minimum(-N.minimum(hollow, 0), 1) - .10 * floor)[..., None], N.clip(.93 - .10 * floor, .5, 1) # it has dried long since
    save('BoatDrag' if boat else 'TruckTrack' + ('Snow' if snow else 'Mud'), H, col, alpha, rough)
