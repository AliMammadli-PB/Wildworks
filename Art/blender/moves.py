"""How the animals move, but for the gaits of the deer and the goat (gaits.py): eyes that turn and lids that close in every kind and every clip, standing, looking about,
grazing and falling for all; walk, trot and run for the wolf and the boar; a slow hop and a run for the rabbit and the hare. Written straight into Art/genesis/animals/<Name>.glb.
What was wrong (measured on every clip): nothing ever blinked; Idle was all but frozen; the deer dropped the head by a metre in a fifth of a second, looked aside in .4 s and then stood
like a picture; the dead fell stiff as a board and up to 11 cm into the ground; the paws of the wolf slid by up to 2 m/s as they met the ground; the rabbit had no slow hop, only the run.
How it is done here
  feet    a foot on the ground goes back exactly as fast as the animal goes forward and keeps its place when the body leans; legs are solved to reach it (hip or shoulder blade, knee, hock)
  size    every length is read from the file, so the model may be changed: run this again. The ground speeds are fixed (GAITS), the numbers of Defs[] in WWAnimal.cpp: strides fit themselves to them
  lids    two bones, Lid_L and Lid_R, carry a thin shell that lies hidden behind the upper lid and turns down over the ball; Eye_L and Eye_R turn the balls
  eyes    lead: they turn first, the head follows; ears turn each on its own
  death   the last picture is solved: trunk, head and hooves lie on the ground, none in it; the head comes down last
Hurt and Howl of the wolf and the boar, the rabbit's Look and the gaits of the deer stay as they were made and only get the eyes.
Run after beasts.py, hare.py, animals.py, fawn.py, goat.py and gaits.py, as often as you like: python Art/blender/moves.py [Wolf Boar Rabbit Hare Stag Doe Fawn Goat]. Needs numpy only."""
import sys, random
import numpy as np
from math import pi, sin, cos, atan2, acos, hypot, exp
from gaits import Glb, mat, quat, pitch, roll, yaw, side, ease, sink, DIR, FPS
SIZE = dict(Stag=.33, Doe=.30, Fawn=.165, Goat=.27, Wolf=1., Boar=1., Rabbit=.029, Hare=.029)   # WWAnimal.cpp: Scale
PAWS = dict(trunk='Root', loin='Spine', chest='Chest', neck='Neck', head='Head', jaw='Jaw', ears=('Ear_L', 'Ear_R'), tail=('Tail1', 'Tail2', 'Tail3'), hind=('Thigh', 'Shank', 'Foot', 'HToe'), fore=('Upper', 'Fore', 'Hand', 'Toe'), blade='Shoulder')
HOOVES = dict(trunk='Hip', loin='Backbone', chest='Backbone.001', neck='Backbone.002', head='Head', jaw=None, ears=('Head_L.001', 'Head_R.001'), tail=(), hind=('Backleg', '.001', '.002'), fore=('Frontleg', '.001', '.002'), blade=None)
# speed: cm/s. at: when each foot comes down (left hind, right hind, left fore, right fore). duty: the share of the stride a foot is on the ground, hind and fore. lift: how high it goes, hind and fore, in leg lengths.
WOLF = dict(Walk=dict(speed=100, seconds=1.0667, duty=(.61, .58), at=(0., .5, .27, .77), lift=(.10, .12), low=.03), Trot=dict(speed=285, seconds=.6, duty=(.40, .36), at=(0., .5, .5, 0.), lift=(.16, .19), low=.05), Run=dict(speed=665, seconds=.4667, duty=(.20, .17), at=(0., .12, .60, .48), lift=(.26, .28), low=.10))
BOAR = dict(Walk=dict(speed=74, seconds=.80, duty=(.61, .58), at=(0., .5, .27, .77), lift=(.11, .12), low=.03), Trot=dict(speed=210, seconds=.4333, duty=(.42, .38), at=(0., .5, .5, 0.), lift=(.17, .19), low=.04), Run=dict(speed=560, seconds=.40, duty=(.18, .155), at=(0., .11, .58, .47), lift=(.24, .26), low=.08))
HARE = dict(Walk=dict(speed=80, seconds=.4667, duty=(.38, .26), at=(0., .03, .50, .62), lift=(.14, .20), low=.0), Run=dict(speed=345, seconds=.40, duty=(1 / 12, 1 / 12), at=(0., 1 / 12, 7 / 12, 9 / 12), lift=(.36, .36), low=.0))
TRAIL = 1.60   # leg lengths: how far the hind feet of a hare are left behind in the leap
PRINT = .09   # leg lengths: between those two pictures the foot goes through an arc, half of it above the ground and half below
GAITS = dict(Wolf=WOLF, Boar=BOAR, Rabbit=HARE, Hare=HARE)
S = lambda t, k=1., p=0.: sin(2 * pi * (k * t + p))
C = lambda t, k=1., p=0.: cos(2 * pi * (k * t - p))   # highest at p
def line(t, *k):  # a soft line through (time, value)
    if t <= k[0][0]: return k[0][1]
    for (a, x), (b, y) in zip(k, k[1:]):
        if t <= b: return x + (y - x) * ease((t - a) / (b - a))
    return k[-1][1]
def blinks(t, *at): return max([0.] + [line(t - a, (0, 0), (.075, 1), (.12, 1), (.27, 0)) for a in at])
def flick(t, at, n=1): return sum(exp(-((t - a) / .055) ** 2) - .45 * exp(-((t - a - .13) / .06) ** 2) for a in (at + .17 * i for i in range(n)))   # an ear shakes off a fly
def turnto(a, b):  # the shortest turn that takes arrow a to arrow b
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v = np.cross(a, b); c = float(a @ b); k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + k + k @ k / (1 + c)
def about(v, a): v = v / np.linalg.norm(v); k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + sin(a) * k + (1 - cos(a)) * k @ k

class File(Glb):
    def read(s, i): return np.array(super().read(i))   # a copy: the file grows while the numbers are in use

class Animal:
    def __init__(s, name, where=DIR):
        s.name, s.cm = name, SIZE[name] * 100; s.f = File(f'{where}/{name}.glb'); s.eyes(); s.flanks(); g = s.f.g; s.nodes = g['nodes']; s.id = {n['name']: i for i, n in enumerate(s.nodes)}; s.up = {c: i for i, n in enumerate(s.nodes) for c in n.get('children', [])}; s.paws = 'Root' in s.id; b = s.b = PAWS if s.paws else dict(HOOVES, jaw='Jaw' if 'Jaw' in s.id else None)
        s.T = {i: np.array(n.get('translation', (0, 0, 0)), float) for i, n in enumerate(s.nodes)}; s.R = {i: mat(n.get('rotation', (0, 0, 0, 1))) for i, n in enumerate(s.nodes)}; s.first('Idle', s.T, s.R)   # how it stands: the first picture of Idle
        s.order = []; todo = [i for i in range(len(s.nodes)) if i not in s.up]
        while todo: i = todo.pop(0); s.order.append(i); todo += s.nodes[i].get('children', [])
        p = g['meshes'][0]['primitives']; kinds = [g['materials'][q['material']]['name'] for q in p]; rd = lambda k: np.concatenate([s.f.read(q['attributes'][k]) for q in p]); s.J, W, s.V = rd('JOINTS_0'), rd('WEIGHTS_0').astype(float), rd('POSITION').astype(float); s.W = W / W.sum(1, keepdims=True)
        s.firm = np.concatenate([np.full(g['accessors'][q['attributes']['POSITION']]['count'], not k.endswith(('Fur', 'Eyes'))) for q, k in zip(p, kinds)]); whole = s.firm; s.V, s.J, s.W = s.V[s.firm], s.J[s.firm], s.W[s.firm]; s.horn = np.concatenate([np.full(g['accessors'][q['attributes']['POSITION']]['count'], k.endswith(('Horns', 'Antlers'))) for q, k in zip(p, kinds)])[s.firm]
        k = g['skins'][0]; s.joints = k['joints']; s.bind = s.f.read(k['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float); s.P0, s.W0 = s.world(s.T, s.R); X = s.skinned(s.P0, s.W0); s.legs = []
        s.part = lambda *names: (s.W * np.isin(s.J, [s.joints.index(s.id[n]) for n in names])).sum(1) > .5
        for t in ('_L', '_R'): s.legs.append(dict(fore=0, side=t, b=[s.id[q + t] if s.paws else s.id[b['hind'][0] + t + (q if j else '')] for j, q in enumerate(b['hind'])]))
        for t in ('_L', '_R'): s.legs.append(dict(fore=1, side=t, b=[s.id[q + t] if s.paws else s.id[b['fore'][0] + t + (q if j else '')] for j, q in enumerate(b['fore'])], blade=s.id[b['blade'] + t] if b['blade'] else None))
        for l in s.legs: l['sole'] = s.part(s.nodes[l['b'][-1]]['name']); h = X[l['sole']]; low = h[:, 1].min(); l['tip'] = np.array([s.P0[l['b'][-1]][0], low, np.percentile(h[h[:, 1] < low + 3 / s.cm][:, 2], 92)])
        s.ground = float(np.mean([l['tip'][1] for l in s.legs])); s.leg = float(np.mean([s.P0[l['b'][0]][1] for l in s.legs[:2]])) - s.ground; s.skull = s.part(b['head'], *([b['jaw']] if b['jaw'] else [])); s.stiff = ~s.part(*b['ears'])   # ears give way under a head
        if s.name in ('Rabbit', 'Hare'): s.stiff &= ~np.concatenate([np.full(g['accessors'][q['attributes']['POSITION']]['count'], k.endswith('Teeth')) for q, k in zip(p, kinds)])[whole]   # and so do whiskers
        s.give = np.where(s.part(b['neck']), .055 * s.leg if s.name == 'Wolf' else 0., 0.)   # and the ruff of a wolf, by so much, when it lies on it
    def first(s, clip, T, R):
        a = next(a for a in s.f.g['animations'] if a['name'] == clip)
        for c in a['channels']:
            v = s.f.read(a['samplers'][c['sampler']]['output'])[0]; n = c['target']['node']
            if c['target']['path'] == 'rotation': R[n] = mat(v)
            elif c['target']['path'] == 'translation': T[n] = np.array(v, float)
    def world(s, T, R):
        P, W = {}, {}
        for i in s.order:
            u = s.up.get(i)
            if u is None: P[i], W[i] = T[i], R[i]
            else: P[i], W[i] = P[u] + W[u] @ T[i], W[u] @ R[i]
        return P, W
    def skinned(s, P, W, on=slice(None)):
        M = np.zeros((len(s.joints), 3, 4))
        for k, i in enumerate(s.joints): m = np.eye(4); m[:3, :3], m[:3, 3] = W[i], P[i]; M[k] = (m @ s.bind[k])[:3]
        V, J, w = s.V[on], s.J[on], s.W[on]; H = np.concatenate([V, np.ones((len(V), 1))], 1); return sum(w[:, c:c + 1] * np.einsum('nij,nj->ni', M[J[:, c]], H) for c in range(J.shape[1]))

    # --- eyes -------------------------------------------------------------------------------------------------------------
    def more(s, i, x):  # accessor i with these rows added, in its own kind of numbers
        a = s.f.g['accessors'][i]; v = s.f.g['bufferViews'][a['bufferView']]; t = {5121: 'u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]; assert 'byteStride' not in v or v['byteStride'] == a['count'] and 0, 'woven tables'
        old = s.f.read(i); new = np.concatenate([old, np.asarray(x).reshape(-1, old.shape[1])]).astype(t); s.f.bin += b'\0' * (-len(s.f.bin) % 4); s.f.g['bufferViews'].append(dict(buffer=0, byteOffset=len(s.f.bin), byteLength=new.nbytes, **({'target': v['target']} if 'target' in v else {}))); s.f.bin += new.tobytes()
        b = dict(a, bufferView=len(s.f.g['bufferViews']) - 1, byteOffset=0, count=len(new))
        if 'min' in a: b['min'], b['max'] = new.min(0).tolist(), new.max(0).tolist()
        s.f.g['accessors'].append(b); return len(s.f.g['accessors']) - 1
    def eyes(s):  # bones for the balls and the lids, and the shells: once
        g = s.f.g; name = {n['name']: i for i, n in enumerate(g['nodes'])}; s.axis = g['asset'].get('extras', {}).get('lids')
        if 'Eye_L' in name: s.axis = {k: np.array(v) for k, v in s.axis.items()}; return
        prim = g['meshes'][0]['primitives']; of = lambda q: g['materials'][q['material']]['name']; ball = next(q for q in prim if of(q).endswith('Eyes')); skin = g['skins'][0]; bind = s.f.read(skin['inverseBindMatrices']).reshape(-1, 4, 4); head = name['Head']; H = np.linalg.inv(bind[skin['joints'].index(head)].T.astype(float)); V = s.f.read(ball['attributes']['POSITION']).astype(float); J = np.zeros((len(V), 4), int); s.axis = {}; binds = []
        coat = [q for q in prim if not of(q).endswith(('Fur', 'Eyes', 'Teeth', 'Claws', 'Horns', 'Antlers'))]; pts = [s.f.read(q['attributes']['POSITION']).astype(float) for q in coat]
        for t, on in (('_L', V[:, 0] > 0), ('_R', V[:, 0] < 0)):
            P = V[on]; A = np.c_[2 * P, np.ones(len(P))]; q = np.linalg.lstsq(A, (P * P).sum(1), rcond=None)[0]; c = q[:3]; r = float(np.sqrt(q[3] + c @ c)); look = P.mean(0) - c; look /= np.linalg.norm(look); ax = np.cross([0, 1, 0], look); ax /= np.linalg.norm(ax); up = np.cross(look, ax)   # turning about ax brings the top of the lid forward and down
            local = np.linalg.inv(H)
            for kind in ('Eye', 'Lid'):
                M = np.eye(4); M[:3, 3] = c; L = local @ M; g['nodes'].append(dict(name=kind + t, translation=L[:3, 3].tolist(), rotation=quat(L[:3, :3] / np.cbrt(np.linalg.det(L[:3, :3]))).tolist())); g['nodes'][head].setdefault('children', []).append(len(g['nodes']) - 1); skin['joints'].append(len(g['nodes']) - 1); binds.append(np.linalg.inv(M).T)
            J[on, 0] = len(skin['joints']) - 2; s.axis[t] = ax
            # the shell, as it lies when the eye is shut: from under the lower lid up and over the ball. Its paint is that of the skin just above the eye; above the pale ring in the rabbit and the hare, or it would look like a white ball
            near = c + r * ((1.9 * up + .3 * look) if s.name in ('Rabbit', 'Hare') else (1.05 * up + .75 * look)); k = int(np.argmin([np.linalg.norm(p - near, axis=1).min() for p in pts])); q = coat[k]; one = int(np.linalg.norm(pts[k] - near, axis=1).argmin()); uv = s.f.read(q['attributes']['TEXCOORD_0'])[one]; n = len(s.f.read(q['attributes']['POSITION'])); rows, cols = 11, 15; G = np.array([about(ax, a) @ about(up, b) @ look for a in np.linspace(.95, -.75, rows) for b in np.linspace(-1.35, 1.35, cols)])
            F = np.array([(i * cols + j, i * cols + j + 1, (i + 1) * cols + j + 1, i * cols + j, (i + 1) * cols + j + 1, (i + 1) * cols + j) for i in range(rows - 1) for j in range(cols - 1)]).reshape(-1, 3); X = c + G * r * 1.035
            if np.cross(X[F[0, 1]] - X[F[0, 0]], X[F[0, 2]] - X[F[0, 0]]) @ G[0] < 0: F = F[:, ::-1]
            U = uv + np.stack([np.tile(np.linspace(-.0015, .0015, cols), rows), np.repeat(np.linspace(-.0015, .0015, rows), cols)], 1); z = np.zeros((len(X), 4)); z[:, 0] = len(skin['joints']) - 1; w = np.zeros((len(X), 4)); w[:, 0] = 1
            for key, x in dict(POSITION=X, NORMAL=G, TEXCOORD_0=U, JOINTS_0=z, WEIGHTS_0=w).items(): q['attributes'][key] = s.more(q['attributes'][key], x)
            assert set(q['attributes']) <= {'POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0'}, q['attributes']
            a = g['accessors'][q['indices']]
            if a['componentType'] == 5123 and n + len(X) > 65535: a['componentType'] = 5125; raise SystemExit('too many corners for this table')
            q['indices'] = s.more(q['indices'], F + n); pts = [s.f.read(q['attributes']['POSITION']).astype(float) for q in coat]
        i = ball['attributes']['JOINTS_0']; a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); d = J.astype('u1' if a['componentType'] == 5121 else '<u2').tobytes(); s.f.bin[o:o + len(d)] = d
        i = ball['attributes']['WEIGHTS_0']; a = g['accessors'][i]; assert a['componentType'] == 5126; v = g['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0) + a.get('byteOffset', 0); w = np.zeros((len(V), 4), '<f4'); w[:, 0] = 1; s.f.bin[o:o + w.nbytes] = w.tobytes()
        skin['inverseBindMatrices'] = s.more(skin['inverseBindMatrices'], np.array(binds)); g['asset'].setdefault('extras', {})['lids'] = {k: v.tolist() for k, v in s.axis.items()}
    def flanks(s):  # a bone on each side that carries the ribs out and in as it breathes: once
        g = s.f.g; name = {n['name']: i for i, n in enumerate(g['nodes'])}
        if 'Flank_L' in name: return
        skin = g['skins'][0]; bind = s.f.read(skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float); b = PAWS if 'Root' in name else HOOVES; at = lambda n: np.linalg.inv(bind[skin['joints'].index(name[n])]); joint = lambda n: at(n)[:3, 3]; loin = name[b['loin']]; trunk = [skin['joints'].index(name[b[k]]) for k in ('trunk', 'loin', 'chest')]
        hip, top = [joint(b[k][0] + '_L') for k in ('hind', 'fore')]; long = top[2] - hip[2]; prim = [q for q in g['meshes'][0]['primitives'] if not g['materials'][q['material']]['name'].endswith(('Eyes', 'Teeth', 'Claws', 'Horns', 'Antlers'))]; V = [s.f.read(q['attributes']['POSITION']).astype(float) for q in prim]; J = [s.f.read(q['attributes']['JOINTS_0']).astype(int) for q in prim]; w = [s.f.read(q['attributes']['WEIGHTS_0']).astype(float) for q in prim]
        P = np.concatenate(V); on = np.concatenate([(b_ * np.isin(a, trunk)).sum(1) for a, b_ in zip(J, w)]) > .5; z0 = hip[2] + long * .56; ring = P[on & (np.abs(P[:, 2] - z0) < long * .12)]; low, high = np.percentile(ring[:, 1], (2, 98)); y0 = low + (high - low) * .45; half = np.percentile(np.abs(ring[:, 0]), 96); s_ = np.linalg.inv(at(b['loin'])); binds, first = [], len(skin['joints'])
        for t, k in (('_L', 1), ('_R', -1)):
            M = np.eye(4); M[:3, 3] = (k * half * .6, y0, z0); L = s_ @ M; g['nodes'].append(dict(name='Flank' + t, translation=L[:3, 3].tolist(), rotation=quat(L[:3, :3] / np.cbrt(np.linalg.det(L[:3, :3]))).tolist())); g['nodes'][loin].setdefault('children', []).append(len(g['nodes']) - 1); skin['joints'].append(len(g['nodes']) - 1); binds.append(np.linalg.inv(M).T)
        for q, v, a, x in zip(prim, V, J, w):
            r2 = ((v[:, 2] - z0) / (long * .52)) ** 2 + ((v[:, 1] - y0) / ((high - low) * .62)) ** 2; much = .85 * np.clip(1 - r2, 0, 1) ** 1.5 * np.clip(np.abs(v[:, 0]) / (half * .55), 0, 1) * np.clip((x * np.isin(a, trunk)).sum(1) * 1.5 - .5, 0, 1); hit = np.flatnonzero(much > .02); slot = x[hit].argmin(1); x[hit, slot] = 0; x[hit] *= ((1 - much[hit]) / np.maximum(x[hit].sum(1), 1e-9))[:, None]; x[hit, slot] = much[hit]; a[hit, slot] = np.where(v[hit, 0] > 0, first, first + 1)
            for key, new in (('JOINTS_0', a), ('WEIGHTS_0', x)): i = q['attributes'][key]; c = g['accessors'][i]; bv = g['bufferViews'][c['bufferView']]; o = bv.get('byteOffset', 0) + c.get('byteOffset', 0); d = new.astype({5121: 'u1', 5123: '<u2', 5126: '<f4'}[c['componentType']]).tobytes(); s.f.bin[o:o + len(d)] = d
        skin['inverseBindMatrices'] = s.more(skin['inverseBindMatrices'], np.array(binds))
    OPEN = 1.62   # how far the shell is turned back when the eye is open
    def gaze(s, p):  # the local turns of the four bones: gaze is (to its left, up), lid 0 open to 1 shut
        out = {}; rest = lambda n: mat(s.nodes[s.id[n]]['rotation'])
        for i, t in enumerate(('_L', '_R')):
            a, b = p.get('gaze', (0, 0)); shut = p.get('lid', 0.) if not isinstance(p.get('lid'), tuple) else p['lid'][i]; out[s.id['Eye' + t]] = rest('Eye' + t) @ yaw(np.clip(a, -.32, .32) * (.4 if s.name == 'Wolf' else 1)) @ pitch(np.clip(b, -.2, .2)); out[s.id['Lid' + t]] = rest('Lid' + t) @ about(s.axis[t], -s.OPEN * (1 - shut))
        return out

    # --- a pose -----------------------------------------------------------------------------------------------------------
    def pose(s, p):
        """move: (left, up, ahead) in leg lengths; pitch, roll, yaw of the trunk; bend: the back rounded (more than 0: hind quarters under it); chest, neck, head: nose up; nyaw, hyaw: aside; tilt: aside within the roll, so that one lying on its side comes down at the chest; steady: how much of the trunk's
        turning the neck is carried along by; ears: (pitch, turn out) each; tail: up; wag; feet: (left, up, ahead, tip) from where it stands, in leg lengths; limp: the legs hang on the trunk with these turns"""
        q = lambda k, d=0.: p.get(k, d); n, b, L = s.id, s.b, s.leg; T, R = {i: v.copy() for i, v in s.T.items()}, {i: v.copy() for i, v in s.R.items()}; W = dict(s.W0); full = lambda k=1.: yaw(q('yaw') * k) @ roll(q('roll') * k) @ yaw(q('tilt') * k) @ pitch(q('pitch') * k); B = full(); st = q('steady', .4); N = full(st)
        turn = {b['trunk']: B @ pitch(q('bend')), b['loin']: B @ pitch(-q('bend') * .25), b['chest']: B @ roll(q('croll')) @ yaw(q('cyaw')) @ pitch(q('chest') - q('bend') * .75), b['neck']: N @ yaw(q('cyaw') + q('nyaw')) @ pitch(q('chest') * st + q('neck')) @ roll(q('nroll')), b['head']: N @ yaw(q('cyaw') + q('nyaw') + q('hyaw')) @ pitch(q('chest') * st + q('neck') + q('head')) @ roll(q('nroll') + q('hroll'))}
        head = turn[b['head']]
        if b['jaw']: turn[b['jaw']] = head @ yaw(q('grind')) @ pitch(-q('jaw'))
        for i, e in enumerate(b['ears']): a, o = q('ears', ((0, 0), (0, 0)))[i]; turn[e] = head @ yaw(o * (1, -1)[i]) @ pitch(a); T[n[e]] = T[n[e]] + (0 if s.paws else sink(a, (1, -1)[i], L) @ s.W0[n[b['head']]])
        k = q('tail', 0.); k = k if isinstance(k, tuple) else (k, k * .5, k * .3); w = q('wag', 0.); w = w if isinstance(w, tuple) else (w * .6, w * 1.2, w * 1.8)
        for i, e in enumerate(b['tail']): turn[e] = turn[b['trunk']] @ yaw(w[i]) @ pitch(-sum(k[:i + 1]))
        for k, m in turn.items(): W[n[k]] = m @ s.W0[n[k]]
        for t, k in (('_L', 1), ('_R', -1)): c = n['Flank' + t]; T[c] = T[c] + s.W0[n[b['loin']]].T @ np.array([k * .028 * L * q('air'), 0, 0])
        limp = q('limp', None)
        for i, l in enumerate(s.legs):
            if limp:
                out, a = limp[i]; carried = B @ (pitch(q('chest')) if l['fore'] else np.eye(3)) @ roll(out)
                for j, c in enumerate(l['b']): W[c] = carried @ pitch(a[j]) @ s.W0[c]
                if l.get('blade') is not None: W[l['blade']] = B @ pitch(a[0] * .3) @ s.W0[l['blade']]
            elif l.get('blade') is not None: W[l['blade']] = turn[b['chest']] @ pitch(np.clip(q('feet', [(0, 0, 0, 0)] * 4)[i][2] * .8, -.42, .42)) @ s.W0[l['blade']]
        eyes = s.gaze(p)
        def settle():
            for i in s.order: u = s.up.get(i); R[i] = eyes[i] if i in eyes else W[i] if u is None else W[u].T @ W[i]; W[i] = W[u] @ R[i] if i in eyes else W[i]
            return s.world(T, R)[0]
        tops = [l['b'][0] if l.get('blade') is None else l['blade'] for l in s.legs]; mid = lambda P: sum(P[i] for i in tops) / 4; P = settle(); hip = n[b['trunk']]; T[hip] = T[hip] + (W[s.up[hip]].T if hip in s.up else np.eye(3)) @ (mid(s.P0) + np.array(q('move', (0, 0, 0))) * L - mid(P)); P = settle(); s.short, s.near = 0., []
        if limp: return T, R, P, W
        for l, (x, y, z, tip) in zip(s.legs, q('feet', [(0, 0, 0, 0)] * 4)):
            c = l['b']; go = np.array([x, y, z]) * L
            if s.paws:  # the toes lie on the ground while the heel is already up; hock and wrist lean forward over the foot as the body passes
                toe = s.P0[c[3]] + go; lean = tip + (0. if s.name in ('Rabbit', 'Hare') and not l['fore'] else .55 if not l['fore'] else .40) * z * q('roll_over', 1.); best = None
                for k in sorted(np.arange(-14, 9) * .06, key=abs):   # a leg that would not reach tips its foot, as little as will do
                    H = pitch(lean + k); heel = toe + H @ (s.P0[c[2]] - s.P0[c[3]]); most = (np.linalg.norm(s.P0[c[1]] - s.P0[c[0]]) + np.linalg.norm(s.P0[c[2]] - s.P0[c[1]])) * .992; far = np.linalg.norm(heel - P[c[0]])
                    if best is None or far - most < best[0] - 1e-9: best = far - most, H, heel
                    if far <= most: break
                _, H, heel = best
                W[c[3]] = pitch(min(0, tip + .45) * .9 if y > 0 else 0.) @ s.W0[c[3]]
            else: H = pitch(tip); heel = l['tip'] + go + H @ (s.P0[c[2]] - l['tip'])
            u1, u2, v = s.P0[c[1]] - s.P0[c[0]], s.P0[c[2]] - s.P0[c[1]], heel - P[c[0]]; r = np.linalg.norm(v); most = (np.linalg.norm(u1) + np.linalg.norm(u2)) * .9985
            if r > most and q('slack'): v = v / r * most; r = most
            if r > most: s.short = max(s.short, (r - most) / L); s.why = (s.nodes[c[0]]['name'], round((r - most) / L, 3), round(z, 2), round(y, 2)); T[c[0]] = T[c[0]] + W[s.up[c[0]]].T @ (v / r * (r - most)); P = settle(); v = heel - P[c[0]]; r = np.linalg.norm(v)
            if l['fore'] and not s.paws and not q('slack'):   # the shoulder blade slides up under the weight and the wrist stays nearly straight, as in gaits.py
                give = min(.035 * L, max(0., np.linalg.norm(s.P0[c[2]] - s.P0[c[0]]) - r)) * (1 - ease(max(0., y) / .05)); T[c[0]] = T[c[0]] - W[s.up[c[0]]].T @ (v / r * give); P = settle(); v = heel - P[c[0]]; r = np.linalg.norm(v)
            s.near.append(r / max(1e-9, abs(np.linalg.norm(u1) - np.linalg.norm(u2))))
            # how far the knee bends from where it stands: |u1 + pitch(f) u2| = r, on the side it bends to already
            a, e = u1[1] * u2[1] + u1[2] * u2[2], u1[1] * u2[2] - u1[2] * u2[1]; m = hypot(a, e); g = acos(np.clip(((r * r - u1 @ u1 - u2 @ u2) / 2 - u1[0] * u2[0]) / m, -1, 1)); o = atan2(e, a); f = min((o + g, o - g), key=lambda f: abs((f + pi) % (2 * pi) - pi) + (0 if ((f - o + pi) % (2 * pi) - pi) * ((-o + pi) % (2 * pi) - pi) >= 0 else 9)); K = pitch(f)
            w0 = u1 + K @ u2; A = pitch(side(v) - side(w0)) ; A = turnto(A @ w0, v) @ A; W[c[0]] = A @ s.W0[c[0]]; W[c[1]] = A @ K @ s.W0[c[1]]; W[c[2]] = H @ s.W0[c[2]]; P = settle()
        return T, R, P, W
    def lowest(s, p, on): T, R, P, W = s.pose(p); return float((s.skinned(P, W, on)[:, 1] + s.give[on]).min()) - s.ground
    def solve(s, f, a, b, want=0.):  # the value between a and b at which f is `want`; f falls from a to b
        for _ in range(16): m = (a + b) / 2; a, b = (m, b) if f(m) > want else (a, m)
        return (a + b) / 2

    # --- gaits ------------------------------------------------------------------------------------------------------------
    def foot(s, w, l, u):
        d = w['duty'][l['fore']]; far = w['speed'] / s.cm * w['seconds'] / s.leg; reach = far * d; up = w['lift'][l['fore']]; hop = s.name in ('Rabbit', 'Hare'); push = dict(Walk=-.55, Trot=-.70, Run=-.85)[w['name']]; mid = w['mid'][l['fore']]
        long = hop and not l['fore']   # the hind foot of a hare lies on the ground up to the heel
        if long: push = dict(Walk=-.50, Run=-.55)[w['name']]
        bound = hop and w['name'] == 'Run'   # one foot stands for a single picture of the clip: it comes down on one and leaves on the next, and is well clear of the ground on the one after
        if u < d - 1e-6: k = u / d; return 0., PRINT if bound else 0., reach * (.5 - k) + mid, push * ease((k - .5) / .5)
        k = (u - d) / (1 - d); m = -min(far * (1 - d), dict(Walk=1.1 if hop else 2.0, Trot=1.3, Run=.9)[w['name']] * reach); z = -reach / 2 * (2 * k ** 3 - 3 * k ** 2 + 1) + m * (k ** 3 - 2 * k ** 2 + k) + reach / 2 * (3 * k ** 2 - 2 * k ** 3) + m * (k ** 3 - k ** 2)   # it is drawn back already as it meets the ground
        curl = dict(Walk=(-.75, -1.0), Trot=(-.95, -1.35), Run=(-1.15, -1.55))[w['name']][l['fore']] if not long else -.32
        if long and bound: trail = line(k, (0, 0), (.18, 1), (.32, .92), (.66, 0)); return 0., PRINT + up * sin(pi * np.clip(k, 0, 1)) ** .55 * (1 - .15 * trail), z + mid - TRAIL * trail, push * (1 - ease(k / .4)) + curl * ease(k / .35) * (1 - ease((k - .45) / .5)) - 1.75 * trail ** 2   # after the push the hind legs stay stretched out behind for a while
        return 0., PRINT + up * sin(pi * np.clip(k, 0, 1)) ** .55 if bound else up * sin(pi * k ** .85) ** 1.25, z + mid, push * (1 - ease(k / .4)) + curl * ease(k / .35) * (1 - ease((k - .45) / .5))
    def print_(s, w, n, mid):  # a wolf sets the hind foot into the print of the fore foot of that side: where the hind feet work for that
        gap = (s.legs[2]['tip'][2] - s.legs[0]['tip'][2]) / s.leg; far = w['speed'] / s.cm * n / s.leg; later = (w['at'][0] - w['at'][2]) % 1; want = gap + mid[1] + far * (w['duty'][1] - w['duty'][0]) / 2 - far * later; print('WW', s.name, f'hind print off by {(want - mid[0]) * s.leg * s.cm:.0f} cm before'); return (float(np.clip(want, mid[0] - .06, mid[0] + .06)), mid[1])
    def gait(s, w, t):
        k = w['name']; hop, wolf = s.name in ('Rabbit', 'Hare'), s.name == 'Wolf'; e = lambda a, o=0.: ((a, o), (a, o))
        if hop and k == 'Walk':   # the hind feet come up under it together, then the fore feet go ahead one after the other
            p = dict(move=(0, .06 * C(t, 1, .55) + .02, 0), pitch=.13 * C(t, 1, .48), bend=.16 * C(t, 1, .92), neck=-.05 * C(t, 1, .5), head=.05 * C(t, 1, .45), ears=e(-.12 + .07 * C(t, 1, .1)), tail=.05 * C(t, 1, .1), steady=.35)
        elif hop: p = dict(move=(0, .09 + .14 * C(t, 1, .38), 0), pitch=.15 * C(t, 1, .24), bend=.27 * C(t, 1, .92), neck=-.12 - .10 * C(t, 1, .8), head=.10 + .05 * C(t, 1, .8), ears=e(-.80 + .12 * C(t, 1, .55)), tail=.2, steady=.3)
        elif k == 'Walk': p = dict(move=(.022 * S(t, 1, .02), .010 * C(t, 2, .32), 0), pitch=.013 * C(t, 2, .55), roll=.030 * S(t, 1, .02), yaw=.030 * C(t), neck=(-.16 if wolf else -.10) + .035 * C(t, 2, .32), head=(.12 if wolf else .05) - .022 * C(t, 2, .34), ears=e(-.04 + .04 * S(t, 2, .1)), tail=(.03 + .03 * C(t, 2, .5), .03 * C(t, 2, .6), 0), wag=(.07 * S(t, 1, .1), .12 * S(t, 1, .0), .15 * S(t, 1, -.1)))
        elif k == 'Trot': p = dict(move=(0, .028 * C(t, 2, .46), 0), pitch=.010 * C(t, 2, .3), roll=.014 * S(t), yaw=.014 * C(t), neck=(-.12 if wolf else -.06) + .016 * C(t, 2, .15), head=(.10 if wolf else .04) - .012 * C(t, 2, .1), jaw=.04 + .02 * S(t, 2) if wolf else 0, ears=e(-.18 + .05 * C(t, 2, .5)), tail=(.22 + .05 * C(t, 2, .55), .06 * C(t, 2, .65), .05 * C(t, 2, .75)), wag=(.03 * S(t, 1, .1), .05 * S(t), .07 * S(t, 1, -.1)))
        else: p = dict(move=(0, .030 * C(t, 1, .34) + .010 * C(t, 2, .40), 0), pitch=(.080 if wolf else .065) * C(t, 1, .26), bend=.12 + .26 * C(t, 1, .92) if wolf else .12 * C(t, 1, .92), neck=(-.26 if wolf else -.10) - .09 * C(t, 1, .72), head=(.20 if wolf else .06) + .05 * C(t, 1, .72), jaw=.07 + .03 * C(t, 1, .3) if wolf else .05, ears=e(-.55 + .05 * C(t, 1, .5)), tail=((.62 if wolf else .85) + .10 * C(t, 1, .55), .22 + .10 * C(t, 1, .68), .10 + .10 * C(t, 1, .8)))
        x, y, z = p['move']; p['move'] = (x, y - w['low'], z); p['feet'] = [s.foot(w, l, (t - a) % 1) for l, a in zip(s.legs, w['at'])]
        if k != 'Run': p['feet'] = [(-(.05 if s.name == 'Wolf' else .02) * (1 if l['side'] == '_L' else -1) * (0 if hop else 1), y, z, q) for l, (x, y, z, q) in zip(s.legs, p['feet'])]   # the feet of a walking beast come down nearer to one line
        p['lid'] = .12 if k == 'Run' else 0.; return p

    # --- standing, looking, eating ----------------------------------------------------------------------------------------
    def idle(s, t, D):  # breathing, the weight from one side to the other, a glance, an ear, the tail
        hop, wolf, boar = s.name in ('Rabbit', 'Hare'), s.name == 'Wolf', s.name == 'Boar'; inn = line(t, (0, 0), (.5, 1), (D - .5, 1), (D, 0)); br = (14 if hop else 4 if boar else 2 if wolf else 3); air = S(t / D, br * (2 if hop else 1)) * inn; lean = line(t, (.7, 0), (1.7, 1), (3.9, 1), (5.2, -.9), (6.8, -.9), (D - .1, 0))
        aside = lambda t: line(t, (.9, 0), (1.35, .52), (2.9, .46), (3.3, -.08), (5.0, -.10), (5.45, -.44), (6.7, -.38), (7.2, 0)) * (.8 if boar or wolf else 1); lift = line(t, (.9, 0), (1.5, .10), (2.9, .09), (3.9, -.16), (6.0, -.14), (7.2, 0)) * inn * (.6 if boar else 1); ear = lambda o: (.6 * lift + .35 * flick(t, 2.3 + o * 3.4, 2) + .30 * flick(t, 6.1 - o * 4.9), line(t, (.7 + o * .5, 0), (1.0 + o * .5, .38), (2.7 - o * .3, .35), (3.1, -.05), (4.4 + o, 0), (4.7 + o, .3), (6.6, .25), (7.2, 0)) * (1. if not boar else .5))
        up = lambda a, b: sin(pi * np.clip((t - a) / (b - a), 0, 1)); fore = [(0, .0 if hop else .13 * up(a, a + .62) ** 1.3, .03 * up(a, a + .62) * (not hop), -.75 * up(a - .02, a + .56) * (not hop)) for a in (5.6, 3.0)]   # with the weight on the other side a fore foot is taken up and set down again
        cud = 0 if s.paws else line(t, (3.4, 0), (3.8, 1), (5.2, 1), (5.5, 0))   # a deer chews the cud as it stands, the jaw going round
        sw = line(t, (2.4, 0), (2.8, 1), (3.9, 1), (4.5, 0)) if not boar else line(t, (.6, 0), (.9, 1), (2.6, 1), (3., 0), (5., 0), (5.2, 1), (6.4, 1), (6.9, 0))
        return dict(feet=[(0, 0, 0, 0)] * 2 + fore, air=.5 - .5 * C(t / D, br * (2 if hop else 1)), move=(.075 * lean * (0 if hop else 1), .006 * air - .012 * abs(lean) * (0 if hop else 1), .035 * lean * (0 if hop else 1)), roll=-.040 * lean * (0 if hop else 1), pitch=.018 * lean * (0 if hop else 1), chest=.014 * air, neck=lift + .006 * air, head=-.6 * lift + .012 * S(t / D, 2) * inn, nyaw=.55 * aside(t), hyaw=.45 * aside(t - .06), hroll=.05 * aside(t), gaze=(np.clip(1.6 * (aside(t + .14) - aside(t)), -.3, .3) + .10 * aside(t), 0), lid=blinks(t, .95, 3.05, 5.1, 7.25), ears=(ear(0), ear(1)), jaw=.03 * max(0, S(t, 6)) * (line(t, (4., 0), (4.3, 1), (5.4, 1), (5.8, 0)) if s.paws and not wolf else 0) + .035 * (1 + S(t, 1.25)) * cud, grind=.07 * C(t, 1.25) * cud,
            tail=.03 * S(t / D, 2) * inn, wag=tuple((.24 if boar else .22 if wolf else .0) * k * S(t, 1.0 if wolf else 1.7, -.13 * i) * sw for i, k in enumerate((.6, 1.1, 1.6))))
    def look(s, t, D):  # a sound: the ears go first, then the eyes, then the head; the chest gives a little of a wide turn. First to one side, then to the other
        boar = s.name == 'Boar'; far = dict(Boar=.75, Wolf=1.05).get(s.name, 1.15); side_ = lambda t: line(t, (.45, 0), (1.15, 1), (2.15, 1.), (2.35, .92), (2.9, .95), (3.75, -.72), (4.8, -.75), (5.6, 0)); a = side_(t) * far; up = line(t, (.3, 0), (.9, 1), (5., 1), (5.8, 0)); near = side_(t + .22); d = near - side_(t)
        ear = lambda o: (.10 * up + .3 * flick(t, 2.55 + o * 1.9), .5 * np.clip(side_(t + .35) * (1, -1)[o], -.35, 1) * up); return dict(move=(-.02 * a, .012 * up, 0), chest=.02 * up, cyaw=.14 * a, neck=(.02 if boar else .10) * up, head=-.06 * up + .012 * S(t, .7) * up, nyaw=.50 * a, hyaw=.36 * side_(t - .07) * far, hroll=-.06 * a, air=.5 - .5 * C(t / D, 3), gaze=(np.clip(1.1 * d + .10 * S(t, .45) * up, -.32, .32), 0), lid=blinks(t, .42, 2.98, 5.15), ears=(ear(0), ear(1)), tail=(.10 if s.name == 'Wolf' else .05) * up, wag=.04 * S(t, .8) * up)
    def eat(s, t, D):
        far = dict(Fawn=.38, Goat=.30).get(s.name, 0.)   # long legs and a short neck: one fore foot steps ahead and the other back, and the withers come down between them
        wide = lambda a, b: [(0, 0, 0, 0)] * 2 + [(.35 * far * a, .10 * sin(pi * a) if far else 0, far * a, -.5 * sin(pi * a) if far else 0), (-.35 * far * b, .08 * sin(pi * b) if far else 0, -far * b, -.5 * sin(pi * b) if far else 0)]
        if s.name == 'Fawn': wide = lambda a, b: [(0, 0, 0, 0)] * 2 + [(.40 * far * a, .10 * sin(pi * a), far * a, -.5 * sin(pi * a)), (-.55 * far * b, .08 * sin(pi * b), .60 * far * b, -.5 * sin(pi * b))]   # both ahead and apart, so that neither wrist folds
        by = dict(Fawn=.13, Goat=.22).get(s.name, 0.)   # the head goes down beside the leg that stands ahead
        if not hasattr(s, 'down'):   # how far the neck goes for the mouth to be at the ground
            s.down = dict(Wolf=dict(move=(0, -.11, 0), pitch=-.08, chest=-.10, face=-.95, fall=1.5), Boar=dict(move=(0, -.06, 0), pitch=-.05, chest=-.06, head=.05, fall=1.2), Rabbit=dict(move=(0, -.10, .10), pitch=-.13, chest=-.16, head=.12, fall=1.5), Hare=dict(move=(0, -.10, .10), pitch=-.13, chest=-.16, head=.12, fall=1.5)).get(s.name, dict(move=(0, .0, -.03), pitch=-.02, chest=-.05, face=-1.12, fall=1.7 if s.name == 'Fawn' else 1.85))
            m = s.skull; fall = s.down.pop('fall')
            face = s.down.pop('face', None); nod = lambda a: s.down['head'] if face is None else face - s.down['pitch'] - s.down['chest'] + a   # the face of a grazing deer hangs a little ahead of its mouth, however low the neck
            for _ in range(16):   # a short neck: the withers come down too, as far as it takes
                q = dict(s.down, steady=1., feet=wide(1, 1), nyaw=-by); f = lambda a: s.lowest(dict(q, neck=-a, head=nod(a)), m); A = np.linspace(0, fall, 14); F = [f(a) for a in A]; k = next((i for i, v in enumerate(F) if v < .006 * s.leg), None); s.neck = s.solve(f, A[k - 1], A[k], .006 * s.leg) if k else A[int(np.argmin(F))]; s.gap = f(s.neck) * s.cm
                if s.gap < (.03 if face is None else .075 if s.name == 'Fawn' else .09) * s.leg * s.cm: break
                young = s.name == 'Fawn'; s.down.update(chest=s.down['chest'] - (.030 if young else .035), pitch=s.down['pitch'] - (.026 if young else .015), move=(0, s.down['move'][1] - (.010 if young else .008), s.down['move'][2]))   # the fawn leans down from the hips more than in its neck
            s.down['head'] = nod(s.neck)
        d = s.down; big = not s.paws; k = line(t, (.15, 0), (1.35 if big else .95, 1), (D - 1.35, 1), (D - .1, 0)); lead = line(t, (.0, 0), (1.15 if big else .8, 1), (D - 1.6 if big else D - 1.25, 1), (D - .2, 0)); wolf, boar = s.name == 'Wolf', s.name == 'Boar'; hop = s.name in ('Rabbit', 'Hare')
        busy = k ** 4; tug = max(0, S(t, .62)) ** 3 * busy; aside = (.13 * S(t, .23) + .05 * S(t, .57)) * busy; chew = S(t, 3.6 if hop else 1.9) * busy
        ears = lambda o: ((-.18 if wolf else -1.75 if hop else .05) * k + .32 * flick(t, 2.1 + o * .9, 2) * busy + .28 * flick(t, 3.9 - o * .7) * busy, .22 * S(t, .21, .3 * o) * busy)
        step = lambda a: line(t, (a, 0), (a + .45, 1), (D - a - .55, 1), (D - a - .1, 0))
        return dict(feet=wide(step(.15), step(.55)), air=.5 - .5 * C(t / D, 14 if hop else 3), move=(.03 * S(t, .2) * busy * (0 if hop else 1), d['move'][1] * lead, (-.07 * tug if wolf else .05 * tug if boar else 0)), pitch=d['pitch'] * lead, chest=d['chest'] * lead, neck=-s.neck * k + (.11 if wolf else .05) * tug + .012 * chew, head=d['head'] * k + (.10 if boar else -.05) * tug + .012 * S(t, 1.9, .2) * busy, steady=.4 + .6 * k, nyaw=.6 * aside - by * k, hyaw=.5 * aside + (.12 * S(t, 4.) * tug if wolf else 0), jaw=(.10 if wolf else .06) * (1 + chew) * busy, grind=.08 * C(t, 1.9) * busy * (not s.paws), ears=(ears(0), ears(1)), lid=max(blinks(t, 1.1, 2.75, D - .9), .22 * busy), gaze=(0, -.08 * busy), tail=.04 * S(t, .5) * busy, wag=(.12 if boar else .05) * S(t, 1.1) * busy)

    def slash(s, t, D):  # a boar: the head low, a step in, then the tusks up and to its left as far as knee height, and back
        go = line(t, (0, 0), (.24, -.12), (.46, .24), (.62, .20), (D - .02, 0)); hit = line(t, (0, 0), (.24, -.55), (.46, 1), (.58, .75), (D - .02, 0)); off = lambda a, b: sin(pi * np.clip((t - a) / (b - a), 0, 1)); down = line(t, (0, 0), (.24, 1), (.36, 1), (.48, .25), (.62, .2), (D - .02, 0))
        fore = [(0, .14 * off(.24 + o, .44 + o) + .06 * off(.64 + o, .84 + o), .22 * line(t, (.24 + o, 0), (.43 + o, 1), (.64 + o, 1), (.84 + o, 0)), -.7 * off(.24 + o, .42 + o) - .3 * off(.64 + o, .82 + o)) for o in (0., .03)]; hind = [(0, 0, 0, -.35 * line(t, (.28, 0), (.46, 1), (.62, .7), (.78, 0)))] * 2
        return dict(move=(0, -.09 * down, go), slack=1, pitch=line(t, (0, 0), (.24, -.05), (.46, .05), (D - .02, 0)), bend=line(t, (0, 0), (.24, .10), (.46, -.06), (D - .02, 0)), cyaw=.12 * hit, neck=-.26 * down + .05 * max(0, hit), head=-.10 * down + .14 * max(0, hit), nyaw=.26 * hit, hyaw=.24 * hit, hroll=-.42 * hit, nroll=-.10 * hit, jaw=line(t, (0, 0), (.30, .16), (.46, .22), (.6, .05), (D - .02, 0)), ears=((line(t, (0, 0), (.16, -.5), (.66, -.5), (D - .02, 0)), 0),) * 2, tail=line(t, (0, 0), (.25, .4), (.6, .4), (D - .02, 0)), wag=.1 * hit, lid=line(t, (0, 0), (.35, .2), (.46, .7), (.62, .2), (.8, 0)), feet=hind + fore)
    def attack(s, t, D):  # a wolf: down on its haunches, off them and forward, low; the jaws shut at the farthest point (.45 s: WWAnimal.cpp counts on it), a shake, and back
        go = line(t, (0, 0), (.19, -.16), (.44, .56), (.62, .46), (D - .02, 0)); deep = line(t, (0, 0), (.19, -.24), (.40, -.10), (.60, -.15), (D - .02, 0)); shake = .30 * sin(2 * pi * 6.5 * (t - .47)) * line(t, (.46, 0), (.51, 1), (.60, .8), (.70, 0)); fly = line(t, (.20, 0), (.42, 1), (.70, 1), (.86, 0)); off = lambda a, b: sin(pi * np.clip((t - a) / (b - a), 0, 1))
        fore = [(0, .20 * off(.20 + o, .43 + o) + .07 * off(.68 + o, .86 + o), .40 * line(t, (.20 + o, 0), (.42 + o, 1), (.68 + o, 1), (.86 + o, 0)), -.8 * off(.20 + o, .40 + o) - .4 * off(.68 + o, .84 + o)) for o in (0., .025)]; hind = [(0, 0, 0, -.55 * line(t, (.24, 0), (.44, 1), (.62, .8), (.78, 0)))] * 2
        return dict(move=(0, deep, go), slack=1, pitch=line(t, (0, 0), (.19, -.05), (.33, .06), (.46, -.03), (D - .02, 0)), bend=line(t, (0, 0), (.19, .22), (.42, -.16), (.62, .0), (D - .02, 0)), neck=line(t, (0, 0), (.19, -.20), (.44, -.34), (.62, -.40), (D - .02, 0)), head=line(t, (0, 0), (.19, .16), (.36, .42), (.45, .22), (.62, .25), (D - .02, 0)), hyaw=shake, nyaw=shake * .5, hroll=shake * .5, jaw=line(t, (0, 0), (.14, .10), (.34, .62), (.40, .60), (.45, .04), (.70, .08), (D - .02, 0)), ears=((line(t, (0, 0), (.13, -.6), (.68, -.6), (D - .02, 0)), 0),) * 2, tail=line(t, (0, 0), (.25, .45), (.6, .35), (D - .02, 0)), wag=.05 * shake, lid=line(t, (0, 0), (.3, .15), (.45, .75), (.62, .3), (.8, 0)), feet=hind + fore)

    def butt(s, t, D):  # a stag: the nose tucked in, so that the tines point ahead, a step in with the whole weight and the antlers thrown up; they meet at .45 s like the others' blows
        off = lambda a, b: sin(pi * np.clip((t - a) / (b - a), 0, 1)); down = line(t, (0, 0), (.24, 1), (.43, 1), (.60, .25), (D - .02, 0)); go = line(t, (0, 0), (.22, -.10), (.45, .30), (.60, .24), (D - .02, 0))
        fore = [(0, .16 * off(.22 + o, .44 + o) + .06 * off(.64 + o, .84 + o), .34 * line(t, (.22 + o, 0), (.43 + o, 1), (.64 + o, 1), (.84 + o, 0)), -.7 * off(.22 + o, .42 + o) - .4 * off(.64 + o, .82 + o)) for o in (0., .035)]; hind = [(0, 0, 0, -.35 * line(t, (.26, 0), (.45, 1), (.60, .8), (.78, 0)))] * 2
        return dict(move=(0, line(t, (0, 0), (.24, -.09), (.45, -.06), (.62, -.05), (D - .02, 0)), go), slack=1, pitch=line(t, (0, 0), (.24, -.07), (.46, -.03), (.60, .03), (D - .02, 0)), bend=line(t, (0, 0), (.24, .10), (.45, -.06), (D - .02, 0)), chest=-.08 * down, neck=-.62 * down, head=-.52 * down, hyaw=.10 * off(.44, .70), hroll=.12 * off(.44, .72), ears=((-.55 * line(t, (0, 0), (.14, 1), (.68, 1), (D - .02, 0)), 0),) * 2, lid=line(t, (0, 0), (.3, .2), (.45, .8), (.62, .3), (.8, 0)), feet=hind + fore)
    def hurt(s, t, D):  # struck from its left: that shoulder gives way first, the head is thrown up and away, the far fore foot catches the weight; the hind quarters follow a tenth of a second later
        hop = s.name in ('Rabbit', 'Hare'); k = .6 if hop else 1.; up = lambda a, b: sin(pi * np.clip((t - a) / (b - a), 0, 1)); fore = line(t, (0, 0), (.09, 1), (.20, .55), (D - .10, 0)); hind = line(t, (.08, 0), (.20, 1), (.32, .5), (D - .02, 0)); away = line(t, (.02, 0), (.15, 1), (.30, .7), (D - .02, 0)); aside = line(t, (.03, 0), (.16, 1), (.34, 1), (D - .04, 0)); after = line(t, (.12, 0), (.25, 1), (.40, 1), (D - .02, 0)); step = 0 if hop else 1
        feet = [(0, 0, 0, 0), (-.09 * after * step, (.07 * up(.12, .25) + .05 * up(.40, D - .02)) * step, 0, -.35 * up(.12, .25) * step), (0, 0, 0, 0), (-.16 * aside * step, (.10 * up(.03, .16) + .06 * up(.34, D - .04)) * step, .05 * aside * step, -.5 * up(.03, .16) * step)]
        return dict(move=(-.10 * away * k, (-.055 * fore - .045 * hind) * k, -.03 * hind), slack=1, pitch=(-.085 * fore + .075 * hind) * k, roll=(-.10 * fore - .03 * hind) * k, croll=-.10 * fore * k, yaw=-.08 * away, cyaw=-.10 * away, bend=.10 * hind, chest=.04 * away, neck=.17 * away, head=.12 * away * k, nyaw=-.38 * away, hyaw=-.22 * away, hroll=.12 * away, steady=.2, ears=((-.60 * away, 0),) * 2, tail=.15 * hind, lid=line(t, (0, 0), (.07, 1), (.26, .9), (.44, 0)), feet=feet)

    # --- the fall ---------------------------------------------------------------------------------------------------------
    def rest(s):  # how it lies: on its right side, the trunk, the head and all four feet on the ground
        side_ = 1.48; skull = s.skull & s.stiff; hind = (-.42, -.20, -.15, -.35) if s.paws else (-.40, -.18, .10); fore = (.45, .22, -.15, -.30) if s.paws else (.42, .12, -.35)   # loose and half stretched
        if s.name in ('Rabbit', 'Hare'): hind = (-.55, .45, -.75, -.5); fore = (-.10, -.25, -.55, -.4)
        turns = [[v * (1 if l['side'] == '_L' else .72) + (.0 if l['side'] == '_L' else (-.16 if l['fore'] else .14)) for v in (fore if l['fore'] else hind)] for l in s.legs]; p = dict(roll=side_, steady=1., neck=-.30, head=.05, tail=.25 if s.paws else 0, jaw=.10); trunk = s.part(s.b['trunk'], s.b['loin'], s.b['chest'])
        if s.name in ('Rabbit', 'Hare', 'Wolf'):   # haunch, chest and neck are not equally thick: the trunk tips and bows until the whole flank is as near to the ground as it goes
            under = s.stiff & s.part(s.b['trunk'], s.b['loin'], s.b['chest'], s.b['neck'], 'Flank_L', 'Flank_R', *(s.nodes[l['b'][0]]['name'] for l in s.legs), *(s.nodes[l['blade']]['name'] for l in s.legs if l.get('blade') is not None)); ruff = s.part(s.b['neck']); best = None; down = [s.part(*k)[under] for k in ((s.b['trunk'],), (s.b['chest'],), ('Flank_R',), ('Thigh_R',), ('Upper_R', 'Shoulder_R'))]
            for r_ in (1.40, 1.48, 1.56, 1.64):
                for tilt in np.linspace(-.36, .36, 19):
                    for bow in np.linspace(-.3, .3, 7):
                        q = dict(p, roll=r_, tilt=tilt, cyaw=bow, limp=[(0., a) for a in turns]); T, R, P, W = s.pose(q); y = s.skinned(P, W, under)[:, 1] + s.give[under]; score = (sum(y[k].min() for k in down) / len(down) - y.min()) / s.leg + .06 * abs(bow)
                        if best is None or score < best[0]: best = score, dict(roll=r_, tilt=tilt, cyaw=bow)
            p.update(best[1])
            trunk = under
        def made(outs, ny): return dict(p, limp=[(o, a) for o, a in zip(outs, turns)], nyaw=ny * .7, hyaw=ny * .3)
        outs = [0.] * 4; low = s.lowest(made(outs, 0), trunk & s.stiff)
        for i, l in enumerate(s.legs):
            on = s.part(*(s.nodes[c]['name'] for c in l['b'][-2:])); f = lambda a: s.lowest(made([a if j == i else o for j, o in enumerate(outs)], 0), on) - low; outs[i] = s.solve(f, .9, -.9, .0)
        # the head: turned at the neck and rolled until the face lies as low as it can, with nothing of it, nor of the horns, in the ground
        face = skull & ~s.horn; on = s.stiff & ~skull
        for again in range(2):   # the second time on the ground that the shoulder and the legs have found
            low = s.lowest(made(outs, 0), on) if again else low; best = None
            for ny in np.linspace(-.9, .9, 13):
                for turned in np.linspace(-1.5, 1.5, 13) if s.horn.any() or 'tilt' in p else (0., .25, -.25):
                    for nod in (-.55, -.25, .05, .35, .65) if s.horn.any() else (.05,):
                        q = dict(made(outs, ny), hroll=turned, head=nod); T, R, P, W = s.pose(q); X = s.skinned(P, W, skull)[:, 1] - s.ground - low; h = X[face[skull]].mean() / s.leg + (.5 * X[s.horn[skull]].mean() / s.leg if s.horn.any() else 0.); deep = max(0., -X.min() / s.leg - .012, *([-float((s.skinned(P, W, ruff)[:, 1] + s.give[ruff]).min() - s.ground - low) / s.leg] if 'tilt' in p else [])); score = h + 8 * deep + .035 * abs(turned) + .03 * abs(ny)
                        if best is None or score < best[0]: best = score, q, ny
            q = best[1]; near = [(abs(s.lowest(dict(q, **{k: made(outs, v)[k] for k in ('nyaw', 'hyaw')}), skull) - low), v) for v in best[2] + np.linspace(-.2, .2, 41)]; v = min(near)[1]; q.update({k: made(outs, v)[k] for k in ('nyaw', 'hyaw')})   # and down by the last centimetres
        # the ear on the side it lies on folds away from the ground, no more than it must
        ear = s.part(s.b['ears'][1]); q['ear'] = min((max(0., low - .01 * s.leg - s.lowest(dict(q, ears=((-.3, 0), (a, o))), ear)) / s.leg * 20 + .1 * abs(a + .3) + .1 * abs(o), a, o) for a in np.linspace(-1.5, .6, 8) for o in np.linspace(-1.2, 1.2, 9))[1:]
        s.lies = q; return s.lies
    def die(s, t, D):  # the fore legs give way with the feet still in their places, the hind quarters follow, it goes over by its weight and the head comes down last and knocks once
        if not hasattr(s, 'lies'): s.rest(); s.sunk = -s.lowest(s.lies, s.stiff) / s.leg
        e = s.lies; q = t / D; hop = s.name in ('Rabbit', 'Hare'); give = ease(q / .40); over = .14 * ease(q / .30) + .86 * np.clip((q - .16) / .50, 0, 1) ** 1.35; neck = np.clip((q - .32) / .42, 0, 1) ** 1.8; knock = lambda a, h: h * sin(pi * np.clip((q - a) / .11, 0, 1)); air = sin(pi * min(1, q / .75))
        p = dict(roll=e['roll'] * over - knock(.67, .05), tilt=e.get('tilt', 0.) * over, cyaw=e.get('cyaw', 0.) * over, pitch=(-.05 if hop else -.17) * sin(pi * min(1, q / .62)), steady=.4 + .6 * over, neck=e['neck'] * neck + .16 * air, head=e['head'] * neck - .10 * air, nyaw=e['nyaw'] * neck - knock(.74, .10) * np.sign(e['nyaw']), hyaw=e['hyaw'] * neck, jaw=e['jaw'] * neck, tail=e['tail'] * neck, ears=((-.30 * give + knock(.80, .25), 0), (-.30 * give + (e['ear'][0] + .30) * neck, e['ear'][1] * neck)), lid=.6 * ease((q - .5) / .35), hroll=e['hroll'] * neck, croll=.20 * sin(pi * np.clip((q - .12) / .52, 0, 1)), air=.5 * (1 - ease((q - .6) / .3)), slack=1, move=(-.22 * over, s.sunk * np.clip(q / .67, 0, 1) ** 1.35, .06 * give), feet=[(0, 0, 0, 0)] * 4)
        T, R, P, W = s.pose(p)
        if q == 0: s.hold = [None] * 4; s.turned = {}   # which way round a bone goes to its end is settled once
        for n, l in enumerate(s.legs):   # folded as far as it goes, a leg stays so
            c = l['b'] + ([l['blade']] if l.get('blade') is not None else [])
            if s.hold[n] is None and s.near[n] < 1.7: s.hold[n] = {i: (T[i], R[i]) for i in c}
            for i, (x, y) in (s.hold[n] or {}).items(): T[i], R[i] = x, y
        T2, R2, _, _ = s.pose(dict(p, limp=e['limp'])); mine = [c for l in s.legs for c in l['b'] + ([l['blade']] if l.get('blade') is not None else [])]
        for l in s.legs:
            u = ease((q - (.30 if l['fore'] else .36) + (.05 if l['side'] == '_R' else 0)) / .34)
            for c in l['b'] + ([l['blade']] if l.get('blade') is not None else []):
                x, y = quat(R[c]), quat(R2[c]); px, py = s.turned.get(c, (x, y if x @ y >= 0 else -y)); x = x if x @ px >= 0 else -x; y = y if y @ py >= 0 else -y; s.turned[c] = x, y; R[c] = mat(x + (y - x) * u); T[c] = T[c] + (T2[c] - T[c]) * u
        if q <= .3: s.aside = [0.] * 4
        for n, l in enumerate(s.legs) if q > .3 else ():   # a leg that would go into the ground swings out from under the body, away from the side it falls on
            c = l['b'][0]; on = s.part(*(s.nodes[i]['name'] for i in l['b'][1:])); R0 = R[c]
            for a in sorted((x for x in np.arange(0, 35) * .04 if x < s.aside[n] + .18), key=lambda a: abs(a - s.aside[n] * .6)):   # as near as may be to where it was a moment ago
                P, W = s.world(T, R); R[c] = W[s.up[c]].T @ roll(a) @ W[s.up[c]] @ R0; P, W = s.world(T, R)
                if s.skinned(P, W, on)[:, 1].min() - s.ground > -.012 * s.leg: s.aside[n] = a; break
            else: s.aside[n] += .26; R[c] = W[s.up[c]].T @ roll(s.aside[n]) @ W[s.up[c]] @ R0
        P, W = s.world(T, R); hip = s.id[s.b['trunk']]; low = float((s.skinned(P, W, s.stiff)[:, 1] + s.give[s.stiff]).min()) - s.ground; T[hip] = T[hip] - (W[s.up[hip]].T if hip in s.up else np.eye(3)) @ np.array([0, (low if q > .66 else min(low, 0)) - knock(.67, .025) * s.leg, 0]); return T, R, P, W   # whatever is lowest lies on the ground

    # --- into the file ----------------------------------------------------------------------------------------------------
    def put(s, name, seconds, f, extras=None):  # f(second) gives the pose
        n = round(seconds * FPS); keys, short = [], 0.
        for i in range(n + 1): p = f(i / FPS); keys.append(p if isinstance(p, tuple) else s.pose(p)); short = max(short, s.short)
        time = s.f.add([i / FPS for i in range(n + 1)]); a = dict(name=name, channels=[], samplers=[], **({'extras': extras} if extras else {})); fixed = None
        for i in s.joints:
            Q = np.array([quat(k[1][i]) for k in keys])
            for j in range(1, len(Q)):
                if Q[j] @ Q[j - 1] < 0: Q[j] *= -1
            for path, x in (('translation', np.array([k[0][i] for k in keys])), ('rotation', Q)):
                still = np.ptp(x, 0).max() < 1e-6
                if still and fixed is None: fixed = s.f.add([0., n / FPS])
                a['samplers'].append(dict(input=fixed if still else time, interpolation='LINEAR', output=s.f.add(x[[0, -1]] if still else x))); a['channels'].append(dict(sampler=len(a['samplers']) - 1, target=dict(node=i, path=path)))
        s.f.g['animations'] = [q for q in s.f.g['animations'] if q['name'] != name] + [a]; s.said.append(f'{name} {n / FPS:.2f} s' + (f' (a leg pulled by {short * 100:.1f}%)' if short > .002 else ''))
    def blink(s, a):  # eyes for a clip that was made elsewhere
        four = {s.id[k + t] for k in ('Eye', 'Lid') for t in ('_L', '_R')}; a['channels'] = [c for c in a['channels'] if c['target']['node'] not in four]; used = sorted({c['sampler'] for c in a['channels']}); a['samplers'] = [a['samplers'][i] for i in used]
        for c in a['channels']: c['sampler'] = used.index(c['sampler'])
        end = max(float(s.f.read(q['input']).max()) for q in a['samplers']); n = round(end * FPS); k = a['name']; u = lambda t: t / end
        lid = dict(Hurt=lambda t: line(u(t), (0, 0), (.16, 1), (.55, .9), (.9, 0)), Howl=lambda t: line(u(t), (.05, 0), (.24, .85), (.78, .85), (.93, 0)), Attack=lambda t: line(u(t), (0, 0), (.3, .22), (.48, .7), (.62, .3), (.9, 0)), Look=lambda t: blinks(t, .3, 2.0, end - .5), Run=lambda t: .12).get(k, lambda t: 0.); P = [s.gaze(dict(lid=lid(i * end / n))) for i in range(n + 1)]; time = s.f.add([i * end / n for i in range(n + 1)])
        for i in sorted(four): a['samplers'].append(dict(input=time, interpolation='LINEAR', output=s.f.add([quat(p[i]) for p in P]))); a['channels'].append(dict(sampler=len(a['samplers']) - 1, target=dict(node=i, path='rotation')))
    def write(s):
        s.said = []; hop = s.name in ('Rabbit', 'Hare')
        for k, w in GAITS.get(s.name, {}).items(): n = round(w['seconds'] * FPS) / FPS; mid = dict(Walk=(.04, -.02), Trot=(.03, .0), Run=(.10, -.02))[k] if not hop else dict(Walk=(.12, -.12), Run=(.18, -.10))[k]; mid = s.print_(w, n, mid) if s.name == 'Wolf' and k != 'Run' else mid; w = dict(w, name=k, seconds=n, mid=mid); s.put(k, n, lambda t: s.gait(w, t / n))
        s.put('Idle', 8, lambda t: s.idle(t, 8)); s.put('Eat', 7, lambda t: s.eat(t, 7)); hop or s.put('Look', 6, lambda t: s.look(t, 6), dict(shared=1)); D = 1.1 if hop else 1.5 if s.name == 'Fawn' else 1.8; s.put('Die', D, lambda t: s.die(t, D)); blow = dict(Wolf=s.attack, Boar=s.slash, Stag=s.butt).get(s.name); blow and s.put('Attack', .9, lambda t: blow(t, .9)); beast = s.name in ('Wolf', 'Boar'); beast or s.put('Hurt', .6, lambda t: s.hurt(t, .6))
        for a in s.f.g['animations']: a['name'] in (('Hurt', 'Howl') if beast else ()) + (('Look',) if hop else ()) + (() if s.paws else ('Walk', 'Trot', 'Run')) and s.blink(a)
        s.f.drop([]); print('WW', s.name, f'leg {s.leg * s.cm:.0f} cm;', ', '.join(s.said), f'; mouth {s.gap:.1f} cm off the ground when it eats'); return s

if __name__ == '__main__':
    for name in sys.argv[1:] or SIZE: Animal(name).write().f.save()
