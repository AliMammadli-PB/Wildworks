"""His eyes turn like a head, not like a switch: every quick turn of the camera in a stage gets the time a head needs (about .7 s for 40 degrees, 1 s for 90), begins when it began and comes to rest a little later; what is calm stays as it is, the first and the last picture of every act stay the same.
After room_acts/live_acts/stage_acts, once (a second run changes little).   python3 Tools/grips/goz.py <in.reel> <out.reel> [act ...]"""
import sys, numpy as np
from pathlib import Path
H_ = str(Path(__file__).resolve().parent); sys.path[:0] = [H_, H_ + '/..']; import reel
FPS = 30; FAST, QUICK = 60, 105   # degrees a second: where a turn begins, what is too quick
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def rate(d): return np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1))) * FPS
def ease(d, u):   # directions of the look and of its top, one a picture
    n = len(d); v = rate(d); v[v > 1500] = 0; k = np.flatnonzero(v > FAST); seg = []
    for i in k:
        if seg and i - seg[-1][1] <= 8: seg[-1][1] = i
        else: seg.append([i, i])
    seg = [(a, b + 1, v[a:b + 1].sum() / FPS) for a, b in seg if v[a:b + 1].max() > QUICK]
    if not seg: return d, u, []
    t = np.arange(n).astype(float); a2 = np.zeros(n - 1); late = np.zeros(n); told = []
    for a, b, A in seg:
        s = (.2 + .0018 * A) * FPS; room = n - 1 - b; w = min(.8 * s, max(0, room - 1.2 * s)); mid = np.arange(n - 1) + .5; lo, hi = a + w - 3 * s, b + w + 3 * s; m = smooth((mid - lo) / (.5 * s)) * smooth((hi - mid) / (.5 * s)); a2 = np.maximum(a2, s * s * m); f = np.arange(n); late = np.maximum(late, w * smooth((f - (a - 2 * s)) / (2 * s)) * (1 - smooth((f - b - w) / max(3 * s, 1)))); told.append((a, b, A, s, w))
    src = np.clip(t - late, 0, n - 1); src = np.maximum.accumulate(src); i = np.minimum(src.astype(int), n - 2); fr = (src - i)[:, None]; out = []
    N = int(np.ceil(a2.max() / .4)); al = a2 / 2 / N; am = ((al[1:] + al[:-1]) / 2)[:, None]
    for x in (d, u):
        y = x[i] * (1 - fr) + x[i + 1] * fr; y[0], y[-1] = x[0], x[-1]
        y /= np.linalg.norm(y, axis=1, keepdims=True)
        for _ in range(N): y[1:-1] += am * (y[2:] - 2 * y[1:-1] + y[:-2]); y /= np.linalg.norm(y, axis=1, keepdims=True)   # over the ball, not through it
        out.append(y)
    d2, u2 = out; u2 = u2 - d2 * (u2 * d2).sum(1, keepdims=True); return d2, u2 / np.linalg.norm(u2, axis=1, keepdims=True), told
if __name__ == '__main__':
    R = reel.read(sys.argv[1]); R = {n: (x, r, dict(c)) for n, (x, r, c) in R.items()}; n = list(R['Things'][0]); e, to, up = (n.index(k) for k in ('eye', 'eyeto', 'eyeup'))
    for act, (T, Q, S, sh) in R['Things'][2].items():
        if sys.argv[3:] and act not in sys.argv[3:]: continue
        T = np.array(T, float); d, u = T[:, to] - T[:, e], T[:, up] - T[:, e]; ld, lu = (np.linalg.norm(x, axis=1, keepdims=True) for x in (d, u)); d, u = d / ld, u / lu
        if len(d) < 8 or rate(d).max() <= QUICK: continue
        d2, u2, told = ease(d, u)
        if not told: continue
        print(f'{act}: top {rate(d).max():.0f} -> {rate(d2).max():.0f} degrees a second;', ', '.join(f'{a / FPS:.1f} s {A:.0f} deg' for a, b, A, s, w in told)); T[:, to] = T[:, e] + d2 * ld; T[:, up] = T[:, e] + u2 * lu; R['Things'][2][act] = (T.astype(np.float32), Q, S, sh)
    print(reel.write(sys.argv[2], {n_: (x, (np.array(r)[:, :3], np.array(r)[:, 3:]), c) for n_, (x, r, c) in R.items()}), 'bytes')
