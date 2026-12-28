"""The still pictures of the scenes of 23:16, from the designers' folder into Art/film/cut/Still_<id>.jpg, 1920 x 1080, where Tools/film_import.py finds them.
  python3 Tools/story_stills.py <folder> [names ...]        only those, when names are given; says which of the pictures the scenes ask for (GenesisScenes.inl) are still missing"""
import re, sys
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
want = list(dict.fromkeys(re.findall(r'TEXT\("Shot"\),TEXT\("(\w+)"\)', (ROOT / 'Source/Wildworks/GenesisScenes.inl').read_text(encoding='utf-8'))))
only = set(sys.argv[2:])
have = {}
for f in sorted(Path(sys.argv[1]).rglob('*'), key=lambda p: p.stat().st_mtime):   # the newest one counts
    name = f.stem.removeprefix('Still_')
    if f.suffix.lower() in ('.jpg', '.jpeg', '.png') and name in want and (not only or name in only): have[name] = f
new = 0
for name, f in have.items():
    to = ROOT / f'Art/film/cut/Still_{name}.jpg'
    if to.exists() and to.stat().st_size > 1000 and to.stat().st_mtime >= f.stat().st_mtime: continue
    i = Image.open(f).convert('RGB')
    if abs(i.width / i.height - 16 / 9) > .01: print(f'{name}: {i.width} x {i.height} is not 16:9, left out'); continue
    if i.size != (1920, 1080): i = i.resize((1920, 1080), Image.LANCZOS)
    i.save(to, quality=93, subsampling=0); new += 1
missing = [w for w in want if w not in have and (not only or w in only)]
print(f'{new} new, {len(have)} of {len(want)} there; missing: ' + (' '.join(missing) or 'none'))
