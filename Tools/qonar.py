"""His eyes come to rest: an act that ended while he still turned his head (the loop after it then stood still at once, or was whipped to in a third of a second) gets the time to turn to where the loop begins, and to stop there.
The other way round (from): an act that began with his head already half turned lets him turn there from where the loop before it left him; what is heard and done in it keeps its time.
And level: no picture leans more than nine degrees (he does not put his head on his shoulder to look at a switch), but where he looks at his feet.
python3 Tools/qonar.py <stage> [from] <act> <loop> [...pairs]    python3 Tools/qonar.py <stage> level
<act>:<seconds> after from: straight to where he looks then, and as long about it. slow <act>:<from>:<to> <rate>: these seconds of an act go by slower, everybody in them and what is heard later too.
calm <act>:<from>:<to> <seconds>: between these he does not dart from one thing to the next, his look goes the way of its middle over so long; nobody else is moved.
higher <act>:<from>:<to> <degrees>: between these he looks so much higher (a head stood out of the picture).
straight <act>:<from>:<to>: he looks at nothing else on the way from the one to the other.    Once, after Tools/hamar.py; then Tools/room_set.py."""
import json, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, reel; from scipy.ndimage import gaussian_filter1d
ROOT = Path(__file__).resolve().parents[1]; FPS = 30; QUICK = 62.; unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
def quintic(s, v0, d):   # 0 to 1 over s 0..1, begins with v0 (share a second, d seconds long) and stands at the end
    a = v0 * d; return a * s + (10 - 6 * a) * s ** 3 + (8 * a - 15) * s ** 4 + (6 - 3 * a) * s ** 5
def slerp(p, q, w, look=False): q = np.where((p * q).sum(-1, keepdims=True) < 0, -q, q) if not look else q; o = np.arccos(np.clip((p * q).sum(-1, keepdims=True), -1, 1)); s = np.sin(o); near = s < 1e-5; s = np.where(near, 1, s); return unit(np.where(near, p + (q - p) * w, np.sin((1 - w) * o) / s * p + np.sin(w * o) / s * q))
def lean(w, u): r = unit(np.cross(w, [0, 0, 1.])); return np.arctan2((u * r).sum(-1), (u * np.cross(r, w)).sum(-1))   # his head stays as level as it was
def begins(stage, pairs):
    P = ROOT / f'Content/Genesis/Stages/{stage}.reel'; R = reel.read(P); n = R['Things'][0]; ey, to, up = (n.index(k) for k in ('eye', 'eyeto', 'eyeup')); turn = lambda w: np.degrees(np.arccos(np.clip((w[1:] * w[:-1]).sum(1), -1, 1))) * FPS
    for act, loop in pairs:
        act, *long = act.split(':'); T, L = (np.asarray(R['Things'][2][k][0], float).copy() for k in (act, loop)); e, w, u = T[:, ey].copy(), unit(T[:, to] - T[:, ey]), unit(T[:, up] - T[:, ey]); far = np.linalg.norm(T[:, to] - T[:, ey], axis=1, keepdims=True); tall = np.linalg.norm(T[:, up] - T[:, ey], axis=1, keepdims=True)
        eb, wb, ub = L[0, ey], unit(L[0, to] - L[0, ey]), unit(L[0, up] - L[0, ey]); ease = lambda d: (lambda s: s ** 3 * (10 - 15 * s + 6 * s * s))(np.clip(np.arange(len(T)) / (d * FPS), 0, 1))[:, None]; led = lambda d: slerp(np.repeat(wb[None], len(w), 0), w, ease(d), True); most = lambda d: turn(led(d))[:int(d * FPS) + 3].max()
        if long: k = int(float(long[0]) * FPS); w[:k], u[:k] = w[k], u[k]   # straight there, whatever he glanced at on the way
        d = float(long[0]) if long else min((x / 10 for x in range(8, 22) if x / 10 < len(T) / FPS), key=lambda d: max(most(d), QUICK + 6) + d); g, h = ease(d), ease(min(d, .9)); W = led(d); c = lean(wb, ub) + (lean(w, u)[:, None] - lean(wb, ub)) * g; r = unit(np.cross(W, [0, 0, 1.])); far = np.linalg.norm(L[0, to] - L[0, ey]) * (1 - g) + far * g
        for b, (names, _, acts) in R.items():
            if act not in acts or loop not in acts: continue
            a, q = acts[act], acts[loop]; t, z = (np.asarray(a[i], float) for i in (0, 2)); t0, z0 = (np.asarray(q[i], float)[:1] for i in (0, 2)); m = h[..., None]; gone = np.linalg.norm(t[:1] - t0, axis=-1, keepdims=True) > 60 if b == 'Things' else np.zeros((1, 1, 1), bool)
            r1 = np.asarray(a[1], float); x = np.where(gone, t, t0 + (t - t0) * m); y = np.where(gone, r1, slerp(np.repeat(np.asarray(q[1], float)[:1], len(t), 0), r1, m)); hidden = (z0 < .01) | (z < .01); acts[act] = (x.astype(np.float32), y.astype(np.float32), np.where(hidden, z, z0 + (z - z0) * h).astype(np.float32), {k: (float(q[3][k][0]) * (1 - h[:, 0]) + np.asarray(v, float) * h[:, 0]).astype(np.float32) if k in q[3] else v for k, v in a[3].items()})
        x = R['Things'][2][act]; T = np.asarray(x[0], float).copy(); E = eb + (e - eb) * g; T[:, ey], T[:, to], T[:, up] = E, E + W * far, E + (np.cross(r, W) * np.cos(c) + r * np.sin(c)) * tall; R['Things'][2][act] = (T.astype(np.float32), *x[1:]); print(f'{stage} {act}: begins {np.degrees(np.arccos(np.clip(w[0] @ wb, -1, 1))):.0f} degrees away, there after {d:.1f} s, quickest {most(d):.0f} degrees a second (was {turn(w)[:int(d * FPS) + 3].max():.0f} after a leap)')
    reel.write(P, {b: (q[0], (np.array(q[1])[:, :3], np.array(q[1])[:, 3:]), q[2]) for b, q in R.items()})
def slow(stage, pairs):
    P = ROOT / f'Content/Genesis/Stages/{stage}.reel'; R = reel.read(P); F = ROOT / f'Art/genesis/stages/{stage}/acts.json'; was = F.read_text(encoding='utf-8'); J = json.loads(was)
    for of, rate in pairs:
        act, t0, t1 = of.split(':'); N = len(R['Things'][2][act][0]); t = np.arange(N) / FPS; edge = lambda x: 1 / (1 + np.exp(-x / .07)); v = 1 - (1 - float(rate)) * edge(t - float(t0)) * edge(float(t1) - t); new = np.r_[0, np.cumsum(2 / (v[1:] + v[:-1]))] / FPS; M = int(round(new[-1] * FPS)) + 1; x = np.interp(np.arange(M) / FPS, new, np.arange(N)); i = np.minimum(x.astype(int), N - 2); f = (x - i)[:, None]
        for b, (names, _, acts) in R.items():
            if act not in acts: continue
            T, Q, S, sh = acts[act]; T, Q, S = (np.asarray(k, float) for k in (T, Q, S)); jump = np.linalg.norm(T[i + 1] - T[i], axis=-1, keepdims=True) > 25; g = np.where(jump, f[..., None] > .5, f[..., None]); hid = (S[i] < .01) | (S[i + 1] < .01)
            acts[act] = ((T[i] + (T[i + 1] - T[i]) * g).astype(np.float32), slerp(Q[i], Q[i + 1], g).astype(np.float32), np.where(hid, S[i], S[i] + (S[i + 1] - S[i]) * f).astype(np.float32), {k: np.interp(x, np.arange(N), np.asarray(y, float)).astype(np.float32) for k, y in sh.items()})
        a = J['acts'][act]; a['long'] = round((M - 1) / FPS, 3); a['sounds'] = [[k[0], round(float(np.interp(k[1], t, new)), 3), *k[2:]] for k in a['sounds']]; print(f'{stage} {act}: {(N - 1) / FPS:.2f} s, now {(M - 1) / FPS:.2f}')
    reel.write(P, {b: (q[0], (np.array(q[1])[:, :3], np.array(q[1])[:, 3:]), q[2]) for b, q in R.items()}); F.write_text(json.dumps(J, ensure_ascii=False, separators=(', ', ': ') if '": ' in was else (',', ':')), encoding='utf-8')
def calm(stage, pairs):
    P = ROOT / f'Content/Genesis/Stages/{stage}.reel'; R = reel.read(P); n, _, acts = R['Things']; ey, to, up = (n.index(k) for k in ('eye', 'eyeto', 'eyeup')); most = lambda w, i, j: (np.degrees(np.arccos(np.clip((w[1:] * w[:-1]).sum(1), -1, 1))) * FPS)[i:j].max()
    for of, wide in pairs:
        act, t0, t1 = of.split(':'); x = acts[act]; T = np.asarray(x[0], float).copy(); i, j = int(float(t0) * FPS), int(float(t1) * FPS); m = np.zeros(len(T)); m[i:j] = 1; m = np.clip(gaussian_filter1d(m, 4.), 0, 1)[:, None]; W = T[:, to] - T[:, ey]; far = np.linalg.norm(W, axis=1, keepdims=True); w = W / far; U = T[:, up] - T[:, ey]; tall = np.linalg.norm(U, axis=1, keepdims=True); c = lean(w, U / tall)[:, None]; g = lambda v: gaussian_filter1d(v, float(wide) * FPS, axis=0, mode='nearest')
        w2 = unit(w + (unit(g(w)) - w) * m); c2 = c + (g(c) - c) * m; r = unit(np.cross(w2, [0, 0, 1.])); T[:, to] = T[:, ey] + w2 * far; T[:, up] = T[:, ey] + (np.cross(r, w2) * np.cos(c2) + r * np.sin(c2)) * tall; acts[act] = (T.astype(np.float32), *x[1:]); print(f'{stage} {act} {t0}-{t1}: quickest {most(w, i, j):.0f}, now {most(w2, i, j):.0f} degrees a second, at most {np.degrees(np.arccos(np.clip((w * w2).sum(1), -1, 1))).max():.0f} degrees beside where he looked')
    reel.write(P, {b: (q[0], (np.array(q[1])[:, :3], np.array(q[1])[:, 3:]), q[2]) for b, q in R.items()})
def straight(stage, spans):
    P = ROOT / f'Content/Genesis/Stages/{stage}.reel'; R = reel.read(P); n, _, acts = R['Things']; ey, to, up = (n.index(k) for k in ('eye', 'eyeto', 'eyeup')); most = lambda w, i, j: (np.degrees(np.arccos(np.clip((w[1:] * w[:-1]).sum(1), -1, 1))) * FPS)[i:j].max()
    for of in spans:
        act, t0, t1 = of.split(':'); x = acts[act]; T = np.asarray(x[0], float).copy(); i, j = int(float(t0) * FPS), int(float(t1) * FPS); W, U = T[:, to] - T[:, ey], T[:, up] - T[:, ey]; far, tall = (np.linalg.norm(v, axis=1, keepdims=True) for v in (W, U)); w = W / far; c = lean(w, U / tall)[:, None]; s = (np.arange(j - i + 1) / (j - i))[:, None]
        def way(v): a, z, va, vz = v[i], v[j], (v[i + 1] - v[i - 1]) / 2 * (j - i), (v[j + 1] - v[j - 1]) / 2 * (j - i); return (2 * s ** 3 - 3 * s ** 2 + 1) * a + (s ** 3 - 2 * s ** 2 + s) * va + (3 * s ** 2 - 2 * s ** 3) * z + (s ** 3 - s ** 2) * vz
        w2, c2 = w.copy(), c.copy(); w2[i:j + 1] = unit(way(w)); c2[i:j + 1] = way(c); r = unit(np.cross(w2, [0, 0, 1.])); T[:, to] = T[:, ey] + w2 * far; T[:, up] = T[:, ey] + (np.cross(r, w2) * np.cos(c2) + r * np.sin(c2)) * tall; acts[act] = (T.astype(np.float32), *x[1:]); print(f'{stage} {of}: quickest {most(w, i, j):.0f}, now {most(w2, i, j):.0f} degrees a second')
    reel.write(P, {b: (q[0], (np.array(q[1])[:, :3], np.array(q[1])[:, 3:]), q[2]) for b, q in R.items()})
def higher(stage, pairs):
    P = ROOT / f'Content/Genesis/Stages/{stage}.reel'; R = reel.read(P); n, _, acts = R['Things']; ey, to, up = (n.index(k) for k in ('eye', 'eyeto', 'eyeup'))
    for of, by in pairs:
        act, t0, t1 = of.split(':'); x = acts[act]; T = np.asarray(x[0], float).copy(); t = np.arange(-60, len(T) + 60) / FPS; m = gaussian_filter1d(((t >= float(t0)) & (t <= float(t1))).astype(float), 7.)[60:-60]; a = np.radians(float(by)) * m[:, None]; W, U = T[:, to] - T[:, ey], T[:, up] - T[:, ey]; far, tall = (np.linalg.norm(v, axis=1, keepdims=True) for v in (W, U)); w, u = W / far, U / tall; u = unit(u - w * (u * w).sum(1, keepdims=True))
        T[:, to] = T[:, ey] + (w * np.cos(a) + u * np.sin(a)) * far; T[:, up] = T[:, ey] + (u * np.cos(a) - w * np.sin(a)) * tall; acts[act] = (T.astype(np.float32), *x[1:])
    reel.write(P, {b: (q[0], (np.array(q[1])[:, :3], np.array(q[1])[:, 3:]), q[2]) for b, q in R.items()})
def level(stage, pairs, most=9.):
    P = ROOT / f'Content/Genesis/Stages/{stage}.reel'; R = reel.read(P); n, _, acts = R['Things']; ey, to, up = (n.index(k) for k in ('eye', 'eyeto', 'eyeup'))
    for act, x in acts.items():
        T = np.asarray(x[0], float).copy(); w, u = unit(T[:, to] - T[:, ey]), T[:, up] - T[:, ey]; tall = np.linalg.norm(u, axis=1, keepdims=True); c = np.degrees(lean(w, unit(u))); k = np.clip((np.degrees(np.arcsin(w[:, 2])) + 62) / 12, 0, 1); c2 = np.radians(c + (most * np.tanh(c / most) - c) * k)[:, None]
        if abs(c).max() < 4: continue
        r = unit(np.cross(w, [0, 0, 1.])); T[:, up] = T[:, ey] + (np.cross(r, w) * np.cos(c2) + r * np.sin(c2)) * tall; acts[act] = (T.astype(np.float32), *x[1:]); print(f'{stage} {act}: leant {abs(c).max():.0f}, now {np.degrees(abs(c2)).max():.0f} degrees')
    reel.write(P, {b: (q[0], (np.array(q[1])[:, :3], np.array(q[1])[:, 3:]), q[2]) for b, q in R.items()})
def main(stage, pairs):
    P = ROOT / f'Content/Genesis/Stages/{stage}.reel'; R = reel.read(P); n = R['Things'][0]; ey, to, up = (n.index(k) for k in ('eye', 'eyeto', 'eyeup')); F = ROOT / f'Art/genesis/stages/{stage}/acts.json'; was = F.read_text(encoding='utf-8'); J = json.loads(was)
    for act, loop in pairs:
        T, L = (np.asarray(R['Things'][2][k][0], float) for k in (act, loop)); e, w, u = T[:, ey], unit(T[:, to] - T[:, ey]), unit(T[:, up] - T[:, ey]); far = np.linalg.norm(T[:, to] - T[:, ey], axis=1); tall = np.linalg.norm(T[:, up] - T[:, ey], axis=1).mean()
        eb, wb, ub = L[0, ey], unit(L[0, to] - L[0, ey]), unit(L[0, up] - L[0, ey]); v = np.degrees(np.arccos(np.clip((w[1:] * w[:-1]).sum(1), -1, 1))) * FPS; k = len(w) - 1
        while k > 0 and v[k - 1] > 14 and np.degrees(np.arccos(np.clip(w[k] @ wb, -1, 1))) < 100: k -= 1   # from here on he turns
        k = max(k, 1); way = np.degrees(np.arccos(np.clip(w[k] @ wb, -1, 1))); axis = unit(wb - w[k] * (w[k] @ wb)); v0 = max(0., float((w[k] - w[k - 1]) @ axis)) * FPS / max(np.radians(way), 1e-3); d = max(.6, 1.875 * way / QUICK / (1 + .12 * v0), (len(w) - 1 - k) / FPS + .5); more = int(np.ceil(k + d * FPS)) - (len(w) - 1); d = (len(w) - 1 + more - k) / FPS
        s = np.arange(1, len(w) + more - k) / (len(w) - 1 + more - k); g = quintic(s, min(v0, 1.6 / d), d); N = len(w) + more
        for b, (names, _, acts) in R.items():   # everybody goes on into the loop
            if act not in acts: continue
            a = acts[act]; q = acts.get(loop, a); m = len(q[0]); j = np.arange(more) % m if loop in acts else np.full(more, len(a[0]) - 1); src = [np.asarray(q[i], float)[j] for i in (0, 1, 2)]; last = [np.asarray(a[i], float)[-1:] for i in (0, 1, 2)]; prev = [np.asarray(a[i], float)[-2:-1] for i in (0, 1)]; on = (3. * (1 - np.exp(-np.arange(1, more + 1) / 3.)))[:, None, None]; mix = np.clip(np.arange(1, more + 1) / min(more, 18), 0, 1); mix = (mix * mix * (3 - 2 * mix))[:, None, None]
            gone = np.linalg.norm(src[0] - last[0], axis=-1, keepdims=True) > 60 if b == 'Things' else np.zeros((1, 1, 1), bool)   # what is set down somewhere else does not fly there
            leap = np.linalg.norm(last[0] - prev[0], axis=-1, keepdims=True) > 8; went = last[0] + np.where(leap, 0, last[0] - prev[0]) * on; far1 = slerp(np.repeat(prev[1], more, 0), np.repeat(last[1], more, 0), 1 + on)   # what moves runs out, it does not stop dead
            t = np.where(gone, src[0], went + (src[0] - went) * mix); r = np.where(gone, src[1], slerp(far1, src[1], mix)); z = np.where((last[2] < .01) | (src[2] < .01), src[2], last[2] + (src[2] - last[2]) * mix[..., 0]); sh = {}
            for name, x in a[3].items(): y = np.asarray(q[3][name], float)[j] if name in q[3] else np.full(more, float(x[-1])); sh[name] = np.r_[np.asarray(x, float), float(x[-1]) + (y - float(x[-1])) * mix[:, 0, 0]].astype(np.float32)
            acts[act] = (np.r_[np.asarray(a[0], float), t].astype(np.float32), np.r_[np.asarray(a[1], float), r].astype(np.float32), np.r_[np.asarray(a[2], float), z].astype(np.float32), sh)
        T = np.asarray(R['Things'][2][act][0], float).copy(); W = slerp(np.repeat(w[k][None], N - k - 1, 0), np.repeat(wb[None], N - k - 1, 0), g[:, None], True); E = e[k] + (eb - e[k]) * quintic(s, 0., d)[:, None] + (e[k] - e[k - 1]) * FPS * d * (s - 6 * s ** 3 + 8 * s ** 4 - 3 * s ** 5)[:, None]
        c = (lean(w[k], u[k]) + (lean(wb, ub) - lean(w[k], u[k])) * g)[:, None]; r = unit(np.cross(W, [0, 0, 1.])); U = np.cross(r, W) * np.cos(c) + r * np.sin(c); D = (far[k] + (np.linalg.norm(L[0, to] - L[0, ey]) - far[k]) * s)[:, None]; T[k + 1:, ey], T[k + 1:, to], T[k + 1:, up] = E, E + W * D, E + U * tall
        x = R['Things'][2][act]; R['Things'][2][act] = (T.astype(np.float32), *x[1:]); W2 = unit(T[:, to] - T[:, ey]); v2 = np.degrees(np.arccos(np.clip((W2[1:] * W2[:-1]).sum(1), -1, 1))) * FPS
        if act in J['acts']: J['acts'][act]['long'] = round((N - 1) / FPS, 3)
        print(f'{stage} {act}: turns {way:.0f} degrees from {k / FPS:.2f} s, {more / FPS:.2f} s longer, quickest {v[max(0, k - 1):].max():.0f} -> {v2[max(0, k - 1):].max():.0f}, at the end {v[-1]:.0f} -> {v2[-1]:.0f} degrees a second')
    reel.write(P, {b: (q[0], (np.array(q[1])[:, :3], np.array(q[1])[:, 3:]), q[2]) for b, q in R.items()}); F.write_text(json.dumps(J, ensure_ascii=False, separators=(', ', ': ') if '": ' in was else (',', ':')), encoding='utf-8')
if __name__ == '__main__': a = sys.argv[2:]; way = {'from': begins, 'level': level, 'slow': slow, 'calm': calm, 'higher': higher}.get(a[0], main); a = a[way is not main:]; way(sys.argv[1], list(zip(a[::2], a[1::2]))) if a[:1] and sys.argv[2] != 'straight' or way is level else straight(sys.argv[1], sys.argv[3:])
