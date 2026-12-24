"""The music of the film, made here from sines and noise, nobody else's: python Tools/film/score.py <out.flac>
A small piano figure and strings: warm in the hangar, wide in the air, gone when the engine dies (a low beat in its place), alone under the parachutes, back at the lighthouse. Times are those of track.py."""
import subprocess, sys, numpy as np
from track import SECS, R
rng = np.random.default_rng(12); at = {}; t = 0.
for k, s in SECS.items(): at[k] = t; t += s
N = int((t + 4) * R); out, wet = np.zeros((N, 2)), np.zeros((N, 2)); hz = lambda n: 440 * 2 ** ((n - 69) / 12)
def put(y, at_, pan=0., db=0., send=.5):
    i = int(at_ * R); y = y[:max(0, N - i)] * 10 ** (db / 20); s = np.stack([y * np.sqrt(.5 - pan / 2), y * np.sqrt(.5 + pan / 2)], 1); out[i:i + len(y)] += s; wet[i:i + len(y)] += s * send
def piano(n, at_, v=.5, sec=4.5):   # felt on the strings: few and soft overtones, a dull knock at the start
    t = np.arange(int(sec * R)) / R; f = hz(n); y = 0
    for k in range(1, 9):
        fk = f * k * np.sqrt(1 + 3e-4 * k * k)
        if fk < 9000: y = y + np.exp(-t * (.55 + .32 * k) * (f / 260) ** .5) * v ** (.35 * k) / k ** 1.25 * (np.sin(2 * np.pi * fk * t + k) + .6 * np.sin(2 * np.pi * fk * 1.0007 * t))
    knock = np.convolve(rng.normal(size=2400), np.ones(60) / 60, 'same') * np.exp(-np.arange(2400) / 500); y = y * np.clip(t / .006, 0, 1); y[:2400] += .12 * knock; y *= np.clip((sec - t) / .4, 0, 1); put(y * v * .30, at_, (n - 66) / 40, 0, .7)
def strings(notes, a, b, v=.3, up=1.6, down=1.8, bright=1.):   # five players to a note, each a little off, each with their own slow vibrato
    m = int((b - a + down) * R); t = np.arange(m) / R; w = np.clip(t / up, 0, 1) ** 1.5 * np.clip((m / R - t) / down, 0, 1) ** 1.3
    for n in notes:
        for p in range(5):
            f = hz(n) * 2 ** (rng.normal(0, 5) / 1200); ph = 2 * np.pi * f * t + (.0035 * f / 5.2) * np.sin(2 * np.pi * (5.2 + rng.normal(0, .3)) * t + rng.uniform(0, 6)) * np.clip(t - .5, 0, 1); y = 0; o = rng.uniform(0, 6)
            for k in range(1, 13):
                if f * k < 7000: y = y + np.sin(k * ph + o * k) / k ** 1.1 / (1 + (f * k / (1500 * bright)) ** 2)
            put(y * w * (1 + .12 * np.sin(2 * np.pi * .21 * t + rng.uniform(0, 6))) * v * .055, a, rng.uniform(-.6, .6), 0, .5)
def beat(at_, v=.5): t = np.arange(int(.7 * R)) / R; put(np.sin(2 * np.pi * (44 * t + 1.6 * (1 - np.exp(-t * 28)))) * np.exp(-t * 7) * v, at_, 0, 0, .15)
def low(a, b, v): m = int((b - a) * R); t = np.arange(m) / R; w = np.clip(t / 2.5, 0, 1) * np.clip((b - a - t) / .06, 0, 1) * (.5 + .5 * t / (b - a)); put(sum(np.sin(2 * np.pi * f * t + 1.2 * np.sin(2 * np.pi * f * t)) for f in (36.7, 38.9, 73.6)) * w * v / 3, a, 0, 0, .2)
A, B, C, D = at['m01'], at['m05'], at['m08'], at['m12']; W, L, F = at['m15'], at['m16'], at['m17']; FIG = ((0, 72), (.55, 69), (1.1, 65), (2.2, 67))
# the hangar: F, Dm7, B flat, C
for i, (s, ch, sh) in enumerate(((A + .4, (53, 60, 69), 0), (at['m02'], (50, 57, 65), 0), (at['m03'], (46, 58, 65), -2), (at['m04'], (48, 55, 64), 0))):
    strings(ch, s, s + 4.2, .20, 1.8); [piano(n + (sh if j < 3 else 0), s + .3 + u, .50 - .05 * j) for j, (u, n) in enumerate(FIG)]; piano(ch[0] - 12, s + .3, .42, 6)
# in the air: Dm9, B flat, Gm, A that wants to go on
for s, e, ch, top in ((B, at['m06'], (38, 50, 57, 65, 76), 81), (at['m06'], at['m07'], (34, 53, 58, 65, 74), 77), (at['m07'], C - 1.8, (43, 50, 58, 65, 70), 74), (C - 1.9, C + 1.6, (45, 52, 57, 62), 0)): strings(ch, s, e, .36, 1.3, 1.4, 1.25); top and [piano(top, s + .8, .34), piano(top - 5, s + 2.3, .30)]
# the engine is dead
low(at['m09'] + .2, at['m11'] + 3.55, .20); s = at['m09'] + .15; i = 0
while s < at['m11'] + 3.3: beat(s, .30 + .02 * i); beat(s + .24, .18 + .012 * i); s += .92 - .022 * i; i += 1
strings((74, 75), at['m10'], at['m11'] + 3.4, .16, 4., .15, 1.6); strings((50, 57), at['m11'], at['m11'] + 3.4, .30, 2., .15)
# three lights: the same figure, in D minor and with holes in it
strings((38, 57, 65), D + .4, D + 4.8, .26, 1.8); strings((34, 53, 62), D + 5., at['m14'] - .2, .28, 1.6, 1.); [piano(n, D + .9 + u, .42) for u, n in ((0, 74), (.7, 69), (1.4, 65), (3.0, 64), (5.6, 70), (6.3, 65), (7.6, 62))]
# morning; then the light over the water
[piano(n, W + u, .34) for u, n in ((1.6, 69), (5.4, 65))]; strings((46, 53, 62, 65), L - .8, L + 3., .30, 2.4, 1.6); strings((41, 53, 60, 69, 72), L + 2.6, F + 1.6, .36, 1.8, 2.6); [piano(n, L + 1.5 + u * 1.25, .46) for u, n in FIG]; [piano(n, F + u, .32, 5.) for u, n in ((.6, 65), (3.3, 60))]
# the room: two seconds and a half of falling noise, a little darker the longer it lasts
m = int(2.6 * R); e = np.exp(-np.arange(m) / R * 2.3)[:, None]; ir = rng.normal(size=(m, 2)) * e; X = np.fft.rfft(ir, axis=0); X *= (1 / (1 + (np.fft.rfftfreq(m, 1 / R) / 2600) ** 2))[:, None]; ir = np.fft.irfft(X, m, axis=0); ir /= np.sqrt((ir ** 2).sum(0)); n = 1 << int(np.ceil(np.log2(N + m)))
y = out + .75 * np.fft.irfft(np.fft.rfft(wet, n, axis=0) * np.fft.rfft(ir, n, axis=0), n, axis=0)[:N]; cut = int((at['m08'] + 2.04) * R); q = int(.10 * R)
y = y[:int(t * R)]; k = np.ones(len(y)); k[cut:cut + q] = np.linspace(1, 0, q); k[cut + q:int((at['m09'] + .1) * R)] = 0; z = int((at['m14'] + 1.45) * R); k[z:z + q] = np.linspace(1, 0, q); k[z + q:int(W * R)] = 0; e = int(1.6 * R); k[-e:] *= np.linspace(1, 0, e); y *= k[:, None]; y /= np.abs(y).max() / .7
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', '2', '-ar', str(R), '-i', '-', '-c:a', 'flac', '-sample_fmt', 's16', sys.argv[1]], input=y.astype('f4').tobytes(), check=True); print(sys.argv[1], round(len(y) / R, 1), 's')
