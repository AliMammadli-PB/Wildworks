"""Movements that no film has, put together out of those that are there, and added to the reels of their stages:
  s5  the first night's two knocks: his hand leaves the radio's knob, knocks twice on the table before it and goes back; the eyes go down to it with him (the same two knocks as in Coast 4, otaq 'Knock')
  s4  Cavidan does not come back: the full glass and the clock at 23:16, he calls him, Nigar bids him call again, he calls again; at the window; and once more towards morning (the hand on the radio is that of s5's nights)
After Tools/stage_acts.py has written the stage anew, before limber.py and drape.py; then room_set.py.
  python3 Tools/more_acts.py s5
  python3 Tools/more_acts.py s4"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); import reel
from limber import Body, about, unit, mul, quat, slerp, smooth01, lay, UPW
ROOT = Path(__file__).resolve().parents[1]; AT = ROOT / 'Content/Genesis/Stages'; FPS = 30
def still(c, n, at=None): i = np.minimum(np.arange(n), len(c[0]) - 1) if at is None else np.full(n, at); return tuple(np.asarray(x)[i].copy() for x in c[:3]) + ({k: np.asarray(v)[i].copy() for k, v in c[3].items()},)
def round_(c, n): i = np.arange(n) % (len(c[0]) - 1); return tuple(np.asarray(x)[i].copy() for x in c[:3]) + ({k: np.asarray(v)[i].copy() for k, v in c[3].items()},)   # a movement that goes round, for so many pictures
def save(st, A, acts):
    f = ROOT / f'Art/genesis/stages/{st}/acts.json'; J = json.loads(f.read_text(encoding='utf-8')); J['acts'].update(acts); f.write_text(json.dumps(J, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    f = ROOT / f'Art/genesis/stages/{st}/stage.json'; s = json.loads(f.read_text(encoding='utf-8')); rows = lambda l: '[\n' + ',\n'.join('  ' + json.dumps(v) for v in l) + ']'   # as Tools/stage_acts.py writes it
    for w in s.get('worn', []): w[2] = sorted(set(w[2]) | set(acts))
    f.write_text('{' + ',\n'.join(f'"{k}": {rows(v) if k in ("puts", "lights") else json.dumps(v)}' for k, v in s.items()) + '}\n', encoding='utf-8')
    print(st + '.reel', reel.write(AT / f'{st}.reel', {b: (n, (np.array(r)[:, :3], np.array(r)[:, 3:]), a) for b, (n, r, a) in A.items()}), 'bytes')
def knock():
    N = 72; SPOT = np.array([.035, 0, -.235]); TURN = np.radians(-14); DIP = np.radians(15)
    A, O = reel.read(AT / 's5.reel'), reel.read(AT / 'otaq.reel'); t = np.arange(N) / FPS
    def still(c, n=N): i = np.minimum(np.arange(n), len(c[0]) - 1); return tuple(np.asarray(x)[i].copy() for x in c[:3]) + ({k: np.asarray(v)[i].copy() for k, v in c[3].items()},)
    for b, (names, rest, acts) in A.items():
        if 'Waits1_Loop' in acts: acts['Quiet_Loop'] = tuple(np.asarray(x).copy() for x in acts['Waits1_Loop'][:3]) + ({k: np.asarray(v).copy() for k, v in acts['Waits1_Loop'][3].items()},); acts['Knock'] = still(acts['Waits1_Loop'])
    w = smooth01(t / .62) * smooth01((N / FPS - .12 - t) / .72)
    for who in ('EliHere', 'EliShade'):
        b = Body('EliHere') if who == 'EliHere' else None
        if b is None: continue
        c = A[who][2]['Knock']; T, Q = np.asarray(c[0], float).copy(), np.asarray(c[1], float).copy(); r = O[who][2]['Knock']; src = np.clip(np.arange(N), 8, 47); K = b.pose(tuple(np.asarray(x)[src] for x in r[:3])); at = b.i('hand_r'); m = b.i('middle_01_r')
        for j, ang in (('spine_01', 1.5), ('spine_02', 2.), ('spine_03', 2.)):   # he leans to it a little
            G = b.pose((T, Q, c[2])); i = b.i(j); side = unit((G[:, b.i('upperarm_l'), :3, 3] - G[:, b.i('upperarm_r'), :3, 3]) * [1, 0, 1]); D = about(side, np.radians(ang) * w) @ b.turn(G, j); lay(b, G, Q, T, [j], {j: D}, np.ones(N))
        G = b.pose((T, Q, c[2])); R = about(np.broadcast_to(UPW, (N, 3)), np.full(N, TURN)); mid = K[17, m, :3, 3] * [1, 0, 1]; W1 = mul(R, K[:, at, :3, 3] - mid) + SPOT; H1 = R @ b.turn(K, 'hand_r')
        W0, H0 = G[:, at, :3, 3], b.turn(G, 'hand_r'); arc = np.sin(np.pi * np.clip(t / .62, 0, 1)) * .05 + np.sin(np.pi * np.clip((t - (N / FPS - .84)) / .72, 0, 1)) * .05; W = W0 * (1 - w)[:, None] + W1 * w[:, None] + UPW * arc[:, None]; H = quat(slerp(reel.turned(H0), reel.turned(H1), w))
        E0 = G[:, b.i('lowerarm_r'), :3, 3]; S = G[:, b.i('upperarm_r'), :3, 3]; n = unit(W - S); ref = unit(E0 - S); E, Du, Df, tt, e = b.chain('r', S, W, H, np.zeros(N), ref); lay(b, G, Q, T, ['upperarm_r', 'lowerarm_r', 'hand_r'], {'upperarm_r': Du, 'lowerarm_r': Df, 'hand_r': H}, np.ones(N))
        for f in b.arm['r']['fingers']: i = b.i(f); Q[:, i] = slerp(Q[:, i], np.asarray(r[1], float)[src][:, i], w)
        A[who][2]['Knock'] = (T.astype(np.float32), Q.astype(np.float32), c[2], c[3]); G = b.pose((T, Q, c[2])); print('hand off its place by %.1f mm, elbow bent at least %.0f degrees' % (np.linalg.norm(G[:, at, :3, 3] - W, axis=1).max() * 1000, np.degrees(e).min()), 'knuckles lowest', (G[:, b.i('middle_02_r'), 1, 3].min() - .76).round(3), 'over the table')
    nm, _, acts = A['Things']; T = np.asarray(acts['Knock'][0], float).copy(); e, to, up = (T[:, nm.index(x)] for x in ('eye', 'eyeto', 'eyeup')); d, u = to - e, up - e; right = unit(np.cross(d, u)); v = -DIP * smooth01(t / .7) * smooth01((N / FPS - t) / .8); spin = lambda x: x * np.cos(v)[:, None] + np.cross(right, x) * np.sin(v)[:, None]
    T[:, nm.index('eyeto')], T[:, nm.index('eyeup')] = e + spin(d), e + spin(u); acts['Knock'] = (T.astype(np.float32), *acts['Knock'][1:])
    waits = json.loads((ROOT / 'Art/genesis/stages/s5/acts.json').read_text(encoding='utf-8'))['acts']['Waits1_Loop']
    save('s5', A, {'Knock': dict(long=round((N - 1) / FPS, 3), sounds=[['cloth_move', .05, .2, 'eye'], ['Signal_knock', .85, .9, 'EliHere.hand_r'], ['Signal_knock', 1.17, .8, 'EliHere.hand_r']]), 'Quiet_Loop': waits})

RADIO = 26. - 22., -40. + 35.5   # how much further the radio stands on this table than on that of the nights, cm in the reel
def late():
    A, B = reel.read(AT / 's4.reel'), reel.read(AT / 's5.reel'); ramp = lambda n, a, b: smooth01((np.arange(n) / FPS - a) / (b - a))
    b = Body('EliHere'); hand = b.i('hand_r'); off = np.array([RADIO[0], 0, RADIO[1]]) / 100; base, night = A['EliHere'][2], B['EliHere'][2]; names = A['Things'][0]; eye3 = [names.index(x) for x in ('eye', 'eyeto', 'eyeup')]
    KNOB, CLOCK, GLASS, CHAIR, HER = np.array([57., -44, 72]), np.array([102., -190, 166]), np.array([2.4, -82.4, 73.9]), np.array([6., -150, 92]), np.array([-84., -122, 117])
    said, leant = {}, {}
    def body(name, n, reach, press=()):   # he sits as when the glass was left; reach: how far his hand is on the way to the radio, 0..1; press: from when until when the key is down
        c = round_(base['Empty_Loop'], n); T, Q = np.asarray(c[0], float), np.asarray(c[1], float); w = np.asarray(reach, float); down = np.zeros(n)
        for p, q in press: down = np.maximum(down, ramp(n, p - .08, p + .02) * (1 - ramp(n, q - .02, q + .1)))
        if w.max() > 0:
            f0, f1 = 72, 40; K = b.pose(tuple(np.asarray(x)[[f0, f1]] for x in night['Calls1'][:3])); W1 = K[0, hand, :3, 3] * (1 - down)[:, None] + K[1, hand, :3, 3] * down[:, None] + off; H = b.turn(K, 'hand_r'); H1 = quat(slerp(np.repeat(reel.turned(H[:1]), n, 0), np.repeat(reel.turned(H[1:]), n, 0), down))
            e5 = unit(K[0, b.i('lowerarm_r'), :3, 3] - K[0, b.i('upperarm_r'), :3, 3])
            g0 = b.pose((T, Q, c[2])); h0, l0, L0 = g0[:, b.i('Head'), :3, 3], g0[:, b.i('hand_l'), :3, 3], b.turn(g0, 'hand_l'); el = unit(g0[:, b.i('lowerarm_l'), :3, 3] - g0[:, b.i('upperarm_l'), :3, 3])
            for j, a in (('spine_01', 6.5), ('spine_02', 6.), ('spine_03', 5.)): G = b.pose((T, Q, c[2])); side = unit((G[:, b.i('upperarm_l'), :3, 3] - G[:, b.i('upperarm_r'), :3, 3]) * [1, 0, 1]); lay(b, G, Q, T, [j], {j: about(side, np.radians(a) * w) @ b.turn(G, j)}, np.ones(n))
            G = b.pose((T, Q, c[2])); lay(b, G, Q, T, ['clavicle_r'], {'clavicle_r': about(np.broadcast_to(UPW, (n, 3)), np.radians(11) * w) @ b.turn(G, 'clavicle_r')}, np.ones(n))   # the shoulder goes with the arm
            G = b.pose((T, Q, c[2])); _, Du, Df, _, _ = b.chain('l', G[:, b.i('upperarm_l'), :3, 3], l0, L0, np.zeros(n), el); lay(b, G, Q, T, ['upperarm_l', 'lowerarm_l', 'hand_l'], {'upperarm_l': Du, 'lowerarm_l': Df, 'hand_l': L0}, np.ones(n))   # the other hand stays on the table
            G = b.pose((T, Q, c[2])); leant[name] = (G[:, b.i('Head'), :3, 3] - h0)[:, [0, 2, 1]] * 100; W0, H0 = G[:, hand, :3, 3], b.turn(G, 'hand_r'); S = G[:, b.i('upperarm_r'), :3, 3]; e4 = unit(G[:, b.i('lowerarm_r'), :3, 3] - S)
            W = W0 * (1 - w)[:, None] + W1 * w[:, None] + UPW * (np.sin(np.pi * w) * .07)[:, None]; H = quat(slerp(reel.turned(H0), reel.turned(H1), w)); E, Du, Df, _, e = b.chain('r', S, W, H, np.zeros(n), unit(e4 * (1 - w)[:, None] + e5 * w[:, None]))
            lay(b, G, Q, T, ['upperarm_r', 'lowerarm_r', 'hand_r'], {'upperarm_r': Du, 'lowerarm_r': Df, 'hand_r': H}, np.ones(n)); q0, q1 = (np.asarray(night['Calls1'][1], float)[f] for f in (f0, f1))
            for f in b.arm['r']['fingers']: i = b.i(f); Q[:, i] = slerp(Q[:, i], slerp(np.repeat(q0[None, i], n, 0), np.repeat(q1[None, i], n, 0), down), w)
            G = b.pose((T, Q, c[2])); print(name, 'hand off by %.1f mm, quickest %.2f m/s, elbow %.0f..%.0f' % (np.linalg.norm(G[:, hand, :3, 3] - W, axis=1).max() * 1000, np.linalg.norm(np.diff(G[:, hand, :3, 3], axis=0), axis=1).max() * FPS, np.degrees(e).min(), np.degrees(e).max()))
        base[name] = T.astype(np.float32), Q.astype(np.float32), c[2], c[3]
    def her(name, n, away, up=None):   # Nigar: away 0 she looks at him, 1 out at the sea, .4 at the radio
        p, q = round_(A['NigarHere'][2]['Empty_Loop'], n), round_(A['NigarHere'][2]['Sea_Loop'], n); w = np.asarray(away, float); mixed = {k: p[3].get(k, np.zeros(n)) * (1 - w) + q[3].get(k, np.zeros(n)) * w for k in {**p[3], **q[3]}}
        T, Q = p[0] * (1 - w)[:, None, None] + q[0] * w[:, None, None], slerp(np.asarray(p[1], float), np.asarray(q[1], float), np.repeat(w[:, None], p[1].shape[1], 1))
        if up is not None:   # her head goes back to look up at him who stands
            for j, a in (('neck_01', .35), ('Head', .65)): G = N.pose((T, Q, p[2])); D = N.turn(G, j); side = unit(D[:, :, 0] * [1, 0, 1]); lay(N, G, Q, T, [j], {j: about(side, -np.radians(np.asarray(up)) * a) @ D}, np.ones(n))
        A['NigarHere'][2][name] = T.astype(np.float32), Q.astype(np.float32), p[2], {k: v.astype(np.float32) for k, v in mixed.items()}
    N = Body('NigarHere')
    def sees(name, n, like, *path):   # path: (second, the point he looks at): between two the eyes go in about .6 s, easily
        c = round_(A['Things'][2][like], n); T = np.asarray(c[0], float); e = T[:, eye3[0]].copy(); u = T[:, eye3[2]] - e
        if name in leant: e += leant[name]   # his eyes go with his head
        way = unit(T[:, eye3[1]] - T[:, eye3[0]]); far = np.linalg.norm(T[:, eye3[1]] - T[:, eye3[0]], axis=1, keepdims=True)
        now = None
        for s, at in path: d = way if at is None else unit(np.asarray(at, float) - e); g = np.ones(n) if now is None else ramp(n, s, s + .95); now = d if now is None else unit(slerp3(now, d, g))
        sway = way - unit(way.mean(0)); now = unit(now + (sway * .8)); right = unit(np.cross(now, [0, 0, 1.])); T[:, eye3[0]], T[:, eye3[1]], T[:, eye3[2]] = e, e + now * far, e + np.cross(right, now) * np.linalg.norm(u, axis=1, keepdims=True)
        A['Things'][2][name] = T.astype(np.float32), *c[1:]
    def slerp3(p, q, w): d = np.clip((p * q).sum(1), -1, 1); o = np.arccos(d); s = np.maximum(np.sin(o), 1e-6); return (np.sin((1 - w) * o) / s)[:, None] * p + (np.sin(w * o) / s)[:, None] * q
    ones, L5 = np.ones(151), 151
    def act(name, n, *sounds): said[name] = dict(long=round((n - 1) / FPS, 3), sounds=[*sounds])
    # 23:16: the clock, the empty chair, the glass he has not touched; she turns from the window to him
    n = 166; body('Late', n, np.zeros(n)); her('Late', n, 1 - ramp(n, 2.6, 3.7)); sees('Late', n, 'Empty_Loop', (0, CLOCK), (1.7, CHAIR), (3.6, GLASS)); act('Late', n, ['cloth_move', 2.7, .12, 'NigarHere.spine_03'])
    for k in ('EliHere', 'NigarHere', 'Things'): A[k][2]['Late_Loop'] = A[k][2]['Empty_Loop']
    act('Late_Loop', L5)
    calls = lambda p, q: [['click', p, .5, 'radio'], ['Signal_relay', p + .03, .18, 'radio'], ['click', q, .31, 'radio'], ['radio_hiss', q + .07, .9, 'radio']]
    # the first call: she watches the radio with him
    n = 156; body('Rings1', n, ramp(n, .05, .95), [(1.02, 4.1)]); her('Rings1', n, .4 * ramp(n, .3, 1.2)); sees('Rings1', n, 'Empty_Loop', (0, None), (0, KNOB)); act('Rings1', n, ['cloth_move', .1, .16, 'eye'], *calls(1.02, 4.1))
    for i in '123': body(f'Hears{i}_Loop', L5, ones); her(f'Hears{i}_Loop', L5, .4 * ones); sees(f'Hears{i}_Loop', L5, 'Empty_Loop', (0, KNOB)); act(f'Hears{i}_Loop', L5)
    # "perhaps he did not hear"
    n = 46; body('Turns', n, np.ones(n)); her('Turns', n, .4 * (1 - ramp(n, 0, .8))); sees('Turns', n, 'Empty_Loop', (0, KNOB), (.1, HER)); act('Turns', n)
    body('Turns_Loop', L5, ones); her('Turns_Loop', L5, 0 * ones); sees('Turns_Loop', L5, 'Empty_Loop', (0, HER)); act('Turns_Loop', L5)
    n = 156; body('Rings2', n, np.ones(n), [(.75, 4.0)]); her('Rings2', n, .4 * ramp(n, .3, 1.2)); sees('Rings2', n, 'Empty_Loop', (0, HER), (0, KNOB)); act('Rings2', n, *calls(.75, 4.0))
    # at the window: rain, no lantern. She asks, he does not turn round
    n = 211; base['Window'] = round_(base['Sea_Loop'], n); her('Window', n, 1 - ramp(n, 1.3, 2.3), up=14 * ramp(n, 1.3, 2.3)); S = np.array([-6., -115, 138]); sees('Window', n, 'Sea_Loop', (0, S + [-38, 0, 2]), (1.2, S + [22, 0, -5]), (3.9, None)); act('Window', n, ['cloth_move', 1.4, .14, 'NigarHere.spine_03'])
    base['Window_Loop'] = base['Sea_Loop']; her('Window_Loop', L5, 0 * ones, up=14 * ones); sees('Window_Loop', L5, 'Sea_Loop', (0, None)); act('Window_Loop', L5)
    for a in ('Window', 'Window_Loop'):   # the boat and its lantern are gone
        T, Q, S3, sh = A['Things'][2][a]; m = len(T); gone = round_(A['Things'][2]['Empty_Loop'], m); S3 = np.asarray(S3).copy(); T = np.asarray(T).copy(); sh = dict(sh)
        for i, x in enumerate(names):
            if x in ('lant', 'lpole', 'nisan_l', 'nisan_r', 'qayiq_cavidan', 'raufun_qayigi') or x.startswith('q_'): S3[:, i] = 0; T[:, i] = gone[0][:, i]
        for k in ('_lamp0', '_lamp15'): sh[k] = np.zeros(m, np.float32)
        A['Things'][2][a] = T, Q, S3, sh
    # towards morning, once more
    n = 46; body('Last', n, np.ones(n)); her('Last', n, .4 * np.ones(n)); sees('Last', n, 'Empty_Loop', (0, GLASS), (.35, KNOB)); act('Last', n)
    n = 151; body('Rings3', n, np.ones(n), [(.55, 3.2)]); her('Rings3', n, .4 * np.ones(n)); sees('Rings3', n, 'Empty_Loop', (0, KNOB), (4.0, GLASS)); act('Rings3', n, *calls(.55, 3.2))
    body('End_Loop', L5, ones); her('End_Loop', L5, .4 * ones); sees('End_Loop', L5, 'Empty_Loop', (0, GLASS)); act('End_Loop', L5)
    for k in ('EliShade',):
        if k in A: [A[k][2].__setitem__(a, base[a]) for a in said]
    save('s4', A, said)
if __name__ == '__main__': {'s5': knock, 's4': late}[sys.argv[1]]()
