# Draws Wildworks.ico (launcher, shortcuts) and Build/Windows/Application.ico (the game's own program).
# Brand colours from docs/brand-guidelines.md: an Ember "W" on Ink, square corners.   python Tools/launcher/make_icon.py
import os
from PIL import Image, ImageDraw
INK, LINE, EMBER = (0x0B, 0x11, 0x14), (0x2B, 0x3D, 0x44), (0xF2, 0x8A, 0x3C)
def draw(size):
    n = size * 8; im = Image.new("RGBA", (n, n), INK + (255,)); d = ImageDraw.Draw(im)
    f = max(n // 24, 8); d.rectangle([0, 0, n - 1, n - 1], outline=LINE + (255,), width=f)
    t = n * 0.13   # stroke thickness
    xs = [0.17, 0.335, 0.5, 0.665, 0.83]; top, bottom, mid = 0.27, 0.75, 0.43
    pts = [(xs[0], top), (xs[1], bottom), (xs[2], mid), (xs[3], bottom), (xs[4], top)]
    for a, b in zip(pts, pts[1:]):
        d.line([(a[0] * n, a[1] * n), (b[0] * n, b[1] * n)], fill=EMBER + (255,), width=int(t))
    for x, y in pts: d.rectangle([x * n - t / 2, y * n - t / 2, x * n + t / 2, y * n + t / 2], fill=EMBER + (255,))
    return im.resize((size, size), Image.LANCZOS)
here = os.path.dirname(os.path.abspath(__file__)); sizes = [256, 128, 64, 48, 32, 24, 16]
big = draw(256)
for out in (os.path.join(here, "Wildworks.ico"), os.path.join(here, "..", "..", "Build", "Windows", "Application.ico")):
    big.save(out, format="ICO", sizes=[(s, s) for s in sizes], append_images=[draw(s) for s in sizes[1:]])
draw(256).save(os.path.join(here, "icon-preview.png"))
