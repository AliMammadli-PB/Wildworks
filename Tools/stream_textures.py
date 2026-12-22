"""Draws Art/genesis/StreamNoise.png, the one picture the stream of Fir Vale needs of its own. It repeats without a seam.
  red    foam: rafts of bubbles of many sizes, bright walls and dark holes
  green  the web of light that ripples throw on a stream bed
  blue   soft clouds, to break up everything else
Run with plain Python (numpy); Tools/vale_stream.py imports it."""
import struct, zlib
from pathlib import Path
import numpy as np

N = 1024
y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N
dice = np.random.default_rng(5)


def clouds(first, octaves):
    out, total = np.zeros((N, N), np.float32), 0.
    for o in range(octaves):
        k = first * 2 ** o; g = dice.random((k, k), np.float32); u, v = x * k, y * k
        i, j = u.astype(int), v.astype(int); fu, fv = u - i, v - j; fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        a = lambda p, q: g[(j + q) % k, (i + p) % k]
        out += .55 ** o * ((a(0, 0) * (1 - fu) + a(1, 0) * fu) * (1 - fv) + (a(0, 1) * (1 - fu) + a(1, 1) * fu) * fv); total += .55 ** o
    return out / total


def cells(k, u, v):
    """Distance to the nearest and the second nearest of k x k scattered points, in cells."""
    p = .12 + .76 * dice.random((k, k, 2), np.float32); u, v = (u % 1) * k, (v % 1) * k; i, j = u.astype(int), v.astype(int)
    one, two = np.full((N, N), 9., np.float32), np.full((N, N), 9., np.float32)
    for q in range(-2, 3):
        for r in range(-2, 3):
            c = p[(j + q) % k, (i + r) % k]; d = np.hypot(i + r + c[..., 0] - u, j + q + c[..., 1] - v)
            two = np.where(d < one, one, np.minimum(two, d)); one = np.minimum(one, d)
    return one, two


def level(a, lo=1, hi=99):
    l, h = np.percentile(a, (lo, hi)); return np.clip((a - l) / (h - l), 0, 1)


bend = [clouds(4, 4) - .5 for _ in range(2)]
walls = np.zeros((N, N), np.float32)
for k, much in ((14, .9), (30, .8), (64, .6)):
    a, b = cells(k, x + bend[0] * .05, y + bend[1] * .05)
    walls = np.maximum(walls, much * np.exp(-((b - a) / .16) ** 2))
soft = clouds(5, 5)
foam = level(walls * (.35 + 1.1 * level(clouds(6, 4))) + .35 * soft)
web = np.zeros((N, N), np.float32)
for k in (7, 11):
    a, b = cells(k, x + bend[1] * .11, y + bend[0] * .11); web += np.exp(-((b - a) / .11) ** 2) + .25 * np.exp(-((b - a) / .35) ** 2)
picture = (np.dstack([foam, level(web, 5, 99.5) ** 1.4, level(clouds(4, 6))]) * 255 + .5).astype(np.uint8)

rows = b''.join(b'\0' + r.tobytes() for r in picture)
chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
out = Path(__file__).resolve().parents[1] / 'Art/genesis/StreamNoise.png'
out.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', N, N, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(rows, 6)) + chunk(b'IEND', b''))
print(out, picture.shape, picture.reshape(-1, 3).mean(0).round(1))
