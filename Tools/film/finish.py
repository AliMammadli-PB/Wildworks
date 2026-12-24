"""The finished film from the packed shots of pack.py: python Tools/film/finish.py <folder with sNN.mp4 and frames.json> <FilmAZ.wav> <out.mp4> [--stills folder]
Frames that are missing are drawn between their neighbours by optical flow. A little glow round what is bright, darker corners, fine grain; the names beside the faces, the subtitles, the title.
Needs numpy, opencv-python, Pillow and ffmpeg."""
import argparse, glob, json, subprocess
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
P = argparse.ArgumentParser(); P.add_argument('src'); P.add_argument('sound'); P.add_argument('out'); P.add_argument('--stills', default='', help='only write one picture of each shot into this folder'); P.add_argument('--crf', default='17'); A = P.parse_args()
W, H, FPS = 1920, 1080, 24; SRC = Path(A.src); PLAN = json.loads((Path(__file__).parent / 'intro.json').read_text(encoding='utf-8'))['shots']; BOOK = json.loads((SRC / 'frames.json').read_text())
fonts = glob.glob('/usr/share/fonts/**/*.[to]tf', recursive=True) + glob.glob('C:/Windows/Fonts/*.ttf'); font = lambda size, *names: ImageFont.truetype(next(p for n in names for p in fonts if Path(p).name.lower() == n.lower()), size)
BOLD, PLAIN = ('DejaVuSans-Bold.ttf', 'segoeuib.ttf'), ('DejaVuSans.ttf', 'segoeui.ttf'); COL = {'ƏLİ': (150, 215, 130), 'RAUF': (120, 175, 255), 'NİGAR': (255, 165, 95)}
SUB = {'G01': ('NİGAR', 'Əli, bəsdi daha. İş vaxtı qurtardı.', 3.), 'G02': ('ƏLİ', 'Mən hazıram. Rauf o mühərrikdən ayrılmır.', 3.5), 'G03': ('RAUF', 'Gəldim! Nigar, təyyarə hazırdı?', 2.8), 'G04': ('NİGAR', 'Hazırdı. İki gün iş yoxdu. Hara uçuruq?', 3.8), 'G05': ('ƏLİ', 'Bura. Köhnə iş yerimdi. Sakit sahildi.', 4.2),
       'G06': ('RAUF', 'Səhər balıq məndən!', 2.6), 'G07': ('NİGAR', 'Külək bizi yana atır. Aşağıda bir dənə də işıq yoxdu.', 4.2), 'G08': ('RAUF', 'Heç nə görmürəm!', 2.5), 'F09': ('NİGAR', 'Quşlar! Bərk tutunun!', 1.9), 'F10': ('NİGAR', 'Mühərrik söndü! Düşürük!', 2.1), 'D027': ('NİGAR', 'Kəməri aç! Rauf, çıx! Əli, sən də!', 2.9),
       'F11': ('NİGAR', 'Əli, tullan! Mən də arxanca gəlirəm!', 2.8), 'F12': ('ƏLİ', 'Rauf! Nigar!', 2.), 'F13': ('ƏLİ', 'Nigar?.. Rauf?.. Kimsə var?', 4.4)}
NAME = {291: ('ƏLİ', (.56, .27)), 292: ('RAUF', (.28, .30)), 293: ('NİGAR', (.21, .20))}
ease = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1., max(0., x)))
grey = lambda i: cv2.cvtColor(cv2.resize(i, (W // 2, H // 2), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
flow_ = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
def warp(i, f, t): return cv2.remap(i, X - f[..., 0] * t, Y - f[..., 1] * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def between(a, b, t, kept):
    if 'f' not in kept: g, h = grey(a), grey(b); kept['f'] = [cv2.resize(flow_.calc(p, q, None), (W, H)) * 2 for p, q in ((g, h), (h, g))]
    f, g = kept['f']; return cv2.addWeighted(warp(a, f, t), 1 - t, warp(b, g, 1 - t), t, 0)
def shot(s):
    name = f's{s["shot"]}'; have = BOOK.get(name, []); film = cv2.VideoCapture(str(SRC / f'{name}.mp4')); at, a, b, ia, ib, kept = 0, None, None, None, None, {}
    def read():
        nonlocal at
        ok, i = film.read(); at += 1
        return cv2.resize(i, (W, H), interpolation=cv2.INTER_CUBIC) if ok and i.shape[:2] != (H, W) else i if ok else None
    first = round(s.get('from', 0) * FPS) + 1
    for k in range(first, first + round(s['seconds'] * FPS)):
        if not have: yield np.zeros((H, W, 3), np.uint8); continue
        while b is None or (ib < k and at < len(have)):
            a, ia = b, ib; b, ib = read(), have[at - 1]; kept = {}
        yield b if ib <= k or a is None or ia >= k else a if ia == k else between(a, b, (k - ia) / (ib - ia), kept)
edge = np.clip(((X[::4, ::4] - W / 2) / (W / 2)) ** 2 + ((Y[::4, ::4] - H / 2) / (H / 2)) ** 2 - .5, 0, 1); VIG = cv2.merge([np.uint8(cv2.resize(255 * (1 - .22 * edge), (W, H)))] * 3)
rng = np.random.default_rng(1); GRAIN = [np.uint8(np.clip(rng.normal(128, 5, (H, W)), 0, 255)) for _ in range(8)]; GRAIN = [cv2.merge([g] * 3) for g in GRAIN]
def look(i, k):
    small = cv2.resize(i, (W // 4, H // 4), interpolation=cv2.INTER_AREA); hot = cv2.subtract(small, (205, 205, 205, 0)); glow = cv2.addWeighted(cv2.GaussianBlur(hot, (0, 0), 5), .45, cv2.GaussianBlur(hot, (0, 0), 22), .55, 0); i = cv2.add(i, cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR)); i = cv2.multiply(i, VIG, scale=1 / 255.); return cv2.addWeighted(i, 1., GRAIN[k % 8], 1., -128)
def drawn(kind, arg):
    im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im)
    if kind == 'sub':   # read on a telephone too: 5 % of the height, two lines when it is long
        w, t = arg; f, g = font(50, *BOLD), font(56, *PLAIN); head = d.textlength(w + ':  ', f); words, rows = t.split(), [t]
        if head + d.textlength(t, g) > W * .62: k = min(range(1, len(words)), key=lambda k: abs(head + d.textlength(' '.join(words[:k]), g) - d.textlength(' '.join(words[k:]), g))); rows = [' '.join(words[:k]), ' '.join(words[k:])]
        wide = [d.textlength(r, g) + (head if k == 0 else 0) for k, r in enumerate(rows)]; low = H - 92; top = low - 68 * (len(rows) - 1); d.rounded_rectangle((W / 2 - max(wide) / 2 - 32, top - 46, W / 2 + max(wide) / 2 + 32, low + 46), 16, (8, 10, 14, 190))
        for k, r in enumerate(rows): x = (W - wide[k]) / 2; k or d.text((x, top), w + ':', COL[w], f, 'lm'); d.text((x + (0 if k else head), top + 68 * k), r, (250, 250, 248), g, 'lm')
    elif kind == 'name': w, (x, y) = arg; f = font(68, *BOLD); d.text((x * W, y * H), w, COL[w], f, 'lm', stroke_width=4, stroke_fill=(10, 12, 16)); d.line((x * W, y * H + 50, x * W + d.textlength(w, f), y * H + 50), COL[w], 6)
    else: f = font(128, 'DejaVuSansCondensed-Bold.ttf', *BOLD); word = 'WILDWORKS'; gap = 22; x = (W - sum(d.textlength(c, f) + gap for c in word) + gap) / 2; [(d.text((x + sum(d.textlength(c, f) + gap for c in word[:k]), H * .30), c, (246, 245, 238), f, 'lm', stroke_width=2, stroke_fill=(24, 30, 36))) for k, c in enumerate(word)]
    a = np.asarray(im); ys, xs = np.nonzero(a[..., 3]); box = slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1); return box, a[box][..., 2::-1].astype(np.float32), a[box][..., 3:].astype(np.float32) / 255
made = {}
def lay(i, kind, arg, much):
    if much <= 0: return
    box, c, a = made.setdefault(f'{kind}{arg}', None) or made.update({f'{kind}{arg}': drawn(kind, arg)}) or made[f'{kind}{arg}']; i[box] = np.uint8(i[box] * (1 - a * much) + c * a * much)
def finished():
    n = 0
    for s in PLAN:
        for k, i in enumerate(shot(s)):
            t, u, long, no = n / FPS, k / FPS, s['seconds'], s['shot']; i = look(i, n)
            if no in NAME: lay(i, 'name', NAME[no], ease((u - .5) / .4) * ease((long - u) / .3))
            if no == 299: lay(i, 'title', 0, ease((u - 5) / 1.2))
            for line, x in s['lines']: w, text, last = SUB[line]; x - .05 <= t <= x + last + .25 and lay(i, 'sub', (w, text), 1.)
            fade = {291: ease(u / .8), 516: 1 - ease((u - 2.05) / .3), 298: ease((u - .3) / 1.2), 299: ease((long - u) / 1.)}.get(no, 1.); yield s, k, i if fade == 1 else cv2.convertScaleAbs(i, alpha=fade); n += 1
if A.stills:
    out = Path(A.stills); out.mkdir(parents=True, exist_ok=True)
    for s, k, i in finished(): k == int(s['seconds'] * FPS * .62) and cv2.imwrite(str(out / f's{s["shot"]}.jpg'), i, [cv2.IMWRITE_JPEG_QUALITY, 93])
else:
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', A.sound, '-c:v', 'libx264', '-crf', A.crf, '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', A.out], stdin=subprocess.PIPE)
    for _, _, i in finished(): ff.stdin.write(i.tobytes())
    ff.stdin.close(); print('ffmpeg', ff.wait())
