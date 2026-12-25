"""The twelve pieces for the flat board he plays on when he sits down (Source/Wildworks/GenesisChess.cpp).
  python Art/blender/chessmen2d.py        writes Art/genesis/found/Icon_Chess<Kind><W|B>.png, 256 x 256; Tools/found_import.py brings them in as pictures of the interface
Our own drawing, every point of it: a shape is put together in a field of 100 x 100, gets a dark edge, a light from above, and a few lines."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = Path(__file__).resolve().parents[2] / 'Art/genesis/found'; Q = 1024; U = Q / 100
def curve(P, n=10): # through the points; one that is given twice is a corner
    out = []; k = len(P)
    for i in range(k):
        a, b, c, d = (np.array(P[(i + j) % k], float) for j in (-1, 0, 1, 2))
        if np.allclose(b, c): out.append(b); continue
        if np.allclose(a, b): a = b
        if np.allclose(c, d): d = c
        out += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in np.arange(n) / n]
    return [tuple(q) for q in out]
def both(half): return half + [(100 - x, y) for x, y in half[::-1]]   # the left side, from the top down, and its mirror
class Shape:
    def __init__(self): self.m = Image.new('L', (Q, Q)); self.d = ImageDraw.Draw(self.m); self.lines = []; self.dots = []
    def poly(self, P): self.d.polygon([(x * U, y * U) for x, y in P], fill=255); return self
    def ball(self, x, y, r, s=1.): self.d.ellipse([(x - r) * U, (y - r * s) * U, (x + r) * U, (y + r * s) * U], fill=255); return self
    def bar(self, x, y0, y1, r): self.d.rounded_rectangle([x * U, y0 * U, (100 - x) * U, y1 * U], r * U, fill=255); return self
    def line(self, P, w=2.6): self.lines.append((P, w)); return self
    def dot(self, x, y, r): self.dots.append((x, y, r)); return self
def foot(s, wide=22): return s.bar(wide, 81, 92, 3.5).poly(both([(36, 70), (33, 75), (wide + 5, 82)])).line([(wide + 4, 81.5), (96 - wide, 81.5)])
def pawn(s): foot(s, 25).poly(curve(both([(43, 40), (42, 52), (37, 64), (31, 72), (29, 82), (29, 82)]))).ball(50, 29, 13.5).bar(35, 41, 47, 3).line([(38, 47.6), (62, 47.6)], 2.2)
def rook(s):
    foot(s).poly(both([(34, 34), (36, 40), (34, 68), (29, 76)]))
    s.poly([(25, 13), (36, 13), (36, 20), (44.5, 20), (44.5, 13), (55.5, 13), (55.5, 20), (64, 20), (64, 13), (75, 13), (75, 29), (67, 36), (33, 36), (25, 29)]).line([(33, 36.5), (67, 36.5)]).line([(35, 70), (65, 70)])
def bishop(s):
    foot(s).poly(curve(both([(50, 15), (39, 25), (32, 38), (34, 50), (40, 57), (40, 57)]))).ball(50, 12.5, 5).bar(34, 56, 63, 3).poly(curve(both([(41, 60), (40, 68), (33, 75), (30, 82), (30, 82)]))).line([(50, 27), (50, 45)], 3).line([(41.5, 36), (58.5, 36)], 3).line([(38, 63.4), (62, 63.4)], 2.2)
def queen(s):
    foot(s).poly([(14, 27), (29, 58), (28, 68), (32, 78), (68, 78), (72, 68), (71, 58), (86, 27), (70, 45), (67, 19), (56, 42), (50, 15), (44, 42), (33, 19), (30, 45)])
    for x, y in ((14, 25), (33, 17), (50, 13), (67, 17), (86, 25)): s.ball(x, y, 5)
    s.line(curve([(30, 59), (40, 56.5), (50, 55.8), (60, 56.5), (70, 59), (70, 59), (30, 59)])[:42]).line([(31, 69), (69, 69)])
def king(s):
    foot(s).poly([(46.6, 6), (53.4, 6), (53.4, 12), (60, 12), (60, 18.6), (53.4, 18.6), (53.4, 30), (46.6, 30), (46.6, 18.6), (40, 18.6), (40, 12), (46.6, 12)])
    s.poly(curve(both([(50, 33), (44, 28), (37, 29.5), (25, 32), (17, 41), (18, 53), (28, 66), (31, 78), (31, 78)]))).poly(curve(both([(50, 25), (43, 32), (44, 42), (50, 48)]))).line([(50, 47), (50, 62)], 2.4).line([(30, 65.5), (70, 65.5)]).line([(32, 73), (68, 73)], 2.2)
def knight(s): # it looks to the left
    foot(s).poly(curve([(57, 13), (57, 13), (52, 22), (43, 27), (33, 38), (22, 52), (19, 59), (22, 65), (29, 66), (35, 60), (43, 57), (50, 56), (45, 63), (36, 70), (31, 78), (31, 83), (31, 83), (74, 83), (74, 83), (77, 66), (76, 48), (70, 33), (62, 23), (57, 13)]))
    s.dot(43.5, 37.5, 2.9).dot(24.5, 57.5, 1.7).line(curve([(62, 26), (68, 38), (71.5, 52), (71, 68), (71, 68), (62, 26)])[:40], 2.4).line([(50, 56), (56, 50)], 2.4)
def draw(make, white):
    s = Shape(); make(s); body = s.m.filter(ImageFilter.GaussianBlur(3)).point(lambda v: 255 if v > 127 else 0); edge = body.filter(ImageFilter.GaussianBlur(1.45 * U)).point(lambda v: 255 if v > 14 else 0)
    ink, top, low, ray = ((52, 38, 28), (252, 244, 228), (222, 200, 168), (92, 66, 46)) if white else ((14, 13, 14), (92, 86, 82), (46, 42, 41), (190, 176, 160))
    y = np.linspace(0, 1, Q)[:, None, None]; fill = np.broadcast_to(np.array(top) * (1 - y) + np.array(low) * y, (Q, Q, 3)).astype('uint8'); im = Image.new('RGB', (Q, Q), ink); im.paste(Image.fromarray(fill), mask=body); d = ImageDraw.Draw(im)
    within = Image.new('RGB', (Q, Q)); within.paste(im)
    for P, w in s.lines: d.line([(x * U, y_ * U) for x, y_ in P], fill=ray, width=int(w * U), joint='curve')
    for x, y_, r in s.dots: d.ellipse([(x - r) * U, (y_ - r) * U, (x + r) * U, (y_ + r) * U], fill=ray)
    inside = body.filter(ImageFilter.MinFilter(3)); out = Image.composite(im, within, inside).convert('RGBA'); out.putalpha(edge)
    a = np.asarray(out, float); a[..., :3] *= a[..., 3:] / 255; small = np.stack([np.asarray(Image.fromarray(a[..., i].astype('f')).resize((256, 256), Image.LANCZOS)) for i in range(4)], -1); al = np.clip(small[..., 3:], 0, 255); rgb = np.where(al > .5, small[..., :3] * 255 / np.maximum(al, .5), np.array(ink))
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), al], -1).astype('uint8'), 'RGBA')
if __name__ == '__main__':
    for name, make in dict(Pawn=pawn, Knight=knight, Bishop=bishop, Rook=rook, Queen=queen, King=king).items():
        for c in 'WB': draw(make, c == 'W').save(OUT / f'Icon_Chess{name}{c}.png')
