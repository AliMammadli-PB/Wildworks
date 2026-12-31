"""A hand that lets go goes straight to where it rests, with no hop on the way: for the time between two moments its way, its turn and its elbow run in one soft line. After limber.py, before drape.py.
  python3 Tools/grips/duz.py <in.reel> <out.reel> "Body:Act:l|r:<from s>:<to s>" [...]"""
import sys, numpy as np
from pathlib import Path
H_ = str(Path(__file__).resolve().parent); sys.path[:0] = [H_, H_ + '/..']; import reel, yoxla; from tut import arm, world, SW, FPS; from scipy.spatial.transform import Rotation as Ro
def soft(x): return x ** 3 * (10 - 15 * x + 6 * x * x)
def job(R, spec):
    b, act, sd, t0, t1 = spec.split(':'); names, up, *_ = yoxla.load(b); names = list(names); T, Q, *_ = R[b][2][act]; Q = np.array(Q, float); B = world(names, up, np.asarray(T, float), Q); a, z = int(float(t0) * FPS), int(float(t1) * FPS); i = lambda x: names.index(f'{x}_{sd}'); h, u, l = i('hand'), i('upperarm'), i('lowerarm'); long = 0
    pole = lambda k: (lambda e, r: (e - r * (e @ r) / (r @ r)) / np.linalg.norm(e - r * (e @ r) / (r @ r)))(B[k, l, :3, 3] - B[k, u, :3, 3], B[k, h, :3, 3] - B[k, u, :3, 3]); q0, q1 = Ro.from_matrix(B[a, h, :3, :3]), Ro.from_matrix(B[z, h, :3, :3]); d = (q0.inv() * q1).as_rotvec(); pa, pz = pole(a), pole(z)
    for k in range(a + 1, z):
        s = soft((k - a) / (z - a)); goal = np.eye(4); goal[:3, :3] = (q0 * Ro.from_rotvec(d * s)).as_matrix(); goal[:3, 3] = B[a, h, :3, 3] * (1 - s) + B[z, h, :3, 3] * s; now, much = arm(names, up, B[k], sd, goal, pa * (1 - s) + pz * s); long = max(long, much)
        for j, m in now.items(): par = now.get(up[j], B[k, up[j]]); Q[k, j] = Ro.from_matrix((SW @ np.linalg.inv(par) @ m @ SW)[:3, :3]).as_quat()
    print(f'{spec}: {np.linalg.norm(B[z, h, :3, 3] - B[a, h, :3, 3]) * 100:.0f} cm in one line; out of reach {long * 100:.1f} cm')
    for q in R:
        if q[:3] == b[:3] and act in R[q][2] and len(R[q][2][act][1]) == len(Q):
            t_, q_, s_, c_ = R[q][2][act]; q_ = np.array(q_, float); nq = list(R[q][0])
            for j in (i('clavicle'), u, l, h):
                if names[j] in nq: q_[a:z + 1, nq.index(names[j])] = Q[a:z + 1, j]
            R[q][2][act] = (t_, q_.astype(np.float32), s_, c_)
if __name__ == '__main__':
    R = reel.read(sys.argv[1]); R = {n: (x, r, dict(c)) for n, (x, r, c) in R.items()}
    for sp in sys.argv[3:]: job(R, sp)
    print(reel.write(sys.argv[2], {n: (x, (np.array(r)[:, :3], np.array(r)[:, 3:]), c) for n, (x, r, c) in R.items()}), 'bytes')
