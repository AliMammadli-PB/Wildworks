"""Evens out the recordings by measurement: no new sound is made, what is there is set right and written back to the same file.

  python3 Tools/level_audio.py            does what is not done yet, and writes Tools/level_audio.json (before, after, what was done)
  python3 Tools/level_audio.py --check    only measures, and fails where a file has left its place

The measure is the loudest 120 ms (RMS, dBFS): how hard a footfall or a button strikes the ear. A file is worked on once:
its mark in the json is the hash of what was written, so a second run changes nothing. Then Tools/level_import.py brings
the named files into the game."""
import hashlib, json, re, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.ndimage import minimum_filter1d
from scipy.signal import butter, resample_poly, sosfiltfilt
ROOT = Path(__file__).resolve().parents[1]; NOTE = Path(__file__).with_suffix('.json'); CEIL = 10 ** (-1.5 / 20)

# Where each set belongs. The game plays a walk at .62, a run at .9 and a landing at 1.1 of it; sand 1.7 times that.
STEPS = dict(grass=(-32, -30, -24), dirt=(-31, -29, -22), leaves=(-31, -29, -24), mud=(-31, -28, -24), sand=(-35, -32, -27), gravel=(-29, -26, -21),
             rock=(-28, -27, -18), wood=(-29, -26, -20), metal=(-29, -27, -19), water=(-31, -24, -16))
SETS = {f'nox/nox_{g}_{gait}_*.wav': t for g, ts in STEPS.items() for gait, t in zip(('walk', 'run', 'jump'), ts)}
SETS |= {'nox/nox_brush_*.wav': -34, 'real/snow_step_*.flac': -27, 'real/snow_fall_*.flac': -19, 'run_*.wav': -20, 'slide_*.wav': -23, 'real/wolf_snap_*.flac': -10,
         'ui_select_*.wav': -19}

def db(x): return 20 * np.log10(max(float(x), 1e-9))
def strike(x, sr):
    n = min(len(x), int(sr * .12)); c = np.cumsum(np.concatenate([[0], x ** 2])); return db(np.sqrt((c[n:] - c[:-n]).max() / n))
def limit(x, sr): # turns down only the instants over the ceiling, over 3 ms
    if np.abs(x).max() <= CEIL: return x
    n = int(sr * .003) | 1; g = minimum_filter1d(np.minimum(1, CEIL / np.maximum(np.abs(x), 1e-9)), 2 * n + 1); w = np.hanning(n + 2)[1:-1]
    g = np.convolve(np.pad(g, n // 2, mode='edge'), w / w.sum(), 'valid'); return np.clip(x * g, -CEIL, CEIL)
def edges(x, sr, a=.001, b=.012): # neither a beginning nor an end that is cut through a wave
    x = x.copy(); i, o = int(sr * a), int(sr * b); x[:i] *= np.linspace(0, 1, i); x[-o:] *= np.linspace(1, 0, o); return x
def load(f): x, sr = sf.read(f, dtype='float64'); return (x if x.ndim == 1 else x.mean(1)), sr # a step or a button is heard from one point
def low(x, sr): # the share of its strength that lies under 60 Hz: wind on the microphone, felt and not heard
    p = np.abs(np.fft.rfft(x)) ** 2; return float(p[np.fft.rfftfreq(len(x), 1 / sr) < 60].sum() / max(p.sum(), 1e-20))
def crop(x, sr): # what is silent before the sound: the bite is heard when the jaws meet
    at = np.flatnonzero(np.abs(x) > np.abs(x).max() * .02)[0]; return x[max(0, at - int(.03 * sr)):]
def mark(f): return hashlib.sha1(f.read_bytes()).hexdigest()

def main():
    note = json.loads(NOTE.read_text()) if NOTE.is_file() else {}; art = ROOT / 'Art/audio'; bad = []
    def put(f, x, sr, was, how):
        name = f.relative_to(ROOT).as_posix(); sf.write(f, x, sr, subtype=sf.info(f).subtype)
        note[name] = dict(mark=mark(f), before=round(was[0], 1), after=round(strike(x, sr), 1), peak_before=round(was[1], 1), peak_after=round(db(np.abs(x).max()), 1), how=how)
    done = lambda f: note.get(f.relative_to(ROOT).as_posix(), {}).get('mark') == mark(f)
    for pattern, want in SETS.items():
        files = sorted(art.glob(pattern)); assert files, pattern
        if '--check' in sys.argv:
            for f in files:
                x, sr = load(f); s = strike(x, sr)
                if abs(s - want) > 3.2 or db(np.abs(x).max()) > -1.4: bad.append(f'{f.name}: {s:.1f}, wanted {want}, peak {db(np.abs(x).max()):.1f}')
            continue
        if all(map(done, files)): continue
        raw = {f: load(f) for f in files}; was = {f: (strike(x, sr), db(np.abs(x).max())) for f, (x, sr) in raw.items()}; how = {f: [] for f in files}
        for f, (x, sr) in raw.items():
            if low(x, sr) > .4: raw[f] = (sosfiltfilt(butter(3, 65, 'high', fs=sr, output='sos'), x), sr); how[f].append('rumble under 65 Hz taken out')
            if 'wolf_snap' in f.name: raw[f] = (crop(x, sr), sr); how[f].append('silence before it cut')
        now = {f: strike(*raw[f]) for f in files}; top = np.median(sorted(now.values())[len(now) // 2:])
        strong = [f for f in files if now[f] > top - 11]; k = 0
        for f in files: # a landing that is hardly there (a take-off that lay among them): a strong one of the set, a little higher or lower
            if f in strong or '_jump_' not in f.name: continue
            of = strong[k % len(strong)]; up, down = ((50, 53), (53, 50), (25, 26), (26, 25))[k % 4]; k += 1
            raw[f] = (resample_poly(raw[of][0], up, down), raw[of][1]); now[f] = strike(*raw[f]); how[f].append(f'{was[f][0]:.0f} dB, hardly heard: {of.name} at {down / up:.2f} of its pitch in its place')
        mid = np.median(list(now.values()))
        for f in files:
            x, sr = raw[f]; aim = want + np.clip((now[f] - mid) * .35, -2, 2); y = x * 10 ** ((aim - now[f]) / 20)
            for _ in range(4): y = limit(edges(y, sr), sr); y = y * 10 ** (np.clip(aim - strike(y, sr), 0, 3) / 20)
            y = limit(y, sr); put(f, y, sr, was[f], '; '.join(how[f] + [f'{aim - now[f]:+.1f} dB']))
    if '--check' not in sys.argv:
        for pattern in ('land_*.wav', 'impact_*.wav', 'footstep_*.wav', 'chess/chess_put_*', 'chess/chess_clock_*', 'domino/domino_*', 'real/gen_st*', 'chess_*', 'domino_*', 'real/chess_*', 'real/domino_*'):
            for f in sorted(art.glob(pattern)):
                if f.suffix not in ('.wav', '.flac') or done(f): continue
                if sf.info(f).channels > 1: continue
                x, sr = load(f); was = strike(x, sr), db(np.abs(x).max()); a, b, how = .001, .012, 'its cut ends rounded'
                if f.stem.startswith('gen_start'): a, b, how = .001, .5, 'goes out over the half second in which the loop comes in'
                if f.stem.startswith('gen_stop'): a, b, how = .06, .012, 'comes in over 60 ms, not at full strength at once'
                if max(np.abs(x[:3]).max(), np.abs(x[-3:]).max()) < .004 and 'gen_' not in f.name: continue
                put(f, limit(edges(x, sr, a, b), sr), sr, was, how)
        import pyloudnorm   # the voices, by loudness as a whole (LUFS): most of Ali's lines lie at -18.7, and a few were lost under rain and wind
        for f in sorted((ROOT / 'Art/genesis/self').glob('*.flac')) + sorted((ROOT / 'Art/genesis/tale').glob('*.flac')):
            if f.name.startswith('knock') or done(f): continue
            x, sr = load(f); y = np.pad(x, (0, max(0, int(.41 * sr) - len(x)))); loud = pyloudnorm.Meter(sr).integrated_loudness(y)
            if -21.5 <= loud <= -15: continue
            aim = -21 if loud < -21.5 else -17; was = strike(x, sr), db(np.abs(x).max())
            put(f, limit(x * 10 ** ((aim - loud) / 20), sr), sr, was, f'a line at {loud:.1f} LUFS brought to {aim}')
        NOTE.write_text(json.dumps(dict(sorted(note.items())), indent=1) + '\n'); print(len(note), 'files in', NOTE.name)
    print('\n'.join(bad) or 'all in their places'); return bool(bad) and '--check' in sys.argv
if __name__ == '__main__': sys.exit(main())
