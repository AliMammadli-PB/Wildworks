"""What is heard at the chess table: the motors in the robot's arms, a weighted piece set down on wood, the button of the clock.
  python Tools/chess_audio.py        writes Art/audio/real/chess_servo_000..3, chess_put_000..3, chess_clock_000..1 (.flac); Tools/real_import.py brings them in
Everything is made here from sines and noise: no recording, nothing from outside."""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt
OUT = Path(__file__).resolve().parents[1] / 'Art/audio/real'; R = 48000
def band(x, lo, hi): return sosfilt(butter(2, (lo, hi), 'band', fs=R, output='sos'), x)
def ease(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def knock(modes, long, r, hit=.0012): # a body that is struck: a few tones that die away, and the short noise of the touch
    t = np.arange(int(long * R)) / R; x = sum(a * np.sin(2 * np.pi * f * r.uniform(.97, 1.03) * t + r.uniform(0, 6)) * np.exp(-t / d) for f, a, d in modes)
    n = r.standard_normal(len(t)) * np.exp(-t / hit); return x * (1 - np.exp(-t / .0004)) + band(n, 500, 9000) * .8
def servo(seed): # a small geared motor: it runs up, turns evenly and runs down; its teeth are the whine, its brushes the hiss
    r = np.random.default_rng(seed); long = r.uniform(.95, 1.25); t = np.arange(int(long * R)) / R; v = ease(t / .20) * (1 - ease((t - long + .32) / .30)); f = 34 + v * r.uniform(150, 185) * (1 + .012 * np.sin(2 * np.pi * r.uniform(5, 8) * t)); a = 2 * np.pi * np.cumsum(f) / R
    whine = sum(k * np.sin(m * a + r.uniform(0, 6)) for m, k in ((1, .30), (2, .55), (3, .22), (5, .16), (7.02, .30), (14.04, .10), (21.1, .035)))
    teeth = band(r.standard_normal(len(t)), 1400, 6500) * (.55 + .45 * np.sin(7.02 * a)); x = (whine * .55 + teeth * .42) * v ** 1.3; x = band(x, 90, 7000)
    for at, k in ((.015, .5), (long - .10, .8)): i = int(at * R); q = knock(((410, .5, .012), (1130, .4, .008), (2350, .2, .004)), .06, r) * k * .5; x[i:i + len(q)] += q[:len(x) - i]   # the brake lets go, and takes hold
    return x
def put(seed): # turned wood with lead in its foot and felt under it, on a board of an inch
    r = np.random.default_rng(seed); x = knock(((196, .9, .035), (415, .8, .026), (930, .55, .014), (1710, .30, .008), (2900, .12, .004)), .30, r); q = knock(((420, .5, .02), (960, .4, .010)), .2, r) * .22; i = int(r.uniform(.028, .045) * R); x[i:i + len(q)] += q[:len(x) - i]; return x
def clock(seed): # the beam goes over: a spring, a stop of brass, a wooden case under it
    r = np.random.default_rng(seed); x = np.zeros(int(.34 * R))
    for at, k, m in ((0, .5, ((1850, .5, .010), (3400, .3, .006))), (.034, 1., ((330, .8, .030), (760, .6, .018), (2100, .5, .012), (4300, .2, .006)))): q = knock(m, .28, r) * k; i = int(at * R); x[i:i + len(q)] += q[:len(x) - i]
    return x
if __name__ == '__main__':
    for name, make, n, peak in (('servo', servo, 4, .50), ('put', put, 4, .80), ('clock', clock, 2, .70)):
        for i in range(n):
            x = make(100 * n + i); k = int(.012 * R); x = np.tanh(x / np.abs(x).max() * 1.2); x[-k:] *= np.linspace(1, 0, k); x *= peak / np.abs(x).max(); sf.write(OUT / f'chess_{name}_{i:03d}.flac', x, R, subtype='PCM_16'); print(f'chess_{name}_{i:03d}: {len(x) / R:.2f} s, loudness {20 * np.log10(np.sqrt((x ** 2).mean())):.1f} dB')
