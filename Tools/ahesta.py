"""A hand that leaps gets the whole of the time round it for the same way: python3 Tools/ahesta.py <stage> <Body> <act> <l|r> <from s> <to s> [soft] [what the hand carries]
The arm goes through the poses it had, only the clock of the arm between the two moments is new: slow, quick, slow, along the way of the hand; soft: its own speed stays, only the leap in it is spread. Run once, after everything that writes the act (order: Tools/limber.py)."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, reel; from drape import stands
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as Ro, Slerp
def main(stage, body, act, side, t0, t1, *held):
    soft = 'soft' in held; held = [h for h in held if h != 'soft']
    P = reel.ROOT / f'Content/Genesis/Stages/{stage}.reel' if hasattr(reel, 'ROOT') else Path(__file__).resolve().parents[1] / f'Content/Genesis/Stages/{stage}.reel'; R = reel.read(P); n, rest, acts = R[body]; up = reel.bones(Path(__file__).resolve().parents[1] / f'Art/genesis/room/{body}.glb')[1]
    T, Q, S, *more = acts[act]; T, Q, S = (np.array(x, float) for x in (T, Q, S)); a, b = round(t0 * 30), round(t1 * 30); k = n.index(f'hand_{side}'); chest = n.index('spine_03')
    def way(): G = stands(up, T, Q, S); return np.einsum('fji,fj->fi', G[:, chest, :3, :3], G[:, k, :3, 3] - G[:, chest, :3, 3])   # as the chest sees it: the body goes on as it did
    was = stands(up, T, Q, S)[a:b + 1, k]; H = way()[a:b + 1]; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1) + 1e-5)]; x = np.linspace(0, 1, len(d)); want = d[-1] * x ** 3 * (10 - 15 * x + 6 * x * x)
    if soft: e = gaussian_filter1d(d - np.linspace(0, d[-1], len(d)), 3, mode='nearest') + np.linspace(0, d[-1], len(d)); w = np.clip(np.minimum(np.arange(len(d)), np.arange(len(d))[::-1]) / 5, 0, 1); want = np.maximum.accumulate(d + (e - d) * w)
    at = np.interp(want, d, np.arange(len(d)))
    arm = [i for i in range(len(n)) if on(i, n.index(f'clavicle_{side}'), up)]
    for i in arm: q = Ro.from_quat(Q[a:b + 1, i]); Q[a:b + 1, i] = Slerp(np.arange(len(d)), q)(at).as_quat(); T[a:b + 1, i] = np.stack([np.interp(at, np.arange(len(d)), T[a:b + 1, i, j]) for j in range(3)], 1)
    fast = lambda h: float(np.linalg.norm(np.diff(h, axis=0), axis=1).max() * 30); print(stage, body, act, side, 'fastest %.2f -> %.2f m/s' % (fast(H), fast(way()[a:b + 1])))
    acts[act] = (T, Q, S, *more); now = stands(up, T, Q, S)[a:b + 1, k]
    if held:   # it stays in the hand as it lay there
        tn, _, ta = R['Things']; tup = reel.bones(Path(__file__).resolve().parents[1] / f'Art/genesis/stages/{stage}/Props.glb')[1]; c = [np.array(x, float) for x in ta[act][:3]]; G = stands(tup, *c); near = np.clip(np.rint(at).astype(int), 0, len(d) - 1)
        for h in held: i = tn.index(h); lies = np.linalg.inv(was) @ G[a:b + 1, i]; G[a:b + 1, i] = now @ lies[near]
        for x, y in zip(c, reel.locals_(G, tup)): x[a:b + 1] = np.asarray(y)[a:b + 1]
        ta[act] = (*c, *ta[act][3:])
    reel.write(P, {b: (q[0], (np.array(q[1])[:, :3], np.array(q[1])[:, 3:]), q[2]) for b, q in R.items()})
def on(i, top, up):
    while i >= 0:
        if i == top: return True
        i = up[i]
    return False
if __name__ == '__main__': main(*sys.argv[1:5], float(sys.argv[5]), float(sys.argv[6]), *sys.argv[7:])
