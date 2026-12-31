"""A hand that really holds what is in it: for the time of the hold the wrist is tied to the thing, the fingers close until they touch it, the mouth of a glass stays free. After limber.py, before barmaq_ac.py and drape.py.
  python3 Tools/grips/tut.py <in.reel> <out.reel> <props.glb> "Body:Act:l|r:thing:<from s>:<to s>[:<comes over s>[:<goes over s>]]" [...] [low=<cm the hand sits lower>] [floor=<cm over its foot that stay free: a saucer>] [firm=<times stiffer against turning the hand>]"""
import re, sys, numpy as np
from pathlib import Path
H_ = str(Path(__file__).resolve().parent); sys.path[:0] = [H_, H_ + '/..']; import reel, yoxla, tutma
from barmaq_ac import SW, FI
from scipy.interpolate import RegularGridInterpolator
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
Q2M = yoxla.Q2M; FPS = 30
KEPT = {}   # one grip for one thing through all acts of a run
def turn(p, q): p, q = p / np.linalg.norm(p), q / np.linalg.norm(q); v = np.cross(p, q); n = np.linalg.norm(v); return np.eye(3) if n < 1e-9 else Ro.from_rotvec(v / n * np.arctan2(n, p @ q)).as_matrix()
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
class Round:   # a turned thing (glass): how far a point is from its skin, less than nothing inside; the mouth counts as closed
    def __init__(s, tr):
        P, _ = tutma.sampled(tr, 80000); s.y0, y1 = P[:, 1].min(), P[:, 1].max(); u = P[:, 1] > s.y0 + .03; s.c = (P[u].min(0) + P[u].max(0))[[0, 2]] / 2; r = np.hypot(P[:, 0] - s.c[0], P[:, 2] - s.c[1]); s.h = y1 - s.y0
        k = ((P[:, 1] - s.y0) / .003).astype(int); rr = np.array([r[k == q].max() if (k == q).any() else 0 for q in range(k.max() + 1)]); rr[rr > .048] = 0; f = np.flatnonzero(rr); rr = np.interp(np.arange(len(rr)), f, rr[f]); s.rr = rr
        hh = (np.arange(len(rr)) + .5) * .003; edge = np.r_[np.c_[np.linspace(0, rr[0], 20), np.zeros(20)], np.c_[np.interp(np.linspace(0, s.h, 300), hh, rr), np.linspace(0, s.h, 300)], np.c_[np.linspace(rr[-1], 0, 20), np.full(20, s.h)]]
        a, b = np.linspace(0, .16, 161), np.linspace(-.1, .2, 301); A, B = np.meshgrid(a, b, indexing='ij'); d = np.sqrt(((np.stack([A, B], -1)[:, :, None] - edge) ** 2).sum(-1)).min(-1); ins = (B > 0) & (B < s.h) & (A < np.interp(B, hh, rr)); s.g = RegularGridInterpolator((a, b), np.where(ins, -d, d), bounds_error=False, fill_value=None)
    def far(s, x): return s.g(np.stack([np.clip(np.hypot(x[..., 0] - s.c[0], x[..., 2] - s.c[1]), 0, .16), np.clip(x[..., 1] - s.y0, -.1, .2)], -1))
def world(names, up, T, Q): return np.stack(tutma.world(names, up, T, Q, np.ones(T.shape[:2])), 1)
class Solid:   # any other thing (the handle of a kettle): how far a point is from its skin, less than nothing inside
    def __init__(s, tr): from scipy.spatial import cKDTree; P, s.N = tutma.sampled(tr, 250000); s.t = cKDTree(P); s.c = P.mean(0)[[0, 2]]; s.y0 = P[:, 1].min(); s.h = 9.
    def far(s, x): d, j = s.t.query(x); v = ((x - s.t.data[j]) * s.N[j]).sum(-1); return np.where(v < -.6 * d, -d, d)
def arm(names, up, B, sd, goal, pole=None):   # the bones of an arm (matrices of one moment) whose hand gets to <goal>: the elbow keeps its side or goes where <pole> shows, the shoulder gives up to 5 cm; and how much is missing
    i = lambda x: names.index(f'{x}_{sd}'); u, l, hand, cv = i('upperarm'), i('lowerarm'), i('hand'), i('clavicle'); s_, e, w = (B[j, :3, 3] for j in (u, l, hand)); a, c_ = np.linalg.norm(e - s_), np.linalg.norm(w - e); g = goal[:3, 3]; r = np.linalg.norm(g - s_); o = B[cv, :3, 3]; now = {}; miss = min(.05, r - .985 * (a + c_)); long = 0
    if miss > 0:   # the shoulder goes after the hand
        C = B[cv].copy()
        for _ in range(3): to = s_ + (g - s_) / np.linalg.norm(g - s_) * miss; m = turn(s_ - o, to - o); C[:3, :3] = m @ C[:3, :3]; s_ = o + m @ (s_ - o); miss = max(0, np.linalg.norm(g - s_) - .985 * (a + c_))
        now[cv] = C; e = e + s_ - B[u, :3, 3]; w = w + s_ - B[u, :3, 3]; r = np.linalg.norm(g - s_)
    if r > .995 * (a + c_): long = r - .995 * (a + c_); g = s_ + (g - s_) / r * .995 * (a + c_); r = .995 * (a + c_)
    z = (g - s_) / r; p = e - s_ if pole is None else pole; p = p - z * (p @ z); p = p / np.linalg.norm(p); t = (a * a - c_ * c_ + r * r) / (2 * r); e2 = s_ + z * t + p * np.sqrt(max(0, a * a - t * t)); goal = goal.copy(); goal[:3, 3] = g
    U, L = B[u].copy(), B[l].copy(); U[:3, 3] = s_; U[:3, :3] = turn(e - s_, e2 - s_) @ B[u, :3, :3]; L[:3, :3] = turn(w - e, g - e2) @ B[l, :3, :3]; L[:3, 3] = e2; now.update({u: U, l: L, hand: goal}); return now, long
def job(R, pf, spec, low=0., floor=0., firm=1.):
    b, act, sd, thing, t0, t1, *more = spec.split(':'); fin, fout = [float(x) for x in more] + [.6, .5][len(more):]; names, up, ib, V, W, K, S, E = yoxla.load(b); names = list(names); T, Q, Sc, sh = R[b][2][act]; Q = np.array(Q, float); T = np.array(T, float)
    pn, pu, pr, O = pf; rn = list(R['Things'][0]); tT, tQ, tS, _ = R['Things'][2][act]; n = min(len(T), len(tT)); PW = tutma.world(rn, [rn.index(pn[pu[pn.index(x)]]) if x in pn and pu[pn.index(x)] >= 0 else -1 for x in rn], tT[:n], tQ[:n], tS[:n])
    P = PW[rn.index(thing)] @ np.linalg.inv(pr[pn.index(thing)]); tr = O[thing]
    if re.match('glass|stekan|cay_stekani', thing): wide_ = [np.ptp(tr[::7].reshape(-1, 3) @ m[:3, :3].T, 0)[[0, 2]].sum() for m in P[::15]]; st_ = P[::15][int(np.argmin(wide_))]; tr = tr @ st_[:3, :3].T + st_[:3, 3]; P = P @ np.linalg.inv(st_)   # the glass as it stands: its rest may be a tilted one
    G = (Round if re.match('glass|stekan|cay_stekani', thing) else Solid)(tr); cup = isinstance(G, Round); BW = world(names, up, T[:n], Q[:n]); f0, f1 = int(round(float(t0) * FPS)), min(n - 1, int(round(float(t1) * FPS))); hold = np.arange(f0, f1 + 1); i = lambda x: names.index(f'{x}_{sd}'); hand = i('hand')
    rel = np.linalg.inv(P[hold]) @ BW[hold, hand]; mid = hold[np.abs(rel[:, :3, 3] - np.median(rel[:, :3, 3], 0)).sum(1).argmin()]; M0 = np.linalg.inv(P[mid]) @ BW[mid]; HW = M0[hand]; HI = np.linalg.inv(HW)   # everything in the frame of the standing thing
    ch = {f: [i(f'{f}_0{k}') for k in (1, 2, 3)] for f in FI}; dm = K[np.arange(len(V)), W.argmax(1)]; mine = [hand, *[x for f in FI for x in ch[f]]]; extra = [k for k, x in enumerate(names) if x.endswith('_' + sd) and 'metacarpal' in x]; rng = np.random.default_rng(0)
    vi = np.concatenate([rng.permutation(np.flatnonzero(dm == j))[:90 if j != hand else 260] for j in mine + extra]); seg = dm[vi]; Vh = np.c_[V[vi], np.ones(len(vi))]; use = np.unique(K[vi][W[vi] > 0]); wt = {j: (W[vi] * (K[vi] == j)).sum(1) for j in use}
    lat = M0[ch['pinky'][0], :3, 3] - M0[ch['index'][0], :3, 3]; ax = {}   # the axes the joints bend about, in the frame of the thing; bending goes the way the finger is already bent
    for f in FI:
        p1, p2, p3 = (M0[j, :3, 3] for j in ch[f]); tip = p3 + M0[ch[f][2], :3, :3] @ np.array([0, 0, 0.]); d = p2 - p1; a = np.cross(p2 - p1, p3 - p2); l = lat - d * (lat @ d) / (d @ d); l /= np.linalg.norm(l)
        if f == 'thumb': a /= np.linalg.norm(a) + 1e-9; ax[f] = a; continue
        ax[f] = l * np.sign(a @ l or 1)
    c = P.dtype.type; axis = np.array([G.c[0], 0, G.c[1]]); pc = M0[ch['middle'][0], :3, 3]
    def put(x):   # the hand's bones in the frame of the thing for these joints
        D = np.eye(4); D[:3, :3] = Ro.from_rotvec(x[3:6]).as_matrix(); D[:3, 3] = HW[:3, 3] + x[:3] - D[:3, :3] @ HW[:3, 3]; X = {j: M0[j] for j in use}; X[hand] = M0[hand]; q = 6
        for f in FI:
            m = np.eye(4)
            for k, j in enumerate(ch[f]):
                if f == 'thumb': v = ax[f] * x[q + k]; v = v + (np.cross(ax[f], M0[ch[f][1], :3, 3] - M0[j, :3, 3]) / np.linalg.norm(M0[ch[f][1], :3, 3] - M0[j, :3, 3]) * x[q + 3] if k == 0 else 0)
                else: v = ax[f] * (x[q] if k == 0 else x[q + 1] * (1 if k == 1 else .65))
                A = np.eye(4); A[:3, :3] = Ro.from_rotvec(v).as_matrix(); o = M0[j, :3, 3]; A[:3, 3] = o - A[:3, :3] @ o; m = m @ A; X[j] = m @ M0[j]
            q += 4 if f == 'thumb' else 2
        return {j: D @ m for j, m in X.items()}
    def skin(x): X = put(x); return sum(wt[j][:, None] * np.einsum('ij,nj->ni', (X[j] @ ib[j])[:3], Vh) for j in use)
    N = 6 + 4 + 8; stiff = np.r_[[.6] * 3, [.35 * firm] * 3, np.full(12, .12)]; scale = np.r_[[.03] * 3, [.3] * 3, [.6, .6, .6, .5], [.8] * 8]; aim = np.zeros(N); aim[1] = -low / 100; wide = np.r_[[.06] * 3, [.6] * 3, [.9] * 4, [1.2] * 8]
    pads = [(seg == ch[f][k], w) for f in FI for k, w in (((2, 1.), (1, .7), (0, .25)) if cup else ((2, .7), (1, 1.), (0, .8))) if not (f == 'thumb' and k == 0)] + [(seg == hand, .5 if cup else .9)]
    ks = hold[np.linspace(0, len(hold) - 1, 12).astype(int)]; sh_ = BW[ks, i('upperarm'), :3, 3]; full = .99 * (np.linalg.norm(BW[mid, i('lowerarm'), :3, 3] - BW[mid, i('upperarm'), :3, 3]) + np.linalg.norm(BW[mid, hand, :3, 3] - BW[mid, i('lowerarm'), :3, 3]))
    def cost(x):
        X = skin(x); d = G.far(X); r = [(x - aim) / scale * stiff]
        for m, w in pads: r.append([w * np.clip(np.sort(d[m])[:6].mean(), -.02, .05) / .004])   # touches
        r.append(np.minimum(0, d + .0008) / .004 * .6); r.append(np.maximum(0, X[seg != hand, 1] - (G.y0 + G.h - .014)) / .01 * .12); r.append(np.minimum(0, X[:, 1] - G.y0 - .004 - floor / 100) / .004 * .3)   # does not go in, leaves the mouth free, stays over what the thing stands on
        w = np.einsum('kij,j->ki', P[ks], np.r_[HW[:3, 3] + x[:3], 1])[:, :3]; r.append(np.maximum(0, np.linalg.norm(w - sh_, axis=1) - full - .035) / .004 * .6)   # stays within the arm's length and what the shoulder can give
        return np.concatenate(r)
    best = None; old = KEPT.get((b, sd, thing))
    if old is not None: new = old; print(f'{spec}: the grip of the act before; the hand moved {np.linalg.norm(new[hand][:3, 3] - HW[:3, 3]) * 100:.1f} cm', flush=True)
    for start in () if old is not None else (np.zeros(N), np.r_[0, -.02 - low / 100, 0, np.zeros(N - 3)], np.r_[0, -.01, 0, 0, 0, 0, .2, .2, .2, .3, np.full(8, .25)], np.r_[0, -.01, 0, 0, 0, 0, .2, .2, .2, -.3, np.full(8, .25)]):
        s = least_squares(cost, np.clip(start, -wide * .99, wide * .99), bounds=(-wide, wide), x_scale=scale, max_nfev=60 if cup else 40)
        if best is None or s.cost < best.cost: best = s
    if old is None:
        x = best.x; X = skin(x); d = G.far(X); d0 = G.far(skin(np.zeros(N))); say = lambda d: ' '.join(f'{f} {np.sort(d[(seg == ch[f][2])])[:6].mean() * 1000:.0f}' for f in FI) + f' palm {d[seg == hand].min() * 1000:.0f} deepest {-d.min() * 1000:.0f}'
        top = lambda X: ' '.join(f'{f} {(X[seg == ch[f][2], 1].max() - G.y0 - G.h) * 1000:.0f}' for f in FI)
        print(f'{spec}: gaps in mm before: {say(d0)}; now: {say(d)}; tips over the mouth: {top(skin(np.zeros(N)))} -> {top(X)}; the hand moved {np.linalg.norm(x[:3]) * 100:.1f} cm {np.degrees(np.linalg.norm(x[3:6])):.0f} deg; cost {best.cost:.1f}', flush=True); new = KEPT[(b, sd, thing)] = put(x)
    f = np.arange(n); hw = np.where(f < f0, smooth((f - (f0 - 4 - fin * FPS)) / (fin * FPS)), np.where(f > f1, 1 - smooth((f - f1 - 2) / (fout * FPS)), 1.)); cl = np.where(f < f0, smooth((f - f0 + 9) / 9), np.where(f > f1, 1 - smooth((f - f1) / 9), 1.))   # when the wrist, when the fingers
    aimed = BW[:, hand].copy(); aimed[hold] = P[hold] @ new[hand]; first, last = np.linalg.inv(BW[f0, hand]) @ aimed[f0], np.linalg.inv(BW[f1, hand]) @ aimed[f1]; long = 0
    for k in np.flatnonzero((hw > 0) | (cl > 0)):
        B = BW[k]
        if hw[k] > 0:
            goal = aimed[k] if f0 <= k <= f1 else None
            if goal is None: D = first if k < f0 else last; goal = np.eye(4); goal[:3, :3] = B[hand, :3, :3] @ Ro.from_rotvec(Ro.from_matrix(D[:3, :3]).as_rotvec() * hw[k]).as_matrix(); goal[:3, 3] = B[hand, :3, 3] + hw[k] * (aimed[f0 if k < f0 else f1][:3, 3] - BW[f0 if k < f0 else f1, hand, :3, 3])
            now, much = arm(names, up, B, sd, goal); long = max(long, much)
        else: now = {hand: B[hand]}
        for j, m in now.items(): par = now.get(up[j], B[up[j]]); Q[k, j] = Ro.from_matrix((SW @ np.linalg.inv(par) @ m @ SW)[:3, :3]).as_quat()
        for fi in FI:
            for j in ch[fi]:
                par = new[up[j]] if up[j] in new else M0[up[j]] if up[j] not in mine else new[up[j]]; q = Ro.from_matrix((SW @ np.linalg.inv(par) @ new[j] @ SW)[:3, :3]).as_quat(); o = Q[k, j] / np.linalg.norm(Q[k, j]); q = q * (1 if q @ o >= 0 else -1); q = o * (1 - cl[k]) + q * cl[k]; Q[k, j] = q / np.linalg.norm(q)
    if long: print(f'    out of reach by {long * 100:.1f} cm at most')
    for q in R:   # the other bodies of the same person take the same arm
        if q[:3] == b[:3] and act in R[q][2] and len(R[q][2][act][1]) == len(Q):
            t_, q_, s_, c_ = R[q][2][act]; q_ = np.array(q_, float); nq = list(R[q][0])
            for j in [i('clavicle'), i('upperarm'), i('lowerarm'), hand, *[x for f in FI for x in ch[f]]]:
                if names[j] in nq: q_[:, nq.index(names[j])] = Q[:, j]
            R[q][2][act] = (t_, q_.astype(np.float32), s_, c_)
if __name__ == '__main__':
    o = dict(x.split('=') for x in sys.argv[1:] if '=' in x); a = [x for x in sys.argv[1:] if '=' not in x]; R = reel.read(a[0]); R = {n: (x, r, dict(c)) for n, (x, r, c) in R.items()}; pf = tutma.props(a[2])
    for sp in a[3:]: job(R, pf, sp, float(o.get('low', 0)), float(o.get('floor', 0)), float(o.get('firm', 1)))
    print(reel.write(a[1], {n: (x, (np.array(r)[:, :3], np.array(r)[:, 3:]), c) for n, (x, r, c) in R.items()}), 'bytes')
