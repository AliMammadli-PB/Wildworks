# yatan.py səhnə [səhnə ...]: düz uzadılmış barmaqları rahat əyir. Əl masada dinc yatanda barmaqlar xətkeş kimi düz idi; indi orta oynaqlar bir az qalxır, ucları olduğu hündürlükdə qalır.
# Yalnız ovucu aşağı baxan və barmaqları düz olan əldə (şəhadət-çeçələ oynaqlarının cəmi 18 dərəcədən az). Zamanda yumşaq; bilək, baş barmaq və yerlər dəyişmir. Hər səhnədə bir dəfə, saxla.py-dən sonra da olar.
import sys, numpy as np; from pathlib import Path; from scipy.ndimage import gaussian_filter1d as gs; from scipy.spatial.transform import Rotation as Ro
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import reel; from drape import stands, ROOM, AT
FI = {'index': (17, 10), 'middle': (24, 14), 'ring': (27, 16), 'pinky': (24, 14)}; SW = np.array(reel.SWAP)[:3, :3]; deg = lambda u, v: np.degrees(np.arccos(np.clip((u * v).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(v, axis=1), -1, 1)))
def hand(names, up, T, Q, S, sd):
    ix = names.index; G = stands(up, T, Q, S); P = lambda n: G[:, ix(n), :3, 3]; unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True); L = {f: [ix(f'{f}_0{k}_{sd}') for k in (1, 2, 3)] + [ix(next(n for n in names if n.startswith(f'{f}_04') and n.endswith('_' + sd)))] for f in FI}
    D = {f: [G[:, b, :3, 3] - G[:, a, :3, 3] for a, b in zip(q, q[1:])] for f, q in L.items()}; curl = np.mean([deg(d[0], d[1]) + deg(d[1], d[2]) for d in D.values()], 0); out = np.cross(P(f'index_01_{sd}') - P(f'hand_{sd}'), P(f'pinky_01_{sd}') - P(f'hand_{sd}')); up_ = unit(out)[:, 1] * (1 if sd == 'l' else -1)
    s = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1)); return G, L, D, curl, up_, s((18 - curl) / 7) * s((up_ - .55) / .2)
def job(R, st):
    for b in [b for b in R if b.endswith('Here') and b != 'Things']:
        names, up, _ = reel.bones(ROOM / f'{b}.glb')
        for act, c in R[b][2].items():
            T, Q, S = (np.asarray(x) for x in c[:3]); Qn = np.array(Q, float); told = []
            for sd in 'lr':
                G, L, D, curl, up_, w = hand(names, up, T, Q, S, sd)
                if w.max() < .3 or act == 'Knock' and sd == 'r': continue   # döyən əl bükülüdür
                w = gs(w, 3, mode='wrap' if act.endswith('_Loop') else 'nearest'); low = 0
                for f, (t2, t3) in FI.items():
                    q = L[f]; a = np.cross(D[f][0], [0, -1., 0]); a /= np.linalg.norm(a, axis=1, keepdims=True); rot = lambda t: Ro.from_rotvec(a * np.radians(t)[:, None]); y0 = sum(D[f])[:, 1]; e = np.zeros(len(w))
                    tip = lambda e: (rot(-e).apply(D[f][0]) + rot(t2 * w - e).apply(D[f][1]) + rot((t2 + t3) * w - e).apply(D[f][2]))[:, 1]
                    for _ in range(8): h = tip(e) - y0; g = (tip(e + 1) - tip(e)); e = np.clip(e - h / np.where(np.abs(g) < 1e-6, 1e-6, g), 0, 45)
                    low = max(low, float(np.abs(tip(e) - y0).max())); par = Ro.from_matrix(unit3(G[:, up[q[0]], :3, :3]))
                    for k, t in zip(q[:3], (-e, t2 * w - e, (t2 + t3) * w - e)):
                        W = rot(t) * Ro.from_matrix(unit3(G[:, k, :3, :3])); M = (par.inv() * W).as_matrix(); v = Ro.from_matrix(SW @ M @ SW).as_quat(); v *= np.where((v * Q[:, k]).sum(1) < 0, -1, 1)[:, None]; Qn[:, k] = np.where((w > 1e-3)[:, None], v, Q[:, k]); par = W
                told.append(f'{sd} {(w > .5).mean() * len(w) / 30:.1f} s, barmaq ucu {low * 1000:.1f} mm, ovuc {up_[w.argmax()]:.2f}')
            if told:
                R[b][2][act] = (T, Qn.astype(Q.dtype), S, *c[3:]); print(st, b, act, '|'.join(told), flush=True)
                for o in R:
                    if o != b and o[:3] == b[:3] and list(R[o][0]) == list(names) and act in R[o][2] and len(R[o][2][act][1]) == len(Q): fk = [i for i, n in enumerate(names) if n.split('_')[0] in FI]; t_, q_, *r_ = R[o][2][act]; q_ = np.array(q_); q_[:, fk] = Qn[:, fk]; R[o][2][act] = (t_, q_, *r_)
def unit3(M): return M / np.linalg.norm(M, axis=1, keepdims=True)
if __name__ == '__main__':
    for st in sys.argv[1:]:
        R = {n: (a, r, dict(x)) for n, (a, r, x) in reel.read(AT / f'{st}.reel').items()}; job(R, st); reel.write(AT / f'{st}.reel', {n: (a, (np.array(r)[:, :3], np.array(r)[:, 3:]), x) for n, (a, r, x) in R.items()})
