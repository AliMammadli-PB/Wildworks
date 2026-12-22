"""Cuts the game's sounds from real recordings in Art/audio/src/real (where each is from: SOURCES.md there, all CC0).
  python Tools/real_audio.py look file.flac          where the blows and the steady stretches are, and what they sound like in numbers
  python Tools/real_audio.py                         cuts everything in Art/audio/src/real/cuts.json into Art/audio/real/*.flac
One line of cuts.json: {"file":"axe_oak.flac","as":"chop_hit","kind":"hits","long":0.9,"most":8}
  kind hits: every clean blow becomes its own file (as_000, as_001 ... from "first"), all equally loud. Two blows in one cut are left out.
  kind piece: one stretch, "from" and "to" in seconds.
  kind loop: a stretch that goes round without a seam; "long" seconds, taken where the recording is steadiest, unless "from" says where.
    beat: the machine has a rhythm: the loop is as long as a whole number of its strokes. times: a loop that is one already, said again.
  at: the blows by hand, in seconds. under: a second recording laid under each blow, start on start, "gain" dB against it (its own "at", low, high).
  with: more recordings under a loop, each with "gain" dB against the first.
  low, high: the band that is kept (Hz). Wind rumble under 40 Hz always goes.
  loud: dB. A blow: RMS over its first 120 ms. A loop: as the ear weighs it (A-weighting), so a hum and a hiss come out equally loud.
  Everything is one channel, the louder of the two: these sounds have a place in the world, and two microphones mixed into one sound hollow.
Plain Python with numpy and soundfile."""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf

ART = Path(__file__).resolve().parents[1] / 'Art/audio'
SRC, OUT = ART / 'src/real', ART / 'real'
RATE = 48000


def load(p):
    a, sr = sf.read(str(p), always_2d=True)
    a = a[:, [int((a ** 2).mean(0).argmax())]]
    if sr != RATE:   # the spectrum cut or padded: exact for a whole file
        n = int(round(len(a) * RATE / sr)); f = np.fft.rfft(a, axis=0); g = np.zeros((n // 2 + 1, a.shape[1]), complex)
        k = min(len(f), len(g)); g[:k] = f[:k]; a = np.fft.irfft(g, n, axis=0) * n / len(a)
    return a


def band(a, low, high):   # soft shoulders: a brick wall rings
    f = np.fft.rfft(a, axis=0); q = np.fft.rfftfreq(len(a), 1 / RATE)
    w = 1 / np.sqrt(1 + (low / np.maximum(q, 1e-3)) ** 8) / np.sqrt(1 + (q / high) ** 8)
    return np.fft.irfft(f * w[:, None], len(a), axis=0)


def loudness(a, ms=10):
    n = int(RATE * ms / 1000); m = (a ** 2).mean(1); k = len(m) // n
    return np.sqrt(m[:k * n].reshape(k, n).mean(1) + 1e-14)   # one value every ms milliseconds


def blows(a, share=.22, apart=.35):
    """Starts of the blows: at least `share` of the loudest and four times louder than the 60 ms before."""
    e = loudness(a, 5); top = np.sort(e)[-max(3, len(e) // 2000):].mean(); got, i = [], 12
    while i < len(e):
        if e[i] > share * top and e[i] > 4 * np.median(e[i - 12:i]):
            j = i
            while j > 0 and e[j - 1] > 1.6 * np.median(e[max(0, i - 14):max(1, i - 2)]) and i - j < 6: j -= 1
            got.append(j * 5 / 1000); i += int(apart * 200)
        else: i += 1
    return got


def edges(a, first=.002, last=.12):
    a = a.copy(); i, o = max(1, int(first * RATE)), min(len(a), int(last * RATE))
    a[:i] *= np.linspace(0, 1, i)[:, None]; a[-o:] *= (np.cos(np.linspace(0, np.pi, o)) / 2 + .5)[:, None]
    return a


def level(a, db, over=None):
    now = np.sqrt((a[:int(over * RATE)] ** 2).mean() if over else (a ** 2).mean())
    a = a * 10 ** (db / 20) / max(now, 1e-9)
    if np.abs(a).max() < .89: return a
    # The peaks are turned down for the few milliseconds they last, never cut flat: a cut peak crackles.
    n = int(.0015 * RATE); m = np.abs(a).max(1); high = np.lib.stride_tricks.sliding_window_view(np.pad(m, (2 * n, 2 * n)), 4 * n + 1).max(1)
    turn = np.minimum(1, .88 / np.maximum(high, 1e-9)); w = np.hanning(2 * n + 3)[1:-1]; w /= w.sum()
    return a * np.convolve(np.pad(turn, (n, n), 'edge'), w, 'valid')[:, None]


def heard(a):   # how loud the ear finds it, dB
    f = np.fft.rfft(a, axis=0); q = np.maximum(np.fft.rfftfreq(len(a), 1 / RATE), 1); q2 = q * q
    w = 1.2589 * 12194 ** 2 * q2 * q2 / ((q2 + 20.6 ** 2) * np.sqrt((q2 + 107.7 ** 2) * (q2 + 737.9 ** 2)) * (q2 + 12194 ** 2))
    return 10 * np.log10((np.fft.irfft(f * w[:, None], len(a), axis=0) ** 2).mean() + 1e-12)


def save(name, a):
    OUT.mkdir(parents=True, exist_ok=True)
    sf.write(OUT / f'{name}.flac', a, RATE, subtype='PCM_16')
    print(f'{name}: {len(a) / RATE:.2f} s, rms {20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9):.1f} dB, peak {np.abs(a).max():.2f}')


def steady(a, long):
    """The start of the stretch of `long` seconds whose loudness changes least: no bird, no step, no gust in it."""
    e = 20 * np.log10(loudness(a, 100)); n = int(long * 10)
    if len(e) <= n: return 0.
    return min(range(0, len(e) - n, 5), key=lambda i: e[i:i + n].std() + .3 * np.abs(np.diff(e[i:i + n])).max()) / 10


def ring(a, long, blend=1.5):
    """A loop: the end fades into what stood before the start, at equal power."""
    n, b = int(long * RATE), int(blend * RATE)
    if len(a) < n + b: b = max(0, len(a) - n)
    if b < RATE // 10: n = len(a) - RATE // 5; b = RATE // 5
    y = a[b:b + n].copy(); t = np.linspace(0, np.pi / 2, b)[:, None]
    y[-b:] = y[-b:] * np.cos(t) + a[:b] * np.sin(t)
    return y


def stroke(a, start, long):
    """The length nearest to `long` after which the recording is most like itself: whole strokes of the machine."""
    e = loudness(a[int(start * RATE):], 10); e = e / np.convolve(e, np.ones(400) / 400, 'same') - 1; n = min(600, len(e) // 3)
    lags = [k for k in range(int(max(.6 * long, 1) * 100), int(1.25 * long * 100)) if k + n < len(e)]
    like = [np.corrcoef(e[:n], e[k:k + n])[0, 1] for k in lags]
    print(f'  strokes: {lags[int(np.argmax(like))] / 100:.2f} s, alike {max(like):.2f}')
    return lags[int(np.argmax(like))] / 100


def cut(c):
    own = lambda d: band(load(SRC / d['file']), max(40, d.get('low', 40)), d.get('high', 18000))
    a = own(c)
    if 'from' in c and c['kind'] != 'loop' or 'to' in c: a = a[int(c.get('from', 0) * RATE):int(c.get('to', 1e6) * RATE)]
    if c['kind'] == 'hits':
        long = c.get('long', .9); at = c.get('at') or blows(a, c.get('share', .22), c.get('apart', .16)); n = c.get('first', 0)
        under = c.get('under'); body = own(under) if under else None
        def onset(x, t):   # the moment itself, to the sample: where it passes a quarter of its height
            i = max(0, int((t - .03) * RATE)); y = np.abs(x[i:i + int(.12 * RATE), 0]); return i + int(np.argmax(y > .25 * y.max()))
        for i, s in enumerate(at):
            if n >= c.get('first', 0) + c.get('most', 8): break
            end = min(s + long, (at[i + 1] - .02) if i + 1 < len(at) else 1e9)
            if end - s < c.get('least', .3): continue
            s = onset(a, s); y = a[max(0, s - 140):int(end * RATE)]
            if len(y) < .25 * RATE: continue
            if under:
                b = onset(body, under['at'][i % len(under['at'])]); b = body[b - 140:][:len(y)]; k = int(.12 * RATE); y = y.copy()
                y[:len(b)] += edges(b) * 10 ** (under.get('gain', 0) / 20) * np.sqrt((y[:k] ** 2).mean() / max((b[:k] ** 2).mean(), 1e-12))
            save(f"{c['as']}_{n:03d}", level(edges(y), c.get('loud', -15), .12)); n += 1
        if n == c.get('first', 0): print('NOTHING CUT', c)
    elif c['kind'] == 'piece': save(c['as'], level(edges(a, c.get('in', .01), c.get('out', .3)), c.get('loud', -20)))
    elif c['kind'] == 'loop':
        def turn(d, a, long=None):
            if 'times' in d: return np.tile(a, (d['times'], 1)) if long is None else np.resize(a[:, 0], long)[:, None]
            want = long / RATE if long else min(d.get('long', 12), len(a) / RATE - .4)
            start = d['from'] if 'from' in d else steady(a, want + 1.5)
            if d.get('beat') and not long: want = stroke(a, start, want)
            return ring(a[int(start * RATE):int((start + want + 1.5) * RATE) + 1], want)
        y = turn(c, a)
        for d in c.get('with', []):
            z = turn(d, own(d), len(y)); z = np.resize(z[:, 0], len(y))[:, None] if len(z) < len(y) else z[:len(y)]
            y = y + z * 10 ** ((heard(y) - heard(z) + d.get('gain', -6)) / 20)
        y = y * 10 ** ((c.get('loud', -26) - heard(y)) / 20)
        save(c['as'], y if np.abs(y).max() < .89 else level(y, 20 * np.log10(np.sqrt((y ** 2).mean()))))


def look(p):
    a = load(p); e = 20 * np.log10(loudness(a, 100)); at = blows(band(a, 40, 18000))
    q = np.fft.rfftfreq(RATE // 2, 1 / RATE); s = np.zeros(len(q))
    for i in range(0, len(a) - RATE // 2, RATE // 2): s += np.abs(np.fft.rfft(a[i:i + RATE // 2, 0] * np.hanning(RATE // 2))) ** 2
    share = lambda lo, hi: 100 * s[(q >= lo) & (q < hi)].sum() / max(s.sum(), 1e-12)
    print(f'{Path(p).name}: {len(a) / RATE:.1f} s, peak {np.abs(a).max():.2f}, quiet {np.percentile(e, 5):.0f} dB, middle {np.median(e):.0f} dB, loud {np.percentile(e, 99):.0f} dB')
    print('  energy % under 150 / 150-600 / 600-2500 / 2500-8000 / over 8000 Hz:', *(f'{share(*b):.0f}' for b in ((0, 150), (150, 600), (600, 2500), (2500, 8000), (8000, 24000))))
    print(f'  blows: {len(at)}', [round(x, 2) for x in at[:30]])
    if len(a) > 6 * RATE: print(f'  steadiest 5 s from {steady(a, 5):.1f} s')


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'look': [look(p) for p in sys.argv[2:]]
    else: [cut(c) for c in json.loads((SRC / 'cuts.json').read_text(encoding='utf-8'))]
