"""What skin, lips, eyes and hair are to the light, for the bodies of the rooms (Tools/room_import.py, M_RoomSkin): Art/genesis/room/skin/<Body>_<Slot>.png beside each face and hand: red: how much light goes in and comes
out again elsewhere, green: how rough, blue: how much it mirrors. And GX_Pores.png, a tile of the net of fine lines and pores that skin has (a normal map, blue its height). Drawn here out of the bodies' own pictures: the
ones they came with took the sides of a face for hair, in steps, and Nigar's eyes for cloth.
  python3 Tools/skin_maps.py [<folder for a sheet to look at>]"""
import json, struct, sys
from pathlib import Path
import cv2, numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[1]; AT = ROOT / 'Art/genesis/room'; OUT = AT / 'skin'; OUT.mkdir(exist_ok=True)
EYES = {'GX_Rauf_head': (.187, .715)}; ISLAND = (.2625, .9315), .0635   # where the ball of the eye lies in the picture of a head, and how wide
BODIES = {'NigarHere': ('GX_Nigar_head', 'GX_Nigar_el'), 'EliHere': ('GX_Mate_head', 'GX_Mate_el'), 'EliFace': ('GX_Mate_head',), 'RaufHere': ('GX_Rauf_head', 'GX_Rauf_el', 'GX_RaufBant_head'), 'IlkinHere': ('GX_IlkinBas_head', 'GX_IlkinXalat_el'), 'EliSick': ('GX_Xeste_el',)}
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def pictures(f):
    b = f.read_bytes(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); off = 28 + n
    def pic(t): v = g['bufferViews'][g['images'][g['textures'][t['index']]['source']]['bufferView']]; o = off + v.get('byteOffset', 0); return cv2.imdecode(np.frombuffer(b[o:o + v['byteLength']], np.uint8), 1)[..., ::-1].astype(np.float32) / 255
    return {m['name']: (pic(p['baseColorTexture']), pic(p['metallicRoughnessTexture'])) for m in g['materials'] if 'metallicRoughnessTexture' in (p := m.get('pbrMetallicRoughness', {})) and 'baseColorTexture' in p}
def soft(x, s): return cv2.GaussianBlur(x.astype(np.float32), (0, 0), s)
def spots(n, s, seed): r = np.random.default_rng(seed).normal(size=(n, n)); x = nd.gaussian_filter(r, s, mode='wrap'); return (x / x.std()).astype(np.float32)
def maps(slot, colour, orm):
    n = 1024; c, o = (cv2.resize(x, (n, n), interpolation=cv2.INTER_AREA) for x in (colour, orm)); v, u = np.mgrid[0:n, 0:n].astype(np.float32) / n; head = slot.endswith('_head'); lit = c.max(2) > .03
    bright = soft(c.max(2) * lit, 2) / np.maximum(soft(lit, 2), .02); isl = np.zeros((n, n), np.float32); wet = isl.copy()
    if head:
        (x, y), r = (EYES.get(slot, ISLAND[0]), ISLAND[1]); isl = 1 - step(r * .97, r * 1.03, np.hypot(u - x, v - y)); parts, _ = nd.label(lit); big = np.argmax(np.bincount(parts[lit])) if lit.any() else 0; wet = ((parts != big) & lit & (v > .6) & (u < .22)).astype(np.float32) * (1 - isl)
    base = lit & (isl < .5) & (wet < .5); med = np.median(bright[base & (bright > .35)]) if (base & (bright > .35)).any() else .6
    skin = step(.40, .68, bright / med) * base; skin = soft(skin, 1.5) / np.maximum(soft(base, 1.5), .02) * base; rough = .50 + .03 * spots(n, 26, 1) + .015 * spots(n, 5, 2); lips = isl * 0
    if head:
        rough -= .07 * np.exp(-((u - .5) / .055) ** 2 - ((v - .29) / .10) ** 2); redder = c[..., 0] / np.maximum(c[..., 1], .02); box = np.exp(-(((u - .5) / .075) ** 4 + ((v - .405) / .045) ** 4)); face = base & (abs(u - .5) < .13) & (abs(v - .36) < .1) & (skin > .8); usual = np.median(redder[face]) if face.any() else 1.4
        lips = soft(step(1.10, 1.24, soft(redder, 1.2) / usual) * box * (skin > .3), 1.2); rough = rough * (1 - lips) + .34 * lips
    hair = np.clip(o[..., 1], .5, .9); R, G, B = skin, rough * skin + hair * (1 - skin), .38 * skin + .22 * (1 - skin) + .05 * lips
    for m, r, g, b in ((wet, .6, .26, .5), (isl, 0., .07, .5)): m = np.clip(m, 0, 1); R, G, B = R * (1 - m) + r * m, G * (1 - m) + g * m, B * (1 - m) + b * m
    near = nd.distance_transform_edt(~nd.binary_erosion(lit), return_distances=False, return_indices=True); return np.clip(np.stack([x[tuple(near)] for x in (R, G, B)], 2), 0, 1), lips   # past the edge of an island the colour of its edge goes on, or a seam would show
def pores(n=512, cells=54):   # small fields with furrows between them, a pore where some of the furrows meet
    r = np.random.default_rng(7); g = (np.stack(np.meshgrid(np.arange(cells), np.arange(cells)), -1).reshape(-1, 2) + r.uniform(.05, .95, (cells * cells, 2))) / cells; all_ = np.concatenate([g + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]); y, x = np.mgrid[0:n, 0:n] / n; d, _ = cKDTree(all_).query(np.stack([x, y], -1).reshape(-1, 2), k=3); d = d.reshape(n, n, 3) * cells
    h = step(0, .42, d[..., 1] - d[..., 0]) + .12 * spots(n, 1.2, 3) + .25 * spots(n, 14, 4); some = g[r.random(len(g)) < .16]; some = np.concatenate([some + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]); q, _ = cKDTree(some).query(np.stack([x, y], -1).reshape(-1, 2)); h -= 1.3 * np.exp(-(q.reshape(n, n) * cells / .30) ** 2); h = nd.gaussian_filter(h, .9, mode='wrap')
    dx, dy = ((np.roll(h, -1, a) - np.roll(h, 1, a)) * .9 for a in (1, 0)); z = 1 / np.sqrt(1 + dx * dx + dy * dy); return np.stack([.5 - .5 * dx * z, .5 + .5 * dy * z, .5 + .5 * z], 2)   # as OpenGL has it: green goes up
if __name__ == '__main__':
    save = lambda f, x: cv2.imwrite(str(f), np.round(x[..., ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); save(OUT / 'GX_Pores.png', pores()); sheet = []
    for body, slots in BODIES.items():
        if not (AT / f'{body}.glb').exists(): continue
        p = pictures(AT / f'{body}.glb')
        for s in slots: m, lips = maps(s, *p[s]); save(OUT / f'{body}_{s}.png', m); sheet.append(np.hstack([cv2.resize(p[s][0], (420, 420), interpolation=cv2.INTER_AREA), *[np.repeat(cv2.resize(m[..., i], (420, 420))[..., None], 3, 2) for i in range(3)], np.repeat(cv2.resize(lips, (420, 420))[..., None], 3, 2)])); print(body, s, (OUT / f'{body}_{s}.png').stat().st_size)
    if sys.argv[1:]: save(Path(sys.argv[1]) / 'skin.png', np.vstack(sheet))
