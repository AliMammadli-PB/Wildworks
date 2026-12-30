"""How Nigar comes in, moved anew: she does not stop at the door, draws the leaf shut after her while she walks, stands before the kettle's place, bends to it and then steps back to where the talk begins.
The movement is made by the design's own engine (otaq-oyun/insanlar: perf_v8.py with another plan of steps); this puts it into the act 'Enter' of otaq.reel, her body and the door and the kettle that go with her hands, and the sounds of her steps into
acts.json. What moves on her face stays as it was, only her eyes and the folds of her sleeves go with the new movement. Then: live_acts.py, limber.py otaq, drape.py otaq, room_set.py.
  python3 Tools/nigar_in.py <old.pkl> <new.pkl>    (each: names, Q (n, bones, 3, 3) turns away from the T-pose, P places in metres, door and kettle (n, 4, 4), eye (n, 2) degrees; Z up)"""
import json, pickle, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); import reel
ROOT = Path(__file__).resolve().parents[1]; F = ROOT / 'Content/Genesis/Stages/otaq.reel'; ROOM = ROOT / 'Art/genesis/room'; FPS = 30
C = np.array([[1., 0, 0], [0, 0, 1], [0, -1, 0]]); C4 = np.eye(4); C4[:3, :3] = C
old, new = (pickle.load(open(a, 'rb')) for a in sys.argv[1:3]); A = reel.read(F); names, rest, acts = A['NigarHere']; T, Q, S, c = (np.asarray(x, float) if not isinstance(x, dict) else dict(x) for x in acts['Enter']); n = len(T)
nm, up, R0 = reel.bones(ROOM / 'NigarHere.glb'); assert list(nm) == list(names); at = [new['names'].index(b) for b in nm]
def whole(m): G = np.zeros((n, len(nm), 4, 4)); G[..., 3, 3] = 1; G[..., :3, :3] = C @ m['Q'][:n][:, at] @ C.T @ np.stack([b[:3, :3] for b in R0]); G[..., :3, 3] = m['P'][:n][:, at] @ C.T; return G
T1, Q1 = reel.locals_(whole(new), up); T0, Q0 = reel.locals_(whole(old), up)
sgn = lambda a, b: a * np.where((a * b).sum(-1, keepdims=True) < 0, -1., 1.); off = np.degrees(2 * np.arccos(np.clip(np.abs((Q0 * Q).sum(-1)), 0, 1))); print('the old plan against what the game has: turns up to %.2f degrees, places %.2f cm' % (off.max(), np.abs(T0 - T).max()))
Q1 = sgn(Q1, Q)
for i in range(1, n): Q1[i] = sgn(Q1[i], Q1[i - 1])
T1 = T + T1 - T0
e = new['eye'][:n]; c['lookL'], c['lookR'], c['lookU'], c['lookD'] = (np.clip(x, 0, 1).astype(np.float32) for x in (e[:, 0] / 28, -e[:, 0] / 28.4, e[:, 1] / 22, -e[:, 1] / 23))
def bend(m, k): a, b = (m['Q'][:n][:, m['names'].index(f'{x}_{k}')] for x in ('upperarm', 'lowerarm')); return np.degrees(np.arccos(np.clip((np.einsum('nij,nij->n', a, b) - 1) / 2, -1, 1)))
for f, k in (('Nigar_fold0', 'l'), ('Nigar_fold1', 'r')):
    if f in c: x = bend(old, k); o = np.argsort(x); y = np.maximum.accumulate(np.asarray(c[f])[o]); c[f] = np.interp(bend(new, k), x[o], y).astype(np.float32)
acts['Enter'] = (T1.astype(np.float32), Q1.astype(np.float32), S.astype(np.float32), c)
tn, trest, tacts = A['Things']; tT, tQ, tS, tc = tacts['Enter']; _, tup, _ = reel.bones(ROOM / 'RoomProps.glb'); tT, tQ = np.array(tT, float), np.array(tQ, float)
from drape import stands
G = stands(tup, tT, tQ, np.asarray(tS, float)); size = np.asarray(tS, float)
for b in ('door', 'kettle'): i = tn.index(b); G[:, i] = C4 @ new[b][:n] @ np.linalg.inv(old[b][:n]) @ C4.T @ G[:, i]
for b in ('door', 'kettle'): i = tn.index(b); M = np.linalg.inv(G[:, tup[i]]) @ G[:, i] if tup[i] >= 0 else G[:, i]; M = M.copy(); M[:, :3, :3] /= np.linalg.norm(M[:, :3, :3], axis=1, keepdims=True); M = reel.SWAP @ M @ reel.SWAP; q = reel.turned(M[:, :3, :3]); tQ[:, i] = sgn(q, tQ[:, i]); tT[:, i] = M[:, :3, 3] * 100
tacts['Enter'] = (tT.astype(np.float32), tQ.astype(np.float32), tS, tc)
J = json.loads((ROOM / 'acts.json').read_text(encoding='utf-8')); D = .75   # when the leaf begins to move, in the act's own seconds
J['acts']['Enter']['sounds'] = [['step_wetwood', .03, .3, 'NigarHere.ball_r'], ['step_wetwood', .57, .42, 'NigarHere.ball_l'], ['door_latch', .69, .55, 'door'], ['door_creak', .95, .4, 'door'], ['door_creak', D + 2.15, .16, 'door'], ['door_shut2', D + 3.77, .8, 'door'], ['door_plank', D + 3.88, .25, 'door'],
    *[['step_wetwood', round(D + t, 2), v, f'NigarHere.ball_{k}'] for t, v, k in ((.86, .6, 'r'), (1.48, .55, 'l'), (2.10, .55, 'r'), (2.76, .52, 'l'), (3.40, .5, 'r'), (4.06, .45, 'l'), (4.58, .35, 'r'), (6.28, .28, 'l'), (6.72, .28, 'r'), (7.14, .26, 'l'), (7.54, .26, 'r'))],
    ['cloth_move', D + 2.0, .22, 'NigarHere.spine_03'], ['kettle_put', D + 5.30, .5, 'kettle'], ['cloth_move', D + 6.1, .16, 'NigarHere.spine_03']]
(ROOM / 'acts.json').write_text(json.dumps(J, separators=(',', ':')) if '\n' not in (ROOM / 'acts.json').read_text(encoding='utf-8').strip() else json.dumps(J, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
print('otaq.reel', reel.write(F, {b: (m, (np.array(r)[:, :3], np.array(r)[:, 3:]), a) for b, (m, r, a) in A.items()}), 'bytes')
