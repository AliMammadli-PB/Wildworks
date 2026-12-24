"""Makes ready the pictures the island's ground is built of: for each of the twenty-three surfaces its colour (brought to the mean its place has),
its normals, and occlusion, roughness and height in one. Plain Python (numpy, pillow; numba and scipy for the grains of sand), no Unreal; Tools/island_ground.py takes them from there.
Where Art/island/surfaces/<name>_c, _n, _arh (.jpg, .webp or .png) lie, those are used; a missing one is fetched (Poly Haven and ambientCG, all CC0).
    python3 Tools/island_surfaces.py            writes Art/island/ready/<two digits>_<name>_{c,n,arh}.png (not in the repository)"""
import io, json, urllib.request, zipfile
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / 'Art/island'
N = 2048
# In the order of the slices in the texture arrays. How wide the scan is (cm), and the mean of its colour in its place (linear; None: as it is).
SURFACES = [
    ('forest_leaves_02', 300, (.068, .064, .034)), ('forest_ground_06', 210, (.060, .050, .031)), ('Ground037', 240, (.050, .070, .024)),                                     # 0-2 old wood
    ('leafy_grass', 260, (.085, .096, .038)), ('forest_ground_04', 320, (.074, .056, .036)), ('rocky_trail', 200, (.112, .096, .074)),                                      # 3-5 meadow
    ('mud_forest', 230, (.045, .038, .026)), ('brown_mud_03', 130, (.038, .031, .022)),                                                                                       # 6-7 fen
    ('coast_sand_rocks_02', 1500, (.095, .088, .062)), ('rock_ground_02', 300, (.110, .102, .086)), ('lichen_rock', 200, (.125, .120, .110)), ('rocks_ground_09', 300, (.120, .115, .106)),   # 8-11 heath, mountain
    ('dry_ground_rocks', 400, (.240, .150, .085)), ('mud_cracked_dry_riverbed_002', 200, (.270, .185, .115)), ('red_sand', 300, (.260, .135, .070)),                        # 12-14 dry land
    ('snow_02', 340, (.66, .70, .76)), ('snow_03', 290, (.62, .66, .73)),                                                                                                    # 15-16 snow
    ('coast_sand_03', 300, (.230, .190, .135)), ('damp_beach_sand', 200, (.150, .122, .088)), ('ganges_river_pebbles', 220, (.120, .112, .098)),                            # 17-19 shore
    ('Ground055S', 150, (.390, .250, .132)), ('Ground080', 210, (.405, .262, .140)), ('sand_grains', 40, (.390, .250, .132))]                                              # 20-22 the desert: ripples of the wind, soft sand, single grains (laid over all sand near the eye)


def get(url):
    for go in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'gamedev-asset-fetch/1.0'}), timeout=60) as r: return r.read()
        except OSError:
            if go == 4: raise
def line(a): a = a.astype(np.float32) / 255; return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
def screen(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
def picture(data, grey=False):
    im = Image.open(io.BytesIO(data)); a = np.asarray(im)
    if grey and a.dtype != np.uint8:   # sixteen bits
        a = a.astype(np.float32); a = (a - a.min()) / max(1, a.max() - a.min()) * 255; im = Image.fromarray(a.astype(np.uint8))
    im = im.convert('L' if grey else 'RGB')
    return im if im.size == (N, N) else im.resize((N, N), Image.LANCZOS)


def grains():   # sand from a hand's breadth: some 230 000 grains of 0.7 to 2 mm, each a stone of its own shape and colour, the higher one hides the lower
    from numba import njit
    r = np.random.default_rng(5); n = 230000
    @njit(cache=True)
    def lay(P, H, C, tone):
        for k in range(len(P)):
            x, y, z, a, b, c, t = P[k]; co, si = np.cos(t), np.sin(t); m = int(max(a, b)) + 2
            for v in range(int(y) - m, int(y) + m + 1):
                for q in range(int(x) - m, int(x) + m + 1):
                    dx, dy = q - x, v - y; e = ((dx * co + dy * si) / a) ** 2 + ((dy * co - dx * si) / b) ** 2
                    if e < 1:
                        h = z + c * (1 - e ** 1.35) ** .5
                        if h > H[v % N, q % N]:
                            H[v % N, q % N] = h
                            for i in range(3): C[v % N, q % N, i] = tone[k, i]
    a = np.exp(r.normal(np.log(3.3), .3, n)).clip(1.8, 6.5); P = np.c_[r.uniform(0, N, (n, 2)), r.uniform(0, 5, n), a, a * r.uniform(.62, 1, n), a * r.uniform(.5, .9, n), r.uniform(0, np.pi, n)]
    kinds = np.array([(.40, .25, .13), (.50, .36, .21), (.60, .50, .37), (.30, .15, .075), (.10, .075, .06), (.70, .64, .55)]); tone = (kinds[r.choice(6, n, p=(.46, .28, .10, .10, .03, .03))] * r.uniform(.8, 1.2, (n, 1))).astype(np.float32)
    H = np.full((N, N), -2., np.float32); C = np.full((N, N, 3), .12, np.float32); lay(P, H, C, tone)
    from scipy import ndimage as nd
    H = nd.gaussian_filter(H, .6, mode='wrap'); deep = nd.gaussian_filter(H, 5, mode='wrap') - H; ao = np.clip(1 - np.maximum(deep, 0) * .11, .35, 1)
    gx, gy = (np.roll(H, -1, k) - np.roll(H, 1, k) for k in (1, 0)); nrm = np.dstack([-gx * .5, -gy * .5, np.full_like(H, 1.6)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)   # green down the picture: DirectX
    pic = lambda x: Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)); bright = C.mean(2)
    return pic(screen(C * ao[..., None])), pic(nrm * .5 + .5), pic(ao), pic(np.where(bright > .5, .35, .82)), pic((H + 2) / 12)   # the clear ones glint


def fetched(name):
    """colour, normals (green up the picture, as Unreal wants it: DirectX), occlusion, roughness, height"""
    if name == 'sand_grains': return grains()
    if name.startswith('Ground'):
        z = zipfile.ZipFile(io.BytesIO(get(f'https://ambientcg.com/get?file={name}_2K-JPG.zip'))); f = {n.rsplit('_', 1)[1].split('.')[0]: n for n in z.namelist() if n.endswith('.jpg')}
        one = lambda k, grey=False: picture(z.read(f[k]), grey)
        return one('Color'), one('NormalDX'), one('AmbientOcclusion', True) if 'AmbientOcclusion' in f else Image.new('L', (N, N), 235), one('Roughness', True), one('Displacement', True)
    files = json.loads(get(f'https://api.polyhaven.com/files/{name}'))
    def one(*keys, grey=False):
        for k in keys:
            if k in files: q = files[k]['2k']; return picture(get(q[next(t for t in ('jpg', 'png') if t in q)]['url']), grey)
        return None
    colour = one('Diffuse', 'diffuse', 'Color', 'col_01', 'coll1'); assert colour, (name, list(files))
    return colour, one('nor_dx'), one('AO', 'ao', grey=True) or Image.new('L', (N, N), 235), one('Rough', 'rough', grey=True), one('Displacement', 'disp', grey=True)


def soft(a, s):   # blurred over s of the picture's width; its edges meet, so the blur goes round them
    n = a.shape[0]; q = np.asarray(a, np.float32); q = q if q.ndim == 3 else q[..., None]; f = np.fft.fftfreq(n); g = np.exp(-2 * (np.pi * s * n) ** 2 * (f[:, None] ** 2 + f[None] ** 2))
    return np.dstack([np.fft.ifft2(np.fft.fft2(q[..., i]) * g).real.astype(np.float32) for i in range(q.shape[2])]).reshape(a.shape)
def even(a, how=.9, s=.08):   # what is darker or greener over a hand's breadth and more goes: laid side by side it was a chessboard from any height. The large changes are the island's own (island_ground.py)
    b = soft(a, s); return a * (b.mean((0, 1)) / np.maximum(b, 1e-3)) ** how
def level(n, arh, s=.08):   # the same for the other two: a scan that lay a little askew, or bulged, showed every repeat as a square through its height and normals though its colour was even
    n, q = np.asarray(n).astype(np.float32), np.asarray(arh).astype(np.float32); low = soft(n[..., :2], s); n[..., :2] -= low - 127.5
    q[..., 0] = even(q[..., 0], 1., s); h = q[..., 2]; h = h - soft(h, s if s > .05 else .012); q[..., 2] = stretch(h if s > .05 else h / (soft(h * h, .012) ** .5 + 4))   # of the sand only the grains count: where a whole strip lay low, the pebbles came through in squares
    return [Image.fromarray(np.clip(v + .5, 0, 255).astype(np.uint8)) for v in (n, q)]
def mended(name, pics):   # the beach had a ridge across it and one down it, and somebody has walked over the snow: other parts of the same picture lie over them, in colour, normals and height alike
    grey = np.asarray(pics[0].convert('L')).astype(np.float32); at = np.arange(N) / N
    if name == 'coast_sand_03': bad = (np.abs(at - .195)[:, None] < .075) | (np.abs(at - .47)[None] < .075); over = .07
    elif name == 'snow_02': bad = soft((np.abs(soft(grey, .004) - soft(grey, .12)) > 7).astype(np.float32), .012) > .04; over = .012
    else: return pics
    A = [np.asarray(p).astype(np.float32) for p in pics]; A[0] = even(A[0], s=.045); B = [a.copy() for a in A]; left = bad.copy(); r = np.random.default_rng(3); near = soft(bad.astype(np.float32), over / 2) > .01
    for k in range(60):
        if not left.any(): break
        s = (N // 2, N // 2) if not k else tuple(int(v) for v in r.integers(N // 8, N * 7 // 8, 2)); good = ~np.roll(near, s, (0, 1)); now = left & good
        if now.sum() < min(400, left.sum()): continue
        w = np.clip(soft(now.astype(np.float32), over / 2) * 2, 0, 1) * good; w = np.where(now, 1, w * ~(bad & ~left & ~now))[..., None]
        for b, a in zip(B, A): b += (np.roll(a, s, (0, 1)) - b) * w
        left &= ~now
    print(f'{name}: {bad.mean() * 100:.0f} % laid over, {left.mean() * 100:.1f} % left', flush=True)
    return [Image.fromarray(np.clip(b + .5, 0, 255).astype(np.uint8)) for b in B]
def stretch(a): a = a.astype(np.float32); lo, hi = np.percentile(a, (.5, 99.5)); return np.clip((a - lo) / max(hi - lo, 1) * 255, 0, 255)
def ready(k, name, want):
    out = ROOT / 'ready'; out.mkdir(parents=True, exist_ok=True); files = [out / f'{k:02d}_{name}_{p}.png' for p in ('c', 'n', 'arh')]
    if all(f.exists() for f in files): return files
    mine = [next((ROOT / 'surfaces' / f'{name}_{p}{e}' for e in ('.jpg', '.webp', '.png') if (ROOT / 'surfaces' / f'{name}_{p}{e}').exists()), None) for p in ('c', 'n', 'arh')]
    if all(mine): c, n, arh = (picture(f.read_bytes()) for f in mine)
    else:
        c, n, ao, rough, high = fetched(name); arh = Image.merge('RGB', (ao, rough, Image.fromarray(stretch(np.asarray(high if high else c.convert('L'))).astype(np.uint8))))
    c, n, arh = mended(name, (c, n, arh)); a = line(np.asarray(c))
    if name != 'sand_grains': s = .045 if name == 'coast_sand_03' else .08; a = even(a, s=s).astype(np.float32); n, arh = level(n, arh, s)
    is_ = a.reshape(-1, 3).mean(0)
    if want:
        gain = np.clip(np.array(want) / np.maximum(is_, .004), .2, 3.); b = a * gain; over = np.percentile(b, 99.5)
        if over > .9: b = np.where(b > .7, .7 + (b - .7) * .3, b)   # the lightest grains are held back, not cut off
        print(f'{name}: mean {is_.round(3)} brought to {b.reshape(-1, 3).mean(0).round(3)}', flush=True); a = b
    Image.fromarray((screen(a) * 255 + .5).astype(np.uint8)).save(files[0]); n.save(files[1]); arh.save(files[2])
    return files


if __name__ == '__main__':
    for k, (name, _, want) in enumerate(SURFACES): ready(k, name, want)
    print('ready:', len(list((ROOT / 'ready').glob('*.png'))), 'pictures')
