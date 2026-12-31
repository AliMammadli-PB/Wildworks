"""Cavidan comes to the fire of the dream (Source/Wildworks/GenesisDream.cpp): out of the dark, round the stump, and sits down as he sits in Fire_Loop. Made from his Walk_Loop and Idle_Loop
(the set of motions of 31 December), every foot nailed to the ground from where it lands until it leaves it. Written into Content/Genesis/Stages/guest.reel as Comes_L (he who watches is on his left) and Comes_R.
  python3 Tools/arrive.py <hereket_RaufHere.reel> [seconds]     tells how far a standing foot slides, how far a leg would have to stretch, and where he is every half second"""
import sys
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation as R, Slerp
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE / 'grips')]
import reel, yoxla
from tut import world, arm
ROOT = HERE.parent; REEL = ROOT / 'Content/Genesis/Stages/guest.reel'; WHO = 'RaufHere'; SEAT = (-2.34, 4.98, .358, 11)
names, up, *_ = yoxla.load(WHO); names = list(names); I = names.index
all_ = reel.read(REEL); body = all_[WHO]; walk = reel.read(sys.argv[1])[WHO][2]
smooth = lambda x: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(np.clip(x, 0, 1))
Y = lambda a: R.from_euler('y', a).as_matrix()
def mat(r, p): m = np.eye(4); m[:3, :3] = r; m[:3, 3] = p; return m
def poses(act, src): T, Q, S, _ = src[act]; return np.asarray(T, float), np.asarray(Q, float)
# The seat's own space: z is where he looks, x is his left, y is up, the ground is 0. The film's room looks along x there.
yaw = np.arctan2(np.cos(np.radians(SEAT[3])), -np.sin(np.radians(SEAT[3]))); SITS = mat(Y(yaw), (SEAT[0], SEAT[2], -SEAT[1])); FROM = np.linalg.inv(SITS)
WT, WQ = poses('Walk_Loop', walk); IT, IQ = poses('Idle_Loop', walk); FT, FQ = poses('Fire_Loop', body[2]); CYC = len(WT) - 1
fire = FROM @ world(names, up, FT[:1], FQ[:1])[0]
def at(T, Q, k):   # the locals of a loop between two of its pictures
    n = len(T) - 1; k = k % n; a = int(k); f = k - a; q0, q1 = Q[a], Q[a + 1]; q1 = np.where((q0 * q1).sum(-1, keepdims=True) < 0, -q1, q1); q = q0 * (1 - f) + q1 * f; return T[a] * (1 - f) + T[a + 1] * f, q / np.linalg.norm(q, axis=-1, keepdims=True)
def mix(a, b, w): q1 = np.where((a[1] * b[1]).sum(-1, keepdims=True) < 0, -b[1], b[1]); q = a[1] * (1 - w) + q1 * w; return a[0] * (1 - w) + b[0] * w, q / np.linalg.norm(q, axis=-1, keepdims=True)
LAND, OFF = {'l': 33, 'r': 12}, 22   # a foot lies flat from this picture of the walk on, for so many; measured on v3 of the set (Art/genesis/moves/hereket_RaufHere_v3.reel). the set itself lies beside it and has another walk: measure again before it is read here
STRIDE = .0290     # metres a picture of the walk (.871 m a second)
def ball_yaw(B, sd): f, b = B[I(f'foot_{sd}'), :3, 3], B[I(f'ball_{sd}'), :3, 3]; return np.arctan2(b[0] - f[0], b[2] - f[2])
def make(side):   # side: +1, he who watches sits on his left, so he comes from the right
    fps = 30; pace = .92; v0 = STRIDE * fps * pace; stand = (fire[I('foot_l'), :3, 3] + fire[I('foot_r'), :3, 3]) / 2; end = np.array([stand[0], stand[2] - .01])
    a1, a0 = np.radians(66) * side, np.radians(38) * side; way = lambda a: np.array([np.sin(a), np.cos(a)]); p0 = np.array([-4.7 * side, -3.6]); P = [p0, p0 + 2.4 * way(a0), end - 1.7 * way(a1), end]
    u = np.linspace(0, 1, 2001)[:, None]; C = (1 - u) ** 3 * P[0] + 3 * u * (1 - u) ** 2 * P[1] + 3 * u * u * (1 - u) * P[2] + u ** 3 * P[3]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; L = d[-1]; th = np.unwrap(np.arctan2(*np.gradient(C, axis=0).T))
    slow = 1.25; far = L - v0 * slow * .5; Tw = far / v0 + slow   # he comes to rest over the last second and a quarter
    n = int(round(Tw * fps)); t = np.arange(n + 1) / fps; s = np.where(t < Tw - slow, v0 * t, far + v0 * slow * (lambda x: x - x ** 3 + x ** 4 / 2)(np.clip((t - Tw + slow) / slow, 0, 1)))   # speed 1 - 3x² + 2x³
    last = 'l' if side > 0 else 'r'; first = 'r' if last == 'l' else 'l'
    phase = LAND[last] + 2 - (n - np.arange(n + 1)) * pace   # the foot that closes lands two pictures before the end
    sit, rest = int(2.1 * fps), int(.12 * fps); N = n + rest + sit; X = np.interp(s, d, C[:, 0]); Z = np.interp(s, d, C[:, 1]); H = np.interp(s, d, th); left = L - s; H = H * smooth(left / .85)   # in the last two steps he turns to the fire
    X, Z, H = (np.r_[q, np.full(N - n, q[-1])] for q in (X, Z, H)); phase = np.r_[phase, phase[-1] + pace * np.arange(1, N - n + 1)]
    calm = smooth((np.arange(N + 1) - (n - .9 * fps)) / (.9 * fps)); down = np.clip((np.arange(N + 1) - n - rest) / sit, 0, 1); w = smooth(down / .86); Fire = (FT[0], FQ[0]); G = []
    for k in range(N + 1):
        pose = mix(at(WT, WQ, phase[k]), at(IT, IQ, k), calm[k]); B = world(names, up, pose[0][None], pose[1][None])[0]; G.append(mat(Y(H[k]), (X[k], 0, Z[k])) @ B)
    G = np.stack(G); locs = []
    # what every bone but the pelvis and the legs does: his walk, then as he sits; the left hand has the glass from the first step on
    leg = {I(f'{b}_{q}') for b in ('thigh', 'calf', 'foot', 'ball', 'ball_leaf') for q in 'lr'}; hold = [i for i, b in enumerate(names) if b.endswith('_l') and b.split('_')[0] in ('index', 'middle', 'ring', 'pinky', 'thumb')]
    inv = np.linalg.inv; Loc = np.stack([G[:, i] if up[i] < 0 else inv(G[:, up[i]]) @ G[:, i] for i in range(len(names))], 1); FL = np.stack([fire[i] if up[i] < 0 else inv(fire[up[i]]) @ fire[i] for i in range(len(names))])
    def between(A, b, w): r = Slerp([0, 1], R.from_matrix(np.stack([A[:3, :3], b[:3, :3]])))(w).as_matrix(); return mat(r, A[:3, 3] * (1 - w) + b[:3, 3] * w)
    lean = np.sin(np.pi * np.clip(down / .97, 0, 1) ** .8) ** 1.5; out = G.copy(); pel = I('pelvis'); base = G[n + rest, pel]
    look = lambda k: np.arctan2(0 - X[k], 1.65 - Z[k]) - H[k]; turn_ = np.array([np.clip(np.angle(np.exp(1j * look(k))), -.75, .75) for k in range(N + 1)]) * smooth((np.arange(N + 1) - n + 2.6 * fps) / (1.6 * fps)) * (1 - smooth(down / .5))
    nod = np.array([.10 * (1 - w[k]) for k in range(N + 1)])
    for k in range(N + 1):
        W = out[k]
        if down[k] > 0:
            A = between(G[k, pel], fire[pel], w[k]); A[:3, 3] = [G[k, pel, 0, 3] * (1 - w[k]) + fire[pel, 0, 3] * w[k], G[k, pel, 1, 3] + (fire[pel, 1, 3] - G[k, pel, 1, 3]) * smooth(down[k] / .86) ** 1.25, G[k, pel, 2, 3] + (fire[pel, 2, 3] - G[k, pel, 2, 3]) * smooth(down[k] / .86) ** .85]
            A[:3, :3] = R.from_euler('x', .24 * lean[k]).as_matrix() @ A[:3, :3]; W[pel] = A
        for i in range(len(names)):
            if i == pel or i in leg or up[i] < 0: continue
            b = names[i]; Lk = between(Loc[k, i], FL[i], 1. if i in hold else w[k]); W[i] = W[up[i]] @ Lk
            if b in ('spine_01', 'spine_02', 'spine_03'): W[i, :3, :3] = R.from_euler('x', .15 * lean[k]).as_matrix() @ W[i, :3, :3]
            if b in ('neck_01', 'Head'): q = .4 if b == 'neck_01' else .6; W[i, :3, :3] = R.from_euler('yx', [q * turn_[k], 0]).as_matrix() @ R.from_rotvec(W[pel, :3, :3] @ [0, 0, 0]).as_matrix() @ W[i, :3, :3]; W[i, :3, :3] = R.from_rotvec(-q * .55 * lean[k] * np.array([1., 0, 0])).as_matrix() @ W[i, :3, :3]
    # the feet: nailed where they land
    slid = 0; fr = np.arange(N + 1)
    for sd in 'lr':
        f, b, bl, c, th_ = (I(f'{q}_{sd}') for q in ('foot', 'ball', 'ball_leaf', 'calf', 'thigh')); raw = G[:, f]; rb = G[:, b, :3, 3]; yaw_ = np.unwrap([ball_yaw(G[k], sd) for k in fr]); lands = [k for k in range(1, N + 1) if np.floor((phase[k] - LAND[sd]) / CYC) > np.floor((phase[k - 1] - LAND[sd]) / CYC)]
        lands = [k for k in lands if k <= n]; end_ = lands[-1]; st = []; e0 = int(round((LAND[sd] + OFF - phase[0]) % CYC / pace))   # the first one may stand already
        if (phase[0] - LAND[sd]) % CYC < OFF: st.append((0, e0))
        st += [(a, min(a + int(round(OFF / pace)), N)) for a in lands[:-1]]; keys = []
        db, dy = np.zeros((N + 1, 3)), np.zeros(N + 1); on = np.zeros(N + 1, bool)
        for a, z in st: m = (a + z) // 2; db[a:z + 1] = (rb[m] - rb[a:z + 1]) * [1, 0, 1]; dy[a:z + 1] = yaw_[m] - yaw_[a:z + 1]; on[a:z + 1] = True
        fb = fire[b, :3, 3]; db[end_:] = fb * [1, 0, 1] - rb[end_:] * [1, 0, 1]; dy[end_:] = np.angle(np.exp(1j * (ball_yaw(fire, sd) - yaw_[end_:]))); on[end_:] = True
        gaps = [(z, a) for (_, z), a in zip(st, [q[0] for q in st[1:]] + [end_])]
        if not on[0]: a = st[0][0]; db[:a] = db[a]; dy[:a] = dy[a]
        for z, a in gaps:
            if a > z + 1: q = smooth((fr[z:a + 1] - z) / (a - z)); db[z:a + 1] = db[z] * (1 - q[:, None]) + db[a] * q[:, None]; dy[z:a + 1] = dy[z] * (1 - q) + dy[a] * q
        z0 = gaps[-1][0]; flat = smooth((fr - z0) / max(1, end_ + 3 - z0)); goal = []
        for k in fr:
            T_ = mat(Y(dy[k]), 0 * rb[k]); T_[:3, 3] = rb[k] - T_[:3, :3] @ rb[k] + db[k]; T_[1, 3] -= .4 * max(0, rb[k, 1] - .02)   # the walk lifts its feet as over grass; he is tired
            A = T_ @ raw[k]; Bb = T_ @ G[k, b]
            if flat[k] > 0: Q_ = between(A, fire[f], flat[k]); Q_[1, 3] = A[1, 3] * (1 - flat[k]) + fire[f, 1, 3] * flat[k]; Lb = between(inv(A) @ Bb, FL[b], flat[k]); A = Q_; Bb = A @ Lb
            if k >= end_ + 3: A = fire[f].copy(); Bb = fire[b].copy()
            goal.append((A, Bb))
        out[:, f] = np.stack([g[0] for g in goal]); out[:, b] = np.stack([g[1] for g in goal]); out[:, bl] = out[:, b] @ FL[bl]
        for a, z in [*st, (end_ + 3, N)]: q = out[a:z + 1, b][:, [0, 2], 3]; slid = max(slid, np.linalg.norm(q - q[0], axis=1).max() * 100)
    # the pelvis comes down where a leg would have to be longer than it is
    a_, c_ = np.linalg.norm(FL[I('calf_l')][:3, 3]), np.linalg.norm(FL[I('foot_l')][:3, 3]); most = .992 * (a_ + c_); drop = np.zeros(N + 1); hip = {sd: out[:, pel] @ FL[I(f'thigh_{sd}')] for sd in 'lr'}
    for sd in 'lr': h, g = hip[sd][:, :3, 3], out[:, I(f'foot_{sd}'), :3, 3]; flat_ = np.linalg.norm((h - g)[:, [0, 2]], axis=1); drop = np.maximum(drop, (h - g)[:, 1] - np.sqrt(np.maximum(0, most ** 2 - flat_ ** 2)))
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    drop = gaussian_filter1d(maximum_filter1d(np.maximum(drop, 0), 9), 3.) * (1 - w); top = [i for i in range(len(names)) if i not in leg and up[i] >= 0]; out[:, top, 1, 3] -= drop[:, None]; miss = 0
    for sd in 'lr':
        th_, c, f = I(f'thigh_{sd}'), I(f'calf_{sd}'), I(f'foot_{sd}')
        pf = fire[c, :3, 3] - fire[th_, :3, 3]; zf = fire[f, :3, 3] - fire[th_, :3, 3]; zf /= np.linalg.norm(zf); pf = pf - zf * (pf @ zf); pf /= np.linalg.norm(pf); ps = []
        for k in fr:   # where the knee shows: as in the walk while it is bent, over the foot when the leg is all but straight
            h = (out[k, pel] @ FL[th_])[:3, 3]; z = out[k, f, :3, 3] - h; z /= np.linalg.norm(z); kn = G[k, c, :3, 3] - G[k, th_, :3, 3]; kn = kn - z * (kn @ z); a = ball_yaw(out[k], sd); fw = np.array([np.sin(a), 0, np.cos(a)]); p = kn / .12 + fw; ps.append(p / np.linalg.norm(p) * (1 - w[k]) + pf * w[k])
        ps = gaussian_filter1d(np.stack(ps), 2.5, axis=0, mode='nearest')
        for k in fr:
            h = (out[k, pel] @ FL[th_])[:3, 3]; g = out[k, f, :3, 3]; r = np.linalg.norm(g - h); miss = max(miss, r - (a_ + c_)); r = min(r, .9995 * (a_ + c_)); z = (g - h) / np.linalg.norm(g - h); p = ps[k] - z * (ps[k] @ z); p /= np.linalg.norm(p); x = (a_ ** 2 - c_ ** 2 + r * r) / (2 * r); e = h + z * x + p * np.sqrt(max(0, a_ ** 2 - x * x))
            # each bone turned from how it rests in Fire_Loop: along it, and with the knee's bend
            def frame(d, q): d = d / np.linalg.norm(d); s_ = np.cross(q, d); s_ /= np.linalg.norm(s_); return np.stack([d, s_, np.cross(d, s_)], 1)
            hf, ef, gf = fire[th_, :3, 3], fire[c, :3, 3], fire[f, :3, 3]
            out[k, th_] = mat(frame(e - h, p) @ frame(ef - hf, pf).T @ fire[th_, :3, :3], h); out[k, c] = mat(frame(g - e, p) @ frame(gf - ef, pf).T @ fire[c, :3, :3], e)
    # the left hand and its glass: held level before him, and where it is in Fire_Loop when he sits
    ch, hd = I('spine_03'), I('hand_l'); cp = np.stack([gaussian_filter1d(np.pad(out[:, ch, j, 3], 12, mode='reflect', reflect_type='odd'), 4.)[12:-12] for j in range(3)], 1); cp = cp * (1 - w[:, None]) + out[:, ch, :3, 3] * w[:, None]; hy = gaussian_filter1d(np.pad(H, 12, mode='edge'), 5.)[12:-12]; hy = hy * (1 - w); rel = fire[hd].copy(); rel[:3, 3] -= fire[ch, :3, 3]; pole = fire[I('lowerarm_l'), :3, 3] - fire[I('upperarm_l'), :3, 3]; far_ = 0; kids = {i: [j for j in range(len(names)) if up[j] == i] for i in range(len(names))}
    for k in fr:
        F_ = mat(Y(hy[k]), cp[k]); goal = F_ @ rel; goal[1, 3] += .05 * (1 - w[k]) + .006 * np.sin(phase[k] / CYC * 4 * np.pi) * (1 - calm[k]); W = out[k]; cl = I('clavicle_l'); W[cl] = W[up[cl]] @ FL[cl]; W[I('upperarm_l')] = W[cl] @ FL[I('upperarm_l')]; W[I('lowerarm_l')] = W[I('upperarm_l')] @ FL[I('lowerarm_l')]; W[hd] = W[I('lowerarm_l')] @ FL[hd]
        now, gone = arm(names, up, W, 'l', goal, Y(hy[k]) @ pole); far_ = max(far_, gone)
        for i, m in now.items(): W[i] = m
        for i in range(len(names)):
            if i in hold or (up[i] >= 0 and names[i].endswith('_l') and i not in leg and i not in now and up[i] not in (I('spine_03'),)): W[i] = W[up[i]] @ FL[i]
    out[:, 0] = fire[0]; print(f'side {side:+d}: {L:.1f} m, he stands at {n / fps:.2f} s, sits at {N / fps:.2f} s; a standing foot slides {slid:.2f} cm; leg too short by {max(0, miss) * 100:.1f} cm; arm by {far_ * 100:.1f} cm; the pelvis down by {drop.max() * 100:.1f} cm; end against Fire_Loop {np.abs(out[-1, 1:, :3, 3] - fire[1:, :3, 3]).max() * 100:.2f} cm')
    steps = sorted((k, sd) for sd in 'lr' for k in range(1, n + 1) if np.floor((phase[k] - LAND[sd] + 2) / CYC) > np.floor((phase[k - 1] - LAND[sd] + 2) / CYC)); return out, steps, n, N, w
def written(out, N, w):   # as the reel has it: every bone in its parent, the shapes of the face, and the glass that goes with the hand
    room = SITS @ out; T, Q = reel.locals_(room, up); T[:, 0], Q[:, 0] = FT[0, 0], FQ[0, 0]; f0 = {k: float(v[0]) for k, v in body[2]['Fire_Loop'][3].items()}; t = np.arange(N + 1) / 30
    shapes = {k: v * w for k, v in f0.items()}
    for q in ('blinkL', 'blinkR'): shapes[q] = np.maximum(shapes.get(q, 0), np.max([np.clip(1 - np.abs(t - x) / .1, 0, 1) for x in (1.1, 3.4, 5.2, 7.6, 9.3)], 0)) if q in f0 else shapes.get(q)
    shapes = {k: v for k, v in shapes.items() if v is not None}; now = (T, Q, np.ones(T.shape[:2]), shapes)
    th = all_['Things']; TT, TQ, TS, TV = th[2]['Fire_Loop']; g = th[0].index('cay_stekani'); T2, Q2, S2 = (np.repeat(np.asarray(x, float)[:1], N + 1, 0) for x in (TT, TQ, TS)); nm = th[0]; parent = 0
    SW = yoxla.SW; glass = SW @ yoxla.Q2M(np.asarray(TT, float)[0, g], np.asarray(TQ, float)[0, g]) @ SW; root = SW @ yoxla.Q2M(np.asarray(TT, float)[0, 0], np.asarray(TQ, float)[0, 0]) @ SW; hd = I('hand_l'); rel = np.linalg.inv(SITS @ fire[hd]) @ root @ glass; L = SW @ (np.linalg.inv(root) @ room[:, hd] @ rel) @ SW; T2[:, g] = L[:, :3, 3] * 100; Q2[:, g] = R.from_matrix(L[:, :3, :3]).as_quat()
    return now, (T2, Q2, S2, {k: np.repeat(np.asarray(v, float)[:1], N + 1) for k, v in TV.items()})
if __name__ == '__main__':
    import json
    told = {}
    for name, side in (('Comes_L', 1), ('Comes_R', -1)):
        out, steps, n, N, w = make(side); body[2][name], all_['Things'][2][name] = written(out, N, w); told[name] = {'long': round(N / 30, 3), 'sounds': [['step', round(k / 30, 3), .3, f'{WHO}.ball_{sd}'] for k, sd in steps] + [['cloth_move', round((n + 14) / 30, 2), .3, f'{WHO}.spine_03'], ['cloth_move', round((N - 14) / 30, 2), .22, f'{WHO}.pelvis']]}
    if 'dry' in sys.argv: sys.exit()
    reel.write(REEL, {b: (q[0], (np.array(q[1])[:, :3], np.array(q[1])[:, 3:]), q[2]) for b, q in all_.items()}); own = ROOT / 'Art/genesis/stages/guest'; a = json.loads((own / 'acts.json').read_text()); a['acts'].update(told); (own / 'acts.json').write_text(json.dumps(a), encoding='utf-8')
    s = json.loads((own / 'stage.json').read_text(encoding='utf-8'))
    for q in s['worn']: q[2] = sorted(set(q[2]) | set(told))
    (own / 'stage.json').write_text(json.dumps(s, ensure_ascii=False), encoding='utf-8'); print('written; now Tools/room_set.py')
