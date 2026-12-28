"""How the mouths of the story's people move: out of their recordings (Art/genesis/tale/N_Nigar_*, N_Rauf_*, N_Ilkin_*) to Source/Wildworks/GenesisMouths.inl.
Two digits for every 25th of a second: how far the jaw is down, and how the lips stand (0 round as in o, 4 at rest, 9 wide as in i). Read by FGXRoom.
  python3 Tools/story_mouths.py          writes it
  python3 Tools/story_mouths.py --check  fails if a recording is new or gone since"""
import sys
from pathlib import Path
import numpy as np, soundfile as sf
ROOT = Path(__file__).resolve().parents[1]
TALE, OUT, HZ = ROOT / 'Art/genesis/tale', ROOT / 'Source/Wildworks/GenesisMouths.inl', 25

def mouth(f):
    x, rate = sf.read(f, always_2d=True); x = x.mean(1); step = rate // HZ; wide = step * 2; win = np.hanning(wide)
    n = int(np.ceil(len(x) / step)); x = np.pad(x, (step // 2, wide)); fr = np.fft.rfftfreq(wide, 1 / rate)
    s = np.array([np.abs(np.fft.rfft(x[i * step:i * step + wide] * win)) ** 2 for i in range(n)])
    part = lambda a, b: s[:, (fr >= a) & (fr < b)].sum(1)
    loud = np.sqrt(part(200, 3500)); top = np.percentile(loud, 95) or 1.
    jaw = np.clip((loud / top - .06) / .94, 0, 1) ** .7
    for i in range(1, n): jaw[i] = max(jaw[i], jaw[i - 1] * .52)   # it shuts a little later than the sound ends
    front, back = part(1700, 3200), part(450, 1100); lean = np.log10((front + 1e-9) / (back + 1e-9))
    said = loud > .15 * top; mid = np.median(lean[said]) if said.any() else 0.
    lips = np.where(said, np.clip((lean - mid) / 1.1, -1, 1), 0.); lips = np.convolve(np.pad(lips, 1, 'edge'), [.25, .5, .25], 'valid')
    d = lambda v: str(int(np.clip(round(v), 0, 9)))
    return ''.join(d(9 * j) + d(4 + (5 if l > 0 else 4) * l) for j, l in zip(jaw, lips))

if __name__ == '__main__':
    files = sorted(f for who in ('Nigar', 'Rauf', 'Ilkin') for f in TALE.glob(f'N_{who}_*_AZ.flac'))
    if '--check' in sys.argv:
        have = {l.split('"')[1] for l in OUT.read_text(encoding='utf-8').splitlines() if l.startswith('{')}; want = {f.stem.removesuffix('_AZ') for f in files}
        sys.exit(f'story_mouths: new {sorted(want - have)}, gone {sorted(have - want)}: run it again' if have != want else 0)
    rows = [f'{{TEXT("{f.stem.removesuffix("_AZ")}"),"{mouth(f)}"}},' for f in files]
    OUT.write_text('// Written by Tools/story_mouths.py.\n' + '\n'.join(rows) + '\n', encoding='utf-8'); print(len(rows), 'mouths,', OUT.stat().st_size // 1024, 'kB')
