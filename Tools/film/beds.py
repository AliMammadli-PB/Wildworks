"""A quiet bed of sound for the films that have no picture yet: python Tools/film/beds.py <folder with the game's real sounds> <out>
Writes Sound_Light and Sound_End1 to End4 (.flac, 48 kHz). The words are played by the game over them, so they stay low. Times are those of kadrlar-0.9.1.md, C14 and C24 to C27."""
import subprocess, sys, numpy as np
from pathlib import Path
R = 48000; real, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); own = Path(__file__).resolve().parents[2] / 'Art/film/sound'; rng = np.random.default_rng(4)
def read(name, how=''):
    p = next(q for q in (real / f'{name}.flac', own / f'{name}.flac') if q.exists()); return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), *(['-af', how] if how else []), '-f', 'f32le', '-ac', '2', '-ar', str(R), '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, 2).copy()
def loop(x, n, seam=1.):   # made as long as needed, its end laid over its beginning
    k = min(int(seam * R), len(x) // 3); w = np.linspace(0, 1, k)[:, None]; y = x.copy()
    while len(y) < n: y = np.concatenate([y[:-k], y[-k:] * np.sqrt(1 - w) + x[:k] * np.sqrt(w), x[k:]])
    return y[:n]
class Bed:
    def __init__(s, sec): s.n = int(sec * R); s.a = np.zeros((s.n, 2), 'f4')
    def lay(s, x, db, a=0., b=None, fade=1.2):   # a bed between two seconds, brought to a level first
        i, j = int(a * R), min(s.n, int((b if b is not None else s.n / R) * R)); y = loop(x, j - i); y = y / (np.sqrt((y ** 2).mean()) + 1e-9) * 10 ** (db / 20); k = min(int(fade * R), (j - i) // 2); w = np.linspace(0, 1, k)[:, None] ** 1.5; y[:k] *= w; y[-k:] *= w[::-1]; s.a[i:j] += y; return s
    def put(s, x, db, at):   # one sound, by its peak
        i = int(at * R); y = x[:s.n - i] / (np.abs(x).max() + 1e-9) * 10 ** (db / 20); s.a[i:i + len(y)] += y; return s
    def save(s, name): p = np.abs(s.a).max(); y = s.a * min(1, .5 / p); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', '2', '-ar', str(R), '-i', '-', '-c:a', 'flac', '-sample_fmt', 's16', str(out / f'Sound_{name}.flac')], input=y.astype('f4').tobytes(), check=True); print(name, round(s.n / R, 1), 's, peak', round(20 * np.log10(np.abs(y).max()), 1), 'dB, mean', round(20 * np.log10(np.sqrt((y ** 2).mean())), 1), 'dB')
def drip(f): t = np.arange(int(.16 * R)) / R; y = np.sin(2 * np.pi * (f * t + 1500 * t ** 2)) * np.exp(-t * 46) + .25 * rng.normal(size=len(t)) * np.exp(-t * 420); return np.dstack([y, y * .8])[0].astype('f4')
def crackle(sec):
    n = int(sec * R); y = np.zeros(n)
    for _ in range(int(sec * 13)): i = rng.integers(0, n - 2000); k = rng.integers(120, 900); y[i:i + k] += rng.normal(size=k) * np.exp(-np.arange(k) / (k / 5)) * rng.gamma(1.2, .35)
    low = np.convolve(rng.normal(size=n), np.ones(180) / 180, 'same'); return np.dstack([y * .16 + low * .5, np.roll(y, 40) * .13 + low * .5])[0].astype('f4')
wind, surf, rocks, motor, hum = read('wind_winter', 'lowpass=f=1400'), read('sea_surf'), read('sea_rocks', 'lowpass=f=3500'), read('ship_engine', 'lowpass=f=900'), read('LoopDrone', 'lowpass=f=420'); radio = read('radio_shortwave', 'highpass=f=300,lowpass=f=3200'); knock = read('click_001', 'lowpass=f=1500'); cr = read('cricket_000')
Bed(31).lay(wind, -36).lay(surf, -40).lay(hum, -40, 5.5, 31, 3).save('Light')
Bed(34).lay(motor, -34, 0, 26, 1.6).lay(rocks, -39, 0, 26, 1.6).lay(radio, -44, 26.2, 31, .4).put(knock, -20, 29.4).save('End1')
Bed(36).lay(hum, -38, 0, 14.6).lay(wind, -44, 0, 14.6).lay(surf, -35, 13.8, 23).lay(motor, -36, 22, 29.4).lay(rocks, -39, 22, 29.4).lay(hum, -48, 29.2, 36, .8).save('End2')
b = Bed(35).lay(surf, -35, 0, 8).lay(wind, -45, 6, 29).lay(cr, -46, 6.5, 28.4, 2.).lay(read('forest_morning'), -36, 27.4, 35, 1.5)
[b.put(drip(f), -24, t) for t, f in ((13.86, 1250), (15.66, 1100), (17.56, 1290), (19.56, 1180), (21.46, 1240))]; b.save('End3')
Bed(37).lay(wind, -35, 0, 31.2).lay(surf, -44, 0, 16.4).lay(crackle(8), -36, 15.6, 22.6, .8).lay(radio, -41, 31, 36.4, .3).put(knock, -15, 32.1).put(knock, -15, 32.32).put(knock, -15, 33.07).put(knock, -11, 35.0).save('End4')
