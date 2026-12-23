"""The whole film from the frames that are there: python Tools/film/tween.py <packed> <out> [shot,shot] [--draft <folder with sNN of small pictures>]
<packed>: what pack.py wrote. The frames between are drawn from their two neighbours by optical flow; where the flow does not hold, the nearer one stands. A shot with no frame at all is taken from the draft, made large. Writes sNN/%04d.jpg for every frame of intro.json."""
import cv2, json, sys, numpy as np
from pathlib import Path
arg = sys.argv[1:]; draft = Path(arg.pop(arg.index('--draft') + 1)) if '--draft' in arg else None; arg = [a for a in arg if a != '--draft']; src, out = Path(arg[0]), Path(arg[1]); only = {int(x) for x in arg[2].split(',')} if len(arg) > 2 else None
W, H, FPS = 1920, 1080, 24; book = json.loads((src / 'frames.json').read_text()) if (src / 'frames.json').exists() else {}; cv2.setNumThreads(1); dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); Y, X = np.mgrid[0:H, 0:W].astype('f4')
def flow(a, b): s = lambda q: cv2.resize(cv2.cvtColor(q, cv2.COLOR_BGR2GRAY), (W // 2, H // 2), interpolation=cv2.INTER_AREA); return cv2.resize(dis.calc(s(a), s(b), None), (W, H)) * 2
def warp(im, fl, t): return cv2.remap(im, X - fl[..., 0] * t, Y - fl[..., 1] * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def pictures(n):   # (number, picture) one after another
    k = book.get(f's{n:02d}')
    if k:
        v = cv2.VideoCapture(str(src / f's{n:02d}.mp4'))
        for q in k:
            ok, im = v.read()
            if not ok: break
            yield q, im if im.shape[:2] == (H, W) else cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4)
    elif draft:
        for p in sorted((draft / f's{n:02d}').glob('[0-9]*.png')): yield int(p.stem), cv2.resize(cv2.imread(str(p)), (W, H), interpolation=cv2.INTER_LANCZOS4)
for s in json.loads((Path(__file__).parent / 'intro.json').read_text(encoding='utf-8'))['shots']:
    n = s['shot']
    if only and n not in only: continue
    o = out / f's{n:02d}'; o.mkdir(parents=True, exist_ok=True); first = round(s.get('from', 0) * FPS) + 1; last = first + round(s['seconds'] * FPS) - 1; save = lambda j, im: cv2.imwrite(str(o / f'{j:04d}.jpg'), im, [1, 96]); had = None; held = made = real = 0
    for k, im in pictures(n):
        if k > last and had and had[0] >= last: break
        real += 1; first <= k <= last and save(k, im)
        if had is None: [save(j, im) for j in range(first, k)]
        elif k - had[0] > 1:
            a, was = had; f, b = flow(was, im), flow(im, was); e = cv2.absdiff(warp(was, f, 1), im).max(2); M = (e > 28).astype('f4'); bad = float(M.mean()); held += bad > .06; M = np.ones_like(M) if bad > .06 else np.clip(cv2.GaussianBlur(cv2.dilate(M, np.ones((15, 15), 'u1')), (0, 0), 8) * 1.3, 0, 1); M = M[..., None]
            for j in range(a + 1, k):
                t = (j - a) / (k - a); r = cv2.addWeighted(warp(was, f, t), 1 - t, warp(im, b, 1 - t), t, 0); near = was if t <= .5 else im; first <= j <= last and save(j, (r * (1 - M) + near * M).astype('u1')); made += 1
        had = (k, im)
    if had: [save(j, had[1]) for j in range(had[0] + 1, last + 1)]
    print(n, 'rendered', real, 'between', made, 'held', held, '' if f's{n:02d}' in book else 'FROM THE DRAFT' if had else 'NOTHING', flush=True)
