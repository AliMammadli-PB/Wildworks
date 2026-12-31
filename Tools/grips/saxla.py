"""His eyes stay where they came to: a glance that was over in a fifth of a second becomes one of a second. Time is put into an act where the camera stands: the look keeps still, the people breathe on (their time swings
once there and back, or, where somebody is in the middle of a movement, runs slower), and all that follows comes later. What is held how long stands in Art/genesis/stages/held.json: {stage: {act: [[second of the film,
seconds more], ...]}}; later() tells when a second of the film comes now: room_set.py asks it for the sounds, story_lines.py for the words. The very last on a reel, once: "frames" of held.json is how long the act was, and what is longer already is left alone.
   python3 Tools/grips/saxla.py <stage ...>"""
import sys, json, numpy as np
from pathlib import Path
H_ = Path(__file__).resolve().parent; ROOT = H_.parents[1]; sys.path[:0] = [str(H_.parent)]
FPS, EASE = 30, .35; FILE = ROOT / 'Art/genesis/stages/held.json'
def table(): return json.loads(FILE.read_text(encoding='utf-8')) if FILE.exists() else {}
def step(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def look(n, at, more):   # the picture of the old act for every one of the new, while the look stands
    t = np.arange(n + more + 1.); e = EASE * FPS; L = more + e; a = max(at - L / 2 + more / 2, 0); v = 1 - np.minimum(step((t - a) / e), step((a + L - t) / e)); v = v[:-1]; s = np.r_[0, np.cumsum(v)]; s = s[:n + more]
    return s * (n - 1) / s[-1] if s[-1] > 0 else s
def bodies(n, at, more, calm):
    t = np.arange(n + more, dtype=float); L = more if calm else 2 * more / .55; a = np.clip(at + more / 2 - L / 2, 0, max(0, n + more - 1 - L)); x = np.clip((t - a) / L, 0, 1)
    if calm: return np.where(t < a, t, np.where(t > a + L, t - more, a + L / (2 * np.pi) * np.sin(2 * np.pi * x)))
    return t - more * (x - np.sin(2 * np.pi * x) / (2 * np.pi))
def through(outer, s): return np.interp(s, np.arange(len(outer)), outer)
def plan(n, holds, busy):
    c = b = np.arange(n, dtype=float); how, both = {}, []
    for at, more in sorted(holds, reverse=True): c = through(c, look(len(c), at * FPS, int(round(more * FPS))))
    for at, more in sorted(holds):   # two that follow at once are one for the bodies, or they would all but stop
        calm = busy(at) < 25; m = int(round(more * FPS)); how[at] = 'breathes' if calm else 'slower'
        if both and not calm and not both[-1][2] and at - both[-1][3] < 1.6: a, w = both[-1][:2]; both[-1] = [(a * w + at * FPS * m) / (w + m), w + m, False, at]
        else: both.append([at * FPS, m, calm, at])
    for at, m, calm, _ in reversed(both): b = through(b, bodies(len(b), at, m, calm))
    return c, b, [how[a] for a, _ in holds]
def later(stage, act, t, tab={}):
    h = (tab or table()).get(stage, {}).get(act)
    if not h: return t
    n = h['frames']; _, b, _ = plan(n, h['holds'], lambda at: 0 if h['how'][[x[0] for x in h['holds']].index(at)] == 'breathes' else 99); k = np.flatnonzero(b <= t * FPS + 1e-6); i = k[-1] if len(k) else 0
    if i + 1 >= len(b): return round(i / FPS + max(0, t - (n - 1) / FPS), 3)
    return round((i + (t * FPS - b[i]) / max(b[i + 1] - b[i], 1e-6)) / FPS, 3)
def at_(a, s, near=None):
    a = np.asarray(a, float); i = np.minimum(s.astype(int), len(a) - 2); f = (s - i).reshape(-1, *[1] * (a.ndim - 1)); return a[i], a[i + 1], f
def take(T, Q, S, s):
    a, b, f = at_(S, s); gone = (np.abs(a) < 1e-3) | (np.abs(b) < 1e-3); S2 = a * (1 - f) + b * f; ta, tb, f = at_(T, s); jump = gone | (np.linalg.norm(tb - ta, axis=-1) > 30); T2 = ta * (1 - f) + tb * f
    qa, qb, f = at_(Q, s); qb = qb * np.where((qa * qb).sum(-1, keepdims=True) < 0, -1, 1); Q2 = qa * (1 - f) + qb * f; Q2 /= np.maximum(np.linalg.norm(Q2, axis=-1, keepdims=True), 1e-9)
    k = np.minimum(np.round(s).astype(int), len(T) - 1)
    for new, old in ((T2, T), (Q2, Q), (S2, S)): new[jump] = np.asarray(old, float)[k][jump]
    return T2.astype(np.float32), Q2.astype(np.float32), S2.astype(np.float32)
if __name__ == '__main__':
    import reel
    tab = table()
    for st in sys.argv[1:]:
        p = ROOT / f'Content/Genesis/Stages/{st}.reel'; R = {k: (x, r, dict(c)) for k, (x, r, c) in reel.read(str(p)).items()}; things = list(R['Things'][0]); eye = [things.index(k) for k in ('eye', 'eyeto', 'eyeup')]
        for act, h in tab.get(st, {}).items():
            n = len(R['Things'][2][act][0]); more = sum(int(round(m * FPS)) for _, m in h['holds'])
            if h.get('frames') and n != h['frames']: print(st, act, 'is held already' if n == h['frames'] + more else f'has {n} pictures, not {h["frames"]}: look'); continue
            def busy(at):
                worst = 0; i0, i1 = max(0, int(at * FPS) - 10), min(n - 1, int(at * FPS) + 10)
                for who, (names, _, acts) in R.items():
                    if act not in acts or who == 'Things' or any(k in who for k in ('Hair', 'Scarf', 'Shade')): continue
                    Q = np.asarray(acts[act][1], float)
                    use = [i for i, k in enumerate(names) if k.startswith(('upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'spine')) and 'twist' not in k]; q = Q[i0:i1 + 1][:, use]; v = 2 * np.degrees(np.arccos(np.clip(np.abs((q[5:] * q[:-5]).sum(-1)), 0, 1))) * FPS / 5; worst = max(worst, v.max())
                return worst
            c, b, how = plan(n, h['holds'], busy); h['frames'], h['how'] = n, how; print(st, act, f'slowest {np.diff(b)[np.diff(b) > 0].min():.2f}' if 'slower' in how else '', f'{n / FPS:.1f} -> {len(b) / FPS:.1f} s;', ', '.join(f'{a:.1f} s +{m:.1f} ({w}, {busy(a):.0f} deg/s)' for (a, m), w in zip(h['holds'], how)))
            for who, (names, rest, acts) in R.items():
                if act not in acts: continue
                T, Q, S, sh = acts[act]; T2, Q2, S2 = take(T, Q, S, b)
                if who == 'Things':   # the eye itself goes with his head; where it looks stands
                    T = np.asarray(T, float); e, to, up = eye; T3 = take(T, Q, S, c)[0]
                    for k in (to, up): T2[:, k] = T2[:, e] + T3[:, k] - T3[:, e]
                acts[act] = (T2, Q2, S2, {k: np.interp(b, np.arange(n), np.asarray(v, float)).astype(np.float32) for k, v in (sh or {}).items()})
        print(reel.write(str(p), {k: (x, (np.array(r)[:, :3], np.array(r)[:, 3:]), c) for k, (x, r, c) in R.items()}), 'bytes')
    FILE.write_text('{\n' + ',\n'.join(f'  "{s}": ' + json.dumps(a) for s, a in tab.items()) + '\n}\n', encoding='utf-8')
