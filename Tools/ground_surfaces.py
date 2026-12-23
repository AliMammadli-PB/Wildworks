"""The ground of the island: downloads each surface (Poly Haven, ambientCG: CC0) and packs it into three files for the landscape material.
Usage: python3 Tools/ground_surfaces.py [names]   (needs numpy and pillow; what is there is skipped)
Writes Art/island/surfaces/<name>_c.jpg colour, _n.jpg normal (DirectX, green down, as Unreal reads it), _arh.jpg: red AO, green roughness, blue height stretched to 0..1; and surfaces.json: metres one picture covers."""
import io, json, sys, urllib.request, zipfile
from pathlib import Path
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[1] / 'Art/island/surfaces'; OUT.mkdir(parents=True, exist_ok=True)
UA = {'User-Agent': 'gamedev-asset-fetch/1.0'}
SETS = {
    'wood': ['forest_leaves_02', 'forest_ground_06', 'forest_ground_04', 'Ground037'], 'meadow': ['leafy_grass', 'rocky_trail'], 'fen': ['mud_forest', 'brown_mud_03'],
    'heath': ['coast_sand_rocks_02', 'rock_ground_02', 'rocks_ground_09', 'lichen_rock'], 'dry': ['dry_ground_rocks', 'mud_cracked_dry_riverbed_002', 'red_sand', 'Ground055S', 'Ground080'],
    'snow': ['snow_02', 'snow_03'], 'shore': ['coast_sand_03', 'damp_beach_sand', 'ganges_river_pebbles']}
def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read()
        except OSError:
            if k == 4: raise
def pic(b, gray=False): im = Image.open(io.BytesIO(b)); return im.convert('L' if gray else 'RGB')
def deep(b): im = Image.open(io.BytesIO(b)); return np.asarray(im if im.mode.startswith('I') else im.convert('L'), 'f') / (257 if im.mode.startswith('I') else 1)   # 16 bits kept: some of these are nearly flat
known = json.loads((OUT / 'surfaces.json').read_text()) if (OUT / 'surfaces.json').exists() else {}
about = json.loads(get('https://api.polyhaven.com/assets?t=textures'))
for biome, names in SETS.items():
    for name in names:
        if (sys.argv[1:] and name not in sys.argv[1:]) or (OUT / f'{name}_arh.jpg').exists(): continue
        if name[0].isupper(): # ambientCG
            z = zipfile.ZipFile(io.BytesIO(get(f'https://ambientcg.com/get?file={name}_2K-JPG.zip'))); f = lambda k: z.read(f'{name}_2K-JPG_{k}.jpg'); has = z.namelist()
            c, n, r, h = f('Color'), f('NormalDX'), pic(f('Roughness'), True), deep(f('Displacement')); ao = pic(f('AmbientOcclusion'), True) if any('AmbientOcc' in k for k in has) else Image.new('L', r.size, 255); wide = 2.
        else:
            files = json.loads(get(f'https://api.polyhaven.com/files/{name}')); f = lambda k: get(files[k]['2k']['jpg']['url']); c, n, h = f('Diffuse'), f('nor_dx'), deep(get(files['Displacement']['2k']['png']['url'])); ao, r, _ = pic(f('arm')).split(); wide = about[name]['dimensions'][0] / 1000
        lo, hi = np.percentile(h, (.2, 99.8)); h = Image.fromarray((np.clip((h - lo) / max(1, hi - lo), 0, 1) * 255).astype('u1'))
        pic(c).save(OUT / f'{name}_c.jpg', quality=91); pic(n).save(OUT / f'{name}_n.jpg', quality=93, subsampling=0); Image.merge('RGB', (ao, r, h.resize(r.size))).save(OUT / f'{name}_arh.jpg', quality=91, subsampling=0)
        m = (np.asarray(pic(c), 'f') / 255) ** 2.2; known[name] = {'biome': biome, 'metres': round(wide, 2), 'mean_linear': [round(float(v), 3) for v in m.mean((0, 1))], 'height_range_8bit': [int(lo), int(hi)]}
        print(name, known[name], flush=True)
(OUT / 'surfaces.json').write_text(json.dumps(known, indent=1))
