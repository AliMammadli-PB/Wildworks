"""A hand that lies on a wall or a door of the stage itself (its Sheets, not a thing that moves) comes out of it: the hand goes straight away from the wall, no further than its deepest point lies in it (4 mm may stay), softly in time; the elbow follows. After limber.py.
  python3 Tools/grips/divardan.py <in.reel> <out.reel> <the stage's glb> "Body:Act:l|r:<from s>:<to s>" [...]"""
import sys, numpy as np
from pathlib import Path
H_ = str(Path(__file__).resolve().parent); sys.path[:0] = [H_, H_ + '/..']; import reel, yoxla, tutma, drape
from tut import arm, world, SW, FI; from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter1d as gs, maximum_filter1d as mf; from scipy.spatial.transform import Rotation as Ro
def walls(f):
    g, out = drape.Glb(Path(f)), []
    for n in g.j['nodes']:
        if 'mesh' in n and not any(w in n['name'] for w in ('Far', 'Clear')):
            for p in g.j['meshes'][n['mesh']]['primitives']: P = np.asarray(g[p['attributes']['POSITION']], float)[:, :3] + np.array(n.get('translation', [0, 0, 0])); I = np.asarray(g[p['indices']]).reshape(-1, 3); out.append(P[I])
    return np.concatenate(out)
def job(R, T_, spec):
    b, act, sd, t0, t1 = spec.split(':'); t0, t1 = float(t0), float(t1); names, up, ib, V, W, K, S, E = yoxla.load(b); names = list(names); T, Q, Sc, sh = R[b][2][act]; T, Q = np.array(T, float), np.array(Q, float); BW = world(names, up, T, Q); hand = names.index('hand_' + sd); F = np.arange(int(t0 * 30), min(len(T), int(t1 * 30) + 1))
    mid = BW[F, hand, :3, 3].mean(0); near = T_[np.linalg.norm(T_.mean(1) - mid, axis=1) < 1.5]; P, N = tutma.sampled(near, 400000); tree = cKDTree(P); dm = K[np.arange(len(V)), W.argmax(1)]; vi = np.flatnonzero(np.isin(dm, [j for j, x in enumerate(names) if x.endswith('_' + sd) and (x.split('_')[0] in FI or x.startswith('hand'))])); vi = vi[np.random.default_rng(0).permutation(len(vi))[:500]]; Vh = np.c_[V[vi], np.ones(len(vi))]
    X = np.zeros((len(F), len(vi), 3))
    for k in np.unique(K[vi]): w = (W[vi] * (K[vi] == k)).sum(1); X += w[None, :, None] * np.einsum('fij,nj->fni', (BW[F, k] @ ib[k])[:, :3], Vh)
    def deep(X): d, j = tree.query(X, distance_upper_bound=.09); ok = np.isfinite(d); r = np.zeros(X.shape[:2]); v = ((X[ok] - P[j[ok]]) * N[j[ok]]).sum(-1); r[ok] = np.where(v < -.6 * d[ok], d[ok], 0); return r, j
    r, j = deep(X); f, k = np.unravel_index(r.argmax(), r.shape); far = r > .01; out = N[j[far]].mean(0); out /= np.linalg.norm(out); d = r.max(1); s = gs(mf(np.maximum(d - .004, 0), 15), 5) if len(F) > 20 else np.maximum(d - .004, 0); 
    print(spec, 'was in it %.1f cm, now %.1f cm, out to' % (d.max() * 100, deep(X + s[:, None, None] * out)[0].max() * 100), out.round(2))
    for q, k in zip(s, F):
        if q < 1e-4: continue
        goal = BW[k, hand].copy(); goal[:3, 3] += out * q; now, _ = arm(names, up, BW[k], sd, goal)
        for i, m in now.items():
            par = now.get(up[i], BW[k, up[i]]); m3 = (SW @ np.linalg.inv(par) @ m @ SW)[:3, :3]; z = Ro.from_matrix(m3 / np.linalg.norm(m3, axis=0)).as_quat(); Q[k, i] = z * (1 if z @ Q[k, i] >= 0 else -1)
    R[b][2][act] = (T, Q, Sc, sh)
if __name__ == '__main__':
    R = {k: (a, r, dict(x)) for k, (a, r, x) in reel.read(sys.argv[1]).items()}; T_ = walls(sys.argv[3])
    for s in sys.argv[4:]: job(R, T_, s)
    print(reel.write(sys.argv[2], {k: (a, (np.array(r)[:, :3], np.array(r)[:, 3:]), x) for k, (a, r, x) in R.items()}))
