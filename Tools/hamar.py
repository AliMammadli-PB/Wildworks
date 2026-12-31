"""An arm or a leg that leaps from one picture to the next (one step of a centimetre and more, out of line with the steps before and after it) is led over the leap in a third of a second,
and what it carries with it: python3 Tools/hamar.py <stage> [...]    Run after everything that writes the acts (order: Tools/limber.py); a second run finds what is left.
Before that, a body that shakes by fits (he laughs, scene 13): python3 Tools/hamar.py s13:RaufHere:Dream:6.8:10.2 s13:RaufHere:Table_Loop:0:9.7 s13"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, reel; from drape import stands
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.spatial.transform import Rotation as Ro
ROOT = Path(__file__).resolve().parents[1]; K = 6; LEAST = .010
WHO = ('NigarHere', 'RaufHere', 'EliHere', 'IlkinHere', 'EliSick'); LIMBS = {f'{a}_{s}': (f'{t}_{s}', (f'{m}_{s}', f'{a}_{s}')) for s in 'lr' for t, m, a in (('upperarm', 'lowerarm', 'hand'), ('thigh', 'calf', 'foot'))}
def leaps(h):   # pictures after which a point is somewhere else: neither the step before nor the one after leads there
    D = np.diff(h, axis=0); s = np.linalg.norm(D, axis=1); x = np.linalg.norm(D[1:-1] - (D[:-2] + D[2:]) / 2, axis=1); i = np.arange(1, len(D) - 1)
    return {int(k): float(v) for k, v in zip(i, x) if v > LEAST and s[k] < .3 and s[k] > 1.6 * max(s[k - 1], s[k + 1])}
def under(i, top, up):
    while i >= 0 and i != top: i = up[i]
    return i == top
def soft(): # how much of what is too much goes to the pictures before (half, less and less), and the other half to those after
    for k in range(K): w = 1 - k / K; w = .5 * w * w * (3 - 2 * w); yield -k, w; yield 1 + k, -w
def lead(T, Q, i, bones):   # in their parents
    for b in bones:
        q = Ro.from_quat(Q[i - 1:i + 3, b]); d = (q[:-1].inv() * q[1:]).as_rotvec(); J = d[1] - (d[0] + d[2]) / 2; t = np.diff(T[i - 1:i + 3, b], axis=0); M = t[1] - (t[0] + t[2]) / 2
        for k, w in soft():
            f = i + k
            if 0 <= f < len(Q): Q[f, b] = (Ro.from_quat(Q[f, b]) * Ro.from_rotvec(J * w)).as_quat(); T[f, b] = T[f, b] + M * w
def lead_at(x, i):   # places in the room
    d = np.diff(x[i - 1:i + 3], axis=0); J = d[1] - (d[0] + d[2]) / 2
    for k, w in soft():
        if 0 <= i + k < len(x): x[i + k] += J * w
def lead_turn(q, i):
    r = Ro.from_matrix(q[i - 1:i + 3]); d = (r[:-1].inv() * r[1:]).as_rotvec(); J = d[1] - (d[0] + d[2]) / 2
    for k, w in soft():
        if 0 <= i + k < len(q): q[i + k] = q[i + k] @ Ro.from_rotvec(J * w).as_matrix()
def same(Q): s = np.sign((Q[1:] * Q[:-1]).sum(-1)); s[s == 0] = 1; Q[1:] *= np.cumprod(s, axis=0)[..., None]; return Q   # one sign all along
unit = lambda v: v / max(1e-9, np.linalg.norm(v))
def swing(a, b): a, b = unit(a), unit(b); c = np.cross(a, b); s = np.linalg.norm(c); return Ro.from_rotvec(c / s * np.arctan2(s, a @ b)).as_matrix() if s > 1e-9 else np.eye(3)
def bend(G, below, top, mid, end, E, H, turn):   # one picture: the joint in the middle as near E as the two bones let it, the end at H and turned as told
    S, M, Z = (G[k, :3, 3].copy() for k in (top, mid, end)); l1, l2 = np.linalg.norm(M - S), np.linalg.norm(Z - M); d = min(np.linalg.norm(H - S), (l1 + l2) * .9999); n = unit(H - S); a = (l1 * l1 - l2 * l2 + d * d) / (2 * d); c = S + a * n; o = E - c; o -= n * (o @ n); E = c + unit(o) * max(0, l1 * l1 - a * a) ** .5
    R1 = swing(M - S, E - S)
    for k in below[top]: G[k, :3, 3] = S + R1 @ (G[k, :3, 3] - S); G[k, :3, :3] = R1 @ G[k, :3, :3]
    R2 = swing(G[end, :3, 3] - G[mid, :3, 3], H - G[mid, :3, 3]); m = G[mid, :3, 3].copy()
    for k in below[mid]: G[k, :3, 3] = m + R2 @ (G[k, :3, 3] - m); G[k, :3, :3] = R2 @ G[k, :3, :3]
    R3 = turn @ G[end, :3, :3].T; z = G[end, :3, 3].copy()
    for k in below[end]: G[k, :3, 3] = z + R3 @ (G[k, :3, 3] - z); G[k, :3, :3] = R3 @ G[k, :3, :3]
def calm(x, much, wide=2.5, reach=6):   # a track (pictures, n) made even where it goes by fits (much: per picture, 0 to 1), never over a cut
    m = np.clip(gaussian_filter1d(maximum_filter1d(much.astype(float), 2 * reach + 1), 2.), 0, 1)[:, None]; y = x.copy(); s = np.linalg.norm(np.diff(x[:, :3], axis=0), axis=1); ends = [0, *(np.where(s > 9)[0] + 1), len(x)]
    for a, b in zip(ends, ends[1:]):
        if b - a > 3: y[a:b] = gaussian_filter1d(x[a:b], wide, axis=0, mode='nearest')
    return x * (1 - m) + y * m
def fits(x):   # how far a step is from the middle of the two beside it
    v = np.diff(x, axis=0); j = np.linalg.norm(v[1:-1] - (v[:-2] + v[2:]) / 2, axis=1); s = np.linalg.norm(v, axis=1); c = s > 9; c[1:] |= s[:-1] > 9; c[:-1] |= s[1:] > 9; j[c[1:-1]] = 0; return np.r_[0, j, 0, 0]
def eyes(n, T, did, act, still):   # the picture itself: where he is and where he looks
    e, to, up = (n.index(k) for k in ('eye', 'eyeto', 'eyeup')); E = T[:, e].copy(); W, U = T[:, to] - E, T[:, up] - E; l = np.linalg.norm(W, axis=1, keepdims=True); u = np.linalg.norm(U, axis=1, keepdims=True); W, U = W / l, U / u; hit = 0
    if still.sum() >= 8: E = calm(E, still); hit = 1
    for _ in range(3):
        a, b = fits(E), np.maximum(fits(W), fits(U)) * 57.3
        if (a > .3).any(): E = calm(E, a > .2); hit |= 1
        if (b > .3).any(): W, U = calm(W, b > .2), calm(U, b > .2); hit |= 2
    if hit: T[:, e] = E; T[:, to] = E + W / np.linalg.norm(W, axis=1, keepdims=True) * l; T[:, up] = E + U / np.linalg.norm(U, axis=1, keepdims=True) * u; did.append(('Things', act, 'eye', 'place' * (hit & 1) + ' look' * (hit >> 1), 0))
    return hit
def halts(T, Q):   # bones that stand still every other picture while they move
    d = np.abs(np.diff(T, axis=0)).sum(-1) + np.abs(np.diff(Q, axis=0)).sum(-1) * 50; m = np.zeros(T.shape[:2]); m[2:-1] = (d[1:-1] < 1e-4) & (np.minimum(d[:-2], d[2:]) > .02); return m
def ease(stage, body, act, t0, t1, wide=0):   # everything over the hips goes the way of its middle over a tenth of a second; with wide (pictures) the whole body does, over so many
    P = ROOT / f'Content/Genesis/Stages/{stage}.reel'; R = reel.read(P); n, _, acts = R[body]; up = reel.bones(ROOT / f'Art/genesis/room/{body}.glb')[1]; T, Q, S, *more = acts[act]; T, Q = np.array(T, float), same(np.array(Q, float)); m = np.zeros(len(T)); m[int(float(t0) * 30):int(float(t1) * 30)] = 1; k = np.clip(gaussian_filter1d(m, 3.), 0, 1)[:, None]; loop = act.endswith('_Loop')
    for i in range(len(n)):
        if wide: T[:, i] = T[:, i] * (1 - k) + gaussian_filter1d(T[:, i], float(wide), axis=0, mode='nearest') * k
        if wide or under(i, n.index('spine_01'), up): q = Q[:, i]; q = q * (1 - k) + gaussian_filter1d(q, float(wide) or 1.35, axis=0, mode='wrap' if loop and q[0] @ q[-1] > 0 else 'nearest') * k; Q[:, i] = q / np.linalg.norm(q, axis=1, keepdims=True)
    acts[act] = (T, Q, S, *more); reel.write(P, {b: (q[0], (np.array(q[1])[:, :3], np.array(q[1])[:, 3:]), q[2]) for b, q in R.items()}); print(stage, body, act, 'eased')
def main(stage):
    P = ROOT / f'Content/Genesis/Stages/{stage}.reel'; R = reel.read(P); did = []; led = {}
    for b in WHO:
        if b not in R: continue
        n, _, acts = R[b]; up = reel.bones(ROOT / f'Art/genesis/room/{b}.glb')[1]
        for act, (T, Q, S, *more) in acts.items():
            T, Q = np.array(T, float), np.array(Q, float); W = stands(up, T, Q, np.asarray(S)); G = W[:, :, :3, 3]; any_ = False
            for limb, (top, joints) in LIMBS.items():
                if top not in n: continue
                at = {}
                for j in joints:
                    for i, x in leaps(G[:, n.index(j)]).items(): at[i] = max(x, at.get(i, 0))
                t_, m_, e_ = n.index(top), n.index(joints[0]), n.index(joints[1]); below = {j: [k for k in range(len(n)) if under(k, j, up)] for j in (t_, m_, e_)}; E, H, turn = G[:, m_].copy(), G[:, e_].copy(), W[:, e_, :3, :3].copy(); touched = set()
                for i in sorted(at):
                    if np.linalg.norm(G[i + 1, 0] - G[i, 0]) > .3 or np.linalg.norm(G[i + 1, 1] - G[i, 1]) > .1: continue   # he is set down somewhere else
                    lead(T, Q, i, [up[t_], *below[e_][1:]]); lead_at(E, i); lead_at(H, i); lead_turn(turn, i); touched |= {i + k for k, _ in soft() if 0 <= i + k < len(T)}; any_ = True; did.append((b, act, limb, round((i + 1) / 30, 2), round(at[i] * 100, 1))); led.setdefault(act, {}).setdefault(i, []).append(G[i, n.index(joints[1])])
                if not touched: continue
                now = stands(up, T, Q, np.asarray(S)); fs = sorted(touched)
                for f in fs: bend(now[f], below, t_, m_, e_, E[f], H[f], turn[f])
                Q[np.ix_(fs, [t_, m_, e_])] = reel.locals_(now[fs], up)[1][:, [t_, m_, e_]]
            if any_: acts[act] = (T, same(Q), S, *more)
    if 'Things' in R:
        n, _, acts = R['Things']; up = reel.bones(ROOT / f'Art/genesis/stages/{stage}/Props.glb')[1] if (ROOT / f'Art/genesis/stages/{stage}/Props.glb').exists() else None
        for act in acts:
            T, Q, S, *more = acts[act]; T, Q = np.array(T, float), np.array(Q, float); m = halts(T, Q); any_ = False
            for k in np.where(m.sum(0) >= 8)[0]:
                if not n[k].startswith('eye'): T[:, k] = calm(T[:, k], m[:, k]); Q[:, k] = calm(Q[:, k], m[:, k]); Q[:, k] /= np.linalg.norm(Q[:, k], axis=1, keepdims=True); any_ = True; did.append(('Things', act, n[k], 'halts', int(m[:, k].sum())))
            if 'eye' in n and len(T) > 8: any_ |= bool(eyes(n, T, did, act, m[:, n.index('eye')]))
            if any_: acts[act] = (T, same(Q), S, *more)
        for act, where in led.items():
            if up is None or act not in acts: continue
            T, Q, S, *more = acts[act]; T, Q = np.array(T, float), np.array(Q, float); G = stands(up, T, Q, np.asarray(S))[:, :, :3, 3]; any_ = False
            for i, hands in where.items():
                for k, name in enumerate(n):
                    if name.startswith(('eye', 'lamp', 'root')) or min(np.linalg.norm(G[i, k] - h) for h in hands) > .35 or i not in leaps(G[:, k]): continue
                    lead(T, Q, i, [k]); any_ = True; did.append(('Things', act, name, round((i + 1) / 30, 2), 0))
            if any_: acts[act] = (T, same(Q), S, *more)
    if did: reel.write(P, {b: (q[0], (np.array(q[1])[:, :3], np.array(q[1])[:, 3:]), q[2]) for b, q in R.items()})
    print(stage, len(did)); [print('  ', *d) for d in did]
if __name__ == '__main__': [ease(*s.split(':')) if ':' in s else main(s) for s in sys.argv[1:]]
