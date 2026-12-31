"""A foot that stands stands still: while the ball of it is on the floor it stays on one spot, the knee gives what that takes, and between two steps it goes over softly.
   python3 Tools/grips/ayaq.py <in.reel> <out.reel> "Body:Act" [...]"""
import sys, numpy as np
from pathlib import Path
H_ = str(Path(__file__).resolve().parent); sys.path[:0] = [H_, H_ + '/..']; import reel, yoxla; from tut import world, turn, SW, FPS; from scipy.spatial.transform import Rotation as Ro
def job(R, spec, low=.010, soft=8):
    b, act = spec.split(':'); names, up, *_ = yoxla.load(b); names = list(names); T, Q, S, sh = R[b][2][act]; T, Q = np.array(T, float), np.array(Q, float); B = world(names, up, T, Q); n = len(T); worst = [0, 0]
    for sd in 'lr':
        t, c, f, a = (names.index(f'{x}_{sd}') for x in ('thigh', 'calf', 'foot', 'ball')); P = B[:, a, :3, 3]; down = P[:, 1] < np.percentile(P[:, 1], 3) + low; e = np.flatnonzero(np.diff(np.r_[0, down, 0])); d = np.zeros((n, 2)); w = np.zeros(n)
        runs = [(x + 1, y - 1) for x, y in zip(e[::2], e[1::2]) if y - x > 6]
        for x, y in runs: q = P[x:y][:, [0, 2]]; m = q.mean(0); d[x:y] = m - q; w[x:y] = 1; worst[0] = max(worst[0], np.linalg.norm(q - q[0], axis=1).max())
        if not runs: continue
        k = np.arange(n); on = np.flatnonzero(w); near = np.abs(k[:, None] - on[None]); j = on[near.argmin(1)]; far = near.min(1); g = np.clip(1 - far / soft, 0, 1); g = g * g * (3 - 2 * g); d = d[j] * g[:, None]   # in the air what was held melts away
        for i in range(n):
            if not np.abs(d[i]).max() > 1e-5: continue
            s_, e_, w_ = (B[i, j_, :3, 3] for j_ in (t, c, f)); g_ = w_ + np.array([d[i, 0], 0, d[i, 1]]); L1, L2 = np.linalg.norm(e_ - s_), np.linalg.norm(w_ - e_); r = np.linalg.norm(g_ - s_)
            if r > .9995 * (L1 + L2): g_ = s_ + (g_ - s_) / r * .9995 * (L1 + L2); r = .9995 * (L1 + L2)
            z = (g_ - s_) / r; p = e_ - s_; p = p - z * (p @ z); p /= max(np.linalg.norm(p), 1e-9); h = (L1 * L1 - L2 * L2 + r * r) / (2 * r); e2 = s_ + z * h + p * np.sqrt(max(0, L1 * L1 - h * h))
            U, C, F = B[i, t].copy(), B[i, c].copy(), B[i, f].copy(); U[:3, :3] = turn(e_ - s_, e2 - s_) @ U[:3, :3]; C[:3, :3] = turn(w_ - e_, g_ - e2) @ C[:3, :3]; C[:3, 3] = e2; F[:3, 3] = g_; now = {t: U, c: C, f: F}
            for j_, m in now.items(): par = now.get(up[j_], B[i, up[j_]]); Q[i, j_] = Ro.from_matrix((SW @ np.linalg.inv(par) @ m @ SW)[:3, :3]).as_quat()
        P2 = world(names, up, T, Q)[:, a, :3, 3]
        for x, y in runs: q = P2[x:y][:, [0, 2]]; worst[1] = max(worst[1], np.linalg.norm(q - q[0], axis=1).max())
    print(f'{spec}: a standing foot went {worst[0] * 100:.1f} cm, now {worst[1] * 100:.1f}')
    legs = [f'{x}_{sd}' for x in ('thigh', 'calf', 'foot') for sd in 'lr']
    for q in R:   # and who wears the same legs: his shadow, the wet one
        if q[:3] == b[:3] and act in R[q][2] and len(R[q][2][act][1]) == n and 'thigh_l' in R[q][0]:
            t_, q_, s_, c_ = R[q][2][act]; q_ = np.array(q_, float); nq = list(R[q][0])
            for x in legs: q_[:, nq.index(x)] = Q[:, names.index(x)]
            R[q][2][act] = (t_, q_.astype(np.float32), s_, c_)
if __name__ == '__main__':
    R = reel.read(sys.argv[1]); R = {n: (x, r, dict(c)) for n, (x, r, c) in R.items()}
    for sp in sys.argv[3:]: job(R, sp)
    print(reel.write(sys.argv[2], {n: (x, (np.array(r)[:, :3], np.array(r)[:, 3:]), c) for n, (x, r, c) in R.items()}), 'bytes')
