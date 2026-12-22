"""Cuts the tree-felling sounds in Art/audio/chop from two CC0 recordings of BigSoundBank (Joseph Sardin):
  Art/audio/src/bsb_0705_ax_on_log.wav                    https://bigsoundbank.com/ax-on-log-s0705.html
  Art/audio/src/bsb_2750_chainsaw_and_falling_tree.wav    https://bigsoundbank.com/chainsaw-and-falling-tree-s2750.html
Only the part of the second after the saw has stopped is used. The swish of the axe through air is made here from noise:
neither source has one. The recording holds only the dry tick of the edge, 10 ms long, and two of its blows are a bump of the
microphone: heard from the axe in one's own hands it was a click. Each blow here is that tick with the trunk behind it: the wood's
own low notes, the crunch of the fibres and a little of the forest coming back. The pick on stone is built the same way on Kenney's
impacts (CC0, Art/audio/impact_mining_*.wav), and so is the small sound of something taken up.
Run with plain Python (numpy soundfile); Tools/chop_import.py then brings the files into the project."""
import wave
from pathlib import Path
import numpy as np, soundfile as sf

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
    sf.write(OUT / f'{name}.flac', a, sr, subtype='PCM_16')
    return len(a) / sr


def band(a, sr, lo, hi):
    f = np.fft.rfft(a); q = np.fft.rfftfreq(len(a), 1 / sr)
    f[(q < lo) | (q > hi)] = 0
    return np.fft.irfft(f, len(a))


def env(a, sr, ms=10):
    n = int(sr * ms / 1000)
    c = np.cumsum(np.pad(a * a, (n // 2 + 1, n - n // 2 - 1)))
    return np.sqrt(np.maximum(np.pad(c, (0, 1), 'edge')[n:n + len(a)] - c[:len(a)], 0) / n)


# The axe on a log: every blow in the recording is its own file.
a, sr = load(ART / 'src/bsb_0705_ax_on_log.wav')
e = env(a, sr)
hits, i, loudest = [], 0, e.max()
while i < len(a):
    if e[i] > .25 * loudest:
        hits.append(i); i += int(.9 * sr)
    else:
        i += 1
dice = np.random.default_rng(11)


def grit(n, lo, hi, sr):      # a rush of noise between two pitches
    y = band(dice.normal(0, 1, n), sr, lo, hi)
    return y / np.abs(y).max()


def ring(modes, sr, long):    # what a struck body sings: (pitch, seconds to fall to a third, loudness)
    t = np.arange(int(long * sr)) / sr
    return sum(g * np.sin(2 * np.pi * f * dice.uniform(.96, 1.04) * t + dice.uniform(0, .5)) * np.exp(-t / d) for f, d, g in modes)


def forest(dry, sr, loud):    # the trees across the clearing give a little of it back, dull and late
    n = int(.55 * sr); t = np.arange(n) / sr
    back = band(dice.normal(0, 1, n), sr, 250, 2400) * np.exp(-t / .13) * np.clip((t - .035) / .06, 0, 1)
    size = len(dry) + n; wet = np.fft.irfft(np.fft.rfft(dry, size) * np.fft.rfft(back, size), size)[:len(dry)]
    return dry + wet * loud * np.abs(dry).max() / max(1e-9, np.abs(wet).max())


def even(y, sr, loud=.21):    # every blow as loud as the last over its first 120 ms, its peak rounded off, not cut
    n = int(.12 * sr); y = y * loud / np.sqrt((y[:n] ** 2).mean())
    return np.tanh(y * 1.1) / 1.1


good = [h for h in hits if (b := a[h:h + int(.05 * sr)]) is not None and (band(b, sr, 0, 150) ** 2).sum() < .3 * (b ** 2).sum()]
for n in range(12):
    at = good[n % len(good)]
    long = int(.72 * sr); t = np.arange(long) / sr
    tick = band(a[max(0, at - int(.003 * sr)):][:long], sr, 160, 15000); tick = tick / np.abs(tick).max()
    tick *= np.exp(-np.maximum(t - .06, 0) / .05)
    body = ring([(104, .045, .35), (158, .050, .8), (236, .045, 1), (307, .038, .6), (433, .027, .42), (612, .019, .28), (905, .012, .16)], sr, .72)
    body *= np.minimum(1, t / .0012)
    tear = grit(long, 700, 5200, sr) * np.exp(-t / .021) * (.35 + .65 * (dice.random(long // 48 + 1).repeat(48)[:long] > .55))   # fibres let go one by one
    y = .85 * tick + .5 * body / np.abs(body).max() + .85 * tear
    y = forest(y, sr, .07)
    save(f'chop_hit_{n:03d}', even(y, sr), sr, peak=.82, fade_in=.0005, fade_out=.3)
print('good blows', len(good), 'of', len(hits))
# A lighter crack of the same blows, for bark coming away: the top of the blow, short.
for n, at in enumerate(good[:4]):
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
# The trunk on the ground: the recording has the branches but, made with a small microphone, nothing of the weight.
top = band(fall[max(0, thud - int(.03 * sr)):thud + int(1.5 * sr)], sr, 60, 6000); top = top / np.abs(top).max()
t = np.arange(len(top)) / sr
weight = np.sin(2 * np.pi * np.cumsum(38 + 34 * np.exp(-t / .09)) / sr) * np.exp(-t / .22) * np.minimum(1, t / .004)
soil = band(dice.normal(0, 1, len(t)), sr, 45, 420); soil = soil / np.abs(soil).max() * np.exp(-t / .16)
again = np.roll(weight * .22 + soil * .25, int(.31 * sr)); again[:int(.31 * sr)] = 0       # it bounces once
save('chop_thud_000', np.tanh(1.3 * (.9 * weight + .7 * soil + again + .55 * top)), sr, peak=.92, fade_in=.001, fade_out=.5)
high = env(band(fall, sr, 2500, 16000), sr, 8)
taken = []
for n in range(3):                              # the three sharpest snaps in it: branches breaking
    at = int(np.argmax(high)); taken.append(at / sr)
    save(f'chop_branch_{n:03d}', fall[max(0, at - int(.01 * sr)):at + int(.32 * sr)], sr, peak=.6, fade_out=.15)
    high[max(0, at - int(.3 * sr)):at + int(.3 * sr)] = 0
print('thud at %.2f s, snaps at' % (thud / sr), ['%.2f' % t for t in taken])

# The axe through air: a breath that rises and falls in pitch and loudness, low, as from something with a broad head. Ours.
for n in range(4):
    sr2, long = 48000, .34 + .03 * n
    t = np.linspace(0, 1, int(sr2 * long))
    out = np.zeros(len(t))
    for lo, hi, mid, wide in ((140, 420, .42, .20), (380, 950, .50, .15), (900, 2100, .53, .10), (2000, 4200, .54, .07)):   # the higher, the shorter: only at full speed
        out += grit(len(t), lo * (1 + .05 * n), hi * (1 + .05 * n), sr2) * np.exp(-((t - mid) / wide) ** 2) * (400 / lo) ** .45
    save(f'chop_swing_{n:03d}', out * np.sin(np.pi * t), sr2, peak=.35, fade_out=.05)

# The pick on stone: Kenney's impact for the first moment, steel ringing shortly, stone cracking, crumbs falling after.
for n in range(5):
    k, sr3 = load(ART / f'impact_mining_{n:03d}.wav')
    long = int(.8 * sr3); t = np.arange(long) / sr3
    k = np.pad(band(k, sr3, 220, 12000), (0, long))[int(np.argmax(np.abs(k)) - .004 * sr3):][:long]; k = k / np.abs(k).max() * np.exp(-t / .05)
    steel = ring([(1720, .030, .5), (2890, .034, .6), (4380, .022, .4), (6650, .012, .25)], sr3, .8)
    rock = ring([(165, .030, .8), (290, .024, 1), (540, .016, .7), (870, .010, .5)], sr3, .8)
    crack = grit(long, 900, 8500, sr3) * np.exp(-t / .013)
    crumbs = np.zeros(long)
    for at in np.sort(dice.uniform(.07, .5, 14)):
        i, m = int(at * sr3), int(.012 * sr3)
        crumbs[i:i + m] += grit(m, 1500, 7000, sr3) * np.exp(-np.arange(m) / (.003 * sr3)) * dice.uniform(.02, .10) * (1.1 - at * 1.6)
    y = forest(.5 * k + .16 * steel + .45 * rock / np.abs(rock).max() + .6 * crack, sr3, .06) + crumbs
    save(f'impact_mining_{n:03d}', even(y, sr3, .19), sr3, peak=.8, fade_in=.0005, fade_out=.25)

# Something taken up into the pack: a brush of cloth and a soft knock.
for n in range(3):
    sr4, long = 48000, int(.26 * 48000); t = np.arange(long) / sr4
    cloth = grit(long, 500, 3800, sr4) * np.exp(-((t - .06) / .035) ** 2) * (.6 + .4 * grit(long, 5, 60, sr4))
    knock = np.zeros(long); i = int(.115 * sr4); body = ring([(210 + 25 * n, .020, 1), (455, .013, .6), (980, .007, .35)], sr4, .1); knock[i:i + len(body)] = body
    save(f'pickup_{n:03d}', .45 * cloth + .55 * knock, sr4, peak=.42, fade_out=.06)
