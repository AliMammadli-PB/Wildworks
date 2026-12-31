"""A hand leant flat on an upright board: the palm lies on the board and not in it, the fingers are straight, the elbow hangs beside the body and folds round its own hinge, half of the forearm's turn is left to the wrist. For the wrist on a door post. After limber.py, before drape.py.
  python3 Tools/grips/soyken.py <in.reel> <out.reel> "Body:Act:l|r:<to s>:<gone s>:<board x2.44 or z-.425>:<wrist along the board>,<wrist y>:<fingers along the board>,<fingers y>:<elbow x>,<elbow y>,<elbow z>[:<cm out of the board on the way off>]" [show=1]   (metres, y up; the board looks towards more x or more z)"""
import sys, numpy as np
from pathlib import Path
H_ = str(Path(__file__).resolve().parent); sys.path[:0] = [H_, H_ + '/..']; import reel, yoxla
from tut import arm, world, smooth, SW, FI; from scipy.spatial.transform import Rotation as Ro
n = lambda v: v / np.linalg.norm(v); U = lambda m: m[:3, :3] / np.linalg.norm(m[:3, :3], axis=0)
def about(ax, a, m): m = m.copy(); m[:3, :3] = Ro.from_rotvec(n(ax) * a).as_matrix() @ m[:3, :3]; return m
def off(m, r, x0, x, a): e = U(m) @ U(r).T @ x0; e = n(e - a * (e @ a)); return np.arctan2(np.cross(e, x) @ a, e @ x)   # how far the bone is turned about itself beside its hinge
def job(R, spec, show):
    b, act, sd, t1, t2, z, wr, fi, el, *away = spec.split(':'); away = float(away[0]) / 100 if away else 0.; t1, t2, ax_, z = float(t1), float(t2), 'xyz'.index(z[0]), float(z[1:]); al = 2 - ax_; wx, wy = map(float, wr.split(',')); d = np.zeros(3); d[al], d[1] = map(float, fi.split(',')); d = n(d); into = np.zeros(3); into[ax_] = -1; pole = np.array([*map(float, el.split(','))])
    names, up, ib, V, W, K, S, E = yoxla.load(b); names = list(names); g = 'RaufHere' if b.startswith('Rauf') else b; rest = reel.bones(Path(H_).parents[1] / f'Art/genesis/room/{g}.glb')[2]; T, Q, Sc, sh = R[b][2][act]; T, Q = np.array(T, float), np.array(Q, float); i = lambda x: names.index(f'{x}_{sd}'); u, l, h = i('upperarm'), i('lowerarm'), i('hand'); BW = world(names, up, T, Q)
    a0, b0 = rest[l][:3, 3] - rest[u][:3, 3], rest[h][:3, 3] - rest[l][:3, 3]; x0 = n(np.cross(a0, b0)); f0 = n(rest[i('middle_01')][:3, 3] - rest[h][:3, 3]); p0 = np.array([0, -1., 0]); fr = lambda f, p: np.stack([f, p, np.cross(f, p)], 1)
    G = np.eye(4); G[:3, :3] = fr(d, into) @ fr(f0, p0).T @ rest[h][:3, :3]; G[al, 3], G[1, 3], G[ax_, 3] = wx, wy, z + .03
    fing = [j for j, x in enumerate(names) if x.endswith('_' + sd) and x.split('_')[0] in FI]; flat = {}
    for j in fing: L = Ro.from_matrix((SW @ np.linalg.inv(rest[up[j]]) @ rest[j] @ SW)[:3, :3]); flat[j] = L if 'thumb' in names[j] else L * Ro.from_euler('z', 5, degrees=True)
    dm = K[np.arange(len(V)), W.argmax(1)]; vi = np.flatnonzero(np.isin(dm, fing + [h])); Vh = np.c_[V[vi], np.ones(len(vi))]
    def skin(M): return sum((W[vi] * (K[vi] == j)).sum(1)[:, None] * (Vh @ (M[j] @ ib[j]).T)[:, :3] for j in np.unique(K[vi]) if j in M)
    M = {h: G}
    for j in fing: M[j] = M[up[j]] @ SW @ yoxla.Q2M(BWT(rest, up, j), flat[j].as_quat()) @ SW
    for j in np.unique(K[vi]): M.setdefault(j, G @ np.linalg.inv(rest[h]) @ rest[j])
    G[ax_, 3] += z - .001 - skin(M)[:, ax_].min(); last = min(len(T), int(t2 * 30) + 1); told = []
    for k in range(last):
        w = 1 - smooth((k / 30 - t1) / (t2 - t1)); goal = G.copy(); H = BW[k, h]; goal[:3, 3] = H[:3, 3] * (1 - w) + G[:3, 3] * w; goal[ax_, 3] += away * 4 * w * (1 - w); q0, q1 = Ro.from_matrix(U(H)), Ro.from_matrix(U(G)); goal[:3, :3] = (q0 * Ro.from_rotvec((q0.inv() * q1).as_rotvec() * w)).as_matrix() * np.linalg.norm(H[:3, :3], axis=0)
        e0 = BW[k, l, :3, 3] - BW[k, u, :3, 3]; now, long = arm(names, up, BW[k], sd, goal, n(e0) * (1 - w) * .3 + n(pole) * w); a, c = n(now[l][:3, 3] - now[u][:3, 3]), n(now[h][:3, 3] - now[l][:3, 3]); x = n(np.cross(a, c))
        ru = off(now[u], rest[u], x0, x, a); now[u] = about(a, ru * w, now[u]); rl = off(now[l], rest[l], x0, x, c); L = about(c, rl, now[l]); Hf = U(goal) @ U(rest[h]).T; Lf = U(L) @ U(rest[l]).T; D = Lf.T @ Hf; q = Ro.from_matrix(D).as_quat(); ax = n(b0); tw = 2 * np.arctan2(q[:3] @ ax, q[3]); tw = (tw + np.pi) % (2 * np.pi) - np.pi; now[l] = about(c, rl * w + tw * .5 * w, now[l])
        if show and k % 15 == 0: told.append(f'{k / 30:.1f}s w {w:.2f} bend {np.degrees(np.arccos(a @ c)):.0f} upper {np.degrees(ru):.0f} fore was {np.degrees(rl):.0f} hand twist {np.degrees(tw):.0f} wrist {np.degrees(Ro.from_matrix(D).magnitude()):.0f} short {long * 100:.1f}cm')
        for j, m in now.items():
            par = now.get(up[j], BW[k, up[j]]); r = Ro.from_matrix(U(SW @ np.linalg.inv(par) @ m @ SW)).as_quat(); Q[k, j] = r * (1 if r @ Q[k, j] >= 0 else -1)
        for j in fing: q0 = Ro.from_quat(Q[k, j]); r = (q0 * Ro.from_rotvec((q0.inv() * flat[j]).as_rotvec() * w)).as_quat(); Q[k, j] = r * (1 if r @ Q[k, j] >= 0 else -1)
    R[b][2][act] = (T, Q, Sc, sh); print(spec, '\n' + '\n'.join(told))
def BWT(rest, up, j): return (SW @ np.linalg.inv(rest[up[j]]) @ rest[j] @ SW)[:3, 3] * 100
if __name__ == '__main__':
    R = {k: (a, r, dict(x)) for k, (a, r, x) in reel.read(sys.argv[1]).items()}
    for s in sys.argv[3:]:
        if ':' in s: job(R, s, 'show=1' in sys.argv)
    print(reel.write(sys.argv[2], {k: (a, (np.array(r)[:, :3], np.array(r)[:, 3:]), x) for k, (a, r, x) in R.items()}))
