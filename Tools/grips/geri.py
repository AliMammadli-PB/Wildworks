"""Who pulls a door towards himself steps back while he pulls, not after: his body goes ahead of its own clip for a while, the hand stays on the handle by the old clock, the elbow goes back along his side. Scene 4, Cavidan at the door. After limber.py.
  python3 Tools/grips/geri.py <in.reel> <out.reel>     then limber.py follow"""
import sys, numpy as np
from pathlib import Path
H_ = str(Path(__file__).resolve().parent); sys.path[:0] = [H_, H_ + '/..']; import reel, yoxla; from tut import arm, world, smooth, SW, FPS; from scipy.spatial.transform import Rotation as Ro
WHO, ACT, SIDE = 'RaufHere', 'Table', 'r'
AHEAD = [(18.75, 0), (19.45, .55), (20.35, .55), (21.4, 0)]      # at this second the body is so much ahead
HOLDS = [(18.6, 0), (18.75, 1), (20.05, 1), (20.5, 0)]             # how far the hand is tied to the old way
LOW = [(18.75, 0), (19.5, 1), (20.1, 1), (20.6, 0)]              # how far the elbow is led: back, down, a little out
def line(keys, t): k = np.array(keys, float); i = np.clip(np.searchsorted(k[:, 0], t, 'right') - 1, 0, len(k) - 2); return k[i, 1] + (k[i + 1, 1] - k[i, 1]) * smooth((t - k[i, 0]) / (k[i + 1, 0] - k[i, 0]))
def at(X, s):   # the clip between its pictures
    X = np.asarray(X, float); a = np.floor(s).astype(int); z = np.minimum(a + 1, len(X) - 1); u = (s - a).reshape(-1, *[1] * (X.ndim - 1)); A, Z = X[a], X[z]
    if X.shape[-1] == 4: Z = Z * np.where((A * Z).sum(-1, keepdims=True) < 0, -1, 1); q = A * (1 - u) + Z * u; return q / np.linalg.norm(q, axis=-1, keepdims=True)
    return A * (1 - u) + Z * u
R = reel.read(sys.argv[1]); R = {n: (x, r, dict(c)) for n, (x, r, c) in R.items()}; names, up, *_ = yoxla.load(WHO); names = list(names); T, Q, S, sh = R[WHO][2][ACT]; n = len(T); t = np.arange(n) / FPS; s = np.clip((t + line(AHEAD, t)) * FPS, 0, n - 1); hold, low = line(HOLDS, t), line(LOW, t)
old = world(names, up, np.asarray(T, float), np.asarray(Q, float)); T2, Q2 = at(T, s), at(Q, s); new = world(names, up, T2, Q2); hand = names.index(f'hand_{SIDE}'); long = 0
for k in np.flatnonzero((hold > 0) | (low > 0)):
    B = new[k]; goal = np.eye(4); q = Ro.from_matrix(np.stack([B[hand, :3, :3], old[k, hand, :3, :3]])); goal[:3, :3] = (q[0] * Ro.from_rotvec((q[0].inv() * q[1]).as_rotvec() * hold[k])).as_matrix(); goal[:3, 3] = B[hand, :3, 3] * (1 - hold[k]) + old[k, hand, :3, 3] * hold[k]
    p = lambda j: B[names.index(j), :3, 3]; out = p(f'clavicle_{SIDE}') * 0 + p(f'upperarm_{SIDE}') - p('upperarm_l' if SIDE == 'r' else 'upperarm_r'); out[1] = 0; out /= np.linalg.norm(out); fwd = np.cross([0, 1, 0], out) * (1 if SIDE == 'l' else 1); toe = p(f'ball_{SIDE}') - p(f'foot_{SIDE}'); fwd *= np.sign(fwd @ toe)
    e = p(f'lowerarm_{SIDE}') - p(f'upperarm_{SIDE}'); e /= np.linalg.norm(e); led = np.array([0, -.75, 0]) - fwd * .6 + out * .22; pole = e * (1 - low[k]) + led / np.linalg.norm(led) * low[k]; now, much = arm(names, up, B, SIDE, goal, pole); long = max(long, much)
    for j, m in now.items(): par = now.get(up[j], B[up[j]]); Q2[k, j] = Ro.from_matrix((SW @ np.linalg.inv(par) @ m @ SW)[:3, :3]).as_quat()
fi = [j for j, x in enumerate(names) if x.endswith('_' + SIDE) and x.split('_')[0] in ('thumb', 'index', 'middle', 'ring', 'pinky')]; Qo = np.asarray(Q, float)[:, fi]; Qn = Q2[:, fi]; Qo = Qo * np.where((Qo * Qn).sum(-1, keepdims=True) < 0, -1, 1); f = Qn * (1 - hold[:, None, None]) + Qo * hold[:, None, None]; Q2[:, fi] = f / np.linalg.norm(f, axis=-1, keepdims=True)
print(f'{WHO} {ACT}: ahead by up to {max(a for _, a in AHEAD)} s; hand misses the handle by {long * 100:.1f} cm at most')
for b in R:
    if b[:4] != WHO[:4] or ACT not in R[b][2]: continue
    t_, q_, s_, c_ = R[b][2][ACT]; same = b != WHO and list(R[b][0]) == names; R[b][2][ACT] = ((T2 if b == WHO or same else at(t_, s)).astype(np.float32), (Q2 if b == WHO or same else at(q_, s)).astype(np.float32), np.asarray(s_)[np.round(s).astype(int)], c_)
print(reel.write(sys.argv[2], {n_: (x, (np.array(r)[:, :3], np.array(r)[:, 3:]), c) for n_, (x, r, c) in R.items()}), 'bytes')
