"""Takes a person made anew by the design (design/personajlar/<who>-v2) into the rooms: the same bones and shapes, a finer head, eyes of their own (ball, cornea, tear, the shade of the lids) and the hair as a body beside it.
  <Body>.glb goes in as it is. <Body, with Hair for Here>.glb: every hair's normals become its way from root to tip, for that is what light asks of a hair (M_RoomLock in Tools/room_import.py)
  skin/<Body>_<Slot>.png                              as Tools/skin_maps.py makes them (red: how much light goes in, green: how rough, blue: how much it mirrors), put together from the design's own maps
  skin/<Body>_<Slot>_C.png, _N.png                    the colours and the forms of the head and the hands as they were painted: in the .glb they are pressed
  python3 Tools/face_in.py <the design's folder> <Body> <GX_Name>     python3 Tools/face_in.py /mnt/project-files/design/personajlar/nigar-v2e NigarHere GX_Nigar     (without a head among its maps only the hands are new: .../eli-v4b EliHere GX_Mate)"""
import json, struct, sys
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); import reel
from skin_maps import AT, OUT, step
LASH = 34   # so many degrees down the upper lashes of a shut eye point, taken all together
KIND = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
def opened(f): b = bytearray(Path(f).read_bytes()); z = struct.unpack('<I', b[12:16])[0]; return b, json.loads(b[20:20 + z]), 28 + z
def view(b, j, at, i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; assert 'byteStride' not in v or v['byteStride'] == a['count']; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; return np.frombuffer(b, KIND[a['componentType']], a['count'] * n, at + v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)
def inside(b, j, at, name): v = j['bufferViews'][next(i for i in j['images'] if i['name'] == name)['bufferView']]; return cv2.imdecode(np.frombuffer(b, np.uint8, v['byteLength'], at + v.get('byteOffset', 0)), 1)
def moved(b, j, at, i, new=None):   # what a shape does to every corner; new: writes it back, for the corners that the file keeps
    a = j['accessors'][i]
    if 'sparse' not in a:
        d = view(b, j, at, i)
        if new is not None: d[:] = new
        return d.astype(float)
    q = a['sparse']; at2 = lambda e: at + j['bufferViews'][e['bufferView']].get('byteOffset', 0) + e.get('byteOffset', 0); k = np.frombuffer(b, KIND[q['indices']['componentType']], q['count'], at2(q['indices'])); v = np.frombuffer(b, np.float32, q['count'] * 3, at2(q['values'])).reshape(-1, 3)
    if new is not None: v[:] = new[k]
    d = view(b, j, at, i).astype(float) if 'bufferView' in a else np.zeros((a['count'], 3)); d[k] = v; return d
def lids(b, j, at, name):   # an upper lid turns about the eye when it goes down: of its lashes only the roots went with it and the tips stayed up at the brow, and they lay over the lid as stripes. Gives how much each spot of the head's picture is drawn out by it
    m = j['meshes'][0]; names = m['extras']['targetNames']; part = {j['materials'][p['material']]['name']: p for p in m['primitives']}; get = lambda p, k: view(b, j, at, p['attributes'][k]).astype(float); shape = lambda p, k: p['targets'][names.index(k)]['POSITION']
    E = get(part[f'{name}_goz'], 'POSITION'); p = part[f'{name}_opacity']; X, U = get(p, 'POSITION'), get(p, 'TEXCOORD_0')
    eye = {}
    for side in (1, -1):
        q = E[E[:, 0] * side > 0]; c = np.linalg.lstsq(np.c_[2 * q, np.ones(len(q))], (q ** 2).sum(1), rcond=None)[0][:3]; eye[side] = c
        lash = np.flatnonzero((np.linalg.norm(X - c, axis=1) < .027) & (X[:, 1] > c[1] + .001) & (X[:, 0] * side > 0) & (U[:, 1] > .335) & (U[:, 1] < .385)); r = np.linalg.norm(X[lash] - c, axis=1); root, tip = lash[r < .0197], lash[r >= .0197]; near = np.array([root[np.abs(U[root, 0] - U[t, 0]).argmin()] for t in tip]) if len(root) else tip
        if not len(root): print('lashes of solid strands: they shut as the design made them'); continue
        assert len(tip) and np.linalg.norm(X[near] - X[tip], axis=1).max() < .011, 'other lashes than Rocketbox has'
        for k in (('blinkL', 'blinkR')[side < 0], 'lookD'):
            d = moved(b, j, at, shape(p, k)); a, z = X[near] - c, X[near] + d[near] - c; up = lambda v: np.arctan2(v[:, 1], v[:, 2]); by = up(a) - up(z) + np.radians(26) * np.clip(np.linalg.norm(d[near], axis=1) / .008, 0, 1); w = X[tip] - X[near]; far = np.clip(np.linalg.norm(d[near], axis=1) / .008, 0, 1); about = lambda by: np.stack([w[:, 0], w[:, 1] * np.cos(by) - w[:, 2] * np.sin(by), w[:, 1] * np.sin(by) + w[:, 2] * np.cos(by)], 1); n = about(by + np.radians(np.degrees(up(about(by))).mean() + LASH) * far); d[tip] = X[near] + d[near] + n - X[tip]
            e = lambda v: np.degrees(np.arctan2(v[:, 1], v[:, 2])).mean().round(); print(k, side, len(tip), 'lashes: up by', e(w), 'open,', e(X[tip] + d[tip] - X[near] - d[near]), 'shut'); moved(b, j, at, shape(p, k), d)
    p = part[f'{name}_head']; X, N, T = get(p, 'POSITION'), get(p, 'NORMAL'), view(b, j, at, p['indices']).reshape(-1, 3).astype(int); size = lambda P, F: np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
    for k in ('blinkL', 'blinkR', 'lookD'):   # the skin that comes out of the fold is crumpled by a tenth of a millimetre: it takes the light as the ball under it does
        d, m0 = moved(b, j, at, shape(p, k)), moved(b, j, at, p['targets'][names.index(k)]['NORMAL']); Y = X + d; hot = np.zeros(len(X)); by = size(Y, T) / np.maximum(size(X, T), 1e-12); [np.maximum.at(hot, T[:, i], step(1.2, 2., by)) for i in range(3)]
        for side in (1, -1):
            v = Y - eye[side]; r = np.linalg.norm(v, axis=1); me = np.flatnonzero((hot > 0) & (X[:, 0] * side > 0) & (r < .021) & (v[:, 2] > 0) & (np.linalg.norm(d, axis=1) > 4e-4)); q = hot[me][:, None]; to = (N[me] + m0[me]) * (1 - q) + v[me] / r[me][:, None] * q; m0[me] = to / np.linalg.norm(to, axis=1, keepdims=True) - N[me]
            if len(me): print(k, side, len(me), 'corners of the lid shine as a ball')
        moved(b, j, at, p['targets'][names.index(k)]['NORMAL'], m0)
    p = part[f'{name}_head']; X, U, T = get(p, 'POSITION'), get(p, 'TEXCOORD_0'), view(b, j, at, p['indices']).reshape(-1, 3).astype(int); Y = X + sum(moved(b, j, at, shape(p, k)) for k in ('blinkL', 'blinkR')); by = size(Y, T) / np.maximum(size(X, T), 1e-12); out = np.zeros((4096, 4096), np.float32)
    for t in np.flatnonzero(by > 1.2): cv2.fillConvexPoly(out, np.round(U[T[t]] * 4096 * 16).astype(np.int32), float(by[t]), shift=4)
    return out
def even(x, by):   # where a lid is drawn out every hair and speck becomes a stripe: there only the tone stays
    w = cv2.GaussianBlur(cv2.dilate(step(1.3, 2.6, by).astype(np.float32), np.ones((9, 9))), (0, 0), 5)[..., None]; x = x.astype(np.float32); l = x.max(2); y0, y1, x0, x1 = (lambda i: (max(i[0].min() - 160, 0), i[0].max() + 160, max(i[1].min() - 160, 0), i[1].max() + 160))(np.nonzero(w[..., 0] > .01)); c, v = x[y0:y1, x0:x1], w[y0:y1, x0:x1]
    keep = (v[..., 0] > .02).astype(np.float32); tone = np.median(l[y0:y1, x0:x1][keep > 0]); keep *= l[y0:y1, x0:x1] > .82 * tone; b = lambda i: cv2.GaussianBlur(i, (0, 0), 30); y = b(c * keep[..., None]) / np.maximum(b(keep), 1e-4)[..., None]; x[y0:y1, x0:x1] = c * (1 - v) + y * v; return np.round(np.clip(x, 0, 255)).astype(np.uint8)
def small(x, n): return cv2.resize(x, (n, n), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
def save(name, r, g, b): f = OUT / f'{name}.png'; cv2.imwrite(str(f), np.round(np.clip(np.stack([b, g, r], 2), 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(f.name, f.stat().st_size, 'in', np.percentile(r, [5, 50, 95]).round(2), 'rough', np.percentile(g, [5, 50, 95]).round(2))
if __name__ == '__main__':
    src, body, name = Path(sys.argv[1]), *sys.argv[2:4]; hair = body.replace('Here', 'Hair')
    old, new = opened(AT / f'{body}.glb') if (AT / f'{body}.glb').exists() else None, opened(src / f'{body}.glb'); names = lambda g: {n for m in g[1]['meshes'] for n in m.get('extras', {}).get('targetNames', ())}
    if old:
        a, b = reel.bones(AT / f'{body}.glb'), reel.bones(src / f'{body}.glb'); assert a[0] == b[0] and a[1] == b[1] and np.abs(a[2] - b[2]).max() < 1e-5, 'other bones: the reels do not fit'; print('shapes gone', names(old) - names(new), 'new', names(new) - names(old))
    X = src / 'xeriteler'; face = (X / f'{name}_head_S.png').exists()   # or only hands
    if face:
        drawn = lids(*new, name)
        for f, to in ((f'{body}.glb', body), (f'{hair}.glb', hair), (f'{hair}_LOD1.glb', f'{hair}Light'), *[(f'{body[:4]}{w}.glb', f'{body[:4]}{w}') for w in ('Nape', 'Wet')]):   # the light one has fewer and broader hairs, for a weaker computer
            if not (src / f).exists(): continue
            b, j, at = opened(src / f) if to != body else new
            for p in (p for m in j['meshes'] for p in m['primitives'] if j['materials'][p['material']]['name'].endswith('_Tel')):
                P, U, N, I = (view(b, j, at, i) for i in (p['attributes']['POSITION'], p['attributes']['TEXCOORD_0'], p['attributes']['NORMAL'], p['indices'])); T = I.reshape(-1, 3).astype(int); way = np.zeros_like(P, float)
                for i, k in ((0, 1), (1, 2), (2, 0)):   # along an edge that goes down the hair: the root has 1, the tip 0
                    down = (U[T[:, i], 1] - U[T[:, k], 1])[:, None]; d = (P[T[:, k]] - P[T[:, i]]) * np.sign(down) / np.maximum(np.linalg.norm(P[T[:, k]] - P[T[:, i]], axis=1, keepdims=True), 1e-9)
                    for q in range(3): np.add.at(way, T[:, q], d)
                L = np.linalg.norm(way, axis=1, keepdims=True); print(to, len(P), 'corners,', int((L < 1e-6).sum()), 'without a way; to the old normal', np.abs((way / np.maximum(L, 1e-9) * N).sum(1)).mean().round(3)); N.flags.writeable or None; N[:] = np.where(L > 1e-6, way / np.maximum(L, 1e-9), N)
            if to != body: (AT / f'{to}.glb').write_bytes(b)
        o = small(inside(*new, f'{name}_head_O'), 2048)[..., 1]; s = small(cv2.imread(str(X / f'{name}_head_S.png'), 0), 2048); v, u = np.mgrid[0:2048, 0:2048] / 2048; mouth = cv2.GaussianBlur(((u < .215) & (v > .61)).astype(np.float32), (0, 0), 2)
        l = small(cv2.imread(str(X / f'{name}_head_C.png')), 2048).max(2); brow = step(.92, .66, l / np.maximum(cv2.GaussianBlur(l, (0, 0), 60), .02)); s = s * (1 - .85 * cv2.GaussianBlur(brow.astype(np.float32), (0, 0), 1.5))   # hair on the skin lets no light in, or the brows glow red
        s = np.maximum(s, .42 * step(.40, .62, cv2.GaussianBlur(l, (0, 0), 3)) * ((v > .6) & (u > .22)))   # the design's map ends at the throat, the skin does not
        save(f'{body}_{name}_head', np.clip(s * 1.4, 0, 1) * (1 - mouth) + .6 * mouth, o * (1 - mouth) + .28 * mouth, .42 * (1 - mouth) + .5 * mouth)
        v, u = np.mgrid[0:512, 0:512] / 511; white = step(.128, .150, np.hypot(u - .5, v - .5)); save(f'{body}_{name}_goz', .30 * white, .045 + .06 * white, .33 + 0 * white)   # the iris ends at .137 (goz2.py of the design); the white is wet too, not quite so smooth
        for k in 'CN': cv2.imwrite(str(OUT / f'{body}_{name}_head_{k}.png'), even(cv2.imread(str(X / f'{name}_head_{k}.png')), drawn), [cv2.IMWRITE_PNG_COMPRESSION, 9])
        top = X / f'GX_{hair}_head_C.png'
        if top.exists():   # the scalp: skin at the brow, dark under the hair
            i = cv2.imread(str(top)); l = small(i, 1024).max(2); save(f'{body}_GX_{hair}_head', .45 * step(.2, .4, l), .62 + 0 * l, .3 + 0 * l); cv2.imwrite(str(OUT / f'{body}_GX_{hair}_head_C.png'), cv2.resize(i, (2048, 2048), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    (AT / f'{body}.glb').write_bytes(new[0])
    s = small(cv2.imread(str(X / f'{name}_el_S.png'), 0), 1024); o = small(inside(*new, f'{name}_el_O'), 1024)[..., 1]; save(f'{body}_{name}_el', np.clip(s * 1.4, 0, 1), o, 0 * s + .42)
    for k in 'CN':
        f = X / f'{name}_el_{k}.png'
        if f.exists(): cv2.imwrite(str(OUT / f'{body}_{name}_el_{k}.png'), cv2.resize(cv2.imread(str(f)), (2048, 2048), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_PNG_COMPRESSION, 9])   # the hands: half as big is as fine as one sees them
