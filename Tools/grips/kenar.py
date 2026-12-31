"""An arm that goes through its own body goes round it: the hand stays where it is, the elbow swings out until the forearm lies beside the ribs, as little as that takes and softly in time. After limber.py.
  python3 Tools/grips/kenar.py <in.reel> <out.reel> "Body:Act+Act:l|r" [...]      acts that follow each other in one word: they get one and the same turn where they meet
                                              "Body:Act+Act:l|r:hang"             this hand has nothing to do there: the arm hangs by its own weight (limber.hung)
  python3 Tools/grips/kenar.py <in.reel>                                          only says whose arm is how deep in him"""
import sys, numpy as np
from pathlib import Path
H_ = str(Path(__file__).resolve().parent); sys.path[:0] = [H_, H_ + '/..']; import reel, yoxla; from tut import arm, world, SW; from scipy.ndimage import gaussian_filter1d as gs; from scipy.spatial.transform import Rotation as Ro
PEOPLE, TRUNK, SLEEVE = ('NigarHere', 'RaufHere', 'EliHere', 'IlkinHere', 'EliSick'), ('pelvis', 'spine_01', 'spine_02', 'spine_03'), np.linspace(.045, .03, 8)   # how thick the forearm is, from the elbow to the wrist
class Trunk:   # what of him the arm must not go through, at one moment: his outline in slices across the spine
    def __init__(s, body, many=2500):
        s.names, s.up, s.ib, V, W, K, *_ = yoxla.load(body); s.names = list(s.names); dm = K[np.arange(len(V)), W.argmax(1)]; vi = np.flatnonzero(np.isin(dm, [s.names.index(x) for x in TRUNK]) & (W.max(1) > .6)); vi = vi[::max(1, len(vi) // many)]; s.V, s.W, s.K = np.c_[V[vi], np.ones(len(vi))], W[vi], K[vi]
    def at(s, B):
        X = np.zeros((len(s.V), 3))
        for k in np.unique(s.K):
            w = (s.W * (s.K == k)).sum(1)
            if w.max() > 1e-3: X += w[:, None] * (s.V @ (B[k] @ s.ib[k])[:3].T)
        s.p, q = B[s.names.index('pelvis'), :3, 3], B[s.names.index('spine_03'), :3, 3]; s.ax = (q - s.p) / np.linalg.norm(q - s.p); s.h = (X - s.p) @ s.ax; s.r = X - s.p - s.h[:, None] * s.ax; return s
    def deep(s, P):   # metres of him outside each point; below nothing: that far off
        out = np.full(len(P), -.3)
        for j, pt in enumerate(P):
            h = (pt - s.p) @ s.ax; near = np.abs(s.h - h) < .025
            if near.sum() < 20: continue
            c = s.r[near].mean(0); v = pt - s.p - h * s.ax - c; far = np.linalg.norm(v); Y = s.r[near] - c; y = np.linalg.norm(Y, axis=1); g = (Y @ v) / np.maximum(y * far, 1e-9) > .97
            if g.any(): out[j] = np.percentile(y[g], 90) - far
        return out
fore = lambda e, w: e + (w - e) * np.linspace(0, .9, 8)[:, None]
def says(R):
    for b in R:
        if b not in PEOPLE: continue
        t = Trunk(b)
        for act, (T, Q, *_) in R[b][2].items():
            F = np.arange(0, len(T), 20); B = world(t.names, t.up, np.asarray(T, float)[F], np.asarray(Q, float)[F])
            for sd in 'lr': d = np.array([(t.at(m).deep(fore(m[t.names.index(f'lowerarm_{sd}'), :3, 3], m[t.names.index(f'hand_{sd}'), :3, 3])) ).max() for m in B]); print(f'{b}:{act}:{sd}: {d.max() * 100:.1f} cm deep at {F[d.argmax()] / 30:.1f} s, {100 * (d > .02).mean():.0f} % of the time') if d.max() > .015 else None
def hangs(R, spec):
    import limber as L; b, acts, sd, _ = spec.split(':'); B = L.Body(b); r = L.seed(b, sd).uniform(-1, 1, 6) * [6, 7, 6, 1.5, 8, 8] + [0, 0, 0, 1.5, 0, 0]; t = Trunk(b); l, h = t.names.index(f'lowerarm_{sd}'), t.names.index(f'hand_{sd}')
    for act in acts.split('+'):
        T, Q, Sc, sh = R[b][2][act]; T, Q = np.array(T, float), np.array(Q, float); n = len(T); k = min(60, n) if act.endswith('_Loop') else 0; wide = lambda x: np.concatenate([x[n - k:], x, x[:k]]); T1, Q1 = wide(T), wide(Q); clip = (T1, Q1, wide(np.asarray(Sc, float)) if np.ndim(Sc) else Sc)
        D, _ = L.hung(B, sd, B.pose(clip), r); L.lay(B, B.pose(clip), Q1, T1, L.armbones(B, sd), D, np.ones(len(T1))); T, Q = T1[k:k + n], Q1[k:k + n]; W = world(t.names, t.up, T, Q); print(f'{spec} {act}: now {max(t.at(W[f]).deep(fore(W[f, l, :3, 3], W[f, h, :3, 3])).max() for f in range(0, n, 20)) * 100:.1f} cm from his side, quickest {np.degrees(2 * np.arccos(np.clip(np.abs((Q[1:] * Q[:-1]).sum(-1)), 0, 1))).max() * 30:.0f} a second')
        for q in R:
            if q[:3] == b[:3] and act in R[q][2] and list(R[q][0]) == list(R[b][0]) and len(R[q][2][act][1]) == n: R[q][2][act] = (T.astype(np.float32), Q.astype(np.float32), *R[q][2][act][2:])
def job(R, spec):
    b, acts, sd = spec.split(':'); t = Trunk(b); names, up = t.names, t.up; i = lambda x: names.index(f'{x}_{sd}'); u, l, h = i('upperarm'), i('lowerarm'), i('hand'); got = {}; turns = np.radians(np.arange(-130, 131, 5))
    for act in acts.split('+'):
        T, Q = np.asarray(R[b][2][act][0], float), np.asarray(R[b][2][act][1], float); B = world(names, up, T, Q); F = np.unique(np.r_[np.arange(0, len(T), 8), len(T) - 1]); cost = np.zeros((len(F), len(turns))); was = np.zeros(len(F))
        for n, f in enumerate(F):
            t.at(B[f]); s, e, w = (B[f, j, :3, 3] for j in (u, l, h)); z = (w - s) / np.linalg.norm(w - s); p = e - s; along = z * (p @ z); side = p - along; was[n] = t.deep(fore(e, w)).max()
            for k, a in enumerate(turns): e2 = s + along + Ro.from_rotvec(z * a).apply(side); d = t.deep(fore(e2, w)) + SLEEVE - .008; cost[n, k] = (np.maximum(d, 0) ** 2).sum() * 4e3 + (a / 2.) ** 2 + 30 * max(0, e2[1] - s[1] + .05) ** 2
        # the cheapest way through time, a turn at a time
        step = 6. * (turns[:, None] - turns[None]) ** 2; best = cost[0].copy(); come = []
        for n in range(1, len(F)): m = best[None] + step; come.append(m.argmin(1)); best = m.min(1) + cost[n]
        k = int(best.argmin()); way = [k]
        for c in come[::-1]: k = int(c[k]); way.append(k)
        got[act] = [T, Q, B, np.interp(np.arange(len(T)), F, turns[way[::-1]]), was]
    order = acts.split('+')
    for act in order:   # a round begins as it ends; where one act goes over into the next both have the same turn
        a = got[act][3]; got[act][3] = gs(a, 12, mode='wrap' if act.endswith('_Loop') else 'nearest')
    for one, two in zip(order, order[1:]):
        a, c = got[one][3], got[two][3]; mid = (a[-1] + c[0]) / 2; n = min(45, len(a), len(c)); w = np.linspace(0, 1, n) ** 2 * (3 - 2 * np.linspace(0, 1, n)); a[-n:] += (mid - a[-1]) * w; c[:n] += (mid - c[0]) * w[::-1]
    for act, (T, Q, B, a, was) in got.items():
        now_ = []
        for f in range(len(T)):
            s, e, w = (B[f, j, :3, 3] for j in (u, l, h)); z = (w - s) / np.linalg.norm(w - s); p = e - s; now, _ = arm(names, up, B[f], sd, B[f, h], Ro.from_rotvec(z * a[f]).apply(p - z * (p @ z)))
            for j, m in now.items():
                m3 = (SW @ np.linalg.inv(now.get(up[j], B[f, up[j]])) @ m @ SW)[:3, :3]; q = Ro.from_matrix(m3 / np.linalg.norm(m3, axis=0)).as_quat(); Q[f, j] = q * (1 if q @ Q[f, j] >= 0 else -1)
            if f % 20 == 0: now_.append(t.at(B[f]).deep(fore(now[l][:3, 3], now[h][:3, 3])).max())
        print(f'{b}:{act}:{sd}: was {was.max() * 100:.1f} cm deep, now {max(now_) * 100:.1f}; the elbow turned by {np.degrees(a.min()):.0f} to {np.degrees(a.max()):.0f}, quickest {np.degrees(np.abs(np.diff(a)).max()) * 30:.0f} a second', flush=True)
        for q in R:   # his shade and what else wears his bones
            if q[:3] == b[:3] and act in R[q][2] and len(R[q][2][act][1]) == len(Q):
                t_, q_, s_, c_ = R[q][2][act]; q_ = np.array(q_, float); nq = list(R[q][0])
                for j in (i('clavicle'), u, l, h):
                    if names[j] in nq: q_[:, nq.index(names[j])] = Q[:, j]
                R[q][2][act] = (t_, q_.astype(np.float32), s_, c_)
if __name__ == '__main__':
    R = {k: (a, r, dict(x)) for k, (a, r, x) in reel.read(sys.argv[1]).items()}
    if len(sys.argv) < 3: says(R); sys.exit()
    for s in sys.argv[3:]: (hangs if s.endswith(':hang') else job)(R, s)
    print(reel.write(sys.argv[2], {k: (a, (np.array(r)[:, :3], np.array(r)[:, 3:]), x) for k, (a, r, x) in R.items()}))
