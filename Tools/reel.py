"""How the people and the things of a scene move, in a file the game reads as it is (FGXReel, Source/Wildworks/GenesisRoom.cpp): Content/Genesis/Stages/<stage>.reel. No clip goes through the editor: a
scene that was moved again needs its new reel beside the game and nothing else.
In it, all little-endian: 'GXR2', then every body: its name, its bones with how each rests in its parent (centimetres and a turn, as Unreal has them), then every act: its name, its pictures (30 a second),
where each bone is in the first of them, and of the bones that turn, that go somewhere, that grow, and of the shapes, their numbers picture by picture.
  tracks(<body>.glb, moved)   moved: act -> bone -> (n, 4, 4) what has happened to it since its rest, in Blender's space, and its size (n) or None
  write(path, {body: (bones, rest, {act: (T, Q, S, {shape: values})})})
  python3 Tools/reel.py <file.reel> [calm]   tells what is in it; calm: writes it anew, his eyes no faster than a head can turn"""
import json, struct, sys
import numpy as np
from pathlib import Path
CONV = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]])   # Blender's space to the glTF's
SWAP = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])    # and the glTF's to Unreal's, as the importer turns it

def bones(glb):   # the names, whose child each is, and where it rests, in the glTF's space; the first is before all that hang on it
    b = Path(glb).read_bytes(); z = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + z]); data = b[28 + z:]; skin = j['skins'][0]; nodes = j['nodes']; assert len(j['skins']) == 1, glb
    a = j['accessors'][skin['inverseBindMatrices']]; v = j['bufferViews'][a['bufferView']]; at = v.get('byteOffset', 0) + a.get('byteOffset', 0); ibm = np.frombuffer(data[at:at + 64 * a['count']], np.float32).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
    rest = {k: np.linalg.inv(m) for k, m in zip(skin['joints'], ibm)}; up = {c: i for i, n in enumerate(nodes) for c in n.get('children', ())}; order = []
    def add(k):
        if k in order: return
        if up.get(k) in rest: add(up[k])
        order.append(k)
    for k in rest:
        add(k)
        if up.get(k) not in rest and k in up: assert all(q not in nodes[up[k]] for q in ('rotation', 'translation', 'scale', 'matrix')), f'{glb}: what holds the bones is itself turned'
    return [nodes[k]['name'] for k in order], [order.index(up[k]) if up.get(k) in rest else -1 for k in order], np.array([rest[k] for k in order])

def turned(R):   # (n, 3, 3) to quaternions x y z w, without a jump of sign
    m = np.moveaxis(np.asarray(R, float), 0, -1); K = np.array([[m[0, 0] - m[1, 1] - m[2, 2], m[0, 1] + m[1, 0], m[0, 2] + m[2, 0], m[2, 1] - m[1, 2]], [m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], m[1, 2] + m[2, 1], m[0, 2] - m[2, 0]],
        [m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1], m[1, 0] - m[0, 1]], [m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], m[0, 0] + m[1, 1] + m[2, 2]]]) / 3
    q = np.linalg.eigh(np.moveaxis(K, -1, 0))[1][..., -1]; s = np.sign((q[1:] * q[:-1]).sum(-1)); s[s == 0] = 1; q[1:] *= np.cumprod(s)[:, None]; return q
def locals_(G, up):   # where each is in its parent, in Unreal's centimetres
    n, m = G.shape[:2]; T, Q = np.empty((n, m, 3)), np.empty((n, m, 4))
    for i in range(m):
        L = G[:, i] if up[i] < 0 else np.linalg.inv(G[:, up[i]]) @ G[:, i]; L = SWAP @ L @ SWAP; T[:, i] = L[:, :3, 3] * 100; Q[:, i] = turned(L[:, :3, :3])
    return T, Q
def tracks(glb, moved, shapes=None):
    names, up, rest = bones(glb); T0, Q0 = locals_(rest[None], up); acts = {}
    for act, by in moved.items():
        n = len(next(iter(by.values()))[0]); G = np.stack([(CONV @ by[b][0] @ CONV.T) @ rest[i] if b in by else np.repeat(rest[i][None], n, 0) for i, b in enumerate(names)], 1); T, Q = locals_(G, up)
        S = np.stack([by[b][1] if b in by and by[b][1] is not None else np.ones(n) for b in names], 1); acts[act] = (T, Q, S, {k: np.asarray(v, float) for k, v in (shapes or {}).get(act, {}).items()})
    return names, (T0[0], Q0[0]), acts

def calm(Q, most=8.):   # his eyes: no head turns faster than so many degrees a picture (240 a second), and where he looks past straight down the view must not spin round in one. The ends stay as they are
    Q = np.array(Q, float); n = len(Q)
    for _ in range(3000):
        Q[1:] *= np.cumprod(np.where((Q[1:] * Q[:-1]).sum(1) < 0, -1., 1.))[:, None]; w = 2 * np.degrees(np.arccos(np.clip((Q[1:] * Q[:-1]).sum(1), -1, 1))); bad = np.flatnonzero(w > most)
        if not len(bad) or n < 8: break
        m = np.zeros(n)
        for i in bad: m[max(0, i - 5):i + 7] = 1
        m[:2] = m[-2:] = 0; q = np.r_[Q[:1], Q, Q[-1:]]; q = (q[:-2] + 2 * Q + q[2:]) / 4; Q += m[:, None] * (q - Q); Q /= np.linalg.norm(Q, axis=1, keepdims=True)
    return Q
def write(path, bodies):
    if 'Things' in bodies and 'eye' in bodies['Things'][0]:
        names, rest, acts = bodies['Things']; e = names.index('eye'); acts = {a: (T, np.array(Q, float), S, c) for a, (T, Q, S, c) in acts.items()}; bodies = {**bodies, 'Things': (names, rest, acts)}
        for T, Q, *_ in acts.values(): Q[:, e] = calm(Q[:, e])
    word = lambda s: struct.pack('<I', len(s.encode())) + s.encode(); ints = lambda a: struct.pack('<I', len(a)) + np.asarray(a, '<i4').tobytes(); out = [b'GXR2', struct.pack('<I', len(bodies))]
    for name, (names, (T0, Q0), acts) in bodies.items():
        out += [word(name), struct.pack('<I', len(names)), *(word(b) + np.r_[T0[i], Q0[i]].astype('<f4').tobytes() for i, b in enumerate(names)), struct.pack('<I', len(acts))]
        for act, (T, Q, S, shapes) in acts.items():
            n = len(T); assert n > 1 and all(len(v) == n for v in shapes.values()), (name, act)
            goes = [i for i in range(len(names)) if np.ptp(T[:, i], axis=0).max() > .002]; turns = [i for i in range(len(names)) if np.ptp(Q[:, i], axis=0).max() > 2e-5]; grows = [i for i in range(len(names)) if np.ptp(S[:, i]) > 1e-4]; own = [k for k, v in shapes.items() if k[0] == '_' or abs(v).max() > .002]   # a lamp that is out all the while has to be told so
            out += [word(act), struct.pack('<I', n), np.concatenate([T[0], Q[0], S[0][:, None]], 1).astype('<f4').tobytes(), ints(turns), ints(goes), ints(grows), struct.pack('<I', len(own)), *map(word, own),
                    np.round(Q[:, turns] * 32767).astype('<i2').tobytes(), T[:, goes].astype('<f4').tobytes(), S[:, grows].astype('<f4').tobytes(), np.stack([shapes[k] for k in own], 1).astype('<f4').tobytes() if own else b'']
    Path(path).parent.mkdir(parents=True, exist_ok=True); Path(path).write_bytes(b''.join(out)); return Path(path).stat().st_size
def read(path):   # the same way back, as the game goes through it
    b = Path(path).read_bytes(); at = 4; assert b[:4] == b'GXR2', path; out = {}
    def num(): nonlocal at; at += 4; return struct.unpack_from('<I', b, at - 4)[0]
    def word(): nonlocal at; n = num(); at += n; return b[at - n:at].decode()
    def many(n, kind, wide): nonlocal at; size = n * wide * np.dtype(kind).itemsize; at += size; return np.frombuffer(b, kind, n * wide, at - size).reshape(n, wide)
    for _ in range(num()):
        name = word(); names, rest, acts = [], [], {}
        for _ in range(num()): names.append(word()); rest.append(many(1, '<f4', 7)[0])
        for _ in range(num()):
            act = word(); n = num(); first = many(len(names), '<f4', 8); lists = [many(num(), '<i4', 1).ravel().tolist() for _ in range(3)]; own = [word() for _ in range(num())]
            q = many(n * len(lists[0]), '<i2', 4).reshape(n, -1, 4) / 32767; t = many(n * len(lists[1]), '<f4', 3).reshape(n, -1, 3); s = many(n, '<f4', len(lists[2])); c = many(n, '<f4', len(own))
            T, Q, S = (np.repeat(first[None, :, a:b_], n, 0).astype(float) for a, b_ in ((0, 3), (3, 7), (7, 8))); Q[:, lists[0]] = q; T[:, lists[1]] = t; S[:, lists[2], 0] = s; acts[act] = (T, Q, S[..., 0], {k: c[:, i] for i, k in enumerate(own)})
        out[name] = (names, rest, acts)
    assert at == len(b), f'{path}: {len(b) - at} bytes nobody reads'; return out
if __name__ == '__main__':
    if sys.argv[2:] == ['calm']: write(sys.argv[1], {n: (names, (np.array(rest)[:, :3], np.array(rest)[:, 3:]), acts) for n, (names, rest, acts) in read(sys.argv[1]).items()})   # one that was written before calm() was here
    for name, (names, _, acts) in read(sys.argv[1]).items(): print(name, len(names), 'bones,', {a: (round((len(T) - 1) / 30, 2), len(c)) for a, (T, _, _, c) in acts.items()})
