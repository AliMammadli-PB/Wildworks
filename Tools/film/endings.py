"""The sound beds of the lamp scene and the four endings, without a word in them: Art/film/cut/Sound_<name>.flac, in time with the shots of
design/kino/kadrlar-0.9.1.md (C14, C24 to C27) and with GXShots in GenesisFilm.cpp. Everything is mixed from sounds the game has already (docs/ASSET_LICENSES.md); the drops,
the bird, the pen and the hiss are made here. Then Tools/film_import.py.   python3 Tools/film/endings.py [name ...]"""
import sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy import signal as sg
ROOT = Path(__file__).resolve().parents[2]; ART, OUT, R = ROOT / 'Art', ROOT / 'Art/film/cut', 48000
rnd = np.random.default_rng(11)

def load(path, band=None):
    a, r = sf.read(str(ART / path), dtype='float32', always_2d=True); a = a.mean(1)
    if r != R: a = sg.resample_poly(a, R, r).astype('f')
    if band: a = sg.sosfilt(sg.butter(4 if band[0] and band[1] else 2, [b for b in band if b] if band[0] and band[1] else band[0] or band[1], 'band' if band[0] and band[1] else 'high' if band[0] else 'low', fs=R, output='sos'), a).astype('f')
    return a
def even(a, db): return a * 10 ** (db / 20) / max(np.sqrt((a ** 2).mean()), 1e-6)   # its mean loudness, dB under full
def peak(a, db): return a * 10 ** (db / 20) / max(np.abs(a).max(), 1e-6)
def loop(a, n, cross=.8):   # as long as wanted, its end laid over its beginning
    c = min(int(cross * R), len(a) // 3); w = np.sin(np.linspace(0, np.pi / 2, c)) ** 2; body = a[:-c].copy(); body[:c] = a[:c] * w + a[-c:] * (1 - w); return np.tile(body, n // len(body) + 1)[:n]

class Bed:
    def __init__(s, long): s.x = np.zeros((int(long * R), 2), 'f')
    def lay(s, a, t0, t1, fade=.7, wide=.0):   # a bed from t0 to t1; wide: the other ear hears it a little later
        i, j = int(t0 * R), min(int(t1 * R), len(s.x)); n = j - i; a = loop(a, n); f = max(1, int(fade * R)); w = np.minimum(1, np.minimum(np.arange(n) / f, np.arange(n)[::-1] / f)); w = np.sin(w * np.pi / 2) ** 2
        s.x[i:j, 0] += a * w; s.x[i:j, 1] += np.roll(a, int(wide * R)) * w
    def put(s, a, t, pan=0.):
        i = int(t * R); a = a[:len(s.x) - i]; s.x[i:i + len(a), 0] += a * np.sqrt((1 - pan) / 2) * 1.2; s.x[i:i + len(a), 1] += a * np.sqrt((1 + pan) / 2) * 1.2
    def save(s, name):
        n = int(.5 * R); s.x[:n] *= np.linspace(0, 1, n)[:, None]; s.x[-n:] *= np.linspace(1, 0, n)[:, None]; top = np.abs(s.x).max(); s.x *= min(1, .7 / max(top, 1e-6))
        OUT.mkdir(parents=True, exist_ok=True); sf.write(str(OUT / f'Sound_{name}.flac'), s.x, R, subtype='PCM_16'); print(f'{name}: {len(s.x) / R:.0f} s, peak {20 * np.log10(np.abs(s.x).max()):.1f} dB, mean {20 * np.log10(np.sqrt((s.x ** 2).mean())):.1f} dB')

def drop(high=1.):
    t = np.arange(int(.22 * R)) / R; f = 900 * high * (1 + .9 * np.exp(-t * 60) + .35 * t / .22); a = np.sin(2 * np.pi * np.cumsum(f) / R) * np.exp(-t * 26) * np.minimum(1, t * 900); return a.astype('f')
def bird(long=(.13, .13, .62), rest=(.16, .24)):   # two short, one long: the knock, as a bird has it
    out = []
    for k, d in enumerate(long):
        t = np.arange(int(d * R)) / R; f = (2350 if k < 2 else 2080) * (1 + (.05 if k < 2 else -.09) * t / d + .004 * np.sin(2 * np.pi * 27 * t)); a = np.sin(2 * np.pi * np.cumsum(f) / R); a += .12 * np.sin(4 * np.pi * np.cumsum(f) / R)
        out += [a * np.sin(np.pi * np.minimum(1, t / d)) ** .6]
        if k < 2: out += [np.zeros(int(rest[k] * R))]
    a = np.concatenate(out + [np.zeros(R)]); far = np.zeros_like(a)
    for d, g in ((.0, 1), (.09, .3), (.17, .2), (.29, .12), (.43, .07)): n = int(d * R); far[n:] += a[:len(a) - n] * g   # among trees
    return far.astype('f')
def pen(t):   # strokes of a pen on paper
    n = int(t * R); a = sg.sosfilt(sg.butter(2, [1800, 7000], 'band', fs=R, output='sos'), rnd.standard_normal(n)); w = np.zeros(n); i = 0
    while i < n:
        d = int(rnd.uniform(.06, .24) * R); u = np.linspace(0, np.pi, d); w[i:i + d] = (np.sin(u) ** .7 * rnd.uniform(.5, 1))[:n - i]; i += d + int(rnd.choice((.02, .05, .28), p=(.6, .3, .1)) * R)
    return (a * w).astype('f')
def knocks(times, a): 
    x = np.zeros(int((max(times) + 1) * R), 'f')
    for t in times: i = int(t * R); x[i:i + len(a)] += a[:len(x) - i] * rnd.uniform(.85, 1)
    return x
def motor(a, turns):   # a running tone whose speed follows (second, speed)
    t, v = zip(*turns); n = int(t[-1] * R); speed = np.interp(np.arange(n) / R, t, v); at = np.cumsum(speed) % (len(a) - 1); i = at.astype(int); f = at - i; b = loop(a, len(a)); return ((b[i] * (1 - f) + b[np.minimum(i + 1, len(b) - 1)] * f) * np.minimum(1, speed * 1.6) ** 1.5).astype('f')

real = 'audio/real/'
def light():
    b = Bed(31); b.lay(even(load(real + 'wind_winter.flac', (None, 1400)), -35), 0, 31, wide=.011); b.lay(even(load(real + 'sea_surf.flac', (None, 2200)), -38), 9, 27, 1.5, .017)
    for t, h in ((1.1, 1), (2.35, 1.2), (27.6, 1), (28.5, 1.25), (29.7, .95)): b.put(peak(drop(h), -24), t, rnd.uniform(-.5, .5))
    b.put(peak(load('audio/impact_mining_002.wav', (None, 1500)), -15), 3.9); b.put(peak(load(real + 'tool_touch_000.flac'), -24), 4.1, .2)
    b.put(even(motor(load(real + 'LoopWindmill.flac', (None, 2500)), ((0, .15), (1.2, .5), (1.8, .32), (3.6, 1), (16, 1), (17.5, .7), (20.5, .06))), -30), 5.6); b.save('Light')
def end1():
    b = Bed(34); b.lay(even(load(real + 'sea_surf.flac', (None, 1800)), -36), 0, 26.4, 1.2, .015); b.lay(even(load(real + 'ship_engine.flac', (None, 900)), -31), 0, 26.4, .9, .003)
    b.lay(even(load(real + 'LoopServer.flac', (None, 320)), -43), 26, 34, .8); b.put(peak(load(real + 'tool_touch_001.flac', (900, None)), -22), 27.6, -.2); b.put(peak(load('audio/impact_wood_medium_001.wav'), -17), 30.3, .15); b.save('End1')
def end2():
    b = Bed(36); b.lay(even(load(real + 'LoopServer.flac', (None, 700)), -38), 0, 14.3, 1); b.lay(even(load(real + 'sea_surf.flac', (None, 1500)), -42), 0, 14.3, 1, .015); b.put(peak(load(real + 'tool_touch_002.flac'), -20), 1.5, .1); b.put(peak(pen(2.6), -27), 8.1, .1)
    b.lay(even(load(real + 'sea_surf.flac', (None, 4200)), -32), 13.8, 22.4, .8, .02); b.lay(even(load(real + 'sea_surf.flac', (None, 1800)), -36), 22, 29, .8, .015); b.lay(even(load(real + 'ship_engine.flac', (None, 800)), -33), 22, 29, 1.2, .003); b.lay(even(load(real + 'LoopServer.flac', (None, 300)), -45), 28.6, 36, .8); b.put(peak(pen(4.8), -24), 29.6, .1); b.save('End2')
def end3():
    b = Bed(35); b.lay(even(load(real + 'sea_surf.flac', (None, 3500)), -34), 0, 7.6, 1, .02); b.lay(even(load('genesis/Night.wav', (None, 5000)), -40), 5, 28.3, 1.5, .013)
    for k in range(7): b.put(peak(load(f'audio/nox/nox_leaves_walk_00{k % 6}.wav'), -23), 7.3 + .72 * k, .12 * (-1) ** k)
    b.put(peak(load(real + 'tree_creak_002.flac'), -34), 9.2, .5); b.put(peak(drop(.8), -22), 14.6, -.2); b.put(peak(bird(), -26), 20.6, .45); b.put(peak(load(real + 'tool_touch_003.flac'), -20), 23.5, .1); b.put(peak(bird(), -28), 26.1, -.5)
    b.lay(even(load('genesis/Birds.wav'), -33), 27.8, 35, .9, .013); b.lay(even(load(real + 'wind_winter.flac', (None, 700)), -42), 27.8, 35, .9, .011); b.save('End3')
def end4():
    b = Bed(37); wind = load(real + 'wind_winter.flac', (None, 1600)); b.lay(even(wind, -34), 0, 16.4, .9, .011); b.lay(even(load(real + 'LoopServer.flac', (None, 240)), -40), 0, 8, 1); b.lay(even(load(real + 'sea_surf.flac', (None, 1200)), -40), 7, 16.4, 1, .015)
    b.lay(even(load('genesis/camp/Fire.wav'), -33), 15.8, 22.4, .7, .009); b.put(peak(load(real + 'tool_touch_000.flac', (1500, None)), -21), 17.4, .1); b.put(peak(load(real + 'tool_touch_001.flac', (1500, None)), -23), 20.4, .15)
    b.lay(even(load(real + 'wind_winter.flac', (380, 520)), -37), 22, 31.2, 1, .004); b.lay(even(wind, -36), 22, 31.2, .8, .011); b.put(peak(load(real + 'tool_touch_002.flac'), -23), 26.4, .2)
    b.lay(even(sg.sosfilt(sg.butter(2, [500, 3400], 'band', fs=R, output='sos'), rnd.standard_normal(8 * R)).astype('f'), -40), 31, 36.6, .3); tap = load(real + 'tool_touch_003.flac', (600, 3000)); b.put(peak(knocks((0, .27, 1.05), tap), -22), 32); b.put(peak(load('audio/impact_wood_medium_003.wav'), -17), 34.9, .1); b.save('End4')
made = dict(Light=light, End1=end1, End2=end2, End3=end3, End4=end4)
if __name__ == '__main__':
    for k in sys.argv[1:] or made: made[k]()
