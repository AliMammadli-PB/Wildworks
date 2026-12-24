"""Cuts the opening film: the pictures of film.py to one file without words, and its sound in each language.
  python3 Tools/film/cut.py [--voice <folder of voice.py>] --out <folder> [--frames <folder with sNN/FFFF.png>] [--short] [--mbit 14]
Without --voice nobody speaks and the words are only read (GenesisFilm.cpp). Needs numpy, scipy, soundfile and ffmpeg. Writes FilmEN.wav, FilmAZ.wav, FilmTR.wav (Tools/film_import.py brings them in) and, with --frames, Opening.mp4
(to Content/Movies) and draft_EN.mp4, picture and sound together, to look at. A picture that is not there yet is filled with the last one before it.
The sound is put together from the recordings in Art/film/sound (Tools/film_audio.py), some the game already has, and a few sums."""
import argparse, json, subprocess
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
P = argparse.ArgumentParser(); P.add_argument('--voice', type=Path); P.add_argument('--out', type=Path, required=True); P.add_argument('--frames', type=Path); P.add_argument('--short', action='store_true'); P.add_argument('--edit', type=Path, help='a cut of its own: intro.json, with the shots of the prologue and the seconds of the words; --voice is then the folder with D020_AZ.flac'); P.add_argument('--mbit', type=float, default=14); P.add_argument('--size', default='1920x1080'); A = P.parse_args()
ROOT = Path(__file__).resolve().parents[2]; R, FPS = 48000, 24
FULL = {1: 4, 2: 4, 3: 5, 4: 6, 5: 4, 6: 2.5, 7: 2, 8: 3.5, 9: 3.5, 10: 5.5, 11: 4, 12: 4.5, 13: 4, 14: 7, 15: 4, 16: 2, 17: 4, 18: 6}
SHORT = {1: 3, 3: 4, 4: 6, 5: 4, 7: 2, 8: 3, 10: 5, 11: 1.5, 13: 3, 14: 6, 15: 3, 18: 5}
WHEN = {1: (1, .35), 2: (3, 3.6), 3: (4, 4.4), 4: (5, .1), 5: (5, 2.75), 6: (8, 1.1), 7: (10, .5), 8: (18, 1.7)}   # each line: the shot it begins in, and when
INTO = {3: .5, 8: .16, 10: .5, 11: 1.9, 13: .2, 14: .5, 15: 1., 18: 1.}   # where in the full shot the short film's part of it begins
SHOTS = SHORT if A.short else FULL; into = lambda n: INTO.get(n, 0.) if A.short or A.edit else 0.
if A.edit: EDIT = json.loads(A.edit.read_text())
class Gone(dict):   # a shot that is not in this cut: it lasts no time and lies far before the film
    def __init__(s, d, none): super().__init__(d); s.none = none
    def __missing__(s, k): return s.none
if A.edit: own = lambda n: 11 if n == 788 else n - 500 if 500 < n < 600 else n; SHOTS = Gone({own(s['shot']): s['seconds'] for s in EDIT['shots']}, 0.); INTO = {own(s['shot']): s.get('from', 0.) for s in EDIT['shots']}   # a shot by night sounds like the one by day
BEGIN, t = Gone({}, -9999.) if A.edit else {}, 0.
for n in SHOTS: BEGIN[n] = t; t += SHOTS[n]
LONG = t; N = int(LONG * R); rng = np.random.default_rng(5); T = np.arange(N) / R
at = lambda n, s=0.: BEGIN[n] + s - into(n)   # a moment of a full shot, on the film's clock
has = lambda *k: all(n in SHOTS for n in k)

starts = {n: max(0., at(*w)) for n, w in WHEN.items() if w[0] in SHOTS}; A.edit or print('the lines begin at', {n: round(s, 2) for n, s in starts.items()})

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
def true(name, k=1., part=None):   # one of the film's own recordings, all of one loudness; k: pitch; part: seconds
    a, r = sf.read(ROOT / f'Art/film/sound/{name}.flac', always_2d=True); a = a[int(part[0] * r):int(part[1] * r)] if part else a; a = np.repeat(a, 2, 1) if a.shape[1] == 1 else a; a = pitch(a, k) if k != 1 else a; return a * .1 / np.sqrt((a ** 2).mean())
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

# ---- the engine. The recordings are of three aeroplanes: they are brought to one pitch, about 117 explosions a second
hit = at(7, .92); rate = np.ones(N) * (1 + .010 * (slow(N, .5)[:, 0] - 1))
if has(6): rate *= 1 + .09 * np.interp(T, [at(6, 1.5), at(6, 2.4), hit], [0, 1, 1])   # full power, too late
def running(a):   # a loop, played as fast as the engine turns
    k = int(.4 * R); up = np.sin(np.linspace(0, np.pi / 2, k))[:, None]; b = a[:-k].copy(); b[:k] = b[:k] * up + a[-k:] * up[::-1]; i = np.cumsum(rate) % (len(b) - 2); j = i.astype(int); f = (i - j)[:, None]; return b[j] * (1 - f) + b[j + 1] * f
alive = np.clip((hit + .03 - T) / .06, 0, 1)[:, None]; inside = running(true('plane_cabin')) * alive; outside = running(true('plane_outside', 1.12)) * alive
bed(outside, shots(s3=1.25, s7=2.1)); bed(inside, shots(s2=.95 if not A.edit else .60, s4=.72, s5=.75, s6=1.15, s19=.66, s21=.72, s122=.66)); 1 in SHOTS and bed(band(inside, None, 260, 3), (np.clip((T - BEGIN[1] - SHOTS[1] + 1.1) / 1.1, 0, 1)[:, None] * (T < BEGIN[1] + SHOTS[1])[:, None] * .9) if 1 in SHOTS else 0)
dying = true('engine_cough_001', 1.15, (4.5, 7.1)); k = int((BEGIN[8] - hit) * R); put(dying[:k], hit, 2.); len(dying) > k and put(band(dying[k:], None, 900), BEGIN[8], 1.5)   # it catches twice more and is gone, heard from outside and then from within
rattle = loop(true('cabin_rattle_000'), N); bed(rattle, shots(s2=.10, s4=.08, s5=.10, s6=.16, s8=.22)); bed(loop(true('cabin_rattle_001'), N), shots(s8=.35, s10=.22, s11=.18))

# ---- the wind
def gale(lo, hi, hz, depth): return norm(band(noise(N), lo, hi) * np.clip(slow(N, hz, depth, 2), .15, 3))
rush, roar, high = gale(180, 2600, 2.5, .35), gale(40, 420, 4, .5), gale(700, 5200, 1.2, .5)
door = loop(true('wind_door'), N) * 2.6 + .30 * roar; thin = loop(true('wind_canopy'), N) * 1.6 + .25 * loop(rec('Art/audio/real/wind_winter.flac'), N)
bed(door, shots(s2=.03, s3=.16, s4=.035, s5=.03, s6=.05, s7=.22, s9=.0, s10=.33, s11=.55) + (cut(8) * np.clip((T - at(8)) / .5, .3, 1)[:, None] * .34 if has(8) else 0))
if has(9): bed(door, cut(9) * (.10 + .55 * np.exp(-((T - at(9, 1.9)) / .75) ** 2))[:, None]); bed(thin, cut(9, v=.15))
if has(12): bed(door, cut(12) * np.interp(T, [at(12), at(12, 4.4)], [.62, .95])[:, None]); bed(high, cut(12, v=.12)); put(norm(band(noise(int(.9 * R)), 500, 6000) * np.hanning(int(.9 * R))[:, None]), at(12, 3.5), .5)
bang = at(13, .38); bed(door, cut(13) * np.where(T < bang, .75, .06 + .3 * np.exp(-3.2 * np.maximum(0, T - bang)))[:, None])
bed(thin, shots(s13=.10, s14=.30, s22=.24) + (cut(15) * np.interp(T, [at(15), at(15, 4)], [.22, .34])[:, None]))
needles = norm(band(noise(N), 900, 7000) * np.clip(slow(N, 7, .8, 2), .05, 3)); bed(needles, cut(15) * np.interp(T, [at(15, 1.6), at(15, 4)], [0, .42])[:, None])

# ---- what happens
def thud(f, long, hardness=.5): n = int(long * R); x = np.arange(n) / R; return norm(np.sin(2 * np.pi * (f * x + f * .06 * (1 - np.exp(-x * 30)))) * np.exp(-x * 7 / long) + hardness * band(noise(n, 1), 200, 3000)[:, 0] * np.exp(-x * 60))
def metal(long=.7): n = int(long * R); x = np.arange(n) / R; return norm(sum(np.sin(2 * np.pi * f * x + rng.uniform(0, 6)) * np.exp(-x * d) / k for k, (f, d) in enumerate(((212, 9), (347, 12), (611, 16), (984, 22), (1730, 34), (2890, 50)), 1)))
near = true('geese_near', part=(0, 5.6)); s = 3.1 if has(6) else 1.1; near = near[-int((s + .5) * R):]; put(near * np.linspace(.10, 1.5, len(near))[:, None] ** 1.4, hit - s)
if has(6): put(true('geese_flock', part=(8, 11.4)) * np.linspace(.1, .8, int(3.4 * R))[:, None], hit - 3.)
put(true('wing_beats_001', 1.1, (0, 1.3)), hit - .75, 1.6); put(true('wing_beats_000', .9, (0, 1.2)), hit - .3, 1.2)
for k, (d, v, p) in enumerate(((0, 1., 0), (.13, .8, .5), (.27, .95, -.3))): put(room(pan(thud(62, .5, .5), p), .3, .2), hit + d, .60 * v); put(pan(true(f'metal_blow_00{k}', .85), p), hit + d - .07, 2.6 * v)
put(true('glass_crack_002'), hit + .22, 1.6); put(true('glass_crack_000', .8), hit + .34, 1.2)
for k in range(5): put(pan(metal(.35), -.1), at(7, 1.35 + .22 * k + .03 * k * k) if SHOTS[7] > 3.5 else at(8, .15 + .22 * k + .03 * k * k), .16 / (1 + .5 * k))   # the propeller comes to a stand
beep = np.zeros(int(3.3 * R)); x = np.arange(len(beep)) / R; beep = np.tanh(3 * np.sin(2 * np.pi * 1180 * x)) * ((x * 2.6 % 1) < .5); put(room(pan(band(beep[:, None], 500, 3500)[:, 0], .3), .15, .3), at(8, .9), .050 if has(8) else 0)
if has(5):   # card, thread, stitches
    put(norm(band(noise(int(.5 * R)), 900, 7000) * np.hanning(int(.5 * R))[:, None]), at(5, .15), .05)
    for k, s in enumerate((2.5, 2.72, 2.95, 3.12, 3.3)): put(true(f'cloth_rip_00{k % 2}', 1.25, (.05, .3)), at(5, s), .55)
flap = loop(true('cloth_flap'), N); boom = np.zeros((int(1.7 * R), 2)); b = true('chute_open_002', .9); boom[:len(b)] += b[:len(boom)] * 1.3; b = true('chute_open_000'); s = int(.20 * R); boom[s:s + len(b)] += b; b = thud(48, 1.1, .3); s = int(.42 * R); boom[s:s + len(b)] += .5 * b[:len(boom) - s, None]; boom = norm(boom); LATE = .44   # its loudest moment
if has(10): put(room(band(boom, 90, 2400), .8, .35), at(10, 4.0) - LATE, .34); put(norm(band(noise(int(.7 * R)), 200, 3000) * np.hanning(int(.7 * R))[:, None]), at(10, 3.1), .28)   # he is gone; a crack of cloth, far behind
put(boom, bang - LATE, .95); bed(flap, cut(13) * np.where(T > bang, .85, 0)[:, None]); bed(flap, shots(s14=.32, s22=.36, s15=.50))
for k in range(9):
    s = (.75, 1.35, 2.1, 2.9, 3.6)[k] if k < 5 else rng.uniform(0, SHOTS[14] - 1); i = ((.3, 1.2), (2.3, 3.1), (.4, 1.3))[k % 3]
    put(true(f'webbing_creak_00{k % 3}', rng.uniform(.8, 1.05), i), at(13, s) if k < 5 else BEGIN[14] + s, .75 if k < 5 else .35, rng.uniform(-.4, .4))
for k, s in enumerate((2.55, 2.74, 2.98)): put(true(f'cloth_rip_00{k % 2}', .7), at(13, s), 1.1)   # the tear grows by a hand
if has(12):
    for k, s in enumerate((1.85, 3.45)): put(true(f'click_00{k}'), at(12, s) - .07, 2.2, .2); put(true(f'click_00{k + 2}', .9), at(12, s + .10) - .07, 1.7, .2)
    k = at(12, .2)
    while k < at(12, 4.4): put(band(thud(52, .16, 0)[:, None], None, 160)[:, 0], k, .34); put(band(thud(46, .14, 0)[:, None], None, 160)[:, 0], k + .15, .22); k += .44
def breath(long, inward): n = int(long * R); x = np.arange(n) / n; return norm(band(noise(n, 1), 500 if inward else 300, 3800 if inward else 2400)[:, 0] * (x ** .6 * (1 - x) ** (.5 if inward else 1.3)))
for n, s, l, i, v in ((11, .5, 1.1, 1, .15), (11, 1.9, .9, 0, .13), (11, 2.7, .35, 1, .18), (12, .6, .5, 1, .10), (12, 2.3, .5, 0, .12), (12, 2.9, .4, 1, .12), (13, 1.4, .7, 0, .13), (13, 2.3, .6, 1, .10), (15, .5, .5, 1, .09), (15, 1.2, .5, 0, .09), (15, 2.4, .35, 1, .12), (17, 1.9, .5, 1, .12), (17, 2.6, .8, 0, .11), (18, .4, .9, 0, .08), (18, 1.6, .9, 1, .06), (18, 4.6, .7, 0, .06)):
    if n in SHOTS and 0 <= s - into(n) < SHOTS[n]: put(breath(l, i), at(n, s), v)
if has(16):
    put(true('branches_whip_001', part=(0, 2.1)), at(16, -.1), 1.9)
    for k in range(13): put(true(f'branch_snap_00{k % 6}', rng.uniform(.75, 1.25)), at(16, rng.uniform(0, 1.15)) - .13, rng.uniform(.8, 2.2), rng.uniform(-.9, .9))
    put(boom, at(16, 1.13) - LATE, .35); put(true('cloth_rip_000', .6), at(16, 1.2), 1.4); put(rec('Art/audio/real/hurt_004.flac'), at(16, 1.2), .42)
elif has(15): put(true('branches_whip_001', part=(0, 1.3)) * np.linspace(.1, 1, int(1.3 * R))[:, None], at(15, 2.7), 1.9); put(true('branch_snap_000'), at(15, 3.75), 2.)
if has(17): put(true('body_fall_001'), at(17, .85) - .44, 2.6); put(rec('Art/audio/real/chop_thud_003.flac', .9), at(17, .82), .50); put(rec('Art/audio/real/hurt_005.flac'), at(17, .9), .40); put(rec('Art/audio/real/chop_thud_004.flac', 1.7), at(17, 1.75), .16)
birds = loop(true('forest_morning'), N)
if has(17): bed(birds, cut(17) * np.interp(T, [at(17, .9), at(17, 3)], [0, .55])[:, None])
bed(birds, cut(18, v=.36))

# ---- the receiver
def crackle(n, dense): a = np.zeros(n); i = rng.integers(0, n, int(n / R * dense)); a[i] = rng.standard_normal(len(i)) * rng.random(len(i)) ** 3 * 6; return a
def hiss(long): n = int(long * R); return norm(band((rng.standard_normal(n) * slow(n, 5, .25)[:, 0] + crackle(n, 60))[:, None], 380, 3400, 3)[:, 0])
def click(): m = int(.02 * R); return norm(band(noise(m, 1), 900, 6000)[:, 0] * np.exp(-np.arange(m) / R * 400))
if has(1): a = hiss(SHOTS[1] + 1.6); w = np.arange(len(a)) / R; a = a * np.interp(w, [0, .25, SHOTS[1] + .9, SHOTS[1] + 1.6], [0, 1, .7, 0]); a += .20 * np.sin(2 * np.pi * np.cumsum(900 + 700 * np.exp(-w * 9)) / R) * np.exp(-w * 7); put(a, 0, .13); put(true('radio_tuning_000', part=(0, 1.5)), .02, .45); put(click(), .22, .35); put(click(), at(2, 1.9) if has(2) else BEGIN[3], .15)
if has(18): s = at(18, 1.45); a = hiss(4.6); w = np.arange(len(a)) / R; put(pan(a * np.interp(w, [0, .1, 3.7, 3.85, 4.6], [0, 1, .8, .25, .15]), .45), s, .11); put(true('radio_shortwave', part=(1, 5.4)), s, .12, .45)

if A.edit: exec(compile((Path(__file__).parent / 'cut_before.py').read_text(encoding='utf-8'), 'cut_before.py', 'exec'), globals())

# ---- one low note, from the three parachutes to the moment before the voice
s, e = BEGIN[14] + .3, at(18, 1.5) if not A.edit else LONG - .6; n = int((e - s) * R); x = np.arange(n) / R; note = np.zeros((n, 2))
for f, v in ((55., 1.), (82.4, .55), (110., .5), (164.8, .22), (220., .16), (329.6, .07)):
    for d in (-.35, 0., .41): note += v * np.stack([np.sin(2 * np.pi * (f + d * f / 110) * x + rng.uniform(0, 6)), np.sin(2 * np.pi * (f + d * f / 110) * x + rng.uniform(0, 6))], -1)
put(room(norm(note) * (np.clip(x / 3.5, 0, 1) ** 1.5 * np.clip((x[-1] - x) / 1.4, 0, 1) * (.85 + .15 * np.sin(x * .9)))[:, None], 1.6, .35, 1500), s, .20)

if A.edit:   # the game speaks and writes the words itself: Film.wav has none; FilmAZ.wav is for the ear
    A.out.mkdir(parents=True, exist_ok=True); say, duck, LINES = np.zeros((N, 2)), np.ones(N), [(i, x) for s in EDIT['shots'] for i, x in s['lines'] if not A.voice or (A.voice / f'{i}_AZ.flac').exists()]; plain = np.tanh(mix * 1.05) * .92; plain[-R // 50:] *= np.linspace(1, 0, R // 50)[:, None]; sf.write(A.out / 'Film.wav', plain, R, subtype='PCM_16'); end = 0.
    for i_, x in LINES if A.voice else ():
        f = A.voice / f'{i_}_AZ.flac'; f = A.voice / 'radio' / f.name if (A.voice / 'radio' / f.name).exists() else f; a, r_ = sf.read(f); a = a.mean(1) if a.ndim > 1 else a; a = resample_poly(a, R, r_); k = int(.01 * R); a = a * (.10 / np.sqrt((a[np.abs(a) > .02 * np.abs(a).max()] ** 2).mean())); i = int(x * R); e = min(N, i + len(a)); assert x >= end - .02, (i_, x, end); end = x + len(a) / R; say[i:e] += a[:e - i, None]; duck[max(0, i - R // 8):min(N, e + R // 5)] = .30
    k = np.hanning(R // 6); duck = fftconvolve(duck - 1, k / k.sum(), 'same') + 1; level = lambda b: 20 * np.log10(np.sqrt((band(b, 300, 3400) ** 2).mean()) + 1e-9); print(f'{LONG:.2f} s; each line over the rest, dB:', ', '.join(f'{i_} {level(say[int(x * R):int((x + 1.4) * R)]) - level((mix * duck[:, None])[int(x * R):int((x + 1.4) * R)]):.0f}' for i_, x in LINES))
    a = np.tanh((mix * duck[:, None] + say * 1.5) * 1.05) * .92; a[-R // 50:] *= np.linspace(1, 0, R // 50)[:, None]; sf.write(A.out / 'FilmAZ.wav', a, R, subtype='PCM_16')
# ---- the words over it, the rest a little lower while somebody speaks
lines = {} if A.edit else json.loads((A.voice / 'lines.json').read_text()) if A.voice else {'EN': [], 'AZ': [], 'TR': []}; A.out.mkdir(parents=True, exist_ok=True); LEVEL = {1: .50, 6: .68, 7: .74, 8: .50}
for lang, rows in lines.items():
    say, duck = np.zeros((N, 2)), np.ones(N)
    for n, full, short, long in rows:
        a, r = sf.read(A.voice / f'line{n}{lang}.flac'); a = resample_poly(a, R, r); i = int(starts[n] * R); e = min(N, i + len(a)); say[i:e] += pan(a, .4 if n == 8 else 0.)[:e - i] * LEVEL.get(n, .55) / 1.2 * 1.3; duck[max(0, i - R // 8):min(N, e + R // 5)] = .45 if n in (6, 7) else .62
    k = np.hanning(R // 6); duck = fftconvolve(duck - 1, k / k.sum(), 'same') + 1; a = mix * duck[:, None] + say; a = np.tanh(a * 1.05) * .92; a[-R // 50:] *= np.linspace(1, 0, R // 50)[:, None]; sf.write(A.out / f'Film{lang}.wav', a, R, subtype='PCM_16')
    level = lambda b: 20 * np.log10(np.sqrt((band(b, 300, 3400) ** 2).mean()) + 1e-9); clear = []
    for n, full, short, long in rows: i = int(starts[n] * R); clear.append(f'{n}: {level(say[i:i + int(long * R)]) - level((mix * duck[:, None])[i:i + int(long * R)]):.0f}')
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
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(A.out / 'Opening.mp4'), '-i', str(A.out / ('FilmAZ.wav' if A.edit else 'FilmEN.wav')), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', str(A.out / ('draft_AZ.mp4' if A.edit else 'draft_EN.mp4'))], check=True)
    print('cut', round((A.out / 'Opening.mp4').stat().st_size / 1e6, 1), 'MB')
