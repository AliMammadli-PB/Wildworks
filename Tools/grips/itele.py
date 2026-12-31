"""A hand that is inside a thing goes out of it: the whole hand moves along the skin of the thing, no further than needed, softly in time; the elbow follows. For a hand that lies against something (a radio, an open book), not for a grip. After limber.py, before barmaq_ac.py.
  python3 Tools/grips/itele.py <in.reel> <out.reel> <props.glb> "Body:Act:l|r:thing[,thing][:<from s>:<to s>[:<bone>]]" [...] [show=1]
  With a bone (index_03: a hand that writes) the hand does not move, it rolls about that bone until the side that lies in the thing is out."""
import sys, numpy as np
from pathlib import Path
H_ = str(Path(__file__).resolve().parent); sys.path[:0] = [H_, H_ + '/..']; import reel, yoxla, tutma
from tut import arm, world, SW, FI; from barmaq_ac import Obj; from scipy.ndimage import gaussian_filter1d as gs; from scipy.spatial.transform import Rotation as Ro
def job(R, pf, spec, show=False):
    b, act, sd, obs, *when = spec.split(':'); pin = when.pop() if len(when) == 3 else None; names, up, ib, V, W, K, S, E = yoxla.load(b); names = list(names); T, Q, Sc, sh = R[b][2][act]; T, Q = np.array(T, float), np.array(Q, float); pn, pu, pr, O = pf; rn = list(R['Things'][0]); tT, tQ, tS, _ = R['Things'][2][act]; n = min(len(T), len(tT))
    PW = tutma.world(rn, [rn.index(pn[pu[pn.index(x)]]) if x in pn and pu[pn.index(x)] >= 0 else -1 for x in rn], tT[:n], tQ[:n], tS[:n]); BW = world(names, up, T[:n], Q[:n]); f0, f1 = (min(n - 1, int(float(x) * 30)) for x in when) if when else (0, n - 1)
    dm = K[np.arange(len(V)), W.argmax(1)]; mine = [j for j, x in enumerate(names) if x.endswith('_' + sd) and (x.split('_')[0] in FI or x.startswith('hand') or 'metacarpal' in x)]; vi = np.flatnonzero(np.isin(dm, mine)); vi = vi[np.random.default_rng(0).permutation(len(vi))[:1500]]; Vh = np.c_[V[vi], np.ones(len(vi))]
    X = np.zeros((n, len(vi), 3))
    for k in np.unique(K[vi]): w = (W[vi] * (K[vi] == k)).sum(1); u = w > 0; X[:, u] += w[u][None, :, None] * np.einsum('fij,nj->fni', (BW[:, k] @ ib[k])[:, :3], Vh[u])
    ob = []
    for o in O:
        if any(o.startswith(q) for q in obs.split(',')) and o in rn: m = PW[rn.index(o)] @ np.linalg.inv(pr[pn.index(o)]); vis = np.linalg.det(m[:, :3, :3]) > .1; I = np.zeros_like(m); I[vis] = np.linalg.inv(m[vis]); ob.append((o, Obj(o, O[o]), vis, m, I))
    hand = names.index('hand_' + sd)
    if pin: mid = BW[:, names.index('middle_01_' + sd), :3, 3] - BW[:, hand, :3, 3]; mid[:, 1] = 0; mid /= np.linalg.norm(mid, axis=1, keepdims=True); piv = BW[:, names.index(f'{pin}_{sd}'), :3, 3]
    def put(f, s): return X[f] + s if not pin else (X[f] - piv[f]) @ Ro.from_rotvec(s).as_matrix().T + piv[f]
    def worst(f, s):   # how deep the hand is with this shift, and which way is out
        best = (0, None, '')
        for o, G, vis, m, I in ob:
            if not vis[f]: continue
            x = put(f, s) @ I[f, :3, :3].T + I[f, :3, 3]; d = G.dep(x); k = d.argmax()
            if d[k] > best[0]: q = np.array([0, 1., 0]) if G.kind == 'h' else G.N[G.t.query(x[k])[1]]; q = m[f, :3, :3] @ q; best = (d[k], q if not pin else roll(f, put(f, s)[k], q), o + ' ' + names[dm[vi[k]]])
        return best
    def roll(f, x, q): lever = np.cross(mid[f], x - piv[f]) @ q; return mid[f] * (1 / lever if abs(lever) > .015 else 0)   # so much turn for a metre out
    s = np.zeros((n, 3)); F = range(f0, f1 + 1); first = [worst(f, s[f]) for f in F]
    if show: print(spec, '| depth in mm:', ' '.join(f'{f / 30:.1f}:{d * 1000:.0f}({w})' for f, (d, _, w) in list(zip(F, first))[::3] if d > .003))
    for _ in range(4):
        e = np.zeros((n, 3))
        for f in F:
            a = s[f].copy()
            for _ in range(12):
                d, way, _w = worst(f, a)
                if d < .0015: break
                a += way * (d - .0005)
            e[f] = a - s[f]
        g = np.linalg.norm(e, axis=1); far = np.stack([e[max(0, f - 5):f + 6][g[max(0, f - 5):f + 6].argmax()] for f in range(n)]); s += gs(far, 2.5, axis=0, mode='wrap' if 'Loop' in act else 'nearest')
    last = [worst(f, s[f])[0] for f in F]; long = 0; m = np.linalg.norm(s, axis=1)
    for k in np.flatnonzero(m > 1e-5):
        B = BW[k]; goal = B[hand].copy(); goal[:3, 3] += s[k] * (not pin)
        if pin: r = Ro.from_rotvec(s[k]).as_matrix(); goal[:3, :3] = r @ goal[:3, :3]; goal[:3, 3] = r @ (B[hand, :3, 3] - piv[k]) + piv[k]
        now, much = arm(names, up, B, sd, goal); long = max(long, much)
        for j, x in now.items(): par = now.get(up[j], B[up[j]]); Q[k, j] = Ro.from_matrix((SW @ np.linalg.inv(par) @ x @ SW)[:3, :3]).as_quat()
    print(f'{spec}: {max(d for d, _, _ in first) * 1000:.0f} -> {max(last) * 1000:.0f} mm in; the hand {f'rolls {np.degrees(m.max()):.0f} deg' if pin else f'moves {m.max() * 100:.1f} cm'} at most, {np.linalg.norm(np.diff(s, axis=0), axis=1).max() * 30 * (57.3 if pin else 100):.0f} a second; out of reach {long * 100:.1f} cm', flush=True); arms = [names.index(f'{x}_{sd}') for x in ('clavicle', 'upperarm', 'lowerarm', 'hand')]
    for q in R:   # the other bodies of the same person take the same arm
        if q[:3] == b[:3] and act in R[q][2] and len(R[q][2][act][1]) == len(Q):
            t_, q_, s_, c_ = R[q][2][act]; q_ = np.array(q_, float); nq = list(R[q][0])
            for j in arms:
                if names[j] in nq: q_[:, nq.index(names[j])] = Q[:, j]
            R[q][2][act] = (t_, q_.astype(np.float32), s_, c_)
if __name__ == '__main__':
    o = dict(x.split('=') for x in sys.argv[1:] if '=' in x); a = [x for x in sys.argv[1:] if '=' not in x]; R = reel.read(a[0]); R = {n: (x, r, dict(c)) for n, (x, r, c) in R.items()}; pf = tutma.props(a[2])
    for sp in a[3:]: job(R, pf, sp, 'show' in o)
    print(reel.write(a[1], {n: (x, (np.array(r)[:, :3], np.array(r)[:, 3:]), c) for n, (x, r, c) in R.items()}), 'bytes')
