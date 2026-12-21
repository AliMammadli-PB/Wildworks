"""Cuts the tree-felling sounds in Art/audio/chop from two CC0 recordings of BigSoundBank (Joseph Sardin):
  Art/audio/src/bsb_0705_ax_on_log.wav                    https://bigsoundbank.com/ax-on-log-s0705.html
  Art/audio/src/bsb_2750_chainsaw_and_falling_tree.wav    https://bigsoundbank.com/chainsaw-and-falling-tree-s2750.html
Only the part of the second after the saw has stopped is used. The swish of the axe through air is made here from noise:
neither source has one. Run with plain Python (numpy); Tools/chop_import.py then brings the files into the project."""
import wave
from pathlib import Path
import numpy as np

ART = Path(__file__).resolve().parents[1] / 'Art/audio'
OUT = ART / 'chop'


def load(p):
    w = wave.open(str(p)); sw, ch, sr = w.getsampwidth(), w.getnchannels(), w.getframerate()
    raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.uint8)
    if sw == 3:
        b = raw.reshape(-1, 3).astype(np.int32)
        a = (b[:, 0] | (b[:, 1] << 8) | (b[:, 2].astype(np.int8).astype(np.int32) << 16)) / 8388608.
    else:
        a = raw.view('<i2') / 32768.
    return a.reshape(-1, ch).mean(1), sr


def save(name, a, sr, peak=.7, fade_in=.003, fade_out=.08):
    a = a.copy()
    i, o = int(fade_in * sr), int(fade_out * sr)
    a[:i] *= np.linspace(0, 1, i); a[-o:] *= np.linspace(1, 0, o) ** 2
    a *= peak / max(1e-6, np.abs(a).max())
    w = wave.open(str(OUT / f'{name}.wav'), 'w'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((a * 32767).astype('<i2').tobytes()); w.close()
    return len(a) / sr


def band(a, sr, lo, hi):
    f = np.fft.rfft(a); q = np.fft.rfftfreq(len(a), 1 / sr)
    f[(q < lo) | (q > hi)] = 0
    return np.fft.irfft(f, len(a))


def env(a, sr, ms=10):
    n = int(sr * ms / 1000)
    return np.sqrt(np.convolve(a * a, np.ones(n) / n, 'same'))


# The axe on a log: every blow in the recording is its own file.
a, sr = load(ART / 'src/bsb_0705_ax_on_log.wav')
e = env(a, sr)
hits, i = [], 0
while i < len(a):
    if e[i] > .25 * e.max():
        hits.append(i); i += int(.9 * sr)
    else:
        i += 1
for n, at in enumerate(hits[:12]):
    save(f'chop_hit_{n:03d}', a[max(0, at - int(.012 * sr)):at + int(.75 * sr)], sr, fade_out=.3)
# A lighter crack of the same blows, for bark coming away: the top of the blow, short.
for n, at in enumerate(hits[:4]):
    save(f'chop_bark_{n:03d}', band(a[max(0, at - int(.008 * sr)):at + int(.28 * sr)], sr, 1500, 16000), sr, peak=.5, fade_out=.15)
print('blows', len(hits))

# The falling tree: what comes after the saw has cut out.
a, sr = load(ART / 'src/bsb_2750_chainsaw_and_falling_tree.wav')
e = env(a, sr, 50)
saw_end = int(17.6 * sr)                     # the saw's last loud quarter second ends here (see the loudness print-out)
quiet = saw_end + int(np.argmin(e[saw_end:saw_end + sr]))
start = quiet + int(np.argmax(e[quiet:quiet + 2 * sr] > 3 * e[quiet])) - int(.05 * sr)
end = start + int(2.6 * sr)
fall = a[start:end]
print('fall from %.2f s to %.2f s, the lull before it %.3f against the saw %.3f' % (start / sr, end / sr, e[quiet], e[int(10 * sr)]))
save('chop_fall_000', fall, sr, peak=.9, fade_out=.6)
save('chop_crack_000', fall[:int(.9 * sr)], sr, peak=.8, fade_out=.25)       # the trunk giving way
low = env(band(fall, sr, 20, 140), sr, 40)
thud = int(np.argmax(low))
save('chop_thud_000', band(fall[max(0, thud - int(.08 * sr)):thud + int(.9 * sr)], sr, 20, 3000), sr, peak=.9, fade_out=.4)  # the trunk on the ground
high = env(band(fall, sr, 2500, 16000), sr, 8)
taken = []
for n in range(3):                              # the three sharpest snaps in it: branches breaking
    at = int(np.argmax(high)); taken.append(at / sr)
    save(f'chop_branch_{n:03d}', fall[max(0, at - int(.01 * sr)):at + int(.32 * sr)], sr, peak=.6, fade_out=.15)
    high[max(0, at - int(.3 * sr)):at + int(.3 * sr)] = 0
print('thud at %.2f s, snaps at' % (thud / sr), ['%.2f' % t for t in taken])

# The axe through air: a breath of noise that rises and falls in pitch and loudness. Ours.
rng = np.random.default_rng(3)
for n in range(4):
    sr2, long = 48000, .30 + .03 * n
    t = np.linspace(0, 1, int(sr2 * long))
    noise = rng.normal(0, 1, len(t))
    out, state1, state2 = np.zeros(len(t)), 0., 0.
    centre = 500 + (1900 + 250 * n) * np.sin(np.pi * t) ** 2
    for k in range(len(t)):                     # a swept band-pass: one-pole low-pass after one-pole high-pass
        c = 1 - np.exp(-2 * np.pi * centre[k] * 1.6 / sr2); state1 += c * (noise[k] - state1)
        c2 = 1 - np.exp(-2 * np.pi * centre[k] * .6 / sr2); state2 += c2 * (state1 - state2)
        out[k] = state1 - state2
    save(f'chop_swing_{n:03d}', out * np.sin(np.pi * t) ** 2.5, sr2, peak=.35, fade_out=.05)
