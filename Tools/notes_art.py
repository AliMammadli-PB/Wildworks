"""What Rauf and Nigar wrote, as pages to be read in the hand: Art/genesis/ui/Note_<id><AZ|EN|TR>.png from the texts of Tools/notes.json, and the
table the game shows them from (Source/Wildworks/GenesisNotes.inl). Nigar writes with a ballpoint on her knee pad, Rauf with a pencil;
the page in the mine is older and in another's hand, a fountain pen.
After Tools/island_make.py and island_map.py (the chart carries his sketch of the coast); then Tools/ui_import.py and Tools/map_import.py.   python3 Tools/notes_art.py [id ...]
The company's letters are typed, the captain keeps a ruled book, the ship's engineer writes on the back of a form.
Fonts: Bad Script, Caveat, Licorice, Oooh Baby, Square Peg and Courier Prime, all SIL Open Font License (Art/genesis/fonts)."""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
ROOT = Path(__file__).resolve().parents[1]; UI = ROOT / 'Art/genesis/ui'; FONTS = ROOT / 'Art/genesis/fonts'
notes = {n['id']: n for n in json.loads((ROOT / 'Tools/notes.json').read_text(encoding='utf-8'))}
HAND = {'N': ('BadScript-Regular.ttf', (28, 36, 74), .93), 'R': ('Caveat.ttf', (58, 56, 58), .8), 'I': ('Licorice-Regular.ttf', (34, 30, 52), .95), 'P': ('CourierPrime-Regular.ttf', (44, 46, 52), .9), 'K': ('OoohBaby-Regular.ttf', (30, 34, 66), .97), 'M': ('SquarePeg-Regular.ttf', (40, 40, 46), .9)}   # P: a machine typed it; font, what it is written with, how dark
def noise(rng, h, w, r): c = nd.zoom(nd.gaussian_filter(rng.normal(size=(h // 8 + 2, w // 8 + 2)).astype(np.float32), r), 8, order=1)[:h, :w]; return (c - c.mean()) / c.std()

def word_on(d, at, word, font):
    """The typewriter has no ə: they turned the leaf and struck an e, a taller one for the capital."""
    if font.getname()[0] != 'Courier Prime': d.text(at, word, font=font, fill=255); return
    for k, c in enumerate(word):
        x = at[0] + k * font.getlength('e')
        if c not in 'əƏ': d.text((x, at[1]), c, font=font, fill=255); continue
        big = font if c == 'ə' else font.font_variant(size=int(font.size * 1.36)); l, t, r, b = big.getbbox('e'); e = Image.new('L', (r - l, b - t), 0); ImageDraw.Draw(e).text((-l, -t), 'e', font=big, fill=255)
        d._image.paste(255, (int(x + (font.getlength('e') - e.width) / 2), int(at[1] + font.getbbox('e')[3] - e.height)), e.rotate(180))
def write(ink, text, who, at, wide, size, rng, lead=1.42, up=0., tilt=0.):
    """Puts the words down one by one, as a hand does: the line climbs a little, no two words sit quite alike. Returns where it ended."""
    font = ImageFont.truetype(str(FONTS / HAND[who][0]), size)
    if who == 'R': font.set_variation_by_axes([560])
    x, y = at; line = 0.
    for word in text.split():
        long = font.getlength(word)
        if x + long > at[0] + wide: x, y = at[0] + rng.uniform(-.12, .3) * size, y + size * lead; line = rng.uniform(-.012, .006)
        tile = Image.new('L', (int(long + size), int(size * 2.2)), 0); word_on(ImageDraw.Draw(tile), (size * .4, size * .35), word, font)
        tile = tile.rotate(math.degrees(-line) - tilt + rng.uniform(-.9, .9), Image.BICUBIC); a = np.asarray(tile, np.float32) / 255 * rng.uniform(.86, 1.)
        px, py = int(x - size * .4), int(y - size * .35 + line * (x - at[0]) - math.tan(math.radians(tilt)) * -(x - at[0]) * 0 + rng.uniform(-.035, .035) * size)
        h, w = ink.shape; a = a[max(0, -py):max(0, min(a.shape[0], h - py)), max(0, -px):max(0, min(a.shape[1], w - px))]
        part = ink[max(0, py):max(0, py) + a.shape[0], max(0, px):max(0, px) + a.shape[1]]; np.maximum(part, a, out=part)
        x += long + size * rng.uniform(.24, .34)
    return y + size * lead

def pen(paper, ink, who, rng):
    """The ink wavers, thins where the pen ran light and catches the grain of the paper."""
    h, w = ink.shape; ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    ink = nd.map_coordinates(ink, [ys + 2.2 * noise(rng, h, w, 5), xs + 2.2 * noise(rng, h, w, 5)], order=1)
    name, colour, dark = HAND[who]; grain = nd.gaussian_filter(rng.normal(size=(h, w)).astype(np.float32), .8); grain /= grain.std()
    a = ink * dark * (1 + .10 * noise(rng, h, w, 7)); a = a * np.clip(1.02 - (.05 if who == 'N' else .26) * np.maximum(0, grain), 0, 1)
    if who == 'R': a = nd.gaussian_filter(a, .7) * 1.06   # graphite is soft
    a = np.clip(a, 0, 1)[..., None]; paper[:] = paper * (1 - a) + np.array(colour, np.float32) * a

def page(rng, kind):
    """A leaf of her knee pad, 21 x 15 cm: small squares, a row of holes it was torn from along its top. 'office': the company's own paper; 'book': a page of a ruled log."""
    pad = kind not in ('office', 'book')
    W, H = 2048, 1463; ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    fibre = nd.gaussian_filter(rng.normal(size=(H, W)).astype(np.float32), (.6, 1.8)); fibre /= fibre.std()
    tone = 1 + .008 * fibre + .016 * noise(rng, H, W, 6) + .012 * noise(rng, H, W, 14)
    edge = np.minimum(np.minimum(xs, W - xs), np.minimum(ys, H - ys)); tone -= .09 * np.exp(-edge / 26)
    img = np.array([236, 231, 214], np.float32) * tone[..., None]
    pitch = 2048 / 21 / 2; rule = np.maximum(np.exp(-((xs - 60) % pitch - pitch / 2) ** 2 / 1.6), np.exp(-((ys - 90) % pitch - pitch / 2) ** 2 / 1.6)) * (ys > 150)   # five millimetres
    if not pad: rule = np.exp(-((ys - 190) % 104 - 52) ** 2 / 2.4) * (ys > 190) * (kind == 'book')
    if kind == 'office': rule = np.maximum(np.exp(-(ys - 196) ** 2 / 3), np.exp(-(ys - 204) ** 2 / 1.2)) * (xs > 170) * (xs < W - 170) * 2   # under the letterhead
    rule = rule[..., None] * (.34 + .05 * noise(rng, H, W, 9))[..., None]; img = img * (1 - rule) + np.array([134, 164, 186], np.float32) * rule
    if kind == 'rolled':   # tied up in a roll: many soft bends across it
        for k in range(9): c = W * (k + .6 + .3 * rng.random()) / 9.4; img *= (1 - .05 * np.exp(-((xs - c + 10 * np.sin(ys / 260 + k)) / 9) ** 2) + .03 * np.exp(-((xs - c - 20) / 16) ** 2))[..., None]
    else:                  # folded once and once again
        for c, axis, other in ((W / 2 + rng.uniform(-14, 14), xs, ys), (H / 2 + rng.uniform(-10, 10), ys, xs)):
            d = axis - c + 1.5 * np.sin(other / 190); img *= (1 - .15 * np.exp(-(d / 2.4) ** 2) + .05 * np.exp(-((d - 7) / 6) ** 2) - .035 * np.exp(-np.abs(d) / 40))[..., None]
    if kind not in ('dry', 'office'):      # it lay in the weather: a stain with a darker rim, some earth from a hand
        cx, cy = rng.uniform(.1, .9) * W, rng.choice([.06, .94]) * H; r = np.hypot(xs - cx, (ys - cy) * 1.3) + 46 * noise(rng, H, W, 6)
        img *= (1 - .05 * (1 / (1 + np.exp((r - 330) / 5))) - .06 * np.exp(-((r - 330) / 7) ** 2))[..., None]
        fleck = nd.gaussian_filter(rng.normal(size=(H, W)).astype(np.float32), 3.2); fleck /= fleck.std(); fleck += .8 * noise(rng, H, W, 5)   # flecks in handfuls, more of them where it was held
        dirt = np.clip((fleck - 3.1) * 1.6, 0, 1) * np.clip(1.5 - edge / 260, .15, 1) + .22 * np.clip(noise(rng, H, W, 5) - 1.2, 0, 1) * np.clip(1.4 - edge / 200, 0, 1); img = img * (1 - .55 * dirt[..., None]) + np.array([96, 74, 50], np.float32) * .55 * dirt[..., None]
    alpha = np.ones((H, W), np.float32)
    if not pad: return img, alpha
    torn = 34 + 5 * noise(rng, H, W, 2)[0] + 3 * noise(rng, H, W, 1)[1]   # the torn edge
    alpha[ys < torn[None, :]] = 0
    for c in np.arange(30, W, pitch): alpha[np.hypot(xs - c, ys - 40) < 13] = 0
    img[(ys < torn[None, :] + 9) & (alpha > 0)] = (244, 240, 230)
    return img, alpha

def chart(rng):
    """A sea chart with nothing on it but water, 60 x 45 cm; in pencil a course, a ring, and the coast as he drew it from the air."""
    W, H = 2048, 1536; img = np.asarray(Image.open(UI / 'MapPaper.png').convert('RGB').resize((W, H)), np.float32) * np.array([1.05, 1.09, 1.18], np.float32); img = np.minimum(img, 250)
    base = Image.new('L', (W * 2, H * 2), 0); d = ImageDraw.Draw(base); m = 150; blue = np.zeros((H, W), np.float32)
    small = ImageFont.truetype(str(FONTS / '../../../Art/genesis/fonts/Caveat.ttf'), 34)
    for k, g in enumerate((0, 26, 40)): d.rectangle((m + g, m + g, 2 * W - m - g, 2 * H - m - g), outline=200, width=3 if k != 1 else 2)
    n = 72
    for k in range(n):   # the minutes along the frame, black and white in turn
        for a, b, c, e in ((m + 26, m + 40, 0, 0), (2 * H - m - 40, 2 * H - m - 26, 0, 0)):
            if k % 2: x0 = m + 40 + (2 * W - 2 * m - 80) * k / n; d.rectangle((x0, a, x0 + (2 * W - 2 * m - 80) / n, b), fill=190)
        for a, b in ((m + 26, m + 40), (2 * W - m - 40, 2 * W - m - 26)):
            if k % 2 and k < 54: y0 = m + 40 + (2 * H - 2 * m - 80) * k / 54; d.rectangle((a, y0, b, y0 + (2 * H - 2 * m - 80) / 54), fill=190)
    for k in range(1, 6): x = m + (2 * W - 2 * m) * k / 6; d.line((x, m + 40, x, 2 * H - m - 40), fill=95, width=2)
    for k in range(1, 5): y = m + (2 * H - 2 * m) * k / 5; d.line((m + 40, y, 2 * W - m - 40, y), fill=95, width=2)
    deep = 2650 + 420 * noise(rng, H, W, 26) + 170 * noise(rng, H, W, 11); font = ImageFont.load_default(30)
    for gy in range(17):
        for gx in range(26):
            x, y = m + 110 + gx * 146 + rng.uniform(-44, 44) + 60 * (gy % 2), m + 110 + gy * 160 + rng.uniform(-44, 44)
            if x < 2 * W - m - 130 and y < 2 * H - m - 90 and rng.random() < .8: d.text((x, y), str(int(deep[int(y / 2), int(x / 2)] / 10) * 10 if rng.random() < .6 else int(deep[int(y / 2), int(x / 2)])), font=font, fill=165)
    print1 = np.asarray(base.resize((W, H), Image.LANCZOS), np.float32) / 255
    for level in range(1600, 3900, 400): blue = np.maximum(blue, np.exp(-((deep - level) / np.maximum(np.hypot(*np.gradient(deep)), .2) / 1.1) ** 2) * .55)
    inside = np.zeros((H, W), np.float32); inside[97:H - 97, 97:W - 97] = 1; blue *= inside
    rose = Image.new('L', (900, 900), 0); r = ImageDraw.Draw(rose)
    for rad, w in ((400, 4), (372, 2), (250, 3)): r.ellipse((450 - rad, 450 - rad, 450 + rad, 450 + rad), outline=255, width=w)
    for k in range(180): a = math.radians(2 * k); l = 28 if k % 5 == 0 else 14; r.line((450 + 372 * math.sin(a), 450 - 372 * math.cos(a), 450 + (372 + l) * math.sin(a), 450 - (372 + l) * math.cos(a)), fill=255, width=2)
    for k in range(8): a = math.radians(45 * k); q = 330 if k % 2 == 0 else 190; s = math.radians(9); r.polygon([(450 + q * math.sin(a), 450 - q * math.cos(a)), (450 + 60 * math.sin(a + s * 2.5), 450 - 60 * math.cos(a + s * 2.5)), (450, 450)], fill=230); r.polygon([(450 + q * math.sin(a), 450 - q * math.cos(a)), (450 + 60 * math.sin(a - s * 2.5), 450 - 60 * math.cos(a - s * 2.5)), (450, 450)], outline=230)
    red = np.zeros((H, W), np.float32); red[1010:1370, 170:530] = np.asarray(rose.resize((360, 360), Image.LANCZOS), np.float32) / 255
    wear = np.clip(1 - .12 * np.maximum(0, noise(rng, H, W, 3)), .5, 1)
    for a, colour, k in ((blue, (104, 150, 178), .8), (print1, (58, 60, 66), .85), (red, (168, 62, 104), .62)): a = np.clip(a * k * wear, 0, 1)[..., None]; img = img * (1 - a) + np.array(colour, np.float32) * a
    # ---- the pencil
    lead = np.zeros((H, W), np.float32); CX, CY, R = 1130, 640, 236
    sheet = Image.new('L', (W, H), 0); d = ImageDraw.Draw(sheet)
    for turn in (0, 1): d.line([(CX + (R + 7 * math.sin(3 * a + turn) + 9 * turn) * math.cos(a), CY + (R - 8 + 5 * math.cos(2 * a + 2 * turn) + 6 * turn) * math.sin(a)) for a in np.linspace(-.6 + turn, 5.9 + turn * .7, 160)], fill=215 - 40 * turn, width=4)
    d.line([(1880, 1330), (1640, 1090), (1360, 845)], fill=190, width=3)
    for k in range(1, 6): x, y = 1880 - 520 * k / 6, 1330 - 485 * k / 6; d.line((x - 9, y + 9, x + 9, y - 9), fill=190, width=3)
    isle = ROOT / 'Art/island/out'; high = np.fromfile(isle / 'height.r16', '<u2'); side = int(len(high) ** .5); high = (high.reshape(side, side)[::12, ::12].astype(np.float32) - 32768) / 1.28
    land = nd.gaussian_filter((high > json.loads((isle / 'island.json').read_text(encoding='utf-8'))['sea']).astype(np.float32), 5); land = nd.zoom(land, 330 / land.shape[0], order=1)[:330, :330]   # no more of it than one sees from a window
    slope = np.maximum(np.hypot(*np.gradient(land)), .004); rim = np.exp(-((land - .5) / slope / 1.5) ** 2)
    lead = np.asarray(sheet, np.float32) / 255; part = lead[CY - 165:CY + 165, CX - 165:CX + 165]; np.maximum(part, np.clip(rim * 1.5, 0, 1), out=part)
    return img, lead, np.ones((H, W), np.float32)

LOOK = {'orange_canopy': 'wet', 'mast': 'wet', 'blue_canopy': 'wet', 'camp': 'rolled', 'lake_house': 'dry', 'davits': 'wet', 'chart': 'chart', 'filter_key': 'wet', 'camp_cold': 'rolled', 'shift_log': 'office', 'accounts': 'office', 'transfer': 'office', 'captain': 'book', 'mechanic': 'dry'}
HEAD = {'accounts': {'az': 'MÜHASİBAT  /  daxili', 'en': 'ACCOUNTS  /  internal', 'tr': 'MUHASEBE  /  dahili'}, 'transfer': {'az': 'KÖÇÜRMƏ  /  14 may', 'en': 'TRANSFER  /  14 May', 'tr': 'HAVALE  /  14 Mayıs'}, 'shift_log': {'az': 'NÖVBƏ JURNALI', 'en': 'SHIFT LOG', 'tr': 'VARDİYA DEFTERİ'}}
if __name__ == '__main__':
    for n, (name, look) in enumerate(LOOK.items()):   # a new one goes to the end, or every leaf after it changes its stains
        if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
        for lang in ('az', 'en', 'tr'):
            rng = np.random.default_rng(40 + n); text = notes[name][lang]   # the same leaf in every language
            if look == 'chart':
                img, lead, alpha = chart(rng); write(lead, text, 'R', (1420, 400), 520, 58, rng, 1.12); pen(img, lead, 'R', rng)
            else:
                img, alpha = page(rng, look); top = 260 if len(text) < 100 else 210
                if name == 'filter_key': ink = np.zeros(alpha.shape, np.float32); write(ink, text, 'I', (170, 200), 1690, 158, rng, 1.2); pen(img, ink, 'I', rng); text = ''   # nobody signed it
                if name in HEAD: ink = np.zeros(alpha.shape, np.float32); write(ink, HEAD[name][lang], 'P', (170, 112), 1690, 62, rng); write(ink, text, 'P', (170, 340), 1690, 104 if name == 'shift_log' else 88, rng, 1.6); pen(img, ink, 'P', rng); text = ''   # typed
                if look == 'book':
                    ink = np.zeros(alpha.shape, np.float32); top = 242 + 104 - 92   # each line stands on a rule
                    for part in text.split(' / '): top = write(ink, part, 'K', (150, top), 1750, 98, rng, 104 / 98) + 104
                    pen(img, ink, 'K', rng); text = ''
                if name == 'mechanic': ink = np.zeros(alpha.shape, np.float32); write(ink, text, 'M', (170, 230), 1690, 168, rng, 1.3); pen(img, ink, 'M', rng); text = ''
                for part in filter(None, text.split(' / ')):
                    who = 'R' if part.endswith('R.') else 'N'; ink = np.zeros(alpha.shape, np.float32); size = {'N': 118, 'R': 138}[who] - (26 if len(text) > 130 else 10 if len(text) > 100 else 0)
                    both = ' / ' in text; top = write(ink, part if both else part[:-2].strip(), who, (170, top), 1690, size, rng)
                    if not both: write(ink, part[-2:], who, (1560, top - size * .25), 400, int(size * 1.25), rng)
                    pen(img, ink, who, rng); top += size * .55
            rgba = np.dstack([np.clip(img, 0, 255), np.maximum(alpha * 255, 1)]).astype(np.uint8); out = Image.fromarray(rgba, 'RGBA')
            if look != 'chart': out = out.resize((1024, 1024), Image.LANCZOS)
            else: out = out.convert('RGB')
            out.save(UI / f'Note_{name}{lang.upper()}.png')
        print(name, flush=True)
    q = lambda s: 'TEXT("%s")' % s.replace('"', '\\"')
    rows = ['\t\t{"%s",{%s}}' % (k, ','.join(q(notes[k][l]) for l in ('az', 'en', 'tr'))) for k in LOOK]
    (ROOT / 'Source/Wildworks/GenesisNotes.inl').write_text('// Written by Tools/notes_art.py from Tools/notes.json. Azerbaijani, English, Turkish.\n' + ',\n'.join(rows) + '\n', encoding='utf-8')
