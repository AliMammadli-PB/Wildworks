"""Cuts the robot's voice into the pieces that the game joins again (Art/genesis/coach/<id>_AZ.flac, imported by Tools/audio_import.py):
  python3 Tools/coach_voice.py <folder>     (needs ffmpeg, numpy, soundfile)
In the folder: takes.json {take: {parts: [id, ...], starts: [seconds, ...]}} and <take>.mp3; a part that begins with '-' is thrown away.
The words come from Tools/coach_lines.py. Voice: ElevenLabs, eleven_v4, "Aslan - Azerbaijani Narrator"; see docs/ASSET_LICENSES.md."""
import json, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
sys.path.insert(0, str(Path(__file__).parent)); import coach_lines
RATE, HOP = 48000, 240 # 5 ms
OUT = Path(__file__).resolve().parents[1] / 'Art/genesis/coach'
def sound(p): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(RATE), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
def loud(a):
    n = len(a) // HOP; return 20 * np.log10(np.sqrt((a[:n * HOP].reshape(n, HOP) ** 2).mean(1)) + 1e-7)
def pauses(d, floor):
    out, i = [], 0
    while i < len(d):
        if d[i] < floor:
            j = i
            while j < len(d) and d[j] < floor: j += 1
            if j - i >= 8: out.append((i, j)) # 40 ms
            i = j
        else: i += 1
    return out
def cut(a, starts):
    """Where each part begins and ends. The starts that ElevenLabs gives are a few hundredths out: the pause next to each is what counts, or the quietest moment where there is none."""
    d = loud(a); top = np.percentile(d, 90); P = pauses(d, top - 26); first = [0]; last = []
    for t in starts[1:]:
        t = round(t * RATE / HOP); near = [p for p in P if t - 50 <= p[1] <= t + 40 or p[0] <= t <= p[1]]
        if near: s, e = max(near, key=lambda p: min(p[1] - p[0], 60) - abs(p[1] - t))
        else: s = e = t - 16 + int(np.argmin(d[t - 16:t + 12]))
        last.append(s); first.append(e)
    q = [p for p in P if p[1] >= len(d) - 1]; last.append(q[0][0] if q else len(d))
    if P and P[0][0] == 0: first[0] = P[0][1]
    out = []
    for s, e in zip(first, last):
        on = np.flatnonzero(d[s:e] > top - 26); far = np.flatnonzero(np.diff(on) > 25)
        if len(far) and len(on) - far[-1] - 1 < 12: on = on[:far[-1] + 1] # a click after it, from the lips before the next word
        out.append((s + int(on[0]), s + int(on[-1]) + 1))
    return out
def main(folder):
    folder = Path(folder); said = [r[0] for r in coach_lines.rows()]; OUT.mkdir(parents=True, exist_ok=True); done = {}
    for name, take in json.loads((folder / 'takes.json').read_text()).items():
        f = folder / f'{name}.mp3'
        if not f.exists(): print('no', f); continue
        a = sound(f); parts = take['parts']; where = cut(a, take['starts']); assert all(e - s > 15 for s, e in where), name
        for i, (p, (s, e)) in enumerate(zip(parts, where)):
            if p[0] == '-': continue
            low = where[i - 1][1] if i else 0; high = where[i + 1][0] if i + 1 < len(where) else len(a) // HOP
            s1 = max(s - 6, (low + s) // 2) * HOP; e1 = min(e + 14, (high + e) // 2) * HOP; c = a[s1:e1].copy() # a breath more, for soft first and last sounds
            up, down = min(HOP * 2, len(c)), min(HOP * 8, len(c)); c[:up] *= np.linspace(0, 1, up); c[-down:] *= np.linspace(1, 0, down)
            l = loud(c); level = 10 * np.log10(np.mean(10 ** (l[l > l.max() - 25] / 10))); c *= 10 ** ((-20 - level) / 20); c *= min(1, .89 / np.abs(c).max())
            done[p] = c; sf.write(OUT / f'{p}_AZ.flac', c, RATE, subtype='PCM_16')
    print(len(done), 'pieces; still missing:', ' '.join(i for i in said if not (OUT / f'{i}_AZ.flac').exists()))
if __name__ == '__main__': main(sys.argv[1])
