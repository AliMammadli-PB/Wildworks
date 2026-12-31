"""Makes the people of a stage hold their limbs as people do, after they were moved for the film and before the wool is worked out: Content/Genesis/Stages/<stage>.reel, in place.
An arm that hangs hangs from the shoulder by its own weight, a hand's breadth from the hip and a little bent, no two alike; an arm that holds something keeps its hand where it is and gives in the elbow until the wrist is at ease.
Who stands breathes. Then Tools/drape.py for the stages of Nigar.
  python3 Tools/limber.py <stage>[:<act>+<act>] [...] [who=<body>] [out=<folder>]     (needs numpy, scipy, numba)
  python3 Tools/hamar.py <stages>    at the very end: what still leaps from one picture to the next, and the eye (scene 13 first with its laugh: see there); python3 Tools/ahesta.py s6 EliHere Turns r 17.05 18.2 pencil and s3 EliHere Dark r 10.4 11.4 soft before it
  python3 Tools/limber.py follow     only: no bone out of its joint, hair, cap and shade where the body is
Then, for fingers that go into what they hold (Tools/grips, by the design): barmaq_ac.py otaq NigarHere:Give:r:glass EliHere:Give:r:glass EliHere:After_Loop:r:glass; s6 EliHere:Turns:l:jurnal; basbarmaq.py guest RaufHere:Looks_Loop:l:cay_stekani RaufHere:Fire_Loop:l:cay_stekani"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d as soft1, minimum_filter1d, maximum_filter1d
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent)); import reel
from drape import Glb, stands
ROOT = Path(__file__).resolve().parents[1]; ROOM = ROOT / 'Art/genesis/room'; AT = ROOT / 'Content/Genesis/Stages'; OWN = ROOT / 'Art/genesis/stages'; FPS = 30
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9); dot = lambda a, b: (a * b).sum(-1, keepdims=True); UPW = np.array([0, 1., 0])
def about(k, a):   # turns about axes (n, 3) by angles (n) in radians
    k = unit(np.asarray(k, float)); a = np.asarray(a, float); k, a = np.broadcast_to(k, np.broadcast_shapes(k.shape, a.shape + (3,))), np.broadcast_to(a, np.broadcast_shapes(k.shape[:-1], a.shape)); c, s = np.cos(a), np.sin(a); x, y, z = np.moveaxis(k, -1, 0); C = 1 - c
    return np.stack([c + x * x * C, x * y * C - z * s, x * z * C + y * s, y * x * C + z * s, c + y * y * C, y * z * C - x * s, z * x * C - y * s, z * y * C + x * s, c + z * z * C], -1).reshape(*a.shape, 3, 3)
def frame(a, b): a = unit(a); b = unit(b - a * dot(a, b)); return np.stack([a, b, np.cross(a, b)], -1)
T_ = lambda M: np.swapaxes(M, -1, -2); mul = lambda M, v: np.einsum('...ij,...j->...i', M, v)
def twist(J, a):   # how far each turns about its own length, and where it points
    d = mul(J, a); k = np.cross(np.broadcast_to(a, d.shape), d); s = np.linalg.norm(k, axis=-1); Sw = about(np.where(s[..., None] > 1e-7, k, [1., 0, 0]), np.arctan2(s, d @ a)); Tw = T_(Sw) @ J; b = np.cross(a, [0, 1., 0] if abs(a[1]) < .7 else [0, 0, 1.]); b /= np.linalg.norm(b); v = mul(Tw, b); return np.arctan2(v @ np.cross(a, b), v @ b), d
deg, rad = np.degrees, np.radians; step = lambda x: (lambda u: u * u * (3 - 2 * u))(np.clip(x, 0, 1))
def slerp(p, q, w):
    d = (p * q).sum(-1, keepdims=True); q = np.where(d < 0, -q, q); d = np.clip(np.abs(d), 0, 1); w = np.asarray(w, float)[..., None]; o = np.arccos(d); s = np.sin(o); near = s < 1e-4; r = np.where(near, p * (1 - w) + q * w, (np.sin((1 - w) * o) * p + np.sin(w * o) * q) / np.where(near, 1, s)); return unit(r)

class Body:
    def __init__(s, who):
        s.who = who; f = ROOM / f'{who}.glb'; s.names, s.up, s.rest = reel.bones(f); s.i = s.names.index; s.inv = np.linalg.inv(s.rest); s.p0 = lambda b: s.rest[s.i(b)][:3, 3]; s.arm = {}
        for k in 'lr':
            a, b, h, m = (s.p0(f'{x}_{k}') for x in ('upperarm', 'lowerarm', 'hand', 'middle_01')); u, f, w = unit(b - a), unit(h - b), unit(m - h); th = unit(s.p0(f'index_01_{k}') - s.p0(f'pinky_01_{k}')); back = unit(np.cross(w, th)); back = back if back[1] > 0 else -back; fw = np.array([0, 0, 1.])
            s.arm[k] = dict(a=np.linalg.norm(b - a), b=np.linalg.norm(h - b), u=u, f=f, h=w, thumb=th, back=back, cu=unit(fw - u * (fw @ u)), cf=unit(fw - f * (fw @ f)), out=1 if k == 'l' else -1, fingers=[n for n in s.names if n.endswith('_' + k) and n.split('_')[0] in ('index', 'middle', 'ring', 'pinky', 'thumb')])
        g = Glb(f := ROOM / f'{who}.glb'); jo = [g.j['nodes'][q]['name'] for q in g.j['skins'][0]['joints']]; s.parts = []
        for m in g.j['meshes']:
            for p in m['primitives']:
                mt = g.j['materials'][p['material']]['name'].split('_')[-1]
                if mt in ('opacity', 'gozkolge', 'yas', 'buynuz', 'goz', 'Dirnaq'): continue
                P, J, W = (g[p['attributes'][q]].astype(float) for q in ('POSITION', 'JOINTS_0', 'WEIGHTS_0')); top = np.array([s.i(n) for n in jo])[J.astype(int)[np.arange(len(P)), W.argmax(1)]]; s.parts.append((P, top))
        s.P = np.concatenate([a for a, _ in s.parts]); s.top = np.concatenate([b for _, b in s.parts])
        limbs = {s.i(n) for n in s.names if n.split('_')[0] in ('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')}; trunk = ~np.isin(s.top, list(limbs | {s.i('Head'), s.i('neck_01'), s.i('clavicle_l'), s.i('clavicle_r')})); Q = s.P[trunk]; s.high = np.arange(.62, 1.44, .02); mid = s.p0('spine_01')[2]
        s.half = np.array([max([.1, *np.abs(Q[(np.abs(Q[:, 1] - y) < .02) & (np.abs(Q[:, 2] - mid) < .11), 0])]) for y in s.high])   # half her width, by height, where an arm hangs beside it
        s.tips = {k: s.P[np.isin(s.top, [s.i(n) for n in [f'hand_{k}', *s.arm[k]['fingers']]])][::37] for k in 'lr'}; s.tiptop = {k: s.top[np.isin(s.top, [s.i(n) for n in [f'hand_{k}', *s.arm[k]['fingers']]])][::37] for k in 'lr'}
    def pose(s, clip): return stands(s.up, *(np.asarray(x, float) for x in clip[:3]))
    def turn(s, G, b): R = (G[:, s.i(b)] @ s.inv[s.i(b)])[:, :3, :3]; return R / np.linalg.norm(R, axis=1, keepdims=True)
    def put(s, G, b, D, at=None):   # a bone in the world, turned so since its rest
        i = s.i(b); G[:, i, :3, :3] = D @ s.rest[i][:3, :3]
        if at is not None: G[:, i, :3, 3] = at
    def under(s, G, b, old):   # what hangs on a bone goes with it
        i = s.i(b); M = G[:, i] @ np.linalg.inv(old[:, i]); kids = [i]
        for j, u in enumerate(s.up):
            if u in kids and j != i: kids.append(j); G[:, j] = M @ old[:, j]
    def back(s, G, clip):   # to what the reel holds: only the turns, and where the hips are
        T, Q = reel.locals_(G, s.up); T0 = np.asarray(clip[0], float).copy(); r = s.i('pelvis'); T0[:, r] = T[:, r]; Q0 = np.asarray(clip[1], float); f = np.where((Q[0] * Q0[0]).sum(-1, keepdims=True) < 0, -1., 1.); return T0, Q * f, clip[2], clip[3]
    # ---- two bones between a shoulder and a wrist
    def chain(s, k, S, W, H, th, ref, ease=.5):   # S, W: (n, 3); H: the hand's turn; th: how far the elbow is swung about the line between them, from ref. -> the elbow, the turns of both bones, the wrist's strain
        A = s.arm[k]; a, b = A['a'], A['b']; w = W - S; d = np.linalg.norm(w, axis=-1, keepdims=True); n = w / np.maximum(d, 1e-9); d = np.clip(d, abs(a - b) + .01, (a + b) * .9995); h1 = unit(ref - n * dot(ref, n)); h2 = np.cross(n, h1); h = h1 * np.cos(th)[..., None] + h2 * np.sin(th)[..., None]
        c = np.clip((a * a + d * d - b * b) / (2 * a * d), -1, 1); sn = np.sqrt(1 - c * c); E = S + a * (c * n + sn * h); u = unit(E - S); f = unit(S + n * d - E); gu = unit(sn * n - c * h); e = np.arccos(np.clip(dot(u, f), -1, 1)); gf = -np.sin(e) * u + np.cos(e) * gu
        Du = frame(u, gu) @ frame(A['u'], A['cu']).T; Df = frame(f, gf) @ frame(A['f'], A['cf']).T; t, _ = twist(T_(Df) @ H, A['f']); Df = about(f, t * ease) @ Df; return E, Du, Df, t, e[..., 0]
    def strain(s, k, Df, H, t, ease=.5):
        A = s.arm[k]; d = mul(T_(Df) @ H, A['h']); return deg(np.arcsin(np.clip(d @ A['back'], -1, 1))), deg(np.arcsin(np.clip(d @ A['thumb'], -1, 1))), deg(t) * A['out']
past = lambda x, lo, hi: np.maximum(0, np.maximum(lo - x, x - hi)) ** 2

def rigid(st):   # the things that move, each on one bone: the points of each in that bone's own space
    f = ROOM / 'RoomProps.glb' if st == 'otaq' else OWN / st / 'Props.glb'; g = Glb(f); names, up, rest = reel.bones(f); jo = [g.j['nodes'][q]['name'] for q in g.j['skins'][0]['joints']]; inv = np.linalg.inv(rest); out = {}
    for m in g.j['meshes']:
        for p in m['primitives']:
            P, J, W = (g[p['attributes'][q]].astype(float) for q in ('POSITION', 'JOINTS_0', 'WEIGHTS_0')); top = np.array([names.index(n) for n in jo])[J.astype(int)[np.arange(len(P)), W.argmax(1)]]; F = g[p['indices']].reshape(-1, 3).astype(int); mid = P[F].mean(1)
            for b in np.unique(top): q = np.concatenate([P[top == b], mid[top[F[:, 0]] == b]]); out.setdefault(int(b), []).append(q @ inv[b][:3, :3].T + inv[b][:3, 3])
    return names, up, {b: cKDTree(np.concatenate(v)) for b, v in out.items()}
HOLD = ('GX_RoomGlass', 'GX_RoomGlassEmpty', 'GX_RoomKettle')   # stand on the table and belong in a hand: no table to lay a hand on
def still(st, only=None):   # the room itself: points on its faces, a finger's breadth apart, near where people are
    J = json.loads((AT / f'{st}.json').read_text(encoding='utf-8')); out, seen = [], {}
    for n, x, y, z, yaw, *more in J['puts']:
        if (n in HOLD) != bool(only): continue
        if n not in seen:
            f = next((f for f in (ROOM / f'{n}.glb', OWN / st / f'{n}.glb', ROOM.parent / 'found' / f"{n.split('/')[-1].split('.')[0]}.glb") if f.exists()), None); seen[n] = None
            if f is not None:
                g = Glb(f); V = []
                for nd in g.j['nodes']:
                    if 'mesh' not in nd: continue
                    t, q, sc = np.array(nd.get('translation', [0, 0, 0]), float), np.array(nd.get('rotation', [0, 0, 0, 1]), float), np.array(nd.get('scale', [1, 1, 1]), float); a, b, c, w = q; R = np.array([[1 - 2 * (b * b + c * c), 2 * (a * b - c * w), 2 * (a * c + b * w)], [2 * (a * b + c * w), 1 - 2 * (a * a + c * c), 2 * (b * c - a * w)], [2 * (a * c - b * w), 2 * (b * c + a * w), 1 - 2 * (a * a + b * b)]])
                    for p in g.j['meshes'][nd['mesh']]['primitives']:
                        v = (g[p['attributes']['POSITION']].astype(float) * sc) @ R.T + t; F = v[g[p['indices']].reshape(-1, 3).astype(int)]; ar = np.linalg.norm(np.cross(F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]), axis=1) / 2; r = np.random.default_rng(1); m = int(min(150000, ar.sum() / 1.5e-4)); t_ = r.choice(len(F), m, p=ar / ar.sum()); w_ = r.dirichlet((1, 1, 1), m); V.append(np.einsum('nk,nkj->nj', w_, F[t_]))
                if V: seen[n] = np.concatenate(V)
        if seen[n] is None: continue
        a = np.radians(yaw); v = seen[n]; out.append(np.stack([v[:, 0] * np.cos(a) + v[:, 2] * np.sin(a) + x, v[:, 1] + z, -v[:, 0] * np.sin(a) + v[:, 2] * np.cos(a) - y], 1))
    P = np.concatenate([np.full((1, 3), 99.), *(p[(np.abs(p) < 6).all(1)] for p in out)]); return cKDTree(P)

class Stage:
    def __init__(s, st):
        s.st = st; s.reel = reel.read(AT / f'{st}.reel'); s.names, s.up, s.trees = rigid(st); s.room = still(st); s.cups = still(st, True); s.bodies = {}
        for w in s.reel:
            if w.endswith('Here') and w != 'Things': s.bodies[w] = Body(w)
    def near(s, who, act, G):   # how near each hand is to what can be held or leaned on: the things, the room, the others, and her own head and breast. (n, 2) metres
        b = s.bodies[who]; n = len(G); out = np.full((n, 2), 9.); of = [['', ''] for _ in range(n)]; th = s.reel['Things'][2].get(act); TG = None if th is None else np.linalg.inv(stands(s.up, *(np.asarray(x, float) for x in th[:3]))); every = np.arange(0, n, 3)
        others = []
        for w, o in s.bodies.items():
            if w == who or act not in s.reel[w][2]: continue
            c = s.reel[w][2][act]; g = stands(o.up, *(np.asarray(x, float)[every] for x in c[:3])) @ o.inv; others.append((o, g))
        Gi = G @ b.inv; own = np.isin(b.top, [b.i(x) for x in ('Head', 'neck_01', 'spine_03', 'spine_02')]); mine = b.P[own][::23], b.top[own][::23]
        for j, k in enumerate('lr'):
            P, top = b.tips[k], b.tiptop[k]; other = 'r' if k == 'l' else 'l'
            for e, t in enumerate(every):
                X = np.einsum('nij,nj->ni', Gi[t][top][:, :3, :3], P) + Gi[t][top][:, :3, 3]; best, by = s.room.query(X, distance_upper_bound=.3)[0].min(), 'room'; d = s.cups.query(X, distance_upper_bound=.3)[0].min()
                if d < best + .008: best, by = min(d, best), 'cup'
                if TG is not None:
                    for q, tree in s.trees.items():
                        if s.names[q] in ('stream', 'spill'): continue
                        d = tree.query(X @ TG[t, q, :3, :3].T + TG[t, q, :3, 3], distance_upper_bound=.3)[0].min()
                        if d < best: best, by = d, s.names[q]
                for o, g in others:
                    Y = np.einsum('nij,nj->ni', g[e][o.top[::17]][:, :3, :3], o.P[::17]) + g[e][o.top[::17]][:, :3, 3]
                    if np.linalg.norm(Y - X.mean(0), axis=1).min() < .25:
                        d = cKDTree(Y).query(X)[0].min()
                        if d < best: best, by = d, o.who
                Y = np.einsum('nij,nj->ni', Gi[t][mine[1]][:, :3, :3], mine[0]) + Gi[t][mine[1]][:, :3, 3]; d = cKDTree(Y).query(X)[0].min() - .01
                if d < best: best, by = d, 'self'
                o_ = b.tips[other]; Y = np.einsum('nij,nj->ni', Gi[t][b.tiptop[other]][:, :3, :3], o_) + Gi[t][b.tiptop[other]][:, :3, 3]; d = cKDTree(Y).query(X)[0].min()
                if d < best: best, by = d, 'hand'
                out[t:t + 3, j] = best
                for q in range(t, min(n, t + 3)): of[q][j] = by
        return out, of

def seed(*w): return np.random.default_rng(int(hashlib.md5('/'.join(w).encode()).hexdigest()[:8], 16))
def heading(b, G):   # the way her breast looks, level, and her left
    l = G[:, b.i('upperarm_l'), :3, 3] - G[:, b.i('upperarm_r'), :3, 3]; side = unit(l * [1, 0, 1]); return np.cross(side, UPW), side
RELAX = dict(index=(16, 26, 12), middle=(21, 31, 14), ring=(25, 35, 15), pinky=(28, 37, 16))
def hung(b, k, G, r):   # an arm by its own weight, going with what it swung before: the turns of all its bones, and where they are
    A = b.arm[k]; o = A['out']; n = len(G); fw, side = heading(b, G); S = G[:, b.i(f'upperarm_{k}'), :3, 3]; E0 = G[:, b.i(f'lowerarm_{k}'), :3, 3]; W0 = G[:, b.i(f'hand_{k}'), :3, 3]; u0, f0 = unit(E0 - S), unit(W0 - E0); out = side * o
    phi = np.arctan2((u0 * fw).sum(-1), np.maximum(.3, -u0[:, 1])); e0 = np.arccos(np.clip((u0 * f0).sum(-1), -1, 1)); phi = np.clip(phi, rad(-32), rad(38)); still_ = soft1(phi, 18, mode='nearest'); phi = (phi - still_) * .85 + np.clip(still_ * .25, rad(-6), rad(8)) + rad(r[0] * .6 + 2); e = np.clip(e0, rad(12), rad(42)); e = rad(16 + r[1]) + (e - rad(16)) * .5; bias = rad(20 + r[2])
    chest = G[:, b.i('spine_01'), :3, 3]; lat = ((S - chest) * out).sum(-1); lean = np.einsum('ni,ni->n', unit(G[:, b.i('spine_03'), :3, 3] - chest), out)
    best = np.full(n, np.nan)
    for ab in np.arange(3, 34, 1.):   # as near to her side as her clothes let it
        a = rad(ab); u = unit(np.sin(a) * out + np.cos(a) * (-UPW * np.cos(phi)[:, None] + fw * np.sin(phi)[:, None])); g = unit(fw * np.cos(bias) - out * np.sin(bias)); g = unit(g - u * dot(g, u)); f = np.cos(e)[:, None] * u + np.sin(e)[:, None] * g; free = np.ones(n, bool)
        for bone, far, thick in ((u, A['a'] * .75, .046), (u, A['a'], .046), (f, A['b'] * .5, .042), (f, A['b'], .036), (f, A['b'] + .08, .032)):
            p = S + bone * far if bone is u else S + u * A['a'] + f * far; y = p[:, 1] - chest[:, 1] + b.p0('spine_01')[1]; x = ((p - chest) * out).sum(-1) - lean * (y - b.p0('spine_01')[1]) * .9; free &= x - thick > np.interp(y, b.high, b.half) + .004
        best = np.where(np.isnan(best) & free, ab, best)
    ab = np.where(np.isnan(best), 24., best) + r[3]; ab = soft1(maximum_filter1d(ab, 7), 5, mode='nearest'); a = rad(ab); phi, e = soft1(phi, 1.5, mode='nearest'), soft1(e, 2, mode='nearest')
    u = unit(np.sin(a)[:, None] * out + np.cos(a)[:, None] * (-UPW * np.cos(phi)[:, None] + fw * np.sin(phi)[:, None])); g = unit(fw * np.cos(bias) - out * np.sin(bias)); g = unit(g - u * dot(g, u)); f = np.cos(e)[:, None] * u + np.sin(e)[:, None] * g; gf = -np.sin(e)[:, None] * u + np.cos(e)[:, None] * g
    Du = frame(u, g) @ frame(A['u'], A['cu']).T; Df = frame(f, gf) @ frame(A['f'], A['cf']).T; th = mul(Df, A['thumb']); inn = np.sign((np.cross(f, th) * -out).sum(-1)); pro = rad(24 + r[4]) * inn; Df1 = about(f, pro * .5) @ Df; Dh = about(f, pro) @ Df; back = mul(Dh, A['back']); Dh = about(np.cross(mul(Dh, A['h']), back), np.full(n, rad(6.))) @ Dh   # the back of the hand a little up
    D = {f'upperarm_{k}': Du, f'lowerarm_{k}': Df1, f'hand_{k}': Dh}; at = {f'upperarm_{k}': S, f'lowerarm_{k}': S + u * A['a'], f'hand_{k}': S + u * A['a'] + f * A['b']}
    for q, ang in RELAX.items():
        t = 0
        for j, x in enumerate(ang, 1): t += x + r[5] * .3; d0 = unit(b.p0(f'{q}_0{j + 1}_{k}' if j < 3 else f'{q}_04_leaf_{k}') - b.p0(f'{q}_0{j}_{k}')); D[f'{q}_0{j}_{k}'] = Dh @ about(np.cross(d0, -A['back']), rad(t))
    d0 = unit(b.p0(f'thumb_02_{k}') - b.p0(f'thumb_01_{k}'))
    for j, x in ((1, 8.), (2, 16.), (3, 28.)): D[f'thumb_0{j}_{k}'] = Dh @ about(unit(np.cross(d0, A['h'])), rad(x))
    return D, at
def armbones(b, k): return [f'upperarm_{k}', f'lowerarm_{k}', f'hand_{k}', *b.arm[k]['fingers']]
def lay(b, G, Q, T, bones, D, w):   # local turns of these bones go to D by w, and the bones with them
    for n in bones:
        i = b.i(n); p = b.up[i]
        if n in D: L = np.linalg.inv(G[:, p]) @ np.concatenate([np.concatenate([D[n] @ b.rest[i][:3, :3], G[:, i, :3, 3:]], 2), np.tile([[[0, 0, 0, 1.]]], (len(G), 1, 1))], 1); q = reel.turned((reel.SWAP @ L @ reel.SWAP)[:, :3, :3]); Q[:, i] = slerp(Q[:, i], q, w)
        G[:, i] = G[:, p] @ reel.SWAP @ mat(T[:, i], Q[:, i]) @ reel.SWAP
def quat(Q): return mat(np.zeros((len(Q), 3)), Q)[:, :3, :3]
def mat(T, Q):
    x, y, z, w = np.moveaxis(unit(Q), -1, 0); M = np.zeros((len(T), 4, 4)); M[:, 0, 0] = 1 - 2 * (y * y + z * z); M[:, 0, 1] = 2 * (x * y - z * w); M[:, 0, 2] = 2 * (x * z + y * w); M[:, 1, 0] = 2 * (x * y + z * w); M[:, 1, 1] = 1 - 2 * (x * x + z * z); M[:, 1, 2] = 2 * (y * z - x * w); M[:, 2, 0] = 2 * (x * z - y * w); M[:, 2, 1] = 2 * (y * z + x * w); M[:, 2, 2] = 1 - 2 * (x * x + y * y); M[:, :3, 3] = np.asarray(T) / 100; M[:, 3, 3] = 1; return M

TABLE = None
def swivel(b, k, G, loop, tables=(), W=None, H=None, ease=.5, light=None):   # the hand stays; the elbow goes where the wrist, the shoulder and the ribs are at ease, and never jumps
    A = b.arm[k]; n = len(G); S = G[:, b.i(f'upperarm_{k}'), :3, 3].copy(); W = G[:, b.i(f'hand_{k}'), :3, 3].copy() if W is None else W; H = b.turn(G, f'hand_{k}') if H is None else H; E0 = G[:, b.i(f'lowerarm_{k}'), :3, 3]; fw, side = heading(b, G); out = side * A['out']; ref = unit(-UPW + .35 * out - .30 * fw)
    th = np.radians(np.arange(-180, 180, 6.)); m = len(th); X = lambda v: np.repeat(v[:, None], m, 1); E, Du, Df, t, e = b.chain(k, X(S), X(W), X(H), np.tile(th, (n, 1)), X(ref), ease); back, thumb, turn_ = b.strain(k, Df, X(H), t, ease)
    c = (past(back, -38, 40) + 3 * past(thumb, -22, 14) + .6 * past(turn_, -70, 70)) / 300 + .04 * ((back / 45) ** 2 + (thumb / 25) ** 2 + (turn_ / 70) ** 2) + .10 * (1 - np.cos(th)) ** 1.5
    if light is not None: c *= (1 - .88 * light)[:, None]   # here the hand will come round to the arm (EASE)
    Ds = b.turn(G, 'spine_03'); tw, d = twist(np.einsum('nji,nmjk->nmik', Ds, Du), A['u']); c += past(deg(tw) * A['out'], -70, 75) / 500 + past(deg(np.arcsin(np.clip(d[..., 2], -1, 1))), -48, 95) / 200 + past(deg(np.arcsin(np.clip(d[..., 1], -1, 1))), -91, 15) / 1500
    hip, top = G[:, b.i('pelvis'), :3, 3], G[:, b.i('spine_03'), :3, 3]; ax_ = top - hip; L = (ax_ ** 2).sum(-1); thick = b.half[(b.high > .95) & (b.high < 1.25)].mean()
    for q, r in ((E, .045), ((E + X(W)) / 2, .035)):   # out of her ribs; out of the table
        v = q - hip[:, None]; u = np.clip((v * ax_[:, None]).sum(-1) / L[:, None], 0, 1.05); far = np.linalg.norm(v - ax_[:, None] * u[..., None], axis=-1); c += past(far, thick * .93 + r, 9) * 900
        for x0, x1, z0, z1, y in tables: inside = (q[..., 0] > x0 - .02) & (q[..., 0] < x1 + .02) & (q[..., 2] > z0 - .02) & (q[..., 2] < z1 + .02); c += np.where(inside, past(q[..., 1], y + .035, 9) * 1500, 0) * (q[..., 1] > y - .25)
        Hd = G[:, b.i('Head'), :3, 3] + UPW * .09; c += past(np.linalg.norm(q - Hd[:, None], axis=-1), .15, 9) * 600
    c += past(E[..., 1] - np.maximum(S[:, None, 1] - .10, W[:, None, 1] - .03), -9, 0) * 9   # an elbow above both the shoulder and the hand is nobody's
    up = unit(E - S[:, None]); low = np.clip((S[:, 1] - W[:, 1] - .10) / .12, 0, 1)[:, None]; c += low * (past(deg(np.arcsin(np.clip((up * out[:, None]).sum(-1), -1, 1))), -90, 30) + past(deg(np.arcsin(np.clip(up[..., 1], -1, 1))), -90, -32)) / 160   # with the hand at the hip or the table the elbow is no wing: at most 30 degrees from the side, and well under the shoulder
    v = E0 - (S + unit(W - S) * ((E0 - S) * unit(W - S)).sum(-1, keepdims=True)); bent = np.linalg.norm(v, axis=-1); nrm = unit(W - S); h1 = unit(ref - nrm * dot(ref, nrm)); h2 = np.cross(nrm, h1); was = np.arctan2((v * h2).sum(-1), (v * h1).sum(-1)); c += .05 * (1 - np.cos(th[None] - was[:, None])) * np.clip(bent / .06, 0, 1)[:, None]
    steps = np.arange(-4, 5); pay = .05 * steps ** 2; V = c[0].copy(); back_ = np.zeros((n, m), int); rounds = 2 if loop else 1; seq = np.tile(np.arange(n), rounds); Bk = np.zeros((len(seq), m), int)
    for q, i in enumerate(seq[1:], 1): opt = np.stack([np.roll(V, s_) + p_ for s_, p_ in zip(steps, pay)]); a = opt.argmin(0); Bk[q] = (np.arange(m) - steps[a]) % m; V = opt.min(0) + c[i]; V -= V.min()
    path = np.zeros(len(seq), int); path[-1] = V.argmin()
    for q in range(len(seq) - 1, 0, -1): path[q - 1] = Bk[q][path[q]]
    ang = np.unwrap(th[path]); ang = soft1(ang, 3.5, mode='nearest')
    if loop: a = ang[n // 2:n // 2 + n] if False else ang[n - 1:2 * n - 1]; ang = np.r_[a[-1] - 2 * np.pi * np.round((a[-1] - a[0]) / 2 / np.pi), a[1:]] if False else np.r_[ang[n:2 * n - 1], ang[n]]; ang[-1] = ang[0] + 2 * np.pi * np.round((ang[-2] - ang[0]) / 2 / np.pi)
    E, Du, Df, t, e = b.chain(k, S, W, H, ang, ref, ease); return {f'upperarm_{k}': Du, f'lowerarm_{k}': Df, f'hand_{k}': H}, b.strain(k, Df, H, t, ease)

def tables(st):   # level tops an elbow must not go through: (x0, x1, z0, z1, y), in the reel's space
    J = json.loads((AT / f'{st}.json').read_text(encoding='utf-8')); out = []
    for n, x, y, z, yaw, *_ in J['puts']:
        if 'Table' in n and (ROOM / f'{n}.glb').exists():
            g = Glb(ROOM / f'{n}.glb'); P = np.concatenate([g[p['attributes']['POSITION']].astype(float) for m in g.j['meshes'] for p in m['primitives']]); a = np.radians(yaw); X = P[:, 0] * np.cos(a) + P[:, 2] * np.sin(a) + x; Z = -P[:, 0] * np.sin(a) + P[:, 2] * np.cos(a) - y; out.append((X.min(), X.max(), Z.min(), Z.max(), P[:, 1].max() + z))
    return out
HANG = {**{('s3', a, 'RaufHere'): dict(r=[(-1, 99)]) for a in ('Dark', 'Wood_Loop', 'Burns', 'Lit_Loop')}, ('s26', 'Door_White', 'RaufHere'): dict(r=[(11.2, 16.8)], l=[(-1, 9.2)]), ('s4', 'Table', 'RaufHere'): dict(r=[(15.85, 18.1)], l=[(15.85, 18.5)])}   # an arm that does nothing here, whatever it was given
EASE = {('otaq', 'Give', 'NigarHere'): dict(r=[(5.5, 10.1)], most=((-30, 14), (-40, 42), (-70, 70)), tip=dict(r=[((10.2, 11.15), ((-22, 12), (-35, 38), (-22, 22)))])), **{('s2', a, 'NigarHere'): dict(l=[(-9, 99)], most=((-27, 14), (-45, 45), (-75, 75))) for a in ('Call', 'Wait_Loop', 'Answer', 'Door_Loop', 'Comes', 'Here_Loop')}, **{('otaq', a, 'NigarHere'): dict(l=[(2.95, 3.9)], most=((-25, 14), (-38, 45), (-75, 75))) for a in ('Enter', 'Come')}, ('s5', 'Pours', 'NigarHere'): dict(r=[(5.6, 8.6)], most=((-33, 14), (-45, 45), (-75, 75)))}   # a hand that holds a latch or a handle and turns round it, as far as the wrist asks
BRIDGE = {('otaq', 'Give', 'NigarHere'): dict(r=[(9.97, 10.52)])}   # from one hold to the next the shortest way, joint by joint: no palm turned out between them
def bridged(b, k, T, Q, spans):
    ids = [b.i(x) if isinstance(x, str) else x for x in armbones(b, k)]
    for p, z in spans:
        fa, fz = int(p * FPS), int(z * FPS); at = np.arange(fa, fz + 1); s = smooth01((at - fa) / (fz - fa))[:, None]
        for x in ids: P, B = Q[fa, x], Q[fz, x]; B = B * (1 if P @ B >= 0 else -1); q = slerp(np.repeat(P[None], len(at), 0), np.repeat(B[None], len(at), 0), s[:, 0]); Q[at, x] = q / np.linalg.norm(q, axis=-1, keepdims=True); T[at, x] = T[fa, x] * (1 - s) + T[fz, x] * s
LETGO = {('s4', 'Table', 'RaufHere'): dict(r=[(19.8, 20.55, 21.45, 22.35)])}   # lets go of the latch at the first second, hangs from the second to the third, has the latch again at the last
def lets(b, k, G, T, Q, clip, r, spans):
    mine = armbones(b, k); fing = [b.i(x) if isinstance(x, str) else x for x in b.arm[k]['fingers']]; T2, Q2, G2 = T.copy(), Q.copy(), G.copy(); D, _ = hung(b, k, b.pose(clip), r); lay(b, G2, Q2, T2, mine, D, np.ones(len(G))); ids = [b.i(x) if isinstance(x, str) else x for x in mine]
    for a, h, e, z in spans:
        fa, fz, m = int(a * FPS), int(z * FPS), int((h + e) / 2 * FPS); at = np.arange(fa, fz + 1); s = smooth01((at / FPS - a) / (h - a)) * smooth01((z - at / FPS) / (z - e)); first = at < m
        for x in dict.fromkeys(ids + fing):
            far = Q[fa, x], Q[fz, x]; P = np.where(first[:, None], *far); B = Q2[at, x] if x in ids else np.repeat(Q[m, x][None], len(at), 0)
            P, B = (reel.turned(quat(q.copy())) if q.shape[-1] != 4 else q for q in (P, B)); B = B * np.sign((P * B).sum(-1, keepdims=True) + 1e-12); q = P * (1 - s)[:, None] + B * s[:, None]; Tp = np.where(first[:, None], T[fa, x], T[fz, x]); Q[at, x] = q / np.linalg.norm(q, axis=-1, keepdims=True); T[at, x] = Tp * (1 - s)[:, None] + (T2[at, x] if x in ids else T[m, x]) * s[:, None]
LIFT = {('s6', 'Turns', 'EliHere'): dict(l=[(14.5, 99, (0, .018, 0))], r=[(6.6, 7.35, (.021, 0, .012))]), ('s6', 'Chart_Loop', 'EliHere'): dict(l=[(-9, 99, (0, .018, 0))])}   # a hand that was in the page or in the radio's back: so much beside it, metres
def eased(b, k, G, loop, tbl, W, H, spans, most=((-18, 10), (-32, 34), (-60, 60)), tip=False):
    A = b.arm[k]; n = len(G); t = np.arange(n) / FPS; w = np.max([smooth01((t - p) / .3) * smooth01((q - t) / .3) for p, q in spans], 0); W = G[:, b.i(f'hand_{k}'), :3, 3].copy() if W is None else W.copy(); g = b.p0(f'middle_01_{k}') - b.p0(f'hand_{k}'); P = W + mul(H, g); first = H
    if tip: P = (G[:, b.i(f'thumb_03_{k}'), :3, 3] + G[:, b.i(f'index_03_{k}'), :3, 3]) / 2; g = np.einsum('nji,nj->ni', H, P - W)   # round what it has between thumb and finger
    for _ in range(5):
        D, (back, thumb, tn) = swivel(b, k, G, loop, tbl, W, H, light=w); f = D[f'lowerarm_{k}']; a, c, e = (soft1(np.clip(x, lo, hi) - x, 4, mode='nearest') * w for x, (lo, hi) in zip((thumb, back, tn), most))
        L = np.einsum('nji,njk->nik', f, H); L = about(np.cross(mul(L, A['h']), A['thumb']), rad(a)) @ about(np.cross(mul(L, A['h']), A['back']), rad(c)) @ L; H = about(mul(f, A['f']), rad(e) * A['out']) @ f @ L; W = P - (np.einsum('nij,nj->ni', H, g) if tip else mul(H, g))
    turned_ = deg(np.arccos(np.clip((np.einsum('nji,njk->nik', first, H).trace(axis1=1, axis2=2) - 1) / 2, -1, 1))); print('   ', b.who, k, 'comes round by %.0f degrees at most' % turned_.max()); return W, H
def free(b, G, near, let={}):   # 1 where an arm hangs and holds nothing, 0 where it does something; in between it takes half a second
    w = np.zeros((len(G), 2)); loose = np.zeros((len(G), 2))
    for j, k in enumerate('lr'):
        S, E, W = (G[:, b.i(f'{x}_{k}'), :3, 3] for x in ('upperarm', 'lowerarm', 'hand')); u, f = unit(E - S), unit(W - E); on = (u[:, 1] < -.62) & (f[:, 1] < -.42) & (near[:, j] > .028); 
        for t0, t1 in let.get(k, ()): t = np.arange(len(G)) / FPS; on = on | (t > t0) & (t < t1)
        w[:, j] = on; loose[:, j] = near[:, j] > .035
    ease_ = lambda x: soft1(minimum_filter1d(x.astype(float), 13, axis=0, mode='nearest'), 3.2, axis=0, mode='nearest', truncate=1.8); return ease_(w), ease_(loose)
def there(clip): return (np.asarray(clip[2], float)[:, :9] > .5).all(1)   # a body that is not in the picture yet has no size
def onto(b, k, G, tbl, bare):   # a hand that lies still by a table's edge or over it lies on it, the way a hand lies: palm down, the fingers bent as they please; bare: 0 where it has a glass, a knob or somebody's arm in it
    A = b.arm[k]; n = len(G); W = G[:, b.i(f'hand_{k}'), :3, 3].copy(); M = G[:, b.i(f'middle_01_{k}'), :3, 3]; out = np.zeros(n); y0 = np.zeros(n); v = np.linalg.norm(np.gradient(soft1(W, 2, axis=0, mode='nearest'), axis=0), axis=1) * FPS
    for x0, x1, z0, z1, y in tbl: on = (M[:, 0] > x0) & (M[:, 0] < x1) & (M[:, 2] > z0) & (M[:, 2] < z1) & (W[:, 1] - y > .005) & (W[:, 1] - y < .19) & (v < .05) & (bare > .5); out = np.maximum(out, on); y0 = np.where(on, y, y0)
    w = soft1(minimum_filter1d(out, 13, mode='nearest'), 3.2, mode='nearest', truncate=1.8)
    if w.max() < .05: return None
    y0 = np.where(out > 0, y0, y0[out > 0].mean()); fw, side = heading(b, G); S = G[:, b.i(f'upperarm_{k}'), :3, 3]; go = unit((W - S) * [1, 0, 1]); go = unit(go * .75 + fw * .35 - side * A['out'] * .28); r = seed(b.who, k, 'table').uniform(-1, 1, 3); pit = rad(5 + 2 * r[0]); rol = rad(9 + 3 * r[1]) * A['out']; h = unit(go * np.cos(pit) - UPW * np.sin(pit)); th = np.cross(h, UPW) * -A['out']
    H0 = frame(A['h'], A['back']); H = about(h, np.full(n, rol)) @ frame(h, np.broadcast_to(UPW, h.shape)) @ H0.T; at = {}; F = {}
    for q, ang in RELAX.items():
        t = 0
        for j, x in enumerate(ang, 1): t += x * (.75 if j < 3 else .9) + 3 * r[2]; d0 = unit(b.p0(f'{q}_0{j + 1}_{k}' if j < 3 else f'{q}_04_leaf_{k}') - b.p0(f'{q}_0{j}_{k}')); F[f'{q}_0{j}_{k}'] = H @ about(np.cross(d0, -A['back']), rad(t))
    d0 = unit(b.p0(f'thumb_02_{k}') - b.p0(f'thumb_01_{k}'))
    for j, x in ((1, 4.), (2, 12.), (3, 22.)): F[f'thumb_0{j}_{k}'] = H @ about(unit(np.cross(d0, A['h'])), rad(x))
    # how deep its lowest point is under the wrist
    P, top = b.tips[k], b.tiptop[k]; at[b.i(f'hand_{k}')] = (np.zeros((n, 3)), H)
    for nme in A['fingers']:
        i, p = b.i(nme), b.up[b.i(nme)]; o, R = at[p]; pos = o + np.einsum('nij,j->ni', R, b.rest[i][:3, 3] - b.rest[p][:3, 3]); at[i] = (pos, F.get(nme, R))
    low = np.min([(at[i][0] + np.einsum('nij,mj->nmi', at[i][1], P[top == i] - b.rest[i][:3, 3]).min(1))[:, 1] for i in at if (top == i).any()], axis=0); W[:, 1] = W[:, 1] * (1 - w) + (y0 - low + .002) * w
    return w, W, H, F
def jerked(P):   # a hitch of the hips, centimetres within a frame or two: spread over a second and a bit. What to add to where they are
    n = len(P); d = np.diff(P, axis=0); out = np.zeros((n, 3)); v = np.linalg.norm(d, axis=1)
    for i in range(6, n - 8):
        usual = (d[i - 5:i - 2].mean(0) + d[i + 3:i + 6].mean(0)) / 2; x = d[i] - usual
        if np.linalg.norm(x) > .012 and v[i] > 2 * max(v[i - 5:i - 2].max(), v[i + 3:i + 6].max()): out += x * (smooth01((np.arange(n) - i - .5) / FPS / 1.3 + .5) - (np.arange(n) > i))[:, None]
    return out
def alive(b, clip, act, st, G):   # who stands or sits breathes, sways, goes from one foot to the other: what holds nothing goes with it, the feet stay, and the head goes on looking where it looked
    n = len(G); t = np.arange(n) / FPS; loop = act.endswith('_Loop'); P = (n - 1) / FPS; r = seed(b.who, st, act, 'alive'); pel = b.i('pelvis'); v = np.linalg.norm(np.gradient(soft1(G[:, pel, :3, 3], 2, axis=0, mode='nearest'), axis=0), axis=1) * FPS
    fw, side = heading(b, G); tw = np.unwrap(np.arctan2(side[:, 0], side[:, 2])); spin = np.abs(np.gradient(soft1(tw, 3, mode='nearest'))) * FPS; calm = soft1(minimum_filter1d(((v < .09) & (spin < .8)).astype(float), 15, mode='nearest'), 6, mode='nearest', truncate=1.6)
    stands_ = G[:, pel, 1, 3].mean() > .72; hitch = jerked(G[:, pel, :3, 3]) * stands_
    if calm.max() < .05 and not hitch.any(): return clip, G
    if hitch.any(): print('   ', b.who, act, 'a hitch of the hips of %.1f cm goes' % (200 * np.abs(hitch).max()))
    if loop: slow = lambda: sum(r.choice((-1, 1)) * r.uniform(.7, 1.1) * np.sin(2 * np.pi * k * t / P) / k ** .8 for k in (1, 2, 3)) / 1.6; air = np.sin(2 * np.pi * max(1, round(P / 4.1)) * t / P); lean = np.tanh(2.2 * np.sin(2 * np.pi * t / P)) if P > 7.4 else .5 * np.sin(2 * np.pi * t / P)
    else:
        slow = lambda: sum(r.uniform(.7, 1.1) * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) / (j + 1) ** .8 for j, f in enumerate((.13, .23, .37))) / 1.6; air = np.sin(2 * np.pi * t / 4.1); lean = np.zeros(n); at, w0, was = 0., r.choice((-1, 1)), 0.
        while at < P: lean += (w0 - was) * smooth01((t - at) / 1.5); at += r.uniform(3.8, 7.); was, w0 = w0, -w0 * r.uniform(.5, 1.)
        ends = smooth01(t / 1.4) * smooth01((P - t) / 1.1); calm = calm * ends
    big = 1.15 if b.who.startswith(('Rauf', 'Ilkin')) else 1.; R = {}; T2, Q2 = np.asarray(clip[0], float).copy(), np.asarray(clip[1], float).copy(); g = G.copy(); c = calm * big
    move = np.zeros((n, 3)); roll = np.zeros(n)
    if stands_: move = side * ((.008 * slow() + .015 * lean) * c)[:, None] + fw * (.005 * slow() * c)[:, None]; roll = 1.5 * lean * c
    move = move + hitch
    yaw, tip, bow = 1.2 * slow() * c, .7 * slow() * c, (.8 if stands_ else 1.3) * slow() * c; up = air * calm
    turn = lambda ya, ro, pi: about(np.broadcast_to(UPW, side.shape), rad(ya)) @ about(fw, rad(ro)) @ about(side, rad(pi))   # to her left, down on her left, forward
    kids = lambda G0, G1, i: [G1.__setitem__((slice(None), j), G1[:, b.up[j]] @ np.linalg.inv(G0[:, b.up[j]]) @ G0[:, j]) for j in range(len(b.up)) if j > i and b.up[j] >= i]
    add = {'pelvis': turn(0 * yaw, roll, 0 * yaw), 'spine_01': turn(yaw * .3, -roll * .7 + tip * .3, bow * .4), 'spine_02': turn(yaw * .35, -roll * .5 + tip * .4, bow * .3 - .55 * up), 'spine_03': turn(yaw * .35, tip * .3, bow * .3 - .6 * up)}
    old, names = G, b.names; g[:, pel, :3, 3] += move; order = [i for i in range(len(names)) if i != pel]; first = np.linalg.inv(G)
    def down(i): p = b.up[i]; return g[:, p] @ first[:, p] @ G[:, i] if p >= 0 else g[:, i]
    look = turn(.8 * slow() * c, .7 * slow() * c, .6 * slow() * c)
    for i in sorted(range(len(names)), key=lambda i: depth(b.up, i)):
        nme = names[i]
        if nme != 'pelvis': g[:, i] = down(i)
        if nme in add: g[:, i, :3, :3] = add[nme] @ g[:, i, :3, :3]
        elif nme.startswith('clavicle'): g[:, i, :3, :3] = about(fw, rad((1.1 * up) * (-1 if nme.endswith('l') else 1))) @ g[:, i, :3, :3]
        elif nme == 'Head': g[:, i, :3, :3] = look @ G[:, i, :3, :3]
        elif nme == 'neck_01': g[:, i, :3, :3] = quat(slerp(reel.turned(unitM(g[:, i, :3, :3])), reel.turned(unitM(G[:, i, :3, :3])), np.full(n, .5)))
    if stands_:   # the feet stay: the hips sink as far as the legs ask
        low = np.zeros(n); leg = {}
        for k in 'lr':
            S, K, A = (G[:, b.i(f'{x}_{k}'), :3, 3] for x in ('thigh', 'calf', 'foot')); a, d = np.linalg.norm(K - S, axis=1).mean(), np.linalg.norm(A - K, axis=1).mean(); S1 = g[:, b.i(f'thigh_{k}'), :3, 3]; most = np.maximum(.9985 * (a + d), np.linalg.norm(A - S, axis=1)) ; flat = ((A - S1)[:, [0, 2]] ** 2).sum(1); low = np.maximum(low, S1[:, 1] - A[:, 1] - np.sqrt(np.maximum(.01, most ** 2 - flat))); leg[k] = S, K, A, a, d
        low = soft1(maximum_filter1d(low, 9, mode='nearest'), 3, mode='nearest'); g[:, :, 1, 3] -= low[:, None]
        for k, (S, K, A, a, d) in leg.items():
            S1 = g[:, b.i(f'thigh_{k}'), :3, 3]; w = A - S1; l = np.clip(np.linalg.norm(w, axis=1), .1, (a + d) * .99995)[:, None]; m = unit(w); m0 = unit(A - S); h0 = K - S; h0 = unit(h0 - m0 * dot(h0, m0)); h1 = unit(h0 - m * dot(h0, m)); co = np.clip((a * a + l * l - d * d) / (2 * a * l), -1, 1); K1 = S1 + a * (co * m + np.sqrt(1 - co * co) * h1); far = unit(K1 - S1), unit(A - K1); had = unit(K - S), unit(A - K)
            for x, u1, u0, p in (('thigh', far[0], had[0], S1), ('calf', far[1], had[1], K1)): i = b.i(f'{x}_{k}'); g[:, i, :3, :3] = frame(u1, h1) @ np.swapaxes(frame(u0, h0), 1, 2) @ G[:, i, :3, :3]; g[:, i, :3, 3] = p
            i = b.i(f'foot_{k}'); g[:, i] = G[:, i]
            for j in range(len(names)):
                if names[j].endswith('_' + k) and names[j].startswith('ball'): g[:, j] = G[:, j]
    T3, Q3 = reel.locals_(g, b.up); T2[:, pel] = T3[:, pel]; Q3 = Q3 * np.where((Q3 * Q2).sum(-1, keepdims=True) < 0, -1., 1.); clip = (T2, Q3, *clip[2:]); return clip, b.pose(clip)
def smooth01(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def depth(up, i): return 0 if up[i] < 0 else 1 + depth(up, up[i])
def unitM(M): return M / np.linalg.norm(M, axis=1, keepdims=True)
def limber(b, clip, act, st, near, tbl, hands=True, own=None, bare=None):
    live = there(clip)
    if not live.all():   # only while there is somebody
        cut = np.flatnonzero(np.diff(np.r_[0, live.astype(int), 0])).reshape(-1, 2); T, Q = np.asarray(clip[0], float).copy(), np.asarray(clip[1], float).copy(); w = np.zeros((len(T), 2))
        for a, z in cut:
            if z - a > 8: c, _, w[a:z] = limber(b, tuple(np.asarray(x)[a:z] for x in clip[:3]) + ({},), act.replace('_Loop', ''), st, near[a:z], tbl, hands, own[a:z], None if bare is None else bare[a:z]); T[a:z], Q[a:z] = c[0], c[1]
        return (T, Q, clip[2], clip[3]), b.pose((T, Q, clip[2])), w
    T, Q = np.asarray(clip[0], float).copy(), np.asarray(clip[1], float).copy(); G = b.pose(clip); loop = act.endswith('_Loop'); G0 = G
    if hands: clip, G = alive(b, clip, act, st, G); T, Q = np.asarray(clip[0], float).copy(), np.asarray(clip[1], float).copy()
    w, loose = free(b, G, near, HANG.get((st, act, b.who), {}))
    for j, k in enumerate('lr'):
        A = b.arm[k]; lies = onto(b, k, G0, tbl, np.ones(len(G)) if bare is None else bare[:, j]) if hands else None; r = seed(b.who, k).uniform(-1, 1, 6) * [6, 7, 6, 1.5, 8, 8] + [0, 0, 0, 1.5, 0, 0]; H, W = b.turn(G, f'hand_{k}'), None
        if G is not G0: x = b.i(f'hand_{k}'); go = np.maximum(np.maximum(w[:, j], smooth01((near[:, j] - .05) / .08) * (0 if lies else 1)), own[:, j]); H = quat(slerp(reel.turned(b.turn(G0, f'hand_{k}')), reel.turned(H), go)); W = G0[:, x, :3, 3] * (1 - go)[:, None] + G[:, x, :3, 3] * go[:, None]   # a hand that holds or touches stays where it is
        if lies: w1, W1, H1, F1 = lies; W = W1; H = quat(slerp(reel.turned(H), reel.turned(H1), w1))
        for p, q, by in LIFT.get((st, act, b.who), {}).get(k, []): t = np.arange(len(G)) / FPS; W = (G[:, b.i(f'hand_{k}'), :3, 3] if W is None else W) + (smooth01((t - p) / .4 + 1) * smooth01((q - t) / .4 + 1))[:, None] * by
        ez = EASE.get((st, act, b.who), {})
        if k in ez: W, H = eased(b, k, G, loop, tbl, W, H, ez[k], *([ez['most']] if 'most' in ez else []))
        for sp, most in ez.get('tip', {}).get(k, []): W, H = eased(b, k, G, loop, tbl, W, H, [sp], most, True)
        D, (back, thumb, tn) = swivel(b, k, G, loop, tbl, W, H)
        if lies: loose[:, j] *= 1 - w1
        # what is still too much for a wrist, an empty hand gives up
        give = np.clip(thumb, -26, 16) - thumb, np.clip(back, -45, 45) - back; much = np.maximum(np.abs(give[0]), np.abs(give[1])) * loose[:, j]
        if much.max() > 1: L = np.einsum('nji,njk->nik', D[f'lowerarm_{k}'], H); L = about(np.cross(mul(L, A['h']), A['thumb']), rad(give[0]) * loose[:, j]) @ about(np.cross(mul(L, A['h']), A['back']), rad(give[1]) * loose[:, j]) @ L; D[f'hand_{k}'] = D[f'lowerarm_{k}'] @ L
        lay(b, G, Q, T, armbones(b, k), D, np.ones(len(G)))
        if lies: lay(b, G, Q, T, A['fingers'], F1, w1)
        if w[:, j].max() > 0 and hands: D, _ = hung(b, k, b.pose(clip), r); lay(b, G, Q, T, armbones(b, k), D, w[:, j])
        go = LETGO.get((st, act, b.who), {}).get(k)
        if go: lets(b, k, G, T, Q, clip, r, go); G = b.pose((T, Q, clip[2]))
        go = BRIDGE.get((st, act, b.who), {}).get(k)
        if go: bridged(b, k, T, Q, go); G = b.pose((T, Q, clip[2]))
    return (T, Q, clip[2], clip[3]), G, w
FOLLOW = {'RaufHere': ('RaufHair', 'RaufCap'), 'EliHere': ('EliShade', 'EliFace')}   # hair, cap, shade and the other face stand on the same bones: they do what the body does, only when they are there is their own
def follow(R):
    for who, them in FOLLOW.items():
        for n in them:
            if who in R and n in R and list(R[n][0]) == list(R[who][0]):
                for act, c in R[n][2].items():
                    lead = R[who][2].get(act)
                    if lead is not None and len(lead[0]) == len(c[0]): R[n][2][act] = (lead[0], lead[1], *c[2:])
    return R
def locked(R):   # no bone comes out of its joint: a finger stays as long as it is, an arm or a leg gives 4 mm at most
    for n, (names, rest, acts) in R.items():
        if not n.startswith(('Nigar', 'Rauf', 'Ilkin', 'Eli')) or n in ('NigarScarf', 'NigarHair'): continue
        T0 = np.array(rest)[:, :3]; most = np.array([0. if x.startswith(('thumb', 'index', 'middle', 'ring', 'pinky')) else 1e9 if x in ('root', 'pelvis') else .4 for x in names])
        for act, c in acts.items(): d = np.asarray(c[0], float) - T0; far = np.linalg.norm(d, axis=2); acts[act] = (T0 + d * np.minimum(1, most / np.maximum(far, 1e-6))[:, :, None], *c[1:])
    return R
def store(st, R, out=AT): return reel.write(Path(out) / f'{st}.reel', {n: (names, (np.array(r)[:, :3], np.array(r)[:, 3:]), acts) for n, (names, r, acts) in follow(locked(R)).items()})
if __name__ == '__main__':
    if sys.argv[1:2] == ['follow']:
        for f in sorted(AT.glob('*.reel')): print(f.stem, store(f.stem, reel.read(f)))
        sys.exit()
    more = dict(a.split('=') for a in sys.argv[1:] if '=' in a); out = Path(more.get('out', AT))
    for a in [a for a in sys.argv[1:] if '=' not in a]:
        st, _, only = a.partition(':'); S = Stage(st); tbl = tables(st)
        for who, b in S.bodies.items():
            if more.get('who', who) != who: continue
            for act, clip in S.reel[who][2].items():
                if only and act not in only.split('+'): continue
                G = b.pose(clip); near, by = S.near(who, act, G); own = soft1(np.array([[q in ('self', 'hand') for q in x] for x in by], float), 4, axis=0, mode='nearest'); bare = minimum_filter1d(np.array([[q in ('room', 'self', 'hand', '') or q.startswith(('xerite', 'pg', 'jurnal', 'cov')) or d > .012 for q, d in zip(x, y)] for x, y in zip(by, near)], float), 21, axis=0, mode='nearest'); new, _, w = limber(b, clip, act, st, near, tbl, hands=who != 'EliHere', own=own, bare=bare); S.reel[who][2][act] = new
                print(st, who, act, 'hangs l %.0f%% r %.0f%%' % (*(100 * w.mean(0)),), 'near l %.0f r %.0f mm' % (*(near.min(0) * 1000),), flush=True)
        print(st, store(st, S.reel, out), 'bytes')
