"""Cuts the game's sounds from real recordings in Art/audio/src/real (where each is from: SOURCES.md there, all CC0).
  python Tools/real_audio.py look file.flac          where the blows and the steady stretches are, and what they sound like in numbers
  python Tools/real_audio.py                         cuts everything in Art/audio/src/real/cuts.json into Art/audio/real/*.flac
One line of cuts.json: {"file":"axe_oak.flac","as":"chop_hit","kind":"hits","long":0.9,"most":8}
  kind hits: every clean blow becomes its own file (as_000, as_001 ... from "first"), all equally loud. Two blows in one cut are left out.
  kind piece: one stretch, "from" and "to" in seconds.
  kind loop: a stretch that goes round without a seam; "long" seconds, taken where the recording is steadiest, unless "from" says where.
  low, high: the band that is kept (Hz). Wind rumble under 40 Hz always goes. loud: RMS in dB, over the first 120 ms of a blow.
Plain Python with numpy and soundfile."""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf

ART = Path(__file__).resolve().parents[1] / 'Art/audio'
SRC, OUT = ART / 'src/real', ART / 'real'
RATE = 48000


def load(p, wide=False):
    a, sr = sf.read(str(p), always_2d=True)
    a = a if wide and a.shape[1] > 1 else a.mean(1, keepdims=True)
    if sr != RATE:   # the spectrum cut or padded: exact for a whole file
        n = int(round(len(a) * RATE / sr)); f = np.fft.rfft(a, axis=0); g = np.zeros((n // 2 + 1, a.shape[1]), complex)
        k = min(len(f), len(g)); g[:k] = f[:k]; a = np.fft.irfft(g, n, axis=0) * n / len(a)
    return a[:, :2]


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
    top = np.abs(a).max()
    return a if top < .89 else np.where(np.abs(a) < .6, a, np.sign(a) * (.6 + .33 * np.tanh((np.abs(a) - .6) / .33)))   # rounded, not cut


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


def cut(c):
    a = band(load(SRC / c['file'], c.get('wide', False)), max(40, c.get('low', 40)), c.get('high', 18000))
    if 'from' in c and c['kind'] != 'loop' or 'to' in c: a = a[int(c.get('from', 0) * RATE):int(c.get('to', 1e6) * RATE)]
    if c['kind'] == 'hits':
        long = c.get('long', .9); at = blows(a, c.get('share', .22), c.get('apart', .16)); n = c.get('first', 0)
        for i, s in enumerate(at):
            if n >= c.get('first', 0) + c.get('most', 8): break
            end = min(s + long, (at[i + 1] - .02) if i + 1 < len(at) else 1e9)
            if end - s < c.get('least', .3): continue
            y = a[max(0, int((s - .003) * RATE)):int(end * RATE)]
            if len(y) < .25 * RATE: continue
            save(f"{c['as']}_{n:03d}", level(edges(y), c.get('loud', -15), .12)); n += 1
        if n == c.get('first', 0): print('NOTHING CUT', c)
    elif c['kind'] == 'piece': save(c['as'], level(edges(a, c.get('in', .01), c.get('out', .3)), c.get('loud', -20)))
    elif c['kind'] == 'loop':
        long = min(c.get('long', 12), len(a) / RATE - .4); start = c['from'] if 'from' in c else steady(a, long + 1.5)
        save(c['as'], level(ring(a[int(start * RATE):int((start + long + 1.5) * RATE)], long), c.get('loud', -23)))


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
