"""The sounds of the story of 23:16 (Source/Wildworks/GenesisSignal.cpp, GenesisScene.cpp).
  python Tools/signal_audio.py      writes Art/genesis/machine/Signal_*.flac; then Tools/audio_import.py brings them in
Knocks, the relay, the engine and the blow are cut from the recordings of the game (all CC0, docs/ASSET_LICENSES.md); the hiss of the radio, the alarm, the
beep, the glass and the drop are made here."""
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt
ROOT = Path(__file__).resolve().parents[1]; REAL, GEN, OUT = ROOT / 'Art/audio/real', ROOT / 'Art/audio/src/generator', ROOT / 'Art/genesis/machine'
R = 48000; rng = np.random.default_rng(2316)
def load(path, speed=1.):
    x, r = sf.read(path, dtype='float64', always_2d=True); x = x.mean(1); return np.interp(np.arange(0, len(x) - 1, speed * r / R), np.arange(len(x)), x)
def cut(x, lo=None, hi=None):
    if lo: x = sosfilt(butter(2, lo, 'high', fs=R, output='sos'), x)
    if hi: x = sosfilt(butter(2, hi, 'low', fs=R, output='sos'), x)
    return x
def one(x): return x / np.abs(x).max()
def start(x): return x[max(0, int(np.argmax(np.abs(x) > .15 * np.abs(x).max())) - 60):]   # from the blow itself
def lay(long, *parts): # (seconds, sound, how loud)
    out = np.zeros(int(long * R))
    for at, x, a in parts: i = int(at * R); x = x[:len(out) - i]; out[i:i + len(x)] += x * a
    return out
def both(*parts): return lay(max(len(x) for x, _ in parts) / R + .001, *((0, x, a) for x, a in parts))
def tail(x, s): k = int(s * R); x = x.copy(); x[-k:] *= np.linspace(1, 0, k) ** 2; return x
def ring(x, n, k): w = np.linspace(0, 1, k); out = x[:n].copy(); out[:k] = out[:k] * np.sqrt(w) + x[n:n + k] * np.sqrt(1 - w); return out   # the end runs into the beginning
def modes(long, *rows): t = np.arange(int(long * R)) / R; return sum(a * np.sin(2 * np.pi * f * t + p) * np.exp(-t / d) for f, a, d, p in rows)
def save(name, x, peak): sf.write(OUT / f'Signal_{name}.flac', one(x) * peak, R, subtype='PCM_16'); print(f'Signal_{name} {len(x) / R:.2f} s')

def rap(n, speed, low): # a knuckle on wood: the click of a piece set down on a board, and the board under it
    return both((one(start(cut(load(REAL / f'chess_put_00{n}.flac', speed), 90, 3400))), 1), (one(start(cut(load(REAL / f'build_set_00{n}.flac', .8), 60, 700))), low))
save('knock', tail(rap(0, .62, .5)[:int(.34 * R)], .12), .62)
wood = [both((one(start(cut(load(REAL / f'build_set_00{n}.flac', .72), 50, 1900))), 1), (rap(n, .5, .6), .5)) for n in (0, 1, 2)]
room = lambda x: one(x + .28 * np.concatenate([np.zeros(int(.031 * R)), cut(x, 150, 1200)])[:len(x)] + .17 * np.concatenate([np.zeros(int(.067 * R)), cut(x, 150, 900)])[:len(x)])
save('door', tail(room(lay(2.4, (.02, wood[0], 1), (.30, wood[1], .92), (1.22, wood[2], .84))), .5), .72)
iron = [one(start(cut(load(REAL / f'tool_touch_00{n}.flac', .55), 120, 5200))) for n in (0, 1, 2)]
ringing = modes(1.4, (213, .5, .34, 0), (571, .34, .26, 1), (1123, .2, .16, 2), (1874, .12, .1, .4))
metal = [lay(1.3, (0, x, 1), (0, ringing, .55)) for x in iron]
save('metal', tail(room(lay(2.6, (.02, metal[0], 1), (.31, metal[1], .9), (1.25, metal[2], .8))), .5), .7)
relay = start(load(GEN / 'switch_01.ogg', .82)); save('relay', tail(lay(.5, (0, one(relay), 1), (.012, one(cut(relay, None, 420)), .8)), .15), .75)
motor = load(REAL / 'gen_start_000.flac'); save('motor', tail(motor[:int(6.5 * R)], 2.2), .6)
slam = start(load(GEN / 'slam_03.ogg', .6)); crack = start(load(REAL / 'chop_crack_000.flac', .8))
save('hit', tail(lay(2.6, (0, one(slam), 1), (.05, one(crack), .5), (.19, one(slam), .6), (.33, one(load(REAL / 'gen_stop_000.flac'))[:int(2.2 * R)], .5)), .9), .8)
# a tea glass touched with a spoon: the first is the rim, the others lie as those of a thin cylinder do
save('glass', tail(modes(2.2, (2093, 1, .52, 0), (5180, .5, .26, .7), (5228, .22, .3, .1), (9360, .26, .12, 1.9), (12800, .1, .06, .3)) + lay(2.2, (0, cut(rng.standard_normal(int(.004 * R)), 3000), .25)), .6), .5)
t = np.arange(int(.09 * R)) / R; plop = np.sin(2 * np.pi * (780 * t + 7200 * t ** 2)) * np.exp(-t / .022) * np.minimum(1, t / .002)
save('drop', tail(lay(1.1, (0, modes(1., (742, .5, .11, 0), (1571, .3, .16, 1), (2660, .2, .1, 2)), .55), (.018, plop, 1)), .4), .5)
t = np.arange(int(.16 * R)) / R; save('beep', np.sin(2 * np.pi * 988 * t) * np.minimum(1, np.minimum(t / .006, (.16 - t) / .03)), .45)
t = np.arange(int(3.6 * R)) / R; f = np.where(t % 1.2 < .6, 587., 466.); tone = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / R)) * (.75 + .25 * np.sin(2 * np.pi * 25 * t))
save('alarm', tail(cut(tone * np.minimum(1, (t % .6) / .01) * np.minimum(1, (.6 - t % .6) / .02), 350, 2400) + .02 * cut(rng.standard_normal(len(t)), 500, 3000), .3), .5)
# loops
n, k = 8 * R, int(.7 * R); noise = cut(rng.standard_normal(n + k), 420, 3300); slow = np.interp(np.arange(n + k), np.linspace(0, n + k, 42), rng.uniform(.55, 1, 42))
hiss = noise * slow + .5 * cut(rng.standard_normal(n + k), 2200, 5200) * np.interp(np.arange(n + k), np.linspace(0, n + k, 90), rng.uniform(0, 1, 90) ** 3)
for at in rng.integers(0, n, 46): m = min(int(.004 * R), n + k - at); hiss[at:at + m] += rng.uniform(1.5, 5) * rng.choice([-1, 1]) * np.exp(-np.arange(m) / (.0009 * R))
hiss += .16 * np.sin(2 * np.pi * np.cumsum(1180 + 160 * np.sin(2 * np.pi * np.arange(n + k) / R / 8 * 2)) / R) * slow   # a carrier that wanders
save('hiss', ring(hiss, n, k), .5)
n = 2 * R; crank = np.zeros(n + R); teeth = [one(start(cut(load(REAL / f'tool_touch_00{i}.flac', 1.5), 700, 7000)))[:int(.05 * R)] * np.linspace(1, 0, int(.05 * R)) for i in range(4)]
for i in range(36): # two turns of eighteen teeth, the hand heavier on the way down
    at = int((i + rng.uniform(-.06, .06)) * n / 36) % n; crank[at:at + len(teeth[0])] += teeth[i % 4] * (.6 + .3 * np.sin(2 * np.pi * i / 18)) * rng.uniform(.85, 1.1)
crank[:R] += crank[n:]; whirr = cut(rng.standard_normal(n + R // 4), 160, 900); crank = crank[:n] + .05 * ring(whirr, n, R // 4) * (1 + .4 * np.sin(2 * np.pi * np.arange(n) / R))
save('crank', crank, .55)
# Soft shoes on the hard floor of a long corridor, coming nearer: seven steps, and when one thinks that was all, one more
own = np.random.default_rng(8)
def step(k):
    heel = modes(.12, (104 + 5 * k, 1, .018, 0), (187 + 7 * k, .5, .012, .6)) + .5 * lay(.12, (0, cut(own.standard_normal(int(.03 * R)), 350, 2600) * np.exp(-np.arange(int(.03 * R)) / (.006 * R)), .5))
    n = int(.11 * R); sole = cut(own.standard_normal(n), 900, 5200) * np.sin(np.pi * np.arange(n) / n) ** 2
    return lay(.4, (0, heel, 1), (.085 + own.uniform(-.01, .01), sole, .07), (.13, modes(.08, (150, 1, .012, 0)), .3))
n = int(1.1 * R); echo = cut(own.standard_normal(n), 180, 2400) * np.exp(-np.arange(n) / (.24 * R)); echo[:int(.02 * R)] = 0; echo /= np.sqrt((echo ** 2).sum())
steps = np.zeros(int(6.6 * R)); at = .05
for k in range(8):
    near = k / 7; x = cut(step(own.uniform(-1, 1)), None, 900 + 5200 * near ** 1.5); far = np.convolve(x, echo)
    x = lay(1.6, (0, x, .12 + .88 * near ** 1.6), (0, far, .30 + .12 * near)); i = int(at * R); steps[i:i + len(x)] += x[:len(steps) - i]
    at += own.uniform(.57, .61) if k < 6 else 1.05
save('steps', tail(steps, .5), .5)
