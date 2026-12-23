"""The recorded lines of everybody but Ali's own thoughts, from the recording folder to Art/genesis/tale/<id>_AZ.flac, and the two knocks. Then Tools/audio_import.py.
Over the radio the radio version is taken, where the speaker stands beside Ali the dry one.
  python3 Tools/talk_voices.py <folder with tale/ and film/>      needs: numpy soundfile"""
import json, shutil, sys
from pathlib import Path
import numpy as np, soundfile as sf
root = Path(__file__).resolve().parents[1]
src, out = Path(sys.argv[1]), root / 'Art/genesis/tale'
HERE = {'D146', 'D149', 'D151', 'X011', 'D152', 'D153', 'D157', 'D162'}   # on the shore, in the boat, at the table
talk = json.loads((root / 'Tools/talk.json').read_text())
films = talk.pop('films')
ids = {l['id'] for part in [*talk.values(), *(f['lines'] for f in films.values())] for l in part if not l['id'].startswith(('story_', 'knock'))}
gone = []
for i in sorted(ids):
    ways = [src / d / r / f'{i}_AZ.flac' for d in ('tale', 'film') for r in (('',) if i in HERE else ('radio', ''))]
    found = next((w for w in ways if w.exists()), None)
    if found: shutil.copyfile(found, out / found.name)
    else: gone.append(i)
print(len(ids) - len(gone), 'copied, not recorded:', gone)

# A spanner on an iron post, as in the film: two quick, one apart (0.22 s, 0.75 s).
RATE = 44100
rng = np.random.default_rng(4)
def knock(hard):
    t = np.arange(int(1.1 * RATE)) / RATE
    y = sum(a * np.exp(-t * d) * np.sin(2 * np.pi * f * t + p) for f, a, d, p in ((412, .5, 9, 0), (1093, .55, 13, 1), (1764, .4, 17, 2), (2711, .28, 24, .5), (4180, .16, 38, 1.7), (96, .7, 45, 0)))
    y += rng.normal(0, 1, len(t)) * np.exp(-t * 420) * .9
    return y * hard
def write(name, hits):
    y = np.zeros(int((hits[-1][0] + 1.3) * RATE))
    for at, hard in hits: k = knock(hard); a = int(at * RATE); y[a:a + len(k)] += k
    for delay, much in ((.031, .22), (.067, .15), (.113, .09)): d = int(delay * RATE); y[d:] += y[:-d] * much   # the round wall of the tower
    sf.write(out / f'{name}_AZ.flac', y / np.abs(y).max() * .7, RATE, subtype='PCM_16')
write('knock_six', [(.02, .9), (.24, 1.), (.99, .95)])
write('knock_one', [(.02, 1.)])
