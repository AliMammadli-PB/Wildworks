"""Makes ready the pictures the island's ground is built of: for each of the twenty surfaces its colour (brought to the mean its place has),
its normals, and occlusion, roughness and height in one. Plain Python (numpy, pillow), no Unreal; Tools/island_ground.py takes them from there.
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
    ('coast_sand_03', 300, (.230, .190, .135)), ('damp_beach_sand', 200, (.150, .122, .088)), ('ganges_river_pebbles', 220, (.120, .112, .098))]                            # 17-19 shore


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


def fetched(name):
    """colour, normals (green up the picture, as Unreal wants it: DirectX), occlusion, roughness, height"""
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


def stretch(a): a = a.astype(np.float32); lo, hi = np.percentile(a, (.5, 99.5)); return np.clip((a - lo) / max(hi - lo, 1) * 255, 0, 255)
def ready(k, name, want):
    out = ROOT / 'ready'; out.mkdir(parents=True, exist_ok=True); files = [out / f'{k:02d}_{name}_{p}.png' for p in ('c', 'n', 'arh')]
    if all(f.exists() for f in files): return files
    mine = [next((ROOT / 'surfaces' / f'{name}_{p}{e}' for e in ('.jpg', '.webp', '.png') if (ROOT / 'surfaces' / f'{name}_{p}{e}').exists()), None) for p in ('c', 'n', 'arh')]
    if all(mine): c, n, arh = (picture(f.read_bytes()) for f in mine)
    else:
        c, n, ao, rough, high = fetched(name); arh = Image.merge('RGB', (ao, rough, Image.fromarray(stretch(np.asarray(high if high else c.convert('L'))).astype(np.uint8))))
    a = line(np.asarray(c)); is_ = a.reshape(-1, 3).mean(0)
    if want:
        gain = np.clip(np.array(want) / np.maximum(is_, .004), .2, 3.); b = a * gain; over = np.percentile(b, 99.5)
        if over > .9: b = np.where(b > .7, .7 + (b - .7) * .3, b)   # the lightest grains are held back, not cut off
        print(f'{name}: mean {is_.round(3)} brought to {b.reshape(-1, 3).mean(0).round(3)}', flush=True); a = b
    Image.fromarray((screen(a) * 255 + .5).astype(np.uint8)).save(files[0]); n.save(files[1]); arh.save(files[2])
    return files


if __name__ == '__main__':
    for k, (name, _, want) in enumerate(SURFACES): ready(k, name, want)
    print('ready:', len(list((ROOT / 'ready').glob('*.png'))), 'pictures')
