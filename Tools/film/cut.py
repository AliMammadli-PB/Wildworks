"""Cuts the opening film: the pictures of film.py to one file without words, and its sound in each language.
  python3 Tools/film/cut.py --voice <folder of voice.py> --out <folder> [--frames <folder with sNN/FFFF.png>] [--short] [--mbit 14]
Needs numpy, scipy, soundfile and ffmpeg. Writes FilmEN.wav, FilmAZ.wav, FilmTR.wav (Tools/film_import.py brings them in) and, with --frames, Opening.mp4
(to Content/Movies) and draft_EN.mp4, picture and sound together, to look at. A picture that is not there yet is filled with the last one before it.
The sound is made here from the recordings the game already has and from sums; a recording in Art/film/sound/<name>.flac (names: see REC) takes the place of what is made."""
import argparse, json, subprocess
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
P = argparse.ArgumentParser(); P.add_argument('--voice', type=Path, required=True); P.add_argument('--out', type=Path, required=True); P.add_argument('--frames', type=Path); P.add_argument('--short', action='store_true'); P.add_argument('--mbit', type=float, default=14); P.add_argument('--size', default='1920x1080'); A = P.parse_args()
ROOT = Path(__file__).resolve().parents[2]; R, FPS = 48000, 24
FULL = {1: 4, 2: 4, 3: 5, 4: 6, 5: 4, 6: 2.5, 7: 2, 8: 3.5, 9: 3.5, 10: 5, 11: 4, 12: 4.5, 13: 4, 14: 7, 15: 4, 16: 2, 17: 4, 18: 6}
SHORT = {1: 3, 3: 4, 4: 5, 5: 3, 7: 2, 8: 3, 10: 4, 13: 3, 14: 6, 15: 3, 18: 5}
INTO = {3: .5, 4: .73, 5: .3, 8: .16, 10: .9, 13: .2, 14: .5, 15: 1., 18: 1.}   # where in the full shot the short film's part of it begins
SHOTS = SHORT if A.short else FULL; into = lambda n: INTO.get(n, 0.) if A.short else 0.
BEGIN, t = {}, 0.
for n in SHOTS: BEGIN[n] = t; t += SHOTS[n]
LONG = t; N = int(LONG * R); rng = np.random.default_rng(5); T = np.arange(N) / R
at = lambda n, s=0.: BEGIN[n] + s - into(n)   # a moment of a full shot, on the film's clock
has = lambda *k: all(n in SHOTS for n in k)

# ---- small tools
band = lambda a, lo=None, hi=None, o=2: sosfilt(butter(o, [lo, hi] if lo and hi else (lo or hi), 'bandpass' if lo and hi else 'highpass' if lo else 'lowpass', fs=R, output='sos'), a, axis=0)
def noise(n, c=2): return rng.standard_normal((n, c))
def slow(n, hz, depth=1., c=1):   # something that wanders, round 1
    k = max(4, int(n / R * hz) + 4); x = np.linspace(0, k - 1.001, n); return np.stack([1 + depth * np.interp(x, np.arange(k), np.convolve(rng.standard_normal(k), [.25, .5, .25], 'same') * 1.6) for _ in range(c)], -1)
def curve(*pts):   # a level over the film: (second, value) ...
    x, y = zip(*pts); return np.interp(T, x, y)[:, None]
def norm(a, peak=1.): return a * peak / (np.abs(a).max() + 1e-9)
def room(a, long=.5, wet=.25, hi=4000):   # the air round a sound
    k = int(long * R); tail = band(noise(k), 120, hi) * np.exp(-6 * np.arange(k) / k)[:, None]; tail /= np.sqrt((tail ** 2).sum(0)); w = np.stack([fftconvolve(a[:, c], tail[:, c]) for c in (0, 1)], -1); w[:len(a)] += a / max(wet, 1e-6); return w * wet
def pan(a, p): a = np.atleast_2d(a.T).T if a.ndim == 1 else a; a = a.mean(1) if a.shape[1] > 1 else a[:, 0]; g = (p + 1) * np.pi / 4; return np.stack([a * np.cos(g), a * np.sin(g)], -1) * 1.2
def pitch(a, k): return resample_poly(a, 1000, int(1000 * k), axis=0)
def rec(path, k=1.):
    f = ROOT / path; a, r = sf.read(f, always_2d=True); a = resample_poly(a, R, r, axis=0) if r != R else a; a = np.repeat(a, 2, 1) if a.shape[1] == 1 else a[:, :2]; return norm(pitch(a, k) if k != 1 else a)
REC = 'engine_in engine_out engine_die rattle geese wings blow glass wind_door wind_high canopy_open cloth_flap harness rip clicks branches fall wood_morning radio'.split()
def real(name):   # a true recording, if there is one
    f = ROOT / f'Art/film/sound/{name}.flac'; return rec(f'Art/film/sound/{name}.flac') if f.exists() and f.stat().st_size > 1000 else None
def loop(a, n, fade=.4):   # as long as asked, its end laid over its beginning
    k = min(int(fade * R), len(a) // 3); up = np.sin(np.linspace(0, np.pi / 2, k))[:, None]; b = a[:-k].copy(); b[:k] = b[:k] * up + a[-k:] * up[::-1]; return np.tile(b, (n // len(b) + 1, 1))[:n]
mix = np.zeros((N, 2))
def put(a, t0, gain=1., p=None):
    a = pan(a, p) if p is not None else (np.repeat(a[:, None], 2, 1) if a.ndim == 1 else a); i = int(round(t0 * R)); s = max(0, -i); e = min(len(a), N - i)
    if e > s: mix[i + s:i + e] += a[s:e] * gain
def bed(a, level): mix[:] += a[:N] * level   # something that lasts, by its curve
def cut(n, m=None, up=.05, down=.05, v=1.):   # 1 from the beginning of shot n to the end of shot m
    a, b = BEGIN[n], BEGIN[m or n] + SHOTS[m or n]; return np.clip(np.minimum((T - a) / up + .5, (b - T) / down + .5), 0, 1)[:, None] * v
def shots(**v): return sum((cut(int(k[1:]), v=x) for k, x in v.items() if int(k[1:]) in SHOTS), np.zeros((N, 1)))

# ---- the engine: every other turn all six cylinders fire once; no two are quite alike
hit = at(7, .92); stop = at(8, .95)
rpm = np.interp(T, [0, hit, hit + .15, hit + .4, stop - .5, stop + .5, LONG], [2320, 2350, 2050, 1700, 900, 0, 0]) * (1 + .006 * (slow(N, 3)[:, 0] - 1) + .012 * (slow(N, .5)[:, 0] - 1))
if has(6): rpm *= 1 + .10 * np.interp(T, [at(6, 1.5), at(6, 2.4), hit, hit + .1], [0, 1, 1, 0])
turn = 2 * np.pi * np.cumsum(rpm / 120) / R; cough = np.where((T > hit) & (T < stop + .6), np.repeat(rng.random(N // 3000 + 1) > .42, 3000)[:N], 1.); cough = np.convolve(cough, np.ones(500) / 500, 'same')
tone = np.zeros(N)
for k in range(1, 73):
    f = 2320 / 120 * k; form = sum(g * np.exp(-((f - c) / w) ** 2) for c, w, g in ((110, 70, 1.), (260, 110, .55), (560, 200, .28), (1100, 300, .13))) + .02
    a = form * (1. if k % 6 == 0 else .55 if k % 4 == 0 else .12 + .10 * rng.random()); tone += a * np.sin(k * turn + rng.uniform(0, 6.28))
fire = (.5 + .5 * np.cos(6 * turn)) ** 3; alive = np.clip(rpm / 1800, 0, 1) * cough
out_ = real('engine_out'); in_ = real('engine_in')
own = norm(tone)[:, None] * .75 + norm(band(noise(N), 300, 5200)) * (.30 * fire)[:, None] + norm(band(noise(N), 60, 400)) * .15
outside = (loop(out_, N) if out_ is not None else own) * alive[:, None]; inside = (loop(in_, N) if in_ is not None else band(own, 45, 700, 3) * 1.5 + norm(band(noise(N), 90, 1500)) * .10) * alive[:, None]
bed(outside, shots(s3=.40, s7=.62)); bed(inside, shots(s2=.27, s4=.21, s5=.22, s6=.32, s8=.34)); bed(band(inside, None, 260, 3), np.clip((T - BEGIN[1] - SHOTS[1] + 1.1) / 1.1, 0, 1)[:, None] * (T < BEGIN[1] + SHOTS[1])[:, None] * .28)
rattle = real('rattle')
if rattle is None:
    rattle = np.zeros((9 * R, 2)); k = 0.
    while k < 8.8: m = int(.03 * R); x = np.arange(m) / R; ping = sum(np.sin(2 * np.pi * f * x + rng.uniform(0, 6)) for f in (1240, 2130, 3370, 5210)) * np.exp(-x * 160); i = int(k * R); rattle[i:i + m] += pan(ping, .5) * rng.uniform(.2, 1); k += rng.choice([.026, .026, .052, .11])
    rattle = norm(rattle)
bed(loop(rattle, N), shots(s2=.035, s4=.028, s5=.035, s6=.05, s8=.05))

# ---- the wind
def gale(lo, hi, hz, depth): return norm(band(noise(N), lo, hi) * np.clip(slow(N, hz, depth, 2), .15, 3))
rush, roar, high = gale(180, 2600, 2.5, .35), gale(40, 420, 4, .5), gale(700, 5200, 1.2, .5)
door = real('wind_door'); thin = real('wind_high'); door = loop(door, N) if door is not None else .7 * rush + .7 * roar; thin = loop(thin, N) if thin is not None else .8 * loop(rec('Art/audio/real/wind_winter.flac'), N) + .15 * high
bed(door, shots(s2=.03, s3=.16, s4=.035, s5=.03, s6=.05, s7=.22, s9=.0, s10=.52, s11=.70) + (cut(8) * np.clip((T - at(8)) / .5, .3, 1)[:, None] * .34 if has(8) else 0))
if has(9): bed(door, cut(9) * (.10 + .55 * np.exp(-((T - at(9, 1.9)) / .75) ** 2))[:, None]); bed(thin, cut(9, v=.15))
if has(12): bed(door, cut(12) * np.interp(T, [at(12), at(12, 4.4)], [.85, 1.25])[:, None]); bed(high, cut(12, v=.12)); put(norm(band(noise(int(.9 * R)), 500, 6000) * np.hanning(int(.9 * R))[:, None]), at(12, 3.5), .5)
bang = at(13, .38); bed(door, cut(13) * np.where(T < bang, .75, .06 + .3 * np.exp(-3.2 * np.maximum(0, T - bang)))[:, None])
bed(thin, shots(s13=.10, s14=.30) + (cut(15) * np.interp(T, [at(15), at(15, 4)], [.22, .34])[:, None]))
needles = norm(band(noise(N), 900, 7000) * np.clip(slow(N, 7, .8, 2), .05, 3)); bed(needles, cut(15) * np.interp(T, [at(15, 1.6), at(15, 4)], [0, .42])[:, None])

# ---- what happens
def thud(f, long, hardness=.5): n = int(long * R); x = np.arange(n) / R; return norm(np.sin(2 * np.pi * (f * x + f * .06 * (1 - np.exp(-x * 30)))) * np.exp(-x * 7 / long) + hardness * band(noise(n, 1), 200, 3000)[:, 0] * np.exp(-x * 60))
def metal(long=.7): n = int(long * R); x = np.arange(n) / R; return norm(sum(np.sin(2 * np.pi * f * x + rng.uniform(0, 6)) * np.exp(-x * d) / k for k, (f, d) in enumerate(((212, 9), (347, 12), (611, 16), (984, 22), (1730, 34), (2890, 50)), 1)))
g = real('geese')
def honk(f):
    n = int(rng.uniform(.16, .30) * R); x = np.arange(n) / n; f0 = f * np.where(x < .3, 1, 1.45) * (1 + .02 * np.sin(40 * x)); ph = 2 * np.pi * np.cumsum(f0) / R; s = sum(np.sin(k * ph + k) * np.exp(-((f * k - 1250) / 900) ** 2) for k in range(1, 12)); return norm(s * np.sin(np.pi * x) ** .5 * (1 + .3 * band(rng.standard_normal((n, 1)), None, 60)[:, 0]))
if g is not None: g = g[:int(4.6 * R)]; put(g * np.minimum(1, np.linspace(0, 6, len(g)))[:, None], hit - (3.0 if has(6) else 1.0), .6)
else:
    for k in range(26 if has(6) else 9): s = rng.uniform(.0, 2.6 if has(6) else .9); put(room(pan(honk(rng.uniform(330, 470)), rng.uniform(-.8, .8)), .35, .3), hit + .25 - s, .30 / (1 + 1.6 * s))
wings = norm(band(noise(int(1.3 * R)), 150, 2400) * (np.abs(np.sin(np.arange(int(1.3 * R)) / R * np.pi * 9)) ** 2 * np.hanning(int(1.3 * R)))[:, None]); put(real('wings')[:int(1.3 * R)] if real('wings') is not None else wings, hit - .55, .42)
for d, v, p in ((0, 1., 0), (.13, .8, .5), (.27, .95, -.3)):
    b = real('blow'); put(room(pan(b[:, 0] if b is not None else thud(62, .5, .9), p), .3, .2), hit + d, .75 * v); put(pan(metal(), p), hit + d, .20 * v)
glass = real('glass')
if glass is None:
    glass = np.zeros((int(.9 * R), 2))
    for _ in range(70): m = int(.02 * R); x = np.arange(m) / R; i = int(min(.85, rng.exponential(.13)) * R); glass[i:i + m] += pan(np.sin(2 * np.pi * rng.uniform(2500, 9000) * x) * np.exp(-x * rng.uniform(150, 500)), rng.uniform(-1, 1)) * rng.uniform(.1, 1)
    glass = norm(glass)
put(room(glass, .25, .2, 9000), hit + .28, .42)
die = real('engine_die')
if die is not None: put(die, at(8), .5)
for k in range(5): put(pan(metal(.35), -.1), at(8, .15 + .22 * k + .03 * k * k), .16 / (1 + .5 * k))   # the propeller comes to a stand
beep = np.zeros(int(3.3 * R)); x = np.arange(len(beep)) / R; beep = np.tanh(3 * np.sin(2 * np.pi * 1180 * x)) * ((x * 2.6 % 1) < .5); put(room(pan(band(beep[:, None], 500, 3500)[:, 0], .3), .15, .3), at(8, .9), .050 if has(8) else 0)
if has(5):   # card, thread, stitches
    put(norm(band(noise(int(.5 * R)), 900, 7000) * np.hanning(int(.5 * R))[:, None]), at(5, .15), .05); r_ = real('rip')
    if r_ is None:
        r_ = np.zeros((int(1. * R), 2)); k = 0.
        while k < .95: m = int(.006 * R); i = int(k * R); r_[i:i + m] += band(noise(m), 800, 9000) * np.linspace(1, 0, m)[:, None] * rng.uniform(.4, 1); k += .012 + .05 * (1 - k)
        r_ = norm(r_)
    put(r_[:int(1.1 * R)], at(5, 2.5), .16)
flap = real('cloth_flap')
if flap is None:
    flap = np.zeros((12 * R, 2)); k = 0.
    while k < 11.7: m = int(rng.uniform(.05, .12) * R); i = int(k * R); flap[i:i + m] += pan(band(noise(m, 1), 160, 2600)[:, 0] * np.exp(-np.arange(m) / m * 5) * np.minimum(1, np.arange(m) / 60), rng.uniform(-.5, .5)) * rng.uniform(.3, 1); k += rng.uniform(.07, .19)
    flap = norm(flap)
flap = loop(flap, N); boom = real('canopy_open')
if boom is None: boom = np.zeros((int(1.4 * R), 2)); b = thud(48, 1.1, 1.); boom[:len(b)] += b[:, None]; m = int(.35 * R); boom[:m] += band(noise(m), 120, 5000) * np.exp(-np.arange(m) / R * 16)[:, None] * .5; boom = norm(boom)
if has(10): put(room(band(boom, 90, 2400), .8, .35), at(10, 4.0), .34); put(norm(band(noise(int(.7 * R)), 200, 3000) * np.hanning(int(.7 * R))[:, None]), at(10, 3.1), .28)   # he is gone; a crack of cloth, far behind
put(boom, bang, .95); bed(flap, cut(13) * np.where(T > bang, .26, 0)[:, None]); bed(flap, shots(s14=.10, s15=.16))
h = real('harness')
for k in range(9):
    s = (.75, 1.35, 2.1, 2.9, 3.6)[k] if k < 5 else rng.uniform(0, SHOTS[14] - 1); put(pitch(rec(f'Art/audio/creak_00{k % 3}.wav'), rng.uniform(1.15, 1.5)) if h is None else h[int(rng.uniform(0, max(1, len(h) - R))):][:int(.8 * R)], at(13, s) if k < 5 else BEGIN[14] + s, .11 if k < 5 else .06, rng.uniform(-.4, .4))
put(norm(np.concatenate([norm(band(noise(int(.012 * R)), 800, 9000)) * rng.uniform(.4, 1) * (1 if k % 3 else 0) for k in range(70)])), at(13, 2.6), .16)   # the tear grows by a hand
if has(12):
    for s in (1.85, 3.45): m = int(.05 * R); x = np.arange(m) / R; put(pan(sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 130) for f in (1900, 3100, 4700)), .2), at(12, s), .16); put(pan(sum(np.sin(2 * np.pi * f * x) * np.exp(-x * 170) for f in (1500, 2600)), .2), at(12, s + .07), .12)
    k = at(12, .2)
    while k < at(12, 4.4): put(band(thud(52, .16, 0)[:, None], None, 160)[:, 0], k, .34); put(band(thud(46, .14, 0)[:, None], None, 160)[:, 0], k + .15, .22); k += .44
def breath(long, inward): n = int(long * R); x = np.arange(n) / n; return norm(band(noise(n, 1), 500 if inward else 300, 3800 if inward else 2400)[:, 0] * (x ** .6 * (1 - x) ** (.5 if inward else 1.3)))
for n, s, l, i, v in ((11, .5, 1.1, 1, .15), (11, 1.9, .9, 0, .13), (11, 2.7, .35, 1, .18), (12, .6, .5, 1, .10), (12, 2.3, .5, 0, .12), (12, 2.9, .4, 1, .12), (13, 1.4, .7, 0, .13), (13, 2.3, .6, 1, .10), (15, .5, .5, 1, .09), (15, 1.2, .5, 0, .09), (15, 2.4, .35, 1, .12), (17, 1.9, .5, 1, .12), (17, 2.6, .8, 0, .11), (18, .4, .9, 0, .08), (18, 1.6, .9, 1, .06), (18, 4.6, .7, 0, .06)):
    if n in SHOTS and 0 <= s - into(n) < SHOTS[n]: put(breath(l, i), at(n, s), v)
if has(16):
    put(rec('Art/audio/real/chop_rush_001.flac', 1.25)[:int(2.1 * R)], at(16, -.15), .55)
    for k in range(15): put(rec(f"Art/audio/real/chop_{'branch' if k % 3 else 'crack'}_00{k % 4}.flac", rng.uniform(.8, 1.35)), at(16, rng.uniform(0, 1.15)), rng.uniform(.2, .55), rng.uniform(-.9, .9))
    put(boom, at(16, 1.13), .35); put(rec('Art/audio/real/hurt_004.flac'), at(16, 1.2), .42)
elif has(15): put(rec('Art/audio/real/chop_rush_001.flac', 1.1), at(15, 2.7), .5); put(rec('Art/audio/real/chop_crack_001.flac'), at(15, 3.85), .6)
if has(17): put(rec('Art/audio/real/chop_thud_003.flac', .9), at(17, .82), .85); put(rec('Art/audio/real/hurt_005.flac'), at(17, .9), .40); put(rec('Art/audio/real/chop_thud_004.flac', 1.7), at(17, 1.75), .16)
floor = real('wood_morning'); birds = loop(floor, N) if floor is not None else .9 * loop(rec('Art/genesis/Birds.wav'), N) + .12 * loop(rec('Art/genesis/Leaves.wav'), N)
if has(17): bed(birds, cut(17) * np.interp(T, [at(17, .9), at(17, 3)], [0, .30])[:, None])
bed(birds, cut(18, v=.30))

# ---- the receiver
def crackle(n, dense): a = np.zeros(n); i = rng.integers(0, n, int(n / R * dense)); a[i] = rng.standard_normal(len(i)) * rng.random(len(i)) ** 3 * 6; return a
def hiss(long): n = int(long * R); a = real('radio'); return loop(a, n)[:, 0] if a is not None else norm(band((rng.standard_normal(n) * slow(n, 5, .25)[:, 0] + crackle(n, 60))[:, None], 380, 3400, 3)[:, 0])
def click(): m = int(.02 * R); return norm(band(noise(m, 1), 900, 6000)[:, 0] * np.exp(-np.arange(m) / R * 400))
a = hiss(SHOTS[1] + 1.6); w = np.arange(len(a)) / R; a = a * np.interp(w, [0, .25, SHOTS[1] + .9, SHOTS[1] + 1.6], [0, 1, .7, 0]); a += .20 * np.sin(2 * np.pi * np.cumsum(900 + 700 * np.exp(-w * 9)) / R) * np.exp(-w * 7); put(a, 0, .13); put(click(), .22, .35); put(click(), at(2, 1.9) if has(2) else BEGIN[3], .15)
s = at(18, 1.45); a = hiss(4.6); w = np.arange(len(a)) / R; put(pan(a * np.interp(w, [0, .1, 3.7, 3.85, 4.6], [0, 1, .8, .25, .15]), .45), s, .11)

# ---- one low note, from the three parachutes to the moment before the voice
s, e = BEGIN[14] + .3, at(18, 1.5); n = int((e - s) * R); x = np.arange(n) / R; note = np.zeros((n, 2))
for f, v in ((55., 1.), (82.4, .55), (110., .5), (164.8, .22), (220., .16), (329.6, .07)):
    for d in (-.35, 0., .41): note += v * np.stack([np.sin(2 * np.pi * (f + d * f / 110) * x + rng.uniform(0, 6)), np.sin(2 * np.pi * (f + d * f / 110) * x + rng.uniform(0, 6))], -1)
put(room(norm(note) * (np.clip(x / 3.5, 0, 1) ** 1.5 * np.clip((x[-1] - x) / 1.4, 0, 1) * (.85 + .15 * np.sin(x * .9)))[:, None], 1.6, .35, 1500), s, .20)

# ---- the words over it, the rest a little lower while somebody speaks
lines = json.loads((A.voice / 'lines.json').read_text()); A.out.mkdir(parents=True, exist_ok=True); LEVEL = {1: .50, 6: .62, 7: .62, 8: .46}
for lang, rows in lines.items():
    say, duck = np.zeros((N, 2)), np.ones(N)
    for n, full, short, long in rows:
        a, r = sf.read(A.voice / f'line{n}{lang}.flac'); a = resample_poly(a, R, r); i = int((short if A.short else full) * R); e = min(N, i + len(a)); say[i:e] += pan(a, .4 if n == 8 else 0.)[:e - i] * LEVEL.get(n, .55) / 1.2 * 1.3; duck[max(0, i - R // 8):min(N, e + R // 5)] = .56 if n in (6, 7) else .66
    k = np.hanning(R // 6); duck = fftconvolve(duck - 1, k / k.sum(), 'same') + 1; a = mix * duck[:, None] + say; a = np.tanh(a * 1.05) * .92; a[-R // 50:] *= np.linspace(1, 0, R // 50)[:, None]; sf.write(A.out / f'Film{lang}.wav', a, R, subtype='PCM_16')
    level = lambda b: 20 * np.log10(np.sqrt((band(b, 300, 3400) ** 2).mean()) + 1e-9); clear = []
    for n, full, short, long in rows: i = int((short if A.short else full) * R); clear.append(f'{n}: {level(say[i:i + int(long * R)]) - level((mix * duck[:, None])[i:i + int(long * R)]):.0f}')
    print(lang, f'{LONG:.2f} s, loudest {np.abs(a).max():.2f}; each line over the rest, dB:', ', '.join(clear), flush=True)

# ---- the picture
if A.frames:
    listing, last, missing = [], None, 0
    for n in SHOTS:
        for k in range(round(SHOTS[n] * FPS)):
            f = A.frames / f's{n:02d}' / f'{k + 1 + round(into(n) * FPS):04d}.png'
            if n == 1: f = None
            elif f.exists(): last = f
            else: missing += 1; have = sorted((A.frames / f's{n:02d}').glob('*.png')); f = last if last and last.parent.name == f's{n:02d}' else have[0] if have else None; last = f or last
            listing.append(f)
    from PIL import Image
    W, H = map(int, A.size.split('x')); black = Image.new('RGB', (W, H)); print(len(listing), 'pictures,', missing, 'of them not there yet', flush=True)
    enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', A.size, '-r', str(FPS), '-i', '-', '-vf', 'noise=alls=3:allf=t,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow' if not missing else 'veryfast', '-profile:v', 'high', '-b:v', f'{A.mbit}M', '-maxrate', f'{A.mbit * 1.5}M', '-bufsize', f'{A.mbit * 2}M', '-g', '24', '-bf', '2', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', str(A.out / 'Opening.mp4')], stdin=subprocess.PIPE)
    was, data = 0, None
    for f in listing:
        if f != was: im = Image.open(f).convert('RGB') if f else black; data = (im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)).tobytes(); was = f
        enc.stdin.write(data)
    enc.stdin.close(); assert enc.wait() == 0
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(A.out / 'Opening.mp4'), '-i', str(A.out / 'FilmEN.wav'), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', str(A.out / 'draft_EN.mp4')], check=True)
    print('cut', round((A.out / 'Opening.mp4').stat().st_size / 1e6, 1), 'MB')
