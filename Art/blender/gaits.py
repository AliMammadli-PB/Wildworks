"""How the deer and the goat go: Walk, Trot and Run for Stag, Doe, Fawn and Goat, written straight into Art/genesis/animals/<Name>.glb.
Skin, pictures and the other clips (but for Look) stay byte for byte as they are. The first models had one Run, a bound with both hind feet together and the back
going up and down by half a metre; slowed down it had to serve as the walk too, and the deer hopped like a kangaroo.
Where the numbers come from:
  walk   four beats, hind foot first, then the fore foot of the same side; the red deer goes between ambling and cross-walking (inaturalist.org/posts/91548)
  trot   diagonal pairs; about 1.09 * kg^.222 m/s and 3.35 * kg^-.130 strides a second (Heglund and Taylor 1988, J. Exp. Biol. 138: 301)
  run    a gallop: four feet one after another, stretched out in the air after the hind feet and gathered after the fore feet (Hildebrand 1977; Dagg and de Vos)
A foot on the ground goes back exactly as fast as the animal goes forward, so nothing slides when the clip is played at (speed / its own speed).
moves.py comes after this one: it gives every clip its eyes and writes Idle, Look, Eat and Die. Run it again whenever this has been run.
Run after animals.py, fawn.py or goat.py have written their files (they know only the old Run): python Art/blender/gaits.py [Stag Doe Fawn Goat]
Look is mended besides: the first models turned the head alone, by 127 degrees on a straight neck. Now chest, neck and head share a turn of 100 (SHARE).
It prints the ground speed of every clip in cm/s at the size WWAnimal.cpp gives the kind: the numbers of Defs[] there. Needs numpy only."""
import json, struct, sys
import numpy as np
from math import pi, sin, cos, atan2, acos, hypot, radians, sqrt
from pathlib import Path
DIR = Path(__file__).resolve().parents[1] / 'genesis/animals'
SIZE = dict(Stag=.33, Doe=.30, Fawn=.30 * .55, Goat=.27)   # WWAnimal.cpp: Scale
FPS = 30
HOCK = .28   # a hock never goes straight: this much bend stays in it
GLIDE = .035   # how far the shoulder blade slides up under the weight, in leg lengths
TURN, SHARE = .79, (.14, .66)   # how much is left of the look aside; where the chest and the neck stand when the head has turned by 1
# seconds: one stride. far: how far it takes the animal, in leg lengths. duty: the share of it a foot is on the ground. at: when each foot comes down
# (left hind, right hind, left fore, right fore). lift: how high the feet go, hind and fore. low: how much the body sinks, in leg lengths.
GAITS = dict(
    Walk=dict(seconds=1.13, far=1.28, duty=.64, at=(0., .5, .29, .79), lift=(.075, .095), low=.030),
    Trot=dict(seconds=.60, far=1.95, duty=.42, at=(0., .5, .5, 0.), lift=(.125, .155), low=.035),
    Run=dict(seconds=.4667, far=4.10, duty=.20, at=(0., .11, .58, .46), lift=(.21, .25), low=.075))

def sink(a, way, L): return -.022 * L * min(1., max(0., -a) / .55) * np.array([.67 * way, .73, .15])   # as a row, in the head's own frame once it is multiplied by it

# --- the file --------------------------------------------------------------------------------------------------------
class Glb:
    def __init__(s, path):
        b = Path(path).read_bytes(); n = struct.unpack('<I', b[12:16])[0]; s.path, s.g = path, json.loads(b[20:20 + n]); m = struct.unpack('<I', b[20 + n:24 + n])[0]; s.bin = bytearray(b[28 + n:28 + n + m])
    def read(s, i):
        a = s.g['accessors'][i]; v = s.g['bufferViews'][a['bufferView']]; t = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]; w = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)[a['type']]
        x = np.frombuffer(s.bin, t, a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], w)
        if a.get('normalized'): x = x / np.iinfo(x.dtype).max
        return x
    def add(s, x):  # one more table of numbers; its index
        x = np.asarray(x, '<f4'); x = x.reshape(len(x), -1); s.bin += b'\0' * (-len(s.bin) % 4); s.g['bufferViews'].append(dict(buffer=0, byteOffset=len(s.bin), byteLength=x.nbytes)); s.bin += x.tobytes()
        a = dict(bufferView=len(s.g['bufferViews']) - 1, componentType=5126, count=len(x), type={1: 'SCALAR', 3: 'VEC3', 4: 'VEC4'}[x.shape[1]])
        if x.shape[1] == 1: a['min'], a['max'] = [float(x.min())], [float(x.max())]
        s.g['accessors'].append(a); return len(s.g['accessors']) - 1
    def drop(s, names):  # clips out of the file, and their numbers with them: a second run leaves nothing behind
        g = s.g; g['animations'] = [a for a in g['animations'] if a['name'] not in names]; used = set()
        for a in g['animations']: used |= {q[k] for q in a['samplers'] for k in ('input', 'output')}
        for m in g['meshes']:
            for p in m['primitives']: used |= set(p['attributes'].values()) | {p['indices']} | {i for t in p.get('targets', []) for i in t.values()}
        used |= {k['inverseBindMatrices'] for k in g['skins']}; to = {o: n for n, o in enumerate(sorted(used))}
        for a in g['animations']:
            for q in a['samplers']: q['input'], q['output'] = to[q['input']], to[q['output']]
        for m in g['meshes']:
            for p in m['primitives']: p['attributes'] = {k: to[v] for k, v in p['attributes'].items()}; p['indices'] = to[p['indices']]; [t.update({k: to[v] for k, v in t.items()}) for t in p.get('targets', [])]
        for k in g['skins']: k['inverseBindMatrices'] = to[k['inverseBindMatrices']]
        g['accessors'] = [g['accessors'][i] for i in sorted(used)]; views = sorted({a['bufferView'] for a in g['accessors']} | {i['bufferView'] for i in g.get('images', []) if 'bufferView' in i}); at = {o: n for n, o in enumerate(views)}; out = bytearray(); new = []
        for i in views: v = dict(g['bufferViews'][i]); o = v.get('byteOffset', 0); out += b'\0' * (-len(out) % 4); d = s.bin[o:o + v['byteLength']]; v['byteOffset'] = len(out); out += d; new.append(v)
        for a in g['accessors'] + [i for i in g.get('images', []) if 'bufferView' in i]: a['bufferView'] = at[a['bufferView']]
        g['bufferViews'], s.bin = new, out
    def save(s):
        s.g['buffers'][0]['byteLength'] = len(s.bin); j = json.dumps(s.g, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4); d = bytes(s.bin) + b'\0' * (-len(s.bin) % 4)
        Path(s.path).write_bytes(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(d)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(d), 0x004E4942) + d)

# --- turns -----------------------------------------------------------------------------------------------------------
def mat(q): x, y, z, w = np.array(q, float) / np.linalg.norm(q); return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def quat(m):
    k = np.array([[m[0, 0] - m[1, 1] - m[2, 2], 0, 0, 0], [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], 0, 0], [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], 0], [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], m[0, 0] + m[1, 1] + m[2, 2]]]); return np.linalg.eigh(k, UPLO='L')[1][:, -1]
def pitch(a): c, s = cos(a), sin(a); return np.array([[1, 0, 0], [0, c, s], [0, -s, c]])   # nose up; the animal faces +Z, Y is up
def roll(a): c, s = cos(a), sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])     # its left side up
def yaw(a): c, s = cos(a), sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
side = lambda v: atan2(v[1], v[2])   # the angle of an arrow seen from the side
ease = lambda x: (lambda q: q * q * (3 - 2 * q))(min(1., max(0., x)))

class Beast:
    def __init__(s, name):
        s.name = name; s.f = Glb(DIR / f'{name}.glb'); g = s.f.g; s.nodes = g['nodes']; s.id = {n['name']: i for i, n in enumerate(s.nodes)}; s.up = {c: i for i, n in enumerate(s.nodes) for c in n.get('children', [])}
        s.T = {i: np.array(n.get('translation', (0, 0, 0)), float) for i, n in enumerate(s.nodes)}; s.R = {i: mat(n.get('rotation', (0, 0, 0, 1))) for i, n in enumerate(s.nodes)}   # how it stands in the file
        idle = next(a for a in g['animations'] if a['name'] == 'Idle')
        for c in idle['channels']:  # and how it carries itself at rest: the first picture of Idle
            v = s.f.read(idle['samplers'][c['sampler']]['output'])[0]; n = c['target']['node']
            if c['target']['path'] == 'rotation': s.R[n] = mat(v)
            elif c['target']['path'] == 'translation': s.T[n] = np.array(v, float)
        s.order = []; todo = [i for i in range(len(s.nodes)) if i not in s.up]
        while todo: i = todo.pop(0); s.order.append(i); todo += s.nodes[i].get('children', [])
        s.P0, s.W0 = s.world(s.T, s.R)
        # the hooves: what of the skin hangs on the last bone of each leg, as it stands
        p = g['meshes'][0]['primitives']; J = np.concatenate([s.f.read(q['attributes']['JOINTS_0']) for q in p]); W = np.concatenate([s.f.read(q['attributes']['WEIGHTS_0']) for q in p]).astype(float); V = np.concatenate([s.f.read(q['attributes']['POSITION']) for q in p]).astype(float)
        skin = g['skins'][0]; s.joints = skin['joints']; s.bind = s.f.read(skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float); s.V, s.J, s.W = V, J, W / W.sum(1, keepdims=True)
        X = s.skinned(s.P0, s.W0); s.legs = []; s.ground = np.percentile(X[:, 1], .02)
        for t, l in (('Backleg_L', 0), ('Backleg_R', 0), ('Frontleg_L', 1), ('Frontleg_R', 1)):
            b = [s.id[t], s.id[t + '.001'], s.id[t + '.002']]; on = (s.W * (s.J == s.joints.index(b[2]))).sum(1) > .6; h = X[on]; low = h[:, 1].min(); sole = h[h[:, 1] < low + .10]
            s.legs.append(dict(b=b, fore=l, toe=np.array([s.P0[b[2]][0], low, np.percentile(sole[:, 2], 92)]), sole=on))
        s.ground = float(np.mean([l['toe'][1] for l in s.legs])); s.leg = s.P0[s.id['Frontleg_L']][1] - s.ground
    def world(s, T, R):
        P, W = {}, {}
        for i in s.order:
            u = s.up.get(i)
            if u is None: P[i], W[i] = T[i], R[i]
            else: P[i], W[i] = P[u] + W[u] @ T[i], W[u] @ R[i]
        return P, W
    def skinned(s, P, W):
        M = np.zeros((len(s.joints), 3, 4))
        for k, i in enumerate(s.joints): m = np.eye(4); m[:3, :3], m[:3, 3] = W[i], P[i]; M[k] = (m @ s.bind[k])[:3]
        H = np.concatenate([s.V, np.ones((len(s.V), 1))], 1); out = np.zeros_like(s.V)
        for c in range(s.J.shape[1]): out += s.W[:, c:c + 1] * np.einsum('nij,nj->ni', M[s.J[:, c]], H)
        return out

    def foot(s, leg, w, u):  # where the tip of the hoof is at this part of its own stride, against its middle place; and how the hoof is tipped (toe down is less than 0)
        d, L, far = w['duty'], s.leg, w['far'] * s.leg; reach = far * d; up = w['lift'][leg['fore']] * L; push = dict(Walk=-.62, Trot=-.80, Run=-1.0)[w['name']]
        if u < d: k = u / d; return reach * (.5 - k), 0., push * ease((k - .62) / .38) ** 1.5 * .8
        k = (u - d) / (1 - d); m = -far * (1 - d)   # it leaves and meets the ground at the ground's own speed
        z = -reach / 2 * (2 * k ** 3 - 3 * k ** 2 + 1) + m * (k ** 3 - 2 * k ** 2 + k) + reach / 2 * (3 * k ** 2 - 2 * k ** 3) + m * (k ** 3 - k ** 2)
        curl = dict(Walk=(-.85, -1.05), Trot=(-1.05, -1.35), Run=(-1.25, -1.5))[w['name']][leg['fore']]
        tip = push * .8 * (1 - ease(k / .45)) + curl * (ease(k / .35) * (1 - ease((k - .42) / .50))); return z, up * sin(pi * k ** .85) ** 1.25, tip
    def body(s, w, t):  # the trunk, neck and head at this part of the stride
        S = lambda k, p: sin(2 * pi * (k * t + p)); C = lambda k, p: cos(2 * pi * (k * t - p)); b = dict(rise=0., pitch=0., bend=0., neck=0., head=0., roll=0., yaw=0., ears=0.)
        if w['name'] == 'Walk':    # the croup is highest over each hind foot, the withers over each fore foot; the head nods twice, down as a fore foot takes the weight
            b.update(rise=.009 * C(2, .32), pitch=.014 * C(2, .55), bend=0., neck=-.13 + .050 * C(2, .32), head=.10 - .030 * C(2, .34), roll=.030 * S(1, .02), yaw=.030 * C(1, .0), ears=.05 * S(1, .3))
        elif w['name'] == 'Trot':  # up in the air between the two pairs, head high and still
            b.update(rise=.022 * C(2, .46), pitch=.008 * C(2, .3), neck=.10 + .018 * C(2, .15), head=-.05 - .012 * C(2, .1), roll=.012 * S(1, .0), yaw=.012 * C(1, .0), ears=-.15)
        else:                      # gathered at .9, stretched at .4; the head goes out and down as the fore feet land
            b.update(rise=.028 * C(1, .33) + .010 * C(2, .40), pitch=.075 * C(1, .26), bend=.15 * C(1, .92), neck=-.36 - .10 * C(1, .72), head=.26 + .05 * C(1, .72), ears=-.55)
        return b
    def under(s, w):  # how far ahead of the hip the hind feet work: where the leg has to be pulled least, both as the foot comes down and as it leaves
        def pulled(m):
            most = 0.
            for u in np.arange(24) / 24: s.pose(dict(w, mid=(m, w['mid'][1])), u); most = max(most, s.behind)
            return most
        return min(np.arange(w['mid'][0], -.121, -.02), key=lambda m: round(pulled(m), 3))
    def pose(s, w, t):
        T, R = {i: v.copy() for i, v in s.T.items()}, {i: v.copy() for i, v in s.R.items()}; b = s.body(w, t); n = s.id; L = s.leg; turn = {}
        P0, W0 = s.P0, s.W0; sway = roll(b['roll']) @ yaw(b['yaw'])
        turn['Hip'] = pitch(b['pitch'] + b['bend']) @ sway; turn['Backbone'] = pitch(b['pitch'] - b['bend'] * .25) @ sway; turn['Backbone.001'] = pitch(b['pitch'] - b['bend'] * .75) @ roll(-b['roll'] * .6) @ yaw(-b['yaw'])
        turn['Backbone.002'] = pitch(b['pitch'] * .4 + b['neck']) @ yaw(-b['yaw'] * .4); turn['Head'] = pitch(b['neck'] + b['head'])
        W = {i: W0[i] for i in s.order}
        for k, m in turn.items(): W[n[k]] = m @ W0[n[k]]
        for k in ('Head_L.001', 'Head_R.001'): W[n[k]] = turn['Head'] @ pitch(b['ears']) @ W0[n[k]]; T[n[k]] += sink(b['ears'], 1 if '_L' in k else -1, L) @ W0[n['Head']]   # an ear laid back goes deeper into the head, or daylight shows under it
        if 'Jaw' in n: W[n['Jaw']] = turn['Head'] @ W0[n['Jaw']]   # the mouth stays shut
        def settle():
            for i in s.order: u = s.up.get(i); R[i] = W[i] if u is None else W[u].T @ W[i]
            return s.world(T, R)[0]
        # the middle of the trunk keeps its place over the ground, whichever way the back bends
        mid = lambda P: (P[n['Backleg_L']] + P[n['Backleg_R']] + P[n['Frontleg_L']] + P[n['Frontleg_R']]) / 4
        P = settle(); hip = n['Hip']; T[hip] += W[s.up[hip]].T @ (mid(P0) + np.array([0, (b['rise'] - w['low']) * L, 0]) - mid(P)); P = settle(); s.short = s.behind = 0.
        for leg, at in zip(s.legs, w['at']):
            z, y, tip = s.foot(leg, w, (t - at) % 1); a, k, c = leg['b']; toe = leg['toe'] + np.array([0, y, z + w['mid'][leg['fore']] * L]); H = pitch(tip); heel = toe + H @ (P0[c] - leg['toe'])
            if leg['fore']: g = np.array([0, 0, .16 * z]); T[a] += W[s.up[a]].T @ g; P = settle()   # the shoulder blade glides with the leg
            flat = lambda v: np.array([0, v[1], v[2]]); l1, l2 = np.linalg.norm(flat(P0[k] - P0[a])), np.linalg.norm(flat(P0[c] - P0[k])); v = flat(heel - P[a]); r = np.linalg.norm(v); most = (l1 + l2) * .9985 if leg['fore'] else sqrt(l1 * l1 + l2 * l2 + 2 * l1 * l2 * cos(HOCK))
            if r > most: T[a] += W[s.up[a]].T @ (v / r * (r - most)); s.short = max(s.short, (r - most) / L); s.behind = max(s.behind, 0 if leg['fore'] else (r - most) / L); P = settle(); v = flat(heel - P[a]); r = np.linalg.norm(v)
            if leg['fore']:   # and it slides up the ribs under the weight, so the wrist stays nearly straight while the foot stands
                give = min(GLIDE * L, max(0., np.linalg.norm(flat(P0[c] - P0[a])) - r)) * (1 - ease(y / (.05 * L))); T[a] -= W[s.up[a]].T @ (v / r * give); P = settle(); v = flat(heel - P[a]); r = np.linalg.norm(v)
            q = acos(np.clip((l1 * l1 + r * r - l2 * l2) / (2 * l1 * r), -1, 1)) * (1 if leg['fore'] else -1); d = side(v) + q; knee = np.array([0, sin(d), cos(d)]) * l1
            W[a] = pitch(d - side(P0[k] - P0[a])) @ W0[a]; W[k] = pitch(side(v - knee) - side(P0[c] - P0[k])) @ W0[k]; W[c] = H @ W0[c]; P = settle()
        return T, R, P, W
    def look(s):  # the look aside goes through the whole neck; the fore legs stay where they stand
        a = next(a for a in s.f.g['animations'] if a['name'] == 'Look')
        if a.get('extras', {}).get('shared'): return   # done already
        C = {(c['target']['node'], c['target']['path']): a['samplers'][c['sampler']] for c in a['channels']}; n = s.id; chest, neck, head = n['Backbone.001'], n['Backbone.002'], n['Head']; legs = n['Frontleg_L'], n['Frontleg_R']
        end = max(float(s.f.read(q['input']).max()) for q in a['samplers']); m = round(end * FPS); out = {(i, p): [] for i in (chest, neck, head) for p in ('rotation',)} | {(i, p): [] for i in legs for p in ('rotation', 'translation')}; most = 0.
        def at(q, t):  # between two pictures of the old clip
            T, V = s.f.read(q['input'])[:, 0], s.f.read(q['output']); j = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 1)); k = min(j + 1, len(T) - 1); u = (t - T[j]) / (T[k] - T[j]) if k > j and q.get('interpolation') != 'STEP' else 0.; x, y = np.array(V[j], float), np.array(V[k], float); return x + (y if len(x) == 3 or x @ y >= 0 else -y) * u - x * u
        for i in range(m + 1):
            T, R = dict(s.T), dict(s.R)
            for (j, p), q in C.items():
                if p == 'translation': T[j] = at(q, i * end / m)
                elif p == 'rotation': R[j] = mat(at(q, i * end / m))
            P, W = s.world(T, R); way = lambda j: (lambda f: atan2(f[0], f[2]))(W[j] @ s.W0[j].T @ np.array([0, 0, 1.])); full = way(head) * TURN; most = max(most, abs(full)); new = dict(W)
            for j, k in ((chest, SHARE[0]), (neck, SHARE[1]), (head, 1.)): new[j] = yaw(full * k - way(j)) @ W[j]
            u = s.up[chest]; out[chest, 'rotation'].append(quat(W[u].T @ new[chest])); out[neck, 'rotation'].append(quat(new[chest].T @ new[neck])); out[head, 'rotation'].append(quat(new[neck].T @ new[head]))
            for l in legs: out[l, 'rotation'].append(quat(new[chest].T @ W[l])); out[l, 'translation'].append(new[chest].T @ (P[l] - P[chest]))
        time = s.f.add([i * end / m for i in range(m + 1)])
        for (j, p), v in out.items():
            v = np.array(v)
            if p == 'rotation':
                for i in range(1, len(v)):
                    if v[i] @ v[i - 1] < 0: v[i] *= -1
            C[j, p].update(input=time, interpolation='LINEAR', output=s.f.add(v))
        a['extras'] = dict(shared=1); print('WW', s.name, f'looks aside by {most * 180 / pi:.0f} degrees')
    def write(s):
        s.look(); said = []; s.f.drop(list(GAITS)); s.clips = {}
        for name, w in GAITS.items():
            w = dict(w, name=name, mid=dict(Walk=(.10, .02), Trot=(.10, .03), Run=(.14, .06))[name]); w['mid'] = s.under(w), w['mid'][1]; n = round(w['seconds'] * FPS); keys = [s.pose(w, i / n) + (s.short,) for i in range(n + 1)]; s.clips[name] = (w, keys)
            time = s.f.add([i / FPS for i in range(n + 1)]); a = dict(name=name, channels=[], samplers=[])
            for i in s.joints:
                Q = np.array([quat(k[1][i]) for k in keys])
                for j in range(1, len(Q)):
                    if Q[j] @ Q[j - 1] < 0: Q[j] *= -1
                for path, x in (('translation', np.array([k[0][i] for k in keys])), ('rotation', Q)): a['samplers'].append(dict(input=time, interpolation='LINEAR', output=s.f.add(x))); a['channels'].append(dict(sampler=len(a['samplers']) - 1, target=dict(node=i, path=path)))
            s.f.g['animations'].append(a); said.append(f"{name} {w['far'] * s.leg * 100 * SIZE[s.name] / (n / FPS):.0f} cm/s, stride {w['far'] * s.leg * SIZE[s.name]:.2f} m in {n / FPS:.2f} s, joints pulled by {max(k[4] for k in keys) * 100:.1f}% of a leg")
        print('WW', s.name, f'leg {s.leg * SIZE[s.name]:.2f} m;', '; '.join(said)); return s

if __name__ == '__main__':
    for name in sys.argv[1:] or SIZE: Beast(name).write().f.save()
